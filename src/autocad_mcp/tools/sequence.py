"""One call that runs several tools in order: AutoLISP's ``progn``, as a tool.

Setting up a sheet is five calls that only make sense together — make the
layout, set the page up, place the title block, cut the viewport, fill the
attributes. Sent one at a time they are five round trips, five chances for the
drawing to change underneath, and five places to stop half-finished.

``autocad_sequence`` takes the list. **Every step's arguments are checked
against that tool's own schema before the first one runs**, so a sequence that
cannot be completed changes nothing at all — the same rule
``autocad_batch_draw`` follows.

**It cannot raise what you are allowed to do.** The sequence itself is a
CHANGE tool, and it refuses any step whose level is Publish or Admin. So it can
draw, modify and delete exactly as the Changes padlock already allows, and it
can never save a file, run a command or evaluate AutoLISP on the way. There is
no recursion either: a sequence cannot contain a sequence.

Undo: each step keeps its own undo step, so Ctrl+Z backs them out one at a
time — which is what a drafter wants when step four of five was wrong. With the
**Ask to Keep** padlock on, Discard backs out the whole call at once.

A step that replaces objects (a join, an explode, a trim or break of a circle,
a solid boolean, an associative array, a block made in place, regions with
their outlines erased) makes the whole sequence a replace job (D-140): the
gate puts its UNDO mark down first, refuses the sequence when it cannot, and
the erase question is "Keep the change, or undo the whole change?", whose undo
takes back the whole sequence. ``steps_of`` tells the gate the steps.
"""

from __future__ import annotations

import asyncio
import inspect
import json
from typing import Annotated, Any

import pythoncom
from pydantic import Field

from ..core import answers, gate, inputs, unused
from ..core.connection import get_doc, run
from ..core.drawing_events import switched_in_job
from ..core.errors import AutocadError, com_message
from ..core.quiet import QUIET_FIELD, quiet_text, say_once
from ..core.quiet import quiet as quieted
from ..core.registry import GATE_DRY_RUN, dumps, mcp, tool_errors, tool_meta
from ..core.risk import Risk, risk_of

MAX_STEPS = 60
MOST_NAMED = 10  # steps the hint names one by one; the rest are counted
SELF = "autocad_sequence"
PLAYER = "autocad_play_steps"  # tools/play_steps.py: inside a sequence it would wait for the gate for ever
STEP_KEYS = ("tool", "args", "arguments", "label")
# The levels a sequence may run. Publish and Admin are deliberately absent:
# the sequence holds the Changes padlock, and that is all it may spend.
ALLOWED = (Risk.READ, Risk.VIEW, Risk.CHANGE)
# Steps that would move the work to another drawing or AutoCAD, or undo, under the gate's
# feet: the gate checked one drawing's units, put its UNDO mark down there and goes back
# to it on Discard, so a later step must land in that same drawing (D-19, D-29).
NOT_A_STEP = {
    "autocad_switch_drawing": "makes another drawing active",
    "autocad_open_drawing": "makes another drawing active",
    "autocad_create_drawing": "makes another drawing active",
    "autocad_check_folder": "opens and closes other drawings",
    "autocad_use_autocad": "moves the chat to another AutoCAD",
    "autocad_undo_last": "undoes, and inside a sequence it would take back this sequence's own work",
}
# Said by every dry run of steps, here and in the player of long jobs: no step runs, so none can say more (D-180).
NOT_CHECKED = (
    "Only a run can check the names inside a step's lists, such as a batch's operations, and whether the "
    "drawing holds what the steps need."
)
# AutoCAD's UNDOCTL bit 8: a group is open. A step that nests its own undo mark
# inside another can leave one open, which quietly breaks the user's next
# Ctrl+Z, so any that are still open are closed at the end.
UNDO_GROUP_OPEN = 8
MAX_UNDO_CLOSES = 16


def _tool(name: str) -> Any:
    """The registered tool of that name, or None."""
    return mcp._tool_manager.get_tool(name)


def _tool_names() -> list[str]:
    return sorted(mcp._tool_manager._tools)


def _beside_args(step: dict[str, Any], tool: Any) -> str | None:
    """A key beside a step's 'args' that would lose what was asked; None when there is none (D-161).

    Only what no step that worked could hold: both spellings of 'args', the
    arguments under another name in a step with no 'args', and a dry run the
    tool has. Any other key is taken as the step's own note, as before.
    """
    if step.get("args") and step.get("arguments"):
        return "arguments"
    bare = not step.get("args") and not step.get("arguments")
    for key, value in step.items():
        if key in STEP_KEYS or not value:
            continue
        if bare and isinstance(value, dict):
            return key
        if inputs.plain(key) == "dryrun" and "dry_run" in inputs.takes(tool):
            return key
    return None


def beside_args(steps: list[dict[str, Any]], planned: list[dict[str, Any]]) -> list[unused.Unused]:
    """A tool's own parameter written beside a step's 'args': the step runs without it, so it is named (D-180).

    Any other key is the step's own note, as before (D-161). Nothing is said
    when nothing is lost: the step runs with that very value anyway.
    """
    found = []
    for step, plan in zip(steps, planned, strict=True):
        tool = _tool(plan["tool"])
        own = {inputs.plain(name): name for name in inputs.takes(tool)}
        given = step.get("args") or step.get("arguments") or {}
        for key, value in step.items():
            name = own.get(inputs.plain(key))
            if name is None or key in STEP_KEYS or value is None:
                continue
            if name in given:
                lost, meant = value != given[name], None
            else:
                lost, meant = value != _defaults(tool).get(name), f"args.{name}"
            if lost:
                found.append(unused.Unused("steps", key, plan["index"], meant, first=1))
    return found


def _defaults(tool: Any) -> dict[str, Any]:
    params = inspect.signature(tool.fn).parameters.values()
    return {p.name: p.default for p in params if p.default is not inspect.Parameter.empty}


# --- one step's checks, shared with the player of long jobs (tools/play_steps.py) -----


def step_tool_name(where: str, step: Any) -> str:
    """The full name of the tool a step asks for. Raises AutocadError when it is no step at all."""
    if not isinstance(step, dict):
        raise AutocadError(f"{where} is {step!r}; every step must be an object with a 'tool'.")
    name = str(step.get("tool", "")).strip()
    if not name:
        raise AutocadError(f"{where} has no 'tool'. Give the tool name, e.g. 'autocad_draw_line'.")
    return name if name.startswith("autocad_") else f"autocad_{name}"


def step_tool(where: str, name: str) -> tuple[Any, Risk]:
    """The registered tool of that name and its level, or an AutocadError with the closest names."""
    tool = _tool(name)
    if tool is None:
        close = [n for n in _tool_names() if name.removeprefix("autocad_") in n]
        raise AutocadError(
            f"{where}: there is no tool called '{name}'."
            + (f" Did you mean: {', '.join(close[:5])}?" if close else "")
        )
    try:
        return tool, risk_of(name)
    except KeyError:  # pragma: no cover - check_structure.py forbids this
        raise AutocadError(f"{where}: '{name}' has no level, so a sequence will not run it.") from None


def step_args(where: str, name: str, tool: Any, step: dict[str, Any]) -> dict[str, Any]:
    """A step's arguments as the tool's own schema reads them, or an AutocadError saying what is wrong.

    Only what the step gave, with the values the schema made of them: a chat's
    call gets "false" as False, and so must a step (it was checked as False and
    then ran with the text, which counts as yes).
    """
    args = step.get("args") or step.get("arguments") or {}
    if not isinstance(args, dict):
        raise AutocadError(f"{where} ('{name}'): 'args' must be an object, got {args!r}.")
    if "dry_run" in args and getattr(tool.fn, "heron_dry_run", None) == GATE_DRY_RUN:
        # The gate's dry run goes back to an UNDO mark, which a step inside a
        # sequence cannot have of its own (D-63).
        raise AutocadError(
            f"{where} ('{name}'): a step cannot be a dry run on its own. Leave dry_run out of "
            "the step, or try that tool on its own call with dry_run=true. Nothing was run."
        )
    wrong = inputs.unknown(tool, args)
    if wrong:
        raise AutocadError(f"{where} ('{name}'): {wrong} Nothing was run.")
    try:
        checked = tool.fn_metadata.arg_model.model_validate(args)
    except Exception as exc:  # noqa: BLE001 - pydantic's own message is the useful part
        raise AutocadError(
            f"{where} ('{name}') would be rejected: {exc}. Nothing was run."
        ) from exc
    return {key: getattr(checked, key, value) for key, value in args.items()}


def step_label(step: dict[str, Any], name: str) -> str:
    return str(step.get("label", "") or "").strip() or name.removeprefix("autocad_").replace("_", " ")


def plan_steps(steps: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Check every step before any of them runs.

    Each step comes back with its tool, its level and its validated arguments.
    Raises AutocadError naming the step number for anything wrong: an unknown
    tool, a level the sequence may not spend, a sequence inside a sequence, or
    arguments that tool would reject.
    """
    if not steps:
        raise AutocadError("A sequence needs at least one step.")
    if len(steps) > MAX_STEPS:
        raise AutocadError(
            f"{len(steps)} steps is more than a sequence takes ({MAX_STEPS}). Split it, or use "
            "autocad_batch_draw for bulk geometry."
        )

    planned = []
    for index, step in enumerate(steps):
        where = f"Step {index + 1}"
        name = step_tool_name(where, step)
        if name == "autocad_saved_command":
            raise AutocadError(
                f"{where} runs a saved command. A sequence cannot contain one; run the saved "
                "command on its own, or put its steps in this list."
            )
        if name == PLAYER:
            raise AutocadError(
                f"{where} is {PLAYER}, which sends each step of a long job as a call of its own. "
                "A sequence cannot contain it; call it on its own."
            )
        if name == SELF:
            raise AutocadError(
                f"{where} is {SELF} itself. A sequence cannot contain a sequence; put its steps "
                "in this list instead."
            )
        if name in NOT_A_STEP:
            raise AutocadError(
                f"{where}: '{name}' {NOT_A_STEP[name]}, so it cannot be a step: the rest of the sequence "
                "would no longer land in the drawing Heron checked. Call it on its own, then the "
                "sequence. Nothing was run."
            )
        tool, level = step_tool(where, name)
        if level not in ALLOWED:
            article = "an" if level.value[0] in "aeiou" else "a"
            raise AutocadError(
                f"{where}: '{name}' is {article} {level.value} tool, which a sequence may not run — a "
                f"sequence holds the Changes padlock only. Call '{name}' on its own, so the "
                f"{level.value.title()} padlock is asked for properly."
            )

        beside = _beside_args(step, tool)
        if beside:
            raise AutocadError(
                f"{where} ('{name}') has {inputs.quoted(beside)} beside its 'args', where it would be lost. A step "
                "takes 'tool', 'args' and 'label'; every parameter of the tool goes inside 'args'. "
                "Nothing was run."
            )
        args = step_args(where, name, tool, step)

        planned.append(
            {
                "index": index + 1,
                "tool": name,
                "level": level.value,
                "args": args,
                "label": step_label(step, name),
            }
        )
    return planned


def steps_of(args: dict[str, Any]) -> list[tuple[str, dict[str, Any]]]:
    """The steps a call will run, each as (tool, its arguments with their defaults), for the gate (D-140).

    None for a dry run, which runs nothing. Raises AutocadError, as
    plan_steps does, for a step list the sequence will refuse.
    """
    if args.get("dry_run"):
        return []
    found = []
    for step in plan_steps(args.get("steps") or []):
        found.append((step["tool"], {**_defaults(_tool(step["tool"])), **step["args"]}))
    return found


gate.STEPS_OF[SELF] = steps_of


async def _call(tool: Any, args: dict[str, Any]) -> str:
    """Run one step's tool body, without a second trip through the gate.

    The gate runs once, for the sequence. Going through it again from inside
    would wait on a lock this call already holds, so the tool's own body is
    called directly — which is safe only because plan_steps has already refused
    every level above Changes.

    The error handling ``tool_errors`` would have done is repeated here, so one
    bad step reads as a message rather than ending the sequence in a traceback.
    """
    body = getattr(tool.fn, "__wrapped__", tool.fn)
    try:
        return await body(**args)
    except AutocadError as exc:
        return f"Error: {exc}"
    except pythoncom.com_error as exc:
        return (
            f"Error: AutoCAD rejected the operation — {com_message(exc)}. Check that the "
            "drawing is not read-only, the target layer is not locked or frozen, and no "
            "command is waiting for input."
        )
    except (ValueError, TypeError) as exc:
        return f"Error: Invalid input — {exc}"
    except Exception as exc:  # noqa: BLE001 - last resort, still actionable
        return f"Error: Unexpected {type(exc).__name__} — {exc}"


@mcp.tool(name=SELF, **tool_meta("Run Several Tools In Order"))
@tool_errors
async def autocad_sequence(
    steps: Annotated[
        list[dict[str, Any]],
        Field(
            min_length=1,
            max_length=MAX_STEPS,
            description=(
                "The steps, in order. Each is an object:\n"
                '{"tool": "autocad_create_layout", "args": {"name": "E-101", '
                '"paper_size": "A1"}, "label": "make the sheet"}\n'
                "'tool' is any read, view or change tool — the save, export, "
                "command, AutoLISP and system-variable tools are refused, "
                "because a sequence holds the Changes padlock only. 'args' is "
                "that tool's own arguments, all of them: a parameter beside 'args' is not "
                "used. 'label' is optional and only makes the report easier to read."
            ),
        ),
    ],
    stop_on_error: Annotated[
        bool,
        Field(
            default=True,
            description=(
                "Stop at the first step that fails or does not finish, leaving the rest unrun. "
                "On by default: in a sheet set-up, a viewport is no use once the layout "
                "failed. Turn off for independent steps, such as tidying ten layers."
            ),
        ),
    ] = True,
    dry_run: Annotated[
        bool,
        Field(
            default=False,
            description=(
                "Check every step — the tool exists, its level is allowed, its "
                "arguments validate — and run none of them. Worth doing once for a "
                "long sequence you are about to run on a live drawing. It does not look "
                "at the drawing, or at names inside a step's lists."
            ),
        ),
    ] = False,
    quiet: Annotated[bool, QUIET_FIELD] = False,
) -> str:
    """Run several AutoCAD tools in one call, in order, checked before any of them starts.

    This is AutoLISP's ``progn``: the steps that only make sense together, sent
    together. A whole sheet in one call — layout, page setup, title block,
    viewport — or a whole import clean-up — remap the layers, tidy the
    overrides, flatten, check the standard.

    Every step's arguments are validated against that tool's own schema first,
    so a sequence with a mistake in step four changes nothing at all. Each step
    that runs keeps its own undo step; with the Ask to Keep padlock on, Discard
    backs out the whole call. A step that replaces objects (join, explode, a
    solid boolean, a block made in place...) makes the call one replace job:
    "Undo the whole change" takes back the whole sequence (D-140).

    It cannot do more than the Changes padlock already allows: steps at the
    Publish or Admin level, and a sequence inside a sequence, are refused
    before anything runs.

    Args:
        steps (list[dict]): the steps; see the field description.
        stop_on_error (bool): stop at the first failure (default true).
        dry_run (bool): check everything, run nothing.
        quiet (bool): each step's answer as counts and handles only, without
            each object's points and measurements; errors stay whole (#44). A
            help sentence that repeats is given once: "said_in_step" names the
            step that gave it (#332).

    Returns:
        str: JSON: {
          "ran": int, "failed": int, "skipped": int, "dry_run": bool,
          "steps": [{"index", "tool", "label", "level", "ok",
                     "why" (a step that did not finish, or only looked),
                     "result": {...} | str, "skipped": bool}]
        }
        Each step's "result" is that tool's own answer, so handles from one
        step can be read out and used in the next call. A step that ran to its
        end but says parts of it failed (three objects on a locked layer) still
        counts as ran, and the next one runs: "failed_in_part" counts those steps and
        "hint" names them. A step that only looked, because its tool wants
        confirm=true, changed nothing: its "ok" is null, "only_looked" counts
        those and not "ran", and the next one runs. A tool's parameter
        written beside a step's 'args' is not used: "warning" and "not_used" name it.

    Examples:
        - Use when: "set up sheet E-101 on A1 with our title block and the
          ground floor at 1:100" — four steps, one call.
        - Use when: "make this IFC a shop drawing" — remap the layers, tidy the
          overrides, flatten to zero, then check the standard.
        - Use when: the drawing must not be left half-changed if an argument is
          wrong.
        - Use when: eight dimension runs or a dozen batches in one go —
          quiet=true, so the answer is counts and handles, not every point.
        - Don't use when: you are drawing hundreds of entities
          (autocad_batch_draw is far faster), or you need a save, an export, a
          command or AutoLISP — those are refused here by design.

    Error Handling:
        - An unknown tool, a Publish or Admin step, a nested sequence, or
          arguments a tool would reject: all are reported with the step number
          before anything runs.
        - A step that fails while running is reported with its own error text;
          the steps after it are marked skipped unless stop_on_error=false.
    """
    planned = plan_steps(steps)
    not_used = beside_args(steps, planned)

    if dry_run:
        checked = {
            "dry_run": True,
            "ran": 0,
            "failed": 0,
            "skipped": len(planned),
            "steps": [
                {**{k: v for k, v in step.items() if k != "args"}, "ok": None, "skipped": True}
                for step in planned
            ],
            "hint": f"Every step's tool and parameters are right. {NOT_CHECKED} Call again with dry_run=false to run them.",
        }
        return dumps(unused.say(checked, not_used))

    rows: list[dict[str, Any]] = []
    ran = failed = 0
    stopped = halted = False
    switched: tuple[str, str] | None = None
    said: dict[tuple[str, str], int] = {}  # the help sentences given so far, for a quiet answer (#332)
    for step in planned:
        if not stopped and rows and await asyncio.to_thread(gate.stopped_by_modeller):
            # The modeller pressed HERONSTOP (D-51): not one more step.
            stopped = halted = True
        if not stopped and rows:
            # Another drawing came to the front: the next step's COM work would land in it (#165).
            switched = await asyncio.to_thread(gate.front_changed_in_job)
            stopped = switched is not None
        if stopped:
            rows.append({**_head(step), "ok": None, "skipped": True})
            continue
        text = await _call(_tool(step["tool"]), step["args"])
        answer = _payload(text)
        why, in_part = _short_of_done(step, answer)
        ok: bool | None = why is None and not str(text).startswith("Error:")
        if ok and not in_part and step["level"] == Risk.CHANGE.value and isinstance(answer, dict):
            why = answers.only_looked(answer)
            ok = None if why else ok  # neither done nor failed: it changed nothing, and the steps after it run (D-186)
        if quiet:
            answer = quieted(answer) if isinstance(answer, dict) else quiet_text(answer)
            answer = say_once(answer, step["index"], said, step["args"])
        row = {**_head(step), "ok": ok, "skipped": False}
        rows.append(row | ({"why": why} if why else {}) | ({"failed_in_part": in_part} if in_part else {}) | {"result": answer})
        if ok:
            ran += 1
        elif ok is False:
            failed += 1
            if stop_on_error:
                stopped = True

    await _close_undo_groups()

    result: dict[str, Any] = {
        "dry_run": False,
        "ran": ran,
        "failed": failed,
        "skipped": sum(1 for r in rows if r.get("skipped")),
        "steps": rows,
    }
    if halted:
        done = sum(1 for row in rows if not row["skipped"])
        result["hint"] = (
            f"The modeller stopped Heron in AutoCAD (HERONSTOP) after step {done}. The steps before "
            "it are in the drawing; the rest were not run. Do nothing more until the modeller says so."
        )
    elif switched is not None:
        done = sum(1 for row in rows if not row["skipped"])
        result["hint"] = switched_in_job(switched[0], switched[1], done)
    elif failed and stop_on_error and result["skipped"]:
        last = next(row for row in rows if row.get("ok") is False)
        if last.get("why"):
            result["hint"] = (
                f"Stopped at step {last['index']}, which did not finish: part of its work may be in the drawing. Look at "
                "it before you run that step again, or it is drawn twice. The steps after it were not run."
            )
        else:
            result["hint"] = (
                f"Stopped at step {last['index']}. The steps before it are in the drawing; the ones "
                "after were not run. Fix that step and run the rest."
            )
    short = [row for row in rows if row.get("failed_in_part")]
    if short:
        result["failed_in_part"] = len(short)
        named = "; ".join(f"step {row['index']} ({row['label']}): {row['failed_in_part']} failed" for row in short[:MOST_NAMED])
        if len(short) > MOST_NAMED:
            named += f"; and {len(short) - MOST_NAMED} more"
        told = f"Not every step did all of its work: {named}. What did work is in the drawing; see each step's result."
        result["hint"] = f"{result['hint']} {told}" if "hint" in result else told
    looked = [row for row in rows if row.get("why") == answers.ONLY_LOOKED]
    if looked:
        result["only_looked"] = len(looked)
        named = ", ".join(f"step {row['index']} ({row['label']})" for row in looked[:MOST_NAMED])
        if len(looked) > MOST_NAMED:
            named += f" and {len(looked) - MOST_NAMED} more"
        told = f"Not confirmed, so {named} only looked and changed nothing: its result says what it would do."
        result["hint"] = f"{result['hint']} {told}" if "hint" in result else told
    return dumps(unused.say(result, not_used))


def _short_of_done(step: dict[str, Any], answer: Any) -> tuple[str | None, int]:
    """(why this step did not run to its end, or None; how many parts of it failed), as the step itself says (D-180).

    A step that did not finish counts as failed, and stop_on_error stops there: the steps after it build on
    what it left out. One with parts that failed (three walls on a locked layer) goes on, as it always did:
    saved commands that tidy a drawing are run knowing that. Only for a change: a read's failures are its findings.
    """
    if step["level"] != Risk.CHANGE.value or not isinstance(answer, dict):
        return None, 0
    why = answers.not_finished(answer)
    failed = None if why else answers.failed_parts(answer)
    return why, failed[1] if failed else 0


def _head(step: dict[str, Any]) -> dict[str, Any]:
    return {"index": step["index"], "tool": step["tool"], "label": step["label"], "level": step["level"]}


def _payload(text: str) -> Any:
    """A step's answer as data when it is JSON, as text when it is a message."""
    try:
        return json.loads(text)
    except ValueError:
        return text


async def _close_undo_groups() -> None:
    """Close any undo group a step left open, so the user's next Ctrl+Z behaves.

    Steps nest their own undo marks inside one another; one EndUndoMark can
    leave an outer group open. autocad_batch_draw does the same thing in
    AutoLISP for the same reason.
    """

    def close() -> None:
        doc = get_doc()
        for _ in range(MAX_UNDO_CLOSES):
            try:
                if not int(doc.GetVariable("UNDOCTL")) & UNDO_GROUP_OPEN:
                    return
                doc.EndUndoMark()
            except BaseException:  # noqa: BLE001 - tidying up, never the headline
                return

    try:
        await run(close)
    except AutocadError:  # pragma: no cover - the sequence's own result matters more
        pass
