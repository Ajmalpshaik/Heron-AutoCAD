"""#317: autocad_add_table sets the alignment per column and the cell margins itself.

Before, a second step in AutoLISP did it, with the Admin padlock and up to 27 s
a table (AutoCAD rebuilding after every cell is the likely cause, not a
measured one).
"""

from __future__ import annotations

import asyncio
import json

import pytest
import pythoncom

from autocad_mcp.tools import annotate

READS = ("GetAlignment", "GetCellAlignment", "GetBoundingBox")
# AutoCAD refusing a call: the one failure no per-cell guard takes (D-100).
BUSY = pythoncom.com_error(-2147418111, "Call was rejected by callee.", None, None)


class Table:
    """Records every write, in order. Reads answer from what was written."""

    def __init__(self, refuse=(), unreadable=(), breaks=None):
        self.__dict__.update(log=[], cells={}, margins={}, refuse=set(refuse),
                             unreadable=set(unreadable), breaks=breaks,
                             Handle="2F", Layer="0", StyleName="Standard")

    def __setattr__(self, name, value):
        if name in self.refuse:
            raise RuntimeError("refused")
        self.log.append(("set", name, value))
        self.__dict__[name] = value

    def __getattr__(self, name):
        if name in ("Width", "Height", "HorzCellMargin", "VertCellMargin"):
            raise AttributeError(name)

        def call(*args):
            if name not in READS:
                self.log.append((name, *args))
            if name in self.refuse:
                raise RuntimeError("refused")
            if name == self.breaks:
                raise BUSY
            if name == "SetCellAlignment":
                self.cells[args[0], args[1]] = args[2]
            if name == "GetCellAlignment":
                if "read" in self.unreadable:
                    raise RuntimeError("cannot read")
                return self.cells.get((args[0], args[1]), 5)
            if name == "GetAlignment":
                return 2
            if name == "GetBoundingBox":
                return (0.0, -30.0, 0.0), (200.0, 0.0, 0.0)
            return None

        return call


class Space:
    def __init__(self, table):
        self.table, self.asked = table, 0

    def AddTable(self, point, rows, columns, row_height, column_width):
        self.asked += 1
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
    def make(table=None, **kw):
        table = table or Table()
        doc = Doc(table)

        async def run(fn):
            return fn()

        monkeypatch.setattr(annotate, "run", run)
        monkeypatch.setattr(annotate, "get_doc", lambda: doc)
        monkeypatch.setattr(annotate, "require_idle", lambda d: None)
        args = {"position": [0, 0], "rows": [["P-01", "Pump", "2"], ["P-02", "Fan", "4"]],
                "headers": ["TAG", "DESCRIPTION", "QTY"], "title": "SCHEDULE", "row_height": 10.0, **kw}
        out = asyncio.run(annotate.autocad_add_table(**args))
        return (out if out.startswith("Error") else json.loads(out)), table, doc.ModelSpace

    return make


def test_without_the_new_options_the_table_is_exactly_todays(place):
    result, table, _ = place(text_height=2.5, text_style="ROMANS")
    assert table.log == [
        ("SetColumnWidth", 0, 30.0), ("SetColumnWidth", 1, 30.0), ("SetColumnWidth", 2, 30.0),
        ("set", "RegenerateTableSuppressed", True),
        ("SetText", 0, 0, "SCHEDULE"),
        ("SetText", 1, 0, "TAG"), ("SetText", 1, 1, "DESCRIPTION"), ("SetText", 1, 2, "QTY"),
        ("SetText", 2, 0, "P-01"), ("SetText", 2, 1, "Pump"), ("SetText", 2, 2, "2"),
        ("SetText", 3, 0, "P-02"), ("SetText", 3, 1, "Fan"), ("SetText", 3, 2, "4"),
        ("SetTextStyle", 7, "ROMANS"), ("SetTextHeight", 7, 2.5),
        ("SetAlignment", 2, 5), ("SetAlignment", 4, 5), ("SetAlignment", 1, 5),
        ("set", "RegenerateTableSuppressed", False),
        ("RecomputeTableBlock", True),
    ]
    assert not {"column_alignments", "horizontal_margin", "vertical_margin", "not_read"} & set(result)


def test_data_cells_take_their_columns_alignment_while_the_rebuild_is_held(place):
    result, table, _ = place(column_alignments=["centre", "Left", "right"])
    names = [entry[0] if entry[0] != "set" else (entry[1], entry[2]) for entry in table.log]
    held, freed = names.index(("RegenerateTableSuppressed", True)), names.index(("RegenerateTableSuppressed", False))
    sets = [i for i, n in enumerate(names) if n == "SetCellAlignment"]
    assert held < min(sets) and max(sets) < freed
    assert min(sets) > max(i for i, n in enumerate(names) if n == "SetAlignment")  # nothing overrides it after
    # Rows 0 (title) and 1 (headings) are left alone; data rows 2 and 3 get 5, 4, 6.
    assert table.cells == {(2, 0): 5, (2, 1): 4, (2, 2): 6, (3, 0): 5, (3, 1): 4, (3, 2): 6}
    assert result["column_alignments"] == ["centre", "left", "right"]
    assert "not_set" not in result and "not_read" not in result


def test_one_word_is_used_for_every_column_and_center_is_accepted(place):
    result, table, _ = place(column_alignments=["center"], title=None, headers=None)
    assert set(table.cells.values()) == {5} and set(table.cells) == {(r, c) for r in (0, 1) for c in range(3)}
    assert result["column_alignments"] == ["centre", "centre", "centre"]


def test_the_margins_are_set_first_and_read_back(place):
    result, table, _ = place(horizontal_margin=1.2, vertical_margin=0)
    assert table.log.index(("set", "HorzCellMargin", 1.2)) > table.log.index(("set", "RegenerateTableSuppressed", True))
    assert table.log.index(("set", "VertCellMargin", 0.0)) < table.log.index(("SetText", 0, 0, "SCHEDULE"))
    assert result["horizontal_margin"] == 1.2 and result["vertical_margin"] == 0.0
    assert not any(e[0] == "SetCellAlignment" for e in table.log)


def test_what_cannot_be_set_or_read_is_named(place):
    result, _, _ = place(Table(refuse={"HorzCellMargin", "SetCellAlignment"}, unreadable={"read"}),
                         horizontal_margin=1.0, column_alignments=["left"])
    assert any(n.startswith("horizontal_margin") for n in result["not_set"])
    assert "alignment of cell 2,0" in result["not_set"]
    assert result["column_alignments"] == [None, None, None] and result["horizontal_margin"] is None
    assert "horizontal_margin" in result["not_read"] and "alignment of column 0" in result["not_read"]


@pytest.mark.parametrize("bad, word", [
    ({"column_alignments": ["left", "right"]}, "3 columns"),
    ({"column_alignments": []}, "3 columns"),
    ({"column_alignments": ["left", "middle", "right"]}, "'middle'"),
    ({"horizontal_margin": -1}, "horizontal_margin"),
    ({"vertical_margin": float("nan")}, "vertical_margin"),
])
def test_bad_values_are_refused_before_anything_is_drawn(place, bad, word):
    out, table, space = place(**bad)
    assert out.startswith("Error") and word in out
    assert space.asked == 0 and table.log == []


def test_the_rebuild_is_released_even_when_the_filling_fails(place):
    table = Table(breaks="SetCellAlignment")
    try:
        out, _, _ = place(table, column_alignments=["left"])
        assert isinstance(out, str)  # an error in words, never a finished table
    except pythoncom.com_error:
        pass  # the fake run() has no retry around it
    assert table.log[-1] == ("set", "RegenerateTableSuppressed", False)
