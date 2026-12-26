"""autocad_show(layout=...): a sheet tab in front of the modeller, with no Admin padlock (#318, D-163)."""

from __future__ import annotations

import json

import pytest
from test_preview_layout import TwoTabs

from autocad_mcp.core import gate
from autocad_mcp.core.risk import Risk, risk_of
from autocad_mcp.tools import document


@pytest.fixture
def tabs(monkeypatch):
    def make(**kwargs):
        fake = TwoTabs(**kwargs)
        fake.plugin = []

        async def run(fn):
            return fn()

        def in_plugin(operation, args, title, changes=True):
            fake.plugin.append((operation, args, fake.vars["CTAB"], changes))
            return {"shown": len(args.get("handles", []))}

        monkeypatch.setattr(document, "run", run)
        monkeypatch.setattr(document, "get_doc", lambda: fake)
        monkeypatch.setattr(document, "in_plugin", in_plugin)
        return fake

    return make


async def show(**kwargs):
    answer = await document.autocad_show(**kwargs)
    return answer if answer.startswith("Error") else json.loads(answer)


def test_it_is_a_view_job_needing_no_padlock():
    assert risk_of("autocad_show") is Risk.VIEW


async def test_a_sheet_by_name_comes_in_front_and_stays(tabs):
    doc = tabs(front="Model")
    assert await show(layout="e-101") == {"layout": "E-101", "switched": True, "was": "Model"}
    assert doc.vars["CTAB"] == "E-101" and doc.switches == ["E-101"]
    assert doc.plugin == []  # works with any plug-in: nothing new is asked of it


async def test_back_to_model(tabs):
    doc = tabs(front="E-101")
    assert (await show(layout="Model"))["layout"] == "Model"
    assert doc.vars["CTAB"] == "Model"


async def test_a_tab_already_in_front_is_left_alone(tabs):
    doc = tabs(front="E-101")
    assert await show(layout="E-101") == {"layout": "E-101", "switched": False}
    assert doc.switches == []


async def test_a_wrong_name_lists_the_tabs_and_switches_nothing(tabs):
    doc = tabs(front="Model")
    answer = await show(layout="E-999")
    assert answer.startswith("Error") and "Model, E-101" in answer
    assert doc.switches == []


async def test_com_lagging_behind_the_tab_does_not_fool_it(tabs):
    # D-125: ActiveLayout still says E-101 while the Model tab is on screen.
    doc = tabs(front="Model")
    doc.ActiveLayout = doc.tabs["E-101"]
    assert (await show(layout="E-101"))["switched"] is True
    assert doc.switches == ["E-101"]


async def test_a_tab_that_did_not_open_is_said(tabs, monkeypatch):
    doc = tabs(front="Model")
    monkeypatch.setattr(doc, "_front", lambda name: None)
    answer = await show(layout="E-101")
    assert answer.startswith("Error") and "did not open" in answer and "'Model'" in answer


async def test_objects_are_shown_on_the_tab_asked_for(tabs):
    doc = tabs(front="Model")
    got = await show(handles=["2A"], layout="E-101")
    assert got["shown"] == 1 and got["layout"] == "E-101"
    assert doc.plugin == [("show", {"handles": ["2A"], "isolate": False}, "E-101", False)]


async def test_nothing_asked_for_is_still_refused(tabs):
    tabs()
    assert (await show()).startswith("Error")


def test_it_is_not_a_change_and_keeps_what_the_gate_knows(monkeypatch):
    """The checked drawing and Heron's last change stand; the tab is one view step since it (D-143)."""
    last = {"views_since": 0, "marked": True}
    monkeypatch.setattr(gate, "_last_change", last)
    monkeypatch.setattr(gate, "_last_drawing", "A.dwg")
    gate._remember("autocad_show", Risk.VIEW, "A.dwg", True, "done", 0.0, None, "{}", None, True, False)
    assert gate._last_change is last and last["views_since"] == 1
    assert gate._last_drawing == "A.dwg"
    assert "autocad_show" not in gate._CHECKS_DRAWING
