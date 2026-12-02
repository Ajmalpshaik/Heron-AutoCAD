"""autocad_preview of a named tab, and a window that misses everything (live, 2026-12-02).

The preview always plotted the tab in front. With a sheet in front, a window
given in model coordinates plotted that sheet's paper space there: a blank
picture and no word why. ``layout`` now names the tab to picture ('Model' or a
sheet), which is put in front for the picture and the tab on screen put back;
a window that misses everything in the space plotted gets ``window_warning``.
"""

from __future__ import annotations

import json

import pytest
from test_preview_extents import PreviewDoc, PreviewLayout

from autocad_mcp.tools import document


class Layouts:
    def __init__(self, items):
        self.items = items
        self.Count = len(items)

    def Item(self, i):
        return self.items[i]


class TwoTabs(PreviewDoc):
    """Model and one sheet, E-101; the sheet in front unless told otherwise."""

    def __init__(self, front="E-101", **kwargs):
        super().__init__(**kwargs)
        model = PreviewLayout(self.events, model=True)
        sheet = PreviewLayout(self.events, model=False)
        sheet.state["Name"] = "E-101"
        self.tabs = {"Model": model, "E-101": sheet}
        self.Layouts = Layouts([model, sheet])
        self.switches: list[str] = []
        self._front(front)

    def _front(self, name):
        self.ActiveLayout = self.tabs[name]
        self.vars["CTAB"] = name
        self.vars["TILEMODE"] = 1 if name == "Model" else 0

    def SetVariable(self, name, value):
        if name == "CTAB":
            self.switches.append(value)
            self._front(value)
            return
        super().SetVariable(name, value)


@pytest.fixture
def two_tabs(monkeypatch):
    def make(**kwargs):
        fake = TwoTabs(**kwargs)

        async def run(fn):
            return fn()

        monkeypatch.setattr(document, "run", run)
        monkeypatch.setattr(document, "get_doc", lambda: fake)
        return fake

    return make


def _info(result) -> dict:
    return json.loads(result[-1])


async def test_layout_model_pictures_model_space_with_a_sheet_in_front_and_puts_the_sheet_back(two_tabs):
    doc = two_tabs(front="E-101")
    info = _info(await document.autocad_preview(layout="model"))
    plotted = doc.Plot.calls[0]["layout"]
    assert plotted["Name"] == "Model" and plotted["ModelType"] is True
    assert info["layout"] == "Model"
    assert doc.switches == ["Model", "E-101"]  # in front for the picture, then back
    assert doc.vars["CTAB"] == "E-101"
    assert "put back" in info["layout_switched"]


async def test_a_sheet_by_name_from_the_model_tab(two_tabs):
    doc = two_tabs(front="Model")
    info = _info(await document.autocad_preview(layout="E-101"))
    assert doc.Plot.calls[0]["layout"]["Name"] == "E-101"
    assert info["plotted"]["max"] == [420.0, 297.0]  # the sheet's own extents
    assert doc.vars["CTAB"] == "Model"


async def test_the_tab_already_in_front_is_not_switched(two_tabs):
    doc = two_tabs(front="E-101")
    info = _info(await document.autocad_preview(layout="E-101"))
    assert doc.switches == [] and "layout_switched" not in info


async def test_an_unknown_tab_is_refused_with_the_tabs_there_are(two_tabs):
    doc = two_tabs()
    answer = await document.autocad_preview(layout="E-999")
    assert isinstance(answer, str) and answer.startswith("Error")
    assert "Model, E-101" in answer
    assert doc.Plot.calls == [] and doc.switches == []


async def test_a_model_window_with_a_sheet_in_front_is_warned_about(two_tabs):
    # The 2026-12-02 case: a sheet in front, a window at model coordinates.
    two_tabs(front="E-101")
    info = _info(await document.autocad_preview(area="window", corner1=[300000, 0], corner2=[310000, 8000]))
    assert "outside everything" in info["window_warning"]
    assert "E-101" in info["window_warning"] and "layout='Model'" in info["window_warning"]


async def test_the_same_window_on_model_gets_no_warning_when_it_holds_the_drawing(two_tabs):
    two_tabs(front="E-101", extents=((299000.0, -1000.0, 0.0), (320000.0, 9000.0, 0.0)))
    info = _info(await document.autocad_preview(
        area="window", corner1=[300000, 0], corner2=[310000, 8000], layout="Model"))
    assert "window_warning" not in info


async def test_a_model_window_off_the_drawing_says_where_the_drawing_is(two_tabs):
    two_tabs(front="Model")
    info = _info(await document.autocad_preview(area="window", corner1=[5000, 5000], corner2=[6000, 6000]))
    assert "model space" in info["window_warning"] and "[841.0, 594.0]" in info["window_warning"]
