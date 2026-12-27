"""One job is one undo step, the settings Heron puts in for it too (#476, D-211).

Measured in AutoCAD 2027: a variable written by a program is an undo step of its own, and an undo
group opened inside another one ends the outer one. So a Ctrl+Z after an AutoLISP job left the
running snaps off, and after a typed command FILEDIA and ATTDIA at 0.
"""

from __future__ import annotations

import asyncio

import pytest

from autocad_mcp.core.registry import undo_mark
from autocad_mcp.tools import advanced


class Doc:
    """Keeps undo steps the way AutoCAD does: what is written with no group open is a step of its own."""

    def __init__(self):
        self.variables = {"FILEDIA": 1, "ATTDIA": 1, "OSMODE": 695, "CMDACTIVE": 0, "USERS1": "mine", "USERS2": ""}
        self.steps: list[list[str]] = []
        self.open = False
        self.during: dict = {}

    def note(self, what):
        if self.open:
            self.steps[-1].append(what)
        else:
            self.steps.append([what])

    def StartUndoMark(self):  # noqa: N802 - COM name
        self.steps.append([])
        self.open = True

    def EndUndoMark(self):  # noqa: N802 - COM name
        self.open = False

    def GetVariable(self, name):  # noqa: N802 - COM name
        return self.variables[name]

    def SetVariable(self, name, value):  # noqa: N802 - COM name
        self.variables[name] = getattr(value, "value", value)
        self.note(name)

    def SendCommand(self, _text):  # noqa: N802 - COM name
        self.during = dict(self.variables)
        self.note("drawn")
        self.variables["USERS1"] = "nil"


@pytest.fixture
def doc(monkeypatch):
    made = Doc()

    async def run(fn):
        return fn()

    monkeypatch.setattr(advanced, "run", run)
    monkeypatch.setattr(advanced, "get_doc", lambda: made)
    monkeypatch.setattr(advanced, "require_idle", lambda d: None)
    monkeypatch.setattr(advanced, "type_in", lambda d, text, **_: d.SendCommand(text))
    return made


def test_a_group_inside_a_group_joins_it():
    doc = Doc()
    with undo_mark(doc, writes=False):
        doc.note("setting in")
        with undo_mark(doc):
            doc.note("drawn")
        doc.note("setting back")
    assert doc.steps == [["setting in", "drawn", "setting back"]] and not doc.open


def test_a_group_after_a_failed_one_is_opened_again():
    doc = Doc()
    with pytest.raises(ValueError), undo_mark(doc):
        raise ValueError
    with undo_mark(doc):
        doc.note("drawn")
    assert doc.steps == [[], ["drawn"]] and not doc.open


def test_a_group_that_did_not_open_is_not_joined():
    """AutoCAD busy at the outer mark and free a moment later: the inner one opens its own."""
    doc = Doc()
    real, asked = doc.StartUndoMark, []

    def start():
        asked.append(1)
        if len(asked) == 1:
            raise RuntimeError("busy")
        real()

    doc.StartUndoMark = start
    with undo_mark(doc, writes=False), undo_mark(doc):
        doc.note("one")
        doc.note("two")
    assert doc.steps == [["one", "two"]] and not doc.open
    with undo_mark(doc):
        doc.note("three")
    assert doc.steps[-1] == ["three"]


def test_another_drawing_has_its_own_group():
    here, there = Doc(), Doc()
    with undo_mark(here), undo_mark(there):
        there.note("drawn")
    assert there.steps == [["drawn"]] and not there.open and not here.open


def test_an_autolisp_job_and_its_settings_are_one_step(doc):
    advanced.send_lisp_pieces(doc, ["(princ)"])
    assert len(doc.steps) == 1 and "drawn" in doc.steps[0]
    assert doc.during["OSMODE"] == 0 and doc.variables["OSMODE"] == 695 and doc.variables["USERS1"] == "mine"


def test_a_command_job_and_its_settings_are_one_step(doc):
    asyncio.run(advanced.autocad_send_command(command="_.LINE 0,0 1,1 "))
    assert len(doc.steps) == 1 and "drawn" in doc.steps[0]
    assert doc.during["FILEDIA"] == 0 and doc.variables["FILEDIA"] == doc.variables["ATTDIA"] == 1


def test_undo_itself_is_sent_without_a_group(doc):
    asyncio.run(advanced.autocad_send_command(command="_.U"))
    assert doc.steps == [["drawn"]]
