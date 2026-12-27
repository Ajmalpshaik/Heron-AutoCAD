"""The oldest rows that had no script judge a right answer as right and a wrong one as wrong, without AutoCAD.

The recordings are written from the tools' own answer shapes; none of them was taken from a real AutoCAD. A key
"my.<name>" stands in for one of the module's own readers.
"""

from __future__ import annotations

import inspect

import pytest
from live_fakes import Sequence, load, seq
from live_rows import Rows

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
    from pathlib import Path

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
