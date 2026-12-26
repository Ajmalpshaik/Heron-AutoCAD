"""Going back to Heron's UNDO mark, and the check after it, in the drawing the mark is in (#369, D-179). No AutoCAD.

Every drawing uses the same handle numbers, so a look in whichever drawing is in front proves nothing.
"""

from __future__ import annotations

import asyncio
import json

import pytest
from test_gate import EXPLODED, FakeBridge, call, env, make_tool  # noqa: F401 - env is a fixture

from autocad_mcp.core import answers, gate
from autocad_mcp.core.errors import AutocadError

REAL = {name: getattr(gate, name) for name in ("_mark", "_discard", "_still_there")}
PLAN, OTHER = r"C:\jobs\plan.dwg", r"C:\jobs\other.dwg"


class Drawing:
    """An open drawing: its live handles, and what one UNDO Back to its mark puts back or takes away."""

    def __init__(self, path, window, live=(), back=()):
        self.FullName, self.Name, self.HWND = path, path.rsplit("\\", 1)[-1], window
        self.live, self.at_mark = set(live), set(back)
        self.sent, self.in_command = [], 0

    def GetVariable(self, name):  # noqa: N802
        return {"UNDOCTL": 1, "CMDACTIVE": self.in_command}[name]

    def SendCommand(self, text):  # noqa: N802
        self.sent.append(text)
        if "_Back" in text:
            self.live = set(self.at_mark)

    def HandleToObject(self, handle):  # noqa: N802
        if handle not in self.live:
            raise KeyError(handle)
        return handle


class App:
    def __init__(self, *drawings):
        self.open, self.ActiveDocument = list(drawings), drawings[0]
        self.Documents = self

    @property
    def Count(self):  # noqa: N802
        return len(self.open)

    def Item(self, i):  # noqa: N802
        return self.open[i]


@pytest.fixture
def acad(monkeypatch):
    """plan.dwg in front with the block B1 exploded into P1 and P2; other.dwg open behind it."""
    plan = Drawing(PLAN, 11, live={"P1", "P2", "KEEP"}, back={"B1", "KEEP"})
    app = App(plan, Drawing(OTHER, 22, live={"P1", "B1"}, back={"OLD"}))

    async def run(fn):
        return fn()

    monkeypatch.setattr(gate, "run", run)
    monkeypatch.setattr(gate, "get_app", lambda: app)
    return app


def go(coro):
    return asyncio.run(coro)


# --- going back, and looking ----------------------------------------------------


def test_the_undo_never_goes_into_another_drawing(acad):
    plan, other = acad.open
    assert go(gate._mark()) is True
    acad.ActiveDocument = other
    with pytest.raises(AutocadError, match=r"other\.dwg is in front.*no UNDO.*plan\.dwg"):
        go(gate._discard())
    assert other.sent == [] and "_.UNDO _Back " not in plan.sent and "B1" in other.live


def test_in_a_command_no_undo_is_typed_into_its_prompt(acad):
    """He started LINE before he pressed Discard: "_.UNDO _Back" would have been the line's next point (#418)."""
    plan = acad.open[0]
    go(gate._mark())
    plan.in_command = 1
    with pytest.raises(AutocadError, match="press Esc in AutoCAD, then UNDO > Back"):
        go(gate._discard())
    assert plan.sent == ["_.UNDO _Mark "]
    plan.in_command = 0
    go(gate._discard())
    assert plan.live == {"B1", "KEEP"}


def test_the_look_is_in_the_drawing_with_the_mark_whatever_is_in_front(acad):
    go(gate._mark())
    acad.ActiveDocument = acad.open[1]
    assert go(gate._still_there(["B1", "P1", "KEEP"])) == ["P1", "KEEP"]


def test_a_save_as_during_the_question_is_the_same_drawing(acad):
    plan = acad.open[0]
    go(gate._mark())
    plan.FullName, plan.Name = r"C:\jobs\plan-2.dwg", "plan-2.dwg"
    go(gate._discard())
    assert plan.live == {"B1", "KEEP"}


def test_a_drawing_whose_window_changed_is_found_by_its_name(acad):
    # Pulled out into a floating window, for example.
    go(gate._mark())
    acad.open[0].HWND = 99
    go(gate._discard())
    assert acad.open[0].sent[-1] == "_.UNDO _Back "


def test_should_two_drawings_give_one_window_number_the_name_decides(acad):
    # That each open drawing gives a number of its own is not proven in every AutoCAD.
    acad.open[1].HWND = acad.open[0].HWND
    go(gate._mark())
    go(gate._discard())
    assert acad.open[0].live == {"B1", "KEEP"}
    acad.ActiveDocument = acad.open[1]
    with pytest.raises(AutocadError, match="no UNDO"):
        go(gate._discard())


def test_two_open_copies_of_one_file_are_not_guessed_between(acad):
    go(gate._mark())
    acad.open[0].HWND, acad.open[1].FullName, acad.open[1].HWND = 98, PLAN, 99
    with pytest.raises(AutocadError, match=r"cannot tell which open drawing.*plan\.dwg.*no UNDO"):
        go(gate._discard())
    assert not any("_Back" in text for doc in acad.open for text in doc.sent)


def test_when_autocad_will_not_list_its_drawings_the_one_in_front_still_counts(acad, monkeypatch):
    def broken(self, i):
        raise RuntimeError("no list")

    go(gate._mark())
    monkeypatch.setattr(App, "Item", broken)
    go(gate._discard())
    assert acad.open[0].live == {"B1", "KEEP"}
    acad.ActiveDocument = acad.open[1]
    with pytest.raises(AutocadError, match="no UNDO"):
        go(gate._discard())


def test_a_drawing_closed_meanwhile_cannot_be_checked(acad):
    go(gate._mark())
    acad.open.pop(0)
    acad.ActiveDocument = acad.open[0]
    with pytest.raises(AutocadError, match=r"could not check in plan\.dwg"):
        go(gate._still_there(["B1"]))


# --- the whole question, through the gate ----------------------------------------


@pytest.fixture
def whole(env, acad, monkeypatch):  # noqa: F811 - the fixture above
    """The gate with its real mark, undo and look, over the two drawings."""
    env["drawing"] = PLAN
    gate.reset(looked_at=PLAN)
    for name, real in REAL.items():
        monkeypatch.setattr(gate, name, real)
    return acad


def explode(monkeypatch, acad, erased, answer="undo_whole", during=None):
    """Run a replace job through the gate: its answer. ``during`` runs while the question is open."""
    FakeBridge.counted = {"added": 2, "modified": 0, "erased": len(erased), "erased_handles": list(erased)}
    FakeBridge.erase_answer = {"answer": answer, "restored": 0, "asked": True}
    if during:
        asked = FakeBridge.ask_erase

        def ask(self, *args, **kwargs):
            during()
            return asked(self, *args, **kwargs)

        monkeypatch.setattr(FakeBridge, "ask_erase", ask)
    return call(make_tool("autocad_explode", EXPLODED)[0])


def test_undone_and_proven_reads_as_before(whole, monkeypatch):
    first, rest = answers.split(explode(monkeypatch, whole, ["B1"]))
    assert first.startswith("NOTHING CHANGED") and "undid the whole change" in first and rest.startswith("Undone: ")


def test_an_object_erased_in_another_drawing_is_not_called_a_failed_undo(whole, monkeypatch):
    first, rest = answers.split(explode(monkeypatch, whole, ["B1", "X7"]))
    assert first.startswith("OUTCOME UNKNOWN") and "X7" in first and "B1" not in first
    assert "not in plan.dwg" in first and "another open drawing" in first
    assert "did not take" not in rest and "went back to its UNDO mark" in rest


def test_with_one_drawing_open_a_missing_object_is_a_failed_undo(whole, monkeypatch):
    whole.open.pop()
    monkeypatch.setattr(FakeBridge, "drawing_seq_at_begin", 5, raising=False)
    monkeypatch.setattr(FakeBridge, "drawing_events", lambda self, since: {"events": [], "active": PLAN}, raising=False)
    first, rest = answers.split(explode(monkeypatch, whole, ["B1", "X7"]))
    assert first.startswith("OUTCOME UNKNOWN") and "not back: X7" in first and "another open drawing" not in first
    assert "did not take" in rest


def test_a_drawing_closed_during_the_job_leaves_it_open_where_the_object_was(whole, monkeypatch):
    whole.open.pop()
    monkeypatch.setattr(FakeBridge, "drawing_seq_at_begin", 5, raising=False)
    closed = {"events": [{"kind": "closed", "drawing": OTHER}], "active": PLAN}
    monkeypatch.setattr(FakeBridge, "drawing_events", lambda self, since: closed, raising=False)
    assert "another open drawing" in answers.split(explode(monkeypatch, whole, ["X7"]))[0]


def test_the_same_number_in_this_drawing_does_not_hide_a_miss(whole, monkeypatch):
    # KEEP was never erased in plan.dwg, so finding it there after the undo proves nothing.
    first, rest = answers.split(explode(monkeypatch, whole, ["B1", "KEEP"]))
    assert first.startswith("OUTCOME UNKNOWN") and "could not check" in first and "KEEP" in first
    assert "did not take" not in rest


def test_a_number_erased_in_two_drawings_is_not_called_back(whole, monkeypatch):
    first = answers.split(explode(monkeypatch, whole, ["B1", "B1"]))[0]
    assert first.startswith("OUTCOME UNKNOWN") and "could not check" in first and "B1" in first


def test_a_new_object_still_there_is_a_failed_undo(whole, monkeypatch):
    whole.open[0].at_mark.add("P2")
    first, rest = answers.split(explode(monkeypatch, whole, ["B1"]))
    assert "still there: P2" in first and "did not take" in rest


def test_another_drawing_in_front_at_the_answer_gets_no_undo(whole, monkeypatch):
    plan, other = whole.open
    done = explode(monkeypatch, whole, ["B1"], during=lambda: setattr(whole, "ActiveDocument", other))
    first, rest = answers.split(done)
    assert first.startswith("OUTCOME UNKNOWN") and "plan.dwg" in rest and "no UNDO" in rest
    assert other.sent == [] and "B1" not in plan.live


def test_the_look_failing_is_not_the_undo_failing(whole, monkeypatch):
    look, asked = gate._still_there, []

    async def busy_after(handles):
        asked.append(handles)
        if len(asked) > 1:
            raise AutocadError("AutoCAD stayed busy.")
        return await look(handles)

    monkeypatch.setattr(gate, "_still_there", busy_after)
    first, rest = answers.split(explode(monkeypatch, whole, ["B1"]))
    assert first.startswith("OUTCOME UNKNOWN") and "went back to its UNDO mark" in first and "could not check" in first
    assert "undo mark failed" not in first.lower() and "Undo the whole change failed" not in rest


def test_more_than_the_plugin_names_is_said_to_be_checked_in_part(whole, monkeypatch):
    FakeBridge.counted = {"added": 2, "modified": 0, "erased": 300, "erased_handles": ["B1"]}
    FakeBridge.erase_answer = {"answer": "undo_whole", "restored": 0, "asked": True}
    first = answers.split(call(make_tool("autocad_explode", EXPLODED)[0]))[0]
    assert first.startswith("NOTHING CHANGED") and "1 of the 300 erased" in first


# --- Discard and a dry run -------------------------------------------------------


def test_a_discard_with_another_drawing_in_front_sends_no_undo(whole, monkeypatch):
    plan, other = whole.open
    FakeBridge.ask_to_keep, FakeBridge.answer = True, "discard"
    kept = FakeBridge.ask_keep

    def ask(self, *args):
        whole.ActiveDocument = other
        return kept(self, *args)

    monkeypatch.setattr(FakeBridge, "ask_keep", ask)
    first, rest = answers.split(call(make_tool("autocad_draw_line", json.dumps({"handle": "P1"}))[0]))
    assert first.startswith("OUTCOME UNKNOWN") and "no UNDO" in rest and other.sent == []


def test_a_dry_run_that_could_not_be_checked_says_that(whole, monkeypatch):
    async def busy(handles):
        raise AutocadError("AutoCAD stayed busy.")

    monkeypatch.setattr(gate, "_still_there", busy)
    _, outcome, (word, why) = go_back(whole)
    assert outcome == "failed" and word == answers.OUTCOME_UNKNOWN
    assert "went back to Heron's UNDO mark" in why and "could not check" in why


def test_a_dry_run_whose_drawing_is_not_in_front_says_no_undo_was_sent(whole, monkeypatch):
    whole.ActiveDocument, marked = whole.open[1], whole.open[0]
    _, outcome, (word, why) = go_back(whole, marked)
    assert outcome == "failed" and word == answers.OUTCOME_UNKNOWN and "no UNDO" in why
    assert whole.open[1].sent == []


def go_back(acad, marked=None):
    async def both():
        front, acad.ActiveDocument = acad.ActiveDocument, marked or acad.ActiveDocument
        await gate._mark()
        acad.ActiveDocument = front
        return await gate._roll_back('{"handle": "P1"}', '{"handle": "P1"}', True, {"added": 1, "modified": 0, "erased": 0})

    return go(both())
