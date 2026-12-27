"""The Heron gate every tool call passes through.

Order for one call:

1. Look at AutoCAD (which process, which drawing). Nothing is changed.
2. Wrong-drawing guard: a change to a drawing other than the one Heron last
   looked at (with autocad_status, or by switching) is refused. The plug-in's
   document events say what happened since (#48): the drawing closed and
   opened again, or AutoCAD restarted, is refused too; a Save As is followed.
   A read goes to the drawing in front, but a read step of a played job is held
   to the job's drawing in the same way (``held_to``).
3. Ask the plug-in to ``begin``: it checks connection, the chat's turn and
   the padlock this tool's level needs, raises the banner, and says whether
   it will ask Keep or Discard afterwards.
4. If it will ask, put an UNDO mark down first, so Discard can go back to
   exactly here: the job, the zoom to it, layers a batch made, all of it.
   A tool that replaces objects (join, explode, trim, break, a solid boolean,
   an associative array, a block made in place, regions with their outlines
   erased), or a sequence with one among its steps, always gets the mark, and
   is refused when it cannot: its erase question undoes the whole job back to
   it (D-136, D-140).
5. Run the tool.
6. If the call really wrote and the plug-in asks, Discard means UNDO Back to
   the mark, then check the new objects are gone before saying so.
7. ``end`` and the audit line, whatever happened, cancellation included.

A chat can stop a call at any moment (Esc, Stop, a host's time-out), and the
library then cancels every wait, in a ``finally`` too. So from 3 to 7 only the
tool's own work can be stopped (D-184): everything else runs inside a shield.
Work that has begun to write is finished, what the modeller answers is done,
and ``end`` is always sent. Only when the chat's program has closed too does
the shield open, after GONE_WAIT seconds, so the server closes with it.

Calls run one at a time (one banner, one COM worker). Pipe calls run off the
event loop, so a slow plug-in never stalls the server.
"""

from __future__ import annotations

import asyncio
import json
import math
import time
from collections import deque
from collections.abc import Awaitable, Callable, Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass, field
from typing import Any

import anyio
import anyio.lowlevel

from .. import __version__
from . import (
    answers,
    audit,
    companion,
    connection,
    diagnose,
    progress,
    project_notes,
    releases,
    sessions,
    undo_trace,
)
from . import bridge as bridge_module
from .bridge import (
    NO_ANSWER,
    NOT_CONNECTED,
    NOTHING_SENT,
    Bridge,
    BridgeRefused,
    acad_pid,
    bridge_enabled,
)
from .connection import get_app, run
from .drawing_events import Mark, Verdict, front_moved, judge, not_opened_here, short
from .errors import AutocadError, com_message, is_retryable, raise_if_busy
from .own_thread import own_thread
from .risk import Risk, risk_of

DISCARDED = "Discarded: nothing was kept."
STATUS_TOOL = "autocad_status"
# Says which AutoCAD to work in: needs no drawing, and no plug-in job (D-49).
SESSION_TOOLS = {"autocad_use_autocad"}
# Read only Heron's own files (the tool index, the audit log, the install), or a
# DXF / DWG file on disk (D-92), or keep the office layer standard in Heron's own
# folder (D-120), never AutoCAD: they must answer exactly when AutoCAD is closed
# or not connected (D-67).
NO_AUTOCAD_TOOLS = {"autocad_why", "autocad_gaps", "autocad_read_file", "autocad_layer_standard"}
# The calls that tell Heron a drawing's units. Nothing is changed in a drawing
# until one of them has run on it (Ajmal, 2026-10-26: "the first time in a
# drawing, you have to understand the unit").
_CHECKS_DRAWING = {STATUS_TOOL, "autocad_create_drawing"}
# Counts as a check too, but only when the plug-in's events prove that Heron itself opened the
# drawing in front now (#309, D-175): see _opened_checked. Never the switch tool: it brings a drawing
# forward that the modeller opened, and gives no units.
OPEN_TOOL = "autocad_open_drawing"
# These bring another drawing to the front themselves, so none is held to the one that was there (D-197).
LEAVES_DRAWING = {OPEN_TOOL, "autocad_create_drawing", "autocad_switch_drawing", "autocad_check_folder"}
OPEN_CHECKED = (
    "Heron opened this drawing and read its units, so autocad_status is not needed before the first change. It is needed "
    "again when the drawing is closed and opened again, or another one comes to the front."
)
OPEN_NOT_CHECKED = "Call autocad_status before the first change in this drawing: {why}."
BRIDGE_OFF = (
    "Heron's plug-in checks are switched off for this server (--no-bridge, "
    "developer use): no padlocks, banner or Keep or Discard apply."
)
DIAGNOSE_HINT = "Read the resource autocad://diagnose: it checks the install, the connection and the versions."
# The plug-in refused a job, and Heron is connected there: what autocad_status says of it, by the plug-in's word.
CONNECTED_ALL_THE_SAME = {"InUse": "in_use_by_another_chat", "Busy": "busy_with_an_earlier_job"}
ERASE_QUESTION_NAME = "Ask before keeping erased objects"
ERASE_WAITING = "Waiting for the answer in AutoCAD: {count} object(s) were erased while the job ran, keep them erased? ({seconds} s so far)."
# Jobs whose real effect the plug-in counts (D-50).
WATCHED = (Risk.CHANGE, Risk.ADMIN, Risk.PUBLISH)
KEEP_WAITING = "Waiting for the answer in AutoCAD: keep or discard '{what}'? ({seconds} s so far)."
# A dry run runs the job for real inside Heron's UNDO mark, then goes back to it (D-63).
NO_DRY_RUN = (
    "A dry run is not possible for {what}: it {why}, which going back to an UNDO mark cannot take "
    "back. Call it without dry_run when the modeller is sure. Nothing was sent to AutoCAD."
)
DRY_RUN_NEEDS_UNDO = (
    "A dry run needs UNDO on in this drawing (UNDOCTL) and AutoCAD at its Command: prompt, so Heron "
    "can put a mark down and go back to it afterwards. Nothing was run. Press Esc in AutoCAD, turn "
    "UNDO on (UNDO > All) if it is off, or call it without dry_run."
)
DRY_RUN_HANDLES = "A dry run: the handles above were taken back with it and no longer exist."
BACK_UNKNOWN = (
    "Outcome unknown: AutoCAD went busy as UNDO Back was sent, so the drawing may or may not be back at "
    "Heron's mark. Heron did not send it again: a second Back would go past the mark, into earlier work."
)
COULD_NOT_ASK = "Heron could not ask whether to keep this change, so it was kept."
# A call its chat stopped (D-184). How often the gate looks whether the chat's program is still there, how long
# what is going on may still take once it is not, and how often the plug-in hears that a long job goes on.
LOOK_EVERY = 0.25
GONE_WAIT = 1.5
STILL_EVERY = 240.0
CLOSING_WAIT = 10.0  # how long the next call waits for the stopped one before it says why
STILL_CLOSING = (
    "This chat stopped an earlier call, '{what}', and Heron is still finishing it in AutoCAD: {how}. Then try again. "
    + NOTHING_SENT
)
# For the log and the activity list: how far a stopped call had come.
STOPPED_BEFORE = "the chat stopped it before anything was written"
STOPPED_WORKING = "the chat stopped it after it began to write; what had begun was finished"
STOPPED_ASKED = "the chat had stopped it, but Heron's question was open in AutoCAD, and the answer was still done"
STOPPED_LATE = "the chat stopped it when its work was already done"
STOPPED_GONE = "the chat's program closed before it was finished, so Heron cannot say how it ended"

_lock = asyncio.Lock()
# What Heron did in this chat, for autocad_activity, and its last change for autocad_undo_last (D-54).
_activity: deque[dict[str, Any]] = deque(maxlen=50)
_last_change: dict[str, Any] | None = None
# Why there is no last change to undo, for the refusal: the one reason, never a list of them (#327).
NO_CHANGE_YET = "it has made none yet, or none since its server started"
_no_undo: str = NO_CHANGE_YET
MOST_HANDLES = 200
# Undoes Heron's own last change: no UNDO mark, no Keep or Discard, no erase question about it.
UNDOES = {"autocad_undo_last"}
# Replace objects: they write the new shape, then erase the old one (D-136, #208). Bringing back
# only the erased object would leave the old and the new shape on top of each other, so their
# erase question is "Keep the change, or undo the whole change?", and anything but a clear keep
# goes back to Heron's UNDO mark. So they always get a mark first, Ask to Keep on or off.
REPLACES = {
    "autocad_join_curves", "autocad_explode", "autocad_trim_extend", "autocad_break_curve",
    # The same shape (D-140, #255): the first solid already holds the union or the cut when the
    # others are erased; the array already holds copies of the objects it takes in.
    "autocad_solid_boolean", "autocad_associative_array",
}  # fmt: skip
# Replace objects only with some arguments (D-140): a block put in place of its objects, regions
# made with their outlines erased. Each is given the call's arguments with their defaults.
REPLACES_WHEN: dict[str, Callable[[dict[str, Any]], bool]] = {
    "autocad_make_block": lambda args: not args.get("keep_originals", False),
    "autocad_add_region": lambda args: bool(args.get("erase_outlines", False)),
}
# Run other tools as steps, inside this one job (D-140): for each, the steps a call will run, as
# (tool, arguments with their defaults). The tool registers it (tools/sequence.py, saved_commands.py).
STEPS_OF: dict[str, Callable[[dict[str, Any]], list[tuple[str, dict[str, Any]]]]] = {}
REPLACE_NEEDS_UNDO = (
    "{what} replaces objects: it writes the new shape, then erases the old one. Heron puts an UNDO "
    "mark down first, so that 'Undo the whole change' can put the drawing back exactly as it was, "
    "and here it could not: {why}. Nothing was sent to AutoCAD. {fix}, then try again."
)
WHOLE_UNDONE = (
    "Undone: {why}, so Heron undid the whole change. The drawing is back exactly as it was before "
    "'{what}': the new shape is gone and what it replaced is back. Nothing was kept."
)
_last_drawing: str | None = None
# Where the plug-in's drawing log stood when Heron checked _last_drawing (#48), or None.
_checked_mark: Mark | None = None
_current: Job | None = None  # the job whose tool is running right now
# Why the last _mark() put no mark down, for the words of a Discard that cannot run (#206).
NO_MARK_UNDO_OFF = "undo_off"
NO_MARK_IN_COMMAND = "in_command"
NO_MARK_UNREAD = "unread"
_no_mark: str = ""
# The drawing Heron's UNDO mark is in: (its window's number, its full path or name), or None when it
# could not be told. Every drawing uses the same handles, so going back, and the look after it, must be there (#369).
_marked_in: tuple[int, str] | None = None
_open_drawings: int | None = None  # how many drawings were open at the last look


# Looks that left no undo step in AutoCAD 2027 with a plug-in since D-189, each measured (2026-12-27, D-191), unless
# the job selected over COM. autocad_preview leaves two; a tool that is not named here is taken to leave some.
LOOKS_WITHOUT_STEP = frozenset(
    "autocad_" + name
    for name in (
        "status list_entities find_text get_entity list_layers list_lights list_blocks count_blocks get_extents "
        "list_layouts list_styles list_materials list_views list_groups total_length drawing_report "
        "get_variable get_ucs measure list_drawings list_annotation_scales count_text get_geo_location xref_tree "
        "get_selection extract_attributes"
    ).split()
)


@dataclass
class Job:
    tool: str
    risk: Risk
    title: str
    drawing: str
    bridge: Bridge | None
    id: str | None
    ask_to_keep: bool
    started: float
    call: Any = None  # the _Call it belongs to
    sees_all: bool = False  # this plug-in also sees layers, styles, settings and commands that are not Heron's
    selections: int = field(default_factory=connection.selections)  # made over COM before this job


class _Call:
    """One tool call at the gate, and its chat: did it stop the call, and is its program still there (D-184)?"""

    def __init__(self, scope: anyio.CancelScope, title: str) -> None:
        self._scope = scope
        self.title = title
        self.asking = self.asked = False  # a question is open in AutoCAD now; there was one
        self.left = False  # the chat's program has gone, and what was going on is left
        self._may_leave = False

    def hold(self) -> None:
        """From here on a stop waits: it is seen with ``stopped``, and interrupts nothing."""
        self._scope.shield = True

    def let_go(self) -> None:
        """From here on a stop interrupts, as for any call."""
        self._scope.shield = False

    def begun(self) -> None:
        """From here on the end is sent whatever happens, so with the chat's program gone the rest may be left."""
        self._may_leave = True

    def finish(self) -> None:
        """The end and the log, a few seconds at most: nothing interrupts these any more."""
        self._may_leave = False
        self.hold()

    def stopped(self) -> bool:
        """The chat has stopped this call. Asked without waiting, in the call's own task."""
        held = self._scope.shield
        self._scope.shield = False
        try:
            return anyio.current_effective_deadline() == -math.inf
        finally:
            self._scope.shield = held

    async def watch(self) -> None:
        """Beside the call: see a stop while a question is open, and open the shield when the chat's program has gone."""
        since: float | None = None
        while True:
            await asyncio.sleep(LOOK_EVERY)
            if self._scope.shield and progress.stopped_by_chat():
                _finishing(self)
            if not progress.client_gone():
                continue
            since = since if since is not None else time.monotonic()
            if self._scope.shield and self._may_leave and time.monotonic() - since >= GONE_WAIT:
                self.left = True
                self.let_go()
                return


# The call its chat stopped and Heron is still finishing. The next call says so instead of waiting for minutes.
_closing: _Call | None = None
_waiting: set[anyio.CancelScope] = set()  # the calls that wait for their turn


def _finishing(call: _Call | None) -> None:
    """That call was stopped and is still being finished; None: it is over. The calls behind it wait so long and no longer."""
    global _closing
    if call is _closing:
        return
    _closing = call
    until = math.inf if call is None else anyio.current_time() + CLOSING_WAIT
    for scope in _waiting:
        scope.deadline = until


async def _turn() -> _Call | None:
    """Wait for this call's turn at the gate, in the order the calls came. None: ``_lock`` is held.

    Otherwise the stopped call that Heron was still finishing CLOSING_WAIT after it was stopped, or after this
    call came: a question may be open for minutes (D-184). It may be stopped while this one already waits (#419).
    """
    while True:
        with anyio.CancelScope() as scope:
            if _closing is not None:
                scope.deadline = anyio.current_time() + CLOSING_WAIT
            _waiting.add(scope)
            try:
                await _lock.acquire()
                return None
            finally:
                _waiting.discard(scope)
        if _closing is not None:
            return _closing


# --- for the player of long jobs (tools/play_steps.py), which works beside the gate and sends each step through it -----


async def let_waiting_calls_through() -> str:
    """Return when no other call of this chat holds the gate or waits for it.

    The gate takes calls in the order they came, so one that was waiting would run between the player's look at
    the drawing and its step, and could check another drawing there. Not "" when one the chat stopped is still
    being finished, perhaps with a question open in AutoCAD: the gate's own sentence, after its own ten seconds.
    """
    turn = _lock
    while turn.locked() or getattr(turn, "_waiters", None):
        earlier = await _turn()
        if earlier is not None:
            return _still_closing(earlier)
        turn.release()
        await asyncio.sleep(0)  # a waiter that was stopped leaves the queue only when it gets a turn on the loop
    return ""


# The names of the drawing a played job is in, while one of its steps is at the gate; () for every other call.
_job_drawing: ContextVar[tuple[str, ...]] = ContextVar("heron_job_drawing", default=())


@contextmanager
def held_to(*names: str) -> Iterator[None]:
    """The one call made inside this is held to the drawing of these names when it only reads or looks, too (#421).

    A change always is. A read answers from the drawing in front, which a chat may want; a step of a job may not:
    its handles go to a later step, and the same handles are other objects in the job's own drawing.
    """
    token = _job_drawing.set(tuple(name.casefold() for name in names))
    try:
        yield
    finally:
        _job_drawing.reset(token)


def checked_mark() -> Mark | None:
    """Where the plug-in's drawing log stood when Heron checked the drawing it now holds this chat to, or None (#48)."""
    return _checked_mark


def write_down(tool: str, drawing: str, ok: bool, outcome: str, started: float, message: str = "") -> None:
    """The audit line of a tool that does not go through the gate itself. ``message``: as for ``_record``."""
    _record(tool, risk_of(tool), drawing, ok, outcome, started, message)


def quiet_sender() -> Callable[[list[str]], bool] | None:
    """While a job runs with the plug-in: a way to send drawing input with echo off.

    None outside a job or with the bridge off. The plug-in itself only accepts
    the lines inside this chat's running change job.
    """
    job = _current
    if job is None or job.bridge is None or job.id is None:
        return None
    return lambda lines: job.bridge.send_quiet(job.id, lines)


def job_with_plugin() -> tuple[Any, str] | None:
    """(the bridge, the job's number) of the job running now, for the guard beside a typed command (D-210); else None."""
    job = _current
    if job is None or job.bridge is None or job.id is None:
        return None
    return job.bridge, job.id


def quiet_limit() -> int | None:
    """While a job runs with the plug-in: the longest line its quiet input types (#45), or None.

    None outside a job, with the bridge off, or from a plug-in that does not
    say: the batch then keeps the pieces measured for COM. Asks the plug-in
    (one ping), so call it from the COM worker, not the event loop.
    """
    job = _current
    if job is None or job.bridge is None or job.id is None:
        return None
    ask = getattr(job.bridge, "quiet_limit", None)
    return ask() if ask else None


def plugin_runner() -> Callable[..., dict[str, Any]] | None:
    """While a job runs with the plug-in: a way to have it do one of its own operations.

    For what COM has no call for (D-40). None outside a job or with the bridge
    off. The plug-in itself only runs an operation inside this chat's running
    job, and only one the job's level covers.
    """
    job = _current
    if job is None or job.bridge is None or job.id is None:
        return None

    def runner(operation: str, args: dict[str, Any], timeout: float | None = None) -> dict[str, Any]:
        if timeout is None:
            return job.bridge.run(job.id, operation, args)
        return job.bridge.run(job.id, operation, args, timeout)

    return runner


def plugin_version() -> str | None:
    """The version of the plug-in in this running job, from its address file; None if not known.

    For a tool that has a faster way through a newer plug-in and keeps COM
    for an older one (D-114).
    """
    job = _current
    if job is None or job.bridge is None or job.id is None:
        return None
    version = (job.bridge.find() or {}).get("addinVersion")
    return str(version) if version else None


def dialog_expecter() -> Callable[[str, str], str | None] | None:
    """While a job runs with the plug-in: a way to name one button for one box it expects (#101).

    The callable returns None when the plug-in took it, else why not. None
    outside a job or with the bridge off. The plug-in itself takes it only from
    an Admin job of this chat, once.
    """
    job = _current
    if job is None or job.bridge is None or job.id is None:
        return None
    return lambda title, button: job.bridge.expect_dialog(job.id, title, button)


def boxes_so_far() -> list[dict[str, Any]]:
    """The boxes AutoCAD opened during this running job that Heron closed without a yes (#334).

    For a tool whose own answer must not read as a clean success then; every
    answer gets ``heron_dialogs`` afterwards anyway. Empty outside a job, with
    the bridge off, or when none was asked about. One pipe call; never raises.
    """
    job = _current
    if job is None or job.bridge is None or job.id is None:
        return []
    return [box for box in job.bridge.dialogs(job.id) if not box.get("asked")]


def stopped_by_modeller() -> bool:
    """True when the modeller pressed HERONSTOP during this job (D-51). Any thread.

    Long tools ask between their steps; the plug-in itself refuses every
    request of a stopped job, so a tool that never asks still stops at its
    next request to the plug-in.
    """
    job = _current
    if job is None or job.bridge is None or job.id is None:
        return False
    return job.bridge.stopped()


def front_changed_in_job() -> tuple[str, str] | None:
    """(the job's drawing, the drawing in front now) when another came to the front during this job (#165).

    For long tools, between their steps: from the plug-in's drawing events
    since begin. None when nothing moved, outside a job, or when the plug-in
    cannot tell (an older one). Any thread; one pipe call.
    """
    job = _current
    if job is None or job.bridge is None or job.id is None:
        return None
    seq = getattr(job.bridge, "drawing_seq_at_begin", None)
    ask = getattr(job.bridge, "drawing_events", None)
    if seq is None or ask is None:
        return None
    front = front_moved(job.drawing, ask(seq))
    return None if front is None else (job.drawing, front)


def reset(looked_at: str | None = None, mark: Mark | None = None) -> None:
    """Forget which drawing Heron checked (tests, and a fresh server start).

    The reason the last ``_mark()`` gave for no mark is forgotten too: it
    belongs to one job, and a stale "AutoCAD was in a command" must never be
    the reason a later Discard gives (#254).
    """
    global _last_drawing, _checked_mark, _no_mark, _marked_in, _open_drawings
    _marked_in = _open_drawings = None
    _last_drawing = looked_at
    _checked_mark = mark
    _no_mark = ""


async def _since_checked(pid: int | None, drawing: str) -> Verdict:
    """What the plug-in's document events say happened since Heron checked its drawing (#48).

    When nothing spoke against it, the mark moves up to what was judged, so a
    long session never lets the events since the check drop off unread.
    """
    global _checked_mark
    mark = _checked_mark
    if mark is None or pid is None or _last_drawing is None or not bridge_enabled():
        return Verdict()
    ask = getattr(Bridge(pid), "drawing_events", None)
    history = await asyncio.to_thread(ask, mark.seq) if ask else None
    seen = judge(_last_drawing, drawing, mark, pid, history)
    if seen.refusal is None and seen.seen is not None and seen.seen > mark.seq:
        _checked_mark = Mark(mark.pid, mark.epoch, seen.seen)
    return seen


async def _mark_now(job: Job | None, pid: int | None) -> Mark | None:
    """Where the plug-in's drawing log stands now, for the drawing just checked (#48)."""
    if job is None or job.bridge is None or pid is None:
        return None
    ask = getattr(job.bridge, "drawing_mark", None)
    found = await asyncio.to_thread(ask) if ask else None
    return Mark(pid, found[0], found[1]) if found else None


async def _opened_checked(job: Job, pid: int | None, result: str) -> tuple[str, str, Mark | None]:
    """After autocad_open_drawing: is the drawing it opened as good as checked (#309, D-175)?

    Returns (the answer with ``checked`` and why, the drawing, its mark), the
    mark None when it is not. Only a yes from every fact counts: opened for
    writing, units read, and the plug-in's events since the job began show
    this job's own open, not closed since, with that drawing in front in the
    same AutoCAD. The mark is where those events end, so anything after them
    is judged at the next change as after autocad_status (#48).
    """
    payload = _payload(result)
    if not isinstance(payload, dict) or payload.get("opened") is not True:
        return result, "", None
    path, history = str(payload.get("path") or ""), None
    if payload.get("read_only") is not False:
        why = "it is open read-only"
    elif payload.get("units") in (None, "", "unknown"):
        why = "AutoCAD did not give its units"
    else:
        since = getattr(job.bridge, "drawing_seq_at_begin", None)
        ask = getattr(job.bridge, "drawing_events", None)
        if since is not None and ask is not None:
            history = await asyncio.to_thread(ask, since)
        why = not_opened_here(path, history)
        if not why:
            try:
                front = await _probe()
            except AutocadError:
                front = (None, "")
            if front[0] != pid or front[1].casefold() != path.casefold():
                why = "another drawing is in front now"
    payload["checked"] = not why
    payload["heron_note"] = OPEN_NOT_CHECKED.format(why=why) if why else OPEN_CHECKED
    if why or pid is None or history is None:
        return json.dumps(payload, indent=2, default=str), path, None
    notes = project_notes.for_status(path)
    if notes:
        payload["project_notes"] = notes  # what autocad_status would have handed over (D-53)
    return json.dumps(payload, indent=2, default=str), path, Mark(pid, history["epoch"], int(history["seq"]))


def _title(tool: str) -> str:
    from .registry import mcp  # registry imports this module

    found = mcp._tool_manager.get_tool(tool)
    return (found.title if found and found.title else tool.removeprefix("autocad_").replace("_", " ")).strip()


_probed: tuple[int, str] = (0, "")  # the window and the name of the drawing ``_probe`` found last


def _pin(tool: str, risk: Risk, in_a_job: bool, drawing: str) -> connection.Pin | None:
    """The drawing this tool may work in, for one that must stay in the drawing just checked (D-197)."""
    if not drawing or tool in LEAVES_DRAWING or (risk in (Risk.READ, Risk.VIEW) and not in_a_job):
        return None
    return connection.Pin(drawing, _probed[0] if _probed[1] == drawing else 0)


async def _probe() -> tuple[int, str]:
    """The AutoCAD process id and the active drawing's full path (or name)."""

    def look() -> tuple[int, str]:
        global _probed
        app = get_app()
        pid = acad_pid(app)
        if int(app.Documents.Count) == 0:
            return pid, ""
        doc = app.ActiveDocument
        name = str(doc.FullName) or str(doc.Name)
        _probed = ((which_drawing(doc) or (0, ""))[0], name)
        return pid, name

    try:
        return await run(look)
    except AutocadError:
        raise
    except Exception as exc:  # noqa: BLE001 - a COM error here used to escape every tool's handler bare (#39)
        raise AutocadError(
            f"Heron could not tell which drawing AutoCAD has open ({com_message(exc)}). Click "
            "the drawing's Model tab, or press Esc in AutoCAD, and try again."
        ) from exc


def drawing_checked() -> bool:
    """Whether Heron has checked a drawing in this chat, so a change may go to it."""
    return _last_drawing is not None


which_drawing = connection.which_drawing


def _marked_drawing(app: Any) -> tuple[Any, bool]:
    """(the open drawing Heron's UNDO mark is in, or None; whether it is in front).

    By its window, which stays the same through a Save As; then by its name,
    for a window that was pulled out or docked. Should two drawings give one
    number, the name decides; two open copies of one file are never guessed between. A drawing the mark could not name is the one in front.
    """
    global _open_drawings
    front = app.ActiveDocument
    if _marked_in is None:
        _open_drawings = None
        return front, True
    window, name = _marked_in
    here = which_drawing(front)
    try:
        seen = [(doc, which_drawing(doc) or (0, "")) for doc in (app.Documents.Item(i) for i in range(int(app.Documents.Count)))]
        _open_drawings = len(seen)
    except Exception as exc:  # noqa: BLE001 - AutoCAD will not list them: the one in front can still be the one
        raise_if_busy(exc)
        seen, _open_drawings = [(front, here or (0, ""))], None
    named = [row for row in seen if name and row[1][1].casefold() == name.casefold()]
    hits = [row for row in seen if window and row[1][0] == window]
    if len(hits) != 1:
        hits = [row for row in named if row in hits] or named
    if len(hits) != 1:
        return None, False
    return hits[0][0], hits[0][1] == here


def _where_marked() -> str:
    """The drawing with Heron's UNDO mark, by its file name, for a sentence."""
    return short(_marked_in[1]) if _marked_in and _marked_in[1] else "the drawing"


async def _mark() -> bool:
    """Put an UNDO mark down before a job. False when UNDO is off, or AutoCAD is in a command.

    In a command, "_.UNDO _Mark " would be typed into that command's prompt and
    no mark made; a later UNDO Back would then go past the job, into the
    modeller's own work. So no mark, and nothing that needs one. Why there is
    none is kept in ``_no_mark``, so a Discard says the real reason. A busy
    AutoCAD (any retryable error) goes up, never "no mark": the retry asks
    again, and a busy AutoCAD past it ends the call before anything is sent
    (#206). The plug-in is told at ``end`` whether the mark is there.
    """
    global _no_mark, _marked_in
    _no_mark = ""
    _marked_in = None

    def mark() -> bool:
        global _no_mark, _marked_in
        doc = get_app().ActiveDocument
        try:
            control = int(doc.GetVariable("UNDOCTL"))
            if int(doc.GetVariable("CMDACTIVE")) != 0:
                _no_mark = NO_MARK_IN_COMMAND
                return False
        except Exception as exc:  # noqa: BLE001 - cannot tell: no mark, never guess
            if is_retryable(exc):
                raise
            _no_mark = NO_MARK_UNREAD
            return False
        # Bit 1: undo on. Bit 2: only one step kept, so a mark means nothing.
        if not control & 1 or control & 2:
            _no_mark = NO_MARK_UNDO_OFF
            return False
        _marked_in = which_drawing(doc)
        doc.SendCommand("_.UNDO _Mark ")
        return True

    return await run(mark)


def _no_mark_reason() -> tuple[str, str]:
    """Why there was no UNDO mark for this job, in the words of a Discard that cannot run (#206)."""
    if _no_mark == NO_MARK_IN_COMMAND:
        return (
            "AutoCAD was in a command when the job began, so Heron put no UNDO mark down",
            "Press Esc in AutoCAD before the next job",
        )
    if _no_mark == NO_MARK_UNREAD:
        return (
            "Heron could not read UNDOCTL before the job, so it put no UNDO mark down",
            "Look at the drawing",
        )
    return "UNDO is off in this drawing (UNDOCTL)", "Turn UNDO on (UNDO > All)"


async def _discard() -> None:
    """Undo back to the mark put down before the job, in the drawing that mark is in and no other (#369)."""

    def back() -> None:
        doc, in_front = _marked_drawing(get_app())
        if doc is None:
            raise AutocadError(
                f"Heron cannot tell which open drawing has its UNDO mark ({_where_marked()} is not open any more, or open "
                "twice), so it sent no UNDO."
            )
        if not in_front:
            # UNDO Back in another drawing goes back to a mark of its own: the modeller's work there.
            front = which_drawing(get_app().ActiveDocument)
            raise AutocadError(
                f"{short(front[1]) if front else 'Another drawing'} is in front, so Heron sent no UNDO: it would have gone "
                f"into the wrong drawing. To take the change away, bring {_where_marked()} to the front, then UNDO > Back."
            )
        try:
            connection.require_idle(doc)  # in a command, "_.UNDO _Back " would be typed into its prompt (#418)
        except AutocadError as exc:
            raise AutocadError(
                "AutoCAD is in the middle of a command, so Heron sent no UNDO: it would have gone into that command. To "
                "take the change away, press Esc in AutoCAD, then UNDO > Back."
            ) from exc
        # A second Back would go past Heron's mark into the modeller's own work, so a
        # busy AutoCAD after this is Outcome unknown, never a second send (D-76).
        connection.mark_writing(BACK_UNKNOWN)
        doc.SendCommand("_.UNDO _Back ")

    await run(back)


async def _still_there(handles: list[str]) -> list[str]:
    """Which of these handles resolve in the drawing Heron's UNDO mark is in, whichever is in front (#369)."""

    def look() -> list[str]:
        doc, _ = _marked_drawing(get_app())
        if doc is None:
            raise AutocadError(f"Heron could not check in {_where_marked()}: it is not open any more, or open twice.")
        left = []
        for handle in handles:
            try:
                doc.HandleToObject(handle)
                left.append(handle)
            except Exception as exc:  # noqa: BLE001 - gone is what we hope for
                raise_if_busy(exc)  # busy is not gone: never a false "Discard took"
        return left

    return await run(look)


def _payload(text: str) -> Any:
    try:
        return json.loads(text)
    except ValueError:
        return None


def _handles(text: str) -> list[str]:
    """Every handle in a result: what the plug-in selects and zooms to."""
    found: list[str] = []

    def walk(node: Any) -> None:
        if isinstance(node, dict):
            for key, value in node.items():
                if key == "handle" and isinstance(value, str):
                    found.append(value)
                elif key == "handles" and isinstance(value, list):
                    found.extend(str(h) for h in value)
                else:
                    walk(value)
        elif isinstance(node, list):
            for item in node:
                walk(item)

    walk(_payload(text))
    return list(dict.fromkeys(found))


def _created(text: str) -> list[str]:
    """Handles of objects the call created: the ones a Discard must remove."""
    found: list[str] = []

    def walk(node: Any) -> None:
        if isinstance(node, dict):
            if node.get("created") is True and isinstance(node.get("handle"), str):
                found.append(node["handle"])
            if isinstance(node.get("created"), int) and isinstance(node.get("handles"), list):
                found.extend(str(h) for h in node["handles"])
            for value in node.values():
                walk(value)
        elif isinstance(node, list):
            for item in node:
                walk(item)

    walk(_payload(text))
    return list(dict.fromkeys(found))


def _versions(state: dict[str, Any], job: Job | None, bridge: Bridge | None = None) -> dict[str, Any]:
    """What autocad_status adds about Heron itself: versions, and an update the chat has not loaded.

    ``versions`` says whether the plug-in and the server were released together,
    and which part to update (#306). ``bridge``: with no job, the plug-in that
    is connected but works for another chat.
    """
    state["server_version"] = __version__
    asked = job.bridge if job else bridge
    if asked:
        address = asked.find() or {}
        if address.get("addinVersion"):
            state["plugin_version"] = address["addinVersion"]
            state["versions"] = releases.pairing(str(address["addinVersion"]), __version__)
    if job and job.bridge:
        notes = project_notes.for_status(job.drawing)
        if notes:
            # The modeller's own answers for this project (D-53): use them, do not ask again.
            state["project_notes"] = notes
    if diagnose.changed_since_start():
        state["update_waiting"] = (
            "Heron's server files were updated after this chat started it, so it still runs the old "
            "code. Close and reopen the chat (or restart Claude) to load the update."
        )
    return state


def _status_heron(state: dict[str, Any]) -> str:
    return json.dumps({"heron": state}, indent=2)


def _with_heron(result: str, state: dict[str, Any]) -> str:
    payload = _payload(result)
    if not isinstance(payload, dict):
        return result
    payload["heron"] = state
    return json.dumps(payload, indent=2, default=str)


def _with_note(result: str, note: str) -> str:
    payload = _payload(result)
    if isinstance(payload, dict):
        payload["heron_note"] = note
        return json.dumps(payload, indent=2, default=str)
    return f"{result}\n\n{note}"


def replacing(tool: str, args: dict[str, Any] | None = None) -> str | None:
    """The tool in this call that replaces objects (D-136, D-140), or None.

    The tool itself when it is in REPLACES, or in REPLACES_WHEN with these
    arguments; for a sequence or a saved command, the first of its steps that
    is. A call whose steps cannot be read (a step list the tool will refuse, a
    saved command that is not there) is None: the tool refuses it itself, and
    nothing is run.
    """
    args = args or {}
    if tool in REPLACES:
        return tool
    when = REPLACES_WHEN.get(tool)
    if when is not None:
        return tool if when(args) else None
    steps_of = STEPS_OF.get(tool)
    if steps_of is None:
        return None
    try:
        steps = steps_of(args)
    except (AutocadError, KeyError, TypeError, ValueError):
        # Reading the steps touches no AutoCAD: the tool says what is wrong with them, and runs none.
        return None
    for step, step_args in steps:
        if step not in STEPS_OF and replacing(step, step_args):
            return step
    return None


def _replace_title(job: Job, replacer: str) -> str:
    """The job's name in a replace refusal: a sequence names its step that replaces objects."""
    return job.title if replacer == job.tool else f"{job.title} (its step {_title(replacer)})"


async def guarded(
    tool: str, work: Callable[[], Awaitable[Any]], dry_run: bool = False, args: dict[str, Any] | None = None
) -> Any:
    """Run one tool call through the gate. Returns the tool's result.

    dry_run: run the job inside Heron's UNDO mark, report, then go back to the
    mark (D-63). Only a Change tool can; the rest are refused before anything
    is sent.
    args: the call's arguments, with their defaults, so the gate can tell a
    call that replaces objects: a block made in place, or a sequence with a
    join among its steps (D-140).
    """
    risk = risk_of(tool)
    if _closing is not None and tool in NO_AUTOCAD_TOOLS:
        return await _apart(tool, risk, work, time.monotonic())
    earlier = await _turn()
    if earlier is not None:
        return await _while_closing(tool, risk, earlier, work)
    try:
        with anyio.CancelScope() as scope:
            call = _Call(scope, _title(tool))
            watching = asyncio.create_task(call.watch()) if progress.current() is not None else None
            try:
                return await _in_turn(tool, risk, work, dry_run, args, call)
            finally:
                if watching is not None:
                    watching.cancel()
                if _closing is call:
                    _finishing(None)
    finally:
        _lock.release()


def _still_closing(earlier: _Call) -> str:
    how = "answer the question Heron shows there" if earlier.asking else "let what it had begun come to its end"
    return STILL_CLOSING.format(what=earlier.title, how=how)


async def _while_closing(tool: str, risk: Risk, earlier: _Call, work: Callable[[], Awaitable[Any]]) -> Any:
    """The answer to a call whose turn does not come while a stopped one is still being finished."""
    if tool in NO_AUTOCAD_TOOLS:
        return await _apart(tool, risk, work, time.monotonic())
    message = _still_closing(earlier)
    refused = f"Error: {message}"
    _record(tool, risk, "", False, "refused", time.monotonic(), refused)
    if tool == STATUS_TOOL:
        return _status_heron({"connected": True, "finishing_a_stopped_call": True, "message": message})
    if risk in WATCHED and bridge_enabled():
        facts = answers.Facts(refused, ok=False, outcome="refused", refused_by_heron=True)
        return answers.with_line(refused, answers.line(facts))
    return refused


async def _apart(tool: str, risk: Risk, work: Callable[[], Awaitable[Any]], started: float) -> Any:
    """A tool that asks no drawing anything: no begin, no end. Audited like any call.

    Picking which AutoCAD to work in must answer exactly when the gate cannot
    tell which AutoCAD is meant (D-49); explaining why a job cannot run must
    answer when AutoCAD is closed (D-67).
    """
    ok, outcome, message = False, "failed", ""
    try:
        result = await work()
        ok = not (isinstance(result, str) and result.startswith("Error:"))
        outcome = "done" if ok else "failed"
        message = "" if ok else str(result)
        return result
    except asyncio.CancelledError:
        outcome = "cancelled"
        raise
    finally:
        _record(tool, risk, "", ok, outcome, started, message)


async def _still_working(job: Job) -> None:
    """Beside a long job: tell the plug-in now and then that it goes on (D-184)."""
    say = getattr(job.bridge, "still_working", None)
    while say is not None:
        await asyncio.sleep(STILL_EVERY)
        await own_thread(say, job.id)


async def _in_turn(
    tool: str, risk: Risk, work: Callable[[], Awaitable[Any]], dry_run: bool, args: dict[str, Any] | None, call: _Call
) -> Any:
    """``guarded``, once it is this call's turn."""
    global _last_drawing, _checked_mark, _current
    held = _job_drawing.get()
    _job_drawing.set(())  # for this call alone: what its work starts would take it along
    started = time.monotonic()
    drawing = ""
    refusal: str | None = None
    probed = False

    if dry_run and (risk is not Risk.CHANGE or tool in UNDOES):
        why = (
            "undoes Heron's last change, which is itself an undo"
            if tool in UNDOES
            else "writes a file, or runs a command or AutoLISP"
        )
        refused = "Error: " + NO_DRY_RUN.format(what=_title(tool), why=why)
        _record(tool, risk, drawing, False, "refused", started, refused)
        if risk in WATCHED and bridge_enabled():
            facts = answers.Facts(refused, ok=False, outcome="refused", refused_by_heron=True)
            return answers.with_line(refused, answers.line(facts))
        return refused

    if tool in SESSION_TOOLS or tool in NO_AUTOCAD_TOOLS:
        return await _apart(tool, risk, work, started)

    try:
        pid, drawing = await _probe()
        probed = True
    except AutocadError as exc:
        pid = None
        # With the bridge on, no reachable AutoCAD means no plug-in to ask.
        # With it off (developer mode) the tool reports its own error.
        if bridge_enabled() and tool != STATUS_TOOL:
            refusal = str(exc)
    except asyncio.CancelledError:
        _record(tool, risk, "", False, "cancelled", started)  # stopped while Heron only looked
        raise
    call.hold()  # to the end, but for the tool's own work (D-184)

    pin = _pin(tool, risk, bool(held), drawing) if probed else None
    if refusal is None and probed and (risk not in (Risk.READ, Risk.VIEW) or (held and drawing.casefold() not in held)):
        seen = Verdict()
        if _last_drawing is not None:
            seen = await _since_checked(pid, drawing)
            if seen.follow:
                # A Save As gave the checked drawing a new name: the same drawing, the same units.
                _last_drawing = seen.follow
        if _last_drawing is None:
            refusal = (
                f"Heron has not checked {drawing or 'this drawing'} yet. Call autocad_status "
                "first: it gives the drawing's units, and every coordinate depends on them. "
                + NOTHING_SENT
            )
        elif seen.refusal:
            refusal = seen.refusal
        elif drawing != _last_drawing and risk in (Risk.READ, Risk.VIEW):
            refusal = (
                f"This job is played in {_last_drawing}, and {drawing} is in front now. A step of a job reads only in the "
                f"job's own drawing, because later steps use what it finds. Bring {_last_drawing} to the front again. {NOTHING_SENT}"
            )
        elif drawing != _last_drawing:
            refusal = (
                f"The active drawing changed from {_last_drawing} to {drawing} since "
                "Heron last checked. Call autocad_status first, so you know this drawing's "
                f"units and the change goes where you mean it. {NOTHING_SENT}"
            )

    if refusal is not None and probed and bridge_enabled() and Bridge(pid).find() is None:
        # Not connected at all: "press Heron" is the first thing to fix.
        refusal = NOT_CONNECTED

    job: Job | None = None
    held: Bridge | None = None  # connected, and working for another chat, or still busy with an earlier job
    busy_with = ""
    if refusal is None and probed and bridge_enabled():
        bridge = Bridge(pid)
        title = ("Dry run: " if dry_run else "") + _title(tool)
        try:
            job_id, ask = await asyncio.to_thread(bridge.begin, tool, risk.value, title, drawing)
            job = Job(tool, risk, title, drawing, bridge, job_id, ask, started, call)
        except BridgeRefused as exc:
            refusal = str(exc)
            if exc.refused_by in CONNECTED_ALL_THE_SAME:
                held = bridge
                busy_with = CONNECTED_ALL_THE_SAME[exc.refused_by]
            elif exc.refused_by == NO_ANSWER and risk in WATCHED and _last_change is not None:
                # A plug-in of 1.10.0 or older may have begun it all the same, and forgotten what it had seen (D-184).
                _last_change.setdefault("changed_since", "not known")

    if refusal is not None:
        _record(tool, risk, drawing, False, "refused", started, refusal)
        if tool == STATUS_TOOL and held is not None:
            # Connected: "not connected" sent the modeller to press Heron, which changes nothing (#316).
            # Still nothing about the drawing: its units were not read.
            state = {"connected": True, busy_with: True, "message": refusal}
            return _status_heron(_versions(state, None, held))
        if tool == STATUS_TOOL:
            # Status still answers, but says nothing about a drawing in
            # an AutoCAD that is not connected.
            return _status_heron(
                _versions({"connected": False, "message": refusal, "diagnose": DIAGNOSE_HINT}, None)
            )
        refused = f"Error: {refusal}"
        if risk in WATCHED and bridge_enabled():
            facts = answers.Facts(refused, ok=False, outcome="refused", refused_by_heron=True)
            return answers.with_line(refused, answers.line(facts))
        return refused

    ok, outcome, result = False, "failed", None
    counted: dict[str, Any] | None = None
    wrote = marked = brought_back = asked_keep = keep_zoomed = False
    logged: tuple[str, str] | None = None
    trace: dict[str, Any] | None = None
    stop: BaseException | None = None  # what stopped the tool's work, raised again at the end
    going_on = connection.Work()
    alive: asyncio.Task | None = None
    try:  # nothing between ``begin`` and here may fail or wait: the plug-in's job must get its end
        call.begun()
        sessions.stay_in(pid if job else None)  # to its end in the AutoCAD it began in (D-164)
        if job:
            call.title = job.title
            alive = asyncio.create_task(_still_working(job))
            if risk in WATCHED:
                await _look_back(job, pid)
        # Status reads the drawing found above: where the drawing log stood
        # then is its mark, so a close during the call is not swallowed (#48).
        mark_before = await _mark_now(job, pid) if tool == STATUS_TOOL else None
        # A replace job, or a sequence with one among its steps: the mark always, the whole-change
        # question, and refused with no mark (D-136, D-140).
        replacer = replacing(tool, args) if job and risk is Risk.CHANGE and not dry_run else None
        if dry_run:
            try:
                marked = await _mark()
            except AutocadError:
                marked = False
            if not marked:
                outcome, result = "refused", "Error: " + DRY_RUN_NEEDS_UNDO
                if job:
                    facts = answers.Facts(result, ok=False, outcome=outcome, refused_by_heron=True)
                    result = answers.with_line(result, answers.line(facts))
                return result
        elif job and (job.ask_to_keep or replacer) and risk is Risk.CHANGE and tool not in UNDOES:
            try:
                marked = await _mark()
            except AutocadError as exc:
                # AutoCAD stayed busy before the job began: nothing was sent (D-100).
                result = f"Error: {exc}"
                facts = answers.Facts(result, ok=False, outcome="failed", busy=True)
                return answers.with_line(result, answers.line(facts))
            if not marked and replacer:
                # With no mark, "Undo the whole change" could not put the drawing back, and
                # bringing back only the erased objects would leave both shapes (D-136).
                why, fix = _no_mark_reason()
                outcome = "refused"
                what = _replace_title(job, replacer)
                result = "Error: " + REPLACE_NEEDS_UNDO.format(what=what, why=why, fix=fix)
                facts = answers.Facts(result, ok=False, outcome=outcome, refused_by_heron=True)
                return answers.with_line(result, answers.line(facts))

        writes_before = connection.write_count()
        busy_before = connection.busy_count()
        _current = job
        what = job.title if job else _title(tool)
        beat = progress.start(lambda seconds: progress.note(what, seconds))
        try:
            with connection.work_of_a_job() as going_on:
                going_on.pin = pin
                try:
                    call.let_go()
                    await anyio.lowlevel.checkpoint_if_cancelled()  # stopped before the work began: it does not begin
                    result = await work()
                except asyncio.CancelledError as exc:
                    stop = exc
                finally:
                    call.hold()
                if stop is not None:
                    # The tool is over, what it gave AutoCAD's thread may not be: that writes nothing any more, or
                    # has begun to, and then it is finished and counted like any other (D-184).
                    _finishing(call)
                    result = f"Error: {call.title} was stopped by the chat."
                    going_on.call_off()
                    await going_on.settled()
        finally:
            _current = None
            progress.stop(beat)
            wrote = connection.write_count() > writes_before
        text = result if isinstance(result, str) else ""
        ok = not text.startswith("Error:")
        outcome = "done" if ok else ("unknown" if "Outcome unknown" in text else "failed")
        if stop is not None:
            outcome = "cancelled"
        busy = stop is None and connection.busy_count() > busy_before
        where = ""
        if busy and job and job.bridge:
            # Which command AutoCAD is in, from the plug-in's tracker, asked on its
            # pipe thread, so it answers while AutoCAD is busy (#47).
            known, command = await asyncio.to_thread(_command_of, job.bridge)
            where = answers.busy_where(known, command)
            if where and risk not in WATCHED:
                result = _with_note(result, answers.busy_note(known, command)) if isinstance(result, str) else result

        if tool == STATUS_TOOL and ok:
            state: dict[str, Any] = (
                {"connected": True} if job else {"connected": False, "bridge": "off", "message": BRIDGE_OFF}
            )
            result = _with_heron(result, _versions(state, job))

        if job and job.bridge and risk in WATCHED:
            counted = await asyncio.to_thread(job.bridge.changes, job.id)
            if counted is not None:
                result = _with_changes(result, counted)

        if job and job.bridge:
            # A box AutoCAD opened mid-job was closed by the plug-in (D-66): say so.
            boxes = await asyncio.to_thread(job.bridge.dialogs, job.id)
            if boxes:
                result = _with_dialogs(result, boxes)

        asked_keep = bool(ok and wrote and job and job.ask_to_keep and risk is Risk.CHANGE and tool not in UNDOES)
        said: tuple[str | None, str] | None = None
        if dry_run:
            # No question: whatever it did is taken back now (D-63).
            result, outcome, said = await _roll_back(result, text, ok, counted, wrote)
            ok = ok and outcome == "dry_run"
            if stop is not None:
                outcome = "cancelled" if outcome == "dry_run" else "cancelled_dry_run_not_undone"
        elif tool in UNDOES:
            # The modeller asked for exactly this undo: no question about it. Refused before an UNDO was typed,
            # what was counted meanwhile is his: not "failed part-way".
            if not ok and not wrote and counted and any(counted[key] for key in ("added", "modified", "erased")):
                said = (answers.REFUSED, "no undo was sent; what changed meanwhile is not Heron's work.")
        elif asked_keep:
            result, outcome, said = await _keep_or_discard(
                job, result if isinstance(result, str) else text, marked
            )
            ok = outcome != "failed"
            # The question's zoom is an undo step after the job, only if it really ran (D-136).
            keep_zoomed = getattr(job.bridge, "keep_zoomed", True) is not False
        elif counted and counted["erased"] > 0 and replacer and marked:
            # A replace job: keep the change, or undo the whole of it back to the mark (D-136);
            # for a sequence, the whole sequence (D-140).
            result, whole, counted, said = await _ask_whole(job, result, text, counted, ok)
            if whole and stop is None:
                outcome, ok = whole, whole != "failed"
        elif counted and counted["erased"] > 0:
            # Anything erased gets a human yes, whatever Ask to Keep says (D-50),
            # unless the modeller turned the erase question off in Settings:
            # the plug-in decides that and says so, never the server.
            result, counted, said, brought_back = await _ask_erase(job, result, counted, risk)

        if risk is Risk.CHANGE and wrote and ok and outcome == "done" and stop is None and job and not (job.sees_all and marked):
            # A plug-in that sees his work may still miss a zoom by the mouse wheel; only with no mark is that in the way.
            trace = await _traced()

        if risk in WATCHED and stop is None:
            facts = answers.Facts(
                text, ok=ok, outcome=outcome, counted=counted, wrote=wrote, marked=marked,
                can_count=risk is Risk.CHANGE, writes_files=risk is Risk.PUBLISH,
                word=said[0] if said else None, note=said[1] if said else None,
                busy=busy, where=where,
            )  # fmt: skip
            if job:
                # One plain line first: DONE, NOTHING CHANGED, REFUSED or OUTCOME UNKNOWN (D-62).
                result = answers.with_line(result, answers.line(facts))
            if ok and outcome == "done":
                # A LISP error or a time-out comes back as JSON: the log says it as the line does (#359).
                logged = answers.failure(facts)

        if ok and tool in _CHECKS_DRAWING:
            if risk is Risk.VIEW:
                try:
                    _, drawing = await _probe()
                except AutocadError:
                    pass
            _last_drawing = drawing
            # A new drawing: after the work, so the drawing it opened is not news (#48).
            _checked_mark = mark_before if tool == STATUS_TOOL else await _mark_now(job, pid)
        elif ok and tool == OPEN_TOOL and job and isinstance(result, str):
            result, opened, mark = await _opened_checked(job, pid, result)
            if mark is not None:
                drawing = _last_drawing = opened
                _checked_mark = mark
        if stop is not None:
            raise stop
        return result
    except asyncio.CancelledError as exc:
        if exc is not stop:
            # The shield opened: the chat's program has closed, and what goes on in AutoCAD is left to it.
            ok, outcome, logged = False, "cancelled", None
        raise
    finally:
        told = _how_stopped(call, stop, wrote)
        call.finish()
        sessions.stay_in(None)
        if alive is not None:
            alive.cancel()
        if logged:
            ok, outcome = False, logged[0]
        if job and job.bridge and not (
            # Left at work: a plug-in that sees by itself that this chat has gone keeps its guard on until AutoCAD
            # is done (D-165). An older one would keep it on for good, so it gets its end at once.
            (going_on.going_on or call.asking) and await own_thread(_ends_lost_jobs, job.bridge)
        ):
            # Whether Heron's UNDO mark is really there: the palette's Undo goes back to it only then (#206).
            await asyncio.to_thread(job.bridge.end, job.id, ok, outcome, job.title, _ms(started), marked, wrote)
        # The audit keeps the tool's own words, without the plain line (D-62).
        message = "" if ok or not isinstance(result, str) else answers.body(result)
        if logged:
            message = logged[1]  # never the JSON: it holds the code or the text that was sent
        _record(tool, risk, drawing, ok, outcome, started, message, told, counted)
        _remember(
            tool, risk, drawing, ok, outcome, started, job, result, counted, wrote, marked, dry_run,
            brought_back=brought_back, zoomed=asked_keep and keep_zoomed, told=told, trace=trace,
        )
        if companion.enabled():
            companion.write(companion_state())  # the Companion page, once the chat asked for it (D-71)


def _how_stopped(call: _Call, stop: BaseException | None, wrote: bool) -> str:
    """How far a call had come when its chat stopped it, for the log and the activity list; "" when it did not."""
    if call.left:
        return STOPPED_GONE
    if stop is not None:
        return STOPPED_WORKING if wrote else STOPPED_BEFORE
    if not call.stopped():
        return ""
    return STOPPED_ASKED if call.asked else STOPPED_LATE


def _ends_lost_jobs(bridge: Bridge) -> bool:
    ask = getattr(bridge, "ends_lost_jobs", None)
    return bool(ask and ask())


async def _ask(job: Job, ask: Callable[..., Any], *args: Any) -> Any:
    """Put a question to the modeller. However late the answer comes, it is the call's own to act on (D-184).

    When nobody answers, the plug-in does after nine minutes, and never "keep".
    """
    call = job.call
    if call is None:
        return await own_thread(ask, *args)
    call.asking = call.asked = True
    answer = await own_thread(ask, *args)
    call.asking = False
    return answer


async def _traced() -> dict[str, Any] | None:
    """What the drawing shows of itself as Heron's change ends, for what the plug-in would not see of his next step.

    {} when it could not be read. A busy AutoCAD is not asked again: what he did meanwhile would then pass for
    Heron's. With nothing to compare, that change is not undone by Heron (why_not_safe).
    """

    def look() -> dict[str, Any]:
        try:
            return undo_trace.read(get_app().ActiveDocument)
        except Exception:  # noqa: BLE001 - the change itself is done, whatever this says
            return {}

    return await run(look)


async def _look_back(job: Job, pid: int | None) -> None:
    """Did the drawing change since Heron's last change? Asked as each job begins, and kept (D-184).

    A plug-in of 1.10.0 or older forgets it at the next job that may write:
    after one refused undo, a dry run, a save or a job that did nothing, the
    modeller's own work was the newest step and Heron's undo took it. It keeps
    one answer for every open drawing; a newer one speaks of the drawing in front.
    """
    ask = getattr(job.bridge, "since_last", None)
    if ask is None:
        return
    changed = await asyncio.to_thread(ask, job.id)
    looked = getattr(job.bridge, "looked_since", None)
    job.sees_all = looked is not None
    last = _last_change
    if last is None or last.get("pid") not in (None, pid) or (job.sees_all and last["drawing"] != job.drawing):
        return
    if changed is not False:
        last.setdefault("changed_since", "yes" if changed else "not known")
    if looked:
        last["looked_since"] = True


def _command_of(bridge: Bridge) -> tuple[bool, str | None]:
    """(known, command) from the plug-in's command tracker; (False, None) when it cannot tell (#47)."""
    ask = getattr(bridge, "current_command", None)
    if ask is None:
        return False, None
    try:
        return ask()
    except Exception:  # noqa: BLE001 - the busy answer stands without it
        return False, None


async def _roll_back(
    result: Any, text: str, ok: bool, counted: dict[str, Any] | None, wrote: bool = True
) -> tuple[Any, str, tuple[str, str]]:
    """The end of a dry run: back to Heron's UNDO mark, then check the new objects are gone (D-63).

    A job that began no write, and of which the plug-in counted nothing, has
    nothing to take back: no UNDO Back is sent, as Keep or Discard sends none.
    Returns (result, outcome, the plain line's word and reason).
    """
    if not wrote and not (counted and any(int(counted.get(k, 0)) for k in ("added", "modified", "erased"))):
        if not ok:
            return result, "dry_run", (answers.REFUSED, "the job failed in the dry run before it wrote anything.")
        return result, "dry_run", (answers.NOTHING_CHANGED, "a dry run that wrote nothing, so there was nothing to take back.")
    try:
        await _discard()
    except AutocadError as exc:
        return result, "failed", (
            answers.OUTCOME_UNKNOWN,
            "the dry run could not go back to Heron's UNDO mark, so the job may still be in the "
            f"drawing: look at it before anything else. {exc}",
        )
    try:
        left = await _still_there(_created(text))
    except AutocadError as exc:
        return result, "failed", (
            answers.OUTCOME_UNKNOWN,
            "the dry run went back to Heron's UNDO mark, but Heron could not check that the new objects are gone: "
            f"look at the drawing before anything else. {exc}",
        )
    if left:
        return result, "failed", (
            answers.OUTCOME_UNKNOWN,
            "the dry run went back to Heron's UNDO mark, but these new objects are still in the "
            f"drawing, so the mark did not hold: {', '.join(left)}. Remove them by hand.",
        )
    back = "Heron went back to its UNDO mark, so the drawing is as it was."
    if not ok:
        return result, "dry_run", (answers.REFUSED, f"the job failed in the dry run; {back}")
    would = f"it would have made {answers.counts(counted)}; " if counted else ""
    shown = result
    if isinstance(result, str) and _handles(text):
        shown = _with_note(result, DRY_RUN_HANDLES)
    return shown, "dry_run", (answers.NOTHING_CHANGED, f"a dry run: {would}{back}")


async def _keep_or_discard(job: Job, text: str, marked: bool) -> tuple[str, str, tuple[str, str] | None]:
    """Ask the plug-in; act only on a clear answer.

    Returns (result, outcome, and the plain line's word and reason when the
    gate knows better than the tool's answer: a Discard that could not run).
    """
    beat = progress.start(lambda seconds: KEEP_WAITING.format(what=job.title, seconds=int(seconds)))
    try:
        answer = await _ask(job, job.bridge.ask_keep, job.id, job.title, _handles(text))
    finally:
        progress.stop(beat)
    if answer in ("keep", "keep_rest"):
        return text, "done", None
    if answer != "discard":
        # Never "one Ctrl+Z": the question may have zoomed first, an undo step after the job (D-130, D-162).
        return _with_note(text, f"{COULD_NOT_ASK} {answers.MARK_HELD if marked else answers.BY_HAND}"), "done", None
    if not marked:
        why, fix = _no_mark_reason()
        return (
            f"Error: Discard not possible: {why}, so the change is still there. Remove it by hand. {fix}.",
            "failed",
            (answers.DONE, f"the change is still in the drawing: Discard was not possible, because {why}."),
        )
    try:
        await _discard()
    except AutocadError as exc:
        return (
            f"Error: Discard failed, the change may still be in the drawing: {exc}",
            "failed",
            (
                answers.OUTCOME_UNKNOWN,
                "Discard failed, so the change may still be in the drawing: look at it before anything else.",
            ),
        )
    try:
        left = await _still_there(_created(text))
    except AutocadError as exc:
        return (
            f"Error: Discard went back to Heron's UNDO mark, but Heron could not check that the change is gone: {exc}",
            "failed",
            (
                answers.OUTCOME_UNKNOWN,
                "Discard went back to Heron's UNDO mark, but Heron could not check that the change is gone: look at the "
                "drawing before anything else.",
            ),
        )
    if left:
        return (
            "Error: Discard did not take: these new objects are still in the drawing: "
            + ", ".join(left)
            + ". Check the drawing and remove them by hand if needed.",
            "failed",
            (
                answers.OUTCOME_UNKNOWN,
                "Discard went back to Heron's UNDO mark, but some new objects are still in the drawing, "
                "so the mark did not hold: remove them by hand.",
            ),
        )
    return DISCARDED, "discarded", None


def _with_changes(result: Any, counted: dict[str, Any]) -> Any:
    """Add what the plug-in counted, so the chat knows what really happened.

    "heron_objects" names the changed and erased ones by type, a few handles and
    the command AutoCAD was in, when the plug-in says them (D-162).
    """
    if not isinstance(result, str):
        return result
    shown = {key: counted[key] for key in ("added", "modified", "erased")}
    payload = _payload(result)
    if isinstance(payload, dict):
        payload["heron_changes"] = shown
        if counted.get("objects"):
            payload["heron_objects"] = counted["objects"]
        return json.dumps(payload, indent=2, default=str)
    if result.startswith("Error:") and not any(shown.values()):
        return result
    return f"{result}\n\nheron_changes: {json.dumps(shown)}"


def dialog_sentence(box: dict[str, Any]) -> str:
    """One box the plug-in answered, in the words the chat passes on (D-66)."""
    title, pressed, closed = box.get("title", ""), box.get("pressed", "Esc"), box.get("closed")
    if pressed == "none":
        return (
            f"AutoCAD kept opening boxes ('{title}' and more); Heron stopped closing them. Close "
            "what is open in AutoCAD (Esc), then read the drawing back before trying again."
        )
    if closed is False:
        return (
            f"AutoCAD showed '{title}'; Heron pressed {pressed} but it is still open. Close it in "
            "AutoCAD (Esc), then read the drawing back before trying again."
        )
    if box.get("asked"):
        return f"AutoCAD showed '{title}'; Heron pressed {pressed} on it, as this call asked (#101)."
    if pressed in ("OK", "Close"):  # a message with that one button and no question (D-206)
        return f"AutoCAD showed the message '{title}'; Heron closed it with {pressed}, its only button. Read the drawing back."
    return f"AutoCAD showed '{title}'; Heron closed it with {pressed}, nothing was kept from that step."


def _with_dialogs(result: Any, boxes: list[dict[str, Any]]) -> Any:
    """Add a plain sentence per box the plug-in closed, so the chat knows the step did not finish."""
    if not isinstance(result, str):
        return result
    said = [dialog_sentence(box) for box in boxes]
    payload = _payload(result)
    if isinstance(payload, dict):
        payload["heron_dialogs"] = said
        return json.dumps(payload, indent=2, default=str)
    return result + "".join(f"\n\nheron_dialog: {line}" for line in said)


def _restate_changes(result: Any, before: dict[str, Any], now: dict[str, Any]) -> Any:
    """The heron_changes _with_changes added, said again with the counts as they are now."""
    if not isinstance(result, str):
        return result
    keys = ("added", "modified", "erased")
    payload = _payload(result)
    if isinstance(payload, dict):
        if "heron_changes" in payload:
            payload["heron_changes"] = {key: now[key] for key in keys}
            if payload.pop("heron_objects", None) and now.get("objects"):
                payload["heron_objects"] = now["objects"]
            return json.dumps(payload, indent=2, default=str)
        return result
    old = f"heron_changes: {json.dumps({key: before[key] for key in keys})}"
    return result.replace(old, f"heron_changes: {json.dumps({key: now[key] for key in keys})}", 1)


async def _ask_erase(
    job: Job, result: Any, counted: dict[str, Any], risk: Risk
) -> tuple[Any, dict[str, Any], tuple[str | None, str] | None, bool]:
    """The erase question (D-50), and what the drawing holds after its answer (#209).

    Returns (result, the counts as they are now, the plain line's word and
    reason when the gate knows better than the counts, and whether anything
    was or is being brought back). Objects the modeller had brought back are
    no longer erased: the line, heron_changes and the activity list say so.
    """
    erased = int(counted["erased"])
    beat = progress.start(lambda seconds: ERASE_WAITING.format(count=erased, seconds=int(seconds)))
    try:
        answer = await _ask(job, job.bridge.ask_erase, job.id, job.title)
    finally:
        progress.stop(beat)
    said = answer.get("answer")
    now, brought_back = counted, False
    line: tuple[str | None, str] | None = None
    if said == "keep_erased" and answer.get("asked") is False:
        note = _not_asked_note(erased, answer, counted)
    elif said == "keep_erased":
        note = f"The modeller chose to keep the {erased} erased object(s) erased."
    elif said == "restored":
        note = (
            f"{_erased_while(erased, counted)}, and the modeller had them brought back "
            f"({answer.get('restored', 0)} restored). Do not erase them again without asking."
        )
        if answer.get("message"):
            note += " " + answer["message"]
        # The plug-in un-erased them after the job: one UNDO step back may be that, not the job.
        brought_back = True
        restored = min(max(int(answer.get("restored", 0) or 0), 0), erased)
        if restored:
            # Which ones came back is not said, so the erased ones are no longer named.
            left = [row for row in counted.get("objects", []) if row["what"] != "erased"]
            now = {**counted, "erased": erased - restored, "objects": left}
            result = _restate_changes(result, counted, now)
        others = int(now.get("added", 0)) + int(now.get("modified", 0))
        if restored == erased and not others and risk is Risk.CHANGE:
            line = (
                answers.NOTHING_CHANGED,
                f"{erased} object(s) were erased while the job ran and the modeller had all of them brought back, "
                "so no drawing object is added, changed or erased now.",
            )
        elif restored == erased:
            line = (None, f"The modeller had all {erased} erased object(s) brought back.")
        elif restored:
            line = (None, f"The modeller had {restored} of the {erased} erased object(s) brought back.")
        elif answer.get("message"):
            # Not back yet (or never): the count is what the drawing held when Heron asked.
            line = (None, str(answer["message"]))
        else:
            line = (None, f"The modeller asked for the {erased} erased object(s) back, but none came back: look at the drawing.")
    elif said == "nothing_erased":
        return result, counted, None, False
    else:
        note = (
            f"{_erased_while(erased, counted)}, and Heron could not ask the modeller about it. "
            "Tell the modeller, and look at the drawing."
        )
    return (_with_note(result, note) if isinstance(result, str) else result), now, line, brought_back


def _erased_while(erased: int, counted: dict[str, Any]) -> str:
    """"2 object(s) were erased while this job ran (1 viewport, 1 line, while AutoCAD was in ERASE)".

    Never "the job erased": the plug-in counts every erase in that time, whoever
    did it, and cannot tell the modeller's ERASE from one a job sent (#302, D-162).
    """
    names, command = answers.named(counted, "erased"), answers.during(counted, "erased")
    inside = ", ".join(part for part in (names, command and f"while AutoCAD was in {command}") if part)
    return f"{erased} object(s) were erased while this job ran" + (f" ({inside})" if inside else "")


def _not_asked_note(erased: int, answer: dict[str, Any], counted: dict[str, Any]) -> str:
    """The erase question is off: the objects stay erased, and nobody was asked (D-50, D-62, D-123)."""
    # Never "the modeller chose": nobody was asked.
    where = (
        "off on this PC by the administrator setting (AskBeforeErasing = 0, D-123)"
        if answer.get("off_by") == "policy"
        else "off in Heron's Settings"
    )
    return (
        f"{_erased_while(erased, counted)}, and they stay erased without asking: "
        f"the erase question ({ERASE_QUESTION_NAME}) is {where}. "
        "That is every erase in that time, the modeller's own work too. Tell the modeller what was "
        "erased; Ctrl+Z takes back AutoCAD's newest step, which may be their own, so look first."
    )


def _made(text: str) -> list[str]:
    """Every handle a replace job says it made: what undoing the whole change must take away (D-136)."""
    found = _created(text)

    def walk(node: Any) -> None:
        if isinstance(node, dict):
            for key, value in node.items():
                if key == "new_handles" and isinstance(value, list):
                    found.extend(str(h) for h in value)
                elif key == "replaced_by" and isinstance(value, str):
                    found.append(value)
                elif key == "regions" and isinstance(value, list):
                    # autocad_add_region's new regions, each with its handle (D-140).
                    found.extend(str(r["handle"]) for r in value if isinstance(r, dict) and r.get("handle"))
                    walk(value)
                else:
                    walk(value)
        elif isinstance(node, list):
            for item in node:
                walk(item)

    walk(_payload(text))
    return list(dict.fromkeys(found))


async def _ask_whole(
    job: Job, result: Any, text: str, counted: dict[str, Any], ok: bool
) -> tuple[Any, str | None, dict[str, Any], tuple[str | None, str] | None]:
    """The erase question for a job that replaced objects, which holds Heron's UNDO mark (D-136, #208).

    Join, explode, and a circle trimmed or broken into an arc write the new
    shape, then erase the old one; so do a solid boolean, an associative
    array, a block made in place and regions made with their outlines erased,
    and a sequence with any of them among its steps (D-140), whose undo takes
    back the whole sequence. Bringing back only what was erased would
    leave both shapes on top of each other, so the modeller is asked "Keep the
    change, or undo the whole change?". Only a clear keep keeps. Every other
    answer (Enter, Esc, the box closed, no answer in time, an older plug-in
    that brought the objects back, a plug-in that could not be heard) goes back
    to the mark with UNDO Back, as Discard and autocad_undo_last do, and then
    checks that what the job made is gone and what it erased is back.
    Returns (result, the outcome, or None to leave the job's own, the counts,
    and the plain line's word and reason).
    """
    erased = int(counted["erased"])
    beat = progress.start(lambda seconds: ERASE_WAITING.format(count=erased, seconds=int(seconds)))
    try:
        answer = await _ask(job, job.bridge.ask_erase, job.id, job.title, True)
    finally:
        progress.stop(beat)
    said = answer.get("answer")
    if said == "nothing_erased":
        return result, None, counted, None
    if said == "keep_erased":
        note = (
            _not_asked_note(erased, answer, counted)
            if answer.get("asked") is False
            else f"The modeller chose Keep the change: the new shape stays and the {erased} object(s) it replaced stay erased."
        )
        return (_with_note(result, note) if isinstance(result, str) else result), None, counted, None
    if said == "undo_whole" and answer.get("message"):
        why = str(answer["message"]).strip().rstrip(".")
    elif said in ("undo_whole", "restored"):
        # "restored": a plug-in older than D-136 brought them back; UNDO Back goes past that too.
        why = "the modeller did not choose Keep the change"
    else:
        why = "Heron could not hear the modeller's answer, and only a clear keep keeps"
    wanted = [str(h) for h in counted.get("erased_handles", [])]
    # Handles that are in this drawing before the undo were not erased here: the plug-in counts every open
    # drawing and does not say which (#369). An older plug-in's "restored" has put them back already.
    here_before: list[str] = []
    if said != "restored":
        try:
            here_before = await _still_there(wanted)
        except AutocadError:
            here_before = wanted  # not looked at before the undo, so finding them after it proves nothing
    try:
        await _discard()
    except AutocadError as exc:
        return (
            f"Error: Undo the whole change failed, so the change may still be in the drawing: {exc}",
            "failed",
            counted,
            (
                answers.OUTCOME_UNKNOWN,
                f"{why}, but going back to Heron's UNDO mark failed, so the change may still be in the "
                "drawing: look at it before anything else.",
            ),
        )
    where = _where_marked()
    try:
        left = await _still_there(_made(text))
        back = await _still_there(wanted)
    except AutocadError as exc:
        return (
            f"Error: Heron went back to its UNDO mark in {where}, but could not check the drawing after it: {exc}",
            "failed",
            counted,
            (
                answers.OUTCOME_UNKNOWN,
                f"{why}, and Heron went back to its UNDO mark, but could not check {where} after it: look at it "
                "before anything else.",
            ),
        )
    unsure = [h for h in dict.fromkeys(wanted) if h in here_before or wanted.count(h) > 1]
    missing = [h for h in dict.fromkeys(wanted) if h not in back and h not in unsure]
    if left or missing or unsure:
        only_one = bool(missing) and await _only_drawing(job)
        parts = []
        if left:
            parts.append(f"these new objects are still there: {', '.join(left)}")
        if missing and only_one:
            parts.append(f"these erased ones are not back: {', '.join(missing)}")
        elif missing:
            parts.append(
                f"these erased ones are not in {where}: {', '.join(missing)}. If they were erased in another open "
                "drawing, this undo does not bring them back, and Heron could not check that"
            )
        if unsure:
            parts.append(
                f"Heron could not check these erased ones: {', '.join(unsure)}. {where} had an object with the same "
                "number before the undo, so they may have been erased in another open drawing"
            )
        found = "; ".join(parts)
        proven = bool(left) or only_one
        head = (
            "Undo the whole change did not take"
            if proven
            else f"Heron went back to its UNDO mark in {where}, but cannot say that everything is back"
        )
        return (
            f"Error: {head}: {found}. Look at the drawing and fix it by hand if needed.",
            "failed",
            counted,
            (
                answers.OUTCOME_UNKNOWN,
                f"{why}, and Heron went back to its UNDO mark, but "
                + (f"the drawing is not as it was ({found}): " if proven else f"not everything is proven back ({found}): ")
                + "look at it before anything else.",
            ),
        )
    undone = WHOLE_UNDONE.format(why=why, what=job.title)
    line = (
        answers.NOTHING_CHANGED,
        f"{why}, so Heron undid the whole change: the drawing is back exactly as it was before the job."
        + (f" (Heron checked {len(wanted)} of the {erased} erased objects.)" if len(wanted) < erased else ""),
    )
    # Checked above: what it made is gone and what it erased is back, so nothing is counted any more.
    now = {**counted, "added": 0, "modified": 0, "erased": 0, "erased_handles": [], "objects": []}
    if not ok:
        # The tool failed part-way after it erased: its own error stays, the job stays failed.
        result = _restate_changes(result, counted, now)
        return (_with_note(result, undone) if isinstance(result, str) else result), None, now, line
    return undone, "discarded", now, line


async def _only_drawing(job: Job) -> bool:
    """No drawing but the job's was open from the job's begin to the last look, as far as can be proven (#369)."""
    since = getattr(job.bridge, "drawing_seq_at_begin", None)
    ask = getattr(job.bridge, "drawing_events", None)
    if _open_drawings != 1 or since is None or ask is None:
        return False
    history = await asyncio.to_thread(ask, since)
    if history is None or history.get("lost") is True:
        return False
    return not any(event.get("kind") in ("opened", "closed") for event in history.get("events") or [])


def _remember(
    tool: str, risk: Risk, drawing: str, ok: bool, outcome: str, started: float, job: Job | None,
    result: Any, counted: dict[str, Any] | None, wrote: bool, marked: bool, dry_run: bool = False,
    brought_back: bool = False, zoomed: bool = False, told: str = "", trace: dict[str, Any] | None = None,
) -> None:
    """The activity list, and what "undo Heron's last change" may undo (D-54).

    brought_back: the erase question put erased objects back after the job, so
    the last UNDO step may be that restore and not the job (#209).
    zoomed: the Keep or Discard question zoomed to the job, an undo step of its
    own: with no mark, one step back would be that zoom (D-130).
    told: how far it had come when the chat stopped it, "" when it did not (D-184).
    trace: what the drawing showed as it ended (undo_trace.py), with an older plug-in only.
    """
    global _last_change
    text = answers.body(result) if isinstance(result, str) else ""  # the plain line before it hid every handle (#397)
    created = _created(text) if ok else []
    entry = {
        "at": time.strftime("%H:%M:%S"),
        "tool": tool,
        "what": job.title if job else _title(tool),
        "risk": risk.value,
        "drawing": drawing,
        "outcome": outcome,
        "seconds": round(_ms(started) / 1000, 1),
    }
    if created:
        entry["created"] = created[:MOST_HANDLES]
        entry["created_count"] = len(created)
    if counted:
        entry["changes"] = {key: counted[key] for key in ("added", "modified", "erased")}
    if told:
        entry["stopped"] = told
    if risk is not Risk.READ:
        _activity.append(entry)
    this = f"'{entry['what']}' ({entry['at']})"
    if dry_run:
        # The undo history moved (a mark, then back to it): undo nothing older on a guess.
        _overtaken(f"a dry run, {this}, came after it and moved AutoCAD's undo list")
        return
    if tool in UNDOES:
        if ok:
            _overtaken("it was already undone")
        elif wrote:
            _nothing_to_undo(f"the undo of its last change ({entry['at']}) was sent, and Heron cannot say how it ended")
        elif told and _last_change is not None:
            _last_change["changed_since"] = "not known"
        return
    if brought_back:
        # One UNDO step back could erase again what the modeller had brought back: undo nothing on a guess.
        _nothing_to_undo(
            f"objects erased while its last job, {this}, ran were brought back after it, and one undo step "
            "back could erase them again"
        )
        return
    if risk in WATCHED and not wrote and _last_change is not None and counted and any(entry["changes"].values()):
        # This job wrote nothing, so what the plug-in counted in its time is somebody else's work (D-184).
        _last_change["changed_since"] = "yes"
    if risk is Risk.READ and _last_change is not None:
        _last_change["looks_since"] = _last_change.get("looks_since", 0) + 1  # each can leave empty undo steps
        if tool not in LOOKS_WITHOUT_STEP or job is None or connection.selections() != job.selections:
            _last_change["steps_since"] = _last_change.get("steps_since", 0) + 1  # also with a plug-in since D-189
    if risk is Risk.VIEW and _last_change is not None:
        view_moved()
    elif risk is Risk.CHANGE and wrote:
        if ok and outcome == "done" and tool in STEPS_OF and not marked and not _one_step(text):
            _nothing_to_undo(
                f"its last change, {this}, ran several steps, each an undo step of its own, and Heron put no UNDO mark "
                "before them (Ask to Keep was off): Ctrl+Z takes them back one at a time"
            )
        elif ok and outcome == "done" and _said_nothing_changed(result):
            # What the modeller was told. One step back would be somebody else's, or an empty one (#418).
            _overtaken(f"a job after it, {this}, changed nothing, and Heron cannot tell what it left in AutoCAD's undo list")
        elif ok and outcome == "done":
            _last_change = {**entry, "created": created, "marked": marked, "views_since": 1 if zoomed else 0}
            _last_change["erased"] = list((counted or {}).get("erased_handles") or [])  # they are back when it is undone
            if job and job.bridge:
                # Two AutoCADs can both show Drawing1.dwg: the name alone does not say which (D-164).
                _last_change["pid"] = getattr(job.bridge, "pid", None)
                _last_change["since_event"] = getattr(job.bridge, "drawing_seq_at_begin", None)
            _last_change["trace"] = trace
            _last_change["no_trace"] = trace is not None and not trace
        elif outcome == "discarded":
            # Discard, or Undo the whole change (D-136): either way Heron went back to its mark.
            _nothing_to_undo(f"its last change, {this}, was taken back at the question in AutoCAD, so it is already gone")
        else:
            _nothing_to_undo(
                f"its last job, {this}, did not end cleanly ({outcome}), so what one undo step holds is not known"
            )
    elif risk is Risk.CHANGE and marked:
        # A mark with nothing after it (#209): it is now the newest UNDO mark, so UNDO Back for an
        # older job would stop at it and undo nothing, and with no new handles to check say "undone".
        _overtaken(f"a job after it, {this}, put an UNDO mark down and wrote nothing")
    elif risk in (Risk.ADMIN, Risk.PUBLISH) and wrote:
        # A raw command, AutoLISP or a save in between: no safe undo of what came before. Even one
        # counted as 0 objects: a layer, a style or a setting is not counted, and its own undo
        # group and settings may be the newest steps (#327).
        _overtaken(_came_after(tool, risk, entry))


def _said_nothing_changed(result: Any) -> bool:
    line = answers.split(result)[0] if isinstance(result, str) else None
    return line is not None and line.startswith(answers.NOTHING_CHANGED)


def _one_step(text: str) -> bool:
    """A sequence or saved command that says it ran exactly one step: then one UNDO step back is all of it (D-180).

    Not with a step beside it that only looked: that one may have left an empty undo step (a selection).
    """
    payload = _payload(text)
    return isinstance(payload, dict) and payload.get("ran") == 1 and not payload.get("failed") and not payload.get("only_looked")


def _came_after(tool: str, risk: Risk, entry: dict[str, Any]) -> str:
    """Why an Admin or Publish job leaves no safe undo of the change before it (#327)."""
    at = entry["at"]
    if tool == "autocad_run_lisp":
        return (
            f"an AutoLISP call came after it ({at}), and Heron cannot tell that it wrote nothing (layers, "
            "styles and settings are not counted), so one undo step back may be the AutoLISP instead"
        )
    if tool == "autocad_send_command":
        return f"a raw command came after it ({at}), so one undo step back may be that command instead"
    if risk is Risk.PUBLISH:
        return f"a save, an export or another file job came after it ('{entry['what']}', {at})"
    return f"'{entry['what']}' came after it ({at}), so one undo step back may be that instead"


def _nothing_to_undo(why: str) -> None:
    """Forget the last change and keep the one reason (#327): the newest change job cannot be undone."""
    global _last_change, _no_undo
    _last_change, _no_undo = None, why


def _overtaken(why: str) -> None:
    """A later job, or the undo itself, ends the last change's turn. With none there, the reason stays as it was."""
    last = _last_change
    if last is not None:
        _nothing_to_undo(f"its last change was '{last['what']}' ({last['at']}); {why}")


def why_no_undo() -> str:
    """Why there is nothing of Heron's own to undo: one reason, for the refusal and the activity list."""
    return _no_undo


def companion_state() -> dict[str, Any]:
    """What the Companion page shows, from what the gate already holds: no COM (D-71)."""
    return {
        "version": __version__,
        "conversation": bridge_module.CONVERSATION,
        "drawing": _last_drawing,
        "activity": activity(companion.MOST_ROWS),
        "last_change": None if _last_change is None or why_not_safe(_last_change) else last_change(),
    }


def activity(limit: int = 20) -> list[dict[str, Any]]:
    """What Heron did in this chat, newest first (reads are left out)."""
    return list(reversed(list(_activity)))[:limit]


def last_change() -> dict[str, Any] | None:
    """Heron's last change in this chat that is still safe to undo, or None."""
    return dict(_last_change) if _last_change else None


def view_moved() -> None:
    """A read turned the view for its own sake and put it back (D-160): steps in AutoCAD's undo list.

    Counted as a View job's zoom is (D-143), so "undo the last change" never undoes the view instead.
    """
    if _last_change is not None:
        _last_change["views_since"] += 1
        undo_trace.forget_the_view(_last_change.get("trace"))  # it is Heron's now, not a zoom of his


HIS_WORK = (
    "Heron's last change is not the newest one: the drawing changed after it (your own work, or another program), so "
    "undoing it could take your work with it."
)
NOT_KNOWN = (
    "Heron cannot tell whether the drawing changed since its last change (the plug-in in AutoCAD did not say, or is "
    "older than 1.5.0)."
)
NO_TRACE = (
    "Heron could not read how the drawing looked when that change ended (AutoCAD was most likely busy), so it cannot tell "
    "whether you changed or zoomed something since."
)
NO_MARK_AND_A_VIEW = (
    "Heron zoomed or showed objects since its last change (the Keep or Discard question zooms too), and Heron put no "
    "UNDO mark down before it, so one step back would undo the zoom instead."
)
NO_MARK_AND_HIS_LOOK = (
    "You zoomed, saved or looked at something else after Heron's last change, and Heron put no UNDO mark down before "
    "it (Ask to Keep was off), so one step back may undo the zoom instead."
)


def why_not_safe(last: dict[str, Any]) -> str | None:
    """Why undoing this last change could take something else, from what the gate has seen. None: nothing speaks against it."""
    if last.get("changed_since"):
        return HIS_WORK if last["changed_since"] == "yes" else NOT_KNOWN
    if last.get("no_trace"):
        return NO_TRACE
    if last["marked"]:
        return None
    if last["views_since"]:
        return NO_MARK_AND_A_VIEW
    return NO_MARK_AND_HIS_LOOK if last.get("looked_since") else None


def closed_since_last_change() -> bool:
    """Inside a job: was the drawing of Heron's last change closed since? Its undo list went with it (#418)."""
    last, job = _last_change, _current
    ask = getattr(job.bridge, "drawing_events", None) if job else None
    if last is None or ask is None or last.get("since_event") is None:
        return False
    history = ask(last["since_event"]) or {}
    return any(
        event.get("kind") in ("opened", "closed") and str(event.get("drawing") or "").casefold() == last["drawing"].casefold()
        for event in history.get("events") or []
    )


def check_before_undo(doc: Any) -> None:
    """On AutoCAD's thread, just before an UNDO is typed: the last look for work that is not Heron's (#418).

    What the plug-in did not see but the drawing shows, and what was counted since this job began, in which
    Heron has done nothing yet. It is kept: the next "undo that" refuses too. A busy AutoCAD goes up as busy
    and is asked again: nothing is typed yet.
    """
    last, job = _last_change, _current
    if last is None:
        return
    found = undo_trace.difference(last["trace"], undo_trace.read(doc)) if last.get("trace") else None
    counted = job.bridge.changes(job.id) if job and job.bridge and job.id else None
    if found == "changed" or (counted and any(int(counted.get(key, 0)) for key in ("added", "modified", "erased"))):
        last["changed_since"] = "yes"
    elif found == "another":
        last["changed_since"] = "not known"
    elif found == "looked":
        last["looked_since"] = True


def changed_by_modeller_since() -> bool | None:
    """Inside a job: did anything change between Heron's last change and now? None when the plug-in cannot tell."""
    known = _last_change.get("changed_since") if _last_change else None
    if known:
        return True if known == "yes" else None  # seen at an earlier job, and the plug-in may have forgotten it
    job = _current
    if job is None or job.bridge is None or job.id is None:
        return None
    return job.bridge.since_last(job.id)


def sees_his_commands() -> bool:
    """Inside a job, after changed_by_modeller_since: does this plug-in also tell when he only looked or typed a command?"""
    return isinstance(getattr(_current.bridge if _current else None, "looked_since", None), bool)


def looks_with_a_step(last: dict[str, Any]) -> int:
    """How many of Heron's looks since that change can have left an empty undo step.

    Inside a job, after changed_by_modeller_since: a plug-in since D-189 says that its own looks leave none (D-191).
    """
    clean = getattr(_current.bridge if _current else None, "looks_leave_no_step", False) is True
    return last.get("steps_since" if clean else "looks_since", 0)


def _is_there(doc: Any, handle: str) -> bool:
    try:
        doc.HandleToObject(handle)
        return True
    except Exception as exc:  # noqa: BLE001 - AutoCAD gives no erased object by its handle
        raise_if_busy(exc)
        return False


MOST_LOOKED_FOR = 20  # of the new and of the erased objects, after each UNDO: one that changed is enough


def as_it_stands(last: dict[str, Any], doc: Any) -> dict[str, Any]:
    """The change with only the objects an UNDO can still show: new ones that are there, erased ones that are not."""
    return {
        **last,
        "created": [h for h in last.get("created", [])[:MOST_LOOKED_FOR] if _is_there(doc, h)],
        "erased": [h for h in last.get("erased", [])[:MOST_LOOKED_FOR] if not _is_there(doc, h)],
    }


def can_see_it_undone(last: dict[str, Any]) -> bool:
    """Will an UNDO of this change show for certain? Only then may Heron go further back than one step.

    A new object, or a change to one, shows. Erased objects show only when the plug-in named them (D-162).
    """
    changes = last.get("changes") or {}
    if changes.get("erased") and not last.get("erased"):
        return False
    return any(changes.values())


def came_back(last: dict[str, Any], before: dict[str, Any] | None, doc: Any) -> bool | None:
    """After an UNDO: did something of the drawing come back? None when this change leaves nothing Heron can see.

    Its own objects first: a new one is gone, an erased one is there again. The plug-in's count comes after them,
    because an object that comes back whole is in no count of it. A layer, a style or a setting shows as a
    difference between ``before`` (undo_trace.read) and now.
    """
    if any(not _is_there(doc, handle) for handle in last.get("created", [])):
        return True
    if any(_is_there(doc, handle) for handle in last.get("erased", [])):
        return True
    job = _current
    counted = job.bridge.changes(job.id) if job and job.bridge and job.id else None
    if counted and any(int(counted.get(key, 0)) for key in ("added", "modified", "erased")):
        return True
    if undo_trace.difference(before, undo_trace.read(doc)) == "changed":
        return True
    return False if counted is not None and any((last.get("changes") or {}).values()) else None


def _ms(started: float) -> int:
    return int((time.monotonic() - started) * 1000)


def _record(
    tool: str, risk: Risk, drawing: str, ok: bool, outcome: str, started: float, message: str = "",
    told: str = "", counted: dict[str, Any] | None = None,
) -> None:
    """One audit line. A failure keeps only a reason word from a fixed list, never its message (D-67).

    told: how far a call had come when its chat stopped it. Nobody hears its answer, so the line also says what
    the plug-in counted (D-184).
    """
    fields: dict[str, Any] = {}
    if not ok and outcome != "cancelled":
        fields["reason"] = audit.reason_of(message) or "other"
    if told:
        fields["stopped"] = told
        if counted:
            fields["changes"] = {key: counted[key] for key in ("added", "modified", "erased")}
    audit.record(
        conversation=bridge_module.CONVERSATION,
        tool=tool,
        risk=risk.value,
        drawing=drawing,
        ok=ok,
        outcome=outcome,
        ms=_ms(started),
        **fields,
    )
