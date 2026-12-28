"""Shared by the tests of live_check_newer_tools, live_check_drawings and live_check_sessions.

A row has one recording it passes, and at least one change to that recording which it must
fail (or, for a set-up that is not there, must call "not run"). ``Rows`` plays them, and
sees to it each time that the drawings the row opened are closed again.
"""

from __future__ import annotations

import struct
import tempfile
import types
import zlib
from pathlib import Path
from typing import Any

from live_fakes import Raw, Verdict, lc, play

from autocad_mcp.core.releases import RELEASES


def ctx_with(**padlocks: Any) -> lc.Context:
    return lc.Context(version="27.0", padlocks={
        "changes": True, "admin": True, "publish": True, "ask_to_keep": False, "erase_question": False,
        "plugin": RELEASES[-1][0], "new_plugin": True, "second_autocad": True, **padlocks,
    })  # fmt: skip


def png(rows: list[list[int]]) -> Any:
    """A real little PNG of grey pixels, one row of bytes after another."""

    def part(kind: bytes, content: bytes) -> bytes:
        return struct.pack(">I", len(content)) + kind + content + struct.pack(">I", zlib.crc32(kind + content))

    head = struct.pack(">IIBBBBB", len(rows[0]), len(rows), 8, 0, 0, 0, 0)
    pixels = zlib.compress(b"".join(b"\0" + bytes(row) for row in rows))
    return types.SimpleNamespace(data=b"\x89PNG\r\n\x1a\n" + part(b"IHDR", head) + part(b"IDAT", pixels) + part(b"IEND", b""))


def outline(left: int, top: int, wide: int, high: int, size: tuple[int, int] = (40, 24), filled: bool = False) -> Any:
    """A picture with one rectangle in it, by its lines or filled."""
    rows = [[255] * size[0] for _ in range(size[1])]
    for y in range(top, top + high):
        for x in range(left, left + wide):
            if filled or y in (top, top + high - 1) or x in (left, left + wide - 1):
                rows[y][x] = 0
    return png(rows)


BLANK = png([[255] * 40 for _ in range(24)])


def shots(*pictures: Any, **info: Any) -> Raw:
    return Raw([*pictures, lc.json.dumps(info)])


class Rows:
    """The recordings of one module: ``good[row]``, and ``bad`` as (row, what changes, words of the evidence)."""

    def __init__(self, module: Any, good: dict[str, dict[str, Any]], bad: list[tuple[str, dict[str, Any], str]],
                 not_run: list[tuple[str, dict[str, Any], str]]) -> None:
        self.checks = {check.row: check for check in module.CHECKS}
        self.good, self.bad, self.not_run = good, bad, not_run

    def play(self, monkeypatch: Any, row: str, change: dict[str, Any] | None = None, **padlocks: Any) -> Verdict:
        ctx = ctx_with(**padlocks)
        closed: list[str] = []

        def fresh(name: str | None = None, check: bool = True) -> str:
            ctx.extra.append(name or f"Drawing{len(ctx.extra) + 2}.dwg")
            return ctx.extra[-1]

        def close(name: str) -> None:
            ctx.extra.remove(name)
            closed.append(name)

        base = {"lc.in_front": None, "lc.fresh": fresh, "lc.close_drawing": close}
        if "autocad_open_drawing" in self.good[row]:
            base["lc.open_drawing"] = lambda path: fresh(Path(path).name)
        with tempfile.TemporaryDirectory() as folder:
            ctx.folder = Path(folder)
            verdict = play(monkeypatch, self.checks[row], {**base, **self.good[row], **(change or {})}, ctx)
        assert ctx.extra == [], f"{row} left drawings open: {ctx.extra}"
        verdict.calls.append(("closed", {"names": closed}))
        return verdict

    def complete(self) -> None:
        """Every row with a script has a recording it passes and one it fails."""
        rows = set(self.checks)
        assert set(self.good) == rows
        assert {row for row, _, _ in self.bad} == rows
