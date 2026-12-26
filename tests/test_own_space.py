"""Work on a sheet stays on that sheet: blocks along a run and length labels (#391, D-182). No AutoCAD."""

from __future__ import annotations

import asyncio
import json
from types import SimpleNamespace

import pytest

from autocad_mcp.tools import geometry_tools


class Made:
    def __init__(self, handle):
        self.Handle, self.HasAttributes = handle, False


class Space:
    IsLayout = True

    def __init__(self, layout):
        self.Layout, self.made = SimpleNamespace(Name=layout), []

    def _new(self, *_):
        self.made.append(Made(f"{self.Layout.Name}-{len(self.made)}"))
        return self.made[-1]

    InsertBlock = AddText = _new


class Line:
    ObjectName, Layer = "AcDbLine", "0"

    def __init__(self, handle, owner, start=(0.0, 0.0, 0.0), end=(100.0, 0.0, 0.0)):
        self.Handle, self.OwnerID, self.StartPoint, self.EndPoint = handle, owner, start, end

    def IntersectWith(self, other, mode):  # noqa: N802
        return (50.0, 0.0, 0.0)


@pytest.fixture
def cad(monkeypatch):
    model, sheet = Space("Model"), Space("M-101")
    lines = {h: Line(h, owner) for h, owner in (("M1", 1), ("S1", 2), ("M2", 1))}
    doc = SimpleNamespace(
        Blocks=SimpleNamespace(Item=lambda name: name), HandleToObject=lines.__getitem__,
        ObjectIdToObject=lambda number: {1: model, 2: sheet}[number], StartUndoMark=lambda: None, EndUndoMark=lambda: None)

    async def now(fn):
        return fn()

    monkeypatch.setattr(geometry_tools, "run", now)
    monkeypatch.setattr(geometry_tools, "get_doc", lambda: doc)
    monkeypatch.setattr(geometry_tools, "require_idle", lambda d: None)
    monkeypatch.setattr(geometry_tools, "apply_properties", lambda *a: {})
    monkeypatch.setattr(geometry_tools, "_gather_curves", lambda d, layer: [lines["M2"]])
    return SimpleNamespace(model=model, sheet=sheet)


def ask(coro):
    said = asyncio.run(coro)
    assert not said.startswith("Error"), said
    return json.loads(said)


@pytest.mark.parametrize("handle, where", [("M1", "model"), ("S1", "M-101")])
def test_blocks_along_a_run_go_where_the_run_is(cad, handle, where):
    out = ask(geometry_tools.autocad_place_along(path_handle=handle, block_name="LAMP", count=2))
    assert out["space"] == where and out["placed"] == 2
    assert (len(cad.model.made), len(cad.sheet.made)) == ((2, 0) if where == "model" else (0, 2))


def test_a_label_goes_where_its_line_is_and_only_that_space_splits_it(cad):
    out = ask(geometry_tools.autocad_label_segment_lengths(handles=["M1", "S1"], height=2.5, split_at_layer="BRANCH"))
    # The branch line is in model space: it splits the model line in two, never the sheet's.
    assert [item["of"] for item in out["items"]] == ["M1", "M1", "S1"]
    assert (len(cad.model.made), len(cad.sheet.made)) == (2, 1)
