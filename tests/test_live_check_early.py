"""The live checks of the oldest groups (G, H, I, K) and the few of BM, BU and CM judge right as right and wrong as wrong.

The recordings are written from the tools' own answer shapes; none of them was taken from a real AutoCAD.
"""

from __future__ import annotations

import json
import math
from pathlib import Path

import pytest
from live_fakes import load, seq
from live_rows import Rows

checks = load("live_check_early")
lc = load("live_common")


def at(row, x, y, z=None):
    o = lc.origin(row)
    return [o[0] + x, o[1] + y] if z is None else [o[0] + x, o[1] + y, z]


def box(low, high):
    return {"bounding_box": {"min": [*low], "max": [*high]}}


def unit(x, y, z=0.0):
    size = math.sqrt(x * x + y * y + z * z)
    return [x / size, y / size, z / size]


def lisp(text):
    return {"result": text, "timed_out": False}


def numbers(values):
    return "(" + " ".join(f"{v:.10g}" for v in values) + ")"


def drawn(operations, space="model"):
    return {"created": len(operations), "handles": [f"D{n}" for n in range(len(operations))]}


def by_handle(entities):
    return lambda handle: entities[handle]


DRAWN = {"autocad_batch_draw": drawn}
SHEETS = {"autocad_create_layout": {"created": True}, "autocad_add_viewport": {"handle": "VP"}}


# -- group G ----------------------------------------------------------------

SPLINE = [[0, 0], [1000, 500], [2000, 0], [3000, 800]]
TURNED = [[10000 + x * math.cos(math.radians(23)) - y * math.sin(math.radians(23)),
           x * math.sin(math.radians(23)) + y * math.cos(math.radians(23)), 0] for x, y in SPLINE]
ENDS = {"StartTangent": unit(1000, 500), "EndTangent": unit(1000, 800)}
G1 = {
    "autocad_draw_spline": {"handle": "S"},
    "autocad_get_entity": {"type": "spline", "fit_point_count": 4, "closed": False,
                           "fit_points": [at("G1", x, y, 0) for x, y in SPLINE]},
    "lc.read_props": ENDS,
}
G2 = {
    "autocad_draw_spline": seq({"handle": "C", "closed": True}, {"handle": "U"}),
    "autocad_get_entity": seq({"closed": True, "fit_points": [[x, y, 0] for x, y in SPLINE]}, {"fit_points": TURNED}),
    "autocad_run_lisp": lisp("((300.0 100.0 0.0) (600.0 200.0 0.0))"),
    "autocad_set_ucs": {},
}


def g3(low_y=-100):
    return box(at("G3", 0, low_y, 0), at("G3", 5100, 3000, 0)) | {"type": "multiline"}


G3 = {
    "autocad_get_variable": {"value": "STANDARD"},
    "lc.objects": seq(5, 6),
    "autocad_draw_multiline": {"handle": "M"},
    "autocad_get_entity": g3(),
}


def g4(low):
    return box(at("G4", 0, low, 0), at("G4", 5200, 3000, 0))


G4 = {
    "autocad_draw_multiline": seq({"handle": "T"}, {"handle": "B"},
                                  "Error: This drawing has no multiline style called 'LC-NO-SUCH-STYLE'. Make it with MLSTYLE."),
    "autocad_get_entity": seq(g4(-200), g4(0)),
    "lc.objects": seq(2, 2),
}

WIPES = {
    "W1": box([0, 0, 0], [1200, 450, 0]) | {"type": "wipeout"},
    "W2": box([7441.94, -624.54, 0], [7457.5, -551.02, 0]) | {"layer": "E-CT-FIXING"},
    "W3": box([0, 2000, 0], [500, 2300, 0]),
}
G5 = {
    **DRAWN, **SHEETS,
    "autocad_add_hatch": {"handle": "H"},
    "lc.by_hand_variable": lambda name, value: 4133,
    "autocad_set_ucs": {},
    "autocad_add_wipeout": seq({"handle": "W1"}, {"handle": "W2"}, {"handle": "W3"}),
    "autocad_get_entity": by_handle(WIPES),
    "autocad_zoom": {},
    "lc.objects": seq(10, 11, 20, 21),
    "lc.by_hand_into_viewport": None,
}
G6 = {
    **DRAWN,
    "autocad_add_wipeout": {"handle": "W", "boundary_erased": True},
    "lc.exists": False,
    "autocad_get_entity": box([0, 0, 0], [800, 500, 0]) | {"type": "wipeout"},
    "autocad_get_variable": {"value": 2},
}
REF = {**DRAWN, "lc.save_active": None}


def listed(*names, status="loaded"):
    return {"xrefs": [{"name": n, "status": status} for n in names]}


G7 = {
    **REF,
    "autocad_attach_xref": seq({"name": "lc-g7-ref", "handle": "A"}, {"name": "LC-G7-OV", "handle": "B"}),
    "autocad_xref_tree": listed("lc-g7-ref", "LC-G7-OV"),
    "autocad_get_entity": {"insertion_point": [0, 0, 0]},
    "autocad_run_lisp": lisp("(36 44)"),
}
G8 = {
    **REF,
    "autocad_attach_xref": {"name": "lc-g8-ref", "handle": "X"},
    "autocad_get_entity": seq(box([0, 0, 0], [1000, 1000, 0]), box([0, 0, 0], [3200, 1000, 0])),
    "lc.activate": None,
    "autocad_manage_xref": {"confirmed": True},
    "autocad_xref_tree": listed("lc-g8-ref", status="unloaded"),
}
G9 = {
    **REF,
    "autocad_attach_xref": seq({"name": "lc-g9-a", "handle": "A"}, {"name": "lc-g9-b", "handle": "B"}),
    "autocad_copy_entities": {"new_handles": ["B2"]},
    "lc.objects": 3,
    "autocad_manage_xref": seq({"confirmed": False}, {"confirmed": True}, {"confirmed": True}),
    "autocad_xref_tree": seq(listed("lc-g9-a", "lc-g9-b"), listed("lc-g9-b")),
    "lc.names_in": lambda table: ["0", "lc-g9-a$0$LC-G9"] if table == "Layers" else ["*Model_Space", "lc-g9-a"],
    "autocad_get_entity": {"type": "block"},
    "lc.exists": False,
}
G12 = {
    **DRAWN,
    "autocad_create_linetype": {"loaded": True},
    "autocad_run_lisp": lisp("(12.0 -3.0 0.0 -3.0)"),
    "autocad_modify_entity": {},
    "lc.read_props": {"Linetype": "DD-12"},
}


# -- group H ----------------------------------------------------------------

BOXED = {"autocad_add_solid": {"handle": "BX", "volume": 240_000_000.0}}
ROUNDED = 240_000_000 - 4 * (2500 - math.pi * 625) * 400


def face(normal, area, centre=(0, 0, 0)):
    return {"kind": "plane", "normal": list(normal), "area": area, "center": list(centre)}


def h2_listing():
    faces = [face([0, 0, 1], 600_000, at("H2", 0, 0, 400))] + [face([1, 0, 0], 240_000)] * 5
    edges = [{"kind": "line", "length": n} for n in [400] * 4 + [600] * 4 + [1000] * 4]
    return {"faces": faces, "edges": edges}


H2 = {**BOXED, "autocad_list_solid_faces_and_edges": h2_listing(), "lc.by_hand_undo": None, "lc.exists": False}
H3 = {
    **BOXED,
    "autocad_fillet_solid_edges": {"volume_before": 240_000_000.0, "volume_after": ROUNDED},
    "lc.read_props": seq({"Volume": ROUNDED}, {"Volume": 240_000_000.0}),
    "lc.by_hand_undo": None,
}
NO_ROUND = ("Error: AutoCAD would not round 4 edge(s) at radius 5000 (eInvalidInput). A radius bigger than the "
            "solid allows is the usual cause. Nothing was changed.")
H4 = {**BOXED, "autocad_fillet_solid_edges": NO_ROUND, "lc.read_props": {"Volume": 240_000_000.0},
      "lc.by_hand_undo": None, "lc.exists": False}


def h5_listing(bottom=600_000):
    return {"faces": [face([0, 0, 1], 537_600), face([0, 0, -1], bottom)] + [face([1, 0, 0], 1)] * 8}


H5 = {
    **BOXED,
    "autocad_chamfer_solid_edges": {},
    "lc.read_props": {"Volume": 240_000_000 - (640_000 - 32_000 / 3)},
    "autocad_list_solid_faces_and_edges": h5_listing(),
}
H6 = {
    **BOXED,
    "autocad_shell_solid": {},
    "lc.read_props": {"Volume": 18_324_000.0},
    "autocad_get_entity": box(at("H6", -500, -300, 0), at("H6", 500, 300, 400)),
    "autocad_list_solid_faces_and_edges": {"faces": [face([0, 0, 1], 568_400, [0, 0, 10])]},
}
H7 = {
    **BOXED,
    "autocad_press_pull_faces": {},
    "lc.read_props": {"Volume": 330_000_000.0},
    "autocad_get_entity": box(at("H7", -500, -300, 0), at("H7", 500, 300, 550)),
}
H8 = {
    **DRAWN,
    "autocad_draw_circle": {"handle": "C"},
    "autocad_loft": {"handle": "L"},
    "autocad_get_entity": box(at("H8", -300, -225, 0), at("H8", 300, 225, 500)) | {"type": "3dsolid"},
    "autocad_list_solid_faces_and_edges": {"faces": [face([0, 0, -1], 240_000), face([0, 0, 1], math.pi * 225**2)]},
    "lc.exists": True,
}


def h9_box(low, high):
    return box([0, 0, low], [1000, 1000, high])


H9 = {
    "autocad_add_surface": {"handle": "SF"},
    "autocad_thicken_surface": seq({"handle": "T1"}, {"handle": "T2"}),
    "lc.read_props": lambda handle, names: {"Volume": {"T1": 20_000_000.0, "T2": 40_000_000.0}[handle]},
    "lc.exists": True,
    "autocad_get_entity": h9_box(-20, 20),
}
L_AREA = 5_400_000 - (90_000 - math.pi * 22_500)
ARC = [[2700 + 300 * math.cos(math.radians(d)), 900 + 300 * math.sin(math.radians(d))] for d in range(0, 91, 10)]
CLIP = [[0, 0], [3000, 0], *ARC, [1500, 1200], [1500, 2400], [0, 2400]]
CORNERED = [[0, 0], [3000, 0], [3000, 1200], [1500, 1200], [1500, 2400], [0, 2400]]
# The arc clipped as its chord, with as many points: only the area tells.
CHORD = [[0, 0], [3000, 0], *[[3000 - 30 * n, 900 + 30 * n] for n in range(11)], [1500, 1200], [1500, 2400], [0, 2400]]


def points(pairs):
    return "(" + " ".join(numbers(p) for p in pairs) + ")"


TILE = {**DRAWN, "lc.by_hand_block": None, "lc.by_hand_bulge": None, "lc.read_props": {"Area": L_AREA}}
H10 = {
    **TILE,
    "lc.objects": seq(1, 2, 1),
    "autocad_super_hatch": seq({"block": "SUPERHATCH-1", "tiles": 2, "handle": "SH"},
                               {"block": "SUPERHATCH-1", "handle": "SH2"}),
    "lc.block_inserts": [[0.0, 0.0, 0.0], [600.0, 300.0, 0.0]],
    "lc.by_hand_undo": None,
    "lc.names_in": ["*Model_Space", "LC-TILE"],
    "lc.exists": True,
    "autocad_run_lisp": lisp(points(CLIP)),
}


def turned_tile(u, v, angle=math.pi / 4):
    a = math.pi / 4
    return [1500 + u * math.cos(a) - v * math.sin(a), 1200 + u * math.sin(a) + v * math.cos(a), angle]


H11 = {
    **TILE,
    "autocad_super_hatch": {"block": "SUPERHATCH-1"},
    "lc.block_inserts": [turned_tile(0, 0), turned_tile(600, -300)],
}
LOCKED = "Error: An object this needs is on a locked layer. Unlock the layer first. Nothing was changed."
H13 = {**BOXED, "autocad_create_layer": {}, "lc.by_hand_lock": None, "autocad_fillet_solid_edges": LOCKED,
       "lc.read_props": {"Volume": 240_000_000.0}}


# -- group I ----------------------------------------------------------------


def tree(lost="not found"):
    child = {"name": "lc-i1-child", "status": "loaded"}
    return {"broken": ["lc-i1-lost"] if lost == "not found" else [],
            "xrefs": [{"name": "lc-i1-parent", "status": "loaded", "children": [child]},
                      {"name": "lc-i1-lost", "status": lost}]}


I1 = {**REF, "lc.open_drawing": "lc-i1-host.dwg", "autocad_status": {}, "autocad_attach_xref": {"handle": "A"},
      "autocad_xref_tree": tree()}

I2_LAYERS = ["0", "LC-I2-BLK", "LC-I2-FRZ", "LC-I2-LCK", "LC-I2-OFF"]


def report(total=5):
    return {
        "units": "millimeters",
        "layers": {"count": 5, "names": I2_LAYERS, "off": ["LC-I2-OFF"], "frozen": ["LC-I2-FRZ"], "locked": ["LC-I2-LCK"]},
        "blocks": {"count": 1, "names": ["LC-I2-BLK"]},
        "xrefs": [{"name": "lc-i2-ref", "saved_path": "x"}],
        "text_styles": ["Standard"], "dimension_styles": ["ISO-25"],
        "layouts": [{"name": "LC-I2", "paper": "ISO_full_bleed_A3_(420.00_x_297.00_MM)"}],
        "model_space": {"total": total, "by_type": {"block reference": 2, "line": 2, "circle": 1}},
    }


I2 = {
    **REF,
    "lc.by_hand_block": None,
    "autocad_create_layer": {},
    "autocad_set_layer_state": {},
    "autocad_insert_block": {},
    "autocad_attach_xref": {"handle": "A"},
    "autocad_create_layout": {"created": True},
    "autocad_drawing_report": report(),
    "lc.names_in": I2_LAYERS,
    "lc.objects": 5,
}

A4, A3, A2 = (842, 595), (1191, 842), (1684, 1191)


def pdf_bytes(sizes):
    pages = b"".join(b"<</Type /Page /MediaBox [0 0 %d %d]>>\n" % size for size in sizes)
    return b"%PDF-1.5\n<</Type /Pages>>\n" + pages


def publishes(*answers):
    """One answer a call: a list of page sizes writes that PDF at the path asked and answers as published."""
    left = list(answers)

    def publish(path, layouts=None, overwrite=False):
        answer = left.pop(0)
        if isinstance(answer, str):
            return answer
        sizes, extra = answer
        Path(path).write_bytes(pdf_bytes(sizes))
        return {"published": True, "path": path, "count": len(sizes), "sheets": layouts, **extra}

    return publish


def three_sheets(prefix):
    return {**DRAWN, **SHEETS, "lc.by_hand_text": "T", "lc.save_active": None}


TABS = ["Layout1", "Layout2", "LC-I3-1", "LC-I3-2", "LC-I3-3"]
I3 = {
    **three_sheets("LC-I3"),
    "lc.tabs": TABS,
    "autocad_get_variable": {"value": 2},
    "autocad_publish_pdf": publishes(([A4, A3, A2], {})),
}
UNSAVED = "Error: Nothing was published: the drawing has unsaved changes. Save it first with autocad_save_drawing."
I4 = {**DRAWN, "autocad_create_layout": {"created": True}, "lc.save_active": None,
      "autocad_publish_pdf": UNSAVED, "lc.file_stamp": None}
PUBLISH_OFF = "Error: Publish is off, so Heron may not save, export or plot drawings. Nothing was sent."
I5 = {"autocad_publish_pdf": PUBLISH_OFF, "lc.file_stamp": None}


# -- group K ----------------------------------------------------------------

LIT = {"lc.by_hand_variable": lambda name, value: 2}


def lights(**row):
    return {"lights": [{"handle": "L", **row}]}


POINT = {"name": "Pointlight1", "kind": "point", "on": True, "shadows": True, "intensity": 1500.0,
         "intensity_unit": "cd", "kelvin": 3000.0, "position": [0, 0, 3000]}
K1 = {
    **LIT,
    "autocad_add_light": {"handle": "L"},
    "lc.read_props": {"ObjectName": "AcDbLight"},
    "lc.by_hand_undo": None,
    "lc.exists": False,
    "autocad_list_lights": lights(**POINT),
}
K2 = {
    **LIT,
    "autocad_add_light": {"handle": "L"},
    "autocad_list_lights": lights(kind="spot", intensity=800.0, intensity_unit="lm", target=[0, 0, 0]),
    "autocad_run_lisp": lisp(numbers([math.radians(40), math.radians(60)])),
}
SUN_LIKE = {"kind": "distant", "intensity": 50000.0, "intensity_unit": "lux"}
K3 = {**LIT, "autocad_add_light": {"handle": "L"},
      "autocad_list_lights": lights(**SUN_LIKE, direction=unit(5000, 0, -10000))}
WARNED = ("LIGHTINGUNITS is 0 (generic lighting: the cd, lm and Kelvin values are ignored). Lights here are set in "
          "international photometric units, so set LIGHTINGUNITS to 2.")
K4 = {**LIT, "autocad_set_variable": {"value": 0}, "autocad_add_light": {"handle": "L", "warning": WARNED},
      "lc.read_props": {"ObjectName": "AcDbLight"}}
K6 = {**LIT, "autocad_add_light": {"handle": "L"},
      "autocad_list_lights": lights(kelvin=6500.0, filter_rgb=[0, 120, 255])}
CUBE = {"autocad_add_solid": {"handle": "BX"}, "autocad_apply_material": {"applied": 1}}


def materials(name, description=None):
    return {"materials": [{"name": "Global"}, {"name": name, "description": description}]}


K8 = {**CUBE, "autocad_create_material": {"created": True}, "autocad_list_materials": materials("Laterite"),
      "lc.read_props": {"Material": "Laterite"}}
TAKEN = "Error: There is already a material called 'LC-K12'. Pass replace=true to change it."
K12 = {
    **CUBE,
    "autocad_create_material": seq({"created": True}, TAKEN, {"replaced": True, "set": ["description", "diffuse colour"]}),
    "autocad_list_materials": seq(materials("LC-K12", "first"), materials("LC-K12", "second")),
    "lc.read_props": {"Material": "LC-K12"},
}
SAVED = {"VIEWDIR": [-1.0, -2.0, 1.5], "TARGET": [0.0, 0.0, 500.0], "VIEWCTR": [10.0, 20.0, 0.0], "VIEWSIZE": 2400.0}
AWAY = {"VIEWDIR": [0.0, 0.0, 1.0], "TARGET": [100000.0, 100000.0, 0.0], "VIEWCTR": [0.0, 0.0, 0.0], "VIEWSIZE": 9000.0}
K13 = {
    "autocad_add_solid": {"handle": "BX"},
    "autocad_set_3d_view": {},
    "lc.by_hand_view": None,
    "autocad_save_view": {},
    "lc.view": seq(SAVED, AWAY, SAVED),
    "lc.by_hand_restore_view": None,
    "autocad_list_views": {"views": [{"name": "LIVING-3D", "plan": False}]},
}


def matrix(width, height):
    values = [0.0] * 16
    values[0], values[5], values[10], values[15] = 1 / width, 1 / height, 1 / height, 1.0
    return lisp(numbers(values + values))


def made_material(name, texture, texture_size=None, texture_height=None, bump=None, replace=False):
    if texture_size is None:
        return {"created": True, "warning": "Texture size not set: the image repeats every 1 unit."}
    return {"created": True, "texture_size": [texture_size, texture_height or texture_size]}


K15 = {
    **CUBE,
    "autocad_create_material": made_material,
    "lc.read_props": seq({"Material": "Walnut"}, {"Material": "Marble"}, {"Material": "Tile"}),
    "autocad_run_lisp": seq(matrix(1000, 1000), matrix(2000, 2000), matrix(600, 300)),
}
HELD = lisp('("Plaster" "C:\\\\Temp\\\\lc-k16.png")')
K16 = {
    **CUBE,
    "autocad_create_material": seq({"created": True}, {"replaced": True, "set": ["diffuse colour", "texture cleared"]}),
    "lc.read_props": {"Material": "Plaster"},
    "autocad_run_lisp": seq(HELD, lisp('("Plaster")')),
}


# -- BM, BU, CM -------------------------------------------------------------


def said(line, rows=()):
    return f"{line}\n\n{json.dumps({'before_after': list(rows)})}"


CREATED = [{"layer": "BM-NEW", "property": "layer", "from": "not there", "to": "created"}]


BM1 = {
    "autocad_create_layer": seq(said("DONE - layer BM-NEW created; 1 added", CREATED), said("NOTHING CHANGED - the layer is there already"),
                                said("DONE - layer BM-NEW color 4 -> 1; 1 modified")),
    "autocad_set_layer_state": {},
    "autocad_isolate_layers": seq(said("DONE - layer state HERON-ISOLATE saved"),
                                  said("DONE - layer state HERON-ISOLATE deleted")),
    "autocad_list_layers": {"layers": [{"name": "BM-NEW", "color": 1}]},
}
PAGES = [A3, A3, A3]
BU1 = {
    **three_sheets("LC-BU1"),
    "autocad_publish_pdf": publishes((PAGES, {}), (PAGES, {"replaced": True})),
    "lc.file_stamp": seq((100, 1.0), (120, 2.0)),
}
READ_ONLY = "Error: 'lc-bu4.pdf' is read-only, so it was not replaced. Nothing was published."


def bu4(*answers):
    return {**three_sheets("LC-BU4"), "autocad_publish_pdf": publishes(*answers), "lc.file_stamp": (100, 1.0)}


BU4 = bu4((PAGES, {}), READ_ONLY)
CM7 = {
    **DRAWN, **SHEETS,
    "autocad_create_layer": {},
    "lc.by_hand_variable": lambda name, value: "Model",
    "lc.by_hand_lock": None,
    "autocad_change_viewport": "Error: VP is on the locked layer 'LC-CM7-VP'. Unlock the layer first. Nothing was changed.",
    "autocad_get_variable": {"value": "Model"},
}
CM12 = {
    "lc.by_hand_line": "L1",
    "autocad_list_entities": {"total_matching": 1},
    "autocad_list_layers": {"layer_states": []},
    "autocad_list_lights": {"lights": []},
    "lc.by_hand_undo": None,
    "lc.exists": False,
}

ENDED = "Error: Outcome unknown: AutoCAD waited for a click or an answer, and nobody did."
J7 = {
    "autocad_send_command": {"completed": False, "cancelled_command": "CIRCLE"},
    "autocad_run_lisp": seq(ENDED, {"result": "WHOLE"}),
    "autocad_draw_line": {"handle": "L"},
}


def looks(*views):
    """What GetVariable answers for each look at the screen, one height for each look."""
    return seq(*(value for height in views for value in ((0, 0, 1), (0, 0, 0), (5, 6, 0), height, 0.0, 0)))


J8 = {
    "autocad_set_3d_view": {}, "autocad_save_view": {}, "autocad_add_camera_view": {}, "autocad_zoom": {"zoomed": "view"},
    "lc.by_hand_read": looks(100, 900, 100, 200, 900, 200, 300, 900, 300),
}

GOOD = {
    "J7": J7, "J8": J8,
    "G1": G1, "G2": G2, "G3": G3, "G4": G4, "G5": G5, "G6": G6, "G7": G7, "G8": G8, "G9": G9, "G12": G12,
    "H2": H2, "H3": H3, "H4": H4, "H5": H5, "H6": H6, "H7": H7, "H8": H8, "H9": H9, "H10": H10, "H11": H11, "H13": H13,
    "I1": I1, "I2": I2, "I3": I3, "I4": I4, "I5": I5,
    "K1": K1, "K2": K2, "K3": K3, "K4": K4, "K6": K6, "K8": K8, "K12": K12, "K13": K13, "K15": K15, "K16": K16,
    "BM1": BM1, "BU1": BU1, "BU4": BU4, "CM7": CM7, "CM12": CM12,
}


def bad_publishes():
    """(row, change, words): made anew for each test, as each holds the answers still to be given."""
    return [
        ("I3", {"autocad_publish_pdf": publishes(([A4, A3], {}))}, "count 2"),
        ("BU1", {"autocad_publish_pdf": publishes((PAGES, {}), (PAGES, {"replaced": False}))}, "replaced False"),
        ("BU4", {"autocad_publish_pdf": publishes((PAGES, {}), '{"published": true}')}, "expected a refusal"),
    ]


BAD = [
    ("J7", {"autocad_send_command": {"sent": "_CIRCLE", "command_active": True}}, "names no ended command"),
    ("J7", {"autocad_run_lisp": seq(ENDED, {"result": None})}, "was disturbed"),
    ("J8", {"lc.by_hand_read": looks(100, 900, 900)}, "came back 800 off"),
    ("J8", {"lc.by_hand_read": looks(100, 100)}, "nothing is proven"),
    ("G1", {"lc.read_props": {**ENDS, "EndTangent": unit(-1000, -800)}}, "end of the curve"),
    ("G2", {"autocad_run_lisp": lisp("((1.0 0.0 0.0) (0.0 1.0 0.0))")}, "not smooth"),
    ("G3", {"autocad_get_entity": g3(0)}, "centred on the points"),
    ("G4", {"autocad_get_entity": seq(g4(0), g4(0))}, "not 200 to one side each"),
    ("G5", {"autocad_get_entity": by_handle(WIPES | {"W1": box([5, 5, 0], [1200, 450, 0]) | {"type": "wipeout"}})},
     "endpoint snap on"),
    ("G6", {"autocad_get_variable": {"value": 1}}, "WIPEOUTFRAME reads 1"),
    ("G7", {"autocad_run_lisp": lisp("(36 36)")}, "one Attach and one Overlay"),
    ("G8", {"autocad_get_entity": box([0, 0, 0], [1000, 1000, 0])}, "after reload"),
    ("G9", {"lc.exists": True}, "detach left"),
    ("G12", {"autocad_run_lisp": lisp("(12.0 -3.0)")}, "dashes read"),
    ("H2", {"lc.exists": True}, "left a step"),
    ("H3", {"lc.read_props": {"Volume": ROUNDED}}, "after one Ctrl+Z"),
    ("H4", {"autocad_fillet_solid_edges": {"volume_after": 1}}, "expected a refusal"),
    ("H5", {"autocad_list_solid_faces_and_edges": h5_listing(537_600)}, "whole bottom face"),
    ("H6", {"lc.read_props": {"Volume": 18_000_000.0}}, "open-top box"),
    ("H7", {"autocad_get_entity": box(at("H7", -500, -300, 0), at("H7", 500, 300, 400))}, "pulled up"),
    ("H8", {"autocad_get_entity": box([0, 0, 0], [1, 1, 400]) | {"type": "3dsolid"}}, "not 0 to 500"),
    ("H9", {"autocad_get_entity": h9_box(0, 30)}, "neither 20"),
    ("H10", {"autocad_run_lisp": lisp(points(CORNERED))}, "the clip has"),
    ("H10", {"autocad_run_lisp": lisp(points(CHORD))}, "not the outline with its arc"),
    ("H11", {"lc.block_inserts": [turned_tile(0, 0, 0.0)]}, "not 45"),
    ("H13", {"autocad_fillet_solid_edges": {"volume_after": 1}}, "expected a refusal"),
    ("I1", {"autocad_xref_tree": tree("loaded")}, "the renamed one reads loaded"),
    ("I2", {"autocad_drawing_report": report(4)}, "model space 4"),
    ("I4", {"lc.file_stamp": (10, 1.0)}, "a PDF was written"),
    ("I3", {"autocad_publish_pdf": "Error: Nothing was published: AutoCAD could not plot."}, "could not plot"),
    ("I5", {"autocad_publish_pdf": UNSAVED}, "not by the Publish padlock"),
    ("K1", {"autocad_list_lights": lights(**(POINT | {"intensity": 750.0}))}, "intensity reads 750"),
    ("K2", {"autocad_run_lisp": lisp(numbers([math.radians(20), math.radians(30)]))}, "WRITE IT DOWN"),
    ("K3", {"autocad_list_lights": lights(**SUN_LIKE, direction=[0, 0, -1])}, "not from the position"),
    ("K4", {"autocad_add_light": {"handle": "L"}}, "the warning is: none"),
    ("K6", {"autocad_list_lights": lights(kelvin=3000.0, filter_rgb=[0, 120, 255])}, "kelvin reads 3000"),
    ("K8", {"lc.read_props": {"Material": "ByLayer"}}, "material reads ByLayer"),
    ("K12", {"autocad_list_materials": materials("LC-K12", "first")}, "replace did not change"),
    ("K13", {"lc.view": seq(SAVED, AWAY, AWAY)}, "VIEWDIR"),
    ("K15", {"autocad_run_lisp": matrix(1, 1)}, "diffuse map reads"),
    ("K16", {"autocad_run_lisp": HELD}, "still holds the old image"),
    ("BM1", {"autocad_create_layer": said("NOTHING CHANGED - the layer is there already")}, "the first line is not"),
    ("CM7", {"autocad_get_variable": {"value": "LC-CM7-SHEET"}}, "not Model"),
    ("CM12", {"lc.exists": True}, "a read left a step"),
    ("BM1", {"autocad_create_layer": said("DONE - layer BM-NEW created; 1 added")}, "before_after has no row"),
]

# The publishing fakes are stateful, so each play gets its own.
FRESH = {"I3": lambda: publishes(([A4, A3, A2], {})), "BU1": lambda: publishes((PAGES, {}), (PAGES, {"replaced": True})),
         "BU4": lambda: publishes((PAGES, {}), READ_ONLY)}


def rows():
    good = {row: (answers | {"autocad_publish_pdf": FRESH[row]()} if row in FRESH else answers)
            for row, answers in GOOD.items()}
    return Rows(checks, good, BAD + bad_publishes(), [])


@pytest.mark.parametrize("row", sorted(GOOD))
def test_a_right_answer_passes(monkeypatch, row):
    verdict = rows().play(monkeypatch, row)
    assert verdict.passed, verdict.evidence


@pytest.mark.parametrize("index", range(len(BAD) + 3))
def test_a_wrong_answer_fails(monkeypatch, index):
    recordings = rows()
    row, change, words = recordings.bad[index]
    verdict = recordings.play(monkeypatch, row, change)
    assert not verdict.passed and not verdict.refused, f"{row}: {verdict.evidence}"
    assert words in verdict.evidence, f"{row}: {verdict.evidence}"


def test_every_row_with_a_script_has_both():
    rows().complete()


def test_every_row_of_the_covered_groups_is_measured_or_has_its_reason():
    elsewhere = {check.row for name in ("live_check_judged", "live_check_older_ad", "live_check_older_pc")
                 for check in load(name).CHECKS if check.group in ("G", "K", "BU", "CM")}
    covered = {check.row for check in checks.CHECKS} | set(checks.BY_EYE) | elsewhere
    want = {"G": 12, "H": 13, "I": 8, "K": 16, "BM": 1, "BU": 7, "CM": 14}
    for group, last in want.items():
        assert {f"{group}{n}" for n in range(1, last + 1)} <= covered, group
    assert not {check.row for check in checks.CHECKS} & set(checks.BY_EYE)


def test_a_pdf_that_keeps_its_pages_packed_is_not_run(monkeypatch):
    def packed(path, layouts=None, overwrite=False):
        Path(path).write_bytes(b"%PDF-1.7\n<</Type /ObjStm>>\n")
        return {"published": True, "count": 3, "sheets": layouts}

    verdict = rows().play(monkeypatch, "I3", {"autocad_publish_pdf": packed})
    assert verdict.refused, verdict.evidence
    assert "cannot count them" in verdict.evidence


def test_wipeout_snaps_are_put_back_when_the_call_fails(monkeypatch):
    verdict = rows().play(monkeypatch, "G5", {"autocad_add_wipeout": "Error: AutoCAD would not"})
    assert not verdict.passed
    assert verdict.called("lc.by_hand_variable") == [{"name": "OSMODE", "value": 1}, {"name": "OSMODE", "value": 4133}]
