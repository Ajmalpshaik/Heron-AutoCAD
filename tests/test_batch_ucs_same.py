"""One batch step gives the same object in world and in a set UCS, and the same names unused (#393, D-182). No AutoCAD."""

from __future__ import annotations

import asyncio
import json

import pytest

from autocad_mcp.acad.coords import Ucs
from autocad_mcp.core import unused
from autocad_mcp.tools import batch

SQUARE = [[0, 0, 7], [10, 0, 7], [10, 5, 7]]
# Every type, with every field some type reads, the ones its own type does not included.
STEPS = [
    {"type": "line", "start": [0, 0, 1], "end": [10, 0, 2], "elevation": 5, "linetype": "HIDDEN"},
    {"type": "circle", "center": [1, 2, 3], "diameter": 4, "elevation": 5},
    {"type": "arc", "center": [1, 2, 3], "radius": 4, "start_angle": 10, "end_angle": 80, "rotation": 5},
    {"type": "point", "position": [1, 2, 3], "rotation": 5},
    {"type": "text", "position": [1, 2, 3], "text": "A", "rotation": 30, "align": "center", "attach": "middle"},
    {"type": "mtext", "position": [1, 2, 3], "text": "A", "rotation": 30, "attach": "middle", "align": "center"},
    {"type": "polyline", "points": SQUARE, "bulges": [0.5], "closed": True, "width": 2, "elevation": 9},
    {"type": "polyline", "points": SQUARE, "corner1": [0, 0]},
    {"type": "rectangle", "corner1": [0, 0, 7], "corner2": [10, 5, 7], "bulges": [0.5, 0, 0, 0], "width": 2, "elevation": 9},
    {"type": "rectangle", "corner1": [0, 0], "corner2": [10, 5], "closed": False, "points": [[1, 1]], "layer": "A", "color": 1},
    {"type": "hatch", "points": SQUARE, "bulges": [0.5], "elevation": 9, "holes": [[[1, 1, 3], [2, 1, 3], [2, 2, 3]]]},
    {"type": "hatch", "points": SQUARE, "holes": [{"points": [[1, 1], [2, 1], [2, 2]], "bulges": [0, 0.5], "layer": "B"}]},
    {"type": "dimension", "point1": [0, 0, 4], "point2": [10, 0, 6], "text_position": [5, 5, 8], "elevation": 5},
    {"type": "dimension", "dimension_type": "rotated", "angle": 20, "point1": [0, 0], "point2": [10, 0]},
]


def drawn(step, ucs, monkeypatch):
    """The group codes the step is made with, and what the answer says was not used."""
    made = {}

    async def send(operations, *rest, **more):
        (op,) = batch.to_world_ops(operations, ucs)
        made["pairs"] = batch.BUILDERS[op["type"]](op, 0)
        return {"created": 1}

    monkeypatch.setattr(batch, "draw_operations", send)
    said = asyncio.run(batch.autocad_batch_draw(operations=[step]))
    assert not said.startswith("Error"), said
    return made["pairs"], json.loads(said).get("not_used", {})


def height(pairs):
    """Group 38 of a polyline, or the Z of a hatch's elevation point."""
    for pair in pairs:
        if pair.startswith("(cons 38 "):
            return float(pair.split()[-1].rstrip(")"))
        if pair.startswith("(cons 10 ") and len(pair.split()) == 6:
            return float(pair.split()[-1].rstrip(")"))
    return 0.0


@pytest.mark.parametrize("step", STEPS, ids=lambda s: f"{s['type']}-{len(s)}")
def test_a_ucs_that_is_the_world_one_changes_nothing(step, monkeypatch):
    world, told = drawn(step, None, monkeypatch)
    same, told_too = drawn(step, Ucs(), monkeypatch)
    assert same == world and told_too == told


def test_a_rectangle_never_bulges(monkeypatch):
    step = STEPS[8]
    for ucs in (None, Ucs(), Ucs.from_rotation((5, 5), 30)):
        pairs, told = drawn(step, ucs, monkeypatch)
        assert not any(pair.startswith("(cons 42 ") for pair in pairs) and "(cons 70 1)" in pairs
        assert "bulges" in told["operations"]


@pytest.mark.parametrize("step", [STEPS[6], STEPS[8], STEPS[10]], ids=lambda s: s["type"])
def test_the_elevation_is_measured_from_the_ucs_origin(step, monkeypatch):
    raised = Ucs(origin=(0.0, 0.0, 1000.0))
    flipped = Ucs(origin=(0.0, 0.0, 1000.0), x_axis=(1.0, 0.0, 0.0), y_axis=(0.0, -1.0, 0.0))
    assert height(drawn(step, None, monkeypatch)[0]) == 9
    assert height(drawn(step, raised, monkeypatch)[0]) == 1009
    assert height(drawn(step, flipped, monkeypatch)[0]) == 991
    plain = {k: v for k, v in step.items() if k != "elevation"}
    assert height(drawn(plain, raised, monkeypatch)[0]) == 1000  # a vertex's Z is not used, as in world


@pytest.mark.parametrize("ucs", [None, Ucs(), Ucs(origin=(0.0, 0.0, 1000.0))], ids=["world", "set", "raised"])
def test_a_height_that_is_not_used_is_named(ucs, monkeypatch):
    def told(step):
        return drawn(step, ucs, monkeypatch)[1]

    assert told(STEPS[7])["operations.points"] == {"z": {"count": 1, "items": [0], "did_you_mean": "elevation"}}
    assert set(told(STEPS[8])) == {"operations", "operations.corner1", "operations.corner2"}
    assert set(told(STEPS[10])) == {"operations.points", "operations.holes"}
    assert told(STEPS[12])["operations.text_position"] == {"z": {"count": 1, "items": [0]}}
    # On the ground, or at the elevation asked for: nothing is lost, so nothing is said.
    assert told({"type": "polyline", "points": [[0, 0, 0], [1, 0, 0]]}) == {}
    assert told({"type": "polyline", "points": [[0, 0, 9], [1, 0, 9]], "elevation": 9}) == {}


def test_a_z_that_is_no_number_does_not_hide_that_the_batch_was_drawn(monkeypatch):
    for step in ({"type": "polyline", "points": [[0, 0, "x"], [1, 0, [2]]]},
                 {"type": "dimension", "point1": [0, 0], "point2": [1, 0], "text_position": [0, 1, "x"]}):  # fmt: skip
        assert set(drawn(step, None, monkeypatch)[1]) == {f"operations.{'points' if 'points' in step else 'text_position'}"}


def test_the_rectangle_mark_is_never_told_to_the_chat():
    asked = unused.watch([dict(STEPS[9])])
    batch.to_world_ops(asked, Ucs())
    assert all(isinstance(name, str) for name in asked[0].asked)
