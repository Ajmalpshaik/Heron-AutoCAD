"""An old-style 2D polyline gives three numbers a corner, a lightweight one two (D-182). No AutoCAD."""

from __future__ import annotations

import pytest

from autocad_mcp.acad import curves, entities
from autocad_mcp.tools import cleanup, draw


class Polyline:
    """As COM has it: Coordinates in the drawing's plane, three numbers a corner on the old-style one (its Z is ignored)."""

    Handle, Layer, Closed, Length, Area = "2B", "0", True, 60.0, 200.0
    Normal, Elevation, Type = (0.0, 0.0, 1.0), 0.0, 0
    CORNERS = ((0.0, 0.0), (20.0, 0.0), (20.0, 10.0), (0.0, 10.0))

    def __init__(self, cls):
        self.ObjectName = cls
        self.Coordinates = tuple(v for x, y in self.CORNERS for v in ((x, y) if cls == "AcDbPolyline" else (x, y, 0.0)))

    def GetBulge(self, i):  # noqa: N802 - COM's name
        return (0.0, 0.0, 0.0, 0.0)[i]


@pytest.mark.parametrize("cls", ["AcDbPolyline", "AcDb2dPolyline"])
def test_every_reader_gives_the_same_corners(cls):
    shape = Polyline(cls)
    want = [list(p) for p in Polyline.CORNERS]
    told = entities.describe(shape)
    assert told["vertices"] == want and told["vertex_count"] == 4
    assert entities.short_row(told).endswith("0,0 > 20,0 > 20,10 > 0,10 (closed)")
    assert [list(p) for p in curves.read_path(shape)["vertices"]] == want
    assert cleanup.read_curve(shape)["vertices"] == want
    assert len(draw._hatch_outline(shape)) == 4


def test_a_3d_polyline_keeps_its_heights():
    shape = Polyline("AcDb2dPolyline")
    shape.ObjectName, shape.Coordinates = "AcDb3dPolyline", (0.0, 0.0, 5.0, 10.0, 0.0, 7.0)
    assert entities.describe(shape)["vertices"] == [[0.0, 0.0, 5.0], [10.0, 0.0, 7.0]]
