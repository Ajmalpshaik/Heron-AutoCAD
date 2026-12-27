"""The comparison rows (plug-in against COM) judge right as right and wrong as wrong, without AutoCAD.

First the way they compare: through the real gate, with the plug-in and COM faked, the second
call must read over COM while the gate still begins and ends it. Then every row, on recorded
answers written from the tools' own shapes; none of them was taken from a real AutoCAD.
"""

from __future__ import annotations

import asyncio
import csv
import io
import math
import re
from pathlib import Path

import pytest
from live_fakes import ROOT, load, seq
from live_rows import Rows

import autocad_mcp.tools._shared as _shared
from autocad_mcp.core import connection, gate
from autocad_mcp.core.bridge import READS_SINCE, BridgeRefused
from autocad_mcp.tools import query

compare = load("live_check_compare")
lc = load("live_common")

DRAWING = r"C:\a.dwg"


class _Object:
    def __init__(self, name, layer):
        self.ObjectName, self.Layer = name, layer


class _Selection(list):
    @property
    def Count(self):  # noqa: N802 - COM's name
        return len(self)

    def Item(self, i):  # noqa: N802
        return self[i]

    def Clear(self):  # noqa: N802
        self.clear()

    def Select(self, *_):  # noqa: N802
        self.extend(self.doc.objects)


class _Doc:
    """Just enough of a drawing for the real select_filtered to run over it."""

    def __init__(self):
        self.objects = [_Object("AcDbLine", "M-DUCT"), _Object("AcDbLine", "0"), _Object("AcDbCircle", "M-DUCT")]
        self.set = _Selection()
        self.set.doc = self
        self.SelectionSets = self

    def Item(self, name):  # noqa: N802 - the selection set is there already
        return self.set


@pytest.fixture
def gated(monkeypatch):
    """The real tool behind the real gate; the plug-in's pipe and COM are faked. Its log is what the fake plug-in did."""
    import test_gate

    test_gate.env.__wrapped__(monkeypatch)
    bridge = test_gate.FakeBridge
    log = ["2026-12-27 [1] Heron started"]
    state = {"log": log, "bridge": bridge, "doc": _Doc(), "fail": None, "writes_log": True}

    def do_it(self, job, operation, args, timeout=None):
        assert job == "job1", "an operation outside the gate's own job"
        if state["writes_log"]:
            log.append(f"2026-12-27 [1] operation {operation} on {DRAWING}")
        if state["fail"]:
            raise state["fail"]
        return {"total": 3, "by_class": [["AcDbLine", 2], ["AcDbCircle", 1]], "by_layer": [["M-DUCT", 2], ["0", 1]]}

    async def run(fn):
        return fn()

    async def in_front(ctx):
        return None

    monkeypatch.setattr(bridge, "run", do_it, raising=False)
    monkeypatch.setattr(bridge, "find", lambda self: {"pipeName": "p", "token": "t", "addinVersion": READS_SINCE})
    monkeypatch.setattr(query, "run", run)
    monkeypatch.setattr(query, "get_doc", lambda: state["doc"])
    monkeypatch.setattr(lc, "in_front", in_front)
    monkeypatch.setattr(lc, "addin_log_lines", lambda: list(log))
    return state


def _ctx():
    return lc.Context(version="27.0", scratch="a.dwg")


def _summary():
    return query.autocad_list_entities(summary_only=True)


def _both(ctx=None):
    return asyncio.run(compare.both_ways(ctx or _ctx(), "the summary", _summary, "count_entities"))


class TestTheSecondCallReallyGoesOverCom:
    def test_the_gate_begins_and_ends_both_and_the_plugin_reads_only_the_first(self, gated):
        door, gates_own = _shared.plugin_runner, gate.plugin_runner
        both = _both()
        assert both.data["total_matching"] == 3 and both.data["by_type"] == {"line": 2, "circle": 1}
        assert [a.operation for a in both.fast.ran] == ["count_entities"] and both.fast.selections == 0
        assert both.com.ran == [] and both.com.turned_away == 1 and both.com.selections == 1
        # One operation in the plug-in's log, and two whole jobs through the gate.
        assert sum("operation count_entities" in line for line in gated["log"]) == 1
        begun = [c for c in gated["bridge"].calls if c[0] == "begin"]
        assert [c[1:3] for c in begun] == [("autocad_list_entities", "read")] * 2
        assert [c[0] for c in gated["bridge"].calls].count("end") == 2
        assert _shared.plugin_runner is door and gate.plugin_runner is gates_own

    def test_a_padlock_still_refuses_the_second_call(self, gated):
        """The gate says no in the COM way too: nothing of the drawing is read."""
        gated["bridge"].refuse = "Heron is not allowed to do this. Nothing was sent to AutoCAD."
        before = connection.selections()
        way = asyncio.run(compare.one_way(_ctx(), _summary, com=True))
        assert way.text.startswith("Error:") and "not allowed" in way.text
        assert way.turned_away == 0 and connection.selections() == before

    @pytest.mark.parametrize("com", [True, False])
    def test_the_door_is_put_back_when_the_call_fails(self, gated, com):
        door = _shared.plugin_runner

        async def broken():
            raise RuntimeError("gone")

        with pytest.raises(RuntimeError):
            asyncio.run(compare.one_way(_ctx(), broken, com=com))
        assert _shared.plugin_runner is door

    def test_a_second_call_that_still_reached_the_plugin_is_not_a_comparison(self, gated, monkeypatch):
        """The sabotage: withholding does nothing. The two answers are the same text, and the row must not pass on it."""
        real = compare.the_way
        monkeypatch.setattr(compare, "the_way", lambda com: real(False))
        with pytest.raises(lc.Refused, match="did not take the COM way"):
            _both()

    def test_the_plugins_own_log_is_believed_over_the_watch(self, gated):
        """Something reached the plug-in in the second call past the watch: the log says so."""
        way = compare.Way(turned_away=1, selections=1, logged=["count_entities"])
        with pytest.raises(lc.Refused, match="did not take the COM way"):
            compare.over_com(way)

    def test_two_reads_over_com_are_not_a_comparison(self, gated, monkeypatch):
        monkeypatch.setattr(gated["bridge"], "find", lambda self: {"pipeName": "p", "token": "t", "addinVersion": "1.7.0"})
        with pytest.raises(lc.Refused, match="never asked the plug-in"):
            _both()

    def test_a_plugin_without_the_operation_is_not_run(self, gated):
        gated["fail"] = BridgeRefused("Heron in AutoCAD does not have the operation 'count_entities'. Nothing was sent.")
        with pytest.raises(lc.Refused, match="newer plug-in"):
            _both()

    def test_an_operation_the_plugin_could_not_do_fails(self, gated):
        gated["fail"] = compare.connection.AutocadError("eInvalidInput. Nothing was changed.")
        with pytest.raises(lc.Failed, match="could not do it"):
            _both()

    def test_a_log_without_the_line_fails_and_no_log_is_not_run(self, gated, monkeypatch):
        gated["writes_log"] = False
        with pytest.raises(lc.Failed, match="has no line"):
            _both()
        monkeypatch.setattr(lc, "addin_log_lines", lambda: [])
        with pytest.raises(lc.Refused, match="log could not be read"):
            _both()

    def test_answers_that_differ_fail_and_say_where(self, gated):
        gated["doc"].objects.append(_Object("AcDbLine", "0"))
        with pytest.raises(lc.Failed, match="the summary differs: at character"):
            _both()


    def test_the_plugins_write_is_withheld_the_same_way(self, monkeypatch):
        """faster_change (BK4, BK6) asks through the same door, and gets None when it is withheld."""
        sent = []
        monkeypatch.setattr(_shared, "plugin_runner", lambda: lambda *args: sent.append(args) or {"written": 1})
        monkeypatch.setattr(_shared, "plugin_version", lambda: "99.0.0")
        with compare.the_way(True) as com:
            assert _shared.faster_change("write_attributes", {"changes": []}, "Writing") is None
        assert sent == [] and com.turned_away >= 1 and com.ran == []
        with compare.the_way(False) as fast:
            assert _shared.faster_change("write_attributes", {"changes": []}, "Writing") == {"written": 1}
        assert len(sent) == 1 and [a.operation for a in fast.ran] == ["write_attributes"]


class TestJudging:
    def test_another_drawings_operations_in_the_log_are_not_ours(self, monkeypatch):
        lines = ["x operation count_entities on C:\\his\\Tower.dwg", "x operation entity_texts on Drawing7.dwg"]
        monkeypatch.setattr(lc, "addin_log_lines", lambda: lines)
        ctx = lc.Context(scratch="Drawing1.dwg", extra=["Drawing7.dwg"])
        assert compare.logged_since(ctx, 0) == ["entity_texts"]
        assert compare.logged_since(ctx, 99) == ["entity_texts"], "a new day starts a new file"

    def test_a_fallback_row_fails_when_the_plugins_answer_was_used(self):
        way = compare.Way(ran=[compare.Asked("entity_lengths", {})], logged=["entity_lengths"], selections=0)
        compare.by_plugin(way, "entity_lengths", used=True)
        with pytest.raises(lc.Failed, match="was used"):
            compare.by_plugin(way, "entity_lengths", used=False)
        way.selections = 1
        compare.by_plugin(way, "entity_lengths", used=False)
        with pytest.raises(lc.Failed, match="did not use it"):
            compare.by_plugin(way, "entity_lengths", used=True)

    @pytest.mark.parametrize("fast, com", [
        ('{"size": 50.0}', '{"size": 50}'), ('{"a": 1, "b": 2}', '{"b": 2, "a": 1}'), ("a,b\n1,2\n", "a,b\n1,3\n"),
    ], ids=["50.0 is not 50", "key order counts", "csv"])
    def test_a_small_difference_is_one(self, fast, com):
        compare.same(fast, fast, "it")
        with pytest.raises(lc.Failed):
            compare.same(fast, com, "it")

    def test_the_gates_own_notes_are_left_out(self):
        compare.same('DONE - 1 object.\n\n{"n": 1, "heron_changes": {"added": 1}}', '{"n": 1}', "it")

    def test_no_folder_of_this_pc_reaches_the_evidence(self):
        said = compare.first_difference('{"path": "C:/Users/somebody/x/ref.dwg"}', '{"path": "C:/Users/somebody/y/ref.dwg"}')
        assert "somebody" not in said and "Users" not in said


# ---------------------------------------------------------------------------
# The rows, on recorded answers
# ---------------------------------------------------------------------------

OWN = ("build", "strip", "attributes", "colour_book", "copies", "workbook", "_changed_dynamic_block")
Q = math.pi * 250  # 90 degrees of radius 500


def handles(parts):
    """The handles build gives: "" for a block definition, else H and its place in the list."""
    return ["" if part["kind"] == "block" else f"H{i}" for i, part in enumerate(parts)]


class Recorded:
    """One row's recording. ``ways``: how its calls went (one_way itself is proved above, through the real gate)."""

    def __init__(self, monkeypatch, recording):
        self.not_used = recording.get("not_used", ())  # the fast calls, counted from 0, whose answer the tool did not trust
        self.unasked = recording.get("unasked", ())  # operations this plug-in was not asked for
        self.errors = recording.get("errors", {})
        self.answers = recording.get("answers", {})
        self.seconds = recording.get("seconds", (0.1, 1.0))
        self.fast = 0
        monkeypatch.setattr(compare, "one_way", self.one_way)
        for name in OWN:
            monkeypatch.setattr(compare, name, self.own(name, recording.get(f"own.{name}")))

    @staticmethod
    def own(name, recorded):
        async def helper(ctx, *args, **kwargs):
            assert recorded is not None or name == "build", f"the check called {name}, which the recording does not cover"
            if name == "build":
                return handles(args[0])
            return recorded(*args, **kwargs) if callable(recorded) else recorded

        return (lambda path: recorded(path)) if name == "workbook" else helper

    async def one_way(self, ctx, call, com):
        text = await call()
        if com:
            return compare.Way(text=text, turned_away=1, selections=1, logged=[], seconds=self.seconds[1])
        used = self.fast not in self.not_used
        self.fast += 1
        ops = [op for op in OPERATIONS if op not in self.unasked]
        return compare.Way(text=text, ran=[compare.Asked(op, self.answers.get(op, {}), self.errors.get(op)) for op in ops],
                           selections=0 if used else 1, logged=ops, seconds=self.seconds[0])


OPERATIONS = ("count_entities", "entity_extents", "block_references", "block_definitions", "entity_lengths", "entity_texts",
              "block_attributes", "entity_properties", "layer_objects", "write_attributes")


class CompareRows(Rows):
    def play(self, monkeypatch, row, change=None, **padlocks):
        recording = {**self.good[row], **(change or {})}
        Recorded(monkeypatch, recording)
        kept = self.good
        plain = {k: v for k, v in recording.items() if k.startswith(("lc.", "autocad_"))}
        self.good = {**kept, row: plain}
        try:
            return super().play(monkeypatch, row, None, **padlocks)
        finally:
            self.good = kept


def plan_summary(**asked):
    blocks = {"line": 5, "block": 6, "polyline": 1, "circle": 1, "arc": 1, "text": 1, "mtext": 1, "dimension": 1, "viewport": 4}
    return {"total_matching": 21, "by_type": blocks, "by_layer": {"M-DUCT": 6, "M-PIPE": 4, "E-POWER": 4, "G-TITLE": 4, "0": 3}}


def filtered(**asked):
    totals = {"M-*": 10, "m-duct": 6, "dimension": 1, "LC-Valve": 4, "red": 2, "LC-NOT-THERE": 0}
    return {"total_matching": totals[next(v for k, v in asked.items() if k != "summary_only")], "by_type": {}, "by_layer": {}}


EXTENTS = {"min": [0, 0, 0], "max": [1000, 1100, 500], "width": 1000.0, "height": 1100.0, "center": [500, 550], "units": "mm",
           "entity_count": 4, "scope": "layer 'LC-AS4'"}
UNDO = {"lc.by_hand_line": seq("L1", "L2"), "lc.by_hand_undo": None, "lc.exists": lambda handle: handle == "H0"}
TYPES = {"line": 5, "block": 4, "polyline": 1, "circle": 1, "arc": 1, "text": 1, "mtext": 1, "dimension": 1}
DYNAMIC = ("Door", "Visibility = Open")


def blocks(*rows):
    return {"total": sum(r["count"] for r in rows), "rows": list(rows)}


def plan_blocks(group_by="name", layer=None):
    if layer:
        return blocks({"block": "LC-Valve", "layer": "M-PIPE", "count": 3})
    return blocks({"block": "Door", "count": 3}, {"block": "LC-Title", "count": 2}, {"block": "LC-Valve", "count": 4})


def sizes(group_by):
    if group_by == "name_visibility":
        return blocks({"block": "Door", "visibility": "Open", "count": 1}, {"block": "Door", "visibility": "Shut", "count": 2})
    return blocks({"block": "Door", "properties": {"Width": 50.0}, "count": 3})


def listing(row, dynamic=True):
    def listed(include_unused=False, include_counts=True):
        found = [
            {"name": "LC-Post", "entity_count": 1, "is_xref": False, "dynamic": False, "instances": 2},
            {"name": "LC-Valve", "entity_count": 3, "is_xref": False, "dynamic": False, "attribute_tags": ["TAG", "SIZE"], "instances": 1},
            {"name": "LC-Xref", "entity_count": 1, "is_xref": True, "path": f"C:/x/{row}-xref.dwg", "dynamic": False, "instances": 1},
            *([{"name": "Door", "entity_count": 9, "is_xref": False, "dynamic": True, "instances": 3}] if dynamic else []),
            *([{"name": "LC-Spare", "entity_count": 1, "is_xref": False, "dynamic": False, "instances": 0}]
              if include_unused or not include_counts else []),
        ]
        if not include_counts:
            found = [{k: v for k, v in b.items() if k != "instances"} for b in found]
        return {"count": len(found), "blocks": found}

    return listed


def lengths(key, *rows):
    out = [{key: name, "count": n, "length": length, "area": area, "unmeasured": 0} for name, n, length, area in rows]
    return {"total_length": sum(r["length"] for r in out), "total_area": sum(r["area"] for r in out), "rows": out}


def plan_lengths(layer, group_by):
    duct, circle = 13500 + 200 * math.pi, math.pi * 10000
    if group_by == "layer":
        return lengths("layer", ("M-DUCT", 6, duct, circle), ("M-PIPE", 1, Q, 0.0))
    return lengths("group", ("all", 7, duct + Q, circle))


CURVE_ROWS = [("AcDb2dPolyline", 1, 1700.0, 0.0), ("AcDb3dPolyline", 2, 1700.0, 0.0), ("AcDbArc", 1, Q, 0.0),
              ("AcDbCircle", 1, 200 * math.pi, 10000 * math.pi), ("AcDbLine", 1, 1000.0, 0.0), ("AcDbPolyline", 2, 4500.0, 500000.0)]
MEASURED = {
    "mode": "totals", "entity_count": 9, "total_length": round(3000 + Q, 6), "total_area": 1963561.79418,
    "counted_length": 4, "counted_area": 5,
    "by_type": {"line": 2, "circle": 1, "polyline": 1, "arc": 1, "ellipse": 1, "hatch": 1, "text": 1, "block": 1}}


def search(query, limit=50, include_attributes=True):
    found = [{"handle": "H2", "text": "LC-WORD left", "position": [100.0, 0.0, 0.0]},
             {"handle": "H3", "text": "LC-WORD centred", "position": [4750.0, 1000.0, 0.0]},
             {"handle": "H4", "text": r"{\fArial|b1;LC-WORD} bold\Psecond line \S1/2;", "position": [0.0, 3000.0, 0.0]},
             {"handle": "H5", "text": "LC-WORD tag", "position": [0.0, 3000.0, 0.0]}][: 4 if include_attributes else 3]
    return {"query": query, "count": len(found[:limit]), "total_matching": len(found), "matches": found[:limit]}


def tally(source="all", tag=None, pattern=None, normalise=True, sum_numeric=False):
    if not normalise:
        return {"counts": {"DN50": 1, "dn50": 1, r"{\fArial|b1;DN50}": 1, "LEVEL 1": 1}}
    if tag:
        return {"counts": {"DN50": 2, "DN80": 1}, **({"sum": 180.0} if sum_numeric else {})}
    if pattern:
        return {"counts": {"DN50": 5, "DN80": 1}}
    return {"counts": {"DN50": 5, "DN80": 1, "LEVEL 1": 1, "V-1": 1, "V-2": 1, "V-3": 1}}


def att(text="", field=False, insertion=(0.0, 0.0), alignment=None, multiline=False):
    return {"text": text, "field": field, "multiline": multiline, "insertion": list(insertion), "alignment": alignment and list(alignment)}


NOTES = {"has": True, "listed": {"NOTE": att("ONE", multiline=True)}, "constant": []}
FIXED = {"has": True, "listed": {"TAG": att("F-1")}, "constant": ["FIXED"]}
VALVE = {"has": True, "listed": {"TAG": att("V-1"), "SIZE": att("DN50")}, "constant": []}
ONLY_FIXED = {"has": False, "listed": {}, "constant": ["FIXED"]}


def row_of(handle, block, layer="0", at=(0, 0, 0), **attributes):
    return {"block": block, "handle": handle, "layer": layer, "insertion": list(at), "attributes": attributes}


PLAN_ROWS = [
    row_of("H9", "LC-Valve", "M-PIPE", (0, 3000, 0), TAG="V-1", SIZE="DN50"), row_of("H10", "LC-Valve", "M-PIPE", TAG="V-2", SIZE="DN50"),
    row_of("H11", "LC-Valve", "M-PIPE", TAG="V-3", SIZE="DN80"), row_of("H12", "LC-Valve", "E-POWER", TAG="E-1", SIZE="DN80"),
    row_of("H17", "LC-Title", "G-TITLE", SHEET_NO="M-101", REV="A"), row_of("H19", "LC-Title", "G-TITLE", SHEET_NO="M-102", REV="A")]


def listed_rows(rows):
    return {"count": len(rows), "rows": rows}


def plan_attributes(block_name=None, layer=None, output="json"):
    rows = [r for r in PLAN_ROWS if (not block_name or r["block"].lower() == block_name.lower()) and (not layer or r["layer"] == "E-POWER")]
    if output == "csv":
        out = io.StringIO()
        csv.writer(out, lineterminator="\n").writerows([["block", "handle"], *[[r["block"], r["handle"]] for r in rows]])
        return out.getvalue()
    return listed_rows(rows)


SHEET_ROWS = [{"Handle": r["handle"], "Block": r["block"], "Layout": layout, **r["attributes"]}
              for r, layout in zip(PLAN_ROWS, ["Model"] * 4 + ["Layout1", "Layout2"], strict=True)]
HIDDEN = [{"Handle": "H1", "Block": "LC-Hidden", "Layout": "Model", "CODE": "X-77", "TAG": "H-1"}]


def saved(tags):
    return seq(*[{"saved": f"C:/x/plan{n}.xlsx", "blocks": 1, "tags": tags, "next": "edit"} for n in ("", " (2)")])


def finding(handle, rule, detail="", **more):
    return {"handle": handle, "rule": rule, "detail": detail, **more}


def plan_findings(rules):
    return {"checked": {"layers": 5, "entities": 21}, "passed": False, "findings": [
        finding("H12", "bylayer_color", "colour 1 instead of ByLayer"), finding("H16", "entity_on_layer_0"),
        finding("H16", "bylayer_color", "colour 1 instead of ByLayer"), finding("H16", "bylayer_linetype")]}


def coloured(rules):
    return {"passed": False, "findings": [finding("H0", "bylayer_color"), finding("H1", "bylayer_color")] if "require_bylayer_color" in rules else []}


def capped(rules, max_entities):
    red = "require_bylayer_color" in rules
    found = [finding(f"H{i}", "bylayer_color") for i in range(50)] if red else []
    return {"checked": {"entities": 50}, "passed": False if red else None, "findings": found,
            "warning": "Only the first 50 objects were read; raise max_entities to read more."}


BOXES = {"entity_properties": {"entities": [[f"H{i}", "AcDbDimension", "0", 256, "ByLayer", [0, 0, 1, 1]] for i in range(9)]}}
OVERLAPS = {"findings": [finding("H0", "dimension_overlap", other="H7"), finding("H3", "dimension_overlap", other="H8")]}
MERGE = {"into": "LC-NEW", "would_move": 8, "confirmed": False, "counts": {
    "LC-OLD-A": {"drawing": 3, "blocks": 1, "attributes": 0}, "LC-OLD-B": {"drawing": 1, "blocks": 1, "attributes": 2}}}


def old_layer(attributes):
    return {"counts": {"LC-OLD-A": {"drawing": 1, "blocks": 0, "attributes": attributes}}}


CENTRED = {"has": True, "constant": [], "listed": {"REV": att("REVISION C1", insertion=(700.0, 200.0), alignment=(1000.0, 200.0))}}
FIELD = {"has": True, "constant": [], "listed": {"FILE": att("Drawing2.dwg", field=True), "REV": att("A")}}
WRITTEN = {"has": True, "constant": [], "listed": {"FILE": att("M-101.dwg"), "REV": att("A")}}


def series(*answers):
    """One answer a call, in order; the last one again after that. A new one for every play."""
    def make():
        left = list(answers)
        return lambda *args, **kwargs: left.pop(0) if len(left) > 1 else left[0]

    return Series(make)


class Series:
    def __init__(self, make):
        self.make = make


def tag(text):
    return {"has": True, "constant": [], "listed": {"TAG": att(text)}}


SHUT = "Error: Block H3 would not take TAG (eOnLockedLayer), so nothing was written: no attribute changed. Nothing was changed."
NET_NOTE = {"entity_texts": {"groups": [[["H4", "0", None, [0, 0, 0], "LC-Notes", [["NOTE", "ONE", True, False]]]]]}}
ODD = {"counts": {"F-1": 1, "V-1": 1, "DN50": 1, "ONE": 1}}

GOOD = {
    "AS1": {"autocad_list_entities": plan_summary},
    "AS2": {"autocad_list_entities": filtered},
    "AS3": {"autocad_list_entities": {"total_matching": 2000, "by_type": {"line": 2000}, "by_layer": {"M-DUCT": 2000}}},
    "AS4": {"autocad_get_extents": EXTENTS},
    "AS6": {"autocad_list_entities": plan_summary, "autocad_get_extents": EXTENTS, **UNDO},
    "AS10": {"autocad_drawing_report": {"drawing": "Drawing2.dwg", "model_space": {"total": 15, "by_type": compare.REPORT_TYPES}}},
    "AU1": {"autocad_count_blocks": plan_blocks, "own._changed_dynamic_block": DYNAMIC},
    "AU2": {"autocad_count_blocks": sizes, "own._changed_dynamic_block": DYNAMIC},
    "AU3": {"autocad_count_blocks": blocks({"block": "LC-Desk", "count": 7}, {"block": "LC-Room", "count": 2})},
    "AU4": {"autocad_list_blocks": listing("AU4"), "own._changed_dynamic_block": DYNAMIC, "lc.save_active": None},
    "AU6": {"autocad_count_blocks": blocks({"block": "LC-Post", "properties": {}, "count": 2000}), "own.copies": lambda *a: None,
            "autocad_list_blocks": {"count": 1, "blocks": [{"name": "LC-Post", "instances": 2000}]}},
    "AU7": {"autocad_count_blocks": blocks({"block": "LC-Post", "count": 2}, {"block": "LC-Valve", "count": 1}, {"block": "LC-Xref", "count": 1}),
            "autocad_list_blocks": listing("AU7", dynamic=False), "lc.save_active": None},
    "AU8": {"autocad_count_blocks": plan_blocks, "autocad_list_blocks": listing("AU8"), **UNDO},
    "BB1": {"autocad_total_length": plan_lengths},
    "BB2": {"autocad_total_length": lengths("type", *CURVE_ROWS)},
    "BB3": {"lc.read_props": seq({"IsRational": False}, {"IsRational": False}, {"IsRational": True}),
            "autocad_total_length": lengths("type", ("AcDbEllipse", 2, 6055.280138, 0.0), ("AcDbSpline", 3, 12600.0, 0.0))},
    "BB4": {"autocad_measure": MEASURED},
    "BB5": {"autocad_add_surface": {"created": True, "handle": "S1"}, "autocad_add_mesh": {"created": True, "handle": "M1"}, "not_used": (0,),
            "autocad_measure": {"entity_count": 3, "total_length": 1000.0, "by_type": {"line": 1, "AcDbPlaneSurface": 1, "AcDbSubDMesh": 1}}},
    "BB6": {"autocad_find_text": search},
    "BB7": {"autocad_count_text": tally},
    "BB8": {"autocad_count_text": ODD, "not_used": (0,), "answers": NET_NOTE, "own.attributes": series(NOTES, FIXED)},
    "BB9": {"autocad_count_text": {"counts": {"DN50": 1, "V-1": 1}}, "own.strip": 2, "own.attributes": VALVE},
    "BE1": {"autocad_extract_attributes": plan_attributes},
    "BE2": {"autocad_extract_attributes": plan_attributes, "own._changed_dynamic_block": DYNAMIC},
    "BE3": {"autocad_export_attribute_sheet": saved(["TAG", "SIZE"]), "own.workbook": lambda path: (SHEET_ROWS, SHEET_ROWS),
            "lc.save_active": None, "lc.tabs": ["Layout1", "Layout2"]},
    "BE6": {"autocad_extract_attributes": lambda block_name=None: listed_rows([row_of("H6", "LC-Valve")] * (1 if block_name else 3)),
            "not_used": (0,), "own.attributes": series(NOTES, FIXED)},
    "BE7": {"autocad_extract_attributes": listed_rows([row_of("H4", "LC-Valve", TAG="V-1", SIZE="DN50")]), "not_used": (0,), "own.strip": 2,
            "own.attributes": series(VALVE, ONLY_FIXED)},
    "BE8": {"autocad_extract_attributes": listed_rows([row_of("H1", "LC-Hidden", CODE="X-77", TAG="H-1")]), "lc.save_active": None,
            "autocad_export_attribute_sheet": saved(["CODE", "TAG"]), "own.workbook": lambda path: (HIDDEN, HIDDEN)},
    "BE10": {"autocad_extract_attributes": listed_rows([row_of("H1", "LC-Sheet", FILE="Drawing2.dwg", REV="A")]), "own.attributes": FIELD,
             "autocad_set_attributes": {"changed": 0, "dry_run": True, "changes": [{"handle": "H1", "tag": "REV", "old": "A", "new": "B"}]}},
    "BI1": {"autocad_check_standards": plan_findings},
    "BI2": {"autocad_check_standards": coloured, "not_used": (0,), "own.colour_book": "RAL CLASSIC, RAL 1006", "lc.by_hand_true_colour": None,
            "lc.read_props": seq({"Color": 250}, {"Color": 40})},
    "BI3": {"autocad_check_standards": OVERLAPS, "answers": BOXES},
    "BI4": {"autocad_check_standards": capped},
    "BJ1": {"autocad_merge_layers": MERGE, "lc.by_hand_current_layer": None, "lc.by_hand_lock": None,
            "lc.names_in": ["0", "LC-NEW", "LC-OLD-A", "LC-OLD-B"]},
    "BJ6": {"autocad_merge_layers": old_layer(2), "not_used": (0,), "own.strip": 2, "own.attributes": VALVE},
    "BK4": {"autocad_set_attributes": {"changed": 1}, "own.attributes": CENTRED},
    "BK5": {"autocad_set_attributes": {"changed": 1}, "own.attributes": series(FIELD, WRITTEN),
            "errors": {"write_attributes": "AutocadError: FILE on block H1 is a field. Heron writes these over COM instead."}},
    "BK6": {"autocad_apply_attribute_sheet": seq(SHUT, {"changed": 1, "failed": [{"handle": "H3", "tag": "TAG", "reason": "on a locked layer"}]}),
            "errors": {"write_attributes": "AutocadError: " + SHUT[7:]}, "lc.by_hand_lock": None,
            "own.attributes": series(tag("V-1"), tag("V-2"), tag("NEW-1"), tag("V-2"))},
}


def but(answer, **change):
    """The same answer with something wrong in it, both ways: only the numbers worked out in the row can catch it."""
    return (lambda **asked: {**answer(**asked), **change}) if callable(answer) else {**answer, **change}


BAD = [
    ("AS1", {"autocad_list_entities": but(plan_summary, total_matching=20)}, "the total is 20"),
    ("AS1", {"autocad_list_entities": but(plan_summary, by_type={**TYPES, "viewport": 2})}, "the two title blocks"),
    ("AS2", {"autocad_list_entities": but(filtered, total_matching=10)}, "m-duct"),
    ("AS2", {"autocad_list_entities": lambda **asked: "Error: There is no layer LC-NOT-THERE." if asked.get("layer") == "LC-NOT-THERE" else filtered(**asked)}, "refused"),
    ("AS3", {"seconds": (0.9, 1.0)}, "not clearly faster"),
    ("AS4", {"autocad_get_extents": but(EXTENTS, entity_count=3)}, "4 objects"),
    ("AS4", {"autocad_get_extents": but(EXTENTS, max=[1000, 1100, 0])}, "the box is"),
    ("AS6", {"lc.exists": lambda handle: handle in ("H0", "L2")}, "over COM: a read left an undo step"),
    ("AS6", {"lc.exists": lambda handle: False}, "took more than the line"),
    ("AS10", {"autocad_drawing_report": {"model_space": {"total": 17, "by_type": {**TYPES, "block": 6}}}}, "model space holds"),
    ("AU1", {"autocad_count_blocks": lambda **asked: plan_blocks(**asked) if asked else blocks(
        {"block": "Door", "count": 2}, {"block": "*U12", "count": 1}, {"block": "LC-Title", "count": 2}, {"block": "LC-Valve", "count": 4})}, "3 copies"),
    ("AU2", {"autocad_count_blocks": blocks({"block": "Door", "properties": {}, "count": 3})}, "same row"),
    ("AU3", {"autocad_count_blocks": blocks({"block": "LC-Desk", "count": 4}, {"block": "LC-Room", "count": 2})}, "7 desks"),
    ("AU4", {"autocad_list_blocks": listing("AU4", dynamic=False)}, "not listed as a dynamic block"),
    ("AU4", {"autocad_list_blocks": lambda **asked: listing("AU4")(include_unused=True)}, "placed nowhere"),
    ("AU6", {"seconds": (1.0, 1.0)}, "not clearly faster"),
    ("AU7", {"autocad_count_blocks": blocks({"block": "LC-Post", "count": 7}, {"block": "LC-Xref", "count": 1})}, "a MINSERT"),
    ("AU8", {"lc.exists": lambda handle: handle in ("H0", "L1")}, "with the plug-in"),
    ("BB1", {"autocad_total_length": but(plan_lengths, total_length=14000.0)}, "the total length"),
    ("BB2", {"autocad_total_length": lengths("type", *[r if r[0] != "AcDb3dPolyline" else (r[0], 2, 1700.0, 60000.0) for r in CURVE_ROWS])}, "AcDb3dPolyline, area"),
    ("BB3", {"autocad_total_length": lengths("type", ("AcDbEllipse", 2, 6055.280138, 1570796.3), ("AcDbSpline", 3, 12600.0, 0.0))}, "no area"),
    ("BB4", {"autocad_measure": but(MEASURED, total_length=MEASURED["total_length"] + 628.318531)}, "no circle"),
    ("BB5", {"not_used": ()}, "was used"),
    ("BB6", {"autocad_find_text": lambda **asked: {**search(**asked), "matches": [{**m, "position": [5000.0, 1000.0, 0.0]} if m["handle"] == "H3" else m for m in search(**asked)["matches"]]}}, "centred on 5000"),
    ("BB6", {"autocad_find_text": lambda **asked: search(**{**asked, "limit": 50})}, "limit=1"),
    ("BB7", {"autocad_count_text": but(tally, sum=130.0)}, "add up to 180"),
    ("BB8", {"not_used": ()}, "was used"),
    ("BB9", {"autocad_count_text": {"counts": {}}}, "still has"),
    ("BB9", {"own.attributes": {**VALVE, "has": False}}, "HasAttributes says no"),
    ("BE1", {"autocad_extract_attributes": lambda **asked: plan_attributes(**asked) if asked else listed_rows(PLAN_ROWS[:5])}, "4 valves"),
    ("BE2", {"autocad_extract_attributes": lambda **asked: plan_attributes(layer=asked.get("layer")) if "block_name" in asked else plan_attributes(**asked)}, "4 blocks"),
    ("BE3", {"own.workbook": lambda path: (SHEET_ROWS, SHEET_ROWS) if "(2)" in path else (SHEET_ROWS[:5], SHEET_ROWS)}, "same rows"),
    ("BE3", {"own.workbook": lambda path: ([{**r, "Layout": "Layout1"} for r in SHEET_ROWS],) * 2}, "on Model"),
    ("BE6", {"not_used": (0, 1)}, "did not use it"),
    ("BE7", {"not_used": ()}, "was used"),
    ("BE7", {"own.attributes": series({**VALVE, "has": False}, ONLY_FIXED)}, "HasAttributes is False"),
    ("BE8", {"autocad_extract_attributes": listed_rows([row_of("H1", "LC-Hidden", TAG="H-1")])}, "the hidden CODE"),
    ("BE10", {"autocad_set_attributes": {"changed": 0, "changes": [{"tag": "FILE", "old": "x", "new": "y"}, {"tag": "REV", "old": "A", "new": "B"}]}}, "only REV"),
    ("BI1", {"autocad_check_standards": lambda rules: {**plan_findings(rules), "findings": plan_findings(rules)["findings"][1:]}}, "two red"),
    ("BI2", {"not_used": ()}, "was used"),
    ("BI3", {"autocad_check_standards": {"findings": OVERLAPS["findings"][:1]}}, "2 pairs"),
    ("BI4", {"autocad_check_standards": but(capped, passed=True)}, "not decided"),
    ("BJ1", {"autocad_merge_layers": {**MERGE, "would_move": 6}}, "was drawn"),
    ("BJ1", {"lc.names_in": ["0", "LC-NEW"]}, "without confirm"),
    ("BJ6", {"autocad_merge_layers": old_layer(0)}, "attributes are counted"),
    ("BK4", {"own.attributes": series(CENTRED, {**CENTRED, "listed": {"REV": att("REVISION C1", insertion=(750.0, 200.0), alignment=(1000.0, 200.0))}})}, "the text starts at"),
    ("BK4", {"own.attributes": {**CENTRED, "listed": {"REV": att("REVISION C1", insertion=(950.0, 200.0), alignment=(1250.0, 200.0))}}}, "was centred on"),
    ("BK5", {"errors": {}}, "did not refuse"),
    ("BK5", {"own.attributes": series(FIELD, FIELD)}, "was to read"),
    ("BK6", {"own.attributes": series(tag("NEW-1"), tag("V-2"))}, "the plug-in refused the sheet"),
    ("BK6", {"autocad_apply_attribute_sheet": seq({"changed": 1}, {"changed": 1})}, "expected a refusal"),
]
NOT_RUN = [
    ("BB8", {"own.attributes": series({**NOTES, "listed": {"NOTE": att("ONE")}}, FIXED)}, "could not make a block"),
    ("BE6", {"own.attributes": series(NOTES, {**FIXED, "constant": []})}, "could not make a block"),
    ("AS1", {"unasked": ("count_entities",)}, "never asked the plug-in"),
    ("BB3", {"lc.read_props": seq(*[{"IsRational": False}] * 3)}, "rational"),
    ("BB9", {"own.strip": 0}, "could not delete"),
    ("BE10", {"own.attributes": WRITTEN}, "a field in it"),
    ("BI2", {"own.colour_book": lambda handle: None}, "colour books"),
    ("BK5", {"unasked": ("write_attributes",)}, "newer plug-in"),
    ("BK6", {"unasked": ("write_attributes",)}, "newer plug-in"),
]


class TestTheRows:
    rows = CompareRows(compare, GOOD, BAD, NOT_RUN)

    def play(self, monkeypatch, row, change=None):
        recording = {**GOOD[row], **(change or {})}
        fresh = {k: v.make() for k, v in recording.items() if isinstance(v, Series)}
        return self.rows.play(monkeypatch, row, {**(change or {}), **fresh})

    def test_every_row_has_a_right_and_a_wrong_recording(self):
        self.rows.complete()

    @pytest.mark.parametrize("row", list(GOOD))
    def test_a_right_answer_passes_and_says_how_it_was_compared(self, monkeypatch, row):
        verdict = self.play(monkeypatch, row)
        assert verdict.passed, verdict.evidence
        assert "plug-in's log shows" in verdict.evidence
        assert not re.search(r"[A-Za-z]:[\\/]", verdict.evidence), "a folder of a PC in the evidence"

    @pytest.mark.parametrize("row, change, words", BAD, ids=[f"{r}-{w[:20]}" for r, _, w in BAD])
    def test_a_wrong_answer_fails(self, monkeypatch, row, change, words):
        verdict = self.play(monkeypatch, row, change)
        assert not verdict.passed and not verdict.refused, verdict.evidence
        assert words in verdict.evidence, verdict.evidence

    @pytest.mark.parametrize("row, change, words", NOT_RUN, ids=[f"{r}-{w[:20]}" for r, _, w in NOT_RUN])
    def test_what_is_not_there_is_not_run(self, monkeypatch, row, change, words):
        verdict = self.play(monkeypatch, row, change)
        assert verdict.refused and words in verdict.evidence, verdict.evidence

    @pytest.mark.parametrize("row", sorted(set(GOOD) - {"AS6", "AU8", "BK4", "BK5", "BK6"}))
    def test_an_answer_that_differs_over_com_fails(self, monkeypatch, row):
        """The point of every one of these rows: right numbers, and one character apart."""
        real = compare.plain
        calls = []

        def last_one_apart(raw, apart=()):
            calls.append(raw)
            return real(raw, apart) + (" " if len(calls) == 2 else "")

        monkeypatch.setattr(compare, "plain", last_one_apart)
        verdict = self.play(monkeypatch, row)
        assert not verdict.passed and not verdict.refused and "differs: at character" in verdict.evidence, verdict.evidence

    def test_every_operation_a_row_names_is_one_of_the_plugins(self):
        plugin = (ROOT / "autocad" / "Heron.AutoCAD.Addin" / "PluginRunner.cs").read_text(encoding="utf-8")
        assert all(f'case "{name}"' in plugin for name in OPERATIONS)
        source = Path(compare.__file__).read_text(encoding="utf-8")
        named = set(re.findall(r'"((?:count|block|entity|layer|write)_[a-z]+)"', source)) - {"entity_type", "block_name", "entity_count", "layer_states"}
        assert set(OPERATIONS) <= named


# ---------------------------------------------------------------------------
# What the rows draw
# ---------------------------------------------------------------------------


class _Com:
    """A COM object that takes every property and method, and writes down the methods called."""

    def __init__(self, log, name="", **known):
        self.__dict__.update({"_log": log, "_name": name, **known})

    def __getattr__(self, name):
        if name.startswith("__"):
            raise AttributeError(name)
        return lambda *args: self._log.append((name, len(args))) or _Com(self._log, name, Handle=f"X{len(self._log)}", GetAttributes=lambda: ())


class TestWhatTheRowsDraw:
    def draw(self, monkeypatch, parts):
        log = []
        tabs = [_Com(log, "tab", ModelType=i == 0, TabOrder=i) for i in range(3)]
        layouts = _Com(log, Count=3, Item=lambda i: tabs[i])
        doc = _Com(log, Layouts=layouts, Layers=_Com(log), Blocks=_Com(log), ModelSpace=_Com(log), PaperSpace=_Com(log))

        async def by_hand(ctx, what, work):
            return work(doc)

        monkeypatch.setattr(lc, "_by_hand", by_hand)
        return asyncio.run(compare.build(lc.Context(), parts)), log, doc, tabs

    @pytest.mark.parametrize("parts", [
        [*compare.BLOCKS, *compare.MODEL, *compare.SHEETS], compare.CURVES, compare.SOLID, compare.WORDS, compare.ODD_BLOCKS, compare._dimensions(),
    ], ids=["plan", "curves", "solid", "words", "odd", "dimensions"])
    def test_every_part_is_one_the_builder_knows(self, monkeypatch, parts):
        made, _, doc, tabs = self.draw(monkeypatch, parts)
        assert len(made) == len(parts) and [h == "" for h in made] == [p["kind"] == "block" for p in parts]
        if any("sheet" in p for p in parts):
            assert doc.ActiveLayout is tabs[0], "the Model tab is in front again"

    def test_the_plan_is_what_the_rows_count(self):
        kinds = {"insert": "block"}
        found = {}
        for part in compare.MODEL:
            kind = kinds.get(part["kind"], part["kind"])
            found[kind] = found.get(kind, 0) + 1
        assert found == compare.MODEL_TYPES and sum(found.values()) == compare.MODEL_TOTAL
        whole = [*compare.BLOCKS, *compare.MODEL, *compare.SHEETS]
        assert whole[compare.RED_LINE]["layer"] == "0" and whole[compare.RED_VALVE]["values"]["TAG"] == "E-1"

    def test_the_other_shapes_of_a_part(self, monkeypatch):
        _, log, _, _ = self.draw(monkeypatch, [
            {"kind": "hatch", "points": [(0, 0), (1, 0), (1, 1)], "edge_on": "E"}, {"kind": "minsert", "block": "B"},
            {"kind": "xref", "block": "X", "path": "x.dwg"}, {"kind": "line", "to": (1, 0), "rows": 2, "columns": 3},
            {"kind": "spline", "points": [(0, 0), (1, 1), (2, 0)], "weight": 3}, {"kind": "ellipse", "major": 2, "ratio": 0.5, "end": 90}])
        # As AutoCAD's type library has them: how many arguments each method takes.
        for name, count in (("AddHatch", 3), ("AppendOuterLoop", 1), ("AddMInsertBlock", 10), ("AttachExternalReference", 8),
                            ("ArrayRectangular", 6), ("AddSpline", 3), ("SetWeight", 2), ("AddEllipse", 3)):
            assert (name, count) in log, (name, log)


def test_the_sixteenth_digit_is_not_a_difference_and_the_sixth_is():
    compare.same('{"area": 531415.9265358979}', '{"area": 531415.9265358980}', "it")
    with pytest.raises(lc.Failed):
        compare.same('{"area": 531415.9265358979}', '{"area": 531416.9265358979}', "it")
