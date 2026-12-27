"""The measured rows that were once left to an eye judge a right answer as right and a wrong one as wrong, without AutoCAD.

For each row: a recording it passes, and at least one it fails. The recordings are written from the tools' own
answer shapes (the shapes' drawings from the shape library's own operations); none was taken from a real AutoCAD.
"""

from __future__ import annotations

import json
import math
import types

import pytest
from live_fakes import load, play, seq

from autocad_mcp.acad import shapes as library

checks = load("live_check_judged")
lc = load("live_common")

BY_ROW = {check.row: check for check in checks.CHECKS}
at = checks._at


def judge(monkeypatch, row, answers, mine=None, ctx=None):
    """Play a recording; ``mine`` stands in for the file's own readers of AutoCAD."""
    for name, value in (mine or {}).items():
        async def fake(*args, _value=value, **kwargs):
            return _value(*args[1:]) if callable(_value) else _value

        monkeypatch.setattr(checks, name, fake)
    return play(monkeypatch, BY_ROW[row], answers, ctx)


def passes(verdict):
    assert verdict.passed, verdict.evidence
    assert len(verdict.evidence.split()) > 8


def fails(verdict):
    assert not verdict.passed and not verdict.refused, verdict.evidence


def turn(items):
    """One answer per call, the last one kept for any further call."""
    left = list(items)
    return lambda *a, **k: left.pop(0) if len(left) > 1 else left[0]


def line(first, **answer):
    return f"{first}\n\n{json.dumps(answer)}"


# --- a drawing made of the shape library's own operations ---------------------------------------


def shoelace(points):
    return abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(points, points[1:] + points[:1], strict=True))) / 2


def entity(op):
    kind = op["type"]
    if kind == "line":
        points = [op["start"], op["end"]]
        info = {"type": "line", "start": op["start"], "end": op["end"]}
    elif kind == "circle":
        (x, y), r = op["center"], op["radius"]
        points = [[x - r, y - r], [x + r, y + r]]
        info = {"type": "circle", "radius": r}
    elif kind == "text":
        x, y = op["position"]
        points = [[x, y], [x + 1, y + 1]]
        info = {"type": "text", "text": op["text"]}
    else:
        points = op["points"]
        info = {"type": kind, "vertices": points, "area": shoelace(points)}
    xs, ys = [p[0] for p in points], [p[1] for p in points]
    info["bounding_box"] = {"min": [min(xs), min(ys)], "max": [max(xs), max(ys)]}
    return info


def drawing(spoil=lambda info: info):
    made = {}

    def make(shape, settings, layer, **_):
        found = []
        for op in library.build(shape, dict(settings)):
            handle = f"H{len(made)}"
            made[handle] = spoil({**entity(op), "handle": handle})
            found.append(handle)
        return {"created": len(found), "handles": found}

    return {"autocad_make_shape": make, "autocad_get_entity": lambda handle: made[handle]}


def doubled(kind, key):
    def spoil(info):
        return {**info, key: info[key] * 2} if info["type"] == kind else info

    return spoil


@pytest.mark.parametrize(("row", "spoil"), [
    ("E5", lambda i: {**i, "vertices": i["vertices"][:-2]} if len(i.get("vertices") or []) > 10 else i),
    ("E6", doubled("polyline", "area")),
    ("E8", lambda i: {**i, "text": "9"} if i.get("text") == "5000" else i),
    ("AI14", doubled("hatch", "area")),
])
def test_drawn_shapes(monkeypatch, row, spoil):
    passes(judge(monkeypatch, row, drawing()))
    fails(judge(monkeypatch, row, drawing(spoil)))


# --- dimensions, leaders, tables, clouds -------------------------------------------------------


@pytest.mark.parametrize(("step", "ok"), [(500, True), (250, False)])
def test_e12_baseline(monkeypatch, step, ok):
    x, y = lc.origin("E12")
    facts = [{"Measurement": m, "TextPosition": [x + m / 2, y - 500 - step * i, 0]} for i, m in enumerate((3000, 7500, 12000))]
    verdict = judge(monkeypatch, "E12", {"autocad_dimension_run": {"handles": ["1", "2", "3"]}, "lc.read_props": seq(*facts)})
    (passes if ok else fails)(verdict)


@pytest.mark.parametrize(("length", "ok"), [(5000, True), (3000, False)])
def test_e14_aligned(monkeypatch, length, ok):
    x, y = lc.origin("E14")
    facts = []
    for i in range(2):
        along, off = 2500 + 5000 * i, 800
        facts.append({"Measurement": length, "TextPosition": [x + along * 0.6 - off * 0.8, y + along * 0.8 + off * 0.6, 0]})
    values = {"DIMSCALE": 1, "DIMTXT": 2.5, "DIMGAP": 0.6}
    verdict = judge(monkeypatch, "E14", {"autocad_dimension_run": {"handles": ["1", "2"]}, "lc.read_props": seq(*facts),
                                         "autocad_get_variable": lambda name: {"value": values[name]}})
    (passes if ok else fails)(verdict)


@pytest.mark.parametrize(("reach", "ok"), [(200, True), (-100, False)])
def test_e17_leader_block(monkeypatch, reach, ok):
    o = lc.origin("E17")
    landing = at(o, 3000, 1500)
    info = {"type": "mleader", "content": "block", "block_name": "LC-E17-TAG", "arrow_points": [at(o, 0, 0)],
            "bounding_box": {"min": at(o, 0, 0), "max": [landing[0] + reach, landing[1] + reach]}}
    verdict = judge(monkeypatch, "E17", {"lc.by_hand_block": None, "autocad_add_multileader": {"handle": "M"},
                                         "autocad_get_entity": info})
    (passes if ok else fails)(verdict)


@pytest.mark.parametrize(("third", "ok"), [("PTZ", True), ("Dome", False)])
def test_e19_schedule(monkeypatch, third, ok):
    found = [{"attributes": {"TAG": t, "TYPE": k}} for t, k in (("CAM-02", "Bullet"), ("CAM-01", "Dome"), ("CAM-03", "PTZ"))]
    cells = ["CAM-01", "Dome", "CAM-02", "Bullet", "CAM-03", third]
    verdict = judge(monkeypatch, "E19", {
        "autocad_batch_draw": {"handles": ["R"]}, "autocad_make_block": {"created": True},
        "autocad_insert_block": {"created": True}, "autocad_extract_attributes": {"rows": found},
        "autocad_add_table": {"handle": "T", "rows": 4, "data_rows": 3},
        "lc.table_facts": {"cells": [{"text": c} for c in cells]}})
    (passes if ok else fails)(verdict)


@pytest.mark.parametrize(("area", "ok"), [(2_300_000, True), (1_700_000, False)])
def test_e21_clockwise_cloud(monkeypatch, area, ok):
    info = {"segments": [{"kind": "arc"}] * 12, "segment_count": 12, "area": area}
    verdict = judge(monkeypatch, "E21", {"autocad_add_revision_cloud": {"handles": ["C"]}, "autocad_polyline_info": info})
    (passes if ok else fails)(verdict)


# --- solids and views -------------------------------------------------------------------------------


@pytest.mark.parametrize(("degrees", "ok"), [(10, True), (-10, False)])
def test_e25_taper(monkeypatch, degrees, ok):
    top = 1000 - 1000 * math.tan(math.radians(degrees))
    volume = 500 / 3 * (1000**2 + top**2 + 1000 * top)
    o = lc.origin("E25")
    out = {"volume": volume, "bounding_box": {"min": at(o, 0, 0, 0), "max": at(o, 1000, 1000, 500)}}
    verdict = judge(monkeypatch, "E25", {"autocad_batch_draw": {"handles": ["P"]}, "autocad_extrude_profile": out})
    (passes if ok else fails)(verdict)


@pytest.mark.parametrize(("after", "ok"), [(4, True), (5, False)])
def test_e27_gap(monkeypatch, after, ok):
    said = "Error: Those curves would not make a region. A profile has to be closed, flat and joined end to end."
    verdict = judge(monkeypatch, "E27", {"autocad_batch_draw": {"handles": list("abcd")}, "lc.objects": seq(4, after),
                                         "autocad_extrude_profile": said})
    (passes if ok else fails)(verdict)


@pytest.mark.parametrize(("extra", "ok"), [({"warning": "The volume did not change, so nothing."}, True), ({}, False)])
def test_e30_apart(monkeypatch, extra, ok):
    verdict = judge(monkeypatch, "E30", {"autocad_add_solid": {"handle": "S"},
                                         "autocad_solid_boolean": {"volume_after": 125_000_000, **extra}})
    (passes if ok else fails)(verdict)


@pytest.mark.parametrize(("last", "ok"), [(7000, True), (0, False)])
def test_e33_path(monkeypatch, last, ok):
    o = lc.origin("E33")
    points = [at(o, 0, 0, 0), at(o, 3000, 0, 0), at(o, 3000, 0, 3500), at(o, 3000, 4000, 3500), at(o, 6000, 4000, last)]
    verdict = judge(monkeypatch, "E33", {"lc.objects": seq(1, 2), "autocad_draw_3d_path": {"handle": "P"},
                                         "autocad_get_entity": {"type": "polyline3d", "vertices": points}})
    (passes if ok else fails)(verdict)


@pytest.mark.parametrize(("style", "ok"), [("2dWireframe", True), ("Hidden", False)])
def test_e35_back_to_plan(monkeypatch, style, ok):
    verdict = judge(monkeypatch, "E35", {
        "autocad_set_3d_view": {"not_set": []},
        "lc.view": seq({"VIEWDIR": [-1.0, -1.0, 1.0]}, {"VIEWDIR": [0.0, 0.0, 1.0], "WORLDUCS": 1}),
        "autocad_get_variable": {"value": style}})
    (passes if ok else fails)(verdict)


@pytest.mark.parametrize(("small", "ok"), [(16_000_000, True), (48_000_000, False)])
def test_f7_diagonal(monkeypatch, small, ok):
    o = lc.origin("F7")
    box = {"handle": "S", "bounding_box": {"min": at(o, 0, 0, 0), "max": at(o, 1000, 600, 200)}}
    sliced = {"results": [{"volume_after": 120_000_000 - small, "new_volume": small}]}
    verdict = judge(monkeypatch, "F7", {"autocad_add_solid": box, "autocad_slice_solid": sliced})
    (passes if ok else fails)(verdict)


@pytest.mark.parametrize(("steel", "ok"), [(2, True), (0, False)])
def test_f18_materials(monkeypatch, steel, ok):
    rows = [{"name": n, "in_use": c} for n, c in (("LC-F18-STEEL", steel), ("LC-F18-TEAK", 1), ("LC-F18-UNUSED", 0))]
    verdict = judge(monkeypatch, "F18", {"autocad_create_material": {"created": True}, "autocad_add_solid": {"handle": "S"},
                                         "autocad_apply_material": {"applied": 1}, "autocad_list_materials": {"materials": rows}})
    (passes if ok else fails)(verdict)


# --- hatches, styles, linetypes, hidden lines ----------------------------------------------------


@pytest.mark.parametrize(("first", "ok"), [(840_000, True), (1_000_000, False)])
def test_bl2_hatches(monkeypatch, first, ok):
    areas = dict(zip("WXYZ", (first, 1_000_000, 7_000_000, 600_000), strict=True))
    refused = line("REFUSED - nothing.", x=1).split("\n\n")[0] + "\n\nError: Those would not bound a hatch; nothing was kept."
    verdict = judge(monkeypatch, "BL2", {
        "autocad_batch_draw": seq({"handles": list("abcde")}, {"handles": ["f", "g"]}), "lc.objects": seq(5, 9, 11, 11),
        "autocad_add_hatch": seq({"handles": list("WXYZ")}, refused),
        "autocad_get_entity": lambda handle: {"type": "hatch", "layer": "HATCH-TEST", "area": areas[handle]}})
    (passes if ok else fails)(verdict)


@pytest.mark.parametrize(("presses", "ok"), [(1, True), (2, False)])
def test_an4_one_undo(monkeypatch, presses, ok):
    undone = []

    def names(table):
        there = len(undone) < presses
        return ["LC-AN4-ROMANS" if table == "TextStyles" else "_DOT"] if there else []

    verdict = judge(monkeypatch, "AN4", {
        "lc.fresh": "Drawing2.dwg", "autocad_create_styles": {"text_styles": []}, "lc.names_in": names,
        "lc.by_hand_undo": lambda: undone.append(1), "lc.close_drawing": None},
        mine={"_mleader_styles": lambda: ["LC-AN4-TAG-DOT"] if len(undone) < presses else []})
    (passes if ok else fails)(verdict)


@pytest.mark.parametrize(("room", "ok"), [(10.5, True), (5.0, False)])
def test_g11_linetype(monkeypatch, tmp_path, room, ok):
    text = f'*CHWS,---- CHWS ----\nA,12,-1.5,["CHWS",STANDARD,S=2.5,R=0,X=0,Y=-1.25],-{room}\n'
    verdict = judge(monkeypatch, "G11", {
        "lc.fresh": "Drawing2.dwg", "lc.close_drawing": None, "autocad_drawing_setup": {"changed": []},
        "autocad_create_linetype": {"loaded": True, "file_text": text}, "autocad_batch_draw": {"handles": ["T"]},
        "autocad_get_entity": {"bounding_box": {"min": [0, 100], "max": [8.0, 102.5]}}, "autocad_create_layer": {"created": True},
        "autocad_draw_line": {"handle": "L"}, "lc.layer_property": "CHWS", "autocad_get_variable": {"value": 50}},
        ctx=lc.Context(folder=tmp_path))
    (passes if ok else fails)(verdict)


@pytest.mark.parametrize(("kept", "ok"), [("Continuous", True), ("HIDDEN", False)])
def test_ah18_hidden(monkeypatch, kept, ok):
    def view(**more):
        return {"views": [{"block": "B", "hidden_lines": 2}], "hidden_linetype": "HIDDEN"}

    lines = [[{"layer": "HIDDEN", "linetype": "ByLayer"}] * 2 + [{"layer": "0", "linetype": "ByLayer"}] * 4,
             [{"layer": "M-SHOP-HID", "linetype": "HIDDEN"}] * 2]
    verdict = judge(monkeypatch, "AH18", {
        "autocad_add_solid": {"handle": "S"}, "autocad_solid_boolean": {"operation": "subtract"}, "autocad_flatten_views": view,
        "autocad_set_layer_state": {"changed": True}, "lc.layer_property": seq(True, False, kept), "lc.by_hand_layer": None},
        mine={"_block_lines": turn(lines)})
    (passes if ok else fails)(verdict)


# --- sheets -----------------------------------------------------------------------------------------

A1 = "ISO_full_bleed_A1_(841.00_x_594.00_MM)"
A3 = "ISO_full_bleed_A3_(420.00_x_297.00_MM)"
MADE = {"autocad_create_layout": {"created": True, "made_by": "plugin"}, "lc.by_hand_variable": None}


@pytest.mark.parametrize(("sizes", "ok"), [("ISO A1, ISO A3, ANSI B", True), ("none", False)])
def test_d11_bad_size(monkeypatch, sizes, ok):
    verdict = judge(monkeypatch, "D11", {
        **MADE, "lc.page_setups": {"LC-D11": {"CanonicalMediaName": A3}},
        "autocad_page_setup": f"Error: No sheet size 'LC NO SUCH SIZE'. It has: {sizes}"},
        mine={"_media": [A1, A3, "ANSI_B_(17.00_x_11.00_Inches)"]})
    (passes if ok else fails)(verdict)


def turned(row, sign):
    """A viewport that reads as the row wants, the grid landing level (sign 1) or turned 46 degrees off (sign -1)."""
    def paper(sheet, handle, corners):
        x0, y0 = corners[0]
        lean = math.radians(sign * 23)
        flat = []
        for x, y in corners:
            dx, dy = x - x0, y - y0
            flat.append([150 + (dx * math.cos(-lean) - dy * math.sin(-lean)) / 100,
                         100 + (dx * math.sin(-lean) + dy * math.cos(-lean)) / 100])
        return {"paper": flat, "cannoscale": "1:50"}

    o = lc.origin(row)
    c, s = math.cos(math.radians(23)), math.sin(math.radians(23))
    middle = [o[0] + (6000 * c - 3000 * s) / 2, o[1] + (6000 * s + 3000 * c) / 2]
    port = {"handle": "V", "twist_degrees": 337.0, "paper_rect": [100, 60, 300, 240], "looking_at": middle}
    answers = {**MADE, "autocad_batch_draw": {"handles": ["P"]}, "autocad_set_ucs": {"ok": True},
               "autocad_add_viewport": port, "lc.read_props": {"TwistAngle": math.radians(337)}}
    return answers, {"_on_paper": paper}


@pytest.mark.parametrize("row", ["D15", "AF6"])
def test_the_twist_is_judged_by_where_the_grid_lands(monkeypatch, row):
    answers, mine = turned(row, 1)
    verdict = judge(monkeypatch, row, answers, mine)
    passes(verdict)
    assert verdict.called("autocad_set_ucs")[-1] == {"mode": "world"}
    answers, mine = turned(row, -1)
    fails(judge(monkeypatch, row, answers, mine))


def on_a_sheet(row, space="paper"):
    sheet = f"LC-{row}"
    status = {"active_drawing": {"active_space": space, "active_layout": sheet}}
    inside = {"active_drawing": {"active_space": space, "active_layout": sheet, "viewport_active": True}}
    return ({**MADE, "autocad_add_viewport": {"handle": "V"}, "lc.save_scratch": None,
             "autocad_status": seq(status, inside), "autocad_add_table": {"handle": "T"}, "lc.by_hand_into_viewport": None},
            {"_sheet_objects": [{"type": "AcDbTable", "handle": "T"}]})


@pytest.mark.parametrize("row", ["D33", "AF10"])
def test_status_and_table_on_a_sheet(monkeypatch, row):
    passes(judge(monkeypatch, row, *on_a_sheet(row)))
    fails(judge(monkeypatch, row, *on_a_sheet(row, space="model")))


@pytest.mark.parametrize(("style", "ok"), [("monochrome.ctb", True), ("", False)])
def test_af1_page_setup(monkeypatch, style, ok):
    page = {"ConfigName": "DWG To PDF.pc3", "CanonicalMediaName": A1, "PlotType": 5, "UseStandardScale": True,
            "StandardScale": 16, "StyleSheet": style}
    made = {"created": True, "made_by": "plugin", "sheet": {"paper": [841, 594], "frame": [20, 10, 831, 584]}}
    verdict = judge(monkeypatch, "AF1", {
        "autocad_create_layout": made, "lc.by_hand_variable": None, "autocad_get_variable": {"value": "LC-AF1"},
        "lc.page_setups": {"LC-AF1": page}, "lc.by_hand_undo": None, "lc.tabs": ["Layout1"]},
        mine={"_style_tables": ["monochrome.ctb"], "_sheet_objects": [], "_paper_limits": {"paper": [841, 594]}})
    (passes if ok else fails)(verdict)


def test_af1_without_the_style_table_is_not_run(monkeypatch):
    verdict = judge(monkeypatch, "AF1", {"lc.by_hand_variable": None}, mine={"_style_tables": ["TRG.ctb"]})
    assert verdict.refused and "monochrome.ctb" in verdict.evidence


@pytest.mark.parametrize(("moved", "ok"), [(0, True), (5, False)])
def test_af3_copy(monkeypatch, moved, ok):
    def found(shift):
        return [{"type": "AcDbBlockReference", "layer": "0", "handle": "B", "box": [220 + shift, 10, 400, 70]},
                {"type": "AcDbViewport", "layer": "0", "handle": "V", "box": [50, 95, 250, 245]}]

    page = {"CanonicalMediaName": A3}
    verdict = judge(monkeypatch, "AF3", {
        **MADE, "lc.by_hand_block": None, "autocad_insert_block": {"created": True}, "autocad_add_viewport": {"handle": "V"},
        "lc.read_props": {"CustomScale": 0.01}, "lc.page_setups": {"LC-AF3-FROM": page, "LC-AF3": page}},
        mine={"_sheet_objects": turn([found(0), found(moved)])})
    (passes if ok else fails)(verdict)


@pytest.mark.parametrize(("scale", "ok"), [("1:100", True), ("1:50", False)])
def test_af5_saved_view(monkeypatch, scale, ok):
    verdict = judge(monkeypatch, "AF5", {
        **MADE, "autocad_save_view": {"saved": True},
        "autocad_add_viewport": {"handle": "V", "made_by": "plugin", "paper_rect": [10, 10, 610, 510]},
        "lc.read_props": {"CustomScale": 0.01, "DisplayLocked": True, "Layer": "G-VPRT"}},
        mine={"_on_paper": {"paper": [[310, 260]], "cannoscale": scale}})
    (passes if ok else fails)(verdict)


@pytest.mark.parametrize(("left", "ok"), [(1, True), (2, False)])
def test_af7_clip_and_undo(monkeypatch, left, ok):
    outline = {"type": "AcDbPolyline", "layer": "0", "handle": "L", "box": [50, 50, 250, 200]}
    port = {"type": "AcDbViewport", "layer": "LC-AF7-VP", "handle": "V", "box": [50, 50, 250, 200]}
    edge = {**outline, "layer": "LC-AF7-VP", "handle": "E"}
    states = [[outline], [outline, port], [outline] * left, [outline, edge, port], [outline]]
    verdict = judge(monkeypatch, "AF7", {
        **MADE, "autocad_batch_draw": {"handles": ["L"]}, "autocad_add_viewport": {"handle": "V", "clipped": True},
        "lc.read_props": {"Clipped": True}, "lc.by_hand_undo": None}, mine={"_sheet_objects": turn(states)})
    (passes if ok else fails)(verdict)


@pytest.mark.parametrize(("rotation", "ok"), [(0, True), (1, False)])
def test_bl4_media(monkeypatch, rotation, ok):
    pages = [{"BL-4": {"CanonicalMediaName": m, "PlotRotation": rotation}} for m in (A1, A3, A1)]
    verdict = judge(monkeypatch, "BL4", {**MADE, "lc.page_setups": seq(*pages), "autocad_page_setup": {"count": 1}})
    (passes if ok else fails)(verdict)


# --- publishing ---------------------------------------------------------------------------------------


def publishing(pages, tmp_path):
    def publish(path, **_):
        with open(path, "wb") as pdf:
            pdf.write(b"<< /Type /Pages >>" + b"<< /Type /Page >>" * len(pages))
        return {"published": True, "pages": [{"drawing": str(tmp_path / f"{d}.dwg"), "layout": s} for d, s in pages]}

    names = iter(["one.dwg", "two.dwg", "three.dwg"])
    return {**MADE, "lc.fresh": lambda name, check=True: next(names), "lc.by_hand_text": "T", "lc.save_active": None,
            "lc.settle": None, "lc.close_drawing": None, "lc.activate": None, "lc.file_stamp": (100, 1.0),
            "lc.open_drawing": "C.dwg", "autocad_publish_pdf": publish}


def publish_case(monkeypatch, tmp_path, row, pages):
    answers = publishing(pages, tmp_path)

    async def nothing():  # lc.recheck is not one of the helpers the fakes know
        return {}

    monkeypatch.setattr(lc, "recheck", nothing)
    return judge(monkeypatch, row, answers, mine={"_drop_sheets": None}, ctx=lc.Context(folder=tmp_path))


@pytest.mark.parametrize(("row", "right"), [
    ("AF12", [("M-1", "S1"), ("M-2", "S1"), ("M-2", "S2"), ("M-10", "S1")]),
    ("AF15", [("C", "S1"), ("C", "S2"), ("A", "S1")]),
])
def test_publish_order(monkeypatch, tmp_path, row, right):
    passes(publish_case(monkeypatch, tmp_path, row, right))
    monkeypatch.undo()  # the fakes are put back before the second recording goes in
    fails(publish_case(monkeypatch, tmp_path, row, right[::-1]))


def test_every_row_has_a_test_and_no_row_is_left_in_an_old_list():
    runner = load("live_check")
    assert not set(BY_ROW) & set(runner.BY_EYE)
    assert set(BY_ROW) <= {check.row for check in runner.CHECKS}
    assert types.MappingProxyType(checks.BY_EYE) == {}
