"""autocad_tidy_entities(flatten_z): both ends of a line, and what cannot be flat is named (#389, D-182). No AutoCAD."""

from __future__ import annotations

import asyncio
import json
from types import SimpleNamespace

import pytest

from autocad_mcp.tools import convert

UP = (0.0, 0.0, 1.0)


class Thing:
    """A COM object that has only the properties its class has, and refuses every write on a locked layer."""

    def __init__(self, cls, handle, locked=False, **facts):
        base = {"ObjectName": cls, "Handle": handle, "Layer": "0", "Color": 256, "Linetype": "ByLayer", "Lineweight": -1}
        self.__dict__.update(facts={**base, **facts}, locked=locked, writes=[])

    def __getattr__(self, name):
        facts = self.__dict__["facts"]
        if name not in facts:
            raise AttributeError(name)
        return facts[name]

    def __setattr__(self, name, value):
        if name not in self.facts:
            raise AttributeError(name)
        if self.locked:
            raise RuntimeError("on a locked layer")
        self.writes.append(name)
        self.facts[name] = tuple(getattr(value, "value", value)) if name.endswith("Point") else value

    def Move(self, a, b):  # noqa: N802 - COM's names from here on
        if self.locked:
            raise RuntimeError("on a locked layer")
        dz = b.value[2] - a.value[2]
        for name in ("InsertionPoint", "Center", "Coordinates"):
            if name in self.facts:
                x, y, z = self.facts[name]
                self.facts[name] = (x, y, z + dz)

    def GetBoundingBox(self):  # noqa: N802
        if "Box" not in self.facts:
            raise RuntimeError("Null extents")
        return self.facts["Box"]


def line(handle, start, end, **more):
    return Thing("AcDbLine", handle, StartPoint=tuple(map(float, start)), EndPoint=tuple(map(float, end)), Length=1.0, **more)


def boxed(cls, handle, low, high, **more):
    return Thing(cls, handle, Box=((0.0, 0.0, low), (10.0, 10.0, high)), **more)


@pytest.fixture
def tidy(monkeypatch):
    async def now(fn):
        return fn()

    class Mark:
        def __init__(self, doc):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False

    monkeypatch.setattr(convert, "run", now)
    monkeypatch.setattr(convert, "require_idle", lambda d: None)
    monkeypatch.setattr(convert, "undo_mark", Mark)

    def call(*things, level=0.0, dry_run=False):
        by_handle = {t.Handle: t for t in things}
        monkeypatch.setattr(convert, "get_doc", lambda: SimpleNamespace(HandleToObject=by_handle.__getitem__))
        said = asyncio.run(convert.autocad_tidy_entities(
            color_bylayer=False, linetype_bylayer=False, lineweight_bylayer=False,
            flatten_z=level, handles=list(by_handle), dry_run=dry_run))
        assert not said.startswith("Error"), said
        return json.loads(said)

    return call


def test_both_ends_of_a_sloping_line_go_to_the_level(tidy):
    slope, far_end_only = line("1", (0, 0, 500), (100, 0, 900)), line("2", (0, 0, 0), (100, 0, 900))
    out = tidy(slope, far_end_only)
    assert slope.StartPoint == (0, 0, 0) and slope.EndPoint == (100, 0, 0)
    assert far_end_only.EndPoint == (100, 0, 0)
    assert out["done"] == {"flatten_z": 2} and out["failed"] == [] and "not_flattened" not in out


def test_a_vertical_line_is_left_and_named(tidy):
    riser = line("1", (5, 5, 0), (5, 5, 3000))
    out = tidy(riser)
    assert riser.EndPoint == (5, 5, 3000) and out["done"] == {}
    (told,) = out["not_flattened"]["first"]
    assert told["handle"] == "1" and "vertical" in told["reason"]


def test_a_line_that_takes_one_end_only_is_put_back(tidy):
    slope = line("1", (0, 0, 500), (100, 0, 900))
    write = Thing.__setattr__

    class Stubborn(Thing):
        def __setattr__(self, name, value):
            if name == "EndPoint":
                raise RuntimeError("no")
            write(self, name, value)

    object.__setattr__(slope, "__class__", Stubborn)
    out = tidy(slope)
    assert slope.StartPoint == (0, 0, 500) and out["done"] == {} and "no" in out["failed"][0]["reason"]


def test_what_lies_flat_goes_to_the_level_however_it_holds_its_height(tidy):
    things = [
        Thing("AcDbCircle", "1", Center=(1.0, 2.0, 50.0), Radius=1.0, Normal=UP),
        Thing("AcDbText", "2", InsertionPoint=(1.0, 2.0, 50.0), TextString="A", Normal=UP),
        Thing("AcDbBlockReference", "3", InsertionPoint=(1.0, 2.0, 50.0), Name="B", Normal=UP),
        Thing("AcDbPoint", "4", Coordinates=(1.0, 2.0, 50.0)),
        Thing("AcDbPolyline", "5", Elevation=50.0, Coordinates=(0.0, 0.0, 1.0, 1.0), Length=1.0, Normal=UP),
        Thing("AcDbHatch", "6", Elevation=50.0, Normal=UP),
        Thing("AcDbPolyline", "7", Elevation=50.0, Coordinates=(0.0, 0.0, 1.0, 1.0), Length=1.0, Normal=(0.0, 0.0, -1.0)),
    ]
    out = tidy(*things, level=20.0)
    assert out["done"] == {"flatten_z": 7} and out["failed"] == []
    assert things[0].Center == (1, 2, 20) and things[1].InsertionPoint == (1, 2, 20) and things[3].Coordinates == (1, 2, 20)
    assert things[4].Elevation == 20 and things[5].Elevation == 20
    assert things[6].Elevation == -20  # its own plane faces down, so +20 there is -20 in the world


def test_everything_that_goes_by_one_point_is_still_brought_down(tidy):
    """Moved before D-182 too, by the insertion point: a table, an attribute definition, a shape, a tolerance."""
    at = {"InsertionPoint": (1.0, 2.0, 50.0)}
    things = [
        boxed("AcDbTable", "1", 50.0, 50.0, **at),  # a table has no Normal
        Thing("AcDbAttributeDefinition", "2", Normal=UP, **at),
        Thing("AcDbShape", "3", Normal=UP, **at),
        Thing("AcDbFcf", "4", Normal=UP, **at),
        boxed("AcDbTable", "5", 0.0, 50.0, **at),
    ]
    out = tidy(*things)
    assert out["done"] == {"flatten_z": 4} and [row["handle"] for row in out["not_flattened"]["first"]] == ["5"]
    assert all(t.InsertionPoint == (1, 2, 0) for t in things[:4])


def test_what_cannot_be_flat_is_named_with_the_right_reason_and_not_counted(tidy):
    things = [
        boxed("AcDb3dPolyline", "1", 0.0, 900.0, Coordinates=(0.0, 0.0, 0.0, 1.0, 1.0, 900.0), Length=1.0),
        Thing("AcDbCircle", "2", Center=(0.0, 0.0, 50.0), Radius=1.0, Normal=(1.0, 0.0, 0.0)),
        boxed("AcDb3dSolid", "3", 0.0, 100.0),
        boxed("AcDbRotatedDimension", "4", 50.0, 50.0),
        boxed("AcDbMLeader", "5", 0.0, 0.0),  # flat on the level already: nothing to say
        Thing("AcDbXline", "6", BasePoint=(0.0, 0.0, 0.0), DirectionVector=(1.0, 0.0, 0.0)),
        Thing("AcDbXline", "7", BasePoint=(0.0, 0.0, 0.0), DirectionVector=(0.0, 0.0, 1.0)),
    ]
    for dry_run in (True, False):
        out = tidy(*things, dry_run=dry_run)
        told = {row["handle"]: row["reason"] for row in out["not_flattened"]["first"]}
        assert list(told) == ["1", "2", "3", "4", "7"] and out["not_flattened"]["count"] == 5
        assert out["counts"] == {} and all("locked" not in reason for reason in told.values())
        assert "0 to 900" in told["1"] and "tilted" in told["2"] and "dimension" in told["4"]
        assert "FLATTEN" in out["warning"]
    assert out["done"] == {} and out["failed"] == [] and not any(t.writes for t in things)


def test_a_locked_layer_is_named_by_autocad_s_own_reason(tidy):
    out = tidy(line("1", (0, 0, 5), (9, 0, 5), locked=True), line("2", (0, 0, 5), (9, 0, 5)))
    assert out["done"] == {"flatten_z": 1}
    assert [(f["handle"], "locked layer" in f["reason"]) for f in out["failed"]] == [("1", True)]


def test_a_change_that_did_not_take_is_not_counted(tidy):
    class Deaf(Thing):
        def Move(self, a, b):  # noqa: N802
            pass

    out = tidy(Deaf("AcDbCircle", "1", Center=(0.0, 0.0, 50.0), Radius=1.0, Normal=UP))
    assert out["done"] == {} and "still" in out["failed"][0]["reason"]


def test_heights_are_read_only_when_they_are_asked_for(monkeypatch):
    seen = []
    monkeypatch.setattr(convert, "_heights", lambda *a: seen.append(a) or ([], None))
    convert._snapshot(line("1", (0, 0, 5), (9, 0, 5)), deep=True)
    assert seen == []
