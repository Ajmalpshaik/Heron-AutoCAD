"""Deleting a layer touches only that layer, and answers give the true reason (#379 to #387, #402, D-183). No AutoCAD.

The fake drawing refuses what AutoCAD refuses: a layer that is locked, current, or
still used by anything, a block's parts and attributes included, and any change to an
object on a locked layer. Its selection filter reads a layer's name as AutoCAD's does,
as a wildcard pattern.
"""

from __future__ import annotations

import ast
import asyncio
import json
import re
from pathlib import Path

import pytest
from test_sheet_changes_1226 import page_of, sheet  # noqa: F401 - the fixture is used by name
from test_sheets_plugin import Reference, drawing  # noqa: F401 - the fixture is used by name

from autocad_mcp.acad.selection import dxf_type_for, wildcard_match
from autocad_mcp.core.answers import Facts, line
from autocad_mcp.core.errors import PropertyRefused
from autocad_mcp.tools import (
    _shared,
    dimensions,
    drafting,
    draw,
    draw_extra,
    layer_states,
    layers,
    materials,
    modify,
    sheets,
    standards,
)

SRC = Path(layers.__file__).resolve().parents[1]


class Table:
    def __init__(self, items=(), make=None):
        self.items, self.make = list(items), make

    @property
    def Count(self):  # noqa: N802 - COM's names from here on
        return len(self.items)

    def Item(self, key):  # noqa: N802
        if isinstance(key, int):
            return self.items[key]
        for item in self.items:
            if item.Name.casefold() == str(key).casefold():
                return item
        raise KeyError(key)

    def Add(self, name):  # noqa: N802
        self.items.append(self.make(name))
        return self.items[-1]


class LayerRow:
    def __init__(self, doc, name, locked=False):
        self.__dict__.update(
            doc=doc, Name=name, Color=7, Linetype="Continuous", Lineweight=-3, LayerOn=True, Freeze=False,
            Lock=locked, Plottable=True, Material="Global", refuses=set(),
        )  # fmt: skip

    def __setattr__(self, name, value):
        if name in self.refuses or (name == "Freeze" and value and self.doc.ActiveLayer is self):
            raise PropertyRefused("AcDbLayerTableRecord", name, "Invalid input")
        self.__dict__[name] = value

    def Delete(self):  # noqa: N802
        users = [p for p in self.doc.every_part() if p.Layer == self.Name]
        if users or self.Name in ("0", self.doc.ActiveLayer.Name) or "|" in self.Name or self.Name in self.doc.held:
            raise RuntimeError("Object is referenced by other object(s)")
        self.doc.Layers.items.remove(self)


class Part:
    """An object, in a space, inside a block definition, or an attribute of a placed block."""

    def __init__(self, doc, handle, layer, owner, kind="line", attributes=()):
        self.__dict__.update(doc=doc, Handle=handle, Layer=layer, OwnerID=owner, ObjectID=f"id-{handle}", kind=kind,
                             ObjectName={"line": "AcDbLine", "circle": "AcDbCircle"}.get(kind, "AcDbBlockReference"),
                             Color=256, Linetype="ByLayer", Name="VALVE", Center=(0.0, 0.0, 0.0), Radius=5.0,
                             attributes=list(attributes), stuck=False)  # fmt: skip

    @property
    def HasAttributes(self):  # noqa: N802
        return bool(self.attributes)

    def GetAttributes(self):  # noqa: N802
        return tuple(self.attributes)

    def on_locked(self):
        return self.stuck or self.doc.Layers.Item(self.Layer).Lock

    def __setattr__(self, name, value):
        if self.on_locked():  # as core/errors.py gives a refused set (#270)
            raise PropertyRefused("AcDbLine", name, "On locked layer")
        self.__dict__[name] = value

    def Update(self):  # noqa: N802
        pass

    def Mirror(self, p1, p2):  # noqa: N802
        return self.doc.place(self.Layer)

    def Delete(self):  # noqa: N802
        if self.on_locked():
            raise RuntimeError("On locked layer")
        self.doc.placed.remove(self)
        self.doc.erased.append(self.Handle)


class Definition:
    IsXRef = False

    def __init__(self, doc, name):
        self.Name, self.ObjectID, self.parts, self.IsLayout = name, f"def-{name}", [], name.startswith("*Model")

    @property
    def Count(self):  # noqa: N802
        return len(self.parts)

    def Item(self, i):  # noqa: N802
        return self.parts[i]


class SelectionSet(list):
    def __init__(self, doc, name):
        super().__init__()
        self.doc, self.Name = doc, name

    @property
    def Count(self):  # noqa: N802
        return len(self)

    def Item(self, i):  # noqa: N802
        return self[i]

    def Clear(self):  # noqa: N802
        self.clear()

    def Select(self, mode, p1=None, p2=None, codes=None, values=None):  # noqa: N802
        want = dict(zip(codes.value, values.value, strict=True)) if codes is not None else {}
        self.doc.filters.append(want)
        self[:] = [p for p in self.doc.placed
                   if (0 not in want or dxf_type_for(p.kind) in want[0].split(","))
                   and (8 not in want or wildcard_match(want[8], p.Layer))]  # fmt: skip


class Space:
    """Draws whatever Add... it is asked for."""

    def __init__(self, doc):
        self.doc = doc

    def __getattr__(self, name):
        if not name.startswith("Add"):
            raise AttributeError(name)

        def add(*_):
            part = self.doc.place("0")
            part.__dict__.update(stuck=self.doc.refuse_new, Document=self.doc)
            return part

        return add


class Doc:
    def __init__(self, *names):
        self.placed, self.erased, self.filters, self.held, self.groups, self.last = [], [], [], set(), 0, 0x20
        self.Layers = Table([LayerRow(self, "0"), *(LayerRow(self, n) for n in names)], lambda n: LayerRow(self, n))
        self.ActiveLayer = self.Layers.items[0]
        self.Blocks = Table([Definition(self, "*Model_Space")])
        self.Linetypes = Table([Definition(self, "Continuous"), Definition(self, "HIDDEN")])
        self.Linetypes.Load = self.load
        self.on_file, self.linetype_stays = {"PHANTOM"}, False
        self.ModelSpace = Space(self)
        self.refuse_new = False  # the next object drawn refuses every property
        self.Materials = Table()
        self.SelectionSets = Table(make=lambda n: SelectionSet(self, n))

    def load(self, name, source):
        if name not in self.on_file:
            raise RuntimeError("undefined linetype")
        row = Definition(self, name)
        row.Delete = lambda: _no(row, None) if self.linetype_stays else self.Linetypes.items.remove(row)
        self.Linetypes.items.append(row)

    def handle(self):
        self.last += 1
        return f"{self.last:X}"

    def place(self, layer, kind="line", attributes=()):
        part = Part(self, self.handle(), layer, "def-*Model_Space", kind)
        part.attributes.extend(Part(self, self.handle(), on, part.ObjectID, "attribute") for on in attributes)
        self.placed.append(part)
        return part

    def define(self, name, *on):
        block = Definition(self, name)
        block.parts = [Part(self, self.handle(), layer, block.ObjectID) for layer in on]
        self.Blocks.items.append(block)

    def every_part(self):
        inside = [p for b in self.Blocks.items for p in b.parts]
        return [*self.placed, *(a for p in self.placed for a in p.attributes), *inside]

    def HandleToObject(self, handle):  # noqa: N802
        return next(p for p in self.every_part() if p.Handle == handle)

    def ObjectIdToObject(self, ident):  # noqa: N802
        return next(o for o in [*self.Blocks.items, *self.placed] if o.ObjectID == ident)

    def StartUndoMark(self):  # noqa: N802
        self.groups += 1

    def EndUndoMark(self):  # noqa: N802
        pass


@pytest.fixture
def use(monkeypatch):
    async def now(fn):
        return fn()

    def give(doc):
        for module in (layers, modify, materials, dimensions, standards, draw, draw_extra, drafting):
            monkeypatch.setattr(module, "run", now)
            monkeypatch.setattr(module, "get_doc", lambda: doc)
            monkeypatch.setattr(module, "require_idle", lambda d: None, raising=False)
        for module in (draw, draw_extra, drafting):
            monkeypatch.setattr(module, "get_space", lambda d, space: d.ModelSpace)
        monkeypatch.setattr(modify, "resolve_handle", lambda d, h: d.HandleToObject(h))
        monkeypatch.setattr(layers, "layer_state_list", lambda: {"layer_states": []})
        return doc

    return give


def call(coro):
    said = asyncio.run(coro)
    assert not said.startswith("Error"), said
    return json.loads(said)


def refused(coro):
    said = asyncio.run(coro)
    assert said.startswith("Error:"), said
    return said


def names(doc):
    return [layer.Name for layer in doc.Layers.items]


# ---- #379: a layer's name is that layer, never a wildcard -------------------------


@pytest.mark.parametrize(("name", "other"), [("M.DUCT", "M-DUCT"), ("L#", "L1"), ("X@", "XY"), ("~TEMP", "WALLS")])
def test_deleting_a_layer_erases_only_what_is_on_it(use, name, other):
    doc = use(Doc(name, other))
    mine, theirs = doc.place(name), doc.place(other)
    result = call(layers.autocad_delete_layer(name=name.lower(), delete_contents=True, confirm=True))
    assert doc.erased == [mine.Handle] and doc.placed == [theirs]
    assert result["deleted"] is True and result["entities_deleted"] == 1 and names(doc) == ["0", other]


def test_the_counts_of_a_layer_list_are_of_that_layer_alone(use):
    doc = use(Doc("M.DUCT", "M-DUCT"))
    doc.place("M.DUCT"), doc.place("M-DUCT"), doc.place("M-DUCT")
    listed = call(layers.autocad_list_layers(include_entity_counts=True))["layers"]
    assert {row["name"]: row["entity_count"] for row in listed} == {"0": 0, "M.DUCT": 1, "M-DUCT": 2}


# ---- #379: what stops AutoCAD is found before anything is erased -------------------


def test_a_layer_used_inside_a_block_is_refused_before_anything_is_erased(use):
    doc = use(Doc("M-DUCT"))
    doc.place("M-DUCT"), doc.define("VALVE", "0", "M-DUCT")
    said = refused(layers.autocad_delete_layer(name="M-DUCT", delete_contents=True, confirm=True))
    assert "VALVE" in said and "autocad_merge_layers" in said and said.endswith("Nothing was changed.")
    assert doc.erased == [] and doc.groups == 0 and "M-DUCT" in names(doc)


def test_the_preview_says_it_cannot_go(use):
    doc = use(Doc("M-DUCT"))
    doc.place("M-DUCT"), doc.define("VALVE", "M-DUCT")
    result = call(layers.autocad_delete_layer(name="M-DUCT"))
    assert result["would_delete_entities"] == 1 and "VALVE" in result["cannot_delete"]
    assert "confirm=true" not in result["next_step"]


def test_an_attribute_goes_with_its_own_block_but_not_with_one_on_another_layer(use):
    doc = use(Doc("G-TTLB"))
    doc.place("G-TTLB", "block", attributes=["G-TTLB"])
    other = doc.place("0", "block", attributes=["G-TTLB"])
    said = refused(layers.autocad_delete_layer(name="G-TTLB", delete_contents=True, confirm=True))
    assert "attributes" in said and doc.erased == []
    doc.placed.remove(other)
    assert call(layers.autocad_delete_layer(name="G-TTLB", delete_contents=True, confirm=True))["deleted"] is True


def test_a_locked_layer_is_refused_with_its_reason(use):
    doc = use(Doc("M-DUCT"))
    doc.place("M-DUCT")
    doc.Layers.Item("M-DUCT").Lock = True
    said = refused(layers.autocad_delete_layer(name="M-DUCT", delete_contents=True, confirm=True))
    assert "locked" in said and "autocad_set_layer_state" in said and doc.erased == [] and doc.groups == 0


class Dimension(Part):
    """Its lines are in a hidden *D block, which stays when it is erased and follows it to another layer (live, 2026-12-26)."""

    def __setattr__(self, name, value):
        super().__setattr__(name, value)
        if name == "Layer":
            for drawn in self.lines.parts:
                drawn.__dict__["Layer"] = value


def dimension(doc, layer, block, inside=None):
    doc.define(block, layer)
    lines = doc.Blocks.items[-1]
    lines.Delete = lambda: pytest.fail("a hidden block of a dimension is never deleted")
    part = Dimension(doc, doc.handle(), layer, "def-*Model_Space", "line")
    part.__dict__.update(ObjectName="AcDbAlignedDimension", lines=lines)
    (doc.placed if inside is None else inside).append(part)
    return part


def test_a_layer_goes_with_the_dimensions_that_were_on_it(use):
    """AutoCAD keeps *D1 after its dimension is erased, and refused the layer for it (live check CJ14, 2026-12-26)."""
    doc = use(Doc("M-DIMS", "M-DUCT"))
    dimension(doc, "M-DIMS", "*D1")
    other = dimension(doc, "M-DUCT", "*D2")
    assert call(layers.autocad_delete_layer(name="M-DIMS", delete_contents=True, confirm=True))["deleted"] is True
    assert "M-DIMS" not in names(doc) and doc.placed == [other] and other.lines.parts[0].Layer == "M-DUCT"


def test_a_dimension_inside_an_array_keeps_its_lines_and_the_layer_stays(use):
    """An array's own hidden block: its dimension lives, so nothing of it may go."""
    doc = use(Doc("M-DIMS"))
    doc.place("M-DIMS"), doc.define("*U1")
    living = dimension(doc, "M-DIMS", "*D1", inside=doc.Blocks.items[-1].parts)
    assert "is still there" in refused(layers.autocad_delete_layer(name="M-DIMS", delete_contents=True, confirm=True))
    assert "M-DIMS" in names(doc) and living.Layer == "M-DIMS" and living.lines.parts[0].Layer == "M-DIMS"


def test_a_dimension_that_will_not_go_is_back_on_its_layer(use, monkeypatch):
    doc = use(Doc("M-DIMS"))
    part = dimension(doc, "M-DIMS", "*D1")
    monkeypatch.setattr(Dimension, "Delete", lambda self: _no(self, None), raising=False)
    assert "would not go" in refused(layers.autocad_delete_layer(name="M-DIMS", delete_contents=True, confirm=True))
    assert part.Layer == "M-DIMS"


@pytest.mark.parametrize("name", ["M-DUCT", "0"])
def test_the_current_layer_and_layer_0_keep_their_objects(use, name):
    doc = use(Doc("M-DUCT"))
    doc.place(name)
    doc.ActiveLayer = doc.Layers.Item("M-DUCT")
    refused(layers.autocad_delete_layer(name=name, delete_contents=True, confirm=True))
    assert doc.erased == [] and doc.groups == 0 and name in names(doc)


def test_an_xrefs_layer_is_refused(use):
    doc = use(Doc("SITE|WALL"))
    assert "xref" in refused(layers.autocad_delete_layer(name="SITE|WALL", delete_contents=True, confirm=True))
    assert doc.groups == 0


def test_the_plug_ins_read_finds_the_uses_too(use, monkeypatch):
    doc = use(Doc("M.DUCT"))
    doc.place("M.DUCT"), doc.define("VALVE", "M.DUCT")
    asked = []

    def read(operation, args):
        asked.append((operation, args))
        return {"items": [[p.Handle, p.Layer, "drawing" if p in doc.placed else "blocks"] for p in doc.every_part()],
                "unsure": False}

    monkeypatch.setattr(layer_states, "faster_read", read)
    assert "VALVE" in refused(layers.autocad_delete_layer(name="M.DUCT", delete_contents=True, confirm=True))
    assert asked[0][1]["filters"] == [[[8, "M`.DUCT"]]] and doc.erased == []


def test_the_parts_of_a_star_block_do_not_stop_it_and_autocads_answer_is_told(use):
    # A dimension's or an array's own definition may go with it: AutoCAD decides, and what is gone is said.
    doc = use(Doc("M-DUCT"))
    doc.place("M-DUCT"), doc.place("M-DUCT"), doc.define("*U7", "M-DUCT")
    said = refused(layers.autocad_delete_layer(name="M-DUCT", delete_contents=True, confirm=True))
    assert len(doc.erased) == 2 and "2 object(s) that were on it are erased" in said
    assert "still there" in said and "referenced" in said and "Ctrl+Z" not in said and "Nothing was changed" not in said


def test_an_object_that_would_not_go_is_counted_and_named(use):
    doc = use(Doc("M-DUCT"))
    doc.place("M-DUCT")
    stuck = doc.place("M-DUCT")
    stuck.__dict__["stuck"] = True
    said = refused(layers.autocad_delete_layer(name="M-DUCT", delete_contents=True, confirm=True))
    assert f"1 of the 2 object(s) on it would not go: {stuck.Handle} (" in said and "On locked layer" in said
    assert "1 object(s) that were on it are erased" in said and "still there" in said
    # The gate's first line over it is never "nothing was changed", counted or not.
    for counted, can in (({"added": 0, "modified": 0, "erased": 1}, True), (None, False)):
        first = line(Facts(said, ok=False, outcome="failed", counted=counted, can_count=can, wrote=True))
        assert first.startswith("OUTCOME UNKNOWN") and "nothing was changed" not in first


def test_an_empty_layer_autocad_keeps_changes_nothing_and_says_why(use):
    doc = use(Doc("M-DUCT", "G-VPRT"))
    doc.define("VALVE", "M-DUCT")
    doc.held.add("G-VPRT")
    assert "VALVE" in refused(layers.autocad_delete_layer(name="M-DUCT", confirm=True))
    said = refused(layers.autocad_delete_layer(name="G-VPRT", confirm=True))
    assert "Something still uses it" in said and said.endswith("Nothing was changed.")


# ---- #387: the tools that take wildcards on purpose -------------------------------


def test_the_layer_that_exists_is_that_layer_and_a_pattern_is_a_pattern():
    doc = Doc("M.DUCT", "M-DUCT", "M-PIPE")
    assert _shared.layer_pattern(doc, " m.duct ") == "M`.DUCT"
    assert _shared.layer_pattern(doc, "M.PIPE") == "M.PIPE"  # no such layer: '.' is the wildcard it always was
    assert _shared.layer_pattern(doc, "M-*") == "M-*" and _shared.layer_pattern(doc, "M-DUCT") == "M-DUCT"


def test_material_and_centre_marks_and_attributes_take_only_that_layer(use, monkeypatch):
    doc = use(Doc("M.DUCT", "M-DUCT"))
    mine, theirs = doc.place("M.DUCT", "circle"), doc.place("M-DUCT", "circle")
    marks = call(dimensions.autocad_add_centre_marks(layer_filter="M.DUCT", dry_run=True))
    assert [c["handle"] for c in marks["circles"]] == [mine.Handle]
    monkeypatch.setattr(materials, "material_names", lambda d: ["Steel"])
    call(materials.autocad_apply_material(material="Steel", layer_filter="M.DUCT", solids_only=False))
    assert mine.Material == "Steel" and not hasattr(theirs, "Material")
    call(standards.autocad_extract_attributes(layer="M.DUCT"))
    assert doc.filters[-1][8] == "M`.DUCT"


# ---- #380: autocad_create_layer ----------------------------------------------------


def test_current_is_read_from_the_drawing(use):
    doc = use(Doc("M-DUCT"))
    doc.ActiveLayer = doc.Layers.Item("M-DUCT")
    assert call(layers.autocad_create_layer(name="M-DUCT", color="red"))["current"] is True
    assert call(layers.autocad_create_layer(name="M-PIPE", color="red"))["current"] is False


@pytest.mark.parametrize("wrong", [{"linetype": "HIDEN"}, {"lineweight": 27}])
def test_a_wrong_linetype_or_lineweight_makes_no_layer(use, wrong):
    doc = use(Doc())
    said = refused(layers.autocad_create_layer(name="M-NEW", color="red", **wrong))
    assert str(next(iter(wrong.values()))) in said and names(doc) == ["0"]


def test_a_value_refused_late_takes_the_new_layer_back(use, monkeypatch):
    doc = use(Doc("M-DUCT"))
    monkeypatch.setattr(LayerRow, "Lineweight", property(lambda s: -3, _no), raising=False)
    real = LayerRow.__setattr__
    monkeypatch.setattr(LayerRow, "__setattr__", lambda s, n, v: _no(s, v) if n == "Lineweight" else real(s, n, v))
    said = refused(layers.autocad_create_layer(name="M-NEW", color="red", lineweight=25))
    assert "the lineweight 25" in said and "Invalid input" in said and said.endswith("Nothing was changed.")
    assert names(doc) == ["0", "M-DUCT"]
    assert "Nothing was changed" in refused(layers.autocad_create_layer(name="M-DUCT", color="red", lineweight=25))
    assert doc.Layers.Item("M-DUCT").Color == 7


def _no(_self, _value):
    raise PropertyRefused("AcDbLayerTableRecord", "Lineweight", "Invalid input")


def test_what_cannot_be_taken_back_is_outcome_unknown(use, monkeypatch):
    use(Doc())
    real = LayerRow.__setattr__
    monkeypatch.setattr(LayerRow, "__setattr__", lambda s, n, v: _no(s, v) if n == "Lineweight" else real(s, n, v))
    monkeypatch.setattr(LayerRow, "Delete", lambda s: _no(s, None))
    said = refused(layers.autocad_create_layer(name="M-NEW", lineweight=25))
    assert "Outcome unknown" in said and "in the drawing" in said and "Nothing was changed" not in said


# ---- #381: autocad_modify_entity ---------------------------------------------------


def test_a_locked_layer_is_the_reason_given_not_a_missing_property(use):
    doc = use(Doc("M-LOCK"))
    free, held = doc.place("0"), doc.place("M-LOCK")
    doc.Layers.Item("M-LOCK").Lock = True
    result = call(modify.autocad_modify_entity(handles=[free.Handle, held.Handle], color="red"))
    assert result["handles"] == [free.Handle] and "skipped" not in result
    [row] = result["failed"]
    assert (row["handle"], row["property"]) == (held.Handle, "color") and "locked layer 'M-LOCK'" in row["reason"]
    assert "layer_lock_override" in result["hint"]


def test_all_on_a_locked_layer_is_every_part_failed(use):
    doc = use(Doc("M-LOCK"))
    held = doc.place("M-LOCK")
    doc.Layers.Item("M-LOCK").Lock = True
    said = asyncio.run(modify.autocad_modify_entity(handles=[held.Handle], color="red"))
    none = {"added": 0, "modified": 0, "erased": 0}
    assert line(Facts(said, ok=True, outcome="done", counted=none, wrote=True)).endswith("see 'failed' below.")


def test_a_property_the_object_does_not_have_is_still_skipped(use):
    doc = use(Doc())
    result = call(modify.autocad_modify_entity(handles=[doc.place("0").Handle], radius=5))
    assert result["skipped"][0]["property"] == "radius" and "failed" not in result


def test_another_refusal_does_not_blame_the_layer(use):
    doc = use(Doc())
    odd = doc.place("0")
    odd.__dict__["stuck"] = True
    result = call(modify.autocad_modify_entity(handles=[odd.Handle], color="red"))
    assert "locked layer '" not in result["failed"][0]["reason"] and "hint" not in result


def test_a_wrong_linetype_leaves_no_new_layer_and_a_made_layer_is_listed(use):
    doc = use(Doc())
    part = doc.place("0")
    refused(modify.autocad_modify_entity(handles=[part.Handle], layer="M-NEW", linetype="HIDEN"))
    assert names(doc) == ["0"]
    result = call(modify.autocad_modify_entity(handles=[part.Handle], layer="M-NEW"))
    assert {"layer": "M-NEW", "property": "layer", "from": "not there", "to": "created"} in result["before_after"]


# ---- #382: autocad_mirror_entities -------------------------------------------------


def test_an_original_that_would_not_go_is_said(use):
    doc = use(Doc("M-LOCK"))
    free, held = doc.place("0"), doc.place("M-LOCK")
    doc.Layers.Item("M-LOCK").Lock = True
    both = {"handles": [free.Handle, held.Handle], "axis_point1": [0, 0], "axis_point2": [0, 1]}
    result = call(modify.autocad_mirror_entities(**both, delete_original=True))
    assert result["mirrored"] == 2 and result["originals_deleted"] is False
    assert result["originals_kept"] == [held.Handle] and "original would not go" in result["failed"][0]["reason"]


def test_all_originals_gone_is_true_and_none_asked_is_false(use):
    doc = use(Doc())
    axis = {"axis_point1": [0, 0], "axis_point2": [0, 1]}
    gone = call(modify.autocad_mirror_entities(handles=[doc.place("0").Handle], **axis, delete_original=True))
    kept = call(modify.autocad_mirror_entities(handles=[doc.place("0").Handle], **axis))
    assert gone["originals_deleted"] is True and "originals_kept" not in gone
    assert kept["originals_deleted"] is False and "originals_kept" not in kept


# ---- #383, #384: sheets ------------------------------------------------------------


def test_a_sheet_named_twice_gets_its_first_page_back(sheet):  # noqa: F811
    doc, _ = sheet
    first, second = doc.Layouts.items[1:3]
    before = page_of(first)
    second.refuse_style = "a1.ctb"
    said = refused(sheets.autocad_page_setup(layouts=["S-01", "S-01", "S-02"], paper_size="A3", plot_area="extents",
                                             plot_style_table="a1.ctb"))
    assert "put back as it was" in said and page_of(first) == before


class LayerItem:
    def __init__(self, name, locked):
        self.Name, self.Lock = name, locked


def _old_title_block(doc, locked, goes=True):
    old = Reference("2F", "TTLB-A1", [])
    old.Layer = "G-TTLB"
    block = doc.Layouts.items[1].Block
    block.items.append(old)
    doc.Layers = Table([LayerItem("0", False), LayerItem("G-TTLB", locked)])

    def delete():
        if locked or not goes:
            raise RuntimeError("On locked layer")
        block.items.remove(old)

    old.Delete = delete
    return block


def test_an_old_title_block_on_a_locked_layer_refuses_before_anything(drawing):  # noqa: F811
    doc, _ = drawing
    block = _old_title_block(doc, locked=True)
    said = refused(sheets.autocad_place_title_block(block="TTLB-A1", layouts=["Layout1"], replace_existing=True))
    assert "'G-TTLB'" in said and "Layout1" in said and said.endswith("Nothing was changed.")
    assert len(block.items) == 1 and doc.undo_marks == 0


def test_an_old_title_block_that_would_not_go_is_named(drawing):  # noqa: F811
    doc, _ = drawing
    _old_title_block(doc, locked=False, goes=False)
    result = call(sheets.autocad_place_title_block(block="TTLB-A1", layouts=["Layout1"], replace_existing=True))
    row = result["placed"][0]
    assert row["replaced"] == 0 and row["not_replaced"][0]["handle"] == "2F"
    assert "Layout1 (2F)" in result["warning"]


def test_an_old_title_block_that_goes_is_replaced_as_before(drawing):  # noqa: F811
    doc, _ = drawing
    block = _old_title_block(doc, locked=False)
    result = call(sheets.autocad_place_title_block(block="TTLB-A1", layouts=["Layout1"], replace_existing=True))
    assert result["placed"][0]["replaced"] == 1 and "warning" not in result and len(block.items) == 1


def test_a_sheet_named_twice_gets_one_title_block(drawing):  # noqa: F811
    doc, _ = drawing
    result = call(sheets.autocad_place_title_block(block="TTLB-A1", layouts=["Layout1", "layout1"]))
    assert result["count"] == 1 and len(doc.Layouts.items[1].Block.items) == 1
    assert result["named_twice"] == ["Layout1"] and "one title block each: Layout1" in result["warning"]
    once = call(sheets.autocad_place_title_block(block="TTLB-A1", layouts=["Layout1"]))
    assert "named_twice" not in once and "warning" not in once


# ---- #402: no half-made object -----------------------------------------------------

_DRAWN_WITH_A_LINETYPE = {
    "line": lambda **k: draw.autocad_draw_line(start=[0, 0], end=[5, 0], **k),
    "polyline": lambda **k: draw.autocad_draw_polyline(points=[[0, 0], [5, 0]], **k),
    "rectangle": lambda **k: draw.autocad_draw_rectangle(corner1=[0, 0], corner2=[5, 5], **k),
    "circle": lambda **k: draw.autocad_draw_circle(center=[0, 0], radius=5, **k),
    "arc": lambda **k: draw.autocad_draw_arc(center=[0, 0], radius=5, start_angle=0, end_angle=90, **k),
    "spline": lambda **k: drafting.autocad_draw_spline(points=[[0, 0], [5, 5], [9, 0]], **k),
    "xline": lambda **k: draw_extra.autocad_add_construction_line(base=[0, 0], angle=90, **k),
}


@pytest.mark.parametrize("tool", _DRAWN_WITH_A_LINETYPE.values(), ids=_DRAWN_WITH_A_LINETYPE.keys())
@pytest.mark.parametrize("wrong", [{"linetype": "HIDEN"}, {"layer": "A/B"}])
def test_a_wrong_linetype_or_layer_name_draws_nothing(use, tool, wrong):
    doc = use(Doc())
    said = refused(tool(**wrong))
    assert next(iter(wrong.values())) in said and doc.placed == []
    assert said.endswith("Nothing was changed.") or "layer" in wrong
    call(tool(linetype="HIDDEN", layer="M-NEW"))
    assert [(p.Linetype, p.Layer) for p in doc.placed] == [("HIDDEN", "M-NEW")]


def test_an_object_that_refuses_its_colour_is_said_to_be_there(use):
    doc = use(Doc())
    doc.refuse_new = True
    said = refused(draw.autocad_draw_line(start=[0, 0], end=[5, 0], color="red"))
    assert f"object {doc.placed[0].Handle} is in the drawing" in said and "the colour 1" in said
    assert "On locked layer" in said and "Do not draw it again" in said and "Nothing was changed" not in said
    first = line(Facts(said, ok=False, outcome="failed", counted={"added": 1, "modified": 0, "erased": 0}, wrote=True))
    assert first.startswith("OUTCOME UNKNOWN") and "nothing was changed" not in first


def test_every_drawing_tool_checks_the_names_before_it_draws():
    late = []
    for path in (SRC / "tools").glob("*.py"):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for function in tree.body:
            calls = [node for node in ast.walk(function) if isinstance(node, ast.Call)]
            named = {name: [c for c in calls if getattr(c.func, "id", "") == name]
                     for name in ("apply_properties", "ready_properties", "ensure_layer", "_check_layer")}  # fmt: skip
            for call_ in named["apply_properties"]:
                linetype = not isinstance(call_.args[4], ast.Constant)
                before = [c for c in named["ready_properties"] if c.lineno < call_.lineno and len(c.args) >= 2 + linetype]
                if not linetype:
                    before += [c for c in named["ensure_layer"] + named["_check_layer"] if c.lineno < call_.lineno]
                if not before and function.name != "_place":  # labels: its callers check
                    late.append(f"{path.name}:{call_.lineno}")
    assert not late, f"call ready_properties (acad/tables.py) before the first Add...: {late}"


# ---- #402: layers ------------------------------------------------------------------


def test_a_loaded_linetype_goes_out_again_with_the_layer(use):
    doc = use(Doc("M-DUCT"))
    doc.Layers.Item("M-DUCT").refuses.add("Linetype")
    said = refused(layers.autocad_create_layer(name="M-DUCT", linetype="PHANTOM"))
    assert said.endswith("Nothing was changed.") and [t.Name for t in doc.Linetypes.items] == ["Continuous", "HIDDEN"]
    doc.linetype_stays = True
    said = refused(layers.autocad_create_layer(name="M-DUCT", linetype="PHANTOM"))
    assert "Outcome unknown" in said and "'PHANTOM' was loaded" in said and "Nothing was changed" not in said


def test_a_layer_state_refused_has_its_own_reason_and_the_rest_are_done(use):
    doc = use(Doc("M-DUCT", "M-PIPE"))
    doc.Layers.Item("M-DUCT").refuses.add("Lock")
    result = call(layers.autocad_set_layer_state(name="M-*", locked=True, plottable=False))
    assert result["changed"] == ["M-DUCT", "M-PIPE"] and len(result["before_after"]) == 3
    [row] = result["failed"]
    assert (row["name"], row["property"]) == ("M-DUCT", "locked") and "Invalid input" in row["reason"]
    assert "current layer" not in row["reason"] and "hint" not in result


def test_only_the_current_layer_is_called_the_current_layer(use):
    doc = use(Doc("M-DUCT", "M-PIPE"))
    doc.ActiveLayer = doc.Layers.Item("M-DUCT")
    result = call(layers.autocad_set_layer_state(name="M-*", frozen=True))
    assert result["changed"] == ["M-PIPE"] and "it is the current layer" in result["failed"][0]["reason"]
    assert "'M-DUCT' is the current layer" in result["hint"]


def test_the_current_layer_that_will_not_go_off_has_autocads_words_only(use):
    doc = use(Doc("M-DUCT"))
    doc.ActiveLayer = doc.Layers.Item("M-DUCT")
    doc.ActiveLayer.refuses.add("LayerOn")
    result = call(layers.autocad_set_layer_state(name="M-DUCT", on=False))
    assert "Invalid input" in result["failed"][0]["reason"] and "hint" not in result  # AutoCAD may well turn it off


def test_past_the_limit_nothing_is_erased_on_a_guess(use, monkeypatch):
    monkeypatch.setattr(layers, "MOST_USES_LOOKED", 3)
    doc = use(Doc("M-DUCT"))
    doc.place("M-DUCT"), doc.define("*D1", *["M-DUCT"] * 3)
    assert call(layers.autocad_delete_layer(name="M-DUCT"))["would_delete_entities"] == 1
    doc.define("*D2", "M-DUCT", "M-DUCT")
    assert "2 of them" in call(layers.autocad_delete_layer(name="M-DUCT"))["cannot_delete"]
    said = refused(layers.autocad_delete_layer(name="M-DUCT", delete_contents=True, confirm=True))
    assert "on a guess" in said and "autocad_delete_entities" in said and said.endswith("Nothing was changed.")
    assert doc.erased == [] and doc.groups == 0


def test_a_use_whose_block_cannot_be_told_erases_nothing(use, monkeypatch):
    doc = use(Doc("M-DUCT"))
    doc.place("M-DUCT"), doc.define("VALVE", "M-DUCT")
    monkeypatch.setattr(doc, "ObjectIdToObject", lambda ident: _no(None, None))
    assert "could not tell for 1 of them" in refused(
        layers.autocad_delete_layer(name="M-DUCT", delete_contents=True, confirm=True))
    assert doc.erased == []


# ---- over all the tool files: the two mistakes cannot come back ---------------------

# Where a selection takes a layer, a block or a sheet by name: the position and the name of each argument.
_FILTERS = {
    "select_filtered": ((2, "layer"), (3, "block_name"), (6, "space")),
    "filter_pairs": ((1, "layer"), (2, "block_name"), (4, "space")),
    "build_filter": ((1, "layer"), (2, "block_name"), (4, "space")),
    "_pairs": ((1, "layer"),),
    "plugin_placed_blocks": ((0, "block_name"), (1, "layer")),
    "plugin_attribute_blocks": ((1, "layer"),),
}
_PLAIN = {"literal_pattern", "layer_pattern", "escape_wildcards", "_plain_name", "block_pattern"}
# The tools that hand the modeller's words on as they are, because a wildcard is offered there.
# Add one only with that reason; an entry whose tool now uses layer_pattern may simply go.
_WILDCARD_WANTED = {
    ("tools/_erase_rule.py", "_select"): "the caller gives literal_pattern for a layer that exists",
    ("tools/_placed_blocks.py", "plugin_placed_blocks"): "passes on what its caller gives",
    ("tools/text_tools.py", "plugin_attribute_blocks"): "passes on what its caller gives",
    ("tools/layer_states.py", "_pairs"): "passes on what its caller gives",
}


def _is_plain(node, assigned):
    """The value is None, fixed text, or a name made plain by one of the escapers."""
    if node is None or isinstance(node, ast.Constant):
        return True
    if isinstance(node, ast.JoinedStr):
        return all(_is_plain(part.value, assigned) for part in node.values if isinstance(part, ast.FormattedValue))
    if isinstance(node, ast.IfExp):
        return _is_plain(node.body, assigned) and _is_plain(node.orelse, assigned)
    if isinstance(node, ast.Call):
        return getattr(node.func, "id", getattr(node.func, "attr", "")) in _PLAIN
    if isinstance(node, ast.Name):
        return bool(assigned.get(node.id)) and all(_is_plain(value, {}) for value in assigned[node.id])
    return False


def _raw_names(path, text):
    """(file, function, line) of each filter that is given a name as a pattern."""
    where = path.relative_to(SRC).as_posix()
    tree = ast.parse(text)
    functions = [node for node in ast.walk(tree) if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))]
    found = set()
    for node in ast.walk(tree):
        values = []
        if isinstance(node, ast.Call) and (spots := _FILTERS.get(getattr(node.func, "id", getattr(node.func, "attr", "")))):
            for position, name in spots:
                given = next((k.value for k in node.keywords if k.arg == name), None)
                if given is None and any(isinstance(arg, ast.Starred) for arg in node.args):
                    given = node.args[0]
                values.append(given or (node.args[position] if len(node.args) > position else None))
        elif isinstance(node, (ast.List, ast.Tuple)) and len(node.elts) == 2:
            code, value = node.elts  # a [code, value] pair of a filter written out: 8 a layer, 410 a sheet
            if isinstance(code, ast.Constant) and code.value in (8, 410) and not isinstance(value, ast.Constant):
                values.append(value)
        inside = [f for f in functions if f.lineno <= node.lineno <= f.end_lineno] if values else []
        assigned: dict[str, list] = {}
        for function in inside:
            for made in ast.walk(function):
                if isinstance(made, ast.Assign) and isinstance(made.targets[0], ast.Name):
                    assigned.setdefault(made.targets[0].id, []).append(made.value)
        if any(not _is_plain(value, assigned) for value in values):
            found.add((where, inside[-1].name if inside else "", node.lineno))
    return found


def test_the_look_for_raw_names_sees_the_old_mistake():
    path = SRC / "tools" / "layers.py"
    old = "def f(doc, target):\n    return select_filtered(doc, None, target, None, None, name='X')\n"
    new = "def f(doc, target):\n    on = literal_pattern(target)\n    return select_filtered(doc, layer=on)\n"
    assert _raw_names(path, old) and not _raw_names(path, new)
    assert _raw_names(path, old.replace("select_filtered", "selection.select_filtered"))
    assert _raw_names(path, "def f(name):\n    return select_filtered(doc, 'insert', block_name=name)\n")
    assert _raw_names(path, "x = [[8, layer]]") and not _raw_names(path, "x = [[8, literal_pattern(layer)], [410, 'Model']]")


def test_no_tool_gives_a_name_to_a_filter_as_a_wildcard_unasked():
    raw = set()
    for path in [*(SRC / "tools").glob("*.py")]:
        raw |= {row for row in _raw_names(path, path.read_text(encoding="utf-8"))
                if (row[0], row[1]) not in _WILDCARD_WANTED and (row[0], None) not in _WILDCARD_WANTED}
    assert not raw, f"use literal_pattern for one layer, _shared.layer_pattern where wildcards are offered: {sorted(raw)}"


# D-162 point 5: the one undo instruction is the gate's first line. These texts are not beside it.
_UNDO_WORDS_WANTED = {
    ("tools/activity.py", "autocad_undo_last"): "the undo tool itself, refusing: what the modeller can do instead",
    ("tools/activity.py", "work"): "the same",
    ("tools/activity.py", "undo"): "the same: AutoCAD was in a command, so no UNDO was sent",
    ("tools/activity.py", "_refuse_when_not_safe"): "the same, said before the job and again just before the UNDO",
    ("tools/sheet_set.py", "autocad_sheet_set"): "a whole set that is DONE; no undo instruction stands above it",
    ("tools/sheet_set.py", "work"): "the same",
    ("tools/xrefs.py", "work"): "a preview: nothing was changed yet",
    ("tools/model_viewports.py", "work"): "it says that Ctrl+Z does NOT take a split of the screen back, and what does (AQ16)",
}
_UNDO_ADVICE = re.compile(r"ctrl\s*\+\s*z|\bundo\s*(>|back\b|once\b)", re.IGNORECASE)


def _undo_advice(path, text):
    """(file, function, words) of each text a tool can answer with that says how to undo.

    Left out: docstrings and Field descriptions, which are read before the job, not after it.
    """
    tree = ast.parse(text)
    skip = {id(node.value) for node in ast.walk(tree) if isinstance(node, ast.Expr)}
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and getattr(node.func, "id", "") == "Field":
            skip |= {id(part) for part in ast.walk(node)}
    functions = [node for node in ast.walk(tree) if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))]
    found = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and isinstance(node.value, str) and id(node) not in skip and _UNDO_ADVICE.search(node.value):
            inside = [f for f in functions if f.lineno <= node.lineno <= f.end_lineno]
            found.add((path.relative_to(SRC).as_posix(), inside[-1].name if inside else "", node.value[:80]))
    return found


def test_the_look_for_undo_words_sees_the_old_mistake():
    path = SRC / "tools" / "lighting.py"
    assert _undo_advice(path, 'def f():\n    raise E(f"Outcome unknown: {x}. Ctrl+Z once takes it back.")\n')
    assert not _undo_advice(path, 'def f():\n    """One Ctrl+Z."""\n    return "One undo step was put down."\n')


def test_no_answer_gives_undo_advice_beside_the_gates():
    said = set()
    for folder in ("tools", "acad"):
        for path in (SRC / folder).glob("*.py"):
            said |= {row for row in _undo_advice(path, path.read_text(encoding="utf-8")) if row[:2] not in _UNDO_WORDS_WANTED}
    assert not said, sorted(said)
