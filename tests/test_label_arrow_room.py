"""#336: an L leader level with its text had a near-zero first leg, so AutoCAD drew no arrowhead.

``today`` below is ``leader_points`` as it was before the change: a label that
is already fine must keep exactly these points.
"""

from __future__ import annotations

import asyncio
import itertools
import json
import math

import pytest
from test_label import FakeDoc

from autocad_mcp.tools import labels
from autocad_mcp.tools.labels import Frame, leader_points, underline_level


def today(frame, arrow, shape, extension):
    ext = extension * frame.height
    yu = underline_level(frame)
    ends = (frame.left - ext, frame.right + ext)
    ax, ay = float(arrow[0]), float(arrow[1])
    near, far = sorted(ends, key=lambda x: abs(x - ax))
    if shape == "angled":
        return [(ax, ay), (near, yu), (far, yu)]
    if abs(ay - yu) < 1e-6:
        return [(ax, ay), (far, yu)]
    return [(ax, ay), (ax, yu), (far, yu)]


def first_leg(points):
    return math.dist(points[0], points[1])


# The issue's own numbers: the line under the text lands 0.0003 below the arrow.
ISSUE = Frame(left=1000.0, right=1800.0, top=83.333, height=62.5)


def test_the_issues_label_gets_a_straight_leader_with_its_arrow():
    points = leader_points(ISSUE, (0.0, 0.0), "L", 0.5, arrow_size=62.5)
    assert points == [(0.0, 0.0), (1831.25, 0.0)]


def test_without_an_arrow_size_the_points_are_todays():
    assert leader_points(ISSUE, (0.0, 0.0), "L", 0.5) == today(ISSUE, (0.0, 0.0), "L", 0.5)


def test_a_leg_too_short_for_the_arrow_slants_to_a_knee_long_enough():
    frame = Frame(left=1000.0, right=1800.0, top=500.0, height=62.5)
    yu = underline_level(frame)
    arrow = (0.0, yu + 40.0)  # a real leg, 40, against the 125 AutoCAD needs
    points = leader_points(frame, arrow, "L", 0.5, arrow_size=62.5)
    assert len(points) == 3 and points[0] == arrow
    assert first_leg(points) >= 2 * 62.5
    knee = points[1]
    assert knee[1] == yu and arrow[0] < knee[0] <= frame.left  # towards the text, never into it
    assert points[2] == (1831.25, yu)


def test_an_arrow_right_of_the_text_gets_the_knee_on_its_own_side():
    frame = Frame(left=1000.0, right=1800.0, top=500.0, height=62.5)
    yu = underline_level(frame)
    arrow = (2400.0, yu - 40.0)
    points = leader_points(frame, arrow, "L", 0.5, arrow_size=62.5)
    assert frame.right <= points[1][0] < arrow[0] and points[1][1] == yu
    assert first_leg(points) >= 125.0 and points[2] == (968.75, yu)


def test_no_room_for_a_knee_and_too_steep_for_a_straight_line_keeps_todays_points():
    frame = Frame(left=1000.0, right=1800.0, top=500.0, height=62.5)
    arrow = (960.0, underline_level(frame) + 60.0)  # 40 from the text, above line 1's gap
    assert leader_points(frame, arrow, "L", 0.5, arrow_size=62.5) == today(frame, arrow, "L", 0.5)


def test_no_room_for_a_knee_but_nearly_level_gets_one_straight_line():
    frame = Frame(left=1000.0, right=1800.0, top=500.0, height=62.5)
    yu = underline_level(frame)
    arrow = (960.0, yu + 15.0)  # inside the gap between the text lines (20.8)
    points = leader_points(frame, arrow, "L", 0.5, arrow_size=62.5)
    assert points == [arrow, (1831.25, yu)]


def test_a_label_that_is_already_fine_keeps_exactly_todays_points():
    """Many positions, texts, arrow sizes and both shapes: old against new."""
    fine = changed = hidden = 0
    for height, ratio, spacing, extension in itertools.product(
        (2.5, 62.5), (0.01, 0.4, 1.0, 3.0), (0.8, 1.0, 2.0), (0.0, 0.5)
    ):
        size = height * ratio
        frame = Frame(left=1000.0, right=1000.0 + 12 * height, top=500.0, height=height, spacing=spacing)
        yu = underline_level(frame)
        xs = [frame.left + k * height for k in (-40, -4, -1.2, -0.3, 0, 3, 6, 12, 12.3, 13.2, 16, 52)]
        dys = [k * height for k in (0, 5e-9, 0.05, 0.1, 0.3, 0.6, 1.0, 1.9, 2.2, 5, 30)]
        for x, dy, sign, shape in itertools.product(xs, dys, (1, -1), ("L", "angled")):
            arrow = (x, yu + sign * dy)
            old = today(frame, arrow, shape, extension)
            new = leader_points(frame, arrow, shape, extension, arrow_size=size)
            if first_leg(old) >= 2 * size:
                assert new == old, (frame, arrow, shape, extension, size)
                fine += 1
            elif new == old:
                hidden += 1
            else:
                changed += 1
                assert new[0] == arrow  # the arrow still points at the exact point
                assert first_leg(new) >= 2 * size
                assert_clear_of_text(frame, new)
    assert fine and changed and hidden  # the grid reaches all three


def assert_clear_of_text(frame, points):
    """The new first segment stays off the letters: off the text's width, or in the gap between its lines."""
    yu = underline_level(frame)
    gap = frame.top - frame.height - yu
    (x1, y1), (x2, y2) = points[0], points[1]
    for k in range(201):
        x, y = x1 + (x2 - x1) * k / 200, y1 + (y2 - y1) * k / 200
        if frame.left + 1e-9 < x < frame.right - 1e-9:
            assert abs(y - yu) <= gap + 1e-9, (frame, points)


# ---------------------------------------------------------------------------
# The tools
# ---------------------------------------------------------------------------


@pytest.fixture
def doc(monkeypatch):
    fake = FakeDoc()

    async def run(fn):
        return fn()

    monkeypatch.setattr(labels, "run", run)
    monkeypatch.setattr(labels, "get_doc", lambda: fake)
    monkeypatch.setattr(labels, "apply_properties", lambda d, e, layer, aci, lt: {})
    monkeypatch.setattr(labels, "require_idle", lambda d: None)
    monkeypatch.setattr(labels, "get_space", lambda d, s: d.ModelSpace)
    return fake


def leader_of(doc):
    lead = [e for e in doc.ModelSpace.made if e.ObjectName == "AcDbLeader"][-1]
    return [(lead.pts[i], lead.pts[i + 1]) for i in range(0, len(lead.pts), 3)]


def one(**kw):
    # FakeText's box: left 0, right 1000, top 500; height 25 puts the line under the text at 466.67.
    args = {"text": "PIPE", "arrow": [1300, 466.667], "position": [0, 500], "height": 25, **kw}
    return json.loads(asyncio.run(labels.autocad_add_label(**args)))


def test_the_tool_draws_the_straight_leader_and_says_so(doc):
    doc.vars["DIMASZ"] = 2.5  # x DIMSCALE 10 = an arrow of 25
    result = one()
    assert leader_of(doc) == [(1300.0, 466.667), (-12.5, 466.667)]
    assert result["points"] == [[1300.0, 466.667], [-12.5, 466.667]]
    assert result["leader_adjusted"] == "straight" and "no_arrow" not in result


def test_the_tool_says_when_a_label_will_show_no_arrow(doc):
    doc.vars["DIMASZ"] = 2.5
    result = one(arrow=[1010, 500])
    assert "no arrowhead" in result["no_arrow"] and "leader_adjusted" not in result
    assert len(result["points"]) == 3


def test_a_fine_label_answers_with_no_new_words(doc):
    doc.vars["DIMASZ"] = 2.5
    result = one(arrow=[1300, 200])
    assert not {"leader_adjusted", "no_arrow", "arrow_note"} & set(result)


def test_the_arrow_size_is_dimasz_times_the_batch_arrow_scale(doc):
    doc.vars["DIMASZ"] = 2.5
    item = {"text": "PIPE", "arrow": [1300, 366.667], "position": [0, 500]}  # a leg of 100
    small = json.loads(asyncio.run(labels.autocad_batch_labels(
        labels=[item], height=25, shape="L", arrow_scale=10)))
    big = json.loads(asyncio.run(labels.autocad_batch_labels(
        labels=[item], height=25, shape="L", arrow_scale=40)))
    assert "leader_adjusted" not in small["labels"][0]  # 100 >= 2 x 25
    assert big["labels"][0]["leader_adjusted"] == "longer_leg"  # 100 < 2 x 100
    assert small["no_arrow_labels"] == [] and big["no_arrow_labels"] == []


def test_the_batch_lists_the_labels_that_will_show_no_arrow(doc):
    doc.vars["DIMASZ"] = 2.5
    items = [{"text": "A", "arrow": [1300, 200], "position": [0, 500]},
             {"text": "B", "arrow": [1010, 500], "position": [0, 500]}]
    result = json.loads(asyncio.run(labels.autocad_batch_labels(labels=items, height=25, shape="L")))
    assert result["no_arrow_labels"] == [1]


def test_the_size_the_leader_was_made_with_is_believed_over_dimasz(doc):
    doc.vars["DIMASZ"] = 2.5
    made = doc.ModelSpace.AddLeader

    def add(pts, annotation, kind):
        lead = made(pts, annotation, kind)
        lead.ArrowheadSize = 50.0  # x 10 = 500: no leg of 266 shows that
        return lead

    doc.ModelSpace.AddLeader = add
    assert "no_arrow" in one(arrow=[1300, 200])


def test_an_unreadable_arrow_size_draws_as_before_and_says_so(doc):
    result = one()  # FakeDoc has no DIMASZ
    assert len(result["points"]) == 3  # today's points, not reshaped
    assert "DIMASZ" in result["arrow_note"]


def test_a_dimasz_of_zero_means_no_arrows_at_all(doc):
    doc.vars["DIMASZ"] = 0.0
    result = one(arrow=[1300, 200])
    assert "(DIMASZ) is 0" in result["no_arrow"]


def test_an_annotative_style_is_said_not_to_be_judged_at_its_scale(doc):
    doc.vars.update(DIMASZ=2.5, DIMANNO=1)
    assert "annotative" in one(arrow=[1300, 200])["arrow_note"]


def test_an_annotative_style_gets_no_arrow_scale_written(doc):
    """AutoCAD refuses ScaleFactor on such a leader, and the label was left half made (row BY6, D-196)."""
    doc.vars.update(DIMASZ=2.5, DIMANNO=1, DIMSCALE=20.0)
    result = one(arrow=[1300, 200])
    lead = doc.ModelSpace.made[-1]
    assert lead.ObjectName == "AcDbLeader" and lead.ScaleFactor == 1.0  # as AutoCAD made it
    assert "arrow_scale" not in result
