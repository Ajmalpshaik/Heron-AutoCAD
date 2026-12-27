"""What the first live run of the old check rows found on 2026-12-26 (D-190), against stand-ins that answer as AutoCAD did."""

from __future__ import annotations

import asyncio
import json
import math

import pytest
import win32com.client

from autocad_mcp.core import gate
from autocad_mcp.tools import (
    between_drawings,
    coordinates,
    settings,
    sheets,
    solids,
    views,
)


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


@pytest.mark.parametrize("in_use", [True, False])
def test_the_old_one_is_put_back_when_the_new_one_is_refused(doc, monkeypatch, in_use):
    """AutoCAD has deleted the old one by then: its name and its axes must not be lost."""
    set_ucs(mode="origin", origin=[10, 20], rotation=23, save_as="WING-B")
    if not in_use:
        set_ucs(mode="world")
    add, asked = Table.Add, []

    def refuses_once(table, origin, on_x, on_y, name):
        asked.append(name)
        if name == "WING-B" and asked.count(name) == 1:
            raise RuntimeError("no")
        return add(table, origin, on_x, on_y, name)

    monkeypatch.setattr(Table, "Add", refuses_once)
    assert "would not store the UCS 'WING-B': " in set_ucs(mode="origin", origin=[100, 50], rotation=30, save_as="WING-B")
    assert list(doc.UserCoordinateSystems) == ["WING-B"]
    assert (doc.ActiveUCS.Name if doc.ActiveUCS else None) == ("WING-B" if in_use else None)
    back = doc.UserCoordinateSystems["WING-B"]
    assert back.Origin == pytest.approx([10, 20, 0]) and back.XVector[0] == pytest.approx(math.cos(math.radians(23)))


def test_a_spare_one_left_from_before_goes_with_the_next_call(doc):
    set_ucs(mode="origin", origin=[0, 0], rotation=5, save_as=coordinates.SPARE_UCS)
    set_ucs(mode="world")
    set_ucs(mode="origin", origin=[0, 0], rotation=10)
    assert list(doc.UserCoordinateSystems) == [coordinates.WORKING_UCS]


def test_back_to_world_waits_for_autocad(doc, monkeypatch):
    """D5: typed by the plug-in, the line could stay unread, and the answer read the old UCS."""
    monkeypatch.setattr(gate, "quiet_sender", lambda: lambda _lines: True)  # a plug-in that types, and nobody reads it
    monkeypatch.setattr(coordinates, "quiet_sender", gate.quiet_sender, raising=False)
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
    ObjectName, Volume, locked = "AcDb3dSolid", 18000000.0, False

    def __init__(self, handle, made):
        self.Handle, self.made, self.gone = handle, made, False

    def CheckInterference(self, _other, create):
        if not create:
            return (None, True)  # AutoCAD: it clashes, and no solid to measure
        self.made.append(Solid("C1", self.made))
        return (self.made[-1], True)

    def Delete(self):
        if self.locked:
            raise RuntimeError("Object is on a locked layer")
        self.gone = True


@pytest.mark.parametrize("locked", [False, True])
def test_a_clash_is_measured_and_nothing_is_left_behind_unsaid(monkeypatch, locked):
    """F9: without the overlap solid AutoCAD gives no volume."""
    made = []
    monkeypatch.setattr(Solid, "locked", locked)
    beam, duct = Solid("A", made), Solid("B", made)
    monkeypatch.setattr(solids, "get_doc", lambda: None)
    monkeypatch.setattr(solids, "require_idle", lambda _doc: None)
    monkeypatch.setattr(solids, "undo_mark", lambda _doc: __import__("contextlib").nullcontext())
    monkeypatch.setattr(solids, "resolve_handles", lambda _doc, names: [{"A": beam, "B": duct}[n] for n in names])
    out = json.loads(asyncio.run(solids.autocad_check_interference(handles=["A"], against=["B"])))
    assert out["clashes"] == 1 and out["worst"]["volume"] == 18000000.0 and out["solids_drawn"] is False
    assert [solid.gone for solid in made] == [not locked]
    assert out.get("left_in_drawing") == (["C1"] if locked else None)


class View:
    """A saved view as AutoCAD keeps it: the centre is a point of two numbers, measured from the target."""

    def __init__(self, name):
        self.__dict__.update(Name=name, Center=(6.0, 5.4), Target=(0.0, 0.0, 0.0), Direction=(1.0, 1.0, 1.0), Width=12.0, Height=10.8)

    def __setattr__(self, name, value):
        value = tuple(value.value) if hasattr(value, "value") else value
        if name == "Center" and len(value) != 2:
            raise RuntimeError("Incorrect number of elements in SafeArray")
        self.__dict__[name] = value


class ViewTable(list):
    Count = property(len)
    Item = list.__getitem__

    def Add(self, name):
        self.append(View(name))
        return self[-1]


@pytest.fixture
def with_views(monkeypatch):
    drawing = Drawing()
    drawing.Views = ViewTable()
    monkeypatch.setattr(views, "get_doc", lambda: drawing)
    monkeypatch.setattr(views, "require_idle", lambda _doc: None)
    return drawing


def test_a_saved_view_shows_the_area_asked_for(with_views):
    """D18: the centre was refused in silence, and every view had the middle of the screen."""
    out = json.loads(asyncio.run(views.autocad_save_view(name="PLANT", corner1=[1000, 2000], corner2=[5000, 5000])))
    assert out["view"]["corner1"] == [1000, 2000] and out["view"]["corner2"] == [5000, 5000] and "warning" not in out
    assert with_views.Views[0].Center == (3000, 3500) and with_views.Views[0].Target == (0, 0, 0)
    assert sheets._view_area(with_views, "plant") == ((1000, 2000, 5000, 5000), (3000, 3500))


@pytest.mark.parametrize("zoom_to,note", [(True, True), (False, False)])
def test_a_view_saved_inside_a_locked_viewport_says_the_screen_did_not_move(with_views, monkeypatch, zoom_to, note):
    monkeypatch.setattr(views, "locked_viewport", lambda _doc: "The drawing is inside a locked viewport.")
    out = json.loads(asyncio.run(views.autocad_save_view(name="PLANT", corner1=[0, 0], corner2=[4000, 3000], zoom_to=zoom_to)))
    assert out["saved"] == "PLANT" and ("locked viewport" in out.get("zoom_note", "")) is note


def test_a_view_measured_from_another_target_is_read_where_it_is(with_views):
    view = with_views.Views.Add("BY-HAND")
    view.Direction, view.Target, view.Center = (0.0, 0.0, 1.0), (500.0, 100.0, 0.0), (10.0, 20.0)
    assert views.view_middle(view) == [510.0, 120.0]


def test_a_refused_centre_is_said(with_views, monkeypatch):
    monkeypatch.setattr(views, "double_array", lambda values: (*values, 0.0))
    out = json.loads(asyncio.run(views.autocad_save_view(name="PLANT", corner1=[0, 0], corner2=[4000, 3000])))
    assert "refused its Center" in out["warning"]


def test_a_scale_the_drawing_does_not_have_is_explained(monkeypatch):
    """D32: a drawing from the inch template lists only feet-and-inch scales."""
    monkeypatch.setattr(settings, "get_doc", lambda: Drawing())
    monkeypatch.setattr(settings, "require_idle", lambda _doc: None)
    monkeypatch.setattr(settings, "_read_variable", lambda _doc, name: {"CANNOSCALE": "1:1"}.get(name, 1.0))

    def put(_doc, name, _value):
        if name == "CANNOSCALE":
            raise RuntimeError("Error setting system variable")

    monkeypatch.setattr(settings, "set_variable", put)
    out = json.loads(asyncio.run(settings.autocad_drawing_setup(scale="1:50")))
    row = next(r for r in out["failed"] if r["variable"] == "CANNOSCALE")
    assert "1:50 is most likely not in it" in row["what_to_do"] and "SCALELISTEDIT" in row["what_to_do"]


def test_a_scale_refused_because_a_sheet_is_in_front_says_so(monkeypatch):
    """Rows AB1 to AB11 on 2026-12-27: the scale was in the list, but a sheet was in front."""
    monkeypatch.setattr(settings, "get_doc", lambda: Drawing())
    monkeypatch.setattr(settings, "require_idle", lambda _doc: None)
    now = {"CANNOSCALE": "1:1", "TILEMODE": 0, "CVPORT": 1}
    monkeypatch.setattr(settings, "_read_variable", lambda _doc, name: now.get(name, 1.0))

    def put(_doc, name, _value):
        if name == "CANNOSCALE":
            raise RuntimeError("Error setting system variable")

    monkeypatch.setattr(settings, "set_variable", put)

    def told() -> str:
        out = json.loads(asyncio.run(settings.autocad_drawing_setup(scale="1:50")))
        return next(r for r in out["failed"] if r["variable"] == "CANNOSCALE")["what_to_do"]

    assert "Go to the Model tab" in told() and "SCALELISTEDIT" not in told()
    now["CVPORT"] = 2  # inside a viewport the scale can be set, so that is not the reason
    assert "SCALELISTEDIT" in told()
