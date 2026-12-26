"""entity_type 'polyline2d' and 'polyline3d' are two kinds, though AutoCAD's filter has one name for both (#363, D-179).

Offline: over COM, and beside a plug-in whose filter takes them together, as every plug-in up to 1.10.0 does.
"""

from __future__ import annotations

import asyncio
import json
from collections import Counter

import pytest
import test_plugin_length_text_reads as lengths
from test_find_and_list import DXF, Com, answer, chosen, line
from test_find_and_list import cad as listing  # noqa: F401 - a fixture

from autocad_mcp.acad import selection
from autocad_mcp.acad.selection import class_asked_for, select_filtered
from autocad_mcp.tools import convert, query, takeoff

KINDS = {"polyline2d": "AcDb2dPolyline", "polyline3d": "AcDb3dPolyline"}
DXF.update(AcDb2dPolyline="POLYLINE", AcDb3dPolyline="POLYLINE")


def old(handle, cls, layer="PIPE", **props):
    return Com(cls, handle, layer, Color=256, Linetype="ByLayer", Coordinates=(0.0, 0.0, 0.0, 5.0, 0.0, 0.0), **props)


MIXED = [
    old("A1", "AcDb2dPolyline"), line("A2"), old("A3", "AcDb3dPolyline", "DUCT"), old("A4", "AcDbPolygonMesh"),
    old("A5", "AcDb2dPolyline", "DUCT"), old("A6", "AcDb3dPolyline"), old("A7", "AcDb3dPolyline", "DUCT"),
    old("A8", "AcDbPolyFaceMesh"),
]  # fmt: skip


@pytest.fixture
def cad(listing, monkeypatch):  # noqa: F811
    """The list tool over the mixed drawing, and a plug-in that counts what its filter lets in."""
    read = type(listing).__call__

    def counting(self, operation, args):
        if operation != "count_entities":
            return read(self, operation, args)
        self.calls.append((operation, args))
        found = chosen(self.doc.entities, args["filter"])
        return {"total": len(found), "by_class": [list(row) for row in Counter(e.ObjectName for e in found).items()],
                "by_layer": [list(row) for row in Counter(e.Layer for e in found).items()]}

    monkeypatch.setattr(type(listing), "__call__", counting)
    listing.draw(MIXED)
    return listing


def handles(kind, **more):
    out = answer(query.autocad_list_entities(entity_type=kind, **more))
    return [e["handle"] for e in out["entities"]], out


@pytest.mark.parametrize("name", ["polyline2d", "POLYLINE2D", " AcDb2dPolyline ", "acdb2dpolyline"])
def test_each_name_means_one_class(name):
    assert class_asked_for(name) == "AcDb2dPolyline"


@pytest.mark.parametrize("name", [None, "", "polyline", "lwpolyline", "line", "AcDbPolyline", "dimension", "3DFACE"])
def test_every_other_type_is_left_to_autocads_own_filter(name):
    assert class_asked_for(name) is None


@pytest.mark.parametrize(
    ("kind", "wanted"),
    [("polyline2d", ["A1", "A5"]), ("polyline3d", ["A3", "A6", "A7"]), ("AcDbPolygonMesh", ["A4"]),
     ("AcDbPolyFaceMesh", ["A8"])],
)  # fmt: skip
@pytest.mark.parametrize("plugin", [True, False])
def test_the_list_has_one_kind_and_counts_it(cad, plugin, kind, wanted):
    cad.use(plugin)
    found, out = handles(kind)
    assert found == wanted and out["total_matching"] == len(wanted) and out["has_more"] is False


def test_going_on_from_a_page_misses_none_and_repeats_none(cad):
    first, out = handles("polyline3d", limit=2)
    assert (first, out["total_matching"], out["has_more"], out["next_offset"]) == (["A3", "A6"], 3, True, 2)
    second, out = handles("polyline3d", limit=2, offset=2)
    assert (second, out["has_more"], out["next_offset"]) == (["A7"], False, None)


@pytest.mark.parametrize("plugin", [True, False])
def test_the_summary_counts_one_kind_and_its_layers(cad, plugin):
    cad.use(plugin)
    out = answer(query.autocad_list_entities(entity_type="polyline2d", summary_only=True))
    assert out == {"total_matching": 2, "by_type": {"polyline2d": 2}, "by_layer": {"PIPE": 1, "DUCT": 1}}


def test_a_count_of_one_kind_alone_needs_no_second_read(cad):
    cad.draw([e for e in MIXED if e.ObjectName in ("AcDb2dPolyline", "AcDbLine")])
    out = answer(query.autocad_list_entities(entity_type="polyline2d", summary_only=True))
    assert out["total_matching"] == 2 and cad.doc.com_selections == 0


def test_one_that_will_not_say_its_class_is_not_dropped_without_a_word(cad):
    cad.use(False)

    class Silent(Com):
        def __getattr__(self, name):
            if name == "ObjectName" and self.__dict__.get("shut"):
                raise RuntimeError("no class")
            return super().__getattr__(name)

    silent = Silent("AcDb2dPolyline", "B1", "PIPE")
    doc = cad.doc
    doc.entities[:] = [silent, old("A3", "AcDb3dPolyline")]
    original = type(doc.PickfirstSelectionSet).Select

    def select(self, *args):
        silent.__dict__["shut"] = False
        original(self, *args)
        silent.__dict__["shut"] = True

    type(doc.PickfirstSelectionSet).Select = select
    try:
        assert [e.Handle for e in select_filtered(doc, "polyline2d")] == ["B1"]
    finally:
        type(doc.PickfirstSelectionSet).Select = original


def test_the_change_by_rule_takes_one_kind_and_its_limit_counts_only_those(cad):
    rows, _, capped = convert._gather(cad.doc, None, "polyline3d", None, 3, False)
    assert [row["handle"] for row in rows] == ["A3", "A6", "A7"] and capped is False
    assert convert._gather(cad.doc, None, "polyline3d", None, 2, False)[2] is True


# --- lengths: the plug-in reads both kinds, the server keeps the one asked for ------

spec_cad = lengths.cad


@pytest.fixture
def measured(spec_cad, monkeypatch):  # noqa: F811
    """The lengths stand-in, its COM side with the real select_filtered over AutoCAD's own filter."""

    class Picked(list):
        Count = property(len)

        def Item(self, i):  # noqa: N802
            return self[i]

        def Select(self, mode, p1=None, p2=None, codes=None, values=None):  # noqa: N802
            spec_cad.doc.com_selections += 1
            pairs = [] if codes is None else list(zip(codes.value, values.value, strict=True))
            self[:] = [s.com for s in spec_cad.drawing if lengths.matches(s, pairs)]

    monkeypatch.setattr(selection, "make_selection_set", lambda doc, name: Picked())
    monkeypatch.setattr(takeoff, "select_filtered", select_filtered)
    return spec_cad


@pytest.mark.parametrize("kind", KINDS)
def test_total_length_measures_one_kind_either_way(measured, kind):
    by_plugin, by_com = lengths.both(measured, lambda: takeoff.autocad_total_length(entity_type=kind, group_by="type"))
    assert by_plugin == by_com
    rows = json.loads(by_plugin)["rows"]
    assert [row["count"] for row in rows] == [{"polyline2d": 1, "polyline3d": 2}[kind]]


def test_total_length_of_everything_is_as_before(measured):
    out = json.loads(asyncio.run(takeoff.autocad_total_length(group_by="none")))
    assert out["rows"][0]["count"] > 3
