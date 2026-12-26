"""Find and replace works on the words seen, never on the codes between them (#392, D-182). No AutoCAD."""

from __future__ import annotations

import asyncio
import json
import re
from types import SimpleNamespace

import pytest

from autocad_mcp.acad import text as words
from autocad_mcp.tools import text_tools


def swap(raw, find, new, mtext=True, regex=False):
    pattern = re.compile(find if regex else re.escape(find), re.IGNORECASE)
    return words.replace_words(raw, pattern, (lambda m: m.expand(new)) if regex else (lambda m: new), mtext)


@pytest.mark.parametrize("raw, find, new, after, count", [
    (r"\H25;ROOM 25", "25", "30", r"\H25;ROOM 30", 1),  # the height is not a word
    (r"{\fArial|b1|i0;ARIAL}", "arial", "ROMANS", r"{\fArial|b1|i0;ROMANS}", 1),
    (r"\C1;PUMP\PC1 AREA", "C1", "C2", r"\C1;PUMP\PC2 AREA", 1),
    (r"\pi-2.5,l2.5;2.5 mm", "2.5", "3.0", r"\pi-2.5,l2.5;3.0 mm", 1),
    (r"DN\~50", "DN 50", "DN 65", r"DN\~65", 1),
    (r"A\U+00B2 00B2", "00B2", "x", r"A\U+00B2 x", 1),
    (r"\{25\} a\\b", "{25}", "{30}", r"\{30\} a\\b", 1),
    (r"\{25\} a\\b", r"a\b", r"c\d", r"\{25\} c\\d", 1),
    ("PUMP", "PUMP", "PUMP\\PROOM", "PUMP\\PROOM", 1),  # a code given on purpose still makes a new line
    (r"\C1;ROOM 25}", "25", "30", r"\C1;ROOM 30}", 1),  # a stray brace is a code too: it stays
    ("PATH", "PATH", r"C:\dwg}", r"C:\\dwg\}", 1),  # what is no code is written so that it is seen
    (r"\S1/2; and 1/2", "1/2", "3/4", r"\S3/4; and 3/4", 2),
    (r"\S+0.1^ -0.2;", "0.1", "0.3", r"\S+0.3^ -0.2;", 1),
    (r"\S1#2;", "1/2", "3/4", r"\S3#4;", 1),  # the kind of fraction stays
])  # fmt: skip
def test_only_the_visible_words_change(raw, find, new, after, count):
    done = swap(raw, find, new)
    assert (done.after, done.count, done.across, done.left) == (after, count, 0, [])


def test_a_word_split_by_a_code_is_found_and_takes_the_format_it_starts_with():
    done = swap(r"FCU-{\C1;01} and FCU-02", "FCU-01", "AHU-07")
    assert (done.after, done.count, done.across) == (r"AHU-07{\C1;} and FCU-02", 1, 1)
    under = swap("PU%%uMP%%u 1", "PUMP", "FAN", mtext=False)
    assert (under.after, under.across) == ("FAN%%u%%u 1", 1)


@pytest.mark.parametrize("raw, find, new, after", [
    ("%%c50 C", "C", "D", "%%c50 D"),
    ("45%%d", "D", "X", None),
    ("%%c50", "Ø50", "Ø65", "%%c65"),
    ("100%%% P", "%", " percent", "100 percent P"),
    ("%%c50", "%%c", "DN", "DN50"),  # the code itself, asked for by its code: as before
    (r"{25} \H25", "25", "30", r"{30} \H30"),  # plain TEXT has no such codes: these are words
])  # fmt: skip
def test_the_percent_codes_of_plain_text(raw, find, new, after):
    done = swap(raw, find, new, mtext=False)
    assert (done.after, done.count) == ((after, done.after.count(new) or 1) if after else (raw, 0))


def test_what_cannot_be_changed_safely_is_left_with_its_reason():
    half_in = swap(r"6\S1/2; in", "61", "71")
    no_divider = swap(r"\S1/2;", "1/2", "0.5")
    unfinished = swap(r"\H25 ROOM 25", "25", "30")
    joined = swap("50% x%d", " x", "", mtext=False)  # would make %%d, a degree sign
    for done, reason in ((half_in, "stacked"), (no_divider, "stacked"), (unfinished, "never closed"), (joined, "code")):
        assert done.count == 0 and len(done.left) == 1 and reason in done.left[0]
    assert half_in.after == r"6\S1/2; in" and unfinished.after == r"\H25 ROOM 25" and joined.after == "50% x%d"


def test_regular_expressions_see_the_words_too():
    assert swap(r"\H2.5;CAM-{\L22}", r"CAM-(\d+)", r"C\1", regex=True).after == r"\H2.5;C22{\L}"
    assert swap(r"{\H5;AB}", "$", "!", regex=True).after == r"{\H5;AB!}"
    assert swap("A\\PB", r"(A)\s(B)", r"\2 \1", regex=True).after == "B A"
    assert swap(r"%%c50 x", r"(Ø\d+) x", r"\1", regex=True).after == "%%c50"
    assert swap("A\\PB", r"\\P", " ", regex=True).after == "A B"  # the code itself, asked for by its code


@pytest.mark.parametrize("find, regex", [(r"H\d+", True), ("{", False), ("\\", False), (";", False), ("%%", False), (r"\w+\|b1", True)])
def test_a_code_is_never_matched_by_a_find_that_names_none(find, regex):
    raw = r"{\H25;\fArial|b1;PUMP} %%d"
    assert swap(raw, find, "X", regex=regex) == words.Replaced(raw)


def test_the_codes_come_out_as_they_went_in():
    raw = r"{\fArial|b0;\H2.5x;\C1;AB \LCD\l} E\PF{\W0.8;G}\S1/2; H%%c"
    codes = [u.raw for u in words.units(raw, True)[0] if u.shown is None]
    for find in ("AB CD", "D", "B", "F", "G", "D E", "H"):
        done = swap(raw, find, "Z")
        assert done.count == 1 and [u.raw for u in words.units(done.after, True)[0] if u.shown is None] == codes


@pytest.mark.parametrize("raw", [
    "PUMP P-01", r"{\fArial|b1;ROOM 12}\PFFL 0.00", r"\A1;DN100", r"{\H25;\C1;AB \LCD\l} E{\W0.8;G}", r"a\\b \{x\}", r"\S1/2; in", r"A\~B",
])  # fmt: skip
def test_what_find_text_reads_is_what_a_change_is_matched_on(raw):
    """autocad_find_text reads a text with ``unformat``: a word it finds, find and replace must find too (a sign typed as a code apart, below)."""
    shown = "".join(" " if u.shown == "\n" else u.shown or "" for u in words.units(raw, True)[0])
    assert shown == words.unformat(raw)


@pytest.mark.parametrize("raw, found, replaced", [("%%c50", "%%c50", "Ø50"), (r"25 m\U+00B2", r"25 m\U+00B2", "25 m²"), ("90%%d", "90%%d", "90°")])
def test_where_the_two_still_differ(raw, found, replaced):
    """A sign typed as a code: the values of a count go by ``unformat``, so it stays; a search uses ``seen`` (#409)."""
    assert (words.unformat(raw), "".join(u.shown or "" for u in words.units(raw, True)[0])) == (found, replaced)


# ---- the tool ----------------------------------------------------------------------


class Text:
    Layer = "0"

    def __init__(self, handle, cls="AcDbMText", **facts):
        self.Handle, self.ObjectName = handle, cls
        self.__dict__.update(facts)


class Table(Text):
    Rows, Columns = 1, 2

    def __init__(self, handle, cells):
        super().__init__(handle, "AcDbTable")
        self.cells = cells

    def GetText(self, r, c):  # noqa: N802
        if self.cells[c] is None:
            raise RuntimeError("no such cell")
        return self.cells[c]

    def SetText(self, r, c, value):  # noqa: N802
        self.cells[c] = value


KINDS = {"text": "AcDbText", "mtext": "AcDbMText", "insert": "AcDbBlockReference", "mleader": "AcDbMLeader",
         "dimension": "AcDbRotatedDimension", "table": "AcDbTable"}  # fmt: skip


@pytest.fixture
def cad(monkeypatch):
    async def now(fn):
        return fn()

    def draw(*things):
        doc = SimpleNamespace(StartUndoMark=lambda: None, EndUndoMark=lambda: None, Blocks=SimpleNamespace(Count=0, Item=None))
        monkeypatch.setattr(text_tools, "get_doc", lambda: doc)
        monkeypatch.setattr(text_tools, "resolve_handles", lambda d, hs: [t for t in things if t.Handle in hs])
        monkeypatch.setattr(text_tools, "select_filtered",
                            lambda d, entity_type, layer: [t for t in things if t.ObjectName == KINDS[entity_type]])  # fmt: skip

    monkeypatch.setattr(text_tools, "run", now)
    monkeypatch.setattr(text_tools, "require_idle", lambda d: None)
    monkeypatch.setattr(text_tools, "iter_selection", lambda found: found)
    monkeypatch.setattr(text_tools, "discard_selection_set", lambda d: None)
    return draw


def ask(coro):
    said = asyncio.run(coro)
    assert not said.startswith("Error"), said
    return json.loads(said)


def test_every_kind_keeps_its_codes(cad):
    note, leader = Text("1", TextString=r"\H25;25"), Text("2", "AcDbMLeader", TextString=r"{\C25;25}")
    dim, line = Text("3", "AcDbRotatedDimension", TextOverride=r"\A1;25"), Text("4", "AcDbText", TextString="%%c25")
    table = Table("5", [r"{\W25;25}", "x"])
    plain = SimpleNamespace(TagString="A", TextString=r"\H25;", MTextAttribute=False)
    many = SimpleNamespace(TagString="B", TextString=r"\H25;25", MTextAttribute=True)
    insert = Text("6", "AcDbBlockReference", HasAttributes=True, GetAttributes=lambda: (plain, many))
    cad(note, leader, dim, line, table, insert)
    out = ask(text_tools.autocad_find_replace_text(find="25", replace="30"))
    assert (note.TextString, leader.TextString, dim.TextOverride) == (r"\H25;30", r"{\C25;30}", r"\A1;30")
    assert (line.TextString, table.cells, many.TextString) == ("%%c30", [r"{\W25;30}", "x"], r"\H25;30")
    assert plain.TextString == r"\H30;"  # a one-line attribute has no such codes: that is its text
    assert out["replaced"] == 7 and "not_replaced" not in out and "across_format" not in out


def test_what_was_not_replaced_and_what_ran_across_a_format_is_said(cad):
    cad(Text("1", TextString=r"\S1/2; 1/2"), Text("2", TextString=r"PU{\L1/2}"), Table("3", ["1/2", None]))
    out = ask(text_tools.autocad_find_replace_text(find="1/2", replace="0.5", dry_run=True))
    assert out["hit_count"] == 3 and out["not_replaced"]["count"] == 2
    told = {row["handle"]: row["reason"] for row in out["not_replaced"]["first"]}
    assert "stacked" in told["1"] and "no such cell" in told["3"]
    out = ask(text_tools.autocad_find_replace_text(find="PU1", replace="X", dry_run=True))
    assert out["across_format"] == 1 and "format" in out["note"]


def test_a_dimension_that_shows_its_own_measure_is_left(cad):
    dim = Text("1", "AcDbRotatedDimension", TextOverride="")
    cad(dim)
    assert ask(text_tools.autocad_find_replace_text(find=".*", replace="X", regex=True))["hit_count"] == 0
    assert dim.TextOverride == ""


def test_a_replacement_that_names_no_group_is_refused_not_ignored(cad):
    cad(Text("1", TextString="A"))
    said = asyncio.run(text_tools.autocad_find_replace_text(find="A", replace=r"\3", regex=True))
    assert said.startswith("Error") and "replace" in said


def test_cleaning_keeps_the_braces_and_backslashes_that_are_words(cad):
    note, stuck = Text("1", TextString=r"{\H5;\{A\} C:\\dwg}\PB"), Text("2", TextString=r"\H5;B")
    cad(note)
    ask(text_tools.autocad_text_clean(handles=["1"]))
    assert note.TextString == r"\{A\} C:\\dwg\PB"

    class Locked(Text):
        def __setattr__(self, name, value):
            if name == "TextString" and "TextString" in self.__dict__:
                raise RuntimeError("on a locked layer")
            super().__setattr__(name, value)

    note.TextString = r"\H5;C"
    cad(Locked("3", TextString=r"\H5;A"), note, stuck)
    note.TextString = r"\H5;C"
    out = ask(text_tools.autocad_text_clean(handles=["3", "1", "2"]))
    assert out["cleaned"] == 2 and (note.TextString, stuck.TextString) == ("C", "B")
    assert [f["handle"] for f in out["failed"]] == ["3"] and "locked" in out["failed"][0]["reason"]


def test_a_count_says_what_it_did_not_count(cad, monkeypatch):
    """A count of DN50 that leaves out the labels and the tables looked like the whole drawing (#408)."""
    monkeypatch.setattr(text_tools, "faster_read", lambda *a, **k: None)

    def refuses():
        raise RuntimeError("no attributes")

    tag = SimpleNamespace(TagString="SIZE", TextString="DN50")
    cad(Text("1", TextString="DN50"), Text("2", "AcDbMLeader", TextString="DN50"),
        Text("3", "AcDbBlockReference", HasAttributes=True, GetAttributes=lambda: [tag]),
        Text("4", "AcDbBlockReference", HasAttributes=True, GetAttributes=refuses))  # fmt: skip
    count = lambda **more: json.loads(asyncio.run(text_tools.autocad_count_text(**more)))  # noqa: E731
    out = count()
    assert out["counts"] == {"DN50": 2}
    where, silent = out["not_counted"]
    assert all(word in where for word in ("multileaders", "dimensions", "tables", "blocks", "autocad_find_text"))
    assert silent == "1 block(s) that would not give their attributes."
    assert len(count(source="text")["not_counted"]) == 1
    assert "multileaders" not in count(source="attributes")["not_counted"][0]
