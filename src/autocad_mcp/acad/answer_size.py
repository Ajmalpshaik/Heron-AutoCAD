"""How long an answer may be, so the chat can always read it (#304, #311, D-168).

A chat refuses a tool answer over its own limit (25,000 tokens in Claude Code)
and the whole answer is lost. Coordinates and handles run to about two
characters a token, so an answer is kept under MOST_CHARS. A list stops at the
last row that fits and the tool says where to go on; one object too big on its
own (a polyline of thousands of vertices) has its longest parts cut, and says so.
"""

from __future__ import annotations

import json
from typing import Any

MOST_CHARS = 40_000
# Kept for what stands round the rows: the counts, the filters, a note.
ENVELOPE = 2_000


def size_in_answer(value: Any, depth: int = 0) -> int:
    """The characters a value takes in the answer, indented as registry.dumps indents it."""
    text = json.dumps(value, indent=2, default=str)
    return len(text) + 2 * depth * (text.count("\n") + 1) + 2


class Room:
    """The room left in one answer. take() says whether the next row still fits, and counts it."""

    def __init__(self, most: int = MOST_CHARS - ENVELOPE) -> None:
        self.left = most

    def take(self, row: Any, depth: int = 2) -> bool:
        size = size_in_answer(row, depth)
        if size > self.left:
            return False
        self.left -= size
        return True


def cut_to_fit(record: dict[str, Any], most: int = MOST_CHARS - ENVELOPE) -> dict[str, Any]:
    """The record as it is when it fits; else a copy with its longest lists, maps and texts cut.

    "cut" then says what was left out, {"vertices": {"shown": 400, "of": 9000}},
    so a part is never read as the whole.
    """
    if size_in_answer(record, 2) <= most:
        return record
    out = dict(record)
    whole: dict[str, int] = {}
    while (over := size_in_answer(out, 2) - most) > 0:
        sizes = {k: size_in_answer(v, 3) for k, v in out.items() if k != "cut" and isinstance(v, (list, dict, str)) and v}
        if not sizes:
            break
        key = max(sizes, key=lambda k: sizes[k])
        value = out[key]
        whole.setdefault(key, len(value))
        # Its share of the room, and a little less, so this ends in a few rounds.
        keep = min(int(len(value) * max(0.0, 1 - (over + 100) / sizes[key])), len(value) - 1)
        out[key] = dict(list(value.items())[:keep]) if isinstance(value, dict) else value[:keep]
        out["cut"] = {k: {"shown": len(out[k]), "of": n} for k, n in whole.items()}
    return out
