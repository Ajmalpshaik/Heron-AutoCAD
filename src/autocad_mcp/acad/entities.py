"""Reading and describing AutoCAD entities.

AutoCAD exposes each entity as a late-bound COM object whose useful properties
depend on its type. This module turns those objects into plain dictionaries the
agent can reason about, keyed by the drawing handle — the identity every
modify, query and delete tool accepts.
"""

from __future__ import annotations

from collections.abc import Iterable
from typing import Any

from ..core.errors import AutocadError, com_message, raise_if_busy
from ..core.variants import group_coordinates, point_to_list
from .text import unformat
from .units import deg, round_or_none

# ObjectName reported by COM -> the short type name this server reports back.
OBJECT_NAME_MAP = {
    "AcDbLine": "line",
    "AcDbCircle": "circle",
    "AcDbArc": "arc",
    "AcDbPolyline": "polyline",
    "AcDb2dPolyline": "polyline2d",
    "AcDb3dPolyline": "polyline3d",
    "AcDbText": "text",
    "AcDbMText": "mtext",
    "AcDbBlockReference": "block",
    "AcDbMInsertBlock": "block",
    "AcDbEllipse": "ellipse",
    "AcDbSpline": "spline",
    "AcDbPoint": "point",
    "AcDbHatch": "hatch",
    "AcDbSolid": "solid",
    "AcDbRegion": "region",
    "AcDb3dSolid": "3dsolid",
    "AcDbMline": "multiline",
    "AcDbRay": "ray",
    "AcDbXline": "xline",
    "AcDbLeader": "leader",
    "AcDbMLeader": "mleader",
    "AcDbViewport": "viewport",
    "AcDbAttributeDefinition": "attdef",
    "AcDbRasterImage": "image",
    "AcDbWipeout": "wipeout",
    "AcDbTable": "table",
}


def _try(getter, default=None):
    """Read one COM property, tolerating types that do not implement it."""
    try:
        return getter()
    except BaseException as exc:  # noqa: BLE001 - absent properties are expected here
        raise_if_busy(exc)
        return default


def short_type(entity: Any) -> str:
    """Map a COM entity to this server's short type name."""
    return short_type_name(_try(lambda: str(entity.ObjectName), ""))


def short_type_name(name: str) -> str:
    """This server's short type name for an AutoCAD class name ('AcDbLine' -> 'line').

    COM gives the class name as ObjectName, the plug-in as the object's
    class (D-114): both go through here, so they say the same type.
    """
    if name in OBJECT_NAME_MAP:
        return OBJECT_NAME_MAP[name]
    # Dimensions come in eight concrete classes that all behave the same here.
    if name.startswith("AcDb") and "Dimension" in name:
        return "dimension"
    return name or "unknown"


def real_block_name(ref: Any, stored: str | None = None) -> str:
    """The block's own name, as the modeller knows it.

    AutoCAD keeps a changed copy of a dynamic block under a name like *U12
    (COM's Name); EffectiveName still says which block it is. Only a * name
    costs the second read. Raises when AutoCAD will not give the name.
    """
    name = str(ref.Name) if stored is None else stored
    if not name.startswith("*"):
        return name
    return _try(lambda: str(ref.EffectiveName), "") or name


def _attached_text(leader: Any) -> dict[str, Any]:
    """The object a LEADER is attached to, as COM's Annotation gives it (#303).

    None means nothing is attached now: not that a text nearby belongs to it,
    and not that its text was erased. A link AutoCAD will not read is said
    apart, so it is never taken for "no text".
    """
    unread = "AutoCAD would not read what this leader is attached to; it may have been erased."
    try:
        note = leader.Annotation
        if note is None:
            return {"attached_text": None}
        handle = str(note.Handle)
    except BaseException as exc:  # noqa: BLE001 - said in the answer, not guessed at
        raise_if_busy(exc)
        return {"attached_text": None, "attached_text_unread": unread}
    found: dict[str, Any] = {"handle": handle, "type": short_type(note)}
    if found["type"] == "block":
        found["block_name"] = _try(lambda: real_block_name(note), "")
    else:
        text = _try(lambda: str(note.TextString))
        if text is not None:
            found["text"] = text
    return {"attached_text": found}


# COM's AcMLeaderContentType.
_MLEADER_CONTENT = {0: "none", 1: "block", 2: "text"}


def _mleader_lines(mleader: Any) -> list[list[list[float]]]:
    """Each leader line of a MULTILEADER as its points, in the order AutoCAD gives them."""
    lines: list[list[list[float]]] = []
    leaders = _try(lambda: int(mleader.LeaderCount), 0)
    found = index = 0
    # AutoCAD numbers the leaders, and a removed one leaves a gap in the numbers.
    while found < leaders and index < leaders + 20:
        numbers = _try(lambda i=index: mleader.GetLeaderLineIndexes(i))
        index += 1
        if numbers is None:
            continue
        found += 1
        for number in numbers if isinstance(numbers, (list, tuple)) else (numbers,):
            points = group_coordinates(_try(lambda n=number: mleader.GetLeaderLineVertices(n)) or [], 3)
            if points:
                lines.append(points)
    return lines


def describe(entity: Any, include_geometry: bool = True) -> dict[str, Any]:
    """Serialize one entity into a plain dict.

    Common properties are always present so a list of mixed entities is still
    scannable; the type-specific block adds whatever that entity actually has.
    """
    info: dict[str, Any] = {
        "handle": _try(lambda: str(entity.Handle), ""),
        "type": short_type(entity),
        "layer": _try(lambda: str(entity.Layer), ""),
    }

    color = _try(lambda: int(entity.Color))
    if color is not None:
        info["color"] = color
    linetype = _try(lambda: str(entity.Linetype))
    if linetype:
        info["linetype"] = linetype

    if not include_geometry:
        return info

    kind = info["type"]

    if kind == "line":
        info["start"] = point_to_list(_try(lambda: entity.StartPoint, []))
        info["end"] = point_to_list(_try(lambda: entity.EndPoint, []))
        info["length"] = round_or_none(_try(lambda: entity.Length))
        info["angle_degrees"] = deg(_try(lambda: entity.Angle))

    elif kind == "circle":
        info["center"] = point_to_list(_try(lambda: entity.Center, []))
        info["radius"] = round_or_none(_try(lambda: entity.Radius))
        info["area"] = round_or_none(_try(lambda: entity.Area))

    elif kind == "arc":
        info["center"] = point_to_list(_try(lambda: entity.Center, []))
        info["radius"] = round_or_none(_try(lambda: entity.Radius))
        info["start_angle_degrees"] = deg(_try(lambda: entity.StartAngle))
        info["end_angle_degrees"] = deg(_try(lambda: entity.EndAngle))
        info["arc_length"] = round_or_none(_try(lambda: entity.ArcLength))

    elif kind in {"polyline", "polyline2d", "polyline3d"}:
        # Two numbers a vertex on a lightweight polyline, three on the others. An
        # old-style 2D polyline's third is not its height: AutoCAD ignores it (D-182).
        coords = _try(lambda: entity.Coordinates, [])
        vertices = group_coordinates(coords, 2 if kind == "polyline" else 3)
        if kind == "polyline2d":
            vertices = [v[:2] for v in vertices]
        info["vertices"] = vertices
        info["vertex_count"] = len(vertices)
        info["closed"] = bool(_try(lambda: entity.Closed, False))
        info["length"] = round_or_none(_try(lambda: entity.Length))
        if info["closed"]:
            info["area"] = round_or_none(_try(lambda: entity.Area))

    elif kind == "text":
        info["text"] = _try(lambda: str(entity.TextString), "")
        info["insertion_point"] = point_to_list(_try(lambda: entity.InsertionPoint, []))
        info["height"] = round_or_none(_try(lambda: entity.Height))
        info["rotation_degrees"] = deg(_try(lambda: entity.Rotation))
        info["style"] = _try(lambda: str(entity.StyleName), "")

    elif kind == "mtext":
        info["text"] = _try(lambda: str(entity.TextString), "")
        info["insertion_point"] = point_to_list(_try(lambda: entity.InsertionPoint, []))
        info["height"] = round_or_none(_try(lambda: entity.Height))
        info["width"] = round_or_none(_try(lambda: entity.Width))
        info["rotation_degrees"] = deg(_try(lambda: entity.Rotation))

    elif kind == "block":
        stored = _try(lambda: str(entity.Name), "")
        info["block_name"] = _try(lambda: real_block_name(entity, stored), stored)
        if info["block_name"] != stored:
            info["stored_name"] = stored  # a changed dynamic copy: what AutoCAD keeps it under (*U12)
        info["insertion_point"] = point_to_list(_try(lambda: entity.InsertionPoint, []))
        info["rotation_degrees"] = deg(_try(lambda: entity.Rotation))
        info["scale"] = [
            round_or_none(_try(lambda: entity.XScaleFactor, 1.0)),
            round_or_none(_try(lambda: entity.YScaleFactor, 1.0)),
            round_or_none(_try(lambda: entity.ZScaleFactor, 1.0)),
        ]
        if _try(lambda: bool(entity.HasAttributes), False):
            info["attributes"] = read_attributes(entity)

    elif kind == "ellipse":
        info["center"] = point_to_list(_try(lambda: entity.Center, []))
        info["major_radius"] = round_or_none(_try(lambda: entity.MajorRadius))
        info["minor_radius"] = round_or_none(_try(lambda: entity.MinorRadius))
        info["area"] = round_or_none(_try(lambda: entity.Area))

    elif kind == "hatch":
        info["pattern"] = _try(lambda: str(entity.PatternName), "")
        info["area"] = round_or_none(_try(lambda: entity.Area))
        info["loop_count"] = _try(lambda: int(entity.NumberOfLoops))

    elif kind == "point":
        info["position"] = point_to_list(_try(lambda: entity.Coordinates, []))

    elif kind == "dimension":
        info["measurement"] = round_or_none(_try(lambda: entity.Measurement))
        info["text_override"] = _try(lambda: str(entity.TextOverride), "")
        info["style"] = _try(lambda: str(entity.StyleName), "")

    elif kind == "spline":
        info["closed"] = bool(_try(lambda: entity.Closed, False))
        info["control_point_count"] = _try(lambda: int(entity.NumberOfControlPoints))
        info["degree"] = _try(lambda: int(entity.Degree))
        # Numbered from 0, as autocad_edit_spline takes them; a spline drawn by
        # control points has none.
        fit = group_coordinates(_try(lambda: entity.FitPoints, []) or [], 3)
        info["fit_point_count"] = len(fit)
        if fit:
            info["fit_points"] = fit

    elif kind == "region":
        info["area"] = round_or_none(_try(lambda: entity.Area))

    elif kind == "leader":
        vertices = group_coordinates(_try(lambda: entity.Coordinates, []) or [], 3)
        info["arrow_point"] = vertices[0] if vertices else None
        info["vertices"] = vertices
        info["vertex_count"] = len(vertices)
        info.update(_attached_text(entity))

    elif kind == "mleader":
        lines = _mleader_lines(entity)
        info["arrow_points"] = [points[0] for points in lines]
        info["leader_lines"] = lines
        content = _try(lambda: _MLEADER_CONTENT.get(int(entity.ContentType)))
        if content:
            info["content"] = content
        if content == "block":
            info["block_name"] = _try(lambda: str(entity.ContentBlockName), "")
        else:
            info["text"] = _try(lambda: str(entity.TextString), "")

    return info


# ---- one short row per object (#304, #311) -------------------------------------

ROW_COLUMNS = "handle | type | layer"
MOST_ROW_TEXT = 80
_MOST_ROW_POINTS = 6


def short_text(text: Any) -> str:
    """Words on one line, without MText codes, cut at MOST_ROW_TEXT characters."""
    words = " ".join(unformat(str(text)).split())
    return words if len(words) <= MOST_ROW_TEXT else words[: MOST_ROW_TEXT - 3] + "..."


def short_point(point: Any) -> str:
    """'1200,350.5', with the height only when it is not 0; '?' for a point that was not read."""
    numbers = [f"{round(float(v), 4):.4f}".rstrip("0").rstrip(".") for v in point or []]
    numbers = ["0" if n == "-0" else n for n in numbers]
    if len(numbers) == 3 and numbers[2] == "0":
        numbers.pop()
    return ",".join(numbers) or "?"


def _short_number(value: Any) -> str:
    return "?" if value is None else short_point([value])


def _short_path(points: list[Any]) -> str:
    shown = " > ".join(short_point(p) for p in points[:_MOST_ROW_POINTS])
    more = len(points) - _MOST_ROW_POINTS
    return shown + (f" > ... {more} more points" if more > 0 else "")


def _main_points(info: dict[str, Any]) -> str:
    """What a described object is, on one line: its main points, then its size or its words."""
    kind = info["type"]
    if kind == "line":
        return f"{short_point(info['start'])} > {short_point(info['end'])}"
    if kind in {"circle", "arc"}:
        row = f"centre {short_point(info['center'])}, radius {_short_number(info['radius'])}"
        if kind == "arc":
            row += f", {_short_number(info['start_angle_degrees'])} to {_short_number(info['end_angle_degrees'])} deg"
        return row
    if kind in {"polyline", "polyline2d", "polyline3d"}:
        return _short_path(info["vertices"]) + (" (closed)" if info["closed"] else "")
    if kind in {"text", "mtext"}:
        return f'{short_point(info["insertion_point"])} "{short_text(info["text"])}"'
    if kind == "block":
        return f"{short_point(info['insertion_point'])} {info['block_name']}"
    if kind == "ellipse":
        return (f"centre {short_point(info['center'])}, radii {_short_number(info['major_radius'])} "
                f"and {_short_number(info['minor_radius'])}")
    if kind == "hatch":
        return f"{info['pattern']}, area {_short_number(info['area'])}"
    if kind == "point":
        return short_point(info["position"])
    if kind == "dimension":
        override = f' "{short_text(info["text_override"])}"' if info["text_override"] else ""
        return f"measures {_short_number(info['measurement'])}{override}"
    if kind == "region":
        return f"area {_short_number(info['area'])}"
    if kind == "leader":
        note = info["attached_text"]
        if note:
            words = note.get("block_name") if note["type"] == "block" else f'"{short_text(note.get("text", ""))}"'
            tail = f"attached to {note['type']} {note['handle']} {words}"
        else:
            tail = "attached text not readable" if "attached_text_unread" in info else "no text attached"
        return f"{_short_path(info['vertices'])}, {tail}"
    if kind == "mleader":
        words = info["block_name"] if "block_name" in info else f'"{short_text(info["text"])}"'
        return f"arrow {' and '.join(short_point(p) for p in info['arrow_points'][:_MOST_ROW_POINTS]) or '?'} {words}"
    return ""


def short_row(info: dict[str, Any], points: bool = True) -> str:
    """A described object as one line: handle | type | layer | main points.

    points=False for one described without its geometry: the last part is left out.
    """
    row = f"{info['handle']} | {info['type']} | {info['layer']}"
    main = _main_points(info) if points else ""
    return f"{row} | {main}" if main else row


def read_attributes(block_ref: Any) -> dict[str, str]:
    """A block reference's attribute tag/value pairs."""
    result: dict[str, str] = {}
    try:
        for att in block_ref.GetAttributes():
            result[str(att.TagString)] = str(att.TextString)
    except BaseException as exc:  # noqa: BLE001 - block may carry no attributes
        raise_if_busy(exc)
    return result


def bounding_box(entity: Any) -> dict[str, list[float]] | None:
    """An entity's bounding box, or None if it has no extents."""
    try:
        lo, hi = entity.GetBoundingBox()
        return {"min": point_to_list(lo), "max": point_to_list(hi)}
    except BaseException as exc:  # noqa: BLE001
        raise_if_busy(exc)
        return None


def resolve_handle(doc: Any, handle: str) -> Any:
    """Look up one entity by its drawing handle.

    Handles are the stable identity handed back to the agent, so every
    modify/delete tool routes through here.
    """
    try:
        return doc.HandleToObject(str(handle).strip())
    except BaseException as exc:  # noqa: BLE001
        raise_if_busy(exc)
        raise AutocadError(
            f"No entity with handle '{handle}' exists in the active drawing. "
            "Handles are per-drawing and change when a drawing is recreated — "
            "re-run autocad_list_entities for current handles. "
            f"(details: {com_message(exc)})"
        ) from exc


def resolve_handles(doc: Any, handles: Iterable[str]) -> list[Any]:
    """Look up many entities, failing on the first handle that is not valid."""
    return [resolve_handle(doc, h) for h in handles]
