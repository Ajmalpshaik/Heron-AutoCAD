"""A step that did only part of its work, or did not finish, is said by the sequence, its first line and the palette (D-180)."""

from __future__ import annotations

import asyncio
import json
from typing import Any

import pytest
from test_gate import FakeBridge
from test_gate import env as gate_env  # noqa: F401 - the gate's own fixture, used by name in acad
from test_play_steps import CIRCLE, LAYERS, acad, play  # noqa: F401 - the player's own fixture

from autocad_mcp import palette
from autocad_mcp.core import answers, gate
from autocad_mcp.core.errors import AutocadError
from autocad_mcp.core.registry import mcp
from autocad_mcp.tools import sequence as sequence_tool

MOVE = {"tool": "autocad_move_entities", "args": {"handles": ["A1"], "displacement": [1, 0]}, "label": "shift the walls"}
BATCH = {"created": 5, "failed": 0, "requested": 8, "handles": ["A1"], "completed": True}
REFUSED = [{"handle": "A1", "reason": "layer locked"}, {"handle": "A2", "reason": "layer locked"}]


def sequence(*steps, **kwargs) -> tuple[str, dict[str, Any]]:
    """(the plain line, the answer) of a sequence, through the real gate."""

    async def call():
        return await asyncio.wait_for(mcp.call_tool("autocad_sequence", {"steps": list(steps), **kwargs}), 20)

    line, body = answers.split(asyncio.run(call()).content[0].text)
    return line, json.loads(body)


@pytest.fixture(autouse=True)
def nothing_real(acad, monkeypatch):  # noqa: F811
    """No AutoCAD behind the sequence's own looks between its steps, and the plug-in's count of what they did."""

    async def nothing_open():
        return None

    monkeypatch.setattr(sequence_tool, "_close_undo_groups", nothing_open)
    monkeypatch.setattr(gate, "stopped_by_modeller", lambda: False)
    monkeypatch.setattr(gate, "front_changed_in_job", lambda: None)
    FakeBridge.counted = {"added": 5, "modified": 0, "erased": 0, "erased_handles": []}


class TestAStepThatDidOnlyPartOfItsWork:
    """Its other parts are in the drawing: the sequence goes on, as today, and says it."""

    @pytest.mark.parametrize(("failed", "count"), [(3, 3), (REFUSED, 2), ({"SCALE": "not a number"}, 1)])
    def test_it_is_counted_named_and_said_in_the_first_line(self, acad, failed, count):  # noqa: F811
        acad.answer = {2: {"moved": 1, "failed": failed}}
        line, out = sequence(CIRCLE, MOVE, CIRCLE)
        assert (out["ran"], out["failed"], out["skipped"], out["failed_in_part"]) == (3, 0, 0, 1)
        assert [row.get("failed_in_part") for row in out["steps"]] == [None, count, None]
        assert out["hint"].startswith(f"Not every step did all of its work: step 2 (shift the walls): {count} failed.")
        assert line == "DONE - 5 added, 0 changed, 0 erased; 1 step did only part of its work, see 'hint' below."

    def test_two_of_them_and_a_later_stop_are_both_said(self, acad):  # noqa: F811
        acad.answer = {1: {"moved": 1, "errors": 1}, 2: {"moved": 1, "failures": REFUSED}, 3: AutocadError("No.")}
        line, out = sequence(MOVE, MOVE, CIRCLE, CIRCLE)
        assert (out["ran"], out["failed"], out["skipped"], out["failed_in_part"]) == (2, 1, 1, 2)
        assert out["hint"].startswith("Stopped at step 3.") and "step 1 (shift the walls): 1 failed; step 2 (shift" in out["hint"]
        assert "some parts failed" in line and "2 steps did only part of their work" in line

    def test_a_long_list_of_them_is_cut_and_counted(self, acad):  # noqa: F811
        acad.answer = {number: {"moved": 1, "failed": 1} for number in range(1, 14)}
        _, out = sequence(*[MOVE] * 13)
        assert out["failed_in_part"] == 13 and "step 10 (" in out["hint"] and "step 11 (" not in out["hint"]
        assert "; and 3 more. What did work" in out["hint"]

    def test_a_quiet_answer_says_it_too(self, acad):  # noqa: F811
        acad.answer = {1: {"moved": 1, "failed": REFUSED}}
        assert sequence(MOVE, quiet=True)[1]["failed_in_part"] == 1

    @pytest.mark.parametrize(
        "answer", [{"moved": 1}, {"moved": 1, "failed": 0}, {"moved": 1, "failed": []}, {"moved": 0, "failed": False}]
    )
    def test_nothing_failed_nothing_is_said(self, acad, answer):  # noqa: F811
        acad.answer = {1: answer}
        line, out = sequence(MOVE)
        assert "failed_in_part" not in out and "hint" not in out and "failed_in_part" not in out["steps"][0]
        assert line == "DONE - 5 added, 0 changed, 0 erased."

    def test_what_a_read_found_wrong_is_its_finding(self, acad):  # noqa: F811
        acad.answer = {1: {"failures": 4, "failed": 2, "completed": False}}
        _, out = sequence(LAYERS)
        assert (out["ran"], out["failed"]) == (1, 0) and "failed_in_part" not in out


class TestAStepThatDidNotFinish:
    """What it left out is not known to the steps after it, so it counts as failed and stop_on_error stops there."""

    @pytest.mark.parametrize(
        ("answer", "why"),
        [({**BATCH, "completed": False}, "not completed"), ({**BATCH, "missing": 3}, "missing: 3")],
    )
    def test_it_stops_like_any_failed_step(self, acad, answer, why):  # noqa: F811
        acad.answer = {2: answer}
        line, out = sequence(CIRCLE, MOVE, CIRCLE)
        assert (out["ran"], out["failed"], out["skipped"]) == (1, 1, 1) and len(acad.ran) == 2
        row = out["steps"][1]
        assert row["ok"] is False and why in row["why"] and row["result"]["created"] == 5
        assert "some parts failed, see 'failed' below" in line
        # Five of its eight objects are there: run as it is, the step would draw them a second time.
        assert out["hint"].startswith("Stopped at step 2, which did not finish: part of its work may be in the drawing.")
        assert "before you run that step again" in out["hint"] and "were not run" in out["hint"]

    def test_the_rest_runs_when_it_was_asked_for(self, acad):  # noqa: F811
        acad.answer = {1: {**BATCH, "missing": 3}}
        _, out = sequence(MOVE, CIRCLE, stop_on_error=False)
        assert (out["ran"], out["failed"], out["skipped"]) == (1, 1, 0)

    def test_the_log_has_its_reason_when_nothing_was_drawn(self, acad):  # noqa: F811
        FakeBridge.counted = {"added": 0, "modified": 0, "erased": 0, "erased_handles": []}
        acad.answer = {1: {**BATCH, "created": 0, "completed": False}}
        line, _ = sequence(MOVE)
        assert line.startswith("NOTHING CHANGED - every part of the job failed")
        assert ("end", "job1", False, "failed") in FakeBridge.calls

    def test_a_list_of_what_is_missing_is_a_finding_not_a_batch(self, acad):  # noqa: F811
        acad.answer = {1: {"packed": 3, "missing": ["a.shx"]}}
        assert sequence(MOVE)[1]["failed"] == 0


class TestThePlayerSeesTheSame:
    def test_operations_that_never_reached_autocad_stop_a_job(self, acad):  # noqa: F811
        acad.answer = {1: {**BATCH, "missing": 3}}
        line, out = play(acad.job(MOVE, CIRCLE))
        assert out["status"] == "stopped" and out["stopped_at"]["did_its_work"] is None and "missing: 3" in out["stopped_at"]["why"]
        assert line.startswith("OUTCOME UNKNOWN")

    def test_unless_the_job_expects_them(self, acad):  # noqa: F811
        acad.answer = {1: {**BATCH, "missing": 3}}
        assert play(acad.job({**MOVE, "expect": {"missing": 3}}, CIRCLE))[1]["status"] == "finished"


def test_the_servers_instructions_do_not_call_a_sequence_one_undo_step():
    said = " ".join(mcp.instructions.split())
    assert "One call is one undo step" not in said
    assert "One drawing call is one undo step, a sequence or a played job one per step." in said


class TestThePalettesSentence:
    def said(self, *steps):
        """What the palette shows for a saved command with these steps."""
        return palette.outcome("Plinth", json.dumps(sequence(*steps)[1]))

    def test_a_step_done_in_part(self, acad):  # noqa: F811
        acad.answer = {2: {"moved": 1, "failed": 3}}
        said = self.said(CIRCLE, MOVE)
        assert said["ok"] is False  # shown in red: something is left to do
        assert said["message"].startswith("Done: 'Plinth', 2 of 2 step(s). Not every step did all of its work: step 2 (shift the walls): 3 failed.")

    def test_a_step_that_did_not_finish(self, acad):  # noqa: F811
        acad.answer = {1: {**BATCH, "completed": False}}
        said = self.said(MOVE, CIRCLE)
        assert said["ok"] is False and "'Plinth' stopped at step 1 (shift the walls): Its answer says it is not completed." in said["message"]
        assert "{" not in said["message"]  # a sentence, not the step's JSON

    def test_what_was_not_used_is_shown_too(self, acad):  # noqa: F811
        said = self.said({**CIRCLE, "layer": "M-DUCT"})
        assert said["ok"] is True and "'layer'" in said["message"]

    def test_all_well_is_the_same_short_sentence_as_before(self, acad):  # noqa: F811
        assert self.said(CIRCLE, MOVE) == {"ok": True, "message": "Done: 'Plinth', 2 of 2 step(s)."}
