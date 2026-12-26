"""Three tools wrote without telling the gate, or wrote twice (#398, D-184).

A setting and an audit are steps in AutoCAD's undo list. The gate did not know
of them, so "undo that" took one of them and said the older change was undone.
A new drawing was made again for each busy answer about the first one.
"""

from __future__ import annotations

import asyncio
import json

import pytest
import test_gate

from autocad_mcp.core import answers, connection, gate
from autocad_mcp.core.errors import CalledOff
from autocad_mcp.tools import activity, advanced, document

env = test_gate.env  # the gate with the bridge and COM faked
BUSY = test_gate.BUSY


class Drawing:
    FullName = Name = r"C:\a.dwg"

    def __init__(self) -> None:
        self.values = {"DIMSCALE": 1.0}
        self.sent: list[str] = []
        self.sets: list[tuple] = []
        self.refuse_set = self.refuse_read = 0

    def GetVariable(self, name):
        if self.sets and self.refuse_read:
            self.refuse_read -= 1
            raise BUSY
        return self.values[name]

    def SetVariable(self, name, value):
        if self.refuse_set:
            self.refuse_set -= 1
            raise BUSY
        self.sets.append((name, value))
        self.values[name] = value

    def SendCommand(self, text):
        self.sent.append(text)


@pytest.fixture
def doc(env, monkeypatch):
    fake = Drawing()
    for module in (document, advanced, activity):
        monkeypatch.setattr(module, "get_doc", lambda: fake)
    monkeypatch.setattr(advanced, "require_idle", lambda _: None)
    monkeypatch.setattr(activity.sessions, "target", lambda: None)
    monkeypatch.setattr(connection, "RETRY_DELAY", 0.001)
    monkeypatch.setattr(gate, "_last_change", None)
    monkeypatch.setattr(gate, "_no_undo", gate.NO_CHANGE_YET)
    line, _ = test_gate.make_tool("autocad_draw_line")
    asyncio.run(line())
    return fake


def undo() -> str:
    return asyncio.run(activity.autocad_undo_last())


def test_after_a_setting_undo_does_not_take_the_wrong_step(doc):
    said = asyncio.run(document.autocad_set_variable(name="DIMSCALE", value=50))
    assert said.startswith("DONE")
    assert "came after it" in undo() and doc.sent == []


@pytest.mark.parametrize("fix", [True, False])
def test_after_an_audit_undo_does_not_take_the_wrong_step(doc, fix):
    asyncio.run(advanced.autocad_audit(fix_errors=fix))
    assert "came after it" in undo() and doc.sent == [f"_.AUDIT\n{'_Y' if fix else '_N'}\n"]


def test_an_audit_is_never_sent_twice(doc, monkeypatch):
    def send(text):
        doc.sent.append(text)
        raise BUSY

    monkeypatch.setattr(doc, "SendCommand", send, raising=False)
    assert "Look at AutoCAD's text window" in asyncio.run(advanced.autocad_audit())
    assert len(doc.sent) == 1


def test_a_setting_a_busy_autocad_turned_down_is_asked_again(doc):
    """Set whole or not at all: a busy refusal of it is no unknown outcome."""
    doc.refuse_set = 2
    said = asyncio.run(document.autocad_set_variable(name="DIMSCALE", value=50))
    assert said.startswith("DONE") and doc.sets == [("DIMSCALE", 50.0)]


def test_a_busy_read_back_neither_sets_again_nor_forgets_the_value_before(doc):
    doc.refuse_read = 2
    said = asyncio.run(document.autocad_set_variable(name="DIMSCALE", value=50))
    out = json.loads(answers.body(said))
    assert doc.sets == [("DIMSCALE", 50.0)] and (out["previous"], out["value"]) == (1.0, 50.0)


def test_a_new_drawing_is_made_once_however_busy_autocad_is(env, monkeypatch):
    made = []

    class New:
        reads = 0

        @property
        def Name(self):
            New.reads += 1
            if New.reads < 4:
                raise BUSY
            return "Drawing2.dwg"

    class Documents:
        def Add(self, *template):
            made.append(template)
            return New()

    monkeypatch.setattr(document, "get_app", lambda launch_if_needed: type("App", (), {"Documents": Documents()})())
    monkeypatch.setattr(document, "_units_of", lambda _: "Millimeters")
    monkeypatch.setattr(connection, "RETRY_DELAY", 0.001)

    out = json.loads(asyncio.run(document.autocad_create_drawing.__wrapped__()))
    assert out["name"] == "Drawing2.dwg" and made == [()], "extra empty drawings were left open"


def test_the_gate_counts_a_setting_only_once_it_is_set(monkeypatch):
    before = connection.write_count()
    ticket = connection.Ticket()
    ticket.call_off()
    monkeypatch.setattr(connection._attempt, "ticket", ticket, raising=False)
    with pytest.raises(CalledOff):
        connection.about_to_write()
    assert connection.write_count() == before
