"""Live checks for the open issues that wait for AutoCAD (groups BQ, BR, BT, BV, BW, CI, CJ, CK, CL, and T7).

Run by ``live_check.py``; see ``live_common.py`` for the rules every check keeps.

Three things are different here from the older files:

- CK23 is for the server of today with a plug-in from before it (1.8.0 to 1.10.0),
  so it runs before the newer plug-in is installed. A row that needs the newer
  plug-in says "not run: needs the newer plug-in", and is never a FAIL for it.
- Nothing is done in a drawing the runner did not make: every step first looks
  which drawing is in front, and the row stops when it is another one.
- A row measures the part a script can. What was not read is said in its
  evidence, after "Not read:", so a PASS never covers it.

Nothing here renders, and nothing leaves a command open.
"""

from __future__ import annotations

from collections.abc import Coroutine
from typing import Any

import live_common as lc
from live_common import Check, Context, Failed, Refused, expect, refusal

from autocad_mcp.core.answers import body
from autocad_mcp.tools import (
    activity,
    document,
    draw,
    layers,
)

# How an answer says that the plug-in in AutoCAD is too old for the job.
_TOO_OLD = ("needs a newer heron plug-in", "does not have the operation", "and the one running is older")


# ---------------------------------------------------------------------------
# Calling and reading
# ---------------------------------------------------------------------------


def read(raw: Any) -> dict[str, Any]:
    """An answer as data. Not run: too old a plug-in, a padlock, Discard pressed. Any other error fails the row."""
    text = body(raw) if isinstance(raw, str) else ""
    if text.startswith("Error:"):
        said, low = text[7:].strip(), text.lower()
        if any(words in low for words in _TOO_OLD):
            raise Refused(lc.NOT_THE_NEWER_PLUGIN)
        if low.startswith("error: discarded"):
            raise Refused("Discard was pressed (or the question was closed): run it again and press Keep each time")
        if any(words in low for words in ("padlock", "press heron", "not connected")):
            raise Refused(said)
        raise Failed(said)
    return lc.parse(raw)


async def do(ctx: Context, call: Coroutine[Any, Any, Any]) -> Any:
    """Call a tool, only while the runner's own drawing is in front. The raw answer."""
    try:
        await lc.in_front(ctx)
    except BaseException:
        call.close()
        raise
    return await call


async def data(ctx: Context, call: Coroutine[Any, Any, Any]) -> dict[str, Any]:
    return read(await do(ctx, call))


async def there(ctx: Context, handle: str) -> bool:
    await lc.in_front(ctx)
    return await lc.exists(handle)


async def picture(ctx: Context, **asked: Any) -> tuple[list[Any], dict[str, Any]]:
    """autocad_preview: its pictures and what it says about them."""
    out = await do(ctx, document.autocad_preview(**asked))
    if not isinstance(out, list):
        read(out)
        raise Failed(f"no picture came back: {str(out)[:140]}")
    expect(len(out) >= 2, f"the preview gave {len(out)} part(s), not a picture and an answer")
    return out[:-1], read(out[-1])


def _at(o: tuple[float, float], x: float, y: float, z: float = 0.0) -> list[float]:
    return [o[0] + x, o[1] + y, z]


def _keep_is(ctx: Context) -> str:
    """Which plug-in, and Ask to Keep on or off: the start of the evidence of CK18 and CK23."""
    return f"plug-in {ctx.padlocks.get('plugin') or 'of unknown version'}, Ask to Keep {'on' if ctx.padlocks.get('ask_to_keep') else 'off'}"


def _other_half(ctx: Context, row: str) -> str:
    now = "off" if ctx.padlocks.get("ask_to_keep") else "on"
    return f"Not read: the same with Ask to Keep {now} (turn it {now} and run --row {row} again)"


# ---------------------------------------------------------------------------
# CK - a stopped chat, and undo that never takes the modeller's work
# ---------------------------------------------------------------------------


async def _circle(ctx: Context, centre: list[float], layer: str) -> str:
    return str((await data(ctx, draw.autocad_draw_circle(center=centre, radius=100, layer=layer)))["handle"])


async def _undo(ctx: Context, what: str, before: dict[str, Any]) -> None:
    """autocad_undo_last, which has to work. When it is refused: what reads differently since Heron's change."""
    now = await lc.drawing_facts(ctx)
    raw = await do(ctx, activity.autocad_undo_last())
    if str(body(raw)).startswith("Error:"):
        other = [f"{name} {before[name]} to {now[name]}" for name in before if name in now and before[name] != now[name]]
        raise Failed(f"undo of {what} was refused: {refusal(raw)[:200]} | reads differently since: {', '.join(other) or 'nothing'}")
    read(raw)


async def ck23_the_new_server_undoes_with_the_older_plugin(ctx: Context) -> str:
    o, layer = lc.origin("CK23"), "LC-CK23-BY-HAND"
    before = await lc.objects(ctx)
    first = await _circle(ctx, _at(o, 0, 0), "0")
    await _undo(ctx, "one circle and nothing else", await lc.drawing_facts(ctx))
    expect(not await there(ctx, first), "undo_last said it was done, and the circle is still there")
    after = await lc.objects(ctx)
    expect(after == before, f"the drawing has {after} objects after the undo, not the {before} from before the circle")

    second = await _circle(ctx, _at(o, 500, 0), "0")
    await lc.by_hand_layer(ctx, layer)
    words = ""
    for time in ("the first time", "the second time"):
        raw = await do(ctx, activity.autocad_undo_last())
        expect(await lc.has_layer(ctx, layer), f"the layer made by hand is gone after undo_last ({time}): {str(body(raw))[:140]}")
        expect(await there(ctx, second), f"the circle from before the layer was undone ({time}): {str(body(raw))[:140]}")
        words = refusal(raw)
        if "your own work" not in words:
            raise Refused(f"{time} it was refused for another reason, which proves nothing about the layer: {words[:160]}")
    return (f"{_keep_is(ctx)}: Heron's circle went and the drawing is back to {before} objects; after a layer made by hand "
            f"it was refused twice ('{words[:110]}...'), and the layer and the circle are still there. {_other_half(ctx, 'CK23')}")


async def ck18_undo_works_after_a_circle_a_layer_and_a_preview(ctx: Context) -> str:
    o, layer = lc.origin("CK18"), "LC-CK18-HERON"
    first = await _circle(ctx, _at(o, 0, 0), "0")
    await _undo(ctx, "one circle", await lc.drawing_facts(ctx))
    expect(not await there(ctx, first), "undo_last said it was done, and the circle is still there")

    made = await data(ctx, layers.autocad_create_layer(name=layer, color=3))
    expect(made.get("created") is True, f"the layer was not made new: {str(made)[:120]}")
    await _undo(ctx, "a layer Heron made", await lc.drawing_facts(ctx))
    expect(not await lc.has_layer(ctx, layer), "undo_last said it was done, and the layer Heron made is still there")

    third = await _circle(ctx, _at(o, 500, 0), "0")
    facts = await lc.drawing_facts(ctx)
    await picture(ctx, area="extents", width_px=400)
    await _undo(ctx, "a circle with a preview after it", facts)
    expect(not await there(ctx, third), "undo_last said it was done after the preview, and the circle is still there")
    return (f"{_keep_is(ctx)}: a circle, a layer Heron made, and a circle with autocad_preview in between were each taken back "
            f"by one undo_last. {_other_half(ctx, 'CK18')}")


CHECKS: tuple[Check, ...] = (
    Check("CK23", "CK", "undo is right with the older plug-in and the new server",
          ck23_the_new_server_undoes_with_the_older_plugin, frozenset({"old_plugin"}), keeps=True),
    Check("CK18", "CK", "undo takes back a circle, a layer, and one after a preview",
          ck18_undo_works_after_a_circle_a_layer_and_a_preview, keeps=True),
)

_STOP = "a call has to be stopped in a chat while AutoCAD asks or works"
_NO_ROW = "no script row yet: "

BY_EYE: dict[str, str] = {
    "CK1": _STOP + ", then Discard is pressed",
    "CK2": _STOP + ", then Keep is pressed",
    "CK3": _STOP + ", and the same chat asks again before the answer",
    "CK4": _STOP + ", at the right second of a long batch",
    "CK5": "the whole chat program is closed while the question is open, and Task Manager is looked at",
    "CK6": _STOP + ", with another drawing brought to the front",
    "CK7": "a chat is asked to undo after a line is drawn by hand (O6 measures the refusal itself)",
    "CK8": _NO_ROW + "a circle, DIMSCALE set through Heron, then undo that in a chat",
    "CK9": "it leaves a LINE command open on purpose, so a person has to be there",
    "CK10": _NO_ROW + "a layer with a linetype that does not exist, asked for in a chat",
    "CK11": "needs AutoCAD started as Administrator, and a folder looked at",
    "CK12": "needs a job longer than 20 minutes and a second chat",
    "CK13": _NO_ROW + "a sequence of three circles, undone with Ask to Keep off and on",
    "CK14": "needs a set that takes over 5 minutes to publish, a save by hand and a second chat",
    "CK15": _STOP + ", during a long publish",
    "CK16": "layers, styles and colours are changed by hand, and the palette's own Undo is pressed",
    "CK17": "the mouse wheel is turned by hand, which is the point of the row",
    "CK19": _NO_ROW + "a save, then a linetype, each followed by undo that in a chat",
    "CK20": "LINE is started by hand and left open on purpose, then Esc is pressed",
    "CK21": _NO_ROW + "a drawing saved, closed and opened again, then undo that in a chat",
    "CK22": _STOP + ", with a second call waiting behind it",
    "CK24": "the drawings have to be opened by hand, with File Open and QNEW",
    "CK25": "sheet tabs are clicked, and Ctrl+A and Esc are pressed by hand",
}
