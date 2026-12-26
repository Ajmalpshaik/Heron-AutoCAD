"""Where autocad_find_text looks and what it says it left out; class names as types; lengths measure leaves out (#388, D-185).

No AutoCAD: the drawing of test_find_and_list.py, with labels, dimensions, tables and blocks of its own.
"""

from __future__ import annotations

import asyncio
from collections import Counter

import pytest
from test_find_and_list import (
    CHAT_TAKES,
    DXF,
    Com,
    answer,
    block,
    chosen,
    line,
    text,
    text_of,
)
from test_find_and_list import cad as listing  # noqa: F401 - a fixture

from autocad_mcp.core import errors
from autocad_mcp.tools import _placed_blocks, _text_places, query, takeoff

DXF.update(AcDbMLeader="MULTILEADER", AcDbTable="ACAD_TABLE", AcDbCircle="CIRCLE", AcDbSpline="SPLINE", AcDbEllipse="ELLIPSE",
           AcDbArc="ARC", AecDbDuct="AEC_WHAT_IT_IS_CALLED", AecDbSpace="AEC_SPACE")  # fmt: skip


def label(handle, words, layer="M-TEXT", **more):
    return Com("AcDbMLeader", handle, layer, TextString=words, LeaderCount=1, GetLeaderLineIndexes=lambda i: (0,),
               GetLeaderLineVertices=lambda n: (10.0, 20.0, 0.0, 30.0, 40.0, 0.0), **more)  # fmt: skip


def dimension(handle, override, layer="M-DIMS", cls="AcDbRotatedDimension"):
    return Com(cls, handle, layer, TextOverride=override, TextPosition=(5.0, 6.0, 0.0), Measurement=3000.0)


def table(handle, rows, layer="M-TABLE"):
    return Com("AcDbTable", handle, layer, Rows=len(rows), Columns=len(rows[0]), InsertionPoint=(7.0, 8.0, 0.0),
               GetText=lambda r, c: rows[r][c])  # fmt: skip


class Definition(list):
    IsLayout = IsXRef = False

    def __init__(self, name, parts, xref=False):
        super().__init__(parts)
        self.Name, self.IsXRef = name, xref

    Count = property(len)

    def Item(self, i):  # noqa: N802
        return self[i]


class Blocks(list):
    Count = property(len)

    def Item(self, key):  # noqa: N802
        return self[key] if isinstance(key, int) else next(b for b in self if b.Name == key)


@pytest.fixture
def cad(listing, monkeypatch):  # noqa: F811
    listing.doc.Blocks = Blocks()
    read = type(listing).__call__

    def counting(self, operation, args):
        if operation != "count_entities":
            return read(self, operation, args)
        self.calls.append((operation, args))
        found = chosen(self.doc.entities, args["filter"])
        return {"total": len(found), "by_class": [list(r) for r in Counter(e.ObjectName for e in found).items()],
                "by_layer": [list(r) for r in Counter(e.Layer for e in found).items()]}  # fmt: skip

    monkeypatch.setattr(type(listing), "__call__", counting)
    monkeypatch.setattr(_placed_blocks, "discard_selection_set", lambda *a: None)
    return listing


def find(words, **more):
    return answer(query.autocad_find_text(query=words, **more))


PLACES = [
    text("T1", "AHU-01"),
    label("L1", "\\A1;AHU-01 SUPPLY"),
    label("L2", "FCU-07", layer="E-TEXT"),
    dimension("D1", "AHU-01 <>"),
    dimension("D2", ""),
    dimension("D3", "AHU-01 arc", cls="AcDbArcDimension"),
    table("S1", [["TAG", "FLOW"], ["AHU-01", "1200"], ["AHU-012", "900"]]),
]


@pytest.mark.parametrize("plugin", [True, False])
def test_labels_dimension_overrides_and_table_cells_are_found_after_the_texts(cad, plugin):
    cad.use(plugin)
    cad.draw(PLACES)
    out = find("ahu-01")
    assert [(m["handle"], m["source"]) for m in out["matches"]] == [
        ("T1", "text"), ("L1", "mleader"), ("D1", "dimension"), ("D3", "dimension"), ("S1", "table"), ("S1", "table")]  # fmt: skip
    assert out["matches"][1] == {"handle": "L1", "type": "mleader", "layer": "M-TEXT", "text": "\\A1;AHU-01 SUPPLY",
                                 "position": [10.0, 20.0, 0.0], "source": "mleader"}  # fmt: skip
    assert out["matches"][2]["position"] == [5.0, 6.0, 0.0]
    assert [m["cell"] for m in out["matches"][4:]] == ["1,0", "2,0"] and out["matches"][4]["position"] == [7.0, 8.0, 0.0]
    assert cad.doc.com_selections == (0 if plugin else 6)  # a selection over COM costs the modeller an undo step
    assert out["searched"] == ["text", "mtext", "attribute", "mleader", "dimension", "table"] and "not_searched" not in out


def test_a_plugin_that_will_not_give_the_labels_is_read_over_com(cad, monkeypatch):
    cad.draw(PLACES)
    monkeypatch.setattr(_text_places, "faster_read", lambda operation, args: {"groups": [[], []]})
    assert find("ahu-01")["total_matching"] == 6 and cad.doc.com_selections == 3


def test_a_block_that_will_not_give_its_attributes_is_said(cad):
    cad.use(False)
    odd = block("B1", "VALVE", attributes=[("TAG", "V-1")])
    odd._p["GetAttributes"] = RuntimeError("no")
    cad.draw([odd])
    out = find("V-1")
    assert out["total_matching"] == 0 and "1 block" in out["not_searched"][0]


def test_a_label_that_went_meanwhile_is_said(cad, monkeypatch):
    cad.draw(PLACES)
    monkeypatch.setattr(_text_places, "faster_read", lambda operation, args: {"groups": [[["GONE", "0"]], [], []]})
    out = find("ahu-01")
    assert out["total_matching"] == 1 and "1 mleader" in out["not_searched"][0]


def test_paging_goes_on_through_every_place(cad):
    cad.draw(PLACES)
    first, second = find("ahu-01", limit=4), find("ahu-01", limit=4, offset=4)
    assert (first["total_matching"], first["next_offset"], second["next_offset"]) == (6, 4, None)
    assert [m["handle"] for m in first["matches"] + second["matches"]] == ["T1", "L1", "D1", "D3", "S1", "S1"]


def test_the_layer_and_the_compact_rows(cad):
    cad.draw(PLACES)
    assert [m["handle"] for m in find("*", match="wildcard", layer="E-*")["matches"]] == ["L2"]
    assert find("AHU-01", compact=True)["rows"][1:] == [
        "L1 | mleader | M-TEXT | 10,20 | AHU-01 SUPPLY", "D1 | dimension | M-DIMS | 5,6 | AHU-01 <>",
        "D3 | dimension | M-DIMS | 5,6 | AHU-01 arc", "S1 | table | M-TABLE | 7,8 | AHU-01 (cell 1,0)",
        "S1 | table | M-TABLE | 7,8 | AHU-012 (cell 2,0)"]  # fmt: skip


def test_words_split_by_formatting_codes_are_found_as_the_eye_reads_them(cad):
    cad.draw([text("T1", "{\\fArial|b1;ROOM}\\P12", cls="AcDbMText"), label("L1", "RO{\\C1;OM} 12")])
    assert [m["handle"] for m in find("room 12")["matches"]] == ["T1", "L1"]


def test_a_label_that_holds_a_block_and_one_that_will_not_be_read_are_said(cad):
    cad.draw([label("L1", "", ContentType=1), label("L2", RuntimeError("no"), ContentType=2), label("L3", "", ContentType=0)])
    said = " ".join(find("x")["not_searched"])
    assert "1 multileader" in said and "block" in said and "1 mleader" in said and "would not be read" in said


def test_a_busy_autocad_is_never_an_unread_label(cad):
    import pythoncom

    cad.draw([label("L1", pythoncom.com_error(-2147418111, "Call was rejected by callee.", None, None))])
    assert errors.is_busy(cad.doc.entities[0]._p["TextString"])
    assert asyncio.run(query.autocad_find_text(query="x")).startswith("Error")


@pytest.mark.parametrize("ask", [{"query": "*", "match": "wildcard"}, {"query": "^$", "match": "regex"}])
def test_a_dimension_without_typed_words_and_an_empty_cell_are_no_match(cad, ask):
    cad.draw([dimension("D1", ""), table("S1", [["", "x"]]), label("L1", "", ContentType=2)])
    cad.doc.Blocks[:] = [Definition("LEGEND", [dimension("D2", "")])]
    out = answer(query.autocad_find_text(**ask))
    assert [m["text"] for m in out["matches"]] == (["x"] if ask["query"] == "*" else [])
    assert out["in_blocks"]["blocks_with_match"] == 0


def test_a_busy_autocad_is_never_a_label_that_went(cad, monkeypatch):
    import pythoncom

    cad.draw(PLACES)

    def busy(doc, handle):
        raise pythoncom.com_error(-2147418111, "Call was rejected by callee.", None, None)

    monkeypatch.setattr(type(cad.doc), "HandleToObject", busy)
    assert asyncio.run(query.autocad_find_text(query="ahu-01")).startswith("Error")


def test_a_very_big_drawing_says_what_was_left(cad, monkeypatch):
    monkeypatch.setattr(_text_places, "MOST_READ", 5)
    cad.draw([dimension(f"{i:X}", "NTS") for i in range(8)] + [table("S1", [["NTS"] * 3] * 3)])
    out = find("nts")
    assert out["total_matching"] == 5
    assert "3 dimensions" in out["not_searched"][0] and "1 table" in out["not_searched"][0] and "layer" in out["not_searched"][0]


# --- text drawn inside blocks ---------------------------------------------------


def with_blocks(cad):
    cad.draw([block("B1", "LEGEND"), block("B2", "LEGEND"), text("T1", "none here")])
    cad.doc.Blocks[:] = [
        Definition("*Model_Space", []),
        Definition("LEGEND", [text("P1", "AHU-01 legend"), table("P2", [["AHU-01"]]), line("P3")]),
        Definition("SITE", [text("P4", "AHU-01")], xref=True),
        Definition("EMPTY", [line("P5")]),
    ]


def test_a_match_only_inside_a_block_is_never_a_plain_nothing_found(cad):
    with_blocks(cad)
    out = find("AHU-01")
    assert out["total_matching"] == 0
    assert (out["in_blocks"]["searched"], out["in_blocks"]["blocks_with_match"], out["in_blocks"]["names"]) == (False, 1, ["LEGEND"])
    assert "in_blocks=true" in out["in_blocks"]["note"] and "xref" in out["in_blocks"]["note"]


def test_nothing_in_the_blocks_either_is_said_and_too_many_to_look_is_said(cad, monkeypatch):
    with_blocks(cad)
    assert find("zzz")["in_blocks"]["blocks_with_match"] == 0
    monkeypatch.setattr("autocad_mcp.tools.text_tools.QUICK_PARTS", 1)
    out = find("AHU-01")["in_blocks"]
    assert out["blocks_with_match"] is None and "was not searched" in out["note"]


def test_in_blocks_looks_there_and_counts_the_copies(cad):
    with_blocks(cad)
    out = find("AHU-01", in_blocks=True)
    assert out["total_matching"] == 0 and "AHU-01" in out["query"]
    inside = out["in_blocks"]
    assert (inside["searched"], inside["match_count"], inside["truncated"]) == (True, 2, False)
    assert inside["blocks"] == [{"block": "LEGEND", "texts": 2, "copies": 2}]
    assert inside["matches"] == [
        {"block": "LEGEND", "part": "P1", "source": "text", "layer": "M-TEXT", "text": "AHU-01 legend"},
        {"block": "LEGEND", "part": "P2", "source": "table", "layer": "M-TABLE", "text": "AHU-01", "cell": "0,0"}]  # fmt: skip


def test_the_layer_holds_inside_a_block_too(cad):
    with_blocks(cad)
    assert find("AHU-01", in_blocks=True, layer="M-TABLE")["in_blocks"]["match_count"] == 1


@pytest.mark.parametrize("compact", [True, False])
def test_a_full_answer_with_blocks_still_fits_the_chat(cad, compact):
    cad.draw([text(f"{i:X}", f"AHU-01 {'x' * 60}") for i in range(500)])
    cad.doc.Blocks[:] = [Definition(f"LEGEND-{n:03}-{'L' * 100}", [text(f"P{n}", "AHU-01 " + "y" * 200)]) for n in range(100)]
    for in_blocks in (True, False):
        said = text_of(query.autocad_find_text(query="AHU-01", limit=500, compact=compact, in_blocks=in_blocks))
        assert len(said) < CHAT_TAKES


@pytest.mark.parametrize("in_blocks", [True, False])
def test_a_text_in_a_block_that_will_not_be_read_is_said(cad, in_blocks):
    cad.doc.Blocks[:] = [Definition("LEGEND", [text("P1", RuntimeError("no")), label("P2", "", ContentType=1)])]
    out = find("AHU-01", in_blocks=in_blocks)["in_blocks"]
    assert "1 text" in out["not_read"] and "1 multileader" in out["not_read"]


def test_a_long_list_of_blocks_is_said_to_be_cut(cad):
    cad.doc.Blocks[:] = [Definition(f"L{n:03}-{'L' * 150}", [text(f"P{n}", "NTS")]) for n in range(60)]
    out = find("NTS", in_blocks=True)["in_blocks"]
    assert out["match_count"] == 60 and out["truncated"]
    assert out["blocks_with_match"] == 60 > len(out["blocks"])


# --- a class name as a type ------------------------------------------------------

PLANT = [line("A1"), Com("AecDbDuct", "A2", "M-DUCT"), Com("AecDbSpace", "A3", "M-DUCT"), Com("AecDbDuct", "A4", "M-DUCT-2")]


@pytest.mark.parametrize("plugin", [True, False])
def test_a_class_an_answer_gave_is_taken_back(cad, plugin):
    cad.use(plugin)
    cad.draw(PLANT)
    assert answer(query.autocad_list_entities(summary_only=True))["by_type"]["AecDbDuct"] == 2
    out = answer(query.autocad_list_entities(entity_type="AecDbDuct"))
    assert [e["handle"] for e in out["entities"]] == ["A2", "A4"] and out["total_matching"] == 2
    assert out["filters"]["entity_type"] == "AecDbDuct" and "type_note" not in out
    out = answer(query.autocad_list_entities(entity_type="AecDbDuct", layer="M-DUCT", summary_only=True))
    assert out == {"total_matching": 1, "by_type": {"AecDbDuct": 1}, "by_layer": {"M-DUCT": 1}}


@pytest.mark.parametrize("plugin", [True, False])
@pytest.mark.parametrize("summary", [True, False])
def test_a_class_that_is_not_there_is_said_not_only_counted_as_none(cad, plugin, summary):
    cad.use(plugin)
    cad.draw(PLANT)
    out = answer(query.autocad_list_entities(entity_type="AecDbDuckt", summary_only=summary))
    assert out["total_matching"] == 0 and "AecDbDuckt" in out["type_note"] and "exactly" in out["type_note"]
    assert cad.doc.com_selections == (0 if plugin else 1)


@pytest.mark.parametrize("rows, total", [([["", 1], ["AcDbLine", 1]], 2), ([["AcDbLine", 1]], 5), ([["AcDbProxyEntity", 1]], 1)])
def test_a_none_from_the_plugin_is_believed_only_when_every_object_said_its_class(rows, total):
    assert query._of_one_class({"total": total, "by_class": rows, "by_layer": []}, "AecDbDuct") is None
    assert query._of_one_class({"total": 1, "by_class": [["AcDbLine", 1]], "by_layer": []}, "AecDbDuct") == {"total": 0}


@pytest.mark.parametrize("name", ["doors", "Feedback", "aecdbduct", "AecDb*", "AecDb"])
def test_what_is_no_type_and_no_class_is_still_refused(cad, name):
    said = asyncio.run(query.autocad_list_entities(entity_type=name))
    assert said.startswith("Error") and "AecDbDuct" in said


# --- autocad_measure ---------------------------------------------------------------


def test_measure_says_which_curves_are_not_in_the_total_length(cad, monkeypatch):
    curves = {
        "A1": Com("AcDbLine", "A1", Length=1000.0), "A2": Com("AcDbCircle", "A2", Area=7.0, Circumference=9.0),
        "A3": Com("AcDbCircle", "A3", Area=7.0, Circumference=9.0), "A4": Com("AcDbSpline", "A4", Area=1.0), "A5": text("A5", "x"),
    }  # fmt: skip
    monkeypatch.setattr(query, "resolve_handle", lambda doc, handle: curves[handle])
    out = answer(query.autocad_measure(handles=list(curves)))
    assert out["total_length"] == 1000.0 and out["counted_length"] == 1  # as before: a circle never added its length
    assert out["length_not_counted"] == {"circle": 2, "spline": 1} and "autocad_total_length" in out["length_note"]
    assert "open polyline" in out["note"]
    out = answer(query.autocad_measure(handles=["A1", "A5"]))
    assert "length_not_counted" not in out and "length_note" not in out


# --- a layer or a block with a wildcard character in its name (#379) -----------------


class Table(list):
    def Item(self, name):  # noqa: N802
        return next(row for row in self if row.Name.casefold() == str(name).casefold())


@pytest.fixture
def dotted(cad, monkeypatch):
    """Layer M.DUCT beside M-DUCT, block DOOR.1 beside DOOR-1: '.' is a wildcard to AutoCAD's filter."""
    named = lambda *names: Table(type("Row", (), {"Name": n}) for n in names)  # noqa: E731
    cad.doc.Layers = named("0", "M.DUCT", "M-DUCT")
    cad.doc.Blocks = type("Blocks", (Table,), {"Count": 0})(named("DOOR.1", "DOOR-1"))

    async def run(fn):
        return fn()

    monkeypatch.setattr(takeoff, "run", run)
    monkeypatch.setattr(takeoff, "get_doc", lambda: cad.doc)
    cad.draw([line("A1", "M.DUCT"), line("A2", "M-DUCT"), line("A3", "M-DUCT"), text("T1", "NTS", "M.DUCT"), text("T2", "NTS", "M-DUCT"),
              label("L1", "NTS", "M.DUCT"), label("L2", "NTS", "M-DUCT"),
              block("B1", "DOOR.1", layer="M.DUCT"), block("B2", "DOOR-1", layer="M-DUCT")])  # fmt: skip
    return cad


@pytest.mark.parametrize("plugin", [True, False])
def test_a_layer_that_exists_is_that_layer_alone(dotted, plugin):
    dotted.use(plugin)
    listed = answer(query.autocad_list_entities(layer="m.duct"))
    assert [e["handle"] for e in listed["entities"]] == ["A1", "T1", "L1", "B1"]
    counted = answer(query.autocad_list_entities(layer="M.DUCT", summary_only=True))
    assert counted["by_layer"] == {"M.DUCT": 4}
    assert [m["handle"] for m in find("NTS", layer="M.DUCT")["matches"]] == ["T1", "L1"]
    dotted.use(False)  # this stand-in has no plug-in read of lengths
    assert answer(query.autocad_measure(layer="M.DUCT"))["entity_count"] == 4
    assert [r["count"] for r in answer(takeoff.autocad_total_length(layer="M.DUCT"))["rows"]] == [1]
    assert answer(takeoff.autocad_count_blocks(layer="M.DUCT"))["total"] == 1


def test_the_wildcards_work_as_before(dotted):
    assert answer(query.autocad_list_entities(layer="M?DUCT", summary_only=True))["total_matching"] == 9
    assert answer(query.autocad_list_entities(layer="~M.DUC", summary_only=True))["total_matching"] == 9  # no such layer: a pattern
    assert len(find("NTS", layer="M*")["matches"]) == 4


def test_the_plugin_gets_the_layer_as_a_plain_name_too(dotted, monkeypatch):
    sent = []
    for module in (query, takeoff):
        monkeypatch.setattr(module, "faster_read", lambda operation, args: sent.append(args["filter"]))
    query._measure_layer(dotted.doc, "M.DUCT", model_only=True)
    takeoff._plugin_refs("M.DUCT", nested=False)
    assert sent == [[[8, "M`.DUCT"], [410, "Model"]], [[0, "INSERT"], [8, "M`.DUCT"]]]


@pytest.mark.parametrize("plugin", [True, False])
def test_a_block_that_exists_is_that_block_alone(dotted, plugin):
    dotted.use(plugin)
    assert [e["handle"] for e in answer(query.autocad_list_entities(block_name="door.1"))["entities"]] == ["B1"]
    assert answer(query.autocad_list_entities(block_name="DOOR?1", summary_only=True))["total_matching"] == 2


def test_the_text_in_blocks_keeps_to_that_layer(dotted):
    dotted.doc.Blocks = Blocks([Definition("LEGEND", [text("P1", "KEY", "M.DUCT"), text("P2", "KEY", "M-DUCT")])])
    assert find("KEY", layer="M.DUCT", in_blocks=True)["in_blocks"]["match_count"] == 1


# --- an object that will not say its class ---------------------------------------------


@pytest.mark.parametrize("name, listed", [("AecDbDuct", 2), ("AecDbDuckt", 0)])
def test_an_object_that_will_not_say_its_class_is_not_given_as_a_duct(cad, monkeypatch, name, listed):
    cad.use(False)

    class Shy:
        Handle = "A9"

        @property
        def ObjectName(self):  # noqa: N802
            raise RuntimeError("no")

    monkeypatch.setattr(query, "select_filtered", lambda *a, **k: FakeSet([*PLANT, Shy()]))
    out = answer(query.autocad_list_entities(entity_type=name))
    assert out["total_matching"] == listed and "1 object" in out["type_note"]


class FakeSet(list):
    Count = property(len)

    def Item(self, i):  # noqa: N802
        return self[i]
