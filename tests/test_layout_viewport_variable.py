"""LAYOUTCREATEVIEWPORT with the Changes padlock, and numbers for set_variable (live, 2026-12-02).

On 2026-12-02 ``autocad_set_variable(name="LAYOUTCREATEVIEWPORT", value=0)``
failed twice: the number 0 failed the schema (only text was allowed), and the
tool needs the Admin padlock. The setting is a plain drafting choice, so it is
on autocad_drawing_setup's fixed list (Changes only), and set_variable takes a
number. set_variable stays Admin: a tool's level never moves with what a
caller writes (core/risk.py).
"""

from __future__ import annotations

import asyncio
import json

import pytest

from autocad_mcp.core.risk import Risk, risk_of
from autocad_mcp.tools import document, settings


def test_drawing_setup_turns_new_sheet_viewports_off_and_on():
    assert settings.plan_settings({"new_layout_viewport": False}) == {"LAYOUTCREATEVIEWPORT": 0}
    assert settings.plan_settings({"new_layout_viewport": True}) == {"LAYOUTCREATEVIEWPORT": 1}
    assert "LAYOUTCREATEVIEWPORT" in settings.DRAWING_VARIABLES


def test_drawing_setup_needs_only_changes_and_set_variable_stays_admin():
    assert risk_of("autocad_drawing_setup") is Risk.CHANGE
    assert risk_of("autocad_set_variable") is Risk.ADMIN


class Variables:
    def __init__(self):
        self.values = {"LAYOUTCREATEVIEWPORT": 1, "DIMSCALE": 1.0, "CLAYER": "0"}
        self.sent: dict[str, object] = {}

    def GetVariable(self, name):
        return self.values[name]

    def SetVariable(self, name, value):
        self.sent[name] = value
        self.values[name] = value

    def StartUndoMark(self):
        pass

    def EndUndoMark(self):
        pass


@pytest.fixture
def doc(monkeypatch):
    fake = Variables()

    async def run(fn):
        return fn()

    for module in (document, settings):
        monkeypatch.setattr(module, "run", run)
        monkeypatch.setattr(module, "get_doc", lambda: fake)
    monkeypatch.setattr(settings, "require_idle", lambda d: None)
    return fake


@pytest.mark.parametrize("given", [0, "0", 0.0, False])
def test_set_variable_takes_a_number_as_well_as_text(doc, given):
    body = document.autocad_set_variable.__wrapped__
    result = json.loads(asyncio.run(body(name="LAYOUTCREATEVIEWPORT", value=given)))
    assert doc.sent["LAYOUTCREATEVIEWPORT"] == 0 and isinstance(doc.sent["LAYOUTCREATEVIEWPORT"], int)
    assert result["previous"] == 1 and result["value"] == 0


def test_a_number_for_a_real_variable_and_text_for_a_text_one(doc):
    body = document.autocad_set_variable.__wrapped__
    asyncio.run(body(name="DIMSCALE", value=50))
    asyncio.run(body(name="CLAYER", value="E-POWER"))
    assert doc.sent == {"DIMSCALE": 50.0, "CLAYER": "E-POWER"}


def test_the_schema_offers_a_number_for_value():
    from autocad_mcp.core.registry import mcp
    from autocad_mcp.tools import register_all

    register_all()
    tool = next(t for t in asyncio.run(mcp.list_tools()) if t.name == "autocad_set_variable")
    kinds = json.dumps(tool.input_schema["properties"]["value"])
    assert '"integer"' in kinds and '"string"' in kinds


def test_drawing_setup_writes_it_through_the_fixed_list(doc):
    body = settings.autocad_drawing_setup.__wrapped__
    result = json.loads(asyncio.run(body(new_layout_viewport=False)))
    assert doc.sent == {"LAYOUTCREATEVIEWPORT": 0}
    assert result["changed"] == [{"variable": "LAYOUTCREATEVIEWPORT", "from": 1, "to": 0}]
