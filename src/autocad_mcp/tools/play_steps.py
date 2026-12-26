"""Playing a long prepared job from a file, one real call for each step (#313, D-176).

A job drawn up beforehand can be hundreds of steps: geometry, a few lines of
AutoLISP, a save. ``autocad_sequence`` is one call with one padlock and at most
60 steps, and it stays that way. Modellers with longer jobs wrote runners of
their own, outside Heron, which each had to work out again what an answer
means, where to stop and how to go on.

``autocad_play_steps`` is that runner, inside Heron:

- **Checked first, offline.** The whole file is read and every step checked
  against its tool before one is sent; everything wrong is said together.
- **Each step is a call like any other.** It goes in by the same door as a
  chat's own call (``mcp.call_tool``), so the gate, the units check, the
  one-chat hold, Keep or Discard and the audit see each step by itself, with
  the padlock that step's own tool needs. The file cannot raise a padlock, turn
  a switch on or reach a tool the chat could not call itself.
- **It stops** at the first error, refusal, unknown outcome or answer that is
  not what the job expects, and says which steps ran.
- **It stays in the drawing it began in.** The gate is free between two steps,
  so another call of the same chat can make Heron check another drawing; the
  next step is then not sent. A Save As is the same drawing (D-180).
- **It is played in parts.** A chat gives a call only so long, so a part ends
  after ``max_seconds`` and the answer says where to go on. What was played is
  written down as it goes (``acad/play_record.py``), so a cancelled call or a
  closed server leaves no doubt either.

This module never touches AutoCAD itself; it must not, since it is the one tool
that does not hold the gate while it runs (``registry.calls_other_tools``).
"""

from __future__ import annotations

import asyncio
import json
import ntpath
import os
import time
from collections.abc import Iterable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Annotated, Any

from pydantic import Field, ValidationError

from ..acad import play_record, steps_file
from ..acad.answer_size import ENVELOPE, MOST_CHARS, Room, size_in_answer
from ..acad.play_record import Record
from ..acad.steps_file import Job, Step, StepsFileError
from ..core import answers, diagnose, drawing_events, gate, progress, sessions
from ..core.bridge import bridge_enabled
from ..core.errors import AutocadError
from ..core.quiet import quiet, trouble_in
from ..core.registry import calls_other_tools, dumps, mcp, tool_meta
from ..core.risk import Risk, risk_of
from . import sequence
from .advanced import (
    PUBLISH_REFUSED,
    expectation,
    lisp_chunks,
    publish_call_in_lisp,
    publish_command_in,
)
from .explain import padlocks_now

SELF = sequence.PLAYER
SAVE = "autocad_save_drawing"
# What a job cannot hold, and why. A chat may call each of these by itself.
NOT_PLAYED = {
    **sequence.NOT_A_STEP,
    "autocad_undo_last": "undoes, and here it would take back this job's own work",
    gate.STATUS_TOOL: "tells the chat this drawing's units, which it must know before it plays a job here",
    sequence.SELF: "is a list of steps itself: put its steps in the job",
    "autocad_saved_command": "is a list of steps itself: put its steps in the job",
    SELF: "plays a job, and a job cannot play another",
}
PADLOCK = {Risk.CHANGE: "changes", Risk.PUBLISH: "publish", Risk.ADMIN: "admin"}
MOST_PROBLEMS = 10  # badly made steps named in one answer; the rest are counted
MOST_LINES = 100  # steps listed one by one in a short answer; the earlier ones are counted
MOST_OF_ONE = 8_000  # characters one step's answer or warning may take when the rest must fit too
FOR_LINES = 10_000  # characters kept for the list of steps in a short answer
NOTE_EVERY = 2.0  # seconds between two "step 58 of 146" notes
DEFAULT_SECONDS, LEAST_SECONDS, MOST_SECONDS = 45, 5, 600
# What an answer says of its own step, for the next one and for going on after a stop.
RAN, NOT_RUN, UNKNOWN = "ran", "did not run", "not known"
# The gate's own words, written into a step's answer: the modeller had erased objects brought back
# (the note of gate._ask_erase, always there; its line may be the plug-in's own words instead), and a box
# AutoCAD opened that the step did not ask for (gate.dialog_sentence). tests/test_step_names.py holds them.
_BROUGHT_BACK = "brought back"
_BOX = ("nothing was kept from that step", "then read the drawing back before trying again")
_playing = asyncio.Lock()


@dataclass
class Checked:
    """A step that has passed every check there is without AutoCAD."""

    step: Step
    tool: str
    level: Risk


@dataclass
class Said:
    """One step's answer, read."""

    text: str  # without the plain line
    line: str | None  # DONE - ..., when the gate gave one
    data: Any  # the answer as JSON, or the text
    pictures: int = 0

    @property
    def word(self) -> str:
        found = next((word for word in answers.WORDS if self.line and self.line.startswith(word)), None)
        if found:
            return found
        if not self.text.startswith("Error:"):
            return answers.DONE
        return answers.OUTCOME_UNKNOWN if "Outcome unknown" in self.text else answers.REFUSED


@dataclass
class Place:
    """The drawing a part is played in: as the gate knows it, and as it is called now (a Save As)."""

    checked: str
    name: str
    mark: drawing_events.Mark | None = None  # where the plug-in's drawing log stood when ``checked`` was last right
    waits: str = ""  # why the next step cannot be sent for now: a call the chat stopped is still being finished

    async def still_here(self) -> bool:
        """Whether the drawing Heron last checked is this one. Asked just before a step is sent (D-180).

        The gate holds each step to the drawing the chat checked last, and between two steps another call of
        the same chat can check another one. Nothing is awaited after a yes, so the step is the next at the gate.
        """
        while True:
            self.waits = await _let_waiting_calls_through()
            if self.waits:
                return False
            if _checked_now() == self.checked:
                self.mark = gate._checked_mark
                return True
            if not await self.follow():
                return False

    async def follow(self) -> bool:
        """Take over the new name of this same drawing after a Save As. False: Heron has checked another drawing."""
        now = _checked_now()
        if now.casefold() not in (self.checked.casefold(), self.name.casefold()):
            ask = getattr(gate.Bridge(self.mark.pid), "drawing_events", None) if self.mark and bridge_enabled() else None
            history = await asyncio.to_thread(ask, self.mark.seq) if ask else None
            if drawing_events.judge(self.checked, now, self.mark, self.mark and self.mark.pid, history).follow is None:
                return False
        self.checked = self.name = now
        return True


@dataclass
class Part:
    """What one call played."""

    job: Job
    first: int
    place: Place
    rows: list[dict[str, Any]] = field(default_factory=list)
    warnings: list[dict[str, Any]] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)
    changed: int = 0  # steps that changed the drawing
    did: int = 0  # steps that changed the drawing or wrote a file
    last: int = 0  # the last step that did its work
    inside: float = 0.0  # seconds spent in the steps' own calls
    paused: str | None = None  # why the part ended with steps left
    stopped: dict[str, Any] | None = None
    unknown: bool = False
    refused: bool = False  # the step it stopped at was refused
    message: str = ""


# --- checking, with nothing sent ----------------------------------------------------


def check(job: Job) -> list[Checked]:
    """Every step checked against its tool. Raises AutocadError with everything that is wrong."""
    wrong, checked = dict(job.wrong), []
    for step in job.steps:
        if step.number in wrong:
            continue  # badly made: no tool or arguments to look at
        try:
            checked.append(_checked(step, job))
        except AutocadError as exc:
            wrong[step.number] = str(exc).replace(" Nothing was run.", "").replace(" Nothing was sent.", "")
    if wrong:
        problems = [wrong[number] for number in sorted(wrong)]
        more = len(problems) - MOST_PROBLEMS
        raise AutocadError(
            f"{len(problems)} of the {len(job.steps)} steps of '{job.name}' cannot run as written, so none was sent "
            "to AutoCAD:\n- " + "\n- ".join(problems[:MOST_PROBLEMS]) + (f"\n- and {more} more." if more > 0 else "")
        )
    return checked


def _checked(step: Step, job: Job) -> Checked:
    name = step.tool if step.tool.startswith("autocad_") else f"autocad_{step.tool}"
    if name in NOT_PLAYED:
        raise AutocadError(f"{step.where}: '{name}' {NOT_PLAYED[name]}. It cannot be a step of a job.")
    tool, level = sequence.step_tool(step.where, name)
    given = steps_file.fill(step.args, job, steps_file.sample)
    args = sequence.step_args(step.where, name, tool, {"args": given})
    try:
        _check_code(name, args)
    except AutocadError as exc:
        raise AutocadError(f"{step.where} ('{name}'): {exc}") from None
    return Checked(step, name, level)


def _check_code(name: str, args: dict[str, Any]) -> None:
    """What the command and AutoLISP tools refuse before they send anything, found now instead."""
    if name not in ("autocad_run_lisp", "autocad_send_command"):
        return
    if name == "autocad_run_lisp":
        named = publish_call_in_lisp(" ".join(lisp_chunks(args["expression"].strip())))
    else:
        named = publish_command_in(args["command"])
    if named:
        raise AutocadError(PUBLISH_REFUSED.format(what=named))
    expectation(args.get("expect_box"), args.get("press"))


def _padlocks(steps: Iterable[Checked]) -> dict[str, int]:
    """How many steps need each padlock."""
    found: dict[str, int] = {}
    for step in steps:
        if step.level in PADLOCK:
            found[PADLOCK[step.level].title()] = found.get(PADLOCK[step.level].title(), 0) + 1
    return found


# --- before the first step of a part ---------------------------------------------------


def _checked_now() -> str:
    """The drawing Heron last checked in this chat, "" for none."""
    return gate.companion_state()["drawing"] or ""


def _drawing_checked() -> str:
    drawing = _checked_now()
    if not drawing:
        raise AutocadError(
            "Heron has not checked a drawing in this chat yet. Call autocad_status first: it gives the drawing's "
            "units, and every coordinate in the job depends on them. No step was sent."
        )
    return drawing


def _same_drawing(wanted: str, drawing: str) -> bool:
    """Whether the job's 'drawing' - a name, with or without .dwg, or a full path - is this drawing."""

    def plain(text: str) -> str:
        return ntpath.normcase(text.strip()).removesuffix(".dwg")

    return plain(wanted) in (plain(drawing), plain(ntpath.basename(drawing)))


def _where_to_start(job: Job, start_at: str | int | None, record: Record, drawing: str) -> int:
    """The number of the first step to send, or AutocadError with the choice the chat has."""
    if job.drawing and not _same_drawing(job.drawing, drawing):
        raise AutocadError(
            f"This job is for {job.drawing}, and the drawing Heron last checked is {ntpath.basename(drawing)}. Make "
            "the right drawing active and call autocad_status on it. No step was sent."
        )
    here = record.begun and _same_drawing(record.drawing or "", drawing)
    if start_at is None:
        if here:
            raise AutocadError(_already(job, record))
        if record.begun and not job.drawing:
            raise AutocadError(_under_another_name(job, record, drawing))
        return 1
    first = job.number_of(start_at)
    if first > 1 and record.begun and not here and not job.drawing:
        raise AutocadError(
            f"The steps before this were played in {ntpath.basename(record.drawing or '') or 'another drawing'}, and the "
            f"drawing Heron last checked is {ntpath.basename(drawing)}. Make the right drawing active and call "
            "autocad_status. If it is the same drawing under a new name, write that name as 'drawing' in the job. "
            "No step was sent."
        )
    return first


def _left_behind(job: Job, record: Record, drawing: str) -> str | None:
    """What starting here loses: how far this job had got in another drawing, when it was not finished there."""
    if not record.begun or _same_drawing(record.drawing or "", drawing):
        return None
    following = record.cut_off or (record.last + 1 if record.ran else record.last)
    if following > len(job.steps):
        return None
    there = ntpath.basename(record.drawing or "") or "another drawing"
    return (
        f"This job was not finished in {there} ({record.at}): step {following} is where it had got to. Heron keeps only the "
        f"newest, so to go on there later, write that drawing's name as 'drawing' in the job and use start_at={following}."
    )


def _under_another_name(job: Job, record: Record, drawing: str) -> str:
    """The choices when this job ran in a drawing of another name: after a Save As that drawing is this one."""
    here, there = ntpath.basename(drawing), ntpath.basename(record.drawing or "") or "another drawing"
    following = record.last + 1 if record.ran else record.last
    said = f"This job was played in {there} ({record.at}): "
    go_on = f'write "drawing": "{here}" in the job and go on with start_at='
    if record.cut_off or record.unknown:
        number = record.cut_off or record.last
        said += f"step {number} was sent and its outcome is not known. "
        same = f"look first whether step {number} did its work; then {go_on}{number + 1}, or {number} to send it again"
    elif following > len(job.steps):
        said += f"all {len(job.steps)} steps. "
        same = "its work is in it already and nothing is left to play"
    else:
        said += f"it got to step {record.last}. "
        same = f"{go_on}{following}"
    return (
        f"{said}The drawing Heron last checked is {here}. If that is the same drawing under a new name, {same}. If it "
        "is another drawing, start_at=1 plays the whole job there. Ask the modeller when you do not know. No step was sent."
    )


def _already(job: Job, record: Record) -> str:
    """Why a job that already ran here is not simply played again."""
    said = f"This job was already played in this drawing ({record.at}): "
    again = "start_at=1 plays the whole job again, on top of what is there. No step was sent."
    if record.cut_off or record.unknown:
        number = record.cut_off or record.last
        return (
            f"{said}step {number} was sent and its outcome is not known. Look at the drawing first. When its work is "
            f"there, go on with start_at={number + 1}; when it is not, start_at={number} sends it again; {again}"
        )
    following = record.last + 1 if record.ran else record.last
    if following > len(job.steps):
        return f"{said}all {len(job.steps)} steps. {again}"
    return f"{said}it got to step {record.last}. Go on with start_at={following}; {again}"


def _kept_before(job: Job, first: int, record: Record) -> None:
    """The handles this part needs from steps that are not in it must be known from the parts before.

    They are looked at again here: the record is a file on disk like any other.
    """
    for step in job.steps[first - 1 :]:
        for source, path in steps_file.uses(step, job):
            known = record.kept.get((source.name or "").lower(), {})
            if source.number < first and (path not in known or steps_file.usable(known[path], path)):
                raise AutocadError(
                    f"{step.where} uses the {path} of step {source.number} '{source.name}', and Heron has no record of "
                    f"it from an earlier part. Start at step {source.number} or before. No step was sent."
                )


async def _refuse_if_padlock_off(steps: list[Checked], notes: list[str]) -> None:
    """A padlock that is off now would stop the job part-way: say it before the first step.

    Only what the plug-in clearly says; the gate still asks for each step.
    """
    if not bridge_enabled():
        return
    locks = await asyncio.to_thread(lambda: padlocks_now(diagnose.report(), sessions.chosen()))
    if not locks:
        return
    for level, name in PADLOCK.items():
        needing = [step.step.number for step in steps if step.level is level]
        if needing and locks.get(name) is False:
            raise AutocadError(
                f"{name.title()} is off in AutoCAD, and {len(needing)} of the steps to play need it (the first is step "
                f"{needing[0]}). The modeller turns it on in Heron's Settings; then play the job again. No step was sent."
            )
    if locks.get("ask_to_keep") and any(step.level is Risk.CHANGE for step in steps):
        notes.append("Ask to Keep is on: AutoCAD asks the modeller after each step that changes the drawing.")


# --- playing ------------------------------------------------------------------------


class _StepContext:
    """The call's own context for a step inside it: the step's 'still working' notes say which step it is.

    MCP wants the progress number to rise all through one call, and each step
    counts from nothing, so the number sent is the job's own time.
    """

    def __init__(self, context: Any, started: float) -> None:
        self._context, self._started = context, started
        self.where = ""

    def __getattr__(self, name: str) -> Any:
        return getattr(self._context, name)

    async def report_progress(self, progress: float = 0, total: float | None = None, message: str | None = None) -> None:
        said = f"{self.where}: {message}" if message else self.where
        await self._context.report_progress(progress=round(time.monotonic() - self._started, 1), total=None, message=said)


async def _send(checked: Checked, args: dict[str, Any], context: Any) -> Said:
    """One step, by the door a chat's own call comes in by. An error is an answer; a cancel goes through."""
    try:
        result = await mcp.call_tool(checked.tool, args, context)
    except Exception as exc:  # noqa: BLE001 - the SDK's own refusal, or Heron itself failing round the tool
        if checked.level in gate.WATCHED and not isinstance(exc.__cause__, ValidationError):
            return Said(f"Error: Outcome unknown: Heron itself failed while this step ran. {exc}", None, None)
        return Said(f"Error: {exc}", None, None)
    content = getattr(result, "content", result)
    blocks = content if isinstance(content, (list, tuple)) else [content]
    texts = [block.text for block in blocks if isinstance(getattr(block, "text", None), str)]
    line, text = answers.split("\n\n".join(texts))
    try:
        data = json.loads(text)
    except ValueError:
        data = text
    return Said(text, line, data, pictures=len(blocks) - len(texts))


def _judge(checked: Checked, said: Said) -> tuple[str, str | None]:
    """(whether the step did its work: RAN, NOT_RUN or UNKNOWN; why the job stops there, or None to go on).

    NOT_RUN is said only on proof that nothing of the step is in the drawing:
    it is what lets a chat send the step again.
    """
    step, line = checked.step, said.line or ""
    if said.word == answers.OUTCOME_UNKNOWN:
        return UNKNOWN, _first_line(said)
    if said.word == answers.REFUSED:
        return NOT_RUN, _first_line(said)
    if said.text.startswith("Error:"):  # DONE: a Discard that was not possible
        return (RAN if said.word == answers.DONE else NOT_RUN), _first_line(said)
    if said.text.startswith((gate.DISCARDED, gate.WHOLE_UNDONE.partition("{")[0])):
        return NOT_RUN, f"The modeller was asked about this step in AutoCAD and did not keep its work: {line or said.text}"
    if _BROUGHT_BACK in line or _BROUGHT_BACK in _gates_note(said):
        # Only what was erased comes back; what the step added or moved stays.
        state = NOT_RUN if said.word == answers.NOTHING_CHANGED else UNKNOWN
        return state, f"The modeller was asked about this step in AutoCAD and did not keep all of its work: {line}"
    if any(sign in said.text for sign in _BOX):
        return UNKNOWN, f"AutoCAD opened a box this step did not ask for: {answers.shortly(_boxes(said))}"
    if isinstance(said.data, dict) and checked.level in gate.WATCHED:  # a read's 'failures' are its findings
        found = _says_it_went_wrong(said, step.expect if isinstance(step.expect, dict) else {})
        if found:
            return found
    if step.expect:
        different = steps_file.compare(said.data, "\n".join(filter(None, (said.line, said.text))), step.expect)
        if different:
            return RAN, "The answer is not what the job expects: " + "; ".join(different) + "."
    return RAN, None


def _gates_note(said: Said) -> str:
    """The gate's note on a step's answer: a field of its own, or the last paragraph of an answer in words."""
    if isinstance(said.data, dict):
        return str(said.data.get("heron_note") or "")
    return said.text.rpartition("\n\n")[2]


def _first_line(said: Said) -> str:
    if said.text.startswith("Error:"):
        return said.text.partition("\n")[0][:500]
    return said.line or answers.shortly(said.text)


def _boxes(said: Said) -> str:
    if isinstance(said.data, dict):
        return " ".join(map(str, said.data.get("heron_dialogs") or ()))
    return said.text.partition("heron_dialog: ")[2]


def _says_it_went_wrong(said: Said, expected: dict[str, Any]) -> tuple[str, str] | None:
    """A step whose own answer says it did not go right, unless the job expects exactly that field."""
    answer = said.data
    ended_early = answers.not_finished(answer, expected)
    if ended_early:
        return UNKNOWN, ended_early
    if answer.get("confirmed") is False and "confirmed" not in expected:
        return NOT_RUN, "It only looked and changed nothing: its answer says it is not confirmed."
    failed = answers.failed_parts(answer, expected)
    if failed:
        what = f"its answer says {failed[0]}: {answers.shortly(answer[failed[0]])}."
        if said.word == answers.NOTHING_CHANGED:  # the gate's word when no part of it worked (D-175)
            return NOT_RUN, f"Every part of it failed: {what}"
        return RAN, f"Part of it failed: {what}"
    return None


def _hand_on(step: Step, said: Said, job: Job) -> tuple[dict[str, Any], str | None]:
    """(the fields later steps use, why one of them cannot be used)."""
    kept: dict[str, Any] = {}
    for path in sorted(job.wanted.get(step.number, ())):
        try:
            value = steps_file.look(said.data, path)
        except KeyError:
            return kept, f"A later step uses its {path}, and the answer has none."
        why = steps_file.usable(value, path)
        if why:
            return kept, f"A later step uses its {path}, which {why}."
        kept[path] = value
    return kept, None


def _to_pass_on(said: Said) -> dict[str, Any]:
    """What the chat must hear of a step though the job goes on: warnings, what was skipped, the gate's own notes."""
    if not isinstance(said.data, dict):
        return {}
    return trouble_in(said.data) | {key: said.data[key] for key in ("heron_dialogs", "heron_note") if said.data.get(key)}


async def _let_waiting_calls_through() -> str:
    """Return when no other call of this chat holds the gate or waits for it.

    The gate takes calls in the order they came, so one that was waiting would run between the player's look at
    the drawing and its step, and could check another drawing there. Not "" when one the chat stopped is still
    being finished, perhaps with a question open in AutoCAD: the gate's own sentence, after its own ten seconds.
    """
    turn = gate._lock
    while turn.locked() or getattr(turn, "_waiters", None):
        earlier = await gate._turn()
        if earlier is not None:
            return gate._still_closing(earlier)
        turn.release()
        await asyncio.sleep(0)  # a waiter that was stopped leaves the queue only when it gets a turn on the loop
    return ""


async def _play(job: Job, steps: list[Checked], first: int, record: Record, seconds: int, full: bool) -> Part:
    place = Place(record.drawing or "", record.drawing or "", gate._checked_mark)
    part = Part(job, first, place, last=first - 1)
    room = Room(MOST_CHARS - ENVELOPE - MOST_OF_ONE - (0 if full else FOR_LINES))
    started = time.monotonic()
    given = progress.current()
    context = _StepContext(given, started) if given is not None else None
    noted = started - NOTE_EVERY
    for checked in steps[first - 1 :]:
        step = checked.step
        if part.rows and time.monotonic() - started >= seconds:
            part.paused = f"this part's {seconds} seconds are over"
            break
        if room.left <= 0:
            part.paused = "this answer is full"
            break
        if context is not None:
            context.where = f"Step {step.number} of {len(steps)}{f' ({step.name})' if step.name else ''}"
            if time.monotonic() - noted >= NOTE_EVERY:
                noted = time.monotonic()
                await _note(context)
        args = steps_file.fill(step.args, job, lambda source, path: record.kept[(source.name or "").lower()][path])
        if not await place.still_here():
            _stop_before(part, checked)
            break
        record.began(step.number, step.name)
        sent = time.monotonic()
        said = await _send(checked, args, context)
        part.inside += time.monotonic() - sent
        if _checked_now() != place.checked:
            await place.follow()  # the gate followed a Save As in this step; another drawing stops the next one
        _take(part, checked, said, record, full, room)
        if part.stopped:
            break
    return part


async def _note(context: _StepContext) -> None:
    try:
        await context.report_progress()
    except Exception:  # noqa: BLE001 - a note is a courtesy; the job goes on
        return


def _stop_before(part: Part, checked: Checked) -> None:
    """Another call of this chat made Heron check another drawing, or is still being finished: this step is not sent."""
    step, began, now = checked.step, ntpath.basename(part.place.name), ntpath.basename(_checked_now()) or "no drawing"
    part.refused = True
    part.message = (
        f"The job is played in {began}, and another call of this chat has checked {now} since. Step {step.number} was "
        f"not sent, so nothing of the job is in {now}. Make {began} active again and call autocad_status on it."
        if not part.place.waits
        else f"Step {step.number} was not sent. {part.place.waits}"
    )
    part.stopped = {"step": step.number, "name": step.name, "label": step.label, "tool": checked.tool,
                    "why": part.message, "did_its_work": False, "answer": None}  # fmt: skip


def _take(part: Part, checked: Checked, said: Said, record: Record, full: bool, room: Room) -> None:
    """Write one answer down, in the record and in the part."""
    step, job = checked.step, part.job
    state, why = _judge(checked, said)
    kept, missing = ({}, None) if why else _hand_on(step, said, job)
    why = why or missing
    ran, unknown = state == RAN, state == UNKNOWN
    if ran and checked.tool == SAVE and isinstance(said.data, dict) and said.data.get("path"):
        part.place.name = str(said.data["path"])  # the gate follows a Save As only at the next change
    record.ended(
        step.number, step.name, ok=why is None, ran=ran, unknown=unknown, word=said.word,
        drawing=part.place.name, kept=kept,
    )  # fmt: skip
    if ran:
        part.last = step.number
    if ran and said.word == answers.DONE and checked.level in gate.WATCHED:
        part.did += 1
        part.changed += checked.level is not Risk.PUBLISH
    row: dict[str, Any] = {"step": step.number}
    if step.name or step.label:
        row["name"] = step.name or step.label
    row |= {"tool": checked.tool, "said": said.line or said.word}
    if full and why is None:  # the answer a job stopped at stands in stopped_at
        row["answer"] = said.data if isinstance(said.data, (dict, list)) else said.text
        if said.pictures:
            row["pictures_left_out"] = said.pictures
        if not room.take(row):
            row["answer"] = _cut(row["answer"])
            room.left = 0
    trouble = {} if full or why else _to_pass_on(said)
    if trouble:
        warning = {"step": step.number, **trouble}
        if not room.take(warning):
            warning, room.left = {"step": step.number, "warning": _cut(trouble)}, 0
        part.warnings.append(warning)
    part.rows.append(row)
    if why:
        part.unknown, part.refused = unknown, said.word == answers.REFUSED
        part.message = said.text if said.text.startswith("Error:") else why
        part.stopped = {"step": step.number, "name": step.name, "label": step.label, "tool": checked.tool,
                        "why": why, "did_its_work": None if unknown else ran, "answer": _cut(quiet(said.data) if said.data else said.text)}  # fmt: skip


def _cut(answer: Any) -> Any:
    """One step's answer or warning as it is when it is short, else its beginning as text."""
    if size_in_answer(answer, 2) <= MOST_OF_ONE:
        return answer
    text = answer if isinstance(answer, str) else json.dumps(answer, default=str)
    return f"{text[:MOST_OF_ONE]}... ({max(0, len(text) - MOST_OF_ONE)} more characters)"


# --- the answer -----------------------------------------------------------------------

UNDO = (
    "There is no single undo for a job: each step that changed the drawing is at least one undo step of its own, and "
    "autocad_undo_last takes back only the last of them. Save the drawing before a job, so it can be closed without "
    "saving."
)


def _reply(part: Part, record: Record, full: bool) -> tuple[str, bool]:
    """(the whole answer, whether the part went well)."""
    job, total = part.job, len(part.job.steps)
    ran = [row["step"] for row in part.rows if row["step"] <= part.last]
    out: dict[str, Any] = {
        "status": "stopped" if part.stopped else "paused" if part.paused else "finished",
        "job": job.name,
        "steps_in_job": total,
        "ran": {"first": ran[0], "last": ran[-1], "count": len(ran)} if ran else None,
    }
    steps_said = f"steps {ran[0]} to {ran[-1]}" if len(ran) > 1 else f"step {ran[0]}" if ran else "no step"
    if part.stopped:
        number, did = part.stopped["step"], part.stopped["did_its_work"]
        out["stopped_at"] = part.stopped
        if did is None:
            out["go_on"] = (
                f"Look at the drawing first: whether step {number} did its work is not known. When it did, start_at="
                f"{number + 1}; when it did not, start_at={number}."
            )
        elif did:
            out["go_on"] = (
                f"Step {number} did its work, and the answer is not what the job wants. When the drawing is right as it "
                f"is, start_at={number + 1}; to do the step again, take its work back first, then start_at={number}."
            )
        else:
            out["go_on"] = f"Put right what stopped step {number}, then start_at={number}."
        line = f"the job STOPPED at step {number} of {total}; {steps_said} ran."
        if part.unknown:
            word = answers.OUTCOME_UNKNOWN
        elif part.did:
            word, line = answers.DONE, f"only {steps_said} of {total}: the job STOPPED at step {number}."
        else:
            word = answers.REFUSED if part.refused else answers.NOTHING_CHANGED
    elif part.paused:
        out["next_step"] = part.last + 1
        out["go_on"] = f"The job is not finished: {part.paused}. Call autocad_play_steps again with start_at={part.last + 1}."
        word, line = answers.DONE, f"{steps_said} of {total} ran; the job is NOT finished, go on with start_at={part.last + 1}."
    else:
        word, line = answers.DONE, f"{steps_said} of {total} ran; the job is finished."
    if part.changed:
        out["undo"] = f"{part.changed} of these steps changed the drawing. {UNDO}"
    if part.warnings:
        out["warnings"] = part.warnings
    if out["status"] != "finished" and part.place.name.casefold() != part.place.checked.casefold():
        new = ntpath.basename(part.place.name)
        part.notes.append(f"The job saved this drawing under a new name, {new}: call autocad_status before the next part.")
    if not record.writes:
        part.notes.append("Heron could not write down how far this job got, so remember it here: no later part will know.")
    if part.notes:
        out["notes"] = part.notes
    out["steps"] = part.rows if full else _last_lines(part.rows, MOST_CHARS - ENVELOPE - size_in_answer(out))
    if len(out["steps"]) < len(part.rows):
        out["steps_left_out"] = f"The first {len(part.rows) - len(out['steps'])} steps of this part ran and are not listed."
    return answers.with_line(dumps(out), f"{word} - {line}"), not part.stopped


def _last_lines(rows: list[dict[str, Any]], most: int) -> list[dict[str, Any]]:
    """The newest steps, as many as there is room for."""
    room, kept = Room(most), []
    for row in reversed(rows[-MOST_LINES:]):
        if not room.take(row):
            break
        kept.append(row)
    return kept[::-1]


def _checked_reply(job: Job, steps: list[Checked], first: int) -> str:
    left = steps[first - 1 :]
    out: dict[str, Any] = {
        "status": "checked",
        "job": job.name,
        "drawing": job.drawing,
        "steps_in_job": len(steps),
        "would_play": {"first": first, "last": len(steps), "count": len(left)},
        "padlocks_needed": _padlocks(left),
        "undo": UNDO,
        "note": f"Checked with nothing sent: every tool and parameter is one Heron has. {sequence.NOT_CHECKED}",
    }
    line = f"{len(steps)} steps checked, none sent to AutoCAD."
    return answers.with_line(dumps({k: v for k, v in out.items() if v is not None}), f"{answers.NOTHING_CHANGED} - {line}")


def _path(text: str) -> Path:
    path = Path(os.path.expandvars(os.path.expanduser(text.strip().strip('"'))))
    if not path.is_absolute():
        raise AutocadError(f"Give the full path of the steps file or folder, such as C:\\Jobs\\plant-room.json; got '{text[:200]}'.")
    return path


@mcp.tool(name=SELF, **tool_meta("Play A Prepared Job From A File", destructive=True))
@calls_other_tools
async def autocad_play_steps(
    path: Annotated[
        str,
        Field(
            min_length=1,
            max_length=1000,
            description=(
                "Full path of the job: a .json file, or a folder whose own .json files are played in number order "
                "(2-doors before 10-walls). A file is a list of steps, one step, or "
                '{"name": "Plant room", "drawing": "M-101.dwg", "steps": [...]}. A step is\n'
                '{"name": "post", "tool": "autocad_draw_circle", "args": {"center": [0, 0], "radius": 50}, '
                '"expect": {"radius": 50}}\n'
                "'name' (to start at it, or to use its answer), 'label', 'note' and 'expect' are optional. 'expect' is "
                "fields of the answer with their values ({\"moved\": 3}), or a text the answer must hold. A later step "
                "takes a handle or number from a named one with {{post.handle}}, {{post.handles}} or {{post.handles.0}}."
            ),
        ),
    ],
    start_at: Annotated[
        str | int | None,
        Field(
            description="The step to start at, by name or number: where the last answer said to go on. Leave out for a "
            "job that has not been played in this drawing."
        ),
    ] = None,
    dry_run: Annotated[
        bool, Field(description="True: read the file and check every step, and send nothing. Works with AutoCAD closed.")
    ] = False,
    max_seconds: Annotated[
        int,
        Field(
            ge=LEAST_SECONDS,
            le=MOST_SECONDS,
            description="How long this part may run before it ends between two steps. The default suits a chat that "
            "gives a call one minute; a step that has begun is never cut off.",
        ),
    ] = DEFAULT_SECONDS,
    full_answers: Annotated[
        bool, Field(description="True: each step's whole answer too. The default is its one plain line, and every warning.")
    ] = False,
) -> str:
    """Play a prepared job from a file: hundreds of steps, each a real Heron call, checked before the first.

    Every step is checked first with nothing sent: unknown tools, unknown,
    missing or wrong parameters, AutoLISP that does not close its brackets.
    Then each step runs as a call of its own, with the padlock its own tool
    needs (Changes, Publish, Admin), as if the chat had called it. It stops at
    the first error, refusal, unknown outcome, or answer that is not what the
    step's 'expect' says, and tells which steps ran.

    The job is played in parts: when the answer says "paused", call again
    with the start_at it gives, until it says "finished". Call autocad_status on
    the drawing first. There is no single undo for a job, so have the modeller
    save the drawing before it.

    Args:
        path (str): the job's file or folder; see the field description.
        start_at (str | int): the step to go on from, by name or number.
        dry_run (bool): check everything, send nothing.
        max_seconds (int): how long one part may run, 5 to 600 (default 45).
        full_answers (bool): every step's whole answer, not only its line.

    Returns:
        str: JSON: {
          "status": "finished" | "paused" | "stopped" | "checked",
          "steps_in_job": int, "ran": {"first", "last", "count"} | null,
          "next_step": int, "go_on": "what to call next",
          "stopped_at": {"step", "name", "tool", "why", "did_its_work", "answer"},
          "warnings": [...], "undo": str, "steps": [{"step", "name", "tool", "said"}]
        }

    Examples:
        - Use when: "play the prepared job in this folder" / "run my 146 steps from the file".
        - Use when: "check this steps file before we draw it" - dry_run=true, AutoCAD may be closed.
        - Use when: a job stopped half-way and must go on from step 58 - start_at=58.
        - Don't use when: the steps are few and only draw or change (autocad_sequence: one call, no file), or it is
          one big batch of geometry (autocad_batch_draw).

    Error Handling:
        - Steps that cannot run as written: all named together, none sent.
        - A job already played in this drawing, or in one of another name, is not played again unless start_at says so.
        - A step whose outcome is not known is never sent again by itself: look at the drawing first.
        - A padlock that is off is said before the first step, when the plug-in can tell.
    """
    started = time.monotonic()
    part: Part | None = None
    drawing, message, ok, outcome = "", "", False, "refused"
    try:
        job = await asyncio.to_thread(steps_file.read, _path(path))
        steps = await asyncio.to_thread(check, job)
        if dry_run:
            reply = _checked_reply(job, steps, job.number_of(start_at) if start_at is not None else 1)
            ok, outcome = True, "dry_run"
            return reply
        if _playing.locked():
            raise AutocadError("A job is being played in this chat already. Let it end first. No step was sent.")
        async with _playing:
            drawing = _drawing_checked()
            record = await asyncio.to_thread(play_record.load, job.path)
            first = _where_to_start(job, start_at, record, drawing)
            _kept_before(job, first, record)
            notes: list[str] = []
            await _refuse_if_padlock_off(steps[first - 1 :], notes)
            if first > 1 and record.fingerprint not in (None, job.fingerprint):
                notes.append("The steps file has changed since the last part was played.")
            left = _left_behind(job, record, drawing) if first == 1 else None
            if left:
                notes.append(left)
            again = sorted(number for number in record.played if number >= first)
            if again and first > 1:
                notes.append(f"Steps {again[0]} to {again[-1]} had run before in this drawing, and this part sends them again.")
            outcome = "cancelled"
            record.start(job.name, job.fingerprint, drawing, afresh=first == 1)
            part = await _play(job, steps, first, record, max_seconds, full_answers)
            part.notes[:0] = notes
            reply, ok = _reply(part, record, full_answers)
            outcome, message = "done" if ok else "unknown" if part.unknown else "failed", part.message
            return reply
    except (AutocadError, StepsFileError) as exc:
        message = f"Error: {exc}"
        return answers.with_line(message, f"{answers.REFUSED} - the job was not started; no step was sent to AutoCAD.")
    finally:
        # A line of its own in the log, with only its own time: every step has a line already.
        own = started + (part.inside if part else 0.0)
        gate._record(SELF, risk_of(SELF), drawing, ok, outcome, own, message)
