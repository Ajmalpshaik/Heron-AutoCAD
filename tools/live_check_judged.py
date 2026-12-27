"""Live rows once left to an eye, whose judgement is really a piece of geometry that can be measured.

A dimension's line position, a tread's rise and going, a flange thickness, an area or a volume, a taper's end size,
a viewport's twist, a page setup read back. Each row says in its evidence what was not looked at. The expected
numbers are worked out here from the row, never taken from what a tool answers.

The few things no tool reads are functions here (``_sheet_objects`` ...), so a test can stand in for them.
"""

from __future__ import annotations

import math
import re
from collections.abc import Awaitable, Callable
from functools import wraps
from pathlib import Path
from typing import Any

import live_common as lc
from live_check_early import _pdf_sheets, closes_what_it_opens
from live_common import (
    Check,
    Context,
    expect,
    first_line,
    near,
    near_point,
    parse,
    refusal,
)

from autocad_mcp.core.answers import body
from autocad_mcp.tools import (
    annotate,
    batch,
    blocks,
    coordinates,
    dimensions,
    document,
    draw,
    geometry_tools,
    layers,
    materials,
    patterns,
    publish,
    query,
    sections,
    settings,
    shapes,
    sheets,
    solids,
    standards,
    views,
)

Row = Callable[[Context], Awaitable[str]]


def _at(o: tuple[float, float], x: float, y: float, z: float | None = None) -> list[float]:
    return [o[0] + x, o[1] + y] if z is None else [o[0] + x, o[1] + y, z]


def _folder(ctx: Context) -> Path:
    """The runner's own folder, made as ``lc.fresh`` makes it when no row has needed it yet."""
    import tempfile

    if ctx.folder is None:
        ctx.folder = Path(tempfile.mkdtemp(prefix="heron-live-check-"))
    return ctx.folder


def back_to_model(row: Row) -> Row:
    """A row that goes to a sheet leaves the Model tab in front, however far it came."""

    @wraps(row)
    async def run(ctx: Context) -> str:
        try:
            return await row(ctx)
        finally:
            await lc.by_hand_variable(ctx, "CTAB", "Model")

    return run


async def _entity(handle: str) -> dict[str, Any]:
    return parse(await query.autocad_get_entity(handle=handle))


def _box(info: dict[str, Any]) -> tuple[float, float, float, float]:
    box = info.get("bounding_box") or {}
    expect(box.get("min") and box.get("max"), f"no extents came back for {info.get('handle')}")
    return box["min"][0], box["min"][1], box["max"][0], box["max"][1]


def _size(info: dict[str, Any]) -> tuple[float, float]:
    x1, y1, x2, y2 = _box(info)
    return x2 - x1, y2 - y1


# --- what no tool reads ------------------------------------------------------------------------


async def _sheet_objects(ctx: Context, sheet: str) -> list[dict[str, Any]]:
    """Every object on a sheet except its own main viewport (the first), read from AutoCAD itself."""

    def read(doc: Any) -> list[dict[str, Any]]:
        block, rows = doc.Layouts.Item(sheet).Block, []
        for i in range(int(block.Count)):
            one = block.Item(i)
            if i == 0 and str(one.ObjectName) == "AcDbViewport":
                continue
            low, high = one.GetBoundingBox()
            rows.append({"type": str(one.ObjectName), "layer": str(one.Layer), "handle": str(one.Handle),
                         "box": [round(float(v), 3) for v in (low[0], low[1], high[0], high[1])]})
        return rows

    return await lc._by_hand(ctx, "read what is on a sheet", read)


async def _on_paper(ctx: Context, sheet: str, viewport: str, points: list[list[float]]) -> dict[str, Any]:
    """Where world points land on the paper through a viewport, by AutoCAD's own coordinate translation.

    The runner goes into the viewport, as a double-click does, translates world > view > paper, reads
    CANNOSCALE there and comes out again. {"paper": [[x, y]], "cannoscale": str}.
    """

    def look(doc: Any) -> dict[str, Any]:
        from autocad_mcp.core.variants import apoint, set_variable

        set_variable(doc, "CTAB", sheet)
        port = doc.HandleToObject(viewport)
        port.Display(True)
        doc.MSpace = True
        try:
            doc.ActivePViewport = port
            found = []
            for point in points:
                view = doc.Utility.TranslateCoordinates(apoint(point[0], point[1], 0.0), 0, 2, False)  # world > DCS
                paper = doc.Utility.TranslateCoordinates(apoint(*view), 2, 3, False)  # DCS > paper DCS
                found.append([float(paper[0]), float(paper[1])])
            return {"paper": found, "cannoscale": str(doc.GetVariable("CANNOSCALE"))}
        finally:
            doc.MSpace = False

    return await lc._by_hand(ctx, "look into a viewport", look)


async def _media(ctx: Context, sheet: str) -> list[str]:
    """The sheet sizes the sheet's plotter offers, by their canonical names."""
    return await lc._by_hand(ctx, "list the plotter's sheet sizes",
                             lambda doc: [str(n) for n in doc.Layouts.Item(sheet).GetCanonicalMediaNames()])


async def _style_tables(ctx: Context) -> list[str]:
    return await lc._by_hand(ctx, "list the plot style tables",
                             lambda doc: [str(n) for n in doc.Layouts.Item("Model").GetPlotStyleTableNames()])


async def _paper_limits(ctx: Context, sheet: str) -> dict[str, list[float]]:
    """A sheet's paper and margins in millimetres, as AutoCAD gives them: {"paper": [w, h], "low": [], "high": []}."""

    def read(doc: Any) -> dict[str, list[float]]:
        layout = doc.Layouts.Item(sheet)
        size = [float(v) for v in layout.GetPaperSize()]
        low, high = layout.GetPaperMargins()
        return {"paper": size, "low": [float(v) for v in low], "high": [float(v) for v in high]}

    return await lc._by_hand(ctx, "read the paper's size", read)


async def _mleader_styles(ctx: Context) -> list[str]:
    def read(doc: Any) -> list[str]:
        found = doc.Dictionaries.Item("ACAD_MLEADERSTYLE")
        return [str(found.GetName(found.Item(i))) for i in range(int(found.Count))]

    return await lc._by_hand(ctx, "list the multileader styles", read)


async def _block_lines(ctx: Context, block: str) -> list[dict[str, str]]:
    """The layer and linetype of every part of a block."""

    def read(doc: Any) -> list[dict[str, str]]:
        parts = doc.Blocks.Item(block)
        return [{"layer": str(parts.Item(i).Layer), "linetype": str(parts.Item(i).Linetype)} for i in range(int(parts.Count))]

    return await lc._by_hand(ctx, "read a block's lines", read)


async def _drop_sheets(ctx: Context, names: list[str]) -> None:
    """Delete the template's empty sheets from one of the runner's own drawings, as a right-click on the tab does."""

    def drop(doc: Any) -> None:
        had = [str(doc.Layouts.Item(i).Name) for i in range(int(doc.Layouts.Count))]
        for name in names:
            if name in had:
                doc.Layouts.Item(name).Delete()

    await lc._by_hand(ctx, "delete the template's sheets", drop)


# --- shapes -----------------------------------------------------------------------------------


async def _shape(shape: str, values: dict[str, Any], layer: str) -> list[dict[str, Any]]:
    """Draw a shape and read every object of it back from the drawing."""
    out = parse(await shapes.autocad_make_shape(shape=shape, settings=values, layer=layer))
    expect(not out.get("failed"), f"{shape}: some of it failed: {out.get('failed')}")
    return [await _entity(h) for h in out.get("handles") or []]


def _polylines(found: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [f for f in found if f.get("type") == "polyline"]


async def e5_a_stair_climbs_what_it_says(ctx: Context) -> str:
    o = lc.origin("E5")
    base = {"risers": 14, "rise": 175, "going": 280, "width": 1200}
    section = _polylines(await _shape("stair", {**base, "view": "section", "origin": _at(o, 0, 0)}, "LC-E5"))
    expect(len(section) == 1, f"the section has {len(section)} step profiles, not 1")
    width, height = _size(section[0])
    expect(near(width, 14 * 280, 1e-6) and near(height, 14 * 175, 1e-6), f"the section is {width} x {height}, not 3920 x 2450")
    points = section[0].get("vertices") or []
    steps = [(round(b[0] - a[0], 6), round(b[1] - a[1], 6)) for a, b in zip(points, points[1:], strict=False)]
    expect(steps == [(0.0, 175.0), (280.0, 0.0)] * 14, f"the profile is not 14 risers of 175 and goings of 280: {steps[:6]}")
    plan = await _shape("stair", {**base, "view": "plan", "origin": _at(o, 0, 5000)}, "LC-E5")
    outline = _polylines(plan)
    expect(len(outline) == 1, f"the plan has {len(outline)} outlines")
    width, height = _size(outline[0])
    expect(near(width, 3920, 1e-6) and near(height, 1200, 1e-6), f"the plan is {width} x {height}, not 3920 x 1200")
    treads = sorted(round(f["start"][0] - o[0], 6) for f in plan if f.get("type") == "line"
                    and near(f["start"][0], f["end"][0], 1e-6) and near(abs(f["end"][1] - f["start"][1]), 1200, 1e-6))
    expect(treads == [280.0 * i for i in range(1, 14)], f"the plan's tread lines are at {treads}, not 13 at 280 apart")
    return ("section 3920 x 2450, its profile 14 x (175 up, 280 along); plan 3920 x 1200 with 13 tread lines at 280. "
            "Read from the drawing; the picture was not looked at")


def _square_corners(points: list[list[float]], what: str) -> None:
    for a, b in zip(points, points[1:] + points[:1], strict=True):
        expect(near(a[0], b[0], 1e-6) or near(a[1], b[1], 1e-6), f"{what}: the edge {a} to {b} is not square to the others")


async def e6_steel_outlines_have_their_depth_and_width(ctx: Context) -> str:
    o = lc.origin("E6")
    # (profile, depth, width, web, flange, area) - the areas are the outline's own rectangles added up.
    cases = [("i", 300, 150, 10, 15, 2 * 150 * 15 + 270 * 10), ("c", 200, 75, 8, 12, 2 * 75 * 12 + 176 * 8),
             ("l", 100, 75, 10, 10, 75 * 10 + 90 * 10), ("t", 150, 100, 8, 12, 100 * 12 + 138 * 8)]
    said = []
    for index, (profile, depth, width, web, flange, area) in enumerate(cases):
        values = {"profile": profile, "depth": depth, "width": width, "web": web, "flange_thickness": flange,
                  "origin": _at(o, 600 * index, 0)}
        found = _polylines(await _shape("steel_section", values, "LC-E6"))
        expect(len(found) == 1, f"{profile}: {len(found)} outlines, not 1")
        got_w, got_d = _size(found[0])
        expect(near(got_w, width, 1e-6) and near(got_d, depth, 1e-6), f"{profile}: {got_d} deep x {got_w} wide, not {depth} x {width}")
        _square_corners(found[0].get("vertices") or [], profile)
        expect(near(found[0].get("area"), area, 1e-3), f"{profile}: area {found[0].get('area')}, not {area} (web {web}, flange {flange})")
        said.append(f"{profile} {depth}x{width}")
    tube = _polylines(await _shape("steel_section", {"profile": "shs", "depth": 100, "width": 100, "web": 5,
                                                      "origin": _at(o, 2400, 0)}, "LC-E6"))
    sizes = sorted(_size(t)[0] for t in tube)
    expect(len(tube) == 2 and near(sizes[0], 90, 1e-6) and near(sizes[1], 100, 1e-6), f"shs: the squares are {sizes}, not 90 and 100")
    for one in tube:
        _square_corners(one.get("vertices") or [], "shs")
    rings = await _shape("steel_section", {"profile": "chs", "depth": 114.3, "width": 114.3, "web": 5,
                                           "origin": _at(o, 3000, 0)}, "LC-E6")
    radii = sorted(float(r.get("radius") or 0) for r in rings)
    expect(len(radii) == 2 and near(radii[0], 52.15, 1e-6) and near(radii[1], 57.15, 1e-6), f"chs: the radii are {radii}, not 52.15 and 57.15")
    return (f"{', '.join(said)}: size, area (so web and flange) and square edges measured; shs 100 with 5 wall; "
            "chs radii 57.15 / 52.15. The picture was not looked at")


async def e8_a_scale_bar_reads_in_real_lengths(ctx: Context) -> str:
    o = lc.origin("E8")
    found = await _shape("scale_bar", {"scale": "1:50", "length": 100, "origin": _at(o, 0, 0)}, "LC-E8")
    boxes = [_box(f) for f in _polylines(found)]
    expect(len(boxes) == 5, f"the bar has {len(boxes)} divisions, not 5")
    run = max(b[2] for b in boxes) - min(b[0] for b in boxes)
    expect(near(run, 100, 1e-6), f"the bar is {run} long, not 100")
    words = [str(f.get("text")) for f in found if f.get("type") == "text"]
    labels = [w for w in words if not w.upper().startswith("SCALE")]
    expect(labels == ["0", "1000", "2000", "3000", "4000", "5000"], f"the labels read {labels}, not 0 to 5000")
    expect("SCALE 1:50" in words, f"no 'SCALE 1:50' among {words}")
    return "bar 100 long in 5 divisions; labels 0, 1000 ... 5000 and 'SCALE 1:50'. How it looks was not looked at"


async def ai14_filled_marks_fill_inside_their_outlines(ctx: Context) -> str:
    o = lc.origin("AI14")
    # (shape, settings, how many fills, each fill's area, its outline's area)
    cases = [
        ("section_mark", {"length": 3000}, 2, 180 * 108 / 2, 180 * 108 / 2),  # mark 360, head 180, wings 54
        ("north_arrow", {"size": 1000}, 1, 360 * 1000 / 4, 360 * 1000 / 2),  # half of the kite
        ("scale_bar", {"scale": "1:50", "length": 100}, 3, 20 * 6, 20 * 6),  # 5 divisions 20 x 6
        ("level_mark", {"level": "+100", "size": 200}, 1, 200 * 200 / 2, 200 * 200 / 2),
    ]
    said = []
    for index, (shape, values, count, area, outline_area) in enumerate(cases):
        found = await _shape(shape, {**values, "filled": True, "origin": _at(o, 0, 3000 * index)}, "LC-AI14")
        fills = [f for f in found if f.get("type") == "hatch"]
        expect(len(fills) == count, f"{shape}: {len(fills)} solid fills, not {count}")
        outlines = _polylines(found)
        for one in fills:
            expect(near(one.get("area"), area, 1e-2), f"{shape}: a fill's area is {one.get('area')}, not {area}")
            x1, y1, x2, y2 = _box(one)
            inside = [p for p in outlines if near(p.get("area"), outline_area, 1e-2)
                      and x1 >= _box(p)[0] - 1e-6 and y1 >= _box(p)[1] - 1e-6 and x2 <= _box(p)[2] + 1e-6 and y2 <= _box(p)[3] + 1e-6]
            expect(inside, f"{shape}: a fill at {[x1, y1, x2, y2]} is not inside an outline of area {outline_area}")
        said.append(f"{shape} {count} x {area:g}")
    return f"fills, each within its outline: {'; '.join(said)}. How it looks was not looked at"


# --- dimensions, leaders, tables, clouds -------------------------------------------------------


async def e12_a_baseline_set_steps_clear(ctx: Context) -> str:
    o = lc.origin("E12")
    points = [_at(o, x, 0) for x in (0, 3000, 7500, 12000)]
    out = parse(await dimensions.autocad_dimension_run(points=points, mode="baseline", offset=-500, layer="LC-E12"))
    handles = out.get("handles") or []
    expect(len(handles) == 3 and not out.get("failed"), f"it made {len(handles)} dimensions, not 3: {out.get('failed')}")
    facts = [await lc.read_props(h, ["Measurement", "TextPosition"]) for h in handles]
    lengths = [f.get("Measurement") for f in facts]
    expect(all(near(got, want, 1e-6) for got, want in zip(lengths, (3000, 7500, 12000), strict=True)),
           f"they measure {lengths}, not 3000, 7500, 12000 from the first point")
    heights = [(f.get("TextPosition") or [0, 0])[1] for f in facts]
    steps = [heights[i] - heights[i + 1] for i in range(2)]
    expect(all(near(s, 500, 0.01) for s in steps), f"the lines step {steps}, not 500 each, away from the run")
    middles = [(f.get("TextPosition") or [0, 0])[0] - o[0] for f in facts]
    expect(all(near(got, want, 1e-3) for got, want in zip(middles, (1500, 3750, 6000), strict=True)),
           f"their texts are over {middles}, not the middle of each span from the first point")
    return "3 dimensions from the first point: 3000, 7500, 12000; each line 500 further out than the last (by text position)"


async def e14_an_aligned_run_measures_true_length(ctx: Context) -> str:
    o = lc.origin("E14")
    points = [_at(o, 0, 0), _at(o, 3000, 4000), _at(o, 6000, 8000)]
    out = parse(await dimensions.autocad_dimension_run(points=points, axis="aligned", offset=800, layer="LC-E14"))
    handles = out.get("handles") or []
    expect(len(handles) == 2 and not out.get("failed"), f"it made {len(handles)} dimensions, not 2: {out.get('failed')}")
    scale, height, gap = [float(await lc.variable(n)) for n in ("DIMSCALE", "DIMTXT", "DIMGAP")]
    slack = (scale or 1.0) * (height + abs(gap)) + 1e-3  # the text stands off its line by at most this
    off = []
    for index, handle in enumerate(handles):
        facts = await lc.read_props(handle, ["Measurement", "TextPosition"])
        expect(near(facts.get("Measurement"), 5000, 1e-6), f"it measures {facts.get('Measurement')}, not the true length 5000")
        x, y = facts["TextPosition"][0] - o[0], facts["TextPosition"][1] - o[1]
        along, across = x * 0.6 + y * 0.8, -x * 0.8 + y * 0.6
        expect(near(along, 2500 + 5000 * index, 1.0), f"the text is {along:.1f} along the run, not square off its span's middle")
        expect(abs(abs(across) - 800) <= slack, f"the text is {abs(across):.1f} off the run, not 800 (within its own height {slack:g})")
        off.append(across)
    expect(off[0] * off[1] > 0 and near(off[0], off[1], 1e-3), f"the two sit {off} off the run: not on one line")
    return f"both read 5000; texts square off the middle of each span, {abs(off[0]):.0f} off the run, on one line"


async def e17_a_leader_carries_a_block(ctx: Context) -> str:
    o = lc.origin("E17")
    await lc.by_hand_block(ctx, "LC-E17-TAG", [{"kind": "circle", "radius": 200}])
    landing, arrow = _at(o, 3000, 1500), _at(o, 0, 0)
    out = parse(await annotate.autocad_add_multileader(landing=landing, arrows=[arrow], block="LC-E17-TAG", layer="LC-E17"))
    info = await _entity(out["handle"])
    expect(info.get("content") == "block" and info.get("block_name") == "LC-E17-TAG",
           f"it carries {info.get('content')} {info.get('block_name')}, not the block")
    heads = info.get("arrow_points") or []
    expect(len(heads) == 1 and near_point(heads[0], arrow, 1e-6), f"its arrow is at {heads}, not {arrow}")
    x1, y1, x2, y2 = _box(info)
    expect(x2 > landing[0] + 1 and y2 > landing[1] + 1,
           f"it reaches only to {[x2, y2]}: nothing is carried beyond the landing {landing}")
    return (f"one multileader with block content LC-E17-TAG, arrow on its point, reaching {x2 - landing[0]:.0f} past "
            "the landing. How the block sits on the leader's end was not looked at")


async def e19_attributes_become_a_table(ctx: Context) -> str:
    o = lc.origin("E19")
    box = parse(await batch.autocad_batch_draw(operations=[
        {"type": "rectangle", "corner1": _at(o, 0, 0), "corner2": _at(o, 400, 200)}]))
    parse(await blocks.autocad_make_block(name="LC-E19-CAM", handles=box["handles"], base_point=_at(o, 0, 0),
                                          keep_originals=True, attributes=[{"tag": "TAG", "height": 50},
                                                                          {"tag": "TYPE", "height": 50}]))
    want = [["CAM-01", "Dome"], ["CAM-02", "Bullet"], ["CAM-03", "PTZ"]]
    for index, (tag, kind) in enumerate(want):
        parse(await draw.autocad_insert_block(block_name="LC-E19-CAM", position=_at(o, 1000 * (index + 1), 0),
                                              attributes={"TAG": tag, "TYPE": kind}))
    found = parse(await standards.autocad_extract_attributes(block_name="LC-E19-CAM")).get("rows") or []
    rows = sorted([r["attributes"].get("TAG"), r["attributes"].get("TYPE")] for r in found)
    expect(rows == want, f"the attributes read back as {rows}")
    table = parse(await annotate.autocad_add_table(position=_at(o, 0, -500), rows=rows, headers=["TAG", "TYPE"],
                                                   text_height=50, column_widths=[600, 600]))
    expect(table.get("data_rows", table.get("rows", 0) - 1) == 3, f"the table has {table.get('data_rows')} data rows, not 3")
    cells = [[r, c] for r in range(int(table["rows"]) - 3, int(table["rows"])) for c in range(2)]
    read = [c["text"] for c in (await lc.table_facts(ctx, table["handle"], cells))["cells"]]
    expect(read == [v for row in want for v in row], f"the table's last three rows read {read}")
    return "3 placed blocks read back with their attributes, and a table with those 3 rows, one per block, read cell by cell"


async def e21_a_clockwise_cloud_bulges_outward(ctx: Context) -> str:
    o = lc.origin("E21")
    corners = [_at(o, 0, 0), _at(o, 0, 1000), _at(o, 2000, 1000), _at(o, 2000, 0)]  # clockwise, as picked
    out = parse(await annotate.autocad_add_revision_cloud(points=corners, layer="LC-E21-REV"))
    info = parse(await geometry_tools.autocad_polyline_info(handle=out["handles"][0]))
    arcs = [s for s in info.get("segments") or [] if s.get("kind") == "arc"]
    expect(arcs and len(arcs) == info.get("segment_count"), f"{len(arcs)} of {info.get('segment_count')} segments are arcs")
    boundary = 2000 * 1000
    area = float(info.get("area") or 0)
    expect(area > boundary, f"the cloud encloses {area:.0f}, not more than the boundary's {boundary}: the arcs bulge inward")
    return (f"boundary picked clockwise: {len(arcs)} arcs enclosing {area:.0f}, more than the boundary's {boundary}, so "
            "they bulge outward. The picture was not looked at")


# --- solids and views ----------------------------------------------------------------------------


async def _square(o: tuple[float, float], side: float, layer: str) -> str:
    drawn = parse(await batch.autocad_batch_draw(operations=[
        {"type": "rectangle", "corner1": _at(o, 0, 0), "corner2": _at(o, side, side), "layer": layer}]))
    return drawn["handles"][0]


async def e25_a_taper_draws_the_sides_in(ctx: Context) -> str:
    o = lc.origin("E25")
    profile = await _square(o, 1000, "LC-E25")
    out = parse(await solids.autocad_extrude_profile(handles=[profile], height=500, taper=10))
    top = 1000 - 2 * 500 * math.tan(math.radians(10))  # 823.67
    want = 500 / 3 * (1000**2 + top**2 + 1000 * top)
    expect(near(out.get("volume"), want, want * 1e-6), f"the volume is {out.get('volume')}, not {want:.0f} (top {top:.2f} square)")
    box = out.get("bounding_box") or {}
    wide = [box["max"][i] - box["min"][i] for i in range(3)]
    expect(near(wide[0], 1000, 0.01) and near(wide[1], 1000, 0.01) and near(wide[2], 500, 0.01), f"it takes {wide}, not 1000 x 1000 x 500")
    return (f"volume {out['volume']:.0f} = a 1000 square drawn in to {top:.2f} over 500; base 1000 x 1000. The top face "
            "was not read on its own, and the picture was not looked at")


async def e27_curves_with_a_gap_are_refused(ctx: Context) -> str:
    o = lc.origin("E27")
    ends = [((0, 0), (1000, 0)), ((1000, 0), (1000, 1000)), ((1000, 1000), (0, 1000)), ((0, 1000), (0, 200))]
    drawn = parse(await batch.autocad_batch_draw(operations=[
        {"type": "line", "start": _at(o, *a), "end": _at(o, *b), "layer": "LC-E27"} for a, b in ends]))
    before = await lc.objects(ctx)
    said = refusal(await solids.autocad_extrude_profile(handles=drawn["handles"], height=100))
    expect("closed" in said.lower() and ("gap" in said.lower() or "joined" in said.lower()),
           f"the refusal does not name what to check: {said[:200]}")
    after = await lc.objects(ctx)
    expect(after == before, f"something was left behind: {before} objects, now {after}")
    return f"refused with a 200 gap, naming what to check ('{said[:90]}...'); {after} objects before and after"


async def _box_solid(o: tuple[float, float], x: float, length: float, width: float, height: float, layer: str) -> dict[str, Any]:
    return parse(await solids.autocad_add_solid(shape="box", base=_at(o, x, 0, 0), length=length, width=width,
                                                height=height, layer=layer))


async def e30_subtracting_apart_solids_warns(ctx: Context) -> str:
    o = lc.origin("E30")
    first = await _box_solid(o, 0, 500, 500, 500, "LC-E30")
    other = await _box_solid(o, 5000, 500, 500, 500, "LC-E30")
    out = parse(await solids.autocad_solid_boolean(operation="subtract", handle=first["handle"], others=[other["handle"]]))
    expect("volume did not change" in str(out.get("warning", "")).lower(), f"no warning about the volume: {out.get('warning')}")
    expect(near(out.get("volume_after"), 500**3, 1.0), f"the volume is {out.get('volume_after')}, not still {500**3}")
    return f"two boxes 4500 apart: warned that the volume did not change ({out['volume_after']:g} still)"


async def e33_a_3d_path_follows_its_points(ctx: Context) -> str:
    o = lc.origin("E33")
    points = [_at(o, 0, 0, 0), _at(o, 3000, 0, 0), _at(o, 3000, 0, 3500), _at(o, 3000, 4000, 3500), _at(o, 6000, 4000, 7000)]
    before = await lc.objects(ctx)
    out = parse(await solids.autocad_draw_3d_path(points=points, layer="LC-E33"))
    after = await lc.objects(ctx)
    expect(after == before + 1, f"it made {after - before} objects, not one")
    info = await _entity(out["handle"])
    got = info.get("vertices") or []
    expect(info.get("type") == "polyline3d" and len(got) == 5 and all(near_point(g, p) for g, p in zip(got, points, strict=True)),
           f"a {info.get('type')} through {got}, not a 3D polyline through the 5 points")
    return "one 3D polyline whose 5 vertices are the 5 points, rising through two floor heights (no building was drawn)"


async def e35_top_and_wireframe_goes_back_to_plan(ctx: Context) -> str:
    try:
        parse(await solids.autocad_set_3d_view(direction="sw_iso", visual_style="hidden", zoom_extents=False))
        turned = (await lc.view(ctx)).get("VIEWDIR")
        expect(turned and not near_point(turned, [0, 0, 1], 1e-3), f"the view did not turn to start with: {turned}")
    finally:
        out = parse(await solids.autocad_set_3d_view(direction="top", visual_style="2dwireframe"))
    facts = await lc.view(ctx)
    direction = facts.get("VIEWDIR") or [0, 0, 0]
    expect(near(direction[0], 0, 1e-6) and near(direction[1], 0, 1e-6) and direction[2] > 0, f"VIEWDIR is {direction}, not straight down")
    style = str(out.get("visual_style_found"))  # VSCURRENT is a command: there is no variable to read
    expect(solids.style_key(style) == "2dwireframe", f"the viewport shows {style}, not 2dWireframe")
    expect(not out.get("not_set"), f"not set: {out.get('not_set')}")
    expect(facts.get("WORLDUCS", 1) == 1, "the UCS is not the world one")
    return f"from an isometric: VIEWDIR {direction}, visual style {style}, world UCS. The screen was not looked at"


async def f7_a_diagonal_cut_is_where_the_normal_says(ctx: Context) -> str:
    o = lc.origin("F7")
    box = await _box_solid(o, 500, 1000, 600, 200, "LC-F7")
    x0, y0 = box["bounding_box"]["min"][0], box["bounding_box"]["min"][1]
    out = parse(await solids.autocad_slice_solid(handles=[box["handle"]], through=[x0 + 400, y0, 0], plane="normal",
                                                 normal=[1, 1, 0], keep="both"))
    row = (out.get("results") or [{}])[0]
    got = sorted(float(v or 0) for v in (row.get("volume_after"), row.get("new_volume")))
    small = 400 * 400 / 2 * 200  # the corner x + y < 400
    want = [small, 1000 * 600 * 200 - small]
    expect(near(got[0], want[0], 1.0) and near(got[1], want[1], 1.0),
           f"the pieces are {got}, not {want}: a plane facing [1,1,0] through (400, 0) takes a 400 x 400 corner")
    return (f"cut facing [1,1,0] through (400, 0): pieces {got[0]:g} (the 400 x 400 corner) and {got[1]:g}. Told by the "
            "volumes; the cut face itself was not looked at")


async def f18_materials_are_counted_by_what_carries_them(ctx: Context) -> str:
    o = lc.origin("F18")
    names = ("LC-F18-STEEL", "LC-F18-TEAK", "LC-F18-UNUSED")
    for name, colour in zip(names, ([120, 120, 130], [150, 90, 40], [20, 20, 20]), strict=True):
        parse(await materials.autocad_create_material(name=name, diffuse_rgb=colour))
    made = [await _box_solid(o, 500 * i, 200, 200, 200, "LC-F18") for i in range(3)]
    parse(await materials.autocad_apply_material(material=names[0], handles=[made[0]["handle"], made[1]["handle"]]))
    parse(await materials.autocad_apply_material(material=names[1], handles=[made[2]["handle"]]))
    out = parse(await materials.autocad_list_materials())
    used = {m["name"].upper(): m.get("in_use") for m in out.get("materials") or []}
    got = [used.get(n) for n in names]
    expect(got == [2, 1, 0], f"in_use reads {dict(zip(names, got, strict=True))}, not 2, 1 and 0")
    return "three materials made here are each listed by name: in_use 2, 1 and 0, the number of boxes given each"


# --- hatches, styles, linetypes, hidden lines ------------------------------------------------------


async def bl2_separate_outlines_get_their_own_hatches(ctx: Context) -> str:
    o = lc.origin("BL2")
    shapes_drawn = [
        [(0, 0), (1000, 0), (1000, 1000), (0, 1000)],
        [(1000, 0), (2000, 0), (2000, 1000), (1000, 1000)],
        [(3000, 0), (6000, 0), (6000, 3000), (5000, 3000), (5000, 1000), (4000, 1000), (4000, 3000), (3000, 3000)],
        [(4200, 1500), (4800, 1500), (4800, 2500), (4200, 2500)],
        [(300, 300), (700, 300), (700, 700), (300, 700)],
    ]
    drawn = parse(await batch.autocad_batch_draw(operations=[
        {"type": "polyline", "points": [_at(o, *p) for p in points], "closed": True, "layer": "LC-BL2"} for points in shapes_drawn]))
    before = await lc.objects(ctx)
    raw = await draw.autocad_add_hatch(boundary_handles=drawn["handles"], pattern="SOLID", layer="HATCH-TEST")
    out = parse(raw)
    made = out.get("handles") or []
    expect(len(made) == 4, f"{len(made)} hatches, not 4: {str(raw)[:160]}")
    expect(await lc.objects(ctx) == before + 4, "it left a different number of objects than 4 hatches")
    found = [await _entity(h) for h in made]
    expect(all(f.get("type") == "hatch" and f.get("layer") == "HATCH-TEST" for f in found),
           f"not all hatches on HATCH-TEST: {[(f.get('type'), f.get('layer')) for f in found]}")
    areas = sorted(round(float(f.get("area") or 0)) for f in found)
    want = [600_000, 840_000, 1_000_000, 7_000_000]  # D, A less E, B, C
    expect(areas == want, f"the areas are {areas}, not {want} (A less its island E, B, the U, D on its own)")
    lines = parse(await batch.autocad_batch_draw(operations=[
        {"type": "line", "start": _at(o, 8000, 0), "end": _at(o, 9000, 0), "layer": "LC-BL2"},
        {"type": "line", "start": _at(o, 8000, 500), "end": _at(o, 9000, 900), "layer": "LC-BL2"}]))
    before = await lc.objects(ctx)
    raw = await draw.autocad_add_hatch(boundary_handles=lines["handles"], pattern="SOLID", layer="HATCH-TEST")
    said = refusal(raw)
    expect("nothing was kept" in said.lower(), f"the refusal does not say nothing was kept: {said[:200]}")
    expect(not first_line(raw).startswith("OUTCOME UNKNOWN"), f"the plain line is {first_line(raw)}")
    expect(await lc.objects(ctx) == before, "the refused hatch left an object behind")
    return ("4 hatches on HATCH-TEST with areas 840000 (island kept empty), 1000000, 7000000, 600000; two loose lines "
            "refused, nothing kept. Told by areas and counts; the fills were not looked at")


@closes_what_it_opens
async def an4_one_ctrl_z_takes_the_dot_style_and_its_parts(ctx: Context) -> str:
    await lc.fresh(ctx)
    text, style = "LC-AN4-ROMANS", "LC-AN4-TAG-DOT"
    parse(await settings.autocad_create_styles(
        text_styles=[{"name": text, "font": "romans.shx"}],
        multileader_styles=[{"name": style, "text_style": text, "text_height": 2.5, "arrow": "dot", "arrow_size": 1.5}]))

    async def there() -> list[str]:
        found = []
        if text.upper() in [n.upper() for n in await lc.names_in(ctx, "TextStyles")]:
            found.append("text style")
        if style.upper() in [n.upper() for n in await _mleader_styles(ctx)]:
            found.append("multileader style")
        if "_DOT" in [n.upper() for n in await lc.names_in(ctx, "Blocks")]:
            found.append("_DOT block")
        return found

    made = await there()
    expect(len(made) == 3, f"after the call only {made} are there")
    presses, left = 0, made
    while left and presses < 4:
        await lc.by_hand_undo(ctx)
        presses += 1
        left = await there()
    expect(not left, f"after {presses} Ctrl+Z still there: {left}")
    expect(presses == 1, f"it took {presses} Ctrl+Z to take all three, not 1")
    return "made: text style, multileader style, _DOT block; one Ctrl+Z (the U command) and all three were gone"


@closes_what_it_opens
async def g11_a_text_linetype_clears_its_dashes(ctx: Context) -> str:
    await lc.fresh(ctx)
    parse(await settings.autocad_drawing_setup(scale="1:50"))
    out = parse(await patterns.autocad_create_linetype(name="CHWS", text="CHWS", folder=str(_folder(ctx))))
    expect(out.get("loaded"), f"it was not loaded: {out}")
    parts = re.search(r'A,([\d.]+),-([\d.]+),\["CHWS",STANDARD,S=([\d.]+),R=([-\d.]+),X=([-\d.]+),Y=([-\d.]+)\],-([\d.]+)',
                      str(out.get("file_text")))
    expect(parts is not None, f"the .lin does not hold the pattern: {out.get('file_text')}")
    _, pad, size, turned, x, y, room = [float(v) for v in parts.groups()]
    word = parse(await batch.autocad_batch_draw(operations=[
        {"type": "text", "position": [0, 100], "text": "CHWS", "height": size}]))
    wide = _size(await _entity(word["handles"][0]))[0]
    expect(pad + x > 0 and room - x - wide > 0,
           f"the text is {wide:.2f} wide in a gap with {pad + x:g} before and {room - x - wide:.2f} after: it crowds the dashes")
    expect(turned == 0 and near(y, -size / 2, 1e-6), f"R={turned}, Y={y}: not level on the line and centred on it")
    parse(await layers.autocad_create_layer(name="LC-G11", linetype="CHWS"))
    parse(await draw.autocad_draw_line(start=[0, 0], end=[20000, 0], layer="LC-G11"))
    expect(str(await lc.layer_property(ctx, "LC-G11", "Linetype")).upper() == "CHWS", "the line's layer did not take CHWS")
    scale = float(await lc.variable("LTSCALE"))
    printed = size * scale / 50
    expect(near(printed, 2.5, 1e-6), f"LTSCALE {scale} prints the text {printed} high at 1:50, not 2.5")
    return (f"CHWS loaded; text {wide:.2f} wide, {pad + x:g} clear before and {room - x - wide:.2f} after, level and centred "
            f"(R=0); LTSCALE {scale:g}, so 2.5 high on a 1:50 plot; on a 20000 line. Not looked at, and not plotted")


async def ah18_hidden_lines_freeze_and_keep_their_dashes(ctx: Context) -> str:
    o = lc.origin("AH18")
    block = await _box_solid(o, 0, 1000, 600, 400, "LC-AH18")
    hole = parse(await solids.autocad_add_solid(shape="cylinder", base=_at(o, 0, 0, 0), radius=100, height=400, layer="LC-AH18"))
    parse(await solids.autocad_solid_boolean(operation="subtract", handle=block["handle"], others=[hole["handle"]]))

    async def flatten(y: float, **more: Any) -> tuple[dict[str, Any], list[dict[str, str]]]:
        out = parse(await sections.autocad_flatten_views(handles=[block["handle"]], views=["front"], insert_at=_at(o, 3000, y),
                                                         hidden_lines=True, **more))
        return out, await _block_lines(ctx, out["views"][0]["block"])

    out, parts = await flatten(0)
    hidden = [p for p in parts if p["layer"].upper() == "HIDDEN"]
    seen = [p for p in parts if p["layer"].upper() != "HIDDEN"]
    expect(len(hidden) == out["views"][0].get("hidden_lines") and hidden and seen,
           f"{len(hidden)} parts on HIDDEN and {len(seen)} elsewhere; the answer says {out['views'][0].get('hidden_lines')} hidden")
    try:
        parse(await layers.autocad_set_layer_state(name="HIDDEN", frozen=True))
        expect(await lc.layer_property(ctx, "HIDDEN", "Freeze") in (True, -1), "HIDDEN did not freeze")
    finally:
        parse(await layers.autocad_set_layer_state(name="HIDDEN", frozen=False))
    expect(await lc.layer_property(ctx, "HIDDEN", "Freeze") in (False, 0), "HIDDEN did not thaw")
    await lc.by_hand_layer(ctx, "M-SHOP-HID")
    out, parts = await flatten(2000, hidden_layer="M-SHOP-HID")
    expect(out.get("hidden_linetype") == "HIDDEN", f"hidden_linetype is {out.get('hidden_linetype')}, not HIDDEN")
    on = [p for p in parts if p["layer"].upper() == "M-SHOP-HID"]
    expect(on and all(p["linetype"].upper() == "HIDDEN" for p in on), f"the lines on M-SHOP-HID are {on}")
    kept = str(await lc.layer_property(ctx, "M-SHOP-HID", "Linetype"))
    expect(kept.lower() == "continuous", f"the layer's own linetype became {kept}")
    return (f"{len(hidden)} dashed lines alone on HIDDEN, {len(seen)} visible ones off it, HIDDEN froze and thawed; on an "
            "existing Continuous M-SHOP-HID they are linetype HIDDEN and the layer is still Continuous. Not looked at on screen")


# --- sheets -----------------------------------------------------------------------------------------


async def _sheet(name: str, paper: str = "A3", **more: Any) -> dict[str, Any]:
    made = parse(await sheets.autocad_create_layout(name=name, paper_size=paper, **more))
    expect(made.get("created"), f"the sheet {name} was not made: {made}")
    return made


async def _setup_of(ctx: Context, sheet: str) -> dict[str, Any]:
    return (await lc.page_setups(ctx, [sheet]))[sheet]


@back_to_model
async def d11_a_sheet_size_the_plotter_lacks_is_refused(ctx: Context) -> str:
    await _sheet("LC-D11")
    before = await _setup_of(ctx, "LC-D11")
    offered = {n.split("_(")[0].replace("_full_bleed", "").replace("_expand", "").replace("_", " ")
               for n in await _media(ctx, "LC-D11")}
    said = refusal(await sheets.autocad_page_setup(layouts=["LC-D11"], plotter="DWG To PDF.pc3", paper_size="LC NO SUCH SIZE"))
    expect("LC NO SUCH SIZE" in said, f"the size is not named: {said[:200]}")
    named = sorted(s for s in offered if s and s.lower() in said.lower())
    expect(len(named) >= 3, f"the refusal names only {named} of the plotter's {len(offered)} sizes: {said[:200]}")
    after = await _setup_of(ctx, "LC-D11")
    expect(after == before, f"the sheet changed: {before} -> {after}")
    return f"refused naming the size and {len(named)} of the plotter's sizes; the sheet's page setup reads the same after"


async def _turned_viewport(ctx: Context, row: str, by_number: bool) -> str:
    """A plan on a 23 degree grid through a viewport: the twist, and where the grid lands on the paper."""
    o = lc.origin(row)
    c, s = math.cos(math.radians(23)), math.sin(math.radians(23))
    corners = [_at(o, x * c - y * s, x * s + y * c) for x, y in ((0, 0), (6000, 0), (6000, 3000), (0, 3000))]
    middle = [(corners[0][0] + corners[2][0]) / 2, (corners[0][1] + corners[2][1]) / 2]
    parse(await batch.autocad_batch_draw(operations=[{"type": "polyline", "points": corners, "closed": True, "layer": "LC-" + row}]))
    sheet = "LC-" + row
    await _sheet(sheet)
    await lc.by_hand_variable(ctx, "CTAB", "Model")  # the new sheet came to the front; the UCS set below is model space's

    async def check(**how: Any) -> list[float]:
        made = parse(await sheets.autocad_add_viewport(layout=sheet, scale="1:50", centre=middle, paper_centre=[200, 150],
                                                      paper_width=200, paper_height=180, **how))
        expect(near(made.get("twist_degrees"), 337, 1e-6), f"twist_degrees is {made.get('twist_degrees')}, not 337")
        twist = (await lc.read_props(made["handle"], ["TwistAngle"])).get("TwistAngle")
        expect(twist is not None and near(math.degrees(twist) % 360, 337, 1e-4), f"AutoCAD's own twist is {twist} radians, not 337 degrees")
        paper = (await _on_paper(ctx, sheet, made["handle"], corners))["paper"]
        lean = math.degrees(math.atan2(paper[1][1] - paper[0][1], paper[1][0] - paper[0][0]))
        expect(abs(lean) < 0.05, f"the grid's X runs at {lean:.2f} degrees on the paper, not level")
        x1, y1, x2, y2 = made["paper_rect"]
        outside = [p for p in paper if not (x1 - 0.1 <= p[0] <= x2 + 0.1 and y1 - 0.1 <= p[1] <= y2 + 0.1)]
        expect(not outside, f"these corners fall outside the frame {made['paper_rect']}: {outside}")
        expect(near_point(made.get("looking_at"), middle, 1e-3), f"it looks at {made.get('looking_at')}, not {middle}")
        return paper[0]

    try:
        parse(await coordinates.autocad_set_ucs(mode="origin", origin=list(o), rotation=23))
        await check(align_to_ucs=True)
    finally:
        await lc.by_hand_variable(ctx, "CTAB", "Model")
        parse(await coordinates.autocad_set_ucs(mode="world"))
    if by_number:
        await check(twist=-23)
    return ("twist_degrees 337 and AutoCAD's own TwistAngle the same; the grid's X axis, taken through the viewport by "
            "AutoCAD's own coordinate translation, runs level and left to right on the paper; all corners inside the frame")


@back_to_model
async def d15_align_to_ucs_reads_upright(ctx: Context) -> str:
    said = await _turned_viewport(ctx, "D15", by_number=False)
    return f"{said}. The sheet was not looked at"


@back_to_model
async def af6_both_ways_of_turning_a_viewport_agree(ctx: Context) -> str:
    said = await _turned_viewport(ctx, "AF6", by_number=True)
    return f"align_to_ucs and twist=-23 both: {said}; same centre. The sheet was not looked at"


async def _status_on(sheet: str, in_viewport: bool) -> None:
    drawing = parse(await document.autocad_status())["active_drawing"]
    expect(drawing.get("active_space") == "paper" and str(drawing.get("active_layout")) == sheet,
           f"status says {drawing.get('active_space')} / {drawing.get('active_layout')}, not paper / {sheet}")
    expect(not drawing.get("unreadable"), f"unreadable: {drawing.get('unreadable')}")
    expect(bool(drawing.get("viewport_active")) == in_viewport, f"viewport_active is {drawing.get('viewport_active')}")


async def _table_on_the_sheet_in_front(ctx: Context, row: str, into_viewport: bool) -> str:
    sheet = "LC-" + row
    await _sheet(sheet)
    port = parse(await sheets.autocad_add_viewport(layout=sheet, scale="1:50", centre=[0, 0], paper_centre=[300, 150],
                                                  paper_width=80, paper_height=80))
    await lc.save_scratch(ctx)
    await lc.by_hand_variable(ctx, "CTAB", sheet)
    await _status_on(sheet, False)
    table = parse(await annotate.autocad_add_table(position=[40, 200], rows=[["1", "one"]], space="paper",
                                                  text_height=3, column_widths=[30, 30]))
    on = [o["handle"] for o in await _sheet_objects(ctx, sheet) if o["type"] == "AcDbTable"]
    expect(on == [table["handle"]], f"the tables on {sheet} are {on}, not the one made ({table['handle']})")
    if into_viewport:
        await lc.by_hand_into_viewport(ctx, port["handle"])
        await _status_on(sheet, True)
    return sheet


@back_to_model
async def d33_status_and_tables_on_a_sheet_tab(ctx: Context) -> str:
    sheet = await _table_on_the_sheet_in_front(ctx, "D33", True)
    return (f"after a Save As with tab {sheet} in front: status paper / {sheet}, nothing unreadable; the table landed on "
            "that sheet; inside its viewport: still paper, viewport_active true. The tab was set by CTAB, not clicked")


@back_to_model
async def af10_a_table_lands_on_the_sheet_in_front(ctx: Context) -> str:
    sheet = await _table_on_the_sheet_in_front(ctx, "AF10", False)
    return (f"status paper / {sheet}, nothing unreadable; the table is on that sheet. The tab was set by CTAB, and the "
            "doc.PaperSpace-throws case could not be made to happen")


@back_to_model
async def af1_a_new_sheet_has_its_page_setup(ctx: Context) -> str:
    tables = [t.lower() for t in await _style_tables(ctx)]
    if "monochrome.ctb" not in tables:
        raise lc.Refused("this PC has no monochrome.ctb, which the row names")
    raw = await sheets.autocad_create_layout(name="LC-AF1", paper_size="A1", plot_style_table="monochrome.ctb")
    made = parse(raw)
    expect("outcome unknown" not in str(raw).lower(), f"it said outcome unknown: {str(raw)[:160]}")
    expect(made.get("made_by") == "plugin", f"made_by is {made.get('made_by')}")
    expect(str(await lc.variable("CTAB")) == "LC-AF1", "the new tab is not the one on screen")
    page = await _setup_of(ctx, "LC-AF1")
    media = str(page.get("CanonicalMediaName"))
    expect(page.get("ConfigName") == "DWG To PDF.pc3" and media == "ISO_full_bleed_A1_(841.00_x_594.00_MM)",
           f"plotter {page.get('ConfigName')}, paper {media}")
    one_to_one = page.get("StandardScale") == 16 if page.get("UseStandardScale") else (page.get("CustomScale") or [0, 1]) in ([1, 1], [1.0, 1.0])
    expect(page.get("PlotType") == 5 and one_to_one, f"plot type {page.get('PlotType')} (5 is Layout), scale {page.get('CustomScale')}")
    expect(str(page.get("StyleSheet")).lower() == "monochrome.ctb", f"style table {page.get('StyleSheet')}")
    expect(not [o for o in await _sheet_objects(ctx, "LC-AF1") if o["type"] == "AcDbViewport"], "AutoCAD made a viewport of its own")
    limits, sheet = await _paper_limits(ctx, "LC-AF1"), made.get("sheet") or {}
    long, short = max(limits["paper"]), min(limits["paper"])
    frame = sheet.get("frame") or [0, 0, 0, 0]
    expect(near(long, 841, 0.5) and near(short, 594, 0.5) and near(max(sheet.get("paper") or [0]), 841, 0.5),
           f"PAGESETUP's paper is {limits['paper']}, the answer's {sheet.get('paper')}")
    expect(0 <= frame[0] < frame[2] <= 841.5 and 0 <= frame[1] < frame[3] <= 594.5, f"the frame {frame} is not inside the paper")
    await lc.by_hand_undo(ctx)
    expect("LC-AF1" not in await lc.tabs(ctx), "one Ctrl+Z did not remove the tab")
    return (f"made by the plug-in; DWG To PDF, ISO full bleed A1, Layout, 1:1, monochrome.ctb; no floating viewport; frame "
            f"{frame} within the paper; one Ctrl+Z removed the tab. The Page Setup dialog and the screen were not looked at")


@back_to_model
async def af3_a_copied_sheet_is_the_same_sheet(ctx: Context) -> str:
    source, copy = "LC-AF3-FROM", "LC-AF3"
    await _sheet(source)
    await lc.by_hand_block(ctx, "LC-AF3-TITLE", [{"kind": "line", "at": (0, 0, 0), "to": (180, 0, 0)},
                                                  {"kind": "line", "at": (0, 0, 0), "to": (0, 60, 0)}])
    await lc.by_hand_variable(ctx, "CTAB", source)
    parse(await draw.autocad_insert_block(block_name="LC-AF3-TITLE", position=[220, 10], space="paper"))
    parse(await sheets.autocad_add_viewport(layout=source, scale="1:100", centre=[0, 0], paper_centre=[150, 170],
                                            paper_width=200, paper_height=150))
    made = parse(await sheets.autocad_create_layout(name=copy, copy_from=source))
    expect(made.get("created"), f"the copy was not made: {made}")

    def shown(found: list[dict[str, Any]]) -> list[Any]:
        return sorted((o["type"], o["layer"], o["box"]) for o in found)

    one, two = await _sheet_objects(ctx, source), await _sheet_objects(ctx, copy)
    expect(shown(one) == shown(two) and {"AcDbBlockReference", "AcDbViewport"} <= {o["type"] for o in two},
           f"the source has {shown(one)}, the copy {shown(two)}")
    scales = []
    for found in (one, two):
        port = next(o for o in found if o["type"] == "AcDbViewport")
        scales.append((await lc.read_props(port["handle"], ["CustomScale"])).get("CustomScale"))
    expect(near(scales[0], scales[1], 1e-9), f"the viewports' scales are {scales}")
    pages = await lc.page_setups(ctx, [source, copy])
    expect(pages[source] == pages[copy], f"page setups differ: {pages[source]} and {pages[copy]}")
    return (f"the copy holds the same title block and viewport at the same places and scale ({len(two)} objects) and the "
            "same page setup. The sheets were not looked at")


@back_to_model
async def af5_a_viewport_from_a_saved_view(ctx: Context) -> str:
    o = lc.origin("AF5")
    sheet = "LC-AF5"
    parse(await views.autocad_save_view(name="LC-AF5-PLAN", corner1=_at(o, 0, 0), corner2=_at(o, 20000, 15000)))
    await _sheet(sheet, "A1")
    made = parse(await sheets.autocad_add_viewport(layout=sheet, view_name="LC-AF5-PLAN", scale="1:100",
                                                  title_block_width=180, layer="G-VPRT"))
    expect(made.get("made_by") == "plugin", f"made_by is {made.get('made_by')}")
    facts = await lc.read_props(made["handle"], ["CustomScale", "DisplayLocked", "Layer"])
    expect(near(facts.get("CustomScale"), 0.01, 1e-9), f"Properties' custom scale is {facts.get('CustomScale')}, not 1:100")
    expect(facts.get("DisplayLocked") in (True, -1) and facts.get("Layer") == "G-VPRT",
           f"display locked {facts.get('DisplayLocked')}, layer {facts.get('Layer')}")
    seen = await _on_paper(ctx, sheet, made["handle"], [_at(o, 10000, 7500)])
    x1, y1, x2, y2 = made["paper_rect"]
    expect(near_point(seen["paper"][0], [(x1 + x2) / 2, (y1 + y2) / 2], 0.05),
           f"the view's centre lands at {seen['paper'][0]}, not the middle of {made['paper_rect']}")
    expect(seen["cannoscale"] == "1:100", f"the annotation scale inside it is {seen['cannoscale']}")
    return ("made by the plug-in: custom scale 1:100, display locked, layer G-VPRT, the saved view's centre in the middle, "
            "CANNOSCALE 1:100 inside it. Zooming inside and the status bar were not looked at")


@back_to_model
async def af7_a_clipped_viewport_and_its_undo(ctx: Context) -> str:
    sheet = "LC-AF7"
    await _sheet(sheet)
    shape = [[50, 50], [250, 50], [250, 130], [130, 130], [130, 200], [50, 200]]
    await lc.by_hand_variable(ctx, "CTAB", sheet)
    outline = parse(await batch.autocad_batch_draw(
        operations=[{"type": "polyline", "points": shape, "closed": True}], space="paper"))["handles"][0]
    before = len(await _sheet_objects(ctx, sheet))
    for how, more in (("clip_handle", 1), ("clip_outline", 2)):
        given: Any = outline if how == "clip_handle" else shape
        made = parse(await sheets.autocad_add_viewport(layout=sheet, scale="1:100", centre=[0, 0], layer="LC-AF7-VP",
                                                      **{how: given}))
        expect(made.get("clipped"), f"{how}: clipped is {made.get('clipped')}")
        found = await _sheet_objects(ctx, sheet)
        expect(len(found) == before + more, f"{how}: {len(found) - before} objects added, not {more}")
        facts = await lc.read_props(made["handle"], ["Clipped"])
        expect(facts.get("Clipped") in (True, -1), f"{how}: Properties' Clipped is {facts.get('Clipped')}")
        port = next(o for o in found if o["handle"] == made["handle"])
        expect(all(near(a, b, 0.1) for a, b in zip(port["box"], [50, 50, 250, 200], strict=True)),
               f"{how}: the viewport covers {port['box']}, not the L's [50, 50, 250, 200]")
        if how == "clip_outline":
            expect([o["layer"] for o in found[before:]] == ["LC-AF7-VP"] * 2, f"not both on the viewport's layer: {found[before:]}")
        await lc.by_hand_undo(ctx)
        left = len(await _sheet_objects(ctx, sheet))
        expect(left == before, f"{how}: one Ctrl+Z left {left - before} object(s)")
    return ("both viewports read Clipped with the L's extents, the second drew its outline on the viewport's layer, and one "
            "Ctrl+Z each removed them. What shows inside the L was not looked at")


@back_to_model
async def bl4_a_full_bleed_name_is_taken_as_given(ctx: Context) -> str:
    a1, a3 = "ISO_full_bleed_A1_(841.00_x_594.00_MM)", "ISO_full_bleed_A3_(420.00_x_297.00_MM)"

    async def now(step: str, ending: str) -> str:
        page = await _setup_of(ctx, "BL-4")
        media = str(page.get("CanonicalMediaName"))
        expect(media.endswith(ending), f"after {step} the paper is {media}, not {ending}")
        expect(page.get("PlotRotation") == 0, f"after {step} the plot is turned (PlotRotation {page.get('PlotRotation')})")
        return media

    await _sheet("BL-4", a1, plotter="DWG To PDF.pc3", orientation="landscape")
    await now("create_layout", a1)
    for paper, ending in ((a3, a3), ("ISO A1", "A1_(841.00_x_594.00_MM)")):
        parse(await sheets.autocad_page_setup(layouts=["BL-4"], paper_size=paper, orientation="landscape"))
        last = await now(f"page setup {paper}", ending)
    return (f"ISO full bleed A1, then A3, then 'ISO A1' gave {last}; each landscape with the plot not turned, read from "
            "the layout. The Page Setup Manager was not looked at")


# --- publishing ----------------------------------------------------------------------------------------


async def _project(ctx: Context, folder: str, name: str, titles: list[str]) -> Path:
    """A saved drawing with these sheets and no other, each with a word on it, closed again."""
    (_folder(ctx) / folder).mkdir(parents=True, exist_ok=True)
    opened = await lc.fresh(ctx, f"{folder}/{name}")
    for title in titles:
        await _sheet(title)
        await lc.by_hand_text(ctx, f"{name} {title}", [50, 50], sheet=title)
    await lc.by_hand_variable(ctx, "CTAB", "Model")
    await _drop_sheets(ctx, ["Layout1", "Layout2"])
    await lc.save_active(ctx)
    await lc.settle(ctx, opened)
    await lc.close_drawing(ctx, opened)
    return _folder(ctx) / folder / name


def _listed(out: dict[str, Any]) -> list[tuple[str, str]]:
    return [(re.split(r"[\\/]", str(p.get("drawing")))[-1].lower().removesuffix(".dwg"), str(p.get("layout")))
            for p in out.get("pages") or []]


async def _publish(**asked: Any) -> dict[str, Any]:
    """Publish. An error is a FAIL: lc.parse would read any that says "publish" as a padlock's refusal."""
    raw = await publish.autocad_publish_pdf(**asked)
    said = str(body(raw))
    if said.startswith("Error:") and "publish is off" not in said.lower():
        raise lc.Failed(said[7:].strip())
    return parse(raw)


@closes_what_it_opens
async def af12_a_folder_is_published_in_name_order(ctx: Context) -> str:
    made = [await _project(ctx, "af12", "M-10.dwg", ["S1"]), await _project(ctx, "af12", "M-2.dwg", ["S1", "S2"]),
            await _project(ctx, "af12", "M-1.dwg", ["S1"])]
    await lc.activate(ctx)
    before = [lc.file_stamp(p) for p in made]
    pdf = _folder(ctx) / "af12-set.pdf"
    out = await _publish(path=str(pdf), folder=str(_folder(ctx) / "af12"))
    want = [("m-1", "S1"), ("m-2", "S1"), ("m-2", "S2"), ("m-10", "S1")]
    expect(_listed(out) == want, f"pages are {_listed(out)}, not {want}")
    expect(_pdf_sheets(pdf)[0] == 4, f"the PDF holds {_pdf_sheets(pdf)[0]} pages, not 4")
    expect([lc.file_stamp(p) for p in made] == before, "a drawing file changed")
    return ("one PDF of 4 pages from 3 drawings: M-1, M-2 (S1, S2), M-10, as 'pages' lists them; no .dwg changed on disk. "
            "Whether a page is blank was not looked at (each sheet was given a word)")


@closes_what_it_opens
async def af15_named_drawings_keep_their_order(ctx: Context) -> str:
    a = await _project(ctx, "af15", "A.dwg", ["S1"])
    c = await _project(ctx, "af15", "C.dwg", ["S1", "S2"])
    await lc.open_drawing(ctx, c)
    await lc.recheck()
    pdf = _folder(ctx) / "af15-set.pdf"
    out = await _publish(path=str(pdf), drawings=[str(c), str(a)])
    want = [("c", "S1"), ("c", "S2"), ("a", "S1")]
    expect(_listed(out) == want, f"pages are {_listed(out)}, not {want}")
    expect(_pdf_sheets(pdf)[0] == 3, f"the PDF holds {_pdf_sheets(pdf)[0]} pages, not 3")
    return "drawings=[C (active, saved), A]: 3 pages, C's two sheets then A's, as 'pages' lists them. The PDF was not opened to look"


_PUBLISH = frozenset({"publish"})
_NEW = frozenset({"new_plugin"})
_ERASES = frozenset({"no_erase_question"})  # a boolean takes the other solid away

CHECKS: tuple[Check, ...] = (
    Check("D11", "D", "a sheet size the plotter lacks is refused", d11_a_sheet_size_the_plotter_lacks_is_refused),
    Check("D15", "D", "align_to_ucs reads upright on the sheet", d15_align_to_ucs_reads_upright),
    Check("D33", "D", "status and tables on a sheet tab", d33_status_and_tables_on_a_sheet_tab),
    Check("E5", "E", "a stair climbs what it says", e5_a_stair_climbs_what_it_says),
    Check("E6", "E", "steel outlines have their sizes", e6_steel_outlines_have_their_depth_and_width),
    Check("E8", "E", "a scale bar reads real lengths", e8_a_scale_bar_reads_in_real_lengths),
    Check("E12", "E", "a baseline set steps clear", e12_a_baseline_set_steps_clear),
    Check("E14", "E", "an aligned run measures true length", e14_an_aligned_run_measures_true_length),
    Check("E17", "E", "a multileader carries a block", e17_a_leader_carries_a_block),
    Check("E19", "E", "attributes become a table", e19_attributes_become_a_table),
    Check("E21", "E", "a clockwise cloud bulges outward", e21_a_clockwise_cloud_bulges_outward),
    Check("E25", "E", "a taper draws the sides in", e25_a_taper_draws_the_sides_in),
    Check("E27", "E", "curves with a gap are refused", e27_curves_with_a_gap_are_refused),
    Check("E30", "E", "subtracting apart solids warns", e30_subtracting_apart_solids_warns, _ERASES),
    Check("E33", "E", "a 3D path follows its points", e33_a_3d_path_follows_its_points),
    Check("E35", "E", "top and wireframe goes back to plan", e35_top_and_wireframe_goes_back_to_plan),
    Check("F7", "F", "a diagonal cut faces its normal", f7_a_diagonal_cut_is_where_the_normal_says),
    Check("F18", "F", "materials are counted by use", f18_materials_are_counted_by_what_carries_them),
    Check("G11", "G", "a text linetype clears its dashes", g11_a_text_linetype_clears_its_dashes, _PUBLISH),
    Check("AF1", "AF", "a new sheet has its page setup", af1_a_new_sheet_has_its_page_setup),
    Check("AF3", "AF", "a copied sheet is the same sheet", af3_a_copied_sheet_is_the_same_sheet),
    Check("AF5", "AF", "a viewport from a saved view", af5_a_viewport_from_a_saved_view),
    Check("AF6", "AF", "both ways of turning agree", af6_both_ways_of_turning_a_viewport_agree),
    Check("AF7", "AF", "a clipped viewport and its undo", af7_a_clipped_viewport_and_its_undo),
    Check("AF10", "AF", "a table lands on the sheet in front", af10_a_table_lands_on_the_sheet_in_front),
    Check("AF12", "AF", "a folder is published in name order", af12_a_folder_is_published_in_name_order, _PUBLISH),
    Check("AF15", "AF", "named drawings keep their order", af15_named_drawings_keep_their_order, _PUBLISH),
    Check("AH18", "AH", "hidden lines freeze and keep dashes", ah18_hidden_lines_freeze_and_keep_their_dashes, _ERASES),
    Check("AI14", "AI", "filled marks fill inside their outlines", ai14_filled_marks_fill_inside_their_outlines),
    Check("AN4", "AN", "one Ctrl+Z takes the dot style", an4_one_ctrl_z_takes_the_dot_style_and_its_parts),
    Check("BL2", "BL", "separate outlines get their own hatches", bl2_separate_outlines_get_their_own_hatches),
    Check("BL4", "BL", "a full bleed name is taken as given", bl4_a_full_bleed_name_is_taken_as_given, _NEW),
)

BY_EYE: dict[str, str] = {}
