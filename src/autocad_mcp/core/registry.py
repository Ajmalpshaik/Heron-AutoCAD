"""The shared MCPServer instance plus the plumbing every tool reuses.

Tool modules import ``mcp`` from here and register onto it with decorators, so
the server keeps one registry while the tools stay grouped by subject.
"""

from __future__ import annotations

import functools
import inspect
import json
import threading
from collections.abc import Callable
from enum import Enum
from typing import Annotated, Any

import pythoncom
from mcp.server.mcpserver import MCPServer
from mcp.types import ToolAnnotations
from pydantic import Field

from . import inputs, progress
from .connection import mark_writing
from .errors import AutocadError, com_message
from .risk import RISK, Risk

mcp = MCPServer(
    "autocad_mcp",
    title="Heron AI for AutoCAD",
    version="1.12.0",
    instructions=(
        "Controls the AutoCAD instance running on this machine through its COM "
        "Automation interface. Changes appear live in the user's open drawing.\n\n"
        "Call autocad_status first: coordinates are in the drawing's own units, "
        "and that tool reports whether the drawing is in millimetres, metres or "
        "inches. All angles in this server are DEGREES.\n\n"
        "COORDINATES ARE WORLD COORDINATES. autocad_status also reports the "
        "drawing's UCS and adds a 'ucs_advice' line when it is not the world "
        "one. If a UCS is set, the modeller's numbers are not world numbers: "
        "convert them with autocad_convert_points, or pass coords='ucs' on a "
        "tool that offers it (autocad_batch_draw does). Never ignore that "
        "advice — the geometry lands somewhere nobody meant.\n\n"
        "Entities are identified by their drawing 'handle', which every creation "
        "and query tool returns and every modify tool accepts.\n\n"
        "FINDING THE RIGHT TOOL. There are about 200. Ask "
        "autocad://tools/find/{phrase} in plain words - 'how many metres of "
        "DN50 pipe on this layer', 'does the ductwork clash with the steel' - "
        "and it answers with the tool, its padlock and why it matched. For the "
        "whole catalogue read autocad://tools: every tool grouped by the "
        "padlock it needs, with a one-line summary and 'Use when' lines in the "
        "words a draftsman would use. Neither needs AutoCAD, so both answer "
        "before anything is connected. "
        "Each tool's own 'Use when' and \"Don't use when\" lines name the "
        "better tool when there is one — follow them rather than forcing the "
        "first tool that looks close.\n\n"
        "Prefer the tool that does the whole job in one call: "
        "autocad_batch_draw over many single draws, autocad_make_shape over "
        "building a standard shape by hand, autocad_dimension_run over "
        "one dimension at a time, autocad_sequence to run a settled list of "
        "steps together (AutoLISP's progn). One drawing call is one undo step, "
        "a sequence or a played job one per step. For a long sequence or run, "
        "quiet=true answers with counts and handles only. A job of hundreds of steps "
        "prepared in a file is played by autocad_play_steps.\n\n"
        "EVERY CHANGE ANSWERS WITH ONE LINE FIRST: DONE, NOTHING CHANGED, REFUSED "
        "or OUTCOME UNKNOWN, from what the plug-in counted. Pass it on as it is. "
        "To try a change first, pass dry_run=true to any change tool: it runs, "
        "reports, and Heron goes back to its UNDO mark, so the drawing is left "
        "as it was. Saving, exporting, commands and AutoLISP refuse a dry run.\n\n"
        "If a tool reports AutoCAD is busy or mid-command, the user needs to "
        "press Esc in AutoCAD — no retry will clear it.\n\n"
        "This is Heron AI for AutoCAD. Nothing reaches AutoCAD until the user "
        "presses the Heron button on the Heron tab (or types HERON), and the "
        "padlocks there decide what is allowed: Changes for drawing and "
        "modifying, Publish for saving and exporting, Admin for commands and "
        "AutoLISP. When a tool is refused, pass the refusal on in plain words; "
        "never try to get round it. If Heron itself seems broken (not connected, "
        "an old plug-in, an update not taking), read autocad://diagnose: it says "
        "what to fix, without AutoCAD. For one job that is refused or seems "
        "impossible, autocad_why says the real reason and what the modeller "
        "does about it; autocad_gaps sums up what failed and what was slow in "
        "recent days. Both answer with AutoCAD closed. "
        "Call autocad_preview to look at what you "
        "drew before saying it is done.\n\n"
        "REMEMBER AND CHECK. autocad_status gives 'project_notes': the modeller's "
        "own answers for this project (scale, standard, text heights). Use them; "
        "ask only what is missing, and keep each new answer with "
        "autocad_project_notes - only what the modeller said, never a guess. "
        "Before an issue, offer autocad_checklist(action='run', name='before "
        "issue') and say its coverage line with the verdict. PASS means the "
        "checked value is met against the source named; never say a drawing "
        "complies with a code or standard. autocad_activity lists what Heron did in this chat; "
        "autocad_undo_last takes back Heron's own last change when nothing else "
        "changed since.\n\n"
        "DRAFTING RULES (draw like a senior draftsman; the user's own standard):\n"
        "1. Units first: autocad_status on every drawing before drawing in it. "
        "Draw in the user's open drawing unless they ask for a new one.\n"
        "2. Every separate part (fitting, elbow, valve, clamp, plate, anchor, support "
        "piece, equipment) becomes a named block with autocad_make_block; reuse it with "
        "autocad_insert_block. Pipes, ducts and runs may stay lines/polylines.\n"
        "3. Every label uses autocad_add_label: the user's TLD style (MTEXT + leader "
        "ending under the text, shape L or angled) or kind='mleader'. Never fake a "
        "leader with a line and a text. For more than two labels use autocad_batch_labels: "
        "the whole column in one call, with arrow_scale set to the view's scale.\n"
        "4. Labels sit in a tidy column beside the detail, evenly spaced, in the same "
        "order as the parts they point at, with short leaders and no leader crossing "
        "another; text_align='right' for a column on the left.\n"
        "5. Dimensions grouped on one side, whole numbers (text_override when needed); "
        "set DIMSCALE to the drawing scale first.\n"
        "6. Views aligned: plan under the elevation on the same centre line; each view "
        "titled, underlined, with a smaller 'SCALE 1:n' line; notes aligned to the top.\n"
        "7. Proper layers per discipline; text heights as paper size x scale.\n"
        "8. Check autocad_preview: fix any overlap or crossing before saying it is done. "
        "The draw_detail prompt has the full checklist.\n\n"
        "SHEET RULES (docs/09):\n"
        "9. Set the drawing up before drawing in it: autocad_drawing_setup with the "
        "units and the scale. The scale sets DIMSCALE, LTSCALE and the annotation "
        "scale together, and paper_text_height gives the model text height.\n"
        "10. Sheets: autocad_create_layout, then autocad_place_title_block (all_layouts "
        "and per_layout_attributes do a whole set), then autocad_add_viewport. All of it "
        "in one autocad_sequence where it belongs together.\n"
        "11. Every viewport gets a real scale and stays locked (the default). A plan on "
        "a rotated grid gets align_to_ucs=true so it reads upright on the sheet.\n"
        "12. Name an area once with autocad_save_view, then use that view_name for the "
        "viewport and for autocad_export(area='view') — one location, not two guesses.\n"
        "13. An import is not a drawing: autocad_remap_layers, then autocad_tidy_entities "
        "(both show a dry run first), then autocad_check_standards to prove it.\n\n"
        "GEOMETRY, ANNOTATION AND 3D (docs/10):\n"
        "14. Never build a named shape out of lines. autocad_make_shape draws 24 of "
        "them from their dimensions - slot, rounded_rectangle, hexagon, flange, "
        "steel_section, elbow, duct_transition, stair, ladder, truss, grating, gear, "
        "cone_development (a reducer's flat pattern), and the furniture (detail_bubble, "
        "section_mark, north_arrow, scale_bar, level_mark, revision_tag). dry_run shows "
        "the geometry first.\n"
        "15. An arc belongs to its object: a slot, a rounded corner or an elbow is one "
        "polyline with bulges, never loose arcs. autocad_batch_draw takes bulges.\n"
        "16. Dimension the run, not the dimension: autocad_dimension_run does a chain, "
        "a baseline set or ordinates in one call, in order, at one offset, with the "
        "overall above. autocad_add_centre_marks puts the cross on every circle.\n"
        "17. One note with several arrows is one autocad_add_multileader. A schedule is "
        "an autocad_add_table, not a grid of loose text. A revision is an "
        "autocad_add_revision_cloud round the object.\n"
        "18. In 3D: draw the section, then autocad_extrude_profile it (extrude or "
        "revolve), then autocad_solid_boolean the holes out, then "
        "autocad_solid_properties for the volume. autocad_add_solid places a primitive "
        "by the centre of its BASE. Before saying a 3D job is done, "
        "autocad_set_3d_view(direction='sw_iso', visual_style='hidden') then "
        "autocad_preview."
    ),
)


# A parameter the tool does not have is refused, never dropped (D-161).
inputs.install(mcp)
# Every call's context is kept, so the gate can send "still working" notes.
progress.install(mcp)


def tool_meta(
    title: str,
    *,
    read_only: bool = False,
    destructive: bool = False,
    idempotent: bool = False,
    open_world: bool = False,
) -> dict[str, Any]:
    """Build the title and annotations kwargs for ``@mcp.tool``.

    Keeping this in one place means every tool declares its hints the same way,
    and the SDK's annotation type is named once rather than 49 times.
    """
    return {
        "title": title,
        "annotations": ToolAnnotations(
            read_only_hint=read_only,
            destructive_hint=destructive,
            idempotent_hint=idempotent,
            open_world_hint=open_world,
        ),
    }


# AutoCAD Color Index values that have common names.
ACI_COLORS = {
    "byblock": 0,
    "red": 1,
    "yellow": 2,
    "green": 3,
    "cyan": 4,
    "blue": 5,
    "magenta": 6,
    "white": 7,
    "black": 7,
    "grey": 8,
    "gray": 8,
    "bylayer": 256,
}


class ResponseFormat(str, Enum):
    """Output format for tools that can render either way."""

    MARKDOWN = "markdown"
    JSON = "json"


def to_aci(color: str | int | None) -> int | None:
    """Resolve a colour name or an AutoCAD Color Index number to an ACI int.

    Agents phrase colours both ways; rejecting one of them only produces a
    retry loop, so both are accepted here. Some clients send a number as a
    JSON-quoted string ('"7"'), so stray quotes around the value are removed.
    """
    if color is None or color == "":
        return None
    if isinstance(color, int) and not isinstance(color, bool):
        value = color
    else:
        text = str(color).strip().strip("\"'").strip().lower()
        if not text:
            return None
        if text in ACI_COLORS:
            return ACI_COLORS[text]
        try:
            value = int(text)
        except ValueError:
            raise AutocadError(
                f"'{color}' is not a colour this server understands. Use an "
                "AutoCAD Color Index number from 0-256, or one of: "
                + ", ".join(sorted(set(ACI_COLORS)))
                + "."
            ) from None
    if not 0 <= value <= 256:
        raise AutocadError(
            f"AutoCAD Color Index must be between 0 and 256, got {value}. "
            "256 means ByLayer, 0 means ByBlock."
        )
    return value


def dumps(payload: Any) -> str:
    """Serialize a tool result as JSON."""
    return json.dumps(payload, indent=2, default=str)


# The dry run the gate gives a tool that has none of its own (D-63).
DRY_RUN_FIELD = Field(
    description=(
        "True: run it for real inside Heron's UNDO mark, report what it did, then go back to the "
        "mark, so the drawing is left exactly as it was. Only a Changes tool can; a save, an export, "
        "a command or AutoLISP is refused, since a file written or a command run cannot be taken back."
    )
)
GATE_DRY_RUN = "gate"  # the wrapper's heron_dry_run when the gate gives the dry run


def _gate_dry_run(func: Callable) -> inspect.Signature | None:
    """The tool's signature with dry_run added, when the gate should give it one; else None.

    A tool that already takes dry_run keeps its own meaning (a preview that
    writes nothing). Reads and views change nothing, so they get none. Every
    Change, Publish and Admin tool without one gets it; on Publish and Admin it
    is refused, rather than silently ignored and the job run for real.
    """
    level = RISK.get(func.__name__)
    if level not in (Risk.CHANGE, Risk.PUBLISH, Risk.ADMIN):
        return None
    try:
        signature = inspect.signature(func, eval_str=True)
    except (NameError, TypeError):  # pragma: no cover - check_structure.py and the tests catch it
        return None
    if "dry_run" in signature.parameters or any(
        p.kind in (p.VAR_POSITIONAL, p.VAR_KEYWORD) for p in signature.parameters.values()
    ):
        return None
    extra = inspect.Parameter(
        "dry_run", inspect.Parameter.KEYWORD_ONLY, default=False, annotation=Annotated[bool, DRY_RUN_FIELD]
    )
    return signature.replace(parameters=[*signature.parameters.values(), extra])


def _arguments(signature: inspect.Signature, args: tuple, kwargs: dict[str, Any]) -> dict[str, Any]:
    """A call's arguments by name, with the defaults it left out: what the gate reads (D-140)."""
    try:
        bound = signature.bind_partial(*args, **kwargs)
    except TypeError:  # the tool itself says what is wrong with the call
        return dict(kwargs)
    bound.apply_defaults()
    return dict(bound.arguments)


def tool_errors(func: Callable) -> Callable:
    """Turn COM and connection failures into actionable text.

    Every tool wears this, so a busy AutoCAD, a closed drawing or a stale
    handle reads as an instruction to the agent rather than a traceback.
    It also gives a change tool without a dry run of its own the gate's one
    (D-63): the extra argument goes to the gate, never to the tool.
    """
    given = _gate_dry_run(func)
    own = inspect.signature(func)

    @functools.wraps(func)
    async def wrapper(*args: Any, **kwargs: Any) -> str:
        # Every call goes through the Heron gate: connection, padlocks,
        # wrong-drawing guard, Keep or Discard, audit (core/gate.py).
        from .gate import guarded

        rehearse = bool(kwargs.pop("dry_run", False)) if given is not None else False
        return await guarded(
            func.__name__, lambda: _run(*args, **kwargs), dry_run=rehearse, args=_arguments(own, args, kwargs)
        )

    if given is not None:
        wrapper.__signature__ = given  # type: ignore[attr-defined]
        wrapper.__annotations__ = {**getattr(func, "__annotations__", {}), "dry_run": given.parameters["dry_run"].annotation}
        wrapper.heron_dry_run = GATE_DRY_RUN  # type: ignore[attr-defined]

    async def _run(*args: Any, **kwargs: Any) -> str:
        return await _plainly(func, *args, **kwargs)

    return wrapper


async def _plainly(func: Callable, *args: Any, **kwargs: Any) -> Any:
    """Run a tool's body; whatever goes wrong comes back as a sentence, never a traceback."""
    try:
        return await func(*args, **kwargs)
    except AutocadError as exc:
        return f"Error: {exc}"
    except pythoncom.com_error as exc:
        return (
            f"Error: AutoCAD rejected the operation — {com_message(exc)}. "
            "Check that the drawing is not read-only, the target layer is "
            "not locked or frozen, and no command is waiting for input."
        )
    except (ValueError, TypeError) as exc:
        return f"Error: Invalid input — {exc}"
    except Exception as exc:  # noqa: BLE001 - last resort, still actionable
        return f"Error: Unexpected {type(exc).__name__} — {exc}"


def calls_other_tools(func: Callable) -> Callable:
    """In place of tool_errors, for the one tool that only calls other tools (autocad_play_steps, D-176).

    It does not go through the gate itself: the gate takes one call at a time,
    so a call that held it could never send its own steps through it. Each of
    those is a whole call of its own, with its own padlock, check and audit
    line. A tool that wears this must never touch AutoCAD in its own body.
    """

    @functools.wraps(func)
    async def wrapper(*args: Any, **kwargs: Any) -> Any:
        return await _plainly(func, *args, **kwargs)

    wrapper.heron_calls_other_tools = True  # type: ignore[attr-defined]
    return wrapper


class undo_mark:
    """Group everything a write tool does into one AutoCAD undo step.

    Without this, each primitive lands as its own undo record and the user has
    to press Ctrl+Z once per entity to back out a single tool call.

    A mark inside another one on the same drawing joins it: AutoCAD ends the
    outer group when an inner one is opened, and what came after was a step of
    its own (measured in AutoCAD 2027, #476).
    """

    _open = threading.local()  # .docs: the drawings with a group open on this thread, outermost first

    def __init__(self, doc: Any, writes: bool = True) -> None:
        self.doc = doc
        self.opened = False
        self.writes = writes  # False: only the group, opened before the first write; the work marks that itself

    def __enter__(self) -> Any:
        # From here on the drawing may change, so a busy signal must not
        # re-run the work (see connection._with_retry).
        if self.writes:
            mark_writing()
        docs = self._open.__dict__.setdefault("docs", [])
        if any(doc is self.doc for doc in docs):
            return self.doc
        try:
            self.doc.StartUndoMark()
        except BaseException:  # noqa: BLE001 - grouping is a nicety, not a gate
            return self.doc  # not open, so a mark inside this one opens its own
        docs.append(self.doc)
        self.opened = True
        return self.doc

    def __exit__(self, *exc_info: Any) -> None:
        if not self.opened:
            return
        self._open.docs.pop()
        try:
            self.doc.EndUndoMark()
        except BaseException:  # noqa: BLE001
            pass
