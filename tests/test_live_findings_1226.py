"""What the first live run of the old check rows found on 2026-12-26 (D-190), against stand-ins that answer as AutoCAD did."""

from __future__ import annotations

import asyncio
import json
import math

import pytest
import win32com.client

from autocad_mcp.tools import between_drawings, coordinates, solids


class Table(dict):
    """The UCS table: AutoCAD keeps the UCS in use, and measures the axes from the points it is given."""

    def __init__(self, doc):
        super().__init__()
        self.doc = doc

    Count = property(len)

    def Item(self, key):
        return list(self.values())[key] if isinstance(key, int) else self[key]

    def Add(self, origin, on_x, on_y, name):
        o, x, y = ([float(v) for v in getattr(p, "value", p)] for p in (origin, on_x, on_y))
        x, y = ([a - b for a, b in zip(p, o, strict=True)] for p in (x, y))
        x, y = ([v / math.hypot(*p) for v in p] for p in (x, y))
        if abs(sum(a * b for a, b in zip(x, y, strict=True))) > 1e-12:
            raise RuntimeError("UCS X axis and Y axis are not perpendicular")
        self[name] = Saved(self, name, o, x, y)
        return self[name]


class Saved:
    def __init__(self, table, name, origin, x, y):
        self.table, self.Name, self.Origin, self.XVector, self.YVector = table, name, origin, x, y

    def Delete(self):
        if self.table.doc.ActiveUCS is self or self.Name in self.table.doc.held:
            raise RuntimeError("Object is referenced by other object(s)")
        del self.table[self.Name]


class Drawing:
    def __init__(self):
        self.UserCoordinateSystems, self.ActiveUCS, self.held, self.typed = Table(self), None, set(), []

    def GetVariable(self, name):
        now = self.ActiveUCS
        if name == "UCSNAME":
            return now.Name if now else ""
        world = {"UCSORG": (0, 0, 0), "UCSXDIR": (1, 0, 0), "UCSYDIR": (0, 1, 0)}
        return world[name] if now is None else {"UCSORG": now.Origin, "UCSXDIR": now.XVector, "UCSYDIR": now.YVector}[name]

    def SendCommand(self, text):
        self.typed.append(text)
        if text == "_.UCS _World\n":
            self.ActiveUCS = None


@pytest.fixture
def doc(monkeypatch):
    drawing = Drawing()
    monkeypatch.setattr(coordinates, "get_doc", lambda: drawing)
    monkeypatch.setattr(coordinates, "require_idle", lambda _doc: None)
    return drawing


def set_ucs(**args):
    said = asyncio.run(coordinates.autocad_set_ucs(**args))
    return json.loads(said) if said.startswith("{") else said


def test_a_second_ucs_replaces_the_one_in_use(doc):
    """D6 and D7: AutoCAD does not delete the current UCS, so every second call in a drawing failed."""
    set_ucs(mode="origin", origin=[0, 0], rotation=23)
    out = set_ucs(mode="origin", origin=[100, 50], rotation=30)
    assert out["ucs"]["rotation_degrees"] == pytest.approx(30.0) and doc.ActiveUCS.Name == coordinates.WORKING_UCS
    assert list(doc.UserCoordinateSystems) == [coordinates.WORKING_UCS]


def test_one_a_view_holds_is_refused_and_the_ucs_is_as_it_was(doc):
    set_ucs(mode="origin", origin=[0, 0], rotation=23)
    doc.held.add(coordinates.WORKING_UCS)
    said = set_ucs(mode="origin", origin=[100, 50], rotation=30)
    assert "could not be replaced" in said
    assert doc.ActiveUCS.Name == coordinates.WORKING_UCS and list(doc.UserCoordinateSystems) == [coordinates.WORKING_UCS]
    assert coordinates.current_ucs(doc).rotation_degrees == pytest.approx(23.0)


@pytest.mark.parametrize("origin, turn", [([0, 40000], 23), ([2000, 70000], 30), ([229000.123, 391000.456], 17.3)])
def test_the_axes_stay_square_far_from_the_origin(doc, origin, turn):
    """E9 and AA19: with the axis points 1 unit out, AutoCAD called the axes not perpendicular."""
    assert set_ucs(mode="origin", origin=origin, rotation=turn)["ucs"]["rotation_degrees"] == pytest.approx(turn)


def test_back_to_world_waits_for_autocad(doc):
    """D5: typed by the plug-in, the line could stay unread, and the answer read the old UCS."""
    set_ucs(mode="origin", origin=[50, 50], rotation=10, save_as="WING-B")
    assert set_ucs(mode="world")["ucs"]["is_world"] is True
    assert doc.typed == ["_.UCS _World\n"] and list(doc.UserCoordinateSystems) == ["WING-B"]


def test_copies_that_come_with_their_id_pairs_can_be_moved(monkeypatch):
    """AC14: pywin32 leaves the objects of a list inside a list unwrapped, and they have no Move."""

    class Raw:
        pass

    monkeypatch.setattr(between_drawings, "RAW_OBJECT", Raw)
    monkeypatch.setattr(win32com.client, "Dispatch", lambda obj: ("wrapped", obj))
    raw = Raw()
    assert between_drawings._copied(((raw,), ("pairs",))) == [("wrapped", raw)]


class Solid:
    ObjectName, Volume = "AcDb3dSolid", 18000000.0

    def __init__(self, handle, made):
        self.Handle, self.made, self.gone = handle, made, False

    def CheckInterference(self, _other, create):
        if not create:
            return (None, True)  # AutoCAD: it clashes, and no solid to measure
        self.made.append(Solid("C1", self.made))
        return (self.made[-1], True)

    def Delete(self):
        self.gone = True


def test_a_clash_is_measured_and_nothing_is_left_behind(monkeypatch):
    """F9: without the overlap solid AutoCAD gives no volume."""
    made = []
    beam, duct = Solid("A", made), Solid("B", made)
    monkeypatch.setattr(solids, "get_doc", lambda: None)
    monkeypatch.setattr(solids, "require_idle", lambda _doc: None)
    monkeypatch.setattr(solids, "undo_mark", lambda _doc: __import__("contextlib").nullcontext())
    monkeypatch.setattr(solids, "resolve_handles", lambda _doc, names: [{"A": beam, "B": duct}[n] for n in names])
    out = json.loads(asyncio.run(solids.autocad_check_interference(handles=["A"], against=["B"])))
    assert out["clashes"] == 1 and out["worst"]["volume"] == 18000000.0 and out["solids_drawn"] is False
    assert [solid.gone for solid in made] == [True]
