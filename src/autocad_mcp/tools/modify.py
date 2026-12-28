"""Tools that change or remove existing entities.

All of these address entities by handle and wrap their work in a single undo
mark, so any one call can be reversed with one Ctrl+Z in AutoCAD.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Annotated, Any

from pydantic import Field, StrictInt

from ..acad import props
from ..acad.curves import OFFSET_CURVES, offset_sign
from ..acad.entities import describe, resolve_handle, short_type
from ..acad.tables import ensure_layer, ready_properties
from ..acad.units import rad
from ..core.connection import get_doc, require_idle, run
from ..core.errors import AutocadError, com_message, raise_if_busy
from ..core.registry import dumps, mcp, to_aci, tool_errors, tool_meta, undo_mark
from ..core.variants import apoint
from ._erase_rule import EraseRule, check_count, erase, matching, preview
from ._shared import (
    COORDS_OPT,
    HANDLES_OPT,
    before_after,
    point,
    same_value,
    ucs_for,
    ucs_used,
    world_direction,
    world_turn,
)


def grid_offsets(
    rows: int, columns: int, row_spacing: float, column_spacing: float, ucs: Any = None
) -> list[tuple[float, float, float]]:
    """Where each copy of a rectangular array goes, as a world displacement; the original is left out.

    Row by row, then column by column, as ARRAY counts them. Columns run along
    X and rows along Y - of the UCS when one is given, so the grid follows a
    turned grid UCS rather than the world's axes.
    """
    out: list[tuple[float, float, float]] = []
    for r in range(int(rows)):
        for c in range(int(columns)):
            if r == 0 and c == 0:
                continue
            step = [c * float(column_spacing), r * float(row_spacing), 0.0]
            x, y, z = world_direction(step, ucs)
            out.append((x, y, z))
    return out


def _locked_layer(doc: Any, entity: Any) -> str | None:
    """The name of the object's layer when it is locked, else None (also when AutoCAD would not say)."""
    try:
        layer = doc.Layers.Item(str(entity.Layer))
        return str(layer.Name) if bool(layer.Lock) else None
    except BaseException as exc:  # noqa: BLE001 - AutoCAD's own words are given anyway
        raise_if_busy(exc)
        return None


# Applying one operation across many entities should not abort everything
# because one entity refused it, so failures are collected and reported.
def _apply_each(
    doc: Any, handles: list[str], action: Callable[[Any], None], verb: str
) -> dict[str, Any]:
    """Run ``action`` on each handle, collecting per-entity failures."""
    succeeded: list[str] = []
    failed: list[dict[str, str]] = []
    for handle in handles:
        entity = resolve_handle(doc, handle)
        try:
            action(entity)
            succeeded.append(handle)
        except AutocadError as exc:
            failed.append({"handle": handle, "reason": str(exc)})
        except BaseException as exc:  # noqa: BLE001 - report, do not abort
            raise_if_busy(exc)
            failed.append(
                {
                    "handle": handle,
                    "type": short_type(entity),
                    "reason": com_message(exc),
                }
            )
    result: dict[str, Any] = {
        verb: len(succeeded),
        "handles": succeeded,
    }
    if failed:
        result["failed"] = failed
        result["hint"] = (
            "Entities usually refuse a change because their layer is locked or "
            "frozen. Unlock it with autocad_set_layer_state, then retry."
        )
    return result


@mcp.tool(
    name="autocad_move_entities",
    **tool_meta("Move Entities"),
)
@tool_errors
async def autocad_move_entities(
    handles: Annotated[list[str], HANDLES_OPT],
    displacement: Annotated[
        list[float] | None,
        Field(
            default=None,
            description=(
                "How far to move, as [dx, dy] or [dx, dy, dz], e.g. [1000, 0] "
                "to shift 1000 units right. Give this or from_point/to_point."
            ),
        ),
    ] = None,
    from_point: Annotated[
        list[float] | None,
        Field(
            default=None,
            description="Base point as [x, y], used with to_point.",
        ),
    ] = None,
    to_point: Annotated[
        list[float] | None,
        Field(
            default=None,
            description="Destination point as [x, y], used with from_point.",
        ),
    ] = None,
    coords: Annotated[str, COORDS_OPT] = "world",
) -> str:
    """Move entities by a displacement, or from one point to another.

    Args:
        handles (list[str]): Handles of entities to move.
        displacement (Optional[list[float]]): [dx, dy] offset.
        from_point (Optional[list[float]]): Base point, with to_point.
        to_point (Optional[list[float]]): Destination, with from_point.
        coords (str): "world", or "ucs": the displacement (or the two points)
            is read in the current UCS, so [1000, 0] moves along its X axis.

    Returns:
        str: JSON: {"moved": int, "handles": [str], "displacement": [dx, dy, dz]}
             Plus "failed" listing any entity that refused, with the reason.
             The displacement reported is the world one; with coords="ucs"
             also "converted_from_ucs".

    Examples:
        - Use when: "shift those 3 m to the right" -> displacement=[3000, 0]
          in a millimetre drawing.
        - Use when: "move it from the corner to the centre" -> from_point and
          to_point.
        - Use when: "slide it 600 along the grid" on a turned UCS ->
          displacement=[600, 0], coords="ucs".
    """
    if displacement:
        dx = float(displacement[0])
        dy = float(displacement[1]) if len(displacement) > 1 else 0.0
        dz = float(displacement[2]) if len(displacement) > 2 else 0.0
    elif from_point and to_point:
        dx = float(to_point[0]) - float(from_point[0])
        dy = float(to_point[1]) - float(from_point[1])
        dz = (float(to_point[2]) if len(to_point) > 2 else 0.0) - (
            float(from_point[2]) if len(from_point) > 2 else 0.0
        )
    else:
        raise AutocadError(
            "Give either 'displacement' as [dx, dy], or both 'from_point' and "
            "'to_point'."
        )

    def work() -> dict[str, Any]:
        doc = get_doc()
        require_idle(doc)
        ucs = ucs_for(doc, coords)
        # A displacement is a direction, not a place: the UCS turns it but does not move it.
        wx, wy, wz = world_direction([dx, dy, dz], ucs)
        origin = point([0, 0, 0], "origin")
        target = apoint(wx, wy, wz)
        with undo_mark(doc):
            result = _apply_each(
                doc, handles, lambda e: e.Move(origin, target), "moved"
            )
        result["displacement"] = [round(wx, 6), round(wy, 6), round(wz, 6)]
        return ucs_used(result, ucs)

    return dumps(await run(work))


@mcp.tool(
    name="autocad_copy_entities",
    **tool_meta("Copy Entities"),
)
@tool_errors
async def autocad_copy_entities(
    handles: Annotated[list[str], HANDLES_OPT],
    displacement: Annotated[
        list[float],
        Field(
            description=(
                "Offset of the copy from the original, as [dx, dy], e.g. "
                "[0, -600] to place it 600 units below."
            )
        ),
    ],
    count: Annotated[
        int,
        Field(
            default=1,
            description=(
                "How many copies to make. Each is offset a further "
                "'displacement' from the last, giving an evenly spaced row."
            ),
            ge=1,
            le=500,
        ),
    ] = 1,
    coords: Annotated[str, COORDS_OPT] = "world",
) -> str:
    """Copy entities to a new position, optionally repeating in a row.

    Args:
        handles (list[str]): Handles of entities to copy.
        displacement (list[float]): [dx, dy] offset per copy.
        count (int): Number of copies, 1-500.
        coords (str): "world", or "ucs": the displacement is read in the
            current UCS, so a row of copies runs along its axes.

    Returns:
        str: JSON: {"copied": int, "source_count": int, "count": int,
             "new_handles": [str]}
             With coords="ucs" on a UCS that is not the world one: also
             "converted_from_ucs".

    Examples:
        - Use when: "put a copy 600 below" -> displacement=[0, -600].
        - Use when: "space 5 of them 1200 apart along X" ->
          displacement=[1200, 0], count=5.
        - Don't use when: you want a grid or a ring — use
          autocad_array_entities.
    """
    if not displacement:
        raise AutocadError("'displacement' must be [dx, dy] or [dx, dy, dz].")

    def work() -> dict[str, Any]:
        doc = get_doc()
        require_idle(doc)
        ucs = ucs_for(doc, coords)
        dx, dy, dz = world_direction(displacement, ucs)
        new_handles: list[str] = []
        failed: list[dict[str, str]] = []
        origin = point([0, 0, 0], "origin")

        with undo_mark(doc):
            for handle in handles:
                source = resolve_handle(doc, handle)
                for step in range(1, count + 1):
                    try:
                        duplicate = source.Copy()
                        duplicate.Move(
                            origin, point([dx * step, dy * step, dz * step], "offset")
                        )
                        new_handles.append(str(duplicate.Handle))
                    except BaseException as exc:  # noqa: BLE001
                        raise_if_busy(exc)
                        failed.append({"handle": handle, "reason": com_message(exc)})
                        break

        result: dict[str, Any] = {
            "copied": len(new_handles),
            "source_count": len(handles),
            "count": count,
            "new_handles": new_handles,
        }
        if failed:
            result["failed"] = failed
        return ucs_used(result, ucs)

    return dumps(await run(work))


@mcp.tool(
    name="autocad_rotate_entities",
    **tool_meta("Rotate Entities"),
)
@tool_errors
async def autocad_rotate_entities(
    handles: Annotated[list[str], HANDLES_OPT],
    base_point: Annotated[
        list[float],
        Field(description="Point to rotate about, as [x, y]."),
    ],
    angle: Annotated[
        float,
        Field(
            description=(
                "Rotation in DEGREES. Positive is counter-clockwise, negative "
                "is clockwise."
            )
        ),
    ],
    coords: Annotated[str, COORDS_OPT] = "world",
) -> str:
    """Rotate entities about a base point.

    Args:
        handles (list[str]): Handles of entities to rotate.
        base_point (list[float]): [x, y] pivot.
        angle (float): Rotation in degrees, counter-clockwise positive.
        coords (str): "world", or "ucs": the base point is read in the current
            UCS, and anticlockwise is anticlockwise as seen in it.

    Returns:
        str: JSON: {"rotated": int, "handles": [str], "angle_degrees": float,
             "base_point": [x, y]}
             base_point and angle_degrees are as given; with coords="ucs"
             also "converted_from_ucs".

    Examples:
        - Use when: "turn that 90 degrees about the origin" ->
          base_point=[0,0], angle=90.
    """

    def work() -> dict[str, Any]:
        doc = get_doc()
        require_idle(doc)
        ucs = ucs_for(doc, coords)
        pivot = point(base_point, "base_point", ucs)
        # A turn is the same amount on any plan UCS; a flipped one runs the other way.
        radians = rad(world_turn(angle, ucs))
        with undo_mark(doc):
            result = _apply_each(
                doc, handles, lambda e: e.Rotate(pivot, radians), "rotated"
            )
        result["angle_degrees"] = angle
        result["base_point"] = [float(base_point[0]), float(base_point[1])]
        return ucs_used(result, ucs)

    return dumps(await run(work))


@mcp.tool(
    name="autocad_scale_entities",
    **tool_meta("Scale Entities"),
)
@tool_errors
async def autocad_scale_entities(
    handles: Annotated[list[str], HANDLES_OPT],
    base_point: Annotated[
        list[float],
        Field(
            description=(
                "The point that stays fixed while everything scales around it, "
                "as [x, y]."
            )
        ),
    ],
    factor: Annotated[
        float,
        Field(
            description=(
                "Scale factor: 2 doubles the size, 0.5 halves it. Must be "
                "greater than zero."
            ),
            gt=0,
        ),
    ],
    coords: Annotated[str, COORDS_OPT] = "world",
) -> str:
    """Scale entities uniformly about a base point.

    Args:
        handles (list[str]): Handles of entities to scale.
        base_point (list[float]): [x, y] fixed point.
        factor (float): Uniform scale factor, greater than zero.
        coords (str): "world", or "ucs" to read the base point in the
            current UCS.

    Returns:
        str: JSON: {"scaled": int, "handles": [str], "factor": float,
             "base_point": [x, y]}

    Examples:
        - Use when: "this detail came in at 1:10, make it full size" ->
          factor=10 about a base point you can check afterwards.
        - Don't use when: you only want the plot bigger - that is the
          viewport scale, autocad_change_viewport.
    """
    if not factor > 0:
        raise AutocadError(f"factor must be greater than zero; got {factor}.")

    def work() -> dict[str, Any]:
        doc = get_doc()
        require_idle(doc)
        ucs = ucs_for(doc, coords)
        anchor = point(base_point, "base_point", ucs)
        with undo_mark(doc):
            result = _apply_each(
                doc, handles, lambda e: e.ScaleEntity(anchor, float(factor)), "scaled"
            )
        result["factor"] = float(factor)
        result["base_point"] = [float(base_point[0]), float(base_point[1])]
        return ucs_used(result, ucs)

    return dumps(await run(work))


@mcp.tool(
    name="autocad_mirror_entities",
    **tool_meta("Mirror Entities"),
)
@tool_errors
async def autocad_mirror_entities(
    handles: Annotated[list[str], HANDLES_OPT],
    axis_point1: Annotated[
        list[float],
        Field(description="First point on the mirror line, as [x, y]."),
    ],
    axis_point2: Annotated[
        list[float],
        Field(description="Second point on the mirror line, as [x, y]."),
    ],
    delete_original: Annotated[
        bool,
        Field(
            default=False,
            description="Remove the originals, leaving only the mirrored copies.",
        ),
    ] = False,
    coords: Annotated[str, COORDS_OPT] = "world",
) -> str:
    """Mirror entities across a line defined by two points.

    Args:
        handles (list[str]): Handles of entities to mirror.
        axis_point1 (list[float]): [x, y] first point on the mirror line.
        axis_point2 (list[float]): [x, y] second point on the mirror line.
        delete_original (bool): Delete the source entities afterwards.
        coords (str): "world", or "ucs" to read the mirror line in the
            current UCS.

    Returns:
        str: JSON: {"mirrored": int, "new_handles": [str],
             "originals_deleted": bool}
             With delete_original, "originals_deleted" is true only when every
             original is gone; "originals_kept" lists those that would not go.

    Examples:
        - Use when: "mirror this about the vertical centreline at x=5000" ->
          axis_point1=[5000,0], axis_point2=[5000,1000].
    """

    def work() -> dict[str, Any]:
        doc = get_doc()
        require_idle(doc)
        ucs = ucs_for(doc, coords)
        p1 = point(axis_point1, "axis_point1", ucs)
        p2 = point(axis_point2, "axis_point2", ucs)
        new_handles: list[str] = []
        failed: list[dict[str, str]] = []
        kept: list[str] = []

        with undo_mark(doc):
            for handle in handles:
                source = resolve_handle(doc, handle)
                try:
                    mirrored = source.Mirror(p1, p2)
                    new_handles.append(str(mirrored.Handle))
                except BaseException as exc:  # noqa: BLE001
                    raise_if_busy(exc)
                    kept.append(handle)
                    failed.append({"handle": handle, "reason": com_message(exc)})
                    continue
                if delete_original:
                    try:
                        source.Delete()
                    except BaseException as exc:  # noqa: BLE001 - its copy is made: both are there now
                        raise_if_busy(exc)
                        kept.append(handle)
                        failed.append({
                            "handle": handle,
                            "reason": f"mirrored, but the original would not go: {com_message(exc)}",
                        })

        result: dict[str, Any] = {
            "mirrored": len(new_handles),
            "new_handles": new_handles,
            "originals_deleted": delete_original and not kept,
        }
        if delete_original and kept:
            result["originals_kept"] = kept
        if failed:
            result["failed"] = failed
        return ucs_used(result, ucs)

    return dumps(await run(work))


@mcp.tool(
    name="autocad_offset_entities",
    **tool_meta("Offset Entities"),
)
@tool_errors
async def autocad_offset_entities(
    handles: Annotated[list[str], HANDLES_OPT],
    distance: Annotated[
        float,
        Field(
            description=(
                "Offset distance. Positive makes a closed outline, a circle or an arc "
                "bigger, and goes to the left of the way a line or an open polyline was "
                "drawn; negative goes the other way."
            )
        ),
    ],
    both_sides: Annotated[
        bool,
        Field(description="Offset to both sides at once, e.g. a duct or pipe's two edges from its centreline."),
    ] = False,
) -> str:
    """Create parallel copies of lines, polylines, arcs, circles, ellipses and splines.

    This is how wall thicknesses, kerbs, setbacks and pipe runs get drawn from
    a single centreline.

    Args:
        handles (list[str]): Handles of entities to offset.
        distance (float): Offset distance; sign sets the side.
        both_sides (bool): one copy on each side.

    Returns:
        str: JSON: {"offset": int, "new_handles": [str], "distance": float}

    Error Handling:
        - Text, blocks, hatches and dimensions cannot be offset; each is
          reported in "failed" with its type rather than aborting the call.

    Examples:
        - Use when: "give me the inside face of that room outline, 200 in" ->
          distance=-200.
        - Use when: "a kerb line 150 either side" -> both_sides=true.
    """
    if distance == 0:
        raise AutocadError("An offset distance of 0 would just duplicate in place.")

    def work() -> dict[str, Any]:
        doc = get_doc()
        require_idle(doc)
        new_handles: list[str] = []
        failed: list[dict[str, str]] = []
        others = False

        with undo_mark(doc):
            for handle in handles:
                source = resolve_handle(doc, handle)
                try:
                    # AutoCAD takes the other side for a polyline than for a line (D-212).
                    side = offset_sign(source) * float(distance)
                    # Offset returns an array of results: a closed shape can
                    # yield more than one curve.
                    for d in (side, -side) if both_sides else (side,):
                        for result in source.Offset(d):
                            new_handles.append(str(result.Handle))
                except BaseException as exc:  # noqa: BLE001
                    raise_if_busy(exc)
                    failed.append(
                        {
                            "handle": handle,
                            "type": short_type(source),
                            "reason": com_message(exc) if str(source.ObjectName) not in OFFSET_CURVES else
                            f"AutoCAD made no copy at {distance:g}: most often there is no room for it on that side",
                        }
                    )
                    others = others or str(source.ObjectName) not in OFFSET_CURVES

        result: dict[str, Any] = {
            "offset": len(new_handles),
            "new_handles": new_handles,
            "distance": float(distance),
        }
        if failed:
            result["failed"] = failed
        if others:
            result["hint"] = (
                "Only curves can be offset — lines, polylines, arcs, circles, "
                "ellipses and splines. Text, blocks, hatches and dimensions "
                "cannot; copy those with autocad_copy_entities instead."
            )
        return result

    return dumps(await run(work))


@mcp.tool(
    name="autocad_array_entities",
    **tool_meta("Array Entities"),
)
@tool_errors
async def autocad_array_entities(
    handles: Annotated[list[str], HANDLES_OPT],
    pattern: Annotated[
        str,
        Field(
            default="rectangular",
            description=(
                "'rectangular' makes a grid of rows and columns; 'polar' makes "
                "a ring about a centre point."
            ),
            pattern="^(rectangular|polar)$",
        ),
    ] = "rectangular",
    rows: Annotated[
        int,
        Field(default=1, description="Rows, for a rectangular array.", ge=1, le=200),
    ] = 1,
    columns: Annotated[
        int,
        Field(default=1, description="Columns, for a rectangular array.", ge=1, le=200),
    ] = 1,
    row_spacing: Annotated[
        float,
        Field(
            default=0.0,
            description=(
                "Distance between rows. Negative builds the grid downward."
            ),
        ),
    ] = 0.0,
    column_spacing: Annotated[
        float,
        Field(
            default=0.0,
            description="Distance between columns. Negative builds it leftward.",
        ),
    ] = 0.0,
    count: Annotated[
        int,
        Field(
            default=4,
            description=(
                "Total items in a polar array, including the original."
            ),
            ge=2,
            le=500,
        ),
    ] = 4,
    center: Annotated[
        list[float] | None,
        Field(
            default=None,
            description="Centre of a polar array, as [x, y]. Required for polar.",
        ),
    ] = None,
    fill_angle: Annotated[
        float,
        Field(
            default=360.0,
            description=(
                "Total angle a polar array spans, in DEGREES. 360 spreads the "
                "items evenly around a full circle; 90 fills a quarter."
            ),
        ),
    ] = 360.0,
    coords: Annotated[str, COORDS_OPT] = "world",
) -> str:
    """Repeat entities in a rectangular grid or a polar ring.

    Args:
        handles (list[str]): Handles of entities to array.
        pattern (str): "rectangular" or "polar".
        rows (int): Rows, rectangular only.
        columns (int): Columns, rectangular only.
        row_spacing (float): Distance between rows.
        column_spacing (float): Distance between columns.
        count (int): Total items, polar only.
        center (Optional[list[float]]): [x, y] centre, polar only.
        fill_angle (float): Degrees the polar array spans.
        coords (str): "world", or "ucs": rows and columns run along the
            current UCS's Y and X, and a polar centre is read in it.

    Returns:
        str: JSON: {"arrayed": int, "pattern": str, "new_handles": [str],
             "items_per_source": int}
             With coords="ucs" on a UCS that is not the world one: also
             "converted_from_ucs".

    Examples:
        - Use when: "5 columns of holes 200 apart, 3 rows 150 apart" ->
          rectangular, rows=3, columns=5, row_spacing=150, column_spacing=200.
        - Use when: "8 bolts evenly round that circle" -> polar, count=8,
          center=the circle centre.
        - Use when: "a grid of lights square to the turned wing" ->
          rectangular with coords="ucs", so the rows follow the wing.

    Error Handling:
        - Rejects a rectangular array of 1x1, and a polar array with no centre,
          before AutoCAD is asked to build it.
    """
    if pattern == "rectangular":
        if rows == 1 and columns == 1:
            raise AutocadError(
                "A 1x1 rectangular array makes no copies. Increase 'rows' or "
                "'columns'."
            )
        if rows > 1 and row_spacing == 0:
            raise AutocadError(
                f"rows={rows} needs a non-zero 'row_spacing', or every copy "
                "lands on top of the original."
            )
        if columns > 1 and column_spacing == 0:
            raise AutocadError(
                f"columns={columns} needs a non-zero 'column_spacing', or every "
                "copy lands on top of the original."
            )
    elif not center:
        raise AutocadError("A polar array needs 'center' as [x, y].")

    def work() -> dict[str, Any]:
        doc = get_doc()
        require_idle(doc)
        ucs = ucs_for(doc, coords)
        # ArrayRectangular lays its rows along the world's axes. On a UCS that
        # is turned (or flipped) the grid is made copy by copy instead, each
        # moved by its own offset worked out in Python.
        by_copies = pattern == "rectangular" and ucs is not None and (ucs.rotated or ucs.flipped)
        offsets = grid_offsets(rows, columns, row_spacing, column_spacing, ucs) if by_copies else []
        new_handles: list[str] = []
        failed: list[dict[str, str]] = []
        origin = point([0, 0, 0], "origin")

        with undo_mark(doc):
            for handle in handles:
                source = resolve_handle(doc, handle)
                try:
                    if by_copies:
                        results = []
                        for step in offsets:
                            duplicate = source.Copy()
                            try:
                                duplicate.Move(origin, apoint(*step))
                            except BaseException as stuck:
                                # Not left lying on the original, where nobody could tell it apart.
                                raise_if_busy(stuck)
                                try:
                                    duplicate.Delete()
                                except BaseException as exc:  # noqa: BLE001 - then it is listed, so it can be found
                                    raise_if_busy(exc)
                                    new_handles.append(str(duplicate.Handle))
                                raise
                            new_handles.append(str(duplicate.Handle))
                    elif pattern == "rectangular":
                        results = source.ArrayRectangular(
                            int(rows),
                            int(columns),
                            1,
                            float(row_spacing),
                            float(column_spacing),
                            0.0,
                        )
                    else:
                        results = source.ArrayPolar(
                            int(count), rad(world_turn(fill_angle, ucs)), point(center, "center", ucs)
                        )
                    for item in results:
                        new_handles.append(str(item.Handle))
                except BaseException as exc:  # noqa: BLE001
                    raise_if_busy(exc)
                    failed.append({"handle": handle, "reason": com_message(exc)})

        per_source = (rows * columns) if pattern == "rectangular" else count
        result: dict[str, Any] = {
            "arrayed": len(new_handles),
            "pattern": pattern,
            "items_per_source": per_source,
            "new_handles": new_handles,
            "note": (
                "AutoCAD's array includes the original position in the count, "
                "so new_handles holds the copies it created."
            ),
        }
        if failed:
            result["failed"] = failed
        return ucs_used(result, ucs)

    return dumps(await run(work))


@mcp.tool(
    name="autocad_modify_entity",
    **tool_meta("Modify Entity Properties", idempotent=True),
)
@tool_errors
async def autocad_modify_entity(
    handles: Annotated[list[str], HANDLES_OPT],
    layer: Annotated[
        str | None,
        Field(
            default=None,
            description="Move the entities to this layer, creating it if needed.",
        ),
    ] = None,
    color: Annotated[
        str | StrictInt | None,
        Field(
            default=None,
            description=(
                "New colour: a name ('red', 'bylayer') or an ACI number 0-256."
            ),
        ),
    ] = None,
    linetype: Annotated[
        str | None,
        Field(default=None, description="New linetype, e.g. 'HIDDEN', 'CENTER'."),
    ] = None,
    text: Annotated[
        str | None,
        Field(
            default=None,
            description=(
                "Replace the content of text and mtext entities. Ignored for "
                "other types."
            ),
        ),
    ] = None,
    height: Annotated[
        float | None,
        Field(
            default=None,
            description="New character height for text and mtext entities.",
            gt=0,
        ),
    ] = None,
    radius: Annotated[
        float | None,
        Field(
            default=None,
            description="New radius for circles and arcs.",
            gt=0,
        ),
    ] = None,
    closed: Annotated[
        bool | None,
        Field(
            default=None,
            description=(
                "Open or close a polyline. Closing one lets it bound a hatch "
                "and gives it an area."
            ),
        ),
    ] = None,
    lineweight: Annotated[
        str | float | None,
        Field(
            default=None,
            description=(
                "New lineweight: millimetres as AutoCAD lists them (0.25, 0.35, 0.50 ...), "
                "hundredths (25), or 'ByLayer', 'ByBlock', 'Default'."
            ),
        ),
    ] = None,
    transparency: Annotated[
        str | int | None,
        Field(
            default=None,
            description="New transparency: 0 (solid) to 90, or 'ByLayer', 'ByBlock'.",
        ),
    ] = None,
    layer_lock_override: Annotated[
        bool,
        Field(
            default=False,
            description=(
                "Temporarily unlock a locked layer to make the change, then "
                "lock it again. Off by default, since a locked layer is "
                "usually locked deliberately."
            ),
        ),
    ] = False,
) -> str:
    """Change properties of existing entities: layer, colour, linetype, lineweight, transparency, text.

    Only the arguments you pass are changed; everything else is left alone.
    Properties that do not apply to an entity's type are skipped for that
    entity and reported, so a mixed selection does not fail as a whole.

    Args:
        handles (list[str]): Handles of entities to modify.
        layer (Optional[str]): New layer.
        color (Optional[str | int]): New colour.
        linetype (Optional[str]): New linetype.
        text (Optional[str]): New content for text/mtext.
        height (Optional[float]): New height for text/mtext.
        radius (Optional[float]): New radius for circles/arcs.
        closed (Optional[bool]): Open or close a polyline.
        lineweight (Optional[str | float]): New lineweight, mm or ByLayer.
        transparency (Optional[str | int]): New transparency, 0-90 or ByLayer.
        layer_lock_override (bool): Unlock locked layers for the change.

    Returns:
        str: JSON: {"modified": int, "handles": [str], "applied": [str],
             "before_after": [{"handle", "property", "from", "to"}] (first 50),
             "already": [str], "skipped": [{"handle": str, "type": str, "property": str}],
             "failed": [{"handle": str, "property": str, "reason": str}]}
             "skipped" is a property that kind of object does not have; "failed"
             is one AutoCAD would not change, with its reason.

    Examples:
        - Use when: "put those on layer A-WALL and make them red" ->
          layer="A-WALL", color="red".
        - Use when: "fix that label to say ROOM 12" -> text="ROOM 12".
        - Use when: "make the existing services 0.18 lineweight and 50% see-through"
          -> lineweight=0.18, transparency=50.
        - Don't use when: the values should come from another object - use
          autocad_match_properties.

    Error Handling:
        - Reports a locked layer explicitly, and can work around it when
          layer_lock_override is true.
    """
    aci = to_aci(color)
    requested = {
        "layer": layer,
        "color": aci,
        "linetype": linetype,
        "text": text,
        "height": height,
        "radius": radius,
        "closed": closed,
        "lineweight": props.lineweight_value(lineweight) if lineweight is not None else None,
        "transparency": props.transparency_value(transparency) if transparency is not None else None,
    }
    if all(v is None for v in requested.values()):
        raise AutocadError(
            "No changes requested. Pass at least one of: layer, color, "
            "linetype, text, height, radius, closed, lineweight, transparency."
        )

    def read(entity: Any, kind: str, prop: str) -> Any:
        """The value now, so only what differs is written and old -> new is reported."""
        if prop == "layer":
            return str(entity.Layer)
        if prop == "color":
            return int(entity.Color)
        if prop == "linetype":
            return str(entity.Linetype)
        if prop == "text":
            if kind not in {"text", "mtext"}:
                raise TypeError("not a text entity")
            return str(entity.TextString)
        if prop == "height":
            return float(entity.Height)
        if prop == "radius":
            if kind not in {"circle", "arc"}:
                raise TypeError("has no radius")
            return float(entity.Radius)
        if prop == "lineweight":
            return int(entity.Lineweight)
        if prop == "transparency":
            return str(entity.EntityTransparency)
        return bool(entity.Closed)

    def write(entity: Any, prop: str, value: Any) -> None:
        if prop == "layer":
            entity.Layer = str(value).strip()
        elif prop == "color":
            entity.Color = value
        elif prop == "linetype":
            entity.Linetype = str(value).strip()
        elif prop == "text":
            entity.TextString = str(value)
        elif prop == "height":
            entity.Height = float(value)
        elif prop == "radius":
            entity.Radius = float(value)
        elif prop == "closed":
            entity.Closed = bool(value)
        elif prop == "lineweight":
            entity.Lineweight = int(value)
        elif prop == "transparency":
            entity.EntityTransparency = str(value)

    def work() -> dict[str, Any]:
        doc = get_doc()
        require_idle(doc)
        applied: set[str] = set()
        skipped: list[dict[str, str]] = []
        on_locked = False
        succeeded: list[str] = []
        failed: list[dict[str, str]] = []
        already: list[str] = []
        rows: list[dict[str, Any]] = []
        unlocked: list[Any] = []
        left_unlocked: list[str] = []

        # First look: what each entity has now. Only a value that differs is
        # written, and an entity with nothing to change opens no undo step.
        plans: list[tuple[str, Any, list[tuple[str, Any, Any]]]] = []
        for handle in handles:
            entity = resolve_handle(doc, handle)
            kind = short_type(entity)
            changes: list[tuple[str, Any, Any]] = []
            for prop, value in requested.items():
                if value is None:
                    continue
                try:
                    old = read(entity, kind, prop)
                except BaseException as exc:  # noqa: BLE001 - wrong type for this prop
                    raise_if_busy(exc)
                    skipped.append({"handle": handle, "type": kind, "property": prop})
                    continue
                if not same_value(old, str(value).strip() if prop in ("layer", "linetype") else value):
                    changes.append((prop, old, value))
            if changes:
                plans.append((handle, entity, changes))
            elif not any(row["handle"] == handle for row in skipped):
                already.append(handle)

        if plans:
            with undo_mark(doc):
                # The linetype first: a wrong name must not leave a new layer behind (#381).
                asked = {prop for _, _, changes in plans for prop, _, _ in changes}
                ready_properties(doc, layer if "layer" in asked else None, linetype if "linetype" in asked else None)
                if layer and "layer" in asked:
                    made, created = ensure_layer(doc, layer)
                    if created:
                        rows.append({"layer": str(made.Name), "property": "layer", "from": "not there", "to": "created"})

                for handle, entity, changes in plans:
                    if layer_lock_override:
                        try:
                            entity_layer = doc.Layers.Item(str(entity.Layer))
                            if bool(entity_layer.Lock):
                                entity_layer.Lock = False
                                unlocked.append(entity_layer)
                        except BaseException as exc:  # noqa: BLE001 - best effort
                            raise_if_busy(exc)

                    changed_any = False
                    written: list[dict[str, Any]] = []
                    # The layer last: moved first onto a locked layer, the object would refuse the rest.
                    for prop, old, value in sorted(changes, key=lambda change: change[0] == "layer"):
                        try:
                            write(entity, prop, value)
                            applied.add(prop)
                            changed_any = True
                            written.append({"handle": handle, "property": prop, "from": old, "to": value})
                        except BaseException as exc:  # noqa: BLE001 - AutoCAD would not take it
                            raise_if_busy(exc)
                            why = str(exc) if isinstance(exc, AutocadError) else com_message(exc)
                            locked = _locked_layer(doc, entity)
                            if locked:
                                on_locked = True
                                why = f"it is on the locked layer '{locked}' ({why})"
                            failed.append({"handle": handle, "property": prop, "reason": why})
                    order = [prop for prop, _, _ in changes]
                    rows.extend(sorted(written, key=lambda row: order.index(row["property"])))

                    if changed_any:
                        try:
                            entity.Update()
                            succeeded.append(handle)
                        except BaseException as exc:  # noqa: BLE001
                            raise_if_busy(exc)
                            failed.append({"handle": handle, "reason": com_message(exc)})

                for entity_layer in unlocked:
                    try:
                        entity_layer.Lock = True
                    except BaseException:  # noqa: BLE001 - said below
                        left_unlocked.append(str(entity_layer.Name))

        result: dict[str, Any] = {
            "modified": len(succeeded),
            "handles": succeeded,
            "applied": sorted(applied),
            **before_after(rows),
        }
        if left_unlocked:
            result["warning"] = f"Unlocked for the change, and AutoCAD would not lock again: {', '.join(left_unlocked)}."
        if already:
            result["already"] = already
            result["already_note"] = "These already had the values asked for; nothing was written to them."
        if skipped:
            result["skipped"] = skipped
            result["skipped_note"] = (
                "Those properties do not exist on those entity types and were "
                "left unchanged."
            )
        if failed:
            result["failed"] = failed
            if on_locked:
                result["hint"] = (
                    "Retry with layer_lock_override=true, or unlock the layer with "
                    "autocad_set_layer_state."
                )
        return result

    return dumps(await run(work))


@mcp.tool(
    name="autocad_delete_entities",
    **tool_meta("Delete Entities", destructive=True),
)
@tool_errors
async def autocad_delete_entities(
    handles: Annotated[
        list[str] | None,
        Field(
            min_length=1,
            description=(
                "Handles of the entities to delete, e.g. ['1A4', '1A5'], from autocad_list_entities, "
                "autocad_get_selection or the tool that made them. Or give a rule instead: layer, "
                "entity_type, text, block_name. Never both."
            ),
        ),
    ] = None,
    confirm: Annotated[
        bool,
        Field(
            default=False,
            description=(
                "Must be true for the deletion to run. Set it only after the "
                "user has confirmed which entities to remove."
            ),
        ),
    ] = False,
    layer: Annotated[
        str | None,
        Field(description="Rule: everything on this layer. Wildcards work beside a letter or digit: 'M-TEXT*'."),
    ] = None,
    entity_type: Annotated[
        str | None,
        Field(description="Rule: only this type, as autocad_list_entities names it: text, mtext, leader, line, block..."),
    ] = None,
    text: Annotated[
        str | None,
        Field(
            description=(
                "Rule: only text and mtext whose whole wording is this, AutoCAD's wildcards allowed: "
                "'DN*', 'FFL*', a comma between alternatives. Case ignored."
            )
        ),
    ] = None,
    block_name: Annotated[
        str | None,
        Field(description="Rule: every placed copy of this block, by its real name; a dynamic block's changed copies too."),
    ] = None,
    space: Annotated[
        str,
        Field(
            description=(
                "With a rule: 'current' (default: what is on screen), 'model', a sheet's name, or 'all' "
                "for model space and every sheet."
            )
        ),
    ] = "current",
    expected_count: Annotated[
        int | None,
        Field(
            ge=0,
            description=(
                "With a rule and confirm=true, always: the count the first call gave and the user agreed "
                "to. If the rule matches another number by then, nothing is erased."
            ),
        ),
    ] = None,
) -> str:
    """Delete entities from the drawing, by handle or by a rule.

    This removes geometry. The whole call lands as one undo step, so the user
    can restore it with a single Ctrl+Z in AutoCAD — but nothing else brings it
    back once the drawing is saved and closed.

    Confirm what will be deleted with the user before setting confirm=true. If
    you are unsure which entities the handles refer to, inspect them first with
    autocad_get_entity.

    By a rule (a layer, a type, a text, a block name, or some of them
    together: all must fit) it takes two calls. The first erases nothing and
    counts what matches, by type, layer, wording and block. Show that to the
    user. The second, with confirm=true and expected_count set to that number,
    counts again and erases only if it is still the same. A rule that matches
    everything is refused. Left alone and counted apart: objects on locked
    layers, xrefs, viewports, and the other spaces.

    Args:
        handles (Optional[list[str]]): Handles of entities to delete.
        confirm (bool): Must be true to proceed.
        layer, entity_type, text, block_name (Optional[str]): The rule.
        space (str): Where the rule looks: current, model, a sheet's name, all.
        expected_count (Optional[int]): The count the user agreed to.

    Returns:
        str: JSON: {"deleted": int, "handles": [str]}
             With confirm=false: a preview of what would be deleted, and no
             change to the drawing.
             By a rule, first: {"deleted": 0, "would_delete": int,
             "expected_count": int, "space", "by_type", "by_layer", "by_text",
             "by_block", "sample", "left_out", "on_hidden_layers", "next_step"};
             then: {"deleted": int, "by_type", "by_layer", "by_text",
             "by_block", "left_out", "failed"}, counts and no handles.

    Examples:
        - Use when: the user has explicitly asked to delete specific objects.
        - Use when: "delete all the pipe size texts" -> text='DN*', then the
          same with confirm=true and expected_count.
        - Use when: "remove every copy of this arrow block" ->
          block_name='ARROW'; "erase the leaders on that layer" ->
          entity_type='leader', layer='M-TEXT'.
        - Don't use when: you only want to hide things — freeze the layer with
          autocad_set_layer_state instead.
        - Don't use when: the layer itself should go too - autocad_delete_layer.
    """
    rule = EraseRule(layer, entity_type, text, block_name)
    if handles is not None and rule.given():
        raise AutocadError("Give handles or a rule (layer, entity_type, text, block_name), not both. Nothing was erased.")
    if handles and (expected_count is not None or space != "current"):
        raise AutocadError("expected_count and space go with a rule, not with handles. Nothing was erased.")
    if not handles and not rule.given():
        raise AutocadError(
            "Say what to delete: handles, or a rule (layer, entity_type, text, block_name). Nothing was erased."
        )
    if not handles:
        rule.check()
    if not handles and confirm and expected_count is None:
        raise AutocadError(
            "Erasing by a rule needs expected_count: call without confirm first, show the user the counts, and give "
            "back the number they agreed to. Nothing was erased."
        )

    def by_rule(doc: Any) -> dict[str, Any]:
        found = matching(doc, rule, space)
        if not confirm:
            return preview(rule, found)
        check_count(found, int(expected_count or 0))
        if not found.matches:
            return {"deleted": 0, "confirmed": True, "rule": rule.given(), "space": found.space,
                    "note": "Nothing matches the rule, so nothing was erased."}  # fmt: skip
        with undo_mark(doc):
            return erase(rule, found)

    def work() -> dict[str, Any]:
        doc = get_doc()
        require_idle(doc)
        if not handles:
            return by_rule(doc)

        if not confirm:
            preview = []
            for handle in handles:
                entity = resolve_handle(doc, handle)
                preview.append(describe(entity, include_geometry=False))
            return {
                "deleted": 0,
                "would_delete": len(preview),
                "entities": preview,
                "confirmed": False,
                "next_step": (
                    "Nothing was deleted. Show this list to the user, and call "
                    "again with confirm=true once they agree."
                ),
            }

        with undo_mark(doc):
            result = _apply_each(doc, handles, lambda e: e.Delete(), "deleted")
        result["confirmed"] = True
        return result

    return dumps(await run(work))
