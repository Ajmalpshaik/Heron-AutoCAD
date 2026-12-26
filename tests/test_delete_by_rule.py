"""autocad_delete_entities: by handle as always, and by a rule, counted before anything is erased (#305, D-174)."""

from __future__ import annotations

import asyncio
import json

import pytest

from autocad_mcp.acad import answer_size
from autocad_mcp.acad.selection import dxf_type_for, wildcard_match
from autocad_mcp.core.registry import GATE_DRY_RUN
from autocad_mcp.tools import _erase_rule, modify, query

CLASSES = {"text": "AcDbText", "mtext": "AcDbMText", "line": "AcDbLine", "block": "AcDbBlockReference",
           "viewport": "AcDbViewport", "leader": "AcDbLeader"}


class Obj:
    def __init__(self, doc, kind, layer, owner, **more):
        self.doc, self.kind, self._layer = doc, kind, layer
        self.ObjectName, self.Handle, self.OwnerID = CLASSES[kind], f"{len(doc.all) + 16:X}", owner
        self.Color, self.Linetype = 256, "ByLayer"
        self.__dict__.update(more)

    @property
    def Layer(self):  # noqa: N802 - COM's names from here on
        return self._layer

    def Delete(self):  # noqa: N802
        if self.__dict__.get("stuck"):
            raise RuntimeError("will not go")
        self.doc.all.remove(self)
        self.doc.erased.append(self.Handle)


class LayerRow:
    def __init__(self, name, locked=False, frozen=False):
        self.Name, self.Lock, self.Freeze, self.LayerOn = name, locked, frozen, True


class Named(list):
    @property
    def Count(self):  # noqa: N802
        return len(self)

    def Item(self, key):  # noqa: N802
        return self[key] if isinstance(key, int) else next(x for x in self if x.Name.lower() == key.lower())


class SpaceBlock:
    def __init__(self, name, object_id, xref=False):
        self.Name, self.ObjectID, self.IsXRef = name, object_id, xref


class Layout:
    def __init__(self, name, block):
        self.Name, self.Block = name, block


class SelectionSet(Named):
    doc = None

    def Clear(self):  # noqa: N802
        self.clear()

    def Select(self, mode, p1=None, p2=None, codes=None, values=None):  # noqa: N802
        want = dict(zip(codes.value, values.value, strict=True)) if codes is not None else {}
        self[:] = [
            e for e in self.doc.all
            if (0 not in want or dxf_type_for(e.kind) in want[0].split(","))
            and (8 not in want or wildcard_match(want[8], e.Layer))
            and (2 not in want or wildcard_match(want[2], getattr(e, "Name", "")))
        ]


class Doc:
    MODEL, SHEET1, SHEET2 = 1, 2, 3

    def __init__(self):
        self.all, self.erased, self.groups, self.sets = [], [], 0, {}
        self.vars = {"TILEMODE": 1, "CVPORT": 2, "CTAB": "Model"}
        self.ModelSpace = SpaceBlock("*Model_Space", self.MODEL)
        self.PaperSpace = SpaceBlock("*Paper_Space", self.SHEET1)
        self.Layouts = Named([Layout("Model", self.ModelSpace), Layout("A-101", self.PaperSpace),
                              Layout("A-102", SpaceBlock("*Paper_Space0", self.SHEET2))])
        self.Layers = Named([LayerRow(n) for n in ("0", "M-TEXT", "M-PIPE", "A.B", "A-B")]
                            + [LayerRow("LOCKED", locked=True), LayerRow("M-OLD", frozen=True)])
        self.Blocks = Named([SpaceBlock("ARROW", 10), SpaceBlock("*U3", 11), SpaceBlock("SITE", 12, xref=True),
                             SpaceBlock("V#1", 13), SpaceBlock("V21", 14)])
        doc = self

        class Sets:
            def Item(self, name):  # noqa: N802
                return doc.sets[name]

            def Add(self, name):  # noqa: N802
                doc.sets[name] = SelectionSet()
                doc.sets[name].doc = doc
                return doc.sets[name]

        self.SelectionSets = Sets()

    def add(self, kind, layer="M-TEXT", owner=MODEL, **more):
        self.all.append(Obj(self, kind, layer, owner, **more))
        return self.all[-1]

    def text(self, words, layer="M-TEXT", owner=MODEL, kind="text", **more):
        return self.add(kind, layer, owner, TextString=words, **more)

    def block(self, name, real=None, layer="M-PIPE", owner=MODEL):
        return self.add("block", layer, owner, Name=name, EffectiveName=real or name)

    def GetVariable(self, name):  # noqa: N802
        return self.vars[name]

    def HandleToObject(self, handle):  # noqa: N802
        return next(e for e in self.all if e.Handle == handle)

    def StartUndoMark(self):  # noqa: N802
        self.groups += 1

    def EndUndoMark(self):  # noqa: N802
        pass


@pytest.fixture
def doc(monkeypatch):
    fake = Doc()

    async def now(fn):
        return fn()

    monkeypatch.setattr(modify, "run", now)
    monkeypatch.setattr(modify, "get_doc", lambda: fake)
    monkeypatch.setattr(modify, "require_idle", lambda d: None)
    monkeypatch.setattr(_erase_rule, "get_space", lambda d, space: d.ModelSpace if space == "model" else d.PaperSpace)
    return fake


def say(**kw):
    return asyncio.run(modify.autocad_delete_entities(**kw))


def ask(**kw):
    said = say(**kw)
    assert not said.startswith("Error"), said
    return json.loads(said)


def refused(doc, **kw):
    said = say(**kw)
    assert said.startswith("Error:"), said
    assert doc.erased == [] and doc.groups == 0
    return said


# ---- by handle: exactly as before ------------------------------------------------


def test_handles_are_previewed_as_before(doc):
    a = doc.text("DN50")
    assert ask(handles=[a.Handle]) == {
        "deleted": 0, "would_delete": 1,
        "entities": [{"handle": a.Handle, "type": "text", "layer": "M-TEXT", "color": 256, "linetype": "ByLayer"}],
        "confirmed": False,
        "next_step": "Nothing was deleted. Show this list to the user, and call again with confirm=true once they agree.",
    }  # fmt: skip
    assert doc.erased == [] and doc.groups == 0


def test_handles_are_erased_as_before(doc):
    a, b = doc.text("DN50"), doc.text("DN80", stuck=True)
    result = ask(handles=[a.Handle, b.Handle], confirm=True)
    assert list(result) == ["deleted", "handles", "failed", "hint", "confirmed"]
    assert result["deleted"] == 1 and result["handles"] == [a.Handle] and result["failed"][0]["handle"] == b.Handle
    assert doc.erased == [a.Handle] and doc.groups == 1


def test_the_gate_still_gives_the_dry_run():
    assert modify.autocad_delete_entities.heron_dry_run == GATE_DRY_RUN


# ---- what is refused before AutoCAD is asked -------------------------------------


@pytest.mark.parametrize(("kw", "says"), [
    ({}, "handles"),
    ({"confirm": True, "expected_count": 1}, "handles"),
    ({"handles": []}, "handles"),
    ({"handles": [], "layer": "M-TEXT"}, "not both"),
    ({"handles": ["1A"], "layer": "M-TEXT"}, "not both"),
    ({"handles": ["1A"], "confirm": True, "expected_count": 1}, "expected_count"),
    ({"handles": ["1A"], "space": "all"}, "space"),
    ({"layer": "*"}, "everything"),
    ({"layer": "?*"}, "everything"),
    ({"layer": "M-*,*"}, "everything"),
    ({"layer": "~M-*"}, "everything"),
    ({"layer": "[A-Z]*"}, "everything"),
    ({"text": "*"}, "everything"),
    ({"block_name": "*"}, "everything"),
    ({"layer": " "}, "empty"),
    ({"layer": "", "entity_type": "line"}, "empty"),
    ({"entity_type": "wall"}, "not a type"),
    ({"entity_type": "LINE,*"}, "not a type"),
    ({"entity_type": "*"}, "not a type"),
    ({"entity_type": "all"}, "not a type"),
    ({"entity_type": "viewport"}, "iewport"),
    ({"entity_type": "line", "text": "DN*"}, "text"),
    ({"entity_type": "line", "block_name": "ARROW"}, "block"),
    ({"text": "DN*", "block_name": "ARROW"}, "text"),
    ({"layer": "M-TEXT", "confirm": True}, "expected_count"),
    ({"layer": "M-TEXT", "space": "A-999"}, "A-101"),
])  # fmt: skip
def test_refused_with_nothing_erased(doc, kw, says):
    doc.text("DN50")
    assert says in refused(doc, **kw)


def test_a_wide_pattern_is_fine_beside_a_narrow_one(doc):
    doc.text("DN50")
    assert ask(layer="M-TEXT", text="*")["would_delete"] == 1


# ---- the count, then the erase ---------------------------------------------------


def test_first_only_a_count_and_a_sample(doc):
    for words in ("DN50", "DN50", "dn80", "FFL +0.00"):
        doc.text(words)
    doc.text(r"{\fArial;DN50}", "M-PIPE", kind="mtext")
    doc.add("line")
    found = ask(text="DN*")
    assert found["deleted"] == 0 and found["would_delete"] == 4 and found["confirmed"] is False
    assert found["expected_count"] == 4 and found["space"] == "model space"
    assert found["by_type"] == {"text": 3, "mtext": 1} and found["by_layer"] == {"M-TEXT": 3, "M-PIPE": 1}
    assert found["by_text"] == {"DN50": 3, "dn80": 1} and len(found["sample"]) == 4
    assert "expected_count=4" in found["next_step"] and "confirm=true" in found["next_step"]
    assert doc.erased == [] and doc.groups == 0


def test_the_agreed_count_is_erased_in_one_step_and_answered_in_counts(doc):
    going = [doc.text("DN50").Handle, doc.text("DN80", "M-PIPE").Handle]
    doc.text("FFL")
    result = ask(text="DN*", confirm=True, expected_count=2)
    assert sorted(doc.erased) == sorted(going) and doc.groups == 1 and [e.TextString for e in doc.all] == ["FFL"]
    assert result["deleted"] == 2 and result["confirmed"] is True and "handles" not in result
    assert result["by_type"] == {"text": 2} and result["by_layer"] == {"M-TEXT": 1, "M-PIPE": 1}


@pytest.mark.parametrize("expected", [1, 3, 0])
def test_a_count_that_changed_erases_nothing(doc, expected):
    doc.text("DN50")
    doc.text("DN80")
    said = refused(doc, text="DN*", confirm=True, expected_count=expected)
    assert "2" in said and str(expected) in said and len(doc.all) == 2


def test_nothing_that_matches_opens_no_undo_step(doc):
    found = ask(layer="M-TEXT")
    assert found["would_delete"] == 0 and "nothing to erase" in found["next_step"]
    assert ask(layer="M-TEXT", confirm=True, expected_count=0)["deleted"] == 0 and doc.groups == 0


def test_a_block_goes_with_its_changed_copies_and_no_other_dynamic_block(doc):
    mine = [doc.block("ARROW").Handle, doc.block("*U3", "ARROW").Handle]
    doc.block("*U4", "VALVE")
    found = ask(block_name="arrow")
    assert found["would_delete"] == 2 and found["by_block"] == {"ARROW": 2}
    ask(block_name="arrow", confirm=True, expected_count=2)
    assert sorted(doc.erased) == sorted(mine)


def test_a_name_that_exists_means_only_that_one(doc):
    doc.block("V#1")
    doc.block("V21")
    assert ask(block_name="V#1")["by_block"] == {"V#1": 1}
    doc.add("line", "A.B")
    doc.add("line", "A-B")
    assert ask(layer="A.B")["by_layer"] == {"A.B": 1}
    for words in ("1,200", "1", "200"):
        doc.text(words)
    assert ask(text="1,200")["by_text"] == {"1,200": 1}


@pytest.mark.parametrize("rule", [{"layer": "A.B"}, {"layer": "a-b"}, {"layer": "A?B"}, {"block_name": "V#1"}, {"block_name": "V*"}])
def test_the_list_and_the_erase_mean_the_same_objects(doc, monkeypatch, rule):
    """What autocad_list_entities counts for a layer or a block is what a delete by that rule takes (#388)."""

    async def now(fn):
        return fn()

    monkeypatch.setattr(query, "run", now)
    monkeypatch.setattr(query, "get_doc", lambda: doc)
    monkeypatch.setattr(query, "faster_read", lambda operation, args: None)
    monkeypatch.setattr(query, "plugin_placed_blocks", lambda *args: None)
    for layer, block in (("A.B", "V#1"), ("A-B", "V21"), ("A-B", "V21")):
        doc.add("line", layer)
        doc.block(block)
    listed = json.loads(asyncio.run(query.autocad_list_entities(**rule, summary_only=True)))
    asked = ask(**rule)
    assert listed["total_matching"] == asked["would_delete"] and listed["by_layer"] == asked["by_layer"]


def test_an_exact_text_that_must_stay_does_not_let_its_pieces_go(doc):
    doc.text("1,200", "LOCKED")
    doc.text("200")
    found = ask(text="1,200")
    assert found["would_delete"] == 0 and found["left_out"] == {"on_locked_layers": {"LOCKED": 1}}


def test_a_type_is_that_type_and_no_cousin(doc):
    CLASSES.update(polyline2d="AcDb2dPolyline", polyline3d="AcDb3dPolyline")
    doc.add("polyline2d")
    doc.add("polyline3d")
    assert ask(entity_type="polyline2d")["by_type"] == {"polyline2d": 1}
    assert ask(entity_type="AcDb3dPolyline")["by_type"] == {"polyline3d": 1}


# ---- what a rule never takes -----------------------------------------------------


def test_locked_layers_xrefs_and_viewports_stay_and_are_counted_apart(doc):
    doc.text("DN50", "LOCKED")
    doc.text("DN50")
    found = ask(text="DN50")
    assert found["would_delete"] == 1 and found["left_out"] == {"on_locked_layers": {"LOCKED": 1}}
    doc.block("SITE", layer="0")
    doc.add("viewport", "0")
    doc.add("line", "0")
    found = ask(layer="0", confirm=True, expected_count=1)
    assert found["by_type"] == {"line": 1} and found["left_out"] == {"xrefs": 1, "viewports": 1}
    assert len(doc.erased) == 1


def test_only_the_current_space_unless_asked(doc):
    doc.text("REV A")
    doc.text("REV A", owner=Doc.SHEET1)
    doc.text("REV A", owner=Doc.SHEET2)
    found = ask(text="REV A")
    assert found["would_delete"] == 1 and found["left_out"] == {"in_other_spaces": 2}
    assert ask(text="REV A", space="all")["would_delete"] == 3
    doc.vars.update(TILEMODE=0, CVPORT=1, CTAB="A-101")
    found = ask(text="REV A")
    assert found["space"] == "sheet A-101" and "space='A-101'" in found["next_step"]
    # The modeller has moved to another sheet since: the named one is still meant.
    doc.vars.update(CTAB="A-102")
    ask(text="REV A", space="A-101", confirm=True, expected_count=1)
    assert [e.OwnerID for e in doc.all] == [Doc.MODEL, Doc.SHEET2]


def test_inside_an_active_viewport_the_space_is_model(doc):
    doc.text("REV A")
    doc.vars.update(TILEMODE=0, CVPORT=3, CTAB="A-101")
    assert ask(text="REV A")["space"] == "model space"


def test_hidden_objects_are_counted_and_said(doc):
    doc.text("DN50", "M-OLD")
    found = ask(text="DN50")
    assert found["would_delete"] == 1 and found["on_hidden_layers"] == {"M-OLD": 1}


def test_an_object_that_cannot_be_read_is_never_erased(doc):
    class Odd(Obj):
        @property
        def Layer(self):  # noqa: N802
            raise RuntimeError("no")

    doc.all.append(Odd(doc, "line", "M-TEXT", Doc.MODEL))
    doc.add("line")
    # AutoCAD's own filter found both; the odd one will not say its layer.
    doc.SelectionSets.Add("MCP_TEMP_SELSET").Select = lambda *a: doc.sets["MCP_TEMP_SELSET"].__setitem__(slice(None), doc.all)
    found = ask(entity_type="line")
    assert found["would_delete"] == 1 and found["left_out"] == {"could_not_be_read": 1}


def test_what_autocad_refuses_is_listed_and_not_counted(doc):
    doc.text("DN50")
    stuck = doc.text("DN50", stuck=True)
    result = ask(text="DN50", confirm=True, expected_count=2)
    assert result["deleted"] == 1 and result["by_type"] == {"text": 1}
    assert result["failed"][0]["handle"] == stuck.Handle and "will not go" in result["failed"][0]["reason"]


def test_heronstop_stops_the_erase_and_says_what_is_left(doc, monkeypatch):
    for _ in range(5):
        doc.text("DN50")
    monkeypatch.setattr(_erase_rule, "STOP_ASKED_EVERY", 2)
    monkeypatch.setattr(_erase_rule, "stopped_by_modeller", lambda: True)
    result = ask(text="DN50", confirm=True, expected_count=5)
    assert result["deleted"] == 2 and result["stopped"] is True and result["not_reached"] == 3


def test_thousands_of_different_texts_still_fit(doc):
    for i in range(1500):
        doc.text(f"ROOM {i} " + "x" * 60)
    said = say(text="ROOM*")
    found = json.loads(said)
    assert len(said) <= answer_size.MOST_CHARS and found["would_delete"] == 1500
    assert len(found["by_text"]) + found["by_text_more"] == 1500
