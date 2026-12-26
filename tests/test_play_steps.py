"""autocad_play_steps through the real gate, with the bridge, COM and the steps' own tools faked (#313, D-176)."""

from __future__ import annotations

import ast
import asyncio
import inspect
import json
import re
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest
from mcp.server.mcpserver.tools import Tool
from test_gate import FakeBridge
from test_gate import env as gate_env  # noqa: F401 - the gate's own fixture, used by name below

from autocad_mcp.acad import play_record
from autocad_mcp.core import answers, audit, connection, gate, progress
from autocad_mcp.core.errors import AutocadError, OutcomeUnknown
from autocad_mcp.core.registry import mcp, tool_errors
from autocad_mcp.core.risk import RISK, Risk
from autocad_mcp.tools import play_steps, register_all, sequence

register_all()

CIRCLE = {"tool": "autocad_draw_circle", "args": {"center": [0, 0], "radius": 5}}
LISP = {"tool": "autocad_run_lisp", "args": {"expression": "(+ 1 2)"}}
SAVE = {"tool": "autocad_save_drawing", "args": {}}
LAYERS = {"tool": "autocad_list_layers", "args": {}}


@pytest.fixture
def acad(gate_env, monkeypatch, tmp_path):  # noqa: F811
    """The real gate over a fake AutoCAD: what each step was given, and what it answers."""

    class Acad:
        ran: list[tuple[str, dict[str, Any]]] = []
        answer: dict[int, Any] = {}  # by the count of calls: a dict or text to answer, or an exception to raise
        env = gate_env

        def job(self, *steps, name="job.json", **head):
            path = tmp_path / name
            path.write_text(json.dumps({**head, "steps": list(steps)} if head else list(steps)), encoding="utf-8")
            return str(path)

    acad = Acad()
    acad.ran, acad.answer = [], {}

    def stand_in(name, body):
        body.__name__ = name
        monkeypatch.setitem(mcp._tool_manager._tools, name, Tool.from_function(tool_errors(body), name=name))

    def answered(name, given, usual):
        acad.ran.append((name.removeprefix("autocad_"), given))
        got = acad.answer.get(len(acad.ran), usual)
        if RISK[name] is not Risk.READ and not isinstance(got, AutocadError):
            connection.mark_writing()
        if isinstance(got, BaseException):
            raise got
        return got if isinstance(got, str) else json.dumps(got)

    async def circle(center: list[float], radius: float, layer: str | None = None) -> str:
        made = {"created": True, "handle": f"A{len(acad.ran) + 1}", "radius": radius}
        return answered("autocad_draw_circle", {"center": center, "radius": radius}, made)

    async def move(handles: list[str], displacement: list[float]) -> str:
        return answered("autocad_move_entities", {"handles": handles}, {"moved": len(handles), "handles": handles})

    async def lisp(expression: str, expect_box: str | None = None, press: str | None = None) -> str:
        return answered("autocad_run_lisp", {"expression": expression}, {"result": "3", "timed_out": False})

    async def save(path: str | None = None) -> str:
        return answered("autocad_save_drawing", {}, {"saved": "a.dwg"})

    async def layers() -> str:
        return answered("autocad_list_layers", {}, {"layers": [], "count": 2})

    for name, body in (("autocad_draw_circle", circle), ("autocad_move_entities", move), ("autocad_run_lisp", lisp),
                       ("autocad_save_drawing", save), ("autocad_list_layers", layers)):  # fmt: skip
        stand_in(name, body)
    return acad


def play(path, **kwargs) -> tuple[str, Any]:
    """(the plain line, the answer), through the door a chat's call comes in by, with a time limit against a hang."""

    async def call():
        return await asyncio.wait_for(mcp.call_tool("autocad_play_steps", {"path": path, **kwargs}), 20)

    line, body = answers.split(asyncio.run(call()).content[0].text)
    try:
        return line, json.loads(body)
    except ValueError:
        return line, body


def begun() -> list[tuple[str, str]]:
    return [(call[1], call[2]) for call in FakeBridge.calls if call[0] == "begin"]


class TestEachStepIsACallOfItsOwn:
    def test_every_step_goes_through_the_gate_with_its_own_padlock(self, acad):
        line, out = play(acad.job(CIRCLE, LISP, SAVE, LAYERS))
        assert begun() == [
            ("autocad_draw_circle", "change"), ("autocad_run_lisp", "admin"),
            ("autocad_save_drawing", "publish"), ("autocad_list_layers", "read"),
        ]  # fmt: skip
        assert [call[0] for call in FakeBridge.calls if call[0] in ("begin", "end")] == ["begin", "end"] * 4
        assert (out["status"], out["ran"]) == ("finished", {"first": 1, "last": 4, "count": 4})
        assert line == "DONE - steps 1 to 4 of 4 ran; the job is finished."
        assert out["undo"].startswith("2 of these steps changed the drawing.")

    def test_an_autolisp_step_with_admin_off_is_refused_by_the_gate_and_stops_the_job(self, acad, monkeypatch):
        begin = FakeBridge.begin

        def admin_off(self, tool, risk, summary, drawing):
            FakeBridge.refuse = "Admin is off." if risk == "admin" else None
            return begin(self, tool, risk, summary, drawing)

        monkeypatch.setattr(FakeBridge, "begin", admin_off)
        line, out = play(acad.job(CIRCLE, LISP, CIRCLE))
        assert [name for name, _ in acad.ran] == ["draw_circle"]
        assert out["stopped_at"]["step"] == 2 and "Admin is off" in out["stopped_at"]["why"]
        assert line == "DONE - only step 1 of 3: the job STOPPED at step 2."
        assert "start_at=2" in out["go_on"]

    def test_the_player_itself_never_begins_a_job_and_never_waits_for_itself(self, acad):
        play(acad.job(CIRCLE))
        assert "autocad_play_steps" not in [tool for tool, _ in begun()]

    def test_it_is_the_only_tool_that_does_not_go_through_the_gate(self):
        loose = [name for name, tool in mcp._tool_manager._tools.items() if getattr(tool.fn, "heron_calls_other_tools", False)]
        assert loose == ["autocad_play_steps"]

    def test_its_own_code_never_touches_autocad(self):
        """It runs outside the gate, so it may not hold a drawing, a COM object or the COM thread."""
        source = inspect.getsource(play_steps)
        names = {n.id for n in ast.walk(ast.parse(source)) if isinstance(n, ast.Name)}
        assert not names & {"get_doc", "get_acad", "run", "undo_mark", "connection", "pythoncom", "win32com"}

    def test_its_level_keeps_it_out_of_a_read_only_server(self):
        assert RISK["autocad_play_steps"] is Risk.CHANGE

    def test_nothing_is_sent_when_no_drawing_was_checked(self, acad):
        gate.reset()
        line, out = play(acad.job(CIRCLE))
        assert line.startswith("REFUSED") and "Call autocad_status first" in out
        assert acad.ran == [] and begun() == []

    def test_a_drawing_changed_part_way_stops_the_job(self, acad):
        class Switch(dict):
            def get(self, count, usual):
                acad.env["drawing"] = r"C:\other.dwg"
                return usual

        acad.answer = Switch()
        _, out = play(acad.job(CIRCLE, CIRCLE, CIRCLE))
        assert len(acad.ran) == 1 and out["stopped_at"]["step"] == 2
        assert "drawing changed" in out["stopped_at"]["why"]


class TestCheckedBeforeAnythingIsSent:
    @pytest.mark.parametrize(("step", "why"), [
        ({"tool": "autocad_draw_cricle", "args": {}}, "no tool called"),
        ({**CIRCLE, "args": {"center": [0, 0], "radius": 5, "colour": 1}}, "colour"),
        ({**CIRCLE, "args": {"center": [0, 0]}}, "radius"),
        ({**CIRCLE, "args": {"center": "here", "radius": 5}}, "center"),
        ({**LISP, "args": {"expression": "(+ 1 2"}}, "Nothing was sent|bracket|parenthes"),
        ({**LISP, "args": {"expression": '(command "_.QSAVE")'}}, "Publish padlock"),
        ({**LISP, "args": {"expression": "(+ 1 2)", "expect_box": "Alert"}}, "both expect_box"),
        ({**CIRCLE, "args": {**CIRCLE["args"], "dry_run": True}}, "dry run"),
    ])  # fmt: skip
    def test_a_step_that_cannot_run_stops_the_job_before_it_starts(self, acad, step, why):
        line, out = play(acad.job(CIRCLE, step))
        assert line == "REFUSED - the job was not started; no step was sent to AutoCAD."
        assert out.startswith("Error: 1 of the 2 steps") and "Step 2" in out and re.search(why, out)
        assert acad.ran == [] and FakeBridge.calls == []

    def test_everything_wrong_is_said_together_up_to_a_limit(self, acad):
        _, out = play(acad.job(CIRCLE, *[{"tool": "autocad_none", "args": {}}] * 14))
        assert "14 of the 15 steps" in out and out.count("\n- Step") == 10 and "and 4 more" in out

    @pytest.mark.parametrize("tool", sorted(play_steps.NOT_PLAYED))
    def test_what_a_job_cannot_hold(self, acad, tool):
        _, out = play(acad.job(CIRCLE, {"tool": tool, "args": {}}))
        assert "cannot be a step of a job" in out and acad.ran == []

    def test_every_tool_that_moves_the_work_undoes_or_checks_the_units_is_among_them(self):
        assert gate.UNDOES | gate.SESSION_TOOLS | gate._CHECKS_DRAWING | set(sequence.NOT_A_STEP) <= set(play_steps.NOT_PLAYED)
        assert set(gate.STEPS_OF) | {"autocad_play_steps"} <= set(play_steps.NOT_PLAYED)

    def test_a_sequence_and_a_saved_command_cannot_hold_it(self):
        with pytest.raises(AutocadError, match="A sequence cannot contain it"):
            sequence.plan_steps([{"tool": "autocad_play_steps", "args": {"path": "x"}}])

    def test_a_check_only_works_with_autocad_closed(self, monkeypatch, tmp_path):
        path = tmp_path / "job.json"
        path.write_text(json.dumps([{"tool": "autocad_draw_circle", "args": {"center": [0, 0], "radius": 5}}, LISP]))
        line, out = play(str(path), dry_run=True)
        assert line == "NOTHING CHANGED - 2 steps checked, none sent to AutoCAD."
        assert out["status"] == "checked" and out["padlocks_needed"] == {"Changes": 1, "Admin": 1}
        assert not play_record.load(path).begun

    def test_a_job_for_another_drawing(self, acad):
        for wanted, fine in (("a.dwg", True), ("A", True), (r"c:\A.DWG", True), ("b.dwg", False), (r"D:\a.dwg", False)):
            line, out = play(acad.job(CIRCLE, drawing=wanted, name=f"{len(acad.ran)}{fine}{wanted[0]}.json"))
            assert line.startswith("DONE" if fine else "REFUSED"), wanted
        assert "This job is for" in out

    def test_the_path_must_be_whole(self, acad):
        line, out = play("job.json")
        assert line.startswith("REFUSED") and "full path" in out

    def test_the_example_in_the_tool_s_own_help_is_one_that_works(self, acad):
        text = mcp._tool_manager.get_tool("autocad_play_steps").parameters["properties"]["path"]["description"]
        example = next(line for line in text.splitlines() if line.startswith('{"name": "post"'))
        step = json.loads(example[: example.index("}}'") + 2] if "}}'" in example else example)
        assert play(acad.job(step))[1]["status"] == "finished"


class TestStopping:
    def test_an_error_stops_it_and_says_which_steps_ran(self, acad):
        acad.answer = {3: AutocadError("The radius is too small.")}
        line, out = play(acad.job(CIRCLE, CIRCLE, {**CIRCLE, "name": "drain"}, CIRCLE))
        assert len(acad.ran) == 3 and out["ran"] == {"first": 1, "last": 2, "count": 2}
        assert line == "DONE - only steps 1 to 2 of 4: the job STOPPED at step 3."
        assert out["stopped_at"]["name"] == "drain" and "too small" in out["stopped_at"]["why"]
        assert out["stopped_at"]["did_its_work"] is False and "start_at=3" in out["go_on"]

    def test_an_unknown_outcome_is_never_taken_for_done_or_sent_again(self, acad):
        acad.answer = {2: OutcomeUnknown("Outcome unknown: AutoCAD went busy.")}
        path = acad.job(CIRCLE, CIRCLE, CIRCLE)
        line, out = play(path)
        assert line.startswith("OUTCOME UNKNOWN - ") and out["stopped_at"]["did_its_work"] is None
        assert "Look at the drawing first" in out["go_on"]
        line, out = play(path)  # nothing goes on by itself
        assert line.startswith("REFUSED") and "outcome is not known" in out and len(acad.ran) == 2

    @pytest.mark.parametrize("answer", [
        {"result": None, "lisp_error": "bad argument type", "timed_out": False},
        {"result": None, "timed_out": True},
        {"result": "1", "cancelled_command": "LINE"},
        {"chunks": 3, "chunks_finished": 1},
        {"sent": "x", "completed": False},
        {"moved": 2, "failed": [{"handle": "1F", "reason": "locked"}]},
        {"confirmed": False, "would_delete": 9},
    ])  # fmt: skip
    def test_an_answer_that_says_its_own_work_went_wrong(self, acad, answer):
        acad.answer = {1: answer}
        _, out = play(acad.job(LISP, CIRCLE))
        assert out["status"] == "stopped" and len(acad.ran) == 1

    def test_a_job_that_expects_exactly_that_goes_on(self, acad):
        acad.answer = {1: {"confirmed": False, "would_delete": 9}}
        _, out = play(acad.job({**LISP, "expect": {"confirmed": False, "would_delete": 9}}, CIRCLE))
        assert out["status"] == "finished"

    def test_a_read_that_found_failures_has_not_failed(self, acad):
        acad.answer = {1: {"failures": [{"reason": "busy"}]}}
        assert play(acad.job(LAYERS, CIRCLE))[1]["status"] == "finished"

    def test_an_answer_that_is_not_what_the_job_expects(self, acad):
        line, out = play(acad.job(CIRCLE, {**CIRCLE, "expect": {"radius": 6}}, CIRCLE))
        assert "radius: expected 6, got 5" in out["stopped_at"]["why"]
        assert out["stopped_at"]["did_its_work"] is True and out["ran"]["last"] == 2
        assert "start_at=3" in out["go_on"] and line.startswith("DONE - only steps 1 to 2 of 3")

    def test_the_plain_line_can_be_expected(self, acad):
        assert play(acad.job({**CIRCLE, "expect": "DONE"}))[1]["status"] == "finished"

    def test_a_discard_stops_it(self, acad):
        FakeBridge.ask_to_keep, FakeBridge.answer = True, "discard"
        line, out = play(acad.job(CIRCLE, CIRCLE))
        assert len(acad.ran) == 1 and "did not keep" in out["stopped_at"]["why"]
        assert out["stopped_at"]["did_its_work"] is False and out["ran"] is None and line.startswith("NOTHING CHANGED")

    @pytest.mark.parametrize("restored", [2, 1, 0])
    def test_objects_the_modeller_had_brought_back_stop_it(self, acad, restored):
        FakeBridge.counted = {"added": 0, "modified": 0, "erased": 2, "objects": []}
        FakeBridge.erase_answer = {"answer": "restored", "restored": restored}
        _, out = play(acad.job(CIRCLE, CIRCLE))
        assert len(acad.ran) == 1 and out["status"] == "stopped"

    def test_heronstop_stops_it(self, acad):
        class Stop(dict):
            def get(self, count, usual):
                FakeBridge.refuse = "Stopped by HERONSTOP."
                return usual

        acad.answer = Stop()
        _, out = play(acad.job(CIRCLE, CIRCLE))
        assert len(acad.ran) == 1 and "HERONSTOP" in out["stopped_at"]["why"]

    def test_the_same_rules_hold_with_the_plug_in_checks_off(self, acad, monkeypatch):
        monkeypatch.setenv("HERON_AUTOCAD_BRIDGE", "off")
        acad.answer = {2: AutocadError("No."), 4: OutcomeUnknown("Outcome unknown: busy.")}
        assert play(acad.job(CIRCLE, CIRCLE))[1]["stopped_at"]["step"] == 2
        assert play(acad.job(CIRCLE, CIRCLE, name="b.json"))[1]["stopped_at"]["did_its_work"] is None

    def test_a_warning_is_passed_on_whole_and_the_job_goes_on(self, acad):
        acad.answer = {1: {"radius": 5, "size_warning": "w" * 500}}
        _, out = play(acad.job(CIRCLE, CIRCLE))
        assert out["status"] == "finished" and out["warnings"] == [{"step": 1, "size_warning": "w" * 500}]


class TestPartsAndGoingOn:
    def clock(self, monkeypatch, each):
        """Every look at the clock is ``each`` seconds later."""
        now = [0.0]

        def tick():
            now[0] += each
            return now[0]

        monkeypatch.setattr(play_steps, "time", SimpleNamespace(monotonic=tick))  # asyncio keeps the real clock

    def test_a_long_job_is_played_in_parts_and_every_step_runs_once(self, acad, monkeypatch):
        self.clock(monkeypatch, 2)
        path = acad.job(*[{**CIRCLE, "args": {"center": [n, 0], "radius": 5}} for n in range(12)])
        line, out = play(path, max_seconds=10)
        parts = 1
        while out["status"] == "paused":
            assert "NOT finished" in line and line.endswith(f"start_at={out['next_step']}.")
            line, out = play(path, start_at=out["next_step"], max_seconds=10)
            parts += 1
        assert out["status"] == "finished" and parts > 1
        assert [given["center"][0] for _, given in acad.ran] == list(range(12))

    def test_a_step_that_has_begun_is_never_cut_off(self, acad, monkeypatch):
        self.clock(monkeypatch, 1000)
        assert play(acad.job(CIRCLE, CIRCLE), max_seconds=5)[1]["ran"]["count"] == 1

    def test_a_job_played_here_is_not_played_again_by_mistake(self, acad):
        path = acad.job(CIRCLE)
        play(path)
        line, out = play(path)
        assert line.startswith("REFUSED") and "already played in this drawing" in out and "all 1 steps" in out
        assert len(acad.ran) == 1
        assert play(path, start_at=1)[1]["status"] == "finished" and len(acad.ran) == 2

    def test_the_same_job_in_another_drawing_starts_from_the_beginning(self, acad):
        path = acad.job(CIRCLE)
        play(path)
        acad.env["drawing"] = r"C:\b.dwg"
        gate.reset(looked_at=r"C:\b.dwg")
        assert play(path)[1]["status"] == "finished"

    def test_it_never_goes_on_in_another_drawing(self, acad):
        acad.answer = {2: AutocadError("No.")}
        path = acad.job(CIRCLE, CIRCLE, CIRCLE)
        play(path)
        acad.env["drawing"] = r"C:\b.dwg"
        gate.reset(looked_at=r"C:\b.dwg")
        line, out = play(path, start_at=2)
        assert line.startswith("REFUSED") and "were played in a.dwg" in out and len(acad.ran) == 2

    def test_going_on_by_the_name_of_a_step(self, acad):
        acad.answer = {2: AutocadError("No.")}
        path = acad.job(CIRCLE, {**CIRCLE, "name": "Drain"}, CIRCLE)
        play(path)
        assert play(path, start_at="drain")[1]["ran"] == {"first": 2, "last": 3, "count": 2}

    def test_a_cancelled_call_leaves_no_doubt(self, acad):
        acad.answer = {2: asyncio.CancelledError()}
        path = acad.job(CIRCLE, CIRCLE, CIRCLE)
        with pytest.raises(asyncio.CancelledError):
            play(path)
        line, out = play(path)
        assert line.startswith("REFUSED") and "step 2 was sent and its outcome is not known" in out
        assert "start_at=3" in out and "start_at=2" in out and len(acad.ran) == 2

    def test_changed_steps_and_steps_sent_again_are_said(self, acad):
        play(acad.job(CIRCLE, CIRCLE, CIRCLE))
        _, out = play(acad.job(CIRCLE, CIRCLE, LAYERS), start_at=2)
        assert any("has changed" in note for note in out["notes"])
        assert any("Steps 2 to 3 had run before" in note for note in out["notes"])

    def test_two_plays_at_once(self, acad):
        path = acad.job(CIRCLE)

        async def both():
            async with play_steps._playing:
                return await asyncio.wait_for(mcp.call_tool("autocad_play_steps", {"path": path}), 10)

        assert "being played in this chat already" in asyncio.run(both()).content[0].text
        assert acad.ran == []


class TestHandingHandlesOn:
    POST = {**CIRCLE, "name": "post"}
    MOVE = {"tool": "autocad_move_entities", "args": {"handles": ["{{post.handle}}"], "displacement": [1, 0]}}

    def test_a_later_step_gets_the_handle(self, acad):
        play(acad.job(self.POST, CIRCLE, self.MOVE))
        assert acad.ran[2] == ("move_entities", {"handles": ["A1"]})

    def test_and_in_a_later_part_too(self, acad):
        acad.answer = {2: AutocadError("No.")}
        path = acad.job(self.POST, CIRCLE, self.MOVE)
        play(path)
        play(path, start_at=2)
        assert acad.ran[-1] == ("move_entities", {"handles": ["A1"]})

    def test_without_a_record_it_says_where_to_start(self, acad):
        line, out = play(acad.job(self.POST, self.MOVE), start_at=2)
        assert line.startswith("REFUSED") and "no record" in out and acad.ran == []

    def test_a_record_someone_wrote_in_is_not_believed(self, acad):
        acad.answer = {2: AutocadError("No.")}
        path = acad.job(self.POST, CIRCLE, self.MOVE)
        play(path)
        file = play_record.load(Path(path)).file
        file.write_text(file.read_text(encoding="utf-8").replace('"A1"', '"A1) (command"'), encoding="utf-8")
        assert play(path, start_at=2)[0].startswith("REFUSED") and len(acad.ran) == 2

    def test_a_text_from_the_drawing_never_becomes_a_step_s_code(self, acad):
        acad.answer = {1: {"handle": '1F")) (command "_.ERASE" "_ALL'}}
        code = {"tool": "autocad_run_lisp", "args": {"expression": '(handent "{{post.handle}}")'}}
        _, out = play(acad.job(self.POST, code))
        assert len(acad.ran) == 1 and "is not a handle" in out["stopped_at"]["why"]

    def test_an_answer_without_it_stops_the_job_at_once(self, acad):
        acad.answer = {1: {"moved": 1}}
        _, out = play(acad.job(self.POST, CIRCLE, self.MOVE))
        assert len(acad.ran) == 1 and "has none" in out["stopped_at"]["why"]


class TestWhatTheChatIsTold:
    def test_the_answer_stays_readable_for_a_thousand_steps(self, acad):
        acad.answer = {n: {"radius": 5, "warning": "look here " * 5} for n in range(1, 100)}
        line, out = play(acad.job(*[{**CIRCLE, "label": "a long label for a step " * 3}] * 1000), max_seconds=600)
        assert out["ran"]["first"] == 1 and "not listed" in out["steps_left_out"]
        assert len(json.dumps(out, indent=2)) < 41_000

    def test_whole_answers_end_the_part_when_it_is_full(self, acad):
        acad.answer = {n: {"radius": 5, "points": ["x" * 90] * 100} for n in range(1, 50)}
        path = acad.job(*[CIRCLE] * 20)
        _, out = play(path, full_answers=True)
        assert out["status"] == "paused" and "full" in out["go_on"] and len(json.dumps(out, indent=2)) < 41_000
        assert out["steps"][0]["answer"]["radius"] == 5

    def test_the_answer_it_stopped_at_is_cut_when_it_is_huge(self, acad):
        acad.answer = {1: "Error: " + "x" * 90_000}
        assert len(json.dumps(play(acad.job(CIRCLE))[1])) < 20_000

    def test_the_log_has_a_line_for_each_step_and_one_for_the_job(self, acad, monkeypatch):
        lines = []
        monkeypatch.setattr(audit, "record", lambda **fields: lines.append((fields["tool"], fields["outcome"])))
        play(acad.job(CIRCLE, LISP))
        assert lines == [("autocad_draw_circle", "done"), ("autocad_run_lisp", "done"), ("autocad_play_steps", "done")]

    def test_the_progress_notes_say_which_step_and_only_rise(self, acad, monkeypatch):
        sent = []

        class Context:
            async def report_progress(self, progress, total=None, message=None):
                sent.append((progress, message))

        monkeypatch.setattr(progress, "current", lambda: Context())
        monkeypatch.setattr(play_steps, "NOTE_EVERY", 0)
        play(acad.job(CIRCLE, {**CIRCLE, "name": "drain"}))
        assert [message for _, message in sent] == ["Step 1 of 2", "Step 2 of 2 (drain)"]
        inner = play_steps._StepContext(Context(), play_steps.time.monotonic())
        inner.where = "Step 2 of 2"
        asyncio.run(inner.report_progress(progress=3, message="Still working: Draw Circle (3 s so far)."))
        assert sent[-1][1] == "Step 2 of 2: Still working: Draw Circle (3 s so far)."
        assert [at for at, _ in sent] == sorted(at for at, _ in sent)

    def test_a_real_client_hears_the_notes_and_gets_the_answer(self, acad, monkeypatch):
        from mcp.client.client import Client

        monkeypatch.setattr(play_steps, "NOTE_EVERY", 0)
        monkeypatch.setattr(progress, "EVERY", 0.01)
        heard = []

        async def hear(at, total, message):
            heard.append((at, message))

        async def call():
            async with Client(mcp) as client:
                return await client.call_tool("autocad_play_steps", {"path": acad.job(CIRCLE, LISP)}, progress_callback=hear)

        assert "finished" in asyncio.run(call()).content[0].text
        assert [message for _, message in heard if message in ("Step 1 of 2", "Step 2 of 2")] == ["Step 1 of 2", "Step 2 of 2"]
        assert [at for at, _ in heard] == sorted(at for at, _ in heard)

    def test_a_padlock_known_to_be_off_is_said_before_the_first_step(self, acad, monkeypatch):
        locks = {"changes": True, "publish": True, "admin": False, "ask_to_keep": False}
        monkeypatch.setattr(play_steps, "padlocks_now", lambda report, chosen: locks)
        line, out = play(acad.job(CIRCLE, CIRCLE, LISP))
        assert line.startswith("REFUSED") and "Admin is off" in out and "step 3" in out and acad.ran == []
        locks.update(admin=True, ask_to_keep=True)
        assert any("Ask to Keep is on" in note for note in play(acad.job(CIRCLE, LISP))[1]["notes"])


def test_the_example_in_the_reference_is_one_that_works(acad):
    """docs/03: a modeller copies it, so it must pass the check as it stands."""
    text = (Path(__file__).resolve().parents[1] / "docs" / "03-tools-reference.md").read_text(encoding="utf-8")
    [example] = [block for block in re.findall(r"```json\n(.*?)```", text, re.S) if '"steps"' in block]
    job = json.loads(example)
    _, out = play(acad.job(*job["steps"], name="docs.json"))
    assert out["status"] == "finished" and acad.ran[1] == ("move_entities", {"handles": ["A1"]})
