"""Live checks for the oldest groups (G splines to linetypes, H solids, I reports and PDF, K lights and materials),
and the rows of BM, BU and CM a script can measure.

Run by ``live_check.py``; see ``live_common.py`` for the rules every check keeps.

A row here reads the drawing back: the object's own points and extents, AutoCAD's own
properties, or, where no tool and no COM property says it (a light's cone, a material's
maps, a spline's ends), AutoLISP that only reads (Admin). What only an eye can judge
(a render, a glow, the words along a linetype) is in BY_EYE with the step a person does,
and a row that measures part of its "Pass looks like" says in its evidence what was
not looked at.

Every drawing these rows open, save or close is one of the runner's own. A light, a
material or a sheet goes into a new drawing that is thrown away at the end of its row,
so the drawing's own settings (LIGHTINGUNITS, WIPEOUTFRAME, the UCS) need no putting back.
OSMODE belongs to AutoCAD itself and is put back.
"""

from __future__ import annotations

import math
import os
import re
import stat
import struct
import tempfile
import time
import zlib
from collections.abc import Awaitable, Callable
from functools import wraps
from pathlib import Path
from typing import Any

import live_common as lc
from live_check_drawings import close_all_but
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
from live_common import Check, Context, Failed, Refused, expect, near, near_point

from autocad_mcp.core.answers import body
from autocad_mcp.tools import (
    advanced,
    coordinates,
    document,
    drafting,
    draw,
    drawing_report,
    layer_states,
    layers,
    lighting,
    materials,
    modify,
    patterns,
    publish,
    query,
    sheets,
    solid_edits,
    solids,
    superhatch,
    surfaces,
    views,
    xrefs,
)

_PUBLISH = frozenset({"publish"})
_ADMIN = frozenset({"admin"})
_NEW = frozenset({"new_plugin"})
_ERASES = frozenset({"no_erase_question"})

Row = Callable[[Context], Awaitable[str]]


def closes_what_it_opens(row: Row) -> Row:
    """Every drawing the row opened is closed again, however far it came."""

    @wraps(row)
    async def run(ctx: Context) -> str:
        already = list(ctx.extra)
        try:
            return await row(ctx)
        finally:
            await close_all_but(ctx, already)

    return run


def _at(o: tuple[float, float], x: float, y: float, z: float | None = None) -> list[float]:
    return [o[0] + x, o[1] + y] if z is None else [o[0] + x, o[1] + y, z]


def _folder(ctx: Context) -> Path:
    """The runner's own folder, made as ``lc.fresh`` makes it when no row has needed it yet."""
    if ctx.folder is None:
        ctx.folder = Path(tempfile.mkdtemp(prefix="heron-live-check-"))
    return ctx.folder


async def _variable(ctx: Context, name: str) -> Any:
    await lc.in_front(ctx)
    return await lc.variable(name)


async def _lisp(ctx: Context, expression: str) -> str:
    """AutoLISP that only reads, for what no tool and no COM property says. The value's own text."""
    out = await data(ctx, advanced.autocad_run_lisp(expression=expression))
    expect(not out.get("timed_out") and not out.get("lisp_error") and out.get("result") is not None,
           f"the AutoLISP read did not answer: {str(out)[:200]}")
    return str(out["result"])


def _numbers(text: str) -> list[float]:
    return [float(n) for n in re.findall(r"-?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?", text)]


def _spans(ent: dict[str, Any], low: list[float], high: list[float], what: str, tol: float = 1e-3) -> None:
    box = ent.get("bounding_box") or {}
    expect(near_point(box.get("min"), low, tol) and near_point(box.get("max"), high, tol),
           f"{what} spans {box.get('min')} to {box.get('max')}, not {low} to {high}")


def _turned(o: list[float], x: float, y: float, degrees: float) -> list[float]:
    a = math.radians(degrees)
    return [o[0] + x * math.cos(a) - y * math.sin(a), o[1] + x * math.sin(a) + y * math.cos(a)]


def _along(got: Any, way: list[float]) -> bool:
    """Two directions the same, whatever their lengths (within about a tenth of a degree)."""
    if not got:
        return False
    a, b = [float(v) for v in (*got, 0, 0, 0)[:3]], [float(v) for v in (*way, 0, 0, 0)[:3]]
    size = math.hypot(*a) * math.hypot(*b)
    return size > 0 and sum(p * q for p, q in zip(a, b, strict=True)) / size > 1 - 2e-6


# ---------------------------------------------------------------------------
# Group G - splines, multilines, wipeouts, xrefs, linetype files
# ---------------------------------------------------------------------------

SPLINE = [[0, 0], [1000, 500], [2000, 0], [3000, 800]]


def _through(ent: dict[str, Any], points: list[list[float]], what: str) -> None:
    fit = ent.get("fit_points") or []
    expect(len(fit) == len(points) and all(near_point(f, p, 1e-3) for f, p in zip(fit, points, strict=True)),
           f"{what} has the fit points {fit}, not {points}")


async def g1_a_spline_passes_through_its_four_points(ctx: Context) -> str:
    o = lc.origin("G1")
    points = [_at(o, x, y) for x, y in SPLINE]
    made = await data(ctx, drafting.autocad_draw_spline(points=points, layer="LC-G1"))
    ent = await entity(ctx, made["handle"])
    expect(ent.get("type") == "spline" and ent.get("fit_point_count") == 4 and not ent.get("closed"),
           f"it is a {ent.get('type')} with {ent.get('fit_point_count')} fit points, closed {ent.get('closed')}")
    _through(ent, points, "the spline")
    ends = await props(ctx, made["handle"], "StartTangent", "EndTangent")
    for what, got, first, last in (("start", ends.get("StartTangent"), points[0], points[1]),
                                   ("end", ends.get("EndTangent"), points[2], points[3])):
        way = [last[0] - first[0], last[1] - first[1]]
        expect(_along(got, way), f"the {what} of the curve runs along {got}, not along its {what} segment {way}")
    return ("one SPLINE with the four points as its fit points; StartTangent along the first segment and "
            "EndTangent along the last")


@closes_what_it_opens
async def g2_a_closed_spline_is_smooth_and_a_ucs_one_follows_the_ucs(ctx: Context) -> str:
    await lc.fresh(ctx)
    made = await data(ctx, drafting.autocad_draw_spline(points=SPLINE, closed=True))
    expect(made.get("closed") is True and not made.get("not_set"),
           f"the closed spline answered closed {made.get('closed')}, not_set {made.get('not_set')}")
    ent = await entity(ctx, made["handle"])
    expect(ent.get("closed") is True, f"the closed spline reads closed {ent.get('closed')}")
    expect(all(any(near_point(f, p, 1e-3) for f in ent.get("fit_points") or []) for p in SPLINE),
           f"the closed spline no longer passes through all four: {ent.get('fit_points')}")
    ends = _numbers(await _lisp(ctx, (
        f'((lambda (/ cv) (vl-load-com) (setq cv (vlax-ename->vla-object (handent "{made["handle"]}"))) '
        "(list (vlax-curve-getFirstDeriv cv (vlax-curve-getStartParam cv)) "
        "(vlax-curve-getFirstDeriv cv (vlax-curve-getEndParam cv)))))")))
    expect(len(ends) == 6, f"the two end directions did not read: {ends}")
    expect(_along(ends[:3], ends[3:]),
           f"it is not smooth where it closes: it leaves along {ends[:3]} and arrives along {ends[3:]}")
    base = [10000.0, 0.0]
    await data(ctx, coordinates.autocad_set_ucs(mode="origin", origin=base, rotation=23))
    try:
        turned = await data(ctx, drafting.autocad_draw_spline(points=SPLINE, coords="ucs"))
    finally:
        await data(ctx, coordinates.autocad_set_ucs(mode="world"))
    _through(await entity(ctx, turned["handle"]), [_turned(base, x, y, 23) for x, y in SPLINE],
             "the spline drawn on the 23 degree UCS")
    return ("closed with nothing in not_set, through the four points, the same direction leaving and arriving "
            "at the seam; on a 23 degree UCS the fit points are the four turned 23 degrees about the UCS origin")


async def g3_a_multiline_is_200_wide_and_centred(ctx: Context) -> str:
    o = lc.origin("G3")
    before = await _variable(ctx, "CMLSTYLE")
    count = await lc.objects(ctx)
    points = [_at(o, 0, 0), _at(o, 5000, 0), _at(o, 5000, 3000)]
    made = await data(ctx, drafting.autocad_draw_multiline(points=points, scale=200))
    ent = await entity(ctx, made["handle"])
    expect(ent.get("type") == "multiline" and await lc.objects(ctx) == count + 1,
           f"not one new multiline: it is a {ent.get('type')}")
    _spans(ent, _at(o, 0, -100), _at(o, 5100, 3000), "a 200 wide multiline centred on the points")
    after = await _variable(ctx, "CMLSTYLE")
    expect(after == before, f"CMLSTYLE was {before} and is now {after}")
    return (f"one MLINE, 100 to each side of the points (x to 5100, y from -100); CMLSTYLE still {after}")


async def g4_top_and_bottom_run_to_opposite_sides_and_a_missing_style_is_refused(ctx: Context) -> str:
    o = lc.origin("G4")
    low: dict[str, float] = {}
    for n, justification in enumerate(("top", "bottom")):
        base = (o[0] + 7000 * n, o[1])
        points = [_at(base, 0, 0), _at(base, 5000, 0), _at(base, 5000, 3000)]
        made = await data(ctx, drafting.autocad_draw_multiline(points=points, scale=200, justification=justification))
        box = (await entity(ctx, made["handle"])).get("bounding_box") or {}
        expect(box.get("min"), f"the {justification} multiline has no extents to read")
        low[justification] = round(float(box["min"][1]) - base[1], 3)
    expect(sorted(low.values()) == [-200.0, 0.0],
           f"top reaches y {low['top']:g} and bottom y {low['bottom']:g} from the points: not 200 to one side each")
    count = await lc.objects(ctx)
    raw = await do(ctx, drafting.autocad_draw_multiline(points=[_at(o, 0, 5000), _at(o, 1000, 5000)],
                                                        style="LC-NO-SUCH-STYLE"))
    refused(raw, "MLSTYLE", "the missing style")
    expect(await lc.objects(ctx) == count, "the refused call left something in the drawing")
    return (f"top reaches y {low['top']:g} and bottom y {low['bottom']:g} from the points, 200 wide to one side "
            "each; a style the drawing lacks is refused naming MLSTYLE and nothing is drawn")


ISSUE_291 = [[7441.94, -591.02], [7457.5, -624.54], [7457.5, -584.54], [7441.94, -551.02]]


@closes_what_it_opens
async def g5_a_wipeout_lands_exactly_from_a_ucs_snaps_and_a_viewport(ctx: Context) -> str:
    await lc.fresh(ctx)
    corners = [[0, 0], [1200, 0], [1200, 450], [0, 450]]
    # Line ends 5 units outside each corner: a snapped corner would land on one.
    ends = [([-5, -5], [-300, -300]), ([1205, -5], [1500, -300]), ([1205, 455], [1500, 750]), ([-5, 455], [-300, 750])]
    handles = await drawn(ctx, {"type": "rectangle", "corner1": [-400, -400], "corner2": [1600, 850]},
                          *({"type": "line", "start": a, "end": b} for a, b in ends))
    await data(ctx, draw.autocad_add_hatch(boundary_handles=[handles[0]], pattern="ANSI31", scale=20))
    snaps = await lc.by_hand_variable(ctx, "OSMODE", 1)
    try:
        await data(ctx, coordinates.autocad_set_ucs(mode="origin", origin=[3000, 1000], rotation=23))
        try:
            made = await data(ctx, drafting.autocad_add_wipeout(points=corners))
        finally:
            await data(ctx, coordinates.autocad_set_ucs(mode="world"))
    finally:
        await lc.by_hand_variable(ctx, "OSMODE", snaps)
    ent = await entity(ctx, made["handle"])
    expect(ent.get("type") == "wipeout", f"it made a {ent.get('type')}, not a wipeout")
    _spans(ent, [0, 0], [1200, 450], "with a turned UCS and endpoint snap on, the wipeout")
    await data(ctx, document.autocad_zoom(mode="window", corner1=[100000, 100000], corner2=[101000, 101000]))
    count = await lc.objects(ctx)
    far = await data(ctx, drafting.autocad_add_wipeout(points=ISSUE_291, layer="E-CT-FIXING"))
    ent = await entity(ctx, far["handle"])
    expect(await lc.objects(ctx) == count + 1 and ent.get("layer") == "E-CT-FIXING",
           f"the #291 outline: not one new object on E-CT-FIXING, it is on {ent.get('layer')}")
    _spans(ent, [7441.94, -624.54], [7457.5, -551.02], "the #291 outline's wipeout")
    await sheet(ctx, "LC-G5", "A3")
    port = await viewport(ctx, "LC-G5", [600.0, 225.0], [200.0, 150.0], (150.0, 100.0))
    await lc.by_hand_variable(ctx, "CTAB", "LC-G5")
    try:
        await lc.by_hand_into_viewport(ctx, port)
        count = await lc.objects(ctx)
        inside = await data(ctx, drafting.autocad_add_wipeout(points=[[0, 2000], [500, 2000], [500, 2300], [0, 2300]]))
        expect(await lc.objects(ctx) == count + 1, "the wipeout made from inside the viewport is not in model space")
        _spans(await entity(ctx, inside["handle"]), [0, 2000], [500, 2300], "the wipeout made from the viewport")
    finally:
        await lc.by_hand_variable(ctx, "CTAB", "Model")
    return ("exactly 0,0 to 1200,450 with a 23 degree UCS and endpoint snap on; the #291 outline one wipeout on "
            "E-CT-FIXING at 7441.94,-624.54 to 7457.5,-551.02 while zoomed away; from inside a viewport it is in "
            "model space. Whether the hatch is hidden behind it, and the command line, were not looked at")


@closes_what_it_opens
async def g6_a_wipeout_takes_a_rectangle_s_place(ctx: Context) -> str:
    await lc.fresh(ctx)
    (rectangle,) = await drawn(ctx, {"type": "rectangle", "corner1": [0, 0], "corner2": [800, 500]})
    made = await data(ctx, drafting.autocad_add_wipeout(boundary_handle=rectangle, erase_boundary=True,
                                                        frames="show_no_plot"))
    expect(made.get("boundary_erased") is True and not made.get("not_set"),
           f"it answered boundary_erased {made.get('boundary_erased')}, not_set {made.get('not_set')}")
    expect(not await lc.exists(rectangle), "the rectangle is still there")
    ent = await entity(ctx, made["handle"])
    expect(ent.get("type") == "wipeout", f"it made a {ent.get('type')}, not a wipeout")
    _spans(ent, [0, 0], [800, 500], "the wipeout in the rectangle's place")
    frames = await _variable(ctx, "WIPEOUTFRAME")
    expect(int(frames) == 2, f"WIPEOUTFRAME reads {frames}, not 2")
    return ("the rectangle gone, one wipeout where it was, WIPEOUTFRAME 2 (seen on screen, not plotted: AutoCAD's "
            "own meaning of 2; no plot was looked at)")


async def _ref_file(ctx: Context, name: str, *operations: dict[str, Any]) -> Path:
    """A drawing of the runner's own with these objects, saved in its folder and closed again."""
    made = await lc.fresh(ctx, name)
    await drawn(ctx, *operations)
    await lc.save_active(ctx)
    await lc.close_drawing(ctx, made)
    return _folder(ctx) / name


def _square(layer: str, size: float = 1000) -> dict[str, Any]:
    return {"type": "rectangle", "corner1": [0, 0], "corner2": [size, size], "layer": layer}


def _walk(nodes: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    """The xrefs of autocad_xref_tree's top level, by their names in lower case."""
    return {str(node.get("name", "")).lower(): node for node in nodes}


async def _tree(ctx: Context) -> dict[str, Any]:
    return await data(ctx, xrefs.autocad_xref_tree())


@closes_what_it_opens
async def g7_an_attach_and_an_overlay_stand_at_the_origin(ctx: Context) -> str:
    path = await _ref_file(ctx, "lc-g7-ref.dwg", _square("LC-G7"))
    await lc.fresh(ctx)
    first = await data(ctx, xrefs.autocad_attach_xref(path=str(path), insertion=[0, 0]))
    second = await data(ctx, xrefs.autocad_attach_xref(path=str(path), name="LC-G7-OV", insertion=[0, 0], overlay=True))
    expect(str(first.get("name", "")).lower() == "lc-g7-ref", f"the first is named {first.get('name')}, not after the file")
    listed = _walk((await _tree(ctx)).get("xrefs") or [])
    for name in ("lc-g7-ref", "lc-g7-ov"):
        expect((listed.get(name) or {}).get("status") == "loaded", f"{name} is not listed as loaded: {listed.get(name)}")
    for answer in (first, second):
        at = (await entity(ctx, answer["handle"])).get("insertion_point")
        expect(near_point(at, [0, 0, 0]), f"{answer.get('name')} stands at {at}, not the origin")
    flags = _numbers(await _lisp(ctx, '(list (cdr (assoc 70 (tblsearch "BLOCK" "lc-g7-ref"))) '
                                      '(cdr (assoc 70 (tblsearch "BLOCK" "LC-G7-OV"))))'))
    expect(len(flags) == 2 and all(int(f) & 4 for f in flags), f"not both are xrefs in the block table: flags {flags}")
    expect(not int(flags[0]) & 8 and int(flags[1]) & 8,
           f"the flags {flags} do not say one Attach and one Overlay (8 is the overlay bit)")
    return (f"lc-g7-ref (named after the file) and LC-G7-OV both loaded at 0,0; block table flags {int(flags[0])} "
            f"and {int(flags[1])}: the second is the overlay")


@closes_what_it_opens
async def g8_reload_shows_the_change_and_unload_unloads(ctx: Context) -> str:
    source = await lc.fresh(ctx, "lc-g8-ref.dwg")
    await drawn(ctx, _square("LC-G8"))
    await lc.save_active(ctx)
    host = await lc.fresh(ctx)
    made = await data(ctx, xrefs.autocad_attach_xref(path=str(_folder(ctx) / "lc-g8-ref.dwg"), insertion=[0, 0]))
    _spans(await entity(ctx, made["handle"]), [0, 0], [1000, 1000], "the xref as attached")
    await lc.activate(ctx, source)
    await drawn(ctx, {"type": "circle", "center": [3000, 500], "radius": 200, "layer": "LC-G8"})
    await lc.save_active(ctx)
    await lc.activate(ctx, host)
    out = await data(ctx, xrefs.autocad_manage_xref(name=made["name"], action="reload"))
    expect(out.get("confirmed") is True, f"reload answered {str(out)[:160]}")
    _spans(await entity(ctx, made["handle"]), [0, 0], [3200, 1000], "after reload, with the new circle, the xref")
    await data(ctx, xrefs.autocad_manage_xref(name=made["name"], action="unload"))
    node = _walk((await _tree(ctx)).get("xrefs") or []).get(str(made["name"]).lower()) or {}
    expect(node.get("status") == "unloaded", f"after unload it reads {node.get('status')}, not unloaded")
    return "after reload the xref reaches the circle added to its file (x to 3200); after unload it reads unloaded"


@closes_what_it_opens
async def g9_bind_waits_for_confirm_and_detach_removes_every_instance(ctx: Context) -> str:
    bound = await _ref_file(ctx, "lc-g9-a.dwg", _square("LC-G9"))
    gone = await _ref_file(ctx, "lc-g9-b.dwg", _square("LC-G9"))
    await lc.fresh(ctx)
    one = await data(ctx, xrefs.autocad_attach_xref(path=str(bound), insertion=[0, 0]))
    two = await data(ctx, xrefs.autocad_attach_xref(path=str(gone), insertion=[3000, 0]))
    copied = await data(ctx, modify.autocad_copy_entities(handles=[two["handle"]], displacement=[0, 3000]))
    instances = [two["handle"], *copied.get("new_handles", [])]
    expect(len(instances) == 2, f"the second instance was not made: {str(copied)[:140]}")
    count = await lc.objects(ctx)
    out = await data(ctx, xrefs.autocad_manage_xref(name=one["name"], action="bind"))
    listed = _walk((await _tree(ctx)).get("xrefs") or [])
    expect(out.get("confirmed") is False and "lc-g9-a" in listed and await lc.objects(ctx) == count,
           f"bind without confirm was not left alone: confirmed {out.get('confirmed')}, xrefs {sorted(listed)}")
    await data(ctx, xrefs.autocad_manage_xref(name=one["name"], action="bind", confirm=True))
    listed = _walk((await _tree(ctx)).get("xrefs") or [])
    names = {n.lower() for n in await lc.names_in(ctx, "Layers")}
    expect("lc-g9-a" not in listed and "lc-g9-a$0$lc-g9" in names,
           f"after bind it is still an xref, or has no lc-g9-a$0$LC-G9 layer: {sorted(names)}")
    expect((await entity(ctx, one["handle"])).get("type") == "block", "the bound instance is not a block")
    await data(ctx, xrefs.autocad_manage_xref(name=two["name"], action="detach", confirm=True))
    left = [h for h in instances if await lc.exists(h)]
    blocks_left = {n.lower() for n in await lc.names_in(ctx, "Blocks")}
    expect(not left and "lc-g9-b" not in blocks_left, f"detach left instances {left} or the definition")
    return ("without confirm nothing changed; with it lc-g9-a is a block with the layer lc-g9-a$0$LC-G9; detach "
            "took lc-g9-b and both of its instances")


DASH_DOT = [12.0, -3.0, 0.0, -3.0]


@closes_what_it_opens
async def g12_a_dash_dot_linetype_is_loaded_as_written(ctx: Context) -> str:
    await lc.fresh(ctx)
    made = await data(ctx, patterns.autocad_create_linetype(name="DD-12", dashes=DASH_DOT, folder=str(_folder(ctx))))
    expect(made.get("loaded") is True, f"the linetype answered loaded {made.get('loaded')}")
    dashes = _numbers(await _lisp(ctx, "(mapcar 'cdr (vl-remove-if-not (function (lambda (p) (= 49 (car p)))) "
                                       '(tblsearch "LTYPE" "DD-12")))'))
    expect(dashes == DASH_DOT, f"the loaded linetype's dashes read {dashes}, not {DASH_DOT}")
    (line,) = await drawn(ctx, {"type": "line", "start": [0, 0], "end": [2000, 0]})
    await data(ctx, modify.autocad_modify_entity(handles=[line], linetype="DD-12"))
    got = (await props(ctx, line, "Linetype")).get("Linetype")
    expect(str(got).upper() == "DD-12", f"the line's linetype reads {got}")
    return "DD-12 loaded with 12 dash, 3 gap, dot, 3 gap as AutoCAD holds it, and a line takes it; not looked at on screen"


# ---------------------------------------------------------------------------
# Group H - solid edges and faces, loft, thicken, super hatch
# ---------------------------------------------------------------------------

BOX = 240_000_000.0  # 1000 x 600 x 400


async def _box(ctx: Context, o: tuple[float, float], layer: str | None = None) -> str:
    made = await data(ctx, solids.autocad_add_solid(shape="box", base=_at(o, 0, 0), length=1000, width=600,
                                                    height=400, layer=layer))
    expect(near(made.get("volume"), BOX, 1), f"the test box has volume {made.get('volume')}, not 240,000,000")
    return str(made["handle"])


async def _volume(ctx: Context, handle: str, want: float, what: str, tol: float = 1.0) -> None:
    got = (await props(ctx, handle, "Volume")).get("Volume")
    expect(near(got, want, tol), f"{what} has volume {got}, not {want:,.0f}")


async def _faces(ctx: Context, handle: str) -> dict[str, Any]:
    return await data(ctx, solid_edits.autocad_list_solid_faces_and_edges(handle=handle))


def _face(listed: dict[str, Any], normal: list[float], area: float, what: str) -> dict[str, Any]:
    found = [f for f in listed.get("faces") or []
             if _along(f.get("normal"), normal) and near(f.get("area"), area, max(1.0, area * 1e-6))]
    expect(found, f"there is no {what}: a face of area {area:,.0f} facing {normal}")
    return found[0]


async def h2_the_listing_gives_the_box_and_leaves_no_undo_step(ctx: Context) -> str:
    o = lc.origin("H2")
    box = await _box(ctx, o)
    listed = await _faces(ctx, box)
    faces, edges = listed.get("faces") or [], listed.get("edges") or []
    expect(len(faces) == 6 and all(f.get("kind") == "plane" for f in faces),
           f"{len(faces)} faces of kinds {sorted({str(f.get('kind')) for f in faces})}, not 6 planes")
    top = _face(listed, [0, 0, 1], 600_000, "top face")
    expect(near_point(top.get("center"), _at(o, 0, 0, 400), 1e-3), f"the top face is centred at {top.get('center')}")
    lengths = sorted(round(float(e.get("length") or 0), 3) for e in edges)
    expect(all(e.get("kind") == "line" for e in edges) and lengths == [400.0] * 4 + [600.0] * 4 + [1000.0] * 4,
           f"the edges are {lengths}, not four lines each of 400, 600 and 1000")
    await lc.by_hand_undo(ctx)
    expect(not await lc.exists(box), "one Ctrl+Z after the listing did not take the box: the listing left a step")
    return ("6 plane faces, the top one centred at z 400 facing up; 12 line edges of 400, 600 and 1000; one "
            "Ctrl+Z then took the box itself")


async def h3_upright_edges_are_rounded_and_one_undo_puts_them_back(ctx: Context) -> str:
    box = await _box(ctx, lc.origin("H3"))
    made = await data(ctx, solid_edits.autocad_fillet_solid_edges(handle=box, radius=50, edges="vertical"))
    expect(float(made.get("volume_after") or BOX) < float(made.get("volume_before") or 0),
           f"volume_after {made.get('volume_after')} is not below volume_before {made.get('volume_before')}")
    # Four upright corners, each (50 x 50 - a quarter circle of 50) x 400 high.
    rounded = BOX - 4 * (2500 - math.pi * 625) * 400
    await _volume(ctx, box, rounded, "the box with four R50 corners", rounded * 1e-6)
    await lc.by_hand_undo(ctx)
    await _volume(ctx, box, BOX, "after one Ctrl+Z the box")
    return f"volume {rounded:,.0f} as four R50 upright corners give, and 240,000,000 again after one Ctrl+Z; not looked at"


async def j7_a_command_left_waiting_is_ended(ctx: Context) -> str:
    """Nobody presses Esc: Heron ends the command, and the next job runs. One that only works is left alone (D-210)."""
    from autocad_mcp.tools import advanced

    took = []
    for label, call in (
        ("CIRCLE", lambda: advanced.autocad_send_command(command="_CIRCLE\n0,0")),
        ("AUTOLISP", lambda: advanced.autocad_run_lisp(expression='(getpoint "Pick")')),
    ):
        begun = time.monotonic()
        said = await do(ctx, call())
        took.append(time.monotonic() - begun)
        expect(f'"cancelled_command": "{label}"' in said or "nobody did" in said, f"{label}: the answer names no ended command: {said[:260]}")
        expect(took[-1] < 12, f"{label}: AutoCAD was held for {took[-1]:.0f} s")
        o = lc.origin("J7")
        await data(ctx, draw.autocad_draw_line(start=[o[0], o[1]], end=[o[0] + 100, o[1]]))
    begun = time.monotonic()
    works = '(progn (setq lc-j7 (getvar "MILLISECS")) (while (< (- (getvar "MILLISECS") lc-j7) 6000)) (setq lc-j7 nil) "WHOLE")'
    said = await data(ctx, advanced.autocad_run_lisp(expression=works))
    expect(said.get("result") == "WHOLE", f"code that only worked for 6 s was disturbed: {str(said)[:200]}")
    return (f"CIRCLE ended after {took[0]:.1f} s, a (getpoint) after {took[1]:.1f} s, a line drawn after each; "
            f"code that worked for {time.monotonic() - begun:.0f} s came to its end")


_SEEN = ("VIEWDIR", "TARGET", "VIEWCTR", "VIEWSIZE", "VIEWTWIST", "PERSPECTIVE")


async def _on_screen(ctx: Context) -> list[float]:
    values = [await lc._by_hand(ctx, f"read {name}", lambda doc, v=name: doc.GetVariable(v)) for name in _SEEN]
    return [float(v) for value in values for v in (value if isinstance(value, (list, tuple)) else [value])]


async def j8_a_view_comes_back_with_nothing_typed(ctx: Context) -> str:
    """A name with spaces, a plan and a 3D angle, and a camera view: saved or made, left, and gone back to."""
    said = []
    for direction in ("top", "sw_iso", "camera"):
        name = f"LC J8 {direction} view"
        if direction == "camera":
            await data(ctx, views.autocad_add_camera_view(name=name, eye=[-5000, -5000, 8000], target=[5000, 5000, 0], lens=24))
        else:
            await data(ctx, solids.autocad_set_3d_view(direction=direction))
            await data(ctx, views.autocad_save_view(name=name, from_screen=True))
        before = await _on_screen(ctx)
        await data(ctx, solids.autocad_set_3d_view(direction="ne_iso"))
        away = await _on_screen(ctx)
        expect(max(abs(a - b) for a, b in zip(before, away, strict=True)) > 0.5, "the view did not change in between, so nothing is proven")
        await data(ctx, document.autocad_zoom(mode="view", view_name=name))
        after = await _on_screen(ctx)
        near_enough = 1e-3 * max(1.0, *(abs(v) for v in before))
        off = max(abs(a - b) for a, b in zip(before, after, strict=True))
        expect(off <= near_enough, f"{name} came back {off:g} off: {before} is now {after}")
        said.append(f"{direction} within {off:.2g}")
    await data(ctx, solids.autocad_set_3d_view(direction="top"))
    return "; ".join(said) + "; every name has spaces"


async def h4_a_radius_too_big_is_refused_and_leaves_the_box(ctx: Context) -> str:
    box = await _box(ctx, lc.origin("H4"))
    raw = await do(ctx, solid_edits.autocad_fillet_solid_edges(handle=box, radius=5000, edges="vertical"))
    said = refused(raw, "would not round", "radius 5000")
    expect("Nothing was changed" in said, f"the refusal does not say nothing was changed: {said[:200]}")
    await _volume(ctx, box, BOX, "after the refusal the box")
    presses = 1
    await lc.by_hand_undo(ctx)
    if await lc.exists(box):  # AutoCAD's own empty step, for the plug-in's lock on the drawing (D-209)
        presses = 2
        await lc.by_hand_undo(ctx)
    expect(not await lc.exists(box), "two Ctrl+Z after the refusal did not take the box: the refusal left more than AutoCAD's own step")
    return f"refused ('{said[:90]}'), the box unchanged; Ctrl+Z pressed {presses} time(s) then took the box itself (D-209)"


async def h5_the_top_edges_are_bevelled_and_the_bottom_stay_sharp(ctx: Context) -> str:
    box = await _box(ctx, lc.origin("H5"))
    await data(ctx, solid_edits.autocad_chamfer_solid_edges(handle=box, face="top", distance=20))
    want = BOX - (1600 * 400 - 4 * 20**3 / 3)
    await _volume(ctx, box, want, "the box chamfered 20 x 20 on top")
    listed = await _faces(ctx, box)
    expect(len(listed.get("faces") or []) == 10, f"{len(listed.get('faces') or [])} faces, not 10")
    _face(listed, [0, 0, 1], 960 * 560, "top face 960 x 560")
    _face(listed, [0, 0, -1], 1000 * 600, "whole bottom face")
    return f"volume {want:,.0f}, the top face 960 x 560, four bevels, the bottom face still 1000 x 600"


async def h6_a_shell_is_ten_thick_inside_the_old_outline(ctx: Context) -> str:
    o = lc.origin("H6")
    box = await _box(ctx, o)
    await data(ctx, solid_edits.autocad_shell_solid(handle=box, thickness=10, remove_faces="top"))
    await _volume(ctx, box, 18_324_000.0, "the open-top box")
    _spans(await entity(ctx, box), _at(o, -500, -300, 0), _at(o, 500, 300, 400), "the shelled box")
    floor = _face(await _faces(ctx, box), [0, 0, 1], 980 * 580, "floor inside")
    expect(near((floor.get("center") or [0, 0, 0])[2], 10, 1e-3), f"the floor inside is at z {floor.get('center')}, not 10")
    return "volume 18,324,000, the outline still 1000 x 600 x 400, the floor inside 980 x 580 at z 10"


async def h7_press_pull_makes_the_box_550_tall(ctx: Context) -> str:
    o = lc.origin("H7")
    box = await _box(ctx, o)
    await data(ctx, solid_edits.autocad_press_pull_faces(handle=box, faces="top", distance=150))
    await _volume(ctx, box, BOX + 90_000_000, "the box pulled up 150")
    _spans(await entity(ctx, box), _at(o, -500, -300, 0), _at(o, 500, 300, 550), "the box pulled up")
    return "550 tall, volume up by 90,000,000"


async def h8_a_loft_goes_from_the_rectangle_to_the_circle(ctx: Context) -> str:
    o = lc.origin("H8")
    (rectangle,) = await drawn(ctx, {"type": "rectangle", "corner1": _at(o, -300, -200), "corner2": _at(o, 300, 200)})
    circle = (await data(ctx, draw.autocad_draw_circle(center=_at(o, 0, 0, 500), radius=225)))["handle"]
    made = await data(ctx, solid_edits.autocad_loft(sections=[rectangle, circle]))
    ent = await entity(ctx, made["handle"])
    expect(ent.get("type") == "3dsolid", f"the loft made a {ent.get('type')}, not a solid")
    box = ent.get("bounding_box") or {}
    expect(near((box.get("min") or [0, 0, 1])[2], 0, 1e-3) and near((box.get("max") or [0, 0, 0])[2], 500, 1e-3),
           f"it runs from z {box.get('min')} to {box.get('max')}, not 0 to 500")
    listed = await _faces(ctx, made["handle"])
    _face(listed, [0, 0, -1], 600 * 400, "600 x 400 end at z 0")
    _face(listed, [0, 0, 1], math.pi * 225**2, "450 round end at z 500")
    expect(await lc.exists(rectangle) and await lc.exists(circle), "an outline is gone")
    return "one solid 500 long with a 600 x 400 end and a 450 round end; both outlines still there"


async def h9_a_surface_thickens_to_20_and_both_sides_is_measured(ctx: Context) -> str:
    o = lc.origin("H9")
    plane = (await data(ctx, surfaces.autocad_add_surface(kind="planar", corners=[_at(o, 0, 0), _at(o, 1000, 1000)])))
    made = await data(ctx, solid_edits.autocad_thicken_surface(handle=plane["handle"], thickness=20))
    await _volume(ctx, made["handle"], 20_000_000.0, "the surface thickened 20")
    expect(await lc.exists(plane["handle"]), "the surface is gone")
    both = await data(ctx, solid_edits.autocad_thicken_surface(handle=plane["handle"], thickness=20, both_sides=True))
    ent = await entity(ctx, both["handle"])
    box = ent.get("bounding_box") or {}
    expect(box.get("min") and box.get("max"), "the both_sides solid has no extents to read")
    thick = round(float(box["max"][2]) - float(box["min"][2]), 3)
    expect(thick in (20.0, 40.0), f"with both_sides it is {thick} thick, neither 20 (split) nor 40 (each side)")
    await _volume(ctx, both["handle"], 1_000_000.0 * thick, f"the {thick:g} thick solid")
    return (f"20 thick, 20,000,000, the surface still there; with both_sides it is {thick:g} thick "
            f"(z {box['min'][2]:g} to {box['max'][2]:g}), {'split' if thick == 20 else 'the thickness each side'}")


# An L with its inner step's corner rounded: the arc is the segment after vertex 2.
L_SHAPE = [[0, 0], [3000, 0], [3000, 900], [2700, 1200], [1500, 1200], [1500, 2400], [0, 2400]]
L_AREA = 5_400_000 - (90_000 - math.pi * 22_500)


async def _tile_and_outline(ctx: Context) -> str:
    """In a new drawing: the 600 x 300 tile block and the L-shaped outline with one arc corner. The outline's handle."""
    await lc.fresh(ctx)
    corners = [[0, 0, 0], [600, 0, 0], [600, 300, 0], [0, 300, 0]]
    await lc.by_hand_block(ctx, "LC-TILE", [{"kind": "line", "at": a, "to": b}
                                            for a, b in zip(corners, corners[1:] + corners[:1], strict=True)])
    (outline,) = await drawn(ctx, {"type": "polyline", "points": L_SHAPE, "closed": True})
    await lc.by_hand_bulge(ctx, outline, 2, math.tan(math.pi / 8))
    area = (await props(ctx, outline, "Area")).get("Area")
    expect(near(area, L_AREA, 1), f"the test outline has area {area}, not {L_AREA:,.0f}: the arc corner is not as meant")
    return outline


def _on_grid(tiles: list[list[float]], origin: list[float], degrees: float) -> None:
    """Every tile turned this much, its base point a whole number of 600 x 300 steps from the origin."""
    a = math.radians(degrees)
    for x, y, rotation in tiles:
        dx, dy = x - origin[0], y - origin[1]
        u, v = dx * math.cos(a) + dy * math.sin(a), -dx * math.sin(a) + dy * math.cos(a)
        expect(near(rotation, a, 1e-6), f"a tile is turned {math.degrees(rotation):g} degrees, not {degrees:g}")
        expect(near(u, 600 * round(u / 600), 1e-3) and near(v, 300 * round(v / 300), 1e-3),
               f"a tile at {x:.2f},{y:.2f} is not on the 600 x 300 grid through {origin}")


@closes_what_it_opens
async def h10_a_super_hatch_is_one_clipped_block_and_one_undo_takes_it(ctx: Context) -> str:
    outline = await _tile_and_outline(ctx)
    count = await lc.objects(ctx)
    made = await data(ctx, superhatch.autocad_super_hatch(boundary=outline, block="LC-TILE"))
    name = str(made.get("block"))
    expect(name == "SUPERHATCH-1" and await lc.objects(ctx) == count + 1,
           f"not one new block reference SUPERHATCH-1: it answered {name}")
    tiles = await lc.block_inserts(ctx, name)
    expect(tiles and len(tiles) == made.get("tiles"), f"{name} holds {len(tiles)} tiles, the answer says {made.get('tiles')}")
    _on_grid(tiles, [0, 0], 0)
    await lc.by_hand_undo(ctx)
    expect(await lc.objects(ctx) == count and name not in await lc.names_in(ctx, "Blocks") and await lc.exists(outline),
           "one Ctrl+Z did not take the whole hatch and leave the outline")
    again = await data(ctx, superhatch.autocad_super_hatch(boundary=outline, block="LC-TILE"))
    clip = await _lisp(ctx, (
        f'((lambda (/ xd fl) (setq xd (cdr (assoc 360 (entget (handent "{again["handle"]}")))) '
        'fl (cdr (assoc -1 (dictsearch xd "ACAD_FILTER")))) (mapcar (quote cdr) (vl-remove-if-not '
        '(function (lambda (p) (= 10 (car p)))) (dictsearch fl "SPATIAL")))))'))
    points = [_numbers(pair)[:2] for pair in re.findall(r"\(([^()]+)\)", clip)]
    area = abs(sum(x * points[i - 1][1] - points[i - 1][0] * y for i, (x, y) in enumerate(points))) / 2
    expect(len(points) > len(L_SHAPE) and near(area, L_AREA, L_AREA * 0.002),
           f"the clip has {len(points)} points round {area:,.0f}, not the outline with its arc ({L_AREA:,.0f})")
    return (f"one reference SUPERHATCH-1 of {len(tiles)} tiles on the 600 x 300 grid; one Ctrl+Z took it and its "
            f"block; its clip has {len(points)} points following the arc (area {area:,.0f}). Not looked at on screen; "
            "ERASE and XCLIPFRAME were not tried")


@closes_what_it_opens
async def h11_the_grid_turns_45_degrees_about_the_origin_given(ctx: Context) -> str:
    outline = await _tile_and_outline(ctx)
    centre = [1500.0, 1200.0]
    made = await data(ctx, superhatch.autocad_super_hatch(boundary=outline, block="LC-TILE", angle=45, origin=centre))
    tiles = await lc.block_inserts(ctx, str(made.get("block")))
    expect(tiles, "the hatch holds no tiles")
    _on_grid(tiles, centre, 45)
    expect(any(near_point(t[:2], centre, 1e-3) for t in tiles), f"no tile's base point is on the origin {centre}")
    return f"{len(tiles)} tiles, every one turned 45 degrees on the turned 600 x 300 grid, one base point on {centre}"


async def h13_a_box_on_a_locked_layer_is_refused(ctx: Context) -> str:
    await data(ctx, layers.autocad_create_layer(name="LC-H13"))
    box = await _box(ctx, lc.origin("H13"), "LC-H13")
    await lc.by_hand_lock(ctx, "LC-H13")
    try:
        raw = await do(ctx, solid_edits.autocad_fillet_solid_edges(handle=box, radius=50, edges="vertical"))
        said = refused(raw, "locked layer", "a box on a locked layer")
        expect("Nothing was changed" in said, f"the refusal does not say nothing was changed: {said[:200]}")
        await _volume(ctx, box, BOX, "after the refusal the box")
    finally:
        await lc.by_hand_lock(ctx, "LC-H13", False)
    return f"refused ('{said[:90]}'), the box unchanged"


# ---------------------------------------------------------------------------
# Group I - the xref tree, the drawing report, the multi-sheet PDF
# ---------------------------------------------------------------------------


@closes_what_it_opens
async def i1_the_tree_shows_a_nested_xref_and_a_renamed_one(ctx: Context) -> str:
    child = await _ref_file(ctx, "lc-i1-child.dwg", _square("LC-I1", 500))
    parent = await lc.fresh(ctx, "lc-i1-parent.dwg")
    await data(ctx, xrefs.autocad_attach_xref(path=str(child), insertion=[0, 0]))
    await lc.save_active(ctx)
    await lc.close_drawing(ctx, parent)
    lost = await _ref_file(ctx, "lc-i1-lost.dwg", _square("LC-I1"))
    host = await lc.fresh(ctx, "lc-i1-host.dwg")
    await data(ctx, xrefs.autocad_attach_xref(path=str(_folder(ctx) / "lc-i1-parent.dwg"), insertion=[0, 0]))
    await data(ctx, xrefs.autocad_attach_xref(path=str(lost), insertion=[3000, 0]))
    # Closed, renamed, opened again: AutoCAD keeps an xref it has read, so in the same sitting it stays loaded.
    await lc.save_active(ctx)
    await lc.close_drawing(ctx, host)
    if lost.exists():
        try:
            lost.replace(lost.with_name("lc-i1-moved.dwg"))
        except OSError as exc:
            raise Refused(f"Windows would not rename the attached file ({exc.strerror}): rename it with the drawing "
                          "closed and run autocad_xref_tree by hand") from exc
    await lc.open_drawing(ctx, _folder(ctx) / "lc-i1-host.dwg")
    await data(ctx, document.autocad_status())
    tree = await _tree(ctx)
    top = _walk(tree.get("xrefs") or [])
    holder, missing = top.get("lc-i1-parent") or {}, top.get("lc-i1-lost") or {}
    inner = _walk(holder.get("children") or []).get("lc-i1-child") or {}
    expect(holder.get("status") == "loaded" and inner.get("status") == "loaded",
           f"the nested xref is not listed under its parent with both loaded: {holder}")
    expect(missing.get("status") == "not found" and "lc-i1-lost" in [str(n).lower() for n in tree.get("broken") or []],
           f"the renamed one reads {missing.get('status')}, broken {tree.get('broken')}")
    return ("lc-i1-child listed under lc-i1-parent, both loaded; lc-i1-lost 'not found' and in broken. The External "
            "References palette was not looked at")


@closes_what_it_opens
async def i2_the_report_counts_what_was_put_in(ctx: Context) -> str:
    ref = await _ref_file(ctx, "lc-i2-ref.dwg", _square("LC-I2-REF"))
    await lc.fresh(ctx)
    await lc.by_hand_block(ctx, "LC-I2-BLK", [{"kind": "line", "at": [0, 0, 0], "to": [100, 100, 0]}])
    for name, change in (("LC-I2-OFF", {"on": False}), ("LC-I2-FRZ", {"frozen": True}), ("LC-I2-LCK", {"locked": True})):
        await data(ctx, layers.autocad_create_layer(name=name))
        await data(ctx, layers.autocad_set_layer_state(name=name, **change))
    await drawn(ctx, {"type": "line", "start": [0, 0], "end": [500, 0]}, {"type": "line", "start": [0, 0], "end": [0, 500]},
                {"type": "circle", "center": [0, 0], "radius": 50})
    await data(ctx, draw.autocad_insert_block(block_name="LC-I2-BLK", position=[1000, 0]))
    await data(ctx, xrefs.autocad_attach_xref(path=str(ref), insertion=[2000, 0]))
    await sheet(ctx, "LC-I2", "A3", activate=False)
    out = await data(ctx, drawing_report.autocad_drawing_report())
    expect(out.get("units") == "millimeters", f"units {out.get('units')}")
    found = out.get("layers") or {}
    names = sorted(await lc.names_in(ctx, "Layers"), key=str.lower)
    expect(found.get("count") == len(names) and sorted(found.get("names") or [], key=str.lower) == names,
           f"{found.get('count')} layers reported, the drawing has {len(names)}")
    for key, want in (("off", "LC-I2-OFF"), ("frozen", "LC-I2-FRZ"), ("locked", "LC-I2-LCK")):
        expect(found.get(key) == [want], f"the {key} layers are {found.get(key)}, not [{want}]")
    expect("LC-I2-BLK" in ((out.get("blocks") or {}).get("names") or []), f"the block is not listed: {out.get('blocks')}")
    expect([str(x.get("name", "")).lower() for x in out.get("xrefs") or []] == ["lc-i2-ref"], f"xrefs {out.get('xrefs')}")
    expect(out.get("text_styles") and out.get("dimension_styles"), "no text styles or dimension styles listed")
    tab = [s for s in out.get("layouts") or [] if s.get("name") == "LC-I2"]
    expect(tab and "A3" in str(tab[0].get("paper")), f"the sheet and its A3 paper are not listed: {out.get('layouts')}")
    model = out.get("model_space") or {}
    by_type, total = model.get("by_type") or {}, await lc.objects(ctx)
    expect(model.get("total") == total == 5, f"model space {model.get('total')} reported, {total} in the drawing, 5 drawn")
    expect((by_type.get("line"), by_type.get("circle"), by_type.get("block reference")) == (2, 1, 2),
           f"by type {by_type}, not 2 lines, 1 circle and 2 block references")
    return ("on a drawing the runner built: units, the layers with the off, frozen and locked one, the block, the "
            "xref, the A3 sheet and 5 model objects by type all as put in. Not tried on a consultant's drawing")


def _pdf_sheets(path: Path) -> tuple[int, list[tuple[int, int]]]:
    """(pages, the paper sizes written) of a PDF, read from its own objects."""
    try:
        raw = path.read_bytes()
    except OSError as exc:
        raise Failed(f"there is no PDF at {path.name}") from exc
    pages = re.findall(rb"/Type\s*/Page(?![A-Za-z])", raw)
    if not pages:
        raise Refused("the PDF keeps its pages packed, so this script cannot count them: open it and count")
    sizes = re.findall(rb"/MediaBox\s*\[\s*[-\d.]+\s+[-\d.]+\s+([\d.]+)\s+([\d.]+)\s*\]", raw)
    return len(pages), [(round(float(w)), round(float(h))) for w, h in sizes]


async def _publish(ctx: Context, **asked: Any) -> dict[str, Any]:
    """Publish, where Publish is on. A refusal is a FAIL: lc.parse reads any that says "publish" as a padlock's."""
    raw = await do(ctx, publish.autocad_publish_pdf(**asked))
    said = str(body(raw))
    if said.startswith("Error:") and "publish is off" not in said.lower():
        raise Failed(said[7:].strip())
    return lc.parse(raw)


async def _three_sheets(ctx: Context, prefix: str, papers: tuple[str, str, str]) -> list[str]:
    """A model rectangle and three sheets: the first two show it, the third holds only a text and is never opened."""
    await drawn(ctx, {"type": "rectangle", "corner1": [0, 0], "corner2": [3000, 2000]})
    names = [f"{prefix}-{n}" for n in (1, 2, 3)]
    for name, paper in zip(names, papers, strict=True):
        await sheet(ctx, name, paper, activate=False)
    for name in names[:2]:
        await viewport(ctx, name, [1500.0, 1000.0], [100.0, 100.0], (120.0, 90.0))
    await lc.by_hand_text(ctx, f"{prefix} never opened", [50, 50], sheet=names[2])
    await lc.save_active(ctx)
    return names


@closes_what_it_opens
async def i3_three_sheets_make_one_pdf_of_three_pages(ctx: Context) -> str:
    await lc.fresh(ctx, "lc-i3.dwg")
    names = await _three_sheets(ctx, "LC-I3", ("A4", "A3", "A2"))
    order = [t for t in await lc.tabs(ctx) if t in names]
    expect(order == names, f"the tabs are in the order {order}")
    before = await _variable(ctx, "BACKGROUNDPLOT")
    pdf = _folder(ctx) / "lc-i3.pdf"
    out = await _publish(ctx, path=str(pdf), layouts=names)
    expect(out.get("published") is True and out.get("count") == 3 and out.get("sheets") == names,
           f"the answer: count {out.get('count')}, sheets {out.get('sheets')}")
    pages, sizes = _pdf_sheets(pdf)
    expect(pages == 3, f"the PDF has {pages} pages, not 3")
    if len(sizes) >= 3:
        expect(len(set(sizes)) == 3, f"A4, A3 and A2 sheets came out on the papers {sizes}: not each its own page setup")
    after = await _variable(ctx, "BACKGROUNDPLOT")
    expect(after == before, f"BACKGROUNDPLOT was {before} and is now {after}")
    paper = f"the papers {sorted(set(sizes))}" if len(sizes) >= 3 else "the paper sizes not readable"
    return (f"one PDF of 3 pages ({paper}), sheets in tab order as answered, BACKGROUNDPLOT still {after}. The pages "
            "were not looked at: open it and see the third is not blank and the order is 1, 2, 3")


@closes_what_it_opens
async def i4_unsaved_changes_are_refused(ctx: Context) -> str:
    await lc.fresh(ctx, "lc-i4.dwg")
    await drawn(ctx, {"type": "line", "start": [0, 0], "end": [500, 0]})
    await sheet(ctx, "LC-I4", "A3", activate=False)
    await lc.save_active(ctx)
    await drawn(ctx, {"type": "line", "start": [0, 0], "end": [0, 500]})
    pdf = _folder(ctx) / "lc-i4.pdf"
    raw = await do(ctx, publish.autocad_publish_pdf(path=str(pdf)))
    said = refused(raw, "unsaved changes", "a drawing with unsaved changes")
    expect("save it" in said.lower(), f"the refusal does not say to save first: {said[:200]}")
    expect(lc.file_stamp(pdf) is None, "a PDF was written")
    return f"refused ('{said[:90]}'), no PDF"


async def i5_publish_off_is_refused_by_the_padlock(ctx: Context) -> str:
    pdf = _folder(ctx) / "lc-i5.pdf"
    said = lc.refusal(await do(ctx, publish.autocad_publish_pdf(path=str(pdf))))
    expect("publish is off" in said.lower(), f"refused, but not by the Publish padlock: {said[:200]}")
    expect(lc.file_stamp(pdf) is None, "a PDF was written")
    return f"refused by the Publish padlock ('{said[:90]}'), no PDF"


# ---------------------------------------------------------------------------
# Group K - lights, materials, a saved 3D view
# ---------------------------------------------------------------------------


async def _for_lights(ctx: Context, units: int = 2) -> None:
    await lc.fresh(ctx)
    await lc.by_hand_variable(ctx, "LIGHTINGUNITS", units)


async def _light(ctx: Context, handle: str) -> dict[str, Any]:
    listed = await data(ctx, lighting.autocad_list_lights())
    found = [row for row in listed.get("lights") or [] if row.get("handle") == handle]
    expect(found, f"autocad_list_lights does not list the light {handle}")
    return found[0]


def _reads(row: dict[str, Any], **want: Any) -> None:
    for key, value in want.items():
        got = row.get(key)
        same = near(got, value, 1e-3) if isinstance(value, float) else got == value
        expect(same, f"the light's {key} reads {got}, not {value}")


@closes_what_it_opens
async def k1_a_point_light_is_as_asked_and_one_undo_removes_it(ctx: Context) -> str:
    await _for_lights(ctx)
    first = await data(ctx, lighting.autocad_add_light(position=[0, 0, 3000], intensity=1500))
    # Nothing is read before the Ctrl+Z: a light handed out over COM leaves two steps of AutoCAD's own (measured 2026-12-27).
    await lc.by_hand_undo(ctx)
    expect(not await lc.exists(first["handle"]), "one Ctrl+Z did not remove the light")
    again = await data(ctx, lighting.autocad_add_light(position=[0, 0, 3000], intensity=1500))
    kind = (await props(ctx, again["handle"], "ObjectName")).get("ObjectName")
    expect(kind == "AcDbLight", f"LIST would show {kind}, not AcDbLight")
    row = await _light(ctx, again["handle"])
    _reads(row, name="Pointlight1", kind="point", on=True, shadows=True, intensity=1500.0, intensity_unit="cd",
           kelvin=3000.0)
    expect(near_point(row.get("position"), [0, 0, 3000], 1e-3), f"it stands at {row.get('position')}")
    return "AcDbLight Pointlight1, 1500 cd, 3000 K, on, shadows on; one Ctrl+Z removed it"


@closes_what_it_opens
async def k2_a_spot_points_down_with_the_cone_asked(ctx: Context) -> str:
    await _for_lights(ctx)
    made = await data(ctx, lighting.autocad_add_light(kind="spot", position=[0, 0, 3000], intensity=800,
                                                      intensity_unit="lm", hotspot=40, falloff=60))
    row = await _light(ctx, made["handle"])
    _reads(row, kind="spot", intensity=800.0, intensity_unit="lm")
    aim = row.get("target") or []
    expect(len(aim) == 3 and near_point(aim[:2], [0, 0], 1e-3) and aim[2] < 3000 and row.get("targeted") is not False,
           f"it does not aim straight down with a target below it: target {aim}, targeted {row.get('targeted')}")
    cone = _numbers(await _lisp(ctx, "(mapcar 'cdr (vl-remove-if-not (function (lambda (p) (member (car p) (list 50 51)))) "
                                     f'(entget (handent "{made["handle"]}"))))'))
    if len(cone) != 2:
        raise Refused(f"the light's cone does not read from its data ({cone}): look at Properties")
    degrees = [math.degrees(v) if v <= 2 * math.pi else v for v in cone]
    expect(near(degrees[0], 40, 0.01) and near(degrees[1], 60, 0.01),
           f"the drawing holds hotspot {degrees[0]:.2f} and falloff {degrees[1]:.2f}, not 40 and 60: WRITE IT DOWN")
    return f"800 lm, aimed straight down; the drawing holds hotspot {degrees[0]:.1f} and falloff {degrees[1]:.1f} degrees"


@closes_what_it_opens
async def k3_a_distant_light_travels_from_position_to_target(ctx: Context) -> str:
    await _for_lights(ctx)
    made = await data(ctx, lighting.autocad_add_light(kind="distant", position=[0, 0, 10000], target=[5000, 0, 0],
                                                      intensity=50000))
    row = await _light(ctx, made["handle"])
    _reads(row, kind="distant", intensity=50000.0, intensity_unit="lux")
    expect(_along(row.get("direction"), [5000, 0, -10000]),
           f"the light travels along {row.get('direction')}, not from the position to the target")
    return (f"50000 lux, travelling along {row.get('direction')} (position to target). The lit faces in a realistic "
            "view were not looked at")


@closes_what_it_opens
async def k4_lightingunits_0_is_warned_about(ctx: Context) -> str:
    # Through Heron, not by hand: AutoCAD shows a message with only OK here, which held the runner up (D-206).
    await _for_lights(ctx)
    await data(ctx, document.autocad_set_variable(name="LIGHTINGUNITS", value=0))
    made = await data(ctx, lighting.autocad_add_light(position=[0, 0, 3000], intensity=1500))
    warning = str(made.get("warning") or "")
    expect("LIGHTINGUNITS is 0" in warning and "to 2" in warning, f"the warning is: {warning[:200] or 'none'}")
    expect((await props(ctx, made["handle"], "ObjectName")).get("ObjectName") == "AcDbLight", "the light was not made")
    return f"the light made, and the warning says: '{warning[:140]}'"


@closes_what_it_opens
async def k6_a_blue_light_is_a_daylight_lamp_behind_a_blue_filter(ctx: Context) -> str:
    await _for_lights(ctx)
    made = await data(ctx, lighting.autocad_add_light(position=[0, 0, 3000], intensity=1500, rgb=[0, 120, 255]))
    _reads(await _light(ctx, made["handle"]), kelvin=6500.0, filter_rgb=[0, 120, 255])
    return "lamp colour 6500 K, filter colour 0,120,255; the resulting colour was not looked at"


async def _cube(ctx: Context, x: float, size: float) -> str:
    made = await data(ctx, solids.autocad_add_solid(shape="box", base=[x, 0], length=size, width=size, height=size))
    return str(made["handle"])


async def _apply(ctx: Context, material: str, box: str) -> None:
    out = await data(ctx, materials.autocad_apply_material(material=material, handles=[box]))
    expect(out.get("applied") == 1, f"apply did not find {material}: {str(out)[:160]}")
    got = (await props(ctx, box, "Material")).get("Material")
    expect(got == material, f"the box's material reads {got}, not {material}")


async def _material(ctx: Context, name: str) -> dict[str, Any]:
    listed = await data(ctx, materials.autocad_list_materials())
    found = [m for m in listed.get("materials") or [] if m.get("name") == name]
    expect(found, f"the drawing does not list the material {name}")
    return found[0]


@closes_what_it_opens
async def k8_a_new_material_is_listed_and_applies_at_once(ctx: Context) -> str:
    await lc.fresh(ctx)
    box = await _cube(ctx, 0, 1000)
    await data(ctx, materials.autocad_create_material(name="Laterite", diffuse_rgb=[178, 84, 52], glossiness=0.1))
    await _material(ctx, "Laterite")
    await _apply(ctx, "Laterite", box)
    return "Laterite is in the drawing's materials and on the box; the colour in a realistic view was not looked at"


@closes_what_it_opens
async def k12_a_taken_name_is_refused_and_replace_changes_it(ctx: Context) -> str:
    await lc.fresh(ctx)
    box = await _cube(ctx, 0, 1000)
    await data(ctx, materials.autocad_create_material(name="LC-K12", diffuse_rgb=[200, 0, 0], description="first"))
    await _apply(ctx, "LC-K12", box)
    raw = await do(ctx, materials.autocad_create_material(name="LC-K12", diffuse_rgb=[0, 0, 200], description="second"))
    refused(raw, "already a material", "a name already there")
    expect((await _material(ctx, "LC-K12")).get("description") == "first", "the refused call changed the material")
    out = await data(ctx, materials.autocad_create_material(name="LC-K12", diffuse_rgb=[0, 0, 200],
                                                            description="second", replace=True))
    expect(out.get("replaced") is True and "diffuse colour" in (out.get("set") or []), f"replace answered {str(out)[:160]}")
    expect((await _material(ctx, "LC-K12")).get("description") == "second", "replace did not change the material")
    got = (await props(ctx, box, "Material")).get("Material")
    expect(got == "LC-K12", f"the box's material is now {got}")
    return ("refused the first time and left as it was; with replace=true the drawing's LC-K12 changed and the box "
            "still uses it. The colour was not looked at")


@closes_what_it_opens
async def k13_a_saved_3d_view_comes_back(ctx: Context) -> str:
    await lc.fresh(ctx)
    await _cube(ctx, 0, 1000)
    await data(ctx, solids.autocad_set_3d_view(direction="sw_iso"))
    await lc.by_hand_view(ctx, [-1.0, -2.0, 1.5], [0.0, 0.0, 500.0])
    await data(ctx, views.autocad_save_view(name="LIVING-3D", from_screen=True))
    saved = await lc.view(ctx)
    await lc.by_hand_view(ctx, [0.0, 0.0, 1.0], [100000.0, 100000.0, 0.0])
    away = await lc.view(ctx)
    expect(away.get("VIEWDIR") != saved.get("VIEWDIR"), "the view could not be turned away, so nothing was measured")
    await lc.by_hand_restore_view(ctx, "LIVING-3D")
    back = await lc.view(ctx)
    expect(_along(back.get("VIEWDIR"), saved.get("VIEWDIR")), f"VIEWDIR {back.get('VIEWDIR')}, not {saved.get('VIEWDIR')}")
    for name in ("TARGET", "VIEWCTR"):
        expect(near_point(back.get(name), saved.get(name), 0.5), f"{name} {back.get(name)}, not {saved.get(name)}")
    size = float(saved.get("VIEWSIZE") or 0)
    expect(near(back.get("VIEWSIZE"), size, size * 0.001), f"VIEWSIZE {back.get('VIEWSIZE')}, not {size}")
    listed = await data(ctx, views.autocad_list_views())
    row = [v for v in listed.get("views") or [] if v.get("name") == "LIVING-3D"]
    expect(row and row[0].get("plan") is False, f"autocad_list_views does not show it with plan false: {row}")
    return "restored: VIEWDIR, TARGET, VIEWCTR and VIEWSIZE as saved; listed with plan false"


def _png(path: Path) -> str:
    """A small grey chequer, for a material to lay on a surface."""

    def part(kind: bytes, content: bytes) -> bytes:
        return struct.pack(">I", len(content)) + kind + content + struct.pack(">I", zlib.crc32(kind + content))

    rows = b"".join(b"\0" + bytes(60 if (x + y) % 2 else 200 for x in range(8)) for y in range(8))
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + part(b"IHDR", struct.pack(">IIBBBBB", 8, 8, 8, 0, 0, 0, 0))
                     + part(b"IDAT", zlib.compress(rows)) + part(b"IEND", b""))
    return str(path)


def _material_data(name: str) -> str:
    return f'(dictsearch (cdr (assoc -1 (dictsearch (namedobjdict) "ACAD_MATERIAL"))) "{name}")'


async def _map_scale(ctx: Context, name: str, width: float, height: float) -> None:
    """The diffuse map's matrix, the first 16 group 43 values: its diagonal is 1 / tile size."""
    values = _numbers(await _lisp(ctx, "(mapcar 'cdr (vl-remove-if-not (function (lambda (p) (= 43 (car p)))) "
                                       f"{_material_data(name)}))"))
    expect(len(values) >= 16, f"{name} has no map matrix to read: {values[:8]}")
    got = (values[0], values[5], values[15])
    expect(abs(got[0] * width - 1) < 1e-4 and abs(got[1] * height - 1) < 1e-4 and near(got[2], 1, 1e-9),
           f"{name}'s diffuse map reads {got[0]:g}, {got[1]:g}, {got[2]:g}: not 1/{width:g}, 1/{height:g}, 1")


@closes_what_it_opens
async def k15_a_texture_is_scaled_to_its_tile_size(ctx: Context) -> str:
    await lc.fresh(ctx)
    image = _png(_folder(ctx) / "lc-k15.png")
    one, two = await _cube(ctx, 0, 2000), await _cube(ctx, 3000, 2000)
    for name, size, box in (("Walnut", 1000, one), ("Marble", 2000, two)):
        made = await data(ctx, materials.autocad_create_material(name=name, texture=image, texture_size=size))
        expect(made.get("texture_size") and not made.get("warning"), f"{name}: {str(made)[:200]}")
        await _apply(ctx, name, box)
        await _map_scale(ctx, name, size, size)
    made = await data(ctx, materials.autocad_create_material(name="Tile", texture=image, bump=image, texture_size=600,
                                                             texture_height=300, replace=True))
    expect(made.get("texture_size") and not made.get("warning"), f"Tile: {str(made)[:200]}")
    await _apply(ctx, "Tile", one)
    await _map_scale(ctx, "Tile", 600, 300)
    bare = await data(ctx, materials.autocad_create_material(name="LC-K15-BARE", texture=image))
    expect("Texture size not set" in str(bare.get("warning")), f"without texture_size the warning is {bare.get('warning')}")
    return ("the maps hold 1/1000, 1/2000 and 1/600 by 1/300 as the drawing stores them, and no texture_size warns. "
            "With a test image: grain, veining and how the X faces lay a tile were not looked at")


@closes_what_it_opens
async def k16_a_colour_with_no_image_clears_the_old_image(ctx: Context) -> str:
    await lc.fresh(ctx)
    image = _png(_folder(ctx) / "lc-k16.png")
    box = await _cube(ctx, 0, 1000)
    await data(ctx, materials.autocad_create_material(name="Plaster", texture=image, texture_size=2000))
    await _apply(ctx, "Plaster", box)
    words = f"(vl-remove-if-not (function (lambda (v) (= (type v) 'STR))) (mapcar 'cdr {_material_data('Plaster')}))"
    expect("lc-k16.png" in (await _lisp(ctx, words)).lower(), "the image does not read from the material before")
    out = await data(ctx, materials.autocad_create_material(name="Plaster", diffuse_rgb=[238, 232, 220], replace=True))
    expect("texture cleared" in (out.get("set") or []), f"set is {out.get('set')}, without texture cleared")
    expect("lc-k16.png" not in (await _lisp(ctx, words)).lower(), "the material still holds the old image")
    return ("the material held the image, and after replace with a colour it holds none ('texture cleared'). The box "
            "in a realistic view was not looked at")


# ---------------------------------------------------------------------------
# BM, BU, CM: the rows of these a script can measure
# ---------------------------------------------------------------------------


async def _line_of(ctx: Context, call: Any, start: str, *words: str) -> Any:
    """The plain first line of a change answer has to start with this and say this. The answer itself, back."""
    raw = await do(ctx, call)
    text = str(body(raw))
    line = lc.first_line(raw)
    expect(line.startswith(start) and all(w in line for w in words),
           f"the first line is not '{start} ... {' '.join(words)}': {line or text[:220]}")
    return raw


@closes_what_it_opens
async def bm1_a_new_layer_says_done(ctx: Context) -> str:
    await lc.fresh(ctx)
    made = lc.parse(await _line_of(ctx, layers.autocad_create_layer(name="BM-NEW", color="cyan"),
                                   "DONE - layer BM-NEW created"))
    rows = [r for r in made.get("before_after") or [] if r.get("layer") == "BM-NEW" and r.get("to") == "created"]
    expect(rows, f"before_after has no row that says BM-NEW was created: {made.get('before_after')}")
    await _line_of(ctx, layers.autocad_create_layer(name="BM-NEW", color="cyan"), "NOTHING CHANGED")
    await _line_of(ctx, layers.autocad_create_layer(name="BM-NEW", color="red"), "DONE - layer BM-NEW color 4 -> 1")
    await data(ctx, layers.autocad_set_layer_state(name="BM-NEW", on=False))
    await _line_of(ctx, layer_states.autocad_isolate_layers(layers=["0"]), "DONE", "HERON-ISOLATE saved")
    await _line_of(ctx, layer_states.autocad_isolate_layers(action="unisolate"), "DONE", "HERON-ISOLATE deleted")
    listed = await data(ctx, layers.autocad_list_layers(name="BM-NEW"))
    colours = [layer.get("color") for layer in listed.get("layers") or []]
    expect(colours == [1], f"BM-NEW's colour is listed as {colours}, not red (1)")
    return ("created: DONE; the same again: NOTHING CHANGED; red: DONE 4 -> 1; isolate and unisolate: DONE naming "
            "HERON-ISOLATE saved and deleted; the layer is red, and before_after has the row for it")


def _leftovers(folder: Path) -> list[str]:
    return sorted(p.name for p in folder.glob("~heron-*"))


@closes_what_it_opens
async def bu1_publishing_again_replaces_the_pdf(ctx: Context) -> str:
    await lc.fresh(ctx, "lc-bu1.dwg")
    names = await _three_sheets(ctx, "LC-BU1", ("A3", "A3", "A3"))
    pdf = _folder(ctx) / "lc-bu1.pdf"
    await _publish(ctx, path=str(pdf), layouts=names)
    first = lc.file_stamp(pdf)
    expect(first is not None, "the first publish left no PDF")
    await lc.by_hand_text(ctx, "LC-BU1 changed", [60, 80], sheet=names[1])
    await lc.save_active(ctx)
    out = await _publish(ctx, path=str(pdf), layouts=names, overwrite=True)
    second = lc.file_stamp(pdf)
    expect(out.get("replaced") is True and not out.get("heron_dialogs") and not out.get("warning"),
           f"replaced {out.get('replaced')}, dialogs {out.get('heron_dialogs')}, warning {out.get('warning')}")
    expect(second is not None and second != first and second[1] >= first[1], f"the file was not written again: {first} then {second}")
    pages, _ = _pdf_sheets(pdf)
    expect(pages == 3, f"the new PDF has {pages} pages, not 3")
    expect(not _leftovers(pdf.parent), f"a temporary folder is left: {_leftovers(pdf.parent)}")
    return ("replaced true, no dialogs, the file written again with 3 pages, no ~heron- folder left. That it shows "
            "the changed sheet was not looked at")


@closes_what_it_opens
async def bu4_a_read_only_pdf_is_left_alone(ctx: Context) -> str:
    await lc.fresh(ctx, "lc-bu4.dwg")
    names = await _three_sheets(ctx, "LC-BU4", ("A3", "A3", "A3"))
    pdf = _folder(ctx) / "lc-bu4.pdf"
    await _publish(ctx, path=str(pdf), layouts=names)
    first = lc.file_stamp(pdf)
    expect(first is not None, "the first publish left no PDF")
    if pdf.exists():
        os.chmod(pdf, stat.S_IREAD)
    try:
        raw = await do(ctx, publish.autocad_publish_pdf(path=str(pdf), layouts=names, overwrite=True))
        said = refused(raw, "read-only", "a read-only PDF")
        expect(lc.file_stamp(pdf) == first, "the read-only PDF was changed")
        expect(not _leftovers(pdf.parent), f"a temporary folder is left: {_leftovers(pdf.parent)}")
    finally:
        if pdf.exists():
            os.chmod(pdf, stat.S_IREAD | stat.S_IWRITE)
    return f"refused ('{said[:100]}'), the PDF unchanged, no ~heron- folder"


@closes_what_it_opens
async def cm7_a_viewport_on_a_locked_layer_is_refused_and_model_stays(ctx: Context) -> str:
    await lc.fresh(ctx)
    await drawn(ctx, {"type": "rectangle", "corner1": [0, 0], "corner2": [3000, 2000]})
    await data(ctx, layers.autocad_create_layer(name="LC-CM7-VP"))
    await sheet(ctx, "LC-CM7-SHEET", "A3", activate=False)
    port = await viewport(ctx, "LC-CM7-SHEET", [1500.0, 1000.0], [200.0, 150.0], (150.0, 100.0), layer="LC-CM7-VP")
    await lc.by_hand_variable(ctx, "CTAB", "Model")
    await lc.by_hand_lock(ctx, "LC-CM7-VP")
    try:
        raw = await do(ctx, sheets.autocad_change_viewport(handle=port, scale="1:20"))
        said = refused(raw, "locked layer", "a viewport on a locked layer")
        expect("LC-CM7-VP" in said, f"the refusal does not name the layer: {said[:200]}")
        tab = await _variable(ctx, "CTAB")
        expect(tab == "Model", f"the tab in front is now {tab}, not Model")
    finally:
        await lc.by_hand_lock(ctx, "LC-CM7-VP", False)
    return f"refused naming the layer ('{said[:100]}'), Model still in front"


@closes_what_it_opens
async def cm12_reads_leave_no_undo_step(ctx: Context) -> str:
    await lc.fresh(ctx)
    line = await lc.by_hand_line([0, 0], [1000, 0])
    counted = await data(ctx, query.autocad_list_entities(summary_only=True))
    expect(counted.get("total_matching") == 1, f"the count is {counted.get('total_matching')}, not 1")
    listed = await data(ctx, layers.autocad_list_layers())
    expect(listed.get("layer_states") == [], f"the layer states are {listed.get('layer_states')}, not an empty list")
    await data(ctx, lighting.autocad_list_lights())
    await lc.by_hand_undo(ctx)
    expect(not await lc.exists(line), "one Ctrl+Z did not take the line drawn by hand: a read left a step")
    return ("count 1, the layer states an empty list, and after the count, the layers and the lights one Ctrl+Z took "
            "the line drawn by hand")


# ---------------------------------------------------------------------------
# The rows
# ---------------------------------------------------------------------------


CHECKS: tuple[Check, ...] = (
    Check("G1", "G", "a spline passes through its four points", g1_a_spline_passes_through_its_four_points),
    Check("G2", "G", "a closed spline is smooth; a UCS one follows it",
          g2_a_closed_spline_is_smooth_and_a_ucs_one_follows_the_ucs, _ADMIN),
    Check("G3", "G", "a multiline 200 wide, centred", g3_a_multiline_is_200_wide_and_centred),
    Check("G4", "G", "top and bottom run to opposite sides",
          g4_top_and_bottom_run_to_opposite_sides_and_a_missing_style_is_refused),
    Check("G5", "G", "a wipeout lands exactly, from a UCS and a viewport",
          g5_a_wipeout_lands_exactly_from_a_ucs_snaps_and_a_viewport, _NEW),
    Check("G6", "G", "a wipeout takes a rectangle's place", g6_a_wipeout_takes_a_rectangle_s_place, _NEW | _ERASES),
    Check("G7", "G", "an attach and an overlay at the origin", g7_an_attach_and_an_overlay_stand_at_the_origin, _ADMIN),
    Check("G8", "G", "reload shows the change, unload unloads", g8_reload_shows_the_change_and_unload_unloads),
    Check("G9", "G", "bind waits for confirm; detach removes all",
          g9_bind_waits_for_confirm_and_detach_removes_every_instance, _ERASES),
    Check("G12", "G", "a dash-dot linetype is loaded", g12_a_dash_dot_linetype_is_loaded_as_written, _PUBLISH | _ADMIN),
    Check("H2", "H", "faces and edges listed, no undo step", h2_the_listing_gives_the_box_and_leaves_no_undo_step),
    Check("H3", "H", "upright edges rounded, one undo back", h3_upright_edges_are_rounded_and_one_undo_puts_them_back),
    Check("J7", "J", "a command left waiting is ended by Heron", j7_a_command_left_waiting_is_ended),
    Check("J8", "J", "a view is saved and brought back with nothing typed", j8_a_view_comes_back_with_nothing_typed),
    Check("H4", "H", "a radius too big is refused", h4_a_radius_too_big_is_refused_and_leaves_the_box),
    Check("H5", "H", "the top edges bevelled", h5_the_top_edges_are_bevelled_and_the_bottom_stay_sharp),
    Check("H6", "H", "a shell 10 thick", h6_a_shell_is_ten_thick_inside_the_old_outline),
    Check("H7", "H", "press pull makes it 550 tall", h7_press_pull_makes_the_box_550_tall),
    Check("H8", "H", "a loft from rectangle to round", h8_a_loft_goes_from_the_rectangle_to_the_circle),
    Check("H9", "H", "a surface thickened, one side and both", h9_a_surface_thickens_to_20_and_both_sides_is_measured),
    Check("H10", "H", "a super hatch: one clipped block, one undo",
          h10_a_super_hatch_is_one_clipped_block_and_one_undo_takes_it, _ADMIN),
    Check("H11", "H", "a super hatch turned about its origin", h11_the_grid_turns_45_degrees_about_the_origin_given),
    Check("H13", "H", "a box on a locked layer is refused", h13_a_box_on_a_locked_layer_is_refused),
    Check("I1", "I", "the tree shows nested and renamed xrefs", i1_the_tree_shows_a_nested_xref_and_a_renamed_one),
    Check("I2", "I", "the report counts what is there", i2_the_report_counts_what_was_put_in),
    Check("I3", "I", "three sheets make one PDF", i3_three_sheets_make_one_pdf_of_three_pages, _PUBLISH | _NEW),
    Check("I4", "I", "unsaved changes are not published", i4_unsaved_changes_are_refused, _PUBLISH),
    Check("I5", "I", "Publish off refuses the PDF", i5_publish_off_is_refused_by_the_padlock, frozenset({"no_publish"})),
    Check("K1", "K", "a point light, one undo removes it", k1_a_point_light_is_as_asked_and_one_undo_removes_it),
    Check("K2", "K", "a spot's brightness, aim and cone", k2_a_spot_points_down_with_the_cone_asked, _ADMIN),
    Check("K3", "K", "a distant light's lux and direction", k3_a_distant_light_travels_from_position_to_target),
    Check("K4", "K", "LIGHTINGUNITS 0 is warned about", k4_lightingunits_0_is_warned_about),
    Check("K6", "K", "a blue light's lamp and filter", k6_a_blue_light_is_a_daylight_lamp_behind_a_blue_filter),
    Check("K8", "K", "a new material applies at once", k8_a_new_material_is_listed_and_applies_at_once),
    Check("K12", "K", "a taken name refused, replace changes it", k12_a_taken_name_is_refused_and_replace_changes_it),
    Check("K13", "K", "a saved 3D view comes back", k13_a_saved_3d_view_comes_back),
    Check("K15", "K", "a texture scaled to its tile", k15_a_texture_is_scaled_to_its_tile_size, _ADMIN),
    Check("K16", "K", "a plain colour clears the old image", k16_a_colour_with_no_image_clears_the_old_image, _ADMIN),
    Check("BM1", "BM", "a new layer says DONE", bm1_a_new_layer_says_done),
    Check("BU1", "BU", "publishing again replaces the PDF", bu1_publishing_again_replaces_the_pdf, _PUBLISH | _NEW),
    Check("BU4", "BU", "a read-only PDF is left alone", bu4_a_read_only_pdf_is_left_alone, _PUBLISH | _NEW),
    Check("CM7", "CM", "a viewport on a locked layer is refused",
          cm7_a_viewport_on_a_locked_layer_is_refused_and_model_stays, _NEW),
    Check("CM12", "CM", "reads leave no undo step", cm12_reads_leave_no_undo_step),
)


BY_EYE: dict[str, str] = {
    "G10": ("it writes into Heron's support folder and AutoCAD's support file search path, which are the person's own; "
            "make HX-45, hatch with it and look in OPTIONS > Files"),
    "H1": ("needs a plug-in older than the fillet tools, long superseded; with one installed, ask for a fillet and "
           "read the refusal"),
    "H12": ("Discard is a button a person presses in Ask to Keep; turn it on, fillet the box and super hatch, "
            "press Discard each time"),
    "I6": "a dialog must be open, which a script never does; start HATCH, leave its box open and ask for a super hatch",
    "I7": "it is a script of its own that takes much longer; run tools/memory_check.py --rounds 100",
    "I8": "needs AutoCAD 2021-2026 on another machine; run I2 and I3 there",
    "K5": "needs a maker's .ies file and Properties looked at; add a web light with that file",
    "K7": "a render is judged by eye; make the can and light a block, insert three copies and press Render",
    "K9": "the wood image on the faces is judged by eye; make Teak from a .jpg, apply it and look in Realistic",
    "K10": "see-through in a render is judged by eye; make Glass, apply it to a pane and press Render",
    "K11": "a glow is judged by eye; make LED Strip, apply it, switch the sun off and press Render",
    "K14": "needs AutoCAD 2021-2026 on another machine; run K1-K13 there",
    "BU2": "a PDF's title and bookmarks are read in a viewer; open BU1's PDF and look at Document Properties",
    "BU3": "a PDF viewer must hold the file open; open it in Acrobat or Reader and publish again with overwrite",
    "BU5": "Cancel is pressed by hand on the plot progress box; press it during the second publish",
    "BU6": "needs a network drive and a synced folder; run BU1 with the PDF path on each",
    "BU7": "needs the released 1.10.0 plug-in with this server; run BU1 on that pair",
    "CM1": "AutoCAD's own X and its Save changes box are clicked by hand; press Cancel and ask for autocad_status",
    "CM2": "needs Stop Heron now and AutoCAD's own X clicked; press Cancel and ask the chat to draw",
    "CM3": "the Bridge Status window is read by eye; pick Stop Heron now and open it, twice",
    "CM4": "the Heron palette's Undo button is pressed by hand; start LINE, click once and press it",
    "CM5": "the palette's saved command form is filled in by hand; type a value, save the command again, look",
    "CM6": "the palette's saved command form is filled in by hand; change only a step and look at what you typed",
    "CM8": "not scripted: needs a read-only drawing packed and the pack opened; run autocad_etransmit on it and look",
    "CM9": "needs a second screen with another Windows scaling; let Heron draw and look where the banner is",
    "CM10": "Settings is turned by hand while a job runs; turn Ask to Keep off during a long sequence",
    "CM11": "the banner following the window is seen by eye; move, minimise and restore AutoCAD while it shows",
    "CM13": "the runner never closes a drawing straight after a save; save a scratch drawing and close it at once, ten times",
    "CM14": "no script row yet, it came into the register after these scripts; close a saved drawing with CLOSE and from LISP, then ask for autocad_status",
}
