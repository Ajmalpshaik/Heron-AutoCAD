"""Separate hatch pieces, islands, and no empty hatch left behind (live, 2026-12-02).

``autocad_add_hatch`` with several separate closed outlines put them all into
one outer loop: AutoCAD refused "Invalid input", the answer was OUTCOME
UNKNOWN, and an empty hatch (0 loops) stayed on layer 0. Now each outer
outline is a hatch of its own, its inner outlines are islands, found by point
in polygon (a U-shaped ring's box holds a piece that is not inside it), and a
refused hatch is erased.
"""

from __future__ import annotations

import asyncio
import json

import pytest

from autocad_mcp.acad import hatch_loops as hl
from autocad_mcp.core.errors import AutocadError
from autocad_mcp.tools import draw


def rect(x1, y1, x2, y2):
    return hl.polygon([[x1, y1], [x2, y1], [x2, y2], [x1, y2]])


# A U: 0..300 wide, 0..300 high, a 100-wide gap from the top down to y=100.
U_RING = hl.polygon([[0, 0], [300, 0], [300, 300], [200, 300], [200, 100], [100, 100], [100, 300], [0, 300]])
IN_THE_GAP = rect(120, 150, 180, 250)  # inside the U's box, but not inside the U


class TestNesting:
    def test_pieces_side_by_side_are_each_their_own_hatch(self):
        assert hl.nest([rect(0, 0, 10, 10), rect(20, 0, 30, 10), rect(40, 0, 50, 10)]) == [
            {"outer": 0, "islands": []}, {"outer": 1, "islands": []}, {"outer": 2, "islands": []},
        ]

    def test_touching_and_overlapping_pieces_are_separate_too(self):
        touching = [rect(0, 0, 10, 10), rect(10, 0, 20, 10)]
        overlapping = [rect(0, 0, 10, 10), rect(5, 5, 15, 15)]
        assert [g["islands"] for g in hl.nest(touching)] == [[], []]
        assert [g["islands"] for g in hl.nest(overlapping)] == [[], []]

    def test_a_hole_is_an_island_of_the_outline_round_it(self):
        assert hl.nest([rect(0, 0, 100, 100), rect(40, 40, 60, 60)]) == [{"outer": 0, "islands": [1]}]

    def test_the_order_given_does_not_matter(self):
        assert hl.nest([rect(40, 40, 60, 60), rect(0, 0, 100, 100)]) == [{"outer": 1, "islands": [0]}]

    def test_a_piece_in_the_gap_of_a_u_is_not_inside_it(self):
        # A bounding box test would call it an island of the U.
        assert hl.nest([U_RING, IN_THE_GAP]) == [{"outer": 0, "islands": []}, {"outer": 1, "islands": []}]

    def test_an_island_touching_its_ring_is_still_an_island(self):
        assert hl.nest([rect(0, 0, 100, 100), rect(0, 40, 20, 60)]) == [{"outer": 0, "islands": [1]}]

    def test_a_piece_inside_an_island_is_filled_again_and_islands_go_to_the_nearest_ring(self):
        found = hl.nest([rect(0, 0, 100, 100), rect(10, 10, 90, 90), rect(30, 30, 70, 70), rect(45, 45, 55, 55)])
        assert found == [{"outer": 0, "islands": [1]}, {"outer": 2, "islands": [3]}]

    def test_two_rings_each_with_their_own_hole(self):
        found = hl.nest([rect(0, 0, 10, 10), rect(20, 0, 30, 10), rect(2, 2, 4, 4), rect(22, 2, 24, 4)])
        assert found == [{"outer": 0, "islands": [2]}, {"outer": 1, "islands": [3]}]

    def test_a_circle_and_an_arc_cornered_outline(self):
        ring = hl.polygon([[0, 0], [100, 0], [100, 100], [0, 100]], [0, 0.4142, 0, 0])
        hole = hl.circle_polygon([50, 50], 10)
        assert hl.nest([ring, hole]) == [{"outer": 0, "islands": [1]}]
        # The bulge pushes the right side out: a point at x=110 is inside it.
        assert hl.where((110.0, 50.0), ring, 1e-6) == 1


# ---------------------------------------------------------------------------
# The tool, against a fake AutoCAD
# ---------------------------------------------------------------------------


class Outline:
    def __init__(self, handle, corners):
        self.Handle = handle
        self.ObjectName = "AcDbPolyline"
        self.Closed = True
        self.Coordinates = [v for c in corners for v in c]

    def GetBulge(self, i):
        return 0.0


def box(handle, x1, y1, x2, y2):
    return Outline(handle, [(x1, y1), (x2, y1), (x2, y2), (x1, y2)])


def _items(objects):
    """The objects in a COM array (a VARIANT on Windows and in the stand-ins)."""
    return list(getattr(objects, "value", objects))


class Hatch:
    count = 0

    def __init__(self, space, reject_inner=False, reject_after=None):
        Hatch.count += 1
        self.Handle = f"H{Hatch.count}"
        self.ObjectName = "AcDbHatch"
        self.Layer = "0"
        self.PatternName = "SOLID"
        self.Area = 100.0
        self.space = space
        self.outer: list[list[str]] = []
        self.inner: list[list[str]] = []
        self.deleted = False
        self.reject_inner = reject_inner

    @property
    def Document(self):
        return self.space.doc

    def AppendOuterLoop(self, objects):
        handles = [o.Handle for o in _items(objects)]
        if len(handles) > 1:
            raise RuntimeError("Invalid input")  # what AutoCAD said on 2026-12-02
        self.outer.append(handles)

    def AppendInnerLoop(self, objects):
        if self.reject_inner:
            raise RuntimeError("Invalid input")
        self.inner.append([o.Handle for o in _items(objects)])

    def Evaluate(self):
        pass

    def Delete(self):
        self.deleted = True
        self.space.made.remove(self)


class Space:
    def __init__(self, doc, reject_inner=False):
        self.doc = doc
        self.made: list[Hatch] = []
        self.reject_inner = reject_inner

    def AddHatch(self, kind, name, associative):
        hatch = Hatch(self, reject_inner=self.reject_inner)
        self.made.append(hatch)
        return hatch


class Doc:
    def __init__(self, objects, reject_inner=False):
        self.objects = {o.Handle: o for o in objects}
        self.ModelSpace = Space(self, reject_inner)

    def HandleToObject(self, handle):
        if handle in self.objects:
            return self.objects[handle]
        return next(h for h in self.ModelSpace.made if h.Handle == handle)

    def StartUndoMark(self):
        pass

    def EndUndoMark(self):
        pass


def _hatch(monkeypatch, doc, handles, **kwargs):
    async def run(fn):
        return fn()

    monkeypatch.setattr(draw, "run", run)
    monkeypatch.setattr(draw, "get_doc", lambda: doc)
    monkeypatch.setattr(draw, "require_idle", lambda d: None)
    monkeypatch.setattr(draw, "get_space", lambda d, space: d.ModelSpace)
    monkeypatch.setattr(draw, "resolve_handle", lambda d, h: d.objects[h])
    monkeypatch.setattr(draw, "apply_properties", lambda *a: {})
    body = draw.autocad_add_hatch.__wrapped__
    return json.loads(asyncio.run(body(boundary_handles=handles, **kwargs)))


def test_separate_pieces_make_one_hatch_each_instead_of_failing(monkeypatch):
    doc = Doc([box("A", 0, 0, 10, 10), box("B", 10, 0, 20, 10), box("C", 30, 0, 40, 10)])
    result = _hatch(monkeypatch, doc, ["A", "B", "C"])
    made = doc.ModelSpace.made
    assert [h.outer for h in made] == [[["A"]], [["B"]], [["C"]]]
    assert result["handles"] == [h.Handle for h in made]
    assert [h["outer"] for h in result["hatches"]] == ["A", "B", "C"]
    assert result["area"] == 300.0 and "3 hatches" in result["note"]


def test_an_outline_inside_another_is_its_island(monkeypatch):
    doc = Doc([box("SLAB", 0, 0, 100, 100), box("SHAFT", 40, 40, 60, 60)])
    result = _hatch(monkeypatch, doc, ["SLAB", "SHAFT"])
    (only,) = doc.ModelSpace.made
    assert only.outer == [["SLAB"]] and only.inner == [["SHAFT"]]
    assert result["handle"] == only.Handle and result["islands"] == 1


def test_one_outline_is_one_hatch_as_before(monkeypatch):
    doc = Doc([box("A", 0, 0, 10, 10)])
    result = _hatch(monkeypatch, doc, ["A"])
    assert len(doc.ModelSpace.made) == 1 and result["created"] is True
    assert "handles" not in result and "islands" not in result


def test_a_refused_loop_leaves_no_empty_hatch_and_says_nothing_was_kept(monkeypatch):
    doc = Doc([box("SLAB", 0, 0, 100, 100), box("SHAFT", 40, 40, 60, 60)], reject_inner=True)
    with pytest.raises(AutocadError) as caught:
        _hatch(monkeypatch, doc, ["SLAB", "SHAFT"])
    assert doc.ModelSpace.made == []  # the empty hatch was erased
    assert "Invalid input" in str(caught.value)
    assert "nothing was kept" in str(caught.value)


def test_pieces_that_cannot_be_read_as_outlines_go_in_as_one_loop_and_a_refusal_cleans_up(monkeypatch):
    # Lines that join into one outline: the old way. Here AutoCAD refuses it,
    # as it did live; the empty hatch must still go.
    line_a, line_b = box("L1", 0, 0, 1, 1), box("L2", 1, 1, 2, 2)
    line_a.ObjectName = line_b.ObjectName = "AcDbLine"
    doc = Doc([line_a, line_b])
    with pytest.raises(AutocadError) as caught:
        _hatch(monkeypatch, doc, ["L1", "L2"])
    assert doc.ModelSpace.made == []
    assert "join end to end" in str(caught.value)
    assert str(caught.value).endswith("nothing was kept. Nothing was changed.")  # so the first line is REFUSED (BL2)


def test_a_refusal_after_a_hatch_got_its_layer_does_not_say_nothing_was_changed():
    # Giving a hatch its layer can make that layer, which stays when the hatch is erased.
    groups = [{"outer": 0, "islands": []}]
    assert "Nothing was changed" not in draw._hatch_refused(AutocadError("no"), 1, groups, [], layer_asked=True)
    assert "Nothing was changed" not in draw._hatch_refused(AutocadError("no"), 1, groups, ["2F"])
    assert "Nothing was changed" in draw._hatch_refused(AutocadError("no"), 1, groups, [])


def test_a_hatch_autocad_will_not_erase_is_named(monkeypatch):
    doc = Doc([box("SLAB", 0, 0, 100, 100), box("SHAFT", 40, 40, 60, 60)], reject_inner=True)

    def stuck(self):
        raise RuntimeError("eWasOpenForWrite")

    monkeypatch.setattr(Hatch, "Delete", stuck)
    with pytest.raises(AutocadError) as caught:
        _hatch(monkeypatch, doc, ["SLAB", "SHAFT"])
    assert "autocad_delete_entities" in str(caught.value)
    assert doc.ModelSpace.made[0].Handle in str(caught.value)
