"""A layer of exactly the name given wins over the wildcard its characters make (#404, D-182). No AutoCAD."""

from __future__ import annotations

import asyncio
import json
from types import SimpleNamespace

import pytest

from autocad_mcp.acad.selection import filter_pairs, wildcard_match
from autocad_mcp.tools import convert, geometry_tools, text_tools

LAYERS = ("M.DUCT", "M-DUCT")


class Layers:
    def Item(self, name):  # noqa: N802
        real = next((layer for layer in LAYERS if layer.lower() == name.lower()), None)
        if real is None:
            raise RuntimeError("Key not found")
        return SimpleNamespace(Name=real, Lock=False)


class Thing:
    OwnerID, HasAttributes = 1, True

    def __init__(self, cls, layer, **facts):
        self.ObjectName, self.Layer, self.Handle = cls, layer, layer
        self.__dict__.update(facts)

    def GetBoundingBox(self):  # noqa: N802
        return (0.0, 0.0, 0.0), (100.0, 0.0, 0.0)

    def GetAttributes(self):  # noqa: N802
        return (SimpleNamespace(TagString="TAG", TextString="old"),)


KINDS = {"line": "AcDbLine", "mtext": "AcDbMText", "insert": "AcDbBlockReference", "text": "AcDbText"}


@pytest.fixture
def drawing(monkeypatch):
    """One line, text, mtext and block on each of the two layers; a filter picks as AutoCAD's does."""
    things = [Thing(cls, layer, StartPoint=(0.0, 0.0, 5.0), EndPoint=(100.0, 0.0, 5.0), Length=100.0, TextString=r"\H5;old",
                    Name="VALVE", InsertionPoint=(0.0, 0.0, 0.0), Color=1, Linetype="ByLayer", Lineweight=-1)
              for cls in KINDS.values() for layer in LAYERS]  # fmt: skip
    doc = SimpleNamespace(Layers=Layers(), Blocks=SimpleNamespace(Count=0), ObjectIdToObject=lambda n: SimpleNamespace(IsLayout=False))

    async def now(fn):
        return fn()

    def select(d, entity_type=None, layer=None, **more):
        for code, wanted in filter_pairs(entity_type, layer):
            layer = wanted if code == 8 else layer
        kinds = [KINDS.get(k.strip()) for k in entity_type.split(",")] if entity_type else list(KINDS.values())
        return [t for t in things if t.ObjectName in kinds and (not layer or wildcard_match(layer, t.Layer))]

    for module in (convert, geometry_tools, text_tools):
        monkeypatch.setattr(module, "run", now)
        monkeypatch.setattr(module, "get_doc", lambda: doc)
        monkeypatch.setattr(module, "require_idle", lambda d: None)
        monkeypatch.setattr(module, "select_filtered", select)
        monkeypatch.setattr(module, "discard_selection_set", lambda *a: None)
        monkeypatch.setattr(module, "iter_selection", lambda found: found)
    monkeypatch.setattr(text_tools, "faster_read", lambda *a, **k: None)
    monkeypatch.setattr(geometry_tools, "resolve_handles", lambda d, hs: [Thing("AcDbBlockReference", "0")])
    return doc


def ask(coro):
    said = asyncio.run(coro)
    assert not said.startswith("Error"), said
    return json.loads(said)


@pytest.mark.parametrize("layer, found", [("M.DUCT", ["M.DUCT"]), ("m.duct", ["M.DUCT"]), ("M?DUCT", list(LAYERS)), ("M-*", ["M-DUCT"])])
def test_only_the_layer_of_that_name_unless_it_is_a_pattern(drawing, layer, found):
    tidied = ask(convert.autocad_tidy_entities(layer=layer, flatten_z=0.0, dry_run=True, entity_type="line"))
    assert tidied["counts"]["flatten_z"] == len(found)
    curves = geometry_tools._gather_curves(drawing, layer)
    assert [c.Layer for c in curves] == found
    cleaned = ask(text_tools.autocad_text_clean(layer=layer, dry_run=True))
    assert [item["handle"] for item in cleaned["items"]] == found
    changed = ask(text_tools.autocad_find_replace_text(find="old", replace="new", layer=layer, kinds=["text", "attribute"], dry_run=True))
    assert [hit["handle"] for hit in changed["hits"]] == found * 2
    counted = ask(text_tools.autocad_count_text(layer=layer))
    assert counted["total"] == len(found) * 3  # text, mtext and the attribute
    filled = ask(text_tools.autocad_set_attributes(values={"TAG": "new"}, layer=layer, dry_run=True))
    assert [change["handle"] for change in filled["changes"]] == found


def test_the_parts_of_a_block_go_by_the_same_rule(drawing, monkeypatch):
    parts = [Thing("AcDbText", layer, TextString="old") for layer in LAYERS]
    monkeypatch.setattr(text_tools, "_named_blocks_with", lambda d, matches: [p.Layer for p in parts if matches(p)])
    out = ask(text_tools.autocad_find_replace_text(find="old", replace="new", layer="M.DUCT", dry_run=True))
    assert out["in_blocks"]["names"] == ["M.DUCT"]


def test_only_the_layer_of_that_name_is_cut(drawing, monkeypatch):
    seen = []
    monkeypatch.setattr(geometry_tools, "_outside", lambda c, box: seen.append(c.Layer) or ({}, None))
    ask(geometry_tools.autocad_break_at_blocks(block_handles=["1"], layer="M.DUCT"))
    assert seen == ["M.DUCT"]
