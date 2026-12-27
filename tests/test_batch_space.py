"""The batch draws into the space asked for, whatever tab is in front (live 2026-12-02).

After ``autocad_create_layout(activate=true)`` every later ``autocad_batch_draw``
landed on that sheet at model coordinates (x 300,000), invisible in its
viewports: ``entmake`` writes into the space in front. The batch now takes
``space`` ("model" by default), puts the right tab in front for the batch, puts
the sheet back afterwards and says where the objects landed.
"""

from __future__ import annotations

import asyncio
import json
import re

import pytest

from autocad_mcp.acad.tables import validate_name
from autocad_mcp.core.errors import AutocadError
from autocad_mcp.tools import batch


class TabDoc:
    """A drawing with a tab in front, answering the batch by writing its output file."""

    def __init__(self, tilemode=1, ctab="Model", cvport=2, refuse_model=False, refuse_back=False):
        self.vars = {"TILEMODE": tilemode, "CTAB": ctab, "CVPORT": cvport}
        self.refuse_model = refuse_model
        self.refuse_back = refuse_back
        self.set_calls: list[tuple[str, object]] = []
        self.space_when_drawn: list[tuple[int, str, int]] = []
        self.out = None
        self.port = f"viewport {cvport}"
        self.stuck_inside = False

    @property
    def MSpace(self):  # noqa: N802 - COM name
        return self.vars["CVPORT"] > 1

    @MSpace.setter
    def MSpace(self, inside):  # noqa: N802
        self.set_calls.append(("MSpace", inside))
        if not self.stuck_inside:
            self.vars["CVPORT"] = 2 if inside else 1  # AutoCAD goes into the last one used, not always the same

    @property
    def ActivePViewport(self):  # noqa: N802
        return self.port

    @ActivePViewport.setter
    def ActivePViewport(self, port):  # noqa: N802
        self.vars["CVPORT"] = int(port.split()[1])

    def GetVariable(self, name):
        return self.vars.get(name, 0)

    def SetVariable(self, name, value):
        self.set_calls.append((name, value))
        if name == "CVPORT":
            raise RuntimeError("Error setting system variable")  # AutoCAD 2027, over COM (D-211)
        if name == "TILEMODE" and self.refuse_model:
            return  # AutoCAD stays on the sheet
        if name == "CTAB" and self.refuse_back:
            raise RuntimeError("Automation error")
        self.vars[name] = value
        if name == "TILEMODE" and value == 1:
            self.vars["CTAB"] = "Model"
        if name == "CTAB":
            self.vars["TILEMODE"] = 1 if value == "Model" else 0

    def SendCommand(self, text):
        found = re.search(r'\(open "([^"]+)" "w"\)', text)
        if found:
            self.out = found.group(1)
        if "(entmake" in text:
            self.space_when_drawn.append(
                (self.vars["TILEMODE"], self.vars["CTAB"], self.vars["CVPORT"])
            )
        if '"DONE"' in text and self.out:
            with open(self.out, "w") as fh:
                fh.write("2A\nDONE\n")


def _draw(monkeypatch, doc, **kwargs):
    async def run(fn):
        return fn()

    monkeypatch.setattr(batch, "run", run)
    monkeypatch.setattr(batch, "get_doc", lambda: doc)
    monkeypatch.setattr(batch, "require_idle", lambda d: None)
    monkeypatch.setattr(batch, "ensure_layer", lambda d, name: (None, False))
    monkeypatch.setattr(batch, "quiet_sender", lambda: None)
    body = batch.autocad_batch_draw.__wrapped__
    return json.loads(asyncio.run(body(operations=[{"type": "point", "position": [0, 0]}], **kwargs)))


def test_on_the_model_tab_model_space_is_drawn_into_and_nothing_moves(monkeypatch):
    doc = TabDoc()
    result = _draw(monkeypatch, doc)
    assert result["space"] == "model" and result["layout"] == "Model"
    assert doc.set_calls == []
    assert "space_note" not in result


def test_with_a_sheet_in_front_the_default_still_lands_in_model_space(monkeypatch):
    # The 2026-12-02 trap: a sheet made and activated, then a batch.
    doc = TabDoc(tilemode=0, ctab="E-101", cvport=1)
    result = _draw(monkeypatch, doc)
    assert doc.space_when_drawn and all(t == 1 and tab == "Model" for t, tab, _ in doc.space_when_drawn)
    assert result["space"] == "model" and result["layout"] == "Model"
    # The sheet is put back after the batch, and the answer says so.
    assert doc.set_calls[0] == ("TILEMODE", 1)
    assert doc.set_calls[-1] == ("CTAB", "E-101")
    assert doc.vars["CTAB"] == "E-101"
    assert "E-101" in result["space_note"] and "put back" in result["space_note"]


def test_a_viewport_active_on_a_sheet_already_draws_into_model_space(monkeypatch):
    doc = TabDoc(tilemode=0, ctab="E-101", cvport=3)
    result = _draw(monkeypatch, doc)
    assert doc.set_calls == []
    assert result["space"] == "model"


def test_paper_draws_on_the_sheet_in_front_and_names_it(monkeypatch):
    doc = TabDoc(tilemode=0, ctab="E-101", cvport=1)
    result = _draw(monkeypatch, doc, space="paper")
    assert doc.set_calls == []
    assert result["space"] == "paper" and result["layout"] == "E-101"


def test_paper_with_a_viewport_active_draws_on_the_sheet_then_gives_the_viewport_back(monkeypatch):
    doc = TabDoc(tilemode=0, ctab="E-101", cvport=3)
    result = _draw(monkeypatch, doc, space="paper")
    assert all(cv == 1 for _, _, cv in doc.space_when_drawn)
    assert doc.set_calls == [("MSpace", False), ("MSpace", True)] and doc.vars["CVPORT"] == 3
    assert result["space"] == "paper" and result["layout"] == "E-101" and "made active again" in result["space_note"]


def test_a_viewport_that_will_not_be_left_draws_nothing(monkeypatch):
    doc = TabDoc(tilemode=0, ctab="E-101", cvport=3)
    doc.stuck_inside = True
    with pytest.raises(AutocadError, match="nothing was drawn"):
        _draw(monkeypatch, doc, space="paper")
    assert doc.space_when_drawn == []


def test_paper_with_the_model_tab_in_front_is_refused_before_anything_is_sent(monkeypatch):
    doc = TabDoc()
    with pytest.raises(AutocadError, match="Model tab is in front"):
        _draw(monkeypatch, doc, space="paper")
    assert doc.space_when_drawn == [] and doc.out is None


def test_a_model_tab_autocad_will_not_bring_forward_draws_nothing(monkeypatch):
    doc = TabDoc(tilemode=0, ctab="E-101", cvport=1, refuse_model=True)
    with pytest.raises(AutocadError, match="nothing was drawn"):
        _draw(monkeypatch, doc)
    assert doc.space_when_drawn == []


def test_a_sheet_that_will_not_come_back_is_said_and_the_batch_still_counts(monkeypatch):
    doc = TabDoc(tilemode=0, ctab="E-101", cvport=1, refuse_back=True)
    result = _draw(monkeypatch, doc)
    assert result["created"] == 1
    assert "still in front" in result["space_note"]


def test_space_is_offered_on_the_tools_that_draw_through_the_batch():
    import inspect

    from autocad_mcp.tools import annotate, shapes

    for tool in (batch.autocad_batch_draw, shapes.autocad_make_shape, annotate.autocad_add_revision_cloud):
        fn = getattr(tool, "__wrapped__", tool)
        params = inspect.signature(fn).parameters
        assert "space" in params and params["space"].default == "model", tool


def test_a_bad_layer_name_in_one_step_leaves_no_new_layer_behind(monkeypatch):
    """Still refused as a whole, and now before the layers of the good steps are made (#402)."""
    made = []

    async def run(fn):
        return fn()

    monkeypatch.setattr(batch, "run", run)
    monkeypatch.setattr(batch, "get_doc", TabDoc)
    monkeypatch.setattr(batch, "require_idle", lambda d: None)
    monkeypatch.setattr(batch, "ensure_layer", lambda d, name: made.append(validate_name(name, "layer")) or (None, True))
    steps = [{"type": "point", "position": [0, 0], "layer": layer} for layer in ("A-GOOD", "B/AD")]
    said = asyncio.run(batch.autocad_batch_draw(operations=steps))
    assert said.startswith("Error") and "B/AD" in said and "Operation 1" in said and made == []
