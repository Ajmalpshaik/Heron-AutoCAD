"""Which AutoCAD Heron works in, when more than one is connected (D-49).

COM hands this server whichever AutoCAD registered first, which is not
always the one the modeller means: two versions side by side, or Civil and
plain AutoCAD. A change landing in the other one, without a word, is the
worst outcome there is. So (the idea is Heron AI for Revit's session
binding, its docs/25):

- One AutoCAD connected to Heron (its Heron button pressed): Heron works in
  that one, whichever COM would have given.
- Two or more connected and none picked: nothing is sent until the chat picks
  one with autocad_use_autocad.
- The picked one closes or disconnects: Heron stops and says so. It never
  moves on to another AutoCAD by itself.
- A job that is running stays in the AutoCAD it began in, whatever is
  connected or disconnected meanwhile (D-164).
- None connected: COM's own choice, and the gate says "press Heron".

The answer is read from the address files the Heron button writes, so it
costs no COM call. It is kept for a moment, because a tool asks for the
AutoCAD several times per call.
"""

from __future__ import annotations

import re
import threading
import time
from typing import Any

from .errors import AutocadError

NOTHING_SENT = "Nothing was sent to AutoCAD."
_lock = threading.Lock()
_chosen: int | None = None
_seen: tuple[float, list[dict[str, Any]]] = (0.0, [])
_job_in: int | None = None  # the AutoCAD the job now running began in
_worked_in: int | None = None  # the AutoCAD the last call went to, to say so when Heron must ask
FRESH = 1.0  # seconds a look at the address files is reused

# ACADVER's first two numbers, as a modeller says them.
YEARS = {"23.1": 2020, "24.0": 2021, "24.1": 2022, "24.2": 2023, "24.3": 2024, "25.0": 2025, "25.1": 2026, "26.0": 2027}


def connected() -> list[dict[str, Any]]:
    """Every AutoCAD whose Heron button is pressed, newest look at most FRESH seconds old."""
    global _seen
    from . import diagnose  # diagnose imports the bridge, which imports nothing of ours

    with _lock:
        stamp, found = _seen
        if time.monotonic() - stamp < FRESH:
            return list(found)
    found = diagnose.connected_autocads()
    with _lock:
        _seen = (time.monotonic(), found)
    return list(found)


def forget() -> None:
    """Drop the pick and the cached look (tests, and a fresh server)."""
    global _chosen, _seen, _job_in, _worked_in
    with _lock:
        _chosen = _job_in = _worked_in = None
        _seen = (0.0, [])


def chosen() -> int | None:
    return _chosen


def worked_in() -> int | None:
    """The AutoCAD this chat's last call went to, or None."""
    return _worked_in


def stay_in(pid: int | None) -> None:
    """The gate, around one job: it goes on in this AutoCAD until the gate says None (D-164).

    Heron asks which AutoCAD is meant many times during a job. Asked anew each
    time, a Heron pressed in a second AutoCAD would stop the job half way, and
    the first one disconnected would send the rest of it to the second. One
    picked for the chat still stops the job when it is disconnected (D-49).
    """
    global _job_in
    _job_in = pid


def named(acad: dict[str, Any]) -> str:
    """'AutoCAD 2027', or its own version number when that is not one Heron knows."""
    version = str(acad.get("acad_version") or "")
    number = re.match(r"\s*(\d+\.\d+)", version)
    return f"AutoCAD {YEARS.get(number.group(1), version) if number else version or '?'}"


def describe(acad: dict[str, Any]) -> str:
    """'AutoCAD 2027 with Plan.dwg in front (process 4242)', without the drawing when it is not known."""
    drawing = acad.get("drawing")
    front = "" if drawing is None else f" with {drawing} in front" if drawing else " with no drawing open"
    return f"{named(acad)}{front} (process {acad['pid']})"


def with_drawings(found: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Each AutoCAD with the drawing in front of it, asked of its plug-in: two of the same year look alike (D-164).

    "drawing" is its file name, "" when none is open, None when the plug-in
    cannot say. Only when a modeller must choose: it is one short wait per AutoCAD.
    """
    from .bridge import Bridge, bridge_enabled

    if not bridge_enabled():
        return [{**acad, "drawing": None} for acad in found]
    return [{**acad, "drawing": Bridge(acad["pid"]).front_drawing()} for acad in found]


def _listing(found: list[dict[str, Any]]) -> str:
    return "; ".join(describe(acad) for acad in with_drawings(found))


def find(pid: int) -> dict[str, Any]:
    """The connected AutoCAD with this process number, looked at now. Raises when there is none."""
    global _seen
    with _lock:
        _seen = (0.0, [])  # look again, now
    found = connected()
    match = next((acad for acad in found if acad["pid"] == pid), None)
    if match is None:
        raise AutocadError(
            f"No AutoCAD connected to Heron has process {pid}. "
            + (f"Connected: {_listing(found)}." if found else "None is connected: press Heron in AutoCAD first.")
        )
    return match


def choose(pid: int) -> dict[str, Any]:
    """Pick the AutoCAD to work in. Raises when it is not connected to Heron."""
    global _chosen
    match = find(pid)
    with _lock:
        _chosen = pid
    return match


def let_go(pids: list[int]) -> tuple[list[int], str]:
    """Let go of this chat's own hold on these AutoCADs (#343, D-165): (the ones let go, the rest in words).

    Only ever this chat's own: the plug-in in each decides, by the chat that
    asks. Freeing another chat's stays the modeller's, with Free this AutoCAD.
    """
    from .bridge import Bridge

    done: list[int] = []
    said: list[str] = []
    for pid in pids:
        try:
            released, state = Bridge(pid).release()
        except AutocadError as exc:
            said.append(f"Process {pid}: {exc}")
            continue
        if released:
            done.append(pid)
        elif released is None:
            said.append(
                f"Process {pid} runs an older Heron plug-in, which does not say whether this chat was holding it; "
                "it does not hold it now."
            )
        elif state == "yours":
            said.append(f"Process {pid}: a job of this chat is still running there, so it is kept until that ends.")
        else:
            said.append(f"This chat was not holding process {pid}.")
    return done, " ".join(said)


def target() -> int | None:
    """The process Heron must work in, or None to take COM's own choice.

    Raises AutocadError, ending "Nothing was sent to AutoCAD.", when it cannot
    say which without asking.
    """
    global _worked_in
    from .bridge import bridge_enabled

    if _job_in is not None and _job_in != _chosen:
        return _job_in  # a picked one is looked at below: disconnected, it stops the job as it always did
    if not bridge_enabled() and _chosen is None:
        return None
    found = connected()
    pids = [acad["pid"] for acad in found]
    if _chosen is not None:
        if _chosen in pids:
            _worked_in = _chosen
            return _chosen
        raise AutocadError(
            f"The AutoCAD Heron was working in (process {_chosen}) has closed or was disconnected. "
            "Heron never moves on to another AutoCAD by itself. Press Heron in that AutoCAD again, "
            "or pick another with autocad_use_autocad. " + NOTHING_SENT
        )
    if len(pids) > 1:
        before = f"This chat worked in process {_worked_in} until now. " if _worked_in in pids else ""
        raise AutocadError(
            f"{len(pids)} AutoCADs are connected to Heron: {_listing(found)}. {before}Heron will not guess "
            "which one you mean. Ask which, then call autocad_use_autocad with its process number "
            "(Bridge Status on the Heron tab shows it in each AutoCAD). " + NOTHING_SENT
        )
    _worked_in = pids[0] if pids else None
    return _worked_in
