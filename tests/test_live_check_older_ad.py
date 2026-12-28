"""The oldest rows that had no script judge a right answer as right and a wrong one as wrong, without AutoCAD.

The recordings are written from the tools' own answer shapes; none of them was taken from a real AutoCAD. A key
"my.<name>" stands in for one of the module's own readers.
"""

from __future__ import annotations

import inspect
import json
import struct
import types
import zlib
from pathlib import Path

import pytest
from live_fakes import Sequence, load, seq
from live_rows import Rows, outline, png, shots

from autocad_mcp.core.releases import RELEASES

checks = load("live_check_older_ad")
lc = load("live_common")

TYPED = "autocad_run_lisp"


def lisp(text):
    return {"result": text, "timed_out": False}


def at(row, x, y, z=None):
    o = lc.origin(row)
    return [o[0] + x, o[1] + y] if z is None else [o[0] + x, o[1] + y, z]


def stand_in(real, value):
    """One of the module's own readers, answering from the recording: once a call, or worked out from the arguments."""
    left = list(value.items) if isinstance(value, Sequence) else None
    signature = inspect.signature(real)

    async def fake(*args, **kwargs):
        given = {k: v for k, v in signature.bind(*args, **kwargs).arguments.items() if k != "ctx"}
        if left is not None:
            assert left, f"{real.__name__} was called more often than the recording has answers for"
            return left.pop(0)
        return value(**given) if callable(value) else value

    return fake


class Mine(Rows):
    def play(self, monkeypatch, row, change=None, **padlocks):
        recording = {**self.good[row], **(change or {})}
        for key in [k for k in recording if k.startswith("my.")]:
            name = key[3:]
            monkeypatch.setattr(checks, name, stand_in(getattr(checks, name), recording.pop(key)))
        whole, self.good = self.good, {**self.good, row: recording}
        try:
            return super().play(monkeypatch, row, None, **padlocks)
        finally:
            self.good = whole


def drawn(operations, space="model"):
    return {"created": len(operations), "handles": [f"D{n}" for n in range(len(operations))]}


NO = "Error: "
SHEETS = {"autocad_create_layout": {"created": True}, "autocad_add_viewport": {"handle": "9F"}, "lc.by_hand_variable": "Model"}

GOOD: dict = {}
BAD: list = []
NOT_RUN: list = []

# -- draw order, breaks, a viewport freeze ----------------------------------

# Handles 10 to 13 as drawn; the draw order table names (object, the handle it sorts by).
BOTTOM = "((13 10) (10 11) (11 12) (12 13))"  # hatch, low, high, outline
UNDER = "((10 10) (13 11) (11 12) (12 13))"  # low, hatch, high, outline
ABOVE = BOTTOM
ORDERED = {"autocad_draw_order": {"moved": 1}, "autocad_add_hatch": {"handle": "13"},
           "autocad_batch_draw": {"created": 3, "handles": ["10", "11", "12"]}}
GOOD["AA14"] = {**SHEETS, **ORDERED, TYPED: seq(*(lisp(t) for t in ["none", BOTTOM, UNDER, ABOVE] * 2))}
BAD += [
    ("AA14", {TYPED: seq(*(lisp(t) for t in ["none", "none"]))}, "not the first"),
    ("AA14", {TYPED: seq(*(lisp(t) for t in ["none", BOTTOM, ABOVE]))}, "not just below it"),
    ("AA14", {TYPED: seq(*(lisp(t) for t in ["none", BOTTOM, UNDER, UNDER]))}, "not just above it"),
    ("AA14", {TYPED: seq(*(lisp(t) for t in ["none", BOTTOM, UNDER, ABOVE, "none", "none"]))}, "LC-AA14: the hatch sent back"),
]
NOT_RUN.append(("AA14", {TYPED: lisp(BOTTOM)}, "nothing to send back"))


def dimension_lines(y, *gaps, size=3.75):
    ends = [0.0, *(v for x in gaps for v in (x - size / 2, x + size / 2)), 2000.0]
    pieces = [[[a, y], [b, y]] for a, b in zip(ends[::2], ends[1::2], strict=True)]
    return [*pieces, [[0, 0], [0, y]], [[2000, 0], [2000, y]]]


def ab4(broken=(600, 1400), moved=(800, 1400), closed=(), size=3.75):
    """The dimension's lines at each read: two whole, two broken, two after the move, the locked one, two, two closed."""
    both = (500, -500)
    reads = [dimension_lines(y) for y in both] + [dimension_lines(y, *broken, size=size) for y in both]
    reads += [dimension_lines(y, *moved, size=size) for y in both] + [dimension_lines(1300)]
    reads += [dimension_lines(y, *moved, size=size) for y in both] + [dimension_lines(y, *closed) for y in both]
    return seq(*reads)


NOT_A_DIM = NO + "1F is a line, not a dimension. Nothing was typed."
LOCKED_DIM = NO + "The dimension 2C is on the locked layer LC-AB4-LOCKED, and DIMBREAK cannot pick it. Nothing was typed."
GOOD["AB4"] = {
    "autocad_add_dimension": seq({"handle": "2A"}, {"handle": "2B"}, {"handle": "2C"}),
    "autocad_batch_draw": drawn, TYPED: lisp("*D7"), "my._read_lines_in": ab4(),
    "autocad_break_dimensions": seq({"broken": ["2A", "2B"]}, NOT_A_DIM, LOCKED_DIM, {"unbroken": ["2A", "2B"]}),
    "autocad_get_variable": {"value": 0}, "autocad_move_entities": {"moved": 1},
    "lc.by_hand_layer": None, "lc.by_hand_lock": None,
}
BAD += [
    ("AB4", {"my._read_lines_in": ab4(broken=())}, "after the break"),
    ("AB4", {"my._read_lines_in": ab4(moved=(600, 1400))}, "after a pipe was moved 200"),
    ("AB4", {"my._read_lines_in": ab4(closed=(800,))}, "still has a gap"),
    ("AB4", {"autocad_get_variable": {"value": 1}}, "still in a command"),
    ("AB4", {"autocad_break_dimensions": seq({"broken": ["2A", "2B"]}, {"broken": ["2A", "D0"]})}, "expected a refusal"),
    ("AB4", {"autocad_break_dimensions": seq({"broken": ["2A", "2B"]}, NOT_A_DIM, NO + "It is somewhere else.")}, "locked layer"),
]

GOOD["AB8"] = {
    **SHEETS, "lc.by_hand_layer": None, "autocad_batch_draw": drawn, "my._by_hand_freeze_in": ["DUCT"],
    "autocad_merge_layers": {"moved": 2, "removed": ["DUCT"], "kept": []},
    "lc.read_props": {"Layer": "M-DUCT"}, "lc.names_in": ["0", "M-DUCT"],
}
KEPT = {"moved": 2, "removed": [], "kept": [{"layer": "DUCT", "why": "AutoCAD would not remove it; a viewport still uses it"}]}
BAD += [
    ("AB8", {"lc.read_props": {"Layer": "DUCT"}}, "the two ducts are on"),
    ("AB8", {"lc.names_in": ["0", "DUCT", "M-DUCT"]}, "it says DUCT was removed"),
    ("AB8", {"autocad_merge_layers": {**KEPT, "kept": []}, "lc.names_in": ["DUCT"]}, "removed []"),
]
NOT_RUN.append(("AB8", {"my._by_hand_freeze_in": []}, "could not freeze DUCT"))


def test_ab8_a_layer_kept_with_its_reason_passes_too(monkeypatch):
    verdict = PLAYED.play(monkeypatch, "AB8", {"autocad_merge_layers": KEPT, "lc.names_in": ["0", "DUCT", "M-DUCT"]})
    assert verdict.passed and "a viewport still uses it" in verdict.evidence


# -- attributes -------------------------------------------------------------

VALVES = ["A1", "A2", "A3", "A4"]


def attributes(state, low=880.0):
    """What ac3 reads: the four before, after the dry run, after the sync, the four FLOW places, after the undo."""
    def one(n, now):
        own = {"TAG": {"text": f"V-10{n + 1}", "at": [1000.0 * n, 1000.0, 0.0], "field": False}}
        if now == "old":
            return {**own, "SIZE": {"text": "DN50", "at": [1000.0 * n, 940.0, 0.0], "field": False}}
        return {**own, "FLOW": {"text": "2.5 l/s", "at": [1000.0 * n, low, 0.0], "field": False}}

    return seq(*(one(n, now) for now in state for n in range(4)))


def synced(drop=("SIZE",), touched=4):
    rows = [{"handle": h, "keep": {"TAG": f"V-10{n + 1}"}, "add": {"FLOW": "2.5 l/s"}, "drop": list(drop)} for n, h in enumerate(VALVES)]
    return {"touched": touched, "inserts": rows}


GOOD["AC3"] = {
    "autocad_batch_draw": drawn, "autocad_make_block": {"created": True}, "my._by_hand_definition": None,
    "autocad_insert_block": seq(*({"handle": h} for h in VALVES)), "lc.objects": 5,
    "my._read_attributes": attributes(["old", "old", "new", "new", "old"]),
    "autocad_sync_attributes": lambda block, dry_run=False: synced(), "lc.by_hand_undo": None,
}
BAD += [
    ("AC3", {"my._read_attributes": attributes(["old", "new"])}, "the dry run changed"),
    ("AC3", {"autocad_sync_attributes": lambda block, dry_run=False: synced(drop=())}, "the dry run says of V-101"),
    ("AC3", {"my._read_attributes": attributes(["old", "old", "old"])}, "after the sync the four carry"),
    ("AC3", {"my._read_attributes": attributes(["old", "old", "new", "new"], low=940.0)}, "not 120 under"),
    ("AC3", {"my._read_attributes": attributes(["old", "old", "new", "new", "new"])}, "after one Ctrl+Z"),
]


def tags(moved, texts=("T-1", "T-2", "T-3")):
    rows = [{"LC_TAG": {"text": f"T-{n + 1}", "at": [5000.0 * n, 0.0, 0.0], "field": False}} for n in range(3)]
    rows += [{"LC_TAG": {"text": t, "at": [5000.0 * n + moved[0], moved[1], 0.0], "field": False}} for n, t in enumerate(texts)]
    return seq(*rows)


CHOICE = {"properties": [{"name": "Size", "value": "S", "allowed": ["S", "M"], "read_only": False}]}
GOOD["AC4"] = {
    "lc.dynamic_block_files": ["a.dwg"], "autocad_import_from_drawing": {"imported": ["Bolt"]}, "my._by_hand_definition": None,
    "autocad_insert_block": seq({"handle": "B1"}, {"handle": "B2"}, {"handle": "B3"}), "autocad_get_dynamic_properties": CHOICE,
    "autocad_set_dynamic_properties": {"changed": {"Size": "M"}}, "lc.stored_block": "*U4", "my._read_attributes": tags((120, -80)),
    "autocad_sync_attributes": {"touched": 3}, "lc.read_props": {"XEffectiveScaleFactor": 1.0},
}
BAD += [
    ("AC4", {"autocad_sync_attributes": {"touched": 2}}, "touched 2"),
    ("AC4", {"my._read_attributes": tags((0, 0))}, "T-1 moved by"),
    ("AC4", {"my._read_attributes": tags((120, -80), ("T-0", "T-0", "T-0"))}, "after the sync the three read"),
]
NOT_RUN.append(("AC4", {"lc.dynamic_block_files": []}, "no dynamic block"))


def pumps(plain=150.0, shut=0.0, field=True, text="2026"):
    def tag(x, y, words, holds=False):
        return {"TAG": {"text": words, "at": [x, y, 0.0], "field": holds}}

    return seq(tag(1000.0, 0.0, "P-1"), tag(2000.0, 0.0, "P-2"), tag(3000.0, 0.0, "2026", True),
               tag(1000.0, plain, "P-1"), tag(2000.0, shut, "P-2"), tag(3000.0, 0.0, text, field))


LEFT = {"touched": 2, "skipped": [{"handle": "C2", "why": "its layer 'LC-AC5-LOCKED' is locked: unlock it first"}],
        "synced": {"kept_as_they_were": 1}}
GOOD["AC5"] = {
    "autocad_batch_draw": drawn, "autocad_make_block": {"created": True}, "lc.by_hand_layer": None, "my._by_hand_definition": None,
    "autocad_insert_block": seq({"handle": "C1"}, {"handle": "C2"}, {"handle": "C3"}), "lc.by_hand_attribute": {},
    "lc.by_hand_lock": None, "my._read_attributes": pumps(), "autocad_sync_attributes": LEFT,
}
BAD += [
    ("AC5", {"autocad_sync_attributes": {**LEFT, "touched": 3, "skipped": []}}, "touched 3"),
    ("AC5", {"autocad_sync_attributes": {**LEFT, "synced": {"kept_as_they_were": 0}}}, "kept_as_they_were is 0"),
    ("AC5", {"my._read_attributes": pumps(plain=0.0)}, "the plain one reads"),
    ("AC5", {"my._read_attributes": pumps(shut=150.0)}, "on the locked layer went from"),
    ("AC5", {"my._read_attributes": pumps(field=False)}, "attribute with the field went from"),
]
NOT_RUN.append(("AC5", {"my._read_attributes": lambda handle: {"TAG": {"text": "x", "at": [0, 0, 0], "field": False}}}, "no field"))


# -- a date in a sheet, objects from another drawing's sheet ------------------


def table_from(path, position, link):
    """The tool's own reading of the workbook the row wrote."""
    from autocad_mcp.acad import table_cells, xlsx

    planned = table_cells.grid_from_sheet(xlsx.read(Path(path).read_bytes())["Sheet1"], None)
    assert planned["grid"][1] == ["P-1", "", "new"]
    return {"created": True, "handle": "T1", "linked": False, "excel_converted": planned["converted"]}


def cells(*texts):
    return {"cells": [{"text": t} for t in texts]}


GOOD["AC10"] = {"autocad_table_from_excel": table_from, "lc.table_facts": cells("P-1", "", "new")}
BAD += [
    ("AC10", {"autocad_table_from_excel": {"created": True, "handle": "T1", "linked": False}}, "excel_converted lists []"),
    ("AC10", {"autocad_table_from_excel": {"created": True, "handle": "T1", "linked": True}}, "linked True"),
    ("AC10", {"lc.table_facts": cells("P-1", "46012", "new")}, "second row reads"),
]


def other(folder, name="other.dwg"):
    return f"C:/x/{folder}/{name}"


ARRIVED = {
    "E1": {"type": "block", "block_name": "LC-AC16-SKID", "insertion_point": [120, 70, 0]},
    "E2": {"type": "line", "start": [160, 80, 0], "end": [220, 80, 0]},
}
GOOD["AC16"] = {
    **SHEETS, "lc.other_drawing": other, "lc.tabs": ["Layout1", "Layout2"], "autocad_batch_draw": drawn,
    "autocad_make_block": {"created": True}, "autocad_insert_block": {"handle": "S1"},
    "my._read_owner": lambda handle: "LC-AC16" if handle.startswith("E") else "Layout1", "lc.objects": 0,
    "autocad_copy_from_drawing": {"copied": 2, "handles": ["E1", "E2"]}, "autocad_get_entity": lambda handle: ARRIVED[handle],
    "lc.names_in": ["0", "M-EQPT"],
}
BAD += [
    ("AC16", {"my._read_owner": lambda handle: "Model" if handle.startswith("E") else "Layout1"}, "not on plan.dwg's sheet"),
    ("AC16", {"lc.objects": seq(0, 2)}, "model space as well"),
    ("AC16", {"autocad_get_entity": lambda handle: {**ARRIVED[handle], "insertion_point": [20, 20, 0]}}, "not at 120,70"),
    ("AC16", {"autocad_copy_from_drawing": {"copied": 1, "handles": ["E1"]}}, "copied 1"),
]

# -- reads, showing, diagnosing, an unasked erase -------------------------------

READS = ["begin autocad_list_entities (Read)", "undo paused for a read on Drawing2.dwg", "undo resumed (end)"]
BOX = shots(outline(5, 5, 20, 10))
EMPTY = shots(png([[255] * 40 for _ in range(24)]))
MODEL = {"Model": {"ConfigName": "None", "PlotRotation": 0}}
GOOD["A31"] = {
    "lc.by_hand_line": "L0", "lc.objects": seq(1, 31, 31, 31, 1), "lc.page_setups": MODEL, "lc.addin_log_lines": seq(["old"], ["old", *READS * 3]),
    "autocad_batch_labels": lambda height, labels: {"created": len(labels)}, "autocad_list_entities": {"count": 31},
    "autocad_get_variable": {"value": 1}, "autocad_preview": BOX, "lc.by_hand_undo": None, "lc.exists": seq(True, False),
}
BAD += [
    ("A31", {"lc.objects": seq(1, *[31] * 7)}, "5 U after three reads leaves 31 objects"),
    ("A31", {"lc.objects": seq(1, 31, 31, 16)}, "leaves 16 objects"),
    ("A31", {"lc.exists": seq(False)}, "took the line drawn before them as well"),
    ("A31", {"lc.exists": seq(True, True)}, "it undid a read"),
    ("A31", {"autocad_preview": EMPTY}, "the preview is empty"),
    ("A31", {"lc.page_setups": seq(MODEL, {"Model": {"PlotRotation": 1}})}, "page setup of the Model tab changed"),
    ("A31", {"lc.addin_log_lines": seq([], [*READS * 2, READS[1], "undo resumed (deadline)"])}, "'undo resumed (end)' 2 times"),
]


def seen(x, y, high):
    return {"VIEWCTR": [x, y, 0.0], "VIEWSIZE": high}


GOOD["M1"] = {
    "autocad_batch_draw": drawn, "lc.by_hand_line": "L0", "autocad_zoom": {"zoomed": "window"}, "lc.objects": 4,
    "lc.view": seq(seen(90500, 90500, 1000), seen(500, 0, 780)), "autocad_get_variable": {"value": [1600, 800]},
    "autocad_show": {"shown": 3, "isolated": False, "not_found": [], "not_selectable": []},
    "autocad_get_selection": {"count": 3, "handles": ["D2", "D0", "D1"]}, "lc.by_hand_undo": None,
    "lc.exists": seq(True, True, True, True, False),
}
BAD += [
    ("M1", {"lc.view": seen(90500, 90500, 1000)}, "not over the three circles"),
    ("M1", {"lc.view": seq(seen(9e4, 9e4, 1000), seen(500, 0, 9000))}, "not zoomed to"),
    ("M1", {"autocad_get_selection": {"handles": ["D0", "D1"]}}, "not the three circles"),
    ("M1", {"lc.objects": seq(4, 5)}, "changed the drawing"),
    ("M1", {"lc.exists": seq(True, True, False, True)}, "took a circle away"),
]

HIDES = [[True, True, True, False], [True] * 4, [True, True, True, False], [True] * 4]
GOOD["M2"] = {
    "autocad_batch_draw": seq({"created": 3, "handles": ["D0", "D1", "D2"]}, {"created": 1, "handles": ["D9"]}),
    "autocad_show": lambda handles=None, isolate=False, end_isolation=False:
        {"isolation_ended": True} if end_isolation else {"shown": 3, "isolated": isolate},
    "my._read_visible": seq(*HIDES), "autocad_preview": seq(EMPTY, BOX, EMPTY, BOX), "autocad_status": {},
    "lc.save_active": None, "lc.open_drawing": "lc-m2.dwg",
}
BAD += [
    ("M2", {"my._read_visible": [False, True, True, False]}, "hid one of them"),
    ("M2", {"my._read_visible": HIDES[0], "autocad_preview": EMPTY}, "after end_isolation not everything is back"),
    ("M2", {"my._read_visible": seq(*HIDES[:3], HIDES[0])}, "opened again, not everything shows"),
]
NOT_RUN.append(("M2", {"my._read_visible": [True] * 4, "autocad_preview": BOX}, "look at the screen"))


def diagnosis(health="HEALTHY", plugin=RELEASES[-1][0], version="26.0s (LMS Tech)", fix=()):
    line = f"AutoCAD {version} (process 12) is connected, plug-in {plugin}."
    return json.dumps({"health": health, "server_version": "1.12.0", "to_fix": list(fix),
                       "autocads_connected": [{"pid": 12, "acad_version": version, "plugin_version": plugin}] if plugin else [],
                       "checks": [{"check": "AutoCAD connected", "state": "PASS", "detail": line}] if version else []})


GOOD["M8"] = {"resources.diagnose_heron": diagnosis()}
BAD += [
    ("M8", {"resources.diagnose_heron": diagnosis(plugin="")}, "no connected AutoCAD"),
    ("M8", {"resources.diagnose_heron": diagnosis(version="")}, "gives no AutoCAD version"),
]
NOT_RUN.append(("M8", {"resources.diagnose_heron": diagnosis("WARNING", fix=["Close and restart AutoCAD to load it."])}, "Close and restart"))

NOTE = "1 object(s) were erased while this job ran (1 line), and they stay erased without asking: the erase question is off in Heron's Settings."


def erased(counts="0 added, 0 changed, 1 erased", note=NOTE):
    return f"DONE - {counts}.\n\n" + json.dumps({"deleted": 1, "heron_note": note})


GOOD["N11"] = {"lc.by_hand_line": "L1", "autocad_delete_entities": erased(), "lc.by_hand_undo": None, "lc.exists": seq(False, True)}
BAD += [
    ("N11", {"lc.exists": True}, "the line is still there"),
    ("N11", {"autocad_delete_entities": erased("0 added, 1 changed, 1 erased")}, "the first line is"),
    ("N11", {"autocad_delete_entities": erased(note="1 object(s) were erased.")}, "does not say it was not asked"),
    ("N11", {"lc.exists": seq(False, False)}, "did not bring the line back"),
]

# -- viewports, plots and page setups -------------------------------------------

LOCKED = {"CustomScale": 0.02, "DisplayLocked": True}
GOOD["D17"] = {
    **SHEETS, "autocad_batch_draw": drawn, "lc.by_hand_into_viewport": None, "lc.by_hand_set": {}, "autocad_zoom": {"zoomed": "window"},
    "lc.view": seq(*[seen(2500, 2000, 5000)] * 2, seen(250, 200, 400)),
    "lc.read_props": seq(LOCKED, LOCKED, {"CustomScale": 0.25, "DisplayLocked": False}),
}
BAD += [
    ("D17", {"lc.read_props": seq(LOCKED, {"CustomScale": 0.25, "DisplayLocked": True})}, "the locked viewport went from"),
    ("D17", {"lc.view": seq(seen(2500, 2000, 5000), seen(250, 200, 5000))}, "the locked viewport's view went from"),
    ("D17", {"lc.read_props": {"CustomScale": 0.02, "DisplayLocked": False}}, "not locked to begin with"),
]
NOT_RUN.append(("D17", {"lc.read_props": LOCKED}, "says nothing about the lock"))


def test_d17_a_refused_zoom_passes_too(monkeypatch):
    verdict = PLAYED.play(monkeypatch, "D17", {"autocad_zoom": NO + "The viewport is locked."})
    assert verdict.passed and "the zoom was refused" in verdict.evidence


def plotted(page, clip, *paths):
    """The tool's answer after it wrote a PDF the way AutoCAD's own plotter does: tenths of a point, a clip path, plain lines."""
    def path(points, end):
        (x, y), *rest = [(round(a * 10), round(b * 10)) for a, b in points]
        return "\n".join([f"{x} {y} m", *(f"{a} {b} l" for a, b in rest), end])

    def ring(low, high):
        return [low, (high[0], low[1]), high, (low[0], high[1]), low]

    words = "\n".join(["0.1 0 0 0.1 0 0 cm", "q", path(ring(*clip), "W n"), "8 w", *(path(p if len(p) > 2 else ring(*p), "S") for p in paths), "Q"])

    def write(**asked):
        head = f"%PDF-1.7\n1 0 obj << /Type /Page /MediaBox [0 0 {page[0]} {page[1]}] >> endobj\n".encode()
        Path(asked["path"]).write_bytes(head + b"stream\r\n" + zlib.compress(words.encode()) + b"\r\nendstream\n%%EOF")
        return {"layout": "LC-D20", "area": asked["area"]}

    return write


def view_plot(low=(1000, 500), high=(3000, 1500), by=0.5):
    """An A3 page whose clip is this window of the drawing, with the frame and the two long lines of D19."""
    def on(x, y):
        return ((x - low[0]) * by + 50, (y - low[1]) * by + 50)

    return plotted((1191, 842), (on(*low), on(*high)), (on(1200, 700), on(2800, 1300)),
                   [on(-9000, 1000), on(0, 1000), on(13000, 1000)], [on(2000, -9000), on(2000, 0), on(2000, 11000)])


GOOD["D19"] = {
    **SHEETS, "autocad_batch_draw": drawn, "autocad_save_view": {"saved": True}, "autocad_export": view_plot(),
    "lc.read_props": {"Width": 200.0, "Height": 100.0}, "lc.by_hand_into_viewport": None, "lc.view": seen(2000, 1000, 1000),
}
BAD += [
    ("D19", {"autocad_export": view_plot((0, 0), (4000, 2000))}, "not the saved view"),
    ("D19", {"autocad_export": view_plot((1500, 500), (3500, 1500))}, "not the saved view"),
    ("D19", {"lc.view": seen(2000, 1000, 1500)}, "the viewport shows"),
    ("D19", {"lc.view": seen(2100, 1000, 1000)}, "the viewport shows"),
]
NOT_RUN.append(("D19", {"autocad_export": plotted((1191, 842), ((0, 0), (9, 9)))}, "look at it instead"))

MM = 72 / 25.4


def sheet_plot(page=(2384, 1684), by=MM):
    def ring(x, y, a, b):
        return ((x * by, y * by), (a * by, b * by))

    return plotted(page, ring(0, 0, 841, 594), ring(20, 20, 780, 540), ring(600, 20, 780, 80))


A1 = {"LC-D20": {"ConfigName": "DWG To PDF.pc3", "PlotType": 5}}
GOOD["D20"] = {**SHEETS, "autocad_batch_draw": drawn, "lc.page_setups": A1, "autocad_export": sheet_plot()}
BAD += [
    ("D20", {"autocad_export": sheet_plot((1224, 792))}, "not one A1"),
    ("D20", {"autocad_export": sheet_plot(by=MM * 0.97)}, "no 760 x 520 mm border"),
    ("D20", {"lc.page_setups": seq(A1, {"LC-D20": {"ConfigName": "None"}})}, "was not put back"),
]

VALUES = {"DIMSCALE": 33.0, "LTSCALE": 33.0, "PDSIZE": 7.0, "LUPREC": 3, "CANNOSCALE": "1:1"}
IN = [{"variable": v, "from": 1, "to": 2} for v in ("DIMSCALE", "LTSCALE", "PDSIZE", "LUPREC")]
OUT = [{"variable": "CANNOSCALE", "to": "1:33", "reason": "Invalid input"}]
GOOD["D22"] = {"autocad_get_variable": lambda name: {"value": VALUES[name]}, "autocad_drawing_setup": {"changed": IN, "failed": OUT}}
BAD += [
    ("D22", {"autocad_drawing_setup": {"changed": IN, "failed": []}}, "not CANNOSCALE alone"),
    ("D22", {"autocad_get_variable": lambda name: {"value": {**VALUES, "PDSIZE": 0.0}[name]}}, "the rest did not land"),
    ("D22", {"autocad_drawing_setup": {"changed": IN[:2], "failed": OUT}}, "'changed' lists"),
]
NOT_RUN.append(("D22", {"autocad_drawing_setup": {"changed": IN, "failed": []},
                        "autocad_get_variable": seq({"value": "1:1"}, {"value": "1:33"})}, "took 1:33"))

A3 = {"J5": {"ConfigName": "DWG To PDF.pc3", "CanonicalMediaName": "ISO_full_bleed_A3_(420.00_x_297.00_MM)"}}
GOOD["J5"] = {"autocad_create_layout": {"created": True}, "lc.tabs": ["Layout1", "Layout2", "J5"], "lc.page_setups": A3}
BAD += [
    ("J5", {"lc.tabs": ["Layout1", "Layout2"]}, "no tab J5"),
    ("J5", {"lc.page_setups": {"J5": {**A3["J5"], "ConfigName": "None"}}}, "its plotter is None"),
    ("J5", {"lc.page_setups": {"J5": {**A3["J5"], "CanonicalMediaName": "ANSI_A_(8.50_x_11.00_Inches)"}}}, "not A3"),
]


def cornered(wide, high, left=True, top=True):
    """An outline with one filled quarter of it, in a picture with some paper round it."""
    rows = [[255] * (wide + 20) for _ in range(high + 20)]
    for y in range(high):
        for x in range(wide):
            edge = y in (0, high - 1) or x in (0, wide - 1)
            filled = (x < wide // 4 if left else x >= wide - wide // 4) and (y < high // 3 if top else y >= high - high // 3)
            if edge or filled:
                rows[y + 10][x + 10] = 0
    return shots(png(rows))


GOOD["J6"] = {
    **SHEETS, "autocad_batch_draw": drawn, "autocad_add_hatch": {"handle": "H1"}, "my._by_hand_turn_sheet": None,
    "autocad_preview": cornered(150, 50), "lc.page_setups": {"LC-J6": {"PlotRotation": 1}},
}
BAD += [
    ("J6", {"autocad_preview": seq(cornered(150, 50), cornered(50, 150))}, "with the page setup at 90: the 300 x 100"),
    ("J6", {"autocad_preview": seq(cornered(150, 50), cornered(150, 50, False, False))}, "not top left"),
    ("J6", {"lc.page_setups": {"LC-J6": {"PlotRotation": 0}}}, "rotation is 0"),
]

# -- lights, a web file, an image on a face, AutoLISP's borrowed variables -------

PLACE = {"SUNSTATUS": 0, "LATITUDE": 37.795, "LONGITUDE": -122.394, "TIMEZONE": -8000}


def lights(lamp=True, block="LC-AE9-LAMP", inserts=3, spot=False, warning="", **sun):
    rows = [{"handle": "P1", "name": "LC-POINT", "on": True, "intensity": 1500.0, "intensity_unit": "cd"},
            {"handle": "S1", "name": "LC-SPOT", "on": spot, "intensity": 800.0, "intensity_unit": "lm"},
            {"handle": "B1", "name": "LC-LAMP 1", "on": lamp, "intensity": 600.0, "intensity_unit": "cd", "block": block, "inserts": inserts}]
    return {"lights": rows, "default_lighting": bool(warning), "warning": warning,
            "sun": {"on": False, "latitude": 37.795, "longitude": -122.394, "timezone": -8000, **sun}}


DEFAULT_ON = lights(warning="Default lighting is on (DEFAULTLIGHTING 1), so the viewport shows AutoCAD's own two lights")
DRAWN_LAMPS = {"lc.by_hand_variable": 2, "autocad_make_block": {"created": True}, "autocad_insert_block": {"handle": "I1"},
               "autocad_add_light": seq({"handle": "P1"}, {"handle": "S1"}, {"handle": "B1"})}
GOOD["AE9"] = {
    **DRAWN_LAMPS, "autocad_list_lights": seq(lights(), lights(), DEFAULT_ON, lights()),
    TYPED: seq(lisp("(LC-POINT 1)"), lisp("(LC-SPOT 0)"), lisp("(LC-LAMP 1 1)")), "autocad_get_variable": lambda name: {"value": PLACE[name]},
}
BAD += [
    ("AE9", {"autocad_list_lights": lights(spot=True)}, "LC-SPOT is listed as"),
    ("AE9", {"autocad_list_lights": lights(inserts=2)}, "LC-LAMP 1 is listed as"),
    ("AE9", {TYPED: lisp("(LC-POINT 0)")}, "in the drawing itself"),
    ("AE9", {"autocad_list_lights": lights(latitude=0.0)}, "the sun is listed as"),
    ("AE9", {"autocad_list_lights": seq(lights(), lights(), {**DEFAULT_ON, "warning": ""}, lights())}, "warning comes with 1: False"),
]

ON, DARK = lights(block="LC-AE11-LAMP"), lights(lamp=False, block="LC-AE11-LAMP")
GOOD["AE11"] = {**DRAWN_LAMPS, "autocad_list_lights": seq(ON, ON, DARK, ON), "autocad_switch_lights": {"changed": 1}, "lc.by_hand_undo": None,
                TYPED: lisp("(LC-LAMP 1 0)")}
BAD += [
    ("AE11", {"autocad_list_lights": ON}, "after turn_off the light in the block is"),
    ("AE11", {"autocad_list_lights": seq(ON, ON, {"lights": [{**row, "on": False} for row in DARK["lights"]]}, ON)}, "another light changed"),
    ("AE11", {"autocad_list_lights": seq(ON, ON, DARK, DARK)}, "after one Ctrl+Z"),
    ("AE11", {TYPED: lisp("(LC-LAMP 1 1)")}, "definition reads"),
]


def exposed(exposure, balance):
    return {"exposure": {"exposure": exposure, "white_balance": balance}}


def held_by(*values):
    """EXPVALUE and EXPWHITEBALANCE as AutoCAD gives them: before the call, then after it."""
    return seq(*({"value": v} for v in values))


GOOD["AE14"] = {
    "autocad_list_lights": seq(exposed(8.8, 6500.0), exposed(7.0, 4500.0)), "autocad_get_variable": held_by(8.8, 6500, 7.0, 4500),
    "autocad_set_render_exposure": {"exposure": {"from": 8.8, "to": 7.0}, "white_balance": {"from": 6500.0, "to": 4500.0}},
    "lc.by_hand_variable": 0,
}
NO_VARIABLE = NO + "This AutoCAD has no EXPVALUE: set it in the Render Environment & Exposure palette (RENDEREXPOSURE)."
BAD += [
    ("AE14", {"autocad_list_lights": exposed(8.8, 6500.0)}, "the light list says"),
    ("AE14", {"autocad_get_variable": held_by(8.8, 6500, 7.0, 6500)}, "AutoCAD's own variables are"),
    ("AE14", {"autocad_set_render_exposure": NO_VARIABLE}, "it was refused, and the exposure went from"),
    ("AE14", {"autocad_set_render_exposure": NO + "Something else."}, "not for RENDEREXPOSURE"),
]


def test_ae14_a_refusal_that_names_the_palette_passes_too(monkeypatch):
    nothing = {"autocad_set_render_exposure": NO_VARIABLE, "autocad_list_lights": exposed(None, None)}
    verdict = PLAYED.play(monkeypatch, "AE14", nothing)
    assert verdict.passed and "no variable for it" in verdict.evidence


def test_ae14_puts_back_what_autocad_held(monkeypatch):
    calls = PLAYED.play(monkeypatch, "AE14").called("lc.by_hand_variable")
    assert calls == [{"name": "EXPVALUE", "value": 8.8}, {"name": "EXPWHITEBALANCE", "value": 6500}]


def web_light(web_file, **light):
    """The file has to be there and be a whole photometric file when the tool is asked."""
    words = Path(web_file).read_text(encoding="ascii").split("TILT=NONE")[1].split()
    angles, planes = int(words[3]), int(words[4])
    assert len(words) == 13 + angles + planes + angles * planes
    return {"handle": "W1", "web_file": web_file}


WEB = {"handle": "W1", "kind": "web", "intensity": 1000.0, "intensity_unit": "lm", "position": [0, 0, 3000], "target": [0, 0, 2999]}
GOOD["K5"] = {"lc.by_hand_variable": 2, "autocad_add_light": web_light, "autocad_list_lights": {"lights": [WEB]}}
BAD += [
    ("K5", {"autocad_add_light": {"handle": "W1", "web_file": ""}}, "holds the file none"),
    ("K5", {"autocad_list_lights": {"lights": [{**WEB, "kind": "point"}]}}, "listed as a point light"),
    ("K5", {"autocad_list_lights": {"lights": [{**WEB, "target": [0, 0, 3001]}]}}, "stands or aims wrong"),
]


def coloured(*stripes):
    """A little colour PNG: one white row, then rows of these colours side by side."""
    def part(kind, content):
        return struct.pack(">I", len(content)) + kind + content + struct.pack(">I", zlib.crc32(kind + content))

    row = b"\0" + b"".join(bytes(c) * 8 for c in stripes)
    raw = b"\0" + b"\xff" * (len(row) - 1) + row * 9
    head = struct.pack(">IIBBBBB", 8 * len(stripes), 10, 8, 2, 0, 0, 0)
    return shots(types.SimpleNamespace(data=b"\x89PNG\r\n\x1a\n" + part(b"IHDR", head) + part(b"IDAT", zlib.compress(raw)) + part(b"IEND", b"")))


PAPER, RED, GREEN, GREY = (255, 255, 255), (180, 25, 25), (25, 150, 25), (130, 130, 130)
GOOD["K9"] = {
    "autocad_add_solid": {"handle": "K1"}, "autocad_create_material": {"created": True}, "autocad_apply_material": {"applied": 1},
    "lc.read_props": seq({"Material": "LC-K9-PLAIN"}, {"Material": "Teak"}), "autocad_set_3d_view": {"visual_style": "realistic"},
    "autocad_preview": seq(coloured(PAPER, RED, RED), coloured(PAPER, RED, GREEN)),
}
BAD += [
    ("K9", {"autocad_preview": seq(coloured(PAPER, RED, RED), coloured(PAPER, GREY, GREY))}, "is not on the faces"),
    ("K9", {"autocad_preview": coloured(PAPER, RED, RED)}, "0% green"),
]
NOT_RUN.append(("K9", {"autocad_preview": coloured(PAPER, GREY, GREY)}, "does not come out red"))


def test_the_two_coloured_image_is_half_red_and_half_green(tmp_path):
    path = checks._two_colours(tmp_path / "x.png")
    assert checks._tints(Path(path).read_bytes()) == (0.5, 0.5)


BEFORE = {"OSMODE": 4133, "USERS1": "LC-Q4 one", "USERS2": "LC-Q4 two"}
GOOD["Q4"] = {
    "lc.by_hand_layer": None, "lc.by_hand_variable": "", "autocad_get_variable": lambda name: {"value": BEFORE[name]},
    TYPED: seq(lisp("3"), lisp("3"), {"result": None, "timed_out": False, "lisp_error": "bad argument type"}),
}
BAD += [
    ("Q4", {"autocad_get_variable": lambda name: {"value": {**BEFORE, "OSMODE": 0}[name]}}, "after a layer switched off they read"),
    ("Q4", {"autocad_get_variable": lambda name: {"value": {**BEFORE, "USERS1": "HERON-PENDING"}[name]}}, "HERON-PENDING"),
    ("Q4", {TYPED: {"result": None, "timed_out": True}}, "a layer switched off answered"),
]

PLAYED = Mine(checks, GOOD, BAD, NOT_RUN)


@pytest.mark.parametrize("row", sorted(GOOD))
def test_a_right_answer_passes(monkeypatch, row):
    verdict = PLAYED.play(monkeypatch, row)
    assert verdict.passed, verdict.evidence
    assert len(verdict.evidence.split()) > 12


@pytest.mark.parametrize(("row", "change", "words"), BAD, ids=[f"{row}-{n}" for n, (row, _, _) in enumerate(BAD)])
def test_a_wrong_answer_fails(monkeypatch, row, change, words):
    verdict = PLAYED.play(monkeypatch, row, change)
    assert not verdict.passed and not verdict.refused, verdict.evidence
    assert words in verdict.evidence


@pytest.mark.parametrize(("row", "change", "words"), NOT_RUN, ids=[row for row, _, _ in NOT_RUN])
def test_a_set_up_that_is_not_there_is_not_a_fail(monkeypatch, row, change, words):
    verdict = PLAYED.play(monkeypatch, row, change)
    assert verdict.refused and words in verdict.evidence, verdict.evidence


def test_every_row_with_a_script_has_both():
    PLAYED.complete()
