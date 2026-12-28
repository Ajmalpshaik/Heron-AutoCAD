"""Live checks for groups CN and CO: the everyday tools that had no row at all, and options no row had used.

Run by ``live_check.py``; see ``live_common.py`` for the rules every check keeps.

Each row works in a metric drawing of its own and reads the objects back from AutoCAD
itself: centres, radii, words, tab order. A tool's own answer is only compared with that.
"""

from __future__ import annotations

import math
import re
import zlib
from pathlib import Path
from typing import Any

import live_common as lc
from live_check_blocks import _attributes_of
from live_check_early import _folder, closes_what_it_opens
from live_check_newer_tools import in_a_metric_drawing
from live_check_older_pc import (
    by_hand_sheet,
    by_hand_text_style,
    by_hand_ucs,
    sheet_objects,
)
from live_check_open_issues import (
    data,
    do,
    drawn,
    ends_on_model,
    props,
    refused,
)
from live_common import Check, Context, expect, near, near_point

from autocad_mcp.tools import (
    advanced,
    annotate,
    blocks,
    cleanup,
    convert,
    coordinates,
    dimensions,
    dimensions_edit,
    document,
    drafting,
    draw,
    draw_extra,
    drawing_tools,
    edit2d,
    geometry_tools,
    hyperlinks,
    layer_states,
    layers,
    modify,
    patterns,
    primitives,
    project_notes,
    publish,
    query,
    sections,
    settings,
    sheet_set,
    sheets,
    solid_edits,
    solid_faces,
    solids,
    surfaces,
    tables,
    text_tools,
    views,
)

_ADMIN = frozenset({"admin"})


def _line(start: list[float], end: list[float], layer: str = "0") -> dict[str, Any]:
    return {"type": "line", "start": start, "end": end, "layer": layer}


async def _ends(ctx: Context, handle: str) -> tuple[list[float], list[float]]:
    got = await props(ctx, handle, "StartPoint", "EndPoint")
    return list(got["StartPoint"] or []), list(got["EndPoint"] or [])


async def _words(ctx: Context, handle: str) -> str:
    return str((await props(ctx, handle, "TextString"))["TextString"])


async def by_hand_mtext(ctx: Context, words: str, at: list[float]) -> str:
    """An MText with its codes as they are, as a paste from Word leaves them. Its handle."""

    def write(doc: Any) -> str:
        from autocad_mcp.core.variants import apoint

        return str(doc.ModelSpace.AddMText(apoint(*at), 2000.0, words).Handle)

    return await lc._by_hand(ctx, "write an MText", write)


async def by_hand_stretch(ctx: Context, line: str, to: list[float]) -> None:
    """Drag the far grip of a line to another place."""

    def drag(doc: Any) -> None:
        from autocad_mcp.core.variants import apoint

        doc.HandleToObject(line).EndPoint = apoint(*to)

    await lc._by_hand(ctx, "stretch a line", drag)


@in_a_metric_drawing
async def cn1_a_turned_ellipse(ctx: Context) -> str:
    out = await data(ctx, draw.autocad_draw_ellipse(center=[1000, 500], major_radius=300, minor_radius=200, rotation=30, layer="LC-CN1"))
    got = await props(ctx, out["handle"], "ObjectName", "Center", "MajorRadius", "MinorRadius", "MajorAxis", "Area", "Layer")
    axis = got["MajorAxis"] or [0, 0]
    turned = math.degrees(math.atan2(axis[1], axis[0])) % 180
    expect(got["ObjectName"] == "AcDbEllipse" and got["Layer"] == "LC-CN1" and near_point(got["Center"], [1000, 500, 0], 1e-6),
           f"it is {got['ObjectName']} on {got['Layer']} at {got['Center']}")
    expect(near(got["MajorRadius"], 300, 1e-6) and near(got["MinorRadius"], 200, 1e-6) and near(turned, 30, 1e-6),
           f"half axes {got['MajorRadius']} and {got['MinorRadius']}, turned {turned}")
    expect(near(got["Area"], math.pi * 60000, 0.01) and near(out.get("area"), math.pi * 60000, 0.01), f"area {got['Area']}, told {out.get('area')}")
    round_one = await data(ctx, draw.autocad_draw_ellipse(center=[0, 0], major_radius=100, minor_radius=100))
    expect(await lc.exists(round_one["handle"]), "an ellipse as wide as it is high is not there")
    said = refused(await do(ctx, draw.autocad_draw_ellipse(center=[0, 0], major_radius=100, minor_radius=200)), "minor", "a minor axis longer than the major one")
    return f"300 x 200 turned 30 degrees at 1000, 500, area {got['Area']:.1f}; equal axes are taken; the axes the wrong way round refused: '{said[:110]}'"


@in_a_metric_drawing
async def cn2_a_point_in_world_and_in_the_ucs(ctx: Context) -> str:
    world = await data(ctx, draw.autocad_draw_point(position=[100, 200, 300], layer="LC-CN2", color="red"))
    got = await props(ctx, world["handle"], "ObjectName", "Coordinates", "Layer", "Color")
    expect(got["ObjectName"] == "AcDbPoint" and near_point(got["Coordinates"], [100, 200, 300], 1e-6) and got["Layer"] == "LC-CN2" and got["Color"] == 1,
           f"the point is {got}")
    await by_hand_ucs(ctx, "LC-CN2", [5000, 1000])
    in_world = await data(ctx, draw.autocad_draw_point(position=[10, 20]))
    in_ucs = await data(ctx, draw.autocad_draw_point(position=[10, 20], coords="ucs"))
    first = (await props(ctx, in_world["handle"], "Coordinates"))["Coordinates"]
    second = (await props(ctx, in_ucs["handle"], "Coordinates"))["Coordinates"]
    expect(near_point(first, [10, 20, 0], 1e-6) and near_point(second, [5010, 1020, 0], 1e-6), f"with a UCS at 5000, 1000: world {first}, ucs {second}")
    return "at 100, 200, 300, red, on a layer it made; with a UCS at 5000, 1000 the same 10, 20 lands at 10, 20 in world and at 5010, 1020 with coords='ucs'"


@in_a_metric_drawing
async def cn3_offset_goes_to_the_side_it_says(ctx: Context) -> str:
    line, back, circle, text = await drawn(
        ctx, _line([0, 0], [1000, 0]), _line([1000, 2000], [0, 2000]), {"type": "circle", "center": [5000, 0], "radius": 500},
        {"type": "text", "text": "LC", "position": [0, 5000], "height": 100})
    rings = [str((await data(ctx, draw.autocad_draw_polyline(points=p, closed=True)))["handle"]) for p in (
        [[0, 8000], [1000, 8000], [1000, 8500], [0, 8500]], [[3000, 8000], [3000, 8500], [4000, 8500], [4000, 8000]])]

    async def one(handle: str, distance: float, **more: Any) -> list[str]:
        out = await data(ctx, modify.autocad_offset_entities(handles=[handle], distance=distance, **more))
        return [str(h) for h in out["new_handles"]]

    ys = [(await _ends(ctx, (await one(h, d))[0]))[0][1] for h, d in ((line, 100), (line, -100), (back, 100))]
    expect(near(ys[0], 100, 1e-6) and near(ys[1], -100, 1e-6), f"a line drawn to the right: +100 went to y {ys[0]}, -100 to y {ys[1]}")
    expect(near(ys[2], 1900, 1e-6), f"a line drawn to the left at y 2000: +100 went to y {ys[2]}, not to its left at 1900")
    radii = [(await props(ctx, (await one(circle, d))[0], "Radius"))["Radius"] for d in (100, -100)]
    expect(near(radii[0], 600, 1e-6) and near(radii[1], 400, 1e-6), f"the circle of 500: +100 gave {radii[0]}, -100 gave {radii[1]}")
    areas = [(await props(ctx, (await one(h, 100))[0], "Area"))["Area"] for h in rings]
    expect(all(near(a, 1200 * 700, 1) for a in areas), f"+100 round a closed 1000 x 500, drawn each way round, gave areas {areas}, not 840000 outside both")
    both = await one(line, 50, both_sides=True)
    sides = sorted([(await _ends(ctx, h))[0][1] for h in both])
    expect(len(both) == 2 and near(sides[0], -50, 1e-6) and near(sides[1], 50, 1e-6), f"both sides gave {sides}")
    mixed = await data(ctx, modify.autocad_offset_entities(handles=[text, line], distance=10))
    expect(len(mixed["new_handles"]) == 1 and text in str(mixed.get("failed")), f"a text with a line: {str(mixed)[:200]}")
    return ("+100 goes left of the way a line was drawn and -100 right; a circle of 500 becomes 600 and 400; a closed outline grows by 100 "
            "whichever way round it was drawn; both sides give two; a text is told in 'failed' and the line beside it still done")


@in_a_metric_drawing
async def cn4_scale_about_a_point(ctx: Context) -> str:
    line, circle, text = await drawn(ctx, _line([100, 100], [200, 100]), {"type": "circle", "center": [300, 100], "radius": 50},
                                     {"type": "text", "text": "LC", "position": [100, 300], "height": 10})
    out = await data(ctx, modify.autocad_scale_entities(handles=[line, circle, text], base_point=[100, 100], factor=2.5))
    start, end = await _ends(ctx, line)
    got = await props(ctx, circle, "Center", "Radius")
    words = await props(ctx, text, "Height", "InsertionPoint")
    expect(out.get("scaled") == 3 and near_point(start, [100, 100, 0], 1e-6) and near_point(end, [350, 100, 0], 1e-6), f"the line is {start} to {end}")
    expect(near_point(got["Center"], [600, 100, 0], 1e-6) and near(got["Radius"], 125, 1e-6), f"the circle is {got}")
    expect(near(words["Height"], 25, 1e-6) and near_point(words["InsertionPoint"], [100, 600, 0], 1e-6), f"the text is {words}")
    said = refused(await do(ctx, modify.autocad_scale_entities(handles=[line], base_point=[0, 0], factor=0)), "zero", "a factor of 0")
    await lc.by_hand_undo(ctx)
    start, end = await _ends(ctx, line)
    expect(near_point(start, [100, 100, 0], 1e-6) and near_point(end, [200, 100, 0], 1e-6) and near((await props(ctx, circle, "Radius"))["Radius"], 50, 1e-6),
           "one Ctrl+Z did not take the whole scaling back")
    return f"a line, a circle and a text 2.5 times about 100, 100, places and text height too; one Ctrl+Z took it back; factor 0 refused: '{said[:80]}'"


@in_a_metric_drawing
async def cn5_a_whole_run_is_found(ctx: Context) -> str:
    run = await drawn(ctx, _line([0, 0], [1000, 0], "LC-CN5"), _line([1000, 1000], [1000, 0], "LC-CN5"),
                      {"type": "arc", "center": [1500, 1000], "radius": 500, "start_angle": 90, "end_angle": 180, "layer": "LC-CN5"},
                      _line([1500, 1500], [2500, 1500], "LC-CN5"))
    near_by, other = await drawn(ctx, _line([2505, 1500], [3000, 1500], "LC-CN5"), _line([0, 0], [0, -700], "LC-CN5-OTHER"))
    found = await data(ctx, geometry_tools.autocad_select_connected(handle=run[1]))
    long = 3000 + math.pi * 250
    expect(sorted(found["handles"]) == sorted(run) and found["count"] == 4 and near(found["total_length"], long, 0.01),
           f"from the middle: {found['handles']} of {run}, {found['total_length']} long, not {long:.2f}")
    opens = sorted([round(p[0]), round(p[1])] for p in found["open_ends"])
    expect(opens == [[0, 0], [2500, 1500]], f"its open ends are {found['open_ends']}")
    wide = await data(ctx, geometry_tools.autocad_select_connected(handle=run[0], tolerance=6))
    every = await data(ctx, geometry_tools.autocad_select_connected(handle=run[0], same_layer=False))
    expect(near_by in wide["handles"] and wide["count"] == 5, f"with a tolerance of 6 over a gap of 5: {wide['handles']}")
    expect(other in every["handles"] and every["count"] == 5, f"with every layer: {every['handles']}")
    return (f"three lines, one drawn backwards, and an arc found from the second one: {long:.1f} long, open at 0, 0 and 2500, 1500; the line 5 away "
            "only with a tolerance of 6, the one on another layer only with same_layer=false")


@in_a_metric_drawing
async def cn6_a_length_label_follows(ctx: Context) -> str:
    line, second = await drawn(ctx, _line([0, 0], [3000, 0]), _line([0, 1000], [1500, 1000]))
    ring = str((await data(ctx, draw.autocad_draw_rectangle(corner1=[5000, 0], corner2=[7000, 1000])))["handle"])
    one = await data(ctx, geometry_tools.autocad_add_field_label(
        handles=[line], position=[0, 200], prefix="L = ", suffix=" m", precision=2, factor=0.001, height=100))
    total = await data(ctx, geometry_tools.autocad_add_field_label(handles=[line, second], position=[0, 1200], height=100))
    area = await data(ctx, geometry_tools.autocad_add_field_label(
        handles=[ring], prop="Area", position=[5000, 1200], suffix=" m²", precision=1, factor=0.000001, height=100))
    shown = [await _words(ctx, o["handle"]) for o in (one, total, area)]
    expect(shown == ["L = 3.00 m", "4500", "2.0 m²"], f"the labels show {shown}")
    await by_hand_stretch(ctx, line, [4000, 0])
    await data(ctx, advanced.autocad_regen(scope="all"))
    after = [await _words(ctx, o["handle"]) for o in (one, total, area)]
    expect(after == ["L = 4.00 m", "5500", "2.0 m²"], f"after the line became 4000 long and a regen the labels show {after}")
    return f"{shown}; the line stretched to 4000 without Heron and a regen: {after}"


@in_a_metric_drawing
async def cn7_a_note_in_a_block_of_text(ctx: Context) -> str:
    words = "1. ALL DUCTS ARE 0.8 mm 50% GALVANISED\\P2. °, Ø and ² stay\\P3. C:\\\\JOBS {A}"
    out = await data(ctx, draw.autocad_add_mtext(text="ONE\\PTWO °Ø²", position=[100, 900], width=3000, height=125, rotation=90, layer="LC-CN7"))
    got = await props(ctx, out["handle"], "ObjectName", "TextString", "Width", "Height", "Rotation", "InsertionPoint", "Layer")
    expect(got["ObjectName"] == "AcDbMText" and got["TextString"] == "ONE\\PTWO °Ø²" and got["Layer"] == "LC-CN7", f"it is {got}")
    expect(near(got["Width"], 3000, 1e-6) and near(got["Height"], 125, 1e-6) and near(got["Rotation"], math.pi / 2, 1e-6)
           and near_point(got["InsertionPoint"], [100, 900, 0], 1e-6), f"it is {got}")
    long = await data(ctx, draw.autocad_add_mtext(text=words, position=[0, 0], width=2000, height=100))
    kept = await _words(ctx, long["handle"])
    expect(kept == words, f"the words came back as {kept!r}")
    return "3000 wide, 125 high, turned 90 at 100, 900, on a layer it made; two lines, and °, Ø, ², a percent sign and an escaped backslash as written"


@in_a_metric_drawing
async def cn8_the_styles_as_the_drawing_has_them(ctx: Context) -> str:
    await by_hand_text_style(ctx, "LC-CN8")
    await lc._by_hand(ctx, "make a dimension style", lambda doc: str(doc.DimStyles.Add("LC-CN8-DIM").Name))
    out = await data(ctx, layers.autocad_list_styles())
    for key, table in (("text_styles", "TextStyles"), ("dimension_styles", "DimStyles"), ("linetypes", "Linetypes")):
        told = sorted(str(one["name"] if isinstance(one, dict) else one) for one in out[key])
        held = sorted(n for n in await lc.names_in(ctx, table) if n)
        expect(told == held, f"{key}: told {told}, the drawing has {held}")
    style, dim = await lc.by_hand_read(ctx, "TEXTSTYLE"), await lc.by_hand_read(ctx, "DIMSTYLE")
    expect(out["current_text_style"] == style and out["current_dimension_style"] == dim,
           f"current told as {out['current_text_style']} and {out['current_dimension_style']}, not {style} and {dim}")
    return (f"{len(out['text_styles'])} text styles, {len(out['dimension_styles'])} dimension styles and {len(out['linetypes'])} linetypes, name for name "
            f"what the drawing holds, with the two made by hand; current {style} and {dim}")


@in_a_metric_drawing
async def cn9_tags_are_numbered_in_order(ctx: Context) -> str:
    # Two rows of three, drawn out of order, the texts of a row not quite level.
    at = {"a3": [2000, 1010], "b1": [0, 0], "a1": [0, 1000], "b3": [2000, -5], "a2": [1000, 995], "b2": [1000, 5]}
    handles = dict(zip(at, [await lc.by_hand_text(ctx, "?", [x, y, 0]) for x, y in at.values()], strict=True))

    async def shown() -> dict[str, str]:
        return {name: await _words(ctx, h) for name, h in handles.items()}

    ask = {"prefix": "CAM-", "pad": 3, "handles": list(handles.values()), "row_tolerance": 50}
    await data(ctx, text_tools.autocad_number_tags(**ask, dry_run=True))
    tried = await shown()
    expect(set(tried.values()) == {"?"}, f"the dry run wrote {tried}")
    out = await data(ctx, text_tools.autocad_number_tags(**ask))
    rows = await shown()
    expect(out.get("numbered") == 6 and [rows[k] for k in ("a1", "a2", "a3", "b1", "b2", "b3")] == [f"CAM-{n:03d}" for n in range(1, 7)], f"by rows: {rows}")
    await data(ctx, text_tools.autocad_number_tags(**{**ask, "sort": "columns"}, start=10, step=10, suffix="/A"))
    columns = await shown()
    expect([columns[k] for k in ("a1", "b1", "a2", "b2", "a3", "b3")] == [f"CAM-{n:03d}/A" for n in range(10, 70, 10)], f"by columns: {columns}")
    await lc.by_hand_undo(ctx)
    back = await shown()
    expect(back == rows, f"one Ctrl+Z after the second numbering left {back}")
    new = await data(ctx, text_tools.autocad_number_tags(prefix="N", positions=[[0, 5000], [1000, 5000]], height=100, sort="given", layer="LC-CN9"))
    fresh = [await _words(ctx, str(one["handle"])) for one in new["assigned"]]
    expect(fresh == ["N1", "N2"], f"new texts read {fresh}")
    return ("six texts in two uneven rows: CAM-001 to CAM-006 row by row, then 010/A to 060/A column by column; the dry run wrote nothing, one Ctrl+Z "
            "took one numbering back; two new texts N1 and N2")


@in_a_metric_drawing
async def cn10_pasted_formatting_goes_the_words_stay(ctx: Context) -> str:
    words = "{\\fArial|b1|i0|c0|p34;\\C1;\\H3.5x;SUPPLY} \\LAIR\\l DUCT\\P{\\W0.8;600 x 400} \\{A\\} 50\\\\60"
    pasted = await by_hand_mtext(ctx, words, [0, 0, 0])
    plain = await by_hand_mtext(ctx, "NOTHING TO DO", [0, 3000, 0])
    looked = await data(ctx, text_tools.autocad_text_clean(handles=[pasted], dry_run=True))
    before = await _words(ctx, pasted)
    expect(before == words and looked.get("items"), f"the dry run changed it or said nothing: {before!r}, {str(looked)[:150]}")
    out = await data(ctx, text_tools.autocad_text_clean(handles=[pasted, plain]))
    got, same = await _words(ctx, pasted), await _words(ctx, plain)
    expect(got == "SUPPLY AIR DUCT\\P600 x 400 \\{A\\} 50\\\\60", f"it reads {got!r}")
    expect(same == "NOTHING TO DO" and out.get("cleaned") == 1, f"the plain one reads {same!r}; cleaned {out.get('cleaned')}")
    return f"font, colour, height, width and underline gone, the line break, the braces and the backslash that are words stay: {got!r}; a plain text is not counted"


async def _tag_block(ctx: Context, name: str) -> None:
    parts = await drawn(ctx, {"type": "circle", "center": [0, 0], "radius": 100})
    await data(ctx, blocks.autocad_make_block(name=name, handles=parts, base_point=[0, 0], attributes=[
        {"tag": "TAG", "default": "-", "position": [0, 150], "height": 50}, {"tag": "ROOM", "default": "-", "position": [0, 250], "height": 50}]))


@in_a_metric_drawing
async def cn11_blocks_from_a_schedule(ctx: Context) -> str:
    await _tag_block(ctx, "LC-CN11")
    sheet = _folder(ctx) / "lc-cn11.csv"
    # As Excel saves "CSV UTF-8": a mark at the start, and a comma inside quotes.
    sheet.write_text('X,Y,Rotation,TAG,ROOM,MAKER\n1000,2000,0,CAM-01,"LOBBY, EAST",Axis\n3000,2000,90,CAM-02,Büro Ø,Axis\n', encoding="utf-8-sig")
    out = await data(ctx, geometry_tools.autocad_place_from_csv(csv_path=str(sheet), block_name="LC-CN11", scale=2, layer="LC-CN11-DEVICES"))
    expect(out.get("placed") == 2, f"placed {out.get('placed')}: {str(out)[:200]}")
    rows = []
    for handle in out["handles"]:
        got = await props(ctx, handle, "InsertionPoint", "Rotation", "XScaleFactor", "Layer")
        texts = {str(a["tag"]): str(a["text"]) for a in await _attributes_of(handle)}
        rows.append(([round(v) for v in got["InsertionPoint"]], round(math.degrees(got["Rotation"])), got["XScaleFactor"], got["Layer"], texts))
    want = [([1000, 2000, 0], 0, 2.0, "LC-CN11-DEVICES", {"TAG": "CAM-01", "ROOM": "LOBBY, EAST"}),
            ([3000, 2000, 0], 90, 2.0, "LC-CN11-DEVICES", {"TAG": "CAM-02", "ROOM": "Büro Ø"})]
    expect(rows == want, f"in the drawing: {rows}")
    expect("MAKER" in str(out.get("attributes_not_found")), f"the column without a tag is not named: {str(out)[:250]}")
    high = await data(ctx, geometry_tools.autocad_place_from_csv(rows=[{"x": 0, "y": 0, "z": 500, "TAG": "Z"}], block_name="LC-CN11"))
    expect("z" in str(high.get("warning")).lower() and high.get("placed") == 1, f"a row with z 500: {str(high)[:200]}")
    missing = refused(await do(ctx, geometry_tools.autocad_place_from_csv(rows=[{"x": 0, "y": 0}], block_name="LC-NONE")), "LC-NONE", "a block that is not there")
    return ("two blocks at their places, turned 0 and 90, twice the size, the tags filled from the row, a comma in quotes and Ü and Ø kept; the column MAKER "
            f"without a tag is named; a z is warned about; a missing block refused: '{missing[:90]}'")


async def _order(ctx: Context) -> list[str]:
    """The sheet tabs from left to right, as AutoCAD holds them."""
    return await lc._by_hand(ctx, "read the tab order", lambda doc: [
        name for _, name in sorted((int(one.TabOrder), str(one.Name)) for one in (doc.Layouts.Item(i) for i in range(int(doc.Layouts.Count)))
                                   if str(one.Name) != "Model")])


@in_a_metric_drawing
@ends_on_model
async def cn12_the_sheets_in_tab_order(ctx: Context) -> str:
    await by_hand_sheet(ctx, "LC-CN12")
    await lc.by_hand_text(ctx, "ON THE SHEET", [50, 50, 0], sheet="LC-CN12")
    out = await data(ctx, drawing_tools.autocad_list_layouts())
    listed = [one["name"] for one in out["layouts"] if one["name"] != "Model"]
    held = await _order(ctx)
    expect(listed == held and "LC-CN12" in listed, f"told {listed}, the tabs are {held}")
    mine = next(one for one in out["layouts"] if one["name"] == "LC-CN12")
    count = len(await sheet_objects(ctx, "LC-CN12"))
    expect(mine["objects"] in (count, count - 1) and mine.get("paper"), f"LC-CN12 holds {count} objects, told {mine}")
    return f"{listed} in the order of the tabs; LC-CN12 with {mine['objects']} object(s), paper {mine['paper']}, plotter {mine['plotter']}"


@in_a_metric_drawing
@ends_on_model
async def cn13_sheets_put_in_order_and_renamed(ctx: Context) -> str:
    for name in ("LC-C", "LC-A", "LC-B"):
        await by_hand_sheet(ctx, name)
    start = await _order(ctx)
    rest = [n for n in start if not n.startswith("LC-")]
    out = await data(ctx, drawing_tools.autocad_manage_layouts(order=["LC-A", "LC-B", "LC-C"]))
    ordered = await _order(ctx)
    expect(ordered == ["LC-A", "LC-B", "LC-C", *rest], f"ordered: {ordered}")
    # Two names change places: neither may be refused as taken.
    await data(ctx, drawing_tools.autocad_manage_layouts(rename={"LC-A": "LC-B", "LC-B": "LC-A"}))
    swapped = await _order(ctx)
    expect(swapped == ["LC-B", "LC-A", "LC-C", *rest], f"two names changed places: {swapped}")
    taken = refused(await do(ctx, drawing_tools.autocad_manage_layouts(rename={"LC-A": "LC-C"})), "LC-C", "a name that is taken")
    stamp = await lc.by_hand_text(ctx, "STAMP", [100, 100, 0], sheet="LC-A")
    copied = await data(ctx, drawing_tools.autocad_manage_layouts(copy_handles=[stamp], copy_to=["LC-B", "LC-C"]))
    for name in ("LC-B", "LC-C"):
        there = [o["handle"] for o in await sheet_objects(ctx, name) if o["kind"] == "AcDbText"]
        expect(len(there) == 1 and near_point((await props(ctx, there[0], "InsertionPoint"))["InsertionPoint"], [100, 100, 0], 1e-6),
               f"the stamp on {name}: {there}, told {copied.get('copied')}")
    await data(ctx, drawing_tools.autocad_manage_layouts(renumber_prefix="E-", renumber_start=101, renumber_pad=3))
    numbered = await _order(ctx)
    expect(numbered == [f"E-{101 + n}" for n in range(len(start))], f"renumbered: {numbered}")
    return (f"{start} put in order ({str(out.get('order'))[:60]}), two names swapped, a taken name refused ('{taken[:80]}'), a stamp copied to the same place on "
            f"two sheets, all renumbered {numbered[0]} to {numbered[-1]}")


@in_a_metric_drawing
async def cn14_an_audit_leaves_a_sound_drawing_alone(ctx: Context) -> str:
    lines = await drawn(ctx, _line([0, 0], [100, 0]), _line([0, 100], [100, 100]))
    before = [await lc.by_hand_read(ctx, n) for n in ("AUDITCTL", "CMDECHO", "OSMODE", "FILEDIA")]
    looked = await data(ctx, advanced.autocad_audit(fix_errors=False))
    mended = await data(ctx, advanced.autocad_audit(fix_errors=True))
    after = [await lc.by_hand_read(ctx, n) for n in ("AUDITCTL", "CMDECHO", "OSMODE", "FILEDIA")]
    expect(looked.get("audited") and looked.get("fixed") is False and mended.get("fixed") is True, f"told {looked} and {mended}")
    expect(await lc.by_hand_read(ctx, "CMDACTIVE") == 0 and before == after, f"a command is open, or a setting changed: {before} to {after}")
    expect(await lc.objects(ctx) == 2 and all([await lc.exists(h) for h in lines]), "an object is gone")
    return "looked, then mended: no command left open, both lines still there, AUDITCTL, CMDECHO, OSMODE and FILEDIA as before. The drawing had nothing wrong in it"


@closes_what_it_opens
async def cn15_the_open_drawings(ctx: Context) -> str:
    saved = await lc.fresh(ctx, "lc-cn15.dwg")
    loose = await lc.fresh(ctx)
    await drawn(ctx, _line([0, 0], [100, 0]))
    out = await data(ctx, document.autocad_list_drawings())
    rows = {str(one["name"]).lower(): one for one in out["drawings"]}
    told, held = sorted(str(one["name"]).lower() for one in out["drawings"]), sorted(n.lower() for n in await lc.drawing_names())
    expect(told == held and out["count"] == len(held), f"told {told}, AutoCAD has {held}")
    active = [name for name, one in rows.items() if one["active"]]
    expect(active == [loose.lower()], f"in front: told {active}, it is {loose}")
    expect(rows[saved.lower()]["saved"] is True and rows[loose.lower()]["saved"] is False, f"saved: {rows[saved.lower()]}, {rows[loose.lower()]}")
    return f"every open drawing by its name ({len(held)}), {loose} in front and not saved, lc-cn15.dwg saved, with its path"


@closes_what_it_opens
async def cn16_a_note_is_kept_and_forgotten(ctx: Context) -> str:
    await lc.fresh(ctx)
    said = refused(await do(ctx, project_notes.autocad_project_notes(action="keep", name="scale", value="1:50", said="it is 1:50")), "save", "a note for an unsaved drawing")
    await lc.other_drawing(ctx, "cn16", "lc-cn16.dwg")
    try:
        await data(ctx, project_notes.autocad_project_notes(action="keep", name="scale", value="1:50", said="it is 1:50"))
        await data(ctx, project_notes.autocad_project_notes(action="keep", name="scale", value="1:100", said="no, 1:100"))
        kept = (await data(ctx, project_notes.autocad_project_notes())).get("notes") or {}
        expect(list(kept) == ["scale"] and kept["scale"]["value"] == "1:100" and kept["scale"]["said"] == "no, 1:100", f"it keeps {kept}")
    finally:
        await data(ctx, project_notes.autocad_project_notes(action="forget", name="scale"))
    left = (await data(ctx, project_notes.autocad_project_notes())).get("notes")
    expect(not left, f"after forgetting it keeps {left}")
    return f"an unsaved drawing refused ('{said[:80]}'); the second answer takes the place of the first, with the words said; forgotten, nothing is left"


@in_a_metric_drawing
async def cn17_a_regen_is_one_undo_step(ctx: Context) -> str:
    for scope in ("active", "all"):
        line = await lc.by_hand_line([0, 0], [1000, 0])
        out = await data(ctx, advanced.autocad_regen(scope=scope))
        expect(scope in str(out.get("regenerated")), f"asked for {scope}, told {out}")
        presses = 0
        while await lc.exists(line) and presses < 6:
            await lc.by_hand_undo(ctx)
            presses += 1
        expect(presses in (1, 2), f"after a regen of {scope} the line drawn by hand went at Ctrl+Z number {presses}")
    return "the current view, then all of them; each is one empty undo step at most, as AutoCAD's own REGEN: the second Ctrl+Z took back the line drawn before it"


# ---------------------------------------------------------------------------
# CO - options of the everyday 2D tools that no row had ever used
# ---------------------------------------------------------------------------


async def by_hand_turned_ucs(ctx: Context, name: str, origin: list[float], turn: float) -> None:
    """A UCS at another origin, turned in plan, saved under a name and made current."""

    def make(doc: Any) -> None:
        from autocad_mcp.core.variants import apoint

        (x, y), c, s = origin, math.cos(math.radians(turn)), math.sin(math.radians(turn))
        doc.ActiveUCS = doc.UserCoordinateSystems.Add(apoint(x, y, 0), apoint(x + c, y + s, 0), apoint(x - s, y + c, 0), name)

    await lc._by_hand(ctx, "set a turned UCS", make)


async def _inserts(ctx: Context, handles: list[str]) -> list[tuple[list[int], int, float]]:
    """Where each block is, its turn in degrees and its scale."""
    rows = []
    for handle in handles:
        got = await props(ctx, handle, "InsertionPoint", "Rotation", "XScaleFactor")
        rows.append(([round(v) for v in got["InsertionPoint"][:2]], round(math.degrees(got["Rotation"])) % 360, got["XScaleFactor"]))
    return rows


@in_a_metric_drawing
async def co1_a_ring_a_quarter_and_a_grid(ctx: Context) -> str:
    async def angles(handles: list[str]) -> list[int]:
        out = []
        for handle in handles:
            start, end = await _ends(ctx, handle)
            expect(near(math.dist(start[:2], [1000, 1000]), 100, 1e-6) and near(math.dist(end[:2], [1000, 1000]), 300, 1e-6), f"{handle} left the ring: {start}, {end}")
            out.append(round(math.degrees(math.atan2(end[1] - 1000, end[0] - 1000))) % 360)
        return sorted(out)

    ring, quarter, square = await drawn(ctx, _line([1100, 1000], [1300, 1000]), _line([1100, 1000], [1300, 1000]), {"type": "circle", "center": [0, 0], "radius": 10})
    full = await data(ctx, modify.autocad_array_entities(handles=[ring], pattern="polar", center=[1000, 1000], count=8))
    part = await data(ctx, modify.autocad_array_entities(handles=[quarter], pattern="polar", center=[1000, 1000], count=4, fill_angle=90))
    round_all, some = await angles(full["new_handles"]), await angles(part["new_handles"])
    expect(round_all == [45, 90, 135, 180, 225, 270, 315], f"8 round a circle: the new ones at {round_all}")
    expect(some == [30, 60, 90], f"4 over a quarter: the new ones at {some}")
    grid = await data(ctx, modify.autocad_array_entities(handles=[square], rows=2, columns=3, row_spacing=-50, column_spacing=40))
    at = sorted([[round(v) for v in (await props(ctx, h, "Center"))["Center"][:2]] for h in grid["new_handles"]])
    expect(at == [[0, -50], [40, -50], [40, 0], [80, -50], [80, 0]], f"the grid's new circles are at {at}")
    return "8 round a full circle every 45 degrees, 4 over 90 degrees at 30, 60 and 90, all at their radius; 2 rows downwards by 3 columns"


@in_a_metric_drawing
async def co2_a_row_of_copies_a_move_and_a_stretch(ctx: Context) -> str:
    circle, line = await drawn(ctx, {"type": "circle", "center": [0, 0], "radius": 10}, _line([0, 500], [1000, 500]))
    out = await data(ctx, modify.autocad_copy_entities(handles=[circle], displacement=[120, 5], count=3))
    at = sorted([[round(v) for v in (await props(ctx, h, "Center"))["Center"][:2]] for h in out["new_handles"]])
    expect(at == [[120, 5], [240, 10], [360, 15]], f"three copies are at {at}")
    await data(ctx, modify.autocad_move_entities(handles=[circle], from_point=[10, 10], to_point=[1010, -90]))
    centre = (await props(ctx, circle, "Center"))["Center"]
    expect(near_point(centre, [1000, -100, 0], 1e-6), f"moved from 10, 10 to 1010, -90 the circle is at {centre}")
    ring = str((await data(ctx, draw.autocad_draw_rectangle(corner1=[0, 2000], corner2=[1000, 3000])))["handle"])
    await data(ctx, edit2d.autocad_stretch(handles=[ring, line], corner1=[900, 400], corner2=[1100, 3100], from_point=[0, 0], to_point=[250, 0]))
    area, (start, end) = (await props(ctx, ring, "Area"))["Area"], await _ends(ctx, line)
    expect(near(area, 1250 * 1000, 0.01) and near_point(start, [0, 500, 0], 1e-6) and near_point(end, [1250, 500, 0], 1e-6), f"stretched: area {area}, line {start} to {end}")
    return "three copies in an even row; a move from one point to another; a window over one side stretched a room and a line 250"


@in_a_metric_drawing
async def co3_blocks_along_a_run(ctx: Context) -> str:
    await _tag_block(ctx, "LC-CO3")
    run = str((await data(ctx, draw.autocad_draw_polyline(points=[[0, 0], [3000, 0], [3000, 2000]])))["handle"])
    out = await data(ctx, geometry_tools.autocad_place_along(
        path_handle=run, block_name="LC-CO3", spacing=2000, align=True, rotation=10, scale=2, attributes={"TAG": "H-1"}, layer="LC-CO3"))
    got = await _inserts(ctx, out["handles"])
    expect(got == [([1500, 0], 10, 2.0), ([3000, 500], 100, 2.0)], f"every 2000 along 5000: {got}")
    tags = [{str(a["tag"]): str(a["text"]) for a in await _attributes_of(h)}["TAG"] for h in out["handles"]]
    expect(tags == ["H-1"] * 2, f"the tags read {tags}")
    five = await _inserts(ctx, (await data(ctx, geometry_tools.autocad_place_along(path_handle=run, block_name="LC-CO3", count=5)))["handles"])
    expect(five == [(at, 0, 1.0) for at in ([500, 0], [1500, 0], [2500, 0], [3000, 500], [3000, 1500])], f"five along it: {five}")
    return "every 2000 along an L of 5000: two, 1500 from both ends, turned with the run and 10 more, twice the size, the tag filled; five evenly, not turned"


@in_a_metric_drawing
async def co4_divide_and_measure_with_a_block(ctx: Context) -> str:
    await _tag_block(ctx, "LC-CO4")
    (run,) = await drawn(ctx, _line([0, 0], [0, 1000]))
    split = await _inserts(ctx, (await data(ctx, draw_extra.autocad_divide_curve(path_handle=run, segments=4, block_name="LC-CO4", scale=3)))["handles"])
    expect(split == [([0, 250], 90, 3.0), ([0, 500], 90, 3.0), ([0, 750], 90, 3.0)], f"divided in 4: {split}")
    level = await _inserts(ctx, (await data(ctx, draw_extra.autocad_divide_curve(
        path_handle=run, interval=400, from_end=True, block_name="LC-CO4", align=False, rotation=15)))["handles"])
    expect(level == [([0, 600], 15, 1.0), ([0, 200], 15, 1.0)], f"every 400 from its end, not turned with it: {level}")
    return "4 parts of 1000: blocks at 250, 500 and 750, turned with the line; every 400 from its end: 600 and 200, turned 15 only"


@in_a_metric_drawing
async def co5_one_corner_an_angle_and_the_side_to_keep(ctx: Context) -> str:
    ring = str((await data(ctx, draw.autocad_draw_polyline(points=[[0, 0], [1000, 0], [1000, 1000], [0, 1000]], closed=True)))["handle"])
    await data(ctx, edit2d.autocad_fillet_chamfer(operation="fillet", handles=[ring], radius=100, vertices=[1]))
    got = await props(ctx, ring, "Area", "Coordinates")
    expect(near(got["Area"], 1e6 - (1 - math.pi / 4) * 1e4, 0.01) and near_point(got["Coordinates"], [0, 0, 900, 0, 1000, 100, 1000, 1000, 0, 1000], 1e-6), f"one corner of four rounded 100: area {got['Area']}, {got['Coordinates']}")
    flat, up = await drawn(ctx, _line([5000, 0], [6000, 0]), _line([6000, 0], [6000, 1000]))
    cut = await data(ctx, edit2d.autocad_fillet_chamfer(operation="chamfer", handles=[flat, up], distance=100, angle=30))
    ends = await _ends(ctx, str(cut["chamfer_line"]))
    want = [[5900, 0], [6000, 100 * math.tan(math.radians(30))]]
    expect(all(any(near_point(e[:2], w, 1e-6) for e in ends) for w in want), f"100 back at 30 degrees: the cut runs {ends}, not {want}")
    level, post = await drawn(ctx, _line([9000, 0], [11000, 0]), _line([10000, -1000], [10000, 1000]))
    await data(ctx, edit2d.autocad_fillet_chamfer(operation="fillet", handles=[level, post], radius=0, keep_points=[[9100, 0], [10000, -900]]))
    kept = [await _ends(ctx, level), await _ends(ctx, post)]
    expect(near_point(kept[0][0], [9000, 0, 0], 1e-6) and near_point(kept[0][1], [10000, 0, 0], 1e-6)
           and near_point(kept[1][0], [10000, -1000, 0], 1e-6) and near_point(kept[1][1], [10000, 0, 0], 1e-6), f"a cross, left and lower part to keep: {kept}")
    return "only corner 1 of a square rounded; a chamfer 100 back at 30 degrees ends 57.74 up the second line; of a cross the two parts pointed at stay"


@in_a_metric_drawing
async def co6_a_wide_line_and_a_curve_with_its_directions(ctx: Context) -> str:
    wide = str((await data(ctx, draw.autocad_draw_polyline(points=[[0, 0], [1000, 0], [1000, 500]], width=25, linetype="HIDDEN")))["handle"])
    got = await props(ctx, wide, "ConstantWidth", "Linetype")
    expect(near(got["ConstantWidth"], 25, 1e-9) and str(got["Linetype"]).upper() == "HIDDEN", f"the polyline is {got}")
    curve = str((await data(ctx, drafting.autocad_draw_spline(points=[[0, 0], [1000, 500], [2000, 0]], start_tangent=[0, 1, 0], end_tangent=[0, -1, 0])))["handle"])
    got = await props(ctx, curve, "StartTangent", "EndTangent", "FitPoints")
    ways = [[round(v / math.hypot(*got[k][:2]), 6) for v in got[k][:2]] for k in ("StartTangent", "EndTangent")]
    expect(ways == [[0, 1], [0, -1]] and near_point(got["FitPoints"], [0, 0, 0, 1000, 500, 0, 2000, 0, 0], 1e-6), f"it leaves and arrives {ways}, through {got['FitPoints']}")
    return "a hidden polyline 25 wide; a spline through its three points that leaves straight up and arrives straight down"


@in_a_metric_drawing
async def co7_change_size_words_and_a_locked_object(ctx: Context) -> str:
    circle, arc, text, run = await drawn(
        ctx, {"type": "circle", "center": [0, 0], "radius": 10}, {"type": "arc", "center": [100, 0], "radius": 10, "start_angle": 0, "end_angle": 90},
        {"type": "text", "text": "OLD", "position": [0, 100], "height": 10, "layer": "LC-CO7"},
        {"type": "polyline", "points": [[0, 500], [100, 500], [100, 600]]})
    await data(ctx, modify.autocad_modify_entity(handles=[circle, arc], radius=42))
    await data(ctx, modify.autocad_modify_entity(handles=[run], closed=True))
    sizes = [(await props(ctx, h, "Radius"))["Radius"] for h in (circle, arc)]
    expect(all(near(r, 42, 1e-9) for r in sizes) and (await props(ctx, run, "Closed"))["Closed"] is True, f"radii {sizes}, or the polyline is still open")
    await lc.by_hand_lock(ctx, "LC-CO7", True)
    held = await do(ctx, modify.autocad_modify_entity(handles=[text], text="NEW Ø50", height=25))
    expect(await _words(ctx, text) == "OLD" and "lock" in str(held).lower(), f"on a locked layer: {str(held)[:200]}")
    await data(ctx, modify.autocad_modify_entity(handles=[text], text="NEW Ø50", height=25, layer_lock_override=True))
    got = await props(ctx, text, "TextString", "Height")
    locked = await lc.layer_property(ctx, "LC-CO7", "Lock")
    expect(got["TextString"] == "NEW Ø50" and near(got["Height"], 25, 1e-9) and locked is True, f"past the lock: {got}, layer locked {locked}")
    return "a circle and an arc to radius 42, a polyline closed; a text on a locked layer refused, then changed with the override, and the layer is locked again"


@in_a_metric_drawing
async def co8_dimensions_in_steps(ctx: Context) -> str:
    points = [[3000, 0], [0, 0], [1000, 0]]
    out = await data(ctx, dimensions.autocad_dimension_run(points=points, mode="baseline", offset=500, spacing=300, text_override="<> TYP"))
    rows = [await props(ctx, h, "Measurement", "TextOverride", "TextPosition") for h in out["handles"]]
    expect([round(r["Measurement"]) for r in rows] == [1000, 3000] and {r["TextOverride"] for r in rows} == {"<> TYP"}, f"from the first point on: {rows}")
    step = abs(rows[1]["TextPosition"][1] - rows[0]["TextPosition"][1])
    expect(near(step, 300, 0.01), f"the two lines are {step} apart, not 300")
    given = await data(ctx, dimensions.autocad_dimension_run(points=points, mode="chain", offset=-500, sort=False))
    chain = [await props(ctx, h, "Measurement", "TextPosition") for h in given["handles"]]
    expect([round(r["Measurement"]) for r in chain] == [3000, 1000] and all(near(r["TextPosition"][1], -500, 5) for r in chain), f"as given, below: {chain}")
    await data(ctx, dimensions_edit.autocad_space_dimensions(handles=out["handles"], spacing=700, base=out["handles"][1]))
    after = [(await props(ctx, h, "TextPosition"))["TextPosition"][1] for h in out["handles"]]
    expect(near(after[1], rows[1]["TextPosition"][1], 0.01) and near(abs(after[0] - after[1]), 700, 0.01), f"spaced 700 from the second: {after}")
    return "baseline 1000 and 3000 from the leftmost point, 300 apart, '<> TYP'; a chain in the order given, below the points; spaced 700 with the second one staying put"


@in_a_metric_drawing
async def co9_tidy_only_what_is_asked(ctx: Context) -> str:
    line, circle, blank, dot = await drawn(
        ctx, {**_line([0, 0], [100, 0]), "color": "red"}, {"type": "circle", "center": [0, 0], "radius": 10, "color": "red"},
        {"type": "text", "text": " ", "position": [0, 100], "height": 10}, _line([500, 500], [500, 500]))
    await data(ctx, modify.autocad_modify_entity(handles=[line], linetype="HIDDEN"))
    for handle in (line, circle):
        for name, value in (("Lineweight", 50), ("Thickness", 30.0)):
            told = await lc.by_hand_set(handle, name, value)
            expect(told["error"] is None, f"the runner could not set {name}: {told['error']}")
    await data(ctx, convert.autocad_tidy_entities(entity_type="line", linetype_bylayer=False, lineweight_bylayer=True, zero_thickness=True, dry_run=False))
    one = await props(ctx, line, "Color", "Linetype", "Lineweight", "Thickness")
    two = await props(ctx, circle, "Color", "Lineweight", "Thickness")
    expect(one == {"Color": 256, "Linetype": one["Linetype"], "Lineweight": -1, "Thickness": 0.0} and str(one["Linetype"]).upper() == "HIDDEN", f"the line is {one}")
    expect(two == {"Color": 1, "Lineweight": 50, "Thickness": 30.0}, f"only lines were asked, and the circle is {two}")
    out = await data(ctx, convert.autocad_tidy_entities(color_bylayer=False, linetype_bylayer=False, lineweight_bylayer=False, delete_empty=True, dry_run=False))
    left = [await lc.exists(h) for h in (line, circle, blank, dot)]
    expect(left == [True, True, False, False] and out.get("deleted") == 2, f"left {left}, told {out.get('deleted')} deleted")
    return "only the line lost its colour, line weight and thickness, and kept its linetype as asked; then the blank text and the line without length were erased"


@in_a_metric_drawing
async def co10_double_lines_in_every_way(ctx: Context) -> str:
    first, copy, nearly, on, other = await drawn(
        ctx, _line([0, 0], [1000, 0], "LC-A"), _line([0, 0], [1000, 0], "LC-B"), _line([0, 0.005], [1000, 0.005], "LC-A"),
        _line([1000, 0], [1500, 0], "LC-A"), _line([0, 0], [1000, 0], "LC-C"))

    async def told(**asked: Any) -> tuple[int, int]:
        out = await data(ctx, cleanup.autocad_overkill(**asked))
        return out["erase_count"], out["stretch_count"]

    plain, loose, wide = await told(), await told(tolerance=0.01), await told(ignore_layer=True, layers=["LC-A", "LC-B"])
    expect((plain, loose, wide) == ((0, 0), (1, 0), (1, 0)), f"as it is {plain}, with 0.01 {loose}, LC-A and LC-B whatever the layer {wide}")
    plan = await data(ctx, cleanup.autocad_overkill(join_end_to_end=True, layers=["LC-A"], tolerance=0.01))
    await data(ctx, cleanup.autocad_overkill(join_end_to_end=True, layers=["LC-A"], tolerance=0.01, confirm=True, plan_id=plan["plan_id"]))
    left = [h for h in (first, nearly, on) if await lc.exists(h)]
    expect(len(left) == 1 and await lc.exists(copy) and await lc.exists(other), f"of the three on LC-A {left} are left, or another layer was touched")
    start, end = await _ends(ctx, left[0])
    expect(near(math.dist(start, end), 1500, 0.02), f"the one that is left runs {start} to {end}")
    return "nothing doubled as it is; one with a tolerance of 0.01, one across two layers; on LC-A three lines became one of 1500, the other layers were left alone"


@in_a_metric_drawing
async def co11_an_import_put_on_layers_by_rules(ctx: Context) -> str:
    duct, pipe, name, odd = await drawn(
        ctx, {**_line([0, 0], [100, 0], "Ifc Duct Supply"), "color": "red"}, _line([0, 100], [100, 100], "Ifc Pipe"),
        {"type": "text", "text": "DN50", "position": [0, 200], "height": 10, "layer": "Ifc Pipe"}, _line([0, 300], [100, 300], "Ifc Else"))
    rules = [{"name_like": "*duct*", "layer": "LC-DUCT", "color": 4, "linetype": "HIDDEN", "lineweight": 35, "plot": False, "description": "Supply ductwork"},
             {"name_like": "*pipe*", "layer": "LC-PIPE", "color": 3}]
    asked = {"rules": rules, "entity_type": "line", "unmatched_layer": "LC-REVIEW", "set_bylayer": True}
    listed = await data(ctx, convert.autocad_remap_layers(**asked))
    expect(listed["dry_run"] is True and not await lc.has_layer(ctx, "LC-DUCT"), f"asked without dry_run it did not only list: {str(listed)[:160]}")
    await data(ctx, convert.autocad_remap_layers(**asked, dry_run=False))
    on = [str((await props(ctx, h, "Layer"))["Layer"]) for h in (duct, pipe, name, odd)]
    expect(on == ["LC-DUCT", "LC-PIPE", "Ifc Pipe", "LC-REVIEW"], f"they are on {on}")
    expect((await props(ctx, duct, "Color"))["Color"] == 256, "the duct kept its own red")
    layer = {k: await lc.layer_property(ctx, "LC-DUCT", k) for k in ("Color", "Linetype", "Lineweight", "Plottable", "Description")}
    expect(layer["Color"] == 4 and str(layer["Linetype"]).upper() == "HIDDEN" and layer["Lineweight"] == 35 and layer["Plottable"] is False
           and layer["Description"] == "Supply ductwork", f"the layer LC-DUCT is {layer}")
    return "two rules, only for lines: the text stays, what no rule matched is on LC-REVIEW, the duct's own red is gone, its layer has colour, linetype, weight, no plot and words"


@in_a_metric_drawing
async def co12_a_layer_with_weight_made_current(ctx: Context) -> str:
    await data(ctx, layers.autocad_create_layer(name="LC-CO12-A", lineweight=50, make_current=True))
    await data(ctx, layers.autocad_create_layer(name="LC-CO12-B"))
    (line,) = await drawn(ctx, {"type": "line", "start": [0, 0], "end": [100, 0]})
    now, on = await lc.by_hand_read(ctx, "CLAYER"), str((await props(ctx, line, "Layer"))["Layer"])
    expect(now == on == "LC-CO12-A" and await lc.layer_property(ctx, "LC-CO12-A", "Lineweight") == 50, f"current {now}, the new line is on {on}")
    out = await data(ctx, layers.autocad_set_layer_state(name="LC-CO12-*", plottable=False))
    plot = [await lc.layer_property(ctx, n, "Plottable") for n in ("LC-CO12-A", "LC-CO12-B", "0")]
    expect(plot == [False, False, True] and sorted(out["changed"]) == ["LC-CO12-A", "LC-CO12-B"], f"plottable {plot}, told {out['changed']}")
    said = refused(await do(ctx, layers.autocad_create_layer(name="LC-CO12-C", lineweight=33)), "lineweight", "a line weight AutoCAD does not have")
    expect(not await lc.has_layer(ctx, "LC-CO12-C"), "the refused layer is there all the same")
    return f"0.50 mm and current, the next line is on it; both by the wildcard set not to plot, layer 0 untouched; 0.33 refused, no layer made: '{said[:90]}'"


@in_a_metric_drawing
async def co13_points_through_a_turned_ucs(ctx: Context) -> str:
    await by_hand_turned_ucs(ctx, "LC-CO13", [1000, 2000], 30)
    c, s = math.cos(math.radians(30)), math.sin(math.radians(30))
    out = await data(ctx, coordinates.autocad_convert_points(points=[[100, 0], [0, 100]], angles=[0, 45]))
    expect(near_point(out["points"][0], [1000 + 100 * c, 2000 + 100 * s, 0], 1e-6) and near_point(out["points"][1], [1000 - 100 * s, 2000 + 100 * c, 0], 1e-6)
           and near(out["angles"][0], 30, 1e-6) and near(out["angles"][1], 75, 1e-6), f"into the world: {out['points']}, {out['angles']}")
    line = str((await data(ctx, draw.autocad_draw_line(start=[0, 0], end=[100, 0], coords="ucs")))["handle"])
    start, end = await _ends(ctx, line)
    expect(near_point(start, [1000, 2000, 0], 1e-6) and near_point(end, out["points"][0], 1e-6), f"a line drawn in the UCS runs {start} to {end}, not to the converted point")
    await by_hand_turned_ucs(ctx, "LC-CO13-OTHER", [0, 0], 0)
    back = await data(ctx, coordinates.autocad_convert_points(points=out["points"], into="ucs", ucs_name="LC-CO13", angles=[30]))
    expect(near_point(back["points"][0], [100, 0, 0], 1e-6) and near_point(back["points"][1], [0, 100, 0], 1e-6) and near(back["angles"][0], 0, 1e-6),
           f"back through the saved one: {back['points']}, {back['angles']}")
    return "two points and two angles through a UCS turned 30 degrees, equal to a line drawn in it; and back through the same UCS by name, with another one current"


@in_a_metric_drawing
async def co14_leg_lengths_split_at_branches(ctx: Context) -> str:
    run = str((await data(ctx, draw.autocad_draw_polyline(points=[[0, 0], [4000, 0], [4000, 2500]])))["handle"])
    await drawn(ctx, _line([1500, -500], [1500, 500], "LC-BRANCH"))
    out = await data(ctx, geometry_tools.autocad_label_segment_lengths(
        handles=[run], height=100, prefix="L=", suffix=" m", factor=0.001, precision=2, split_at_layer="LC-BRANCH", offset=60, layer="LC-CO14"))
    rows = []
    for one in out["items"]:
        got = await props(ctx, str(one["handle"]), "TextString", "Rotation", "Layer")
        rows.append((got["TextString"], round(math.degrees(got["Rotation"])) % 360, got["Layer"]))
    expect(rows == [("L=1.50 m", 0, "LC-CO14"), ("L=2.50 m", 0, "LC-CO14"), ("L=2.50 m", 90, "LC-CO14")], f"the labels are {rows}")
    return "a leg of 4000 split where a branch crosses it: 1.50 and 2.50 m, then the leg that goes up 2.50 m, turned to be read from the right"


@in_a_metric_drawing
async def co15_replace_by_pattern_and_case(ctx: Context) -> str:
    one, two, three = await drawn(ctx, *[{"type": "text", "text": t, "position": [0, 100 * n], "height": 10} for n, t in enumerate(("FCU-07 fcu", "FCU-12", "fcu-12"))])
    note = await by_hand_mtext(ctx, "FCU-99", [0, 1000, 0])
    await data(ctx, text_tools.autocad_find_replace_text(find=r"FCU-(\d+)", replace=r"AHU-\1A", regex=True, case_sensitive=True, kinds=["text"]))
    got = [await _words(ctx, h) for h in (one, two, three, note)]
    expect(got == ["AHU-07A fcu", "AHU-12A", "fcu-12", "FCU-99"], f"they read {got}")
    await data(ctx, text_tools.autocad_find_replace_text(find="fcu-", replace="C:\\1-"))
    got = [await _words(ctx, h) for h in (three, note)]
    # An MText holds a backslash that is only a character as two.
    expect(got == ["C:\\1-12", "C:\\\\1-99"], f"without a pattern the backslash is only a character: {got}")
    said = refused(await do(ctx, text_tools.autocad_find_replace_text(find="(", replace="x", regex=True)), "expression", "a pattern that is not one")
    return f"numbers kept by \\1, only capital FCU and only in single texts; then plain words with a backslash as they are; a broken pattern refused: '{said[:80]}'"


async def _solid(ctx: Context, handle: str) -> tuple[float, list[float]]:
    """A solid's volume and centre of gravity, as AutoCAD measures them."""
    got = await props(ctx, handle, "Volume", "Centroid")
    return float(got["Volume"]), [float(v) for v in got["Centroid"]]


async def _volume(ctx: Context, handle: str) -> float:
    return float((await props(ctx, handle, "Volume"))["Volume"])


async def _box(ctx: Context, size: tuple[float, float, float], at: list[float]) -> str:
    return str((await data(ctx, solids.autocad_add_solid(shape="box", base=at, length=size[0], width=size[1], height=size[2])))["handle"])


async def _sides(ctx: Context, handle: str) -> list[int]:
    """The numbers of a box's four upright faces."""
    listed = await data(ctx, solid_edits.autocad_list_solid_faces_and_edges(handle=handle))
    return [int(face["index"]) for face in listed["faces"] if near(face["normal"][2], 0, 1e-9)]


def _frustum(a: float, b: float, h: float, lean: float) -> float:
    """A box a by b by h whose four sides lean in by ``lean`` degrees: its volume."""
    k = 2 * h * math.tan(math.radians(lean))
    top, base = (a - k) * (b - k), a * b
    return h / 6 * (base + 4 * (a - k / 2) * (b - k / 2) + top)


@in_a_metric_drawing
async def co16_a_ring_a_coil_and_a_closed_route(ctx: Context) -> str:
    ring = await data(ctx, solids.autocad_add_solid(shape="torus", base=[0, 0, 100], radius=500, tube_radius=50))
    volume, centre = await _solid(ctx, ring["handle"])
    expect(near(volume, 2 * math.pi**2 * 500 * 50**2, 1) and near_point(centre, [0, 0, 100], 0.01), f"the ring holds {volume} about {centre}")
    coil = await data(ctx, solids.autocad_draw_3d_path(helix_radius=300, helix_top_radius=100, helix_turns=2, helix_height=600, helix_centre=[1000, 0, 50], per_turn=12))
    flat = (await props(ctx, coil["handle"], "Coordinates"))["Coordinates"]
    points = [flat[i:i + 3] for i in range(0, len(flat), 3)]
    expect(len(points) == 25 and near_point(points[0], [1300, 0, 50], 1e-6) and near_point(points[6], [750, 0, 200], 1e-6) and near_point(points[-1], [1100, 0, 650], 1e-6),
           f"the coil has {len(points)} points, from {points[0]} by {points[6]} to {points[-1]}")
    route = str((await data(ctx, solids.autocad_draw_3d_path(points=[[0, 0, 0], [300, 0, 0], [300, 400, 0]], closed=True)))["handle"])
    got = await props(ctx, route, "Closed", "Length")
    expect(got["Closed"] is True and near(got["Length"], 1200, 1e-6), f"the closed route is {got}")
    return f"a ring of {volume:.0f}; a coil of two turns from radius 300 to 100 and up 600, 12 points a turn; a closed route of 1200"


@in_a_metric_drawing
async def co17_walls_grown_outside(ctx: Context) -> str:
    tank, inner = await _box(ctx, (100, 100, 100), [0, 0, 0]), await _box(ctx, (100, 100, 100), [500, 0, 0])
    await data(ctx, solid_edits.autocad_shell_solid(handle=tank, thickness=10, remove_faces="top", outward=True))
    await data(ctx, solid_edits.autocad_shell_solid(handle=inner, thickness=10, remove_faces="top"))
    out, inside = await _volume(ctx, tank), await _volume(ctx, inner)
    expect(near(out, 120 * 120 * 110 - 1e6, 1) and near(inside, 1e6 - 80 * 80 * 90, 1), f"outside {out}, not 584000; inside {inside}, not 424000")
    return "a box of 100 open at the top: walls of 10 outside it hold 584000, inside it 424000"


@in_a_metric_drawing
async def co18_an_uneven_chamfer_on_one_edge(ctx: Context) -> str:
    slab = await _box(ctx, (1000, 600, 400), [0, 0, 0])
    listed = await data(ctx, solid_edits.autocad_list_solid_faces_and_edges(handle=slab))
    edge = next(e["index"] for e in listed["edges"] if all(near(p[0], 500, 1e-6) and near(p[2], 400, 1e-6) for p in (e["start"], e["end"])))
    out = await data(ctx, solid_edits.autocad_chamfer_solid_edges(handle=slab, face="top", distance=50, other_distance=100, edges=[edge]))
    volume, centre = await _solid(ctx, slab)
    cut, whole = 0.5 * 50 * 100 * 600, 1000 * 600 * 400
    # 50 in from the side across the top, 100 down the side: the cut-off wedge's own centre.
    want = [-cut * (500 - 50 / 3) / (whole - cut), 0, (whole * 200 - cut * (400 - 100 / 3)) / (whole - cut)]
    expect(near(volume, whole - cut, 1) and near_point(centre, want, 1e-3), f"volume {volume}, centre {centre}, not {whole - cut} and {want}: told {out}")
    return "one edge of the top: 50 across the top and 100 down the side, by its volume and its centre of gravity"


@in_a_metric_drawing
async def co19_which_way_a_taper_leans(ctx: Context) -> str:
    block = await _box(ctx, (1000, 600, 400), [0, 0, 0])
    await data(ctx, solid_faces.autocad_edit_solid_faces(handle=block, action="taper", faces=await _sides(ctx, block), angle=5))
    leaned = await _volume(ctx, block)
    expect(near(leaned, _frustum(1000, 600, 400, 5), 1), f"5 degrees on the four sides: {leaned}, leaning in is {_frustum(1000, 600, 400, 5)}")
    other = await _box(ctx, (1000, 600, 400), [3000, 0, 0])
    await data(ctx, solid_faces.autocad_edit_solid_faces(handle=other, action="taper", faces=await _sides(ctx, other), angle=5, base_point=[3000, 0, 400]))
    held = await _volume(ctx, other)
    expect(near(held, _frustum(1000 + 800 * math.tan(math.radians(5)), 600 + 800 * math.tan(math.radians(5)), 400, 5), 1), f"held at the top instead: {held}")
    down = await _box(ctx, (1000, 600, 400), [6000, 0, 0])
    await data(ctx, solid_faces.autocad_edit_solid_faces(handle=down, action="taper", faces=await _sides(ctx, down), angle=5, direction=[0, 0, -1], base_point=[6000, 0, 400]))
    turned = await _volume(ctx, down)
    expect(near(turned, _frustum(1000, 600, 400, 5), 1), f"rising downwards from the top: {turned}")
    outward = await _box(ctx, (1000, 600, 400), [15000, 0, 0])
    await data(ctx, solid_faces.autocad_edit_solid_faces(handle=outward, action="taper", faces=await _sides(ctx, outward), angle=-5))
    out = await _volume(ctx, outward)
    expect(near(out, _frustum(1000, 600, 400, -5), 1), f"-5 degrees: {out}, leaning out is {_frustum(1000, 600, 400, -5)}")
    pulled = await _box(ctx, (1000, 600, 400), [9000, 0, 0])
    await data(ctx, solid_edits.autocad_press_pull_faces(handle=pulled, faces="top", distance=300, taper=5))
    more = await _volume(ctx, pulled) - 1000 * 600 * 400
    expect(near(more, _frustum(1000, 600, 300, 5), 1), f"the top pulled up 300 with a taper of 5 added {more}, drawn in it is {_frustum(1000, 600, 300, 5)}")
    profile = str((await data(ctx, draw.autocad_draw_rectangle(corner1=[12000, 0], corner2=[13000, 600])))["handle"])
    made = await data(ctx, solids.autocad_extrude_profile(handles=[profile], height=400, taper=5, keep_profile=False))
    plinth = await _volume(ctx, made["handle"])
    expect(near(plinth, _frustum(1000, 600, 400, 5), 1) and not await lc.exists(profile), f"extruded with a taper: {plinth}, or the outline is still there")
    return "plus 5 degrees draws the sides in as they rise and minus 5 out: leaned faces, with the bottom, the top or a downward direction to hold to; a pulled face; an extruded outline, which was taken as asked"


@in_a_metric_drawing
async def co20_a_straight_and_a_bent_transition(ctx: Context) -> str:
    low, high = [str((await data(ctx, draw.autocad_draw_rectangle(corner1=a, corner2=b)))["handle"]) for a, b in (([0, 0], [600, 400]), ([100, 50], [500, 350]))]
    await data(ctx, modify.autocad_move_entities(handles=[high], displacement=[0, 0, 500]))
    straight = await data(ctx, solid_edits.autocad_loft(sections=[low, high], ruled=True))
    volume = await _volume(ctx, straight["handle"])
    want = 500 / 6 * (600 * 400 + 4 * 500 * 350 + 400 * 300)
    expect(near(volume, want, 1), f"600 x 400 to 400 x 300 over 500, straight: {volume}, not {want}")
    return f"600 x 400 to 400 x 300 over 500 with straight sides holds {volume:.0f}, as worked out by hand"


@in_a_metric_drawing
async def co21_walls_round_a_room(ctx: Context) -> str:
    ring = [[0, 0], [1000, 0], [1000, 800], [0, 800]]
    found = {}
    for side in ("outside", "inside", "center"):
        out = await data(ctx, primitives.autocad_add_polysolid(width=100, height=500, points=ring, closed=True, side=side))
        found[side] = round(await _volume(ctx, out["handle"]))
    want = {"outside": (1200 * 1000 - 800000) * 500, "inside": (800000 - 800 * 600) * 500, "center": (1100 * 900 - 900 * 700) * 500}
    expect(found == want, f"the walls hold {found}, not {want}")
    turned = await data(ctx, primitives.autocad_add_polysolid(width=100, height=500, points=ring[::-1], closed=True, side="outside"))
    expect(round(await _volume(ctx, turned["handle"])) == want["outside"], "outside a ring given the other way round came out inside")
    one = await data(ctx, primitives.autocad_add_polysolid(width=100, height=500, points=[[0, 5000], [1000, 5000]], side="left"))
    volume, centre = await _solid(ctx, one["handle"])
    expect(near(volume, 1000 * 100 * 500, 1) and near_point(centre, [500, 5050, 250], 0.01), f"left of a wall going right: {volume} about {centre}")
    return f"a closed wall outside, inside and on the line of a room of 1000 x 800: {found}; outside stays outside with the points the other way round; left is left"


@in_a_metric_drawing
async def co22_a_section_that_looks_the_way_it_is_told(ctx: Context) -> str:
    await _box(ctx, (200, 200, 300), [0, 1000, 0])
    await _box(ctx, (1000, 100, 300), [0, 0, 0])
    asked = {"points": [[-2000, 0], [2000, 0]], "hatch": False, "plane_layer": "LC-CUTS"}
    away = await data(ctx, sections.autocad_section_plane(insert_at=[5000, 0], look_towards=[0, 5000], name="LC-CO22-N", **asked))
    back = await data(ctx, sections.autocad_section_plane(insert_at=[5000, 5000], look_towards=[0, -5000], name="LC-CO22-S", **asked))
    expect(near_point(away["looking"], [0, 1, 0], 1e-6) and near_point(back["looking"], [0, -1, 0], 1e-6), f"they look {away['looking']} and {back['looking']}")
    plane = await props(ctx, str(away["section_plane"]), "Layer")
    kinds = [part["ObjectName"] for part in await lc.block_parts(ctx, away["block"])]
    expect(away["block"] == "LC-CO22-N" and plane["Layer"] == "LC-CUTS" and set(kinds) == {"AcDbLine"}, f"block {away['block']}, plane on {plane}, parts {sorted(set(kinds))}")
    expect(away["lines"] > back["lines"], f"the column behind the wall is seen only looking north: {away['lines']} lines against {back['lines']}")
    return f"looking north shows the column behind the wall ({away['lines']} lines), looking south does not ({back['lines']}); the names and the plane's layer as given, no hatch"


@in_a_metric_drawing
async def co23_a_view_from_a_direction(ctx: Context) -> str:
    await _box(ctx, (1000, 600, 400), [0, 0, 0])
    await data(ctx, solids.autocad_set_3d_view(vector=[1, -2, 2]))
    way = await lc.by_hand_read(ctx, "VIEWDIR")
    size = math.hypot(*way)
    expect(near_point([v / size for v in way], [1 / 3, -2 / 3, 2 / 3], 1e-6), f"VIEWDIR is {way}")
    return f"the screen looks from 1, -2, 2 (VIEWDIR {[round(v / size, 3) for v in way]})"


def _same(got: dict[str, Any], want: dict[str, Any]) -> bool:
    """The same names and values, numbers within a millionth."""
    return got.keys() == want.keys() and all(near(got[k], v, 1e-6) if isinstance(v, (int, float)) and not isinstance(v, bool) else got[k] == v for k, v in want.items())


async def _window(ctx: Context, handle: str) -> dict[str, Any]:
    """A viewport as AutoCAD holds it."""
    return await props(ctx, handle, "Center", "Width", "Height", "CustomScale", "TwistAngle", "DisplayLocked", "Layer")


@in_a_metric_drawing
async def co24_a_viewport_changed_in_every_way(ctx: Context) -> str:
    one, two = await drawn(ctx, {"type": "circle", "center": [2000, 1000], "radius": 100}, {"type": "circle", "center": [6000, 1000], "radius": 100})
    await data(ctx, views.autocad_save_view(name="LC-CO24", corner1=[0, 0], corner2=[4000, 3000]))
    await data(ctx, sheets.autocad_create_layout(name="LC-CO24-S", paper_size="A3", orientation="landscape"))
    made = await data(ctx, sheets.autocad_add_viewport(layout="LC-CO24-S", scale="1:50", centre=[0, 0], paper_centre=[150, 150], paper_width=100, paper_height=80))
    port = str(made["handle"])

    async def look(**asked: Any) -> dict[str, Any]:
        return await data(ctx, sheets.autocad_change_viewport(handle=port, **asked))

    moved = await look(paper_centre=[200, 140], paper_width=160, paper_height=120, corner1=[1000, 500], corner2=[3000, 1500])
    held = await _window(ctx, port)
    want = {"Width": 160, "Height": 120, "CustomScale": 0.02, "TwistAngle": 0, "DisplayLocked": True, "Layer": held["Layer"]}
    expect(near_point(held.pop("Center"), [200, 140, 0], 1e-6) and _same(held, want) and held["Layer"] == made["layer"], f"moved and made bigger, scale and lock kept: {held}")
    expect(near_point(moved["looking_at"], [2000, 1000], 1e-3), f"the window's middle is 2000, 1000 and it looks at {moved['looking_at']}")
    both = await look(handles=[one, two], scale="fit")
    expect(near_point(both["looking_at"], [4000, 1000], 1e-3) and both["model_window"][0] <= 1900 and both["model_window"][2] >= 6100, f"on both circles: {both['looking_at']}, {both['model_window']}")
    saved = await look(view_name="LC-CO24", scale="1:100")
    expect(near_point(saved["looking_at"], [2000, 1500], 1e-3), f"on the saved view: {saved['looking_at']}")
    turned = await look(centre=[2000, 1000], twist=30, locked=False)
    held = await _window(ctx, port)
    want |= {"CustomScale": 0.01, "TwistAngle": math.radians(30), "DisplayLocked": False}
    expect(near_point(held.pop("Center"), [200, 140, 0], 1e-6) and _same(held, want) and near_point(turned["looking_at"], [2000, 1000], 1e-3),
           f"turned 30 and unlocked: {held}, looking at {turned['looking_at']}")
    return f"moved, resized and centred on a window with its scale kept; on two objects at {both['scale']}; on a saved view at 1:100; turned 30 degrees about a point and unlocked"


@in_a_metric_drawing
async def co25_a_title_block_on_every_sheet(ctx: Context) -> str:
    await _tag_block(ctx, "LC-CO25")
    names = ["LC-CO25-A", "LC-CO25-B"]
    for name in names:
        await data(ctx, sheets.autocad_create_layout(name=name, paper_size="A3", orientation="landscape"))

    def with_margins(doc: Any) -> list[list[float]]:
        # The sheets come on a full bleed paper, where the paper's edge and the printable area are one.
        for name in names:
            doc.Layouts.Item(name).CanonicalMediaName = "ISO_A3_(420.00_x_297.00_MM)"
        return [[float(v) for v in corner] for corner in doc.Layouts.Item(names[0]).GetPaperMargins()]

    margins = await lc._by_hand(ctx, "give the sheets a paper with margins", with_margins)
    expect(min(margins[0]) > 1, f"the paper has no margins: {margins}")
    asked = {"block": "LC-CO25", "layouts": names, "corner": "top-left", "margins": [0], "scale": 0.1, "layer": "LC-TTLB"}
    first = await data(ctx, sheets.autocad_place_title_block(**asked, attributes={"ROOM": "ALL"}, per_layout_attributes={"LC-CO25-A": {"TAG": "M-101"}, "LC-CO25-B": {"TAG": "M-102"}}))
    old = {row["layout"]: row for row in first["placed"]}
    read = {}
    for name, row in old.items():
        read[name] = {str(a["tag"]): str(a["text"]) for a in await _attributes_of(row["handle"])}
    expect(read == {"LC-CO25-A": {"TAG": "M-101", "ROOM": "ALL"}, "LC-CO25-B": {"TAG": "M-102", "ROOM": "ALL"}}, f"filled in: {read}")
    paper = await data(ctx, sheets.autocad_place_title_block(**{**asked, "corner": "bottom-left", "anchor": "paper", "offset": [5, 7]}, replace_existing=True, rotation=90))
    gone = [await lc.exists(row["handle"]) for row in old.values()]
    expect(gone == [False, False] and [row["replaced"] for row in paper["placed"]] == [1, 1], f"the first ones still there: {gone}, {paper['placed']}")
    new = await props(ctx, paper["placed"][0]["handle"], "InsertionPoint", "Rotation", "XScaleFactor", "Layer")
    top = await props(ctx, paper["placed"][1]["handle"], "InsertionPoint")
    expect(near(math.degrees(new["Rotation"]), 90, 1e-6) and near(new["XScaleFactor"], 0.1, 1e-9) and new["Layer"] == "LC-TTLB"
           and near_point(new["InsertionPoint"], top["InsertionPoint"], 1e-6), f"put again: {new}, {top}")
    corner = old["LC-CO25-A"]["at"]
    want = [5 - margins[0][0], 7 - margins[0][1]]  # the sheet's 0, 0 is the corner of the printable area
    expect(corner[1] > 200 and near(corner[0], 0, 1e-3) and near_point(new["InsertionPoint"][:2], want, 1e-3),
           f"top-left at {corner}; from the paper's own corner at {new['InsertionPoint']}, not {want} (margins {margins})")
    return f"two sheets, each with its own number; put again from the paper's corner 5 and 7 in, turned and on its layer, and the first ones are gone: at {[round(v, 1) for v in new['InsertionPoint'][:2]]}"


@in_a_metric_drawing
async def co26_a_page_that_plots_a_window(ctx: Context) -> str:
    await data(ctx, sheets.autocad_create_layout(name="LC-CO26", paper_size="A3", orientation="landscape"))
    await data(ctx, sheets.autocad_page_setup(layouts=["LC-CO26"], plot_area="window", corner1=[10, 20], corner2=[210, 160], scale="1:1", plot_with_lineweights=False))

    def read(doc: Any) -> dict[str, Any]:
        page = doc.Layouts.Item("LC-CO26")
        low, high = page.GetWindowToPlot()
        return {"type": int(page.PlotType), "window": [round(float(v), 3) for v in (*low, *high)], "weights": bool(page.PlotWithLineweights), "scale": [round(float(v), 6) for v in page.GetCustomScale()]}

    held = await lc._by_hand(ctx, "read the page setup", read)
    expect(held["type"] == 4 and held["window"] == [10, 20, 210, 160] and held["weights"] is False, f"the page is {held}")
    return f"the page plots the window 10, 20 to 210, 160 without line weights (AutoCAD holds {held})"


@in_a_metric_drawing
async def co27_a_plain_table_from_a_csv(ctx: Context) -> str:
    sheet = _folder(ctx) / "lc-co27.csv"
    sheet.write_text('Tag,Flow,Note\nP-01,12.50,"Duty, standby"\nP-02,007,Büro Ø\n', encoding="utf-8-sig")
    out = await data(ctx, tables.autocad_table_from_excel(path=str(sheet), position=[1000, 5000], link=False, title="PUMPS", text_height=50, column_widths=[600, 800, 1200], layer="LC-CO27"))
    table = str(out["handle"])
    got = await lc.table_facts(ctx, table, [[0, 0], [1, 0], [1, 2], [2, 1], [2, 2], [3, 1], [3, 2]])
    where = await props(ctx, table, "InsertionPoint", "Layer", "Width")
    expect(near_point(where["InsertionPoint"], [1000, 5000, 0], 1e-6) and where["Layer"] == "LC-CO27" and near(where["Width"], 2600, 1e-3) and out["linked"] is False, f"the table is {where}, linked {out['linked']}")
    want = [(w, 50) for w in ("PUMPS", "Tag", "Note", "12.50", "Duty, standby", "007", "Büro Ø")]
    expect([(cell["text"], cell["height"]) for cell in got["cells"]] == want, f"the cells are {got}")
    return "a title, a header and two rows: 12.50 and 007 stay as typed, a comma inside quotes stays in its cell; columns 600, 800 and 1200 wide"


@in_a_metric_drawing
async def co28_only_one_insert_brought_in_step(ctx: Context) -> str:
    await _tag_block(ctx, "LC-CO28")
    handles = [str((await data(ctx, draw.autocad_insert_block(block_name="LC-CO28", position=[1000 * n, 0], scale=0.5, rotation=45, attributes={"TAG": f"V-{n}"})))["handle"]) for n in (1, 2)]
    expect(await _inserts(ctx, handles) == [([1000, 0], 45, 0.5), ([2000, 0], 45, 0.5)], "the inserts are not half size and turned 45")
    await data(ctx, blocks.autocad_sync_attributes(block="LC-CO28", handles=[handles[0]], add_attributes=[{"tag": "SIZE", "default": "DN50", "position": [0, -60]}]))
    read = [{str(a["tag"]): str(a["text"]) for a in await _attributes_of(h)} for h in handles]
    expect(read == [{"TAG": "V-1", "ROOM": "-", "SIZE": "DN50"}, {"TAG": "V-2", "ROOM": "-"}], f"they read {read}")
    return "a new tag SIZE only on the insert that was named; its own number kept, the other left alone"


@in_a_metric_drawing
async def co29_text_lined_up_and_made_plain(ctx: Context) -> str:
    note = await by_hand_mtext(ctx, "{\\fArial|b1;FIRST} LINE\\PSECOND \\H2x;LINE", [0, 1000, 0])
    await data(ctx, text_tools.autocad_text_clean(handles=[note], keep_paragraphs=False))
    words = await _words(ctx, note)
    expect("\\" not in words and "{" not in words and words.split() == ["FIRST", "LINE", "SECOND", "LINE"], f"on one line it reads {words!r}")
    circles = await drawn(ctx, *[{"type": "circle", "center": [x, y], "radius": 10} for x, y in ((0, 0), (35, 100), (70, 500))])

    async def middles() -> list[list[float]]:
        return [[round(v, 6) for v in (await props(ctx, h, "Center"))["Center"][:2]] for h in circles]

    await data(ctx, text_tools.autocad_align_text(handles=circles, mode="left", reference=200))
    expect(await middles() == [[210, 0], [210, 100], [210, 500]], "their left edges are not on 200")
    await data(ctx, text_tools.autocad_align_text(handles=circles, mode="distribute_vertical"))
    expect(await middles() == [[210, 0], [210, 250], [210, 500]], "they are not evenly spaced with the first and last staying")
    return "an mtext with its own font and size on two lines made one plain line; three objects with their left edges on 200, then evenly spaced"


@in_a_metric_drawing
async def co30_a_cloud_round_two_and_one_along_a_line(ctx: Context) -> str:
    pair = await drawn(ctx, {"type": "circle", "center": [0, 0], "radius": 100}, {"type": "circle", "center": [1000, 0], "radius": 100})
    ring = await data(ctx, annotate.autocad_add_revision_cloud(handles=pair, margin=50, arc_length=100, layer="LC-REV", color="red"))
    low = [min(p[i] for p in ring["boundary"]) for i in (0, 1)]
    high = [max(p[i] for p in ring["boundary"]) for i in (0, 1)]
    expect(near_point(low, [-150, -150], 1e-6) and near_point(high, [1150, 150], 1e-6) and 28 <= ring["arcs"] <= 36, f"round both with 50 clear: {low} to {high}, {ring['arcs']} arcs over 3200")
    got = await props(ctx, ring["handles"][0], "Layer", "Color", "Closed")
    expect(got == {"Layer": "LC-REV", "Color": 1, "Closed": True}, f"the cloud is {got}")
    line = await data(ctx, annotate.autocad_add_revision_cloud(points=[[0, 2000], [1000, 2000], [1000, 2500]], closed=False, arc_length=100))
    open_one = await props(ctx, line["handles"][0], "Coordinates", "Closed")
    along = [round(v, 6) for v in open_one["Coordinates"]]
    expect(along[:2] == [0, 2000] and along[-2:] == [1000, 2500] and open_one["Closed"] is False, f"along a line it runs {along[:2]} to {along[-2:]}, closed {open_one['Closed']}")
    return f"round two objects with 50 clear, {ring['arcs']} arcs of about 100; and an open one from the line's start to its end"


@in_a_metric_drawing
async def co31_a_gap_closed_and_a_distance(ctx: Context) -> str:
    a, b, c = await drawn(ctx, _line([0, 0], [1000, 0], "LC-CO31"), _line([1002, 0], [1002, 500]), _line([3000, 0], [4000, 0]))
    said = await do(ctx, edit2d.autocad_join_curves(handles=[a, b]))
    expect(await lc.exists(a) and await lc.exists(b), f"ends 2 apart were joined without a gap given: {str(said)[:160]}")
    out = await data(ctx, edit2d.autocad_join_curves(handles=[a, b], gap=5))
    got = await props(ctx, out["handle"], "Length", "Layer", "Coordinates")
    expect(near(got["Length"], 1000 + math.hypot(2, 500), 1e-6) and got["Layer"] == "LC-CO31" and near_point(got["Coordinates"], [0, 0, 1000, 0, 1002, 500], 1e-6), f"joined over 2: {got}")
    expect(await lc.exists(c), "a line that was not named is gone")
    far = await data(ctx, query.autocad_measure(point1=[100, 100], point2=[400, 500]))
    expect(near(far["distance"], 500, 1e-9) and near(far["dx"], 300, 1e-9) and near(far["dy"], 400, 1e-9) and near(far["angle_degrees"], math.degrees(math.atan2(4, 3)), 1e-6), f"100, 100 to 400, 500: {far}")
    return "ends 2 apart are joined only with a gap allowed, at the first one's end, on its layer; 300 by 400 measures 500 at 53.13 degrees"


@in_a_metric_drawing
async def co32_a_layer_state_that_remembers_only_colour(ctx: Context) -> str:
    for name in ("LC-CO32-A", "LC-CO32-B"):
        await data(ctx, layers.autocad_create_layer(name=name, color="red"))
    await data(ctx, layer_states.autocad_layer_states(action="save", name="LC-CO32", remembers=["color"], description="Only the colours"))

    async def held() -> list[tuple[Any, Any]]:
        return [(await lc.layer_property(ctx, n, "Color"), await lc.layer_property(ctx, n, "LayerOn")) for n in ("LC-CO32-A", "LC-CO32-B")]

    await data(ctx, layers.autocad_create_layer(name="LC-CO32-A", color="blue"))
    await data(ctx, layers.autocad_set_layer_state(name="LC-CO32-B", on=False))
    before = await held()
    await data(ctx, layer_states.autocad_layer_states(action="restore", name="LC-CO32"))
    after = await held()
    expect(before == [(5, True), (1, False)] and after == [(1, True), (1, False)], f"changed to {before}, restored to {after}: only the colour was to come back")
    said = refused(await do(ctx, layer_states.autocad_layer_states(action="save", name="LC-CO32")), "overwrite", "a second state of one name")
    await data(ctx, layer_states.autocad_layer_states(action="save", name="LC-CO32", overwrite=True))
    await data(ctx, layers.autocad_set_layer_state(name="LC-CO32-B", on=True))
    await data(ctx, layer_states.autocad_layer_states(action="restore", name="LC-CO32"))
    last = await held()
    expect(last == [(1, True), (1, False)], f"written over with everything, it restores {last}")
    return f"only the colour came back, a layer switched off stayed off; the name again refused: '{said[:90]}'; written over, on and off come back too"


@in_a_metric_drawing
async def co33_tags_numbered_filled_and_measured(ctx: Context) -> str:
    await _tag_block(ctx, "LC-CO33")
    run = str((await data(ctx, draw.autocad_draw_polyline(points=[[0, 0], [5000, 0], [5000, 5000], [0, 5000]])))["handle"])
    spots = [[200, 4900], [4900, 2500], [2000, 100]]
    handles = [str((await data(ctx, draw.autocad_insert_block(block_name="LC-CO33", position=p)))["handle"]) for p in spots]
    await data(ctx, text_tools.autocad_number_tags(handles=handles, tag="TAG", sort="path", path_handle=run, prefix="H-", suffix="A", start=5, step=5, pad=3))

    async def tags(name: str) -> list[str]:
        return [{str(a["tag"]): str(a["text"]) for a in await _attributes_of(h)}[name] for h in handles]

    expect(await tags("TAG") == ["H-015A", "H-010A", "H-005A"], "they are not numbered in the order the run passes them")
    rows = _folder(ctx) / "lc-co33.csv"
    rows.write_text("TAG;ROOM\nH-005A;LOBBY\nH-015A;Büro\nH-999A;NOWHERE\n", encoding="utf-8")
    out = await data(ctx, text_tools.autocad_set_attributes(block_name="LC-CO33", csv_path=str(rows), key="TAG"))
    expect(await tags("ROOM") == ["Büro", "-", "LOBBY"] and "H-999A" in str(out["unmatched_rows"]), f"filled from a file with semicolons, not matched {out['unmatched_rows']}")
    label = await data(ctx, geometry_tools.autocad_add_field_label(handles=[run], block_handle=handles[1], tag="ROOM", prefix="L=", suffix=" m", factor=0.001, precision=1))
    expect((await tags("ROOM"))[1] == "L=15.0 m", f"the length in the tag reads {(await tags('ROOM'))[1]!r}, told {label}")
    return "numbered H-005A on by the run they stand along; rooms from a file with semicolons, the row without a block named; the run's length in a tag, 15.0 m"


@in_a_metric_drawing
async def co34_a_linetype_and_a_link_to_a_sheet(ctx: Context) -> str:
    folder = _folder(ctx)
    out = await data(ctx, patterns.autocad_create_linetype(name="LC-CO34", dashes=[12, -3, 0, -3], description="Dash dot, live check", folder=str(folder)))
    written = (folder / "LC-CO34.lin").read_text(encoding="utf-8", errors="replace")
    expect("A,12,-3,0,-3" in written.replace(".0", "") and "Dash dot, live check" in written and out["loaded"] is True, f"the file reads {written!r}, loaded {out['loaded']}")
    line = str((await data(ctx, draw.autocad_draw_line(start=[0, 0], end=[1000, 0], linetype="LC-CO34")))["handle"])
    expect(str((await props(ctx, line, "Linetype"))["Linetype"]).upper() == "LC-CO34", "the line does not carry the new linetype")
    await data(ctx, sheets.autocad_create_layout(name="LC-CO34-S", paper_size="A3"))
    await data(ctx, hyperlinks.autocad_hyperlinks(handles=[line], url="", location="LC-CO34-S", description="To the sheet"))

    def read(doc: Any) -> list[str]:
        link = doc.HandleToObject(line).Hyperlinks.Item(0)
        return [str(link.URL), str(link.URLNamedLocation), str(link.URLDescription)]

    link = await lc._by_hand(ctx, "read the link", read)
    expect(link == ["", "LC-CO34-S", "To the sheet"], f"the link is {link}")
    return "a dash-dot linetype written to a folder of its own, loaded and on a line; the line's link opens the sheet LC-CO34-S"


def pdf_lines(path: Path) -> int:
    """How many lines a PDF of plain lines from AutoCAD's own plotter holds, over all its pages."""
    if not path.exists():
        raise lc.Failed(f"there is no PDF at {path.name}")
    found = 0
    for packed in re.findall(rb"stream\r?\n(.*?)\r?\nendstream", path.read_bytes(), re.S):
        try:
            found += len(re.findall(rb"\bl\s+S\b", zlib.decompress(packed)))
        except zlib.error:
            continue
    return found


@closes_what_it_opens
async def co40_a_pdf_of_the_extents_holds_what_was_drawn_last(ctx: Context) -> str:
    await lc.fresh(ctx, "lc-co40.dwg")
    folder = _folder(ctx)
    await data(ctx, sheets.autocad_create_layout(name="LC-CO40", paper_size="A3", orientation="landscape"))
    await data(ctx, sheets.autocad_page_setup(layouts=["LC-CO40"], plot_area="extents", scale="fit"))
    got: dict[str, list[int]] = {"published": [], "exported": [], "exported, set to extents": []}
    for n in (1, 2, 3):
        for space in ("paper", "model"):
            await data(ctx, draw.autocad_draw_line(start=[n * 1000, n * 700], end=[n * 1000 + 100, n * 700 + 50], space=space))
        await data(ctx, document.autocad_save_drawing())
        pdf = folder / f"lc-co40-sheet-{n}.pdf"
        await data(ctx, publish.autocad_publish_pdf(path=str(pdf), layouts=["LC-CO40"]))
        got["published"].append(pdf_lines(pdf))

    def model_in_front(doc: Any) -> None:
        doc.ActiveLayout = doc.Layouts.Item("Model")

    def model_set_to_extents(doc: Any) -> None:
        doc.Layouts.Item("Model").PlotType = 1

    await lc._by_hand(ctx, "put model space in front", model_in_front)
    for n in (4, 5, 6, 7):
        if n == 6:
            await lc._by_hand(ctx, "set model space to plot its extents", model_set_to_extents)
        await data(ctx, draw.autocad_draw_line(start=[n * 1000, n * 700], end=[n * 1000 + 100, n * 700 + 50]))
        pdf = folder / f"lc-co40-model-{n}.pdf"
        await data(ctx, document.autocad_export(path=str(pdf)))
        got["exported" if n < 6 else "exported, set to extents"].append(pdf_lines(pdf))
    want = {"published": [1, 2, 3], "exported": [4, 5], "exported, set to extents": [6, 7]}
    expect(got == want, f"lines in the PDFs: {got}, not {want}")
    await data(ctx, document.autocad_save_drawing())
    both = await data(ctx, publish.autocad_publish_pdf(path=str(folder / "lc-co40-both.pdf"), include_model=True))
    expect("autocad_export" in str(both.get("note")), f"published with model space on its extents, the answer does not say what can be missing: {both.get('note')}")
    return ("a sheet in front, published after each of three lines, and model space, exported after each of four more: every PDF holds every line drawn so far; "
            "with model space published too, the answer says its page can lack what was drawn last")


@in_a_metric_drawing
async def co35_a_drawing_set_up(ctx: Context) -> str:
    asked = {"scale": "1:50", "ltscale_from_scale": False, "paper_text_height": 2.5, "linear_format": "decimal", "linear_precision": 1, "angle_format": "dms",
             "angle_precision": 2, "point_style": "circle_x", "point_size": 30, "psltscale": False, "msltscale": False, "associative_dimensions": True,
             "lineweight_display": True, "limits": [[0, 0], [42000, 29700]], "mirror_text": True}
    names = ("DIMSCALE", "LTSCALE", "TEXTSIZE", "LUNITS", "LUPREC", "AUNITS", "AUPREC", "PDMODE", "PDSIZE", "PSLTSCALE", "MSLTSCALE", "LWDISPLAY", "MIRRTEXT", "DIMASSOC")

    async def held() -> list[float]:
        return [float(await lc.by_hand_read(ctx, name)) for name in names]

    before = await held()
    await data(ctx, settings.autocad_drawing_setup(**asked, dry_run=True))
    same = await held()
    expect(same == before, f"a dry run changed {[n for n, a, b in zip(names, before, same, strict=True) if a != b]}")
    await data(ctx, settings.autocad_drawing_setup(**asked))
    got = dict(zip(names, await held(), strict=True))
    want = {"DIMSCALE": 50, "LTSCALE": before[1], "TEXTSIZE": 125, "LUNITS": 2, "LUPREC": 1, "AUNITS": 1, "AUPREC": 2, "PDMODE": 35, "PDSIZE": 30, "PSLTSCALE": 0, "MSLTSCALE": 0,
            "LWDISPLAY": 1, "MIRRTEXT": 1, "DIMASSOC": 2}
    expect(got == want, f"the drawing holds {got}, not {want}")
    corner = await lc.by_hand_read(ctx, "LIMMAX")
    expect(near_point(corner[:2], [42000, 29700], 1e-6), f"the limits end at {corner}")
    return "a dry run changed nothing; then scale 50, text 125, one decimal, degrees-minutes-seconds, the point style, the linetype switches and the limits, and LTSCALE left alone as asked"


@in_a_metric_drawing
async def co36_lofts_along_a_path_and_by_guides(ctx: Context) -> str:
    low, high, one, two, a, b = await drawn(
        ctx, {"type": "circle", "center": [0, 0], "radius": 100}, {"type": "circle", "center": [0, 0], "radius": 100}, {"type": "circle", "center": [5000, 0], "radius": 100},
        {"type": "circle", "center": [5000, 0], "radius": 100}, _line([0, 0], [1, 0]), _line([0, 0], [1, 0]))
    for handle in (high, two):
        await data(ctx, modify.autocad_move_entities(handles=[handle], displacement=[0, 0, 500]))
    path = str((await data(ctx, solids.autocad_draw_3d_path(points=[[0, 0, 0], [0, 0, 500]])))["handle"])
    along = await data(ctx, solid_edits.autocad_loft(sections=[low, high], path=path))
    volume = await _volume(ctx, along["handle"])
    expect(near(volume, math.pi * 100**2 * 500, 200), f"two circles of 100 along 500: {volume}")
    # Two guides that bow out to 150 halfway: the shape must be fatter than the straight one.
    guides = []
    for side in (1, -1):
        guides.append(str((await data(ctx, drafting.autocad_draw_spline(points=[[5000 + side * 100, 0, 0], [5000 + side * 150, 0, 250], [5000 + side * 100, 0, 500]])))["handle"]))
    bowed = await data(ctx, solid_edits.autocad_loft(sections=[one, two], guides=guides))
    fat = await _volume(ctx, bowed["handle"])
    expect(fat > volume * 1.15, f"with two guides bowing out it holds {fat}, straight it is {volume}")
    return f"a straight loft along a path holds {volume:.0f}; with guides that bow out by half {fat:.0f}"


@in_a_metric_drawing
async def co37_meshes_with_their_own_faces(ctx: Context) -> str:
    six = await data(ctx, surfaces.autocad_add_mesh(shape="pyramid", base=[0, 0], radius=100, height=300, sides=6))
    base = 6 * 0.5 * 100**2 * math.sin(math.radians(60))
    expect(near(six["volume"], base * 300 / 3, 1) and six["watertight"] is True, f"a pyramid of six sides: {six['volume']}, not {base * 100}")
    cut = await data(ctx, surfaces.autocad_add_mesh(shape="pyramid", base=[1000, 0], radius=100, height=300, sides=4, top_radius=50))
    want = 300 / 3 * (20000 + 5000 + math.sqrt(20000 * 5000))
    expect(near(cut["volume"], want, 1), f"a pyramid cut off at half: {cut['volume']}, not {want}")
    ring = await data(ctx, surfaces.autocad_add_mesh(shape="torus", base=[2000, 0], radius=500, tube_radius=100, divisions=48))
    whole = 2 * math.pi**2 * 500 * 100**2
    expect(0.9 * whole < ring["volume"] < whole and ring["watertight"] is True, f"a ring of flat faces: {ring['volume']} against {whole}")
    kinds = [str((await props(ctx, m["handle"], "ObjectName"))["ObjectName"]) for m in (six, cut, ring)]
    expect(kinds == ["AcDbSubDMesh"] * 3, f"they are {kinds}")
    return f"a pyramid of six sides, one cut off at half its size, both to the volume worked out by hand; a ring with {ring['faces']} flat faces holds a little less than a round one"


@in_a_metric_drawing
async def co38_views_laid_out_the_european_way(ctx: Context) -> str:
    slab = await _box(ctx, (1000, 600, 400), [0, 0, 0])
    spots = {}
    for way, at in (("first", 5000), ("third", 15000)):
        out = await data(ctx, sections.autocad_flatten_views(handles=[slab], insert_at=[at, 0], projection=way, gap=300, name=f"LC-CO38-{way}", views=["front", "top", "right"]))
        boxes = {v["view"]: [v["box"][0] - at, v["box"][1], v["box"][2] - at, v["box"][3]] for v in out["views"]}
        spots[way] = {k: [round(x) for x in box] for k, box in boxes.items()}
    want = {"first": {"front": [0, 0, 1000, 400], "top": [0, -900, 1000, -300], "right": [-900, 0, -300, 400]},
            "third": {"front": [0, 0, 1000, 400], "top": [0, 700, 1000, 1300], "right": [1300, 0, 1900, 400]}}
    expect(spots == want, f"the views are at {spots}")
    return "first angle puts the plan below and the right side on the left, third angle above and on the right, 300 apart"


@in_a_metric_drawing
async def co39_a_set_copied_from_a_sheet(ctx: Context) -> str:
    parts = await drawn(ctx, {"type": "circle", "center": [0, 0], "radius": 20})
    await data(ctx, blocks.autocad_make_block(name="LC-TB", handles=parts, base_point=[0, 0], attributes=[
        {"tag": t, "default": "-", "position": [0, 10 * n], "height": 3} for n, t in enumerate(("NO", "NAME", "SCALE", "REV"))]))
    await data(ctx, sheets.autocad_create_layout(name="LC-CO39-T", paper_size="A3", orientation="landscape"))
    await data(ctx, sheets.autocad_place_title_block(block="LC-TB", layouts=["LC-CO39-T"]))
    out = await data(ctx, sheet_set.autocad_sheet_set(
        sheets=[{"number": "M-1", "title": "PLAN", "scale": "1:50", "corner1": [0, 0], "corner2": [4000, 3000]}, {"number": "M-2", "title": "COVER"}],
        template_layout="LC-CO39-T", title_block="LC-TB", number_tag="NO", title_tag="NAME", attributes={"REV": "P01"}, viewport_layer="LC-VP", locked=False, annotation_scale="none"))
    expect(out["complete"] is True and [row["number"] for row in out["sheets"]] == ["M-1", "M-2"], f"the set is not whole: {str(out)[:900]}")
    read = {}
    for row in out["sheets"]:
        read[row["number"]] = {str(a["tag"]): str(a["text"]) for a in await _attributes_of(row["title_block"])}
    expect(read == {"M-1": {"NO": "M-1", "NAME": "PLAN", "SCALE": "1:50", "REV": "P01"}, "M-2": {"NO": "M-2", "NAME": "COVER", "SCALE": read["M-2"]["SCALE"], "REV": "P01"}}, f"filled in: {read}")
    port = await props(ctx, out["sheets"][0]["viewport"], "CustomScale", "DisplayLocked", "Layer")
    expect(near(port["CustomScale"], 0.02, 1e-9) and port["DisplayLocked"] is False and port["Layer"] == "LC-VP" and out["sheets"][1]["viewport"] is None, f"the viewport is {port}")
    expect(await lc.tabs(ctx) == ["Layout1", "Layout2", "LC-CO39-T", "M-1", "M-2"], f"the tabs are {await lc.tabs(ctx)}")
    return f"two sheets copied from one, their own title blocks filled by other tags than the usual ones; the viewport at 1:50, unlocked, on its layer; the cover without one (scale tag {read['M-2']['SCALE']!r})"


CHECKS: tuple[Check, ...] = (
    Check("CN1", "CN", "a turned ellipse", cn1_a_turned_ellipse),
    Check("CN2", "CN", "a point in world and in the UCS", cn2_a_point_in_world_and_in_the_ucs),
    Check("CN3", "CN", "offset goes to the side it says", cn3_offset_goes_to_the_side_it_says),
    Check("CN4", "CN", "scale about a point", cn4_scale_about_a_point),
    Check("CN5", "CN", "a whole run is found", cn5_a_whole_run_is_found),
    Check("CN6", "CN", "a length label follows", cn6_a_length_label_follows),
    Check("CN7", "CN", "a note in a block of text", cn7_a_note_in_a_block_of_text),
    Check("CN8", "CN", "the styles as the drawing has them", cn8_the_styles_as_the_drawing_has_them),
    Check("CN9", "CN", "tags are numbered in order", cn9_tags_are_numbered_in_order),
    Check("CN10", "CN", "pasted formatting goes, the words stay", cn10_pasted_formatting_goes_the_words_stay),
    Check("CN11", "CN", "blocks from a schedule", cn11_blocks_from_a_schedule),
    Check("CN12", "CN", "the sheets in tab order", cn12_the_sheets_in_tab_order),
    Check("CN13", "CN", "sheets put in order and renamed", cn13_sheets_put_in_order_and_renamed),
    Check("CN14", "CN", "an audit leaves a sound drawing alone", cn14_an_audit_leaves_a_sound_drawing_alone, _ADMIN),
    Check("CN15", "CN", "the open drawings", cn15_the_open_drawings),
    Check("CN16", "CN", "a note is kept and forgotten", cn16_a_note_is_kept_and_forgotten),
    Check("CN17", "CN", "a regen is one undo step", cn17_a_regen_is_one_undo_step),
    Check("CO1", "CO", "a ring a quarter and a grid", co1_a_ring_a_quarter_and_a_grid),
    Check("CO2", "CO", "a row of copies a move and a stretch", co2_a_row_of_copies_a_move_and_a_stretch),
    Check("CO3", "CO", "blocks along a run", co3_blocks_along_a_run),
    Check("CO4", "CO", "divide and measure with a block", co4_divide_and_measure_with_a_block),
    Check("CO5", "CO", "one corner an angle and the side to keep", co5_one_corner_an_angle_and_the_side_to_keep),
    Check("CO6", "CO", "a wide line and a curve with its directions", co6_a_wide_line_and_a_curve_with_its_directions),
    Check("CO7", "CO", "change size words and a locked object", co7_change_size_words_and_a_locked_object),
    Check("CO8", "CO", "dimensions in steps", co8_dimensions_in_steps),
    Check("CO9", "CO", "tidy only what is asked", co9_tidy_only_what_is_asked),
    Check("CO10", "CO", "double lines in every way", co10_double_lines_in_every_way),
    Check("CO11", "CO", "an import put on layers by rules", co11_an_import_put_on_layers_by_rules),
    Check("CO12", "CO", "a layer with weight made current", co12_a_layer_with_weight_made_current),
    Check("CO13", "CO", "points through a turned ucs", co13_points_through_a_turned_ucs),
    Check("CO14", "CO", "leg lengths split at branches", co14_leg_lengths_split_at_branches),
    Check("CO15", "CO", "replace by pattern and case", co15_replace_by_pattern_and_case),
    Check("CO16", "CO", "a ring a coil and a closed route", co16_a_ring_a_coil_and_a_closed_route),
    Check("CO17", "CO", "walls grown outside", co17_walls_grown_outside),
    Check("CO18", "CO", "an uneven chamfer on one edge", co18_an_uneven_chamfer_on_one_edge),
    Check("CO19", "CO", "which way a taper leans", co19_which_way_a_taper_leans),
    Check("CO20", "CO", "a straight and a bent transition", co20_a_straight_and_a_bent_transition),
    Check("CO21", "CO", "walls round a room", co21_walls_round_a_room),
    Check("CO22", "CO", "a section that looks the way it is told", co22_a_section_that_looks_the_way_it_is_told),
    Check("CO23", "CO", "a view from a direction", co23_a_view_from_a_direction),
    Check("CO24", "CO", "a viewport changed in every way", co24_a_viewport_changed_in_every_way),
    Check("CO25", "CO", "a title block on every sheet", co25_a_title_block_on_every_sheet),
    Check("CO26", "CO", "a page that plots a window", co26_a_page_that_plots_a_window),
    Check("CO27", "CO", "a plain table from a csv", co27_a_plain_table_from_a_csv),
    Check("CO28", "CO", "only one insert brought in step", co28_only_one_insert_brought_in_step),
    Check("CO29", "CO", "text lined up and made plain", co29_text_lined_up_and_made_plain),
    Check("CO30", "CO", "a cloud round two and one along a line", co30_a_cloud_round_two_and_one_along_a_line),
    Check("CO31", "CO", "a gap closed and a distance", co31_a_gap_closed_and_a_distance),
    Check("CO32", "CO", "a layer state that remembers only colour", co32_a_layer_state_that_remembers_only_colour),
    Check("CO33", "CO", "tags numbered filled and measured", co33_tags_numbered_filled_and_measured),
    Check("CO34", "CO", "a linetype and a link to a sheet", co34_a_linetype_and_a_link_to_a_sheet),
    Check("CO35", "CO", "a drawing set up", co35_a_drawing_set_up),
    Check("CO36", "CO", "lofts along a path and by guides", co36_lofts_along_a_path_and_by_guides),
    Check("CO37", "CO", "meshes with their own faces", co37_meshes_with_their_own_faces),
    Check("CO38", "CO", "views laid out the european way", co38_views_laid_out_the_european_way),
    Check("CO39", "CO", "a set copied from a sheet", co39_a_set_copied_from_a_sheet),
    Check("CO40", "CO", "a pdf of the extents holds what was drawn last", co40_a_pdf_of_the_extents_holds_what_was_drawn_last),
)

BY_EYE: dict[str, str] = {}
