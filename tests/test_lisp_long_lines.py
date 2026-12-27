"""One AutoLISP form is never typed as one line AutoCAD freezes on (D-202)."""

from __future__ import annotations

import json
import re

import pytest

from autocad_mcp.acad.lisp_forms import (
    FORM_MAX_CHARS,
    LINE_MAX_CHARS,
    LispTextError,
    break_long_lines,
)
from autocad_mcp.tools.advanced import lisp_wrapper

FREEZES_AT = 2047  # measured in AutoCAD 2027: 2,046 characters run, 2,047 never come back


def ones(total: int) -> str:
    head, tail = "(setq a (list ", "))"
    count = total - len(head) - len(tail)
    return head + "1" + " 1" * ((count - 1) // 2) + tail


def longest(text: str) -> int:
    return max(len(line) for line in text.split("\n"))


def test_the_limit_is_under_what_was_measured():
    assert LINE_MAX_CHARS < FREEZES_AT


def test_the_longest_form_allowed_goes_over_two_lines_and_reads_the_same():
    form = ones(FORM_MAX_CHARS - 1)
    sent = lisp_wrapper(form)
    assert longest(sent) <= LINE_MAX_CHARS and sent.count("\n") == 2
    assert form in sent.replace("\n", " ")


def test_a_short_call_is_typed_as_before():
    sent = lisp_wrapper("(+ 1 2)")
    assert sent.count("\n") == 1 and sent.endswith("(princ)\n")


@pytest.mark.parametrize("text", ["(princ) " * 400, "_.CIRCLE 0,0 5 " * 200, "x" * 3000, "(setq a 1)"])
def test_whole_short_forms_and_command_words_are_left_alone(text):
    assert break_long_lines(text) == text


def test_no_break_inside_a_string():
    text = '(setq a "' + "b c " * 480 + '" d "' + "e f " * 100 + '")'
    sent = break_long_lines(text)
    strings = re.compile(r'"[^"]*"')
    assert "\n" in sent and longest(sent) <= LINE_MAX_CHARS
    assert strings.findall(sent) == strings.findall(text)


def test_an_escaped_quote_does_not_end_the_string():
    text = '(setq a "x\\" ' + "y z " * 300 + '" b (list ' + "1 " * 500 + "))"
    first = break_long_lines(text).split("\n")[0]
    assert first.endswith("1") and longest(break_long_lines(text)) <= LINE_MAX_CHARS


def test_no_break_inside_a_comment():
    text = "(setq a ;| " + "note here " * 60 + "|; (list " + "1 " * 900 + "))"
    sent = break_long_lines(text)
    assert "\n" in sent and "\n" not in sent[: sent.index("|;")]


def test_no_break_between_forms():
    # There a line break is an Enter for a command left open.
    text = "(princ) (setq a (list " + "1 " * 1100 + ")) (princ)"
    lines = break_long_lines(text).split("\n")
    assert lines[0].count("(") > lines[0].count(")")


def test_a_line_break_already_there_counts():
    text = "(progn\n" + ("(setq a " + "1 " * 400 + ")\n") * 4 + ")"
    assert break_long_lines(text) == text


def test_one_string_too_long_is_refused():
    with pytest.raises(LispTextError, match="strcat"):
        break_long_lines('(setq a "' + "x" * 2100 + '")')


def test_the_command_tool_breaks_it_too(monkeypatch):
    import asyncio
    import contextlib

    from autocad_mcp.tools import advanced

    class Doc:
        def __init__(self):
            self.sent = []

        def SendCommand(self, text):
            self.sent.append(text)

        def GetVariable(self, name):
            return 0

        def SetVariable(self, name, value):
            pass

    doc = Doc()

    async def run(work, *args, **kwargs):
        return work()

    monkeypatch.setattr(advanced, "get_doc", lambda: doc)
    monkeypatch.setattr(advanced, "run", run)
    monkeypatch.setattr(advanced, "require_idle", lambda d: None)
    monkeypatch.setattr(advanced, "undo_mark", lambda d: contextlib.nullcontext())
    said = asyncio.run(advanced.autocad_send_command(command=ones(2301)))
    assert json.loads(said[said.index("{"):]) and longest(doc.sent[0]) <= LINE_MAX_CHARS
    refused = asyncio.run(advanced.autocad_send_command(command='(setq a "' + "x" * 2100 + '")'))
    assert "Nothing was sent" in refused and len(doc.sent) == 1
