"""The live checks of the open issues judge a right answer as right and a wrong one as wrong, without AutoCAD.

For each row: a recording it passes, and at least one that it fails. The recordings
are written from the tools' own answer shapes; none of them was taken from a real AutoCAD.
"""

from __future__ import annotations

import asyncio
import math
import struct
import types
import zlib
from pathlib import Path

import pytest
from live_fakes import Raw, load, play, seq

checks = load("live_check_open_issues")
runner = load("live_check")
lc = load("live_common")

BY_ROW = {check.row: check for check in checks.CHECKS}
PNG = types.SimpleNamespace(data=b"\x89PNG\r\n\x1a\n" + b"0" * 30)

HIS_WORK = ("Error: Heron's last change is not the newest one: the drawing changed after it (your own work, or another "
            "program), so undoing it could take your work with it. Nothing was changed.")
FACTS = {"Layers": 3, "CLAYER": "0", "UNDOMARKS": 0}


def ctx_with(**padlocks) -> lc.Context:
    return lc.Context(version="27.0", padlocks={"changes": True, "admin": True, "publish": True, "ask_to_keep": False,
                                                "erase_question": False, "plugin": "1.9.2", **padlocks})


def shots(**info):
    return Raw([PNG, lc.json.dumps(info)])


# --- CK ----------------------------------------------------------------------------------------

CK23 = {
    "lc.in_front": None,
    "lc.objects": 7,
    "lc.drawing_facts": FACTS,
    "autocad_draw_circle": seq({"handle": "C1"}, {"handle": "C2"}),
    "autocad_undo_last": seq({"undone": "Draw Circle", "removed": ["C1"]}, HIS_WORK, HIS_WORK),
    "lc.exists": lambda handle: handle == "C2",
    "lc.by_hand_layer": None,
    "lc.has_layer": True,
}
CK18 = {
    "lc.in_front": None,
    "lc.drawing_facts": FACTS,
    "autocad_draw_circle": seq({"handle": "C1"}, {"handle": "C2"}),
    "autocad_create_layer": {"name": "LC-CK18-HERON", "created": True},
    "autocad_undo_last": {"undone": "x"},
    "lc.exists": False,
    "lc.has_layer": False,
    "autocad_preview": shots(size="640 x 480"),
}

# --- helpers for the recordings below -----------------------------------------------------------


def png(*rows):
    """A real little PNG of grey pixels, one row of bytes after another."""
    def part(kind, content):
        return struct.pack(">I", len(content)) + kind + content + struct.pack(">I", zlib.crc32(kind + content))

    head = struct.pack(">IIBBBBB", len(rows[0]), len(rows), 8, 0, 0, 0, 0)
    pixels = zlib.compress(b"".join(b"\0" + bytes(row) for row in rows))
    return types.SimpleNamespace(data=b"\x89PNG\r\n\x1a\n" + part(b"IHDR", head) + part(b"IDAT", pixels) + part(b"IEND", b""))


BLANK, DRAWN = png([255] * 8, [255] * 8), png([255] * 8, [255, 0] * 4)


def at(row, x, y, z=0.0):
    return checks._at(lc.origin(row), x, y, z)


def line(first, **answer):
    """A change job's whole answer: its plain first line, then the JSON."""
    return f"{first}\n\n{lc.json.dumps(answer)}"


def counted(erased=0, modified=0, added=0):
    return {"added": added, "modified": modified, "erased": erased}


def handles(*names):
    return lambda operations, **_: {"created": len(operations), "handles": list(names[:len(operations)])}


def with_(recording, **changed):
    """A nested answer with some of it changed."""
    return {**recording, **changed}


QUIET = {"lc.in_front": None, "lc.by_hand_variable": 0, "lc.by_hand_undo": None}
SHEET = {"autocad_create_layout": {"created": True, "tab_order": 2}, **QUIET}

# --- BQ -----------------------------------------------------------------------------------------

ONE_VIEWPORT = line("DONE - 1 object erased. Erased: 1 viewport.", deleted=1, heron_changes=counted(erased=1),
                    heron_objects=[{"what": "erased", "type": "viewport", "count": 1}])
WITH_ITS_OUTLINE = line("DONE - 2 objects erased. Erased: 1 viewport, 1 polyline. The tool's own number is 1 (deleted).", deleted=1,
                        heron_changes=counted(erased=2),
                        heron_objects=[{"what": "erased", "type": "viewport", "count": 1}, {"what": "erased", "type": "polyline", "count": 1}])
BQ3 = {**SHEET, "autocad_add_viewport": seq({"handle": "V1"}, {"handle": "V2"}),
       "autocad_delete_entities": seq(ONE_VIEWPORT, WITH_ITS_OUTLINE), "lc.exists": False}

PDF_ROWS = [{"what": "modified", "type": "viewport", "count": 3, "during": "publish"}]
PDF_LINE = f"DONE - the PDF is written. 3 objects changed meanwhile. Changed: 3 viewports. {checks.answers.ASKS_NO_EDIT}"


def pdf(first=PDF_LINE, rows=PDF_ROWS, changes=None, **answer):
    return line(first, **{"published": True, "count": 3, "heron_changes": changes or counted(modified=3), "heron_objects": rows, **answer})


BQ4 = {**SHEET, "lc.other_drawing": Path("scratch") / "lc-bq4.dwg", "autocad_batch_draw": handles("R1"),
       "autocad_add_viewport": {"handle": "V1"}, "lc.save_active": None, "autocad_publish_pdf": pdf(),
       "lc.file_stamp": (4000, 1), "lc.close_drawing": None}


def moved(first="DONE - 3 objects changed. Changed: 1 table, 2 blocks. The tool's own number is 1 (moved).", modified=3, rows=None, **answer):
    rows = rows or [{"what": "modified", "type": "table", "count": 1}, {"what": "modified", "type": "block", "count": 2}]
    return line(first, **{"moved": 1, "heron_changes": counted(modified=modified), "heron_objects": rows, **answer})


BQ5 = {**QUIET, "autocad_add_table": {"handle": "T1"}, "autocad_batch_draw": handles("A", "B", "C"), "autocad_move_entities": moved()}

LISP_CAME = ("Heron cannot undo that: its last change was 'Draw Line' (10:15:02); an AutoLISP call came after it (10:15:04), "
             "and Heron cannot tell that it wrote nothing.")
BQ6 = {**QUIET, "autocad_draw_line": {"handle": "L1"}, "autocad_run_lisp": {"result": "0", "timed_out": False},
       "autocad_undo_last": f"Error: {LISP_CAME} Look at the drawing. Nothing was changed.", "lc.exists": True,
       "autocad_activity": {"jobs": [], "undo_last": {"possible": False, "what": "Draw Line", "why": LISP_CAME}}}

HAND = checks.answers.BY_HAND


def lisp_error(first=f"OUTCOME UNKNOWN - AutoCAD reported a LISP error. {HAND}", note=f"It stopped there. {HAND}"):
    return line(first, result=None, timed_out=False, lisp_error="bad argument type", note=note)


BQ7 = {**QUIET, "lc.objects": seq(10, 11, 11, 11, 10, 10), "autocad_run_lisp": lisp_error()}

# --- BR -----------------------------------------------------------------------------------------

A1 = {"min": [0, 0], "max": [841, 594], "width": 841.0, "height": 594.0}


def shot(pixels, **info):
    return shots(size=f"{pixels[0]} x {pixels[1]}", pixels=list(pixels), **{"plot_seconds": [0.5], **info})


BR_SHEET = {**SHEET, "autocad_add_solid": {"handle": "S1"}, "autocad_add_viewport": {"handle": "V1"},
            "autocad_batch_draw": lambda operations, **_: {"created": len(operations), "handles": ["X"] * len(operations)},
            "autocad_set_3d_view": {"direction": "sw_iso"}}


def br1(*sheets_, window=(700, 990)):
    found = [shot(pixels, plotted=A1) for pixels in sheets_]
    return {**BR_SHEET, "autocad_preview": seq(*found, shot(window, plotted={"width": 170.0, "height": 530.0}))}


BR1 = br1((1200, 848), (1400, 990), (1600, 1131), window=(350, 990))
BR2 = {**BR_SHEET, "autocad_get_variable": {"value": [1800.0, 900.0]}, "autocad_preview": shot((1000, 707))}
OFF = lc.json.dumps({"size": "800 x 430", "window_warning": "The window is off the sheet."})
BR4 = {**BR_SHEET, "autocad_preview": Raw([BLANK, OFF])}
BR8 = {**BR_SHEET, "autocad_preview": seq(shot((1200, 848)), Raw([PNG, PNG, lc.json.dumps({"plot_seconds": [1.0, 1.5]})]), shot((800, 600)))}

def cut_close_ups(off=0, plots=(2.7, 2.7), close_ups=4):
    """The preview BR9 asks for: its frame and two lines, drawn as pixels, ``off`` pixels to the right of their place."""
    import numpy as np

    from autocad_mcp.acad import pictures

    def part(low, high, x, y):
        size = (682, 512)
        each = pictures.density((low, high), size)
        left, top = (size[0] - (high[0] - low[0]) * each) / 2, (size[1] - (high[1] - low[1]) * each) / 2
        paper = np.full((size[1], size[0], 3), 255, dtype=np.uint8)
        for at in (x, x + 399, x + 800):
            if low[0] < at < high[0]:
                paper[:, int(left + (at - low[0]) * each) + off] = 0
        for at in (y, y + 450, y + 600):
            if low[1] < at < high[1]:
                paper[int(top + (high[1] - at) * each)] = 0
        return types.SimpleNamespace(data=pictures.write(paper))

    def preview(corner1, corner2, **_):
        x, y = corner1
        corners = [((x + a, y + b), (x + a + 440, y + b + 330)) for b in (285, -15) for a in (-20, 380)][:close_ups]
        detail = [{"picture": n, "corner1": list(low), "corner2": list(high)} for n, (low, high) in enumerate(corners, start=2)]
        info = lc.json.dumps({"plot_seconds": list(plots), "detail": detail})
        return Raw([PNG, *(part(low, high, x, y) for low, high in corners), info])

    return preview


BR9 = {**BR_SHEET, "autocad_preview": cut_close_ups()}

# --- BT -----------------------------------------------------------------------------------------

SETUP = {"ConfigName": "DWG To PDF.pc3", "CanonicalMediaName": "ISO_full_bleed_A1", "StyleSheet": "acad.ctb", "PlotType": 4, "CenterPlot": True,
         "UseStandardScale": True, "StandardScale": 16, "PlotRotation": 0, "CustomScale": [1.0, 1.0], "Window": [[0.0, 0.0], [841.0, 594.0]]}
EXTENTS = {**SETUP, "PlotType": 1}


def setups(**changed):
    return {"BT-01": {**SETUP, **changed}}


NO_CTB = "Error: AutoCAD has no plot style 'none.ctb'. The page setup of BT-01 was put back as it was. Nothing was changed."
BT1 = {**SHEET, "autocad_page_setup": {"changed": ["BT-01"]}, "lc.page_setups": setups()}
BT2 = {**SHEET, "autocad_page_setup": seq({"changed": ["BT-01"]}, NO_CTB), "lc.page_setups": setups(), "lc.saved_page_setups": ["Setup1"]}
COPIES = ["BT-02", "BT-03", "BT-04"]
BT3 = {**QUIET, "autocad_page_setup": {"changed": ["BT-01"]},
       "autocad_create_layout": seq({"created": True, "tab_order": 2}, *({"created": True, "tab_order": n} for n in (3, 4, 5))),
       "lc.tabs": seq(["Layout1", "BT-01"], ["Layout1", "BT-01", *COPIES]),
       "lc.page_setups": {name: EXTENTS for name in ("BT-01", *COPIES)}}
PLACED = ["Layout1", "BT-01", "BT-01A", "BT-02"]
BT4 = {**SHEET, "lc.tabs": seq(["Layout1", "BT-01", "BT-02"], PLACED, ["BT-00", *PLACED], PLACED)}

VP = {"Width": 200.0, "Height": 160.0, "CustomScale": 0.02, "TwistAngle": 0.0, "DisplayLocked": True}
CORNER = at("BT5", 0, 0)[:2]
OTHER = [CORNER[0] + 20000, CORNER[1] + 9000]
WINDOW = [OTHER[0] - 5000, OTHER[1] - 4000, OTHER[0] + 5000, OTHER[1] + 4000]
BT_VP = {**SHEET, "autocad_batch_draw": handles("P1", "P2"), "autocad_add_viewport": {"handle": "V1"}}
BT5 = {**BT_VP, "autocad_change_viewport": seq({"looking_at": CORNER}, {"looking_at": OTHER, "model_window": WINDOW}), "lc.read_props": VP}

MIDDLE = [CORNER[0] + 2000, CORNER[1] + 1500]
ROOM = [CORNER[0] - 500, CORNER[1] - 100, CORNER[0] + 4500, CORNER[1] + 3100]
FIT = {"scale": "1:25", "scale_ratio": 0.04, "annotation_scale": "1:25", "model_window": ROOM, "looking_at": MIDDLE}
AT_20, AT_25 = {**VP, "CustomScale": 0.05}, {**VP, "CustomScale": 0.04}
TURNED = {**AT_25, "TwistAngle": math.radians(30)}


def bt6(first=AT_20, fitted=AT_25, turned=TURNED, last={**AT_25, "DisplayLocked": False}, undone=TURNED, answers=None):  # noqa: B006 - never written to
    said = answers or [{"annotation_scale": "1:20"}, FIT, {"looking_at": MIDDLE}, {}]
    return {**BT_VP, "autocad_change_viewport": seq(*said), "lc.read_props": seq(first, fitted, turned, last, undone)}


BT8_SAID = [
    "Error: V0 on sheet 'BT-01' is the sheet's own main viewport. Nothing was changed.",
    "Error: L1 is a line, not a viewport on a sheet. Nothing was changed.",
    "Error: V1 on sheet 'BT-01' is clipped to the outline 2A. Nothing was changed.",
    "Error: V2 on sheet 'BT-01' shows a 3D view, not a plan. Nothing was changed.",
]
BT8 = {**SHEET, "autocad_batch_draw": handles("L1"), "autocad_add_viewport": seq({"handle": "V1"}, {"handle": "V2"}), "lc.by_hand_look": None,
       "lc.main_viewport": "V0", "autocad_change_viewport": seq(*BT8_SAID, {"scale": "1:20"}), "lc.read_props": seq(VP, VP, VP, VP, AT_20)}

# --- BV -----------------------------------------------------------------------------------------

DYNAMIC = [{"name": "Origin", "value": [0, 0], "allowed": [], "read_only": True},
           {"name": "Visibility", "value": "Open", "allowed": ["Open", "Closed"], "read_only": False}]
THREE = [{"block_name": "Door - Metric"}, {"block_name": "Door - Metric"}, {"block_name": "Door - Metric", "stored_name": "*U12"}]


def bv1(total=3, listed=3, short=3, rows=THREE):
    return {**QUIET, "lc.dynamic_block_files": ["Sample/Metric.dwg"], "autocad_import_from_drawing": {"imported": ["Door - Metric"]},
            "autocad_insert_block": {"handle": "B1"}, "autocad_get_dynamic_properties": {"properties": DYNAMIC},
            "autocad_set_dynamic_properties": {"changed": {"Visibility": "Closed"}}, "autocad_count_blocks": {"total": total},
            "autocad_list_entities": seq({"total_matching": listed, "entities": rows}, {"total_matching": short})}


def leaders(first=None, second=None, third=None):
    start = [at("BV3", 0, 0), at("BV3", 500, 400), at("BV3", 900, 400)]
    found = {
        "E1": {"arrow_point": start[0], "vertices": start, "attached_text": {"text": "LC DUCT 500x300"}, **(first or {})},
        "E2": {"attached_text": None, "attached_text_note": "Nothing is attached to this leader now.", **(second or {})},
        "E3": {"attached_text": None, "attached_text_unread": "erased", **(third or {})},
    }
    return {**QUIET, "lc.by_hand_leader": seq({"leader": "E1", "text": "T1"}, {"leader": "E2", "text": None}, {"leader": "E3", "text": "T3"}),
            "lc.by_hand_erase": None, "autocad_get_entity": lambda handle: found[handle]}


TIPS = [at("BV4", 0, 0), at("BV4", 0, 800)]
BV4 = {**QUIET, "autocad_add_multileader": {"handle": "M1"}, "autocad_get_entity": {"arrow_points": TIPS, "text": "LC AHU-01"}}

BIGGER = "AutoCAD's own stored extents are bigger than the objects."


def bv7(low=(-100, -100, 0), high=(100, 100, 0), note=BIGGER, after=None):
    box = {"min": list(low), "max": list(high)}
    return {**QUIET, "lc.new_drawing": "Drawing9.dwg", "lc.close_drawing": None, "autocad_draw_circle": seq({"handle": "C1"}, {"handle": "C2"}),
            "autocad_zoom": {}, "lc.by_hand_erase": None, "autocad_get_extents": seq({**box, "note": note}, {**box, **({"note": after} if after else {})})}


# --- BW -----------------------------------------------------------------------------------------


def sun(*angles, said=None):
    listed = [{"sun": {"azimuth": a, "altitude": b}, "lights": []} for a, b in angles]
    return {**QUIET, "autocad_set_sun": seq(*(said or [{"sun": row["sun"]} for row in listed])), "autocad_list_lights": seq(*listed)}


SUN = ((132.4, 55.2), (-101.0, 22.5), (-95.0, 26.0))


def lamps(*rows):
    """autocad_list_lights, one answer after another: each is the lights of that moment."""
    return seq(*({"lights": list(row) if isinstance(row, (list, tuple)) else [row]} for row in rows))


DISTANT = {"handle": "D1", "direction": [0.447214, 0.0, -0.894427], "shadows": False, "intensity": 30000.0, "kelvin": 3000.0}
SPOT = {"handle": "S1", "target": at("BW2", 1000, 3000, 0)}
POINT = {"handle": "P1"}


def bw2(distant=DISTANT, spot=SPOT, point=POINT):
    return {**QUIET, "autocad_add_light": seq({"handle": "D1"}, {"handle": "S1"}, {"handle": "P1"}),
            "autocad_list_lights": {"lights": [distant, spot, point]}}


def change(**rows):
    return {"before_after": [{"handle": "D1", "property": name, "from": was, "to": now} for name, (was, now) in rows.items()]}


BRIGHT = {**DISTANT, "intensity": 45000.0}
DOWN = {**BRIGHT, "direction": [0.0, 0.0, -1.0], "kelvin": 4000.0, "shadows": True}
BY_45000 = change(intensity=(30000.0, 45000.0))
SECOND = change(direction=(DISTANT["direction"], [0, 0, -1]), kelvin=(3000, 4000), shadows=(False, True))


def bw3(*rows, said=(BY_45000, BY_45000, SECOND)):
    return {**QUIET, "autocad_add_light": {"handle": "D1"}, "autocad_change_light": seq(*said),
            "autocad_list_lights": lamps(*(rows or (DISTANT, BRIGHT, DISTANT, DOWN, BRIGHT)))}


BW4_ROWS = [
    {"handle": "S1", "position": at("BW4", 500, 500, 3000), "target": at("BW4", 1000, 0, 0)},
    {"handle": "S1", "position": at("BW4", 500, 500, 3000), "target": at("BW4", 2000, 0, 0)},
    {"handle": "S1", "position": at("BW4", 500, 500, 3000), "target": at("BW4", 500, 500, 2999)},
    {"handle": "S1", "filter_rgb": [255, 0, 0]},
    {"handle": "S1", "filter_rgb": [255, 0, 0], "kelvin": 4000.0},
    {"handle": "S1", "filter_rgb": [255, 255, 255], "kelvin": 3000.0},
]


def bw4(which=None, row=None, warning="It still has a filter colour."):
    rows = [row if n == which else each for n, each in enumerate(BW4_ROWS)]
    return {**QUIET, "autocad_add_light": {"handle": "S1"}, "autocad_list_lights": lamps(*rows),
            "autocad_change_light": seq({}, {}, {}, {}, {"warning": warning}, {})}


BW6_SAID = ["Error: a point light has no target. Nothing was changed.", "Error: a distant light needs a target too. Nothing was changed.",
            "Error: lux is for a distant light only. Nothing was changed.", "Error: there is no light NO-SUCH-LIGHT. Nothing was changed."]


def bw6(*said, after=DISTANT):
    lights = [{"handle": "P1"}, DISTANT, {"handle": "S1"}]
    return {**QUIET, "autocad_add_light": seq({"handle": "P1"}, {"handle": "D1"}, {"handle": "S1"}), "autocad_change_light": seq(*(said or BW6_SAID)),
            "autocad_list_lights": lamps(lights, lights, lights, [lights[0], after, lights[2]], [lights[0], after, lights[2]], [lights[0], after, lights[2]])}


QUALITY = [
    {"render_by": "levels", "levels": 10, "minutes": 1, "light_accuracy": "advanced"},
    {"render_by": "levels", "levels": 20, "minutes": 1, "light_accuracy": "advanced"},
    {"render_by": "time", "levels": 20, "minutes": 2, "light_accuracy": "advanced"},
    {"render_by": "levels", "levels": 1, "minutes": 2, "light_accuracy": "simplified"},
]
# RENDERTARGET, RENDERLEVEL, RENDERTIME, RENDERLIGHTCALC: before, after each call, then the first and third after Ctrl+Z.
SETTINGS = [0, 5, 1, 1, 0, 10, 1, 2, 0, 20, 1, 2, 1, 20, 2, 2, 0, 1, 2, 0, 1, 2]


def bw7(settings=SETTINGS, said=QUALITY):
    return {**QUIET, "autocad_get_variable": seq(*({"value": value} for value in settings)), "autocad_set_render_quality": seq(*said)}


# --- CI, CJ, CL, T -------------------------------------------------------------------------------


def ci1(z=0.0, dx=0.0, left=("3P", "UP"), climbed=700.0, attribute=0.0):
    """The drawing before and after: the real run is the second autocad_tidy_entities."""
    state = {"runs": 0}

    def tidy(**_):
        state["runs"] += 1
        return {"not_flattened": {"count": len(left), "first": [{"handle": h, "type": "x", "reason": "it climbs"} for h in left]}}

    def high(was, now=None):
        return was if state["runs"] < 2 else (z if now is None else now)

    def place(x, y, was):
        return at("CI1", x + (dx if state["runs"] >= 2 else 0.0), y, high(was))

    def start(**_):
        state["runs"] = 0
        return {"created": 5, "handles": ["LN", "CR", "TX", "UP", "SM"]}

    entities = {
        "LN": lambda: {"start": place(0, 0, 500.0), "end": place(1000, 0, 900.0)},
        "CR": lambda: {"center": place(0, 500, 300.0)},
        "BL": lambda: {"insertion_point": place(2000, 0, 300.0)},
        "3P": lambda: {"vertices": [at("CI1", 0, 2000, 0), at("CI1", 900, 2100, climbed)]},
        "UP": lambda: {"start": at("CI1", 0, 1500, 0), "end": at("CI1", 0, 1500, 800)},
    }
    return {**QUIET, "autocad_batch_draw": start, "autocad_make_block": {}, "autocad_insert_block": {"handle": "BL"},
            "autocad_draw_3d_path": {"handle": "3P"}, "autocad_get_entity": lambda handle: entities[handle](),
            "lc.read_props": lambda handle, names: {"InsertionPoint": place(-150, 1000, 300.0), "TextAlignmentPoint": place(0, 1000, 300.0)},
            "lc.by_hand_attribute": lambda handle, values: {"InsertionPoint": at("CI1", 2000, 0, high(300.0, attribute))},
            "autocad_tidy_entities": tidy}


def ci5(z=3000.0, broken=1, gap=(400, 600), reason="it is on the locked layer 'LC-CI5-LOCKED'", locked=1000.0, frame=1000.0):
    pieces = {"PI": {"start": at("CI5", 0, 0, 3000), "end": at("CI5", gap[0], 0, z)}, "NW": {"start": at("CI5", gap[1], 0, z), "end": at("CI5", 1000, 0, 3000)}}
    lengths = {"LK": locked, "FR": frame}
    return {**SHEET, "autocad_batch_draw": seq({"created": 3, "handles": ["PI", "LK", "VA"]}, {"created": 1, "handles": ["FR"]}),
            "autocad_make_block": {}, "autocad_insert_block": {"handle": "BL"}, "autocad_set_layer_state": {},
            "autocad_break_at_blocks": {"broken": broken, "new_handles": ["NW"], "skipped": [{"handle": "LK", "reason": reason}]},
            "autocad_get_entity": lambda handle: pieces[handle], "lc.read_props": lambda handle, names: {"Length": lengths[handle]}}


RED, NEW_RED = "{\\C1;LCFCU-01}", "{\\C1;LCAHU-07}"


def ci7(label=NEW_RED, dimension=NEW_RED, cells=(RED, NEW_RED), attribute=NEW_RED):
    return {**QUIET, "autocad_add_multileader": {"handle": "ML"}, "autocad_add_table": {"handle": "TB"}, "autocad_batch_draw": handles("DM", "SM"),
            "autocad_make_block": {}, "autocad_insert_block": {"handle": "BL"},
            "lc.by_hand_attribute": seq({"TextString": RED}, {"TextString": RED}, {"TextString": attribute}),
            "lc.read_props": seq({"TextString": RED}, {"TextOverride": RED}, {"TextString": label}, {"TextOverride": dimension}),
            "lc.table_cell": seq(*cells), "autocad_find_replace_text": {"replaced": 4}}


FOR_THE_ATTRIBUTE = "Error: Nothing was deleted: 1 attributes of blocks are on LC-CJ3-DUCT."


def cj3(first=FOR_THE_ATTRIBUTE, second=None, layers=(True, False), there=(True, False)):
    return {**QUIET, "autocad_batch_draw": handles("SM"), "autocad_make_block": {}, "autocad_create_layer": {"created": True},
            "autocad_insert_block": seq({"handle": "B1"}, {"handle": "B2"}), "lc.by_hand_attribute": {"Layer": "x"},
            "autocad_delete_layer": seq(first, second or {"deleted": True}), "lc.has_layer": seq(*layers), "lc.exists": seq(*there)}


CJ14 = {**QUIET, "autocad_batch_draw": handles(*(f"D{n}" for n in range(50))), "autocad_delete_layer": {"deleted": True, "entities_deleted": 50},
        "lc.has_layer": False, "lc.exists": False}
CL3 = {**QUIET, "autocad_batch_draw": handles("T1"), "lc.by_hand_line": "L1", "autocad_find_text": {"total_matching": 1}, "lc.exists": False}
CL6 = {**QUIET, "lc.new_drawing": "Drawing9.dwg", "lc.close_drawing": None, "autocad_batch_draw": {"created": 1000}, "autocad_find_text": {"total_matching": 0}}
T7 = {**QUIET, "autocad_batch_draw": handles("T1", "T2"), "lc.by_hand_line": "L1", "autocad_align_text": {"moved": 0}, "lc.exists": False}

# row -> (the recording it passes, [(what is wrong, the answers that differ)])
ROWS = {
    "CK23": (CK23, [
        ("the first undo is refused", {"autocad_undo_last": HIS_WORK}),
        ("the circle stays", {"lc.exists": True}),
        ("something else went too", {"lc.objects": seq(7, 6)}),
        ("the layer was undone", {"lc.has_layer": False}),
        ("the circle under the layer was undone", {"lc.exists": False}),
        ("the second undo is allowed", {"autocad_undo_last": {"undone": "Draw Circle"}}),
    ]),
    "CK18": (CK18, [
        ("a refusal", {"autocad_undo_last": HIS_WORK}),
        ("the circle stays", {"lc.exists": True}),
        ("the layer stays", {"lc.has_layer": True}),
        ("refused after the preview", {"autocad_undo_last": seq({"undone": "a"}, {"undone": "b"}, HIS_WORK)}),
    ]),
    "BQ3": (BQ3, [
        ("the count says two, the line names none", {"autocad_delete_entities": seq(ONE_VIEWPORT, line(
            "DONE - 2 objects erased.", deleted=1, heron_changes=counted(erased=2)))}),
        ("one of two is named", {"autocad_delete_entities": seq(ONE_VIEWPORT, line(
            "DONE - 2 objects erased. Erased: 1 viewport.", deleted=1, heron_changes=counted(erased=2),
            heron_objects=[{"what": "erased", "type": "viewport", "count": 1}]))}),
        ("two were deleted", {"autocad_delete_entities": line("DONE", deleted=2, heron_changes=counted())}),
        ("the viewport stays", {"lc.exists": True}),
        ("refused", {"autocad_delete_entities": "Error: The viewport is locked."}),
    ]),
    "BQ4": (BQ4, [
        ("the line does not say it asks for no edit", {"autocad_publish_pdf": pdf("DONE - 3 objects changed. Changed: 3 viewports.")}),
        ("a type is missing", {"autocad_publish_pdf": pdf(changes=counted(modified=5))}),
        ("one sheet is missing", {"autocad_publish_pdf": pdf(count=2)}),
        ("there is no file", {"lc.file_stamp": None}),
    ]),
    "BQ5": (BQ5, [
        ("the table is not named", {"autocad_move_entities": moved("DONE - 3 objects changed. Changed: 3 blocks. The tool's own number is 1 (moved).")}),
        ("the tool's own number is missing", {"autocad_move_entities": moved("DONE - 3 objects changed. Changed: 1 table, 2 blocks.")}),
        ("more counted than named", {"autocad_move_entities": moved(modified=4)}),
        ("two moved", {"autocad_move_entities": moved(moved=2)}),
    ]),
    "BQ6": (BQ6, [
        ("it was undone", {"autocad_undo_last": {"undone": "Draw Line"}}),
        ("another reason", {"autocad_undo_last": HIS_WORK}),
        ("one time only", {"autocad_undo_last": "Error: an AutoLISP call came after it (10:15:04)."}),
        ("the line is gone", {"lc.exists": False}),
        ("two reasons", {"autocad_activity": {"undo_last": {"possible": False, "why": "the drawing was closed since"}}}),
        ("the list says it is possible", {"autocad_activity": {"undo_last": {"possible": True}}}),
    ]),
    "BQ7": (BQ7, [
        ("it says done", {"autocad_run_lisp": lisp_error(first="DONE - 1 object added.")}),
        ("another instruction in the note", {"autocad_run_lisp": lisp_error(note="Press Ctrl+Z once.")}),
        ("two objects were drawn", {"lc.objects": seq(10, 12)}),
        ("the line never goes", {"lc.objects": seq(10, *[11] * 20)}),
        ("too much went", {"lc.objects": seq(10, 11, 11, 9, 9)}),
    ]),
    "BR1": (BR1, [
        ("an upright picture of the sheet", br1((848, 1200), (1400, 990), (1600, 1131), window=(350, 990))),
        ("narrower than asked", br1((900, 636), (1400, 990), (1600, 1131), window=(350, 990))),
        ("a wide blank band", br1((1200, 1190), (1400, 990), (1600, 1131), window=(350, 990))),
        ("the window on a landscape picture", br1((1200, 848), (1400, 990), (1600, 1131), window=(990, 700))),
        ("the window small in its picture", br1((1200, 848), (1400, 990), (1600, 1131), window=(200, 990))),
        ("the plotted area is not said", {"autocad_preview": shot((1200, 848))}),
    ]),
    "BR2": (BR2, [
        ("an upright picture", {"autocad_preview": shot((707, 1000))}),
        ("narrower than asked", {"autocad_preview": shot((800, 600))}),
    ]),
    "BR4": (BR4, [
        ("no warning", {"autocad_preview": Raw([BLANK, "{}"])}),
        ("something is in the picture", {"autocad_preview": Raw([DRAWN, OFF])}),
    ]),
    "BR8": (BR8, [
        ("no plot_seconds", {"autocad_preview": shot((1200, 848), plot_seconds=None)}),
        ("one time for two pictures", {"autocad_preview": seq(shot((1200, 848)), Raw([PNG, PNG, lc.json.dumps({"plot_seconds": [1.0]})]))}),
        ("no picture", {"autocad_preview": "Error: AutoCAD could not plot."}),
    ]),
    "BR9": (BR9, [
        ("the lines three pixels off", {"autocad_preview": cut_close_ups(off=3)}),
        ("each close-up plotted by itself", {"autocad_preview": cut_close_ups(plots=(2.7,) * 5)}),
        ("a close-up is missing", {"autocad_preview": cut_close_ups(close_ups=3)}),
        ("a close-up is not a picture", {"autocad_preview": Raw([PNG] * 5 + [lc.json.dumps({"plot_seconds": [1, 1], "detail": [
            {"corner1": [0, 0], "corner2": [440, 330]}] * 4})])}),
    ]),
    "BT1": (BT1, [
        ("SafeArray", {"autocad_page_setup": "Error: SafeArray of rank 0."}),
        ("still extents", {"lc.page_setups": setups(PlotType=1)}),
        ("fit to paper", {"lc.page_setups": setups(StandardScale=0)}),
        ("half size", {"lc.page_setups": setups(UseStandardScale=False, CustomScale=[1.0, 2.0])}),
        ("not centred", {"lc.page_setups": setups(CenterPlot=False)}),
        ("another plotter", {"lc.page_setups": setups(ConfigName="None")}),
    ]),
    "BT2": (BT2, [
        ("it was allowed", {"autocad_page_setup": {"changed": ["BT-01"]}}),
        ("another reason", {"autocad_page_setup": seq({}, "Error: AutoCAD is busy.")}),
        ("the paper changed", {"lc.page_setups": seq(setups(), setups(CanonicalMediaName="ISO_full_bleed_A3"))}),
        ("it does not say it was put back", {"autocad_page_setup": seq({}, "Error: AutoCAD has no plot style 'none.ctb'.")}),
        ("the temporary setup is left", {"lc.saved_page_setups": ["Setup1", "HERON_PAGE_RESTORE"]}),
    ]),
    "BT3": (BT3, [
        ("a copy fits the paper", {"lc.page_setups": {**{name: EXTENTS for name in ("BT-01", *COPIES)}, "BT-03": {**EXTENTS, "StandardScale": 0}}}),
        ("a copy lost its ctb", {"lc.page_setups": {**{name: EXTENTS for name in ("BT-01", *COPIES)}, "BT-04": {**EXTENTS, "StyleSheet": ""}}}),
        ("the tabs are mixed", {"lc.tabs": seq(["Layout1", "BT-01"], ["Layout1", "BT-01", "BT-03", "BT-02", "BT-04"])}),
        ("the answer gives another order", {"autocad_create_layout": seq({"created": True}, *({"created": True, "tab_order": n} for n in (3, 3, 3)))}),
    ]),
    "BT4": (BT4, [
        ("the copy went last", {"lc.tabs": seq(["Layout1", "BT-01", "BT-02"], ["Layout1", "BT-01", "BT-02", "BT-01A"])}),
        ("BT-00 went last", {"lc.tabs": seq(["Layout1", "BT-01", "BT-02"], PLACED, [*PLACED, "BT-00"])}),
        ("the undo left BT-00", {"lc.tabs": seq(["Layout1", "BT-01", "BT-02"], PLACED, ["BT-00", *PLACED], ["BT-00", *PLACED])}),
        ("the undo mixed the tabs", {"lc.tabs": seq(["Layout1", "BT-01", "BT-02"], PLACED, ["BT-00", *PLACED], sorted(PLACED, reverse=True))}),
    ]),
    "BT5": (BT5, [
        ("not taller", {"lc.read_props": {**VP, "Height": 100.0}}),
        ("the scale moved", {"lc.read_props": {**VP, "CustomScale": 0.032}}),
        ("the middle moved", {"autocad_change_viewport": seq({"looking_at": OTHER}, {"looking_at": OTHER})}),
        ("not aimed at the other corner", {"autocad_change_viewport": {"looking_at": CORNER}}),
        ("unlocked", {"lc.read_props": seq(VP, {**VP, "DisplayLocked": False})}),
    ]),
    "BT6": (bt6(), [
        ("the scale did not change", bt6(first=VP)),
        ("the annotation scale stayed", bt6(answers=[{"annotation_scale": "1:50"}, FIT, {"looking_at": MIDDLE}, {}])),
        ("the room is cut", bt6(answers=[{"annotation_scale": "1:20"}, {**FIT, "model_window": [ROOM[0] + 900, *ROOM[1:]]}, {}, {}])),
        ("the answer's scale is not AutoCAD's", bt6(fitted=AT_20)),
        ("not turned", bt6(turned=AT_25)),
        ("the middle moved", bt6(answers=[{"annotation_scale": "1:20"}, FIT, {"looking_at": CORNER}, {}])),
        ("still locked", bt6(last=AT_25)),
        ("the undo took half", bt6(undone={**AT_25, "DisplayLocked": True})),
    ]),
    "BT8": (BT8, [
        ("the main viewport was changed", {"autocad_change_viewport": {"scale": "1:20"}}),
        ("the wrong reason", {"autocad_change_viewport": seq(BT8_SAID[1])}),
        ("something changed", {"lc.read_props": seq(VP, VP, VP, AT_20, AT_20)}),
        ("the clipped one does not take a scale", {"lc.read_props": VP}),
    ]),
    "BV1": (bv1(), [
        ("the count misses the changed one", bv1(total=2)),
        ("the list misses it", bv1(listed=2)),
        ("the summary misses it", bv1(short=2)),
        ("an entry under its stored name", bv1(rows=[*THREE[:2], {"block_name": "*U12"}])),
        ("no stored name", bv1(rows=[THREE[0]] * 3)),
    ]),
    "BV3": (leaders(), [
        ("the text end first", leaders(first={"arrow_point": at("BV3", 900, 400)})),
        ("another text", leaders(first={"attached_text": {"text": "AHU-01"}})),
        ("a text where there is none", leaders(second={"attached_text": {"text": "AHU-01"}})),
        ("no note", leaders(second={"attached_text_note": None})),
        ("the erased text", leaders(third={"attached_text": {"text": "LC DUCT 500x300"}})),
    ]),
    "BV4": (BV4, [
        ("one arrow", {"autocad_get_entity": {"arrow_points": TIPS[:1], "text": "LC AHU-01"}}),
        ("the text end", {"autocad_get_entity": {"arrow_points": [TIPS[0], at("BV4", 1500, 400)], "text": "LC AHU-01"}}),
        ("no words", {"autocad_get_entity": {"arrow_points": TIPS, "text": ""}}),
    ]),
    "BV7": (bv7(), [
        ("the far circle is still in the box", bv7(high=(500100, 100, 9000))),
        ("the height stayed", bv7(high=(100, 100, 9000))),
        ("no note", bv7(note=None)),
        ("a note after ZOOM Extents", bv7(after=BIGGER)),
    ]),
    "BW1": (sun(*SUN), [
        ("the angle from before", sun(*SUN, said=[{"sun": {"azimuth": a, "altitude": b}} for a, b in (SUN[0], SUN[0], SUN[1])])),
        ("another place", sun((120.0, 40.0), *SUN[1:])),
        ("it did not move", sun(SUN[0], SUN[1], SUN[1])),
        ("no angle and no note", sun(*SUN, said=[{"sun": {}}])),
    ]),
    "BW2": (bw2(), [
        ("no direction", bw2(distant={**DISTANT, "direction": None})),
        ("shadows on", bw2(distant={**DISTANT, "shadows": True})),
        ("another target", bw2(spot={**SPOT, "target": [0, 0, 0]})),
        ("a point light that aims", bw2(point={**POINT, "target": [0, 0, 0]})),
        ("a light is not listed", bw2(point=SPOT)),
    ]),
    "BW3": (bw3(), [
        ("the wrong value before", bw3(said=(change(intensity=(1.0, 45000.0)),))),
        ("something else moved", bw3(DISTANT, {**BRIGHT, "kelvin": 6500.0})),
        ("the undo did nothing", bw3(DISTANT, BRIGHT, BRIGHT)),
        ("not straight down", bw3(DISTANT, BRIGHT, DISTANT, {**DOWN, "direction": [0.447, 0, -0.894]})),
        ("the intensity went back", bw3(DISTANT, BRIGHT, DISTANT, {**DOWN, "intensity": 30000.0})),
        ("the undo took half", bw3(DISTANT, BRIGHT, DISTANT, DOWN, {**BRIGHT, "kelvin": 4000.0})),
    ]),
    "BW4": (bw4(), [
        ("the aim moved with it", bw4(0, {**BW4_ROWS[0], "target": at("BW4", 1500, 500, 0)})),
        ("the new target was not taken", bw4(1, BW4_ROWS[0])),
        ("not straight down", bw4(2, BW4_ROWS[1])),
        ("the filter is not red", bw4(3, {"handle": "S1", "filter_rgb": [255, 255, 255]})),
        ("the filter went with the Kelvin", bw4(4, {"handle": "S1", "kelvin": 4000.0})),
        ("no warning", bw4(warning=None)),
        ("white left the filter", bw4(5, BW4_ROWS[4])),
    ]),
    "BW6": (bw6(), [
        ("a target was allowed", bw6({"lights": 1})),
        ("another reason", bw6("Error: AutoCAD is busy.")),
        ("a light changed", bw6(after=BRIGHT)),
    ]),
    "BW7": (bw7(), [
        ("the answer is not what was asked", bw7(said=[{**QUALITY[0], "levels": 5}])),
        ("AutoCAD does not agree", bw7(settings=[0, 5, 1, 1, 0, 5, 1, 2])),
        ("the undo did not take the last call back", bw7(settings=[*SETTINGS[:-2], 0, 2])),
    ]),
    "CI1": (ci1(), [
        ("still high", ci1(z=300.0)),
        ("moved in plan", ci1(dx=5.0)),
        ("the attribute stayed up", ci1(attribute=300.0)),
        ("the 3D polyline is not named", ci1(left=("UP",))),
        ("the 3D polyline was flattened", ci1(climbed=0.0)),
    ]),
    "CI5": (ci5(), [
        ("the new ends fell to 0", ci5(z=0.0)),
        ("nothing was cut", ci5(broken=0)),
        ("the gap is beside the block", ci5(gap=(100, 300))),
        ("the layer is not named", ci5(reason="skipped")),
        ("the locked line was cut", ci5(locked=400.0)),
        ("the sheet's line was cut", ci5(frame=400.0)),
    ]),
    "CI7": (ci7(), [
        ("the label did not change", ci7(label=RED)),
        ("the table lost its format", ci7(cells=(RED, "LCAHU-07"))),
        ("the attribute lost its format", ci7(attribute="LCAHU-07")),
        ("the dimension lost its format", ci7(dimension="LCAHU-07")),
    ]),
    "CJ3": (cj3(), [
        ("the first went", cj3(first={"deleted": True})),
        ("another reason", cj3(first="Error: The layer is current.")),
        ("refused, and gone all the same", cj3(layers=(False, False))),
        ("the second stayed", cj3(second="Error: Nothing was deleted: 1 attributes of blocks.")),
        ("the layer is still there", cj3(layers=(True, True))),
        ("its block is still there", cj3(there=(True, True))),
    ]),
    "CJ14": (CJ14, [
        ("refused", {"autocad_delete_layer": "Error: Nothing was deleted."}),
        ("the layer stays", {"lc.has_layer": True}),
        ("one dimension left", {"autocad_delete_layer": {"deleted": True, "entities_deleted": 49}}),
        ("a dimension stays", {"lc.exists": True}),
    ]),
    "CL3": (CL3, [
        ("the search left a step", {"lc.exists": True}),
        ("the text was not found", {"autocad_find_text": {"total_matching": 0}}),
    ]),
    "CL6": (CL6, [
        ("time-out", {"autocad_find_text": "Error: Outcome unknown: AutoCAD did not answer."}),
        ("found what is not there", {"autocad_find_text": {"total_matching": 1000}}),
        ("half drawn", {"autocad_batch_draw": {"created": 500}}),
    ]),
    "T7": (T7, [
        ("an empty step", {"lc.exists": True}),
        ("a text moved", {"autocad_align_text": {"moved": 1}}),
    ]),
}
WRONG = [(row, what, answers) for row, (_, wrong) in ROWS.items() for what, answers in wrong]


class TestEachRow:
    def test_every_row_has_a_right_and_a_wrong_recording(self):
        assert sorted(ROWS) == sorted(BY_ROW)
        assert all(wrong for _, wrong in ROWS.values())

    @pytest.mark.parametrize("row", sorted(ROWS))
    def test_a_right_answer_passes(self, monkeypatch, row):
        verdict = play(monkeypatch, BY_ROW[row], ROWS[row][0], ctx_with())
        assert verdict.passed, verdict.evidence

    @pytest.mark.parametrize(("row", "what", "answers"), WRONG, ids=[f"{r}-{w}" for r, w, _ in WRONG])
    def test_a_wrong_answer_fails(self, monkeypatch, row, what, answers):
        verdict = play(monkeypatch, BY_ROW[row], {**ROWS[row][0], **answers}, ctx_with())
        assert not verdict.passed and not verdict.refused, f"{what}: {verdict.evidence}"


class TestUndoRows:
    @pytest.mark.parametrize(("asks", "now", "other"), [(False, "off", "on"), (True, "on", "off")])
    def test_the_evidence_says_the_plugin_and_which_half_was_measured(self, monkeypatch, asks, now, other):
        said = play(monkeypatch, BY_ROW["CK23"], CK23, ctx_with(ask_to_keep=asks)).evidence
        assert f"plug-in 1.9.2, Ask to Keep {now}" in said and f"Not read: the same with Ask to Keep {other}" in said

    def test_another_reason_for_the_refusal_proves_nothing(self, monkeypatch):
        busy = "Error: AutoCAD is busy. Nothing was changed."
        verdict = play(monkeypatch, BY_ROW["CK23"], {**CK23, "autocad_undo_last": seq({"undone": "x"}, busy)}, ctx_with())
        assert verdict.refused and "another reason" in verdict.evidence

    def test_a_refusal_names_what_reads_differently(self, monkeypatch):
        after = {**FACTS, "CLAYER": "M-DUCT"}
        verdict = play(monkeypatch, BY_ROW["CK18"], {**CK18, "autocad_undo_last": HIS_WORK, "lc.drawing_facts": seq(FACTS, after)},
                       ctx_with())
        assert "CLAYER 0 to M-DUCT" in verdict.evidence

    def test_discard_is_not_a_failure(self, monkeypatch):
        verdict = play(monkeypatch, BY_ROW["CK18"], {**CK18, "autocad_draw_circle": "Error: Discarded: nothing was kept."}, ctx_with())
        assert verdict.refused and "press Keep" in verdict.evidence


class TestWhichPlugin:
    """1.10.0 and a build from main before 1.11.0 carry one number: the ping's hold tells them apart."""

    def _kind(self, monkeypatch, version, ping=None):
        from autocad_mcp.core import bridge, diagnose, sessions

        def call(self, op, **kwargs):
            if isinstance(ping, Exception):
                raise ping
            return ping

        monkeypatch.setattr(diagnose, "report", lambda: {"autocads_connected": [{"pid": 11}]})
        monkeypatch.setattr(sessions, "chosen", lambda: None)
        monkeypatch.setattr(bridge.Bridge, "call", call)
        return asyncio.run(lc.plugin_kind({"plugin_version": version}))

    def test_an_older_number_is_the_older_one(self, monkeypatch):
        kind = self._kind(monkeypatch, "1.9.2", RuntimeError("not asked"))
        assert kind == {"plugin": "1.9.2", "new_plugin": False, "old_plugin": True}

    def test_before_1_8_0_is_neither(self, monkeypatch):
        kind = self._kind(monkeypatch, "1.7.0")
        assert kind["new_plugin"] is False and kind["old_plugin"] is False

    @pytest.mark.parametrize(("ping", "new", "old"), [({"hold": {}}, True, False), ({"ok": True}, False, True),
                                                      (RuntimeError("busy"), None, False)])
    def test_1_10_0_is_told_by_its_ping(self, monkeypatch, ping, new, old):
        kind = self._kind(monkeypatch, "1.10.0", ping)
        assert (kind["new_plugin"], kind["old_plugin"]) == (new, old)

    def test_no_version_is_not_known(self, monkeypatch):
        assert self._kind(monkeypatch, None) == {"plugin": "", "new_plugin": None, "old_plugin": False}

    def test_a_row_for_the_newer_plugin_is_not_run_with_the_older_one(self):
        needs = frozenset({"new_plugin", "publish"})
        assert lc.unmet(needs, {"new_plugin": False, "publish": True}) == "not run: needs the newer plug-in"
        assert "Publish on" in lc.unmet(needs, {"new_plugin": None, "publish": False})
        assert lc.unmet(needs, {"new_plugin": True, "publish": True}) is None

    def test_a_tool_that_says_the_plugin_is_too_old_is_not_a_failure(self):
        for words in ("Changing a viewport needs a newer Heron plug-in than the one", "the plug-in does not have the operation 'x'"):
            with pytest.raises(lc.Refused, match="not run: needs the newer plug-in"):
                checks.read(f"Error: {words}")
        with pytest.raises(lc.Failed):
            checks.read("Error: Nothing was published: the file is open.")


class TestAskToKeepOn:
    """CK18 and CK23 have a half with Ask to Keep on: the runner goes on for those alone, and writes nothing."""

    def _ready(self, monkeypatch, wanted):
        from autocad_mcp.tools import document

        async def status(**kwargs):
            return '{"version": "27.0", "heron": {"connected": true, "plugin_version": "1.9.2"}}'

        async def padlocks():
            return {"changes": True, "publish": False, "admin": False, "ask_to_keep": True}

        monkeypatch.setattr(document, "autocad_status", status)
        monkeypatch.setattr(lc, "read_padlocks", padlocks)
        ctx = lc.Context()
        return asyncio.run(runner.ready(ctx, wanted)), ctx

    def test_the_two_rows_run(self, monkeypatch, capsys):
        code, ctx = self._ready(monkeypatch, [BY_ROW["CK23"], BY_ROW["CK18"]])
        assert code is None and ctx.padlocks["old_plugin"] is True
        assert "Press Keep" in capsys.readouterr().out

    def test_with_any_other_row_it_stops(self, monkeypatch, capsys):
        other = next(check for check in runner.CHECKS if not check.keeps)
        assert self._ready(monkeypatch, [BY_ROW["CK23"], other])[0] == 2
        assert self._ready(monkeypatch, [])[0] == 2

    def test_only_the_undo_rows_say_they_do(self):
        assert {check.row for check in runner.CHECKS if check.keeps} == {"CK13", "CK18", "CK23"}


class _Doc:
    def __init__(self, name, path=""):
        self.Name, self.FullName, self.closed, self.active = name, path, False, False

    def Close(self, save):
        assert save is False
        self.closed = True

    def Activate(self):
        self.active = True


class _App:
    def __init__(self, *docs):
        self.docs = list(docs)
        self.Documents = types.SimpleNamespace(Item=lambda i: [d for d in self.docs if not d.closed][i])

    def __getattribute__(self, name):
        if name == "Documents":
            documents = object.__getattribute__(self, "Documents")
            documents.Count = len([d for d in self.docs if not d.closed])
            return documents
        return object.__getattribute__(self, name)


class TestTheModellersDrawingsAreSafe:
    """A drawing is the runner's by its name and its place, never by its name alone."""

    def _ctx(self, tmp_path):
        ctx = lc.Context(scratch="Drawing2.dwg", folder=tmp_path / "ours", extra=["lc-bq4.dwg"])
        ctx.folder.mkdir()
        return ctx

    def test_what_is_ours(self, tmp_path):
        ctx = self._ctx(tmp_path)
        ours = [_Doc("Drawing2.dwg"), _Doc("Drawing2.dwg", "Drawing2.dwg"), _Doc("lc-bq4.dwg", str(ctx.folder / "bq4" / "lc-bq4.dwg"))]
        his = [_Doc("Drawing1.dwg"), _Doc("Drawing2.dwg", str(tmp_path / "Job" / "Drawing2.dwg")),
               _Doc("lc-bq4.dwg", str(tmp_path / "lc-bq4.dwg"))]
        assert all(lc.is_ours(ctx, doc) for doc in ours)
        assert not any(lc.is_ours(ctx, doc) for doc in his)

    def test_a_drawing_of_the_same_name_is_not_closed(self, tmp_path, monkeypatch):
        ctx = self._ctx(tmp_path)
        his, ours = _Doc("Drawing2.dwg", str(tmp_path / "Job" / "Drawing2.dwg")), _Doc("Drawing2.dwg")
        app = _App(his, ours)

        async def run(work):
            return work()

        monkeypatch.setattr(runner, "get_app", lambda: app)
        monkeypatch.setattr(runner, "run", run)
        asyncio.run(runner.close_scratch(ctx, "Drawing2.dwg"))
        assert ours.closed and not his.closed and his.active

    def test_nothing_is_done_by_hand_in_another_drawing(self, tmp_path, monkeypatch):
        from autocad_mcp.core import connection

        async def run(work):
            return work()

        monkeypatch.setattr(connection, "run", run)
        monkeypatch.setattr(connection, "get_doc", lambda: _Doc("Drawing2.dwg", str(tmp_path / "Job" / "Drawing2.dwg")))
        ctx = self._ctx(tmp_path)
        for job in (lc.in_front(ctx), lc.by_hand_layer(ctx, "X"), lc.objects(ctx)):
            with pytest.raises(lc.Refused, match="another drawing") as said:
                asyncio.run(job)
            assert "Job" not in str(said.value), "the modeller's own names stay out of the evidence"

    def test_a_drawing_of_the_same_name_is_not_saved(self, tmp_path, monkeypatch):
        from autocad_mcp.core import connection

        async def run(work):
            return work()

        his = _Doc("Drawing2.dwg", str(tmp_path / "Job" / "Drawing2.dwg"))
        his.SaveAs = lambda path: pytest.fail("the modeller's drawing was saved")
        monkeypatch.setattr(connection, "run", run)
        monkeypatch.setattr(connection, "get_app", lambda: _App(his))
        ctx = self._ctx(tmp_path)
        for job in (lc.save_scratch(ctx), lc.activate(ctx)):
            with pytest.raises(lc.Failed, match="not open any more"):
                asyncio.run(job)
        assert not his.active

    def test_a_tool_is_not_called_in_another_drawing(self, monkeypatch):
        def another(**kwargs):
            raise lc.Refused("another drawing came to the front")

        verdict = play(monkeypatch, BY_ROW["CK18"], {**CK18, "lc.in_front": another}, ctx_with())
        assert verdict.refused and verdict.called("autocad_draw_circle") == []


class TestEachRowTidiesUp:
    def test_a_failed_row_goes_back_to_the_model_tab(self, monkeypatch):
        verdict = play(monkeypatch, BY_ROW["BT1"], {**BT1, "lc.page_setups": setups(PlotType=1)}, ctx_with())
        assert verdict.called("lc.by_hand_variable")[-1] == {"name": "CTAB", "value": "Model"}

    @pytest.mark.parametrize("row", ["BV7", "CL6"])
    def test_its_own_drawing_is_closed_when_it_fails(self, monkeypatch, row):
        wrong = {"autocad_get_extents": "Error: no.", "autocad_find_text": "Error: no."}
        answers = {**ROWS[row][0], **{k: v for k, v in wrong.items() if k in ROWS[row][0]}}
        verdict = play(monkeypatch, BY_ROW[row], answers, ctx_with())
        assert not verdict.passed and verdict.called("lc.close_drawing") == [{"name": "Drawing9.dwg"}]

    def test_the_render_settings_are_put_back_when_it_fails(self, monkeypatch):
        verdict = play(monkeypatch, BY_ROW["BW7"], bw7(said=[{**QUALITY[0], "levels": 5}]), ctx_with())
        put_back = [(call["name"], call["value"]) for call in verdict.called("lc.by_hand_variable")]
        assert not verdict.passed and put_back == list(zip(checks.RENDER_SETTINGS, SETTINGS[:4], strict=True))

    def test_the_locked_layer_is_unlocked_when_it_fails(self, monkeypatch):
        verdict = play(monkeypatch, BY_ROW["CI5"], {**ci5(), "autocad_break_at_blocks": "Error: no."}, ctx_with())
        assert not verdict.passed and verdict.called("autocad_set_layer_state")[-1]["locked"] is False

    def test_no_row_renders(self):
        source = (Path(checks.__file__)).read_text(encoding="utf-8")
        assert "autocad_render" not in source and "send_command" not in source


class TestNothingIsJudgedThatWasNotMeasured:
    @pytest.mark.parametrize(("row", "answers", "words"), [
        ("BQ4", {"autocad_publish_pdf": pdf("NOTHING CHANGED - the PDF is written.", rows=[], changes=counted())}, "changed nothing"),
        ("BR2", {"autocad_get_variable": {"value": [800.0, 1200.0]}}, "make AutoCAD's window wide"),
        ("BV1", {"lc.dynamic_block_files": []}, "no dynamic block to try it on"),
        ("BV7", bv7(note="This box was not measured from the objects."), "1.9.0 or newer"),
        ("BW7", {"autocad_get_variable": {"value": None}}, "does not answer"),
        ("BT5", {"autocad_change_viewport": "Error: Changing a viewport needs a newer Heron plug-in."}, "needs the newer plug-in"),
    ])
    def test_it_is_not_run(self, monkeypatch, row, answers, words):
        verdict = play(monkeypatch, BY_ROW[row], {**ROWS[row][0], **answers}, ctx_with())
        assert verdict.refused and words in verdict.evidence, verdict.evidence

    def test_an_angle_note_is_written_down(self, monkeypatch):
        notes = [{"sun": {"angle_note": "read before the change"}}] * 3
        verdict = play(monkeypatch, BY_ROW["BW1"], sun(*SUN, said=notes), ctx_with())
        assert verdict.passed and "gave angle_note instead" in verdict.evidence

    def test_no_format_at_all_is_not_a_failure(self, monkeypatch):
        old, new = "LCFCU-01", "LCAHU-07"
        answers = {**ci7(cells=(old, new)), "lc.by_hand_attribute": seq(*({"TextString": text} for text in (old, old, new))),
                   "lc.read_props": seq({"TextString": old}, {"TextOverride": old}, {"TextString": new}, {"TextOverride": new})}
        verdict = play(monkeypatch, BY_ROW["CI7"], answers, ctx_with())
        assert verdict.refused and "no format could be read" in verdict.evidence

    def test_the_window_is_written_down_and_not_judged(self, monkeypatch):
        shifted = {**BT1, "lc.page_setups": setups(Window=[[-10.0, -10.0], [831.0, 584.0]])}
        verdict = play(monkeypatch, BY_ROW["BT1"], shifted, ctx_with())
        assert verdict.passed and "831.0" in verdict.evidence and "not judged" in verdict.evidence

    def test_a_format_autocad_does_not_give_is_not_judged(self, monkeypatch):
        verdict = play(monkeypatch, BY_ROW["CI7"], ci7(cells=("LCFCU-01", "LCAHU-07")), ctx_with())
        assert verdict.passed and "Not read: the look of the table cell" in verdict.evidence


class TestALineByHandIsGuarded:
    @pytest.mark.parametrize(("row", "before"), [("CL3", 1), ("T7", 1)])
    def test_no_line_is_drawn_in_another_drawing(self, monkeypatch, row, before):
        """His drawing comes to the front just after Heron's last call: the line by hand is not drawn."""
        seen = []

        def front(**kwargs):
            seen.append(1)
            if len(seen) > before:
                raise lc.Refused("another drawing came to the front")

        verdict = play(monkeypatch, BY_ROW[row], {**ROWS[row][0], "lc.in_front": front}, ctx_with())
        assert verdict.refused and verdict.called("lc.by_hand_line") == []


class TestOneCtrlZ:
    """The runner never leaves a command open."""

    def _undo(self, tmp_path, monkeypatch, active):
        from autocad_mcp.core import connection

        async def run(work):
            return work()

        doc = _Doc("Drawing2.dwg")
        doc.sent, clock = [], iter(range(100))
        doc.SendCommand = doc.sent.append
        doc.GetVariable = lambda name: active
        monkeypatch.setattr(connection, "run", run)
        monkeypatch.setattr(connection, "get_doc", lambda: doc)
        monkeypatch.setattr("time.monotonic", lambda: float(next(clock)))
        monkeypatch.setattr("time.sleep", lambda seconds: None)
        return doc, lc.by_hand_undo(lc.Context(scratch="Drawing2.dwg", folder=tmp_path))

    def test_one_u(self, tmp_path, monkeypatch):
        doc, job = self._undo(tmp_path, monkeypatch, 0)
        asyncio.run(job)
        assert doc.sent == ["_.U "]

    def test_a_command_that_stays_open_gets_esc(self, tmp_path, monkeypatch):
        doc, job = self._undo(tmp_path, monkeypatch, 1)
        with pytest.raises(lc.Refused, match="pressed Esc"):
            asyncio.run(job)
        assert doc.sent == ["_.U ", "\x1b\x1b"]
