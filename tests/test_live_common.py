"""What the live checks share: no close straight after a save, a second chat that stays in the runner's drawing, pictures read.

No AutoCAD: the drawings and the plug-in are stand-ins.
"""

from __future__ import annotations

import asyncio
import io
import json
import os
import sys
import time
import types

import pytest
from live_fakes import load
from live_rows import BLANK, outline

lc = load("live_common")
runner = load("live_check")
helper = load("live_second_chat")
blocks = load("live_check_blocks")


class _Doc:
    def __init__(self, name, path, said):
        self.Name, self.FullName, self._said = name, path, said

    def Close(self, save):
        self._said.append(("close", save))

    def Activate(self):
        pass


@pytest.fixture
def one_drawing(monkeypatch, tmp_path):
    """One drawing of the runner's own, on disk, and what was done in which order."""
    from autocad_mcp.core import connection
    from autocad_mcp.tools import document

    said = []
    file = tmp_path / "lc-x.dwg"
    file.write_bytes(b"x")
    doc = _Doc("lc-x.dwg", str(file), said)
    app = types.SimpleNamespace(Documents=types.SimpleNamespace(Count=1, Item=lambda i: doc))

    async def run(work):
        return work()

    async def sleep(seconds):
        said.append(("wait", seconds))

    async def status():
        said.append(("look", None))
        return "{}"

    for module in (connection, runner):
        monkeypatch.setattr(module, "get_app", lambda: app)
        monkeypatch.setattr(module, "run", run)
    monkeypatch.setattr(asyncio, "sleep", sleep)
    monkeypatch.setattr(document, "autocad_status", status)
    return types.SimpleNamespace(ctx=lc.Context(folder=tmp_path, extra=["lc-x.dwg"]), file=file, said=said)


WAITED = [("wait", lc.AFTER_SAVE), ("look", None), ("close", False)]


class TestNeverACloseStraightAfterASave:
    """The plug-in of 1.10.0 ended AutoCAD when a drawing was saved and closed at once (D-191)."""

    def test_a_row_waits_and_looks_once_before_it_closes(self, one_drawing):
        asyncio.run(lc.close_drawing(one_drawing.ctx, "lc-x.dwg"))
        assert one_drawing.said == WAITED and one_drawing.ctx.extra == []
        assert lc.AFTER_SAVE >= 1

    def test_so_does_the_end_of_the_run(self, one_drawing):
        asyncio.run(runner.close_scratch(one_drawing.ctx, None))
        assert one_drawing.said == WAITED

    def test_a_drawing_saved_long_ago_is_closed_at_once(self, one_drawing):
        os.utime(one_drawing.file, (time.time() - 600,) * 2)
        asyncio.run(lc.close_drawing(one_drawing.ctx, "lc-x.dwg"))
        assert one_drawing.said == [("close", False)]

    def test_a_drawing_never_saved_is_no_file(self):
        assert not lc.saved_lately(["", "Drawing2.dwg"], time.time())

    def test_no_drawing_of_another_is_closed(self, one_drawing):
        one_drawing.ctx.extra = []
        with pytest.raises(lc.Failed, match="only its own"):
            asyncio.run(lc.close_drawing(one_drawing.ctx, "lc-x.dwg"))
        assert one_drawing.said == []

    def test_the_drawing_made_for_the_folder_check_waits_too(self, one_drawing, monkeypatch):
        """Row Y4: it is saved and closed again, and the drawing is on disk but not open after it."""

        async def made(ctx, folder, name):
            one_drawing.said.append(("save", f"{folder}/{name}"))
            ctx.extra.append("lc-x.dwg")
            return one_drawing.file

        one_drawing.ctx.extra = []
        monkeypatch.setattr(lc, "other_drawing", made)
        name = asyncio.run(blocks._closed_drawing(one_drawing.ctx, one_drawing.ctx.folder / "LC-Y4" / "a-closed.dwg"))
        assert one_drawing.said == [("save", "LC-Y4/a-closed.dwg"), *WAITED]
        assert name == "lc-x.dwg" and one_drawing.ctx.extra == []

    @pytest.mark.parametrize("name", ["live_check_blocks", "live_check_newer_tools", "live_check_drawings", "live_check_sessions"])
    def test_the_new_files_close_and_save_only_through_the_helpers(self, name):
        words = (lc.ROOT / "tools" / f"{name}.py").read_text(encoding="utf-8")
        assert ".Close(" not in words and ".SaveAs(" not in words and "SendCommand" not in words


class TestTheSecondChat:
    """To the plug-in another process is another chat. It never works in a drawing that is not the runner's."""

    def _answers(self, monkeypatch, front, *calls):
        from autocad_mcp.core.registry import mcp

        ran = []

        async def call_tool(name, arguments, context):
            ran.append((name, arguments))
            if name == "autocad_undo_last":
                raise RuntimeError("no change")
            return types.SimpleNamespace(content=[types.SimpleNamespace(text="{}"), types.SimpleNamespace(data=b"")])

        async def front_drawing():
            return front

        monkeypatch.setattr(mcp, "call_tool", call_tool)
        monkeypatch.setattr(helper, "front_drawing", front_drawing)
        out = io.StringIO()
        asyncio.run(helper.serve(io.StringIO("".join(json.dumps(c) + "\n" for c in calls)), out))
        return ran, [json.loads(line)["answer"] for line in out.getvalue().splitlines()]

    def test_it_works_in_the_runners_drawing(self, monkeypatch):
        call = {"tool": "autocad_draw_circle", "arguments": {"radius": 1}, "drawing": r"C:\T\LC-A.dwg"}
        ran, said = self._answers(monkeypatch, r"c:\t\lc-a.dwg", call)
        assert ran == [("autocad_draw_circle", {"radius": 1})] and said == ["{}"]

    @pytest.mark.parametrize("drawing", ["", None, r"C:\T\lc-a.dwg"])
    def test_with_another_drawing_in_front_it_sends_nothing(self, monkeypatch, drawing):
        ran, said = self._answers(monkeypatch, r"C:\Job\Plan.dwg", {"tool": "autocad_draw_circle", "drawing": drawing})
        assert ran == [] and said[0].startswith("Error:")

    def test_it_may_look_and_pick_anywhere(self, monkeypatch):
        ran, _ = self._answers(monkeypatch, r"C:\Job\Plan.dwg", {"tool": "autocad_status", "drawing": ""},
                               {"tool": "autocad_use_autocad", "arguments": {"pid": 5}, "drawing": ""})
        assert [name for name, _ in ran] == ["autocad_status", "autocad_use_autocad"]

    def test_an_error_is_an_answer_and_it_goes_on(self, monkeypatch):
        _, said = self._answers(monkeypatch, "a.dwg", {"tool": "autocad_undo_last", "drawing": "a.dwg"}, {"tool": "autocad_status"})
        assert said == ["Error: no change", "{}"]

    def test_a_chat_that_does_not_answer_is_ended(self, monkeypatch):
        ended = []

        class Slow:
            LONGEST = 0.05

            def ask(self, tool, arguments, drawing):
                time.sleep(0.3)

            def end(self):
                ended.append(True)

        monkeypatch.setattr(lc, "SecondChat", Slow)
        monkeypatch.setattr(lc, "_second", None)
        with pytest.raises(lc.Refused, match="did not answer"):
            asyncio.run(lc.second_chat(lc.Context(), "autocad_status", drawing="a.dwg"))
        assert ended == [True] and lc._second is None


class TestTwoAutocadsConnected:
    def _ready(self, monkeypatch, status, connected):
        from autocad_mcp.tools import document

        async def answer():
            return status

        async def padlocks():
            return {"changes": True, "publish": False, "admin": False, "ask_to_keep": False}

        async def kind(heron):
            return {"plugin": "1.10.0", "new_plugin": True}

        monkeypatch.setattr(document, "autocad_status", answer)
        monkeypatch.setattr(lc, "read_padlocks", padlocks)
        monkeypatch.setattr(lc, "plugin_kind", kind)
        monkeypatch.setattr(lc, "autocads_connected", lambda: connected)
        ctx = lc.Context()
        return asyncio.run(runner.ready(ctx)), ctx

    def test_with_none_picked_it_says_how_to_pick(self, monkeypatch, capsys):
        code, _ = self._ready(monkeypatch, "Error: 2 AutoCADs are connected to Heron: ... Nothing was sent to AutoCAD.", 2)
        assert code == 1 and "--autocad" in capsys.readouterr().out

    @pytest.mark.parametrize(("connected", "second"), [(1, False), (2, True)])
    def test_the_rows_for_two_run_only_with_two(self, monkeypatch, connected, second):
        code, ctx = self._ready(monkeypatch, '{"version": "26.0s", "heron": {"connected": true}}', connected)
        assert code is None and ctx.padlocks["second_autocad"] is second
        assert (lc.unmet(frozenset({"second_autocad"}), ctx.padlocks) is None) is second

    def test_autocad_picks_that_one_first(self, monkeypatch, capsys):
        from autocad_mcp.tools import document

        asked = []

        async def use(pid):
            asked.append(pid)
            return "Error: No AutoCAD connected to Heron has process 4242."

        monkeypatch.setattr(document, "autocad_use_autocad", use)
        monkeypatch.setattr(sys, "argv", ["live_check.py", "--row", "BS1", "--autocad", "4242"])
        assert asyncio.run(runner.main()) == 1
        assert asked == [4242] and "Cannot work in process 4242" in capsys.readouterr().out


class TestReadingAPicture:
    def test_the_box_round_what_is_drawn(self):
        seen = lc.ink(outline(3, 3, 34, 17))
        assert (seen.left, seen.right, seen.top, seen.bottom) == (3, 36, 3, 19)
        assert seen.shape == 2.0 and seen.fills == 0.85

    def test_nothing_drawn(self):
        assert lc.ink(BLANK) is None

    def test_an_arrowhead_is_thicker_than_a_line(self):
        size = (240, 240)
        line, arrow = lc.ink(outline(120, 119, 120, 2, size)), lc.ink(outline(120, 100, 100, 40, size, filled=True))
        assert line.thick < 0.02 and arrow.thick > 0.15

    @pytest.mark.parametrize("how", [1, 2, 3, 4])
    def test_every_way_a_png_packs_its_rows(self, how):
        """AutoCAD's plotter picks a filter for each row; whichever it is, the same pixels come out."""
        import struct
        import zlib

        rows = [[255] * 12, [255, 0, 0, 9, 200, 255, 0, 0, 0, 17, 255, 255], [255] * 6 + [0] * 6]
        step, packed, before = 3, b"", [0] * 12
        for row in rows:
            line = []
            for i, now in enumerate(row):
                a, b, c = (row[i - step], before[i], before[i - step]) if i >= step else (0, before[i], 0)
                guess = a + b - c
                paeth = min((abs(guess - v), n, v) for n, v in enumerate((a, b, c)))[2]
                line.append((now - {1: a, 2: b, 3: (a + b) // 2, 4: paeth}[how]) & 255)
            packed, before = packed + bytes([how, *line]), row

        def part(kind, content):
            return struct.pack(">I", len(content)) + kind + content + struct.pack(">I", zlib.crc32(kind + content))

        picture = b"\x89PNG\r\n\x1a\n" + part(b"IHDR", struct.pack(">IIBBBBB", 4, 3, 8, 2, 0, 0, 0)) + part(b"IDAT", zlib.compress(packed))
        assert [list(row) for row in lc._png_rows(picture)[2]] == rows
