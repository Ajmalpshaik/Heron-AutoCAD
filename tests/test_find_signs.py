"""A sign typed as a code (%%c, %%d, \\U+00B2) is found as it is seen, and as it is typed (#409, D-182). No AutoCAD."""

from __future__ import annotations

import pytest
from test_find_and_list import answer, block, text
from test_find_and_list import cad as listing  # noqa: F401 - a fixture
from test_find_text_places import Definition, cad, dimension, label, table  # noqa: F401 - cad is a fixture

from autocad_mcp.acad.text import seen, unformat
from autocad_mcp.tools import query, text_tools

PIPES = [
    text("T1", "%%c50"),
    text("T2", "Ø50"),
    text("T3", r"{\fArial|b0;\U+00D850} CHW"),
    text("T4", "45%%D BEND"),
    text("T5", "DN50 %%p5"),
    text("T6", "%%uPUMP%%u ROOM"),
    block("B1", "TAG", attributes=[("SIZE", "%%c80")]),
    label("L1", r"\A1;%%c80 CHWS"),
    dimension("D1", "%%c<>"),
    table("S1", [["SIZE", "%%c65"]]),
]


def found(words, **more):
    return [m["handle"] for m in answer(query.autocad_find_text(query=words, **more))["matches"]]


@pytest.mark.parametrize("plugin", [True, False])
@pytest.mark.parametrize("words, match, handles", [
    ("Ø50", "contains", ["T1", "T2", "T3"]),
    ("ø50", "contains", ["T1", "T2", "T3"]),
    ("45°", "contains", ["T4"]),
    ("±5", "contains", ["T5"]),
    ("pump room", "contains", ["T6"]),
    ("Ø80", "contains", ["B1", "L1"]),
    ("Ø", "contains", ["T1", "T2", "T3", "B1", "L1", "D1", "S1"]),
    ("Ø##", "wildcard", ["T1", "T2", "B1", "S1"]),
    (r"^Ø\d+$", "regex", ["T1", "T2", "B1", "S1"]),
    # As it was before: the code itself.
    ("%%c50", "contains", ["T1"]),
    (r"\U+00D8", "contains", ["T3"]),
    ("%%c##", "wildcard", ["T1", "B1", "S1"]),
    ("^%%c", "regex", ["T1", "B1", "L1", "D1", "S1"]),
    ("~*%%*", "wildcard", ["T2", "T3", "S1"]),  # "all but those with a code" still leaves them out; S1 by its heading
])  # fmt: skip
def test_a_sign_is_found_as_it_is_seen_and_as_it_is_typed(cad, plugin, words, match, handles):  # noqa: F811
    cad.use(plugin)
    cad.draw(PIPES)
    assert found(words, match=match) == handles


def test_the_answer_gives_the_text_as_it_is_stored(cad):  # noqa: F811
    cad.draw(PIPES)
    assert [m["text"] for m in answer(query.autocad_find_text(query="Ø50"))["matches"]] == [
        "%%c50", "Ø50", r"{\fArial|b0;\U+00D850} CHW"]  # fmt: skip


def test_inside_a_block_too(cad):  # noqa: F811
    cad.doc.Blocks.append(Definition("LEGEND", [text("P1", "%%c50 PIPE")]))
    assert answer(query.autocad_find_text(query="Ø50"))["in_blocks"]["names"] == ["LEGEND"]


@pytest.fixture
def count(cad, monkeypatch):  # noqa: F811
    for name in ("run", "get_doc"):
        monkeypatch.setattr(text_tools, name, getattr(query, name))
    cad.draw([text("1", "%%c50"), text("2", "%%C50"), text("3", "Ø50"), text("4", "DN50"), text("5", "dn50"), text("6", "%%c65")])
    return lambda **more: answer(text_tools.autocad_count_text(source="text", **more))


def test_a_count_matches_the_words_seen_and_keeps_its_values(count):
    out = count(pattern=r"^Ø\d+")
    assert out["counts"] == {"%%C50": 2, "%%C65": 1, "Ø50": 1} and out["total"] == 4
    assert count(pattern="^%%c")["counts"] == {"%%C50": 2, "%%C65": 1}


def test_a_count_says_when_one_text_is_counted_apart(count):
    assert count()["counted_apart"] == [{"text": "Ø50", "values": ["%%C50", "Ø50"], "total": 3}]
    raw = count(normalise=False)["counted_apart"]  # capitals are apart there because that was asked for
    assert raw == [{"text": "Ø50", "values": ["%%C50", "%%c50", "Ø50"], "total": 3}]
    assert "counted_apart" not in count(pattern="DN|65") and "counted_apart" not in count(pattern="DN", normalise=False)


def test_a_text_without_a_sign_is_read_as_before():
    for raw in ("50%", r"\A1;DN100", r"{\H2;A}\PB", "%%", "%%x5", r"\U+00"):
        assert seen(raw) == unformat(raw)
