"""Which closed outlines are separate hatches and which are islands in them (live, 2026-12-02).

``autocad_add_hatch`` used to put every boundary it was given into ONE outer
loop. AutoCAD takes that only when the objects join end to end into one
outline; several separate closed pieces (side by side, touching or overlapping)
were refused "Invalid input" and left an empty hatch behind.

Here each closed outline becomes a polygon, and the nesting is worked out by
point-in-polygon, never by bounding boxes: a U-shaped ring's box holds a
separate piece standing in the gap of the U, which is not inside the ring.

- An outline inside no other is an **outer loop**: a hatch of its own.
- One inside exactly one other is an **island** of that one: left empty.
- One inside an island is an outer loop again (AutoCAD's Normal island
  style fills it), and so on down.

Plain functions over plain numbers: tested without AutoCAD.
"""

from __future__ import annotations

import math
from collections.abc import Sequence

from .geometry import EPS, Point, _on_segment, segments

ARC_STEPS = 16  # straight pieces per polyline arc
CIRCLE_STEPS = 64


def polygon(vertices: Sequence[Sequence[float]], bulges: Sequence[float] | None = None) -> list[Point]:
    """A closed polyline's outline as points, its arcs cut into short straight pieces."""
    segs = segments(vertices, list(bulges or []), True)
    out: list[Point] = []
    for seg in segs:
        steps = ARC_STEPS if seg.centre is not None else 1
        for k in range(steps):
            x, y, _ = _on_segment(seg, seg.length * k / steps)
            out.append((x, y))
    return out


def ellipse_polygon(
    centre: Sequence[float], major_axis: Sequence[float], ratio: float, steps: int = CIRCLE_STEPS
) -> list[Point]:
    """A whole ellipse (or a circle: ratio 1) as points."""
    cx, cy = float(centre[0]), float(centre[1])
    ax, ay = float(major_axis[0]), float(major_axis[1])
    bx, by = -ay * float(ratio), ax * float(ratio)
    return [
        (cx + ax * math.cos(t) + bx * math.sin(t), cy + ay * math.cos(t) + by * math.sin(t))
        for t in (2.0 * math.pi * k / steps for k in range(steps))
    ]


def circle_polygon(centre: Sequence[float], radius: float) -> list[Point]:
    return ellipse_polygon(centre, (float(radius), 0.0), 1.0)


def area(poly: Sequence[Point]) -> float:
    """The area enclosed (always positive)."""
    total = 0.0
    for i, (x1, y1) in enumerate(poly):
        x2, y2 = poly[(i + 1) % len(poly)]
        total += x1 * y2 - x2 * y1
    return abs(total) / 2.0


def _on_edge(p: Point, a: Point, b: Point, tol: float) -> bool:
    ax, ay, bx, by = a[0], a[1], b[0], b[1]
    dx, dy = bx - ax, by - ay
    length2 = dx * dx + dy * dy
    if length2 < EPS:
        return math.hypot(p[0] - ax, p[1] - ay) <= tol
    t = max(0.0, min(1.0, ((p[0] - ax) * dx + (p[1] - ay) * dy) / length2))
    return math.hypot(p[0] - (ax + t * dx), p[1] - (ay + t * dy)) <= tol


def where(p: Point, poly: Sequence[Point], tol: float) -> int:
    """1 inside, 0 on the outline (within tol), -1 outside. Ray casting."""
    n = len(poly)
    for i in range(n):
        if _on_edge(p, poly[i], poly[(i + 1) % n], tol):
            return 0
    inside = False
    x, y = p
    for i in range(n):
        (x1, y1), (x2, y2) = poly[i], poly[(i + 1) % n]
        if (y1 > y) != (y2 > y):
            cross = x1 + (y - y1) * (x2 - x1) / (y2 - y1)
            if x < cross:
                inside = not inside
    return 1 if inside else -1


def _tolerance(polys: Sequence[Sequence[Point]]) -> float:
    xs = [p[0] for poly in polys for p in poly]
    ys = [p[1] for poly in polys for p in poly]
    size = max(max(xs) - min(xs), max(ys) - min(ys)) if xs else 1.0
    return max(size * 1e-7, 1e-9)


def _probes(poly: Sequence[Point]) -> list[Point]:
    """Points on an outline to test it with: every vertex and every edge's middle."""
    out = list(poly)
    n = len(poly)
    out += [((poly[i][0] + poly[(i + 1) % n][0]) / 2.0, (poly[i][1] + poly[(i + 1) % n][1]) / 2.0) for i in range(n)]
    return out


def contains(outer: Sequence[Point], inner: Sequence[Point], tol: float) -> bool:
    """True when ``inner`` lies inside ``outer``: no point of it outside, at least one inside.

    Points on ``outer``'s own outline (an island touching its ring) do not
    count either way. Two equal outlines contain neither.
    """
    if len(outer) < 3 or len(inner) < 3 or area(inner) >= area(outer):
        return False
    seen_inside = False
    for p in _probes(inner):
        side = where(p, outer, tol)
        if side < 0:
            return False
        seen_inside = seen_inside or side > 0
    return seen_inside


def nest(polys: Sequence[Sequence[Point]]) -> list[dict[str, list[int] | int]]:
    """The hatches to make: ``[{"outer": i, "islands": [j, ...]}, ...]`` by index, outer loops in order given."""
    tol = _tolerance(polys)
    n = len(polys)
    inside_of = [[j for j in range(n) if j != i and contains(polys[j], polys[i], tol)] for i in range(n)]
    depth = [len(found) for found in inside_of]
    groups: dict[int, list[int]] = {i: [] for i in range(n) if depth[i] % 2 == 0}
    for i in range(n):
        if depth[i] % 2 == 1:
            # The ring it sits in directly: the smallest of those one level up.
            parents = [j for j in inside_of[i] if depth[j] == depth[i] - 1]
            parent = min(parents, key=lambda j: area(polys[j])) if parents else None
            if parent is None:  # pragma: no cover - a containing outline is always one level up
                groups[i] = []
            else:
                groups[parent].append(i)
    return [{"outer": i, "islands": groups[i]} for i in sorted(groups)]
