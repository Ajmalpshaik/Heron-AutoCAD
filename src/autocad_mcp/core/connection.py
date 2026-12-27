"""The COM link to a running AutoCAD.

AutoCAD's Automation interface is an out-of-process, single-threaded-apartment
COM server. Two consequences shape this module:

1. Every COM call must happen on one thread that has called CoInitialize.
   FastMCP tools run on asyncio's event loop, so all COM work is marshalled
   onto a single dedicated worker thread via ``run()``.

2. AutoCAD rejects calls while it is busy — a modal dialog is up, the user is
   mid-command, a regen is running. That is transient and must be retried, not
   reported as a failure. It is retried at two levels: one refused COM call is
   asked again by the worker thread's message filter (message_filter.py), and
   a whole tool is re-run by ``_with_retry`` while nothing has been written.

A chat can stop a call (Esc, Stop, a host's time-out). The worker thread cannot
be interrupted, so each piece of a job's work carries a ticket (``Work``): a
piece called off is skipped, or ends before its first write; one that has begun
to write is finished, and the gate waits for it (D-184).
"""

from __future__ import annotations

import asyncio
import queue
import sys
import threading
import time
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from pathlib import PureWindowsPath
from typing import Any, TypeVar

import pythoncom
import win32com.client

from . import message_filter, processes
from .errors import (
    AutocadError,
    CalledOff,
    OutcomeUnknown,
    StaleDispatchError,
    com_message,
    explain_get_failure,
    explain_set_failure,
    is_busy,
    is_dispatch_failure,
    is_retryable,
    raise_if_busy,
)

T = TypeVar("T")

PROG_ID = "AutoCAD.Application"

RETRY_ATTEMPTS = 40
RETRY_DELAY = 0.25
# The retry also stops at this many seconds: with the message filter one
# refused attempt can itself take a few seconds, and 40 of them would not.
RETRY_WINDOW = 10.0

# Space selector accepted by tools.
MODEL_SPACE = "model"
PAPER_SPACE = "paper"



def check_property_sets(cls: Any) -> None:
    """Make a refused property set say why, instead of reading as a busy AutoCAD (#270, D-149).

    pywin32's late-bound object answers every property it cannot set with
    "Property '<x>' can not be set.", busy or not. Wrapped here, that one error
    is looked into by ``errors.explain_set_failure``: a property the object does
    not have, or a value it turns down, becomes PropertyRefused at once; a busy
    AutoCAD still goes up as before and is asked again. Every other set is
    untouched. Safe to call twice.
    """
    plain = cls.__setattr__
    if getattr(plain, "heron_checked", False):
        return

    def __setattr__(self: Any, name: str, value: Any) -> None:  # noqa: N807 - it is the method
        try:
            plain(self, name, value)
        except AttributeError as failure:
            explain_set_failure(self, name, value, failure)

    __setattr__.heron_checked = True  # type: ignore[attr-defined]
    cls.__setattr__ = __setattr__


check_property_sets(win32com.client.CDispatch)


def check_member_gets(cls: Any) -> None:
    """Make a get of a member the object lacks say so, instead of reading as a busy AutoCAD (#280, D-153).

    pywin32's late-bound object answers a member it cannot resolve with
    "AutoCAD.AcDbLine.Radius", busy or not. Wrapped here, only a get that has
    already failed is looked into (``errors.explain_get_failure``): one the
    object does not have becomes MemberMissing at once, an AttributeError still,
    so ``hasattr`` and ``getattr`` defaults are unchanged. A busy AutoCAD goes up
    as before and is asked again. A get that works costs one Python frame, no
    COM call. Safe to call twice.
    """
    plain = getattr(cls, "__getattr__", None)
    if plain is None or getattr(plain, "heron_checked", False):
        return

    def __getattr__(self: Any, name: str) -> Any:  # noqa: N807 - it is the method
        try:
            return plain(self, name)
        except AttributeError as failure:
            explain_get_failure(self, name, failure)
            raise  # explain_get_failure always raises; this is never reached

    __getattr__.heron_checked = True  # type: ignore[attr-defined]
    cls.__getattr__ = __getattr__


check_member_gets(win32com.client.CDispatch)

def which_drawing(doc: Any) -> tuple[int, str] | None:
    """An open drawing by its window's number (0: not given) and its full path or name; None when it says neither."""

    def read(name: str) -> Any:
        try:
            return getattr(doc, name)
        except Exception as exc:  # noqa: BLE001 - this one it will not say
            raise_if_busy(exc)
            return None

    window = read("HWND")
    found = (window if type(window) is int else 0, str(read("FullName") or read("Name") or ""))
    return found if any(found) else None


class Pin:
    """The one drawing a job may work in: the one the gate checked (D-197). Used on the COM worker only.

    The modeller, or another call of the chat, can bring another drawing to the front between that check and
    the tool's own ``get_doc``: a circle of a played job was drawn there (rows CC6 and CG5). The window's number
    says it is the same drawing after a Save As, the name after its window was pulled out or docked.
    """

    def __init__(self, name: str, window: int = 0) -> None:
        self.name, self.window, self._writes = name, window, _writes

    def check(self, doc: Any) -> None:
        """Raise when ``doc`` is another drawing. One that will not say which it is passes, as before."""
        found = which_drawing(doc)
        if found is None:
            return
        window, name = found
        if not (self.window and window == self.window) and name and name.casefold() != self.name.casefold():
            sent = "Nothing was sent to AutoCAD." if _writes == self._writes else "What was not done yet was not sent to AutoCAD."
            raise AutocadError(
                f"Another drawing came to the front while this began: it is for {PureWindowsPath(self.name).name}, and "
                f"{PureWindowsPath(name).name} is in front now. {sent} Bring {PureWindowsPath(self.name).name} to the front, "
                "call autocad_status, and ask again."
            )
        self.window, self.name = window or self.window, name or self.name


class Ticket:
    """One piece of work on the COM worker, and whether its chat still wants it.

    puts_back: given while a tool was already ending because its chat stopped
    it, so it puts back what the tool had set. That is always done.
    """

    def __init__(self, puts_back: bool = False) -> None:
        self._lock = threading.Lock()
        self._puts_back = puts_back
        self._off = self._writing = False
        self.pin: Pin | None = None  # the drawing its job may work in

    def call_off(self) -> None:
        with self._lock:
            self._off = not self._puts_back

    def off(self) -> bool:
        """Called off, and nothing of it is written: it may still end here."""
        with self._lock:
            return self._off and not self._writing

    def may_write(self) -> bool:
        """Asked before a write. True from the first write on: what has begun is finished."""
        with self._lock:
            if not self._off:
                self._writing = True
            return self._writing

    @property
    def writing(self) -> bool:
        with self._lock:
            return self._writing

    def not_begun(self) -> None:
        """The write asked for was turned away whole: a stop that came meanwhile holds for the next try."""
        with self._lock:
            self._writing = False


class Work:
    """The pieces of one job that are with the COM worker (D-184). Used on the event loop only."""

    def __init__(self) -> None:
        self._open: dict[Ticket, asyncio.Future] = {}
        self.pin: Pin | None = None  # set by the gate for a job that belongs to one drawing (D-197)

    def add(self, ticket: Ticket, over: asyncio.Future) -> None:
        ticket.pin = self.pin
        self._open[ticket] = over

    def over(self, ticket: Ticket) -> None:
        over = self._open.pop(ticket, None)
        if over is not None and not over.done():
            over.set_result(None)

    @property
    def going_on(self) -> bool:
        return bool(self._open)

    def call_off(self) -> None:
        """What is with the worker writes nothing any more, unless it has begun to or puts back what the tool had set."""
        for ticket in self._open:
            ticket.call_off()

    async def settled(self) -> None:
        """Return when nothing of this job is with the worker any more."""
        while self._open:
            await asyncio.wait(list(self._open.values()))


_work: ContextVar[Work | None] = ContextVar("heron_work", default=None)


@contextmanager
def work_of_a_job() -> Iterator[Work]:
    """Everything ``run`` is given inside, by the tool and its steps, belongs to one job."""
    work = Work()
    token = _work.set(work)
    try:
        yield work
    finally:
        _work.reset(token)


class _ComWorker:
    """Runs every COM call on one dedicated apartment thread.

    A single thread rather than a pool: AutoCAD's interface is
    apartment-threaded, so marshalling the same document across threads is both
    slower and a source of spurious rejections.
    """

    def __init__(self) -> None:
        self._jobs: queue.Queue[tuple[Callable[[], Any], Callable[[bool, Any], None], Ticket | None]] = queue.Queue()
        self._thread = threading.Thread(
            target=self._loop, name="autocad-com", daemon=True
        )
        self._started = False
        self._lock = threading.Lock()

    def _ensure_started(self) -> None:
        with self._lock:
            if not self._started:
                self._thread.start()
                self._started = True

    def _loop(self) -> None:
        pythoncom.CoInitialize()
        # A call AutoCAD turns away while busy is asked again, not failed
        # (2026-11-18). Refused by Windows? Then everything works as before.
        message_filter.install()
        try:
            while True:
                fn, tell, ticket = self._jobs.get()
                message_filter.new_job()  # each job gets the filter's whole wait
                _attempt.ticket = ticket
                try:
                    ok, result = True, fn()
                except BaseException as exc:  # noqa: BLE001 - relayed to the caller
                    ok, result = False, exc
                finally:
                    _attempt.ticket = None
                tell(ok, result)
                fn = tell = ticket = result = None  # nothing of a finished piece is kept while waiting for the next
        finally:  # pragma: no cover - daemon thread outlives the process
            pythoncom.CoUninitialize()

    def post(self, fn: Callable[[], Any], tell: Callable[[bool, Any], None], ticket: Ticket | None = None) -> None:
        """Queue ``fn``; ``tell(ok, its result or its error)`` is called on the worker thread and must not raise."""
        self._ensure_started()
        self._jobs.put((fn, tell, ticket))

    def submit(self, fn: Callable[[], T]) -> T:
        """Run ``fn`` on the worker and wait for it on this thread."""
        reply: queue.Queue = queue.Queue(maxsize=1)
        self.post(fn, lambda ok, result: reply.put((ok, result)))
        ok, result = reply.get()
        if ok:
            return result
        raise result


_worker = _ComWorker()


_attempt = threading.local()
_writes = 0
_busy = 0


def write_count() -> int:
    """How many writes have started since the server started (the gate compares)."""
    return _writes


def busy_count() -> int:
    """How many calls ended in a busy AutoCAD since the server started (the gate compares, #47)."""
    return _busy


def note_busy() -> None:
    """Record that a call ended because AutoCAD stayed busy, so the gate can say where AutoCAD is (#47).

    ``_with_retry`` calls it for its own two busy endings; a tool that waits
    out a busy AutoCAD itself (autocad_run_lisp's read of the answer) calls it too.
    """
    global _busy
    _busy += 1


_selections = 0


def count_selection() -> None:
    """A selection is made over COM. One that finds something leaves an empty undo step in AutoCAD (live, 2026-12-27)."""
    global _selections
    _selections += 1


def selections() -> int:
    """How many selections were made over COM since the server started."""
    return _selections


def mark_writing(unknown: str | None = None) -> None:
    """Record that the current attempt has started changing the drawing.

    Called by ``undo_mark`` on the worker thread. From then on a busy signal
    is no longer safe to retry: the first try may already have drawn part of
    the work. ``unknown`` is the "Outcome unknown" sentence to give then, for
    a write that is not a drawing (an UNDO sent as a command, #42).

    Raises CalledOff when the chat stopped the call and nothing is written yet.
    """
    about_to_write()
    _attempt.writing = True
    _attempt.unknown = unknown
    count_write()


def about_to_write() -> None:
    """Raise CalledOff when the chat stopped this call and nothing of it is written yet (D-184).

    ``mark_writing`` asks it. By itself, with ``count_write`` after the write,
    it is for a write that a busy AutoCAD turns down whole and that may be
    asked again: setting a variable.
    """
    ticket = getattr(_attempt, "ticket", None)
    if ticket is not None and not ticket.may_write():
        raise CalledOff


def count_write() -> None:
    """Record that something was written, for the gate (``write_count``)."""
    global _writes
    _writes += 1


@contextmanager
def one_write() -> Iterator[None]:
    """One write that is no change to a drawing's objects: a save, a file, a style, another drawing (#417, D-184).

    A stopped call does not begin it. It counts once it is done, so the gate knows that it is there; a failed one
    counts only when nobody can say how it ended. A busy AutoCAD may be asked again, unlike after ``mark_writing``:
    until it takes the request nothing is begun, so a call stopped between two tries writes nothing.
    """
    ticket = getattr(_attempt, "ticket", None)
    begun = ticket is not None and ticket.writing
    about_to_write()
    try:
        yield
    except BaseException as exc:
        if isinstance(exc, AutocadError) and str(exc).startswith("Outcome unknown"):
            count_write()
        elif ticket is not None and not begun and is_retryable(exc):
            ticket.not_begun()
        raise
    count_write()


def _worked_in() -> int | None:
    """The process number of the AutoCAD this chat last worked in, or None. A look at a variable, no more."""
    from . import sessions

    return sessions.worked_in()


def _not_answering(pid: int | None, window: float, last: BaseException) -> str:
    """What is known when AutoCAD's COM interface did not answer (#328, D-175): gone, or running and silent.

    Only facts: Windows says whether the process is there, and the plug-in,
    whose pipe has a thread of its own, whether it answers and in which command
    AutoCAD is. Why COM did not answer is not known, so no cause is named.
    """
    from . import answers, bridge

    lost = f"Lost the COM connection to AutoCAD and could not re-establish it within {window:.0f}s"
    details = f"(details: {last})"
    if pid is None:
        return (
            f"{lost}. Heron cannot tell whether AutoCAD is still running, so look at it. If it is there, let what it is doing "
            "finish and close any open box, then try again. If it has closed, start it, open the drawing and press Heron. "
            f"{details}"
        )
    program = processes.program(pid)
    if bridge._alive(pid) is False or (program is not None and not program.startswith("acad")):
        return (
            f"{lost}: it is no longer running (process {pid}). Start AutoCAD, open the drawing (it may offer a recovered "
            f"copy) and press Heron, then try again. {details}"
        )
    plugin, look = "", "look in AutoCAD for an open box, close it or press Esc, then try again."
    if bridge.bridge_enabled():
        try:
            reply = bridge.Bridge(pid).call("ping")
        except AutocadError:
            plugin = " Heron's plug-in did not answer either."
            look = "look in AutoCAD for an open box, an error or a recovery box; close it or press Esc, then try again."
        else:
            where = answers.busy_where("command" in reply, reply.get("command"))
            plugin = f" Heron's plug-in in it does answer{': ' + where if where else ''}."
    return (
        f"AutoCAD is still running (process {pid}) but {NO_ANSWER} for {window:.0f}s.{plugin} Let what it is doing finish, or "
        f"{look} {details}"
    )


# Said when AutoCAD runs and its COM interface is silent; answers.line knows it by these words.
NO_ANSWER = "did not answer Heron"


def _with_retry(fn: Callable[[], T]) -> T:
    """Call ``fn``, retrying for as long as AutoCAD reports it is busy.

    Only while nothing has been written: once a write began, a busy signal
    becomes OutcomeUnknown instead of a second run. At most RETRY_ATTEMPTS
    tries and RETRY_WINDOW seconds, whichever comes first.
    """
    last: BaseException | None = None
    before = _worked_in()  # a closed AutoCAD is forgotten on the first try
    started = time.monotonic()
    ticket = getattr(_attempt, "ticket", None)
    for _ in range(RETRY_ATTEMPTS):
        if ticket is not None and ticket.off():
            raise CalledOff
        _attempt.writing = False
        _attempt.unknown = None
        try:
            return fn()
        except BaseException as exc:  # noqa: BLE001
            if not is_retryable(exc):
                raise
            if getattr(_attempt, "writing", False):
                note_busy()
                raise OutcomeUnknown(getattr(_attempt, "unknown", None)) from exc
            last = exc
            if is_dispatch_failure(exc):
                # The cached pointer, or an object reached through it, stopped
                # resolving members. Drop it so the next attempt rebuilds from
                # a fresh dispatch rather than retrying against the same
                # broken one. A plain busy signal needs no such reset.
                invalidate()
            if time.monotonic() - started >= RETRY_WINDOW:
                break
            time.sleep(RETRY_DELAY)

    window = max(time.monotonic() - started, RETRY_DELAY)
    if last is not None and is_dispatch_failure(last):
        raise AutocadError(_not_answering(_worked_in() or before, window, last))
    note_busy()
    raise AutocadError(
        f"AutoCAD stayed busy for {window:.0f}s and never accepted the request. "
        "This almost always means a dialog box is open or a command is waiting "
        "for input. Switch to AutoCAD, press Esc to cancel any running command, "
        "close any open dialog, then try again. "
        f"(last COM error: {com_message(last) if last else 'unknown'})"
    )


async def run(fn: Callable[[], T]) -> T:
    """Execute a COM callable on the worker thread without blocking the loop.

    Every tool funnels its COM work through here, so thread affinity and retry
    are handled in exactly one place.

    No thread but the worker's own waits for it: that one is a daemon, so a
    piece AutoCAD holds on to never keeps the server from closing (D-184).
    """
    loop = asyncio.get_running_loop()
    answer: asyncio.Future = loop.create_future()
    ticket, work = Ticket(isinstance(sys.exc_info()[1], asyncio.CancelledError)), _work.get()
    if work is not None:
        work.add(ticket, loop.create_future())

    def told(ok: bool, result: Any) -> None:
        if work is not None:
            work.over(ticket)
        if answer.done():
            return  # the chat stopped waiting for it
        if ok:
            answer.set_result(result)
        elif isinstance(result, StopIteration):
            answer.set_exception(RuntimeError(f"StopIteration: {result}"))  # a future takes no StopIteration
        else:
            answer.set_exception(result)

    def tell(ok: bool, result: Any) -> None:
        try:
            loop.call_soon_threadsafe(told, ok, result)
        except RuntimeError:
            pass  # the server has closed: nobody is left to tell

    _worker.post(lambda: _with_retry(fn), tell, ticket)
    return await answer


class _AppCache:
    """Holds the AutoCAD Application object between calls.

    Re-dispatching per call is slow across an out-of-process boundary, so the
    pointer is kept — but it goes stale when AutoCAD closes, and pywin32's
    dynamic dispatch can also stop resolving property names while AutoCAD is
    busy. Both are handled by probing on each access and, when the probe fails
    for any reason other than a plain busy signal, dropping the pointer and
    asking the retry loop for another attempt with a fresh one.
    """

    def __init__(self) -> None:
        self.app: Any = None
        self.pid: int | None = None  # the process self.app belongs to, when known

    def _dispatch(self, launch_if_needed: bool, target: int | None = None) -> Any:
        if target is not None:
            # A particular AutoCAD (D-49, D-164): under the name Heron's plug-in gave it, else COM's
            # first choice if it is that one, else through one of its open drawings.
            busy: BaseException | None = None
            for look in (_by_heron_name, _first_started, _app_of_process):
                try:
                    found = look(target)
                except BaseException as exc:  # noqa: BLE001 - only "busy" matters, and only if none finds it
                    if not is_busy(exc):
                        raise
                    # Often another AutoCAD, with a box open: it never hides the one that is meant.
                    busy = busy or exc
                    continue
                if found is not None:
                    return found
            if busy is not None:
                raise busy
            raise AutocadError(_unreachable(target))
        try:
            return win32com.client.GetActiveObject(PROG_ID)
        except BaseException as exc:  # noqa: BLE001
            raise_if_busy(exc)  # an AutoCAD is there, only busy: never "none running"
            if not launch_if_needed:
                raise AutocadError(
                    "No running AutoCAD instance was found. Start AutoCAD and "
                    "open a drawing, then try again. If AutoCAD is already open "
                    "it may still be loading, or it may be running elevated (as "
                    "Administrator) while this server is not — COM cannot "
                    f"connect across that boundary. (details: {com_message(exc)})"
                ) from exc

        try:
            app = win32com.client.Dispatch(PROG_ID)
            app.Visible = True
            return app
        except BaseException as exc:  # noqa: BLE001
            raise AutocadError(
                "Could not start AutoCAD via COM. Verify AutoCAD is installed "
                "and has been run at least once, so its Automation interface is "
                f"registered. (details: {com_message(exc)})"
            ) from exc

    def get(self, launch_if_needed: bool = False) -> Any:
        from . import sessions

        target = sessions.target()
        if self.app is not None and target is not None and self.pid != target:
            self.app = None  # the pointer is to another AutoCAD than the one to work in
        if self.app is None:
            self.app = self._dispatch(launch_if_needed, target)
            self.pid = target if target is not None else None

        # Probe the property callers actually go through, not a cheaper one:
        # Documents is where a stale dispatch shows up first.
        try:
            _ = self.app.Documents.Count
            return self.app
        except BaseException as exc:  # noqa: BLE001
            self.app = None
            if is_retryable(exc):
                raise
            raise StaleDispatchError(
                f"AutoCAD's COM interface stopped answering ({exc})"
            ) from exc


def _pid_of(app: Any) -> int | None:
    try:
        import win32process

        return int(win32process.GetWindowThreadProcessId(int(app.HWND))[1])
    except BaseException as exc:  # noqa: BLE001
        raise_if_busy(exc)
        return None


# What Heron's plug-in calls its AutoCAD in Windows' list of running objects, before the
# process number (RunningObject.NameFor in the plug-in, D-164).
HERON_NAME = "Heron.AutoCAD."


def _by_heron_name(pid: int) -> Any:
    """That AutoCAD's Application under the name its plug-in listed it by on connect, or None.

    It needs no saved drawing and asks no other AutoCAD. The process number is
    checked all the same: a name alone is never proof. Worker-thread only.
    """
    try:
        table = pythoncom.GetRunningObjectTable()
        unknown = table.GetObject(pythoncom.CreateItemMoniker("!", f"{HERON_NAME}{pid}"))
        app = win32com.client.Dispatch(unknown.QueryInterface(pythoncom.IID_IDispatch))
        return app if _pid_of(app) == pid else None
    except BaseException as exc:  # noqa: BLE001 - not listed (an older plug-in), or closing
        raise_if_busy(exc)
        return None


def _first_started(pid: int) -> Any:
    """The AutoCAD Windows gives when asked for "the running one", if it is that one, else None."""
    try:
        first = win32com.client.GetActiveObject(PROG_ID)
        return first if _pid_of(first) == pid else None
    except BaseException as exc:  # noqa: BLE001 - none is running, or it is closing
        raise_if_busy(exc)
        return None


def _unreachable(pid: int) -> str:
    """Why that connected AutoCAD could not be reached, and what the modeller does about it."""
    from . import sessions

    acad = next((found for found in sessions.connected() if found["pid"] == pid), {})
    start = f"Heron could not reach the AutoCAD it works in (process {pid}) through Windows: "
    mine = processes.elevated()
    if acad.get("elevated") not in (None, mine) and mine is not None:
        one = "it runs as Administrator and this chat does not" if acad["elevated"] else "this chat runs as Administrator and it does not"
        why = f"{one}, and Windows keeps the two apart. Close the one that does and start it the normal way, then press Heron again."
    elif acad.get("running_object"):
        why = "it is connected to Heron but did not answer to its name. Press Heron in it twice (off, then on), then try again."
    else:
        why = (
            "Windows lists an AutoCAD by its saved drawings, and that one has none open. Open or save a drawing in it, then "
            "try again. Update Heron's plug-in and this is not needed any more."
        )
    return f"{start}{why} Nothing was sent to AutoCAD."


DRAWING_FILES = (".dwg", ".dxf", ".dwt", ".dws")


def _app_of_process(pid: int) -> Any:
    """That AutoCAD's Application, found through a drawing it has open, or None.

    Only the first AutoCAD started answers GetActiveObject. Every AutoCAD puts
    its open drawings in Windows' Running Object Table by file name, and a
    drawing knows its Application: with a plug-in of 1.10.0 or older that is
    the only way to the second one. An AutoCAD that is busy may be the one
    looked for: its refusal goes up when no drawing led there, so it is asked
    again and never reported as having no drawing open. Worker-thread only.
    """
    busy: BaseException | None = None
    try:
        rot = pythoncom.GetRunningObjectTable()
        context = pythoncom.CreateBindCtx(0)
        monikers = list(rot.EnumRunning())
    except BaseException:  # noqa: BLE001
        return None
    for moniker in monikers:
        try:
            name = str(moniker.GetDisplayName(context, None))
            if not name.lower().endswith(DRAWING_FILES):
                continue
            unknown = rot.GetObject(moniker)
            document = win32com.client.Dispatch(unknown.QueryInterface(pythoncom.IID_IDispatch))
            app = document.Application
            if _pid_of(app) == pid:
                return app
        except BaseException as exc:  # noqa: BLE001 - another program's entry, or a drawing closing
            if is_busy(exc):
                busy = busy or exc
            continue
    if busy is not None:
        raise busy
    return None


_cache = _AppCache()


def invalidate() -> None:
    """Drop the cached Application pointer so the next call re-dispatches."""
    _cache.app = None
    _cache.pid = None


def get_app(launch_if_needed: bool = False) -> Any:
    """The AutoCAD Application object. Worker-thread only."""
    return _cache.get(launch_if_needed=launch_if_needed)


def get_doc(launch_if_needed: bool = False) -> Any:
    """The active document, with a guiding error when there is none.

    In a job that belongs to one drawing it is that drawing, or a refusal: never another one that came to the
    front since the gate looked (D-197).
    """
    app = get_app(launch_if_needed=launch_if_needed)
    try:
        if app.Documents.Count == 0:
            raise AutocadError(
                "AutoCAD is running but has no drawing open. Open or create one "
                "first — autocad_create_drawing will make a new one."
            )
        doc = app.ActiveDocument
        pin = getattr(getattr(_attempt, "ticket", None), "pin", None)
        if pin is not None:
            pin.check(doc)
        return doc
    except AutocadError:
        raise
    except BaseException as exc:  # noqa: BLE001
        # Reaching the document failed after the probe passed, so the pointer
        # went stale between the two. Retry with a fresh one rather than
        # reporting a problem the user cannot act on.
        invalidate()
        if is_retryable(exc):
            raise
        raise StaleDispatchError(
            f"Could not reach the active drawing ({com_message(exc)})"
        ) from exc


def get_space(doc: Any, space: str = MODEL_SPACE) -> Any:
    """ModelSpace, or the paper space of the sheet on screen, for the given document.

    ``doc.PaperSpace`` can throw a bare Automation error with a sheet tab
    active (known limit 23, #39: autocad_add_table(space="paper") failed so).
    The sheet's own block holds the same objects and takes the same Add
    calls, so it is used then, and whenever COM's ActiveLayout is not the tab
    on screen. A busy AutoCAD is not a broken one: that error goes up to be
    retried.
    """
    if space != PAPER_SPACE:
        return doc.ModelSpace
    # COM's ActiveLayout can lag the tab on screen (D-125): then doc.PaperSpace is
    # another sheet's, or throws. The sheet CTAB names is the one the modeller sees (#39).
    lagging = sheet_on_screen(doc, only_if_lagging=True)
    if lagging is not None:
        return lagging.Block
    try:
        return doc.PaperSpace
    except BaseException as exc:  # noqa: BLE001 - the layout's block is tried next
        raise_if_busy(exc)
        try:
            layout = sheet_on_screen(doc) or doc.ActiveLayout
            if str(layout.Name) != "Model":
                return layout.Block
        except BaseException as inner:  # noqa: BLE001 - the first error says more
            raise_if_busy(inner)
        raise


def sheet_on_screen(doc: Any, only_if_lagging: bool = False) -> Any:
    """The sheet whose tab is on screen (CTAB), or None on the Model tab or when CTAB will not say.

    only_if_lagging: only when COM's ActiveLayout names another layout than CTAB
    does, which is when doc.PaperSpace cannot be trusted (#39, D-125). A busy
    AutoCAD goes up to be asked again.
    """
    try:
        tab = str(doc.GetVariable("CTAB") or "").strip()
    except BaseException as exc:  # noqa: BLE001 - CTAB unreadable: COM's own answer then
        raise_if_busy(exc)
        return None
    if not tab or tab.lower() == "model":
        return None
    if only_if_lagging:
        try:
            if str(doc.ActiveLayout.Name).strip().lower() == tab.lower():
                return None
        except BaseException as exc:  # noqa: BLE001 - ActiveLayout unreadable: CTAB decides
            raise_if_busy(exc)
    try:
        layouts = doc.Layouts
        for i in range(int(layouts.Count)):
            layout = layouts.Item(i)
            if str(layout.Name).strip().lower() == tab.lower():
                return layout
    except BaseException as exc:  # noqa: BLE001 - the layouts will not list: COM's own answer then
        raise_if_busy(exc)
    return None


def require_idle(doc: Any) -> None:
    """Fail early and clearly when AutoCAD is waiting for user input.

    Writing to a drawing while CMDACTIVE is set produces confusing partial
    results, so that state becomes an explicit instruction instead.
    """
    try:
        active = int(doc.GetVariable("CMDACTIVE"))
    except BaseException as exc:  # noqa: BLE001 - probing CMDACTIVE is best-effort
        raise_if_busy(exc)
        return
    if active:
        raise AutocadError(
            "AutoCAD is in the middle of a command and cannot accept new "
            "drawing operations. Switch to AutoCAD, press Esc to cancel it, "
            "then retry."
        )
