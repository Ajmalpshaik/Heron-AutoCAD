"""The plain first line of the two light and render tools of D-169, through the real gate, no AutoCAD.

Render settings are variables, so the plug-in counts no object for them: the
line has to come from what the tool lists. And a light change an older plug-in
does not know must read as refused, never as an outcome nobody knows.
"""

from __future__ import annotations

import asyncio

import pytest
import test_render_view as rv
from test_busy_block_table_light_copy import REJECTED, light_env  # noqa: F401 - the fixture
from test_gate import FakeBridge, env  # noqa: F401 - the fixture

from autocad_mcp.core import connection
from autocad_mcp.tools import _shared, lighting

NOTHING = {"added": 0, "modified": 0, "erased": 0, "handles": []}


@pytest.fixture
def plugin(monkeypatch, env):  # noqa: F811 - the gate's fixture, by name
    doc = rv.Doc()
    fake = rv.Plugin(doc)
    fake.lights.append(dict(rv.SW))
    monkeypatch.setattr(lighting, "run", rv._now)
    monkeypatch.setattr(lighting, "get_doc", lambda: doc)
    monkeypatch.setattr(lighting, "require_idle", lambda d: None)
    monkeypatch.setattr(_shared, "plugin_runner", lambda: fake)
    FakeBridge.counted = dict(NOTHING)
    return fake


def first(coro) -> str:
    return asyncio.run(coro).split("\n")[0]


def test_an_older_plug_in_is_a_refusal_not_an_unknown_outcome(plugin):
    plugin.lacks.add("change_light")
    answer = asyncio.run(lighting.autocad_change_light(lights=["SW"], intensity=45000))
    assert answer.startswith("REFUSED - ") and "needs a newer Heron plug-in" in answer


def test_a_changed_light_is_done(plugin):
    FakeBridge.counted = dict(NOTHING, modified=1, handles=["250104"])
    assert first(lighting.autocad_change_light(lights=["SW"], intensity=45000)).startswith("DONE - ")


def test_a_render_quality_names_the_variables_in_the_line(plugin):
    said = first(lighting.autocad_set_render_quality(quality="best"))
    assert said.startswith("DONE - ") and "RENDERLEVEL 5 -> 10" in said


def test_a_render_quality_already_set_changed_nothing(plugin):
    assert first(lighting.autocad_set_render_quality(quality="good")).startswith("NOTHING CHANGED - ")


def test_a_render_quality_put_back_is_a_refusal(plugin):
    plugin.doc.ignore.add("RENDERLIGHTCALC")
    assert first(lighting.autocad_set_render_quality(quality="best")).startswith("REFUSED - ")


class TestBusy:
    def test_a_busy_read_is_not_a_missing_variable(self, light_env):  # noqa: F811
        doc = light_env(busy={"RENDERTARGET"})
        answer = asyncio.run(lighting.autocad_set_render_quality(quality="best"))
        assert "did not answer for" not in answer and doc.written == []

    def test_a_busy_write_that_is_put_back_is_a_known_answer(self, light_env, monkeypatch):  # noqa: F811
        doc = light_env(doc=rv.Doc())
        before, real = dict(doc.vars), doc.SetVariable

        def busy_once(name, value):
            if name == "RENDERLIGHTCALC" and value == 2:
                raise REJECTED
            real(name, value)

        monkeypatch.setattr(doc, "SetVariable", busy_once)
        answer = asyncio.run(lighting.autocad_set_render_quality(quality="best"))
        assert "put back as it was" in answer and "Outcome unknown" not in answer and doc.vars == before

    def test_autocad_staying_busy_names_what_was_not_put_back(self, light_env, monkeypatch):  # noqa: F811
        doc = light_env(doc=rv.Doc())
        real = doc.SetVariable

        def busy_after_the_first(name, value):
            if doc.written:
                raise REJECTED
            real(name, value)

        monkeypatch.setattr(doc, "SetVariable", busy_after_the_first)
        writes = connection.write_count()
        answer = asyncio.run(lighting.autocad_set_render_quality(quality="best"))
        assert "Outcome unknown" in answer and "RENDERLEVEL (it was 5)" in answer
        assert connection.write_count() == writes + 1  # never run a second time
