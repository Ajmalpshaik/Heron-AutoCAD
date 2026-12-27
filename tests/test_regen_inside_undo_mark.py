"""A regen after an undo mark is an undo step of its own, so the modeller's Ctrl+Z seemed to do nothing (D-196).

Measured in AutoCAD 2027 on 2026-12-27: a circle drawn in a mark needs one Ctrl+Z,
with a regen after the mark two, with the regen inside the mark one again.
"""

from __future__ import annotations

import ast
from pathlib import Path

TOOLS = Path(__file__).resolve().parents[1] / "src" / "autocad_mcp" / "tools"


def _is_mark(node: ast.AST) -> bool:
    return isinstance(node, ast.With) and any(
        isinstance(item.context_expr, ast.Call) and getattr(item.context_expr.func, "id", "") == "undo_mark"
        for item in node.items
    )


def _late_regens(source: str) -> list[int]:
    """The lines where a function regenerates outside its undo mark, after that mark was opened."""
    late: set[int] = set()
    for function in ast.walk(ast.parse(source)):
        if not isinstance(function, ast.FunctionDef):
            continue
        marks = [node for node in ast.walk(function) if _is_mark(node)]
        inside = {id(node) for mark in marks for node in ast.walk(mark)}
        for node in ast.walk(function):
            if (isinstance(node, ast.Call) and getattr(node.func, "attr", "") == "Regen" and id(node) not in inside
                    and any(mark.lineno < node.lineno for mark in marks)):
                late.add(node.lineno)
    return sorted(late)


def test_the_check_finds_a_regen_after_the_mark():
    bad = "def work():\n    with undo_mark(doc):\n        draw()\n    doc.Regen(1)\n"
    good = "def work():\n    with undo_mark(doc):\n        draw()\n        doc.Regen(1)\n"
    assert _late_regens(bad) == [4] and _late_regens(good) == []


def test_no_tool_regenerates_after_its_undo_mark():
    found = [f"{path.name}:{line}" for path in sorted(TOOLS.glob("*.py")) for line in _late_regens(path.read_text(encoding="utf-8"))]
    assert not found, "put the regen inside undo_mark, or it costs the modeller a Ctrl+Z of its own: " + ", ".join(found)
