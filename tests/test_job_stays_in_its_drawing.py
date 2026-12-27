"""A change goes into the drawing the gate checked, or nowhere (D-197).

Seen in AutoCAD 2027 on 2026-12-27 (rows CC6 and CG5): another drawing came to the front between the
gate's look and the tool's own ``get_doc``, and one circle of a played job was drawn in it.
"""

from __future__ import annotations

import asyncio
from types import SimpleNamespace

import pytest
from test_gate import FakeBridge

from autocad_mcp.core import connection, gate
from autocad_mcp.core.errors import AutocadError
from autocad_mcp.core.risk import Risk

PROBE = gate._probe  # the real one: every other test gets a stand-in (conftest.py)


def drawing(name, window, folder="C:\\jobs\\"):
    return SimpleNamespace(FullName=folder + name if folder else "", Name=name, HWND=window)


@pytest.fixture
def cad(monkeypatch):
    app = SimpleNamespace(ActiveDocument=drawing("a.dwg", 11), Documents=SimpleNamespace(Count=2))
    monkeypatch.setattr(connection, "get_app", lambda launch_if_needed=False: app)
    monkeypatch.setattr(gate, "get_app", lambda: app)
    monkeypatch.setattr(gate, "acad_pid", lambda found: 4242)
    return app


def in_job(pin, *steps):
    """Each step on the COM worker, inside one job held to ``pin``."""

    async def go():
        with connection.work_of_a_job() as work:
            work.pin = pin
            return [await connection.run(step) for step in steps]

    return asyncio.run(go())


def test_another_drawing_in_front_is_refused_naming_both(cad):
    pin = connection.Pin("C:\\jobs\\a.dwg", 11)
    cad.ActiveDocument = drawing("b.dwg", 22)
    with pytest.raises(AutocadError) as seen:
        in_job(pin, connection.get_doc)
    said = str(seen.value)
    assert "a.dwg" in said and "b.dwg" in said and "Nothing was sent to AutoCAD" in said


def test_after_something_was_written_it_does_not_say_that_nothing_was_sent(cad):
    def draw_and_switch():
        connection.get_doc()
        connection.count_write()
        cad.ActiveDocument = drawing("b.dwg", 22)

    with pytest.raises(AutocadError) as seen:
        in_job(connection.Pin("C:\\jobs\\a.dwg", 11), draw_and_switch, connection.get_doc)
    assert "Nothing was sent" not in str(seen.value) and "not done yet" in str(seen.value)


def test_a_save_as_is_the_same_drawing(cad):
    def save_as():
        cad.ActiveDocument.FullName = "C:\\jobs\\new.dwg"

    assert in_job(connection.Pin("C:\\jobs\\a.dwg", 11), save_as, connection.get_doc)[1] is cad.ActiveDocument


def test_a_window_pulled_out_keeps_its_drawing_by_name(cad):
    cad.ActiveDocument.HWND = 99
    assert in_job(connection.Pin("C:\\jobs\\a.dwg", 11), connection.get_doc) == [cad.ActiveDocument]


def test_a_drawing_that_names_nothing_passes_as_before(cad):
    cad.ActiveDocument = object()
    assert in_job(connection.Pin("C:\\jobs\\a.dwg", 11), connection.get_doc) == [cad.ActiveDocument]


def test_outside_a_job_the_drawing_in_front_is_the_one(cad):
    cad.ActiveDocument = drawing("b.dwg", 22)
    assert asyncio.run(connection.run(connection.get_doc)) is cad.ActiveDocument


@pytest.mark.parametrize(("tool", "risk", "in_a_job", "held"), [
    ("autocad_draw_circle", Risk.CHANGE, False, True),
    ("autocad_save_drawing", Risk.PUBLISH, False, True),
    ("autocad_list_layers", Risk.READ, False, False),
    ("autocad_list_layers", Risk.READ, True, True),
    ("autocad_open_drawing", Risk.CHANGE, False, False),
    ("autocad_switch_drawing", Risk.VIEW, True, False),
])
def test_which_tools_are_held_to_the_drawing(tool, risk, in_a_job, held):
    assert (gate._pin(tool, risk, in_a_job, "C:\\jobs\\a.dwg") is not None) is held


def test_the_gate_holds_a_change_to_the_drawing_it_looked_at(cad, monkeypatch, tmp_path):
    monkeypatch.setenv("HERON_AUTOCAD_BRIDGE", "on")
    monkeypatch.setenv("HERON_AUTOCAD_LOG", str(tmp_path / "audit.jsonl"))
    monkeypatch.setattr(gate, "Bridge", FakeBridge)
    monkeypatch.setattr(gate, "_probe", PROBE)
    FakeBridge.refuse, FakeBridge.ask_to_keep, FakeBridge.counted = None, False, None
    gate.reset(looked_at="C:\\jobs\\a.dwg")
    begin = FakeBridge.begin

    def begin_and_switch(self, *args):
        cad.ActiveDocument = drawing("b.dwg", 22)  # the modeller clicks another drawing just now
        return begin(self, *args)

    monkeypatch.setattr(FakeBridge, "begin", begin_and_switch)
    drawn_in = []

    async def draw():
        try:
            drawn_in.append((await connection.run(connection.get_doc)).Name)
        except AutocadError as exc:
            return f"Error: {exc}"
        return "{}"

    try:
        said = asyncio.run(gate.guarded("autocad_draw_circle", draw))
    finally:
        gate.reset()
    assert drawn_in == [] and "b.dwg is in front now" in said
