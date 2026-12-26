"""What a step or a saved command was given and does not use is named; the work is done as before (D-180, #370).

Also what a dry run says it did not check, and the sentences of the gate the
player of long jobs reads (D-176): a changed sentence there must fail here.
"""

from __future__ import annotations

import asyncio
import json

import pytest
import test_play_steps
import test_sequence

from autocad_mcp import palette
from autocad_mcp.core import answers, connection, gate
from autocad_mcp.core.errors import AutocadError, OutcomeUnknown
from autocad_mcp.core.registry import mcp
from autocad_mcp.tools import play_steps, register_all, saved_commands, sequence

register_all()
acad = test_play_steps.acad
gate_env = test_play_steps.gate_env
offline = test_sequence.offline
run = test_sequence._run
LINE = {"tool": "autocad_draw_line", "args": {"start": [0, 0], "end": [100, 0]}}


@pytest.fixture(autouse=True)
def never_the_real_autocad(monkeypatch):
    """A test that forgets to fake the drawing must not find the one open on this PC."""

    def get_app(*args, **kwargs):
        raise AutocadError("offline test: no AutoCAD")

    monkeypatch.setattr(connection, "get_app", get_app)


def saved(**given):
    text = asyncio.run(saved_commands.autocad_saved_command.__wrapped__(**given))
    return json.loads(text)


class TestAParameterBesideAStepsArgs:
    STEPS = [LINE, {**LINE, "layer": "E-POWER"}]

    @pytest.mark.parametrize("dry_run", [False, True])
    def test_the_step_runs_as_before_and_the_answer_names_it(self, offline, dry_run):
        out = run(steps=self.STEPS, dry_run=dry_run)
        assert offline.drawn == ([] if dry_run else [([0.0, 0.0], [100.0, 0.0])] * 2)
        assert out["not_used"] == {"steps": {"layer": {"count": 1, "items": [2], "did_you_mean": "args.layer"}}}
        assert "'layer' in steps 2 (counted from 1), did you mean 'args.layer'?" in out["warning"]
        assert "E-POWER" not in json.dumps(out)
        without = run(steps=[LINE, LINE], dry_run=dry_run)
        assert {k: v for k, v in out.items() if k not in ("warning", "not_used")} == without

    def test_a_name_spelt_another_way_is_still_the_tools_own(self, offline):
        out = run(steps=[{**LINE, "Layer": "E-POWER"}])
        assert out["not_used"] == {"steps": {"Layer": {"count": 1, "items": [1], "did_you_mean": "args.layer"}}}

    @pytest.mark.parametrize("beside", [
        {"note": "the wall base"}, {"comment": "x", "why": "y", "id": 7},  # the step's own note (D-161)
        {"label": "wall"}, {"layer": None},
        {"args": {**LINE["args"], "layer": "0"}, "layer": "0"},  # said twice, nothing lost
        {"space": "model"},  # what it runs with anyway
    ])  # fmt: skip
    def test_what_loses_nothing_is_not_told(self, offline, beside):
        out = run(steps=[{**LINE, **beside}])
        assert "warning" not in out and "not_used" not in out and out["ran"] == 1

    def test_two_values_for_one_parameter_are_told_without_a_wrong_hint(self, offline):
        out = run(steps=[{"tool": LINE["tool"], "args": {**LINE["args"], "layer": "0"}, "layer": "E-POWER"}])
        assert out["not_used"] == {"steps": {"layer": {"count": 1, "items": [1]}}}

    def test_no_and_nought_are_values_too(self):
        steps = [{"tool": "autocad_zoom", "args": {}, "mode": ""}, {"tool": "autocad_list_blocks", "args": {}, "include_counts": False}]
        told = sequence.beside_args(steps, sequence.plan_steps(steps))
        assert [row.name for row in told] == ["mode", "include_counts"]

    def test_a_dry_run_beside_the_args_is_still_refused(self):
        with pytest.raises(AutocadError, match="beside its 'args'"):
            sequence.plan_steps([{**LINE, "dryRun": True}])

    @pytest.mark.parametrize("quiet", [False, True])
    def test_the_gates_first_line_is_the_same(self, acad, monkeypatch, quiet):
        async def closed():
            return None

        monkeypatch.setattr(sequence, "_close_undo_groups", closed)

        def first(step):
            call = mcp.call_tool("autocad_sequence", {"steps": [step], "quiet": quiet})
            return answers.split(asyncio.run(call).content[0].text)

        plain, _ = first(test_play_steps.CIRCLE)
        line, body = first({**test_play_steps.CIRCLE, "layer": "E-POWER"})
        assert line == plain and line.startswith("DONE") and "layer" in json.loads(body)["not_used"]["steps"]


class TestASavedCommand:
    STEP = {"tool": "autocad_draw_line", "args": {"start": [0, 0], "end": ["{{length}}", 0]}}
    INPUTS = {"length": {"description": "mm", "example": 900}}

    def test_saving_names_what_a_step_will_not_use_and_so_does_every_run(self, offline):
        step = {**self.STEP, "layer": "E-POWER"}
        told = {"steps": {"layer": {"count": 1, "items": [1], "did_you_mean": "args.layer"}}}
        out = saved(action="save", name="Run", steps=[step], inputs=self.INPUTS)
        assert out["saved"] == "Run" and out["not_used"] == told and "args.layer" in out["warning"]
        assert saved(action="show", name="Run")["steps"] == [step]  # kept as it was given
        out = saved(action="run", name="Run", inputs={"length": 500})
        assert out["not_used"] == told and offline.drawn == [([0.0, 0.0], [500.0, 0.0])]

    def test_an_unknown_name_in_an_input_is_named(self):
        spec = {"length": {**self.INPUTS["length"], "unit": "mm", "exmple": 5, "max": None}}
        out = saved(action="save", name="Run", steps=[self.STEP], inputs=spec)
        assert out["not_used"] == {"inputs": {"unit": {"count": 1, "items": ["length"]}, "exmple": {"count": 1, "items": ["length"]}}}
        assert saved(action="show", name="Run")["inputs"] == self.INPUTS

    def test_a_near_miss_in_an_input_is_suggested(self):
        spec = {"length": {"desciption": "mm", "example": 900}}
        out = saved(action="save", name="Run", steps=[self.STEP], inputs=spec)
        assert out["not_used"]["inputs"]["desciption"]["did_you_mean"] == "description"

    @pytest.mark.parametrize("beside", ["layer", "note"])
    def test_an_input_that_only_stands_where_nothing_reads_it(self, offline, beside):
        spec = {**self.INPUTS, "colour": {"example": "E-POWER"}}
        out = saved(action="save", name="Run", steps=[{**self.STEP, beside: "{{colour}}"}], inputs=spec)
        assert out["saved"] == "Run" and out["not_used"]["inputs"] == {"colour": {}}
        out = saved(action="run", name="Run", inputs={"length": 500, "colour": "E-LTG"})
        assert out["not_used"]["inputs"] == {"colour": {}} and out["ran"] == 1
        assert "'colour'" in out["warning"] and all(f"'{name}'" in out["warning"] for name in out["not_used"].get("steps", {}))
        assert "E-LTG" not in out["warning"]

    def test_an_input_in_a_label_is_used_and_a_default_nobody_gave_is_not_told(self, offline):
        steps = [{**self.STEP, "label": "run {{mark}}", "note": "{{who}}"}]
        spec = {**self.INPUTS, "mark": {"example": "R1"}, "who": {"default": "office"}}
        assert saved(action="save", name="Run", steps=steps, inputs=spec)["not_used"] == {"inputs": {"who": {}}}
        assert "not_used" not in saved(action="run", name="Run", inputs={"length": 5, "mark": "R2"})

    @pytest.mark.parametrize("dry_run", [False, True])
    def test_what_a_run_does_not_read_is_named(self, offline, dry_run):
        """The steps given with a run are not added to the saved ones: only 'save' reads them (#421)."""
        saved(action="save", name="Run", steps=[self.STEP], inputs=self.INPUTS)
        plain = saved(action="run", name="Run", inputs={"length": 500}, dry_run=dry_run)
        drawn = len(offline.drawn)
        out = saved(action="run", name="Run", inputs={"length": 500}, steps=[LINE], description="longer", dry_run=dry_run)
        assert out["not_used"] == {"action=run": {"steps": {}, "description": {}}}
        assert "'steps' in action=run" in out["warning"] and "longer" not in json.dumps(out)
        assert {k: v for k, v in out.items() if k not in ("warning", "not_used")} == plain
        assert len(offline.drawn) == 2 * drawn  # it ran as before, no step more

    def test_it_is_told_beside_what_the_steps_do_not_use(self, offline):
        saved(action="save", name="Run", steps=[{**self.STEP, "layer": "E-POWER"}], inputs=self.INPUTS)
        out = saved(action="run", name="Run", inputs={"length": 500}, steps=[LINE])
        assert set(out["not_used"]) == {"steps", "action=run"}
        assert "'steps' in action=run" in out["warning"] and "args.layer" in out["warning"]

    @pytest.mark.parametrize(("action", "given", "named"), [
        ("list", {"name": "Run", "inputs": {"length": 5}}, {"name", "inputs"}),
        ("show", {"name": "Run", "inputs": {"length": 5}, "steps": [LINE]}, {"inputs", "steps"}),
        ("delete", {"name": "Run", "inputs": {"length": 5}, "description": "x"}, {"inputs", "description"}),
        ("delete", {"name": "Run", "steps": [LINE], "dry_run": True}, {"steps"}),
    ])  # fmt: skip
    def test_every_other_action_names_it_too(self, action, given, named):
        saved(action="save", name="Run", steps=[self.STEP], inputs=self.INPUTS)
        out = saved(action=action, **given)
        assert set(out["not_used"]) == {f"action={action}"} and set(out["not_used"][f"action={action}"]) == named

    @pytest.mark.parametrize(("action", "given"), [
        ("list", {"dry_run": True}), ("show", {"name": "Run", "inputs": {}, "steps": [], "description": ""}),
        ("run", {"name": "Run", "inputs": {"length": 5}, "steps": []}), ("delete", {"name": "Run"}),
    ])  # fmt: skip
    def test_what_loses_nothing_is_not_told(self, offline, action, given):
        saved(action="save", name="Run", steps=[self.STEP], inputs=self.INPUTS, description="a run")
        assert "not_used" not in saved(action=action, **given)

    def test_a_dry_run_saves_nothing_and_deletes_nothing(self):
        out = saved(action="save", name="Run", steps=[self.STEP], inputs=self.INPUTS, dry_run=True)
        assert out["dry_run"] is True and out["would_save"] == "Run" and "saved" not in out
        assert saved(action="list")["commands"] == []
        saved(action="save", name="Run", steps=[self.STEP], inputs=self.INPUTS)
        before = saved(action="show", name="Run")
        saved(action="save", name="Run", steps=[self.STEP, self.STEP], inputs=self.INPUTS, dry_run=True)
        assert saved(action="show", name="Run") == before  # the one that is there is not written over
        out = saved(action="delete", name="Run", dry_run=True)
        assert out == {"dry_run": True, "would_delete": "Run"}
        assert [one["name"] for one in saved(action="list")["commands"]] == ["Run"]

    def test_a_dry_run_of_a_wrong_command_is_refused_like_the_real_one(self):
        with pytest.raises(AutocadError, match="not declared"):
            saved(action="save", name="Run", steps=[self.STEP], inputs={}, dry_run=True)
        with pytest.raises(AutocadError, match="no saved command"):
            saved(action="delete", name="Run", dry_run=True)


class TestAStepOfAJobFile:
    @pytest.mark.parametrize("name", ["layer", "dry_run", "comment", "Args"])
    def test_a_name_beside_the_args_is_refused_with_nothing_sent(self, acad, name):
        line, out = test_play_steps.play(acad.job(test_play_steps.CIRCLE, {**test_play_steps.CIRCLE, name: "x"}))
        assert line.startswith("REFUSED") and f"'{name}'" in out and "Step 2" in out and acad.ran == []

    def test_only_a_steps_own_name_can_be_a_parameter_too(self):
        """'name' is the step's name in a job file; a tool with a 'name' of its own takes it inside 'args'."""
        from autocad_mcp.acad.steps_file import STEP_KEYS

        own = {key for tool in mcp._tool_manager.list_tools() for key in tool.parameters.get("properties", {})}
        assert own & set(STEP_KEYS) == {"name"}


class TestADryRunSaysWhatItDidNotCheck:
    def test_a_sequence(self, offline):
        steps = [{"tool": "autocad_batch_draw", "args": {"operations": [{"type": "line", "start": [0, 0], "end": [1, 0], "ltype": "X"}]}}]
        out = run(steps=steps, dry_run=True)
        assert sequence.NOT_CHECKED in out["hint"] and "Every step checks out" not in out["hint"]
        assert sequence.NOT_CHECKED.count(".") == 1 and len(sequence.NOT_CHECKED) < 160

    def test_a_saved_command(self, offline):
        saved(action="save", name="Run", steps=[LINE])
        assert sequence.NOT_CHECKED in saved(action="run", name="Run", dry_run=True)["hint"]

    def test_a_job_file(self, acad):
        _, out = test_play_steps.play(acad.job(test_play_steps.CIRCLE), dry_run=True)
        assert sequence.NOT_CHECKED in out["note"] and acad.ran == []


class TestAStepThatOnlyLooked:
    """With 'confirm' left out some tools say what they would do and change nothing: that step did not do its work (#421)."""

    LOOKED = {"confirmed": False, "would_delete": 9}
    CIRCLE = test_play_steps.CIRCLE

    @pytest.fixture(autouse=True)
    def nothing_between_the_steps(self, monkeypatch):
        async def closed():
            return None

        monkeypatch.setattr(sequence, "_close_undo_groups", closed)
        monkeypatch.setattr(test_play_steps.FakeBridge, "stopped", lambda self: False, raising=False)

    @staticmethod
    def through_the_gate(**given):
        call = mcp.call_tool("autocad_sequence", given)
        line, body = answers.split(asyncio.run(call).content[0].text)
        return line, json.loads(body)

    @pytest.mark.parametrize("quiet", [False, True])
    @pytest.mark.parametrize("stop_on_error", [False, True])
    def test_the_steps_after_it_still_run_and_it_is_not_counted_as_done(self, acad, quiet, stop_on_error):
        acad.answer = {2: self.LOOKED}
        test_play_steps.FakeBridge.counted = {"added": 2, "modified": 0, "erased": 0, "objects": []}
        steps = [self.CIRCLE, {**self.CIRCLE, "label": "detach the survey"}, self.CIRCLE]
        line, out = self.through_the_gate(steps=steps, quiet=quiet, stop_on_error=stop_on_error)
        assert len(acad.ran) == 3 and line.startswith("DONE - 2 added")
        assert (out["ran"], out["failed"], out["skipped"], out["only_looked"]) == (2, 0, 0, 1)
        row = out["steps"][1]
        assert row["ok"] is None and row["skipped"] is False and row["why"] == answers.ONLY_LOOKED
        assert row["result"]["would_delete"] == 9
        assert "step 2 (detach the survey) only looked" in out["hint"] and "Stopped" not in out["hint"]

    def test_a_step_that_fails_after_it_is_the_one_it_stopped_at(self, acad, monkeypatch):
        acad.answer = {1: self.LOOKED, 2: AutocadError("locked")}
        monkeypatch.setattr(connection, "mark_writing", lambda: None)
        line, out = self.through_the_gate(steps=[self.CIRCLE] * 3)
        assert line == "NOTHING CHANGED - the job ran and changed nothing in the drawing."  # never "only looked": one failed
        assert (out["ran"], out["failed"], out["skipped"], out["only_looked"]) == (0, 1, 1, 1)
        assert "Stopped at step 2" in out["hint"] and "step 1 (draw circle) only looked" in out["hint"]

    def test_the_stop_command_counts_it_among_the_steps_that_were_sent(self, acad, monkeypatch):
        monkeypatch.setattr(test_play_steps.FakeBridge, "stopped", lambda self: len(acad.ran) == 2)
        acad.answer = {2: self.LOOKED}
        _, out = self.through_the_gate(steps=[self.CIRCLE] * 3)
        assert "after step 2" in out["hint"] and out["skipped"] == 1

    @pytest.mark.parametrize("counted", [None, {"added": 0, "modified": 0, "erased": 0, "objects": []}])
    def test_alone_the_first_line_says_it_only_looked(self, acad, monkeypatch, counted):
        monkeypatch.setattr(connection, "mark_writing", lambda: None)  # a tool that only looks writes nothing
        monkeypatch.setattr(test_play_steps.FakeBridge, "counted", counted)
        acad.answer = {1: self.LOOKED, 2: self.LOOKED}
        line, out = self.through_the_gate(steps=[self.CIRCLE, self.CIRCLE])
        assert line == "NOTHING CHANGED - 2 steps only looked at what they would do, see 'hint' below."
        assert (out["ran"], out["failed"], out["only_looked"]) == (0, 0, 2)
        ended = [call[2:] for call in test_play_steps.FakeBridge.calls if call[0] == "end"]
        assert ended == [(True, "done")]  # the log says as before that the call went well

    def test_undo_is_not_offered_for_more_than_before(self):
        """A look may leave an empty undo step (a selection), so one step back need not be the change."""
        assert gate._one_step(json.dumps({"ran": 1, "failed": 0}))
        assert not gate._one_step(json.dumps({"ran": 1, "failed": 0, "only_looked": 1}))

    def test_the_palette_names_it_and_does_not_say_all_went_well(self, acad):
        acad.answer = {2: self.LOOKED}
        _, out = self.through_the_gate(steps=[self.CIRCLE, self.CIRCLE])
        said = palette.outcome("Tidy", json.dumps(out))
        assert said["ok"] is False and "1 of 2 step(s)" in said["message"] and "only looked" in said["message"]

    def test_a_step_that_was_confirmed_is_as_before(self, acad):
        acad.answer = {1: {"confirmed": True, "deleted": 9}}
        _, out = self.through_the_gate(steps=[self.CIRCLE, self.CIRCLE])
        assert (out["ran"], out["failed"]) == (2, 0) and "only_looked" not in out and "hint" not in out

    def test_what_a_read_says_of_itself_is_its_finding(self, acad):
        acad.answer = {1: {"confirmed": False}}
        _, out = self.through_the_gate(steps=[test_play_steps.LAYERS, self.CIRCLE])
        assert (out["ran"], out["failed"]) == (2, 0)

    def test_the_player_says_it_in_the_same_words(self, acad):
        acad.answer = {1: self.LOOKED}
        _, out = test_play_steps.play(acad.job(self.CIRCLE, self.CIRCLE))
        assert out["stopped_at"]["why"] == answers.ONLY_LOOKED and out["stopped_at"]["did_its_work"] is False


class TestTheGatesSentencesThePlayerReads:
    """gate.py says these to a chat, and the player judges a step by them. Reword one there and this fails."""

    @pytest.mark.parametrize("box", [{"closed": True}, {"closed": False}, {"pressed": "none"}, {}])
    def test_a_box_nobody_asked_for(self, box):
        said = gate.dialog_sentence({"title": "Alert", "pressed": "Esc", **box})
        assert any(sign in said for sign in play_steps._BOX), said

    def test_a_box_the_step_asked_for(self):
        said = gate.dialog_sentence({"title": "Alert", "pressed": "OK", "asked": True, "closed": True})
        assert not any(sign in said for sign in play_steps._BOX), said

    # What the plug-in answers when the modeller asks for erased objects back: how many came, and its own words.
    BACK = [
        (2, None), (1, None), (0, None),
        (0, "Heron could not show the question in time, so it is bringing them back."),
        (1, "1 of 2 erased object(s) came back. Still erased: 1 on a locked layer."),
        (0, "Heron in AutoCAD could not ask or put them back: the drawing is closed."),
    ]  # fmt: skip

    @pytest.mark.parametrize("answer", [None, "Done: 2 objects erased."])  # an answer in fields, and one in words
    @pytest.mark.parametrize("added", [0, 1])
    @pytest.mark.parametrize(("restored", "message"), BACK)
    def test_erased_objects_brought_back_stop_the_job(self, acad, restored, message, added, answer):
        bridge = test_play_steps.FakeBridge
        bridge.counted = {"added": added, "modified": 0, "erased": 2, "objects": []}
        bridge.erase_answer = {"answer": "restored", "restored": restored, "message": message}
        if answer:
            acad.answer = {1: answer}
        line, out = test_play_steps.play(acad.job(test_play_steps.CIRCLE, test_play_steps.CIRCLE))
        assert len(acad.ran) == 1 and out["status"] == "stopped" and "did not keep" in out["stopped_at"]["why"]
        assert out["stopped_at"]["did_its_work"] is (False if restored == 2 and not added else None)

    @pytest.mark.parametrize(("restored", "message"), BACK)
    def test_the_note_that_says_so_is_always_there(self, acad, restored, message):
        bridge = test_play_steps.FakeBridge
        bridge.counted = {"added": 0, "modified": 0, "erased": 2, "objects": []}
        bridge.erase_answer = {"answer": "restored", "restored": restored, "message": message}
        call = mcp.call_tool("autocad_draw_circle", test_play_steps.CIRCLE["args"])
        line, body = answers.split(asyncio.run(call).content[0].text)
        assert play_steps._BROUGHT_BACK in json.loads(body)["heron_note"]

    def test_an_outcome_nobody_knows_without_the_gates_line(self):
        # With the bridge off, or when the gate itself failed, there is no first line to read.
        for text in (f"Error: {OutcomeUnknown()}", "Error: Outcome unknown: Heron itself failed while this step ran."):
            assert play_steps.Said(text, None, None).word == answers.OUTCOME_UNKNOWN

    def test_a_change_undone_whole_begins_with_words_of_its_own(self):
        # The player looks for the text before the first blank to fill in: were there none, every answer would match.
        assert len(gate.WHOLE_UNDONE.partition("{")[0].strip()) > 3 and len(gate.DISCARDED) > 10

    def test_a_change_the_modeller_did_not_keep(self, acad):
        for text in (gate.DISCARDED, gate.WHOLE_UNDONE.format(why="the modeller chose it", what="Draw Circle")):
            acad.ran.clear()
            acad.answer = {1: text}
            _, out = test_play_steps.play(acad.job(test_play_steps.CIRCLE, test_play_steps.CIRCLE), start_at=1)
            assert len(acad.ran) == 1 and out["stopped_at"]["did_its_work"] is False
