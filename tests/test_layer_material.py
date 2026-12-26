"""A layer's material set and read (#323), and a refused apply_material that says the way out (#322). No AutoCAD."""

from __future__ import annotations

import asyncio
import json

import pytest

from autocad_mcp.tools import layers, materials


class Named:
    def __init__(self, name):
        self.Name = name


class Table(list):
    @property
    def Count(self):  # noqa: N802 - COM's names from here on
        return len(self)

    def Item(self, key):  # noqa: N802
        if isinstance(key, int):
            return self[key]
        return next(item for item in self if item.Name.lower() == str(key).lower())

    def Add(self, name):  # noqa: N802
        self.append(Layer(name))
        return self[-1]


class Layer:
    refuses = False

    def __init__(self, name, material="Global"):
        self.__dict__.update(
            Name=name, Color=7, Linetype="Continuous", Lineweight=-3, LayerOn=True, Freeze=False,
            Lock=False, Plottable=True, Material=material,
        )  # fmt: skip

    def __setattr__(self, name, value):
        if name == "Material" and self.refuses:
            raise RuntimeError("no")
        self.__dict__[name] = value


class Solid:
    def __init__(self, handle, cls="AcDb3dSolid"):
        self.Handle, self.ObjectName, self.Material = handle, cls, "ByLayer"


class Doc:
    def __init__(self):
        self.Layers = Table([Layer("0"), Layer("M-EQUIP")])
        self.ActiveLayer = self.Layers[0]
        self.Materials = Table([Named("ByBlock"), Named("ByLayer"), Named("Global"), Named("Painted Metal")])
        self.groups = 0

    def StartUndoMark(self):  # noqa: N802
        self.groups += 1

    def EndUndoMark(self):  # noqa: N802
        pass


@pytest.fixture
def doc(monkeypatch):
    fake = Doc()

    async def now(fn):
        return fn()

    for module in (layers, materials):
        monkeypatch.setattr(module, "run", now)
        monkeypatch.setattr(module, "get_doc", lambda: fake)
    monkeypatch.setattr(materials, "require_idle", lambda d: None)
    monkeypatch.setattr(layers, "layer_state_list", lambda: {"layer_states": []})
    return fake


def text_of(coro):
    return asyncio.run(coro)


# ---- #323: a layer's material ---------------------------------------------------


def test_a_layer_gets_a_material_in_one_undo_step(doc):
    result = json.loads(text_of(layers.autocad_create_layer(name="M-EQUIP", material="painted metal")))
    assert doc.Layers[1].Material == "Painted Metal" and doc.groups == 1
    assert result["material"] == "Painted Metal" and result["created"] is False
    assert result["before_after"] == [
        {"layer": "M-EQUIP", "property": "material", "from": "Global", "to": "Painted Metal"}
    ]


def test_the_same_material_again_writes_nothing(doc):
    doc.Layers[1].Material = "Painted Metal"
    result = json.loads(text_of(layers.autocad_create_layer(name="M-EQUIP", material="Painted Metal")))
    assert result["before_after"] == [] and result["material"] == "Painted Metal" and doc.groups == 0


def test_a_material_that_is_not_there_makes_no_layer(doc):
    said = text_of(layers.autocad_create_layer(name="M-NEW", material="Gold"))
    assert said.startswith("Error:") and "Gold" in said and "Painted Metal" in said and "autocad_create_material" in said
    assert len(doc.Layers) == 2 and doc.groups == 0


@pytest.mark.parametrize("name", ["ByLayer", "byblock", " "])
def test_a_layer_cannot_be_bylayer(doc, name):
    said = text_of(layers.autocad_create_layer(name="M-EQUIP", material=name))
    assert said.startswith("Error:") and "Global" in said and doc.groups == 0


def test_a_material_autocad_refuses_is_said(doc):
    doc.Layers[1].__dict__["refuses"] = True
    said = text_of(layers.autocad_create_layer(name="M-EQUIP", material="Painted Metal"))
    assert said.startswith("Error:") and "Painted Metal" in said and "M-EQUIP" in said


def test_no_material_asked_reads_none_first(doc):
    del doc.Layers[1].__dict__["Material"]  # a layer that will not say its material
    result = json.loads(text_of(layers.autocad_create_layer(name="M-EQUIP", color="red")))
    assert result["before_after"] == [{"layer": "M-EQUIP", "property": "color", "from": 7, "to": 1}]


def test_list_layers_shows_the_material(doc):
    doc.Layers[1].Material = "Painted Metal"
    listed = json.loads(text_of(layers.autocad_list_layers()))["layers"]
    assert {row["name"]: row["material"] for row in listed} == {"0": "Global", "M-EQUIP": "Painted Metal"}


# ---- #322: the refusal says what to do ------------------------------------------


def test_all_skipped_names_the_objects_and_solids_only(doc, monkeypatch):
    found = [Solid("1", "AcDbBlockReference"), Solid("2", "AcDbBlockReference"), Solid("3", "AcDbLine")]
    monkeypatch.setattr(materials, "select_filtered", lambda d, **k: found)
    said = text_of(materials.autocad_apply_material(material="Painted Metal", layer_filter="M-EQUIP"))
    assert said.startswith("Error: 'Painted Metal' was applied to nothing. 3 object(s) were not 3D solids")
    assert "2 block" in said and "1 line" in said and "solids_only=false" in said
    assert "autocad_create_layer" in said  # what a part inside a block may follow instead


def test_some_skipped_keeps_its_note_and_counts_the_types(doc, monkeypatch):
    found = [Solid("1"), Solid("2", "AcDbBlockReference")]
    monkeypatch.setattr(materials, "select_filtered", lambda d, **k: found)
    result = json.loads(text_of(materials.autocad_apply_material(material="Painted Metal", layer_filter="M-EQUIP")))
    assert result["applied"] == 1 and result["skipped"] == 1 and result["skipped_types"] == {"block": 1}
    assert "solids_only=false" in result["skipped_note"]


def test_an_empty_layer_is_said_as_that(doc, monkeypatch):
    monkeypatch.setattr(materials, "select_filtered", lambda d, **k: [])
    said = text_of(materials.autocad_apply_material(material="Painted Metal", layer_filter="M-EQUP"))
    assert said.startswith("Error:") and "applied to nothing" in said and "M-EQUP" in said and "solids_only" not in said


# ---- a name filter on the layer list (#314) -------------------------------------


def layer_list(doc, **kw):
    doc.Layers[:] = [Layer(n) for n in ("0", "E-LIGHT", "E-POWER", "M-DUCT", "A.B", "A-B")]
    return json.loads(text_of(layers.autocad_list_layers(**kw)))


def test_the_list_can_be_filtered_by_name(doc):
    found = layer_list(doc, name="e-*")
    assert [row["name"] for row in found["layers"]] == ["E-LIGHT", "E-POWER"]
    assert found["count"] == 2 and found["total_layers"] == 6 and found["filter"] == "e-*"


def test_no_filter_lists_every_layer_as_before(doc):
    found = layer_list(doc)
    assert found["count"] == found["total_layers"] == 6 and "filter" not in found and "note" not in found


def test_a_filter_that_finds_nothing_says_so(doc):
    found = layer_list(doc, name="P-*")
    assert found["count"] == 0 and found["layers"] == [] and "6 layers" in found["note"] and "P-*" in found["note"]
