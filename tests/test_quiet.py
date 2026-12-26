"""quiet=true: counts and handles only (#44).

On 2026-11-09 an autocad_sequence of eight autocad_dimension_run steps answered
with about 15,000 characters of per-dimension detail. With quiet the same
sequence answers with the counts and the handles, and what failed.
"""

from __future__ import annotations

import ast
import asyncio
import inspect
import json

import pytest

from autocad_mcp.core import gate
from autocad_mcp.core.quiet import (
    HELP_KEYS,
    LEFT_OUT,
    MOST_FAILURES,
    MOST_TEXT,
    SAID_IN_STEP,
    quiet,
    quiet_text,
    say_once,
)
from autocad_mcp.core.registry import mcp
from autocad_mcp.core.risk import RISK
from autocad_mcp.tools import batch, dimensions, register_all, sequence

register_all()

RUN = {
    "mode": "chain",
    "axis": "horizontal",
    "count": 3,
    "created": 3,
    "handles": ["2A1", "2A2", "2A3"],
    "dimensions": [
        {"kind": "chain", "row": 0, "point1": [0, 0], "point2": [3000, 0], "text_position": [1500, 500],
         "expected": 3000.0, "measured": 3000.0, "handle": h}
        for h in ("2A1", "2A2", "2A3")
    ],
    "total": 9000.0,
    "failed": [{"index": i, "kind": "chain", "reason": "locked layer"} for i in range(7)],
    "dim_scale": 50.0,
    "warning": "1 dimension(s) measure something other than the span asked for.",
}


class TestQuiet:
    def test_counts_handles_and_words_stay_the_detail_goes(self):
        out = quiet(RUN)
        assert out["count"] == 3 and out["created"] == 3 and out["total"] == 9000.0
        assert out["handles"] == ["2A1", "2A2", "2A3"]
        assert out["mode"] == "chain" and out["warning"] == RUN["warning"]
        assert "dimensions" not in out
        assert out[LEFT_OUT]["dimensions"] == 3

    def test_what_failed_is_still_named_its_first_few(self):
        out = quiet(RUN)
        assert len(out["failed"]) == MOST_FAILURES
        assert out["failed"][0]["reason"] == "locked layer"
        assert out[LEFT_OUT]["failed"] == 7

    def test_handles_of_a_list_left_out_are_kept_when_the_answer_had_none(self):
        out = quiet({"count": 2, "items": [{"handle": "1F", "layer": "A"}, {"handle": "20", "layer": "B"}]})
        assert out["handles"] == ["1F", "20"]
        assert "items" not in out

    def test_handles_already_given_are_never_mixed_with_others(self):
        # Centre marks: "handles" are the marks made, "circles" the circles marked. Mixing them
        # would have Discard look for the circles as if they were new.
        out = quiet({"created": 4, "handles": ["M1", "M2"], "circles": [{"handle": "C1", "radius": 5}]})
        assert out["handles"] == ["M1", "M2"]

    def test_what_a_call_created_keeps_its_handle_so_discard_still_finds_it(self):
        made = {"parts": [{"created": True, "handle": "3B", "type": "line", "start": [0, 0]},
                          {"created": True, "handle": "3C", "type": "line", "start": [1, 0]}]}
        out = quiet(made)
        assert out["parts"] == [{"created": True, "handle": "3B"}, {"created": True, "handle": "3C"}]
        assert gate._created(json.dumps(out)) == gate._created(json.dumps(made)) == ["3B", "3C"]

    def test_short_plain_lists_stay(self):
        out = quiet({"layers_created": ["A-DIMS"], "origin": [0.0, 0.0, 0.0]})
        assert out == {"layers_created": ["A-DIMS"], "origin": [0.0, 0.0, 0.0]}

    def test_passing_it_through_twice_changes_nothing(self):
        once = quiet(RUN)
        assert quiet(once) == once
        made = quiet({"parts": [{"created": True, "handle": "3B", "x": 1}] * 3})
        assert quiet(made) == made

    def test_anything_but_an_object_comes_back_as_it_is(self):
        assert quiet("Error: no") == "Error: no"
        assert quiet([1, 2]) == [1, 2]

    def test_a_long_text_answer_is_cut_an_error_never(self):
        long = "| handle | layer |\n" * 100
        assert len(quiet_text(long)) < len(long)
        assert quiet_text(long).startswith(long[:MOST_TEXT])
        error = "Error: " + "x" * 1000
        assert quiet_text(error) == error


# --- the tools -----------------------------------------------------------------------


class Dim:
    count = 0

    def __init__(self):
        Dim.count += 1
        self.Handle = f"D{Dim.count}"
        self.Measurement = 3000.0


class Space:
    def AddDimRotated(self, p1, p2, text, angle):
        return Dim()

    def AddDimAligned(self, p1, p2, text):
        return Dim()


class Doc:
    ModelSpace = PaperSpace = Space()

    def GetVariable(self, name):
        return {"UCSORG": (0.0, 0.0, 0.0), "UCSXDIR": (1.0, 0.0, 0.0), "UCSYDIR": (0.0, 1.0, 0.0),
                "DIMSCALE": 1.0, "UNDOCTL": 1}[name]

    def StartUndoMark(self):
        pass

    def EndUndoMark(self):
        pass


@pytest.fixture
def offline(monkeypatch):
    async def run(fn):
        return fn()

    for module in (dimensions, sequence):
        monkeypatch.setattr(module, "run", run)
        monkeypatch.setattr(module, "get_doc", lambda: Doc())
    monkeypatch.setattr(dimensions, "require_idle", lambda d: None)


GRID = [[0, 0], [3000, 0], [7500, 0], [12000, 0], [15000, 0]]


def dimension_run(**kwargs) -> dict:
    return json.loads(asyncio.run(dimensions.autocad_dimension_run(points=GRID, offset=500, **kwargs)))


class TestDimensionRun:
    def test_quiet_keeps_the_counts_and_the_handles(self, offline):
        loud, hushed = dimension_run(), dimension_run(quiet=True)
        assert hushed["count"] == loud["count"] == 4
        assert len(hushed["handles"]) == 4
        assert "dimensions" not in hushed and hushed[LEFT_OUT] == {"dimensions": 4}
        assert len(json.dumps(hushed)) < len(json.dumps(loud)) / 2

    def test_left_alone_the_answer_is_as_before(self, offline):
        assert len(dimension_run()["dimensions"]) == 4

    def test_a_quiet_dry_run_counts_what_it_would_lay_out(self, offline):
        out = dimension_run(quiet=True, dry_run=True)
        assert out["dry_run"] is True and out["count"] == 4
        assert "dimensions" not in out


class TestSequence:
    STEP = {"tool": "autocad_dimension_run", "args": {"points": GRID, "offset": 500, "include_overall": True}}

    def run(self, **kwargs) -> dict:
        body = sequence.autocad_sequence.__wrapped__
        return json.loads(asyncio.run(body(steps=[self.STEP] * 8, **kwargs)))

    def test_eight_dimension_runs_answer_with_counts_and_handles(self, offline):
        loud, hushed = self.run(), self.run(quiet=True)
        assert hushed["ran"] == loud["ran"] == 8
        for step in hushed["steps"]:
            assert step["ok"] is True
            assert step["result"]["count"] == 5
            assert len(step["result"]["handles"]) == 5
            assert "dimensions" not in step["result"]
        assert len(json.dumps(hushed)) < len(json.dumps(loud)) / 2

    def test_a_failed_step_keeps_its_whole_error(self, offline):
        bad = {"tool": "autocad_dimension_run", "args": {"points": [[0, 0]], "offset": 500}}
        body = sequence.autocad_sequence.__wrapped__
        out = json.loads(asyncio.run(body(steps=[bad], quiet=True)))
        assert out["steps"][0]["ok"] is False
        assert str(out["steps"][0]["result"]).startswith("Error:")


def test_batch_quiet_names_the_ucs_instead_of_describing_it(monkeypatch):
    async def draw(operations, return_handles, coords, space="model"):
        return {"created": 2, "failed": 0, "requested": 2, "handles": ["A", "B"], "completed": True,
                "layers_created": [], "converted_from_ucs": {"name": "GRID-B", "origin": [1.0, 2.0, 0.0]}}

    monkeypatch.setattr(batch, "draw_operations", draw)
    body = batch.autocad_batch_draw.__wrapped__
    out = json.loads(asyncio.run(body(operations=[{"type": "point", "position": [0, 0]}], quiet=True)))
    assert out["converted_from_ucs"] == "GRID-B"
    assert out["handles"] == ["A", "B"] and out["created"] == 2


@pytest.mark.parametrize("tool", ["autocad_sequence", "autocad_batch_draw", "autocad_dimension_run",
                                  "autocad_add_centre_marks"])
def test_the_long_answer_tools_offer_quiet(tool):
    from autocad_mcp.core.registry import mcp

    props = mcp._tool_manager.get_tool(tool).fn_metadata.arg_model.model_json_schema()["properties"]
    assert "quiet" in props and props["quiet"]["default"] is False


def test_every_list_of_handles_stays_whatever_it_is_called():
    # A copy or an array answers with new_handles (review of PR #149).
    copies = [f"C{i}" for i in range(12)]
    out = quiet({"copied": 12, "handles": ["A"], "new_handles": copies, "missing_handles": ["Z"]})
    assert out["new_handles"] == copies and out["missing_handles"] == ["Z"]
    assert LEFT_OUT not in out


# --- a help sentence once in a quiet sequence, trouble always whole (#332, D-176) ------


def names_in(module) -> set[str]:
    """Every answer field a tool module can write: its dictionary keys and x["key"] = ... names."""
    found: set[str] = set()
    for node in ast.walk(ast.parse(inspect.getsource(module))):
        keys = list(node.keys) if isinstance(node, ast.Dict) else []
        if isinstance(node, ast.Assign):
            keys += [target.slice for target in node.targets if isinstance(target, ast.Subscript)]
        found |= {key.value for key in keys if isinstance(key, ast.Constant) and isinstance(key.value, str)}
    return found


STEP_TOOLS = sorted(
    name for name, level in RISK.items()
    if level in sequence.ALLOWED and name not in sequence.NOT_A_STEP and name != sequence.SELF
)
SENTENCE = "The same words from every step, long enough to matter in a sequence of twenty of them."


@pytest.mark.parametrize("name", STEP_TOOLS)
def test_only_help_fields_are_ever_given_once(name):
    """Every tool a sequence can run, every field its module can answer with: a new warning field is never swallowed."""
    module = inspect.getmodule(inspect.unwrap(mcp._tool_manager.get_tool(name).fn))
    fields = names_in(module) | set(HELP_KEYS) | {"warning", "some_new_warning", "hint", "error"}
    for field in sorted(fields - {LEFT_OUT, SAID_IN_STEP}):
        said: dict = {}
        answers = [say_once(quiet({field: SENTENCE}), step, said, {}) for step in (1, 2, 3)]
        assert answers[0] == {field: SENTENCE}, field
        if field in HELP_KEYS:
            assert answers[1] == answers[2] == {SAID_IN_STEP: {field: 1}}, field
        else:
            assert answers[1] == answers[2] == {field: SENTENCE}, field


class TestHelpOnce:
    NEXT = "Apply it with autocad_apply_material(material='{}', ...), then look at it."

    def test_the_help_fields_are_these_three_and_no_other(self):
        # hint is not one: it says why something failed (a locked layer, a rejected operation).
        assert HELP_KEYS == ("next", "note", "tip")

    def test_the_same_sentence_with_this_steps_own_name_in_it_is_the_same_sentence(self):
        said: dict = {}
        first = say_once({"name": "Brass", "next": self.NEXT.format("Brass")}, 1, said, {"name": "Brass"})
        second = say_once({"name": "Steel", "next": self.NEXT.format("Steel")}, 2, said, {"name": "Steel"})
        assert first["next"] == self.NEXT.format("Brass")
        assert second == {"name": "Steel", SAID_IN_STEP: {"next": 1}}

    def test_a_sentence_that_differs_stays_whole(self):
        said: dict = {}
        for step, count in enumerate((3, 4), 1):
            answer = {"note": f"Only the first {count} of 90 objects were counted."}
            assert say_once(answer, step, said, {}) == answer

    @pytest.mark.parametrize("note", [
        "NOTHING CHANGED: the vertex is already there.",
        "Nothing had a point inside the window, so nothing changed.",
        "Outcome unknown: AutoCAD went busy.",
    ])  # fmt: skip
    def test_a_note_that_says_how_the_step_ended_stays_in_every_step(self, note):
        said: dict = {}
        assert [say_once({"note": note}, step, said, {}) for step in (1, 2)] == [{"note": note}] * 2

    @pytest.mark.parametrize("trouble", [{"failed": 1}, {"warning": "look"}, {"lisp_error": "bad"}, {"timed_out": True}])
    def test_a_step_with_trouble_keeps_all_its_words(self, trouble):
        said: dict = {}
        answer = {**trouble, "note": SENTENCE}
        assert [say_once(answer, step, said, {}) for step in (1, 2)] == [answer] * 2

    def test_a_text_answer_is_left_alone(self):
        assert say_once("Error: no", 2, {}, {}) == "Error: no"


class TestTroubleIsNeverLeftOut:
    def test_a_list_of_warnings_stays_whole_however_long(self):
        warnings = [f"layer {n} is locked" for n in range(30)]
        assert quiet({"warnings": warnings}) == {"warnings": warnings}
        rows = [{"handle": "1F", "why": "too small"}] * 12
        assert quiet({"size_warnings": rows}) == {"size_warnings": rows}

    @pytest.mark.parametrize("key", ["refused", "skipped", "missing", "not_set", "unreadable", "unmatched_rows"])
    def test_what_was_refused_or_skipped_is_named_with_its_reason(self, key):
        rows = [{"handle": f"{n:X}", "why": "locked"} for n in range(7)]
        out = quiet({"changed": 2, key: rows})
        assert out[key] == rows[:MOST_FAILURES] and out[LEFT_OUT] == {key: 7}
        assert "handles" not in out  # they are not what the step made

    def test_a_short_list_of_missing_names_stays_whole(self):
        names = [f"L-{n}" for n in range(8)]
        assert quiet({"missing": names}) == {"missing": names}

    def test_a_tools_own_left_out_sentence_is_kept(self):
        out = quiet({"left_out": "3 more drawings were not checked.", "rows": [{"a": 1}] * 12})
        assert out[LEFT_OUT] == {"said": "3 more drawings were not checked.", "rows": 12}
        assert quiet(out) == out


def test_a_quiet_sequence_of_materials_gives_the_advice_once(monkeypatch):
    async def step(tool, args):
        return json.dumps({"name": args["name"], "in_drawing": True, "next": TestHelpOnce.NEXT.format(args["name"])})

    async def nothing():
        return None

    monkeypatch.setattr(sequence, "_call", step)
    monkeypatch.setattr(sequence, "_close_undo_groups", nothing)
    steps = [{"tool": "autocad_create_material", "args": {"name": n}} for n in ("Brass", "Steel", "Chrome")]
    body = sequence.autocad_sequence.__wrapped__
    hushed = json.loads(asyncio.run(body(steps=steps, quiet=True)))["steps"]
    assert "next" in hushed[0]["result"]
    assert [row["result"].get(SAID_IN_STEP) for row in hushed] == [None, {"next": 1}, {"next": 1}]
    loud = json.loads(asyncio.run(body(steps=steps)))["steps"]
    assert all("next" in row["result"] for row in loud)
