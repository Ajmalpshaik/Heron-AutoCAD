"""Labels: MTEXT with a leader, the way Ajmal's TLD command makes them.

Two kinds:

* ``leader`` (default) follows TextLeader_V4.lsp ("TLD"): an MTEXT label and a
  classic LEADER on the text's layer, using the current dimension style for the
  arrow. The leader ends under the text, in the gap between line 1 and line 2
  (just under a one-line text), running the full text width plus an extension
  each side. Shape "L": a square leg from the arrow point, then along under the
  text. Shape "angled": straight to the near end of the text, then along it.
* ``mleader``: one MULTILEADER with the text as its content.

Both are one undo step. The arrow is sized from DIMSCALE: a leader made over COM
does not pick up the DIMSCALE override on its own (seen on dimensions, 2026-10-26).

AutoCAD draws no arrowhead on a LEADER whose first segment is too short for it
(#336), so a leader that would be too short is reshaped; see ``leader_points``.
"""

from __future__ import annotations

import math
from collections.abc import Callable
from dataclasses import dataclass
from typing import Annotated, Any, Literal

from pydantic import Field, StrictInt

from ..acad.tables import apply_properties, ready_properties
from ..core.connection import get_doc, get_space, require_idle, run
from ..core.errors import AutocadError, raise_if_busy
from ..core.registry import dumps, mcp, to_aci, tool_errors, tool_meta, undo_mark
from ..core.variants import double_array
from ._shared import COLOR_OPT, LAYER_OPT, point

AC_LINE_WITH_ARROW = 2  # AcLeaderType: 0 line, 1 spline, 2 line + arrow, 3 spline + arrow
AC_MTEXT_CONTENT = 2  # AcMLeaderContentType
AC_ATTACH_TOP_RIGHT = 3  # AcAttachmentPoint

# AutoCAD leaves the arrowhead off a leader whose first segment is under this many
# arrow sizes. From Autodesk's forums, not its documentation; not measured here.
MIN_LEG_ARROWS = 2.0
NEW_LEG_ARROWS = 2.1  # what a lengthened segment is given, so rounding cannot put it under
LEVEL_TEXT_HEIGHTS = 0.1  # an arrow this close to the line under the text (x text height) is level with it


@dataclass(frozen=True)
class Frame:
    """An MTEXT's extent (world X/Y, unrotated text)."""

    left: float
    right: float
    top: float
    height: float
    spacing: float = 1.0


def underline_level(frame: Frame) -> float:
    """Where the leader runs under the text: between line 1 and line 2 (TLD rule)."""
    pitch = frame.height * frame.spacing * 5.0 / 3.0
    return frame.top - frame.height - (pitch - frame.height) / 2.0


def arrow_shows(points: list[tuple[float, float]], arrow_size: float) -> bool:
    """Whether the first segment is long enough for AutoCAD to draw the arrowhead."""
    return math.dist(points[0], points[1]) >= MIN_LEG_ARROWS * arrow_size


def _with_room_for_arrow(
    points: list[tuple[float, float]], frame: Frame, arrow_size: float
) -> list[tuple[float, float]] | None:
    """Another leader from the same arrow point whose first segment holds the arrow.

    The text does not move and nothing is drawn through its letters. None when
    there is no such leader.
    """
    ax, ay = points[0]
    far, yu = points[-1]
    drop = abs(ay - yu)
    # Level with the line under the text: one straight line at the arrow's height.
    if drop <= LEVEL_TEXT_HEIGHTS * frame.height:
        straight = [(ax, ay), (far, ay)]
        if arrow_shows(straight, arrow_size):
            return straight
    # Beside the text: slant to the line under it, the knee stopping short of the letters.
    if ax < frame.left or ax > frame.right:
        edge = frame.left if ax < frame.left else frame.right
        leg = NEW_LEG_ARROWS * arrow_size
        if drop < leg:
            run = math.sqrt(leg * leg - drop * drop)
            if run <= abs(edge - ax):
                return [(ax, ay), (ax + math.copysign(run, edge - ax), yu), (far, yu)]
    # One straight line to the far end, when where it passes the text it is still
    # inside the gap between line 1 and line 2.
    near_edge = min(max(ax, frame.left), frame.right)
    off = drop * abs(far - near_edge) / abs(far - ax) if far != ax else drop
    straight = [(ax, ay), (far, yu)]
    if off <= frame.top - frame.height - yu and arrow_shows(straight, arrow_size):
        return straight
    return None


def leader_points(
    frame: Frame,
    arrow: tuple[float, float],
    shape: str,
    extension: float,
    arrow_size: float | None = None,
) -> list[tuple[float, float]]:
    """TLD leader vertices, from the arrow point to the far end under the text.

    With ``arrow_size`` (the arrowhead in drawing units), a leader whose first
    segment is too short to show it is reshaped when that can be done without
    moving or crossing the text; one that is long enough is left as it is.
    """
    if shape not in ("L", "angled"):
        raise AutocadError(f"shape must be 'L' or 'angled', got {shape!r}.")
    ext = extension * frame.height
    yu = underline_level(frame)
    ends = (frame.left - ext, frame.right + ext)
    ax, ay = float(arrow[0]), float(arrow[1])
    near, far = sorted(ends, key=lambda x: abs(x - ax))
    if shape == "angled":
        points = [(ax, ay), (near, yu), (far, yu)]
    elif abs(ay - yu) < 1e-6:
        points = [(ax, ay), (far, yu)]
    else:
        points = [(ax, ay), (ax, yu), (far, yu)]
    if not arrow_size or arrow_shows(points, arrow_size):
        return points
    return _with_room_for_arrow(points, frame, arrow_size) or points


def _flat(points: list[tuple[float, float]]) -> list[float]:
    return [c for x, y in points for c in (x, y, 0.0)]


def _segments_cross(p1, p2, p3, p4) -> bool:
    """True when segment p1-p2 crosses p3-p4 in their interiors (touching ends do not count)."""

    def side(a, b, c):
        return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])

    d1, d2 = side(p3, p4, p1), side(p3, p4, p2)
    d3, d4 = side(p1, p2, p3), side(p1, p2, p4)
    return d1 * d2 < 0 and d3 * d4 < 0


def leaders_crossing(leaders: list[list[tuple[float, float]]]) -> list[list[int]]:
    """Index pairs of leaders that cross each other (drafting rule 4: none should)."""
    found = []
    for i in range(len(leaders)):
        for j in range(i + 1, len(leaders)):
            a, b = leaders[i], leaders[j]
            if any(
                _segments_cross(a[m], a[m + 1], b[n], b[n + 1])
                for m in range(len(a) - 1)
                for n in range(len(b) - 1)
            ):
                found.append([i, j])
    return found


def _number(read: Callable[[], Any]) -> float | None:
    """A number AutoCAD may not give; None when it does not."""
    try:
        return float(read())
    except Exception as exc:  # noqa: BLE001 - only used to judge the arrowhead
        raise_if_busy(exc)
        return None


def _arrow_notes(
    lead: Any, pts: list[tuple[float, float]], plain: list[tuple[float, float]],
    dimasz: float | None, scale: float, annotative: bool,
) -> dict[str, Any]:
    """What to say about a drawn leader's arrowhead; {} when there is nothing to say."""
    notes: dict[str, Any] = {}
    if pts != plain:
        notes["leader_adjusted"] = "straight" if len(pts) == 2 else "longer_leg"
    made_with = _number(lambda: lead.ArrowheadSize)  # what the leader really got
    size = dimasz if made_with is None else made_with
    if size is None:
        notes["arrow_note"] = (
            "The arrow size (DIMASZ) could not be read, so this leader was not checked for its arrowhead."
        )
    elif size <= 0:
        notes["no_arrow"] = "This label will show no arrowhead: the arrow size (DIMASZ) is 0."
    elif not arrow_shows(pts, size * scale):
        notes["no_arrow"] = (
            f"This label will show no arrowhead: its first segment is {math.dist(pts[0], pts[1]):g}, "
            f"and AutoCAD needs about {MIN_LEG_ARROWS * size * scale:g}. Move the text further from "
            "the arrow point, or use a smaller arrow."
        )
    if annotative and "arrow_note" not in notes:
        notes["arrow_note"] = (
            "The current dimension style is annotative: the annotation scale sizes the arrowhead, so no "
            "arrow scale was written and the arrowhead was judged without one. Look that it shows."
        )
    return notes


def _arrow_settings(doc: Any) -> tuple[float | None, bool]:
    """(DIMASZ, whether the current dimension style is annotative), read once a call."""
    dimasz = _number(lambda: doc.GetVariable("DIMASZ"))
    return dimasz, _number(lambda: doc.GetVariable("DIMANNO")) == 1


def _place(
    doc: Any, space: Any, spec: dict[str, Any], scale: float, arrow_settings: tuple[float | None, bool]
) -> dict[str, Any]:
    """Draw one label (inside an open undo mark). Shared by the single and batch tools."""
    text, arrow, position, height = spec["text"], spec["arrow"], spec["position"], spec["height"]
    if spec["kind"] == "mleader":
        pts = [(float(arrow[0]), float(arrow[1])), (float(position[0]), float(position[1]))]
        made = space.AddMLeader(double_array(_flat(pts)), 0)
        mleader = made[0] if isinstance(made, tuple) else made
        mleader.ContentType = AC_MTEXT_CONTENT
        mleader.TextString = text
        notes = apply_properties(doc, mleader, spec["layer"], spec["aci"], None)
        for prop, value in (("TextHeight", height), ("ArrowheadSize", height), ("DoglegLength", height)):
            try:
                setattr(mleader, prop, float(value))
            except Exception as exc:  # noqa: BLE001 - a style that locks it keeps its own
                raise_if_busy(exc)
                notes.setdefault("not_set", []).append(prop)
        return {"created": True, "kind": "mleader", "handle": str(mleader.Handle),
                "handles": [str(mleader.Handle)], "points": [list(p) for p in pts], **notes}

    label = space.AddMText(point(position, "position"), float(spec["width"]), text)
    label.Height = float(height)
    if spec["mask"]:
        label.BackgroundFill = True
    if spec["text_align"] == "right":
        label.AttachmentPoint = AC_ATTACH_TOP_RIGHT
        label.InsertionPoint = point(position, "position")
    notes = apply_properties(doc, label, spec["layer"], spec["aci"], None)
    low, high = label.GetBoundingBox()
    frame = Frame(
        left=float(low[0]), right=float(high[0]), top=float(high[1]),
        height=float(height), spacing=float(getattr(label, "LineSpacingFactor", 1.0) or 1.0),
    )
    dimasz, annotative = arrow_settings
    tip = (float(arrow[0]), float(arrow[1]))
    plain = leader_points(frame, tip, spec["shape"], spec["extension"])
    pts = leader_points(
        frame, tip, spec["shape"], spec["extension"], None if dimasz is None else dimasz * scale
    )
    lead = space.AddLeader(double_array(_flat(pts)), None, AC_LINE_WITH_ARROW)
    lead.Layer = label.Layer  # TLD: the leader lives on the text's layer
    if not annotative:  # AutoCAD refuses a scale here ("Invalid input"): the annotation scale sizes it (D-196)
        lead.ScaleFactor = scale
    return {"created": True, "kind": "leader", "shape": spec["shape"],
            "handle": str(label.Handle), "text_handle": str(label.Handle),
            "leader_handle": str(lead.Handle), "handles": [str(label.Handle), str(lead.Handle)],
            "points": [list(p) for p in pts], **({} if annotative else {"arrow_scale": scale}), **notes,
            **_arrow_notes(lead, pts, plain, dimasz, scale, annotative)}


def _arrow_scale(doc: Any, arrow_scale: float | None) -> float:
    if arrow_scale:
        return float(arrow_scale)
    return float(doc.GetVariable("DIMSCALE") or 1.0) or 1.0


@mcp.tool(name="autocad_add_label", **tool_meta("Add Label with Leader"))
@tool_errors
async def autocad_add_label(
    text: Annotated[str, Field(description="Label text. Use \\P for a new line (MTEXT).")],
    arrow: Annotated[list[float], Field(description="Arrow point [x, y]: what the label points at.")],
    position: Annotated[list[float], Field(description="Top-left corner of the text [x, y].")],
    height: Annotated[float, Field(gt=0, description="Text height in drawing units.")],
    kind: Annotated[
        Literal["leader", "mleader"],
        Field(description="'leader' = MTEXT + LEADER, the TLD style (default); 'mleader' = one MULTILEADER."),
    ] = "leader",
    shape: Annotated[
        Literal["L", "angled"],
        Field(description="For kind='leader': 'L' square leg then under the text (default), 'angled' straight to the text."),
    ] = "L",
    extension: Annotated[
        float, Field(ge=0, le=10, description="How far the line runs past the text each side, x text height (TLD: 0.5).")
    ] = 0.5,
    width: Annotated[float, Field(ge=0, description="MTEXT wrap width; 0 = no wrapping.")] = 0.0,
    text_align: Annotated[
        Literal["left", "right"],
        Field(description="'left': position is the text's top-left (default). 'right': its top-right, for a label column left of the detail."),
    ] = "left",
    mask: Annotated[
        bool, Field(description="Background mask behind the text, so it reads over hatching and lines.")
    ] = False,
    layer: Annotated[str | None, LAYER_OPT] = None,
    color: Annotated[str | StrictInt | None, COLOR_OPT] = None,
) -> str:
    """Place a label that points at something: text plus a leader with an arrow.

    Use for every label on a drawing. Default is the TLD style: MTEXT, and a
    LEADER that ends under the text. 'L' gives a square leg, 'angled' a straight
    one; pick 'angled' when several labels sit in a column. kind='mleader' gives
    one MULTILEADER instead. Put the text where it is easy to read, clear of the
    drawing; the arrow goes on the object.

    AutoCAD draws no arrowhead on a leader whose first segment is under about
    twice the arrow size. Such a leader (kind='leader') is made straight or
    given a longer slanted leg, with the text left where it is:
    "leader_adjusted" says which, and "no_arrow" says when neither can be done.

    Returns:
        JSON: {"created": true, "kind", "handle" (text or mleader), "handles", "points"},
        with "leader_adjusted", "no_arrow" or "arrow_note" only when there is something to say

    Examples:
        - Use when: "point a label at that bracket saying 100x100x10 ANGLE".
        - Don't use when: one note serves several parts - one
          autocad_add_multileader with three arrows reads better than three
          labels.
    """
    spec = {"text": text, "arrow": arrow, "position": position, "height": height, "kind": kind,
            "shape": shape, "extension": extension, "width": width, "text_align": text_align,
            "mask": mask, "layer": layer, "aci": to_aci(color)}

    def work() -> dict[str, Any]:
        doc = get_doc()
        require_idle(doc)
        space = get_space(doc, "model")
        settings = _arrow_settings(doc)
        ready_properties(doc, spec["layer"])
        with undo_mark(doc):
            return _place(doc, space, spec, _arrow_scale(doc, None), settings)

    return dumps(await run(work))


LABEL_KEYS = {"text", "arrow", "position", "height", "kind", "shape", "extension", "width",
              "text_align", "mask", "layer", "color"}
CHOICES = {"kind": ("leader", "mleader"), "shape": ("L", "angled"), "text_align": ("left", "right")}


def _is_xy(value: Any) -> bool:
    return (isinstance(value, (list, tuple)) and len(value) >= 2
            and all(isinstance(c, (int, float)) and not isinstance(c, bool) for c in value[:2]))


def check_labels(items: list[dict[str, Any]], defaults: dict[str, Any]) -> list[dict[str, Any]]:
    """Fill each label from the shared settings and check it, before AutoCAD is touched.

    Raises naming the label's index, so a bad batch draws nothing.
    """
    specs = []
    for i, item in enumerate(items):
        where = f"label {i}"
        if not isinstance(item, dict):
            raise AutocadError(f"{where}: must be an object with text, arrow and position.")
        unknown = set(item) - LABEL_KEYS
        if unknown:
            raise AutocadError(f"{where}: unknown field(s) {sorted(unknown)}; allowed: {sorted(LABEL_KEYS)}.")
        spec = {**defaults, **{k: v for k, v in item.items() if k != "color"}}
        if "color" in item:
            spec["aci"] = to_aci(item["color"])
        if not isinstance(spec.get("text"), str) or not spec["text"].strip():
            raise AutocadError(f"{where}: 'text' is missing or empty.")
        for key in ("arrow", "position"):
            if not _is_xy(spec.get(key)):
                raise AutocadError(f"{where}: '{key}' must be [x, y].")
        if not isinstance(spec.get("height"), (int, float)) or spec["height"] <= 0:
            raise AutocadError(f"{where}: 'height' must be a number above 0 (or set the shared height).")
        for key, allowed in CHOICES.items():
            if spec[key] not in allowed:
                raise AutocadError(f"{where}: '{key}' must be one of {list(allowed)}, got {spec[key]!r}.")
        specs.append(spec)
    return specs


@mcp.tool(name="autocad_batch_labels", **tool_meta("Add Many Labels at Once"))
@tool_errors
async def autocad_batch_labels(
    labels: Annotated[
        list[dict[str, Any]],
        Field(min_length=1, max_length=500, description=(
            "The labels, in column order. Each needs text, arrow [x, y] and position [x, y] (top-left, "
            "or top-right with text_align 'right'). Any shared setting below can be overridden per "
            "label: height, shape, text_align, kind, extension, width, mask, layer, color.\n"
            'Example: {"text": "BASE PLATE 350x350x25", "arrow": [172, 142], "position": [1100, 500]}'
        )),
    ],
    height: Annotated[float | None, Field(gt=0, description="Text height for every label that does not set its own.")] = None,
    kind: Annotated[Literal["leader", "mleader"], Field(description="'leader' = TLD MTEXT + LEADER (default); 'mleader' = MULTILEADER.")] = "leader",
    shape: Annotated[Literal["L", "angled"], Field(description="'angled' suits a column (default here); 'L' a square leg.")] = "angled",
    text_align: Annotated[Literal["left", "right"], Field(description="'right' for a column left of the detail.")] = "left",
    extension: Annotated[float, Field(ge=0, le=10, description="Line past the text each side, x text height.")] = 0.5,
    width: Annotated[float, Field(ge=0, description="MTEXT wrap width; 0 = no wrapping.")] = 0.0,
    mask: Annotated[bool, Field(description="Background mask behind every text.")] = False,
    arrow_scale: Annotated[
        float | None,
        Field(gt=0, description="Arrow size factor, normally the view's scale (25 for 1:25). Omit to use DIMSCALE. "
                                "Not used while the dimension style is annotative."),
    ] = None,
    layer: Annotated[str | None, LAYER_OPT] = None,
    color: Annotated[str | StrictInt | None, COLOR_OPT] = None,
) -> str:
    """Place many labels in one go: one trip to AutoCAD and one undo step.

    Use instead of calling autocad_add_label again and again — a column of 15
    labels is one call. Same TLD geometry as autocad_add_label. Every label is
    checked first, so a bad one stops the batch with its index and nothing is
    drawn. Afterwards the leaders are checked against each other and any pair
    that crosses is listed in "crossing" (drafting rule 4: fix those).

    A leader too short to show its arrowhead is reshaped as autocad_add_label
    does it ("leader_adjusted" on that label). "no_arrow_labels" lists the labels
    (kind='leader') that will still show none: "no_arrow" on each says why.

    Returns:
        JSON: {"created": n, "labels": [per-label result, in order],
               "crossing": [[i, j], ...], "no_arrow_labels": [i, ...], "arrow_scale": float}

    Examples:
        - Use when: "label all the parts of this detail in a column on the right".
        - Use when: "put the 15 labels on the pole elevation at 1:25".
        - Don't use when: one or two labels - autocad_add_label is enough.
    """
    defaults = {"height": height, "kind": kind, "shape": shape, "text_align": text_align,
                "extension": extension, "width": width, "mask": mask, "layer": layer,
                "aci": to_aci(color)}
    specs = check_labels(labels, defaults)

    def work() -> dict[str, Any]:
        doc = get_doc()
        require_idle(doc)
        space = get_space(doc, "model")
        scale = _arrow_scale(doc, arrow_scale)
        settings = _arrow_settings(doc)
        for spec in specs:
            ready_properties(doc, spec["layer"])
        with undo_mark(doc):
            done = [_place(doc, space, spec, scale, settings) for spec in specs]
        return {"created": len(done), "labels": done, **({} if settings[1] else {"arrow_scale": scale}),
                "no_arrow_labels": [i for i, d in enumerate(done) if "no_arrow" in d],
                "crossing": leaders_crossing([[tuple(p) for p in d["points"]] for d in done])}

    return dumps(await run(work))
