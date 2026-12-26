"""What is inside a block definition: its parts listed (#324), its text found and changed (#341). No AutoCAD."""

from __future__ import annotations

import asyncio
import json

import pytest

from autocad_mcp.acad import answer_size
from autocad_mcp.acad.selection import wildcard_match
from autocad_mcp.tools import _block_insides, _shared, layers, text_tools

TYPES = {"TEXT": "AcDbText", "MTEXT": "AcDbMText", "INSERT": "AcDbBlockReference", "MULTILEADER": "AcDbMLeader",
         "ACAD_TABLE": "AcDbTable"}


class RGB:
    ColorMethod, Red, Green, Blue = 194, 10, 20, 30


class Part:
    """A fake object: only what is given exists. A text on the locked layer will not be written."""

    def __init__(self, cls, handle="1", layer="0", color=256, material="ByLayer", **more):
        self.__dict__.update(ObjectName=cls, Handle=handle, Layer=layer, Color=color, Material=material, **more)

    def __setattr__(self, name, value):
        if self.Layer == "LOCKED":
            raise RuntimeError("on a locked layer")
        self.__dict__[name] = value


def text(words, handle="1", layer="0"):
    return Part("AcDbText", handle, layer, TextString=words)


def placed(name, real=None, handle="1", layer="0", tags=()):
    attributes = [Part("AcDbAttribute", TagString=t, TextString=v) for t, v in tags]
    return Part("AcDbBlockReference", handle, layer, Name=name, EffectiveName=real or name, HasAttributes=bool(tags),
                GetAttributes=lambda: attributes)  # fmt: skip


class Block:
    def __init__(self, name, parts=(), layout=False, xref=False):
        self.Name, self.parts, self.IsLayout, self.IsXRef = name, list(parts), layout, xref
        self.Path, self.IsDynamicBlock = "", False

    @property
    def Count(self):  # noqa: N802 - COM's names from here on
        return len(self.parts)

    def Item(self, j):  # noqa: N802
        return self.parts[j]


class Blocks(list):
    @property
    def Count(self):  # noqa: N802
        return len(self)

    def Item(self, key):  # noqa: N802
        return self[key] if isinstance(key, int) else next(b for b in self if b.Name.lower() == key.lower())


class SelectionSet(list):
    def __init__(self, doc):
        super().__init__()
        self.doc = doc

    @property
    def Count(self):  # noqa: N802
        return len(self)

    def Item(self, i):  # noqa: N802
        return self[i]

    def Clear(self):  # noqa: N802
        self.clear()

    def Select(self, mode, p1=None, p2=None, codes=None, values=None):  # noqa: N802
        want = dict(zip(codes.value, values.value, strict=True)) if codes is not None else {}
        kinds = [TYPES.get(k) for k in want[0].split(",")] if 0 in want else None
        self[:] = [e for e in self.doc.Blocks[0].parts
                   if (kinds is None or e.ObjectName in kinds) and (8 not in want or wildcard_match(want[8], e.Layer))
                   and (2 not in want or wildcard_match(want[2], e.Name))]


class Doc:
    def __init__(self, blocks):
        self.Blocks, self.groups, self.regens, self.sets = Blocks(blocks), 0, 0, {}
        doc = self

        class Sets:
            def Item(self, name):  # noqa: N802
                return doc.sets[name]

            def Add(self, name):  # noqa: N802
                return doc.sets.setdefault(name, SelectionSet(doc))

        self.SelectionSets = Sets()

    def StartUndoMark(self):  # noqa: N802
        self.groups += 1

    def EndUndoMark(self):  # noqa: N802
        pass

    def Regen(self, which):  # noqa: N802
        self.regens += 1


@pytest.fixture
def cad(monkeypatch):
    async def now(fn):
        return fn()

    monkeypatch.setattr(_shared, "plugin_runner", lambda: None)
    for module in (layers, text_tools):
        monkeypatch.setattr(module, "run", now)
    monkeypatch.setattr(text_tools, "require_idle", lambda d: None)

    def draw(*blocks):
        doc = Doc(blocks)
        for module in (layers, text_tools):
            monkeypatch.setattr(module, "get_doc", lambda: doc)
        return doc

    return draw


def ask(coro):
    said = asyncio.run(coro)
    assert not said.startswith("Error"), said
    return json.loads(said)


# ---- #324: what a block is made of -----------------------------------------------


def valve_drawing(cad):
    return cad(
        Block("*Model_Space", [placed("VALVE", layer="M-PIPE"), placed("*U1", "VALVE")], layout=True),
        Block("VALVE", [
            Part("AcDbLine", layer="0"), Part("AcDbLine", layer="0"),
            Part("AcDb3dSolid", layer="M-BODY", color=0, material="BYBLOCK"),
            Part("AcDb3dSolid", layer="M-BODY", color=5, material="Steel"),
            Part("AcDbCircle", layer="0", color=30, TrueColor=RGB()),
            placed("HANDLE", layer="M-TRIM"),
        ]),
        Block("HANDLE", [Part("AcDbArc")]),
        Block("SITE", [Part("AcDbLine")], xref=True),
        Block("VALVE BIG", []),
    )  # fmt: skip


def test_the_parts_are_counted_by_type_layer_colour_and_material(cad):
    valve_drawing(cad)
    found = ask(layers.autocad_list_blocks(contents="valve"))
    assert [b["name"] for b in found["blocks"]] == ["VALVE"] and found["blocks"][0]["instances"] == 2
    inside = found["blocks"][0]["contents"]
    assert inside["parts"] == 6 and inside["by_type"]["3dsolid"] == 2 and inside["nested_blocks"] == {"HANDLE": 1}
    rows = inside["groups"]
    assert rows[0] == {"type": "line", "layer": "0", "color": "ByLayer", "material": "ByLayer", "count": 2}
    assert {"type": "3dsolid", "layer": "M-BODY", "color": "ByBlock", "material": "ByBlock", "count": 1} in rows
    assert {"type": "3dsolid", "layer": "M-BODY", "color": 5, "material": "Steel", "count": 1} in rows
    assert {"type": "circle", "layer": "0", "color": "RGB 10,20,30", "material": "ByLayer", "count": 1} in rows
    assert "ByLayer follows" in found["contents_note"]


def test_a_wildcard_and_a_block_placed_nowhere(cad):
    valve_drawing(cad)
    found = ask(layers.autocad_list_blocks(contents="VALVE*"))
    assert [b["name"] for b in found["blocks"]] == ["VALVE", "VALVE BIG"]
    assert found["blocks"][1]["instances"] == 0 and found["blocks"][1]["contents"]["parts"] == 0


def test_an_xref_is_another_drawing(cad):
    valve_drawing(cad)
    inside = ask(layers.autocad_list_blocks(contents="SITE"))["blocks"][0]
    assert inside["contents"] is None and "another drawing" in inside["contents_note"]


def test_no_such_block_is_refused_and_the_plain_list_is_as_before(cad):
    valve_drawing(cad)
    said = asyncio.run(layers.autocad_list_blocks(contents="PUMP"))
    assert said.startswith("Error:") and "PUMP" in said
    plain = ask(layers.autocad_list_blocks())
    assert set(plain) == {"count", "blocks"} and all("contents" not in b for b in plain["blocks"])


def test_a_big_block_is_cut_and_the_answer_fits(cad, monkeypatch):
    parts = [Part("AcDbLine", layer=f"LAYER-{i}-" + "x" * 60) for i in range(900)]
    cad(Block("*Model_Space", layout=True), Block("BIG", parts))
    said = asyncio.run(layers.autocad_list_blocks(contents="BIG"))
    inside = json.loads(said)["blocks"][0]["contents"]
    assert len(said) <= answer_size.MOST_CHARS and inside["groups_more"] + len(inside["groups"]) == 900
    monkeypatch.setattr(layers, "MOST_PARTS_READ", 10)
    inside = ask(layers.autocad_list_blocks(contents="BIG"))["blocks"][0]["contents"]
    assert inside["parts"] == 900 and inside["parts_read"] == 10 and "first 10 of 900" in inside["cut_note"]


def test_every_block_at_once_still_fits_and_says_what_is_missing(cad):
    many = [Block(f"B{i:04}", [Part("AcDbLine")]) for i in range(400)]
    cad(Block("*Model_Space", layout=True), *many)
    said = asyncio.run(layers.autocad_list_blocks(contents="*"))
    found = json.loads(said)
    assert len(said) <= answer_size.MOST_CHARS
    assert found["count"] == 400 and len(found["blocks"]) < 400
    assert f"{400 - len(found['blocks'])} more" in found["size_note"]


# ---- #341: text inside block definitions -----------------------------------------


def words_drawing(cad):
    return cad(
        Block("*Model_Space", [text("REV ABC", "T1"), placed("BOM", handle="I1"), placed("BOM", handle="I2"),
                               placed("*U7", "DYN", handle="I3"), placed("DYN", handle="I4")], layout=True),
        Block("*Paper_Space", [text("ABC on a sheet")], layout=True),
        Block("BOM", [text("ABC", "B1"), text("other", "B2"), Part("AcDbMText", "B3", TextString="abc notes")]),
        Block("SKID", [placed("BOM"), Part("AcDbAttributeDefinition", TagString="T", TextString="ABC")]),
        Block("DYN", [text("ABC", "D1")]),
        Block("*U7", [text("ABC", "U1")]),
        Block("*D3", [Part("AcDbMText", TextString="ABC")]),
        Block("SITE", [text("ABC")], xref=True),
        Block("SITE|LAMP", [text("ABC")]),
    )  # fmt: skip


def words(doc):
    return {b.Name: [p.TextString for p in b.parts if "TextString" in p.__dict__] for b in doc.Blocks}


def test_the_answer_says_blocks_were_not_searched(cad):
    doc = words_drawing(cad)
    before = words(doc)
    found = ask(text_tools.autocad_find_replace_text(find="ABC", replace="XYZ", dry_run=True))
    inside = found["in_blocks"]
    assert inside["searched"] is False and inside["blocks_with_match"] == 2 and inside["names"] == ["BOM", "DYN"]
    assert "not searched" in inside["note"] and "in_blocks=true" in inside["note"]
    assert found["replaced"] == 0 and [h["handle"] for h in found["hits"]] == ["T1"]
    assert words(doc) == before and doc.groups == 0


def test_a_change_without_in_blocks_leaves_the_blocks_alone_and_says_so(cad):
    doc = words_drawing(cad)
    found = ask(text_tools.autocad_find_replace_text(find="ABC", replace="XYZ"))
    assert found["replaced"] == 1 and found["objects"] == 1 and found["in_blocks"]["blocks_with_match"] == 2
    assert words(doc)["BOM"] == ["ABC", "other", "abc notes"] and doc.regens == 0


def test_too_many_parts_are_not_counted_but_still_said(cad, monkeypatch):
    words_drawing(cad)
    monkeypatch.setattr(text_tools, "QUICK_PARTS", 2)
    inside = ask(text_tools.autocad_find_replace_text(find="ABC", replace="XYZ", dry_run=True))["in_blocks"]
    assert inside["blocks_with_match"] is None and "not searched" in inside["note"]


def test_a_dry_run_in_blocks_names_each_block_and_its_copies(cad):
    doc = words_drawing(cad)
    before = words(doc)
    found = ask(text_tools.autocad_find_replace_text(find="ABC", replace="XYZ", in_blocks=True, dry_run=True))
    inside = found["in_blocks"]
    assert inside["searched"] is True and inside["replaced"] == 0
    assert inside["blocks"] == [
        {"block": "BOM", "texts": 2, "copies": 2, "inside_blocks": ["SKID"]},
        {"block": "DYN", "texts": 2, "copies": 2, "changed_copies": 1},
    ]
    assert {"block": "BOM", "part": "B1", "kind": "text", "where": "text", "before": "ABC", "after": "XYZ", "count": 1} in inside["hits"]
    assert words(doc) == before and doc.groups == 0 and doc.regens == 0


def test_in_blocks_changes_every_definition_that_is_ours(cad):
    doc = words_drawing(cad)
    found = ask(text_tools.autocad_find_replace_text(find="ABC", replace="XYZ", in_blocks=True))
    now = words(doc)
    assert now["BOM"] == ["XYZ", "other", "XYZ notes"] and now["DYN"] == ["XYZ"] and now["*U7"] == ["XYZ"]
    # A sheet's own text is found by the selection, never as a block; an xref, a dimension's lines and
    # an attribute's definition stay as they are.
    assert now["*Paper_Space"] == ["ABC on a sheet"] and now["*D3"] == ["ABC"] and now["SKID"] == ["ABC"]
    assert now["SITE"] == ["ABC"] and now["SITE|LAMP"] == ["ABC"]
    assert found["replaced"] == 1 and found["in_blocks"]["replaced"] == 4 and doc.groups == 1 and doc.regens == 1
    assert {"block": "BOM", "part": "B1", "property": "text text", "from": "ABC", "to": "XYZ"} in found["before_after"]


def test_kinds_and_layer_hold_inside_blocks_too(cad):
    doc = cad(Block("*Model_Space", layout=True),
              Block("BOM", [text("ABC", layer="M-A"), text("ABC", layer="M-B"),
                            Part("AcDbMText", layer="M-A", TextString="ABC")]))  # fmt: skip
    ask(text_tools.autocad_find_replace_text(find="ABC", replace="X", in_blocks=True, kinds=["text"], layer="M-A"))
    assert words(doc)["BOM"] == ["X", "ABC", "ABC"]


def test_every_kind_of_text_is_found_inside_a_block(cad):
    cells = [["ABC", "x"]]
    parts = [
        Part("AcDbMLeader", TextString="ABC"),
        *(Part(cls, TextOverride="ABC") for cls in ("AcDbRotatedDimension", "AcDbAlignedDimension", "AcDbArcDimension")),
        Part("AcDbTable", Rows=1, Columns=2, GetText=lambda r, c: cells[r][c],
             SetText=lambda r, c, v: cells[r].__setitem__(c, v)),
    ]  # fmt: skip
    doc = cad(Block("*Model_Space", layout=True), Block("BOM", parts))
    assert ask(text_tools.autocad_find_replace_text(find="ABC", replace="X", dry_run=True))["in_blocks"]["names"] == ["BOM"]
    inside = ask(text_tools.autocad_find_replace_text(find="ABC", replace="X", in_blocks=True))["in_blocks"]
    assert inside["replaced"] == 5 and cells == [["X", "x"]] and doc.Blocks[1].parts[0].TextString == "X"
    assert [p.TextOverride for p in parts[1:4]] == ["X"] * 3


def test_a_changed_copy_nested_in_a_block_is_reached(cad):
    doc = cad(Block("*Model_Space", layout=True), Block("SKID", [placed("*U9", "DYN")]),
              Block("DYN", [text("ABC")]), Block("*U9", [text("ABC")]))  # fmt: skip
    inside = ask(text_tools.autocad_find_replace_text(find="ABC", replace="X", in_blocks=True))["in_blocks"]
    assert words(doc)["*U9"] == ["X"]
    assert inside["blocks"] == [{"block": "DYN", "texts": 2, "copies": 0, "changed_copies": 1, "inside_blocks": ["SKID"]}]


def test_one_text_autocad_refuses_does_not_lose_the_others(cad):
    doc = cad(Block("*Model_Space", [text("ABC", "T1", "LOCKED"), text("ABC", "T2")], layout=True),
              Block("BOM", [text("ABC", "B1", "LOCKED"), text("ABC", "B2")]))  # fmt: skip
    found = ask(text_tools.autocad_find_replace_text(find="ABC", replace="X", in_blocks=True))
    assert words(doc) == {"*Model_Space": ["ABC", "X"], "BOM": ["ABC", "X"]}
    assert found["replaced"] == 1 and found["in_blocks"]["replaced"] == 1 and [h["handle"] for h in found["hits"]] == ["T2"]
    assert found["failed"] == [
        {"handle": "T1", "kind": "text", "reason": "RuntimeError: on a locked layer"},
        {"block": "BOM", "part": "B1", "kind": "text", "reason": "RuntimeError: on a locked layer"},
    ]
    assert len(found["before_after"]) == 2


def test_when_autocad_refuses_every_text_it_is_an_error(cad):
    cad(Block("*Model_Space", [text("ABC", "T1", "LOCKED")], layout=True))
    said = asyncio.run(text_tools.autocad_find_replace_text(find="ABC", replace="X"))
    assert said.startswith("Error:") and "locked layer" in said


def test_a_long_list_of_hits_still_fits(cad):
    cad(Block("*Model_Space", [text("ABC " + "w" * 200, str(i)) for i in range(400)], layout=True))
    said = asyncio.run(text_tools.autocad_find_replace_text(find="ABC", replace="X", dry_run=True))
    found = json.loads(said)
    assert len(said) <= answer_size.MOST_CHARS and found["truncated"] is True and found["hit_count"] == 400
    said = asyncio.run(text_tools.autocad_find_replace_text(find="ABC", replace="X"))
    found = json.loads(said)
    assert len(said) <= answer_size.MOST_CHARS and found["replaced"] == 400
    assert len(found["before_after"]) + found["before_after_more"] == 400


def test_an_xref_and_a_block_that_will_not_say_are_not_ours():
    class Silent:
        @property
        def IsLayout(self):  # noqa: N802
            raise RuntimeError("no")

    assert _block_insides.own_block("SITE|LAMP", Block("SITE|LAMP")) is False
    assert _block_insides.own_block("ODD", Silent()) is False
