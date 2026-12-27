"""The Python end of the Heron bridge to the plug-in inside AutoCAD.

The plug-in (autocad/Heron.AutoCAD.Bridge) owns whether AutoCAD is connected
and which padlocks are open. This module finds the plug-in serving the AutoCAD
we are attached to, and asks it before and after every tool call:

- The plug-in writes an address file per AutoCAD process when the user presses
  Heron, and deletes it on disconnect. No file means not connected.
- Each request is one JSON line over a current-user named pipe, carrying the
  session token from that file, and gets one JSON line back.

Every refusal ends with NOTHING_SENT, and that sentence is true: refusals are
raised before any COM work starts.
"""

from __future__ import annotations

import hashlib
import json
import os
import socket
import uuid
from pathlib import Path, PureWindowsPath
from typing import Any

import pywintypes
import win32api
import win32con
import win32event
import win32file
import win32pipe
import win32process
import winerror

from . import processes
from .errors import AutocadError
from .folders import heron_local

PROTOCOL_VERSION = 1
NOTHING_SENT = "Nothing was sent to AutoCAD."
NOT_CONNECTED = (
    "AutoCAD is not connected to Heron. Press the Heron button on the Heron tab "
    "in AutoCAD (or type HERON). " + NOTHING_SENT
)

# The host's own id for the chat. Claude Code gives every MCP server it starts
# for a chat this variable, and the same value again when that chat is
# reopened after a restart (D-61).
HOST_CHAT_VARIABLE = "CLAUDE_CODE_SESSION_ID"


def conversation_id(environ: Any = None, *, follow_host_chat: bool = False) -> str:
    """Which chat this process speaks for, to the plug-in's one-chat hold (D-61).

    1. HERON_CONVERSATION_ID, when set: a script or a developer fixes it.
    2. Only for the MCP server itself (follow_host_chat): the host's chat id,
       hashed, so a chat reopened after a restart is the same chat and keeps
       its hold. Two chats have two ids, so they still never share one.
    3. Otherwise a new id, so a command-line script run from inside a chat
       never takes that chat's hold by accident.
    """
    env = os.environ if environ is None else environ
    fixed = str(env.get("HERON_CONVERSATION_ID") or "").strip()
    if fixed:
        return fixed
    if follow_host_chat:
        session = str(env.get(HOST_CHAT_VARIABLE) or "").strip()
        if session:
            return hashlib.sha256(("heron-conversation:" + session).encode("utf-8")).hexdigest()[:32]
    return uuid.uuid4().hex


# A script that imports these modules is its own chat. The server switches to
# the host's chat id at start (follow_host_chat, called from server.main).
CONVERSATION = conversation_id()


def follow_host_chat() -> str:
    """The MCP server, at start: speak for the host's chat when the host names one (D-61)."""
    global CONVERSATION
    CONVERSATION = conversation_id(follow_host_chat=True)
    return CONVERSATION
CLIENT = os.environ.get("HERON_CLIENT_ID") or socket.gethostname()

CALL_TIMEOUT = 5.0
KEEP_TIMEOUT = 600.0
# A fillet or a super hatch on a big model can take a while; the plug-in itself
# gives up only on work AutoCAD never started (30 s). autocad_publish_pdf waits longer (publish.PUBLISH_TIMEOUT).
RUN_TIMEOUT = 300.0

# The first plug-in that does its own operations (D-40).
RUN_SINCE = "1.2.0"
OLD_PLUGIN = (
    f"This needs Heron's plug-in {RUN_SINCE} or newer in AutoCAD, and the one running is older. "
    "Install the newest Heron release (AutoCAD closed), then start AutoCAD again. " + NOTHING_SENT
)
# The first plug-in that presses a button a job named for a box it expects (#101).
EXPECT_SINCE = "1.7.0"
OLD_EXPECT = (
    f"Naming a button for a box needs Heron's plug-in {EXPECT_SINCE} or newer in AutoCAD, and the one "
    "running is older. Install the newest Heron release (AutoCAD closed), or call without expect_box: "
    "the box would then be cancelled. " + NOTHING_SENT
)
# The first plug-in that reads a whole drawing itself, in one go (D-114):
# count_entities and entity_extents. An older one is read over COM instead.
READS_SINCE = "1.8.0"
# The release that carries the reads in one go that came after 1.8.1 (D-155):
# the block counts (D-127), lengths and texts (D-134), block attributes (D-138),
# the standards check's object facts (D-145) and the objects a layer merge
# moves (D-147), and the space filter (DXF 410) on these reads (#269, D-151).
# Plug-ins 1.8.0 and 1.8.1 say they do not have the operations, and refuse 410
# as the operation's own refusal ("filters a read only by ..."); either way
# _shared.faster_read answers None. For the seven reads the tool then reads
# over COM, with the same answer (D-114); the extents preview, which uses 410,
# then frames EXTMIN/EXTMAX (or PEXTMIN/PEXTMAX) as before 1.9.0, which can
# still reach an erased object (D-151, D-154). Such a plug-in is still asked:
# one built from source between 1.8.1 and 1.9.0 says 1.8.1 and may have them.
READS_1_9_SINCE = "1.9.0"
READS_1_9 = frozenset({"block_references", "block_definitions", "entity_lengths", "entity_texts", "block_attributes",
                       "entity_properties", "layer_objects"})
# Reads in one go that came after the newest release, in a release whose number
# is not known yet: a tool that uses one names no plug-in it is faster from.
# Once released, they leave this set and the release that carries them is
# named, as READS_1_9 was.
NEWER_READS: frozenset[str] = frozenset()
RUN_UNKNOWN = (
    "Outcome unknown: Heron in AutoCAD did not answer within {seconds:.0f} s, so the operation may "
    "still have run. Look at the drawing before trying again. (details: {details})"
)
RUN_BROKEN = (
    "Outcome unknown: the connection to Heron in AutoCAD broke before it answered, so the operation may "
    "still have run. Look whether AutoCAD is still there, and at the drawing, before trying again. (details: {details})"
)


# How an "in use" refusal starts (Texts.InUseStart in the plug-in), and what the server adds to one from a
# plug-in of 1.10.0 or older, which does not say how to get in (#316, D-165).
IN_USE = "This AutoCAD is in use by another chat."
IN_USE_OLDER = (
    f"{IN_USE} It frees itself after 3 quiet minutes. To free it now, press Free this AutoCAD on the Heron tab in "
    f"AutoCAD (or type HERONFREE). {NOTHING_SENT}"
)
# How long the server waits for a word about another AutoCAD (its drawing in front): said only to help choose.
GLANCE_TIMEOUT = 1.0

# send_quiet refusals that must end the job's input, never fall back to COM:
# the modeller's stop (D-51), another drawing in front since begin (#48), and
# input AutoCAD did not get to in time (abandoned, never typed later).
QUIET_STOPS = {"Stopped", "Drawing", "NotStarted"}
# The plug-in waits up to 10 s for AutoCAD to get to quiet input; this waits longer.
QUIET_TIMEOUT = 20.0
# Asking for the events after this number returns none: just the epoch and the newest number.
LATEST = 2**53


def _int(value: Any) -> int:
    return value if isinstance(value, int) and not isinstance(value, bool) else 0


# ``refused_by`` when a request went out and no answer came: the plug-in may have done it.
NO_ANSWER = "NoAnswer"
UNHEARD_TIMEOUT = 2.0  # seconds; the call that timed out is over, so this one must not hold it up


class BridgeRefused(AutocadError):
    """The plug-in said no, or could not be asked. Nothing reached AutoCAD.

    ``refused_by`` is the plug-in's own word for what said no ("InUse", "Changes",
    "Stopped"...), or "" when it was not the plug-in (not connected, no answer).
    """

    def __init__(self, message: str, refused_by: str = "") -> None:
        super().__init__(message)
        self.refused_by = refused_by


class PipeUnavailable(OSError):
    """The plug-in's pipe could not be opened, so no request went out."""


def bridge_enabled() -> bool:
    """False only when a developer switched the bridge off (HERON_AUTOCAD_BRIDGE=off)."""
    return os.environ.get("HERON_AUTOCAD_BRIDGE", "on").strip().lower() not in {
        "off",
        "0",
        "false",
        "no",
    }


def older(version: str | None, since: str) -> bool:
    """True only when version is known and comes before since ('1.7.0' < '1.8.0').

    An empty or unreadable version is not "older": the plug-in is asked, and
    one without the operation says so itself.
    """

    def parts(text: str) -> tuple[int, ...]:
        found: list[int] = []
        for piece in text.strip().split(".")[:3]:
            digits = "".join(ch for ch in piece if ch.isdigit())
            if not digits:
                break
            found.append(int(digits))
        return tuple(found)

    have = parts(version or "")
    return bool(have) and have < parts(since)


def bridges_dir() -> Path:
    return heron_local() / "bridges"


def acad_pid(app: Any) -> int:
    """The process id behind a COM AutoCAD.Application, from its main window."""
    _, pid = win32process.GetWindowThreadProcessId(int(app.HWND))
    return pid


def _alive(pid: int) -> bool | None:
    """Is that process there? False only when Windows says it is gone; None when there is no telling.

    "Access denied" is not "gone" (D-184). By default Windows keeps a normal program only from writing to one run
    as Administrator; whether it may look is then up to that process's own access list, which comes from who
    started it (Microsoft, "Mandatory Integrity Control" and "Process Security and Access Rights"). Heron's pipe
    tells instead: a connected plug-in has one, and a Windows service that got a crashed AutoCAD's number has
    not (D-164).
    """
    try:
        handle = win32api.OpenProcess(win32con.PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
    except pywintypes.error as exc:
        if exc.winerror == winerror.ERROR_INVALID_PARAMETER:
            return False  # no process has this number
        return True if _has_pipe(pid) else None
    try:
        return win32process.GetExitCodeProcess(handle) == 259  # STILL_ACTIVE
    finally:
        win32api.CloseHandle(handle)


def _has_pipe(pid: int) -> bool:
    """Heron's plug-in in that process has its pipe open. Nothing is connected to, and nothing is waited for."""
    try:
        win32pipe.WaitNamedPipe(rf"\\.\pipe\heron.autocad.{pid}", 1)
    except pywintypes.error as exc:
        return exc.winerror != winerror.ERROR_FILE_NOT_FOUND  # any other answer is about a pipe that is there
    return True


def clear_left_over(path: Path) -> None:
    """Delete the address file of an AutoCAD that is gone. Not being able to changes nothing."""
    try:
        path.unlink()
    except OSError:
        pass


def _ensure_sentence(message: str) -> str:
    message = (message or "Heron in AutoCAD refused the request.").strip()
    return message if message.endswith(NOTHING_SENT) else f"{message} {NOTHING_SENT}"


def _refusal(reply: dict) -> BridgeRefused:
    """The plug-in's no, in its own words; an older plug-in's "in use" also says how to get in."""
    message, by = str(reply.get("message", "")), str(reply.get("refusedBy") or "")
    if by == "InUse" and "Free this AutoCAD" not in message:
        message = IN_USE_OLDER
    return BridgeRefused(_ensure_sentence(message), by)


class Bridge:
    """The plug-in of one AutoCAD process."""

    def __init__(self, pid: int) -> None:
        self.pid = pid
        self.drawing_seq_at_begin: int | None = None
        # Whether he zoomed or saved since Heron's last change, as the last since_last heard it. None: not told (1.10.0).
        self.looked_since: bool | None = None
        # Heron's own looks leave no step in AutoCAD's undo list, says the plug-in (D-189, D-191). An older one is silent.
        self.looks_leave_no_step = False
        # Did the last Keep or Discard question zoom (D-136)? True until the plug-in says not.
        self.keep_zoomed = True

    def find(self) -> dict | None:
        """The address file, or None when this AutoCAD is not connected.

        A file whose process is gone is left over from a crash: it is deleted,
        so the next AutoCAD to reuse nothing of it starts clean. So is one whose
        process number now belongs to another program (D-164). Never on a doubt.
        """
        path = bridges_dir() / f"{self.pid}.json"
        if not path.is_file():
            return None
        alive = _alive(self.pid)
        if not alive:
            if alive is False:
                clear_left_over(path)
            return None
        try:
            address = json.loads(path.read_text(encoding="utf-8-sig"))
        except (OSError, ValueError):
            return None
        if not isinstance(address, dict):
            return None
        if processes.is_another(self.pid, address):
            clear_left_over(path)
            return None
        return address if address.get("pipeName") and address.get("token") else None

    def _request(self, op: str, fields: dict[str, Any]) -> tuple[str, dict]:
        address = self.find()
        if address is None:
            raise BridgeRefused(NOT_CONNECTED)
        request = {
            "op": op,
            "token": address["token"],
            "client": CLIENT,
            "conversation": CONVERSATION,
            "protocolVersion": PROTOCOL_VERSION,
            **fields,
        }
        return address["pipeName"], request

    def call(self, op: str, timeout: float = CALL_TIMEOUT, **fields: Any) -> dict:
        pipe, request = self._request(op, fields)
        try:
            return _exchange(pipe, request, timeout)
        except TimeoutError:
            raise BridgeRefused(
                f"Heron in AutoCAD did not answer within {timeout:.0f} s. AutoCAD may "
                "be busy: press Esc in AutoCAD and try again. " + NOTHING_SENT,
                NO_ANSWER,
            ) from None
        except (pywintypes.error, OSError, ValueError) as exc:
            raise BridgeRefused(
                "Could not reach Heron in AutoCAD. Press the Heron button to "
                f"connect again. (details: {exc}) " + NOTHING_SENT,
                "" if isinstance(exc, PipeUnavailable) else NO_ANSWER,
            ) from exc

    def begin(
        self, tool: str, risk: str, summary: str, drawing: str, timeout: float = CALL_TIMEOUT
    ) -> tuple[str, bool]:
        """Ask to start a job: (job id, will the plug-in ask Keep or Discard). Raises BridgeRefused."""
        job = uuid.uuid4().hex[:12]
        try:
            reply = self.call(
                "begin",
                timeout=timeout,
                job=job,
                tool=tool,
                risk=risk,
                summary=summary,
                drawing=drawing,
            )
        except BridgeRefused as exc:
            if exc.refused_by == NO_ANSWER:
                self._unheard(job)
            raise
        if not reply.get("ok"):
            raise _refusal(reply)
        seq = reply.get("drawingSeq")
        # Where the plug-in's drawing log stood at begin (#165); None from an older plug-in.
        self.drawing_seq_at_begin = seq if isinstance(seq, int) and not isinstance(seq, bool) else None
        return job, reply.get("askToKeep") is True

    def _unheard(self, job: str) -> None:
        """Tell the plug-in that its answer to this begin never came, so the job is not left running there.

        The plug-in knows it by itself when it could not write the answer, but not
        when the answer was already in the pipe as the wait ended (#421). Not an
        "end": one that overtook the begin would leave its save guard on. Never
        raises; an older plug-in does not know the word and goes on as before.
        """
        try:
            self.call("unheard", timeout=UNHEARD_TIMEOUT, job=job)
        except AutocadError:
            pass

    def end(
        self, job: str, ok: bool, outcome: str, summary: str, ms: int, marked: bool = False, wrote: bool | None = None
    ) -> None:
        """Tell the plug-in the job finished. Never raises: the work is already done.

        ``marked``: Heron really put an UNDO mark down before the job. The
        palette's Undo goes back to it only then; it never guesses (#206).
        ``wrote``: the job wrote something, so what the plug-in counted may be
        its own; one that wrote nothing leaves the modeller's work his (D-184).
        """
        said = {} if wrote is None else {"wrote": wrote}
        try:
            self.call("end", job=job, ok=ok, outcome=outcome, summary=summary, ms=ms, marked=marked, **said)
        except AutocadError:
            pass

    def send_quiet(self, job: str, lines: list[str]) -> bool:
        """Have the plug-in type these lines into AutoCAD with echo off.

        True when the plug-in took them, and also when the request went out
        and no answer came: the plug-in may have typed them, so they must
        never be typed again over COM (that would draw the batch twice). False
        when it refused (no running change job, a line longer than it types,
        an older plug-in without this op) or the pipe would not open, so
        nothing was typed: the caller then sends them itself. Raises
        BridgeRefused for the modeller's emergency stop (D-51), for another
        drawing having come to the front during the job (#48), and for input
        AutoCAD did not get to in time: input meant for one drawing is never
        typed into another over COM instead. The plug-in answers once AutoCAD
        got to the lines, so its answer is the truth.
        """
        try:
            pipe, request = self._request("send_quiet", {"job": job, "lines": lines})
        except AutocadError:
            return False
        try:
            reply = _exchange(pipe, request, QUIET_TIMEOUT)
        except PipeUnavailable:
            return False
        except (TimeoutError, pywintypes.error, OSError, ValueError):
            return True  # sent, unanswered: maybe typed, so never typed a second time
        stop = reply.get("refusedBy")
        if stop in QUIET_STOPS:
            message = str(reply.get("message", ""))
            # The stop refuses before anything; the other two come mid-job, after work that stays.
            raise BridgeRefused(_ensure_sentence(message) if stop == "Stopped" else message or "Heron typed none of this input.")
        return reply.get("ok") is True

    def quiet_limit(self) -> int | None:
        """The longest line the plug-in types through send_quiet, from its ping (#45).

        None when it does not say (a plug-in older than this, or one that
        cannot be asked): the batch then keeps the pieces COM was measured with.
        """
        try:
            reply = self.call("ping")
        except AutocadError:
            return None
        limit = reply.get("quietLimit")
        if reply.get("ok") is not True or isinstance(limit, bool) or not isinstance(limit, int) or limit <= 0:
            return None
        return limit

    def drawing_events(self, since: int = 0) -> dict[str, Any] | None:
        """What happened to the drawings in this AutoCAD after event ``since`` (#48).

        {"epoch", "seq", "active" (None when the plug-in cannot tell), "lost",
        "events": [{"seq", "kind", "drawing", "was", "at"}]}, events oldest
        first; kind is opened, activated, saved or closed, and "was" is the
        old name of a drawing saved under a new one. None when the plug-in
        cannot tell (an older one, or it could not be asked). Never raises.
        """
        try:
            reply = self.call("drawings", since=max(0, int(since)))
        except AutocadError:
            return None
        if reply.get("ok") is not True or reply.get("known") is not True:
            return None
        events = []
        for item in reply.get("events") or []:
            if not isinstance(item, dict):
                continue
            events.append(
                {
                    "seq": _int(item.get("seq")),
                    "kind": str(item.get("kind") or ""),
                    "drawing": str(item.get("drawing") or ""),
                    "was": str(item.get("was") or ""),
                    "at": str(item.get("at") or ""),
                }
            )
        active = reply.get("active")
        return {
            "epoch": str(reply.get("epoch") or ""),
            "seq": _int(reply.get("seq")),
            "active": str(active) if isinstance(active, str) else None,
            "lost": reply.get("lost") is True,
            "events": events,
        }

    def front_drawing(self, timeout: float = GLANCE_TIMEOUT) -> str | None:
        """The file name of the drawing in front in this AutoCAD (D-164): "" when none is open, None when it cannot tell.

        Only to help a modeller tell two AutoCADs apart. Answered on the
        plug-in's pipe thread and takes no hold, so it asks nothing of an
        AutoCAD that is busy or in use by another chat. Never raises.
        """
        try:
            reply = self.call("drawings", timeout=timeout, since=LATEST)
        except AutocadError:
            return None
        active = reply.get("active")
        if reply.get("ok") is not True or reply.get("known") is not True or not isinstance(active, str):
            return None
        return PureWindowsPath(active).name

    def release(self) -> tuple[bool | None, str]:
        """Let go of this chat's own hold on this AutoCAD (#343, D-165): (let go, whose it is now).

        The plug-in frees only the hold of the chat that asks, never another's,
        and not under this chat's own running job. True: let go. False: it was
        not this chat's to let go, or its job still runs; the second value then
        says "free", "yours" or "other". None: a plug-in of 1.10.0 or older took
        the request and does not say. Raises BridgeRefused when it could not be asked.
        """
        reply = self.call("release")
        if reply.get("ok") is not True:
            raise _refusal(reply)
        hold = reply.get("hold")
        state = str(hold.get("state") or "") if isinstance(hold, dict) else ""
        released = reply.get("released")
        return (released if isinstance(released, bool) else None), state

    def drawing_mark(self) -> tuple[str, int] | None:
        """(epoch, number of the newest drawing event) now, or None when the plug-in cannot tell (#48)."""
        history = self.drawing_events(since=LATEST)
        if history is None or not history["epoch"]:
            return None
        return history["epoch"], history["seq"]

    def since_last(self, job: str) -> bool | None:
        """Did anything change in the drawing between Heron's previous change job and this one (D-54)?

        None when the plug-in cannot tell (older plug-in, not reachable).
        ``looked_since`` then says whether he only looked, with one that tells it.
        """
        self.looked_since = None
        try:
            reply = self.call("since_last", job=job)
        except AutocadError:
            return None
        if reply.get("ok") is not True or reply.get("known") is not True:
            return None
        looked = reply.get("lookedSince")
        self.looked_since = looked if isinstance(looked, bool) else None
        self.looks_leave_no_step = reply.get("looksLeaveNoStep") is True
        return reply.get("changedSince") is True

    def padlocks(self) -> dict[str, Any] | None:
        """The padlocks as this AutoCAD holds them in memory (D-59), or None when it cannot tell.

        None too for a plug-in older than 1.6.0, whose ping does not say. "held"
        lists the padlocks a Windows policy holds off (D-60).
        """
        try:
            reply = self.call("ping")
        except AutocadError:
            return None
        locks, held = reply.get("padlocks"), reply.get("held")
        if not isinstance(locks, dict):
            return None
        held = held if isinstance(held, dict) else {}
        return {
            "changes": locks.get("changes") is True,
            "publish": locks.get("publish") is True,
            "admin": locks.get("admin") is True,
            "ask_to_keep": locks.get("askToKeep") is True,
            # A plug-in of 1.8.0 or older does not say, and always asks (D-50).
            "erase_question": locks.get("eraseQuestion") is not False,
            # This PC's administrator key starts the erase question off (D-123).
            "erase_question_off_at_start": held.get("eraseQuestionOff") is True,
            "held": [name for name in ("changes", "publish", "admin") if held.get(name) is True],
        }

    def current_command(self) -> tuple[bool, str | None]:
        """Which command this AutoCAD's active drawing is in, from the plug-in's command tracker (#47).

        (True, "HATCH"); (True, None) when it is in no command; (False, None)
        when the plug-in cannot tell (one older than this does not say, or it
        could not be asked). Answered on the plug-in's pipe thread, so it works
        while AutoCAD itself is busy. Never raises.
        """
        try:
            reply = self.call("ping")
        except AutocadError:
            return False, None
        if reply.get("ok") is False or "command" not in reply:
            return False, None
        command = reply.get("command")
        return True, (str(command).strip() or None) if command else None

    def still_working(self, job: str) -> None:
        """Say that this job goes on (D-184). Never raises.

        The plug-in ends a job nothing was heard of for 20 minutes, and lets
        another chat in. A plug-in of 1.10.0 or older takes it as a plain ping.
        """
        try:
            self.call("ping", job=job)
        except AutocadError:
            pass

    def ends_lost_jobs(self) -> bool:
        """True when this plug-in ends the job of a chat that has gone by itself, once AutoCAD is idle (D-165).

        Its ping says whose hold it is since the same version; 1.10.0 and older
        say nothing and wait for the end for good. False when it cannot tell.
        """
        try:
            return isinstance(self.call("ping").get("hold"), dict)
        except AutocadError:
            return False

    def stopped(self) -> bool:
        """True when the modeller pressed the emergency stop (HERONSTOP). False if it cannot tell."""
        try:
            return self.call("ping").get("stopped") is True
        except AutocadError:
            return False

    def run(self, job: str, operation: str, args: dict[str, Any], timeout: float = RUN_TIMEOUT) -> dict:
        """Have the plug-in do one of its own operations (D-40); what it did.

        Three ways it can go wrong, each said differently:

        - Not tried (no job, an older plug-in, not connected, the pipe would not
          open): BridgeRefused, ending "Nothing was sent to AutoCAD."
        - Tried and refused by AutoCAD: AutocadError in the plug-in's words,
          which end "Nothing was changed." (it keeps nothing of a failed one).
        - No answer in time, or the pipe broke: the work may still have run, so
          it is "Outcome unknown", never "nothing was sent".
        """
        pipe, request = self._request("run", {"job": job, "operation": operation, "args": args})
        try:
            reply = _exchange(pipe, request, timeout)
        except TimeoutError:
            raise AutocadError(RUN_UNKNOWN.format(seconds=timeout, details="no answer")) from None
        except PipeUnavailable as exc:
            raise BridgeRefused(
                f"Could not reach Heron in AutoCAD. Press the Heron button to connect again. (details: {exc}) "
                + NOTHING_SENT
            ) from exc
        except (pywintypes.error, OSError, ValueError) as exc:
            raise AutocadError(RUN_BROKEN.format(details=exc)) from exc
        if reply.get("ok") is True:
            result = reply.get("result")
            return result if isinstance(result, dict) else {}
        message = str(reply.get("message", ""))
        if reply.get("refusedBy") == "Operation":
            raise AutocadError(message or "AutoCAD refused the operation. Nothing was changed.")
        if reply.get("refusedBy") == "BadRequest" and "does not know the request 'run'" in message:
            raise BridgeRefused(OLD_PLUGIN)
        raise _refusal(reply)

    def changes(self, job: str) -> dict | None:
        """What the job really did, counted by the plug-in from AutoCAD's events (D-50).

        None when it was not counted, the plug-in is older, or it could not be
        asked. Never raises: the work is already done. "objects" names the
        changed and erased ones by type, handle and the command AutoCAD was in
        (D-162); not there from a plug-in of 1.10.0 or older.
        """
        try:
            reply = self.call("changes", job=job)
        except AutocadError:
            return None
        if reply.get("ok") is not True or reply.get("counted") is not True:
            return None
        found = {
            "added": int(reply.get("added", 0)),
            "modified": int(reply.get("modified", 0)),
            "erased": int(reply.get("erased", 0)),
            "erased_handles": [str(h) for h in reply.get("erasedHandles", [])],
        }
        objects = _counted_objects(reply.get("objects"))
        if objects:
            found["objects"] = objects
        return found

    def expect_dialog(self, job: str, title: str, button: str) -> str | None:
        """Tell the plug-in this job expects one box: press ``button`` on a box titled exactly ``title``, once (#101).

        None when the plug-in took it; otherwise why not, ending "Nothing was
        sent to AutoCAD." (the caller sends nothing then). Only an Admin job is
        allowed: the plug-in refuses any other level.
        """
        try:
            reply = self.call("expect_dialog", job=job, title=title, button=button)
        except AutocadError as exc:
            return str(exc)
        if reply.get("ok") is True:
            return None
        message = str(reply.get("message", ""))
        if reply.get("refusedBy") == "BadRequest" and "does not know the request" in message:
            return OLD_EXPECT
        return _ensure_sentence(message)

    def dialogs(self, job: str) -> list[dict]:
        """The boxes AutoCAD showed during this job that the plug-in closed (D-66).

        Each is {"title", "pressed" ("Cancel" | "No" | "Esc" | "OK" | "Close" | "none"), "closed"
        (True, False, or None when not known yet)}. Empty when there were none,
        the plug-in is older, or it could not be asked. Never raises.
        """
        try:
            reply = self.call("dialogs", job=job)
        except AutocadError:
            return []
        boxes = reply.get("dialogs") if reply.get("ok") is True else None
        if not isinstance(boxes, list):
            return []
        found = []
        for box in boxes:
            if not isinstance(box, dict):
                continue
            closed = box.get("closed")
            found.append(
                {
                    "title": str(box.get("title") or "a box with no title"),
                    "pressed": str(box.get("pressed") or "Esc"),
                    "closed": closed if isinstance(closed, bool) else None,
                    "asked": box.get("asked") is True,
                }
            )
        return found

    def ask_erase(self, job: str, summary: str, whole: bool = False) -> dict:
        """Ask the modeller about what was erased while the job ran; the plug-in brings them back unless kept.

        {"answer": "keep_erased" | "restored" | "undo_whole" | "nothing_erased" | "unknown",
        "restored": int, "asked": bool}. "unknown" means the plug-in could not be asked: the objects may still
        be erased. "asked" is False only when the plug-in kept them erased without asking,
        because the erase question is off (D-50, D-123); then "off_by" says who turned it off:
        "settings" (the modeller's click) or "policy" (this PC's administrator key). A plug-in
        of 1.8.0 or older does not say, and always asked.

        ``whole``: the job replaced objects and Heron holds its UNDO mark (D-136). The plug-in
        asks "Keep the change, or undo the whole change?", brings nothing back, and answers
        "undo_whole" for anything but a clear keep; the caller then goes back to its mark. An
        older plug-in ignores it and brings them back ("restored").
        """
        extra = {"whole": True} if whole else {}
        try:
            reply = self.call("ask_erase", timeout=KEEP_TIMEOUT, job=job, summary=summary, **extra)
        except AutocadError:
            return {"answer": "unknown", "restored": 0}
        if reply.get("ok") is not True:
            return {"answer": "unknown", "restored": 0}
        answer = reply.get("answer")
        result = {
            "answer": answer if answer in {"keep_erased", "restored", "undo_whole", "nothing_erased"} else "unknown",
            "restored": int(reply.get("restored", 0)),
            "asked": reply.get("asked") is not False,
        }
        if result["asked"] is False:
            result["off_by"] = "policy" if reply.get("offBy") == "policy" else "settings"
        if reply.get("message"):
            result["message"] = str(reply["message"])
        return result

    def ask_keep(self, job: str, summary: str, handles: list[str]) -> str:
        """keep | discard | keep_rest, or "unknown" when the plug-in could not answer.

        Only a clear "discard" may undo anything: a broken pipe is not the
        modeller saying no, so it comes back as "unknown" and the change stays.
        Sets ``keep_zoomed``: False only when the plug-in said its question did
        not zoom (D-136), so no undo step stands after the job; an older plug-in
        does not say, and is taken as having zoomed.
        """
        self.keep_zoomed = True
        try:
            reply = self.call(
                "ask_keep", timeout=KEEP_TIMEOUT, job=job, summary=summary, handles=handles
            )
        except AutocadError:
            return "unknown"
        self.keep_zoomed = reply.get("zoomed") is not False
        answer = reply.get("answer")
        return answer if answer in {"keep", "discard", "keep_rest"} else "unknown"


def _counted_objects(rows: Any) -> list[dict[str, Any]]:
    """The changes reply's optional "objects" list, each row checked; what cannot be read is left out (D-162)."""
    found = []
    for row in rows if isinstance(rows, list) else []:
        if not isinstance(row, dict) or row.get("what") not in ("modified", "erased"):
            continue
        kind, count, handles = row.get("type"), row.get("count"), row.get("handles")
        if not isinstance(kind, str) or not kind or type(count) is not int or count < 1:
            continue
        found.append({
            "what": row["what"], "type": kind, "count": count, "during": str(row.get("during") or ""),
            "handles": [str(h) for h in handles] if isinstance(handles, list) else [],
        })
    return found


def _exchange(pipe_name: str, request: dict, timeout: float) -> dict:
    """Send one JSON line, read one JSON line, all within ``timeout`` seconds."""
    path = rf"\\.\pipe\{pipe_name}"
    ms = max(1, int(timeout * 1000))
    try:
        handle = _open(path, ms)
    except pywintypes.error as exc:
        # Nothing has gone out yet: the caller may say "nothing was sent".
        raise PipeUnavailable(str(exc)) from exc
    event = win32event.CreateEvent(None, True, False, None)
    try:
        _overlapped_write(handle, event, (json.dumps(request) + "\n").encode("utf-8"), ms)
        data = b""
        while not data.endswith(b"\n"):
            data += _overlapped_read(handle, event, ms)
        return json.loads(data.decode("utf-8"))
    finally:
        win32api.CloseHandle(event)
        win32file.CloseHandle(handle)


def _open(path: str, ms: int) -> Any:
    def create() -> Any:
        return win32file.CreateFile(
            path,
            win32file.GENERIC_READ | win32file.GENERIC_WRITE,
            0,
            None,
            win32file.OPEN_EXISTING,
            win32file.FILE_FLAG_OVERLAPPED,
            None,
        )

    try:
        return create()
    except pywintypes.error as exc:
        if exc.winerror != 231:  # ERROR_PIPE_BUSY
            raise
        win32pipe.WaitNamedPipe(path, ms)
        return create()


def _wait(handle: Any, overlapped: Any, ms: int) -> int:
    if win32event.WaitForSingleObject(overlapped.hEvent, ms) == win32event.WAIT_TIMEOUT:
        win32file.CancelIo(handle)
        raise TimeoutError
    return win32file.GetOverlappedResult(handle, overlapped, False)


def _overlapped_write(handle: Any, event: Any, payload: bytes, ms: int) -> None:
    overlapped = pywintypes.OVERLAPPED()
    overlapped.hEvent = event
    win32event.ResetEvent(event)
    win32file.WriteFile(handle, payload, overlapped)
    _wait(handle, overlapped, ms)


def _overlapped_read(handle: Any, event: Any, ms: int) -> bytes:
    overlapped = pywintypes.OVERLAPPED()
    overlapped.hEvent = event
    win32event.ResetEvent(event)
    buffer = win32file.AllocateReadBuffer(65536)
    win32file.ReadFile(handle, buffer, overlapped)
    count = _wait(handle, overlapped, ms)
    if count == 0:
        raise OSError("Heron in AutoCAD closed the connection")
    return bytes(buffer[:count])
