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

import math
import re
import time
from collections.abc import Awaitable, Callable, Coroutine
from functools import wraps
from typing import Any
from uuid import uuid4

import live_common as lc
from live_common import (
    Check,
    Context,
    Failed,
    Refused,
    expect,
    near,
    near_point,
    refusal,
)

from autocad_mcp.acad import pictures
from autocad_mcp.core import answers
from autocad_mcp.core.answers import body
from autocad_mcp.tools import (
    activity,
    advanced,
    annotate,
    batch,
    blocks,
    convert,
    document,
    draw,
    drawing_tools,
    geometry_tools,
    layers,
    lighting,
    modify,
    publish,
    query,
    sheets,
    solids,
    takeoff,
    text_tools,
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
    for turn in ("the first time", "the second time"):
        raw = await do(ctx, activity.autocad_undo_last())
        expect(await lc.has_layer(ctx, layer), f"the layer made by hand is gone after undo_last ({turn}): {str(body(raw))[:140]}")
        expect(await there(ctx, second), f"the circle from before the layer was undone ({turn}): {str(body(raw))[:140]}")
        words = refusal(raw)
        if "your own work" not in words:
            raise Refused(f"{turn} it was refused for another reason, which proves nothing about the layer: {words[:160]}")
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


# ---------------------------------------------------------------------------
# Shared by the rows below
# ---------------------------------------------------------------------------


async def _to_tab(ctx: Context, name: str) -> None:
    await lc.by_hand_variable(ctx, "CTAB", name)


def ends_on_model(row: Callable[[Context], Awaitable[str]]) -> Callable[[Context], Awaitable[str]]:
    """The row opens sheets: put the Model tab back in front when it ends, however it ends."""

    @wraps(row)
    async def run(ctx: Context) -> str:
        try:
            return await row(ctx)
        finally:
            await _to_tab(ctx, "Model")

    return run


def in_its_own_drawing(row: Callable[[Context], Awaitable[str]]) -> Callable[[Context], Awaitable[str]]:
    """The row works in a new drawing of the runner's own, closed again without saving."""

    @wraps(row)
    async def run(ctx: Context) -> str:
        name = await lc.new_drawing(ctx)
        try:
            return await row(ctx)
        finally:
            await lc.close_drawing(ctx, name)

    return run


async def entity(ctx: Context, handle: str) -> dict[str, Any]:
    return await data(ctx, query.autocad_get_entity(handle=handle))


async def props(ctx: Context, handle: str, *names: str) -> dict[str, Any]:
    await lc.in_front(ctx)
    return await lc.read_props(handle, list(names))


async def sheet(ctx: Context, name: str, paper: str = "A1", **asked: Any) -> dict[str, Any]:
    made = await data(ctx, sheets.autocad_create_layout(name=name, paper_size=paper, **asked))
    expect(made.get("created") is True, f"the sheet {name} was not made: {str(made)[:140]}")
    return made


async def viewport(ctx: Context, layout: str, look_at: list[float], at: list[float], size: tuple[float, float], **asked: Any) -> str:
    placed = {} if "clip_outline" in asked else {"paper_centre": at, "paper_width": size[0], "paper_height": size[1]}
    out = await data(ctx, sheets.autocad_add_viewport(layout=layout, scale="1:50", centre=look_at, **placed, **asked))
    return str(out["handle"])


async def drawn(ctx: Context, *operations: dict[str, Any], space: str = "model") -> list[str]:
    out = await data(ctx, batch.autocad_batch_draw(operations=list(operations), space=space))
    expect(out.get("created") == len(operations), f"only {out.get('created')} of {len(operations)} objects were drawn")
    return [str(h) for h in out["handles"]]


def refused(raw: Any, words: str, what: str) -> str:
    """The words of a refusal that has to come for the right reason."""
    text = str(body(raw)) if isinstance(raw, str) else ""
    if any(old in text.lower() for old in _TOO_OLD):
        raise Refused(lc.NOT_THE_NEWER_PLUGIN)
    said = refusal(raw)
    expect(words.lower() in said.lower(), f"{what} was refused, but not for {words}: {said[:180]}")
    return said


# ---------------------------------------------------------------------------
# BQ - what a job changed, by type, and what undoes it
# ---------------------------------------------------------------------------


def _counted(raw: Any) -> tuple[dict[str, Any], str, str]:
    """A change's answer, its whole first line, and what the plug-in counted, by type: each has to be named."""
    line, out = lc.first_line(raw), read(raw)
    changes, rows = out.get("heron_changes") or {}, out.get("heron_objects") or []
    for what in ("modified", "erased"):
        named = sum(int(row.get("count", 0)) for row in rows if row.get("what") == what)
        expect(named == int(changes.get(what, 0)), f"{changes.get(what)} {what} counted, {named} named by type. The line: {line[:300]}")
    said = ", ".join(
        f"{row['count']} {row['type']} {row['what']}" + (f" during {row['during']}" if row.get("during") else "") for row in rows
    )
    return out, line, said or "nothing by type"


@ends_on_model
async def bq3_a_viewport_is_one_object_or_the_second_is_named(ctx: Context) -> str:
    name, o = "LC-BQ3", lc.origin("BQ3")
    await sheet(ctx, name, "A3")
    square = await viewport(ctx, name, list(o), [100.0, 100.0], (80.0, 60.0))
    clipped = await viewport(ctx, name, list(o), [0.0, 0.0], (0.0, 0.0),
                             clip_outline=[[200, 60], [280, 60], [280, 140], [200, 100]])
    said = []
    for what, handle in (("a plain viewport", square), ("a clipped viewport", clipped)):
        raw = await do(ctx, modify.autocad_delete_entities(handles=[handle], confirm=True))
        out, line, types = _counted(raw)
        expect(out.get("deleted") == 1, f"{what}: one was asked for, and the answer says {out.get('deleted')} deleted")
        expect(not await there(ctx, handle), f"{what} is still on the sheet")
        erased = int((out.get("heron_changes") or {}).get("erased", 0))
        expect(erased >= 1, f"{what} went, and the plug-in counted nothing erased. The line: {line[:300]}")
        expect("Erased:" in line, f"{what}: {erased} erased, and the line names none by type: {line[:300]}")
        said.append(f"{what}: {erased} counted erased ({types}); the line: '{line[:330]}'")
    return "; ".join(said)


async def bq4_a_pdf_names_what_changed_and_asks_for_no_edit(ctx: Context) -> str:
    drawing = f"lc-bq4-{uuid4().hex[:6]}"
    path = await lc.other_drawing(ctx, "bq4", f"{drawing}.dwg")
    try:
        names = [f"LC-BQ4-{n}" for n in (1, 2, 3)]
        await drawn(ctx, {"type": "rectangle", "corner1": [0, 0], "corner2": [3000, 2000]})
        for name in names:
            await sheet(ctx, name, "A3")
            await viewport(ctx, name, [1500.0, 1000.0], [130.0, 140.0], (120.0, 90.0))
        await lc.save_active(ctx)
        pdf = path.with_suffix(".pdf")
        raw = await do(ctx, publish.autocad_publish_pdf(path=str(pdf), layouts=names))
        out, line, types = _counted(raw)
        expect(out.get("published") is True and out.get("count") == 3, f"the PDF answer is {str(out)[:160]}")
        expect((lc.file_stamp(pdf) or (0, 0))[0] > 0, "the answer says published, and there is no PDF")
        changes = out.get("heron_changes") or {}
        total = sum(int(changes.get(key, 0)) for key in ("added", "modified", "erased"))
        if not total:
            raise Refused(f"AutoCAD changed nothing while it published three sheets, so there was nothing to name. The line: '{line[:200]}'")
        expect(answers.ASKS_NO_EDIT in line, f"{total} counted, and the line does not say this job asks for no edit: {line[:330]}")
        return (f"a PDF of three sheets with a viewport each: {answers.counts(changes)} ({types}); the line: '{line[:400]}'. "
                "The drawing was saved by the runner just before, not with autocad_save_drawing")
    finally:
        await lc.close_drawing(ctx, path.name)


async def bq5_moving_a_table_names_the_table(ctx: Context) -> str:
    o = lc.origin("BQ5")
    table = str((await data(ctx, annotate.autocad_add_table(position=_at(o, 0, 0)[:2], rows=[["AHU-01", "2"], ["AHU-02", "1"]],
                                                            headers=["TAG", "QTY"])))["handle"])
    await drawn(ctx, *({"type": "text", "position": _at(o, 0, 500 + 200 * n), "text": f"NOTE {n}", "height": 100} for n in range(3)))
    raw = await do(ctx, modify.autocad_move_entities(handles=[table], displacement=[0, -500]))
    out, line, types = _counted(raw)
    modified = int((out.get("heron_changes") or {}).get("modified", 0))
    expect(out.get("moved") == 1, f"one table was asked for, and the answer says {out.get('moved')} moved")
    expect("Changed:" in line and "table" in line.split("Changed:", 1)[1].split(".")[0], f"the line does not name the table: {line[:330]}")
    if modified > 1:
        expect("The tool's own number is 1 (moved)" in line, f"{modified} counted for one table, and the line does not say the tool's own number: {line[:330]}")
    return f"one table moved: {modified} counted changed ({types}); the line: '{line[:400]}'"


async def bq6_undo_after_lisp_is_refused_with_one_reason(ctx: Context) -> str:
    o = lc.origin("BQ6")
    line = str((await data(ctx, draw.autocad_draw_line(start=_at(o, 0, 0), end=_at(o, 100, 0))))["handle"])
    await data(ctx, advanced.autocad_run_lisp(expression='(getvar "CLAYER")'))
    said = refused(await do(ctx, activity.autocad_undo_last()), "AutoLISP call came after it", "undo_last")
    expect(await there(ctx, line), "undo_last was refused, and the line is gone")
    times = re.findall(r"\d{1,2}:\d{2}(?::\d{2})?", said)
    expect(len(times) >= 2, f"the refusal gives {len(times)} time(s), not both: {said[:200]}")
    listed = (await data(ctx, activity.autocad_activity())).get("undo_last") or {}
    why = str(listed.get("why") or "")
    expect(listed.get("possible") is False and why, f"the activity list says {str(listed)[:160]}")
    expect(why.rstrip(". ").lower() in said.lower(), f"two different reasons: '{said[:180]}' and in the activity list '{why[:180]}'")
    return f"refused, the line stays, and the activity list gives the same reason: '{why[:260]}'"


MOST_STEPS = 8


async def bq7_a_lisp_error_gives_one_undo_instruction(ctx: Context) -> str:
    o = lc.origin("BQ7")
    before = await lc.objects(ctx)
    raw = await do(ctx, advanced.autocad_run_lisp(
        expression=f'(progn (command "_.LINE" "{o[0]:.0f},{o[1]:.0f}" "{o[0] + 100:.0f},{o[1]:.0f}" "") (car 5))'))
    line, out = lc.first_line(raw), read(raw)
    expect(line.startswith("OUTCOME UNKNOWN"), f"the first line is '{line[:160]}'")
    note = str(out.get("note") or "")
    expect(answers.BY_HAND in line and answers.BY_HAND in note,
           f"not the same undo instruction in both: the line '{line[:260]}', the note '{note[:260]}'")
    drawn_now = await lc.objects(ctx) - before
    expect(drawn_now == 1, f"the code drew {drawn_now} objects before its error, not one line")
    steps = 0
    while await lc.objects(ctx) > before:
        expect(steps < MOST_STEPS, f"the line is still there after {steps} Ctrl+Z")
        await lc.by_hand_undo(ctx)
        steps += 1
    after = await lc.objects(ctx)
    expect(after == before, f"{steps} Ctrl+Z took the drawing to {after} objects, not back to {before}")
    return f"OUTCOME UNKNOWN, with the same undo instruction in the first line and in the note; it took {steps} Ctrl+Z until the line was gone"


# ---------------------------------------------------------------------------
# BR - the picture's shape, and where its time goes
# ---------------------------------------------------------------------------

THIN_BAND = 0.25  # the share of a picture that may stay blank round the sheet


async def _br_sheet(ctx: Context) -> str:
    """An A1 landscape sheet with a drawn title block and a viewport on a few 3D boxes; made once in a run."""
    name = "LC-BR"
    if not ctx.store.get(name):
        o = lc.origin("BR1")
        for n in range(6):
            await data(ctx, solids.autocad_add_solid(shape="box", base=_at(o, 3000 * n, 0), length=2000, width=1500, height=800 + 400 * n))
        await sheet(ctx, name)
        await viewport(ctx, name, _at(o, 8000, 0)[:2], [380.0, 300.0], (640.0, 480.0))
        frame = [{"type": "rectangle", "corner1": [20, 10], "corner2": [831, 584]},
                 {"type": "rectangle", "corner1": [721, 10], "corner2": [831, 584]}]
        words = [{"type": "text", "position": [726, 20 + 15 * n], "text": f"TITLE BLOCK LINE {n}", "height": 3.5} for n in range(30)]
        await drawn(ctx, *frame, *words, space="paper")
        ctx.store[name] = True
    await _to_tab(ctx, name)
    return name


def _filled(pixels: list[int], shape: float) -> tuple[float, float]:
    """(how many pixels wide the plotted area is in the picture, the share of the picture that stays blank)."""
    wide, high = float(pixels[0]), float(pixels[1])
    across = min(wide, high * shape)
    return across, 1.0 - across * (across / shape) / (wide * high)


def _shape_of(info: dict[str, Any]) -> float:
    box = info.get("plotted") or {}
    expect(box.get("width") and box.get("height") and info.get("pixels"), f"the preview does not say what it plotted: {str(info)[:160]}")
    return float(box["width"]) / float(box["height"])


@ends_on_model
async def br1_a_landscape_sheet_gets_a_landscape_picture(ctx: Context) -> str:
    await _br_sheet(ctx)
    said = []
    for asked in (1200, 1400, None):
        _, info = await picture(ctx, area="extents", detail=1, **({} if asked is None else {"width_px": asked}))
        shape, pixels = _shape_of(info), info["pixels"]
        across, blank = _filled(pixels, shape)
        what = f"width {asked or 'not given'}"
        expect(shape > 1.2, f"{what}: the sheet itself reads {shape:.2f} wide to high, not a landscape A1")
        expect(pixels[0] > pixels[1], f"{what}: the picture is {pixels[0]} x {pixels[1]}, not landscape")
        expect(across >= (asked or 1600) - 1, f"{what}: the sheet is {across:.0f} pixels wide in a picture of {pixels[0]} x {pixels[1]}")
        expect(blank <= THIN_BAND, f"{what}: {blank:.0%} of the picture stays blank")
        said.append(f"{what}: {info.get('size')} ({blank:.0%} blank)")
    _, info = await picture(ctx, area="window", corner1=[20, 20], corner2=[190, 550], width_px=700, detail=1)
    pixels = info.get("pixels") or [0, 0]
    expect(pixels[1] > pixels[0], f"the 170 x 530 window came on a picture of {pixels[0]} x {pixels[1]}, not an upright one")
    across, _ = _filled(pixels, 170 / 530)
    high = across / (170 / 530) / pixels[1]
    expect(high >= 0.8, f"the upright window fills {high:.0%} of the picture's height")
    said.append(f"window 170 x 530: {info.get('size')} ({high:.0%} of its height filled)")
    return "; ".join(said)


async def _iso(ctx: Context) -> None:
    await _to_tab(ctx, "Model")
    await data(ctx, solids.autocad_set_3d_view(direction="sw_iso", visual_style="hidden"))


async def _plan(ctx: Context) -> None:
    await _to_tab(ctx, "Model")
    await data(ctx, solids.autocad_set_3d_view(direction="top", visual_style="2dwireframe"))


async def br2_a_wide_3d_view_gets_a_landscape_picture(ctx: Context) -> str:
    await _br_sheet(ctx)
    try:
        await _iso(ctx)
        screen = await lc.variable("SCREENSIZE")
        if not (isinstance(screen, list) and len(screen) >= 2 and float(screen[1]) > 0 and float(screen[0]) > float(screen[1])):
            raise Refused(f"the drawing window is not wider than it is high ({screen}); make AutoCAD's window wide and run it again")
        shape = float(screen[0]) / float(screen[1])
        _, info = await picture(ctx, area="view", width_px=1000)
        pixels = info.get("pixels") or [0, 0]
        expect(pixels[0] > pixels[1], f"a view of {screen[0]:.0f} x {screen[1]:.0f} came on a picture of {pixels[0]} x {pixels[1]}, not landscape")
        across, blank = _filled(pixels, shape)
        expect(across >= 999, f"the view is {across:.0f} pixels wide in the picture, not 1000 or more")
        return (f"a view {shape:.2f} wide to high came as {info.get('size')}, {across:.0f} pixels wide, {blank:.0%} blank round it. "
                "Not read: how much of the view the model fills")
    finally:
        await _plan(ctx)


@ends_on_model
async def br4_a_window_off_the_sheet_is_warned(ctx: Context) -> str:
    await _br_sheet(ctx)
    pictures, info = await picture(ctx, area="window", corner1=[23700, -2200], corner2=[25000, -1500])
    warned = str(info.get("window_warning") or "")
    expect(warned, "a window far off the sheet came back with no window_warning")
    blank = document._one_colour(getattr(pictures[0], "data", b"") or b"")
    expect(blank, "the window is far off the sheet, and its picture is not blank")
    return f"a blank picture with window_warning: '{warned[:220]}'"


@ends_on_model
async def br8_where_the_time_of_a_preview_goes(ctx: Context) -> str:
    await _br_sheet(ctx)
    said = []

    async def timed(what: str, **asked: Any) -> None:
        started = time.monotonic()
        pictures, info = await picture(ctx, **asked)
        whole, plots = time.monotonic() - started, info.get("plot_seconds")
        # One plot for each picture; two when all the close-ups were cut from one; one more when that one failed (#344).
        close_ups = len(pictures) > 1
        expect(isinstance(plots, list) and len(plots) in {len(pictures), 1 + close_ups, len(pictures) + close_ups},
               f"{what}: {len(pictures)} picture(s), and plot_seconds is {plots}")
        said.append(f"{what}: {whole:.1f} s in all, {sum(plots):.1f} s of it in AutoCAD's plotter {plots}")

    await timed("sheet, detail=1", area="extents", detail=1)
    await timed("sheet, detail=2", area="extents", detail=2)
    try:
        await _iso(ctx)
        await timed("3D view, hidden style", area="view")
    finally:
        await _plan(ctx)
    return "; ".join(said) + ". The runner's own small sheet and six boxes, not a real drawing: times there will be longer"


def _lines_off(png: bytes, corner1: list[float], corner2: list[float], upright: list[float], level: list[float]) -> float:
    """How many pixels the worst of these long lines lies from its place in a picture of this window; 99 when one is not there."""
    pixels = pictures.read(png)
    expect(pixels is not None, "a close-up is not a PNG Heron can read")
    dark = pixels[:, :, :3].min(axis=2) < 200
    high, wide = dark.shape
    each = pictures.density((corner1, corner2), (wide, high))
    left = (wide - (corner2[0] - corner1[0]) * each) / 2
    top = (high - (corner2[1] - corner1[1]) * each) / 2
    worst = 0.0
    for lines, share, at in (
        (upright, dark.mean(axis=0), lambda x: left + (x - corner1[0]) * each - 0.5),
        (level, dark.mean(axis=1), lambda y: top + (corner2[1] - y) * each - 0.5),
    ):
        drawn_at = [n for n, part in enumerate(share) if part > 0.6]
        for line in lines:
            worst = max(worst, min((abs(n - at(line)) for n in drawn_at), default=99.0))
    return worst


async def br9_close_ups_cut_from_one_plot(ctx: Context) -> str:
    await _to_tab(ctx, "Model")
    x, y = lc.origin("BR9")
    frame = {"type": "rectangle", "corner1": [x, y], "corner2": [x + 800, y + 600]}
    lines = [{"type": "line", "start": [x + 399, y], "end": [x + 399, y + 600]}, {"type": "line", "start": [x, y + 450], "end": [x + 800, y + 450]}]
    await drawn(ctx, frame, *lines)
    found, info = await picture(ctx, area="window", corner1=[x, y], corner2=[x + 800, y + 600], width_px=640, detail=2)
    plots = info.get("plot_seconds") or []
    expect(len(found) == 5 and len(info.get("detail") or []) == 4, f"{len(found)} picture(s) came back, not the whole and four close-ups")
    expect(len(plots) == 2, f"the close-ups were not cut from one plot: plot_seconds is {plots}")
    worst = 0.0
    for shown, part in zip(found[1:], info["detail"], strict=True):
        low, high = part["corner1"], part["corner2"]
        upright = [at for at in (x, x + 399, x + 800) if low[0] < at < high[0]]
        level = [at for at in (y, y + 450, y + 600) if low[1] < at < high[1]]
        worst = max(worst, _lines_off(shown.data, low, high, upright, level))
    expect(worst <= 1.5, f"a line in a cut close-up lies {worst:.1f} pixels from its place")
    return f"five pictures from two plots {plots}; every line in the four close-ups within {worst:.1f} pixels of its place"


# ---------------------------------------------------------------------------
# BT - page setups, the order of the sheets, and a viewport changed in place
# ---------------------------------------------------------------------------

PDF_PLOTTER = "DWG To PDF.pc3"
PLOT_EXTENTS, PLOT_WINDOW = 1, 4  # AcPlotType
STANDARD_1_1 = 16  # AcPlotScale ac1_1


async def _bt01(ctx: Context) -> str:
    """The sheet BT-01 the group starts from, made once in a run."""
    name = "BT-01"
    if not ctx.store.get(name):
        await sheet(ctx, name)
        ctx.store[name] = True
    await _to_tab(ctx, name)
    return name


def _one_to_one(setup: dict[str, Any]) -> bool:
    if setup.get("UseStandardScale"):
        return setup.get("StandardScale") == STANDARD_1_1
    scale = setup.get("CustomScale") or [0, 1]
    return len(scale) == 2 and near(scale[0], scale[1]) and float(scale[0]) > 0


def _setup_words(setup: dict[str, Any]) -> str:
    return f"{setup.get('ConfigName')}, {setup.get('CanonicalMediaName')}, {setup.get('StyleSheet') or 'no .ctb'}"


async def _bt1_window(ctx: Context, **changed: Any) -> Any:
    asked: dict[str, Any] = {
        "layouts": ["BT-01"], "plotter": PDF_PLOTTER, "paper_size": "A1", "orientation": "landscape", "plot_area": "window",
        "corner1": [0, 0], "corner2": [841, 594], "scale": "1:1", "centred": True, **changed,
    }
    return await do(ctx, sheets.autocad_page_setup(**{key: value for key, value in asked.items() if value is not None}))


@ends_on_model
async def bt1_a_window_is_set_on_a_page_setup(ctx: Context) -> str:
    name = await _bt01(ctx)
    read(await _bt1_window(ctx))
    setup = (await lc.page_setups(ctx, [name]))[name]
    expect(setup.get("PlotType") == PLOT_WINDOW, f"Page Setup's plot area is {setup.get('PlotType')}, not Window (4)")
    expect(_one_to_one(setup), f"Page Setup's scale is not 1:1: {setup}")
    expect(setup.get("CenterPlot") is True, "Page Setup is not centred")
    expect(str(setup.get("ConfigName")).lower() == PDF_PLOTTER.lower(), f"the plotter is {setup.get('ConfigName')}")
    window = setup.get("Window")
    seen = (f"AutoCAD gives the window's corners as {window} (asked: 0,0 to 841,594; not judged, it may count from the paper's margin)"
            if window else "AutoCAD does not give the window's corners to a script")
    return f"BT-01 reads Window, 1:1, centred, {_setup_words(setup)}; {seen}. Not read: the plot preview on screen"


@ends_on_model
async def bt2_a_missing_plot_style_puts_the_page_setup_back(ctx: Context) -> str:
    name = await _bt01(ctx)
    read(await _bt1_window(ctx))
    before = (await lc.page_setups(ctx, [name]))[name]
    said = refused(await _bt1_window(ctx, paper_size="A3", plot_area="extents", plot_style_table="none.ctb", corner1=None, corner2=None),
                   "none.ctb", "the call with none.ctb")
    after = (await lc.page_setups(ctx, [name]))[name]
    expect(after == before, "the page setup is not as it was: "
           + ", ".join(f"{k} {before.get(k)} to {after.get(k)}" for k in {**before, **after} if before.get(k) != after.get(k)))
    expect("put back" in said, f"the refusal does not say it was put back: {said[:200]}")
    left = [n for n in await lc.saved_page_setups(ctx) if "HERON_PAGE_RESTORE" in n.upper()]
    expect(not left, f"the Page Setup Manager still has {left}")
    return f"refused ('{said[:170]}'), every value of BT-01's page setup reads as before, and no HERON_PAGE_RESTORE is left"


@ends_on_model
async def bt3_copies_keep_the_page_setup_and_go_last(ctx: Context) -> str:
    name = await _bt01(ctx)
    read(await _bt1_window(ctx, plot_area="extents", corner1=None, corner2=None))
    before = await lc.tabs(ctx)
    copies, orders = ["BT-02", "BT-03", "BT-04"], []
    for copy in copies:
        made = await data(ctx, sheets.autocad_create_layout(name=copy, copy_from=name, activate=False))
        orders.append(made.get("tab_order"))
    now = await lc.tabs(ctx)
    expect(now == before + copies, f"the tabs are {now}, not {before + copies}")
    expect(orders == [now.index(copy) + 1 for copy in copies], f"the answers say tab_order {orders}, and the tabs are {now}")
    setups = await lc.page_setups(ctx, [name, *copies])
    source = setups[name]
    expect(source.get("PlotType") == PLOT_EXTENTS and _one_to_one(source) and source.get("CenterPlot") is True,
           f"BT-01 itself is not extents, 1:1, centred: {source}")
    for copy in copies:
        other = [f"{k} {source.get(k)} to {setups[copy].get(k)}" for k in source if k != "Window" and source.get(k) != setups[copy].get(k)]
        expect(not other, f"{copy} differs from BT-01: {', '.join(other)}")
    return f"three copies read extents, 1:1, centred, {_setup_words(source)}, as BT-01; tab_order {orders}, last in the order {now}"


@ends_on_model
async def bt4_a_sheet_goes_where_it_is_asked(ctx: Context) -> str:
    name = await _bt01(ctx)
    before = await lc.tabs(ctx)
    await data(ctx, sheets.autocad_create_layout(name="BT-01A", copy_from=name, after=name))
    placed = await lc.tabs(ctx)
    wanted = [tab for each in before for tab in ([each, "BT-01A"] if each == name else [each])]
    expect(placed == wanted, f"after BT-01A the tabs are {placed}, not {wanted}")
    await data(ctx, sheets.autocad_create_layout(name="BT-00", position=1))
    first = await lc.tabs(ctx)
    expect(first == ["BT-00", *placed], f"after BT-00 the tabs are {first}")
    await lc.by_hand_undo(ctx)
    after = await lc.tabs(ctx)
    expect(after == placed, f"after one Ctrl+Z the tabs are {after}, not {placed}")
    return f"BT-01A came straight after BT-01, BT-00 first; one Ctrl+Z took BT-00 away and the order is {after}"


async def _bt_viewport(ctx: Context) -> tuple[str, list[float]]:
    """A 200 x 100 viewport at 1:50 on BT-01, looking at one corner of a drawn plan. (its handle, that corner)."""
    name, o = await _bt01(ctx), lc.origin("BT5")
    if not ctx.store.get("BT-plan"):
        await drawn(ctx, {"type": "rectangle", "corner1": _at(o, 0, 0), "corner2": _at(o, 20000, 9000)},
                    {"type": "rectangle", "corner1": _at(o, 0, 0), "corner2": _at(o, 4000, 3000)})
        ctx.store["BT-plan"] = True
    return await viewport(ctx, name, list(o), [300.0, 300.0], (200.0, 100.0)), list(o)


async def _change(ctx: Context, handle: str, **asked: Any) -> dict[str, Any]:
    return await data(ctx, sheets.autocad_change_viewport(handle=handle, **asked))


async def _vp(ctx: Context, handle: str) -> dict[str, Any]:
    """The viewport as Properties shows it, read from AutoCAD and not from Heron's answer."""
    return await props(ctx, handle, "Width", "Height", "CustomScale", "TwistAngle", "DisplayLocked")


def _own(answer: dict[str, Any], scale: float) -> float:
    """AutoCAD's own number for a scale on paper: 25.4 times smaller for millimetres on a sheet in inches."""
    return scale / 25.4 if answer.get("scale_note") else scale


@ends_on_model
async def bt5_a_viewport_grows_and_is_aimed_again(ctx: Context) -> str:
    handle, corner = await _bt_viewport(ctx)
    taller = await _change(ctx, handle, paper_height=160)
    seen = await _vp(ctx, handle)
    expect(near(seen["Height"], 160) and near(seen["Width"], 200), f"the viewport is {seen['Width']} x {seen['Height']}, not 200 x 160")
    expect(near(seen["CustomScale"], _own(taller, 0.02), 1e-9), f"the scale moved to {seen['CustomScale']}")
    expect(near_point(taller.get("looking_at"), corner, 1e-2), f"it now looks at {taller.get('looking_at')}, not {corner}")
    other = [corner[0] + 20000, corner[1] + 9000]
    moved = await _change(ctx, handle, centre=other)
    seen = await _vp(ctx, handle)
    expect(near_point(moved.get("looking_at"), other, 1e-2), f"centred on {other}, it looks at {moved.get('looking_at')}")
    expect(near(seen["CustomScale"], _own(moved, 0.02), 1e-9) and seen["DisplayLocked"] is True, f"no longer 1:50 and locked: {seen}")
    return (f"200 x 160 at 1:50 with the same middle, then centred on {moved['looking_at']}, showing {moved.get('model_window')}, still 1:50 "
            "and locked. Not read: the view seen moving on screen, and a wall measured against model_window")


@ends_on_model
async def bt6_scale_area_twist_and_lock_change_one_by_one(ctx: Context) -> str:
    handle, corner = await _bt_viewport(ctx)
    out = await _change(ctx, handle, scale="1:20")
    seen = await _vp(ctx, handle)
    expect(near(seen["CustomScale"], _own(out, 0.05), 1e-9), f"asked for 1:20, Properties' scale is {seen['CustomScale']}")
    expect(out.get("annotation_scale") == "1:20", f"the annotation scale is {out.get('annotation_scale')}, not 1:20")
    room = [corner, [corner[0] + 4000, corner[1] + 3000]]
    fit = await _change(ctx, handle, corner1=room[0], corner2=room[1], scale="fit")
    seen, shown = await _vp(ctx, handle), fit.get("model_window") or [0, 0, 0, 0]
    expect(shown[0] <= room[0][0] and shown[1] <= room[0][1] and shown[2] >= room[1][0] and shown[3] >= room[1][1],
           f"the room {room} is not inside what the viewport shows, {shown}")
    fitted = _own(fit, float(fit.get("scale_ratio") or 0))
    expect(near(seen["CustomScale"], fitted, 1e-9), f"the answer says {fitted:.9g}, Properties {seen['CustomScale']}")
    expect(fit.get("annotation_scale") == fit.get("scale"), f"the scale is {fit.get('scale')}, the annotation scale {fit.get('annotation_scale')}")
    turned = await _change(ctx, handle, twist=30)
    seen = await _vp(ctx, handle)
    expect(near(math.degrees(float(seen["TwistAngle"])) % 360, 30, 1e-3), f"asked for 30 degrees, the twist reads {seen['TwistAngle']} radians")
    expect(near_point(turned.get("looking_at"), fit.get("looking_at"), 1e-2), f"the middle moved from {fit.get('looking_at')} to {turned.get('looking_at')}")
    await _change(ctx, handle, twist=0, locked=False)
    seen = await _vp(ctx, handle)
    turn = math.degrees(float(seen["TwistAngle"])) % 360
    expect(min(turn, 360 - turn) < 1e-3 and seen["DisplayLocked"] is False, f"not turned back and unlocked: {seen}")
    await lc.by_hand_undo(ctx)
    seen = await _vp(ctx, handle)
    expect(near(math.degrees(float(seen["TwistAngle"])) % 360, 30, 1e-3) and seen["DisplayLocked"] is True,
           f"one Ctrl+Z did not bring back 30 degrees and locked: {seen}")
    return (f"1:20 with annotation scale 1:20; fit round a 4000 x 3000 room gave {fit.get('scale')} with the same annotation scale; twist 30 "
            "about the same middle; then 0 and unlocked; one Ctrl+Z took the last call back whole. Not read: one Ctrl+Z for each earlier call")


@ends_on_model
async def bt8_what_a_viewport_cannot_be_given_is_refused(ctx: Context) -> str:
    name, o = await _bt01(ctx), lc.origin("BT8")
    look = _at(o, 0, 0)[:2]
    clipped = await viewport(ctx, name, look, [0.0, 0.0], (0.0, 0.0), clip_outline=[[500, 60], [600, 60], [600, 160], [500, 120]])
    iso = await viewport(ctx, name, look, [700.0, 300.0], (80.0, 60.0))
    await lc.by_hand_look(ctx, iso, [-1.0, -1.0, 1.0])
    line = (await drawn(ctx, {"type": "line", "start": look, "end": _at(o, 500, 0)[:2]}))[0]
    main = await lc.main_viewport(ctx, name)
    before = [await _vp(ctx, handle) for handle in (clipped, iso)]
    said = []
    for what, words, handle, asked in (
        ("the sheet's main viewport", "main viewport", main, {"scale": "1:20"}),
        ("a line", "viewport", line, {"scale": "1:20"}),
        ("a clipped viewport's width", "clipped", clipped, {"paper_width": 50}),
        ("an isometric view's centre", "3D view", iso, {"centre": _at(o, 100, 0)[:2]}),
    ):
        words_said = refused(await do(ctx, sheets.autocad_change_viewport(handle=handle, **asked)), words, what)
        said.append(f"{what}: '{words_said[:90]}'")
    after = [await _vp(ctx, handle) for handle in (clipped, iso)]
    expect(after == before, f"a refused call changed something: {before} to {after}")
    out = await _change(ctx, clipped, scale="1:20")
    seen = await _vp(ctx, clipped)
    expect(near(seen["CustomScale"], _own(out, 0.05), 1e-9), f"the clipped viewport did not take 1:20, it reads {seen['CustomScale']}")
    return "; ".join(said) + "; nothing changed, and the clipped one still took 1:20"


# ---------------------------------------------------------------------------
# BV - what a read says of a dynamic block, a leader, a label and the extents
# ---------------------------------------------------------------------------


async def _changed_dynamic_block(ctx: Context, o: tuple[float, float]) -> tuple[str, str]:
    """Three copies of one of AutoCAD's own sample dynamic blocks, one of them changed. (block name, what was changed)."""
    for path in (await lc.dynamic_block_files(ctx))[:2]:
        try:
            brought = await data(ctx, drawing_tools.autocad_import_from_drawing(path=path, kind="blocks"))
        except Failed:
            continue  # this sample could not be read; bringing blocks in is not what BV1 measures
        names = [n for n in [*(brought.get("imported") or []), *(brought.get("skipped_existing") or [])] if not n.startswith("*")]
        for name in names[:12]:
            handle = (await data(ctx, draw.autocad_insert_block(block_name=name, position=_at(o, 0, 0))))["handle"]
            try:
                found = (await data(ctx, takeoff.autocad_get_dynamic_properties(handle=handle))).get("properties") or []
            except Failed:
                continue  # not a dynamic block
            choice = next(((p["name"], other) for p in found if not p.get("read_only") and p.get("name") != "Origin"
                           for other in p.get("allowed") or [] if other != p.get("value")), None)
            if choice is None:
                continue
            for n in (1, 2):
                handle = (await data(ctx, draw.autocad_insert_block(block_name=name, position=_at(o, 5000 * n, 0))))["handle"]
            try:
                set_to = await data(ctx, takeoff.autocad_set_dynamic_properties(handle=handle, values={choice[0]: choice[1]}))
            except Failed:
                continue
            if choice[0] in (set_to.get("changed") or {}):
                return name, f"{choice[0]} = {choice[1]}"
    raise Refused("no dynamic block to try it on: AutoCAD's own sample blocks (Sample, Dynamic Blocks) are not on this PC or could not be changed")


async def bv1_three_reads_count_a_dynamic_block_alike(ctx: Context) -> str:
    name, change = await _changed_dynamic_block(ctx, lc.origin("BV1"))
    counted = (await data(ctx, takeoff.autocad_count_blocks(block_name=name))).get("total")
    listed = await data(ctx, query.autocad_list_entities(block_name=name))
    short = await data(ctx, query.autocad_list_entities(block_name=name, summary_only=True))
    numbers = [counted, listed.get("total_matching"), short.get("total_matching")]
    expect(numbers == [3, 3, 3], f"three copies: count_blocks says {numbers[0]}, the list {numbers[1]}, the summary {numbers[2]}")
    rows = listed.get("entities") or []
    expect(len(rows) == 3 and all(row.get("block_name") == name for row in rows),
           f"the entries are named {[row.get('block_name') for row in rows]}, not {name}")
    stored = [str(row["stored_name"]) for row in rows if row.get("stored_name")]
    expect(stored and all(s.upper().startswith("*U") for s in stored), f"no entry gives the changed copy's stored name *U...: {stored}")
    return f"three copies of '{name}', one with {change}: 3 in all three answers, each under its real name, the changed one stored as {', '.join(stored)}"


async def bv3_a_leader_says_its_text(ctx: Context) -> str:
    o, words = lc.origin("BV3"), "LC DUCT 500x300"
    places = [[_at(o, 0, 1000 * n), _at(o, 500, 1000 * n + 400), _at(o, 900, 1000 * n + 400)] for n in range(3)]
    first = await lc.by_hand_leader(ctx, places[0], words)
    second = await lc.by_hand_leader(ctx, places[1], None)
    third = await lc.by_hand_leader(ctx, places[2], words)
    got = await entity(ctx, first["leader"])
    expect(near_point(got.get("arrow_point"), places[0][0]) and near_point((got.get("vertices") or [[]])[0], places[0][0]),
           f"the arrow is at {got.get('arrow_point')}, not {places[0][0]}")
    expect(words in str((got.get("attached_text") or {}).get("text")), f"its text reads {got.get('attached_text')}")
    got = await entity(ctx, second["leader"])
    expect("attached_text" in got and got["attached_text"] is None and got.get("attached_text_note"),
           f"with no text it says {got.get('attached_text')}, note {got.get('attached_text_note')}")
    await lc.by_hand_erase(ctx, third["text"])
    got = await entity(ctx, third["leader"])
    expect("attached_text" in got and got["attached_text"] is None, f"after its text was erased it still says {got.get('attached_text')}")
    which = "attached_text_unread (AutoCAD keeps the link)" if got.get("attached_text_unread") else "null (AutoCAD drops the link)"
    return f"with a text: arrow end first and '{words}'; with none: null and the note; with its text erased: {which}"


async def bv4_a_label_gives_both_its_arrow_tips(ctx: Context) -> str:
    o = lc.origin("BV4")
    tips = [_at(o, 0, 0)[:2], _at(o, 0, 800)[:2]]
    made = await data(ctx, annotate.autocad_add_multileader(landing=_at(o, 1500, 400)[:2], arrows=tips, text="LC AHU-01", height=100))
    got = await entity(ctx, made["handle"])
    found = got.get("arrow_points") or []
    expect(len(found) == 2 and all(any(near_point(p, tip, 1e-3) for p in found) for tip in tips), f"arrow_points is {found}, not {tips}")
    expect("LC AHU-01" in str(got.get("text")), f"its text reads {got.get('text')}")
    return f"arrow_points has both tips {found}, and the text is '{got.get('text')}'"


@in_its_own_drawing
async def bv7_the_extents_are_the_objects_that_are_there(ctx: Context) -> str:
    await data(ctx, draw.autocad_draw_circle(center=[0, 0], radius=100))
    far = (await data(ctx, draw.autocad_draw_circle(center=[500000, 0, 9000], radius=100)))["handle"]
    await data(ctx, document.autocad_zoom(mode="extents"))
    await lc.by_hand_erase(ctx, far)
    got = await data(ctx, query.autocad_get_extents())
    if "not measured from the objects" in str(got.get("note")):
        raise Refused("this plug-in did not measure the objects (it needs 1.9.0 or newer): the box is AutoCAD's stored one, which is BV8")
    low, high = got.get("min") or [], got.get("max") or []
    expect(near_point(low, [-100, -100, 0], 1e-3) and near_point(high, [100, 100, 0], 1e-3), f"the box is {low} to {high}, not the circle at 0,0")
    expect("bigger" in str(got.get("note")), f"no note that the stored extents are bigger: {got.get('note')}")
    note = str(got["note"])
    await data(ctx, document.autocad_zoom(mode="extents"))
    again = await data(ctx, query.autocad_get_extents())
    expect(not again.get("note"), f"after ZOOM Extents there is still a note: {again.get('note')}")
    return f"the box {low} to {high} with the note '{note[:130]}...'; after ZOOM Extents no note"


# ---------------------------------------------------------------------------
# BW - the sun, the lights and the render settings (nothing here renders)
# ---------------------------------------------------------------------------


def with_light_units(row: Callable[[Context], Awaitable[str]]) -> Callable[[Context], Awaitable[str]]:
    """LIGHTINGUNITS 2 for the row, as the register asks, and what it was afterwards."""

    @wraps(row)
    async def run(ctx: Context) -> str:
        was = await lc.by_hand_variable(ctx, "LIGHTINGUNITS", 2)
        try:
            return await row(ctx)
        finally:
            await lc.by_hand_variable(ctx, "LIGHTINGUNITS", was)

    return run


async def _light(ctx: Context, handle: str) -> dict[str, Any]:
    listed = await data(ctx, lighting.autocad_list_lights())
    found = [row for row in listed.get("lights") or [] if row.get("handle") == handle]
    expect(found, f"autocad_list_lights does not list the light {handle}")
    return found[0]


async def _new_light(ctx: Context, **asked: Any) -> str:
    return str((await data(ctx, lighting.autocad_add_light(**asked)))["handle"])


def _aims(row: dict[str, Any], way: list[float]) -> bool:
    return near_point(row.get("direction"), way, 1e-3)


@with_light_units
async def bw1_the_suns_angle_is_the_one_after_the_change(ctx: Context) -> str:
    said, last = [], None
    for what, asked, wanted in (
        ("21 March 10:00 Doha", {"date": "2026-03-21", "time": "10:00", "latitude": 25.29, "longitude": 51.53, "utc_offset": 3, "on": True}, (132.4, 55.2)),
        ("16:00", {"time": "16:00"}, (-101.0, 22.5)),
        ("latitude 9.93", {"latitude": 9.93}, None),
    ):
        sun = (await data(ctx, lighting.autocad_set_sun(**asked))).get("sun") or {}
        listed = (await data(ctx, lighting.autocad_list_lights())).get("sun") or {}
        angle = (listed.get("azimuth"), listed.get("altitude"))
        expect(None not in angle, f"{what}: autocad_list_lights gives no angle")
        if "azimuth" in sun and "altitude" in sun:
            expect(near(sun["azimuth"], angle[0], 0.01) and near(sun["altitude"], angle[1], 0.01),
                   f"{what}: set_sun says {sun['azimuth']} / {sun['altitude']}, list_lights {angle[0]} / {angle[1]}")
            how = "the same in both answers"
        else:
            expect(sun.get("angle_note"), f"{what}: set_sun gives no angle and no angle_note")
            how = f"set_sun gave angle_note instead: '{str(sun['angle_note'])[:140]}'"
        if wanted:
            away = abs((float(angle[0]) - wanted[0] + 180) % 360 - 180)
            expect(away <= 1.5 and near(angle[1], wanted[1], 1.5), f"{what}: the sun is at {angle[0]} / {angle[1]}, not about {wanted[0]} / {wanted[1]}")
        expect(angle != last, f"{what}: the sun did not move from {last}")
        last = angle
        said.append(f"{what}: {angle[0]:.1f} / {angle[1]:.1f}, {how}")
    return "; ".join(said) + ". Not read: the Sun Properties palette"


@with_light_units
async def bw2_the_list_says_where_each_light_aims(ctx: Context) -> str:
    o = lc.origin("BW2")
    distant = await _new_light(ctx, kind="distant", position=_at(o, 0, 0, 10000), target=_at(o, 5000, 0, 0), intensity=30000, shadows=False)
    spot = await _new_light(ctx, kind="spot", position=_at(o, 0, 3000, 3000), target=_at(o, 1000, 3000, 0), intensity=1500)
    point = await _new_light(ctx, kind="point", position=_at(o, 0, 6000, 3000), intensity=1500)
    row = await _light(ctx, distant)
    expect(_aims(row, [0.447, 0, -0.894]), f"the distant light's direction is {row.get('direction')}")
    expect(row.get("shadows") is False, f"its shadows read {row.get('shadows')}")
    aimed = await _light(ctx, spot)
    expect(near_point(aimed.get("target"), _at(o, 1000, 3000, 0), 1e-3), f"the spot's target is {aimed.get('target')}")
    bulb = await _light(ctx, point)
    expect(bulb.get("target") is None and bulb.get("direction") is None, f"the point light has target {bulb.get('target')}, direction {bulb.get('direction')}")
    return (f"distant: direction {row['direction']}, no shadows; spot: its target; point: neither. "
            "Not read: a FREESPOT and a lamp colour preset (made by hand), and the Properties palette")


@with_light_units
async def bw3_a_distant_light_is_changed_one_undo_a_call(ctx: Context) -> str:
    o = lc.origin("BW3")
    handle = await _new_light(ctx, kind="distant", position=_at(o, 0, 0, 10000), target=_at(o, 5000, 0, 0), intensity=30000, shadows=False)
    start = await _light(ctx, handle)

    async def change(**asked: Any) -> dict[str, dict[str, Any]]:
        out = await data(ctx, lighting.autocad_change_light(lights=[handle], **asked))
        return {str(row.get("property")): row for row in out.get("before_after") or []}

    said = await change(intensity=45000)
    expect(set(said) == {"intensity"} and near(said["intensity"]["from"], 30000, 1) and near(said["intensity"]["to"], 45000, 1),
           f"intensity 45000 gave before and after {said}")
    brighter = await _light(ctx, handle)
    expect({k: v for k, v in brighter.items() if k != "intensity"} == {k: v for k, v in start.items() if k != "intensity"},
           f"something else moved with the intensity: {start} to {brighter}")
    await lc.by_hand_undo(ctx)
    expect(near((await _light(ctx, handle)).get("intensity"), 30000, 1), "one Ctrl+Z did not take the intensity back")
    await change(intensity=45000)
    said = await change(direction=[0, 0, -1], kelvin=4000, shadows=True)
    row = await _light(ctx, handle)
    expect(_aims(row, [0, 0, -1]) and near(row.get("kelvin"), 4000, 1) and row.get("shadows") is True, f"the second change reads {row}")
    expect({"direction", "kelvin", "shadows"} <= set(said), f"before and after lists only {sorted(said)}")
    expect(near(row.get("intensity"), 45000, 1), f"the intensity moved to {row.get('intensity')}")
    await lc.by_hand_undo(ctx)
    row = await _light(ctx, handle)
    expect(row == brighter, f"one Ctrl+Z did not take the whole second change back: {row}")
    return ("30000 to 45000 lux, then straight down, 4000 K and shadows on: before and after right in the answer and in the light list, "
            "nothing else moved, one Ctrl+Z for each call. Not read: the Properties palette")


@with_light_units
async def bw4_a_spot_keeps_its_aim_and_takes_a_filter(ctx: Context) -> str:
    o = lc.origin("BW4")
    aim = _at(o, 1000, 0, 0)
    handle = await _new_light(ctx, kind="spot", position=_at(o, 0, 0, 3000), target=aim, intensity=1500)

    async def change(**asked: Any) -> tuple[dict[str, Any], dict[str, Any]]:
        out = await data(ctx, lighting.autocad_change_light(lights=[handle], **asked))
        return out, await _light(ctx, handle)

    _, row = await change(position=_at(o, 500, 500, 3000))
    expect(near_point(row.get("position"), _at(o, 500, 500, 3000), 1e-3) and near_point(row.get("target"), aim, 1e-3),
           f"moved, it is at {row.get('position')} and aims at {row.get('target')}, not at {aim}")
    _, row = await change(target=_at(o, 2000, 0, 0))
    expect(near_point(row.get("target"), _at(o, 2000, 0, 0), 1e-3), f"its new target reads {row.get('target')}")
    _, row = await change(direction=[0, 0, -1])
    place, target = row.get("position") or [0, 0, 0], row.get("target") or [0, 0, 1]
    expect(near_point(target[:2], place[:2], 1e-3) and target[2] < place[2], f"told to shine down from {place}, it aims at {target}")
    _, row = await change(rgb=[255, 0, 0])
    expect(row.get("filter_rgb") == [255, 0, 0], f"the filter reads {row.get('filter_rgb')}, not red")
    out, row = await change(kelvin=4000)  # not 3000: a new light has that, and a change to it changes nothing
    expect(row.get("filter_rgb") == [255, 0, 0] and near(row.get("kelvin"), 4000, 1), f"with 4000 K it reads {row.get('kelvin')} K, filter {row.get('filter_rgb')}")
    expect("filter" in str(out.get("warning")), f"no warning that the filter stays: {out.get('warning')}")
    _, row = await change(rgb=[255, 255, 255])
    expect(row.get("filter_rgb") in (None, [255, 255, 255]), f"white did not take the filter off: {row.get('filter_rgb')}")
    return "moved it kept its aim; then aimed at the new target; then straight down; a red filter stayed with 4000 K, with a warning; white took it off"


@with_light_units
async def bw6_a_wrong_light_change_is_refused(ctx: Context) -> str:
    o = lc.origin("BW6")
    point = await _new_light(ctx, kind="point", position=_at(o, 0, 0, 3000), intensity=1500)
    distant = await _new_light(ctx, kind="distant", position=_at(o, 0, 0, 10000), target=_at(o, 5000, 0, 0), intensity=30000)
    spot = await _new_light(ctx, kind="spot", position=_at(o, 0, 3000, 3000), target=_at(o, 1000, 3000, 0), intensity=1500)
    before = [await _light(ctx, handle) for handle in (point, distant, spot)]
    said = []
    for what, words, asked in (
        ("a target for a point light", "point", {"lights": [point], "target": _at(o, 0, 0, 0)}),
        ("a place alone for a distant light", "distant", {"lights": [distant], "position": _at(o, 0, 0, 5000)}),
        ("lux for a spot", "lux", {"lights": [spot], "intensity": 500, "intensity_unit": "lux"}),
        ("two lights, one name wrong", "NO-SUCH-LIGHT", {"lights": [spot, "NO-SUCH-LIGHT"], "intensity": 500}),
    ):
        words_said = refused(await do(ctx, lighting.autocad_change_light(**asked)), words, what)
        said.append(f"{what}: '{words_said[:90]}'")
    after = [await _light(ctx, handle) for handle in (point, distant, spot)]
    expect(after == before, f"a refused call changed a light: {before} to {after}")
    return "; ".join(said) + "; all three lights read as before"


RENDER_SETTINGS = ("RENDERTARGET", "RENDERLEVEL", "RENDERTIME", "RENDERLIGHTCALC")


async def bw7_the_render_quality_is_set_and_put_back(ctx: Context) -> str:
    was = {name: await lc.variable(name) for name in RENDER_SETTINGS}
    missing = [name for name, value in was.items() if value is None]
    if missing:
        raise Refused(f"this AutoCAD does not answer for {', '.join(missing)}")
    try:
        for asked, wanted in (
            ({"quality": "best"}, {"render_by": "levels", "levels": 10, "light_accuracy": "advanced"}),
            ({"levels": 20}, {"render_by": "levels", "levels": 20}),
            ({"minutes": 2}, {"render_by": "time", "minutes": 2}),
            ({"quality": "draft"}, {"render_by": "levels", "levels": 1, "light_accuracy": "simplified"}),
        ):
            out = await data(ctx, lighting.autocad_set_render_quality(**asked))
            wrong = {key: out.get(key) for key, value in wanted.items() if out.get(key) != value}
            expect(not wrong, f"{asked}: the answer says {wrong}, not {wanted}")
            target, level, minutes, light = [await lc.variable(name) for name in RENDER_SETTINGS]
            seen = {"render_by": {0: "levels", 1: "time"}.get(target), "levels": level, "minutes": minutes,
                    "light_accuracy": {0: "simplified", 1: "basic", 2: "advanced"}.get(light)}
            expect(all(seen[key] == value for key, value in wanted.items()), f"{asked}: AutoCAD's own settings read {seen}")
        await lc.by_hand_undo(ctx)
        back = (await lc.variable("RENDERTARGET"), await lc.variable("RENDERTIME"))
        expect(back == (1, 2), f"one Ctrl+Z after draft gives RENDERTARGET {back[0]}, RENDERTIME {back[1]}, not back to 2 minutes")
    finally:
        for name, value in was.items():
            await lc.by_hand_variable(ctx, name, value)
    return ("best = 10 levels, advanced; 20 levels; 2 minutes; draft = 1 level, simplified: the answers and AutoCAD's own settings agree, and one "
            "Ctrl+Z took the last call back; all put back as they were. Not read: the RPREF palette and the preset it names")


# ---------------------------------------------------------------------------
# CI - heights, gaps at blocks, and words with a format
# ---------------------------------------------------------------------------


async def ci1_flat_work_goes_to_zero_and_climbing_work_stays(ctx: Context) -> str:
    o, up = lc.origin("CI1"), 300.0
    line, circle, text, upright, small = await drawn(
        ctx,
        {"type": "line", "start": _at(o, 0, 0, 500), "end": _at(o, 1000, 0, 900)},
        {"type": "circle", "center": _at(o, 0, 500, up), "radius": 100},
        {"type": "text", "position": _at(o, 0, 1000, up), "text": "LC CI1", "height": 100, "align": "center"},
        {"type": "line", "start": _at(o, 0, 1500, 0), "end": _at(o, 0, 1500, 800)},
        {"type": "circle", "center": _at(o, 3000, 0), "radius": 50},
    )
    await data(ctx, blocks.autocad_make_block(name="LC-CI1-TAG", handles=[small], base_point=_at(o, 3000, 0)[:2], keep_originals=True,
                                              attributes=[{"tag": "TAG", "default": "A1", "height": 50}]))
    block = str((await data(ctx, draw.autocad_insert_block(block_name="LC-CI1-TAG", position=_at(o, 2000, 0, up))))["handle"])
    climbing = str((await data(ctx, solids.autocad_draw_3d_path(points=[_at(o, 0, 2000, 0), _at(o, 500, 2000, 300), _at(o, 900, 2100, 700)])))["handle"])
    everything = [line, circle, text, block, climbing, upright]

    async def places() -> dict[str, list[Any]]:
        ends, words = await entity(ctx, line), await props(ctx, text, "InsertionPoint", "TextAlignmentPoint")
        return {
            "line start": ends.get("start"), "line end": ends.get("end"),
            "circle": (await entity(ctx, circle)).get("center"), "text": words["TextAlignmentPoint"], "text start": words["InsertionPoint"],
            "block": (await entity(ctx, block)).get("insertion_point"), "attribute": (await lc.by_hand_attribute(ctx, block, {}))["InsertionPoint"],
        }

    before = await places()
    expect(near(before["block"][2], up) and near(before["circle"][2], up), f"the set-up is not at Z {up:g}: {before}")
    dry = await data(ctx, convert.autocad_tidy_entities(flatten_z=0, handles=everything, dry_run=True))
    expect(await places() == before, "the dry run moved something")
    out = await data(ctx, convert.autocad_tidy_entities(flatten_z=0, handles=everything, dry_run=False))
    after = await places()
    high = [f"{what} at Z {place[2]}" for what, place in after.items() if not near(place[2], 0)]
    expect(not high, f"still not at Z 0: {', '.join(high)}")
    moved = [what for what, place in after.items() if not near_point(place[:2], before[what][:2], 1e-6)]
    expect(not moved, f"moved in plan: {', '.join(moved)}")
    for what, answer in (("dry run", dry), ("real run", out)):
        left = {str(row.get("handle")): row.get("reason") for row in (answer.get("not_flattened") or {}).get("first") or []}
        expect(set(left) == {climbing, upright} and all(left.values()), f"{what}: not_flattened names {left}, not the 3D polyline and the upright line")
    path, post = await entity(ctx, climbing), await entity(ctx, upright)
    expect(near((path.get("vertices") or [[0, 0, 0]])[-1][2], 700) and near((post.get("end") or [0, 0, 0])[2], 800), "a climbing object was changed")
    return ("line, circle, centred text, block and its attribute are at Z 0 and did not move in plan; the 3D polyline and the upright line are "
            f"as they were, in not_flattened: {'; '.join(str(v)[:90] for v in left.values())}")


@ends_on_model
async def ci5_the_gap_keeps_the_height_and_the_sheet_stays_whole(ctx: Context) -> str:
    o, layer = lc.origin("CI5"), "LC-CI5-LOCKED"
    run = {"start": _at(o, 0, 0, 3000), "end": _at(o, 1000, 0, 3000)}
    pipe, locked, valve = await drawn(ctx, {"type": "line", **run}, {"type": "line", **run, "layer": layer},
                                      {"type": "rectangle", "corner1": _at(o, 400, 2950)[:2], "corner2": _at(o, 600, 3050)[:2]})
    # Drawn away from the pipe: the loose copy the block is made from would be cut by it too, rightly.
    await data(ctx, blocks.autocad_make_block(name="LC-CI5-VALVE", handles=[valve], base_point=_at(o, 500, 3000)[:2], keep_originals=True))
    block = str((await data(ctx, draw.autocad_insert_block(block_name="LC-CI5-VALVE", position=_at(o, 500, 0))))["handle"])
    await sheet(ctx, "LC-CI5", "A3")
    frame = (await drawn(ctx, {"type": "line", "start": _at(o, 0, 0)[:2], "end": _at(o, 1000, 0)[:2]}, space="paper"))[0]
    await _to_tab(ctx, "Model")
    await data(ctx, layers.autocad_set_layer_state(name=layer, locked=True))
    try:
        out = await data(ctx, geometry_tools.autocad_break_at_blocks(block_handles=[block]))
    finally:
        await data(ctx, layers.autocad_set_layer_state(name=layer, locked=False))
    pieces = [await entity(ctx, handle) for handle in [pipe, *(out.get("new_handles") or [])]]
    expect(out.get("broken") == 1 and len(pieces) == 2, f"broken {out.get('broken')}, {len(pieces)} pieces, not one pipe in two")
    ends = [point for piece in pieces for point in (piece.get("start") or [0, 0, 0], piece.get("end") or [0, 0, 0])]
    expect(all(near(point[2], 3000) for point in ends), f"the ends are at Z {[point[2] for point in ends]}, not all 3000")
    along = sorted(round(point[0] - o[0], 1) for point in ends)
    expect(along[0] == 0 and along[3] == 1000 and along[1] < 500 < along[2], f"no gap at the block: the pipe's ends are at x {along}")
    skipped = {str(row.get("handle")): str(row.get("reason")) for row in out.get("skipped") or []}
    expect(layer in skipped.get(locked, ""), f"the locked line is not in skipped with its layer: {skipped}")
    for what, handle in (("the locked line", locked), ("the sheet's frame line", frame)):
        length = (await props(ctx, handle, "Length"))["Length"]
        expect(near(length, 1000), f"{what} is {length} long, not 1000")
    return f"the pipe is cut from {along[1]:g} to {along[2]:g} (the block is from 400 to 600) with all four ends at Z 3000; the locked line is whole, in skipped: '{skipped[locked][:90]}'; the sheet's line is whole"


async def ci7_new_words_keep_the_format(ctx: Context) -> str:
    o, coded = lc.origin("CI7"), "{\\C1;LCFCU-01}"
    label = (await data(ctx, annotate.autocad_add_multileader(landing=_at(o, 1500, 400)[:2], arrows=[_at(o, 0, 0)[:2]], text=coded, height=100)))["handle"]
    table = (await data(ctx, annotate.autocad_add_table(position=_at(o, 0, -500)[:2], rows=[[coded, "1"]], headers=["TAG", "QTY"])))["handle"]
    dimension, small = await drawn(
        ctx,
        {"type": "dimension", "point1": _at(o, 0, 3000)[:2], "point2": _at(o, 2000, 3000)[:2], "text_position": _at(o, 1000, 3300)[:2], "text_override": coded},
        {"type": "circle", "center": _at(o, 5000, 0), "radius": 50},
    )
    await data(ctx, blocks.autocad_make_block(name="LC-CI7-TAG", handles=[small], base_point=_at(o, 5000, 0)[:2], keep_originals=True,
                                              attributes=[{"tag": "TAG", "default": "A1", "height": 50}]))
    block = str((await data(ctx, draw.autocad_insert_block(block_name="LC-CI7-TAG", position=_at(o, 4000, 0))))["handle"])
    not_read: list[str] = []
    try:
        await lc.by_hand_attribute(ctx, block, {"MTextAttribute": True, "TextString": coded})
    except Refused as why:
        not_read.append(f"the multiline attribute ({str(why)[:110]})")

    async def words() -> dict[str, str]:
        found = {
            "the multileader": str((await props(ctx, label, "TextString"))["TextString"]),
            "the dimension": str((await props(ctx, dimension, "TextOverride"))["TextOverride"]),
            "the table cell": await lc.table_cell(ctx, table, "LCFCU-01", "LCAHU-07"),
        }
        if not not_read:
            found["the multiline attribute"] = str((await lc.by_hand_attribute(ctx, block, {}))["TextString"])
        return found

    before = await words()
    out = await data(ctx, text_tools.autocad_find_replace_text(find="LCFCU-01", replace="LCAHU-07"))
    after = await words()
    unchanged = [f"{what} reads '{text}'" for what, text in after.items() if "LCAHU-07" not in text or "LCFCU" in text]
    expect(not unchanged, f"the words did not change: {', '.join(unchanged)}. The answer: {str(out)[:160]}")
    kept, lost = [], []
    for what, text in after.items():
        if "\\C1;" not in before[what]:
            not_read.append(f"the look of {what} (AutoCAD gives a script no codes for it: '{before[what]}')")
        else:
            (kept if "\\C1;" in text else lost).append(what)
    expect(not lost, f"the words changed, and the format is lost in: {', '.join(lost)}")
    if not kept:
        raise Refused(f"the words changed, and no format could be read before or after: {'; '.join(not_read)}")
    return f"LCFCU-01 became LCAHU-07 in {', '.join(after)}; the red stayed in {', '.join(kept)}." + (f" Not read: {'; '.join(not_read)}" if not_read else "")


# ---------------------------------------------------------------------------
# CJ - a layer that goes only when nothing else needs it
# ---------------------------------------------------------------------------


async def cj3_an_attribute_keeps_its_layer(ctx: Context) -> str:
    o, needed, free = lc.origin("CJ3"), "LC-CJ3-DUCT", "LC-CJ3-FREE"
    small = (await drawn(ctx, {"type": "circle", "center": _at(o, 3000, 0), "radius": 50}))[0]
    await data(ctx, blocks.autocad_make_block(name="LC-CJ3-TAG", handles=[small], base_point=_at(o, 3000, 0)[:2], keep_originals=True,
                                              attributes=[{"tag": "TAG", "default": "A1", "height": 50}]))
    for layer in (needed, free):
        await data(ctx, layers.autocad_create_layer(name=layer))
    first = str((await data(ctx, draw.autocad_insert_block(block_name="LC-CJ3-TAG", position=_at(o, 0, 0), layer="0")))["handle"])
    second = str((await data(ctx, draw.autocad_insert_block(block_name="LC-CJ3-TAG", position=_at(o, 1000, 0), layer=free)))["handle"])
    await lc.by_hand_attribute(ctx, first, {"Layer": needed})
    await lc.by_hand_attribute(ctx, second, {"Layer": free})
    said = refused(await do(ctx, layers.autocad_delete_layer(name=needed, delete_contents=True, confirm=True)), "attribute", "the first delete")
    expect(await lc.has_layer(ctx, needed) and await there(ctx, first), "it was refused, and the layer or the block is gone")
    out = await data(ctx, layers.autocad_delete_layer(name=free, delete_contents=True, confirm=True))
    expect(out.get("deleted") is True and not await lc.has_layer(ctx, free), f"the second layer did not go: {str(out)[:160]}")
    expect(not await there(ctx, second), "the layer went, and the block on it is still there")
    return f"with the attribute on it and the block on 0: refused ('{said[:150]}'); with both on it: the block and the layer went"


async def cj14_a_layer_of_fifty_dimensions_goes(ctx: Context) -> str:
    o, layer = lc.origin("CJ14"), "LC-CJ14-DIMS"
    handles = await drawn(ctx, *({"type": "dimension", "point1": _at(o, 0, 100 * n)[:2], "point2": _at(o, 1000, 100 * n)[:2],
                                  "text_position": _at(o, 500, 100 * n + 50)[:2], "layer": layer} for n in range(50)))
    started = time.monotonic()
    out = await data(ctx, layers.autocad_delete_layer(name=layer, delete_contents=True, confirm=True))
    seconds = time.monotonic() - started
    expect(out.get("deleted") is True and not await lc.has_layer(ctx, layer), f"the layer did not go: {str(out)[:160]}")
    expect(out.get("entities_deleted") == 50, f"{out.get('entities_deleted')} objects erased, not 50")
    expect(not await there(ctx, handles[0]), "the layer went, and a dimension is still there")
    return f"50 dimensions and their layer went in {seconds:.1f} s"


# ---------------------------------------------------------------------------
# CL - finding text without a trace
# ---------------------------------------------------------------------------


async def cl3_a_search_leaves_no_undo_step(ctx: Context) -> str:
    o = lc.origin("CL3")
    await drawn(ctx, {"type": "text", "position": _at(o, 0, 500), "text": "LC-CL3 AHU-01", "height": 100})
    await lc.in_front(ctx)
    line = await lc.by_hand_line(_at(o, 0, 0), _at(o, 1000, 0))
    found = await data(ctx, query.autocad_find_text(query="LC-CL3 AHU-01"))
    expect(found.get("total_matching") == 1, f"the search found {found.get('total_matching')}, not the one text")
    await lc.by_hand_undo(ctx)
    expect(not await there(ctx, line), "one Ctrl+Z after the search did not take the line drawn before it: the search left a step")
    return "a line drawn by hand, a search that found 1, one Ctrl+Z: the line went, so the search left no undo step"


MANY = 1000


@in_its_own_drawing
async def cl6_a_search_through_many_dimensions_is_timed(ctx: Context) -> str:
    out = await data(ctx, batch.autocad_batch_draw(return_handles=False, operations=[
        {"type": "dimension", "point1": [2000 * (n % 40), 500 * (n // 40)], "point2": [2000 * (n % 40) + 1000, 500 * (n // 40)],
         "text_position": [2000 * (n % 40) + 500, 500 * (n // 40) + 200]} for n in range(MANY)]))
    expect(out.get("created") == MANY, f"only {out.get('created')} of {MANY} dimensions were drawn")
    started = time.monotonic()
    found = await data(ctx, query.autocad_find_text(query="zzz"))
    seconds = time.monotonic() - started
    expect(found.get("total_matching") == 0, f"zzz was found {found.get('total_matching')} times")
    return (f"query=zzz through {MANY} plain dimensions took {seconds:.1f} s. Not read: a real drawing with thousands of dimensions, and whether "
            "AutoCAD stays usable meanwhile")


# ---------------------------------------------------------------------------
# T7 - an undo step that holds nothing
# ---------------------------------------------------------------------------


async def t7_a_job_that_moved_nothing_leaves_no_step(ctx: Context) -> str:
    o = lc.origin("T7")
    texts = await drawn(ctx, *({"type": "text", "position": _at(o, 0, 300 * n), "text": "LC T7 SAME", "height": 100} for n in range(2)))
    await lc.in_front(ctx)
    line = await lc.by_hand_line(_at(o, 0, 1000), _at(o, 1000, 1000))
    out = await data(ctx, text_tools.autocad_align_text(handles=texts, mode="left"))
    expect(out.get("moved") == 0, f"the two texts were lined up already, and {out.get('moved')} moved")
    await lc.by_hand_undo(ctx)
    expect(not await there(ctx, line), "one Ctrl+Z did not take the line drawn before the job: the empty undo step is real (05 section 26)")
    return ("Ask to Keep off: autocad_align_text moved nothing, and one Ctrl+Z took the line drawn by hand before it, so no empty step is in between. "
            "Not read: what the Undo drop-down shows, and the same with Ask to Keep on and find and replace")


_NEW = frozenset({"new_plugin"})
_NO_ERASE = frozenset({"no_erase_question"})

CHECKS: tuple[Check, ...] = (
    Check("CK23", "CK", "undo is right with the older plug-in and the new server",
          ck23_the_new_server_undoes_with_the_older_plugin, frozenset({"old_plugin"}), keeps=True),
    Check("CK18", "CK", "undo takes back a circle, a layer, and one after a preview",
          ck18_undo_works_after_a_circle_a_layer_and_a_preview, keeps=True),
    Check("BQ3", "BQ", "a deleted viewport is one object, or the second is named",
          bq3_a_viewport_is_one_object_or_the_second_is_named, _NEW | _NO_ERASE),
    Check("BQ4", "BQ", "a PDF names what changed and asks for no edit",
          bq4_a_pdf_names_what_changed_and_asks_for_no_edit, _NEW | {"publish"}),
    Check("BQ5", "BQ", "moving a table names the table", bq5_moving_a_table_names_the_table, _NEW),
    Check("BQ6", "BQ", "undo after AutoLISP is refused with one reason", bq6_undo_after_lisp_is_refused_with_one_reason,
          frozenset({"admin"})),
    Check("BQ7", "BQ", "a LISP error gives one undo instruction", bq7_a_lisp_error_gives_one_undo_instruction, frozenset({"admin"})),
    Check("BW1", "BW", "the sun's angle is the one after the change", bw1_the_suns_angle_is_the_one_after_the_change),
    Check("BV1", "BV", "three reads count a dynamic block alike", bv1_three_reads_count_a_dynamic_block_alike),
    Check("BV3", "BV", "a leader says its text, or that it has none", bv3_a_leader_says_its_text),
    Check("BV4", "BV", "a label gives both its arrow tips", bv4_a_label_gives_both_its_arrow_tips),
    Check("BV7", "BV", "the extents are the objects that are there", bv7_the_extents_are_the_objects_that_are_there),
    Check("BR1", "BR", "a landscape sheet gets a landscape picture", br1_a_landscape_sheet_gets_a_landscape_picture),
    Check("BR2", "BR", "a wide 3D view gets a landscape picture", br2_a_wide_3d_view_gets_a_landscape_picture),
    Check("BR4", "BR", "a window off the sheet is warned", br4_a_window_off_the_sheet_is_warned),
    Check("BR8", "BR", "where the time of a preview goes", br8_where_the_time_of_a_preview_goes),
    Check("BR9", "BR", "close-ups cut from one plot", br9_close_ups_cut_from_one_plot),
    Check("BT1", "BT", "a window is set on a page setup", bt1_a_window_is_set_on_a_page_setup),
    Check("BT2", "BT", "a missing plot style puts the page setup back", bt2_a_missing_plot_style_puts_the_page_setup_back),
    Check("BT3", "BT", "copies keep the page setup and go last", bt3_copies_keep_the_page_setup_and_go_last, _NEW),
    Check("BT4", "BT", "a sheet goes where it is asked", bt4_a_sheet_goes_where_it_is_asked, _NEW),
    Check("BT5", "BT", "a viewport grows and is aimed again", bt5_a_viewport_grows_and_is_aimed_again, _NEW),
    Check("BT6", "BT", "scale, area, twist and lock change one by one", bt6_scale_area_twist_and_lock_change_one_by_one, _NEW),
    Check("BT8", "BT", "what a viewport cannot be given is refused", bt8_what_a_viewport_cannot_be_given_is_refused, _NEW),
    Check("CJ3", "CJ", "an attribute keeps its layer", cj3_an_attribute_keeps_its_layer, _NO_ERASE),
    Check("CJ14", "CJ", "a layer of fifty dimensions goes", cj14_a_layer_of_fifty_dimensions_goes, _NO_ERASE),
    Check("CI1", "CI", "flat work goes to zero, climbing work stays", ci1_flat_work_goes_to_zero_and_climbing_work_stays),
    Check("CI5", "CI", "the gap keeps the height, the sheet stays whole", ci5_the_gap_keeps_the_height_and_the_sheet_stays_whole, _NO_ERASE),
    Check("CI7", "CI", "new words keep the format", ci7_new_words_keep_the_format),
    Check("CL3", "CL", "a search leaves no undo step", cl3_a_search_leaves_no_undo_step),
    Check("CL6", "CL", "a search through many dimensions is timed", cl6_a_search_through_many_dimensions_is_timed),
    Check("BW2", "BW", "the list says where each light aims", bw2_the_list_says_where_each_light_aims, _NEW),
    Check("BW3", "BW", "a distant light is changed, one undo a call", bw3_a_distant_light_is_changed_one_undo_a_call, _NEW),
    Check("BW4", "BW", "a spot keeps its aim and takes a filter", bw4_a_spot_keeps_its_aim_and_takes_a_filter, _NEW),
    Check("BW6", "BW", "a wrong light change is refused", bw6_a_wrong_light_change_is_refused, _NEW),
    Check("BW7", "BW", "the render quality is set and put back", bw7_the_render_quality_is_set_and_put_back),
    Check("T7", "T", "a job that moved nothing leaves no step", t7_a_job_that_moved_nothing_leaves_no_step),
)

_STOP = "a call has to be stopped in a chat while AutoCAD asks or works"
_NO_ROW = "no script row yet: "
_OLD = "needs the plug-in from before the newer one, which must not be put back for it"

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
    "BQ1": "twenty lines are erased by hand while the chat works",
    "BQ2": "the erase question has to be on, and its box is read and answered with Enter",
    "BQ8": "the erase question has to be on, with a line in each of two drawings",
    "BQ9": _OLD,
    "BR3": _NO_ROW + "a copied sheet previewed in five pictures, which are looked at",
    "BR10": "a paper size is added to the PNG plotter by hand, in AutoCAD's Plotter Manager",
    "BR5": "a chat is asked to show a sheet, and which tab is in front is looked at",
    "BR6": "a chat is asked to show a sheet between a line and its undo",
    "BR7": "two realistic pictures are compared by eye, at 10:00 and at 16:00",
    "BT7": "double-click into the viewport and pan it by hand first",
    "BT9": _OLD,
    "BT10": "needs a sheet measured in inches from a page setup of the modeller's, and the wall measured on the plot",
    "BT11": "goes with BT10: the same steps on a sheet in millimetres, and the plot looked at",
    "BT12": "needs a printer that names its sheets the print schema way (psk:ISOA3)",
    "BT13": "AutoCAD has to be kept busy by hand at the moment Heron starts, and then saved",
    "BT14": "the scripts themselves are run by hand, with two AutoCADs connected",
    "BV2": "an arc-length dimension and a multiline are drawn by hand, and the objects are picked",
    "BV5": "whether the chat itself refuses a long answer shows only in a chat",
    "BV6": _NO_ROW + "a wildcard search, compact, in a drawing with DN sizes",
    "BV8": "needs a plug-in of 1.8, or the server started without the plug-in",
    "BW5": _NO_ROW + "a light inside a block placed three times, and one on a locked layer",
    "BW8": "the owner presses Render, which this script never does",
    "BW9": _OLD,
    "CI2": _NO_ROW + "a block made on a sheet, which is looked at there",
    "CI3": _NO_ROW + "a block refused for a locked layer and for two spaces",
    "CI4": _NO_ROW + "blocks and labels along a line on a sheet, which are looked at there",
    "CI6": _NO_ROW + "a room name with its own height, and a word half in red",
    "CI8": _NO_ROW + "shapes at a height, in world and in a raised UCS",
    "CI9": "PLINE is drawn by hand with PLINETYPE 0",
    "CI10": _NO_ROW + "words changed on one of two layers whose names differ by a dot and a dash",
    "CI11": _NO_ROW + "a count that names the labels and tables it left out",
    "CI12": _NO_ROW + "blocks and objects refused for a bad layer name",
    "CI13": "a sign typed in AutoCAD's own text editor is made by hand",
    "CJ1": _NO_ROW + "two layers whose names differ by a dot and a dash",
    "CJ2": _NO_ROW + "a layer that a block definition uses inside",
    "CJ4": "a dynamic block or an array is made by hand on the layer",
    "CJ5": _NO_ROW + "a layer with a linetype that is not there, then with one that is",
    "CJ6": _NO_ROW + "a colour and a mirror with one line on a locked layer",
    "CJ7": "needs a title block of your own on a sheet, on a locked layer",
    "CJ8": _NO_ROW + "two sheets with a plot style that does not exist",
    "CJ9": "needs AutoCAD to refuse a sun setting, which cannot be asked for",
    "CJ10": _NO_ROW + "a line with a misspelt linetype, and with a bad layer name",
    "CJ11": _NO_ROW + "the render exposure set twice to the same number",
    "CJ12": _NO_ROW + "the current layer frozen and switched off by a wildcard",
    "CJ13": "needs a title block of your own, with one sheet named twice",
    "CJ15": "fifteen hundred dimensions take too long for a quick run",
    "CL1": "the drawing with its four kinds of text is made by hand, and the places are looked at",
    "CL2": "it goes on from CL1, in the same drawing",
    "CL4": "needs the server started without the plug-in",
    "CL5": "a balloon (a multileader with a block) is drawn by hand",
    "CL7": "needs AutoCAD MEP or Architecture, with a duct or a wall drawn",
    "CL8": "needs AutoCAD MEP or Architecture, as CL7",
    "CL9": _NO_ROW + "a layer of lines, a circle and a spline, measured two ways",
    "CL10": _NO_ROW + "two layers whose names differ by a dot and a dash, counted",
}
