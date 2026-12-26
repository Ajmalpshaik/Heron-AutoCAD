"""What happened to the drawing Heron checked, from the plug-in's document events (#48, D-98).

The wrong-drawing guard (D-19) compares the drawing in front with the one
``autocad_status`` checked. Comparing names alone misses what happened in
between: the same drawing closed and opened again, AutoCAD restarted with it,
or a Save As that gave the checked drawing a new name. Since #48 the plug-in
records AutoCAD's document events as they happen (opened, came to the front,
saved, closed) with a number and an epoch per AutoCAD session, and the gate
asks for the events since its check. This module judges them; it is pure, so
it is tested offline:

- another AutoCAD session (restarted, or another AutoCAD) -> check again;
- the checked drawing was closed since -> check again, even when the same
  name is in front: it is a new copy in memory, perhaps changed on disk;
- the drawing in front was opened since the check (a Save As, then the old
  file opened again; or a second copy of it) -> check again;
- the checked drawing was saved under a new name and that name is in front
  -> the same drawing, the same units: the guard follows the new name;
- anything else -> the name compare decides, as before.

When the plug-in cannot tell (an older one) nothing here refuses: the guard
is exactly as it was before. When older events dropped off unread, what is
still there is judged, but a Save As is not followed on it. Names are compared
exactly (ignoring case): both sides give a saved drawing's full path and an
unsaved one's bare name, so a bare name never stands for a file elsewhere.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import PureWindowsPath
from typing import Any

from .bridge import NOTHING_SENT


@dataclass(frozen=True)
class Mark:
    """Where the plug-in's drawing log stood when Heron checked a drawing."""

    pid: int
    epoch: str
    seq: int


@dataclass(frozen=True)
class Verdict:
    """refusal: refuse with this sentence. follow: the checked drawing's new name (a Save As).

    seen: every event up to this number was judged and none spoke against the
    checked drawing, so the guard may move its mark here (None: leave it).
    """

    refusal: str | None = None
    follow: str | None = None
    seen: int | None = None


def short(drawing: str) -> str:
    """The file name alone, for a sentence."""
    return PureWindowsPath(str(drawing or "")).name or "no drawing"


def same(a: str, b: str) -> bool:
    """The plug-in's DrawingNames.Same: full paths match, or a bare name matches a file name."""
    a, b = str(a or ""), str(b or "")
    if a.casefold() == b.casefold():
        return True
    if not a or not b:
        return False
    bare = not _has_folder(a) or not _has_folder(b)
    return bare and short(a).casefold() == short(b).casefold()


def _has_folder(name: str) -> bool:
    return "\\" in name or "/" in name


def other_session(checked: str, current: str = "") -> str:
    """The refusal when the plug-in's events come from another AutoCAD session than Heron's check.

    Names both drawings (2026-12-02: the sentence named only the drawing
    checked in an earlier chat, so the modeller could not tell which drawing
    was meant) and says the one call that clears it.
    """
    if not current:
        now = "no drawing is in front now"
    elif _eq(current, checked):
        now = f"{short(current)} is in front now, the same name but opened in that new session"
    else:
        now = f"{short(current)} is in front now"
    return (
        f"Heron last checked {short(checked)}, and since then AutoCAD was started again, or another "
        f"AutoCAD is in front: {now}. Call autocad_status now. It checks "
        f"{short(current) if current else 'the drawing in front'} and gives its units; then call this "
        "tool again. " + NOTHING_SENT
    )


def _eq(a: str, b: str) -> bool:
    return str(a or "").casefold() == str(b or "").casefold()


def opened_since(current: str, at: str) -> str:
    when = f" at {at}" if at else ""
    return (
        f"{short(current)} was opened{when}, after Heron checked a drawing, so it is a new copy in "
        f"memory. Call autocad_status first, so Heron knows its units and the change goes where you "
        f"mean it. {NOTHING_SENT}"
    )


def closed_since(checked: str, at: str, current: str) -> str:
    when = f" at {at}" if at else ""
    if _eq(current, checked):
        what = f"{short(checked)} was closed{when} and opened again since Heron checked it"
    else:
        what = f"{short(checked)} was closed{when} since Heron checked it, and {short(current)} is in front now"
    return (
        f"{what}. Call autocad_status first, so Heron knows the units of the drawing open now and "
        f"the change goes where you mean it. {NOTHING_SENT}"
    )


def not_opened_here(path: str, history: dict[str, Any] | None) -> str:
    """Why ``path`` is not surely the drawing this job itself opened, or "" when it is (#309, D-175).

    ``history`` holds the events since the job began. Exactly one open of that
    path, no close of it, and it in front: then the units the job read are
    those of the copy in memory now. No open at all means AutoCAD only brought
    a drawing forward that was open before, which is the modeller's.
    """
    if history is None or history.get("lost") is True or history.get("active") is None:
        return "Heron's plug-in cannot tell what was opened in this job"
    kinds = [event.get("kind") for event in history.get("events") or [] if _eq(str(event.get("drawing") or ""), path)]
    if "opened" not in kinds:
        return "it was already open, so Heron did not open it"
    if kinds.count("opened") > 1 or "closed" in kinds:
        return "it was closed or opened again while Heron opened it"
    if not _eq(str(history["active"]), path):
        return "another drawing is in front now"
    return ""


def front_moved(drawing: str, history: dict[str, Any] | None) -> str | None:
    """The drawing in front now ("" for none) when it moved away from ``drawing`` (#165), else None.

    ``history`` holds the events since the job began. Only an event AutoCAD
    reported counts (a drawing came to the front, or the job's drawing
    closed), and a Save As of the job's drawing is the same drawing.
    """
    if history is None:
        return None
    name, moved = drawing, False
    for event in history.get("events") or []:
        kind, seen = event.get("kind"), str(event.get("drawing") or "")
        if kind == "saved" and event.get("was") and _eq(str(event["was"]), name):
            name = seen
        elif kind == "activated" or (kind == "closed" and _eq(seen, name)):
            moved = True
    front = history.get("active")
    if not moved or front is None or _eq(front, name):
        return None
    return str(front)


def switched_in_job(job_drawing: str, front: str, done: int) -> str:
    """The sequence's hint when another drawing came to the front between its steps (#165)."""
    now = f"{short(front)} is in front now" if front else "no drawing is in front now"
    return (
        f"The drawing in front changed after step {done}: this sequence works in {short(job_drawing)}, "
        f"and {now}. The steps before it are in {short(job_drawing)}; the rest were not run, so nothing "
        f"landed in the other drawing. Switch back to {short(job_drawing)}, call autocad_status, and "
        "run the rest."
    )


def judge(checked: str, current: str, mark: Mark | None, pid: int | None, history: dict[str, Any] | None) -> Verdict:
    """What the events since Heron's check say about a change to ``current``."""
    if mark is None or history is None:
        return Verdict()
    if pid != mark.pid or history.get("epoch") != mark.epoch:
        return Verdict(refusal=other_session(checked, current))
    # Some dropped off unread: what is left is still judged, but nothing is
    # followed on it, and the mark stays, so the name compare decides the rest.
    lost = history.get("lost") is True
    name, renamed = checked, False
    for event in history.get("events") or []:
        if int(event.get("seq") or 0) <= mark.seq:
            continue
        kind, drawing, at = event.get("kind"), str(event.get("drawing") or ""), str(event.get("at") or "")
        if kind == "saved" and event.get("was") and _eq(str(event["was"]), name):
            name, renamed = drawing, True
        elif kind == "closed" and _eq(drawing, name):
            return Verdict(refusal=closed_since(name, at, current))
        elif kind == "opened" and _eq(drawing, current):
            return Verdict(refusal=opened_since(current, at))
    if lost:
        return Verdict()
    seen = int(history.get("seq") or 0) or None
    if renamed and _eq(current, name) and not _eq(current, checked):
        return Verdict(follow=current, seen=seen)
    return Verdict(seen=seen)
