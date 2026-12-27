"""What Heron did in this chat, and undoing its last change (D-54).

The idea is Heron AI for Revit's activity pane and guarded "undo Heron's last
change" (its D-157): the undo is sent only when nothing else changed the
drawing since Heron's change, so the modeller's own work is never undone by
it. The plug-in says whether anything changed in between; the gate knows
what Heron itself did since.
"""

from __future__ import annotations

import asyncio
from typing import Annotated, Any

from pydantic import Field

from ..core import gate, sessions, undo_trace
from ..core.connection import get_doc, mark_writing, require_idle, run
from ..core.drawing_events import short
from ..core.errors import AutocadError, OutcomeUnknown, raise_if_busy
from ..core.registry import dumps, mcp, tool_errors, tool_meta

# How many UNDO steps back Heron goes for one change of its own: each of its looks since can have left up to
# two empty ones (live, 2026-12-26: a list one, a text search two), and never more than this.
EMPTY_STEPS_A_LOOK = 2
MOST_STEPS_BACK = 12
MOST_NAMED = 600  # handles in one list: more made the answer too long for a chat


@mcp.tool(name="autocad_activity", **tool_meta("What Heron Did", read_only=True, idempotent=True))
@tool_errors
async def autocad_activity(
    limit: Annotated[int, Field(ge=1, le=50, description="How many of the latest jobs to list.")] = 10,
) -> str:
    """List what Heron did in this chat, newest first: each change, its drawing and what it made.

    Each entry: when, the tool, what it was, the drawing, the outcome (done,
    discarded, failed, refused), the handles it created (at most 200 of a job;
    "created_count" says how many, and older jobs of a long list say only
    that) and what the plug-in counted (added, modified, erased). Reads are
    left out. Pass handles to autocad_show to put a job's objects on screen.
    Says also whether Heron's last change can still be undone with
    autocad_undo_last, and if not, why.

    Returns:
        str: JSON: {"jobs": [...], "undo_last": {"possible": bool, "what": str,
             "why": str (only when it is not possible)}}

    Examples:
        - Use when: "what have you done so far?" or "what did that last step make?"
        - Use when: "show me what you drew ten minutes ago" -> then autocad_show
          its created handles.
        - Don't use when: the modeller wants AutoCAD's own undo history - that is
          AutoCAD's UNDO list, which includes their own work.
    """
    last = gate.last_change()
    why = gate.why_not_safe(last) if last else None
    undo = {"possible": last is not None and not why}
    if last:
        undo["what"] = f"{last['what']} ({last['at']}, {last['drawing']})"
        if why:
            undo["why"] = why
    else:
        undo["why"] = f"Heron has no change of its own to undo in this chat: {gate.why_no_undo()}."
    return dumps({"jobs": _short(gate.activity(limit)), "undo_last": undo})


def _short(jobs: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """The jobs, newest first, with handles for the newest ones only: the others say how many (created_count)."""
    named, shown = 0, []
    for job in jobs:
        named += len(job.get("created", []))
        shown.append(job if named <= MOST_NAMED else {key: value for key, value in job.items() if key != "created"})
    return shown


def _refuse_when_not_safe(last: dict[str, Any]) -> None:
    why = gate.why_not_safe(last)
    if why:
        raise AutocadError(f"{why} Look at the drawing, and use Ctrl+Z yourself if you want it gone. Nothing was changed.")


@mcp.tool(name="autocad_undo_last", **tool_meta("Undo Heron's Last Change", destructive=True))
@tool_errors
async def autocad_undo_last() -> str:
    """Undo Heron's own last change in this chat, only if nothing else changed the drawing since.

    The guard is the point: Ctrl+Z undoes whatever came last, which may be the
    modeller's own work. This undoes Heron's last change only when nothing else
    happened in the drawing since it (the modeller's work, another program's)
    and Heron itself did nothing since but look. Otherwise it is refused and
    says why, and the modeller uses Ctrl+Z themselves. One level only: after
    it, there is nothing more to undo this way.

    A plug-in of 1.10.0 or older sees only drawn objects. Heron then compares
    the layers, styles and layouts there are and the current settings by
    itself, but a layer the modeller renamed, froze or recoloured, or a page
    setup, stays unseen: ask first whether they did such work since, and if so
    leave it to their own Ctrl+Z.

    Returns:
        str: JSON: {"undone": str, "drawing": str, "removed": [handles]}

    Examples:
        - Use when: "undo what you just did" / "take that back".
        - Use when: "that was wrong, put it back as it was" right after a Heron change.
        - Don't use when: the modeller wants their own last step undone - they press
          Ctrl+Z; Heron does not undo their work.
        - Don't use when: one object should go - autocad_delete_entities.

    Error Handling:
        - Refused when Heron made no change in this chat, when an AutoLISP
          call, a raw command or a save came after it (even one that changed
          nothing: Heron cannot tell), when the drawing or the AutoCAD is
          another one, when anything changed since or Heron cannot tell (it
          stays refused however often it is asked), when it was a sequence of
          several steps with Ask to Keep off, when Heron or the modeller zoomed
          since (with Ask to Keep off), when the drawing was closed since,
          while AutoCAD is in a command, or with a plug-in older than 1.5.0.
    """
    last = gate.last_change()
    if last is None:
        raise AutocadError(
            f"Heron has no change of its own to undo in this chat: {gate.why_no_undo()}. Nothing was changed."
        )

    here = sessions.target()
    if here is not None and last.get("pid") not in (None, here):
        raise AutocadError(
            f"Heron's last change was in another AutoCAD (process {last['pid']}), and this chat now works in process "
            f"{here}. Press Ctrl+Z in that AutoCAD if you want it gone. Nothing was changed."
        )

    def look() -> tuple[Any, str]:
        doc = get_doc()
        return gate.which_drawing(doc), str(doc.FullName) or str(doc.Name)

    front, drawing = await run(look)
    if drawing != last["drawing"]:
        raise AutocadError(
            f"Heron's last change was in {last['drawing']}, and the active drawing is {drawing}. "
            "Switch back to it first. Nothing was changed."
        )
    if await asyncio.to_thread(gate.closed_since_last_change):
        raise AutocadError(
            f"{short(drawing)} was closed and opened again since Heron's last change in it, so AutoCAD can no longer undo "
            "that change. Nothing was changed."
        )
    if last.get("changed_since") is None:
        since = await asyncio.to_thread(gate.changed_by_modeller_since)
        if since is not False:
            last["changed_since"] = "yes" if since else "not known"
    _refuse_when_not_safe(last)

    def undo() -> dict[str, Any]:
        doc = get_doc()
        if gate.which_drawing(doc) != front:
            raise AutocadError(
                f"{short(str(doc.FullName) or str(doc.Name))} came to the front meanwhile, and Heron's last change was in "
                f"{short(drawing)}. Switch back to it first. Nothing was changed."
            )
        gate.check_before_undo(doc)
        _refuse_when_not_safe(gate.last_change())
        try:
            require_idle(doc)  # the very last look: in a command, "_.UNDO" would be typed into its prompt
        except AutocadError as exc:
            # Not "then retry": a newer plug-in counts the command as his own work, also after Esc.
            raise AutocadError(
                "AutoCAD is in the middle of a command, so Heron sent no UNDO: it would have gone into that command. Press "
                "Esc in AutoCAD, then use Ctrl+Z yourself: that command may have changed something since Heron's last "
                "change. Nothing was changed."
            ) from exc
        before = undo_trace.read(doc)
        # Further than one step only past Heron's own looks: when the plug-in would have said that he did
        # something since (his commands too), and when it counts what comes back, so the steps end there.
        looks = 0 if last["marked"] else last.get("looks_since", 0)
        shows = gate.as_it_stands(last, doc) if looks else last
        sure = looks and gate.sees_his_commands() and gate.can_see_it_undone(shows)
        most = min(1 + EMPTY_STEPS_A_LOOK * looks, MOST_STEPS_BACK) if sure else 1
        mark_writing()
        steps, back = 0, False
        while steps < most and back is False:  # not when it cannot tell: one step too many is the modeller's work
            doc.SendCommand("_.UNDO _Back " if last["marked"] else "_.UNDO 1 ")
            steps += 1
            back = gate.came_back(shows, before, doc)
        left = []
        for handle in last.get("created", []):
            try:
                doc.HandleToObject(handle)
                left.append(handle)
            except Exception as exc:  # noqa: BLE001 - gone is what we want
                raise_if_busy(exc)
        # One step was the right one when nothing came after the change, also when Heron cannot see such a change
        # (the sun, a setting) come back: that is no reason to say that it is probably still there (live row AE5).
        unseen = back is None and steps == 1 and gate.looks_leave_no_step()
        return {"left": left, "back": back, "steps": steps, "looks": looks, "unseen": unseen}

    done = await run(undo)
    if done["left"]:
        raise AutocadError(
            "Outcome unknown: the undo was sent, but these objects Heron made are still there: "
            + ", ".join(done["left"][:20])
            + ". Look at the drawing before doing anything else."
        )
    if not last.get("created") and done["looks"] and not done["back"] and not done["unseen"]:
        raise OutcomeUnknown(
            f"Outcome unknown: {done['steps']} UNDO step(s) were sent, but Heron saw nothing come back. Its own looks since "
            f"that change can leave empty steps in AutoCAD's undo list, so '{last['what']}' is probably still there. Look at "
            "the drawing; if it is, press Ctrl+Z once more, one step at a time."
        )
    answer = {"undone": last["what"], "drawing": drawing, "removed": last.get("created", [])}
    if done["looks"] and done["unseen"]:
        answer["note"] = "One undo step was taken back. AutoCAD does not count this kind of change, so read the setting to be sure."
    return dumps(answer)
