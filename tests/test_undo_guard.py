"""Undo Heron's last change never takes the modeller's own work (#397, D-184).

The plug-in says whether the drawing changed since Heron's last job. Plug-ins
1.8 to 1.10 forget it at the next job that may write, so the second "undo
that" went through. The plug-in here forgets it in the same way.
"""

from __future__ import annotations

import asyncio
import json

import pytest
import test_gate
from test_gate import audit_lines, make_tool

from autocad_mcp.core import gate
from autocad_mcp.core.errors import AutocadError, OutcomeUnknown
from autocad_mcp.tools import activity, saved_commands, sequence

env = test_gate.env  # the gate with the bridge and COM faked


class OldPlugin(test_gate.FakeBridge):
    changed = False  # something changed outside a Heron job since the last one that may write
    before_job: bool | None = False
    answers = True

    def begin(self, tool, risk, summary, drawing):
        if risk not in ("read", "view"):
            OldPlugin.before_job, OldPlugin.changed = OldPlugin.changed, False
        return super().begin(tool, risk, summary, drawing)

    def since_last(self, job):
        return OldPlugin.before_job if OldPlugin.answers else None


@pytest.fixture
def cad(env, monkeypatch):
    """A drawing Heron drew one line in, and what was sent to its command line."""
    sent: list[str] = []

    class Doc:
        FullName = Name = r"C:\a.dwg"

        def SendCommand(self, text):
            sent.append(text)

        def HandleToObject(self, handle):
            raise KeyError(handle)  # gone, as after an undo that took

    async def direct(work):
        return work()

    OldPlugin.changed, OldPlugin.before_job, OldPlugin.answers = False, False, True
    monkeypatch.setattr(gate, "Bridge", OldPlugin)
    monkeypatch.setattr(gate, "_last_change", None)
    monkeypatch.setattr(gate, "_no_undo", gate.NO_CHANGE_YET)
    monkeypatch.setattr(activity, "run", direct)
    monkeypatch.setattr(activity, "get_doc", Doc)
    monkeypatch.setattr(activity.sessions, "target", lambda: None)
    gate._activity.clear()
    line, _ = make_tool("autocad_draw_line")
    asyncio.run(line())
    assert gate.last_change() is not None
    return sent


def undo() -> str:
    return asyncio.run(activity.autocad_undo_last())


def test_with_nothing_in_between_it_undoes_herons_change(cad):
    assert '"undone"' in undo() and cad == ["_.UNDO 1 "]


def test_asked_a_second_time_it_still_refuses(cad):
    OldPlugin.changed = True  # the modeller draws something himself
    first, second = undo(), undo()
    assert "your own work" in first and "your own work" in second
    assert cad == [], "the second undo took the modeller's own work"


def in_between(name: str, writes: bool, **kwargs):
    tool, _ = make_tool(name, writes=writes, **kwargs)
    return lambda: asyncio.run(tool())


@pytest.mark.parametrize("other", [
    in_between("autocad_move_entities", writes=False, raises=AutocadError("No such handle.")),
    in_between("autocad_save_drawing", writes=False),
    in_between("autocad_set_variable", writes=False),
    in_between("autocad_audit", writes=False),
], ids=["a failed job", "a save", "a setting that stayed as it was", "a check"])  # fmt: skip
def test_a_job_in_between_does_not_make_it_forget(cad, other):
    OldPlugin.changed = True
    other()
    assert undo().startswith("REFUSED") and cad == []


def test_a_dry_run_in_between_does_not_make_it_forget(cad):
    OldPlugin.changed = True
    tool, _ = make_tool("autocad_draw_circle")
    asyncio.run(tool(dry_run=True))
    assert undo().startswith("REFUSED") and cad == []


def test_when_the_plugin_cannot_say_it_is_not_sure_afterwards_either(cad):
    OldPlugin.answers = False
    in_between("autocad_move_entities", writes=False)()
    OldPlugin.answers = True
    said = undo()
    assert "cannot tell whether the drawing changed" in said and "Ctrl+Z" in said and cad == []


def test_what_changes_during_a_job_that_wrote_nothing_is_not_herons(cad):
    test_gate.FakeBridge.counted = {"added": 1, "modified": 0, "erased": 0, "erased_handles": []}
    in_between("autocad_move_entities", writes=False)()
    test_gate.FakeBridge.counted = None
    assert "your own work" in undo() and cad == []


def test_a_new_change_of_heron_starts_afresh(cad):
    OldPlugin.changed = True
    in_between("autocad_draw_line", writes=True)()
    undo()
    assert cad == ["_.UNDO 1 "]


def test_an_undo_that_was_sent_and_not_proven_is_not_sent_again(cad, monkeypatch):
    def unknown():
        raise OutcomeUnknown("Outcome unknown: AutoCAD went busy.")

    real = activity.get_doc

    class Busy(real):
        def SendCommand(self, text):
            super().SendCommand(text)
            unknown()

    monkeypatch.setattr(activity, "get_doc", Busy)
    assert "Outcome unknown" in undo()
    monkeypatch.setattr(activity, "get_doc", real)
    assert "cannot say how it ended" in undo()
    assert cad == ["_.UNDO 1 "]


def test_the_activity_list_says_it_cannot_be_undone(cad):
    OldPlugin.changed = True
    in_between("autocad_move_entities", writes=False, raises=AutocadError("No such handle."))()
    said = json.loads(asyncio.run(activity.autocad_activity()))["undo_last"]
    assert said["possible"] is False and "changed after it" in said["why"]
    assert gate.companion_state()["last_change"] is None


def test_a_normal_undo_is_logged_as_before(cad):
    undo()
    line = audit_lines()[-1]
    assert (line["tool"], line["ok"], line["outcome"]) == ("autocad_undo_last", True, "done")
    assert "stopped" not in line


# Loading the two tools tells the gate that they run steps.
assert gate.STEPS_OF[sequence.SELF] is sequence.steps_of
assert gate.STEPS_OF["autocad_saved_command"] is saved_commands.steps_of


def steps(ran: int, failed: int = 0) -> str:
    return json.dumps({"dry_run": False, "ran": ran, "failed": failed, "skipped": 0, "steps": []})


@pytest.mark.parametrize("tool", ["autocad_sequence", "autocad_saved_command"])
@pytest.mark.parametrize("result", [steps(3), steps(1, failed=1), "no count of steps"], ids=["3 ran", "1 of 2 ran", "not said"])
def test_several_steps_with_no_mark_are_not_undone_by_one_step_back(cad, tool, result):
    """Each step is an undo step of its own (D-180): one step back took the last one and said all was undone."""
    in_between(tool, writes=True, result=result)()
    said = undo()
    assert "Nothing was changed" in said and "each an undo step of its own" in said and cad == []
    assert "each an undo step" in json.loads(asyncio.run(activity.autocad_activity()))["undo_last"]["why"]


def test_a_sequence_of_one_step_is_undone(cad):
    in_between("autocad_sequence", writes=True, result=steps(1))()
    assert '"undone"' in undo() and cad == ["_.UNDO 1 "]


def test_several_steps_with_a_mark_are_undone_whole(cad, monkeypatch):
    async def marked():
        return True

    monkeypatch.setattr(gate, "_mark", marked)
    monkeypatch.setattr(test_gate.FakeBridge, "ask_to_keep", True)
    in_between("autocad_sequence", writes=True, result=steps(3))()
    assert '"undone"' in undo() and cad == ["_.UNDO _Back "]


def test_what_heron_made_is_named_and_looked_for_after_the_undo(cad, monkeypatch):
    """The plain first line stood before the JSON, so the handles were lost and "undone" was said unproven."""
    assert json.loads(asyncio.run(activity.autocad_activity()))["jobs"][-1]["created"] == ["2A"]
    assert json.loads(undo().split("\n\n", 1)[1])["removed"] == ["2A"]


def test_an_undo_that_did_not_take_is_said(cad, monkeypatch):
    monkeypatch.setattr(activity.get_doc, "HandleToObject", lambda self, handle: object())
    said = undo()
    assert said.startswith("OUTCOME UNKNOWN") and "still there: 2A" in said and cad == ["_.UNDO 1 "]


def test_a_list_of_big_jobs_stays_short_enough_for_a_chat(cad):
    """A batch names up to 200 handles, and the list takes 50 jobs: the older ones then only say how many."""
    made = json.dumps({"created": 300, "handles": [f"{0x1A2B3C00 + i:X}" for i in range(300)]})
    for _ in range(20):
        in_between("autocad_batch_draw", writes=True, result=made)()
    text = asyncio.run(activity.autocad_activity(limit=50))
    jobs = json.loads(text)["jobs"]
    assert len(jobs) == 21 and len(text) < 40_000
    assert len(jobs[0]["created"]) == 200 and jobs[0]["created_count"] == 300
    assert "created" not in jobs[10] and jobs[10]["created_count"] == 300
    assert jobs[-1]["created_count"] == 1
