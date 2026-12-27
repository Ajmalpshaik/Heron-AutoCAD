"""Live checks for what single tools learned in December 2026 (groups BO, BY, CA, CE).

Run by ``live_check.py``; see ``live_common.py`` for the rules every check keeps.

BO: a window preview in 3D, patterned section faces, one block imported.
BY: a label's arrowhead, a table's alignment and margins.
CA: inside blocks, layer materials, erasing by a rule.
CE: names inside a list that a tool does not use.

Every row works in a new metric drawing of the runner's own and closes it again
without saving. Nothing here renders. Where the register says "look at the
picture", the picture's own pixels are read (``live_common.ink``): how big the
drawing in it is, and whether there is something thicker than a line at an arrow's
tip. What was not read is said in the evidence, after "Not read:".
"""

from __future__ import annotations

import math
import time
from collections import Counter
from collections.abc import Awaitable, Callable
from functools import wraps
from pathlib import Path
from typing import Any

import live_common as lc
from live_check_open_issues import (
    data,
    do,
    picture,
    props,
    read,
    refused,
    sheet,
    there,
    viewport,
)
from live_common import Check, Context, Failed, Refused, expect, near, near_point

from autocad_mcp.tools import (
    activity,
    annotate,
    batch,
    coordinates,
    document,
    draw,
    drawing_tools,
    labels,
    layers,
    materials,
    modify,
    sections,
    settings,
    solids,
    tables,
    takeoff,
    text_tools,
)


def in_a_metric_drawing(row: Callable[[Context], Awaitable[str]]) -> Callable[[Context], Awaitable[str]]:
    """The row works in a new metric drawing of the runner's own, closed again without saving."""

    @wraps(row)
    async def run(ctx: Context) -> str:
        name = await lc.fresh(ctx)
        try:
            return await row(ctx)
        finally:
            await lc.close_drawing(ctx, name)

    return run


# ---------------------------------------------------------------------------
# BO - a window preview in 3D, large section faces, one block imported
# ---------------------------------------------------------------------------

WINDOW = {"area": "window", "corner1": [-100, -100], "corner2": [1100, 600], "width_px": 640}


async def _box_and_circle(ctx: Context) -> None:
    """The solid box of 1000 x 500 at 0,0,0 and the circle far away from it."""
    await data(ctx, solids.autocad_add_solid(shape="box", base=[500, 250, 0], length=1000, width=500, height=300))
    await data(ctx, draw.autocad_draw_circle(center=[5000, 5000], radius=100))


def _from_above(pictures: list[Any], what: str) -> str:
    """The first picture holds the box alone, as seen from above: 1000 x 500, and most of the picture wide."""
    seen = lc.ink(pictures[0])
    expect(seen is not None, f"{what}: the picture is empty")
    assert seen is not None
    expect(abs(seen.shape - 2.0) <= 0.1,
           f"{what}: what is drawn is {seen.shape:.2f} times as wide as high, not 2 as the box is from above")
    expect(seen.fills >= 0.5, f"{what}: the box takes {seen.fills:.0%} of the picture's width, so more than the window was plotted")
    return f"{seen.shape:.2f} times as wide as high, {seen.fills:.0%} of the picture's width"


def _as_before(before: dict[str, Any], after: dict[str, Any], what: str) -> None:
    """The view on the screen is the one from before, value by value."""

    def alike(a: Any, b: Any) -> bool:
        if isinstance(a, list) and isinstance(b, list):
            return near_point(a, b, 1e-3)
        return near(a, b, 1e-3) if isinstance(a, (int, float)) and isinstance(b, (int, float)) else a == b

    moved = [f"{name} {before[name]} to {after.get(name)}" for name in before if not alike(before[name], after.get(name))]
    expect(not moved, f"{what} the view is another one: {', '.join(moved)}")


def _put_back(info: dict[str, Any]) -> None:
    expect("plan view" in str(info.get("view_note")) and "put back" in str(info.get("view_note")),
           f"view_note does not say that a plan view was used and the view put back: {info.get('view_note')}")
    expect(not info.get("warning"), f"there is a warning: {str(info.get('warning'))[:160]}")


async def _tilted(ctx: Context, style: str = "hidden") -> dict[str, Any]:
    await data(ctx, solids.autocad_set_3d_view(direction="sw_iso", visual_style=style))
    now = await lc.view(ctx)
    if abs(float(now["VIEWDIR"][0])) < 1e-6:
        raise Refused(f"the view could not be tilted to try it on: VIEWDIR {now['VIEWDIR']}")
    return now


@in_a_metric_drawing
async def bo1_a_window_in_3d_is_seen_from_above(ctx: Context) -> str:
    await _box_and_circle(ctx)
    before = await _tilted(ctx)
    pictures, info = await picture(ctx, **WINDOW, detail=1)
    said = _from_above(pictures, "the window")
    _put_back(info)
    _as_before(before, await lc.view(ctx), "after the preview")
    return f"the picture holds the box alone, from above ({said}); view_note says so, no warning; the SW iso view is as before. Not read: the visual style on the screen"


@in_a_metric_drawing
async def bo2_five_pictures_with_perspective_on(ctx: Context) -> str:
    await _box_and_circle(ctx)
    await _tilted(ctx)
    await data(ctx, document.autocad_set_variable(name="PERSPECTIVE", value=1))
    before = await lc.view(ctx)
    if int(before.get("PERSPECTIVE") or 0) != 1:
        raise Refused("perspective did not go on in this view, so there is nothing to try")
    pictures, info = await picture(ctx, **WINDOW, detail=2)
    expect(len(pictures) == 5, f"{len(pictures)} picture(s) came back, not 5")
    said = _from_above(pictures, "the first picture")
    parts = info.get("detail") or []
    expect(len(parts) == 4, f"{len(parts)} close-ups are named, not 4")
    xs, ys = ([float(part[corner][axis]) for part in parts for corner in ("corner1", "corner2")] for axis in (0, 1))
    expect(min(xs) <= -99 and max(xs) >= 1099 and min(ys) <= -99 and max(ys) >= 599,
           f"the close-ups reach from {min(xs):g},{min(ys):g} to {max(xs):g},{max(ys):g}, not over the whole window")
    empty = [n for n, one in enumerate(pictures[1:], 2) if lc.ink(one) is None]
    expect(not empty, f"close-up picture(s) {empty} are empty, though the box reaches into every quarter")
    _put_back(info)
    _as_before(before, await lc.view(ctx), "after the preview")
    return f"five pictures, the first from above ({said}), four close-ups over the whole window; the view is back with PERSPECTIVE 1"


@in_a_metric_drawing
async def bo3_a_turned_ucs_is_refused(ctx: Context) -> str:
    await _box_and_circle(ctx)
    await _tilted(ctx)
    await data(ctx, coordinates.autocad_set_ucs(mode="origin", rotation=30))
    before = await lc.view(ctx)
    expect(int(before["WORLDUCS"]) == 0, "the UCS was not turned, so there is nothing to refuse")
    said = refused(await do(ctx, document.autocad_preview(**WINDOW, detail=1)), "UCS is not World", "the preview in a turned UCS")
    for words in ("mode='world'", "area='view'"):
        expect(words in said, f"the refusal does not name {words}: {said[:200]}")
    _as_before(before, await lc.view(ctx), "after the refusal")
    await data(ctx, coordinates.autocad_set_ucs(mode="world"))
    pictures, info = await picture(ctx, **WINDOW, detail=1)
    shown = _from_above(pictures, "after the UCS was set to World")
    _put_back(info)
    return f"refused ('{said[:90]}...'), naming both ways out, the view and the UCS as they were; with the UCS on World the picture is right ({shown})"


@in_a_metric_drawing
async def bo4_a_twisted_view_is_refused(ctx: Context) -> str:
    await _box_and_circle(ctx)
    await data(ctx, coordinates.autocad_set_ucs(mode="origin", rotation=30))
    await lc.by_hand_twist(ctx)
    await data(ctx, coordinates.autocad_set_ucs(mode="world"))
    before = await lc.view(ctx)
    if abs(float(before["VIEWTWIST"])) < 1e-6 or int(before["WORLDUCS"]) != 1:
        raise Refused(f"the runner could not twist the view (VIEWTWIST {before['VIEWTWIST']}, WORLDUCS {before['WORLDUCS']})")
    said = refused(await do(ctx, document.autocad_preview(**WINDOW, detail=1)), "VIEWTWIST", "the preview of a twisted view")
    expect("PLAN" in said and "World" in said, f"the refusal does not name PLAN World: {said[:200]}")
    _as_before(before, await lc.view(ctx), "after the refusal")
    return (f"a view twisted by {math.degrees(float(before['VIEWTWIST'])):.0f} degrees is refused, naming VIEWTWIST and PLAN World, "
            "and is still twisted. The twist was made with a turned UCS and PLAN, not with DVIEW")


@in_a_metric_drawing
async def bo5_a_plan_view_is_as_before(ctx: Context) -> str:
    await _box_and_circle(ctx)
    before = await lc.view(ctx)
    pictures, info = await picture(ctx, **WINDOW, detail=1)
    expect(len(pictures) == 1, f"{len(pictures)} pictures came back, not one")
    said = _from_above(pictures, "the window")
    expect("view_note" not in info, f"view_note is there in a plan view: {info.get('view_note')}")
    _as_before(before, await lc.view(ctx), "after the preview")
    return f"one picture of the box ({said}), no view_note, and the view is as before"


async def _two_boxes(ctx: Context) -> dict[str, Any]:
    """A big box and a thin one beside it, and the cut through both of them."""
    await data(ctx, solids.autocad_add_solid(shape="box", base=[500, 0, 0], length=1000, width=300, height=600))
    await data(ctx, solids.autocad_add_solid(shape="box", base=[1200, 0, 0], length=50, width=50, height=600))
    return {"points": [[-100, 0], [1400, 0]], "insert_at": [0, 3000]}


def _patterns(parts: list[dict[str, Any]]) -> list[tuple[str, float]]:
    return [(str(p.get("PatternName")), float(p.get("PatternScale") or 0)) for p in parts if p.get("ObjectName") == "AcDbHatch"]


@in_a_metric_drawing
async def bo6_the_large_cut_gets_the_pattern(ctx: Context) -> str:
    cut = await _two_boxes(ctx)
    before, blocks_before = await lc.objects(ctx), await lc.names_in(ctx, "Blocks")
    raw = await do(ctx, sections.autocad_section_plane(**cut, large_cut_area=300000, large_cut_scale=10))
    out = read(raw)
    expect(lc.first_line(raw).startswith("DONE"), f"the first line is not DONE: {lc.first_line(raw)[:120]}")
    expect(out.get("large_cut_patterned") == 1, f"large_cut_patterned is {out.get('large_cut_patterned')}, not 1")
    found = _patterns(await lc.block_parts(ctx, str(out["block"])))
    large = [p for p in found if p[0].upper() == "ANSI31" and near(p[1], 10)]
    expect(len(large) == 1 and len(found) > 1, f"the hatches in the block are {found}: one ANSI31 at 10 and another one were expected")
    await lc.by_hand_undo(ctx)
    after = await lc.objects(ctx)
    expect(after == before, f"one Ctrl+Z left {after} objects, not the {before} from before the section")
    left = sorted(set(await lc.names_in(ctx, "Blocks")) - set(blocks_before))
    expect(not left, f"one Ctrl+Z left the section's block: {left}")
    return f"one face patterned: the hatches are {', '.join(f'{n} at {s:g}' for n, s in found)}; one Ctrl+Z took the section, its plane and its block back"


@in_a_metric_drawing
async def bo7_without_the_option_the_faces_are_as_before(ctx: Context) -> str:
    out = await data(ctx, sections.autocad_section_plane(**await _two_boxes(ctx)))
    expect("large_cut_patterned" not in out, f"large_cut_patterned is there without being asked: {out.get('large_cut_patterned')}")
    found = _patterns(await lc.block_parts(ctx, str(out["block"])))
    expect(len(found) >= 2 and len(set(found)) == 1, f"the faces are not all filled alike: {found}")
    return f"no large_cut_patterned; {len(found)} faces, all filled as AutoCAD does it ({found[0][0]} at {found[0][1]:g})"


@in_a_metric_drawing
async def bo8_a_pattern_that_is_not_there_is_refused(ctx: Context) -> str:
    cut = await _two_boxes(ctx)
    before, blocks_before = await lc.objects(ctx), await lc.names_in(ctx, "Blocks")
    raw = await do(ctx, sections.autocad_section_plane(**cut, large_cut_area=300000, large_cut_scale=10, large_cut_pattern="NOPATTERN"))
    said = refused(raw, "NOPATTERN", "a pattern AutoCAD does not have")
    after, blocks_after = await lc.objects(ctx), await lc.names_in(ctx, "Blocks")
    expect(after == before, f"the drawing has {after} objects, not the {before} from before")
    expect(blocks_after == blocks_before, f"a block was left: {sorted(set(blocks_after) - set(blocks_before))}")
    return f"refused naming the pattern ('{said[:100]}'); {after} objects and no new block, as before"


LIBRARY = {"LC-A": 3, "LC-B": 3, "LC-C": 5, "LC-E": 0}


async def _library(ctx: Context) -> Path:
    """A drawing with four small blocks and a layer, saved in the runner's folder and closed. Made once a run."""
    known = ctx.store.get("BO-library")
    if known:
        return known
    name = await lc.fresh(ctx, "lc-bo-library.dwg")
    try:
        await lc.by_hand_layer(ctx, "LC-BO12-LAYER")
        for block, count in LIBRARY.items():
            await lc.by_hand_block(ctx, block, [{"kind": "line", "at": (0, 100 * n, 0), "to": (500, 100 * n, 0)} for n in range(count)])
        await lc.save_active(ctx)
    finally:
        await lc.close_drawing(ctx, name)
    assert ctx.folder is not None
    # Made in the middle of a row, it closed the drawing Heron checked last: the row's own one is in front again.
    await lc.recheck()
    ctx.store["BO-library"] = ctx.folder / "lc-bo-library.dwg"
    return ctx.store["BO-library"]


async def _imported(ctx: Context, path: Path, *names: str, kind: str = "blocks") -> dict[str, Any]:
    return await data(ctx, drawing_tools.autocad_import_from_drawing(path=str(path), kind=kind, names=list(names)))


async def _block_counts(ctx: Context) -> dict[str, int]:
    out = await data(ctx, layers.autocad_list_blocks(include_unused=True))
    return {str(row["name"]): int(row["entity_count"]) for row in out.get("blocks") or []}


async def bo10_one_block_two_blocks_and_an_empty_one(ctx: Context) -> str:
    path = await _library(ctx)
    said = []
    for names in (["LC-A"], ["LC-B", "LC-C"], ["LC-E"]):
        drawing = await lc.fresh(ctx)
        try:
            out = await _imported(ctx, path, *names)
            expect(sorted(out.get("imported") or []) == names, f"asked for {names}, imported {out.get('imported')}")
            listed = await _block_counts(ctx)
            wrong = [f"{n}: {listed.get(n)} listed, {LIBRARY[n]} in the library" for n in names if listed.get(n) != LIBRARY[n]]
            expect(not wrong, "; ".join(wrong))
            inside = {n: len(await lc.block_parts(ctx, n)) for n in names}
            expect(all(inside[n] == LIBRARY[n] for n in names), f"AutoCAD itself has {inside}")
        finally:
            await lc.close_drawing(ctx, drawing)
        said.append(" and ".join(names))
    return f"each call into a new drawing: {'; '.join(said)} imported, with 3, 3, 5 and 0 objects, as in the library"


@in_a_metric_drawing
async def bo11_a_block_that_is_there_is_skipped(ctx: Context) -> str:
    # The drawing's own LC-A has one object, not three: a copy over it would show.
    path = await _library(ctx)
    await lc.by_hand_block(ctx, "LC-A", [{"kind": "circle", "radius": 50}])
    out = await _imported(ctx, path, "LC-A")
    expect(out.get("skipped_existing") == ["LC-A"] and not out.get("imported"),
           f"skipped_existing is {out.get('skipped_existing')}, imported {out.get('imported')}")
    parts = [p.get("ObjectName") for p in await lc.block_parts(ctx, "LC-A")]
    expect(parts == ["AcDbCircle"], f"the block that was there now holds {parts}")
    return "the block is in skipped_existing, nothing was imported, and the drawing's own block is unchanged"


@in_a_metric_drawing
async def bo12_layers_are_imported_as_before(ctx: Context) -> str:
    out = await _imported(ctx, await _library(ctx), "*", kind="layers")
    expect("LC-BO12-LAYER" in (out.get("imported") or []), f"the library's layer is not in imported: {out.get('imported')}")
    expect(await lc.has_layer(ctx, "LC-BO12-LAYER"), "imported says so, and the drawing has no such layer")
    return f"{len(out['imported'])} layer(s) imported, the library's own among them and in the drawing"


@in_a_metric_drawing
async def bo14_a_view_that_looks_at_another_point(ctx: Context) -> str:
    await _box_and_circle(ctx)
    await _tilted(ctx)
    await lc.by_hand_view(ctx, [-1, -2, 1.5], [3000, 2000, 400])
    before = await lc.view(ctx)
    if near_point(before["TARGET"], [0, 0, 0], 1.0):
        raise Refused(f"the view's target could not be moved away from 0,0,0: {before['TARGET']}")
    pictures, info = await picture(ctx, **WINDOW, detail=1)
    said = _from_above(pictures, "the window")
    _put_back(info)
    _as_before(before, await lc.view(ctx), "after the preview")
    return f"with the target at {before['TARGET']} the picture frames the box ({said}), and that view is back. The view was set by the runner, not with 3DORBIT"


@in_a_metric_drawing
async def bo15_the_style_is_left_alone(ctx: Context) -> str:
    await _box_and_circle(ctx)
    said = []
    for style in ("2dwireframe", "realistic"):
        before = await _tilted(ctx, style)
        pictures, info = await picture(ctx, **WINDOW, detail=1)
        said.append(f"{style}: {_from_above(pictures, style)}")
        _put_back(info)
        _as_before(before, await lc.view(ctx), f"in {style}")
    return f"both frame the box from above. {'; '.join(said)}. Not read: how the realistic one is shaded"


@in_a_metric_drawing
async def bo16_undo_after_a_preview_takes_the_line_or_refuses(ctx: Context) -> str:
    await _box_and_circle(ctx)
    await _tilted(ctx)
    line = str((await data(ctx, draw.autocad_draw_line(start=[0, 2000], end=[900, 2000])))["handle"])
    before = await lc.view(ctx)
    await picture(ctx, **WINDOW, detail=1)
    raw = await do(ctx, activity.autocad_undo_last())
    left = await there(ctx, line)
    if str(lc.body(raw)).startswith("Error:"):
        said = lc.refusal(raw)
        expect(left, f"undo_last refused, and the line is gone all the same: {said[:160]}")
        expect("view" in said.lower() or "zoom" in said.lower(), f"it refused, but not for a view step: {said[:200]}")
        how = f"refused, naming the view step ('{said[:110]}...'), the line still there"
    else:
        read(raw)
        expect(not left, "undo_last said it was done, and the line is still there: it undid something else")
        how = "the line was taken back"
    _as_before(before, await lc.view(ctx), "after undo_last")
    return f"a line, the window preview, then undo_last: {how}; the SW iso view is the same"


# ---------------------------------------------------------------------------
# BY - label arrows, and a table's alignment and margins
# ---------------------------------------------------------------------------

ARROW = 62.5  # DIMSCALE 25 x DIMASZ 2.5
THICK = 0.06  # of the picture's shorter side: an arrowhead is about 0.17 there, a line under 0.02


async def _arrow_in_picture(ctx: Context, tip: list[float], size: float) -> bool:
    """Whether a picture of the place round the tip shows something thicker than a line."""
    reach = 0.6 * size
    pictures, _ = await picture(ctx, area="window", corner1=[tip[0] - reach, tip[1] - reach],
                                corner2=[tip[0] + reach, tip[1] + reach], detail=1, width_px=400)
    seen = lc.ink(pictures[0])
    expect(seen is not None, f"nothing at all is drawn at the arrow point {tip}")
    assert seen is not None
    return seen.thick >= THICK


async def _arrow_sizes(ctx: Context, scale: float = 25.0) -> None:
    await lc.by_hand_variable(ctx, "DIMSCALE", scale)
    await lc.by_hand_variable(ctx, "DIMASZ", 2.5)


LEVEL = {"text": "LEVEL", "height": 62.5}


@in_a_metric_drawing
async def by1_which_short_leaders_show_an_arrow(ctx: Context) -> str:
    await _arrow_sizes(ctx, 1.0)
    shown = {}
    for n, long in enumerate((4.9, 5.1, 2.6)):
        x = 100.0 * n
        await lc.by_hand_leader(ctx, [[x, 0, 0], [x + long, 0, 0], [x + long + 5, 10, 0]], None)
        shown[long] = await _arrow_in_picture(ctx, [x, 0], 2.5)
    said = ", ".join(f"{long:g}: {'an arrowhead' if yes else 'none'}" for long, yes in shown.items())
    expect(shown == {4.9: False, 5.1: True, 2.6: False}, f"the rule of twice the arrow size (5) does not hold. First segment {said}")
    return f"first segment {said}: the rule of twice the arrow size holds. Read from the picture; the leaders were made by the runner, not typed"


async def _label(ctx: Context, arrow: list[float], position: list[float]) -> dict[str, Any]:
    out = await data(ctx, labels.autocad_add_label(**LEVEL, arrow=arrow, position=position))
    points = out.get("points") or []
    expect(points and near_point(points[0], arrow), f"the leader starts at {points[:1]}, not at the arrow point {arrow}")
    place = await props(ctx, str(out["handle"]), "InsertionPoint")
    expect(near_point(place["InsertionPoint"], position, 1e-3), f"the text is at {place['InsertionPoint']}, not where asked: {position}")
    return out


@in_a_metric_drawing
async def by2_a_level_label_gets_a_straight_leader(ctx: Context) -> str:
    await _arrow_sizes(ctx)
    out = await _label(ctx, [0, 0], [1000, 83.333])
    expect(out.get("leader_adjusted") == "straight", f"leader_adjusted is {out.get('leader_adjusted')}")
    expect(len(out["points"]) == 2, f"the leader has {len(out['points'])} points, not 2")
    expect(await _arrow_in_picture(ctx, [0, 0], ARROW), "the picture shows no arrowhead at the tip")
    return "a straight leader of two points, leader_adjusted 'straight', and the picture shows its arrowhead"


@in_a_metric_drawing
async def by3_a_short_drop_gets_a_slanted_leg(ctx: Context) -> str:
    await _arrow_sizes(ctx)
    out = await _label(ctx, [0, 5000], [1000, 5123.333])
    points = out["points"]
    expect(out.get("leader_adjusted") == "longer_leg", f"leader_adjusted is {out.get('leader_adjusted')}")
    expect(len(points) == 3 and points[1][0] > 1 and points[1][1] > 5001 and near(points[1][1], points[2][1], 1e-3),
           f"the leader is not a slanted leg and a level line: {points}")
    expect(await _arrow_in_picture(ctx, [0, 5000], ARROW), "the picture shows no arrowhead at the tip")
    return f"a slanted leg to {points[1][0]:.0f},{points[1][1]:.0f}, then level; tip and text where asked; the picture shows its arrowhead"


@in_a_metric_drawing
async def by4_a_label_with_no_room_says_so(ctx: Context) -> str:
    await _arrow_sizes(ctx)
    out = await _label(ctx, [960, 10100], [1000, 10123.333])
    expect("leader_adjusted" not in out, f"the leader was changed: {out.get('leader_adjusted')}")
    expect(near(out["points"][1][0], 960, 1e-3), f"the first leg is not square: {out['points']}")
    expect("no arrowhead" in str(out.get("no_arrow")), f"no_arrow does not say it: {out.get('no_arrow')}")
    expect(not await _arrow_in_picture(ctx, [960, 10100], ARROW), "no_arrow says there is none, and the picture shows an arrowhead")
    return f"square leg as before, no arrowhead in the picture, and no_arrow says so: '{str(out['no_arrow'])[:110]}...'"


@in_a_metric_drawing
async def by5_only_the_one_with_no_room_is_listed(ctx: Context) -> str:
    await _arrow_sizes(ctx)
    places = [([0, 0], [1000, 83.333]), ([0, 5000], [1000, 5123.333]), ([960, 10100], [1000, 10123.333]), ([0, 15000], [2000, 16000])]
    out = await data(ctx, labels.autocad_batch_labels(
        labels=[{"text": "LEVEL", "arrow": arrow, "position": at} for arrow, at in places], height=62.5, shape="L", arrow_scale=25))
    expect(out.get("created") == 4, f"{out.get('created')} labels were made, not 4")
    expect(out.get("no_arrow_labels") == [2], f"no_arrow_labels is {out.get('no_arrow_labels')}, not [2]")
    far = out["labels"][3]
    expect("leader_adjusted" not in far and len(far["points"]) == 3 and near(far["points"][1][0], 0, 1e-3), f"the far label was changed: {far['points']}")
    shown = [await _arrow_in_picture(ctx, arrow, ARROW) for arrow, _ in places]
    expect(shown == [True, True, False, True], f"the pictures show an arrowhead at {shown}, and only the third is said to have none")
    return "four labels: only the third is in no_arrow_labels, the pictures show arrowheads at the other three, and the far one is a plain square leg"


@in_a_metric_drawing
async def by6_an_annotative_style_is_said(ctx: Context) -> str:
    if await lc.by_hand_dim_style(ctx, "Annotative") != 1:
        raise Refused("the drawing's 'Annotative' dimension style is not annotative (DIMANNO 0)")
    out = await _label(ctx, [0, 5000], [1000, 5123.333])
    expect("annotative" in str(out.get("arrow_note")), f"arrow_note does not say it: {out.get('arrow_note')}")
    size = float((await props(ctx, str(out["handles"][-1]), "ArrowheadSize"))["ArrowheadSize"] or 2.5)
    shown = await _arrow_in_picture(ctx, [0, 5000], size * float(out.get("arrow_scale") or 1))
    return f"arrow_note says the style is annotative; the picture {'shows an arrowhead' if shown else 'shows no arrowhead'} at the drawing's own scale"


_LEFT, _CENTRE, _RIGHT = 4, 5, 6  # AutoCAD's middle-left, middle-centre, middle-right


def _schedule() -> dict[str, Any]:
    return {"position": [0, 0], "title": "LC SCHEDULE", "headers": [f"H{c}" for c in range(10)],
            "rows": [[f"{r}-{c}" for c in range(10)] for r in range(50)]}


@in_a_metric_drawing
async def by7_a_table_takes_alignments_and_margins(ctx: Context) -> str:
    words = ["left", "centre", "right", "left", "centre", "right", "left", "centre", "right", "left"]
    codes = [{"left": _LEFT, "centre": _CENTRE, "right": _RIGHT}[w] for w in words]
    started = time.monotonic()
    out = await data(ctx, annotate.autocad_add_table(**_schedule(), column_alignments=words, horizontal_margin=1.2, vertical_margin=0.5))
    seconds = time.monotonic() - started
    expect(not out.get("not_set") and not out.get("not_read"), f"not_set {out.get('not_set')}, not_read {out.get('not_read')}")
    expect(out.get("column_alignments") == words and near(out.get("horizontal_margin"), 1.2) and near(out.get("vertical_margin"), 0.5),
           f"the answer reads back {out.get('column_alignments')}, {out.get('horizontal_margin')}, {out.get('vertical_margin')}")
    cells = [[row, column] for row in (2, 26, 51) for column in range(10)]
    facts = await lc.table_facts(ctx, str(out["handle"]), cells)
    wrong = [f"row {r} column {c}: {cell['alignment']}, not {codes[c]}" for (r, c), cell in zip(cells, facts["cells"], strict=True)
             if cell["alignment"] != codes[c]]
    expect(not wrong, f"cells not aligned as asked (4 left, 5 centre, 6 right, all middle): {'; '.join(wrong[:4])}")
    expect(near(facts["horizontal"], 1.2) and near(facts["vertical"], 0.5), f"the table's margins are {facts['horizontal']} and {facts['vertical']}")
    return (f"50 x 10 in {seconds:.1f} s: the first, a middle and the last data row are left, centre and right as asked, all middle; "
            "the margins are 1.2 and 0.5 in the table; the answer reads them back, no not_set")


@in_a_metric_drawing
async def by8_a_table_without_the_options_is_plain(ctx: Context) -> str:
    out = await data(ctx, annotate.autocad_add_table(**_schedule()))
    told = [name for name in ("column_alignments", "horizontal_margin", "vertical_margin", "not_read") if name in out]
    expect(not told, f"the answer names options nobody asked for: {told}")
    expect(not out.get("not_set"), f"not_set: {out.get('not_set')}")
    facts = await lc.table_facts(ctx, str(out["handle"]), [[0, 0], [1, 0], [2, 0], [51, 9]])
    texts = [cell["text"] for cell in facts["cells"]]
    expect(texts == ["LC SCHEDULE", "H0", "0-0", "49-9"], f"the cells read {texts}")
    data_cells = [cell["alignment"] for cell in facts["cells"][2:]]
    expect(all(4 <= code <= 6 for code in data_cells), f"the data cells are not vertically middle: {data_cells}")
    return (f"title, headings and data in place, data cells vertically middle ({data_cells}), margins the style's own "
            f"({facts['horizontal']:g} and {facts['vertical']:g}); no new names in the answer")


# ---------------------------------------------------------------------------
# CA - inside blocks, layer materials, erasing by a rule
# ---------------------------------------------------------------------------


async def _material(ctx: Context, name: str) -> str:
    made = await data(ctx, materials.autocad_create_material(name=name, diffuse_rgb=[120, 130, 140]))
    expect(made.get("name") == name, f"the material was not made: {str(made)[:120]}")
    return name


@in_a_metric_drawing
async def ca1_a_layer_takes_a_material(ctx: Context) -> str:
    layer, steel = "LC-CA1", await _material(ctx, "LC-CA1-STEEL")
    await lc.by_hand_layer(ctx, layer)
    had = await lc.layer_property(ctx, layer, "Material")
    raw = await do(ctx, layers.autocad_create_layer(name=layer, material="LC-NO-SUCH"))
    now = await lc.layer_property(ctx, layer, "Material")
    expect(now == had, f"a made-up name changed the layer's material from {had} to {now}")
    expect("LC-NO-SUCH" in str(raw), f"the answer does not name the made-up material: {str(lc.body(raw))[:160]}")
    await data(ctx, layers.autocad_create_layer(name=layer, material=steel))
    now = await lc.layer_property(ctx, layer, "Material")
    expect(now == steel, f"the layer's material is {now}, not {steel}")
    await lc.by_hand_undo(ctx)
    now = await lc.layer_property(ctx, layer, "Material")
    expect(now == had, f"after one Ctrl+Z the material is {now}, not {had}")
    await data(ctx, layers.autocad_create_layer(name=layer, material=steel))
    rows = (await data(ctx, layers.autocad_list_layers(name=layer))).get("layers") or []
    expect([row.get("material") for row in rows] == [steel], f"the list says {[row.get('material') for row in rows]}")
    return f"the layer and the list show {steel}; one Ctrl+Z put {had} back; a made-up name changed nothing"


@in_a_metric_drawing
async def ca2_layers_are_listed_by_name(ctx: Context) -> str:
    for name in ("E-POWER", "E-LIGHT", "M-DUCT"):
        await lc.by_hand_layer(ctx, name)
    whole = await lc.names_in(ctx, "Layers")
    out = await data(ctx, layers.autocad_list_layers(name="E-*"))
    listed = sorted(row["name"] for row in out.get("layers") or [])
    expect(listed == ["E-LIGHT", "E-POWER"], f"the list holds {listed}")
    expect(out.get("count") == 2 and out.get("total_layers") == len(whole),
           f"count {out.get('count')} and total_layers {out.get('total_layers')}, for 2 of {len(whole)}")
    return f"only E-LIGHT and E-POWER, count 2, total_layers {len(whole)} as in the drawing"


async def _placed(ctx: Context, block: str, count: int, layer: str | None = None) -> list[str]:
    asked = {"layer": layer} if layer else {}
    return [str((await data(ctx, draw.autocad_insert_block(block_name=block, position=[3000 * n, 0], **asked)))["handle"]) for n in range(count)]


@in_a_metric_drawing
async def ca3_a_layer_of_blocks_alone_is_refused(ctx: Context) -> str:
    steel = await _material(ctx, "LC-CA3-STEEL")
    await lc.by_hand_layer(ctx, "LC-CA3")
    await lc.by_hand_block(ctx, "LC-CA3-VALVE", [{"kind": "circle", "radius": 100}])
    handles = await _placed(ctx, "LC-CA3-VALVE", 2, "LC-CA3")
    raw = await do(ctx, materials.autocad_apply_material(material=steel, layer_filter="LC-CA3"))
    said = refused(raw, "solids_only=false", "a layer that holds only blocks")
    expect("2 block" in said, f"it does not say that there are 2 blocks: {said[:200]}")
    got = [(await props(ctx, h, "Material"))["Material"] for h in handles]
    expect(steel not in got, f"it refused, and a block has the material all the same: {got}")
    return f"refused, with the 2 blocks counted and solids_only=false named: '{said[:130]}...'"


@in_a_metric_drawing
async def ca4_a_block_says_what_is_inside(ctx: Context) -> str:
    for layer in ("LC-CA4-A", "LC-CA4-B"):
        await lc.by_hand_layer(ctx, layer)
    await lc.by_hand_block(ctx, "LC-CA4-INNER", [{"kind": "circle", "radius": 20}])
    await lc.by_hand_block(ctx, "LC-CA4-OUTER", [
        {"kind": "line", "to": (500, 0, 0), "layer": "LC-CA4-A"},
        {"kind": "line", "at": (0, 100, 0), "to": (500, 100, 0), "layer": "LC-CA4-B"},
        {"kind": "circle", "radius": 50, "layer": "LC-CA4-A", "color": 0},
        {"kind": "circle", "radius": 80, "layer": "LC-CA4-B", "color": 1},
        {"kind": "insert", "block": "LC-CA4-INNER", "layer": "LC-CA4-A"},
    ])  # fmt: skip
    out = await data(ctx, layers.autocad_list_blocks(contents="LC-CA4-OUTER", include_unused=True))
    inside = next((row.get("contents") for row in out.get("blocks") or [] if row.get("name") == "LC-CA4-OUTER"), None)
    expect(inside, f"no contents for the block: {str(out)[:160]}")
    assert inside
    really = await lc.block_parts(ctx, "LC-CA4-OUTER")
    expect(inside.get("parts") == len(really) == 5, f"{inside.get('parts')} parts said, {len(really)} in AutoCAD")
    colours = {256: "ByLayer", 0: "ByBlock"}
    want = Counter((str(p["Layer"]), str(colours.get(p["Color"], p["Color"]))) for p in really)
    got: Counter[tuple[str, str]] = Counter()
    for group in inside.get("groups") or []:
        got[str(group["layer"]), str(group["color"])] += int(group["count"])
    expect(got == want, f"by layer and colour it says {dict(got)}, and AutoCAD has {dict(want)}")
    expect(inside.get("nested_blocks") == {"LC-CA4-INNER": 1}, f"nested_blocks is {inside.get('nested_blocks')}")
    return f"5 parts, by layer and colour as AutoCAD has them ({', '.join(f'{la} {co} {n}' for (la, co), n in want.items())}); the nested block is named"


@in_a_metric_drawing
async def ca5_text_in_a_block_is_changed_in_every_copy(ctx: Context) -> str:
    old, new, block = "LC OLD 50", "LC NEW 65", "LC-CA5-TAG"
    await lc.by_hand_block(ctx, block, [{"kind": "circle", "radius": 300}, {"kind": "text", "text": old}])
    await _placed(ctx, block, 3)

    async def words() -> list[str]:
        return [str(p["TextString"]) for p in await lc.block_parts(ctx, block) if p.get("ObjectName") == "AcDbText"]

    # Nothing outside the blocks has the words, so this one may be answered as a refusal that says where they are.
    raw = await do(ctx, text_tools.autocad_find_replace_text(find=old, replace=new))
    said = str(lc.body(raw))
    expect("not searched" in said and "in_blocks" in said, f"it does not say that the blocks were not searched: {said[:200]}")
    if not said.startswith("Error:"):
        counted = (read(raw).get("in_blocks") or {}).get("blocks_with_match")
        expect(counted == 1, f"blocks_with_match is {counted}, not 1")
    expect(await words() == [old], "the block's text changed without in_blocks")
    tried = (await data(ctx, text_tools.autocad_find_replace_text(find=old, replace=new, in_blocks=True, dry_run=True)))["in_blocks"]
    copies = [row.get("copies") for row in tried.get("blocks") or [] if row.get("block") == block]
    expect(copies == [3], f"the dry run names {copies} copies, not 3")
    expect(await words() == [old], "the dry run changed the block's text")
    done = (await data(ctx, text_tools.autocad_find_replace_text(find=old, replace=new, in_blocks=True)))["in_blocks"]
    now = await words()
    expect(done.get("replaced") == 1 and now == [new], f"replaced {done.get('replaced')}, and the block reads {now}")
    await lc.by_hand_undo(ctx)
    now = await words()
    expect(now == [old], f"after one Ctrl+Z the block reads {now}")
    return "not searched without in_blocks, and it says so; the dry run names 3 copies; then the block has the new text; one Ctrl+Z took it back. Not read: the three copies on the screen"


async def _dynamic_block(ctx: Context, text: str | None = None) -> tuple[str, list[str], str, list[Any]]:
    """Two copies of one of AutoCAD's sample dynamic blocks, the second one changed. (name, handles, property, its two values)."""
    for path in (await lc.dynamic_block_files(ctx))[:2]:
        try:
            brought = await data(ctx, drawing_tools.autocad_import_from_drawing(path=path, kind="blocks"))
        except Failed:
            continue  # this sample could not be read, which is not what the row measures
        names = [n for n in [*(brought.get("imported") or []), *(brought.get("skipped_existing") or [])] if not n.startswith("*")]
        for name in names[:10]:
            if text:
                await lc.by_hand_block(ctx, name, [{"kind": "text", "text": text, "height": 10}])
            handles = await _placed(ctx, name, 2)
            try:
                found = (await data(ctx, takeoff.autocad_get_dynamic_properties(handle=handles[1]))).get("properties") or []
            except Failed:
                found = []
            for prop in found:
                others = [v for v in prop.get("allowed") or [] if v != prop.get("value")]
                if prop.get("read_only") or prop.get("name") == "Origin" or not others:
                    continue
                try:
                    await data(ctx, takeoff.autocad_set_dynamic_properties(handle=handles[1], values={prop["name"]: others[0]}))
                except Failed:
                    continue
                if (await lc.stored_block(ctx, handles[1])).upper().startswith("*U"):
                    return name, handles, str(prop["name"]), [others[0], prop.get("value")]
            for handle in handles:
                await lc.by_hand_erase(ctx, handle)
    raise Refused("no dynamic block to try it on: AutoCAD's own sample blocks (Sample, Dynamic Blocks) are not on this PC or could not be changed")


@in_a_metric_drawing
async def ca6_a_changed_dynamic_copy_gets_the_new_text(ctx: Context) -> str:
    old, new = "LC-CA6-OLD", "LC-CA6-NEW"
    name, handles, prop, values = await _dynamic_block(ctx, old)

    async def words() -> list[str]:
        stored = await lc.stored_block(ctx, handles[1])
        return [str(p["TextString"]) for p in await lc.block_parts(ctx, stored) if str(p.get("TextString", "")).startswith("LC-CA6")]

    if await words() != [old]:
        raise Refused(f"the changed copy of '{name}' did not take the text the runner put into the block, so there is nothing to change")
    await data(ctx, text_tools.autocad_find_replace_text(find=old, replace=new, in_blocks=True))
    now = await words()
    expect(now == [new], f"the changed copy reads {now}")
    await data(ctx, takeoff.autocad_set_dynamic_properties(handle=handles[1], values={prop: values[1]}))
    await data(ctx, takeoff.autocad_set_dynamic_properties(handle=handles[1], values={prop: values[0]}))
    now = await words()
    expect(now == [new], f"after {prop} was changed again the copy reads {now}")
    return f"'{name}' with {prop} = {values[0]}: that copy has the new text, and keeps it after {prop} was changed twice more. Not read: a stretch by its grip"


async def _erase_rule(ctx: Context, **asked: Any) -> dict[str, Any]:
    return await data(ctx, modify.autocad_delete_entities(**asked))


async def _all_there(ctx: Context, handles: list[str]) -> list[bool]:
    return [await there(ctx, handle) for handle in handles]


@in_a_metric_drawing
async def ca7_a_rule_counts_first_and_then_erases(ctx: Context) -> str:
    await lc.by_hand_layer(ctx, "LC-CA7-LOCKED")
    await sheet(ctx, "LC-CA7", "A3", activate=False)
    await lc.by_hand_variable(ctx, "CTAB", "Model")
    mine = [await lc.by_hand_text(ctx, words, [0, 200 * n, 0]) for n, words in enumerate(("DN50", "DN65", "DN80"))]
    other = await lc.by_hand_text(ctx, "LEVEL 1", [0, 1000, 0])
    locked = await lc.by_hand_text(ctx, "DN100", [0, 1200, 0], layer="LC-CA7-LOCKED")
    paper = await lc.by_hand_text(ctx, "DN125", [100, 100, 0], sheet="LC-CA7")
    await lc.by_hand_lock(ctx, "LC-CA7-LOCKED")
    first = await _erase_rule(ctx, text="DN*")
    expect(first.get("would_delete") == 3 and first.get("deleted") == 0, f"would_delete {first.get('would_delete')}, deleted {first.get('deleted')}")
    left = first.get("left_out") or {}
    expect(left.get("on_locked_layers") == {"LC-CA7-LOCKED": 1} and left.get("in_other_spaces") == 1, f"left_out is {left}")
    whole = [*mine, other, locked, paper]
    expect(all(await _all_there(ctx, whole)), "the first call erased something")
    second = await _erase_rule(ctx, text="DN*", confirm=True, expected_count=3)
    expect(second.get("deleted") == 3, f"deleted {second.get('deleted')}, not 3")
    now = await _all_there(ctx, whole)
    expect(now == [False, False, False, True, True, True], f"still there (three to erase, then the others): {now}")
    await lc.by_hand_undo(ctx)
    expect(all(await _all_there(ctx, whole)), "one Ctrl+Z did not bring all three back")
    return "the first call erased nothing and left out one on a locked layer and one on a sheet; the second erased exactly the 3; one Ctrl+Z brought them back"


@in_a_metric_drawing
async def ca8_a_count_that_changed_is_refused(ctx: Context) -> str:
    mine = [await lc.by_hand_text(ctx, words, [0, 200 * n, 0]) for n, words in enumerate(("DN50", "DN65"))]
    first = await _erase_rule(ctx, text="DN*")
    expect(first.get("would_delete") == 2, f"would_delete is {first.get('would_delete')}, not 2")
    mine.append(await lc.by_hand_text(ctx, "DN80", [0, 600, 0]))
    raw = await do(ctx, modify.autocad_delete_entities(text="DN*", confirm=True, expected_count=2))
    said = refused(raw, "3 object", "a count that changed")
    expect(all(await _all_there(ctx, mine)), "it refused, and something was erased")
    return f"refused with the new count ('{said[:110]}...'); all three texts are there"


@in_a_metric_drawing
async def ca9_only_that_dynamic_block_goes(ctx: Context) -> str:
    name, handles, prop, _ = await _dynamic_block(ctx)
    listed = (await data(ctx, layers.autocad_list_blocks(include_unused=True))).get("blocks") or []
    beside = next((str(row["name"]) for row in listed if row.get("dynamic") and row["name"] != name), None)
    if beside is None:
        raise Refused("there is no second dynamic block in the sample drawing to put beside it")
    handles += await _placed(ctx, name, 1)
    others = await _placed(ctx, beside, 2)
    first = await _erase_rule(ctx, block_name=name)
    expect(first.get("would_delete") == 3, f"three copies of '{name}', one with {prop} changed: would_delete is {first.get('would_delete')}")
    await _erase_rule(ctx, block_name=name, confirm=True, expected_count=3, dry_run=True)
    expect(all(await _all_there(ctx, [*handles, *others])), "after the dry run something is gone")
    second = await _erase_rule(ctx, block_name=name, confirm=True, expected_count=3)
    now = await _all_there(ctx, [*handles, *others])
    expect(second.get("deleted") == 3 and now == [False] * 3 + [True] * 2,
           f"deleted {second.get('deleted')}; still there (three to erase, then two of another block): {now}")
    return f"'{name}' ({prop} changed in one copy) beside '{beside}': the dry run changed nothing, then all 3 copies went and the other block's 2 stayed"


@in_a_metric_drawing
async def ca10_the_space_is_the_one_in_front(ctx: Context) -> str:
    name = "LC-CA10"
    await lc.by_hand_text(ctx, "DN50", [0, 0, 0])
    await sheet(ctx, name, "A3")
    try:
        port = await viewport(ctx, name, [0.0, 0.0], [150.0, 150.0], (100.0, 80.0))
        await lc.by_hand_text(ctx, "DN65", [20, 20, 0], sheet=name)
        await lc.by_hand_text(ctx, "DN80", [20, 90, 0], sheet=name)
        on_paper = await _erase_rule(ctx, text="DN*")
        expect(name in str(on_paper.get("space")) and on_paper.get("would_delete") == 2,
               f"on the sheet: space '{on_paper.get('space')}', would_delete {on_paper.get('would_delete')}")
        await lc.by_hand_into_viewport(ctx, port)
        in_model = await _erase_rule(ctx, text="DN*")
        expect(in_model.get("space") == "model space" and in_model.get("would_delete") == 1,
               f"in the viewport: space '{in_model.get('space')}', would_delete {in_model.get('would_delete')}")
    finally:
        await lc.by_hand_variable(ctx, "CTAB", "Model")
    return f"on the sheet the space is '{on_paper['space']}' with its 2 texts; inside the viewport it is model space with the 1 there"


# ---------------------------------------------------------------------------
# CE - names inside a list that are not used
# ---------------------------------------------------------------------------

TWO_LINES = [
    {"type": "line", "start": [0, 0], "end": [1000, 0]},
    {"type": "line", "start": [0, 500], "end": [1000, 500], "linetype": "HIDDEN"},
]


def _names_linetype(out: dict[str, Any], what: str) -> None:
    """The warning and not_used both name 'linetype', once, in the second operation (they are counted from 0)."""
    named = (out.get("not_used") or {}).get("operations")
    expect(named and set(named) == {"linetype"} and named["linetype"].get("items") == [1] and named["linetype"].get("count") == 1,
           f"{what}: not_used is {out.get('not_used')}")
    expect("'linetype'" in str(out.get("warning")) and "1" in str(out.get("warning")), f"{what}: the warning is {out.get('warning')}")


@in_a_metric_drawing
async def ce1_a_name_that_is_not_used_is_said(ctx: Context) -> str:
    out = await data(ctx, batch.autocad_batch_draw(operations=TWO_LINES))
    expect(out.get("created") == 2, f"{out.get('created')} lines were drawn, not 2")
    kinds = [(await props(ctx, h, "Linetype"))["Linetype"] for h in out["handles"]]
    expect(kinds == ["ByLayer", "ByLayer"], f"the lines' linetypes are {kinds}")
    _names_linetype(out, "the batch")
    return f"both lines drawn, linetype ByLayer (continuous); the warning: '{str(out['warning'])[:140]}'"


@in_a_metric_drawing
async def ce2_quiet_and_dry_run_say_it_too(ctx: Context) -> str:
    _names_linetype(await data(ctx, batch.autocad_batch_draw(operations=TWO_LINES, quiet=True)), "with quiet=true")
    before = await lc.objects(ctx)
    expect(before == 2, f"the drawing has {before} objects after the quiet batch, not 2")
    _names_linetype(await data(ctx, batch.autocad_batch_draw(operations=TWO_LINES, dry_run=True)), "with dry_run=true")
    after = await lc.objects(ctx)
    expect(after == before, f"the dry run left {after - before} object(s) in the drawing")
    return "the same warning with quiet=true and with dry_run=true, and the dry run left nothing"


@in_a_metric_drawing
async def ce3_a_clean_batch_says_nothing(ctx: Context) -> str:
    lines = [{"type": "line", "start": [0, 10 * n], "end": [1000, 10 * n]} for n in range(200)]
    out = await data(ctx, batch.autocad_batch_draw(operations=lines))
    expect(out.get("created") == 200 and await lc.objects(ctx) == 200, f"{out.get('created')} lines were drawn, not 200")
    told = [name for name in ("warning", "not_used") if name in out]
    expect(not told, f"a batch with nothing out of place has {told}: {str(out.get('warning'))[:160]}")
    return f"200 lines in {out.get('elapsed_seconds')} s ({out.get('entities_per_second')} a second), no warning and no not_used. Not read: the time before this change"


@in_a_metric_drawing
async def ce4_the_same_in_a_turned_ucs(ctx: Context) -> str:
    await data(ctx, coordinates.autocad_set_ucs(mode="origin", rotation=30))
    out = await data(ctx, batch.autocad_batch_draw(operations=TWO_LINES, coords="ucs"))
    across, up = math.cos(math.radians(30)), math.sin(math.radians(30))
    want = [([0, 0], [1000 * across, 1000 * up]), ([-500 * up, 500 * across], [1000 * across - 500 * up, 1000 * up + 500 * across])]
    for handle, (start, end) in zip(out["handles"], want, strict=True):
        got = await props(ctx, handle, "StartPoint", "EndPoint")
        expect(near_point(got["StartPoint"], start, 1e-3) and near_point(got["EndPoint"], end, 1e-3),
               f"a line runs from {got['StartPoint']} to {got['EndPoint']}, not {start} to {end}")
    _names_linetype(out, "in the turned UCS")
    return "both lines land where a UCS turned by 30 degrees puts them, and the warning is the same"


@in_a_metric_drawing
async def ce5_a_style_option_that_is_not_one(ctx: Context) -> str:
    name = "LC-CE5"
    out = await data(ctx, settings.autocad_create_styles(text_styles=[{"name": name, "font_name": "arial.ttf"}]))
    expect(name in await lc.names_in(ctx, "TextStyles"), "the text style was not made")
    expect("font_name" in str(out.get("not_used")) and "font_name" in str(out.get("warning")), f"font_name is not named: {out.get('warning')}")
    second = await data(ctx, settings.autocad_create_styles(
        text_styles=[{"name": name, "font": "arial.ttf", "height": 0, "width_factor": 1.0, "oblique": 0}], replace=False))
    row = (second.get("text_styles") or [{}])[0]
    expect(row.get("created") is False, f"the second call does not say the style was there already: {row}")
    expect("not_used" not in second, f"the second call names {second.get('not_used')}")
    return f"the style is made and font_name is named ('{str(out['warning'])[:100]}...'); the second call says it is there already and names nothing"


@in_a_metric_drawing
async def ce6_a_cell_height_is_not_taken(ctx: Context) -> str:
    table = str((await data(ctx, annotate.autocad_add_table(position=[0, 0], headers=["TAG"], rows=[["DN50"], ["DN65"]])))["handle"])
    before = (await lc.table_facts(ctx, table, [[1, 0]]))["cells"][0]
    expect(before["text"] == "DN50", f"the cell to change reads {before['text']}")
    out = await data(ctx, tables.autocad_set_table_cells(handle=table, cells=[{"row": 2, "column": 1, "value": "DN80", "text_height": 5}]))
    after = (await lc.table_facts(ctx, table, [[1, 0]]))["cells"][0]
    expect(after["text"] == "DN80", f"the cell reads {after['text']}, not DN80")
    expect(near(after["height"], before["height"]), f"the cell's text height went from {before['height']} to {after['height']}")
    expect("text_height" in str(out.get("warning")) and "text_height" in str(out.get("not_used")), f"text_height is not named: {out.get('warning')}")
    return f"the text is DN80, its height still {after['height']:g}, and the warning names text_height"


_NEW = frozenset({"new_plugin"})
_NO_ERASE = frozenset({"no_erase_question"})

CHECKS: tuple[Check, ...] = (
    Check("BO1", "BO", "a window in 3D is seen from above", bo1_a_window_in_3d_is_seen_from_above),
    Check("BO2", "BO", "five pictures with perspective on", bo2_five_pictures_with_perspective_on),
    Check("BO3", "BO", "a turned UCS is refused", bo3_a_turned_ucs_is_refused),
    Check("BO4", "BO", "a twisted view is refused", bo4_a_twisted_view_is_refused),
    Check("BO5", "BO", "a plan view is as before", bo5_a_plan_view_is_as_before),
    Check("BO6", "BO", "the large cut gets the pattern", bo6_the_large_cut_gets_the_pattern, _NEW),
    Check("BO7", "BO", "without the option the faces are as before", bo7_without_the_option_the_faces_are_as_before),
    Check("BO8", "BO", "a pattern that is not there is refused", bo8_a_pattern_that_is_not_there_is_refused, _NEW),
    Check("BO10", "BO", "one block, two blocks and an empty one", bo10_one_block_two_blocks_and_an_empty_one),
    Check("BO11", "BO", "a block that is there is skipped", bo11_a_block_that_is_there_is_skipped),
    Check("BO12", "BO", "layers are imported as before", bo12_layers_are_imported_as_before),
    Check("BO14", "BO", "a view that looks at another point", bo14_a_view_that_looks_at_another_point),
    Check("BO15", "BO", "the visual style is left alone", bo15_the_style_is_left_alone),
    Check("BO16", "BO", "undo after a preview takes the line or refuses", bo16_undo_after_a_preview_takes_the_line_or_refuses),
    Check("BY1", "BY", "which short leaders show an arrow", by1_which_short_leaders_show_an_arrow),
    Check("BY2", "BY", "a level label gets a straight leader", by2_a_level_label_gets_a_straight_leader),
    Check("BY3", "BY", "a short drop gets a slanted leg", by3_a_short_drop_gets_a_slanted_leg),
    Check("BY4", "BY", "a label with no room says so", by4_a_label_with_no_room_says_so),
    Check("BY5", "BY", "only the one with no room is listed", by5_only_the_one_with_no_room_is_listed),
    Check("BY6", "BY", "an annotative style is said", by6_an_annotative_style_is_said),
    Check("BY7", "BY", "a table takes alignments and margins", by7_a_table_takes_alignments_and_margins),
    Check("BY8", "BY", "a table without the options is plain", by8_a_table_without_the_options_is_plain),
    Check("CA1", "CA", "a layer takes a material", ca1_a_layer_takes_a_material),
    Check("CA2", "CA", "layers are listed by name", ca2_layers_are_listed_by_name),
    Check("CA3", "CA", "a layer of blocks alone is refused", ca3_a_layer_of_blocks_alone_is_refused),
    Check("CA4", "CA", "a block says what is inside", ca4_a_block_says_what_is_inside),
    Check("CA5", "CA", "text in a block is changed in every copy", ca5_text_in_a_block_is_changed_in_every_copy),
    Check("CA6", "CA", "a changed dynamic copy gets the new text", ca6_a_changed_dynamic_copy_gets_the_new_text),
    Check("CA7", "CA", "a rule counts first and then erases", ca7_a_rule_counts_first_and_then_erases, _NO_ERASE),
    Check("CA8", "CA", "a count that changed is refused", ca8_a_count_that_changed_is_refused, _NO_ERASE),
    Check("CA9", "CA", "only that dynamic block goes", ca9_only_that_dynamic_block_goes, _NO_ERASE),
    Check("CA10", "CA", "the space is the one in front", ca10_the_space_is_the_one_in_front),
    Check("CE1", "CE", "a name that is not used is said", ce1_a_name_that_is_not_used_is_said),
    Check("CE2", "CE", "quiet and dry run say it too", ce2_quiet_and_dry_run_say_it_too),
    Check("CE3", "CE", "a clean batch says nothing", ce3_a_clean_batch_says_nothing),
    Check("CE4", "CE", "the same in a turned UCS", ce4_the_same_in_a_turned_ucs),
    Check("CE5", "CE", "a style option that is not one", ce5_a_style_option_that_is_not_one),
    Check("CE6", "CE", "a cell height is not taken", ce6_a_cell_height_is_not_taken),
)

BY_EYE: dict[str, str] = {
    "BO9": "needs the plug-in of 1.10.0 or older in AutoCAD, which the rows beside it cannot use",
    "BO13": "needs Ask to Keep on and an eye on the screen: no box and no banner may ask anything",
}
