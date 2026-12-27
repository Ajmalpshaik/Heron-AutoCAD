"""The live checks of groups BO, BY, CA and CE judge a right drawing as right and a wrong one as wrong, without AutoCAD.

The recordings are written from the tools' own answer shapes; none of them was taken from a real AutoCAD.
"""

from __future__ import annotations

import math

import pytest
from live_fakes import load, seq
from live_rows import BLANK, Rows, outline, shots

checks = load("live_check_newer_tools")
lc = load("live_common")

# --- BO ----------------------------------------------------------------------------------------

BOX = outline(3, 3, 34, 17)  # twice as wide as high, most of the picture
CORNER = outline(2, 2, 12, 12)
FAR = outline(3, 3, 5, 5)  # the circle's extents in the picture too: the box is a dot
NOTE = "Seen in plan view for the picture; the view on the screen was put back"
ISO = {"VIEWDIR": [-1, -1, 0.8], "TARGET": [0, 0, 0], "VIEWCTR": [10, 20, 0], "VIEWSIZE": 900.0, "VIEWTWIST": 0.0,
       "PERSPECTIVE": 0, "WORLDUCS": 1}
PLAN = {**ISO, "VIEWDIR": [0, 0, 1]}
MOVED = {**ISO, "VIEWSIZE": 400.0}
DRAW = {"autocad_add_solid": {"handle": "B1"}, "autocad_draw_circle": {"handle": "C1"}, "autocad_set_3d_view": {"direction": "sw_iso"}}
SEEN = {**DRAW, "lc.view": ISO, "autocad_preview": shots(BOX, view_note=NOTE)}
PARTS4 = [{"corner1": [x, y], "corner2": [x + 600, y + 350]} for y in (-100, 250) for x in (-100, 500)]
UCS_NO = ("Error: this drawing's UCS is not World, so a window would show another place. Call autocad_set_ucs with mode='world' "
          "first, or use area='view'.")
TWIST_NO = "Error: the view is turned (VIEWTWIST 30). Type PLAN, then World, and try again."
TURNED = {**ISO, "WORLDUCS": 0}
TWISTED = {**PLAN, "VIEWTWIST": -0.5236}


def hatch(name, scale):
    return {"ObjectName": "AcDbHatch", "PatternName": name, "PatternScale": scale}


CUT = {
    "autocad_add_solid": {"handle": "B1"},
    "lc.objects": 2,
    "lc.names_in": ["*Model_Space"],
    "lc.by_hand_undo": None,
    "autocad_section_plane": 'DONE - 2 added.\n\n{"block": "SEC1", "large_cut_patterned": 1}',
    "lc.block_parts": [hatch("ANSI31", 10), hatch("SOLID", 1), {"ObjectName": "AcDbLine"}],
}
LIB = {"autocad_status": {}, 
    "lc.by_hand_layer": None, "lc.by_hand_block": None, "lc.save_active": None,
    "autocad_import_from_drawing": lambda path, kind, names: {"imported": names, "skipped_existing": []},
    "autocad_list_blocks": {"blocks": [{"name": n, "entity_count": c} for n, c in checks.LIBRARY.items()]},
    "lc.block_parts": lambda name: [{"ObjectName": "AcDbLine"}] * checks.LIBRARY[name],
}

GOOD = {
    "BO1": SEEN,
    "BO2": {**SEEN, "autocad_set_variable": {"name": "PERSPECTIVE"}, "lc.view": {**ISO, "PERSPECTIVE": 1},
            "autocad_preview": shots(BOX, *[CORNER] * 4, view_note=NOTE, detail=PARTS4)},
    "BO3": {**SEEN, "autocad_set_ucs": {"mode": "x"}, "lc.view": seq(ISO, TURNED, TURNED),
            "autocad_preview": seq(UCS_NO, shots(BOX, view_note=NOTE))},
    "BO4": {**DRAW, "autocad_set_ucs": {"mode": "x"}, "lc.by_hand_twist": None, "lc.view": TWISTED, "autocad_preview": TWIST_NO},
    "BO5": {**DRAW, "lc.view": PLAN, "autocad_preview": shots(BOX)},
    "BO6": CUT,
    "BO7": {**CUT, "autocad_section_plane": {"block": "SEC1"}, "lc.block_parts": [hatch("SOLID", 1)] * 2},
    "BO8": {**CUT, "autocad_section_plane": "Error: AutoCAD has no hatch pattern called NOPATTERN. Nothing was cut."},
    "BO10": LIB,
    "BO11": {**LIB, "autocad_import_from_drawing": {"imported": [], "skipped_existing": ["LC-A"]},
             "lc.block_parts": [{"ObjectName": "AcDbCircle"}]},
    "BO12": {**LIB, "autocad_import_from_drawing": {"imported": ["LC-BO12-LAYER", "0"]}, "lc.has_layer": True},
    "BO14": {**SEEN, "lc.by_hand_view": None, "lc.view": {**ISO, "TARGET": [3000, 2000, 400]}},
    "BO15": SEEN,
    "BO16": {**SEEN, "autocad_draw_line": {"handle": "L1"}, "autocad_undo_last": {"undone": "Draw Line"}, "lc.exists": False},
}
BAD = [
    ("BO1", {"autocad_preview": shots(FAR, view_note=NOTE)}, "as wide as high"),
    ("BO1", {"autocad_preview": shots(outline(2, 2, 10, 5), view_note=NOTE)}, "more than the window"),
    ("BO1", {"autocad_preview": shots(BLANK, view_note=NOTE)}, "the picture is empty"),
    ("BO1", {"autocad_preview": shots(BOX)}, "view_note"),
    ("BO1", {"autocad_preview": shots(BOX, view_note=NOTE, warning="not put back")}, "there is a warning"),
    ("BO1", {"lc.view": seq(ISO, MOVED)}, "VIEWSIZE"),
    ("BO2", {"autocad_preview": shots(BOX, view_note=NOTE)}, "not 5"),
    ("BO2", {"autocad_preview": shots(BOX, CORNER, CORNER, BLANK, CORNER, view_note=NOTE, detail=PARTS4)}, "are empty"),
    ("BO2", {"lc.view": seq(ISO, {**ISO, "PERSPECTIVE": 1}, ISO)}, "PERSPECTIVE"),
    ("BO3", {"autocad_preview": shots(BOX, view_note=NOTE)}, "expected a refusal"),
    ("BO3", {"lc.view": seq(ISO, TURNED, {**TURNED, "VIEWSIZE": 1.0})}, "VIEWSIZE"),
    ("BO4", {"autocad_preview": shots(BOX, view_note=NOTE)}, "expected a refusal"),
    ("BO4", {"lc.view": seq(TWISTED, PLAN)}, "VIEWTWIST"),
    ("BO5", {"autocad_preview": shots(BOX, view_note=NOTE)}, "view_note is there"),
    ("BO5", {"lc.view": seq(PLAN, ISO)}, "VIEWDIR"),
    ("BO6", {"lc.block_parts": [hatch("SOLID", 1)] * 2}, "one ANSI31"),
    ("BO6", {"lc.block_parts": [hatch("ANSI31", 10)] * 2}, "one ANSI31"),
    ("BO6", {"lc.objects": seq(2, 3)}, "one Ctrl+Z left 3"),
    ("BO6", {"lc.names_in": seq([], ["SEC1"])}, "block: ['SEC1']"),
    ("BO7", {"lc.block_parts": [hatch("SOLID", 1), hatch("ANSI31", 10)]}, "not all filled alike"),
    ("BO7", {"autocad_section_plane": {"block": "SEC1", "large_cut_patterned": 1}}, "without being asked"),
    ("BO8", {"autocad_section_plane": {"block": "SEC1"}}, "expected a refusal"),
    ("BO8", {"lc.names_in": seq([], ["SEC1"])}, "a block was left"),
    ("BO10", {"lc.block_parts": [{"ObjectName": "AcDbLine"}]}, "AutoCAD itself has"),
    ("BO10", {"autocad_list_blocks": {"blocks": []}}, "in the library"),
    ("BO11", {"lc.block_parts": [{"ObjectName": "AcDbLine"}] * 3}, "now holds"),
    ("BO11", {"autocad_import_from_drawing": {"imported": ["LC-A"]}}, "skipped_existing"),
    ("BO12", {"lc.has_layer": False}, "has no such layer"),
    ("BO14", {"autocad_preview": shots(BLANK, view_note=NOTE)}, "empty"),
    ("BO15", {"autocad_preview": seq(shots(BOX, view_note=NOTE), shots(FAR, view_note=NOTE))}, "realistic"),
    ("BO16", {"lc.exists": True}, "undid something else"),
    ("BO16", {"autocad_undo_last": "Error: the drawing changed since. Nothing was changed.", "lc.exists": True}, "not for a view step"),
    ("BO16", {"autocad_undo_last": "Error: a view step came after it."}, "the line is gone all the same"),
]
NOT_RUN = [
    ("BO1", {"lc.view": PLAN}, "could not be tilted"),
    ("BO2", {"lc.view": ISO}, "perspective did not go on"),
    ("BO4", {"lc.view": PLAN}, "could not twist"),
    ("BO14", {"lc.view": ISO}, "target"),
]

# --- BY ----------------------------------------------------------------------------------------

SQUARE = (24, 24)
ARROW = outline(10, 10, 5, 5, SQUARE, filled=True)
THIN = outline(10, 12, 14, 1, SQUARE)
TEXT_AT = {"InsertionPoint": [1000, 83.333, 0], "ArrowheadSize": 2.5}
SIZES = {"lc.by_hand_variable": 1, "autocad_preview": shots(ARROW)}


def label(points, handle="M1", **more):
    return {"handle": handle, "handles": [handle, "L1"], "points": points, "arrow_scale": 25, **more}


STRAIGHT = label([[0, 0], [990, 83.333]], leader_adjusted="straight")
LEG = label([[0, 5000], [123, 5123.333], [990, 5123.333]], leader_adjusted="longer_leg")
NO_ROOM = label([[960, 10100], [960, 10123.333], [990, 10123.333]], no_arrow="there is no arrowhead: the leg is too short")
FAR_LABEL = label([[0, 15000], [0, 16000], [1990, 16000]])
BATCH = {"created": 4, "no_arrow_labels": [2], "labels": [STRAIGHT, LEG, NO_ROOM, FAR_LABEL]}


def table_cells(handle, cells):
    codes = {"left": 4, "centre": 5, "right": 6}
    words = ["left", "centre", "right"] * 3 + ["left"]
    return {"horizontal": 1.2, "vertical": 0.5, "cells": [{"alignment": codes[words[c]], "height": 2.5, "text": "x"} for _, c in cells]}


PLAIN_CELLS = {"horizontal": 1.5, "vertical": 1.5, "cells": [
    {"alignment": 5, "height": 2.5, "text": t} for t in ("LC SCHEDULE", "H0", "0-0", "49-9")]}
WORDS = ["left", "centre", "right"] * 3 + ["left"]

GOOD |= {
    "BY1": {**SIZES, "lc.by_hand_leader": "L1", "autocad_preview": seq(shots(THIN), shots(ARROW), shots(THIN))},
    "BY2": {**SIZES, "autocad_add_label": STRAIGHT, "lc.read_props": TEXT_AT},
    "BY3": {**SIZES, "autocad_add_label": LEG, "lc.read_props": {"InsertionPoint": [1000, 5123.333, 0]}},
    "BY4": {**SIZES, "autocad_add_label": NO_ROOM, "lc.read_props": {"InsertionPoint": [1000, 10123.333, 0]}, "autocad_preview": shots(THIN)},
    "BY5": {**SIZES, "autocad_batch_labels": BATCH, "autocad_preview": seq(shots(ARROW), shots(ARROW), shots(THIN), shots(ARROW))},
    "BY6": {"lc.by_hand_dim_style": 1, "autocad_add_label": {**LEG, "arrow_note": "the dimension style is annotative"},
            "lc.read_props": {"InsertionPoint": [1000, 5123.333, 0], "ArrowheadSize": 2.5}, "autocad_preview": shots(ARROW)},
    "BY7": {"autocad_add_table": {"handle": "T1", "column_alignments": WORDS, "horizontal_margin": 1.2, "vertical_margin": 0.5},
            "lc.table_facts": table_cells},
    "BY8": {"autocad_add_table": {"handle": "T1"}, "lc.table_facts": PLAIN_CELLS},
}
BAD += [
    ("BY1", {"autocad_preview": shots(ARROW)}, "does not hold"),
    ("BY1", {"autocad_preview": shots(THIN)}, "does not hold"),
    ("BY2", {"autocad_preview": shots(THIN)}, "no arrowhead at the tip"),
    ("BY2", {"autocad_add_label": label([[0, 0], [0, 83], [990, 83]])}, "leader_adjusted"),
    ("BY2", {"lc.read_props": {"InsertionPoint": [900, 83.333, 0]}}, "not where asked"),
    ("BY3", {"autocad_add_label": {**LEG, "points": [[0, 5000], [0, 5123.333], [990, 5123.333]]}}, "slanted leg"),
    ("BY3", {"autocad_preview": shots(THIN)}, "no arrowhead at the tip"),
    ("BY4", {"autocad_preview": shots(ARROW)}, "the picture shows an arrowhead"),
    ("BY4", {"autocad_add_label": {k: v for k, v in NO_ROOM.items() if k != "no_arrow"}}, "no_arrow"),
    ("BY5", {"autocad_preview": shots(ARROW)}, "only the third"),
    ("BY5", {"autocad_batch_labels": {**BATCH, "no_arrow_labels": [1, 2]}}, "no_arrow_labels"),
    ("BY6", {"autocad_add_label": LEG}, "arrow_note"),
    ("BY7", {"lc.table_facts": lambda handle, cells: {**table_cells(handle, cells), "horizontal": 0.6}}, "margins are 0.6"),
    ("BY7", {"lc.table_facts": lambda handle, cells: table_cells(handle, [[r, 0] for r, _ in cells])}, "not aligned"),
    ("BY8", {"autocad_add_table": {"handle": "T1", "horizontal_margin": 1.5}}, "nobody asked for"),
    ("BY8", {"lc.table_facts": {**PLAIN_CELLS, "cells": PLAIN_CELLS["cells"][::-1]}}, "the cells read"),
    ("BY8", {"lc.table_facts": {**PLAIN_CELLS, "cells": [{**c, "alignment": 2} for c in PLAIN_CELLS["cells"]]}}, "not vertically middle"),
]
NOT_RUN += [("BY6", {"lc.by_hand_dim_style": 0}, "not annotative")]

# --- CA ----------------------------------------------------------------------------------------

MATERIAL = {"autocad_create_material": lambda name, diffuse_rgb: {"name": name}, "lc.by_hand_layer": None}
NO_MATERIAL = "Error: this drawing has no material called LC-NO-SUCH. Nothing was changed."
APPLY_NO = "Error: 2 object(s) were not 3D solids (2 block). Pass solids_only=false to give them the material too."
PLACED = {"autocad_insert_block": seq(*({"handle": h} for h in ("I1", "I2", "I3")))}
OUTER = [("AcDbLine", "LC-CA4-A", 256), ("AcDbLine", "LC-CA4-B", 256), ("AcDbCircle", "LC-CA4-A", 0), ("AcDbCircle", "LC-CA4-B", 1),
         ("AcDbBlockReference", "LC-CA4-A", 256)]
GROUPS = [{"layer": "LC-CA4-A", "color": "ByLayer", "count": 1}, {"layer": "LC-CA4-B", "color": "ByLayer", "count": 1},
          {"layer": "LC-CA4-A", "color": "ByBlock", "count": 1}, {"layer": "LC-CA4-B", "color": "1", "count": 1},
          {"layer": "LC-CA4-A", "color": "ByLayer", "count": 1}]
INSIDE = {"parts": 5, "groups": GROUPS, "nested_blocks": {"LC-CA4-INNER": 1}}


def contents(**change):
    return {"blocks": [{"name": "LC-CA4-OUTER", "contents": {**INSIDE, **change}}]}


def text(words):
    return [{"ObjectName": "AcDbCircle"}, {"ObjectName": "AcDbText", "TextString": words}]


OLD, NEW = text("LC OLD 50"), text("LC NEW 65")
NOT_SEARCHED = {"replaced": 0, "in_blocks": {"searched": False, "blocks_with_match": 1,
                                             "note": "Text drawn inside block definitions was not searched. in_blocks=true does."}}
TRIED = {"in_blocks": {"searched": True, "replaced": 0, "blocks": [{"block": "LC-CA5-TAG", "copies": 3}]}}
DONE = {"in_blocks": {"searched": True, "replaced": 1}}
DYNAMIC = {
    "lc.dynamic_block_files": ["sample.dwg"],
    "autocad_import_from_drawing": {"imported": ["Door"], "skipped_existing": []},
    "autocad_get_dynamic_properties": {"properties": [{"name": "Width", "value": 900, "allowed": [900, 1000], "read_only": False}]},
    "autocad_set_dynamic_properties": {"set": 1},
    "lc.stored_block": "*U5",
}
CA6_OLD, CA6_NEW = [{"TextString": "LC-CA6-OLD"}], [{"TextString": "LC-CA6-NEW"}]
CA7_LOOK = {"would_delete": 3, "deleted": 0, "left_out": {"on_locked_layers": {"LC-CA7-LOCKED": 1}, "in_other_spaces": 1}}
SIX = [True] * 6
GONE = [False] * 3 + [True] * 3

GOOD |= {
    "CA1": {**MATERIAL, "autocad_create_layer": seq(NO_MATERIAL, {"name": "LC-CA1"}, {"name": "LC-CA1"}), "lc.by_hand_undo": None,
            "lc.layer_property": seq("ByLayer", "ByLayer", "LC-CA1-STEEL", "ByLayer"),
            "autocad_list_layers": {"layers": [{"name": "LC-CA1", "material": "LC-CA1-STEEL"}]}},
    "CA2": {"lc.by_hand_layer": None, "lc.names_in": ["0", "E-LIGHT", "E-POWER", "M-DUCT"],
            "autocad_list_layers": {"layers": [{"name": "E-LIGHT"}, {"name": "E-POWER"}], "count": 2, "total_layers": 4}},
    "CA3": {**MATERIAL, **PLACED, "lc.by_hand_block": None, "autocad_apply_material": APPLY_NO, "lc.read_props": {"Material": "ByLayer"}},
    "CA4": {"lc.by_hand_layer": None, "lc.by_hand_block": None, "autocad_list_blocks": contents(),
            "lc.block_parts": [{"ObjectName": o, "Layer": la, "Color": c} for o, la, c in OUTER]},
    "CA5": {**PLACED, "lc.by_hand_block": None, "lc.by_hand_undo": None, "autocad_find_replace_text": seq(NOT_SEARCHED, TRIED, DONE),
            "lc.block_parts": seq(OLD, OLD, NEW, OLD)},
    "CA6": {**PLACED, **DYNAMIC, "lc.by_hand_block": None, "autocad_find_replace_text": DONE, "lc.block_parts": seq(CA6_OLD, CA6_NEW, CA6_NEW)},
    "CA7": {"lc.by_hand_layer": None, "autocad_create_layout": {"created": True}, "lc.by_hand_variable": "Model", "lc.by_hand_undo": None,
            "lc.by_hand_text": seq(*"ABCDEF"), "lc.by_hand_lock": None, "lc.exists": seq(*SIX, *GONE, *SIX),
            "autocad_delete_entities": seq(CA7_LOOK, {"deleted": 3})},
    "CA8": {"lc.by_hand_text": seq(*"ABC"), "lc.exists": True, "autocad_delete_entities": seq(
        {"would_delete": 2, "deleted": 0}, "Error: The rule matches 3 object(s) in model space now, not the 2 agreed to, so nothing was erased.")},
    "CA9": {**DYNAMIC, "autocad_insert_block": seq(*({"handle": h} for h in "ABCDE")),
            "autocad_list_blocks": {"blocks": [{"name": "Door", "dynamic": True}, {"name": "Desk", "dynamic": True}]},
            "autocad_delete_entities": seq({"would_delete": 3}, {"dry_run": True}, {"deleted": 3}),
            "lc.exists": seq(*[True] * 5, *[False] * 3, True, True)},
    "CA10": {"lc.by_hand_text": "A", "autocad_create_layout": {"created": True}, "autocad_add_viewport": {"handle": "V1"},
             "lc.by_hand_into_viewport": None, "lc.by_hand_variable": "Model",
             "autocad_delete_entities": seq({"space": "sheet LC-CA10", "would_delete": 2}, {"space": "model space", "would_delete": 1})},
}
BAD += [
    ("CA1", {"lc.layer_property": seq("ByLayer", "Global")}, "a made-up name changed"),
    ("CA1", {"lc.layer_property": seq("ByLayer", "ByLayer", "ByLayer")}, "not LC-CA1-STEEL"),
    ("CA1", {"lc.layer_property": seq("ByLayer", "ByLayer", "LC-CA1-STEEL", "LC-CA1-STEEL")}, "after one Ctrl+Z"),
    ("CA1", {"autocad_list_layers": {"layers": [{"name": "LC-CA1"}]}}, "the list says"),
    ("CA2", {"autocad_list_layers": {"layers": [{"name": "E-LIGHT"}, {"name": "M-DUCT"}], "count": 2, "total_layers": 4}}, "the list holds"),
    ("CA2", {"lc.names_in": ["0", "E-LIGHT", "E-POWER"]}, "total_layers"),
    ("CA3", {"autocad_apply_material": {"applied": 2}}, "expected a refusal"),
    ("CA3", {"lc.read_props": {"Material": "LC-CA3-STEEL"}}, "has the material all the same"),
    ("CA4", {"autocad_list_blocks": contents(parts=4)}, "4 parts said"),
    ("CA4", {"autocad_list_blocks": contents(groups=GROUPS[:4])}, "by layer and colour"),
    ("CA4", {"autocad_list_blocks": contents(nested_blocks={})}, "nested_blocks"),
    ("CA5", {"lc.block_parts": NEW}, "changed without in_blocks"),
    ("CA5", {"lc.block_parts": seq(OLD, NEW)}, "the dry run changed"),
    ("CA5", {"lc.block_parts": OLD}, "the block reads ['LC OLD 50']"),
    ("CA5", {"lc.block_parts": seq(OLD, OLD, NEW, NEW)}, "after one Ctrl+Z"),
    ("CA5", {"autocad_find_replace_text": seq({"replaced": 0}, TRIED, DONE)}, "were not searched"),
    ("CA6", {"lc.block_parts": CA6_OLD}, "the changed copy reads"),
    ("CA6", {"lc.block_parts": seq(CA6_OLD, CA6_NEW, CA6_OLD)}, "was changed again"),
    ("CA7", {"lc.exists": seq(*GONE)}, "the first call erased something"),
    ("CA7", {"lc.exists": seq(*SIX, False, False, False, True, False, True)}, "still there"),
    ("CA7", {"lc.exists": seq(*SIX, *GONE, *GONE)}, "one Ctrl+Z did not"),
    ("CA7", {"autocad_delete_entities": {**CA7_LOOK, "left_out": {}}}, "left_out"),
    ("CA8", {"autocad_delete_entities": seq({"would_delete": 2}, {"deleted": 3})}, "expected a refusal"),
    ("CA8", {"lc.exists": False}, "something was erased"),
    ("CA9", {"lc.exists": seq(*[True] * 5, *[False] * 5)}, "still there"),
    ("CA9", {"lc.exists": False}, "after the dry run"),
    ("CA10", {"autocad_delete_entities": {"space": "model space", "would_delete": 1}}, "on the sheet"),
    ("CA10", {"autocad_delete_entities": {"space": "sheet LC-CA10", "would_delete": 2}}, "in the viewport"),
]
NOT_RUN += [
    ("CA6", {"lc.dynamic_block_files": []}, "no dynamic block to try it on"),
    ("CA6", {"lc.block_parts": []}, "did not take the text"),
    ("CA9", {"autocad_list_blocks": {"blocks": [{"name": "Door", "dynamic": True}]}}, "no second dynamic block"),
]

# --- CE ----------------------------------------------------------------------------------------

UNUSED = {"warning": "Not used, because this tool does not read it there: 'linetype' in operations 1.",
          "not_used": {"operations": {"linetype": {"count": 1, "items": [1]}}}}
TWO = {"created": 2, "handles": ["L1", "L2"], **UNUSED}
C30, S30 = math.cos(math.radians(30)), math.sin(math.radians(30))
ENDS = {"L1": {"StartPoint": [0, 0, 0], "EndPoint": [1000 * C30, 1000 * S30, 0]},
        "L2": {"StartPoint": [-500 * S30, 500 * C30, 0], "EndPoint": [1000 * C30 - 500 * S30, 1000 * S30 + 500 * C30, 0]}}
FONT = {"text_styles": [{"name": "LC-CE5", "created": True}], "not_used": {"text_styles": {"font_name": {"count": 1}}}, "warning": "Not used: 'font_name'"}
CELL = {"cells": [{"text": "DN50", "height": 2.5, "alignment": 5}]}
CELL_NEW = {"cells": [{"text": "DN80", "height": 2.5, "alignment": 5}]}

GOOD |= {
    "CE1": {"autocad_batch_draw": TWO, "lc.read_props": {"Linetype": "ByLayer"}},
    "CE2": {"autocad_batch_draw": TWO, "lc.objects": 2},
    "CE3": {"autocad_batch_draw": {"created": 200, "elapsed_seconds": 1.0, "entities_per_second": 200}, "lc.objects": 200},
    "CE4": {"autocad_set_ucs": {"mode": "origin"}, "autocad_batch_draw": TWO, "lc.read_props": lambda handle, names: ENDS[handle]},
    "CE5": {"autocad_create_styles": seq(FONT, {"text_styles": [{"name": "LC-CE5", "created": False}]}), "lc.names_in": ["LC-CE5", "Standard"]},
    "CE6": {"autocad_add_table": {"handle": "T1"}, "lc.table_facts": seq(CELL, CELL_NEW),
            "autocad_set_table_cells": {"set": 1, "warning": "Not used: 'text_height'", "not_used": {"cells": {"text_height": {"count": 1}}}}},
}
BAD += [
    ("CE1", {"autocad_batch_draw": {"created": 2, "handles": ["L1", "L2"]}}, "not_used"),
    ("CE1", {"lc.read_props": {"Linetype": "HIDDEN"}}, "linetypes"),
    ("CE2", {"autocad_batch_draw": seq(TWO, {"created": 2})}, "with dry_run=true"),
    ("CE2", {"lc.objects": seq(2, 4)}, "the dry run left 2"),
    ("CE3", {"autocad_batch_draw": {"created": 200, **UNUSED}}, "nothing out of place"),
    ("CE3", {"lc.objects": 199}, "not 200"),
    ("CE4", {"lc.read_props": {"StartPoint": [0, 0, 0], "EndPoint": [1000, 0, 0]}}, "a line runs from"),
    ("CE4", {"autocad_batch_draw": {"created": 2, "handles": ["L1", "L2"]}}, "not_used"),
    ("CE5", {"lc.names_in": ["Standard"]}, "was not made"),
    ("CE5", {"autocad_create_styles": {"text_styles": [{"name": "LC-CE5", "created": True}]}}, "font_name is not named"),
    ("CE6", {"lc.table_facts": seq(CELL, {"cells": [{"text": "DN80", "height": 5.0, "alignment": 5}]})}, "text height went"),
    ("CE6", {"lc.table_facts": CELL}, "not DN80"),
]

ROWS = Rows(checks, GOOD, BAD, NOT_RUN)


def test_every_row_has_a_recording_it_passes_and_one_it_fails():
    ROWS.complete()


@pytest.mark.parametrize("row", GOOD)
def test_a_right_drawing_passes(monkeypatch, row):
    verdict = ROWS.play(monkeypatch, row)
    assert verdict.passed, verdict.evidence
    assert verdict.called("closed")[0]["names"], "the row worked in no drawing of its own"


@pytest.mark.parametrize(("row", "change", "words"), BAD)
def test_a_wrong_drawing_fails(monkeypatch, row, change, words):
    verdict = ROWS.play(monkeypatch, row, change)
    assert not verdict.passed and not verdict.refused, verdict.evidence
    assert words in verdict.evidence


@pytest.mark.parametrize(("row", "change", "words"), NOT_RUN)
def test_a_set_up_that_is_not_there_is_not_run(monkeypatch, row, change, words):
    verdict = ROWS.play(monkeypatch, row, change)
    assert verdict.refused, verdict.evidence
    assert words in verdict.evidence


def test_undo_after_a_preview_may_refuse_for_a_view_step(monkeypatch):
    verdict = ROWS.play(monkeypatch, "BO16", {"autocad_undo_last": "Error: Heron zoomed since: a view step lies between.", "lc.exists": True})
    assert verdict.passed and "refused" in verdict.evidence


def test_the_find_that_refuses_and_says_where_the_words_are_passes_too(monkeypatch):
    no = "Error: No text matches 'LC OLD 50'. Text inside blocks was not searched: 1 holds a match. in_blocks=true searches it."
    verdict = ROWS.play(monkeypatch, "CA5", {"autocad_find_replace_text": seq(no, TRIED, DONE)})
    assert verdict.passed, verdict.evidence


@pytest.mark.parametrize("change", [{}, {"autocad_delete_entities": {"space": "model space", "would_delete": 1}}])
def test_a_sheet_is_never_left_in_front(monkeypatch, change):
    """Views and the annotation scale fail on a sheet, so the row goes back to the Model tab, also when it fails."""
    verdict = ROWS.play(monkeypatch, "CA10", change)
    assert verdict.called("lc.by_hand_variable")[-1] == {"name": "CTAB", "value": "Model"}


def test_the_dry_run_of_the_sheets_row_leaves_the_model_tab_in_front(monkeypatch):
    verdict = ROWS.play(monkeypatch, "CA7")
    assert verdict.called("autocad_create_layout")[0]["activate"] is False


def test_the_cell_codes_are_the_tools_own():
    from autocad_mcp.tools import annotate

    assert [checks._LEFT, checks._CENTRE, checks._RIGHT] == annotate.column_alignment_values(["left", "centre", "right"], 3)
