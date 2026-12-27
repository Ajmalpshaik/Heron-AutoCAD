"""Live checks for the rows of BR, BV, BW, CI, CJ, CK and CL that had no script until now.

Run by ``live_check.py``; see ``live_common.py`` for the rules every check keeps.

Every row reads the drawing back: handles, layers, places, sizes, layer flags, a
refusal's words, what Ctrl+Z leaves. A row whose names or counts are drawing-wide
(a search, a count, a list by type) works in a new drawing of the runner's own,
closed again without saving. The few things no tool makes (a flat SOLID, an
arc-length dimension, an old-style polyline) are made over COM.
"""

from __future__ import annotations

import re
from typing import Any

import live_common as lc
from live_check_open_issues import (
    _light,
    _new_light,
    _other_half,
    _to_tab,
    data,
    do,
    drawn,
    ends_on_model,
    entity,
    in_its_own_drawing,
    picture,
    refused,
    sheet,
    viewport,
    with_light_units,
)
from live_common import Check, Context, Refused, expect, near, near_point

from autocad_mcp.core.answers import body
from autocad_mcp.tools import (
    activity,
    annotate,
    batch,
    blocks,
    coordinates,
    document,
    drafting,
    draw,
    geometry_tools,
    layers,
    lighting,
    modify,
    patterns,
    query,
    sequence,
    sheets,
    solids,
    takeoff,
    text_tools,
)

_PUBLISH = frozenset({"publish"})
_ADMIN = frozenset({"admin"})
_NEW = frozenset({"new_plugin"})
_ERASES = frozenset({"no_erase_question"})

# ---------------------------------------------------------------------------
# What no tool makes or says, over COM, only in the runner's own drawing
# ---------------------------------------------------------------------------


async def owner_of(ctx: Context, handle: str) -> str:
    """The space one object is in: "Model", or the sheet's name."""

    def read(doc: Any) -> str:
        owner = doc.ObjectIdToObject(doc.HandleToObject(handle).OwnerID)
        return str(owner.Layout.Name) if owner.IsLayout else str(owner.Name)

    return await lc._by_hand(ctx, "find which space an object is in", read)


async def by_hand_solid(ctx: Context, corners: list[list[float]]) -> str:
    """A flat SOLID, as the SOLID command makes one. Its handle."""

    def draw_it(doc: Any) -> str:
        from autocad_mcp.core.variants import apoint

        return str(doc.ModelSpace.AddSolid(*[apoint(x, y, 0) for x, y in corners]).Handle)

    return await lc._by_hand(ctx, "draw a flat SOLID", draw_it)


async def by_hand_arc_dimension(ctx: Context, centre: list[float], first: list[float], second: list[float], at: list[float]) -> str:
    """An arc-length dimension, as DIMARC makes one. Its handle."""

    def draw_it(doc: Any) -> str:
        from autocad_mcp.core.variants import apoint

        points = [apoint(x, y, 0) for x, y in (centre, first, second, at)]
        return str(doc.ModelSpace.AddDimArc(*points).Handle)

    return await lc._by_hand(ctx, "draw an arc-length dimension", draw_it)


async def by_hand_2d_polyline(ctx: Context, corners: list[list[float]]) -> str:
    """An old-style 2D polyline, as PLINE makes one with PLINETYPE 0. Its handle."""

    def draw_it(doc: Any) -> str:
        from autocad_mcp.core.variants import double_array

        made = doc.ModelSpace.AddPolyline(double_array([c for x, y in corners for c in (x, y, 0.0)]))
        expect(str(made.ObjectName) == "AcDb2dPolyline", f"AutoCAD made a {made.ObjectName}, not an old-style 2D polyline")
        return str(made.Handle)

    return await lc._by_hand(ctx, "draw an old-style polyline", draw_it)


def _at(o: tuple[float, float], x: float = 0.0, y: float = 0.0) -> list[float]:
    return [o[0] + x, o[1] + y]


async def _count(ctx: Context) -> int:
    return await lc.objects(ctx)


async def _text_of(ctx: Context, handle: str) -> str:
    return str((await entity(ctx, handle)).get("text"))


async def _value(ctx: Context, name: str) -> Any:
    return (await data(ctx, document.autocad_get_variable(name=name))).get("value")


def _box_of(ent: dict[str, Any]) -> tuple[list[float], list[float]]:
    box = ent.get("bounding_box") or {}
    low, high = box.get("min"), box.get("max")
    expect(low and high, f"no bounding box read for the {ent.get('type')} {ent.get('handle')}")
    return [float(v) for v in low], [float(v) for v in high]


async def _words(ctx: Context, *texts: tuple[str, str, list[float]]) -> list[str]:
    """Single texts (words, layer, place), drawn in one call."""
    ops = [{"type": "text", "position": at, "text": words, "height": 100, "layer": layer} for words, layer, at in texts]
    return await drawn(ctx, *ops)


def _line(start: list[float], end: list[float], layer: str) -> dict[str, Any]:
    return {"type": "line", "start": start, "end": end, "layer": layer}


def _circle(centre: list[float], radius: float, layer: str) -> dict[str, Any]:
    return {"type": "circle", "center": centre, "radius": radius, "layer": layer}


# ---------------------------------------------------------------------------
# BR, BV, BW
# ---------------------------------------------------------------------------


@in_its_own_drawing
@ends_on_model
async def br3_a_copied_sheet_previews_with_close_ups(ctx: Context) -> str:
    o = lc.origin("BR3")
    await drawn(ctx, {"type": "rectangle", "corner1": _at(o), "corner2": _at(o, 8000, 5000)}, _circle(_at(o, 4000, 2500), 1500, "0"))
    await sheet(ctx, "LC-BR3")
    await viewport(ctx, "LC-BR3", _at(o, 4000, 2500), [380.0, 300.0], (640.0, 480.0))
    await _to_tab(ctx, "LC-BR3")
    frame = [{"type": "rectangle", "corner1": [20, 10], "corner2": [831, 584]},
             {"type": "rectangle", "corner1": [721, 10], "corner2": [831, 584]}]
    words = [{"type": "text", "position": [726, 20 + 15 * n], "text": f"TITLE BLOCK LINE {n}", "height": 3.5} for n in range(30)]
    await drawn(ctx, *frame, *words, space="paper")
    await _to_tab(ctx, "Model")
    made = await data(ctx, sheets.autocad_create_layout(name="LC-BR3-COPY", copy_from="LC-BR3"))
    expect(made.get("created") is True, f"the copy was not made: {str(made)[:140]}")
    await _to_tab(ctx, "LC-BR3-COPY")
    pictures, info = await picture(ctx, layout="LC-BR3-COPY", detail=2)
    expect("nothing drawn" not in str(info).lower(), f"the preview of the copy says nothing is drawn: {str(info)[:220]}")
    expect(len(pictures) == 5, f"{len(pictures)} pictures came back, not the whole sheet and four close-ups")
    expect(lc.ink(pictures[0]) is not None, "the picture of the whole copy is one colour")
    note = info.get("extents_note")
    return ("a sheet copied with its viewport, frame and 30 title lines gave five pictures, the first with something in it, "
            f"and no 'nothing drawn'. extents_note: {str(note)[:200] if note else 'none'}. Not looked at: what the close-ups show")


@in_its_own_drawing
async def bv2_each_type_name_finds_its_own_object(ctx: Context) -> str:
    o = lc.origin("BV2")
    box = str((await data(ctx, solids.autocad_add_solid(shape="box", base=_at(o), length=1000, width=1000, height=500)))["handle"])
    flat = await by_hand_solid(ctx, [_at(o, 3000, 0), _at(o, 4000, 0), _at(o, 3000, 800), _at(o, 4000, 800)])
    multi = str((await data(ctx, drafting.autocad_draw_multiline(points=[_at(o, 6000, 0), _at(o, 8000, 0)], scale=200)))["handle"])
    arc_dim = await by_hand_arc_dimension(ctx, _at(o, 10000, 0), _at(o, 11000, 0), _at(o, 10000, 1000), _at(o, 10900, 900))
    mine = {"3D box": box, "flat SOLID": flat, "multiline": multi, "arc-length dimension": arc_dim}
    types = {what: str((await entity(ctx, handle)).get("type")) for what, handle in mine.items()}
    expect(len(set(types.values())) == 4, f"the four objects do not have four type names: {types}")
    for what, handle in mine.items():
        found = await data(ctx, query.autocad_list_entities(entity_type=types[what], limit=100))
        handles = [str(e["handle"]) for e in found.get("entities") or []]
        expect(handles == [handle], f"listing type '{types[what]}' finds {handles}, not only the {what} {handle}")
    only = await data(ctx, query.autocad_list_entities(entity_type="solid", limit=100))
    expect([str(e["handle"]) for e in only.get("entities") or []] == [flat], f"'solid' finds {only.get('entities')}, not only the flat one")
    return (f"type names {types}; listing each name finds exactly its own object and 'solid' only the flat one. The names were "
            "read with autocad_get_entity: autocad_get_selection was not read (a script cannot be sure of the selection)")


@in_its_own_drawing
async def bv6_a_wildcard_search_gives_one_line_a_text(ctx: Context) -> str:
    o = lc.origin("BV6")
    await _words(ctx, ("DN50", "LC-BV6-A", _at(o)), ("DN65", "LC-BV6-A", _at(o, 0, 300)), ("SEE DN50", "LC-BV6-A", _at(o, 0, 600)),
                 ("DN100 FLOW", "LC-BV6-B", _at(o, 0, 900)))
    said = []
    for layer, want in ((None, ["DN100 FLOW", "DN50", "DN65"]), ("LC-BV6-A", ["DN50", "DN65"])):
        asked = {} if layer is None else {"layer": layer}
        out = await data(ctx, query.autocad_find_text(query="DN*", match="wildcard", compact=True, limit=500, **asked))
        rows = [str(r) for r in out.get("rows") or []]
        texts = sorted(r.rsplit("|", 1)[-1].strip() for r in rows)
        where = f"on {layer}" if layer else "in the drawing"
        expect(out.get("total_matching") == len(want), f"{where}: total_matching is {out.get('total_matching')}, not {len(want)}")
        expect(texts == want, f"{where}: the lines are {rows}, not one each for {want}")
        said.append(f"{where}: {len(rows)} lines, total_matching {len(want)}")
    return "; ".join(said) + ". 'SEE DN50', which only holds DN, is not listed"


@in_its_own_drawing
@with_light_units
async def bw5_a_light_inside_a_block(ctx: Context) -> str:
    o = lc.origin("BW5")
    inside = await _new_light(ctx, kind="point", position=[*_at(o), 0], intensity=1500)
    await data(ctx, blocks.autocad_make_block(name="LC-BW5-LAMP", handles=[inside], base_point=_at(o)))
    for dx in (3000, 6000):
        await data(ctx, draw.autocad_insert_block(block_name="LC-BW5-LAMP", position=_at(o, dx)))
    listed = await data(ctx, lighting.autocad_list_lights())
    found = [r for r in listed.get("lights") or [] if r.get("block") == "LC-BW5-LAMP"]
    expect(len(found) == 1 and found[0].get("inserts") == 3, f"the light in the block reads {found}, not one light with 3 inserts")
    inside = str(found[0]["handle"])
    await data(ctx, lighting.autocad_change_light(lights=[inside], kelvin=4000))
    row = await _light(ctx, inside)
    expect(near(row.get("kelvin"), 4000, 1) and row.get("inserts") == 3, f"after kelvin=4000 it reads {row}")
    aim = await do(ctx, lighting.autocad_change_light(lights=[inside], target=[*_at(o, 500, 500), 0]))
    refused(aim, "LC-BW5-LAMP", "aiming a light inside a block")
    locked = await _new_light(ctx, kind="point", position=[*_at(o, 9000), 0], intensity=1500, layer="LC-BW5-LOCKED")
    before = await _light(ctx, locked)
    await lc.by_hand_lock(ctx, "LC-BW5-LOCKED")
    try:
        dimmed = await do(ctx, lighting.autocad_change_light(lights=[locked], intensity=500))
        said = refused(dimmed, "lock", "changing a light on a locked layer")
    finally:
        await lc.by_hand_lock(ctx, "LC-BW5-LOCKED", False)
    after, still = await _light(ctx, locked), await _light(ctx, inside)
    expect(near(after.get("intensity"), before.get("intensity"), 1e-3), f"the locked light went from {before.get('intensity')} to {after.get('intensity')}")
    expect(near(still.get("kelvin"), 4000, 1), f"after the refusals the block's light reads {still.get('kelvin')} K")
    return ("the light in a block with 3 inserts reads 4000 K (one definition, so all three); aiming it was refused naming the block; "
            f"the light on the locked layer was refused and unchanged: {said[:120]}. Not looked at: the colour on screen or in a render")


# ---------------------------------------------------------------------------
# CI - blocks on sheets, MText formats, the UCS, names
# ---------------------------------------------------------------------------


@in_its_own_drawing
@ends_on_model
async def ci2_a_block_made_on_a_sheet_stays_there(ctx: Context) -> str:
    await sheet(ctx, "LC-CI2")
    await _to_tab(ctx, "LC-CI2")
    circle, line = await drawn(ctx, _circle([100, 100], 20, "0"), _line([140, 80], [200, 120], "0"), space="paper")
    before = await _count(ctx)
    made = await data(ctx, blocks.autocad_make_block(name="LC-CI2-BLK", handles=[circle, line], base_point=[80, 80]))
    block = str(made.get("handle"))
    expect(made.get("space") == "LC-CI2", f"'space' reads {made.get('space')}, not the sheet LC-CI2")
    expect(await owner_of(ctx, block) == "LC-CI2", "the block is not on the sheet")
    expect(await _count(ctx) == before, f"model space went from {before} objects to {await _count(ctx)}")
    ent = await entity(ctx, block)
    expect(ent.get("block_name") == "LC-CI2-BLK", f"it is the block {ent.get('block_name')}")
    low, high = _box_of(ent)
    expect(near_point(low, [80, 80], 0.01) and near_point(high, [200, 120], 0.01), f"the block spans {low} to {high}, not (80,80) to (200,120)")
    expect(not await lc.exists(circle) and not await lc.exists(line), "the circle or the line is still there beside the block")
    await lc.by_hand_undo(ctx)
    expect(await lc.exists(circle) and await lc.exists(line), "one Undo did not bring both the circle and the line back")
    expect(not await lc.exists(block), "one Undo left the block on the sheet as well")
    return ("made from a circle and a line on a sheet: the block is on that sheet over the same extents, model space has as many "
            "objects as before, 'space' names the sheet, and one Ctrl+Z brought both back and took the block")


@in_its_own_drawing
@ends_on_model
async def ci3_a_block_is_refused_before_anything_is_made(ctx: Context) -> str:
    await sheet(ctx, "LC-CI3")
    await _to_tab(ctx, "LC-CI3")
    free, shut = await drawn(ctx, _circle([100, 100], 20, "0"), _line([140, 80], [200, 120], "LC-CI3-LOCKED"), space="paper")
    (in_model,) = await drawn(ctx, _circle(_at(lc.origin("CI3")), 50, "0"))
    await lc.by_hand_lock(ctx, "LC-CI3-LOCKED")
    try:
        first = await do(ctx, blocks.autocad_make_block(name="LC-CI3-BLK", handles=[free, shut], base_point=[80, 80]))
        refused(first, "LC-CI3-LOCKED", "a block with an object on a locked layer")
    finally:
        await lc.by_hand_lock(ctx, "LC-CI3-LOCKED", False)
    second = await do(ctx, blocks.autocad_make_block(name="LC-CI3-BLK", handles=[free, in_model], base_point=[80, 80]))
    refused(second, "space", "a block from a sheet object and a model object")
    names = [n.lower() for n in await lc.names_in(ctx, "Blocks")]
    expect("lc-ci3-blk" not in names, "a refused block is in the drawing's block list")
    for handle in (free, shut, in_model):
        expect(await lc.exists(handle), f"the refusals erased the object {handle}")
    return ("refused with an object on a locked layer (the layer named) and with one object from model space (the two spaces "
            "said); no block LC-CI3-BLK in the drawing and all three objects still there")


@in_its_own_drawing
@ends_on_model
async def ci4_place_along_and_labels_stay_on_the_sheet(ctx: Context) -> str:
    await lc.by_hand_block(ctx, "LC-CI4-DOT", [{"kind": "circle", "at": (0, 0, 0), "radius": 4}])
    await sheet(ctx, "LC-CI4")
    await _to_tab(ctx, "LC-CI4")
    (line,) = await drawn(ctx, _line([50, 100], [350, 100], "0"), space="paper")
    before = await _count(ctx)
    placed = await data(ctx, geometry_tools.autocad_place_along(path_handle=line, block_name="LC-CI4-DOT", count=3))
    expect(placed.get("placed") == 3 and placed.get("space") == "LC-CI4", f"place along answered {str(placed)[:200]}")
    for handle, x in zip(placed["handles"], (100, 200, 300), strict=True):
        ent = await entity(ctx, str(handle))
        expect(near_point(ent.get("insertion_point"), [x, 100], 0.01), f"a block is at {ent.get('insertion_point')}, not at ({x}, 100)")
        expect(await owner_of(ctx, str(handle)) == "LC-CI4", f"a block is not on the sheet: {handle}")
    labels = await data(ctx, geometry_tools.autocad_label_segment_lengths(handles=[line], height=5, offset=2, precision=0))
    expect(labels.get("labels") == 1, f"{labels.get('labels')} labels for one segment")
    label = str(labels["items"][0]["handle"])
    ent = await entity(ctx, label)
    low, high = _box_of(ent)
    expect(ent.get("text") == "300", f"the label of a 300 line reads {ent.get('text')}")
    clear = min(abs(low[1] - 100), abs(high[1] - 100))
    # Bottom alignment keeps room for letter tails, a third of the height, below the digits.
    expect(near((low[0] + high[0]) / 2, 200, 3) and near(clear, 2 + 5 / 3, 0.5),
           f"the label spans {low} to {high}, not centred over x 200 and 2 (and room for tails) clear of the line at y 100")
    expect(await owner_of(ctx, label) == "LC-CI4", "the label is not on the sheet")
    expect(await _count(ctx) == before, "something was added to model space")
    return ("three blocks at x 100, 200 and 300 on the sheet's line and one label '300' over its middle, all on the sheet; "
            "model space has as many objects as before")


@in_its_own_drawing
async def ci6_replacing_in_mtext_keeps_height_and_colour(ctx: Context) -> str:
    o = lc.origin("CI6")
    room = str((await data(ctx, draw.autocad_add_mtext(text=r"{\H25;ROOM 25}", position=_at(o), width=2000, height=10)))["handle"])
    unit = str((await data(ctx, draw.autocad_add_mtext(text=r"FCU-{\C1;01}", position=_at(o, 0, 500), width=2000, height=10)))["handle"])
    first = await data(ctx, text_tools.autocad_find_replace_text(find="25", replace="30"))
    text = await _text_of(ctx, room)
    expect(first.get("replaced") == 1, f"25 to 30 replaced {first.get('replaced')}, not 1")
    expect("ROOM 30" in text and r"\H25;" in text, f"the room reads {text!r}: not ROOM 30 in the height it had")
    second = await data(ctx, text_tools.autocad_find_replace_text(find="FCU-01", replace="AHU-07"))
    text = await _text_of(ctx, unit)
    expect(second.get("replaced") == 1 and second.get("across_format") == 1,
           f"FCU-01 answered replaced {second.get('replaced')}, across_format {second.get('across_format')}")
    expect("AHU-07" in text, f"the unit reads {text!r}, not AHU-07 in one piece")
    expect(not _red_at(text, text.index("AHU-07")), f"AHU-07 is inside the red part: {text!r}, but FCU was not red")
    return (f"25 to 30 gave ROOM 30 still inside \\H25; (the code untouched); FCU-01 to AHU-07 gave {text!r}, AHU-07 outside the "
            "red format as FCU was, across_format 1. Read from the text's codes, not looked at on screen")


def _red_at(raw: str, index: int) -> bool:
    """Whether the character at ``index`` of an MText's codes is drawn in colour 1."""
    stack, i = [False], 0
    while i < index:
        colour = re.match(r"\\C(\d+);", raw[i:])
        if colour:
            stack[-1] = colour.group(1) == "1"
            i += len(colour.group(0))
        elif raw[i] == "\\":
            i += 2
        else:
            if raw[i] == "{":
                stack.append(stack[-1])
            elif raw[i] == "}" and len(stack) > 1:
                stack.pop()
            i += 1
    return stack[-1]


@in_its_own_drawing
async def ci8_a_batch_on_a_raised_ucs_keeps_its_shapes(ctx: Context) -> str:
    o = lc.origin("CI8")
    square = [_at(o, 3000, 0), _at(o, 3500, 0), _at(o, 3500, 500), _at(o, 3000, 500)]
    ops = [
        {"type": "rectangle", "corner1": _at(o), "corner2": _at(o, 1000, 500), "bulges": [1, 1, 1, 1], "elevation": 100},
        {"type": "polyline", "points": [_at(o, 1500, 0), _at(o, 2000, 0), _at(o, 2000, 500)], "elevation": 100},
        {"type": "hatch", "points": square, "elevation": 100},
    ]
    wanted = ((_at(o), _at(o, 1000, 500)), (_at(o, 1500, 0), _at(o, 2000, 500)), (square[0], square[2]))
    said = []
    for coords, z in (("world", 100), ("ucs", 1100)):
        if coords == "ucs":
            await data(ctx, coordinates.autocad_set_ucs(mode="origin", origin=[0, 0, 1000]))
        try:
            out = await data(ctx, batch.autocad_batch_draw(operations=ops, coords=coords))
        finally:
            if coords == "ucs":
                await data(ctx, coordinates.autocad_set_ucs(mode="world"))
        expect(out.get("created") == 3, f"{coords}: {out.get('created')} of 3 drawn")
        expect("bulges" in str(out.get("not_used")), f"{coords}: bulges is not named as not used: {out.get('not_used')}")
        for handle, (low, high), what in zip(out["handles"], wanted, ("rectangle", "polyline", "hatch"), strict=True):
            ent = await entity(ctx, str(handle))
            got_low, got_high = _box_of(ent)
            expect(near_point(got_low, [*low, z], 0.01) and near_point(got_high, [*high, z], 0.01),
                   f"{coords}: the {what} spans {got_low} to {got_high}, not {low} to {high} at Z {z}")
            if what == "rectangle":
                expect(ent.get("vertex_count") == 4 and near(ent.get("length"), 3000, 0.01),
                       f"{coords}: the rectangle has {ent.get('vertex_count')} corners and is {ent.get('length')} round, not square cornered (3000)")
        said.append(f"{coords}: three shapes at Z {z}, the rectangle 4 corners and 3000 round, bulges named as not used")
    return "; ".join(said)


@in_its_own_drawing
async def ci9_an_old_style_polyline_has_its_four_corners(ctx: Context) -> str:
    o = lc.origin("CI9")
    corners = [_at(o), _at(o, 1000, 0), _at(o, 1000, 600), _at(o, 0, 600)]
    handle = await by_hand_2d_polyline(ctx, corners)
    ent = await entity(ctx, handle)
    got = ent.get("vertices") or []
    expect(ent.get("type") == "polyline2d", f"it reads as a {ent.get('type')}, not polyline2d")
    expect(len(got) == 4 and all(near_point(g, c, 1e-3) for g, c in zip(got, corners, strict=True)),
           f"the vertices read {got}, not the four corners {corners}")
    return ("an old-style 2D polyline (AcDb2dPolyline, made over COM, not with PLINE at PLINETYPE 0) reads as four vertices with "
            "the drawing's own x and y")


@in_its_own_drawing
async def ci10_a_layer_name_with_a_dot_is_a_name(ctx: Context) -> str:
    o = lc.origin("CI10")
    dot, dash = await _words(ctx, ("25", "M.DUCT", _at(o)), ("25", "M-DUCT", _at(o, 0, 500)))
    for layer, after in (("M.DUCT", ("30", "25")), ("M?DUCT", ("30", "30"))):
        out = await data(ctx, text_tools.autocad_find_replace_text(find="25", replace="30", layer=layer))
        read = (await _text_of(ctx, dot), await _text_of(ctx, dash))
        expect(out.get("replaced") == 1 and read == after,
               f"layer={layer}: replaced {out.get('replaced')}, the texts on M.DUCT and M-DUCT read {read}, not {after}")
    return "layer='M.DUCT' changed only the text on M.DUCT; layer='M?DUCT' then changed the one on M-DUCT"


@in_its_own_drawing
async def ci11_count_leaves_labels_and_tables_out_and_says_so(ctx: Context) -> str:
    o = lc.origin("CI11")
    await _words(ctx, ("DN50", "0", _at(o)))
    await data(ctx, annotate.autocad_add_multileader(landing=_at(o, 1500, 1500), arrows=[_at(o, 1000, 1000)], text="DN50", height=100))
    await data(ctx, annotate.autocad_add_table(position=_at(o, 4000, 2000), rows=[["DN50"]]))
    counted = await data(ctx, text_tools.autocad_count_text(pattern="DN50"))
    left = " ".join(str(n) for n in counted.get("not_counted") or []).lower()
    expect(counted.get("total") == 1, f"autocad_count_text counts {counted.get('total')}, not the one text")
    expect("multileader" in left and "table" in left, f"not_counted does not name the labels and tables: {counted.get('not_counted')}")
    found = await data(ctx, query.autocad_find_text(query="DN50"))
    sources = sorted(str(m.get("source")) for m in found.get("matches") or [])
    expect(found.get("total_matching") == 3 and sources == ["mleader", "table", "text"],
           f"autocad_find_text finds {found.get('total_matching')} in {sources}, not the text, the label and the table")
    return "the count is 1 and not_counted names multileaders and tables; the search finds the text, the multileader and the table"


@in_its_own_drawing
async def ci12_a_name_with_a_slash_is_refused(ctx: Context) -> str:
    o = lc.origin("CI12")
    (line,) = await drawn(ctx, _line(_at(o), _at(o, 1000, 0), "0"))
    await lc.by_hand_block(ctx, "LC-CI12-DOT", [{"kind": "circle", "at": (0, 0, 0), "radius": 40}])
    before = await _count(ctx)
    raw = await do(ctx, blocks.autocad_make_block(name="LC-CI12-POST", handles=[line], base_point=_at(o), layer="A/B"))
    refused(raw, "A/B", "making a block on layer A/B")
    raw = await do(ctx, geometry_tools.autocad_place_along(path_handle=line, block_name="LC-CI12-POST", count=2, layer="A/B"))
    refused(raw, "LC-CI12-POST", "placing the block that was never made")
    raw = await do(ctx, geometry_tools.autocad_place_along(path_handle=line, block_name="LC-CI12-DOT", count=2, layer="A/B"))
    refused(raw, "A/B", "placing a block on layer A/B")
    points = [{"type": "point", "position": _at(o, 0, 500), "layer": "LC-CI12-NEW-A"},
              {"type": "point", "position": _at(o, 500, 500), "layer": "B/AD"}]
    raw = await do(ctx, batch.autocad_batch_draw(operations=points))
    refused(raw, "B/AD", "a batch with a point on layer B/AD")
    expect(await _count(ctx) == before, f"model space went from {before} objects to {await _count(ctx)}")
    expect(await lc.exists(line), "the line went")
    expect("lc-ci12-post" not in [n.lower() for n in await lc.names_in(ctx, "Blocks")], "the block LC-CI12-POST is in the drawing")
    expect(not await lc.has_layer(ctx, "LC-CI12-NEW-A"), "the refused batch left the layer LC-CI12-NEW-A behind")
    return ("make_block and place_along refused layer A/B and batch_draw refused B/AD; nothing drawn, no block POST, no layer "
            "NEW-A. place_along with the never-made name is refused for the name, so its layer check was made with a second block")


# ---------------------------------------------------------------------------
# CJ - layers, page setups, exposure
# ---------------------------------------------------------------------------


async def cj1_deleting_a_dot_layer_leaves_the_dash_one(ctx: Context) -> str:
    o = lc.origin("CJ1")
    ops = [_line(_at(o, 0, 100 * n), _at(o, 500, 100 * n), layer)
           for n, layer in enumerate(("LC-CJ1.DUCT", "LC-CJ1.DUCT", "LC-CJ1-DUCT", "LC-CJ1-DUCT"))]
    dot1, dot2, dash1, dash2 = await drawn(ctx, *ops)
    listed = await data(ctx, layers.autocad_list_layers(include_entity_counts=True, name="LC-CJ1?DUCT"))
    counts = {r.get("name"): r.get("entity_count") for r in listed.get("layers") or []}
    expect(counts == {"LC-CJ1.DUCT": 2, "LC-CJ1-DUCT": 2}, f"the two layers count {counts}, not 2 each")
    out = await data(ctx, layers.autocad_delete_layer(name="LC-CJ1.DUCT", delete_contents=True, confirm=True))
    expect(out.get("deleted") is True and out.get("entities_deleted") == 2, f"delete answered {str(out)[:200]}")
    expect(not await lc.has_layer(ctx, "LC-CJ1.DUCT") and await lc.has_layer(ctx, "LC-CJ1-DUCT"), "the wrong layer went, or neither")
    gone = [not await lc.exists(h) for h in (dot1, dot2)]
    stay = [await lc.exists(h) for h in (dash1, dash2)]
    expect(all(gone) and all(stay), f"the dot lines gone: {gone}; the dash lines still there: {stay}")
    return "each counted 2; only the layer with the dot and its two lines went, the dash layer and its two lines stayed"


async def cj2_a_use_inside_a_block_stops_the_delete(ctx: Context) -> str:
    o = lc.origin("CJ2")
    await lc.by_hand_layer(ctx, "LC-CJ2-DUCT")
    await lc.by_hand_block(ctx, "LC-CJ2-BLK", [{"kind": "line", "layer": "LC-CJ2-DUCT", "at": (0, 0, 0), "to": (100, 0, 0)}])
    (line,) = await drawn(ctx, _line(_at(o), _at(o, 500, 0), "LC-CJ2-DUCT"))
    looked = await data(ctx, layers.autocad_delete_layer(name="LC-CJ2-DUCT", delete_contents=True))
    expect(looked.get("deleted") is False and "LC-CJ2-BLK" in str(looked.get("cannot_delete")),
           f"the preview does not name the block in cannot_delete: {str(looked)[:220]}")
    raw = await do(ctx, layers.autocad_delete_layer(name="LC-CJ2-DUCT", delete_contents=True, confirm=True))
    said = refused(raw, "Nothing was changed", "deleting a layer used inside a block")
    expect(await lc.exists(line), "the refused delete erased the line in model space")
    expect(await lc.has_layer(ctx, "LC-CJ2-DUCT"), "the layer is gone")
    return f"the preview names the block in cannot_delete; confirmed, it is refused ('{said[:100]}'), the line and the layer are still there"


async def cj5_a_layer_is_made_whole_or_not_at_all(ctx: Context) -> str:
    raw = await do(ctx, layers.autocad_create_layer(name="LC-CJ5-BAD", linetype="LC-NO-SUCH-LINETYPE"))
    refused(raw, "LC-NO-SUCH-LINETYPE", "a layer with a linetype that does not exist")
    expect(not await lc.has_layer(ctx, "LC-CJ5-BAD"), "the refused call left its layer behind")
    made = await data(ctx, layers.autocad_create_layer(name="LC-CJ5", linetype="HIDDEN"))
    expect(made.get("created") is True, f"the second layer answered {str(made)[:160]}")
    linetype = str(await lc.layer_property(ctx, "LC-CJ5", "Linetype"))
    expect(linetype.upper() == "HIDDEN", f"the new layer has the linetype {linetype}")
    was = await lc.by_hand_variable(ctx, "CLAYER", "LC-CJ5")
    try:
        again = await data(ctx, layers.autocad_create_layer(name="LC-CJ5", linetype="HIDDEN"))
    finally:
        await lc.by_hand_variable(ctx, "CLAYER", was)
    expect(again.get("created") is False and again.get("current") is True,
           f"for the layer that was current: created {again.get('created')}, current {again.get('current')}")
    return "the unknown linetype made no layer; HIDDEN made one with it; asked again while current it answers created false, current true"


async def cj6_a_locked_layer_is_one_failure_not_all(ctx: Context) -> str:
    o = lc.origin("CJ6")
    free, shut = await drawn(ctx, _line(_at(o), _at(o, 500, 0), "LC-CJ6"), _line(_at(o, 0, 200), _at(o, 500, 200), "LC-CJ6-LOCKED"))
    await lc.by_hand_lock(ctx, "LC-CJ6-LOCKED")
    try:
        out = await data(ctx, modify.autocad_modify_entity(handles=[free, shut], color="red"))
        failed = out.get("failed") or []
        expect(out.get("modified") == 1 and out.get("handles") == [free], f"colour: modified {out.get('modified')} {out.get('handles')}")
        expect([f.get("handle") for f in failed] == [shut] and "LC-CJ6-LOCKED" in str(failed[0].get("reason")),
               f"colour: failed reads {failed}, not the locked line with its layer's name")
        colours = [(await entity(ctx, h)).get("color") for h in (free, shut)]
        expect(colours == [1, 256], f"the colours read {colours}, not red and By Layer")
        mirrored = await data(ctx, modify.autocad_mirror_entities(
            handles=[free, shut], axis_point1=_at(o, 1000, 0), axis_point2=_at(o, 1000, 1000), delete_original=True))
        expect(mirrored.get("originals_deleted") is False and shut in (mirrored.get("originals_kept") or []),
               f"mirror answered originals_deleted {mirrored.get('originals_deleted')}, kept {mirrored.get('originals_kept')}")
        expect(await lc.exists(shut) and not await lc.exists(free), "the locked line went, or the free one stayed")
    finally:
        await lc.by_hand_lock(ctx, "LC-CJ6-LOCKED", False)
    return ("colour: one line red, the other in failed with the locked layer's name and still By Layer; mirror: originals_deleted "
            "false, the locked line in originals_kept and still there, the free original gone")


@in_its_own_drawing
async def cj8_a_refused_page_setup_leaves_both_sheets(ctx: Context) -> str:
    names = ["LC-CJ8-A", "LC-CJ8-B"]
    for name in names:
        await sheet(ctx, name)
    before = await lc.page_setups(ctx, names)
    raw = await do(ctx, sheets.autocad_page_setup(
        layouts=[names[0], names[0], names[1]], paper_size="A3", orientation="portrait", plot_style_table="lc-no-such.ctb"))
    refused(raw, "lc-no-such", "a page setup with a plot style that does not exist")
    after = await lc.page_setups(ctx, names)
    for name in names:
        changed = {k: (v, after.get(name, {}).get(k)) for k, v in before[name].items() if after.get(name, {}).get(k) != v}
        expect(before[name] and not changed, f"{name} reads differently after the refusal: {changed}")
    return (f"refused for lc-no-such.ctb (asked with A3 portrait, one sheet named twice); both sheets read the same "
            f"{len(before[names[0]])} page setup values as before")


async def cj10_a_wrong_linetype_or_layer_draws_no_line(ctx: Context) -> str:
    o = lc.origin("CJ10")
    before = await _count(ctx)
    raw = await do(ctx, draw.autocad_draw_line(start=_at(o), end=_at(o, 500, 0), linetype="HIDEN"))
    refused(raw, "HIDEN", "a line with linetype HIDEN")
    raw = await do(ctx, draw.autocad_draw_line(start=_at(o), end=_at(o, 500, 0), layer="A/B"))
    refused(raw, "A/B", "a line on layer A/B")
    expect(await _count(ctx) == before, f"model space went from {before} objects to {await _count(ctx)} after two refusals")
    expect(not await lc.has_layer(ctx, "LC-CJ10"), "the layer LC-CJ10 was there before the row drew on it")
    made = await data(ctx, draw.autocad_draw_line(start=_at(o), end=_at(o, 500, 0), linetype="HIDDEN", layer="LC-CJ10"))
    ent = await entity(ctx, str(made["handle"]))
    expect(str(ent.get("linetype")).upper() == "HIDDEN" and ent.get("layer") == "LC-CJ10",
           f"the line reads linetype {ent.get('linetype')} on layer {ent.get('layer')}")
    expect(await _count(ctx) == before + 1, "not exactly one line was added")
    return ("HIDEN and layer A/B were refused with no line drawn; HIDDEN on a new layer gave one line with that linetype on that "
            "layer. Not looked at: whether the dashes show at the drawing's linetype scale")


def _number(value: float) -> str:
    return f"{float(value):g}"


async def cj11_the_exposure_line_names_the_variable(ctx: Context) -> str:
    read = await _value(ctx, "EXPVALUE")
    if read is None:
        raise Refused("AutoCAD gave no EXPVALUE, so there is nothing to set and put back")
    was = float(read)
    start = 8.0 if near(was, 12.0) else was
    try:
        if start != was:
            await data(ctx, lighting.autocad_set_render_exposure(exposure=start))
        raw = await do(ctx, lighting.autocad_set_render_exposure(exposure=12))
        line = lc.first_line(raw)
        expect(near(float(await _value(ctx, "EXPVALUE")), 12.0, 1e-6), "EXPVALUE did not become 12")
        expect("exposure" in line.lower() and _number(start) in line and "12" in line,
               f"the first line does not name the exposure and both values: {line[:240]}")
        second = lc.first_line(await do(ctx, lighting.autocad_set_render_exposure(exposure=12)))
        expect(second.startswith("NOTHING CHANGED"), f"the same value again answers: {second[:200]}")
        await data(ctx, lighting.autocad_set_render_exposure(exposure=start))
        back = float(await _value(ctx, "EXPVALUE"))
        expect(near(back, start, 1e-6), f"put back, EXPVALUE reads {back}, not {start}")
    finally:
        await lc.by_hand_variable(ctx, "EXPVALUE", was)
    return f"'{line[:160]}', then '{second[:100]}'; put back, EXPVALUE reads {_number(start)}"


async def cj12_the_current_layer_will_not_freeze(ctx: Context) -> str:
    duct, pipe = "LC-CJ12-DUCT", "LC-CJ12-PIPE"
    for name in (duct, pipe):
        await lc.by_hand_layer(ctx, name)
    was = await lc.by_hand_variable(ctx, "CLAYER", duct)
    try:
        out = await data(ctx, layers.autocad_set_layer_state(name="LC-CJ12-*", frozen=True))
        failed = out.get("failed") or []
        expect([f.get("name") for f in failed] == [duct] and "current" in str(failed[0].get("reason")).lower(),
               f"frozen: failed reads {failed}, not the current layer for being current")
        expect("current" in str(out.get("hint")).lower(), f"frozen: no hint about the current layer: {out.get('hint')}")
        frozen = [await lc.layer_property(ctx, n, "Freeze") for n in (pipe, duct)]
        expect(frozen == [True, False], f"Freeze reads {frozen} for {pipe} and {duct}")
        off = await data(ctx, layers.autocad_set_layer_state(name="LC-CJ12-*", on=False))
        on = [await lc.layer_property(ctx, n, "LayerOn") for n in (pipe, duct)]
        expect(on[0] is False, f"off: {pipe} still reads on")
        expect(on[1] is False or duct in str(off.get("failed")), f"off: {duct} is on and not in failed: {off.get('failed')}")
    finally:
        await lc.by_hand_variable(ctx, "CLAYER", was)
        await data(ctx, layers.autocad_set_layer_state(name="LC-CJ12-*", on=True, frozen=False))
    took = "AutoCAD turned the current layer off" if on[1] is False else "AutoCAD kept the current layer on, and it is in failed"
    return f"frozen: the other layer froze, the current one is in failed with the hint. Off: {took}"


# ---------------------------------------------------------------------------
# CK - what "undo that" takes
# ---------------------------------------------------------------------------


async def _circle_by_heron(ctx: Context, centre: list[float]) -> str:
    return str((await data(ctx, draw.autocad_draw_circle(center=centre, radius=100)))["handle"])


async def _undo_refused(ctx: Context, words: str, what: str) -> str:
    return refused(await do(ctx, activity.autocad_undo_last()), words, what)


async def ck8_a_variable_after_the_circle_stops_the_undo(ctx: Context) -> str:
    circle = await _circle_by_heron(ctx, _at(lc.origin("CK8")))
    was = float(await _value(ctx, "DIMSCALE"))
    try:
        await data(ctx, document.autocad_set_variable(name="DIMSCALE", value=was + 1))
        said = await _undo_refused(ctx, "came after it", "undo after a system variable was set")
        expect("'Write System Variable'" in said, f"the refusal does not name the variable setting: {said[:200]}")
        expect(await lc.exists(circle), "the circle is gone")
    finally:
        await lc.by_hand_variable(ctx, "DIMSCALE", was)
    return f"refused: '{said[:160]}'; the circle is still there"


async def ck10_a_bad_linetype_is_refused_in_the_first_line(ctx: Context) -> str:
    raw = await do(ctx, layers.autocad_create_layer(name="LC-CK10", linetype="LC-NO-SUCH-LINETYPE"))
    line = lc.first_line(raw)
    expect(line.startswith("REFUSED"), f"the first line is not REFUSED: {str(body(raw) if not line else line)[:200]}")
    expect(not await lc.has_layer(ctx, "LC-CK10"), "there is a new layer all the same")
    return f"'{line[:140]}'; no layer LC-CK10"


async def ck13_undoing_a_sequence(ctx: Context) -> str:
    o = lc.origin("CK13")
    before = await _count(ctx)
    steps = [{"tool": "autocad_draw_circle", "args": {"center": _at(o, 500 * n, 0), "radius": 100}} for n in range(3)]
    ran = await data(ctx, sequence.autocad_sequence(steps=steps))
    handles = []
    for step in ran.get("steps") or []:
        answer = step.get("result")
        handles.append(str((lc.parse(answer) if isinstance(answer, str) else answer or {}).get("handle")))
    expect(ran.get("ran") == 3 and len(handles) == 3 and await _count(ctx) == before + 3,
           f"the sequence ran {ran.get('ran')} steps and the drawing has {await _count(ctx) - before} more objects")
    if ctx.padlocks.get("ask_to_keep"):
        out = await data(ctx, activity.autocad_undo_last())
        removed = [str(h) for h in out.get("removed") or []]
        expect(set(handles) <= set(removed), f"'removed' names {removed}, not all of {handles}")
        expect(await _count(ctx) == before, f"{await _count(ctx) - before} of the objects are still there")
        return f"Ask to Keep on: one 'undo that' took all three circles and 'removed' names them. {_other_half(ctx, 'CK13')}"
    said = await _undo_refused(ctx, "Ctrl+Z takes them back one at a time", "undo after a sequence with Ask to Keep off")
    expect(await _count(ctx) == before + 3, "the refused undo took something")
    counts = [before + 3]
    while counts[-1] > before and len(counts) <= 8:
        await lc.by_hand_undo(ctx)
        counts.append(await _count(ctx))
    fell = [a - b for a, b in zip(counts, counts[1:], strict=False)]
    expect(counts[-1] == before and max(fell) == 1, f"Ctrl+Z left these counts: {counts}, not one circle at a time back to {before}")
    return f"Ask to Keep off: refused ('{said[:100]}'), the three stayed, and Ctrl+Z took them one at a time ({len(fell)} presses). {_other_half(ctx, 'CK13')}"


async def ck19_a_file_job_after_the_circle_stops_the_undo(ctx: Context) -> str:
    target = await lc.other_drawing(ctx, "ck19", "ck19.dwg")
    try:
        first = await _circle_by_heron(ctx, [0, 0])
        await data(ctx, document.autocad_save_drawing())
        saved = await _undo_refused(ctx, "came after it", "undo after a save")
        expect("'Save Drawing'" in saved, f"the refusal does not name the save: {saved[:200]}")
        second = await _circle_by_heron(ctx, [500, 0])
        await data(ctx, patterns.autocad_create_linetype(name="LC_CK19_DASH", dashes=[12, -3], folder=str(target.parent)))
        typed = await _undo_refused(ctx, "came after it", "undo after a new linetype")
        expect("'Create A Linetype'" in typed, f"the refusal does not name the linetype: {typed[:200]}")
        expect(await lc.exists(first) and await lc.exists(second), "a refused undo took a circle")
    finally:
        await lc.close_drawing(ctx, target.name)
    return f"both refused, both circles there: after the save '{saved[:120]}'; after the linetype '{typed[:120]}'"


async def ck21_a_reopened_drawing_cannot_be_undone(ctx: Context) -> str:
    target = await lc.other_drawing(ctx, "ck21", "ck21.dwg")
    try:
        circle = await _circle_by_heron(ctx, [0, 0])
        await lc.save_active(ctx)
        await lc.close_drawing(ctx, target.name)
        await lc.open_drawing(ctx, target)
        await data(ctx, document.autocad_status())
        said = await _undo_refused(ctx, "closed", "undo after the drawing was closed and opened again")
        expect(await lc.exists(circle), "the circle is gone")
    finally:
        if target.name in ctx.extra:
            await lc.close_drawing(ctx, target.name)
    return f"saved with AutoCAD's own save, closed and opened again: refused ('{said[:160]}'), the circle still there"


# ---------------------------------------------------------------------------
# CL - searching and measuring
# ---------------------------------------------------------------------------


async def _ahu_four(ctx: Context, o: tuple[float, float]) -> dict[str, list[float]]:
    """AHU-01 as a text, a multileader, a dimension's typed words and a table cell, and in a block inserted twice."""
    await lc.by_hand_block(ctx, "LC-CL-BLK", [{"kind": "text", "text": "AHU-01", "at": (0, 0, 0), "height": 100}])
    for dx in (0, 2000):
        await data(ctx, draw.autocad_insert_block(block_name="LC-CL-BLK", position=_at(o, dx, 6000)))
    at = {"text": _at(o), "mleader": _at(o, 2000, 0), "dimension": _at(o, 4500, -500), "table": _at(o, 7000, 2000)}
    await _words(ctx, ("AHU-01", "0", at["text"]))
    await data(ctx, annotate.autocad_add_multileader(landing=_at(o, 2600, 800), arrows=[at["mleader"]], text="AHU-01", height=100))
    await data(ctx, draw.autocad_add_dimension(point1=_at(o, 4000, 0), point2=_at(o, 5000, 0),
                                               text_position=at["dimension"], text_override="AHU-01"))
    await data(ctx, annotate.autocad_add_table(position=at["table"], rows=[["AHU-01"]]))
    return at


def _four_found(found: dict[str, Any], at: dict[str, list[float]]) -> None:
    matches = found.get("matches") or []
    sources = sorted(str(m.get("source")) for m in matches)
    expect(found.get("total_matching") == 4 and sources == ["dimension", "mleader", "table", "text"],
           f"found {found.get('total_matching')} in {sources}, not one text, mleader, dimension and table")
    for match in matches:
        where, want = match.get("position"), at[str(match.get("source"))]
        tol = 300 if match.get("source") == "dimension" else 0.01
        expect(near_point(where, want, tol), f"the {match.get('source')} is said at {where}, not at {want}")


@in_its_own_drawing
async def cl1_a_search_finds_all_four_kinds(ctx: Context) -> str:
    at = await _ahu_four(ctx, lc.origin("CL1"))
    found = await data(ctx, query.autocad_find_text(query="AHU-01"))
    _four_found(found, at)
    inside = found.get("in_blocks") or {}
    expect("LC-CL-BLK" in (inside.get("names") or []), f"in_blocks does not name the block: {str(inside)[:200]}")
    return ("four matches, text, mleader (at its arrow), dimension (within 300 of where its words were put) and table (at its "
            "corner); in_blocks names LC-CL-BLK")


@in_its_own_drawing
async def cl2_the_text_in_the_block_has_two_copies(ctx: Context) -> str:
    at = await _ahu_four(ctx, lc.origin("CL2"))
    found = await data(ctx, query.autocad_find_text(query="AHU-01", in_blocks=True))
    _four_found(found, at)
    inside = found.get("in_blocks") or {}
    rows = [b for b in inside.get("blocks") or [] if b.get("block") == "LC-CL-BLK"]
    expect(inside.get("searched") is True and len(rows) == 1 and rows[0].get("copies") == 2,
           f"in_blocks does not list LC-CL-BLK with 2 copies: {str(inside)[:240]}")
    return "with in_blocks=true the four matches are the same and in_blocks lists LC-CL-BLK with 2 copies"


@in_its_own_drawing
async def cl5_a_balloon_is_said_not_to_be_searched(ctx: Context) -> str:
    o = lc.origin("CL5")
    at = await _ahu_four(ctx, o)
    await lc.by_hand_block(ctx, "LC-CL5-BALLOON", [{"kind": "text", "text": "AHU-01", "at": (0, 0, 0), "height": 100}])
    await data(ctx, annotate.autocad_add_multileader(landing=_at(o, 9500, 800), arrows=[_at(o, 9000, 0)], block="LC-CL5-BALLOON"))
    found = await data(ctx, query.autocad_find_text(query="AHU-01"))
    _four_found(found, at)
    said = " ".join(str(n) for n in found.get("not_searched") or [])
    expect("1 multileader with a block" in said, f"not_searched does not name the one balloon: {found.get('not_searched')}")
    return f"the four matches as before; not_searched says: {said[:160]}"


async def cl9_measure_leaves_circles_and_splines_out_and_says_so(ctx: Context) -> str:
    o = lc.origin("CL9")
    await drawn(ctx, _line(_at(o), _at(o, 1000, 0), "LC-CL9"), _line(_at(o, 0, 500), _at(o, 2000, 500), "LC-CL9"),
                _circle(_at(o, 3000, 0), 100, "LC-CL9"))
    await data(ctx, drafting.autocad_draw_spline(points=[_at(o, 0, 1000), _at(o, 500, 1000), _at(o, 1000, 1000)], layer="LC-CL9"))
    measured = await data(ctx, query.autocad_measure(layer="LC-CL9"))
    expect(near(measured.get("total_length"), 3000, 0.01), f"autocad_measure gives {measured.get('total_length')}, not the two lines' 3000")
    expect(measured.get("length_not_counted") == {"circle": 1, "spline": 1},
           f"length_not_counted reads {measured.get('length_not_counted')}, not 1 circle and 1 spline")
    total = await data(ctx, takeoff.autocad_total_length(layer="LC-CL9"))
    expect(near(total.get("total_length"), 4628.32, 1.0),
           f"autocad_total_length gives {total.get('total_length')}, not 3000 + 628.32 round the circle + 1000 along the spline")
    return "measure gives 3000 for the two lines and names 1 circle and 1 spline; total_length gives 4628.32 with them"


async def cl10_a_dot_layer_counts_only_itself(ctx: Context) -> str:
    o = lc.origin("CL10")
    ops = [_line(_at(o, 0, 100 * n), _at(o, 1000, 100 * n), "LC-CL10.DUCT") for n in range(2)]
    ops += [_line(_at(o, 0, 1000 + 100 * n), _at(o, 7000, 1000 + 100 * n), "LC-CL10-DUCT") for n in range(3)]
    handles = await drawn(ctx, *ops)
    listed = await data(ctx, query.autocad_list_entities(layer="LC-CL10.DUCT", limit=100))
    mine = sorted(str(e.get("handle")) for e in listed.get("entities") or [])
    expect(listed.get("total_matching") == 2 and mine == sorted(handles[:2]), f"list: {listed.get('total_matching')} objects {mine}")
    measured = await data(ctx, query.autocad_measure(layer="LC-CL10.DUCT"))
    expect(measured.get("entity_count") == 2 and near(measured.get("total_length"), 2000, 0.01),
           f"measure: {measured.get('entity_count')} objects, {measured.get('total_length')} long, not 2 and 2000")
    total = await data(ctx, takeoff.autocad_total_length(layer="LC-CL10.DUCT"))
    expect(near(total.get("total_length"), 2000, 0.01), f"total_length: {total.get('total_length')}, not 2000")
    looked = await data(ctx, modify.autocad_delete_entities(layer="LC-CL10.DUCT"))
    expect(looked.get("deleted") == 0 and looked.get("would_delete") == 2 and list(looked.get("by_layer") or {}) == ["LC-CL10.DUCT"],
           f"delete without confirm: {str(looked)[:200]}")
    for handle in handles:
        expect(await lc.exists(handle), f"a line is gone after a preview: {handle}")
    return "2 from list, measure (2000 long), total_length (2000) and the delete preview, all on LC-CL10.DUCT; all five lines still there"


CHECKS: tuple[Check, ...] = (
    Check("BR3", "BR", "a copied sheet previews with close-ups", br3_a_copied_sheet_previews_with_close_ups),
    Check("BV2", "BV", "each type name finds its own object", bv2_each_type_name_finds_its_own_object),
    Check("BV6", "BV", "a wildcard search gives one line a text", bv6_a_wildcard_search_gives_one_line_a_text),
    Check("BW5", "BW", "a light inside a block, and a locked one", bw5_a_light_inside_a_block, _NEW | _ERASES),
    Check("CI2", "CI", "a block made on a sheet stays there", ci2_a_block_made_on_a_sheet_stays_there, _ERASES),
    Check("CI3", "CI", "a block refused before anything is made", ci3_a_block_is_refused_before_anything_is_made, _ERASES),
    Check("CI4", "CI", "place along and labels stay on the sheet", ci4_place_along_and_labels_stay_on_the_sheet),
    Check("CI6", "CI", "replacing in MText keeps height and colour", ci6_replacing_in_mtext_keeps_height_and_colour),
    Check("CI8", "CI", "a batch on a raised UCS keeps its shapes", ci8_a_batch_on_a_raised_ucs_keeps_its_shapes),
    Check("CI9", "CI", "an old style polyline has four corners", ci9_an_old_style_polyline_has_its_four_corners),
    Check("CI10", "CI", "a layer name with a dot is a name", ci10_a_layer_name_with_a_dot_is_a_name),
    Check("CI11", "CI", "a count leaves labels and tables out", ci11_count_leaves_labels_and_tables_out_and_says_so),
    Check("CI12", "CI", "a name with a slash is refused", ci12_a_name_with_a_slash_is_refused, _ERASES),
    Check("CJ1", "CJ", "deleting a dot layer leaves the dash one", cj1_deleting_a_dot_layer_leaves_the_dash_one, _ERASES),
    Check("CJ2", "CJ", "a use inside a block stops the delete", cj2_a_use_inside_a_block_stops_the_delete, _ERASES),
    Check("CJ5", "CJ", "a layer is made whole or not at all", cj5_a_layer_is_made_whole_or_not_at_all),
    Check("CJ6", "CJ", "a locked layer is one failure, not all", cj6_a_locked_layer_is_one_failure_not_all, _ERASES),
    Check("CJ8", "CJ", "a refused page setup leaves both sheets", cj8_a_refused_page_setup_leaves_both_sheets),
    Check("CJ10", "CJ", "a wrong linetype or layer draws no line", cj10_a_wrong_linetype_or_layer_draws_no_line),
    Check("CJ11", "CJ", "the exposure line names the variable", cj11_the_exposure_line_names_the_variable),
    Check("CJ12", "CJ", "the current layer will not freeze", cj12_the_current_layer_will_not_freeze),
    Check("CK8", "CK", "a variable set after the circle stops the undo", ck8_a_variable_after_the_circle_stops_the_undo, _ADMIN),
    Check("CK10", "CK", "a bad linetype is REFUSED in the first line", ck10_a_bad_linetype_is_refused_in_the_first_line),
    Check("CK13", "CK", "undoing a sequence, Ask to Keep off or on", ck13_undoing_a_sequence, keeps=True),
    Check("CK19", "CK", "a file job after the circle stops the undo", ck19_a_file_job_after_the_circle_stops_the_undo, _PUBLISH),
    Check("CK21", "CK", "a reopened drawing cannot be undone", ck21_a_reopened_drawing_cannot_be_undone, _NEW),
    Check("CL1", "CL", "a search finds all four kinds", cl1_a_search_finds_all_four_kinds),
    Check("CL2", "CL", "the text in the block has two copies", cl2_the_text_in_the_block_has_two_copies),
    Check("CL5", "CL", "a balloon is said not to be searched", cl5_a_balloon_is_said_not_to_be_searched),
    Check("CL9", "CL", "measure names the circles and splines it leaves out", cl9_measure_leaves_circles_and_splines_out_and_says_so),
    Check("CL10", "CL", "a dot layer counts only itself", cl10_a_dot_layer_counts_only_itself),
)

BY_EYE: dict[str, str] = {}
