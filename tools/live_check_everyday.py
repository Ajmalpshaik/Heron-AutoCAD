"""Live checks for group CN: the everyday tools that had no row at all.

Run by ``live_check.py``; see ``live_common.py`` for the rules every check keeps.

Each row works in a metric drawing of its own and reads the objects back from AutoCAD
itself: centres, radii, words, tab order. A tool's own answer is only compared with that.
"""

from __future__ import annotations

import math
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
    blocks,
    document,
    draw,
    drawing_tools,
    geometry_tools,
    layers,
    modify,
    project_notes,
    text_tools,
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
)

BY_EYE: dict[str, str] = {}
