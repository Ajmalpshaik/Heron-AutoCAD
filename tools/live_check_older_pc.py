"""Live checks for the rows of S, BC, BL, BQ, BR, BT, BU, BV, CI, CJ, CK, CL and CM that were still left to a person.

Run by ``live_check.py``; see ``live_common.py`` for the rules every check keeps.

Most of these rows were written as clicks: a layer made in the manager, a sheet tab
pressed, a drawing opened by hand. What the click does is done here over COM, without
Heron, and what it leaves is read back from AutoCAD: names, places, sizes, scales,
layer flags, the words of an answer. Where only a part of a row can be measured the
evidence says what was not looked at.
"""

from __future__ import annotations

import math
import os
import re
import stat
import tempfile
import time
import zlib
from collections.abc import Callable
from pathlib import Path
from typing import Any

import live_common as lc
from live_check_compare import build
from live_check_december import (
    _at,
    _box_of,
    _circle_by_heron,
    _count,
    _line,
    _undo_refused,
    _value,
    owner_of,
)
from live_check_drawings import _heron_opens
from live_check_early import (
    _folder,
    _leftovers,
    _pdf_sheets,
    _publish,
    _ref_file,
    _three_sheets,
    closes_what_it_opens,
)
from live_check_newer_tools import in_a_metric_drawing
from live_check_open_issues import (
    _to_tab,
    data,
    do,
    drawn,
    ends_on_model,
    entity,
    in_its_own_drawing,
    picture,
    props,
    refused,
    sheet,
    viewport,
)
from live_common import Check, Context, Refused, expect, near, near_point

from autocad_mcp.core.answers import body
from autocad_mcp.tools import (
    activity,
    advanced,
    annotate,
    arrays,
    batch,
    blocks,
    cleanup,
    coordinates,
    dimensions,
    document,
    draw,
    edit2d,
    layer_states,
    layers,
    lighting,
    modify,
    publish,
    query,
    settings,
    shapes,
    sheets,
    solids,
    text_tools,
    xrefs,
)

_ADMIN = frozenset({"admin"})
_PUBLISH = frozenset({"publish"})
_NEW = frozenset({"new_plugin"})
_ERASES = frozenset({"no_erase_question"})

# ---------------------------------------------------------------------------
# What the modeller does by hand, and what no tool says: over COM, in the runner's own drawing
# ---------------------------------------------------------------------------


async def by_hand_text_style(ctx: Context, name: str) -> None:
    """A new text style, as the Text Style window makes one."""
    await lc._by_hand(ctx, "make a text style", lambda doc: str(doc.TextStyles.Add(name).Name))


async def by_hand_layer_colour(ctx: Context, layer: str, colour: int) -> None:
    def turn(doc: Any) -> None:
        doc.Layers.Item(layer).Color = colour

    await lc._by_hand(ctx, "recolour a layer", turn)


async def by_hand_ucs(ctx: Context, name: str, origin: list[float]) -> None:
    """A UCS of the modeller's own at another origin, saved under a name and made current."""

    def turn(doc: Any) -> None:
        from autocad_mcp.core.variants import apoint

        x, y = origin
        doc.ActiveUCS = doc.UserCoordinateSystems.Add(apoint(x, y, 0), apoint(x + 1, y, 0), apoint(x, y + 1, 0), name)

    await lc._by_hand(ctx, "set a UCS", turn)


async def by_hand_sheet(ctx: Context, name: str) -> None:
    """A new sheet, as right-click > New Layout makes one. It is not opened."""
    await lc._by_hand(ctx, "make a sheet", lambda doc: str(doc.Layouts.Add(name).Name))


async def sheet_objects(ctx: Context, name: str) -> list[dict[str, str]]:
    """What is on one sheet, in its own order: {"handle", "kind", "block"}. AutoCAD's own main viewport comes first."""

    def read(doc: Any) -> list[dict[str, str]]:
        block, rows = doc.Layouts.Item(name).Block, []
        for i in range(int(block.Count)):
            one = block.Item(i)
            kind = str(one.ObjectName)
            rows.append({"handle": str(one.Handle), "kind": kind,
                         "block": str(one.Name) if kind == "AcDbBlockReference" else ""})
        return rows

    return await lc._by_hand(ctx, "read what is on a sheet", read)


async def paper_in_inches(ctx: Context, name: str) -> bool:
    """Whether Page Setup shows this sheet in inches."""
    return await lc._by_hand(ctx, "read a sheet's paper units", lambda doc: int(doc.Layouts.Item(name).PaperUnits) == 0)


async def layer_flags(ctx: Context) -> dict[str, list[bool]]:
    """Every layer: on, frozen, locked, as the Layer Properties Manager shows them."""

    def read(doc: Any) -> dict[str, list[bool]]:
        found = [doc.Layers.Item(i) for i in range(int(doc.Layers.Count))]
        return {str(one.Name): [bool(one.LayerOn), bool(one.Freeze), bool(one.Lock)] for one in found}

    return await lc._by_hand(ctx, "read the layers", read)


async def xref_paths(ctx: Context) -> dict[str, str]:
    """The saved path of every xref, as the External References palette shows it."""

    def read(doc: Any) -> dict[str, str]:
        found = [doc.Blocks.Item(i) for i in range(int(doc.Blocks.Count))]
        return {str(one.Name): str(one.Path) for one in found if bool(one.IsXRef)}

    return await lc._by_hand(ctx, "read the xref paths", read)


async def hold_open(path: Path) -> Callable[[], None]:
    """Hold a file as a PDF viewer does: others may read it, nobody may write over it or move it. How to let go of it."""
    import ctypes
    from ctypes import wintypes

    windows = ctypes.WinDLL("kernel32", use_last_error=True)
    windows.CreateFileW.restype = wintypes.HANDLE
    windows.CreateFileW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, ctypes.c_void_p,
                                    wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE]
    windows.CloseHandle.argtypes = [wintypes.HANDLE]
    generic_read, share_read, open_existing = 0x80000000, 1, 3
    held = windows.CreateFileW(str(path), generic_read, share_read, None, open_existing, 0, None)
    if held is None or held == wintypes.HANDLE(-1).value:
        raise Refused(f"the runner could not hold the PDF open (Windows error {ctypes.get_last_error()})")
    return lambda: windows.CloseHandle(held) and None


def _packs_left() -> set[str]:
    return {p.name for p in Path(tempfile.gettempdir()).glob("heron-etransmit-*")}


def _pdf_words(path: Path) -> bytes:
    """A PDF's own objects with everything it keeps packed unpacked after them."""
    raw = path.read_bytes()
    parts = [raw]
    for found in re.finditer(rb"stream\r?\n", raw):
        end = raw.find(b"endstream", found.end())
        try:
            parts.append(zlib.decompressobj().decompress(raw[found.end():end]))
        except zlib.error:
            continue  # a picture or a font, packed another way
    return b"\n".join(parts)


def _pdf_titles(words: bytes) -> list[str]:
    """Every /Title in it, sorted: the document's own and one for each bookmark."""
    titles = []
    for found in re.findall(rb"/Title\s*(\((?:\\.|[^\\()])*\)|<[0-9A-Fa-f\s]*>)", words, re.S):
        if found.startswith(b"<"):
            digits = re.sub(rb"\s", b"", found[1:-1])
            raw = bytes.fromhex((digits + b"0" * (len(digits) % 2)).decode())
        else:
            raw = re.sub(rb"\\([0-7]{1,3})", lambda m: bytes([int(m.group(1), 8) & 255]), found[1:-1])
            raw = re.sub(rb"\\(.)", rb"\1", raw, flags=re.S)
        titles.append(raw[2:].decode("utf-16-be", "replace") if raw.startswith(b"\xfe\xff") else raw.decode("latin-1"))
    return sorted(titles)


def _names_heron(words: bytes) -> bool:
    """Whether Heron's temporary folder is named anywhere in it, in plain letters or in two bytes each."""
    low = words.lower()
    return b"~heron-" in low or "~heron-".encode("utf-16-be") in low or "~heron-".encode("utf-16-le") in low


def _rectangle(o: tuple[float, float], x: float, y: float, wide: float, high: float) -> dict[str, Any]:
    return {"type": "rectangle", "corner1": _at(o, x, y), "corner2": _at(o, x + wide, y + high)}


def _erased(out: dict[str, Any]) -> int:
    return int((out.get("heron_changes") or {}).get("erased") or 0)


def _said(raw: Any) -> str:
    """The words of an error, or "" when the job was done."""
    text = str(body(raw)) if isinstance(raw, str) else ""
    return text[6:].strip() if text.startswith("Error:") else ""


# ---------------------------------------------------------------------------
# S - hatches, variables, purge, a turned UCS, long AutoLISP
# ---------------------------------------------------------------------------


async def s4_each_hatch_has_its_own_pattern(ctx: Context) -> str:
    o = lc.origin("S4")
    edges = await drawn(ctx, *[_rectangle(o, 1500 * n, 0, 1000, 600) for n in range(3)])
    read = []
    for edge, (name, scale) in zip(edges, (("ANSI31", 20.0), ("AR-CONC", 1.0), ("SOLID", 1.0)), strict=True):
        made = await data(ctx, draw.autocad_add_hatch(boundary_handles=[edge], pattern=name, scale=scale))
        got = await props(ctx, str(made["handle"]), "ObjectName", "PatternName", "PatternType", "Area")
        expect(got.get("ObjectName") == "AcDbHatch", f"{name}: a {got.get('ObjectName')} was drawn, not a hatch")
        expect(str(got.get("PatternName")).upper() == name, f"{name}: the hatch's pattern is {got.get('PatternName')}")
        expect(got.get("PatternType") == 1, f"{name}: the pattern type is {got.get('PatternType')}, not 1 (predefined)")
        expect(near(got.get("Area"), 600_000, 1.0), f"{name}: the hatch covers {got.get('Area')}, not 1000 x 600")
        read.append(name)
    return f"three real hatches, each 600000 in area with its own pattern of type predefined: {', '.join(read)}"


@in_its_own_drawing
async def s5_a_point_variable_lands(ctx: Context) -> str:
    await data(ctx, document.autocad_set_variable(name="LIMMAX", value="42000,29700"))
    first = await _value(ctx, "LIMMAX")
    expect(near_point(first, [42000, 29700], 1e-6), f"set_variable: LIMMAX reads {first}, not 42000,29700")
    await data(ctx, document.autocad_set_variable(name="LIMMAX", value="1000,500"))
    between = await _value(ctx, "LIMMAX")
    expect(near_point(between, [1000, 500], 1e-6), f"set_variable: LIMMAX reads {between}, not 1000,500")
    out = await data(ctx, settings.autocad_drawing_setup(limits=[[0, 0], [42000, 29700]]))
    second = await _value(ctx, "LIMMAX")
    expect(near_point(second, [42000, 29700], 1e-6), f"drawing_setup: LIMMAX reads {second}, not 42000,29700")
    expect(not out.get("failed"), f"drawing_setup says it failed: {out.get('failed')}")
    low = await _value(ctx, "LIMMIN")
    expect(near_point(low, [0, 0], 1e-6), f"LIMMIN reads {low}, not 0,0")
    return "LIMMAX reads 42000,29700 after set_variable, and again after drawing_setup from 1000,500; LIMMIN 0,0"


@in_its_own_drawing
async def s6_an_unused_text_style_is_purged(ctx: Context) -> str:
    await by_hand_text_style(ctx, "LC-S6-UNUSED")
    expect("LC-S6-UNUSED" in await lc.names_in(ctx, "TextStyles"), "the text style to purge was not made")
    await data(ctx, advanced.autocad_purge(target="text_styles"))
    left = await lc.names_in(ctx, "TextStyles")
    expect("LC-S6-UNUSED" not in left, f"the unused text style is still there: {left}")
    expect("Standard" in left, f"the drawing's own Standard style is gone: {left}")
    active = await _value(ctx, "CMDACTIVE")
    expect(active in (0, "0"), f"AutoCAD is still in a command (CMDACTIVE {active})")
    return f"the unused style is gone, {', '.join(left)} left, and AutoCAD is back at its command line (CMDACTIVE 0)"


@in_its_own_drawing
async def s7_a_turned_ucs_turns_directions_too(ctx: Context) -> str:
    c, s = math.cos(math.radians(23)), math.sin(math.radians(23))
    await data(ctx, coordinates.autocad_set_ucs(mode="origin", origin=[2000, 1000], rotation=23))
    try:
        box = str((await data(ctx, solids.autocad_add_solid(
            shape="box", base=[0, 0], length=1000, width=600, height=200, coords="ucs")))["handle"])
        low, high = _box_of(await entity(ctx, box))
        wide, deep = high[0] - low[0], high[1] - low[1]
        expect(near(wide, 1000 * c + 600 * s, 0.1) and near(deep, 1000 * s + 600 * c, 0.1),
               f"the box spans {wide:.1f} x {deep:.1f}, not {1000 * c + 600 * s:.1f} x {1000 * s + 600 * c:.1f}: its 1000 side is not along the UCS X")
        await data(ctx, solids.autocad_transform_3d(handles=[box], operation="move", displacement=[1000, 0, 0], coords="ucs"))
        after, _ = _box_of(await entity(ctx, box))
        moved = [after[0] - low[0], after[1] - low[1]]
        expect(near_point(moved, [1000 * c, 1000 * s], 0.1), f"the move went {moved}, not 1000 along the UCS X ({1000 * c:.1f}, {1000 * s:.1f})")
        # The cut goes through a point near the box's end, so a plane along the world X would not split it 400 to 200.
        block = str((await data(ctx, solids.autocad_add_solid(
            shape="box", base=[0, 3000], length=1000, width=600, height=200, coords="ucs")))["handle"])
        cut = await data(ctx, solids.autocad_slice_solid(handles=[block], through=[450, 3100], plane="vertical_x", coords="ucs"))
        rows = cut.get("results") or []
        expect(len(rows) == 1 and rows[0].get("new_handle"), f"the slice gave {str(cut)[:160]}")
        halves = [(await props(ctx, str(rows[0][key]), "Volume")).get("Volume") for key in ("handle", "new_handle")]
        parts = sorted(float(v or 0) for v in halves)
        expect(near(parts[0], 4e7, 100) and near(parts[1], 8e7, 100), f"the slice left volumes {parts}, not 200 and 400 of the 600 width")
        profile = await data(ctx, batch.autocad_batch_draw(coords="ucs", operations=[
            {"type": "polyline", "points": [[0, 6200], [1000, 6200], [1000, 6400], [0, 6400]], "closed": True}]))
        ring = str((await data(ctx, solids.autocad_extrude_profile(
            handles=[str(h) for h in profile["handles"]], revolve_angle=360, axis_point=[0, 6000], axis_direction=[1, 0, 0], coords="ucs")))["handle"])
        volume, want = (await props(ctx, ring, "Volume")).get("Volume"), math.pi * (400**2 - 200**2) * 1000
        expect(near(volume, want, want * 1e-4), f"the revolved ring holds {volume}, not {want:.0f}: it did not turn about the UCS X")
        run = await data(ctx, dimensions.autocad_dimension_run(
            points=[[0, 9000], [1000, 9200], [2500, 9000]], axis="horizontal", offset=300, coords="ucs"))
        read = [await props(ctx, str(h), "Measurement") for h in run["handles"]]
        expect(len(read) == 2 and near(read[0].get("Measurement"), 1000, 0.01) and near(read[1].get("Measurement"), 1500, 0.01),
               f"the dimensions measure {[r.get('Measurement') for r in read]}, not 1000 and 1500 along the UCS X")
    finally:
        await data(ctx, coordinates.autocad_set_ucs(mode="world"))
    # Over COM a turned dimension's Rotation reads 0, so its angle is read from the drawing's own data (DXF group 50, radians).
    turned = []
    for h in run["handles"]:
        out = await data(ctx, advanced.autocad_run_lisp(expression=f'(rtos (cdr (assoc 50 (entget (handent "{h}")))) 2 8)'))
        turned.append(math.degrees(float(str(out.get("result")).strip('"'))) % 180)
    expect(all(near(t, 23, 0.01) for t in turned), f"the dimension lines are turned {turned} degrees, not 23")
    return ("UCS turned 23 degrees: the box's 1000 side, the 1000 move, the cut (400 and 200 of the width), the revolved ring's "
            "volume and the 1000 and 1500 dimensions all follow the UCS X axis. The UCS is world again")


async def s10_a_long_single_form_is_refused(ctx: Context) -> str:
    head, tail = '(setq lc-s10 "', '")'
    form = head + "x" * (2100 - len(head) - len(tail)) + tail
    said = refused(await do(ctx, advanced.autocad_run_lisp(expression=form)), "split it", "one form of 2,100 characters")
    out = await data(ctx, advanced.autocad_run_lisp(expression="(boundp 'lc-s10)"))
    expect(str(out.get("result")).strip().lower() in ("nil", "none", ""), f"the refused form reached AutoCAD: lc-s10 is bound ({out.get('result')})")
    return f"refused: '{said[:170]}'; the variable it would have set is not there"


# ---------------------------------------------------------------------------
# BC - the erase question off, and isolating an xref's layers
# ---------------------------------------------------------------------------


async def bc8_a_join_stays_with_the_question_off(ctx: Context) -> str:
    o = lc.origin("BC8")
    one, two = await drawn(ctx, _line(_at(o), _at(o, 1000), "0"), _line(_at(o, 1000), _at(o, 2000), "0"))
    out = await data(ctx, edit2d.autocad_join_curves(handles=[one, two]))
    note = str(out.get("heron_note") or "")
    expect("stay erased without asking" in note, f"the note does not say they stay erased without asking: '{note[:200]}'")
    expect(out.get("joined") == 2, f"{out.get('joined')} were joined, not 2")
    left = [h for h in (one, two) if await lc.exists(h)]
    joined = str(out["handle"])
    expect(await lc.exists(joined) and [h for h in left if h != joined] == [], f"after the join {left} of the two lines are still there")
    length = (await props(ctx, joined, "Length")).get("Length")
    expect(near(length, 2000, 1e-3), f"the joined line is {length} long, not 2000")
    return f"one line of 2000 stays. The note: '{note[:170]}'. Not looked at: that no box flashed up"


async def _with_mech(ctx: Context) -> None:
    """The xref MECH with a duct and a pipe layer, and one layer of the drawing's own; layer 0 current."""
    here = ctx.extra[-1]
    path = await _ref_file(ctx, "lc-bc10-mech.dwg", _line([0, 0], [1000, 0], "M-DUCT"), _line([0, 500], [1000, 500], "M-PIPE"))
    await lc.activate(ctx, here)
    await data(ctx, xrefs.autocad_attach_xref(path=str(path), name="MECH", insertion=[0, 0]))
    await drawn(ctx, _line([0, 1000], [1000, 1000], "LC-BC10-OWN"))
    flags = await layer_flags(ctx)
    expect({"MECH|M-DUCT", "MECH|M-PIPE", "LC-BC10-OWN"} <= set(flags), f"the drawing's layers are {sorted(flags)}")
    expect(await _value(ctx, "CLAYER") == "0", "layer 0 is not current")


@in_its_own_drawing
async def bc10_an_xref_layer_can_be_isolated(ctx: Context) -> str:
    await _with_mech(ctx)
    before = await layer_flags(ctx)
    await data(ctx, layer_states.autocad_isolate_layers(layers=["MECH|M-DUCT"]))
    seen = sorted(name for name, (on, frozen, _) in (await layer_flags(ctx)).items() if on and not frozen)
    current = await _value(ctx, "CLAYER")
    expect(seen == ["MECH|M-DUCT"], f"the layers still seen are {seen}, not only MECH|M-DUCT")
    expect(current == "0", f"the current layer is {current}, not 0")
    await data(ctx, layer_states.autocad_isolate_layers(action="unisolate"))
    after = await layer_flags(ctx)
    changed = sorted(name for name in {*before, *after} if before.get(name) != after.get(name))
    expect(not changed, f"after unisolate these layers are not as before: {changed}")
    return f"only MECH|M-DUCT was on of {len(before)} layers, with 0 still current (off); unisolate put every layer back"


@in_its_own_drawing
async def bc11_freezing_round_an_xref_layer_is_refused(ctx: Context) -> str:
    await _with_mech(ctx)
    before = await layer_flags(ctx)
    raw = await do(ctx, layer_states.autocad_isolate_layers(layers=["MECH|M-DUCT"], others="freeze"))
    said = refused(raw, "MECH|M-DUCT", "freezing every layer but an xref's")
    expect("others='off'" in said and "others='lock'" in said, f"it does not name others='off' and others='lock': {said[:220]}")
    expect(await layer_flags(ctx) == before, "the refusal changed a layer")
    states = (await data(ctx, layers.autocad_list_layers())).get("layer_states")
    if states is None:
        raise Refused("the layer states could not be read, so nothing is known about HERON-ISOLATE")
    names = [str(one.get("name")) for one in states]
    expect("HERON-ISOLATE" not in [n.upper() for n in names], f"the layer states hold {names}")
    return f"refused: '{said[:200]}'; every layer as before and no HERON-ISOLATE among the layer states"


# ---------------------------------------------------------------------------
# BL - which space a batch lands in, the first batch in a new drawing, tables
# ---------------------------------------------------------------------------


@in_a_metric_drawing
@ends_on_model
async def bl1_a_batch_lands_in_the_space_asked_for(ctx: Context) -> str:
    await sheet(ctx, "BL-1", activate=True)
    first = await data(ctx, batch.autocad_batch_draw(operations=[_line([300000, 0], [301000, 0], "0")]))
    expect(first.get("space") == "model" and first.get("layout") == "Model", f"the first batch says space {first.get('space')}, layout {first.get('layout')}")
    expect("'BL-1' put back" in str(first.get("space_note")), f"space_note reads {first.get('space_note')}")
    expect(await owner_of(ctx, str(first["handles"][0])) == "Model", "the line is not in model space")
    expect(await _value(ctx, "CTAB") == "BL-1", "BL-1 is not in front again after the first batch")
    paper = {"type": "rectangle", "corner1": [10, 10], "corner2": [100, 60]}
    second = await data(ctx, batch.autocad_batch_draw(operations=[paper], space="paper"))
    expect(second.get("space") == "paper" and second.get("layout") == "BL-1", f"the second batch says {second.get('space')}, {second.get('layout')}")
    expect(await owner_of(ctx, str(second["handles"][0])) == "BL-1", "the rectangle is not on the sheet")
    window = await viewport(ctx, "BL-1", [300500.0, 0.0], [300.0, 300.0], (200.0, 100.0))
    await lc.by_hand_into_viewport(ctx, window)
    inside = int(await _value(ctx, "CVPORT") or 0)
    if inside < 2:
        raise Refused(f"the runner could not go into the viewport (CVPORT {inside})")
    third = await data(ctx, batch.autocad_batch_draw(operations=[paper], space="paper"))
    expect(await owner_of(ctx, str(third["handles"][0])) == "BL-1", "from inside a viewport the rectangle is not on the sheet")
    back = int(await _value(ctx, "CVPORT") or 0)
    expect(back == inside, f"the viewport is not active again: CVPORT {inside} before and {back} after")
    await lc.by_hand_out_of_viewport(ctx)
    shape = await data(ctx, shapes.autocad_make_shape(shape="slot", settings={"length": 120, "width": 40, "origin": [300000, 2000]}))
    cloud = await data(ctx, annotate.autocad_add_revision_cloud(corner1=[300000, 3000], corner2=[301000, 3600], arc_length=100))
    for what, made in (("the slot", shape), ("the revision cloud", cloud)):
        expect(await owner_of(ctx, str(made["handles"][0])) == "Model", f"{what} is not in model space")
    expect(await _value(ctx, "CTAB") == "BL-1", "BL-1 is not in front after the slot and the cloud")
    return ("with BL-1 in front: the line, a slot and a revision cloud landed in model space and BL-1 was put back; both paper "
            f"rectangles landed on BL-1, the second from inside a viewport that was active again after it (CVPORT {inside})")


@in_its_own_drawing
@ends_on_model
async def bl3_new_sheets_come_without_a_viewport(ctx: Context) -> str:
    name = "LAYOUTCREATEVIEWPORT"  # AutoCAD keeps it itself: it outlives the drawing, so it is put back whatever happens
    was = await lc.by_hand_variable(ctx, name, 1)
    try:
        out = await data(ctx, settings.autocad_drawing_setup(new_layout_viewport=False))
        row = next((r for r in out.get("changed") or [] if r.get("variable") == name), None)
        expect(row is not None and int(row["from"]) == 1 and int(row["to"]) == 0, f"'changed' says {out.get('changed')}, not {name} 1 to 0")
        expect(int(await _value(ctx, name)) == 0, f"{name} does not read 0 after the setup")
        await by_hand_sheet(ctx, "LC-BL3")
        await _to_tab(ctx, "LC-BL3")
        windows = [r for r in await sheet_objects(ctx, "LC-BL3") if r["kind"] == "AcDbViewport"]
        expect(len(windows) <= 1, f"the new sheet opened with {len(windows) - 1} viewport(s) on it")
        lc.parse(await lc.as_chat(ctx, "autocad_set_variable", {"name": name, "value": 1}))
        expect(int(await _value(ctx, name)) == 1, f"{name} does not read 1 after value=1")
        lc.parse(await lc.as_chat(ctx, "autocad_set_variable", {"name": "DIMSCALE", "value": 50}))
        scale = await _value(ctx, "DIMSCALE")
        expect(near(scale, 50), f"DIMSCALE reads {scale}, not 50")
    finally:
        await lc.by_hand_variable(ctx, name, was)
    return (f"the setup says {name} 1 to 0 and it reads 0; a sheet added over COM opened with no viewport; the numbers 1 and 50 "
            "went through the chat's own door and read back. Not looked at: Admin off, and a sheet made with a right-click")


@closes_what_it_opens
async def bl5_the_first_batch_in_a_new_drawing(ctx: Context) -> str:
    outline = [[0, 0], [100, 0], [100, 40], [70, 40], [70, 80], [50, 100], [30, 80], [30, 40], [10, 40], [0, 20]]
    told = []
    for way in ("zoom extents", "CTAB set by AutoLISP"):
        made = await data(ctx, document.autocad_create_drawing())
        ctx.extra.append(str(made["name"]))  # ours from the moment it is there: the row closes it
        await data(ctx, document.autocad_status())
        if way == "zoom extents":
            await data(ctx, document.autocad_zoom(mode="extents"))
        else:
            await data(ctx, advanced.autocad_run_lisp(expression='(setvar "CTAB" "Model")'))
        began = time.monotonic()
        out = await data(ctx, batch.autocad_batch_draw(operations=[{"type": "polyline", "points": outline, "closed": True}]))
        seconds = time.monotonic() - began
        count = await _count(ctx)
        expect(out.get("created") == 1 and count == 1, f"after {way}: {out.get('created')} created and {count} objects in the drawing, not one")
        await data(ctx, blocks.autocad_make_block(name="LC-BL5", handles=[str(out["handles"][0])], base_point=[0, 0]))
        rows = (await data(ctx, query.autocad_list_entities(limit=10))).get("entities") or []
        expect([str(r.get("type")) for r in rows] == ["block"], f"after {way} and the block the drawing holds {[r.get('type') for r in rows]}")
        told.append(f"after {way} in {seconds:.1f} s, {'sent twice (retried)' if out.get('retried') else 'at the first try'}")
    return ("the outline was drawn once in both new drawings and made a block: " + "; ".join(told)
            + ". Not looked at: the command history, and whether anything more appears a minute later")


@in_its_own_drawing
@ends_on_model
async def bl6_a_window_meant_for_the_other_space(ctx: Context) -> str:
    await drawn(ctx, _line([300000, 0], [310000, 8000], "0"))
    await sheet(ctx, "BL-6")
    await viewport(ctx, "BL-6", [305000.0, 4000.0], [300.0, 300.0], (240.0, 180.0))
    await _to_tab(ctx, "BL-6")
    before = await lc.page_setups(ctx, ["Model", "BL-6"])
    window = {"area": "window", "corner1": [300000, 0], "corner2": [310000, 8000]}
    pictures, info = await picture(ctx, **window)
    warned = str(info.get("window_warning"))
    expect("BL-6" in warned and "layout='Model'" in warned, f"the first picture's window_warning reads {info.get('window_warning')}")
    expect(lc.ink(pictures[0]) is None, "the first picture is not blank")
    pictures, info = await picture(ctx, layout="Model", **window)
    expect(lc.ink(pictures[0]) is not None, "with layout='Model' the line does not show")
    expect(info.get("layout") == "Model", f"with layout='Model' the answer names {info.get('layout')}")
    switched = str(info.get("layout_switched"))
    expect("'Model' was put in front" in switched and "'BL-6' put back" in switched, f"layout_switched reads {info.get('layout_switched')}")
    expect(await _value(ctx, "CTAB") == "BL-6", "BL-6 is not in front again after the second picture")
    await _to_tab(ctx, "Model")
    pictures, info = await picture(ctx, layout="BL-6")
    expect(info.get("layout") == "BL-6" and lc.ink(pictures[0]) is not None, f"the third picture is of {info.get('layout')}, or blank")
    expect(await _value(ctx, "CTAB") == "Model", "the Model tab is not in front again after the third picture")
    after = await lc.page_setups(ctx, ["Model", "BL-6"])
    expect(after == before, f"a page setup changed: {before} then {after}")
    return ("the first picture is blank and its window_warning names BL-6 and layout='Model'; the second shows the line; the third "
            "shows the sheet; each time the tab that was in front is in front again, and both page setups are as before")


async def bl7_a_table_says_how_tall_it_grew(ctx: Context) -> str:
    x, y = lc.origin("BL7")
    words = "Fixed dome camera, vandal resistant, 4 megapixel, infrared, powered over the network cable"
    out = await data(ctx, annotate.autocad_add_table(
        position=[x, y], headers=["TAG", "DESCRIPTION"], rows=[[f"CAM-{n}", words] for n in range(1, 7)],
        row_height=8, text_height=2.5, column_widths=[20, 40]))
    low, high = _box_of(await entity(ctx, str(out["handle"])))
    own = await props(ctx, str(out["handle"]), "Height", "Width", "Rows")
    expect(own.get("Rows") == 7, f"the table has {own.get('Rows')} rows, not a heading and six")
    expect(near(out.get("planned_height"), 56, 1e-6), f"planned_height is {out.get('planned_height')}, not 7 x 8 = 56")
    tall = float(own.get("Height") or 0)
    expect(near(out.get("height"), tall, 0.01) and near(high[1] - low[1], tall, 0.01),
           f"height is {out.get('height')}, the box {high[1] - low[1]:.3f} and AutoCAD's own table height {tall:.3f}")
    expect(tall > 56.01 and out.get("grew"), f"the text did not wrap, or 'grew' is missing: height {tall}, grew {out.get('grew')}")
    bottom = (out.get("extents") or {}).get("min") or [0, 0]
    expect(near(bottom[1], y - tall, 0.01), f"extents.min is at y {bottom[1]}, not {tall:.2f} under the table's top at {y}")
    return (f"height {tall:.2f} in the answer, in the object's box and in the table itself, 56 planned, 'grew' said, and extents.min "
            "is the table's bottom edge. Not looked at: the picture")


# ---------------------------------------------------------------------------
# BQ, BR - what is counted erased, and what is put in front
# ---------------------------------------------------------------------------


@closes_what_it_opens
async def bq8_only_what_stays_erased_is_counted(ctx: Context) -> str:
    one = await lc.fresh(ctx)
    (first,) = await drawn(ctx, _line([0, 0], [1000, 0], "0"))
    await lc.fresh(ctx)
    (second,) = await drawn(ctx, _line([0, 0], [1000, 0], "0"))
    gone = await data(ctx, modify.autocad_delete_entities(handles=[second], confirm=True))
    expect(_erased(gone) == 1 and not await lc.exists(second), f"{_erased(gone)} counted erased, not 1, or the line is still there")
    await lc.by_hand_undo(ctx)
    expect(await lc.exists(second), "one Ctrl+Z did not bring the line back")
    before = await _count(ctx)
    raw = await do(ctx, advanced.autocad_run_lisp(
        expression="(entdel (entmakex '((0 . \"CIRCLE\") (10 0.0 0.0 0.0) (40 . 50.0))))"))
    out = lc.parse(raw)
    expect(not out.get("lisp_error") and await _count(ctx) == before, f"the AutoLISP left something: {str(out)[:160]}")
    counted = {what: n for what, n in (out.get("heron_changes") or {}).items() if n}
    expect(not counted, f"a circle drawn and erased in one call is counted: {counted}")
    line = lc.first_line(raw)
    await lc.activate(ctx, one)
    expect(await lc.exists(first), "the line of the first drawing is gone")
    return (f"the line in the second drawing counted as 1 erased and came back with Ctrl+Z; a circle drawn and erased in one call "
            f"counted nothing ('{line[:80]}'); the first drawing's line is still there (handles {first} and {second}). "
            "Not looked at: the erase question, which is off")


@in_its_own_drawing
@ends_on_model
async def br5_show_brings_a_sheet_in_front(ctx: Context) -> str:
    await sheet(ctx, "E-104", activate=False)
    await _to_tab(ctx, "Model")
    before = await _count(ctx)
    for name, was in (("E-104", "Model"), ("Model", "E-104")):
        out = await data(ctx, document.autocad_show(layout=name))
        front = await _value(ctx, "CTAB")
        expect(front == name and out.get("layout") == name, f"asked for {name}: {front} is in front and the answer says {out.get('layout')}")
        expect(out.get("was") == was, f"asked for {name}: 'was' reads {out.get('was')}, not {was}")
    said = refused(await do(ctx, document.autocad_show(layout="E-999")), "E-999", "a sheet that is not there")
    expect("Model" in said and "E-104" in said, f"the refusal does not list the tabs: {said[:200]}")
    expect(await _value(ctx, "CTAB") == "Model" and await _count(ctx) == before, "the refusal moved the tab or changed the drawing")
    return f"E-104 came in front, then Model, and each stayed; the wrong name: '{said[:120]}'. Not looked at: the padlocks, which are on"


@in_its_own_drawing
@ends_on_model
async def br6_undo_after_showing_a_sheet(ctx: Context) -> str:
    await sheet(ctx, "LC-BR6", activate=False)
    await _to_tab(ctx, "Model")
    line = str((await data(ctx, draw.autocad_draw_line(start=[0, 0], end=[1000, 0])))["handle"])
    await data(ctx, document.autocad_show(layout="LC-BR6"))
    raw = await do(ctx, activity.autocad_undo_last())
    said, still = _said(raw), await lc.exists(line)
    if said:
        expect("Ctrl+Z" in said and ("zoomed" in said or "looked" in said), f"it was refused, but not for the view: {said[:200]}")
        expect(still, "it was refused, and the line is gone")
        return f"refused because of the view step, and the line is still there: '{said[:170]}'"
    lc.parse(raw)
    expect(not still, "it says the line was taken back, and the line is still there")
    return "the line was taken back, although a sheet was shown after it"


@in_its_own_drawing
async def br7_a_preview_says_it_is_no_render(ctx: Context) -> str:
    await data(ctx, solids.autocad_add_solid(shape="box", base=[0, 0], length=2000, width=1500, height=1800))
    await data(ctx, lighting.autocad_switch_lights(default_lighting=False, sun=True))
    seen = []
    for style, clock in (("hidden", None), ("realistic", "10:00"), ("realistic", "16:00")):
        if clock is not None:
            await data(ctx, lighting.autocad_set_sun(date="2026-06-21", time=clock))
        if clock != "16:00":
            await data(ctx, solids.autocad_set_3d_view(direction="sw_iso", visual_style=style))
        pictures, info = await picture(ctx, area="view")
        shown = str(info.get("visual_style"))
        expect(style in shown.lower(), f"{style} is on screen and visual_style says {shown}")
        expect("not a render" in str(info.get("lighting_note")), f"{style}: lighting_note reads {info.get('lighting_note')}")
        expect(lc.ink(pictures[0]) is not None, f"the {style} picture is blank")
        seen.append(bytes(pictures[0].data))
    same = seen[1] == seen[2]
    return ("visual_style named the style on screen and lighting_note said it is not a render, in hidden and in realistic. "
            f"The realistic pictures with the sun at 10:00 and at 16:00 are {'the same, byte for byte' if same else 'different'}")


# ---------------------------------------------------------------------------
# BT - viewports: where they look, and their scale on a sheet in inches
# ---------------------------------------------------------------------------


async def _looks_at(ctx: Context, window: str) -> list[float]:
    """Where a viewport looks, read from inside it (VIEWCTR), not from Heron's answer. The runner is left inside it."""
    await lc.by_hand_into_viewport(ctx, window)
    seen = (await lc.view(ctx)).get("VIEWCTR")
    if not seen:
        raise Refused("AutoCAD did not say where the viewport looks")
    return [float(v) for v in seen[:2]]


@in_a_metric_drawing
@ends_on_model
async def bt7_a_viewport_is_aimed_from_inside_and_from_afar(ctx: Context) -> str:
    await drawn(ctx, {"type": "rectangle", "corner1": [0, 0], "corner2": [20000, 9000]})
    await sheet(ctx, "LC-BT7-A")
    await sheet(ctx, "LC-BT7-B")
    await _to_tab(ctx, "LC-BT7-A")
    window = await viewport(ctx, "LC-BT7-A", [5000.0, 2000.0], [300.0, 300.0], (200.0, 100.0), locked=False)
    await lc.by_hand_into_viewport(ctx, window)
    if int(await _value(ctx, "CVPORT") or 0) < 2:
        raise Refused("the runner could not go into the viewport")
    first = await data(ctx, sheets.autocad_change_viewport(handle=window, centre=[12000, 4000]))
    expect(first.get("space_note"), "aimed from inside a viewport, the answer has no space_note")
    seen = await _looks_at(ctx, window)
    expect(near_point(seen, [12000, 4000], 1.0), f"aimed at 12000,4000 it looks at {seen}")
    await _to_tab(ctx, "LC-BT7-B")
    await data(ctx, sheets.autocad_change_viewport(handle=window, centre=[7000, 6000]))
    front = await _value(ctx, "CTAB")
    expect(front == "LC-BT7-A", f"aimed from another sheet's tab, {front} is on screen, not the viewport's own sheet")
    seen = await _looks_at(ctx, window)
    expect(near_point(seen, [7000, 6000], 1.0), f"aimed at 7000,6000 it looks at {seen}")
    await lc.by_hand_out_of_viewport(ctx)
    return (f"both times the viewport looks where asked, read from inside it; the first says '{str(first['space_note'])[:110]}'; "
            "after the second its own sheet is on screen. Not done: panning in it before")


async def _wall_on(ctx: Context, name: str, paper: str, inches: bool) -> tuple[str, dict[str, Any]]:
    """A 5 m wall seen at 1:50 on a new sheet measured in inches or in millimetres. (the viewport, its answer)."""
    units = await _value(ctx, "INSUNITS")
    if units not in (4, "4"):
        raise Refused(f"the new drawing is not in millimetres (INSUNITS {units})")
    await drawn(ctx, {"type": "rectangle", "corner1": [0, 0], "corner2": [5000, 200]})
    await sheet(ctx, name, paper)
    if await paper_in_inches(ctx, name) is not inches:
        await data(ctx, sheets.autocad_page_setup(layouts=[name], paper_units="inches" if inches else "mm"))
        if await paper_in_inches(ctx, name) is not inches:
            raise Refused(f"the sheet would not be measured in {'inches' if inches else 'millimetres'}")
    at, wide, high = ([15.0, 11.0], 12.0, 6.0) if inches else ([300.0, 300.0], 300.0, 150.0)
    out = await data(ctx, sheets.autocad_add_viewport(
        layout=name, scale="1:50", centre=[2500, 100], paper_centre=at, paper_width=wide, paper_height=high))
    return str(out["handle"]), out


@in_a_metric_drawing
@ends_on_model
async def bt10_a_scale_on_a_sheet_in_inches(ctx: Context) -> str:
    window, out = await _wall_on(ctx, "LC-BT10", "ANSI D", inches=True)
    for ratio in (50, 20, 50):
        if out is None:
            out = await data(ctx, sheets.autocad_change_viewport(handle=window, scale=f"1:{ratio}"))
        want = 1 / ratio / 25.4
        own = (await props(ctx, window, "CustomScale")).get("CustomScale")
        expect(near(own, want, want * 1e-4), f"1:{ratio}: AutoCAD's CustomScale is {own}, not {want:.6f}")
        expect(near(out.get("scale_set"), want, want * 1e-4), f"1:{ratio}: scale_set is {out.get('scale_set')}, not {want:.6f}")
        expect(out.get("scale_note"), f"1:{ratio}: there is no scale_note")
        expect(out.get("annotation_scale") == f"1:{ratio}", f"1:{ratio}: the annotation scale is {out.get('annotation_scale')}")
        length = 5000 * float(own or 0) * 25.4
        expect(near(length, 5000 / ratio, 0.05), f"1:{ratio}: the wall is {length:.2f} mm long on paper, not {5000 / ratio:.0f}")
        out = None
    return ("on a sheet in inches the viewport's own scale is 0.000787 at 1:50, 0.001969 at 1:20 and 0.000787 again, with a "
            "scale_note and the annotation scale beside it each time; so the 5 m wall is 100 mm long at 1:50. That is worked "
            "out from the scale: nothing was plotted")


@in_a_metric_drawing
@ends_on_model
async def bt11_a_scale_on_a_sheet_in_millimetres(ctx: Context) -> str:
    window, out = await _wall_on(ctx, "LC-BT11", "A1", inches=False)
    own = (await props(ctx, window, "CustomScale")).get("CustomScale")
    expect(near(out.get("scale_set"), 0.02, 1e-6) and near(own, 0.02, 1e-6), f"scale_set is {out.get('scale_set')} and CustomScale {own}, not 0.02")
    expect("scale_note" not in out, f"there is a scale_note: {out.get('scale_note')}")
    changed = await data(ctx, sheets.autocad_change_viewport(handle=window, scale="1:50", annotation_scale="1:100"))
    expect(changed.get("annotation_scale") == "1:100", f"the annotation scale is {changed.get('annotation_scale')}, not 1:100")
    own = (await props(ctx, window, "CustomScale")).get("CustomScale")
    expect(near(own, 0.02, 1e-6), f"setting the annotation scale moved the viewport's scale to {own}")
    return "scale_set and AutoCAD's own number are 0.02 with no scale_note, and still 0.02 after the annotation scale was set to 1:100"


# ---------------------------------------------------------------------------
# BU - publishing over a PDF that is there
# ---------------------------------------------------------------------------


@closes_what_it_opens
async def bu2_the_titles_stay_the_same(ctx: Context) -> str:
    await lc.fresh(ctx, "lc-bu2.dwg")
    names = await _three_sheets(ctx, "LC-BU2", ("A3", "A3", "A3"))
    pdf = _folder(ctx) / "lc-bu2.pdf"
    seen = []
    for again in (False, True):
        await _publish(ctx, path=str(pdf), layouts=names[:2], overwrite=again)
        words = _pdf_words(pdf)
        expect(not _names_heron(words), f"after publish {len(seen) + 1} the PDF names Heron's temporary folder (~heron-)")
        seen.append(_pdf_titles(words))
    if not seen[0]:
        raise Refused("no title or bookmark could be read from the PDF by this script: open it and look")
    expect(seen[0] == seen[1], f"the titles changed: {seen[0]} then {seen[1]}")
    return f"the same titles and bookmarks after both publishes, and no ~heron- anywhere in the PDF: {', '.join(seen[0])[:200]}"


@closes_what_it_opens
async def bu3_a_pdf_held_open_is_not_replaced(ctx: Context) -> str:
    await lc.fresh(ctx, "lc-bu3.dwg")
    names = await _three_sheets(ctx, "LC-BU3", ("A3", "A3", "A3"))
    pdf = _folder(ctx) / "lc-bu3.pdf"
    await _publish(ctx, path=str(pdf), layouts=names[:1])
    before = pdf.read_bytes()
    let_go = await hold_open(pdf)
    try:
        raw = await do(ctx, publish.autocad_publish_pdf(path=str(pdf), layouts=names[:1], overwrite=True))
    finally:
        let_go()
    expect(not lc.first_line(raw).startswith("DONE"), f"it says DONE: {lc.first_line(raw)[:160]}")
    said = _said(raw)
    if "publish is off" in said.lower():
        raise Refused(said)
    expect("NOT replaced" in said, f"it does not say NOT replaced: {said[:200] or str(raw)[:200]}")
    expect(pdf.read_bytes() == before, "the old PDF is not the one from before")
    beside = pdf.with_name("lc-bu3 (new).pdf")
    pages, _ = _pdf_sheets(beside)
    expect(pages == 1, f"'{beside.name}' has {pages} pages, not 1")
    expect(not _leftovers(pdf.parent), f"a temporary folder is left: {_leftovers(pdf.parent)}")
    return (f"with the PDF held open: '{said[:120]}'; the old one is byte for byte as before, '{beside.name}' holds the new sheet, no "
            "~heron- folder left. The runner held the file as a viewer does; Acrobat itself was not used")


# ---------------------------------------------------------------------------
# BV, CI, CJ, CL - long lists, typed signs, layers and title blocks
# ---------------------------------------------------------------------------


@in_its_own_drawing
async def bv5_a_long_list_stops_early_and_says_so(ctx: Context) -> str:
    await drawn(ctx, *[_line([0, 10 * n], [1000, 10 * n], "LC-BV5") for n in range(520)])
    asked = {"layer": "LC-BV5", "limit": 500}
    full = await lc.as_chat(ctx, "autocad_list_entities", asked)
    first = lc.parse(full)
    rows = first.get("entities") or []
    expect(first.get("total_matching") == 520, f"total_matching is {first.get('total_matching')}, not 520")
    expect(0 < len(rows) < 500 and first.get("size_note"), f"{len(rows)} of 500 rows came, size_note {first.get('size_note')}")
    expect(first.get("next_offset") == len(rows), f"next_offset is {first.get('next_offset')} after {len(rows)} rows")
    short = await lc.as_chat(ctx, "autocad_list_entities", {**asked, "compact": True})
    second = lc.parse(short)
    lines = second.get("rows") or []
    expect(len(lines) == 500 and len(set(lines)) == 500, f"compact gave {len(lines)} rows, not 500 different ones")
    longest = max(len(full), len(short))
    expect(longest <= 45_000, f"an answer is {longest} characters long, more than a chat takes")
    return (f"the full list stopped after {len(rows)} rows ({len(full)} characters) with size_note and next_offset {len(rows)}; compact gave "
            f"500 rows ({len(short)} characters). Not looked at: a chat's own limit, only the length of the answers")


@in_its_own_drawing
async def ci13_a_typed_sign_is_found_both_ways(ctx: Context) -> str:
    typed, sign = "%%c50", "\u00d850"
    await build(ctx, [
        {"kind": "block", "name": "LC-CI13", "parts": [
            {"kind": "circle", "radius": 100}, {"kind": "attribute", "tag": "DIA", "at": (0, 150)}]},
        {"kind": "text", "text": typed, "at": (0, 0)},
        {"kind": "text", "text": sign, "at": (0, 300)},
        {"kind": "mtext", "text": "45%%d", "at": (0, 600)},
        {"kind": "insert", "block": "LC-CI13", "at": (3000, 0), "values": {"DIA": "%%c80"}},
    ])
    for query_text, want in ((sign, [typed, sign]), ("45\u00b0", ["45%%d"]), ("\u00d880", ["%%c80"]), (typed, [typed])):
        found = await data(ctx, query.autocad_find_text(query=query_text))
        texts = sorted(str(m.get("text")) for m in found.get("matches") or [])
        expect(found.get("total_matching") == len(want) and texts == sorted(want), f"a search for {query_text} finds {texts}, not {want}")
    out = await data(ctx, text_tools.autocad_count_text(pattern="\u00d8"))
    apart = out.get("counted_apart") or []
    expect(len(apart) == 1 and apart[0].get("text") == sign and apart[0].get("total") == 2, f"counted_apart reads {apart}, not {sign} with 2")
    expect(out.get("total") == 3, f"the count is {out.get('total')}, not 3 (two of 50 and one of 80)")
    return (f"{sign} finds both texts, 45\u00b0 the MText, \u00d880 the tag and %%c50 the one typed so, each as it was typed; the count of 3 "
            f"names {sign} in counted_apart with 2. Not looked at: an MText whose sign was typed in the editor")


@in_its_own_drawing
async def cj4_deleting_the_layer_of_an_array(ctx: Context) -> str:
    (circle,) = await drawn(ctx, {"type": "circle", "center": [0, 0], "radius": 50, "layer": "LC-CJ4"})
    array = str((await data(ctx, arrays.autocad_associative_array(
        handles=[circle], pattern="rectangular", rows=2, columns=3, row_spacing=300, column_spacing=300, layer="LC-CJ4")))["handle"])
    before = await lc.objects(ctx)
    raw = await do(ctx, layers.autocad_delete_layer(name="LC-CJ4", delete_contents=True, confirm=True))
    said, layer, there = _said(raw), await lc.has_layer(ctx, "LC-CJ4"), await lc.exists(array)
    if not said:
        out = lc.parse(raw)
        expect(out.get("deleted") is True and not layer and not there,
               f"it says deleted, and the layer is {'there' if layer else 'gone'} and the array {'there' if there else 'gone'}")
        return f"it went: the layer and the array on it are gone, {out.get('entities_deleted')} object(s) erased"
    expect(layer, f"it was refused, and the layer is gone: {said[:200]}")
    if there:
        expect("nothing was changed" in said.lower(), f"the array is still there and the refusal does not say nothing changed: {said[:220]}")
        return f"refused before anything was erased, the layer and the array still there: '{said[:220]}'"
    gone = before - await lc.objects(ctx)
    expect("still there" in said and f" {gone} object(s) that were on it are erased" in said,
           f"the array is erased and the answer does not say so: {said[:260]}")
    return f"the array was erased and the layer stayed, and the answer says both: '{said[:260]}'"


async def _title_blocks(ctx: Context, name: str, block: str) -> list[str]:
    return [r["handle"] for r in await sheet_objects(ctx, name) if r["block"].lower() == block.lower()]


async def _with_title_block(ctx: Context, name: str) -> None:
    """A sheet, and a title block definition to put on it."""
    await lc.by_hand_block(ctx, "LC-TITLE", [{"kind": "line", "at": (0, 0, 0), "to": (180, 0, 0)},
                                             {"kind": "line", "at": (0, 0, 0), "to": (0, 60, 0)}])
    await sheet(ctx, name, "A3", activate=False)


@in_its_own_drawing
@ends_on_model
async def cj7_a_locked_title_block_is_not_doubled(ctx: Context) -> str:
    name, layer = "LC-CJ7", "LC-CJ7-TITLE"
    await _with_title_block(ctx, name)
    await data(ctx, sheets.autocad_place_title_block(block="LC-TITLE", layouts=[name], layer=layer))
    first = await _title_blocks(ctx, name, "LC-TITLE")
    expect(len(first) == 1, f"{len(first)} title blocks after the first call, not 1")
    await lc.by_hand_lock(ctx, layer)
    try:
        raw = await do(ctx, sheets.autocad_place_title_block(block="LC-TITLE", layouts=[name], layer=layer, replace_existing=True))
        said = refused(raw, layer, "replacing a title block on a locked layer")
    finally:
        await lc.by_hand_lock(ctx, layer, False)
    still = await _title_blocks(ctx, name, "LC-TITLE")
    expect(still == first, f"after the refusal the sheet has {still}, not only the old {first}")
    out = await data(ctx, sheets.autocad_place_title_block(block="LC-TITLE", layouts=[name], layer=layer, replace_existing=True))
    now = await _title_blocks(ctx, name, "LC-TITLE")
    expect(len(now) == 1 and now != first, f"after the layer was unlocked the sheet has {now}; the old one was {first}")
    expect((out.get("placed") or [{}])[0].get("replaced") == 1, f"'replaced' reads {out.get('placed')}")
    return f"locked: refused naming the layer ('{said[:130]}') and still the one old title block; unlocked: one new one in its place"


@in_its_own_drawing
async def cj9_the_sun_takes_a_place_and_a_time(ctx: Context) -> str:
    out = await data(ctx, lighting.autocad_set_sun(latitude=25.3, longitude=51.5, utc_offset=3, date="2026-06-21", time="15:30"))
    expect(not out.get("not_set"), f"not_set names {out.get('not_set')}")
    for name, want in (("LATITUDE", 25.3), ("LONGITUDE", 51.5)):
        got = await _value(ctx, name)
        expect(near(got, want, 1e-6), f"{name} reads {got}, not {want}")
    sun = (await data(ctx, lighting.autocad_list_lights())).get("sun") or {}
    expect(sun.get("date") == "2026-06-21" and str(sun.get("time")).startswith("15:30"), f"the sun reads {sun.get('date')} {sun.get('time')}")
    expect(near(sun.get("utc_offset"), 3, 1e-6), f"the time zone reads {sun.get('utc_offset')}, not +3")
    return "the place (25.3, 51.5, UTC+3) and the date and time (2026-06-21 15:30) read back. AutoCAD refused nothing, so the put-back was not seen"


@in_its_own_drawing
@ends_on_model
async def cj13_a_sheet_named_twice_gets_one(ctx: Context) -> str:
    await _with_title_block(ctx, "LC-CJ13")
    out = await data(ctx, sheets.autocad_place_title_block(block="LC-TITLE", layouts=["LC-CJ13", "LC-CJ13"]))
    found = await _title_blocks(ctx, "LC-CJ13", "LC-TITLE")
    expect(len(found) == 1 and out.get("count") == 1, f"the sheet has {len(found)} title blocks and the answer counts {out.get('count')}")
    expect("LC-CJ13" in str(out.get("warning")) and out.get("named_twice") == ["LC-CJ13"], f"the warning reads {out.get('warning')}")
    return f"one title block on the sheet, and the warning: '{str(out['warning'])[:140]}'"


async def cl8_a_misspelt_class_name_is_said(ctx: Context) -> str:
    out = await data(ctx, query.autocad_list_entities(entity_type="AecDbDuckt"))
    note = str(out.get("type_note") or "")
    expect(out.get("total_matching") == 0 and not out.get("entities"), f"{out.get('total_matching')} objects of a class that does not exist")
    expect("written exactly" in note and "AecDbDuckt" in note, f"type_note reads '{note[:200]}'")
    return f"0 found, and type_note: '{note[:200]}'"


# ---------------------------------------------------------------------------
# CK - "undo that" after the modeller did something himself (Ask to Keep off)
# ---------------------------------------------------------------------------


async def _twice_refused(ctx: Context, circle: str, what: str) -> str:
    """Asked twice, refused twice as the modeller's own work, and Heron's circle still there."""
    for time_ in ("the first time", "the second time"):
        said = await _undo_refused(ctx, "your own work", f"undo after {what}, {time_}")
        expect(await lc.exists(circle), f"undo after {what}: refused {time_}, and the circle is gone")
    return said


@in_its_own_drawing
async def ck7_a_line_by_hand_is_never_undone(ctx: Context) -> str:
    circle = await _circle_by_heron(ctx, [0, 0])
    await lc.in_front(ctx)
    line = await lc.by_hand_line([0, 500], [1000, 500])
    said = await _twice_refused(ctx, circle, "a line drawn by hand")
    expect(await lc.exists(line), "the line drawn by hand is gone")
    return f"refused both times ('{said[:130]}'), and the circle and the line drawn without Heron are still there"


@in_its_own_drawing
async def ck16_his_layers_and_styles_stop_the_undo(ctx: Context) -> str:
    layer, style, ucs = "LC-CK16-LAYER", "LC-CK16-STYLE", "LC-CK16-UCS"

    async def made() -> bool:
        return await lc.has_layer(ctx, layer)

    async def current() -> bool:
        return await _value(ctx, "CLAYER") == layer

    async def styled() -> bool:
        return style in await lc.names_in(ctx, "TextStyles")

    async def coloured() -> bool:
        return await lc.layer_property(ctx, layer, "Color") == 1

    async def moved() -> bool:
        return near_point(await _value(ctx, "UCSORG"), [500, 0], 1e-6)

    steps = (
        ("a new layer", lambda: lc.by_hand_layer(ctx, layer), made),
        ("another current layer", lambda: lc.by_hand_current_layer(ctx, layer), current),
        ("a new text style", lambda: by_hand_text_style(ctx, style), styled),
        ("a layer only recoloured", lambda: by_hand_layer_colour(ctx, layer, 1), coloured),
        ("a UCS", lambda: by_hand_ucs(ctx, ucs, [500, 0]), moved),
    )
    for n, (what, by_hand, there) in enumerate(steps):
        circle = await _circle_by_heron(ctx, [0, 300 * n])
        await by_hand()
        if not await there():
            raise Refused(f"the runner could not make {what}")
        await _twice_refused(ctx, circle, what)
        expect(await there(), f"after the refused undo {what} is gone")
    return (f"refused twice as your own work after each of {', '.join(what for what, _, _ in steps)}; each circle and each change is "
            "still there. Not looked at: Undo on the Heron palette")


@closes_what_it_opens
async def ck24_a_second_drawing_opened_by_hand(ctx: Context) -> str:
    path = await _ref_file(ctx, "lc-ck24.dwg", _line([0, -500], [1000, -500], "0"))
    said = ""
    for way in ("opened", "new"):
        if way == "opened":
            await lc.open_drawing(ctx, path)
        else:
            await lc.fresh(ctx, check=False)
        await data(ctx, document.autocad_status())
        circle = await _circle_by_heron(ctx, [0, 0])
        await lc.in_front(ctx)
        line = await lc.by_hand_line([0, 500], [1000, 500])
        said = await _undo_refused(ctx, "your own work", f"undo in the {way} drawing")
        expect(await lc.exists(circle) and await lc.exists(line), f"in the {way} drawing the circle or the line is gone")
    return (f"in a drawing opened over COM and in a new one: refused ('{said[:130]}'), the circle and the line drawn without Heron "
            "still there. Not done: File > Open and QNEW themselves")


@in_its_own_drawing
@ends_on_model
async def ck25_a_look_at_a_sheet_and_a_new_sheet(ctx: Context) -> str:
    await sheet(ctx, "LC-CK25", activate=False)
    await _to_tab(ctx, "Model")
    circle = await _circle_by_heron(ctx, [0, 0])
    await _to_tab(ctx, "LC-CK25")
    await _to_tab(ctx, "Model")
    looked = await _undo_refused(ctx, "Ctrl+Z", "undo after a look at a sheet, with Ask to Keep off")
    expect(await lc.exists(circle), "it was refused, and the circle is gone")
    second = await _circle_by_heron(ctx, [500, 0])
    await by_hand_sheet(ctx, "LC-CK25-NEW")
    made = await _undo_refused(ctx, "your own work", "undo after a new sheet")
    expect(await lc.exists(second) and "LC-CK25-NEW" in await lc.tabs(ctx), "the second circle or the new sheet is gone")
    blamed = " It calls the look your own work." if "your own work" in looked else ""
    return (f"Ask to Keep off: after a sheet and Model again, refused ('{looked[:130]}').{blamed} After a new sheet, refused as your own "
            f"work ('{made[:90]}') with the sheet still there. Not done: Ask to Keep on, Ctrl+A and Esc, and the clicks themselves")


# ---------------------------------------------------------------------------
# CM - packing a read-only drawing
# ---------------------------------------------------------------------------


@closes_what_it_opens
async def cm8_a_read_only_drawing_can_be_packed(ctx: Context) -> str:
    ref = await _ref_file(ctx, "lc-cm8-ref.dwg", _line([0, 0], [1000, 0], "0"))
    made = await lc.fresh(ctx, "lc-cm8.dwg")
    await data(ctx, xrefs.autocad_attach_xref(path=str(ref), name="LC-CM8-REF", insertion=[0, 0]))
    await lc.save_active(ctx)
    await lc.close_drawing(ctx, made)
    host, out_folder = _folder(ctx) / "lc-cm8.dwg", _folder(ctx) / "cm8-pack"
    out_folder.mkdir(exist_ok=True)
    before, packs = host.read_bytes(), _packs_left()
    os.chmod(host, stat.S_IREAD)
    try:
        await _heron_opens(ctx, host, read_only=True)
        await data(ctx, document.autocad_status())
        out = await data(ctx, cleanup.autocad_etransmit(as_zip=False, folder=str(out_folder), name="lc-cm8-pack"))
        await lc.close_drawing(ctx, host.name)
        left = sorted(_packs_left() - packs)
        expect(not left, f"left in the temporary folder: {left}")
        expect(not host.stat().st_mode & stat.S_IWRITE and host.read_bytes() == before, "the drawing itself changed, or is not read-only any more")
        pack = Path(str(out["pack"]))
        files = {str(r.get("to")).lower() for r in out.get("packed") or []}
        expect({"lc-cm8.dwg", "lc-cm8-ref.dwg"} <= files, f"the pack lists {sorted(files)}")
        for name in ("lc-cm8.dwg", "lc-cm8-ref.dwg"):
            expect((pack / name).is_file(), f"{name} is not in the pack's folder")
        expect((out.get("paths") or {}).get("rewritten") is True, f"'paths' says {str(out.get('paths'))[:200]}")
        await _heron_opens(ctx, pack / "lc-cm8.dwg", read_only=True)
        saved = (await xref_paths(ctx)).get("LC-CM8-REF")
        expect(saved is not None and os.path.dirname(saved) in ("", ".") and os.path.basename(saved).lower() == "lc-cm8-ref.dwg",
               f"in the packed drawing the xref's path is {saved!r}, not the bare file name")
    finally:
        for one in (host, *(p for p in out_folder.rglob("*") if p.is_file())):
            os.chmod(one, stat.S_IREAD | stat.S_IWRITE)
    return ("the pack holds the read-only drawing and its xref, and opened, the packed drawing points at 'lc-cm8-ref.dwg' beside it; no "
            "heron-etransmit- folder left in TEMP; the drawing itself unchanged and still read-only. It was opened read-only, by Heron")


CHECKS: tuple[Check, ...] = (
    Check("S4", "S", "each hatch has its own pattern", s4_each_hatch_has_its_own_pattern),
    Check("S5", "S", "a point variable lands both ways", s5_a_point_variable_lands, _ADMIN),
    Check("S6", "S", "an unused text style is purged", s6_an_unused_text_style_is_purged, _ADMIN),
    Check("S7", "S", "a turned UCS turns the directions too", s7_a_turned_ucs_turns_directions_too),
    Check("S10", "S", "a long single AutoLISP form is refused", s10_a_long_single_form_is_refused, _ADMIN),
    Check("BC8", "BC", "a join stays with the erase question off", bc8_a_join_stays_with_the_question_off, _ERASES),
    Check("BC10", "BC", "an xref's layer can be isolated", bc10_an_xref_layer_can_be_isolated),
    Check("BC11", "BC", "freezing round an xref's layer is refused", bc11_freezing_round_an_xref_layer_is_refused, _NEW),
    Check("BL1", "BL", "a batch lands in the space asked for", bl1_a_batch_lands_in_the_space_asked_for),
    Check("BL3", "BL", "new sheets come without a viewport", bl3_new_sheets_come_without_a_viewport, _ADMIN),
    Check("BL5", "BL", "the first batch in a new drawing", bl5_the_first_batch_in_a_new_drawing, _ADMIN | _ERASES),
    Check("BL6", "BL", "a window meant for the other space", bl6_a_window_meant_for_the_other_space),
    Check("BL7", "BL", "a table says how tall it grew", bl7_a_table_says_how_tall_it_grew),
    Check("BQ8", "BQ", "only what stays erased is counted", bq8_only_what_stays_erased_is_counted, _ADMIN | _ERASES),
    Check("BR5", "BR", "show brings a sheet in front", br5_show_brings_a_sheet_in_front),
    Check("BR6", "BR", "undo after a sheet was shown", br6_undo_after_showing_a_sheet),
    Check("BR7", "BR", "a preview says it is no render", br7_a_preview_says_it_is_no_render),
    Check("BT7", "BT", "a viewport aimed from inside and from afar", bt7_a_viewport_is_aimed_from_inside_and_from_afar),
    Check("BT10", "BT", "a scale on a sheet in inches", bt10_a_scale_on_a_sheet_in_inches),
    Check("BT11", "BT", "a scale on a sheet in millimetres", bt11_a_scale_on_a_sheet_in_millimetres),
    Check("BU2", "BU", "the PDF's titles stay the same", bu2_the_titles_stay_the_same, _PUBLISH),
    Check("BU3", "BU", "a PDF held open is not replaced", bu3_a_pdf_held_open_is_not_replaced, _PUBLISH),
    Check("BV5", "BV", "a long list stops early and says so", bv5_a_long_list_stops_early_and_says_so),
    Check("CI13", "CI", "a typed sign is found both ways", ci13_a_typed_sign_is_found_both_ways),
    Check("CJ4", "CJ", "deleting the layer of an array", cj4_deleting_the_layer_of_an_array, _ERASES),
    Check("CJ7", "CJ", "a locked title block is not doubled", cj7_a_locked_title_block_is_not_doubled, _ERASES),
    Check("CJ9", "CJ", "the sun takes a place and a time", cj9_the_sun_takes_a_place_and_a_time),
    Check("CJ13", "CJ", "a sheet named twice gets one title block", cj13_a_sheet_named_twice_gets_one),
    Check("CK7", "CK", "a line drawn by hand is never undone", ck7_a_line_by_hand_is_never_undone),
    Check("CK16", "CK", "your own layers and styles stop the undo", ck16_his_layers_and_styles_stop_the_undo, _NEW),
    Check("CK24", "CK", "undo in a second drawing opened by hand", ck24_a_second_drawing_opened_by_hand),
    Check("CK25", "CK", "undo after a look at a sheet, and a new sheet", ck25_a_look_at_a_sheet_and_a_new_sheet),
    Check("CL8", "CL", "a misspelt class name is said", cl8_a_misspelt_class_name_is_said),
    Check("CM8", "CM", "a read-only drawing can be packed", cm8_a_read_only_drawing_can_be_packed, _PUBLISH),
)

BY_EYE: dict[str, str] = {}
