"""Undo Heron's last change never takes the modeller's own work (#397, #416, #418, D-184).

The drawing here keeps an undo list, so a test sees whose step was taken, not
only what was sent. The plug-in says what happened since Heron's last job. One
of 1.8 to 1.10 saw a drawn object only, and forgot it at the next job that may
write; a newer one also sees a layer, a style, a setting and any command, tells
a zoom apart, and forgets nothing (JobChanges.cs, tested in C#).
"""

from __future__ import annotations

import asyncio
import json

import pytest
import test_gate
from test_gate import audit_lines, make_tool

from autocad_mcp.core import connection, gate
from autocad_mcp.core.bridge import NO_ANSWER, BridgeRefused
from autocad_mcp.core.errors import AutocadError, OutcomeUnknown
from autocad_mcp.core.registry import tool_errors
from autocad_mcp.tools import activity, saved_commands, sequence

env = test_gate.env  # the gate with the bridge and COM faked


HERE = r"C:\a.dwg"  # the drawing of test_gate's fixture


class Drawing:
    """One open drawing: its undo list, newest last, and what it shows over COM."""

    def __init__(self, name: str = HERE, window: int = 101) -> None:
        self.FullName = self.Name = name
        self.HWND = window
        self.steps: list[tuple[str, str]] = []  # (whose, what)
        self.sent: list[str] = []
        self.values = {
            "CMDACTIVE": 0, "UNDOMARKS": 0, "CTAB": "Model", "VIEWCTR": (0.0, 0.0, 0.0), "VIEWSIZE": 500.0, "CLAYER": "0",
            "CECOLOR": "BYLAYER", "CELTYPE": "ByLayer", "LTSCALE": 1.0, "TEXTSTYLE": "Standard", "DIMSTYLE": "ISO-25",
            "UCSORG": (0.0, 0.0, 0.0),
        }  # fmt: skip
        self.busy = 0  # so many readings are turned away, as by a busy AutoCAD
        self.tables = dict.fromkeys(("Layers", "Linetypes", "TextStyles", "DimStyles", "Layouts", "Views", "UserCoordinateSystems"), 2)

    def __getattr__(self, name):
        tables = self.__dict__.get("tables", {})
        if name in tables:
            return type("Table", (), {"Count": tables[name]})()
        raise AttributeError(name)

    def GetVariable(self, name):
        if self.busy and name != "CMDACTIVE":
            self.busy -= 1
            raise test_gate.BUSY
        return self.values[name]

    def SendCommand(self, text):
        self.sent.append(text)
        if text == "_.UNDO _Mark ":
            self.steps.append(("mark", ""))
        elif text == "_.UNDO 1 ":
            self.steps.pop()
        elif text == "_.UNDO _Back ":
            while self.steps.pop()[0] != "mark":
                pass

    def HandleToObject(self, handle):
        if ("heron", handle) not in self.steps:
            raise KeyError(handle)
        return object()

    def of(self, whose: str) -> list[str]:
        return [what for who, what in self.steps if who == whose]


class OldPlugin(test_gate.FakeBridge):
    """1.8.0 to 1.10.0: it saw objects only, in any drawing, and forgot them at the next job that may write."""

    changed = False
    before_job: bool | None = False
    answers = True
    happened: list = []  # the drawing events: opened, activated, saved, closed

    def __init__(self, pid):
        super().__init__(pid)
        self.drawing_seq_at_begin = None

    @classmethod
    def fresh(cls):
        cls.changed, cls.before_job, cls.answers, cls.happened = False, False, True, []

    @classmethod
    def saw(cls, what):
        if what == "object":
            cls.changed = True

    def begin(self, tool, risk, summary, drawing):
        cls = type(self)
        if risk not in ("read", "view"):
            cls.before_job, cls.changed = cls.changed, False
        self.drawing_seq_at_begin = len(cls.happened)
        return super().begin(tool, risk, summary, drawing)

    def since_last(self, job):
        return type(self).before_job if type(self).answers else None

    def drawing_events(self, since):
        rows = [{"seq": n, "kind": kind, "drawing": name, "was": "", "at": "10:00:00"}
                for n, (kind, name) in enumerate(type(self).happened, 1) if n > since]  # fmt: skip
        return {"epoch": "e", "seq": len(type(self).happened), "active": HERE, "lost": False, "events": rows}


class NewPlugin(OldPlugin):
    """After 1.10.0: the rules of JobChanges, for one chat in one drawing."""

    number = changed_at = looked_at = place = began = 0

    @classmethod
    def fresh(cls):
        super().fresh()
        cls.number = cls.changed_at = cls.looked_at = cls.place = cls.began = 0

    @classmethod
    def saw(cls, what):
        cls.number += 1
        if what == "look":
            cls.looked_at = cls.number
        else:
            cls.changed_at = cls.number

    def begin(self, tool, risk, summary, drawing):
        cls = type(self)
        answer = super().begin(tool, risk, summary, drawing)
        if risk not in ("read", "view"):
            cls.before = (cls.changed_at > cls.place, cls.looked_at > cls.place)
            cls.number += 1
            cls.began = cls.number
        return answer

    def end(self, job, ok, outcome, summary, ms, marked=False, wrote=None):
        super().end(job, ok, outcome, summary, ms, marked, wrote)
        if wrote and outcome not in ("dry_run", "discarded"):
            type(self).place = type(self).began

    looked_since = None  # what the last since_last said of a zoom or a save

    def since_last(self, job):
        if not type(self).answers:
            return None
        changed, self.looked_since = type(self).before
        return changed


class Modeller:
    """What he does himself in AutoCAD, and which of it a plug-in is told of."""

    def __init__(self, drawing: Drawing, plugin: type[OldPlugin]) -> None:
        self._drawing, self._plugin = drawing, plugin

    def _did(self, what: str, sees: str) -> None:
        self._drawing.steps.append(("modeller", what))
        self._plugin.saw(sees)

    def draws(self):
        self._did("a line", "object")

    def makes_a_layer(self):
        self._drawing.tables["Layers"] += 1
        self._did("a layer", "record")

    def makes_a_style(self):
        self._drawing.tables["TextStyles"] += 1
        self._did("a text style", "record")

    def sets_the_current_layer(self):
        self._drawing.values["CLAYER"] = "M-DUCT"
        self._did("the current layer", "record")

    def moves_the_ucs(self):
        self._drawing.values["UCSORG"] = (1000.0, 0.0, 0.0)
        self._did("a UCS", "command")

    def colours_a_layer(self):
        self._did("a layer's colour", "record")  # nothing over COM shows it but the layer itself

    def zooms(self):
        self._drawing.values["VIEWSIZE"] /= 2
        self._did("a zoom", "look")

    def turns_the_wheel(self):
        """Whether AutoCAD raises a command's events for it is not known (row CK17): here it raises none."""
        self._drawing.values["VIEWSIZE"] /= 2
        self._drawing.steps.append(("modeller", "a zoom"))

    def closes_it_and_opens_it_again(self):
        self._plugin.happened += [("closed", HERE), ("opened", HERE), ("activated", HERE)]
        self._drawing.steps.clear()
        self._drawing.HWND += 1


async def direct(work):
    return work()


def heron_draws(drawing: Drawing, name: str = "autocad_draw_line", handle: str = "2A"):
    """A tool that draws one object: a step of Heron's in the undo list."""

    async def tool() -> str:
        connection.mark_writing()
        drawing.steps.append(("heron", handle))
        return json.dumps({"created": True, "handle": handle})

    tool.__name__ = name
    return tool_errors(tool)


@pytest.fixture
def at_work(env, monkeypatch):
    """Heron draws one line with this plug-in: the drawing, with its modeller."""

    def begin(plugin: type[OldPlugin] = OldPlugin, ask_to_keep: bool = False, busy_at_its_end: int = 0) -> Drawing:
        drawing = Drawing()
        drawing.busy = busy_at_its_end
        app = type("App", (), {"ActiveDocument": drawing})()

        async def mark():
            drawing.SendCommand("_.UNDO _Mark ")
            drawing.values["UNDOMARKS"] += 1
            return True

        plugin.fresh()
        monkeypatch.setattr(gate, "Bridge", plugin)
        monkeypatch.setattr(gate, "_mark", mark)
        monkeypatch.setattr(gate, "_traced", TRACED)
        monkeypatch.setattr(gate, "get_app", lambda: app)
        monkeypatch.setattr(gate, "run", direct)
        monkeypatch.setattr(gate, "_last_change", None)
        monkeypatch.setattr(gate, "_no_undo", gate.NO_CHANGE_YET)
        monkeypatch.setattr(activity, "run", direct)
        monkeypatch.setattr(activity, "get_doc", lambda: app.ActiveDocument)
        monkeypatch.setattr(activity.sessions, "target", lambda: None)
        test_gate.FakeBridge.ask_to_keep = ask_to_keep
        gate._activity.clear()
        asyncio.run(heron_draws(drawing)())
        assert gate.last_change() is not None
        drawing.sent.clear()
        drawing.busy = 0
        drawing.app, drawing.modeller = app, Modeller(drawing, plugin)
        return drawing

    return begin


TRACED = gate._traced


@pytest.fixture
def cad(at_work):
    """A drawing Heron drew one line in, with Ask to Keep off and plug-in 1.10.0."""
    return at_work()


def undo() -> str:
    return asyncio.run(activity.autocad_undo_last())


EITHER = pytest.mark.parametrize("plugin", [OldPlugin, NewPlugin], ids=["plug-in 1.10.0", "newer plug-in"])
MARKED = pytest.mark.parametrize("marked", [False, True], ids=["no mark", "Ask to Keep"])


@MARKED
@EITHER
def test_with_nothing_in_between_it_undoes_herons_change(at_work, plugin, marked):
    """The ordinary case: one change of Heron, nothing else, "undo that"."""
    cad = at_work(plugin, ask_to_keep=marked)
    assert '"undone"' in undo() and cad.sent == ["_.UNDO _Back " if marked else "_.UNDO 1 "] and cad.steps == []


@MARKED
@EITHER
def test_with_only_a_look_of_heron_in_between_it_does_too(at_work, plugin, marked):
    cad = at_work(plugin, ask_to_keep=marked)
    in_between("autocad_list_layers", writes=False)()
    in_between("autocad_status", writes=False)()
    assert '"undone"' in undo() and cad.steps == []


@pytest.fixture
def looked(at_work, monkeypatch):
    """Heron's line, then so many looks that each left an empty step, with a plug-in that counts what comes back."""

    def begin(looks: int, counted: int = 1, plugin=NewPlugin) -> Drawing:
        nothing = {"added": 0, "modified": 0, "erased": 0}
        monkeypatch.setattr(test_gate.FakeBridge, "counted", {**nothing, "added": counted})
        cad = at_work(plugin)
        test_gate.FakeBridge.counted = nothing
        for _ in range(looks):
            in_between("autocad_list_layers", writes=False)()
            cad.steps.append(("look", ""))
        send = cad.SendCommand

        def counts(text):
            there = cad.of("heron")
            send(text)
            if there != cad.of("heron"):
                test_gate.FakeBridge.counted = {**nothing, "erased": counted}

        cad.SendCommand = counts
        return cad

    return begin


def test_the_empty_steps_of_herons_looks_are_passed(looked):
    """A look leaves an empty step in AutoCAD's undo list: one step back undid nothing (live, 2026-12-26)."""
    cad = looked(3)
    cad.steps.insert(0, ("modeller", "his line"))
    assert '"undone"' in undo()
    assert cad.steps == [("modeller", "his line")] and cad.sent == ["_.UNDO 1 "] * 4


def test_it_goes_no_further_than_its_own_looks_can_have_left(looked):
    cad = looked(1)
    cad.steps[:] = [("modeller", f"line {n}") for n in range(9)]  # Heron's step is not in the list any more
    cad.HandleToObject = lambda handle: object()
    assert "still there" in undo()
    assert len(cad.sent) == 1 + activity.EMPTY_STEPS_A_LOOK


def test_a_count_that_does_not_answer_ends_it_after_one_step(looked, monkeypatch):
    """Not knowing whether something came back is no reason to go on: the next step may be his."""
    cad = looked(3)
    cad.steps.insert(0, ("modeller", "his line"))
    monkeypatch.setattr(test_gate.FakeBridge, "changes", lambda self, job: None)
    undo()
    assert cad.sent == ["_.UNDO 1 "] and cad.of("modeller") == ["his line"]


@pytest.mark.parametrize("named", [True, False], ids=["the erased object is known", "it is not"])
def test_an_erased_object_that_is_back_ends_it_though_no_count_shows_it(looked, monkeypatch, named):
    """AutoCAD's un-erase is in no count of the plug-in: one more step would have been the modeller's own work."""
    cad = looked(1)
    cad.steps[:] = [("modeller", "his line"), ("erase", "2B"), ("look", "")]
    gate._last_change.update(created=[], changes={"added": 0, "modified": 0, "erased": 1}, erased=["2B"] if named else [])

    def by_handle(handle):
        if ("erase", handle) in cad.steps:
            raise KeyError(handle)
        return object()

    monkeypatch.setattr(cad, "HandleToObject", by_handle, raising=False)
    monkeypatch.setattr(test_gate.FakeBridge, "changes", lambda self, job: {"added": 0, "modified": 0, "erased": 0})
    said = undo()
    assert cad.of("modeller") == ["his line"]
    if named:
        assert '"undone"' in said and len(cad.sent) == 2
    else:
        assert said.startswith("OUTCOME UNKNOWN") and len(cad.sent) == 1


@pytest.mark.parametrize("counted, plugin", [(0, NewPlugin), (1, OldPlugin)], ids=["a layer", "plug-in 1.10.0"])
def test_what_heron_could_not_see_come_back_gets_one_step_and_is_never_called_undone(looked, counted, plugin):
    cad = looked(1, counted, plugin)
    gate._last_change["created"] = []
    said = undo()
    assert said.startswith("OUTCOME UNKNOWN") and "saw nothing come back" in said
    assert cad.sent == ["_.UNDO 1 "] and cad.of("heron") == ["2A"]


def test_a_change_that_never_shows_is_undone_when_looks_leave_no_step(at_work, monkeypatch):
    """The sun (live rows AE5, AE7, D-191): it was back, and Heron said that it was probably still there."""
    monkeypatch.setattr(test_gate.FakeBridge, "counted", {"added": 0, "modified": 0, "erased": 0})
    monkeypatch.setattr(NewPlugin, "looks_leave_no_step", True, raising=False)
    cad = at_work(NewPlugin)
    in_between("autocad_list_lights", writes=False)()
    gate._last_change["created"] = []
    assert '"undone"' in undo()
    assert cad.sent == ["_.UNDO 1 "] and cad.of("heron") == []


@pytest.mark.parametrize("look, selects", [("autocad_preview", False), ("autocad_list_entities", True)])
def test_a_look_that_can_leave_a_step_is_still_no_reason_to_say_undone(at_work, monkeypatch, look, selects):
    """Measured on 2026-12-27: a preview left two empty steps, and any selection made over COM left one."""
    monkeypatch.setattr(test_gate.FakeBridge, "counted", {"added": 0, "modified": 0, "erased": 0})
    monkeypatch.setattr(NewPlugin, "looks_leave_no_step", True, raising=False)
    at_work(NewPlugin)
    made = [0]
    monkeypatch.setattr(gate.connection, "selections", lambda: made.append(1) or (len(made) if selects else 0))
    in_between(look, writes=False)()
    gate._last_change["created"] = []
    assert undo().startswith("OUTCOME UNKNOWN")


WORK = ["draws", "makes_a_layer", "makes_a_style", "sets_the_current_layer", "moves_the_ucs", "colours_a_layer"]


@MARKED
@EITHER
@pytest.mark.parametrize("work", WORK)
def test_what_he_did_himself_stays_however_often_it_is_asked(at_work, plugin, marked, work):
    if plugin is OldPlugin and work == "colours_a_layer":
        said = activity.autocad_undo_last.__doc__
        assert "1.10.0 or older" in said and "Ctrl+Z" in said  # nobody can see it there: the chat is told
        return
    cad = at_work(plugin, ask_to_keep=marked)
    getattr(cad.modeller, work)()
    his = cad.of("modeller")
    for _ in range(2):
        said = undo()
        assert said.startswith("REFUSED") and "your own work" in said and "Ctrl+Z" in said
    in_between("autocad_move_entities", writes=False, raises=AutocadError("No such handle."))()
    assert undo().startswith("REFUSED")
    assert cad.of("modeller") == his, "the undo took the modeller's own work"
    assert not [sent for sent in cad.sent if "_Mark" not in sent]


ZOOM = pytest.mark.parametrize("zoom", ["zooms", "turns_the_wheel"])


@ZOOM
@EITHER
def test_with_a_mark_a_zoom_does_not_stand_in_the_way(at_work, plugin, zoom):
    cad = at_work(plugin, ask_to_keep=True)
    getattr(cad.modeller, zoom)()
    assert '"undone"' in undo() and cad.sent == ["_.UNDO _Back "] and cad.of("heron") == []


@ZOOM
@EITHER
def test_with_no_mark_one_step_back_may_be_his_zoom(at_work, plugin, zoom):
    """A zoom that raised no command's events is seen by the view itself, with a newer plug-in too."""
    cad = at_work(plugin)
    getattr(cad.modeller, zoom)()
    for _ in range(2):
        said = undo()
        assert said.startswith("REFUSED") and "zoom" in said and "Ctrl+Z" in said
    assert cad.sent == [] and cad.of("heron") == ["2A"]
    assert json.loads(asyncio.run(activity.autocad_activity()))["undo_last"]["possible"] is False


@EITHER
def test_closed_and_opened_again_it_is_not_that_drawing_any_more(at_work, plugin):
    cad = at_work(plugin)
    cad.modeller.closes_it_and_opens_it_again()
    said = undo()
    assert said.startswith("REFUSED") and "closed" in said and cad.sent == []


def test_a_second_window_with_the_same_file_is_another_drawing(cad):
    cad.app.ActiveDocument = other = Drawing(window=202)
    other.steps.append(("modeller", "a line"))
    said = undo()
    assert said.startswith("REFUSED") and other.sent == [] and cad.sent == []


@EITHER
def test_another_drawing_that_comes_to_the_front_meanwhile_is_left_alone(at_work, plugin, monkeypatch):
    cad = at_work(plugin)
    other = Drawing(r"C:\b.dwg", window=202)
    other.steps.append(("modeller", "a line"))
    look = gate.changed_by_modeller_since

    def then_he_switches():
        cad.app.ActiveDocument = other
        return look()

    monkeypatch.setattr(gate, "changed_by_modeller_since", then_he_switches)
    said = undo()
    assert said.startswith("REFUSED") and "b.dwg" in said and "Nothing was changed" in said
    assert other.sent == [] and other.of("modeller") == ["a line"]


@EITHER
def test_in_the_middle_of_a_command_nothing_is_typed(at_work, plugin):
    cad = at_work(plugin)
    cad.values["CMDACTIVE"] = 1
    said = undo()
    assert said.startswith("REFUSED") and "Esc" in said and cad.sent == []
    cad.values["CMDACTIVE"] = 0
    if plugin is OldPlugin:
        assert '"undone"' in undo()
    else:
        plugin.saw("command")  # it ended with Esc, and may have changed something before that
        assert "your own work" in undo() and cad.sent == []


@EITHER
def test_a_command_he_starts_during_the_last_look_gets_no_undo_typed_into_it(at_work, plugin, monkeypatch):
    """The look for an open command came first, and the plug-in was asked after it: time enough to start LINE."""
    cad = at_work(plugin)

    def he_starts_one(self, job):
        cad.values["CMDACTIVE"] = 1

    monkeypatch.setattr(test_gate.FakeBridge, "changes", he_starts_one)
    said = undo()
    assert said.startswith("REFUSED") and "Esc" in said and cad.sent == []


@pytest.fixture
def asked_again(monkeypatch):
    """AutoCAD's thread as it is: a busy AutoCAD is asked again, here without the wait."""
    async def run(work):
        return connection._with_retry(work)

    def begin(tries: int) -> None:
        monkeypatch.setattr(activity, "run", run)
        monkeypatch.setattr(connection, "RETRY_DELAY", 0)
        monkeypatch.setattr(connection, "RETRY_ATTEMPTS", tries)

    return begin


@MARKED
def test_a_busy_autocad_in_the_last_look_is_asked_again(at_work, asked_again, marked):
    """The comparison was dropped without a word, and his new layer went with "undo that" (plug-in 1.10.0)."""
    cad = at_work(ask_to_keep=marked)
    cad.modeller.makes_a_layer()
    cad.busy = 2
    asked_again(5)
    said = undo()
    assert said.startswith("REFUSED") and "your own work" in said and cad.sent == [] and cad.of("modeller") == ["a layer"]


@MARKED
def test_an_autocad_that_stays_busy_in_the_last_look_gets_no_undo(at_work, asked_again, marked):
    cad = at_work(ask_to_keep=marked)
    cad.busy = 1000
    asked_again(3)
    said = undo()
    assert said.startswith("REFUSED") and "stayed busy" in said and cad.sent == []
    cad.busy = 0
    assert '"undone"' in undo()  # nothing speaks against it once AutoCAD answers


@MARKED
@EITHER
def test_a_change_whose_end_met_a_busy_autocad_is_not_undone_on_a_guess(at_work, plugin, marked):
    """There is nothing to compare with then. A newer plug-in sees his work by itself, and a mark does not mind his zoom."""
    cad = at_work(plugin, ask_to_keep=marked, busy_at_its_end=1)
    if plugin is NewPlugin and marked:
        assert '"undone"' in undo()
        return
    cad.modeller.turns_the_wheel()
    for _ in range(2):
        said = undo()
        assert said.startswith("REFUSED") and "could not read how the drawing looked when that change ended" in said and "Ctrl+Z" in said
    assert cad.sent == [] and cad.of("heron") == ["2A"]
    assert json.loads(asyncio.run(activity.autocad_activity()))["undo_last"]["possible"] is False


@EITHER
def test_what_he_draws_while_the_undo_is_on_its_way_stays(at_work, plugin, monkeypatch):
    cad = at_work(plugin)
    monkeypatch.setattr(test_gate.FakeBridge, "counted", {"added": 1, "modified": 0, "erased": 0, "erased_handles": []})
    assert undo().startswith("REFUSED") and cad.sent == []


ZERO = {"added": 0, "modified": 0, "erased": 0, "erased_handles": []}


@EITHER
def test_a_job_that_changed_nothing_is_no_last_change(at_work, plugin):
    """NOTHING CHANGED is what the modeller was told: one step back is then somebody else's (#418)."""
    cad = at_work(plugin)
    test_gate.FakeBridge.counted = ZERO
    said = in_between("autocad_move_entities", writes=True, result='{"before_after": []}')()
    assert said.startswith("NOTHING CHANGED")
    refused = undo()
    assert refused.startswith("REFUSED") and "changed nothing" in refused and cad.sent == []


@EITHER
def test_a_layer_change_the_count_cannot_name_can_still_be_undone(at_work, plugin):
    cad = at_work(plugin)
    test_gate.FakeBridge.counted = ZERO
    assert in_between("autocad_set_layer_state", writes=True, result='{"layer": "M-DUCT", "frozen": true}')().startswith("DONE")
    assert '"undone"' in undo() and cad.sent == ["_.UNDO 1 "]


def test_a_begin_that_got_no_answer_may_have_made_the_plugin_forget(cad, monkeypatch):
    cad.modeller.draws()
    begin = OldPlugin.begin

    def slow(self, *args):
        begin(self, *args)
        raise BridgeRefused("Heron in AutoCAD did not answer within 5 s.", NO_ANSWER)

    monkeypatch.setattr(OldPlugin, "begin", slow)
    in_between("autocad_move_entities", writes=False)()
    monkeypatch.setattr(OldPlugin, "begin", begin)
    said = undo()
    assert said.startswith("REFUSED") and "cannot tell" in said and cad.sent == []


def test_a_job_in_another_drawing_says_nothing_about_this_one(at_work, monkeypatch):
    """A newer plug-in keeps each drawing by itself: what it says of the one in front is not of the other."""
    cad = at_work(NewPlugin)
    there = r"C:\b.dwg"

    async def probe():
        return 1234, there

    def changed_there(self, job):
        self.looked_since = True
        return True

    with monkeypatch.context() as in_b:
        in_b.setattr(gate, "_probe", probe)
        in_b.setattr(NewPlugin, "since_last", changed_there)
        gate.reset(looked_at=there)
        in_between("autocad_move_entities", writes=False)()
    gate.reset(looked_at=HERE)
    assert '"undone"' in undo() and cad.steps == []


def test_asked_a_second_time_it_still_refuses(cad):
    cad.modeller.draws()
    first, second = undo(), undo()
    assert "your own work" in first and "your own work" in second
    assert cad.sent == [], "the second undo took the modeller's own work"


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
    cad.modeller.draws()
    other()
    assert undo().startswith("REFUSED") and cad.sent == []


def test_a_dry_run_in_between_does_not_make_it_forget(cad):
    cad.modeller.draws()
    tool, _ = make_tool("autocad_draw_circle")
    asyncio.run(tool(dry_run=True))
    assert undo().startswith("REFUSED") and cad.of("modeller") == ["a line"]


def test_when_the_plugin_cannot_say_it_is_not_sure_afterwards_either(cad):
    OldPlugin.answers = False
    in_between("autocad_move_entities", writes=False)()
    OldPlugin.answers = True
    said = undo()
    assert "cannot tell whether the drawing changed" in said and "Ctrl+Z" in said and cad.sent == []


def test_what_changes_during_a_job_that_wrote_nothing_is_not_herons(cad):
    test_gate.FakeBridge.counted = {"added": 1, "modified": 0, "erased": 0, "erased_handles": []}
    in_between("autocad_move_entities", writes=False)()
    test_gate.FakeBridge.counted = None
    assert "your own work" in undo() and cad.sent == []


def test_a_new_change_of_heron_starts_afresh(cad):
    cad.modeller.draws()
    asyncio.run(heron_draws(cad, handle="2B")())
    undo()
    assert cad.sent == ["_.UNDO 1 "] and cad.steps == [("heron", "2A"), ("modeller", "a line")]


def test_an_undo_that_was_sent_and_not_proven_is_not_sent_again(cad, monkeypatch):
    send = cad.SendCommand

    def busy(text):
        send(text)
        raise OutcomeUnknown("Outcome unknown: AutoCAD went busy.")

    monkeypatch.setattr(cad, "SendCommand", busy)
    assert "Outcome unknown" in undo()
    monkeypatch.setattr(cad, "SendCommand", send)
    assert "cannot say how it ended" in undo()
    assert cad.sent == ["_.UNDO 1 "]


def test_the_activity_list_says_it_cannot_be_undone(cad):
    cad.modeller.draws()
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
    assert "Nothing was changed" in said and "each an undo step of its own" in said and cad.sent == []
    assert "each an undo step" in json.loads(asyncio.run(activity.autocad_activity()))["undo_last"]["why"]


def test_a_sequence_of_one_step_is_undone(cad):
    in_between("autocad_sequence", writes=True, result=steps(1))()
    assert '"undone"' in undo() and cad.sent == ["_.UNDO 1 "]


def test_several_steps_with_a_mark_are_undone_whole(cad):
    async def tool() -> str:
        connection.mark_writing()
        cad.steps += [("heron", handle) for handle in ("3A", "3B", "3C")]
        return steps(3)

    tool.__name__ = "autocad_sequence"
    test_gate.FakeBridge.ask_to_keep = True
    asyncio.run(tool_errors(tool)())
    assert '"undone"' in undo() and cad.sent == ["_.UNDO _Mark ", "_.UNDO _Back "]
    assert cad.steps == [("heron", "2A")]


def test_what_heron_made_is_named_and_looked_for_after_the_undo(cad, monkeypatch):
    """The plain first line stood before the JSON, so the handles were lost and "undone" was said unproven."""
    assert json.loads(asyncio.run(activity.autocad_activity()))["jobs"][-1]["created"] == ["2A"]
    assert json.loads(undo().split("\n\n", 1)[1])["removed"] == ["2A"]


def test_an_undo_that_did_not_take_is_said(cad, monkeypatch):
    monkeypatch.setattr(cad, "HandleToObject", lambda handle: object())
    said = undo()
    assert said.startswith("OUTCOME UNKNOWN") and "still there: 2A" in said and cad.sent == ["_.UNDO 1 "]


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
