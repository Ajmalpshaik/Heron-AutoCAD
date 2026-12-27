"""No AutoLISP form is typed as a line AutoCAD freezes on (D-202, #452)."""

from __future__ import annotations

import asyncio

import pytest

from autocad_mcp.acad.lisp_forms import (
    FORM_MAX_CHARS,
    LINE_MAX_CHARS,
    LispTextError,
    refuse_long_line,
)
from autocad_mcp.tools import advanced

FREEZES_AT = 2047  # measured in AutoCAD 2027: 2,046 characters run, 2,047 never come back


def ones(total: int) -> str:
    head, tail = "(setq a (list ", "))"
    count = total - len(head) - len(tail)
    return head + "1" + " 1" * ((count - 1) // 2) + tail


def test_the_limits_are_under_what_was_measured():
    assert LINE_MAX_CHARS < FREEZES_AT
    assert len(advanced.lisp_wrapper("(a" + "b" * (FORM_MAX_CHARS - 3) + ")")) <= LINE_MAX_CHARS


@pytest.mark.parametrize("text", [
    "(princ) " * 400, "_.CIRCLE 0,0 5 " * 200, "x" * 3000, "(setq a 1)", ones(1901),
    "(progn\n" + ("(setq a " + "1 " * 400 + ")\n") * 4 + ")",
])
def test_what_autocad_reads_goes_through_as_it_is(text):
    assert refuse_long_line(text) == text


@pytest.mark.parametrize("text", [
    ones(2301), '(setq a "' + "x" * 2100 + '")', "(princ) " + ones(2301),
    "(setq a ;| " + "note " * 420 + "|; 1)", '(setq a "x\\" ' + "y " * 1000 + '")',
])
def test_a_form_too_long_for_one_line_is_refused(text):
    with pytest.raises(LispTextError, match="freezes"):
        refuse_long_line(text)


def test_the_command_tool_refuses_it_before_anything_is_sent(monkeypatch):
    def reached(*args, **kwargs):
        raise AssertionError("AutoCAD was reached")

    monkeypatch.setattr(advanced, "run", reached)
    said = asyncio.run(advanced.autocad_send_command(command=ones(2301)))
    assert "freezes" in said and "Nothing was sent" in said
