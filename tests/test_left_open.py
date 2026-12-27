"""A command left waiting is ended by Heron, one that works is left alone, and views need no typing (D-210, #468)."""

from __future__ import annotations

import asyncio
import json
import threading
import time

import pytest

from autocad_mcp.core import gate, left_open
from autocad_mcp.core.errors import AutocadError
from autocad_mcp.core.left_open import ESC_LINE, LeftWaiting, type_in
from autocad_mcp.core.risk import Risk
from autocad_mcp.tools import advanced, document, views


class Acad:
    """AutoCAD and the plug-in's pipe: SendCommand blocks until Esc is typed, or until its work is done."""

    def __init__(self, command="CIRCLE", waits=True, works_for=0.0, takes_esc=True):
        self.command, self.waits, self.works_for, self.takes_esc = command, waits, works_for, takes_esc
        self.open, self.typed, self.sent = None, [], []
        self.free = threading.Event()

    # --- COM ---
    def SendCommand(self, text):  # noqa: N802 - COM name
        self.sent.append(text)
        self.open = self.command
        if self.waits:
            assert self.free.wait(5), "nobody pressed Esc"
        else:
            time.sleep(self.works_for)
        self.open = None

    def GetVariable(self, name):  # noqa: N802
        return 0

    def SetVariable(self, name, value):  # noqa: N802
        pass

    def StartUndoMark(self):  # noqa: N802
        pass

    def EndUndoMark(self):  # noqa: N802
        pass

    # --- the plug-in ---
    def current_command(self):
        return True, self.open

    def run(self, job, operation, args, timeout):
        assert operation == "current_view"
        if not self.waits:
            raise AutocadError("Outcome unknown: Heron in AutoCAD did not answer within 2 s")
        return {}

    def send_quiet(self, job, lines):
        if not self.takes_esc:
            return False
        self.typed.append(lines)
        self.free.set()
        return True


@pytest.fixture
def quick(monkeypatch):
    for name in ("GRACE", "EVERY"):
        monkeypatch.setattr(left_open, name, 0.02)

    def job(acad):
        monkeypatch.setattr(gate, "_current", gate.Job("t", Risk.ADMIN, "T", "a.dwg", acad, "j1", False, 0.0))
        return acad

    return job


def test_a_waiting_command_is_ended_and_named(quick):
    acad = quick(Acad())
    with pytest.raises(LeftWaiting) as caught:
        type_in(acad, "_CIRCLE\n0,0\n")
    assert caught.value.command == "CIRCLE" and str(caught.value).startswith("Outcome unknown")
    assert acad.typed == [[ESC_LINE]]


def test_a_command_that_works_is_never_ended(quick):
    acad = quick(Acad(waits=False, works_for=0.3))
    type_in(acad, "_REGEN\n")
    assert acad.typed == []


def test_one_look_is_not_enough(quick, monkeypatch):
    # AutoCAD was idle between two commands of one line: the second look finds another command.
    acad = quick(Acad(waits=False, works_for=0.3))
    names = iter(["LINE", "CIRCLE", "ARC", "TEXT", "MTEXT"] * 40)
    acad.run = lambda *a: {}
    monkeypatch.setattr(left_open._Guard, "_waiting_in", lambda self: next(names))
    type_in(acad, "x\n")
    assert acad.typed == []


def test_the_modeller_may_be_waited_for(quick):
    acad = quick(Acad(waits=False, works_for=0.1))
    acad.run = lambda *a: pytest.fail("asked although the modeller is to answer")
    type_in(acad, "_CIRCLE\n", for_the_modeller=True)
    assert acad.typed == []


def test_a_refused_esc_is_not_tried_again(quick):
    acad = quick(Acad(takes_esc=False))
    threading.Timer(0.4, acad.free.set).start()  # the modeller presses Esc himself
    type_in(acad, "_CIRCLE\n")
    assert acad.typed == []


def test_without_the_plugin_it_is_a_plain_send(monkeypatch):
    monkeypatch.setattr(gate, "_current", None)
    acad = Acad(waits=False)
    type_in(acad, "_REGEN\n")
    assert acad.sent == ["_REGEN\n"]


async def _now(fn, *args, **kwargs):
    return fn()


@pytest.fixture
def raw(quick, monkeypatch):
    acad = quick(Acad())
    monkeypatch.setattr(advanced, "run", _now)
    monkeypatch.setattr(advanced, "get_doc", lambda: acad)
    # The tool's own way through the gate ends the job above: no plug-in is running here.
    monkeypatch.setattr(gate, "job_with_plugin", lambda: (acad, "j1"))
    return acad


def test_send_command_says_what_was_left_open(raw):
    said = asyncio.run(advanced.autocad_send_command(command="_CIRCLE\n0,0"))
    assert said.startswith("{"), said
    out = json.loads(said)
    assert out["completed"] is False and out["command_active"] is False and out["cancelled_command"] == "CIRCLE"
    assert "every answer" in out["note"]


def test_the_dotted_hyphen_form_is_not_the_dialog_form(raw):
    raw.waits = False
    for command in ("_.-LAYER\n_ON\n*\n\n", "-LAYER\n\n", "_-LAYER\n\n", ".-LAYER\n\n"):
        assert '"sent"' in asyncio.run(advanced.autocad_send_command(command=command)), command
    for command in ("_LAYER", "_.LAYER", "LAYER"):
        assert "opens a modal dialog" in asyncio.run(advanced.autocad_send_command(command=command)), command


def test_view_is_steered_to_the_tools_and_never_to_the_typed_form(raw):
    said = asyncio.run(advanced.autocad_send_command(command="_VIEW"))
    assert "autocad_save_view" in said and "autocad_zoom" in said and "-VIEW" not in said


# --- going back to a saved view ---


class Port:
    shown = None

    def SetView(self, view):  # noqa: N802
        self.shown = view


class ViewDoc:
    def __init__(self, tilemode=1):
        self.port, self.tilemode, self.made_active = Port(), tilemode, 0

    @property
    def ActiveViewport(self):  # noqa: N802
        return self.port

    @ActiveViewport.setter
    def ActiveViewport(self, port):  # noqa: N802
        self.made_active += 1

    def GetVariable(self, name):  # noqa: N802
        assert name == "TILEMODE"
        return self.tilemode


class Saved:
    Name, Center, Width, Height, Direction = "LIVING CAM 1", (0.0, 0.0), 10.0, 5.0, (0.0, 0.0, 1.0)


@pytest.fixture
def seen(monkeypatch):
    def make(tilemode=1):
        doc = ViewDoc(tilemode)
        monkeypatch.setattr(document, "run", _now)
        monkeypatch.setattr(document, "get_app", lambda: None)
        monkeypatch.setattr(document, "get_doc", lambda: doc)
        monkeypatch.setattr(views, "_views", lambda d: {"LIVING CAM 1": Saved()})
        return doc

    return make


def test_zoom_goes_back_to_a_saved_view_without_typing(seen):
    doc = seen()
    out = json.loads(asyncio.run(document.autocad_zoom(mode="view", view_name="living cam 1")))
    assert out["zoomed"] == "view" and out["view"]["name"] == "LIVING CAM 1"
    assert isinstance(doc.port.shown, Saved) and doc.made_active == 1


@pytest.mark.parametrize("kwargs,words", [
    ({"mode": "view", "view_name": "NOT THERE"}, "LIVING CAM 1"),
    ({"mode": "view"}, "go together"),
    ({"mode": "extents", "view_name": "LIVING CAM 1"}, "go together"),
])
def test_a_view_that_cannot_be_shown_is_refused(seen, kwargs, words):
    doc = seen()
    assert words in asyncio.run(document.autocad_zoom(**kwargs))
    assert doc.port.shown is None


def test_on_a_sheet_it_says_to_switch_to_model(seen):
    doc = seen(tilemode=0)
    assert "Model tab" in asyncio.run(document.autocad_zoom(mode="view", view_name="LIVING CAM 1"))
    assert doc.port.shown is None


def test_no_tool_types_the_view_command():
    from pathlib import Path

    for path in Path(views.__file__).parent.glob("*.py"):
        assert '"_.-VIEW' not in path.read_text(encoding="utf-8"), path.name

# -- a locked viewport is never zoomed in (D17, D-211) --------------------------


class SheetDoc:
    """A sheet in front, with a viewport active or not."""

    def __init__(self, cvport=2, locked=True, tilemode=0):
        self.vars = {"TILEMODE": tilemode, "CVPORT": cvport}
        self.ActivePViewport = type("Port", (), {"DisplayLocked": locked})()

    def GetVariable(self, name):  # noqa: N802 - COM name
        return self.vars[name]


class ZoomApp:
    def __init__(self, doc):
        self.ActiveDocument, self.zooms = doc, []

    def __getattr__(self, name):
        if name.startswith("Zoom"):
            return lambda *a: self.zooms.append(name)
        raise AttributeError(name)


WINDOW = {"mode": "window", "corner1": [0, 0], "corner2": [500, 400]}


@pytest.mark.parametrize("how", [{}, {"mode": "all"}, WINDOW], ids=["extents", "all", "window"])
@pytest.mark.parametrize("doc,zooms", [
    (SheetDoc(), 0), (SheetDoc(locked=False), 1), (SheetDoc(cvport=1), 1), (SheetDoc(tilemode=1), 1),
], ids=["inside a locked one", "unlocked", "on the sheet itself", "the Model tab"])
def test_a_locked_viewport_is_never_zoomed_in(monkeypatch, how, doc, zooms):
    app = ZoomApp(doc)
    monkeypatch.setattr(document, "run", _now)
    monkeypatch.setattr(document, "get_app", lambda: app)
    said = asyncio.run(document.autocad_zoom(**how))
    assert len(app.zooms) == zooms
    assert ("locked viewport" in said and "Nothing was changed" in said) is (zooms == 0)
