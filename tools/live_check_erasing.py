"""Live checks for rows that erase and were left by hand only because Heron asked about the erase (AA, AB, AC, AD, AI, AP, AQ, AR, BC, BD, BG).

Run by ``live_check.py``; see ``live_common.py`` for the rules every check keeps.

Every row here needs "Ask before keeping erased objects" off, so no box opens and
no box is looked at. What is left is measured: what was erased, made and counted,
and that the drawing comes back. Where a row is about the box's own answers, one
Ctrl+Z (or autocad_undo_last) stands where the answer that undoes would be, and
the evidence says so.

Between a change and the Ctrl+Z that takes it back, only COM reads are used: a
read through Heron can leave an undo step of its own, which Ctrl+Z would take.
"""

from __future__ import annotations

import math
from collections.abc import Awaitable, Callable
from functools import wraps
from typing import Any
from uuid import uuid4

import live_common as lc
from live_check_open_issues import data, do, drawn, read, refused
from live_common import Check, Context, expect, near, near_point, refusal

from autocad_mcp.core.answers import body
from autocad_mcp.tools import (
    activity,
    arrays,
    blocks,
    cleanup,
    draw,
    draw_extra,
    edit2d,
    geometry_tools,
    layer_states,
    layers,
    modify,
    saved_commands,
    sequence,
    solid_faces,
    solids,
)

Row = Callable[[Context], Awaitable[str]]

_OFF = "The erase question was off, so no box opened and none was looked at"
BOX_VOLUME = 1000 * 600 * 500


def _at(o: tuple[float, float], x: float, y: float) -> list[float]:
    return [o[0] + x, o[1] + y]


def _erased(out: dict[str, Any]) -> int:
    """What the plug-in counted as erased while the job ran."""
    return int((out.get("heron_changes") or {}).get("erased") or 0)


def _counted(out: dict[str, Any], want: int, what: str) -> None:
    expect(_erased(out) == want, f"{what}: the plug-in counted {_erased(out)} erased, not {want}")


def in_its_own_drawing(row: Row) -> Row:
    """The row works in a new metric drawing of the runner's own, closed again without saving."""

    @wraps(row)
    async def run(ctx: Context) -> str:
        name = await lc.fresh(ctx)
        try:
            return await row(ctx)
        finally:
            await lc.close_drawing(ctx, name)

    return run


async def prop(ctx: Context, handle: str, *names: str) -> dict[str, Any]:
    """Properties read over COM, which leaves no undo step."""
    await lc.in_front(ctx)
    return await lc.read_props(handle, list(names))


async def there(ctx: Context, *handles: str) -> list[str]:
    """The ones of these that are in the drawing."""
    await lc.in_front(ctx)
    return [h for h in handles if await lc.exists(h)]


async def undone(ctx: Context, count: int, back: list[str], gone: list[str] | None = None) -> None:
    """One Ctrl+Z: the model space count of before, everything erased back, everything made gone."""
    await lc.by_hand_undo(ctx)
    now = await lc.objects(ctx)
    expect(now == count, f"after one Ctrl+Z model space holds {now} objects, not the {count} from before")
    found = await there(ctx, *back)
    expect(found == back, f"after one Ctrl+Z these are not back: {[h for h in back if h not in found]}")
    left = await there(ctx, *(gone or []))
    expect(not left, f"after one Ctrl+Z these new objects are still there: {left}")


async def length(ctx: Context, handle: str, want: float, what: str, name: str = "Length") -> None:
    got = (await prop(ctx, handle, name)).get(name)
    expect(near(got, want, 1e-3), f"{what} is {got} long, not {want:,.3f}")


async def volume(ctx: Context, handle: str, want: float, what: str, within: float = 1e-6) -> None:
    got = (await prop(ctx, handle, "Volume")).get("Volume")
    expect(near(got, want, want * within), f"{what} has volume {got}, not {want:,.0f}")


async def line(ctx: Context, a: list[float], b: list[float], layer: str) -> str:
    (handle,) = await drawn(ctx, {"type": "line", "start": a, "end": b, "layer": layer})
    return handle


async def block_at(ctx: Context, name: str, at: list[float], half: float) -> str:
    """A square block of side 2 x half round its base point, made by hand, placed with Heron."""
    corners = [[-half, -half, 0], [half, -half, 0], [half, half, 0], [-half, half, 0]]
    await lc.by_hand_block(ctx, name, [{"kind": "line", "at": a, "to": b}
                                       for a, b in zip(corners, corners[1:] + corners[:1], strict=True)])
    return str((await data(ctx, draw.autocad_insert_block(block_name=name, position=at)))["handle"])


async def array_items(ctx: Context, handle: str) -> list[dict[str, Any]]:
    """Where each thing inside an array's own block stands in the drawing: its centre and its turn. COM reads only."""

    def look(doc: Any) -> list[dict[str, Any]]:
        array = doc.HandleToObject(handle)
        block = doc.Blocks.Item(str(array.Name))
        at, base, turn = array.InsertionPoint, block.Origin, float(array.Rotation)
        items = []
        for i in range(int(block.Count)):
            part = block.Item(i)
            low, high = part.GetBoundingBox()
            x, y = ((float(low[n]) + float(high[n])) / 2 - float(base[n]) for n in (0, 1))
            try:
                rotation = float(part.Rotation)
            except Exception:  # noqa: BLE001 - a circle has none
                rotation = None
            items.append({"centre": [float(at[0]) + x * math.cos(turn) - y * math.sin(turn),
                                     float(at[1]) + x * math.sin(turn) + y * math.cos(turn)], "rotation": rotation})
        return items

    return await lc._by_hand(ctx, "read the array's items", look)


async def attributes_as_made(ctx: Context, handle: str, block: str) -> dict[str, Any]:
    """A tag block's attribute definitions and the attributes on one insert, as BATTMAN and Properties hold them."""

    def look(doc: Any) -> dict[str, Any]:
        definition = doc.Blocks.Item(block)
        definitions = {}
        for i in range(int(definition.Count)):
            part = definition.Item(i)
            if str(part.ObjectName) == "AcDbAttributeDefinition":
                definitions[str(part.TagString)] = {"text": str(part.TextString), "invisible": bool(part.Invisible),
                                                    "constant": bool(part.Constant)}
        insert = {str(a.TagString): {"text": str(a.TextString), "invisible": bool(a.Invisible),
                                     "at": [float(v) for v in a.InsertionPoint]}
                  for a in doc.HandleToObject(handle).GetAttributes()}
        return {"definitions": definitions, "insert": insert}

    return await lc._by_hand(ctx, "read the block's attributes", look)


# ---------------------------------------------------------------------------
# AA - trim, join, explode
# ---------------------------------------------------------------------------


async def _circle_with_a_line(ctx: Context, o: tuple[float, float], layer: str, color: int = 3) -> tuple[str, str]:
    circle, cut = await drawn(
        ctx, {"type": "circle", "center": _at(o, 0, 0), "radius": 100, "layer": layer, "color": color},
        {"type": "line", "start": _at(o, -200, 0), "end": _at(o, 200, 0), "layer": layer + "-CUT"},
    )
    return circle, cut


async def _trim_the_top_half(ctx: Context, o: tuple[float, float], circle: str, cut: str) -> str:
    """The circle's top half trimmed away: the arc that took its place, measured."""
    out = await data(ctx, edit2d.autocad_trim_extend(operation="trim", handles=[circle], edges=[cut],
                                                     points=[_at(o, 0, 100)]))
    expect(out.get("done") == 1, f"the circle's trim did {out.get('done')}, failed {out.get('failed')}")
    _counted(out, 1, "trimming the circle")
    arc = str(out["objects"][0].get("replaced_by"))
    expect(not await there(ctx, circle), "the circle is still there under the arc")
    got = await prop(ctx, arc, "ObjectName", "Center", "Radius", "StartAngle", "ArcLength")
    expect(got.get("ObjectName") == "AcDbArc" and near_point(got.get("Center"), _at(o, 0, 0), 1e-6),
           f"the circle was not replaced by an arc about its centre: {got}")
    expect(near(got.get("Radius"), 100) and near(got.get("StartAngle"), math.pi, 1e-6)
           and near(got.get("ArcLength"), 100 * math.pi, 1e-3),
           f"the arc is not the lower half of radius 100: {got}")
    return arc


async def aa3_a_rectangle_opens_and_a_circle_becomes_an_arc(ctx: Context) -> str:
    o = lc.origin("AA3")
    rectangle, across = await drawn(
        ctx, {"type": "rectangle", "corner1": _at(o, 0, 0), "corner2": _at(o, 1000, 500), "layer": "LC-AA3"},
        {"type": "line", "start": _at(o, 600, -100), "end": _at(o, 600, 600), "layer": "LC-AA3-CUT"},
    )
    out = await data(ctx, edit2d.autocad_trim_extend(operation="trim", handles=[rectangle], edges=[across],
                                                     points=[_at(o, 1000, 250)]))
    expect(out.get("done") == 1 and not out["objects"][0].get("new_handles"),
           f"the rectangle's trim answered {str(out)[:160]}")
    got = await prop(ctx, rectangle, "Closed", "Length", "Coordinates")
    flat = got.get("Coordinates") or []
    xs = sorted({round(float(v) - o[0], 3) for v in flat[0::2]})
    expect(got.get("Closed") is False and near(got.get("Length"), 1700, 1e-3) and xs == [0.0, 600.0],
           f"not one open polyline round the left part (600+500+600 = 1700): closed {got.get('Closed')}, "
           f"length {got.get('Length')}, x at {xs}")
    circle, cut = await _circle_with_a_line(ctx, _at(o, 3000, 0), "LC-AA3-C")
    look = await prop(ctx, circle, "Layer", "Color", "Linetype")
    count = await lc.objects(ctx)
    arc = await _trim_the_top_half(ctx, (o[0] + 3000, o[1]), circle, cut)
    new_look = await prop(ctx, arc, "Layer", "Color", "Linetype")
    expect(new_look == look, f"the arc looks {new_look}, the circle looked {look}")
    await undone(ctx, count, [circle], [arc])
    return (f"the rectangle is one open polyline round the left part, 1,700 long; the circle became the lower half arc "
            f"(radius 100) with its layer, colour {look['Color']} and linetype, 1 erased counted; one Ctrl+Z brought the "
            f"circle back and took the arc. {_OFF}")


async def aa10_a_line_an_arc_and_a_line_join_with_the_arc_kept(ctx: Context) -> str:
    o = lc.origin("AA10")
    # The arc is drawn against the run: its start is the far end (angle 0 to 90 about 500,-200).
    ids = await drawn(
        ctx, {"type": "line", "start": _at(o, 0, 0), "end": _at(o, 500, 0), "layer": "LC-AA10"},
        {"type": "arc", "center": _at(o, 500, -200), "radius": 200, "start_angle": 0, "end_angle": 90,
         "layer": "LC-AA10-OTHER"},
        {"type": "line", "start": _at(o, 700, -200), "end": _at(o, 700, -500), "layer": "LC-AA10-OTHER"},
    )
    count = await lc.objects(ctx)
    out = await data(ctx, edit2d.autocad_join_curves(handles=ids))
    expect(out.get("joined") == 3 and out.get("kind") == "polyline", f"the join answered {str(out)[:160]}")
    made = str(out["handle"])
    _counted(out, 3, "joining the three")
    expect(await lc.objects(ctx) == count - 2 and not await there(ctx, *ids), "the three pieces did not become one object")
    got = await prop(ctx, made, "Layer", "Coordinates", "Length")
    flat = got.get("Coordinates") or []
    points = [(float(x) - o[0], float(y) - o[1]) for x, y in zip(flat[0::2], flat[1::2], strict=True)]
    want = [(0, 0), (500, 0), (700, -200), (700, -500)]
    expect(len(points) == 4 and (all(near_point(a, b, 1e-3) for a, b in zip(points, want, strict=True))
                                 or all(near_point(a, b, 1e-3) for a, b in zip(points[::-1], want, strict=True))),
           f"the polyline's vertices are {points}, not {want}")
    run = 500 + 200 * math.pi / 2 + 300
    expect(near(got.get("Length"), run, 1e-3),
           f"it is {got.get('Length')} long, not {run:.3f}: the arc was not kept as an arc (a chord would give 1082.843)")
    expect(got.get("Layer") == "LC-AA10", f"it is on {got.get('Layer')}, not the first object's LC-AA10")
    await undone(ctx, count, ids, [made])

    a = await line(ctx, _at(o, 0, 1000), _at(o, 400, 1000), "LC-AA10")
    b = await line(ctx, _at(o, 400, 1000), _at(o, 1000, 1000), "LC-AA10")
    count = await lc.objects(ctx)
    straight = await data(ctx, edit2d.autocad_join_curves(handles=[a, b]))
    expect(straight.get("kind") == "line" and straight.get("joined") == 2, f"two straight lines answered {str(straight)[:160]}")
    _counted(straight, 1, "joining the two straight lines")
    await length(ctx, str(straight["handle"]), 1000, "the joined line")
    await undone(ctx, count, [a, b])
    await length(ctx, a, 400, "after one Ctrl+Z the first line")
    return (f"line, arc and line became one polyline of 4 vertices, {run:.3f} long (the arc still an arc) on the first "
            "object's layer, 3 erased counted; the two straight lines one line of 1000; one Ctrl+Z brought the pieces "
            f"back each time. {_OFF}")


async def aa13_explode_plain_skips_attributes_then_takes_them(ctx: Context) -> str:
    o = lc.origin("AA13")
    plain_name, tag_name = "LC-AA13-PLAIN", "LC-AA13-TAG"
    plain = await block_at(ctx, plain_name, _at(o, 0, 0), 100)
    count = await lc.objects(ctx)
    out = await data(ctx, edit2d.autocad_explode(handles=[plain]))
    expect(out.get("exploded") == 1, f"the plain block: exploded {out.get('exploded')}, {str(out.get('skipped'))[:120]}")
    pieces = [str(h) for h in out["objects"][0]["new_handles"]]
    _counted(out, 1, "exploding the plain block")
    expect(len(pieces) == 4 and await there(ctx, *pieces) == pieces, f"not four separate lines: {pieces}")
    expect(not await there(ctx, plain) and await lc.objects(ctx) == count + 3, "the block reference is still under its pieces")
    await undone(ctx, count, [plain], pieces)

    (circle,) = await drawn(ctx, {"type": "circle", "center": _at(o, 1000, 0), "radius": 50, "layer": "LC-AA13"})
    await data(ctx, blocks.autocad_make_block(name=tag_name, handles=[circle], base_point=_at(o, 1000, 0), keep_originals=True,
                                              attributes=[{"tag": "TAG", "default": "V-101", "height": 25}]))
    tagged = str((await data(ctx, draw.autocad_insert_block(block_name=tag_name, position=_at(o, 2000, 0),
                                                            attributes={"TAG": "P-7"})))["handle"])
    count = await lc.objects(ctx)
    skipped = await data(ctx, edit2d.autocad_explode(handles=[tagged]))
    why = " ".join(str(s.get("reason")) for s in skipped.get("skipped") or [])
    expect(skipped.get("exploded") == 0 and "TAG=P-7" in why, f"the attributed block was not skipped with its value: {why[:160]}")
    expect(await lc.objects(ctx) == count and await there(ctx, tagged) == [tagged], "the skipped block changed")
    taken = await data(ctx, edit2d.autocad_explode(handles=[tagged], allow_attribute_loss=True))
    expect(taken.get("exploded") == 1, f"with allow_attribute_loss it exploded {taken.get('exploded')}")
    row = taken["objects"][0]
    expect(row.get("attributes") == {"TAG": "P-7"}, f"it lists {row.get('attributes')}, not TAG P-7")
    expect(_erased(taken) >= 1 and not await there(ctx, tagged), "the attributed block is still there")
    await undone(ctx, count, [tagged], [str(h) for h in row["new_handles"]])
    return ("the plain block became 4 lines and the reference was gone (1 erased counted); the attributed one was skipped "
            "naming TAG=P-7, then exploded with allow_attribute_loss listing it; one Ctrl+Z brought each block back and "
            f"took its pieces. {_OFF}")


# ---------------------------------------------------------------------------
# AB7, AC1, AD2, AI7, AP3
# ---------------------------------------------------------------------------


@in_its_own_drawing
async def ab7_a_locked_layer_is_merged_and_one_undo_brings_it_back(ctx: Context) -> str:
    await lc.by_hand_layer(ctx, "DUCT")
    await lc.by_hand_layer(ctx, "M-DUCT")
    model = [await line(ctx, [0, 0], [1000, 0], "DUCT"), await line(ctx, [0, 200], [1000, 200], "DUCT")]
    paper = str((await data(ctx, draw.autocad_draw_line(start=[10, 10], end=[110, 10], layer="DUCT", space="paper")))["handle"])
    await lc.by_hand_block(ctx, "LC-AB7-PART", [{"kind": "line", "at": (0, 0, 0), "to": (100, 0, 0), "layer": "DUCT"}])
    (circle,) = await drawn(ctx, {"type": "circle", "center": [3000, 0], "radius": 50})
    await data(ctx, blocks.autocad_make_block(name="LC-AB7-TAG", handles=[circle], base_point=[3000, 0], keep_originals=True,
                                              attributes=[{"tag": "TAG", "default": "D-1", "height": 25}]))
    insert = str((await data(ctx, draw.autocad_insert_block(block_name="LC-AB7-TAG", position=[4000, 0])))["handle"])
    await lc.by_hand_attribute(ctx, insert, {"Layer": "DUCT"})
    await lc.by_hand_lock(ctx, "DUCT")

    async def on() -> list[str]:
        layers_of = [(await prop(ctx, h, "Layer")).get("Layer") for h in (*model, paper)]
        layers_of += [p.get("Layer") for p in await lc.block_parts(ctx, "LC-AB7-PART")]
        return [*layers_of, (await lc.by_hand_attribute(ctx, insert, {})).get("Layer")]

    first = await data(ctx, layer_states.autocad_merge_layers(layers=["DUCT"], into="M-DUCT"))
    counts = (first.get("counts") or {}).get("DUCT")
    expect(first.get("confirmed") is False and counts == {"drawing": 3, "blocks": 1, "attributes": 1},
           f"the first call counts {counts}, not 3 in the drawing, 1 in blocks, 1 attribute")
    expect(await on() == ["DUCT"] * 5, f"the first call moved something: {await on()}")
    out = await data(ctx, layer_states.autocad_merge_layers(layers=["DUCT"], into="M-DUCT", confirm=True))
    expect(out.get("moved") == 5 and out.get("removed") == ["DUCT"],
           f"moved {out.get('moved')}, removed {out.get('removed')}, kept {out.get('kept')}")
    expect(_erased(out) >= 1, "the removed layer was not counted as erased")
    expect(await on() == ["M-DUCT"] * 5, f"after the merge the five are on {await on()}")
    expect("DUCT" not in await lc.names_in(ctx, "Layers"), "DUCT is still in the layer list")
    await lc.by_hand_undo(ctx)
    expect("DUCT" in await lc.names_in(ctx, "Layers"), "after one Ctrl+Z there is no layer DUCT")
    expect(await on() == ["DUCT"] * 5, f"after one Ctrl+Z the five are on {await on()}")
    expect(await lc.layer_property(ctx, "DUCT", "Lock") is True, "after one Ctrl+Z DUCT is not locked")
    return ("the first call counted 3 in the drawing (model and a layout), 1 in a block definition and 1 attribute and "
            "moved nothing; confirm moved all 5 to M-DUCT and removed DUCT (counted as erased); one Ctrl+Z brought DUCT "
            f"back locked with all 5 on it. {_OFF}")


@in_its_own_drawing
async def ac1_a_circle_becomes_a_tag_block_with_three_attributes(ctx: Context) -> str:
    (circle,) = await drawn(ctx, {"type": "circle", "center": [0, 0], "radius": 100})
    count = await lc.objects(ctx)
    out = await data(ctx, blocks.autocad_make_block(name="VALVE TAG", handles=[circle], base_point=[0, 0], attributes=[
        {"tag": "TAG", "default": "V-101", "position": [0, 0], "height": 25},
        {"tag": "SIZE", "default": "DN50", "invisible": True},
        {"tag": "MAKE", "default": "ACME", "constant": True},
    ]))
    insert = str(out.get("handle"))
    _counted(out, 1, "making the block in the circle's place")
    expect(not await there(ctx, circle) and await lc.objects(ctx) == count, "not one insert in place of the circle")
    got = await prop(ctx, insert, "Name", "InsertionPoint")
    expect(got.get("Name") == "VALVE TAG" and near_point(got.get("InsertionPoint"), [0, 0, 0]), f"the insert is {got}")
    found = await attributes_as_made(ctx, insert, "VALVE TAG")
    modes = {tag: (d["invisible"], d["constant"]) for tag, d in found["definitions"].items()}
    expect(modes == {"TAG": (False, False), "SIZE": (True, False), "MAKE": (False, True)},
           f"the definitions are (invisible, constant) {modes}")
    expect(found["definitions"]["MAKE"]["text"] == "ACME", f"MAKE holds {found['definitions']['MAKE']['text']!r}, not ACME")
    shown = found["insert"]
    expect(set(shown) == {"TAG", "SIZE"} and shown["TAG"]["text"] == "V-101" and shown["SIZE"]["text"] == "DN50",
           f"the insert carries {shown}, not TAG V-101 and SIZE DN50 (MAKE is constant)")
    expect(near_point(shown["TAG"]["at"], [0, 0, 0]) and shown["SIZE"]["invisible"] and not shown["TAG"]["invisible"],
           f"TAG is not shown at the centre or SIZE is not hidden: {shown}")
    await undone(ctx, count, [circle], [insert])
    expect("VALVE TAG" not in await lc.names_in(ctx, "Blocks"), "after one Ctrl+Z the block definition is still there")
    return ("one insert in place of the circle; definitions TAG, SIZE (invisible), MAKE (constant, ACME); the insert shows "
            "V-101 at the centre, SIZE DN50 hidden, no MAKE to type; one Ctrl+Z brought the circle back and took the insert "
            f"and the block. BATTMAN, ATTDISP and the INSERT prompt were not looked at. {_OFF}")


async def ad2_overkill_confirm_erases_and_stretches_and_one_undo_brings_back(ctx: Context) -> str:
    o = lc.origin("AD2")
    ids = await drawn(ctx, *({"type": "line", "start": _at(o, a, 0), "end": _at(o, b, 0), "layer": "LC-AD2"}
                             for a, b in ((0, 1000), (0, 1000), (200, 600), (800, 1500))))
    kept, copy, inside, over = ids
    count = await lc.objects(ctx)
    listed = await data(ctx, cleanup.autocad_overkill(handles=ids))
    erase = sorted(e.get("handle") for e in listed.get("erase") or [])
    expect(listed.get("confirmed") is False and erase == sorted([copy, inside, over])
           and [c.get("handle") for c in listed.get("change") or []] == [kept],
           f"the listing erases {erase} and changes {listed.get('change')}, not the three later lines and a stretch of {kept}")
    out = await data(ctx, cleanup.autocad_overkill(handles=ids, confirm=True, plan_id=listed["plan_id"]))
    expect(out.get("confirmed") is True, f"the confirm answered {str(out)[:160]}")
    _counted(out, 3, "the confirmed overkill")
    expect(await lc.objects(ctx) == count - 3 and not await there(ctx, copy, inside, over), "the three were not erased")
    await length(ctx, kept, 1500, "the line kept")
    await undone(ctx, count, ids)
    for handle, long in zip(ids, (1000, 1000, 400, 700), strict=True):
        await length(ctx, handle, long, f"after one Ctrl+Z line {handle}")
    return ("the three listed lines erased and the oldest stretched from 1000 to 1500, 3 erased counted; one Ctrl+Z "
            "brought back all four at 1000, 1000, 400 and 700. 'Bring them back' and the count the question names were "
            f"not tried. {_OFF}")


async def ai7_a_bend_stays_a_bend_either_side_of_a_valve(ctx: Context) -> str:
    o = lc.origin("AI7")
    centre = [o[0] + 1000, o[1] + 500]
    (run,) = await drawn(ctx, {"type": "polyline", "layer": "LC-AI7", "bulges": [0, math.tan(math.pi / 8), 0, 0],
                               "points": [_at(o, 0, 0), _at(o, 1000, 0), _at(o, 1500, 500), _at(o, 1500, 1500)]})
    mid = [centre[0] + 500 * math.cos(math.pi / 4), centre[1] - 500 * math.cos(math.pi / 4)]
    valve = await block_at(ctx, "LC-AI7-VALVE", mid, 50)
    out = await data(ctx, geometry_tools.autocad_break_at_blocks(block_handles=[valve], gap=20, layer="LC-AI7"))
    expect(out.get("broken") == 1 and len(out.get("new_handles") or []) == 1 and not out.get("skipped"),
           f"the break answered {str(out)[:180]}")
    pieces = [run, str(out["new_handles"][0])]
    # The valve's box is 50 each way, 70 with the gap: the arc leaves it at acos((cos 45 x 500 - 70) / 500) below its end.
    swept = math.pi / 2 - math.acos((500 * math.cos(math.pi / 4) - 70) / 500)
    for handle in pieces:
        info = await data(ctx, geometry_tools.autocad_polyline_info(handle=handle))
        arcs = [s for s in info.get("segments") or [] if s.get("kind") == "arc"]
        expect(len(arcs) == 1 and near_point(arcs[0].get("centre"), centre, 1e-3) and near(arcs[0].get("radius"), 500, 1e-3),
               f"piece {handle} does not bend on the same arc: {arcs}")
        expect(near(info.get("total_length"), 1000 + 500 * swept, 1e-3),
               f"piece {handle} is {info.get('total_length')} long, not {1000 + 500 * swept:.3f}: the gap is not the box and 20")

    loop_at = _at(o, 4000, 0)
    (loop,) = await drawn(ctx, {"type": "polyline", "layer": "LC-AI7", "closed": True, "bulges": [1, 1],
                                "points": [_at(o, 3700, 0), _at(o, 4300, 0)]})
    second = await block_at(ctx, "LC-AI7-VALVE-2", [loop_at[0], loop_at[1] - 300], 50)
    count = await lc.objects(ctx)
    opened = await data(ctx, geometry_tools.autocad_break_at_blocks(block_handles=[second], gap=20, layer="LC-AI7"))
    expect(opened.get("broken") == 1 and not opened.get("new_handles") and await lc.objects(ctx) == count,
           f"the closed polyline did not come out as one: {str(opened)[:180]}")
    got = await prop(ctx, loop, "Closed", "Length")
    want = 600 * math.pi - 600 * math.asin(70 / 300)
    expect(got.get("Closed") is False and near(got.get("Length"), want, 1e-3),
           f"the loop is closed {got.get('Closed')}, {got.get('Length')} long, not open and {want:.3f}")
    return (f"two pieces, each {1000 + 500 * swept:.3f} long with its arc on the same centre and radius 500, so the gap is "
            f"the valve's box and 20 each side; the closed polyline came out as one open run {want:.3f} long. The "
            f"two breaks counted {_erased(out) + _erased(opened)} erased; the gap was not looked at on screen")


async def ap3_regions_take_the_outlines_and_one_undo_brings_them_back(ctx: Context) -> str:
    o = lc.origin("AP3")
    corners = [(0, 0), (1000, 0), (1000, 1000), (0, 1000)]
    outlines = await drawn(
        ctx, *({"type": "line", "start": _at(o, *a), "end": _at(o, *b), "layer": "LC-AP3"}
               for a, b in zip(corners, corners[1:] + corners[:1], strict=True)),
        {"type": "circle", "center": _at(o, 3000, 500), "radius": 200, "layer": "LC-AP3"},
    )
    count = await lc.objects(ctx)
    out = await data(ctx, draw_extra.autocad_add_region(handles=outlines, erase_outlines=True))
    made = [str(r["handle"]) for r in out.get("regions") or []]
    expect(out.get("created") == 2 and len(made) == 2, f"not two regions: {str(out)[:160]}")
    _counted(out, 5, "erasing the outlines")
    areas = sorted([(await prop(ctx, h, "Area")).get("Area") or 0 for h in made])
    expect(near(areas[0], math.pi * 200**2, 0.01) and near(areas[1], 1_000_000, 0.01), f"the areas are {areas}")
    expect(not await there(ctx, *outlines) and await lc.objects(ctx) == count - 3, "the five outlines are not all erased")
    await undone(ctx, count, outlines, made)

    loose = await line(ctx, _at(o, 5000, 0), _at(o, 6000, 0), "LC-AP3")
    count = await lc.objects(ctx)
    raw = await do(ctx, draw_extra.autocad_add_region(handles=[*outlines, loose], erase_outlines=True))
    if str(body(raw)).startswith("Error:"):
        expect(await lc.objects(ctx) == count and await there(ctx, loose) == [loose], "refused, and yet something changed")
        with_loose = f"with a loose line among them AutoCAD made nothing and nothing changed ('{refusal(raw)[:90]}')"
    else:
        again = read(raw)
        extra = [str(r["handle"]) for r in again.get("regions") or []]
        expect(len(extra) == 2 and not await there(ctx, loose, *outlines),
               f"with a loose line: {len(extra)} regions, loose line there {bool(await there(ctx, loose))}")
        with_loose = "with a loose line among them AddRegion ignored it, made the two regions, and Heron erased it too"
        await undone(ctx, count, [*outlines, loose], extra)

    (locked,) = await drawn(ctx, {"type": "rectangle", "corner1": _at(o, 8000, 0), "corner2": _at(o, 9000, 500),
                                  "layer": "LC-AP3-LOCKED"})
    await lc.by_hand_lock(ctx, "LC-AP3-LOCKED")
    try:
        count = await lc.objects(ctx)
        said = refused(await do(ctx, draw_extra.autocad_add_region(handles=[locked], erase_outlines=True)),
                       "LC-AP3-LOCKED", "an outline on a locked layer")
        expect(await lc.objects(ctx) == count, "the refusal left a region behind")
    finally:
        await lc.by_hand_lock(ctx, "LC-AP3-LOCKED", False)
    return (f"two regions (1,000,000 and {math.pi * 200**2:,.0f}), the four lines and the circle erased (5 counted), and one "
            f"Ctrl+Z brought them back and took the regions; {with_loose}; an outline on a locked layer was refused before "
            f"any region ('{said[:70]}'). {_OFF}")


# ---------------------------------------------------------------------------
# AQ - associative arrays
# ---------------------------------------------------------------------------


async def _array(ctx: Context, source: str, **asked: Any) -> tuple[str, list[dict[str, Any]], int]:
    """One associative array: the array's handle, what stands in it, and the model space count before it."""
    count = await lc.objects(ctx)
    out = await data(ctx, arrays.autocad_associative_array(handles=[source], **asked))
    expect(out.get("created") is True and out.get("associative") is True,
           f"no associative array: {str(out)[:180]}")
    made = str(out["handle"])
    expect(_erased(out) >= 1 and not await there(ctx, source) and await lc.objects(ctx) == count,
           f"the source was not taken into one array object ({_erased(out)} erased counted)")
    items = await array_items(ctx, made)
    if not items:
        raise lc.Refused("the array's own block holds nothing the runner can read, so its items could not be counted")
    expect(out.get("items") == len(items), f"the answer says {out.get('items')} items, the array holds {len(items)}")
    return made, items, count


def _placed(items: list[dict[str, Any]], want: list[list[float]], what: str) -> list[dict[str, Any]]:
    """The items in the order of the places wanted, one at each."""
    found = [next((i for i in items if near_point(i["centre"], p, 0.01)), None) for p in want]
    at = [[round(v, 2) for v in i["centre"]] for i in items]
    expect(len(items) == len(want) and all(i is not None for i in found), f"{what}: the items stand at {at}, not {want}")
    return [i for i in found if i is not None]


def _turns(items: list[dict[str, Any]], want: dict[int, float], what: str) -> None:
    """Each named item's turn against the first one, in degrees."""
    got = {n: round(math.degrees((items[n]["rotation"] or 0) - (items[0]["rotation"] or 0)) % 360, 3) for n in want}
    expect(all(min(abs(got[n] - want[n]), 360 - abs(got[n] - want[n])) <= 0.01 for n in want),
           f"{what}: the items are turned {got} against the first, not {want}")


async def aq1_seven_hangers_along_a_line_are_one_array(ctx: Context) -> str:
    o = lc.origin("AQ1")
    hanger = await block_at(ctx, "LC-AQ1-HANGER", _at(o, 0, 0), 50)
    path = await line(ctx, _at(o, 0, 0), _at(o, 9000, 0), "LC-AQ1")
    made, items, count = await _array(ctx, hanger, pattern="path", path=path, spacing=1500)
    placed = _placed(items, [_at(o, 1500 * i, 0) for i in range(7)], "every 1500 on a 9000 line")
    _turns(placed, dict.fromkeys(range(7), 0.0), "along a straight line")
    await undone(ctx, count, [hanger, path], [made])
    await length(ctx, path, 9000, "after one Ctrl+Z the line")
    return ("one associative array, 7 hangers at 0, 1500 ... 9000 on the line, the hanger taken into it; one Ctrl+Z "
            "brought back the line and one loose hanger. LIST, the ARRAY tab and stretching the line were not tried. "
            f"{_OFF}")


async def aq2_five_along_an_arc_and_a_bent_line_turned_and_square(ctx: Context) -> str:
    o = lc.origin("AQ2")
    hanger = await block_at(ctx, "LC-AQ2-A", _at(o, 1000, 0), 50)
    (arc,) = await drawn(ctx, {"type": "arc", "center": _at(o, 0, 0), "radius": 1000, "start_angle": 0, "end_angle": 90,
                               "layer": "LC-AQ2"})
    on_arc = [_at(o, 1000 * math.cos(math.radians(22.5 * i)), 1000 * math.sin(math.radians(22.5 * i))) for i in range(5)]
    second = await block_at(ctx, "LC-AQ2-B", _at(o, 3000, 0), 50)
    (bent,) = await drawn(ctx, {"type": "polyline", "layer": "LC-AQ2",
                                "points": [_at(o, 3000, 0), _at(o, 4000, 0), _at(o, 4000, 1000)]})
    on_bent = [_at(o, x, y) for x, y in ((3000, 0), (3500, 0), (4000, 0), (4000, 500), (4000, 1000))]
    for source, path, want, turns, what in (
        (hanger, arc, on_arc, {i: 22.5 * i for i in range(5)}, "the arc"),
        (second, bent, on_bent, {1: 0.0, 3: 90.0, 4: 90.0}, "the bent polyline"),
    ):
        for align in (True, False):
            made, items, count = await _array(ctx, source, pattern="path", path=path, count=5, align_items=align)
            placed = _placed(items, want, f"5 on {what}, align {align}")
            _turns(placed, turns if align else dict.fromkeys(range(5), 0.0), f"{what}, align {align}")
            await undone(ctx, count, [source, path], [made])
    return ("5 items end to end on an arc and on a bent polyline, the first and last on the ends; turned with the path "
            "(0, 22.5 ... 90 on the arc, 90 after the bend), all square with align_items false; nothing was refused; one "
            f"Ctrl+Z undid each. ARRAYPATH was not compared. {_OFF}")


async def aq3_twelve_diffusers_in_a_grid_up_and_right_or_down_and_left(ctx: Context) -> str:
    o = lc.origin("AQ3")
    diffuser = await block_at(ctx, "LC-AQ3-DIFFUSER", _at(o, 0, 0), 300)
    made, items, count = await _array(ctx, diffuser, pattern="rectangular", rows=3, columns=4, row_spacing=1200,
                                      column_spacing=1200)
    _placed(items, [_at(o, 1200 * c, 1200 * r) for r in range(3) for c in range(4)], "3 rows of 4 at 1200")
    await undone(ctx, count, [diffuser], [made])
    made, items, count = await _array(ctx, diffuser, pattern="rectangular", rows=2, columns=2, row_spacing=-1200,
                                      column_spacing=-1200)
    _placed(items, [_at(o, -1200 * c, -1200 * r) for r in range(2) for c in range(2)], "2 x 2 at -1200")
    await undone(ctx, count, [diffuser], [made])
    return ("12 diffusers, the original where it was, the grid up and to the right; with -1200 spacings it built down and "
            f"left; one Ctrl+Z brought the loose diffuser back each time. ARRAYEDIT was not used. {_OFF}")


async def aq4_a_ring_of_circles_is_read_in_degrees(ctx: Context) -> str:
    o = lc.origin("AQ4")
    (circle,) = await drawn(ctx, {"type": "circle", "center": _at(o, 100, 0), "radius": 20, "layer": "LC-AQ4"})

    def ring(step: float, how_many: int) -> list[list[float]]:
        return [_at(o, 100 * math.cos(math.radians(step * i)), 100 * math.sin(math.radians(step * i))) for i in range(how_many)]

    for asked, want, what in (
        ({"count": 8}, ring(45, 8), "8 evenly round"),
        ({"count": 3, "fill_angle": 90}, ring(45, 3), "3 over a quarter"),
        ({"count": 8, "rotate_items": False}, ring(45, 8), "8, not rotated"),
    ):
        made, items, count = await _array(ctx, circle, pattern="polar", center=_at(o, 0, 0), **asked)
        placed = _placed(items, want, what)
        if asked.get("rotate_items") is False:
            _turns(placed, dict.fromkeys(range(8), 0.0), what)
        await undone(ctx, count, [circle], [made])
    return ("8 circles round the centre at radius 100, the first where the original was; 3 over a quarter at 0, 45 and 90, "
            "so the angles were read as degrees and the centre came out right; rotate_items false gave the same places; "
            f"one Ctrl+Z brought the circle back each time. {_OFF}")


# ---------------------------------------------------------------------------
# AR12 - separate
# ---------------------------------------------------------------------------


async def _solid(ctx: Context, shape: str, base: list[float], layer: str, **sizes: Any) -> str:
    return str((await data(ctx, solids.autocad_add_solid(shape=shape, base=base, layer=layer, color=3, **sizes)))["handle"])


async def _box(ctx: Context, base: list[float], layer: str, height: float = 500) -> str:
    return await _solid(ctx, "box", base, layer, length=1000, width=600, height=height)


async def ar12_a_union_of_two_boxes_separates_into_two_again(ctx: Context) -> str:
    o = lc.origin("AR12")
    one = await _box(ctx, _at(o, 0, 0), "LC-AR12")
    two = await _box(ctx, _at(o, 3000, 0), "LC-AR12")
    count = await lc.objects(ctx)
    for turn in ("first", "again"):
        joined = await data(ctx, solids.autocad_solid_boolean(operation="union", handle=one, others=[two]))
        expect(joined.get("consumed") == [two], f"the union consumed {joined.get('consumed')}")
        _counted(joined, 1, "the union")
        await volume(ctx, one, 2 * BOX_VOLUME, "the union")
        if turn == "first":
            await undone(ctx, count, [one, two])
            await volume(ctx, one, BOX_VOLUME, "after one Ctrl+Z the first box")
            await volume(ctx, two, BOX_VOLUME, "after one Ctrl+Z the second box")
    # A union moves the boxes' own colour onto the faces and leaves the solid ByLayer (AutoCAD 2027), so the
    # pieces have to be what the joined solid is, not what the boxes were.
    whole = await prop(ctx, one, "Layer", "Color")
    out = await data(ctx, solid_faces.autocad_separate_solid(handle=one))
    pieces = [str(p.get("handle")) for p in out.get("pieces") or []]
    expect(out.get("piece_count") == 2 and len(pieces) == 2 and one in pieces and two not in pieces,
           f"piece_count {out.get('piece_count')}, pieces {pieces}: not the solid and one new one")
    expect(await lc.objects(ctx) == count, "there are not two solids again")
    for handle in pieces:
        await volume(ctx, handle, BOX_VOLUME, f"piece {handle}")
        got = await prop(ctx, handle, "Layer", "Color")
        expect(got.get("Layer") == "LC-AR12" and got == whole, f"piece {handle} is {got}, not {whole} as the joined solid was")
    single = await _box(ctx, _at(o, 6000, 0), "LC-AR12")
    said = refused(await do(ctx, solid_faces.autocad_separate_solid(handle=single)), "one piece already", "a single box")
    await volume(ctx, single, BOX_VOLUME, "the refused box")
    return ("two boxes 2000 apart made one solid and one Ctrl+Z gave both back; separated, piece_count 2, each 300,000,000 "
            f"on the joined solid's layer and colour ({whole.get('Color')}); a single box refused ('{said[:70]}'). {_OFF}")


# ---------------------------------------------------------------------------
# BC, BD2 - what the box would have asked about
# ---------------------------------------------------------------------------


async def _walls(ctx: Context, o: tuple[float, float], layer: str) -> tuple[str, str]:
    """Two wall lines end to end: A 1000 long, B 800."""
    return (await line(ctx, _at(o, 0, 0), _at(o, 1000, 0), layer),
            await line(ctx, _at(o, 1000, 0), _at(o, 1800, 0), layer))


async def _walls_back(ctx: Context, a: str, b: str, count: int) -> None:
    expect(await there(ctx, a, b) == [a, b] and await lc.objects(ctx) == count, "A and B are not back as two objects")
    await length(ctx, a, 1000, "A after the undo")
    await length(ctx, b, 800, "B after the undo")


async def _join_walls(ctx: Context, a: str, b: str) -> str:
    raw = await do(ctx, edit2d.autocad_join_curves(handles=[a, b]))
    out = read(raw)
    expect(out.get("removed") == [b] and out.get("handle") == a, f"the join answered {str(out)[:160]}")
    _counted(out, 1, "the join")
    expect(not await there(ctx, b), "B is still there")
    await length(ctx, a, 1800, "the joined line")
    return lc.first_line(raw)


async def bc1_a_join_comes_back_as_two_walls(ctx: Context) -> str:
    a, b = await _walls(ctx, lc.origin("BC1"), "LC-BC1")
    count = await lc.objects(ctx)
    await _join_walls(ctx, a, b)
    await lc.by_hand_undo(ctx)
    await _walls_back(ctx, a, b, count)
    return ("joined into one line of 1800 with B erased (1 counted); one Ctrl+Z gave back A at 1000 and B at 800, B once "
            "and not under a long A. Enter in the box, Heron's own undo, its NOTHING CHANGED line and the palette card "
            f"were not tried. {_OFF}")


async def bc3_a_kept_join_is_taken_back_by_undo_last(ctx: Context) -> str:
    a, b = await _walls(ctx, lc.origin("BC3"), "LC-BC3")
    count = await lc.objects(ctx)
    said = await _join_walls(ctx, a, b)
    expect(said.startswith("DONE"), f"the first line is {said!r}, not DONE")
    await data(ctx, activity.autocad_undo_last())
    await _walls_back(ctx, a, b, count)
    return ("one joined line, B erased, the first line DONE; autocad_undo_last then brought A and B back. The Keep the "
            f"change button and the note that it was chosen were not tried. {_OFF}")


async def bc4_an_explode_leaves_no_block_under_the_pieces(ctx: Context) -> str:
    block = await block_at(ctx, "LC-BC4", _at(lc.origin("BC4"), 0, 0), 100)
    count = await lc.objects(ctx)
    out = await data(ctx, edit2d.autocad_explode(handles=[block]))
    expect(out.get("exploded") == 1, f"exploded {out.get('exploded')}: {str(out.get('skipped'))[:120]}")
    pieces = [str(h) for h in out["objects"][0]["new_handles"]]
    _counted(out, 1, "the explode")
    expect(await there(ctx, block, *pieces) == pieces and await lc.objects(ctx) == count + 3,
           "not four pieces with no block under them")
    await undone(ctx, count, [block], pieces)
    return ("exploded: four lines and no block under them (1 erased counted); one Ctrl+Z gave the block back with none of "
            f"its pieces on top of it. Enter and Keep the change in the box were not tried. {_OFF}")


async def bc5_a_trimmed_and_a_broken_circle_come_back(ctx: Context) -> str:
    o = lc.origin("BC5")
    circle, cut = await _circle_with_a_line(ctx, o, "LC-BC5")
    count = await lc.objects(ctx)
    arc = await _trim_the_top_half(ctx, o, circle, cut)
    await undone(ctx, count, [circle], [arc])
    out = await data(ctx, edit2d.autocad_break_curve(handle=circle, point=_at(o, 100, 0), second_point=_at(o, 0, 100)))
    broken = str(out.get("replaced_by"))
    _counted(out, 1, "breaking the circle")
    await length(ctx, broken, 150 * math.pi, "the arc left by the break", "ArcLength")
    expect(not await there(ctx, circle), "the circle is still there under the arc")
    await undone(ctx, count, [circle], [broken])
    return ("the circle trimmed to a half arc and broken to a three quarter arc, 1 erased counted each; each time one "
            f"Ctrl+Z gave the circle back with no arc left on it. Enter in the box was not tried. {_OFF}")


async def bc7_two_deleted_lines_come_back(ctx: Context) -> str:
    o = lc.origin("BC7")
    ids = list(await _walls(ctx, o, "LC-BC7"))
    count = await lc.objects(ctx)
    out = await data(ctx, modify.autocad_delete_entities(handles=ids, confirm=True))
    expect(out.get("deleted") == 2, f"deleted {out.get('deleted')}, not 2")
    _counted(out, 2, "the delete")
    expect(await lc.objects(ctx) == count - 2 and not await there(ctx, *ids), "the two lines are not gone")
    await undone(ctx, count, ids)
    return (f"two lines deleted (2 erased counted); one Ctrl+Z gave both back. The usual box, its words and Bring them "
            f"back were not looked at. {_OFF}")


async def bd2_a_layer_from_an_earlier_job_counts_as_erased(ctx: Context) -> str:
    made = await data(ctx, layers.autocad_create_layer(name="LC-BD2"))
    expect(made.get("created") is True, f"the layer was not made new: {str(made)[:120]}")
    out = await data(ctx, layers.autocad_delete_layer(name="LC-BD2", confirm=True))
    expect(out.get("deleted") is True, f"the delete answered {str(out)[:140]}")
    expect(_erased(out) >= 1, "the layer made in an earlier job was not counted as erased")
    expect(not await lc.has_layer(ctx, "LC-BD2"), "the layer is still there")
    await lc.by_hand_undo(ctx)
    expect(await lc.has_layer(ctx, "LC-BD2"), "after one Ctrl+Z the layer is not back")
    return ("a layer made in one job and deleted in the next is counted as erased, which is what brings up the "
            f"box; one Ctrl+Z brought it back. Deleted with autocad_delete_layer; autocad_purge was not tried, and the box was not "
            f"raised or looked at. {_OFF}")


# ---------------------------------------------------------------------------
# BG - a replace step inside a sequence, and four more tools
# ---------------------------------------------------------------------------


def _join_steps(o: tuple[float, float], layer: str, a: str, b: str) -> list[dict[str, Any]]:
    return [{"tool": "autocad_draw_line", "args": {"start": _at(o, 0, 500), "end": _at(o, 500, 500), "layer": layer}},
            {"tool": "autocad_join_curves", "args": {"handles": [a, b]}}]


async def _ran_and_taken_back(ctx: Context, out: dict[str, Any], a: str, b: str, count: int) -> None:
    """Both steps ran, a line C and one joined line are there; undo_last takes both away."""
    expect(out.get("ran") == 2 and not out.get("failed"), f"ran {out.get('ran')}, failed {out.get('failed')}")
    c = str((out["steps"][0].get("result") or {}).get("handle"))
    expect(await there(ctx, a, b, c) == [a, c] and await lc.objects(ctx) == count,
           "not line C and one joined line with B erased")
    await length(ctx, a, 1800, "the joined line")
    await data(ctx, activity.autocad_undo_last())
    expect(not await there(ctx, c), "after undo_last line C is still there")
    await _walls_back(ctx, a, b, count)


async def bg2_a_sequence_with_a_join_is_one_undo_last(ctx: Context) -> str:
    o = lc.origin("BG2")
    a, b = await _walls(ctx, o, "LC-BG2")
    count = await lc.objects(ctx)
    raw = await do(ctx, sequence.autocad_sequence(steps=_join_steps(o, "LC-BG2", a, b)))
    out = read(raw)
    said = lc.first_line(raw)
    expect(said.startswith("DONE"), f"the first line is {said!r}, not DONE")
    _counted(out, 1, "the sequence")
    await _ran_and_taken_back(ctx, out, a, b, count)
    return ("line C and one joined line, B erased, the first line DONE; autocad_undo_last took back the whole sequence (C "
            f"gone, A and B back). The box and Keep the change were not tried. {_OFF}")


async def bg4_a_saved_command_with_a_join_is_one_undo_last(ctx: Context) -> str:
    o = lc.origin("BG4")
    a, b = await _walls(ctx, o, "LC-BG4")
    name = f"LC-BG4-{uuid4().hex[:8]}"
    await data(ctx, saved_commands.autocad_saved_command(
        action="save", name=name, description="live check BG4", steps=_join_steps(o, "LC-BG4", "{{a}}", "{{b}}"),
        inputs={"a": {"description": "first wall", "example": a}, "b": {"description": "second wall", "example": b}},
    ))
    try:
        count = await lc.objects(ctx)
        out = await data(ctx, saved_commands.autocad_saved_command(action="run", name=name, inputs={"a": a, "b": b}))
        await _ran_and_taken_back(ctx, out, a, b, count)
    finally:
        await saved_commands.autocad_saved_command(action="delete", name=name)
    return ("the saved command drew line C and joined A and B; one autocad_undo_last took the whole command back, nothing "
            f"doubled. The runner's saved command was deleted. Enter in the box was not tried. {_OFF}")


async def bg5_a_union_and_a_subtract_give_back_both_solids(ctx: Context) -> str:
    o = lc.origin("BG5")
    one = await _box(ctx, _at(o, 0, 0), "LC-BG5")
    two = await _box(ctx, _at(o, 500, 0), "LC-BG5")
    count = await lc.objects(ctx)
    out = await data(ctx, solids.autocad_solid_boolean(operation="union", handle=one, others=[two]))
    _counted(out, 1, "the union")
    await volume(ctx, one, 1.5 * BOX_VOLUME, "the union of two boxes overlapping by half")
    await undone(ctx, count, [one, two])
    await volume(ctx, one, BOX_VOLUME, "after one Ctrl+Z the first box")
    await volume(ctx, two, BOX_VOLUME, "after one Ctrl+Z the second box")

    plate = await _box(ctx, _at(o, 3000, 0), "LC-BG5", height=100)
    bolt = await _solid(ctx, "cylinder", [*_at(o, 3000, 0), -100], "LC-BG5", radius=100, height=300)
    count = await lc.objects(ctx)
    cut = await data(ctx, solids.autocad_solid_boolean(operation="subtract", handle=plate, others=[bolt]))
    _counted(cut, 1, "the subtract")
    await volume(ctx, plate, 60_000_000 - math.pi * 100**2 * 100, "the plate with its hole", 1e-4)
    await undone(ctx, count, [plate, bolt])
    await volume(ctx, plate, 60_000_000, "after one Ctrl+Z the plate")
    await volume(ctx, bolt, math.pi * 100**2 * 300, "after one Ctrl+Z the cylinder", 1e-4)
    return ("union 450,000,000 and subtract with its hole, the second solid erased each time (1 counted); each time one "
            f"Ctrl+Z gave both solids back at their old volumes. Enter in the box was not tried. {_OFF}")


async def bg6_a_block_in_place_is_undone_and_keeping_the_circle_erases_nothing(ctx: Context) -> str:
    o = lc.origin("BG6")
    (circle,) = await drawn(ctx, {"type": "circle", "center": _at(o, 0, 0), "radius": 100, "layer": "LC-BG6"})
    count = await lc.objects(ctx)
    out = await data(ctx, blocks.autocad_make_block(name="LC-BG6-A", handles=[circle], base_point=_at(o, 0, 0)))
    insert = str(out.get("handle"))
    _counted(out, 1, "the block in place")
    expect(await there(ctx, circle, insert) == [insert] and "LC-BG6-A" in await lc.names_in(ctx, "Blocks"),
           "not one insert of the new block in place of the circle")
    await undone(ctx, count, [circle], [insert])
    expect("LC-BG6-A" not in await lc.names_in(ctx, "Blocks"), "after one Ctrl+Z the new block is still in the block list")
    kept = await data(ctx, blocks.autocad_make_block(name="LC-BG6-B", handles=[circle], base_point=_at(o, 0, 0),
                                                     keep_originals=True))
    expect(kept.get("handle") is None and await there(ctx, circle) == [circle] and await lc.objects(ctx) == count,
           f"with keep_originals the drawing changed: {str(kept)[:140]}")
    _counted(kept, 0, "with keep_originals")
    return ("in place: the circle became an insert (1 erased counted) and one Ctrl+Z gave back the circle with no insert "
            "and no new block; with keep_originals nothing was erased, so there is nothing to ask about. Enter in the box "
            f"was not tried. {_OFF}")


async def bg7_an_array_on_a_line_gives_the_hanger_back(ctx: Context) -> str:
    o = lc.origin("BG7")
    hanger = await block_at(ctx, "LC-BG7-HANGER", _at(o, 0, 0), 50)
    path = await line(ctx, _at(o, 0, 0), _at(o, 3000, 0), "LC-BG7")
    made, items, count = await _array(ctx, hanger, pattern="path", path=path, count=4)
    _placed(items, [_at(o, 1000 * i, 0) for i in range(4)], "4 on a 3000 line")
    await undone(ctx, count, [hanger, path], [made])
    return (f"4 hangers in one array, the hanger taken in; one Ctrl+Z gave back the one hanger with no array on it. Enter "
            f"in the box was not tried. {_OFF}")


async def bg8_an_outline_erased_for_its_region_comes_back(ctx: Context) -> str:
    o = lc.origin("BG8")
    (outline,) = await drawn(ctx, {"type": "rectangle", "corner1": _at(o, 0, 0), "corner2": _at(o, 1000, 500),
                                   "layer": "LC-BG8"})
    count = await lc.objects(ctx)
    for erase in (True, False):
        asked = {"erase_outlines": True} if erase else {}
        out = await data(ctx, draw_extra.autocad_add_region(handles=[outline], **asked))
        made = [str(r["handle"]) for r in out.get("regions") or []]
        expect(out.get("created") == 1 and len(made) == 1, f"not one region: {str(out)[:140]}")
        _counted(out, 1 if erase else 0, "erasing the outline" if erase else "with erase_outlines left out")
        area = (await prop(ctx, made[0], "Area")).get("Area")
        expect(near(area, 500_000, 0.01), f"the region's area is {area}, not 500,000")
        if erase:
            expect(not await there(ctx, outline), "the outline is still there")
            await undone(ctx, count, [outline], made)
        else:
            expect(await there(ctx, outline) == [outline] and await lc.objects(ctx) == count + 1,
                   "with erase_outlines left out the outline did not stay")
    return ("the outline erased for its region (1 counted) and one Ctrl+Z gave it back with no region on it; left out, "
            f"the outline stayed and nothing was erased. Enter in the box was not tried. {_OFF}")


_NO_ERASE = frozenset({"no_erase_question"})

CHECKS: tuple[Check, ...] = tuple(Check(row, group, title, run, _NO_ERASE) for row, group, title, run in (
    ("AA3", "AA", "a rectangle opens, a circle becomes an arc", aa3_a_rectangle_opens_and_a_circle_becomes_an_arc),
    ("AA10", "AA", "a line, an arc and a line join", aa10_a_line_an_arc_and_a_line_join_with_the_arc_kept),
    ("AA13", "AA", "explode plain, skip attributes, take them", aa13_explode_plain_skips_attributes_then_takes_them),
    ("AB7", "AB", "a locked layer is merged and comes back", ab7_a_locked_layer_is_merged_and_one_undo_brings_it_back),
    ("AC1", "AC", "a circle becomes a tag block", ac1_a_circle_becomes_a_tag_block_with_three_attributes),
    ("AD2", "AD", "Overkill erases, stretches, one Ctrl+Z", ad2_overkill_confirm_erases_and_stretches_and_one_undo_brings_back),
    ("AI7", "AI", "a bend stays a bend round a valve", ai7_a_bend_stays_a_bend_either_side_of_a_valve),
    ("AP3", "AP", "regions take the outlines", ap3_regions_take_the_outlines_and_one_undo_brings_them_back),
    ("AQ1", "AQ", "seven hangers along a line", aq1_seven_hangers_along_a_line_are_one_array),
    ("AQ2", "AQ", "five on an arc and a bent line", aq2_five_along_an_arc_and_a_bent_line_turned_and_square),
    ("AQ3", "AQ", "a grid of diffusers either way", aq3_twelve_diffusers_in_a_grid_up_and_right_or_down_and_left),
    ("AQ4", "AQ", "a ring of circles in degrees", aq4_a_ring_of_circles_is_read_in_degrees),
    ("AR12", "AR", "a union separates into two again", ar12_a_union_of_two_boxes_separates_into_two_again),
    ("BC1", "BC", "a join comes back as two walls", bc1_a_join_comes_back_as_two_walls),
    ("BC3", "BC", "a kept join is taken back by undo_last", bc3_a_kept_join_is_taken_back_by_undo_last),
    ("BC4", "BC", "an explode leaves no block under", bc4_an_explode_leaves_no_block_under_the_pieces),
    ("BC5", "BC", "a trimmed and a broken circle come back", bc5_a_trimmed_and_a_broken_circle_come_back),
    ("BC7", "BC", "two deleted lines come back", bc7_two_deleted_lines_come_back),
    ("BD2", "BD", "a layer from an earlier job is an erase", bd2_a_layer_from_an_earlier_job_counts_as_erased),
    ("BG2", "BG", "a sequence with a join, one undo_last", bg2_a_sequence_with_a_join_is_one_undo_last),
    ("BG4", "BG", "a saved command with a join, one undo_last", bg4_a_saved_command_with_a_join_is_one_undo_last),
    ("BG5", "BG", "a union and a subtract give both back", bg5_a_union_and_a_subtract_give_back_both_solids),
    ("BG6", "BG", "a block in place is undone", bg6_a_block_in_place_is_undone_and_keeping_the_circle_erases_nothing),
    ("BG7", "BG", "an array gives the hanger back", bg7_an_array_on_a_line_gives_the_hanger_back),
    ("BG8", "BG", "an erased outline comes back", bg8_an_outline_erased_for_its_region_comes_back),
))

# BC2 (Esc, the X, the wait) and BG1 (Enter on a sequence) stay in live_check_keepbox.BY_EYE: once no box
# opens, nothing is left of them that BC1 and BG2 do not measure.
BY_EYE: dict[str, str] = {}
