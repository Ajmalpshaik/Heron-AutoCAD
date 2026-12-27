"""The comparison rows (plug-in against COM) judge right as right and wrong as wrong, without AutoCAD.

First the way they compare: through the real gate, with the plug-in and COM faked, the second
call must read over COM while the gate still begins and ends it. Then every row, on recorded
answers written from the tools' own shapes; none of them was taken from a real AutoCAD.
"""

from __future__ import annotations

import asyncio

import pytest
from live_fakes import load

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
