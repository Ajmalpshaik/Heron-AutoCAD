"""autocad_add_table answers with the table's real size (live, 2026-12-02).

AutoCAD grows a table's rows past row_height for wrapped text and the style's
cell margins. Schedules stacked at position minus rows x row_height overlapped
the item below. The answer now carries the table's extents as built, its width
and height, the planned height, and "grew" when the rows grew.
"""

from __future__ import annotations

import asyncio
import json

import pytest

from autocad_mcp.tools import annotate


class GrownTable:
    """A table AutoCAD built taller than asked: its box is read after it is rebuilt."""

    def __init__(self, low, high):
        self.Handle, self.Layer, self.StyleName = "2F", "0", "Standard"
        self.RegenerateTableSuppressed = False
        self.low, self.high = low, high
        self.rebuilt = False

    def SetColumnWidth(self, index, width):
        pass

    def SetText(self, row, column, value):
        pass

    def SetTextHeight(self, row_types, height):
        pass

    def SetTextStyle(self, row_types, name):
        pass

    def RecomputeTableBlock(self, force):
        self.rebuilt = True

    def GetBoundingBox(self):
        if not self.rebuilt:
            return (0.0, -40.0, 0.0), (200.0, 0.0, 0.0)  # the planned size, before the rebuild
        return self.low, self.high


class Space:
    def __init__(self, table):
        self.table = table

    def AddTable(self, point, rows, columns, row_height, column_width):
        return self.table


class Doc:
    def __init__(self, table):
        self.ModelSpace = self.PaperSpace = Space(table)

    def StartUndoMark(self):
        pass

    def EndUndoMark(self):
        pass


@pytest.fixture
def place(monkeypatch):
    def make(table):
        doc = Doc(table)

        async def run(fn):
            return fn()

        monkeypatch.setattr(annotate, "run", run)
        monkeypatch.setattr(annotate, "get_doc", lambda: doc)
        monkeypatch.setattr(annotate, "require_idle", lambda d: None)
        rows = [["CAM-01", "Dome camera, lobby, wraps onto a second line"], ["CAM-02", "Bullet"]]
        return json.loads(asyncio.run(annotate.autocad_add_table(
            position=[0, 0], rows=rows, headers=["TAG", "DESCRIPTION"], row_height=10.0,
        )))

    return make


def test_the_answer_gives_the_real_box_after_the_table_is_rebuilt(place):
    result = place(GrownTable((0.0, -55.5, 0.0), (200.0, 0.0, 0.0)))
    assert result["extents"] == {"min": [0.0, -55.5, 0.0], "max": [200.0, 0.0, 0.0]}
    assert result["width"] == 200.0 and result["height"] == 55.5


def test_rows_that_grew_are_said_with_the_planned_height(place):
    # 3 rows (header + 2) x 10 = 30 planned; AutoCAD built 55.5.
    result = place(GrownTable((0.0, -55.5, 0.0), (200.0, 0.0, 0.0)))
    assert result["planned_height"] == 30.0
    assert "55.5" in result["grew"] and "extents.min" in result["grew"]


def test_a_table_the_planned_size_gets_no_grew(place):
    result = place(GrownTable((0.0, -30.0, 0.0), (200.0, 0.0, 0.0)))
    assert result["height"] == 30.0 and "grew" not in result


def test_a_table_with_no_box_falls_back_to_its_width_and_height(monkeypatch):
    class NoBox(GrownTable):
        Width, Height = 180.0, 42.0

        def GetBoundingBox(self):
            raise RuntimeError("no extents")

    size = annotate.table_size(NoBox(None, None), 30.0)
    assert "extents" not in size
    assert size["width"] == 180.0 and size["height"] == 42.0 and "grew" in size
