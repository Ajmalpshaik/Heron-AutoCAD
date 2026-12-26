"""A batch typed but never started is called off and sent once more (live, 2026-12-02).

The first ``autocad_batch_draw`` on a fresh drawing right after
``autocad_zoom`` (or a CTAB set by run_lisp) timed out at 60 s with nothing
drawn; the same step again ran at once. A try that has not opened its output
file has drawn nothing, so it is called off (its go file deleted: if AutoCAD
runs its pieces later, none draws) and the batch is sent once more.
"""

from __future__ import annotations

import asyncio
import json
import os
import re

import pytest

from autocad_mcp.acad.lisp import (
    _built_name,
    batch_token,
    build_chunks,
    dotted,
    go_path,
    lisp_string,
)
from autocad_mcp.core.errors import AutocadError
from autocad_mcp.tools import batch


def _point():
    return [dotted(0, lisp_string("POINT"))]


class TestTheGuards:
    PATH = r"C:\temp\mcp_batch_0123456789ab.txt"

    def test_the_first_piece_starts_only_while_the_go_file_is_there(self):
        start = build_chunks([_point()], True, self.PATH)[1]
        assert start.startswith('(progn (if (findfile "C:/temp/mcp_batch_0123456789ab.txt.go")')
        assert start.index("findfile") < start.index("(open ")
        assert start.index("findfile") < start.index("vla-startundomark")

    def test_every_drawing_piece_and_the_end_check_the_token(self):
        chunks = build_chunks([_point()] * 3, True, self.PATH)
        token = '(= *heron-tok* "0123456789ab")'
        assert '(setq *heron-tok* "0123456789ab")' in chunks[1]
        for piece in chunks[2:]:
            assert token in piece, piece[:80]
        for piece in chunks:
            if "(entmake" in piece:
                assert piece.index(token) < piece.index("(entmake")

    def test_a_long_entity_is_drawn_only_under_the_token(self):
        pairs = [dotted(0, lisp_string("LWPOLYLINE"))] + [dotted(10, f"(list {i}.0 {i}.0)") for i in range(300)]
        chunks = build_chunks([pairs], True, self.PATH)
        drawing = [c for c in chunks if f"(entmake {_built_name(self.PATH)})" in c]
        assert drawing and all('(= *heron-tok* "0123456789ab")' in c for c in drawing)

    def test_a_try_waiting_unread_never_adds_to_the_entity_of_the_next(self):
        """Sent another way, the retry runs first, and the first try's pieces may land between its own (2026-12-26)."""
        pairs = [dotted(0, lisp_string("LWPOLYLINE"))] + [dotted(10, f"(list {i}.0 {i}.0)") for i in range(300)]
        first, again = self.PATH, r"C:\temp\mcp_batch_0123456789ab_2.txt"
        assert _built_name(first) != _built_name(again)
        assert _built_name(first) not in " ".join(build_chunks([pairs], True, again))

    def test_the_token_is_short_and_a_retry_has_its_own(self):
        assert batch_token(self.PATH) == "0123456789ab"
        assert batch_token(r"C:\temp\mcp_batch_0123456789ab_2.txt") == "0123456789ab_2"
        assert go_path(self.PATH) == self.PATH + ".go"


class LazyAutoCAD:
    """Takes typed input; runs it only from the try numbers in ``runs`` (1 = first try)."""

    def __init__(self, runs=(2,), late_first=False):
        self.runs = set(runs)
        self.late_first = late_first
        self.tries: list[list[str]] = []
        self.typed: list[bool] = []  # each try: by the plug-in, or over COM
        self.com: list[str] = []

    def GetVariable(self, name):
        return {"DWGNAME": "a.dwg", "TILEMODE": 1, "CTAB": "Model", "CVPORT": 2}.get(name, 0)

    def SendCommand(self, piece):
        self.com.append(piece)
        if '"DONE"' in piece:
            lines, self.com = self.com, []
            self.type_in(lines, typed=False)

    def type_in(self, lines, typed=True):
        self.typed.append(typed)
        self.tries.append(list(lines))
        if len(self.tries) in self.runs:
            self.execute(lines)
        return True

    def execute(self, lines):
        """What AutoCAD would do with the lines: honour the go file, write the output."""
        text = "\n".join(lines)
        out = re.search(r'\(open "([^"]+)" "w"\)', text).group(1)
        go = re.search(r'\(findfile "([^"]+)"\)', text).group(1)
        if not os.path.isfile(go):
            return False  # called off: the first piece does nothing, so nothing after it draws
        with open(out, "w") as fh:
            fh.write("2A\nDONE\n")
        return True


def _draw(monkeypatch, acad, tmp_path, afresh=True):
    if afresh:
        monkeypatch.setattr(batch, "_unread", {})

    async def run(fn):
        return fn()

    monkeypatch.setattr(batch.tempfile, "gettempdir", lambda: str(tmp_path))
    monkeypatch.setattr(batch, "run", run)
    monkeypatch.setattr(batch, "get_doc", lambda: acad)
    monkeypatch.setattr(batch, "require_idle", lambda d: None)
    monkeypatch.setattr(batch, "ensure_layer", lambda d, name: (None, False))
    monkeypatch.setattr(batch, "quiet_sender", lambda: acad.type_in)
    monkeypatch.setattr(batch, "quiet_limit", lambda: None)
    monkeypatch.setattr(batch, "FIRST_OUTPUT_WAIT", 0.05)
    monkeypatch.setattr(batch, "CALL_OFF_SETTLE", 0.01)
    monkeypatch.setattr(batch, "OUTPUT_TIMEOUT", 0.2)
    body = batch.autocad_batch_draw.__wrapped__
    return json.loads(asyncio.run(body(operations=[{"type": "point", "position": [0, 0]}])))


def test_a_first_try_that_never_starts_is_sent_once_more_and_says_so(monkeypatch, tmp_path):
    acad = LazyAutoCAD(runs=(2,))
    result = _draw(monkeypatch, acad, tmp_path)
    assert len(acad.tries) == 2
    assert result["created"] == 1 and result["handles"] == ["2A"]
    assert "called off" in result["retried"] and "sent once more" in result["retried"]


def test_the_second_try_goes_over_com_and_so_do_the_next_batches(monkeypatch, tmp_path):
    """After one SendCommand AutoCAD leaves typed text unread (live, 2026-12-26): typing it again waited 60 s."""
    acad = LazyAutoCAD(runs=(2, 3))
    _draw(monkeypatch, acad, tmp_path)
    assert acad.typed == [True, False]
    result = _draw(monkeypatch, acad, tmp_path, afresh=False)
    assert acad.typed == [True, False, False] and "retried" not in result
    monkeypatch.setattr(batch, "QUIET_UNREAD_FOR", 0.0)
    acad.runs.add(4)
    _draw(monkeypatch, acad, tmp_path, afresh=False)
    assert acad.typed[-1] is True  # and typed again once a while has passed


def test_the_called_off_try_can_never_draw_later(monkeypatch, tmp_path):
    acad = LazyAutoCAD(runs=(2,))
    _draw(monkeypatch, acad, tmp_path)
    # AutoCAD gets round to the first try's input after all: it must do nothing.
    assert acad.execute(acad.tries[0]) is False


def test_a_batch_that_starts_at_once_is_sent_once(monkeypatch, tmp_path):
    acad = LazyAutoCAD(runs=(1,))
    result = _draw(monkeypatch, acad, tmp_path)
    assert len(acad.tries) == 1 and "retried" not in result


def test_never_started_twice_is_refused_as_nothing_drawn_and_nothing_left_to_run(monkeypatch, tmp_path):
    acad = LazyAutoCAD(runs=())
    with pytest.raises(AutocadError) as caught:
        _draw(monkeypatch, acad, tmp_path)
    assert "nothing was drawn" in str(caught.value) and "sent twice" in str(caught.value)
    assert len(acad.tries) == 2
    assert acad.execute(acad.tries[0]) is False and acad.execute(acad.tries[1]) is False


def test_no_file_is_left_in_the_temp_folder(monkeypatch, tmp_path):
    _draw(monkeypatch, LazyAutoCAD(runs=(2,)), tmp_path)
    assert list(tmp_path.iterdir()) == []
