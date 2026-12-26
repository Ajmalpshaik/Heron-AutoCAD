"""autocad_make_block: turn drawn objects into a named block and put the block in their place.

Ajmal, 2026-10-26: elbows, fittings and parts must be blocks, "otherwise the
manual drawing person cannot do anything".
"""

from __future__ import annotations

import asyncio
import json
from types import SimpleNamespace

import pytest

from autocad_mcp.acad.tables import PropertiesRefused
from autocad_mcp.tools import blocks


class Obj:
    """As COM has it: every object knows its owner, and none on a locked layer can be erased."""

    def __init__(self, handle, doc, owner=1, layer="0"):
        self.Handle, self.deleted, self.doc, self.OwnerID, self.Layer = handle, False, doc, owner, layer

    def Delete(self):
        if self.doc.layers.get(self.Layer):
            raise RuntimeError("on a locked layer")
        self.deleted = True


class Insert:
    def __init__(self, name, at):
        self.Name, self.at, self.Handle, self.Layer = name, at, "9F", "0"
        self.ObjectName, self.Document = "AcDbBlockReference", None


class Block:
    def __init__(self, name, blocks=None):
        self.Name, self.blocks = name, blocks

    def Delete(self):
        del self.blocks.items[self.Name]


class Blocks:
    def __init__(self, existing=()):
        self.items = {n: Block(n) for n in existing}

    def Item(self, name):
        return self.items[name]

    def Add(self, base, name):
        self.items[name] = Block(name, self)
        self.items[name].base = base
        return self.items[name]


class Space:
    IsLayout = True

    def __init__(self, layout, doc):
        self.inserts, self.Layout, self.doc = [], SimpleNamespace(Name=layout), doc

    def InsertBlock(self, at, name, sx, sy, sz, rot):
        if self.doc.no_insert:
            raise RuntimeError("AutoCAD would not insert it")
        ref = Insert(name, at)
        ref.originals_there = not any(o.deleted for o in self.doc.objs.values())
        ref.Delete = lambda: self.inserts.remove(ref)
        self.inserts.append(ref)
        return ref


class Doc:
    def __init__(self, existing=()):
        self.layers, self.no_insert = {}, False
        self.objs = {h: Obj(h, self) for h in ("1A", "1B", "1C")}
        self.Blocks = Blocks(existing)
        self.ModelSpace, self.sheet = Space("Model", self), Space("M-101", self)
        self.Layers = SimpleNamespace(Item=lambda name: SimpleNamespace(Lock=self.layers.get(name, False)))
        self.copied = None

    def ObjectIdToObject(self, number):
        return {1: self.ModelSpace, 2: self.sheet}[number]

    def HandleToObject(self, h):
        return self.objs[h]

    def CopyObjects(self, objects, owner):
        self.copied = ([o.Handle for o in getattr(objects, "value", objects)], owner.Name)

    def GetVariable(self, name):
        return 0

    def StartUndoMark(self):
        pass

    def EndUndoMark(self):
        pass


@pytest.fixture
def setup(monkeypatch):
    def make(existing=()):
        doc = Doc(existing)

        async def run(fn):
            return fn()

        monkeypatch.setattr(blocks, "run", run)
        monkeypatch.setattr(blocks, "get_doc", lambda: doc)
        monkeypatch.setattr(blocks, "require_idle", lambda d: None)
        monkeypatch.setattr(blocks, "apply_properties", lambda d, e, layer, aci, lt: {})
        monkeypatch.setattr(blocks, "resolve_handles", lambda d, hs: [d.HandleToObject(h) for h in hs])
        return doc

    return make


def call(**kw) -> dict:
    return json.loads(asyncio.run(blocks.autocad_make_block(**kw)))


def test_objects_become_one_block_in_the_same_place(setup):
    doc = setup()
    result = call(name="SHS 100x100x5 POST", handles=["1A", "1B"], base_point=[0, 352])
    assert doc.copied == (["1A", "1B"], "SHS 100x100x5 POST")
    assert doc.objs["1A"].deleted and doc.objs["1B"].deleted and not doc.objs["1C"].deleted
    (ref,) = doc.ModelSpace.inserts
    assert ref.Name == "SHS 100x100x5 POST"
    assert result["created"] is True and result["handle"] == "9F" and result["block"] == "SHS 100x100x5 POST"


def test_keep_originals_leaves_the_geometry_and_inserts_nothing(setup):
    doc = setup()
    result = call(name="M12 ANCHOR", handles=["1A"], base_point=[0, 0], keep_originals=True)
    assert not doc.objs["1A"].deleted
    assert doc.ModelSpace.inserts == []
    assert result["handle"] is None


def test_an_existing_block_name_is_refused_before_anything_changes(setup):
    doc = setup(existing=("M12 ANCHOR",))
    result = asyncio.run(blocks.autocad_make_block(name="M12 ANCHOR", handles=["1A"], base_point=[0, 0]))
    assert result.startswith("Error:") and "already" in result
    assert doc.copied is None and not doc.objs["1A"].deleted


def test_make_block_is_a_change_level_tool():
    from autocad_mcp.core.risk import Risk, risk_of

    assert risk_of("autocad_make_block") is Risk.CHANGE


def test_a_light_goes_into_the_block_with_its_fitting(setup):
    """A downlight's can and its light become one block (D-42).

    make_block copies whatever it is handed with CopyObjects, which deep-clones
    any object, a light (AcDbLight) included; nothing filters by type.
    """
    doc = setup()
    doc.objs["1B"].ObjectName = "AcDbLight"
    call(name="DL-01 DOWNLIGHT", handles=["1A", "1B"], base_point=[0, 0, 2950])
    assert doc.copied == (["1A", "1B"], "DL-01 DOWNLIGHT")
    assert doc.objs["1B"].deleted


# ---- where the insert goes, and never a half job (#391, D-182) ---------------------


def refused(**kw) -> str:
    said = asyncio.run(blocks.autocad_make_block(**kw))
    assert said.startswith("Error:"), said
    return said


def untouched(doc) -> bool:
    return not doc.Blocks.items and not any(o.deleted for o in doc.objs.values()) and not (
        doc.ModelSpace.inserts or doc.sheet.inserts)


def test_objects_on_a_sheet_become_a_block_on_that_sheet(setup):
    doc = setup()
    doc.objs["1A"].OwnerID = doc.objs["1B"].OwnerID = 2
    result = call(name="STAMP", handles=["1A", "1B"], base_point=[400, 20])
    assert doc.ModelSpace.inserts == [] and len(doc.sheet.inserts) == 1 and result["space"] == "M-101"


def test_the_insert_is_in_before_an_original_goes(setup):
    doc = setup()
    assert call(name="POST", handles=["1A", "1A", "1B"], base_point=[0, 0])["objects"] == 2
    assert doc.ModelSpace.inserts[0].originals_there


@pytest.mark.parametrize("keep", [False, True])
def test_objects_from_two_spaces_are_refused_before_anything_is_written(setup, keep):
    doc = setup()
    doc.objs["1B"].OwnerID = 2
    said = refused(name="POST", handles=["1A", "1B"], base_point=[0, 0], keep_originals=keep)
    assert "one space" in said and "Nothing was made" in said and untouched(doc) and doc.copied is None


def test_a_locked_original_is_refused_before_anything_is_written(setup):
    doc = setup()
    doc.objs["1B"].Layer = "M-LOCKED"
    doc.layers["M-LOCKED"] = True
    said = refused(name="POST", handles=["1A", "1B"], base_point=[0, 0])
    assert "M-LOCKED" in said and "keep_originals" in said and untouched(doc) and doc.copied is None
    # Only defining the block erases nothing, so a locked layer is no reason to refuse it.
    assert call(name="POST", handles=["1A", "1B"], base_point=[0, 0], keep_originals=True)["created"] is True


def test_a_failed_insert_leaves_no_definition_and_every_original(setup):
    doc = setup()
    doc.no_insert = True
    refused(name="POST", handles=["1A"], base_point=[0, 0])
    assert untouched(doc)
    doc.no_insert = False
    assert call(name="POST", handles=["1A"], base_point=[0, 0])["created"] is True  # its name is free again


def test_a_half_made_block_that_will_not_go_away_is_said(setup, monkeypatch):
    doc = setup()
    doc.no_insert = True

    def stuck(self):
        raise RuntimeError("in use")

    monkeypatch.setattr(Block, "Delete", stuck)
    said = refused(name="POST", handles=["1A"], base_point=[0, 0])
    assert "would not insert it" in said and "'POST'" in said and "would not take" in said
    assert "Nothing was made" not in said and not doc.objs["1A"].deleted


def test_an_original_that_will_not_go_is_named(setup):
    doc = setup()

    def stuck():
        raise RuntimeError("in use")

    doc.objs["1B"].Delete = stuck
    result = call(name="POST", handles=["1A", "1B"], base_point=[0, 0])
    assert [row["handle"] for row in result["not_erased"]] == ["1B"] and "lie under it" in result["warning"]
    doc = setup()
    doc.objs["1A"].Delete = stuck
    assert "Nothing was made" in refused(name="POST", handles=["1A"], base_point=[0, 0]) and untouched(doc)


def test_a_layer_name_autocad_cannot_take_makes_nothing(setup):
    doc = setup()
    said = refused(name="POST", handles=["1A"], base_point=[0, 0], layer="A/B")
    assert "A/B" in said and "Nothing was changed" in said
    assert doc.copied is None and doc.Blocks.items == {} and not doc.objs["1A"].deleted


def test_a_layer_refused_after_the_insert_never_says_the_block_is_in(setup, monkeypatch):
    """The insert is taken away again: "it is in the drawing, do not draw it again" would be wrong (#402)."""
    doc = setup()

    def will_not(d, entity, *_):
        raise PropertiesRefused(entity, "the layer 'M-NEW'", "On locked layer")

    monkeypatch.setattr(blocks, "apply_properties", will_not)
    said = refused(name="POST", handles=["1A"], base_point=[0, 0], layer="M-NEW")
    assert "M-NEW" in said and "On locked layer" in said and "in the drawing" not in said and "again: set that" not in said
    assert "taken away again" in said and "untouched" in said
    assert doc.ModelSpace.inserts == [] and doc.Blocks.items == {} and not doc.objs["1A"].deleted


def test_the_block_goes_on_the_layer_asked_for(setup, monkeypatch):
    setup()
    asked = []
    monkeypatch.setattr(blocks, "apply_properties", lambda d, e, layer, *_: asked.append(layer) or {})
    call(name="POST", handles=["1A"], base_point=[0, 0], layer="M-NEW")
    assert asked == ["M-NEW"]
