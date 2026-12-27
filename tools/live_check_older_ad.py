"""Live rows of the oldest groups (A, D, J, K, M, N, AA, AB, AC, AE) that nobody had scripted yet.

Run by ``live_check.py``; see ``live_common.py`` for the rules every check keeps.

Most of them were left to an eye. Here a row measures the part that can be read back from the drawing, a file or
a picture, and its evidence says what was not looked at. The expected numbers are worked out here from the row,
never taken from what a tool answers.

A row whose names or counts are drawing-wide works in a new drawing of the runner's own, closed again without
saving. The few things no tool reads or does are functions here that start with ``_by_hand`` or ``_read``, so a
test can stand in for them.
"""

from __future__ import annotations

import io
import re
import zipfile
from pathlib import Path
from typing import Any

import live_common as lc
from live_check_early import _at, _folder, _lisp, closes_what_it_opens
from live_check_open_issues import (
    data,
    do,
    drawn,
    entity,
    props,
    refused,
    sheet,
    viewport,
)
from live_common import Check, Context, Refused, expect, near, near_point

from autocad_mcp.acad import xlsx
from autocad_mcp.tools import (
    between_drawings,
    blocks,
    dimensions_edit,
    draw,
    drawing_tools,
    edit2d,
    layer_states,
    modify,
    tables,
    takeoff,
)

_ADMIN = frozenset({"admin"})
_PUBLISH = frozenset({"publish"})
_ERASES = frozenset({"no_erase_question"})

_OFF = "The erase question was off, so no box opened"


async def _to_tab(ctx: Context, name: str) -> None:
    await lc.by_hand_variable(ctx, "CTAB", name)


# ---------------------------------------------------------------------------
# What no tool reads or does
# ---------------------------------------------------------------------------


async def _by_hand_definition(
    ctx: Context, block: str, *, drop: tuple[str, ...] = (), move: dict[str, list[float]] | None = None,
    add: tuple[tuple[str, str, list[float]], ...] = (),
) -> None:
    """Edit a block's attribute definitions, as in the Block Editor: ``drop`` tags, ``move`` them, ``add`` (tag, default, at)."""

    def edit(doc: Any) -> None:
        from autocad_mcp.core.variants import apoint

        block_ = doc.Blocks.Item(block)
        parts = [block_.Item(i) for i in range(int(block_.Count))]
        for part in parts:
            if str(part.ObjectName) != "AcDbAttributeDefinition":
                continue
            tag = str(part.TagString).upper()
            if tag in drop:
                part.Delete()
            elif tag in (move or {}):
                part.InsertionPoint = apoint(*(move or {})[tag])
        for tag, default, at in add:
            block_.AddAttribute(25.0, 0, tag, apoint(*at), tag, default)

    await lc._by_hand(ctx, f"edit the block {block}", edit)


async def _read_attributes(ctx: Context, handle: str) -> dict[str, dict[str, Any]]:
    """An insert's attributes, as ATTEDIT lists them: {tag: {"text", "at", "field"}}. ``field``: it holds one."""

    def read(doc: Any) -> dict[str, dict[str, Any]]:
        found: dict[str, dict[str, Any]] = {}
        for att in doc.HandleToObject(handle).GetAttributes():
            field = False
            if bool(att.HasExtensionDictionary):
                own = att.GetExtensionDictionary()
                field = any(str(own.GetName(own.Item(i))) == "ACAD_FIELD" for i in range(int(own.Count)))
            found[str(att.TagString).upper()] = {
                "text": str(att.TextString), "at": [round(float(v), 6) for v in att.InsertionPoint], "field": field,
            }
        return found

    return await lc._by_hand(ctx, "read an insert's attributes", read)


async def _read_lines_in(ctx: Context, block: str) -> list[list[list[float]]]:
    """The lines inside a block definition: [[x, y], [x, y]] each."""

    def read(doc: Any) -> list[list[list[float]]]:
        inside, found = doc.Blocks.Item(block), []
        for i in range(int(inside.Count)):
            part = inside.Item(i)
            if str(part.ObjectName) == "AcDbLine":
                found.append([[float(v) for v in end[:2]] for end in (part.StartPoint, part.EndPoint)])
        return found

    return await lc._by_hand(ctx, f"read the lines in {block}", read)


async def _read_owner(ctx: Context, handle: str) -> str:
    """The space an object is in: "Model", or the sheet's name."""

    def read(doc: Any) -> str:
        return str(doc.ObjectIdToObject(doc.HandleToObject(handle).OwnerID).Layout.Name)

    return await lc._by_hand(ctx, "find which space an object is in", read)


async def _by_hand_freeze_in(ctx: Context, port: str, layer: str) -> list[str]:
    """Freeze a layer in one viewport (VP Freeze) and say which layers that viewport freezes afterwards.

    No tool does it and COM has no property for it. AutoCAD takes it as one 1003 more, before the last two closing
    brackets of the viewport's own ACAD data; the read back is the viewport's list of frozen layers (group 331).
    """
    said = await _lisp(ctx, (
        "((lambda (/ vp ty vl tl ll nr) (vl-load-com) "
        f'(setq vp (vlax-ename->vla-object (handent "{port}"))) (vla-GetXData vp "ACAD" \'ty \'vl) '
        "(setq tl (append (reverse (cddr (reverse (vlax-safearray->list ty)))) (list 1003 1002 1002)) "
        "ll (append (reverse (cddr (reverse (vlax-safearray->list vl)))) "
        f'(mapcar \'vlax-make-variant (list "{layer}" "}}" "}}"))) nr (cons 0 (1- (length tl)))) '
        "(vla-SetXData vp (vlax-safearray-fill (vlax-make-safearray vlax-vbInteger nr) tl) "
        "(vlax-safearray-fill (vlax-make-safearray vlax-vbVariant nr) ll)) "
        "(vla-Display vp :vlax-false) (vla-Display vp :vlax-true) "
        "(mapcar \'(lambda (gp) (cdr (assoc 2 (entget (cdr gp))))) "
        f'(vl-remove-if-not \'(lambda (gp) (= 331 (car gp))) (entget (handent "{port}"))))))'))
    return [] if said == "nil" else said.strip("()").split()


async def _read_order(ctx: Context, space: str, handles: list[str]) -> list[str]:
    """These objects as the screen stacks them, the bottom one first.

    The space's own draw order table (ACAD_SORTENTS, what DRAWORDER writes) gives some objects another object's
    handle to sort by; one it does not name sorts by its own.
    """
    said = await _lisp(ctx, (
        "((lambda (/ bk dt en ls) (vl-load-com) (setq bk (vla-get-Block (vla-Item (vla-get-Layouts "
        f'(vla-get-ActiveDocument (vlax-get-acad-object))) "{space}")) '
        "dt (if (= :vlax-true (vla-get-HasExtensionDictionary bk)) (dictsearch (vlax-vla-object->ename "
        '(vla-GetExtensionDictionary bk)) "ACAD_SORTENTS"))) (foreach gp dt (cond ((= 331 (car gp)) (setq en (cdr gp))) '
        "((and en (= 5 (car gp))) (setq ls (cons (list (cdr (assoc 5 (entget en))) (cdr gp)) ls) en nil)))) "
        '(if ls ls "none")))'))
    keys = {own.upper(): sort.upper() for own, sort in re.findall(r"\(([0-9A-Fa-f]+) ([0-9A-Fa-f]+)\)", said)}
    return sorted(handles, key=lambda h: int(keys.get(h.upper(), h), 16))


# ---------------------------------------------------------------------------
# AA14, AB4, AB8 - draw order, dimension breaks, a layer frozen in one viewport
# ---------------------------------------------------------------------------


async def _stack(ctx: Context, space: str) -> str:
    """Two lines and a hatch over them, sent back, then a line above it and one under it. What it proved."""
    tab = "Model" if space == "model" else "LC-AA14"
    low, high, outline = await drawn(
        ctx, {"type": "line", "start": [0, 30], "end": [200, 30]}, {"type": "line", "start": [0, 70], "end": [200, 70]},
        {"type": "rectangle", "corner1": [50, 0], "corner2": [150, 100]}, space=space,
    )
    hatch = str((await data(ctx, draw.autocad_add_hatch(boundary_handles=[outline], pattern="SOLID", space=space)))["handle"])
    every = [low, high, outline, hatch]
    first = await _read_order(ctx, tab, every)
    if first != every:
        raise Refused(f"{tab}: the hatch drawn last is not on top to begin with ({first}), so there is nothing to send back")

    async def after(what: str, handles: list[str], order: str, reference: str | None = None) -> list[str]:
        await data(ctx, edit2d.autocad_draw_order(handles=handles, order=order, reference=reference))
        now = await _read_order(ctx, tab, every)
        expect(sorted(now) == sorted(every), f"{tab}, {what}: the stack reads {now}")
        return now

    now = await after("the hatch sent back", [hatch], "back")
    expect(now[0] == hatch, f"{tab}: the hatch sent back is number {now.index(hatch) + 1} from the bottom, not the first")
    now = await after("a line under the hatch", [low], "under", hatch)
    expect(now.index(low) == now.index(hatch) - 1, f"{tab}: asked under the hatch, the line is not just below it: {now}")
    now = await after("the line above the hatch", [low], "above", hatch)
    expect(now.index(low) == now.index(hatch) + 1, f"{tab}: asked above the hatch, the line is not just above it: {now}")
    return tab


@closes_what_it_opens
async def aa14_a_hatch_goes_behind_the_lines_in_a_new_drawing(ctx: Context) -> str:
    await lc.fresh(ctx)
    await _stack(ctx, "model")
    await sheet(ctx, "LC-AA14", "A3")
    await _to_tab(ctx, "LC-AA14")
    await _stack(ctx, "paper")
    return ("in a new drawing, in model space and on a sheet: a hatch drawn over two lines went to the bottom of AutoCAD's own "
            "draw order table (ACAD_SORTENTS, what DRAWORDER writes); then a line went just under it and just above it. The "
            "table was read, not the screen")


def _dimension(start: float, y: float, layer: str | None = None) -> Any:
    """Measure 2000 along x between two points at height ``start``, the dimension line at height ``y``."""
    return draw.autocad_add_dimension(dimension_type="aligned", point1=[0, start], point2=[2000, start],
                                      text_position=[1000, y], layer=layer)


def _gaps(lines: list[list[list[float]]], y: float) -> list[tuple[float, float]]:
    """Where a dimension line at height ``y`` is open: (from, to) for each hole between its pieces."""
    runs = sorted(sorted((a[0], b[0])) for a, b in lines if near(a[1], y, 0.01) and near(b[1], y, 0.01))
    holes, end = [], None
    for left, right in runs:
        if end is not None and left > end + 1e-6:
            holes.append((end, left))
        end = right if end is None else max(end, right)
    return holes


@closes_what_it_opens
async def ab4_dimensions_break_where_the_pipes_cross(ctx: Context) -> str:
    await lc.fresh(ctx)
    heights = {}
    for start, y in ((0.0, 500.0), (-50.0, -500.0)):  # one up, one down: they do not cross each other
        made = await data(ctx, _dimension(start, y))
        heights[str(made["handle"])] = y
    dims, pipes = list(heights), {}
    for x in (600.0, 1400.0):
        pipes[x] = (await drawn(ctx, {"type": "line", "start": [x, -800], "end": [x, 1600]}))[0]

    async def holes(handle: str) -> list[tuple[float, float]]:
        name = await _lisp(ctx, f'(cdr (assoc 2 (entget (handent "{handle}"))))')
        lines = await _read_lines_in(ctx, name)
        expect(lines, f"the dimension {handle} shows no line at all")
        return _gaps(lines, heights[handle])

    async def broken(where: list[float], when: str) -> float:
        wide = set()
        for handle in dims:
            found = await holes(handle)
            middles = [(a + b) / 2 for a, b in found]
            expect(len(found) == len(where) and all(near(m, x, 0.01) for m, x in zip(middles, where, strict=True)),
                   f"{when}: the dimension line at {heights[handle]:g} is open at {middles}, not at {where}")
            wide |= {round(b - a, 3) for a, b in found}
        expect(len(wide) == 1, f"{when}: the gaps are not all one size: {sorted(wide)}")
        return wide.pop()

    for handle in dims:
        expect(await holes(handle) == [], f"the dimension {handle} has a gap before anything was broken")
    out = await data(ctx, dimensions_edit.autocad_break_dimensions(handles=dims))
    expect(out.get("broken") == dims, f"it answered broken {out.get('broken')}, not both dimensions")
    size = await broken([600.0, 1400.0], "after the break")
    expect(int(await lc.variable("CMDACTIVE") or 0) == 0, "AutoCAD is still in a command after the break")
    await data(ctx, modify.autocad_move_entities(handles=[pipes[600.0]], displacement=[200, 0]))
    await broken([800.0, 1400.0], "after a pipe was moved 200")

    await lc.by_hand_layer(ctx, "LC-AB4-LOCKED")
    shut = str((await data(ctx, _dimension(1000.0, 1300.0, layer="LC-AB4-LOCKED")))["handle"])
    heights[shut] = 1300.0
    await lc.by_hand_lock(ctx, "LC-AB4-LOCKED")
    refused(await do(ctx, dimensions_edit.autocad_break_dimensions(handles=[dims[0], pipes[1400.0]])), "not a dimension", "a line in the list")
    refused(await do(ctx, dimensions_edit.autocad_break_dimensions(handles=[shut])), "locked layer", "a dimension on a locked layer")
    expect(await holes(shut) == [], "the refused dimension was broken")
    await broken([800.0, 1400.0], "after the two refusals")

    out = await data(ctx, dimensions_edit.autocad_break_dimensions(handles=dims, remove=True))
    expect(out.get("unbroken") == dims, f"it answered unbroken {out.get('unbroken')}, not both dimensions")
    for handle in dims:
        expect(await holes(handle) == [], f"after remove=true the dimension {handle} still has a gap")
    expect(int(await lc.variable("CMDACTIVE") or 0) == 0, "AutoCAD is still in a command after the remove")
    return (f"both dimension lines open {size:g} wide, centred on each of the two pipes, and no command left open; a pipe moved 200 "
            "took its gaps with it; a line in the list and a dimension on a locked layer were refused and nothing changed; "
            "remove=true closed every gap. Read from the lines AutoCAD draws the dimensions with, not from the screen")


@closes_what_it_opens
async def ab8_a_layer_frozen_in_one_viewport_is_merged(ctx: Context) -> str:
    await lc.fresh(ctx)
    for name in ("DUCT", "M-DUCT"):
        await lc.by_hand_layer(ctx, name)
    ducts = await drawn(ctx, *({"type": "line", "start": [0, y], "end": [1000, y], "layer": "DUCT"} for y in (0, 200)))
    await sheet(ctx, "LC-AB8", "A3")
    await _to_tab(ctx, "LC-AB8")
    port = await viewport(ctx, "LC-AB8", [500.0, 100.0], [200.0, 150.0], (150.0, 100.0))
    frozen = await _by_hand_freeze_in(ctx, port, "DUCT")
    if [name.upper() for name in frozen] != ["DUCT"]:
        raise Refused(f"the runner could not freeze DUCT in the viewport (it freezes {frozen}), so there is nothing to try")
    await _to_tab(ctx, "Model")
    out = await data(ctx, layer_states.autocad_merge_layers(layers=["DUCT"], into="M-DUCT", confirm=True))
    on = [(await props(ctx, handle, "Layer")).get("Layer") for handle in ducts]
    expect(on == ["M-DUCT"] * 2 and not out.get("failed"), f"after the merge the two ducts are on {on}, failed {out.get('failed')}")
    left = "DUCT" in await lc.names_in(ctx, "Layers")
    if out.get("removed") == ["DUCT"]:
        expect(not left and not out.get("kept"), f"it says DUCT was removed: in the layer list {left}, kept {out.get('kept')}")
        how = "DUCT was removed all the same"
    else:
        why = next((str(row.get("why") or "") for row in out.get("kept") or [] if row.get("layer") == "DUCT"), "")
        expect(left and len(why.split()) > 3, f"removed {out.get('removed')}, kept {out.get('kept')}, DUCT in the layer list {left}")
        how = f"DUCT was kept, and the answer says why: '{why[:200]}'"
    return f"DUCT frozen in one viewport: both ducts went to M-DUCT and none is left on DUCT; {how}. {_OFF}"


# ---------------------------------------------------------------------------
# AC3, AC4, AC5 - attributes brought in step with a changed block
# ---------------------------------------------------------------------------


async def _tagged(ctx: Context, block: str, attributes: list[dict[str, Any]]) -> None:
    """A round block with these attributes, its circle kept beside the inserts to come."""
    (circle,) = await drawn(ctx, {"type": "circle", "center": [0, 0], "radius": 100})
    await data(ctx, blocks.autocad_make_block(name=block, handles=[circle], base_point=[0, 0], keep_originals=True, attributes=attributes))


async def _placed(ctx: Context, block: str, at: list[float], tag: str, value: str, layer: str | None = None) -> str:
    made = await data(ctx, draw.autocad_insert_block(block_name=block, position=at, attributes={tag: value}, layer=layer))
    return str(made["handle"])


@closes_what_it_opens
async def ac3_a_changed_definition_reaches_four_tags(ctx: Context) -> str:
    await lc.fresh(ctx)
    block, names = "VALVE TAG", ["V-101", "V-102", "V-103", "V-104"]
    await _tagged(ctx, block, [{"tag": "TAG", "default": "V-101", "position": [0, 0], "height": 25},
                               {"tag": "SIZE", "default": "DN50", "position": [0, -60], "height": 25}])
    valves = [await _placed(ctx, block, [1000.0 * n, 1000.0], "TAG", name) for n, name in enumerate(names)]
    await _by_hand_definition(ctx, block, drop=("SIZE",), add=(("FLOW", "2.5 l/s", [0, -120, 0]),))

    async def typed() -> list[dict[str, str]]:
        return [{tag: a["text"] for tag, a in (await _read_attributes(ctx, handle)).items()} for handle in valves]

    old = [{"TAG": name, "SIZE": "DN50"} for name in names]
    new = [{"TAG": name, "FLOW": "2.5 l/s"} for name in names]
    now = await typed()
    expect(now == old, f"before the sync the four carry {now}")
    count = await lc.objects(ctx)
    dry = await data(ctx, blocks.autocad_sync_attributes(block=block, dry_run=True))
    said = {str(row.get("handle")): row for row in dry.get("inserts") or []}
    expect(sorted(said) == sorted(valves), f"the dry run lists the inserts {sorted(said)}, not the four {sorted(valves)}")
    for handle, name in zip(valves, names, strict=True):
        row = said[handle]
        expect(row.get("keep") == {"TAG": name} and row.get("add") == {"FLOW": "2.5 l/s"} and row.get("drop") == ["SIZE"],
               f"the dry run says of {name}: keep {row.get('keep')}, add {row.get('add')}, drop {row.get('drop')}")
    expect(await typed() == old and await lc.objects(ctx) == count, "the dry run changed the drawing")
    out = await data(ctx, blocks.autocad_sync_attributes(block=block))
    expect(out.get("touched") == 4, f"the sync touched {out.get('touched')}, not 4")
    now = await typed()
    expect(now == new, f"after the sync the four carry {now}")
    flows = [(await _read_attributes(ctx, handle))["FLOW"]["at"] for handle in valves]
    expect(all(near_point(at, [1000.0 * n, 880.0], 1e-3) for n, at in enumerate(flows)),
           f"the FLOW attributes sit at {flows}, not 120 under each valve")
    await lc.by_hand_undo(ctx)
    back = await typed()
    expect(back == old, f"after one Ctrl+Z the four carry {back}")
    return ("the dry run listed four inserts, each keeping its own TAG, gaining FLOW and losing SIZE, and changed nothing; then each "
            f"reads its own V-10x with FLOW 2.5 l/s 120 under it and no SIZE; one Ctrl+Z brought SIZE back on all four. {_OFF}. "
            "The definition was edited by the runner, not in the Block Editor")


async def _changed_copies(ctx: Context) -> tuple[str, list[str]]:
    """Three copies of one of AutoCAD's sample dynamic blocks, each with a tag and each changed by one of its choices."""
    for path in (await lc.dynamic_block_files(ctx))[:2]:
        try:
            brought = await data(ctx, drawing_tools.autocad_import_from_drawing(path=path, kind="blocks"))
        except lc.Failed:
            continue  # this sample could not be read, which is not what the row measures
        names = [n for n in [*(brought.get("imported") or []), *(brought.get("skipped_existing") or [])] if not n.startswith("*")]
        for name in names[:10]:
            await _by_hand_definition(ctx, name, add=(("LC_TAG", "T-0", [0, 0, 0]),))
            copies = [await _placed(ctx, name, [5000.0 * n, 0.0], "LC_TAG", f"T-{n + 1}") for n in range(3)]
            if all([await _changed(ctx, handle) for handle in copies]):
                return name, copies
            for handle in copies:
                await lc.by_hand_erase(ctx, handle)
    raise Refused("no dynamic block to try it on: AutoCAD's own sample blocks (Sample, Dynamic Blocks) are not on this PC or could not be changed")


async def _changed(ctx: Context, handle: str) -> bool:
    """Another value for the first choice a dynamic block has. True when AutoCAD now keeps it as a *U copy."""
    try:
        found = (await data(ctx, takeoff.autocad_get_dynamic_properties(handle=handle))).get("properties") or []
        for prop in found:
            others = [v for v in prop.get("allowed") or [] if v != prop.get("value")]
            if prop.get("read_only") or prop.get("name") == "Origin" or not others:
                continue
            await data(ctx, takeoff.autocad_set_dynamic_properties(handle=handle, values={prop["name"]: others[0]}))
            return (await lc.stored_block(ctx, handle)).upper().startswith("*U")
    except lc.Failed:
        pass  # not a dynamic block, or not one that takes the change: the next one is tried
    return False


@closes_what_it_opens
async def ac4_changed_copies_of_a_dynamic_block_are_synced(ctx: Context) -> str:
    await lc.fresh(ctx)
    block, copies = await _changed_copies(ctx)

    async def tags() -> list[dict[str, Any]]:
        return [(await _read_attributes(ctx, handle)).get("LC_TAG") or {} for handle in copies]

    before = await tags()
    expect([a.get("text") for a in before] == ["T-1", "T-2", "T-3"], f"before the sync the three read {before}")
    step = [120.0, -80.0]
    await _by_hand_definition(ctx, block, move={"LC_TAG": [*step, 0.0]})
    out = await data(ctx, blocks.autocad_sync_attributes(block=block))
    expect(out.get("touched") == 3, f"the sync touched {out.get('touched')}, not 3")
    after = await tags()
    expect([a.get("text") for a in after] == ["T-1", "T-2", "T-3"], f"after the sync the three read {[a.get('text') for a in after]}")
    for n, handle in enumerate(copies):
        scale = float((await props(ctx, handle, "XEffectiveScaleFactor")).get("XEffectiveScaleFactor") or 1.0)
        moved = [after[n]["at"][i] - before[n]["at"][i] for i in range(2)]
        expect(near_point(moved, [v * scale for v in step], 1e-3),
               f"T-{n + 1} moved by {moved}, not the {step} its definition moved (scale {scale:g})")
    stored = [await lc.stored_block(ctx, handle) for handle in copies]
    expect(all(name.upper().startswith("*U") for name in stored), f"after the sync the copies are stored as {stored}")
    return (f"three changed copies of '{block}' ({', '.join(stored)}): all 3 touched, T-1 to T-3 kept, and each attribute moved the "
            "120, -80 its definition moved. The definition was edited by the runner, not in the Block Editor")


@closes_what_it_opens
async def ac5_a_locked_insert_and_a_field_are_left_alone(ctx: Context) -> str:
    await lc.fresh(ctx)
    block = "LC-AC5-PUMP"
    await _tagged(ctx, block, [{"tag": "TAG", "default": "P-0", "position": [0, 0], "height": 25}])
    await lc.by_hand_layer(ctx, "LC-AC5-LOCKED")
    plain = await _placed(ctx, block, [1000.0, 0.0], "TAG", "P-1")
    shut = await _placed(ctx, block, [2000.0, 0.0], "TAG", "P-2", layer="LC-AC5-LOCKED")
    field = await _placed(ctx, block, [3000.0, 0.0], "TAG", "P-3")
    await lc.by_hand_attribute(ctx, field, {"TextString": '%<\\AcVar Date \\f "yyyy">%'})
    await lc.by_hand_lock(ctx, "LC-AC5-LOCKED")

    async def tag(handle: str) -> dict[str, Any]:
        return (await _read_attributes(ctx, handle)).get("TAG") or {}

    before = {handle: await tag(handle) for handle in (plain, shut, field)}
    if not before[field].get("field"):
        raise Refused("AutoCAD made no field of the runner's field code in the attribute, so there is no field to keep")
    await _by_hand_definition(ctx, block, move={"TAG": [0.0, 150.0, 0.0]})
    out = await data(ctx, blocks.autocad_sync_attributes(block=block))
    skipped = out.get("skipped") or []
    expect(out.get("touched") == 2 and [row.get("handle") for row in skipped] == [shut] and "locked" in str(skipped[0].get("why")),
           f"touched {out.get('touched')}, skipped {skipped}: not two touched and the locked one skipped for its layer")
    kept = (out.get("synced") or {}).get("kept_as_they_were")
    expect(kept == 1, f"kept_as_they_were is {kept}, not 1 (the field)")
    after = {handle: await tag(handle) for handle in (plain, shut, field)}
    expect(after[plain].get("text") == "P-1" and near_point(after[plain].get("at"), [1000, 150, 0], 1e-3),
           f"the plain one reads {after[plain]}, not P-1 where the definition has it now")
    expect(after[shut] == before[shut], f"the insert on the locked layer went from {before[shut]} to {after[shut]}")
    expect(after[field] == before[field], f"the attribute with the field went from {before[field]} to {after[field]}")
    return ("the insert on a locked layer is in 'skipped' for its layer and unchanged; the plain one moved to where the definition has "
            f"TAG now and kept P-1; the one with a date field still holds it (it shows {after[field]['text']}) and is counted as kept as it was")


# ---------------------------------------------------------------------------
# AC10, AC16 - a date in a sheet, objects copied from another drawing's sheet
# ---------------------------------------------------------------------------

# 21 December 2025, as Excel stores a date: days since 30 December 1899.
_DATE = 46012


def _date_book(path: Path) -> None:
    """A workbook with a real date in B2, as Excel stores one (Heron's own writer only writes text)."""
    with zipfile.ZipFile(io.BytesIO(xlsx.write([("Sheet1", [["TAG", "DATE", "NOTE"], ["P-1", "", "new"]], None)]))) as made:
        parts = {name: made.read(name).decode("utf-8") for name in made.namelist()}
    page, styles = "xl/worksheets/sheet1.xml", "xl/styles.xml"
    parts[page] = re.sub(r'(<c r="A2".*?</c>)(<c r="B2".*?</c>|<c r="B2"[^>]*/>)?', rf'\1<c r="B2" s="3"><v>{_DATE}</v></c>', parts[page])
    parts[styles] = parts[styles].replace('<cellXfs count="3">', '<cellXfs count="4">').replace(
        "</cellXfs>", '<xf numFmtId="14" fontId="0" fillId="0" borderId="0" xfId="0" applyNumberFormat="1"/></cellXfs>')
    path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as out:
        for name, text in parts.items():
            out.writestr(name, text)


async def ac10_a_date_cell_is_left_empty_and_listed(ctx: Context) -> str:
    book = _folder(ctx) / "LC-AC10" / "pumps.xlsx"
    _date_book(book)
    out = await data(ctx, tables.autocad_table_from_excel(path=str(book), position=_at(lc.origin("AC10"), 0, 0), link=False))
    expect(out.get("created") is True and out.get("linked") is False, f"created {out.get('created')}, linked {out.get('linked')}")
    told = out.get("excel_converted") or []
    expect([row.get("cell") for row in told] == ["B2"] and "date" in str(told[0].get("shown_as")),
           f"excel_converted lists {told}, not the one date in B2")
    cells = (await lc.table_facts(ctx, str(out["handle"]), [[1, 0], [1, 1], [1, 2]])).get("cells") or []
    texts = [cell.get("text") for cell in cells]
    expect(texts == ["P-1", "", "new"], f"the table's second row reads {texts}, not P-1, nothing, new")
    return (f"a date in B2 ({_DATE} shown as a date): the table was filled, that cell is empty with P-1 and new beside it, and "
            f"excel_converted lists B2 as '{told[0].get('shown_as')}'. The workbook was written by the runner, not saved by Excel")


@closes_what_it_opens
async def ac16_sheet_objects_land_on_the_other_drawing_s_sheet(ctx: Context) -> str:
    await lc.other_drawing(ctx, "LC-AC16", "pump-room.dwg")
    first = (await lc.tabs(ctx))[0]
    await _to_tab(ctx, first)
    frame, pipe = await drawn(ctx, {"type": "rectangle", "corner1": [20, 20], "corner2": [60, 40], "layer": "M-EQPT"},
                              {"type": "line", "start": [60, 30], "end": [120, 30], "layer": "M-EQPT"}, space="paper")
    await data(ctx, blocks.autocad_make_block(name="LC-AC16-SKID", handles=[frame], base_point=[20, 20], keep_originals=True))
    placed = await data(ctx, draw.autocad_insert_block(block_name="LC-AC16-SKID", position=[20, 20], layer="M-EQPT", space="paper"))
    skid = str(placed["handle"])
    expect(await _read_owner(ctx, skid) == first and await _read_owner(ctx, pipe) == first,
           "the objects to copy are not on pump-room.dwg's sheet")
    await lc.other_drawing(ctx, "LC-AC16", "plan.dwg")
    await sheet(ctx, "LC-AC16", "A3")
    await _to_tab(ctx, "LC-AC16")
    count = await lc.objects(ctx)
    out = await data(ctx, between_drawings.autocad_copy_from_drawing(
        source="pump-room", handles=[skid, pipe], base_point=[0, 0], to_point=[100, 50], space="paper"))
    new = [str(h) for h in out.get("handles") or []]
    expect(out.get("copied") == 2 and len(new) == 2, f"copied {out.get('copied')}, handles {new}")
    owners = [await _read_owner(ctx, handle) for handle in new]
    expect(owners == ["LC-AC16"] * 2, f"they landed on {owners}, not on plan.dwg's sheet LC-AC16")
    expect(await lc.objects(ctx) == count, "something came into plan.dwg's model space as well")
    found = {str(ent.get("type")): ent for ent in [await entity(ctx, handle) for handle in new]}
    block, line = found.get("block") or {}, found.get("line") or {}
    expect(block.get("block_name") == "LC-AC16-SKID" and near_point(block.get("insertion_point"), [120, 70], 1e-6),
           f"the skid came as {block.get('block_name')} at {block.get('insertion_point')}, not at 120,70")
    expect(near_point(line.get("start"), [160, 80], 1e-6) and near_point(line.get("end"), [220, 80], 1e-6),
           f"the pipe runs from {line.get('start')} to {line.get('end')}, not from 160,80 to 220,80")
    expect("M-EQPT" in await lc.names_in(ctx, "Layers"), "the layer M-EQPT did not come along")
    return ("a block and a line from pump-room.dwg's sheet landed on the sheet in front in plan.dwg, 100,50 from where they were, with "
            "their layer; its model space kept its count. Ctrl+Z was not tried here (AC14 has it)")


CHECKS: tuple[Check, ...] = (
    Check("AA14", "AA", "A hatch goes behind the lines, in model space and on a sheet",
          aa14_a_hatch_goes_behind_the_lines_in_a_new_drawing, _ADMIN),
    Check("AB4", "AB", "Dimensions break where the pipes cross, and close again", ab4_dimensions_break_where_the_pipes_cross, _ADMIN),
    Check("AB8", "AB", "A layer frozen in one viewport is merged", ab8_a_layer_frozen_in_one_viewport_is_merged, _ERASES | _ADMIN),
    Check("AC3", "AC", "A changed definition reaches four tags", ac3_a_changed_definition_reaches_four_tags, _ERASES),
    Check("AC4", "AC", "Changed copies of a dynamic block are synced", ac4_changed_copies_of_a_dynamic_block_are_synced),
    Check("AC5", "AC", "A locked insert and a field are left alone", ac5_a_locked_insert_and_a_field_are_left_alone),
    Check("AC10", "AC", "A date cell is left empty and listed", ac10_a_date_cell_is_left_empty_and_listed),
    Check("AC16", "AC", "Sheet objects land on the other drawing's sheet", ac16_sheet_objects_land_on_the_other_drawing_s_sheet),
)

# The rows of these groups that only a person can answer have their reason in the older file of each group.
BY_EYE: dict[str, str] = {}
