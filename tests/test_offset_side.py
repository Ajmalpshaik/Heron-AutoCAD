"""autocad_offset_entities goes to the side it says, whatever the curve (row CN3, D-212).

AutoCAD's own rule, measured in 2027: a positive distance goes to the LEFT of a line, to the RIGHT of a polyline or a
spline, and makes a circle, an arc or an ellipse bigger. So a closed outline drawn clockwise shrank when asked to grow.
"""

from __future__ import annotations

import asyncio
import json

import pytest

from autocad_mcp.acad import curves
from autocad_mcp.tools import modify

RING = [0, 0, 1000, 0, 1000, 500, 0, 500]
RING_CW = [0, 0, 0, 500, 1000, 500, 1000, 0]
UP, DOWN = (0.0, 0.0, 1.0), (0.0, 0.0, -1.0)


class Curve:
    Handle = "1A"

    def __init__(self, kind="AcDbPolyline", coordinates=(), closed=False, normal=UP, bulges=(), too_far=()):
        self.ObjectName, self.Coordinates, self.Closed, self.Normal = kind, tuple(map(float, coordinates)), closed, normal
        self.ControlPoints, self.bulges, self.too_far, self.asked = self.Coordinates, bulges, too_far, []

    def GetBulge(self, i):  # noqa: N802 - COM name
        return self.bulges[i] if i < len(self.bulges) else 0.0

    def Offset(self, distance):  # noqa: N802 - COM name
        self.asked.append(distance)
        if distance in self.too_far:
            raise RuntimeError("(-2147352567, 'Exception occurred.')")
        return [type("New", (), {"Handle": f"N{len(self.asked)}"})()]


@pytest.mark.parametrize("curve,sign", [
    (Curve("AcDbLine"), 1), (Curve("AcDbCircle"), 1), (Curve("AcDbArc"), 1), (Curve("AcDbEllipse"), 1),
    (Curve(coordinates=[0, 0, 1000, 0]), -1),
    (Curve(coordinates=[0, 0, 1000, 0], normal=DOWN), 1),
    (Curve(coordinates=RING, closed=True), 1),
    (Curve(coordinates=RING_CW, closed=True), -1),
    (Curve(coordinates=[*RING_CW, 0, 0]), -1),  # its last point on its first, never closed
    (Curve(coordinates=[*RING, 0, 0]), 1),
    (Curve("AcDb2dPolyline", [0, 0, 0, 0, 500, 0, 1000, 500, 0], closed=True), -1),
    (Curve("AcDbSpline", [0, 0, 0, 500, 0, 0, 1000, 100, 0]), -1),
    (Curve("AcDbSpline", [0, 0, 0, 1000, 0, 0, 500, 900, 0], closed=True), 1),
    (Curve(coordinates=[0, 0, 100, 0], closed=True, bulges=[1.0, 1.0]), 1),  # a circle of two arcs: no area between its points
    (Curve(coordinates=[0, 0, 100, 0], closed=True, bulges=[-1.0, -1.0]), -1),
])
def test_the_sign_autocad_needs(curve, sign):
    assert curves.offset_sign(curve) == sign


def test_far_from_zero_a_small_ring_keeps_its_way_round():
    far = [v + (5e6 if i % 2 == 0 else 3e6) for i, v in enumerate([0, 0, 0, 5, 5, 5, 5, 0])]
    assert curves.offset_sign(Curve(coordinates=far, closed=True)) == -1


def offset(monkeypatch, *items, **asked):
    async def now(work):
        return work()

    held = {str(n): item for n, item in enumerate(items)}
    doc = type("Doc", (), {"StartUndoMark": lambda self: None, "EndUndoMark": lambda self: None})()
    monkeypatch.setattr(modify, "run", now)
    monkeypatch.setattr(modify, "get_doc", lambda: doc)
    monkeypatch.setattr(modify, "require_idle", lambda _doc: None)
    monkeypatch.setattr(modify, "resolve_handle", lambda _doc, handle: held[handle])
    return json.loads(asyncio.run(modify.autocad_offset_entities(handles=list(held), **asked)))


def test_each_curve_gets_its_own_sign(monkeypatch):
    line, pipe, ring = Curve("AcDbLine"), Curve(coordinates=[0, 0, 1000, 0]), Curve(coordinates=RING_CW, closed=True)
    out = offset(monkeypatch, line, pipe, ring, distance=100)
    assert (line.asked, pipe.asked, ring.asked) == ([100.0], [-100.0], [-100.0]) and out["distance"] == 100.0


def test_too_far_inwards_is_said_as_that(monkeypatch):
    small = Curve(coordinates=RING, closed=True, too_far=(-400.0,))
    out = offset(monkeypatch, small, distance=-400)
    assert out["offset"] == 0 and "no room" in out["failed"][0]["reason"] and "hint" not in out


def test_a_text_is_still_told_to_be_copied(monkeypatch):
    text = Curve("AcDbText", too_far=(10.0,))
    out = offset(monkeypatch, text, distance=10)
    assert "autocad_copy_entities" in out["hint"]


@pytest.mark.parametrize("factor", [0, -2, float("nan")])
def test_scaling_by_nothing_is_refused_before_autocad(monkeypatch, factor):
    async def now(_work):
        raise AssertionError("AutoCAD was asked")

    monkeypatch.setattr(modify, "run", now)
    out = asyncio.run(modify.autocad_scale_entities(handles=["1A"], base_point=[0, 0], factor=factor))
    assert "greater than zero" in str(out)


def test_a_regen_is_one_undo_step(monkeypatch):
    # Measured in 2027: a bare Regen over COM left two empty steps, one inside a mark leaves one, as REGEN does.
    from autocad_mcp.tools import advanced

    calls = []

    async def now(work):
        return work()

    doc = type("Doc", (), {"StartUndoMark": lambda self: calls.append("start"), "EndUndoMark": lambda self: calls.append("end"),
                           "Regen": lambda self, which: calls.append(which)})()
    monkeypatch.setattr(advanced, "run", now)
    monkeypatch.setattr(advanced, "get_doc", lambda: doc)
    asyncio.run(advanced.autocad_regen(scope="all"))
    assert calls == ["start", 1, "end"]
