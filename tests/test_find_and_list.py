"""Finding and listing objects (#301, #303, #304, #308, #311, #312, D-168), no AutoCAD.

The fake drawing filters as AutoCAD does, on the stored name (DXF 2, *U12 for a
changed dynamic copy); the real select_filtered runs over it. Where the plug-in
has a faster read the tool runs both ways and the two answers are compared.
"""

from __future__ import annotations

import asyncio
import json

import pytest

from autocad_mcp.acad import answer_size
from autocad_mcp.acad.entities import (
    OBJECT_NAME_MAP,
    describe,
    short_row,
    short_type_name,
)
from autocad_mcp.acad.selection import (
    CLASS_DXF_NAMES,
    ENTITY_TYPE_ALIASES,
    block_name_filter,
    block_name_matches,
    dxf_type_for,
    known_type,
    literal_pattern,
    wildcard_match,
)
from autocad_mcp.core.bridge import OLD_PLUGIN, READS_1_9_SINCE, BridgeRefused
from autocad_mcp.core.errors import AutocadError
from autocad_mcp.tools import _shared, blocks, query

# What a chat takes: 25,000 tokens, and coordinates run to about two characters each.
CHAT_TAKES = 45_000


class Com:
    """A fake COM object: only what is given exists; an exception given as a value is raised."""

    def __init__(self, cls, handle="1", layer="0", **props):
        self.__dict__.update({"_p": {"ObjectName": cls, "Handle": handle, "Layer": layer, **props}})

    def __getattr__(self, name):
        props = self.__dict__["_p"]
        if name not in props:
            raise AttributeError(name)
        if isinstance(props[name], Exception):
            raise props[name]
        return props[name]


DXF = {**CLASS_DXF_NAMES, "AcDbLine": "LINE", "AcDbBlockReference": "INSERT", "AcDbText": "TEXT", "AcDbMText": "MTEXT",
       "AcDb3dSolid": "3DSOLID", "AcDbSolid": "SOLID", "AcDbPolyline": "LWPOLYLINE", "AcDbLeader": "LEADER",
       "AcDbHatch": "HATCH", "AcDbArcDimension": "ARC_DIMENSION", "AcDbRotatedDimension": "DIMENSION"}


def chosen(entities, pairs):
    """AutoCAD's own filter: the DXF type, and the names as the drawing stores them."""
    out = []
    for e in entities:
        have = {0: DXF[e.ObjectName], 8: e.Layer, 2: e._p.get("Name", e._p.get("PatternName", ""))}
        if all(code == 410 or wildcard_match(value, have[code]) for code, value in pairs):
            out.append(e)
    return out


# The kinds the plug-in has no text read for: always looked through over COM, so not a fall-back (#388).
OVER_COM_ONLY = {"MCP_FIND_mleader", "MCP_FIND_dimension", "MCP_FIND_table"}


class SelectionSet:
    def __init__(self, doc, name=""):
        self.doc, self.found, self.name = doc, [], name

    @property
    def Count(self):  # noqa: N802 - COM's names from here on
        return len(self.found)

    def Item(self, i):  # noqa: N802
        return self.found[i]

    def Clear(self):  # noqa: N802
        self.found = []

    def Select(self, mode, p1=None, p2=None, codes=None, values=None):  # noqa: N802
        self.doc.com_selections += self.name not in OVER_COM_ONLY
        pairs = [] if codes is None else list(zip(codes.value, values.value, strict=True))
        self.found = chosen(self.doc.entities, pairs)


class Doc:
    def __init__(self, entities=()):
        self.entities, self.com_selections, self.regens = list(entities), 0, 0
        self.sets, self.vars = {}, {"INSUNITS": 4, "TILEMODE": 1}
        self.PickfirstSelectionSet = SelectionSet(self)
        self.PickfirstSelectionSet.found = self.entities

    @property
    def SelectionSets(self):  # noqa: N802
        doc = self

        class Sets:
            def Item(self, name):  # noqa: N802
                return doc.sets[name]

            def Add(self, name):  # noqa: N802
                return doc.sets.setdefault(name, SelectionSet(doc, name))

        return Sets()

    @property
    def ModelSpace(self):  # noqa: N802
        return type("Space", (), {"Count": len(self.entities)})

    def GetVariable(self, name):  # noqa: N802
        return self.vars[name]

    def Regen(self, which):  # noqa: N802
        self.regens += 1

    def HandleToObject(self, handle):  # noqa: N802
        return next(e for e in self.entities if e.Handle == handle)


class Plugin:
    """The plug-in's reads, as BlockReads.cs and EntityReads.cs answer them."""

    def __init__(self, doc):
        self.doc, self.calls, self.fail, self.box = doc, [], None, None

    def __call__(self, operation, args):
        self.calls.append((operation, json.loads(json.dumps(args))))
        if self.fail:
            raise self.fail
        if operation == "entity_extents":
            return {"total": len(self.doc.entities), "measured": 1, "min": self.box and self.box[0], "max": self.box and self.box[1]}
        if operation == "block_attributes":
            return {"blocks": [[e.Handle, e.Name, e._p.get("EffectiveName", e.Name), e.Layer, [0, 0, 0], "Model", False, []]
                               for e in chosen(self.doc.entities, args["filter"])]}
        if operation == "entity_texts":
            groups = []
            for pairs in args["filters"]:
                rows = []
                for e in chosen(self.doc.entities, pairs):
                    if e.ObjectName == "AcDbBlockReference":
                        attributes = [[a.TagString, a.TextString, False, False] for a in e.GetAttributes()]
                        rows.append([e.Handle, e.Layer, None, list(e.InsertionPoint), e.Name, attributes])
                    else:
                        rows.append([e.Handle, e.Layer, e.TextString, list(e.InsertionPoint), None, None])
                groups.append(rows)
            return {"groups": groups}
        raise BridgeRefused(OLD_PLUGIN)


@pytest.fixture
def cad(monkeypatch):
    doc = Doc()
    plugin = Plugin(doc)
    plugin.doc = doc

    async def run(fn):
        return fn()

    def draw(entities):
        doc.entities[:] = entities

    monkeypatch.setattr(query, "run", run)
    monkeypatch.setattr(query, "get_doc", lambda: doc)
    monkeypatch.setattr(_shared, "plugin_version", lambda: READS_1_9_SINCE)
    plugin.draw = draw
    plugin.use = lambda on: monkeypatch.setattr(_shared, "plugin_runner", (lambda: plugin) if on else (lambda: None))
    plugin.use(True)
    return plugin


def text_of(coro) -> str:
    text = asyncio.run(coro)
    assert not text.startswith("Error"), text
    return text


def answer(coro) -> dict:
    return json.loads(text_of(coro))


def both(cad, make) -> dict:
    cad.use(True)
    by_plugin = text_of(make())
    assert cad.calls and cad.doc.com_selections == 0
    cad.use(False)
    by_com = text_of(make())
    assert cad.doc.com_selections > 0
    cad.doc.com_selections = 0
    cad.use(True)
    assert by_plugin == by_com
    return json.loads(by_plugin)


def block(handle, name, real=None, layer="M-EQUIP", attributes=()):
    attrs = tuple(Com("AcDbAttribute", TagString=t, TextString=v) for t, v in attributes)
    return Com("AcDbBlockReference", handle, layer, Name=name, EffectiveName=real or name, InsertionPoint=(1.0, 2.0, 0.0),
               Rotation=0.0, XScaleFactor=1.0, YScaleFactor=1.0, ZScaleFactor=1.0, HasAttributes=bool(attrs),
               GetAttributes=lambda: attrs)


def line(handle, layer="PIPE"):
    return Com("AcDbLine", handle, layer, Color=256, Linetype="ByLayer", StartPoint=(0.0, 0.0, 0.0),
               EndPoint=(3000.0, 1234.567891, 0.0), Length=3244.123456, Angle=0.39)


def text(handle, value, layer="M-TEXT", cls="AcDbText"):
    return Com(cls, handle, layer, TextString=value, InsertionPoint=(1200.0, 350.5, 0.0), Height=2.5, Rotation=0.0)


# ---- #301: blocks by their real name --------------------------------------------

BLOCKS = [
    block("A1", "DOOR"),
    line("A2"),
    block("A3", "*U12", "DOOR", layer="A-DOOR"),
    block("A4", "*U13", "DOOR"),
    block("A5", "*U14", "WINDOW"),
    block("A6", "*U15"),  # an anonymous block that is no dynamic copy
    block("A7", "DOOR-2"),
    block("A8", "VALVE#1"),
]


class TestBlocksByRealName:
    def handles(self, cad, name, **more):
        out = both(cad, lambda: query.autocad_list_entities(block_name=name, **more))
        return [e["handle"] for e in out["entities"]], out

    def test_a_dynamic_blocks_changed_copies_are_found(self, cad):
        cad.draw(BLOCKS)
        handles, out = self.handles(cad, "door")
        assert handles == ["A1", "A3", "A4"] and out["total_matching"] == 3
        assert [e["block_name"] for e in out["entities"]] == ["DOOR"] * 3
        assert "stored_name" not in out["entities"][0] and out["entities"][1]["stored_name"] == "*U12"

    @pytest.mark.parametrize(("name", "found"), [
        ("DOOR*", ["A1", "A3", "A4", "A7"]), ("WINDOW", ["A5"]), ("DOOR,WINDOW", ["A1", "A3", "A4", "A5"]),
        ("VALVE#1", ["A8"]), ("NOTHING", []), ("*U12", ["A3"]), ("`*U*", ["A3", "A4", "A5", "A6"]),
        ("*U15", ["A6"]), ("~DOOR*", ["A5", "A6", "A8"]),
    ])
    def test_names_and_wildcards(self, cad, name, found):
        cad.draw(BLOCKS)
        assert self.handles(cad, name)[0] == found

    def test_with_a_layer_and_paging_the_totals_hold(self, cad):
        cad.draw(BLOCKS)
        assert self.handles(cad, "DOOR", layer="A-*")[0] == ["A3"]
        handles, out = self.handles(cad, "DOOR", limit=1, offset=1)
        assert handles == ["A3"]
        assert (out["total_matching"], out["count"], out["has_more"], out["next_offset"]) == (3, 1, True, 2)

    def test_the_summary_counts_them(self, cad):
        cad.draw(BLOCKS)
        out = both(cad, lambda: query.autocad_list_entities(block_name="DOOR", summary_only=True))
        assert out == {"total_matching": 3, "by_type": {"block": 3}, "by_layer": {"M-EQUIP": 2, "A-DOOR": 1}}
        assert both(cad, lambda: query.autocad_list_entities(block_name="NO", summary_only=True))["by_type"] == {}

    @pytest.mark.parametrize("fail", [BridgeRefused(OLD_PLUGIN), AutocadError("AutoCAD refused it. Nothing was changed.")])
    def test_an_older_plugin_is_read_over_com(self, cad, fail):
        cad.draw(BLOCKS)
        cad.fail = fail
        assert answer(query.autocad_list_entities(block_name="DOOR"))["total_matching"] == 3

    def test_the_type_is_still_kept_for_other_objects(self, cad):
        # A hatch's pattern name is DXF 2 as well: the name filter works on it as before.
        cad.draw([*BLOCKS, Com("AcDbHatch", "H1", "0", PatternName="ANSI31", Area=1.0, NumberOfLoops=1)])
        assert answer(query.autocad_list_entities(entity_type="hatch", block_name="ANSI*"))["total_matching"] == 1
        assert answer(query.autocad_list_entities(entity_type="line", block_name="DOOR"))["total_matching"] == 0

    def test_sync_attributes_own_wider_filter_still_works(self, cad):
        # blocks._inserts passes "NAME,`*U*" and keeps the real name itself: it must still see every copy.
        cad.draw(BLOCKS)
        assert [found["handle"] for found in blocks._inserts(cad.doc, "DOOR")] == ["A1", "A3", "A4"]

    def test_a_block_that_will_not_say_its_name_is_left_out(self, cad):
        cad.use(False)
        cad.draw([block("A1", "DOOR"), block("B2", "*U1", "DOOR")])
        cad.doc.entities[1]._p["EffectiveName"] = RuntimeError("no")
        out = answer(query.autocad_list_entities(block_name="DOOR"))
        assert [e["handle"] for e in out["entities"]] == ["A1"]


class TestWildcards:
    @pytest.mark.parametrize(("pattern", "value", "hit"), [
        ("DN*", "dn50", True), ("DN*", "xDN50", False), ("##x##", "10X20", True), ("##x##", "1x20", False),
        ("@@", "ab", True), ("@@", "a1", False), ("A.B", "A-B", True), ("A.B", "AXB", False), ("?", "", False),
        ("[abc]1", "B1", True), ("[~abc]1", "b1", False), ("[~abc]1", "d1", True), ("[a-c]1", "b1", True),
        ("[a-c]1", "-1", False), ("[-a]1", "-1", True), ("~DN*", "DN5", False), ("~DN*", "PN5", True),
        ("A,B*", "bcd", True), ("A`,B", "A,B", True), ("A`*", "A*", True), ("A`*", "AB", False),
        ("[a,b]", ",", True), ("A[", "a[", True), ("(x)+", "(x)+", True), ("[z-a]", "b", False), ("", "x", False),
        ("*", "", True), ("*", "two\nlines", True),
    ])
    def test_it_reads_as_autocad_does(self, pattern, value, hit):
        assert wildcard_match(pattern, value) is hit

    @pytest.mark.parametrize("name", ["DOOR", "A#1", "A.1 [x]", "~TMP", "A-B", "É@"])
    def test_a_literal_pattern_matches_only_that_name(self, name):
        assert wildcard_match(literal_pattern(name), name) and not wildcard_match(literal_pattern(name), name + "1")
        assert block_name_matches(name, name)

    def test_the_first_sieve_lets_every_changed_copy_in(self):
        assert block_name_filter(" DOOR ") == "DOOR,`*U*"
        assert block_name_filter("A#1") == "A#1,A`#1,`*U*"
        for stored in ("DOOR", "*U7", "*u123"):
            assert wildcard_match(block_name_filter("DOOR"), stored)
        assert not wildcard_match(block_name_filter("DOOR"), "WINDOW")


# ---- #312: a type name reported is a type name accepted --------------------------

class TestTypeNames:
    # DXF names from Autodesk's DXF reference, where they are not the class name in capitals.
    DXF_OF = {"polyline": "LWPOLYLINE", "polyline2d": "POLYLINE", "polyline3d": "POLYLINE", "block": "INSERT",
              "multiline": "MLINE", "mleader": "MULTILEADER", "table": "ACAD_TABLE", "3dsolid": "3DSOLID"}

    @pytest.mark.parametrize("cls", sorted(OBJECT_NAME_MAP))
    def test_every_reported_name_goes_back_in(self, cls):
        name = short_type_name(cls)
        assert name in ENTITY_TYPE_ALIASES and known_type(name) and known_type(name.upper())
        assert dxf_type_for(name) == dxf_type_for(cls) == self.DXF_OF.get(name, name.upper())

    @pytest.mark.parametrize("cls", sorted(CLASS_DXF_NAMES))
    def test_a_class_without_a_short_name_too(self, cls):
        assert short_type_name(cls) == cls and known_type(cls) and dxf_type_for(cls) == CLASS_DXF_NAMES[cls]

    def test_solid_stays_the_flat_one(self, cad):
        cad.draw([Com("AcDbSolid", "S1"), Com("AcDb3dSolid", "S2"), Com("AcDbFace", "S3")])
        for asked, handle, reported in (("solid", "S1", "solid"), ("3dsolid", "S2", "3dsolid"), ("AcDbFace", "S3", "AcDbFace")):
            out = answer(query.autocad_list_entities(entity_type=asked))
            assert [(e["handle"], e["type"]) for e in out["entities"]] == [(handle, reported)]

    def test_every_dimension_class_is_a_dimension(self, cad):
        cad.draw([Com("AcDbArcDimension", "D1"), Com("AcDbRotatedDimension", "D2"), line("L1")])
        assert answer(query.autocad_list_entities(entity_type="dimension"))["total_matching"] == 2

    def test_an_unknown_word_is_still_refused_with_the_list(self, cad):
        said = asyncio.run(query.autocad_list_entities(entity_type="widget"))
        assert said.startswith("Error") and "3dsolid" in said and "multiline" in said


# ---- #303: leaders ----------------------------------------------------------------

ARROW = (10.0, 20.0, 0.0, 30.0, 40.0, 0.0, 50.0, 40.0, 0.0)


def leader(annotation, handle="L1"):
    return Com("AcDbLeader", handle, "M-TEXT", Coordinates=ARROW, Annotation=annotation, GetBoundingBox=lambda: ((0, 0, 0), (1, 1, 0)))


class TestLeaders:
    def test_the_points_and_the_text_it_is_attached_to(self):
        info = describe(leader(text("T1", "DN50", cls="AcDbMText")))
        assert info["arrow_point"] == [10.0, 20.0, 0.0] and info["vertex_count"] == 3
        assert info["vertices"][-1] == [50.0, 40.0, 0.0]
        assert info["attached_text"] == {"handle": "T1", "type": "mtext", "text": "DN50"}
        assert short_row(info) == 'L1 | leader | M-TEXT | 10,20 > 30,40 > 50,40, attached to mtext T1 "DN50"'

    def test_attached_to_a_block_or_a_tolerance(self):
        assert describe(leader(block("B1", "*U3", "TAG")))["attached_text"] == {"handle": "B1", "type": "block", "block_name": "TAG"}
        assert describe(leader(Com("AcDbFcf", "F1", TextString="x")))["attached_text"]["type"] == "AcDbFcf"

    def test_nothing_attached_is_null_and_says_what_it_does_not_prove(self, cad):
        cad.draw([leader(None), text("T1", "DN50")])
        info = answer(query.autocad_get_entity(handle="L1"))
        assert info["attached_text"] is None and "attached_text_unread" not in info
        assert "not proof" in info["attached_text_note"]
        assert answer(query.autocad_list_entities(entity_type="leader", compact=True))["rows"][0].endswith("no text attached")

    @pytest.mark.parametrize("annotation", [RuntimeError("erased"), Com("AcDbMText", RuntimeError("eWasErased"))])
    def test_a_link_that_cannot_be_read_is_not_called_no_text(self, cad, annotation):
        cad.draw([leader(annotation)])
        info = answer(query.autocad_get_entity(handle="L1"))
        assert info["attached_text"] is None and "may have been erased" in info["attached_text_unread"]
        assert "attached_text_note" not in info and short_row(info).endswith("attached text not readable")

    def test_a_multileader_gives_its_lines_and_its_text(self):
        lines = {0: (4, 5), 2: (7,)}  # leader 1 was removed: AutoCAD leaves the gap

        def indexes(i):
            if i not in lines:
                raise RuntimeError("no such leader")
            return lines[i]

        points = {4: (0.0, 0.0, 0.0, 5.0, 5.0, 0.0), 5: (1.0, 0.0, 0.0, 5.0, 5.0, 0.0), 7: (9.0, 9.0, 0.0, 5.0, 5.0, 0.0)}
        ml = Com("AcDbMLeader", "ML", LeaderCount=2, GetLeaderLineIndexes=indexes, GetLeaderLineVertices=points.__getitem__,
                 ContentType=2, TextString="AHU-01")
        info = describe(ml)
        assert info["arrow_points"] == [[0.0, 0.0, 0.0], [1.0, 0.0, 0.0], [9.0, 9.0, 0.0]]
        assert len(info["leader_lines"]) == 3 and info["text"] == "AHU-01" and info["content"] == "text"
        assert short_row(info) == 'ML | mleader | 0 | arrow 0,0 and 1,0 and 9,9 "AHU-01"'

    def test_a_multileader_with_a_block(self):
        info = describe(Com("AcDbMLeader", "ML", LeaderCount=0, ContentType=1, ContentBlockName="_TagCircle"))
        assert info["block_name"] == "_TagCircle" and "text" not in info and info["leader_lines"] == []


# ---- #311: a listing the chat can always read -------------------------------------

class TestAListingFits:
    def test_a_small_page_is_as_it_was(self, cad):
        cad.draw([line("A1"), line("A2")])
        out = answer(query.autocad_list_entities(layer="PIPE"))
        assert list(out) == ["total_matching", "count", "offset", "has_more", "next_offset", "filters", "entities"]
        assert out["count"] == 2 and out["next_offset"] is None and out["entities"][0]["length"] == 3244.123456

    def test_a_long_page_stops_and_says_where_to_go_on(self, cad):
        cad.draw([line(f"{i:X}") for i in range(1200)])
        seen, offset = [], 0
        while offset is not None:
            said = text_of(query.autocad_list_entities(limit=500, offset=offset))
            assert len(said) < CHAT_TAKES
            out = json.loads(said)
            assert out["total_matching"] == 1200 and out["count"] == len(out["entities"]) >= 50
            assert ("size_note" in out) == (out["count"] < min(500, 1200 - offset))
            seen += [e["handle"] for e in out["entities"]]
            offset = out["next_offset"]
        assert seen == [f"{i:X}" for i in range(1200)]

    def test_compact_gives_one_line_each_and_five_hundred_fit(self, cad):
        cad.draw([line(f"{i:X}") for i in range(600)])
        said = text_of(query.autocad_list_entities(limit=500, compact=True))
        out = json.loads(said)
        assert len(said) < CHAT_TAKES and out["count"] == 500 and out["next_offset"] == 500
        assert "entities" not in out and out["rows"][1] == "1 | line | PIPE | 0,0 > 3000,1234.5679"
        assert out["columns"] == "handle | type | layer | main points"

    def test_compact_without_geometry(self, cad):
        cad.draw([line("A1")])
        out = answer(query.autocad_list_entities(compact=True, include_geometry=False))
        assert out["rows"] == ["A1 | line | PIPE"] and out["columns"] == "handle | type | layer"

    def poly(self, points, handle="P1"):
        return Com("AcDbPolyline", handle, "PIPE", Coordinates=tuple(float(i) for i in range(points * 2)), Closed=False, Length=1.0)

    def test_one_object_too_long_for_an_answer_is_cut_and_says_so(self, cad):
        cad.draw([self.poly(9000), line("A1")])
        said = text_of(query.autocad_list_entities())
        out = json.loads(said)
        cut = out["entities"][0]["cut"]["vertices"]
        assert len(said) < CHAT_TAKES and cut["of"] == 9000 and cut["shown"] == len(out["entities"][0]["vertices"]) > 100
        assert out["next_offset"] == 1 and out["entities"][0]["vertex_count"] == 9000
        cad.doc.entities[0]._p["GetBoundingBox"] = lambda: ((0, 0, 0), (1, 1, 0))
        said = text_of(query.autocad_get_entity(handle="P1"))
        assert len(said) < CHAT_TAKES and json.loads(said)["cut"]["vertices"]["of"] == 9000

    def test_an_object_that_fits_is_never_cut(self, cad):
        cad.draw([self.poly(50)])
        assert "cut" not in answer(query.autocad_get_entity(handle="P1"))

    def test_a_long_layer_summary_is_cut(self, cad):
        cad.use(False)
        cad.draw([line(f"{i:X}", f"LAYER-WITH-A-LONG-NAME-{i:05}") for i in range(3000)])
        said = text_of(query.autocad_list_entities(summary_only=True))
        assert len(said) < CHAT_TAKES and json.loads(said)["cut"]["by_layer"]["of"] == 3000

    def test_the_selection_keeps_every_handle(self, cad):
        cad.draw([line(f"{i:X}") for i in range(400)])
        said = text_of(query.autocad_get_selection(limit=400))
        out = json.loads(said)
        assert len(said) < CHAT_TAKES and out["count"] == len(out["handles"]) == 400
        assert out["truncated"] and 50 < len(out["entities"]) < 400 and "size_note" in out

    def test_a_small_selection_is_as_it_was(self, cad):
        cad.draw([line("A1"), self.poly(9000)])
        cad.doc.entities.pop()
        assert list(answer(query.autocad_get_selection())) == ["count", "truncated", "handles", "entities"]

    def test_the_size_is_counted_as_the_answer_writes_it(self):
        row = {"a": [1, 2], "t": "Ø\n"}
        whole = json.dumps({"rows": [row, row]}, indent=2)
        one = json.dumps({"rows": [row]}, indent=2)
        assert answer_size.size_in_answer(row, 2) == len(whole) - len(one)


# ---- #304: find_text ----------------------------------------------------------------

TEXTS = [
    text("T1", "DN50"),
    text("T2", "SUPPLY DN50"),
    text("T3", "DN100", layer="E-TEXT"),
    text("T4", "{\\fArial|b1;DN65}", cls="AcDbMText"),
    block("B1", "*U7", "PIPE-TAG", attributes=[("NOTE", "x"), ("SIZE", "DN80")]),
]


class TestFindText:
    def found(self, cad, **args):
        return both(cad, lambda: query.autocad_find_text(**args))

    def test_the_plain_search_is_as_it_was(self, cad):
        cad.draw(TEXTS)
        out = self.found(cad, query="dn50")
        assert [m["handle"] for m in out["matches"]] == ["T1", "T2"]
        assert out["matches"][0] == {"handle": "T1", "type": "text", "layer": "M-TEXT", "text": "DN50",
                                     "position": [1200.0, 350.5, 0.0], "source": "text"}
        assert (out["count"], out["truncated"], out["total_matching"], out["next_offset"]) == (2, False, 2, None)

    @pytest.mark.parametrize(("args", "handles"), [
        ({"query": "DN*", "match": "wildcard"}, ["T1", "T3", "T4", "B1"]),
        ({"query": "DN##", "match": "wildcard"}, ["T1", "T4", "B1"]),
        ({"query": "^DN ?50$", "match": "regex"}, ["T1"]),
        ({"query": "DN", "layer": "E-*"}, ["T3"]),
        ({"query": "DN*", "match": "wildcard", "include_attributes": False}, ["T1", "T3", "T4"]),
        ({"query": "DN*"}, []),
    ])
    def test_wildcards_regular_expressions_and_a_layer(self, cad, args, handles):
        cad.draw(TEXTS)
        assert [m["handle"] for m in self.found(cad, **args)["matches"]] == handles

    def test_compact_rows_and_the_tags_real_block(self, cad):
        cad.draw(TEXTS)
        out = self.found(cad, query="DN*", match="wildcard", compact=True)
        assert out["rows"][2:] == ["T4 | mtext | M-TEXT | 1200,350.5 | DN65",
                                   "B1 | block | M-EQUIP | 1,2 | DN80 (SIZE of PIPE-TAG)"]
        assert out["columns"] == "handle | type | layer | position | text" and "matches" not in out
        assert self.found(cad, query="DN80")["matches"][0]["block_name"] == "PIPE-TAG"

    def test_paging(self, cad):
        cad.draw(TEXTS)
        out = self.found(cad, query="DN", limit=2, offset=2)
        assert [m["handle"] for m in out["matches"]] == ["T3", "T4"]
        assert (out["total_matching"], out["truncated"], out["next_offset"]) == (5, True, 4)

    def test_432_matches_fit_the_chat(self, cad):
        cad.draw([text(f"{i:X}", "\\U+2205110 CHWS") for i in range(432)])
        said = text_of(query.autocad_find_text(query="110", limit=500))
        out = json.loads(said)
        assert len(said) < CHAT_TAKES and out["total_matching"] == 432 and out["truncated"]
        assert out["next_offset"] == out["count"] and "compact=true" in out["size_note"]
        said = text_of(query.autocad_find_text(query="110", limit=500, compact=True))
        assert len(said) < CHAT_TAKES and json.loads(said)["count"] == 432

    def test_a_bad_regular_expression_is_said(self, cad):
        assert "regular expression" in asyncio.run(query.autocad_find_text(query="(", match="regex"))


# ---- #308: the whole drawing's extents ------------------------------------------------

class TestExtentsNow:
    OLD = {"EXTMIN": (-100.0, -100.0, 0.0), "EXTMAX": (109342.0, 115499.0, 16613.0)}
    NOW = ([-100.0, -50.0, 0.0], [104857.0, 115000.0, 2.66])

    def test_after_an_erase_it_is_the_box_of_what_is_there(self, cad):
        cad.draw([line("A1")])
        cad.doc.vars.update(self.OLD)
        cad.box = self.NOW
        out = answer(query.autocad_get_extents())
        assert cad.calls == [("entity_extents", {"filter": [[410, "Model"]]})]
        assert out["max"] == [104857.0, 115000.0, 2.66] and out["entity_count"] == 1 and out["scope"] == "whole drawing"
        assert "ZOOM Extents" in out["note"] and "16613" in out["note"] and cad.doc.regens == 0

    def test_no_note_when_autocads_own_box_agrees(self, cad):
        cad.draw([line("A1")])
        cad.doc.vars.update({"EXTMIN": self.NOW[0], "EXTMAX": self.NOW[1]})
        cad.box = self.NOW
        assert "note" not in answer(query.autocad_get_extents())
        # On a sheet EXTMIN is the sheet's: not compared.
        cad.doc.vars.update({**self.OLD, "TILEMODE": 0})
        assert "note" not in answer(query.autocad_get_extents())

    def test_what_a_frozen_layer_adds_is_said(self, cad):
        cad.draw([line("A1")])
        cad.doc.vars.update({"EXTMIN": (0.0, 0.0, 0.0), "EXTMAX": (10.0, 10.0, 0.0)})
        cad.box = self.NOW
        assert "frozen" in answer(query.autocad_get_extents())["note"]

    @pytest.mark.parametrize("fail", [BridgeRefused(OLD_PLUGIN), AutocadError("Heron in AutoCAD filters a read only by type.")])
    def test_an_older_plugin_gives_the_stored_box_and_says_what_it_is(self, cad, fail):
        cad.draw([line("A1")])
        cad.doc.vars.update(self.OLD)
        cad.fail = fail
        out = answer(query.autocad_get_extents())
        assert out["max"] == [109342.0, 115499.0, 16613.0] and cad.doc.regens == 1
        assert "stored box" in out["note"] and "1.9.0" in out["note"]

    def test_a_read_that_selected_nothing_is_not_believed(self, cad, monkeypatch):
        cad.draw([line("A1")])
        cad.doc.vars.update(self.OLD)
        nothing = {"total": 0, "measured": 0, "min": None, "max": None}
        monkeypatch.setattr(_shared, "plugin_runner", lambda: lambda operation, args: nothing)
        assert "stored box" in answer(query.autocad_get_extents())["note"]

    @pytest.mark.parametrize("on", [True, False])
    def test_only_rays_is_said_not_1e20(self, cad, on):
        cad.draw([line("A1")])
        cad.doc.vars.update({"EXTMIN": (1e20, 1e20, 1e20), "EXTMAX": (-1e20, -1e20, -1e20)})
        cad.use(on)
        said = asyncio.run(query.autocad_get_extents())
        assert said.startswith("Error") and "none with extents" in said
