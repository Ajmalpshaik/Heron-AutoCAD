"""A 3D model cut and looked at in 2D, for a shop drawing (D-95).

FLATSHOT, SOLPROF and SECTIONPLANE have no Automation call, so the Heron
plug-in does both of these with AutoCAD's own section object and its
"generate 2D section" call:

* ``autocad_flatten_views`` - plan, front and side views of solids as 2D
  linework, hidden lines removed (or, if asked, drawn dashed on their own
  layer), each view a block set out the way a drawing office sets out views
  (FLATSHOT).
* ``autocad_section_plane`` - a section plane through given points, kept in
  the model, and its 2D section (cut outlines, hatch, what is seen beyond) as
  a block on the sheet. A section line may jog (D-152).

Both run in one transaction inside AutoCAD: it all lands or none of it does.
"""

from __future__ import annotations

import re
from typing import Annotated, Any, Literal

from pydantic import Field, StrictInt

from ..core.connection import get_doc, require_idle, run
from ..core.errors import AutocadError
from ..core.registry import dumps, mcp, to_aci, tool_errors, tool_meta
from ._shared import (
    COLOR_OPT,
    COORDS_OPT,
    LAYER_OPT,
    current_ucs,
    in_plugin,
    plugin_created,
)

VIEWS = ("front", "top", "right", "left", "back", "bottom")
View = Literal["front", "top", "plan", "right", "left", "back", "bottom"]
MOST_SOLIDS = 1000
MOST_CORNERS = 50
OLD_FOR_HIDDEN = (
    "Heron in AutoCAD drew the views without hidden lines: the plug-in running is older than this "
    "option and ignored it. Take the views back with autocad_undo_last, update Heron, and flatten again."
)
OLD_FOR_LARGE_CUTS = (
    "This Heron plug-in is older than large_cut_area and ignored it: the section was made, but every cut "
    "face kept the fill AutoCAD gave it. Take the section back with autocad_undo_last, update Heron in "
    "AutoCAD, and cut it again."
)
DEFAULT_LARGE_CUT_PATTERN = "ANSI31"
_PATTERN_NAME = re.compile(r"^[A-Za-z0-9_-]{1,64}$")
OLD_FOR_JOGS = (
    "This Heron plug-in is older than jogged section lines, so it cannot cut along one. Update "
    "Heron in AutoCAD, then cut it again. Nothing was changed."
)


def _point(value: list[float], name: str) -> list[float]:
    if len(value) not in (2, 3):
        raise AutocadError(f"{name} must be [x, y] or [x, y, z].")
    return [float(v) for v in value] + ([0.0] if len(value) == 2 else [])


def _to_world(points: list[list[float]], coords: str) -> list[list[float]]:
    """The caller's points as world points: a UCS is turned through in full 3D."""
    if str(coords).strip().lower() != "ucs":
        return points
    ucs = current_ucs(get_doc())
    return points if ucs.is_world else [list(ucs.to_world(p)) for p in points]


def _created(operation: str, args: dict[str, Any], what: str) -> dict[str, Any]:
    doc = get_doc()
    require_idle(doc)
    return plugin_created(doc, in_plugin(operation, args, what))


@mcp.tool(name="autocad_flatten_views", **tool_meta("Flatten Solids To 2D Views"))
@tool_errors
async def autocad_flatten_views(
    handles: Annotated[
        list[str],
        Field(min_length=1, max_length=MOST_SOLIDS, description="The 3D solids to draw, by handle: one part, or a whole spool or assembly."),
    ],
    insert_at: Annotated[
        list[float],
        Field(description="[x, y] where the front view's lower-left corner goes, in clear space beside the model (autocad_get_extents)."),
    ],
    views: Annotated[
        list[View] | None,
        Field(default=None, description="Which views: 'front', 'top' (plan), 'right', 'left', 'back', 'bottom'. Default front, top and right."),
    ] = None,
    projection: Annotated[
        Literal["third", "first"],
        Field(default="third", description="How the views are set out: 'third' angle puts the plan above the front and the right view on its right; 'first' angle puts them below and on the left."),
    ] = "third",
    gap: Annotated[
        float | None,
        Field(default=None, gt=0, description="Space between the views, in drawing units. Default a quarter of the solids' biggest size."),
    ] = None,
    join: Annotated[
        bool,
        Field(default=False, description="Treat the solids as one, so a part hides the lines of what is behind it. It also loses the line where two flush faces meet."),
    ] = False,
    tangent_edges: Annotated[
        bool,
        Field(default=False, description="Also draw the lines where a curved face runs smoothly into a flat one (SOLPROF keeps them off by default)."),
    ] = False,
    hidden_lines: Annotated[
        bool,
        Field(default=False, description="Also draw the hidden (obscured) lines, dashed, on their own layer inside each view, as FLATSHOT's 'Obscured lines' option. Off by default: visible lines only."),
    ] = False,
    hidden_layer: Annotated[
        str | None,
        Field(default=None, description="Layer for the hidden lines, made with the HIDDEN linetype if missing. Omit for HIDDEN. Only with hidden_lines=true."),
    ] = None,
    name: Annotated[
        str | None,
        Field(default=None, description="Start of the block names, e.g. 'BRACKET' gives BRACKET-FRONT, BRACKET-TOP. Omit for FLATSHOT-1-..."),
    ] = None,
    layer: Annotated[str | None, LAYER_OPT] = None,
    color: Annotated[str | StrictInt | None, COLOR_OPT] = None,
    coords: Annotated[str, COORDS_OPT] = "world",
) -> str:
    """Draw plan, front and side views of 3D solids as 2D linework for a shop drawing (FLATSHOT, SOLPROF).

    Each view is the solids seen square on, hidden lines removed, made as a
    block of lines (front, top, right...) and set out beside each other so
    they line up: third angle by default (plan above the front, right view on
    the right). The model is not touched. Dimension the views with
    autocad_dimension_run; the answer gives each view's box on the sheet.
    With hidden_lines=true the hidden edges are drawn too, inside each view's
    block on their own layer (HIDDEN, dashed), so they can be turned off or
    plotted lighter.

    One undo step.

    Args:
        handles (list[str]): the solids.
        insert_at (list[float]): the front view's lower-left corner.
        views (Optional[list[str]]): which views.
        projection (str): 'third' or 'first'.
        gap (Optional[float]): space between views.
        join (bool): one solid for hiding lines.
        tangent_edges (bool): draw smooth-join lines.
        hidden_lines (bool): also draw hidden lines, dashed.
        hidden_layer (Optional[str]): their layer; default HIDDEN.
        name (Optional[str]): start of the block names.
        layer (Optional[str]): layer for the views, created if missing.
        color (Optional[str|int]): their colour.
        coords (str): 'world' or 'ucs' for insert_at.

    Returns:
        str: JSON: {"created": true, "handle": str (the first view),
             "views": [{"view", "block", "handle", "insert", "box":
             [minx, miny, maxx, maxy], "lines", "hidden_lines"}],
             "no_lines": [view...], "projection", "gap", "laid_flat_from",
             "hidden_layer", "hidden_linetype", "verified"}; the hidden_
             keys only with hidden_lines=true

    Examples:
        - Use when: "flatten this bracket to plan, front and side for the
          shop drawing" — handles=[the solid], insert_at beside the model.
        - Use when: "give me a FLATSHOT of the pipe spool, front and top
          only" — views=['front', 'top'].
        - Use when: "SOLPROF the pump skid, first angle" — projection='first'.
        - Use when: "flatshot the flange with the hidden lines dashed" or
          "show the bore as hidden lines" — hidden_lines=true.
        - Don't use when: the drawing should show a cut through the model -
          autocad_section_plane.
        - Don't use when: you only want to look at the model in 3D -
          autocad_set_3d_view.

    Error Handling:
        - A handle that is not a 3D solid is named, with what it is.
        - A view name that is not one of the six is refused, with the list.
        - No lines for any view is refused with nothing changed.
        - hidden_layer without hidden_lines is refused before AutoCAD is asked.
        - Needs the Heron plug-in built from this change; an older one says
          to update. An older plug-in ignores hidden_lines: the answer then
          warns, and says how to take the views back.
    """
    if not handles:
        raise AutocadError("Give the solids to flatten, by handle.")
    if hidden_layer is not None and not hidden_lines:
        raise AutocadError("hidden_layer is the layer for hidden lines: give hidden_lines=true with it, or leave it out.")
    chosen = [("top" if v == "plan" else v) for v in (views or ["front", "top", "right"])]
    if len(set(chosen)) != len(chosen):
        raise AutocadError("A view is asked for twice.")
    at = _point(insert_at, "insert_at")

    def work() -> dict[str, Any]:
        where = _to_world([at], coords)[0]
        args = {
            "handles": list(handles),
            "views": chosen,
            "insert_at": where,
            "projection": projection,
            "gap": None if gap is None else float(gap),
            "join": join,
            "tangent_edges": tangent_edges,
            # Sent only when asked, so a view without hidden lines asks exactly what it asked before.
            "hidden_lines": True if hidden_lines else None,
            "hidden_layer": hidden_layer.strip() if hidden_lines and hidden_layer and hidden_layer.strip() else None,
            "name": name.strip() if name else None,
            "layer": layer,
            "color": to_aci(color),
        }
        return _created("flat_views", args, "Flattening solids to 2D views")

    result = await run(work)
    if hidden_lines and "hidden_layer" not in result:
        result["warning"] = OLD_FOR_HIDDEN
    return dumps(result)


@mcp.tool(name="autocad_section_plane", **tool_meta("Cut A Section Through The Model"))
@tool_errors
async def autocad_section_plane(
    points: Annotated[
        list[list[float]],
        Field(
            min_length=2,
            max_length=MOST_CORNERS,
            description=(
                "Two points: a vertical cut along the line between them, as a section line on a "
                "plan. Three points: the plane through all three (three points at one level make a "
                "plan cut at that level). With jogged=true: the corners of a section line in plan "
                "(three or more), each leg a vertical cut."
            ),
        ),
    ],
    insert_at: Annotated[
        list[float],
        Field(description="[x, y] where the 2D section's lower-left corner goes, in clear space (autocad_get_extents)."),
    ],
    look_towards: Annotated[
        list[float] | None,
        Field(
            default=None,
            description=(
                "A point on the side the section looks at. Default: to the left of the line from "
                "the first point to the second (walk along it, look left); a level cut looks down."
            ),
        ),
    ] = None,
    handles: Annotated[
        list[str] | None,
        Field(default=None, max_length=MOST_SOLIDS, description="The solids to cut. Omit for every 3D solid in model space (at most 1000)."),
    ] = None,
    jogged: Annotated[
        bool,
        Field(
            default=False,
            description=(
                "The points are the corners of a section line with jogs, as SECTIONPLANE's 'Draw section': "
                "each leg is a vertical cut, laid out beside the last at true size; a leg along the view "
                "(the jog itself) is not drawn."
            ),
        ),
    ] = False,
    hatch: Annotated[bool, Field(default=True, description="Hatch the cut faces.")] = True,
    large_cut_area: Annotated[
        float | None,
        Field(
            default=None,
            gt=0,
            description=(
                "Give a cut face bigger than this a pattern instead of AutoCAD's fill, so a big face does not "
                "print as a black slab. Drawing units squared: 300000 is 0.3 m² in a millimetre drawing. "
                "Smaller faces keep AutoCAD's fill. Omit to leave every face as AutoCAD fills it."
            ),
        ),
    ] = None,
    large_cut_scale: Annotated[
        float | None,
        Field(
            default=None,
            gt=0,
            description=(
                "The pattern's scale for those faces; needed with large_cut_area, never guessed. "
                "10 in a millimetre drawing puts ANSI31's lines about 32 mm apart."
            ),
        ),
    ] = None,
    large_cut_pattern: Annotated[
        str | None,
        Field(default=None, description="The pattern for those faces, from AutoCAD's own list. Default ANSI31 (45° lines)."),
    ] = None,
    background: Annotated[bool, Field(default=True, description="Also draw what is seen beyond the cut, hidden lines removed.")] = True,
    keep_plane: Annotated[bool, Field(default=True, description="Keep the section plane in the model, as SECTIONPLANE leaves it, so the cut can be seen and moved.")] = True,
    name: Annotated[str | None, Field(default=None, description="Name for the section's block (and the plane). Omit for SECTION-1, -2...")] = None,
    plane_layer: Annotated[str | None, Field(default=None, description="Layer for the section plane, created if missing. Omit for the current layer.")] = None,
    layer: Annotated[str | None, LAYER_OPT] = None,
    color: Annotated[str | StrictInt | None, COLOR_OPT] = None,
    coords: Annotated[str, COORDS_OPT] = "world",
) -> str:
    """Cut a section through a 3D model and draw the 2D section as a block (SECTIONPLANE, Generate Section).

    A section plane is put through the points and kept in the model; the 2D
    section of the solids it cuts (their cut outlines, hatched, and what is
    seen beyond, hidden lines removed) is made as one block, laid flat on the
    sheet at insert_at, the way AutoCAD's Generate Section / Elevation makes a
    2D section. Right on the section is along the line from the first point to
    the second; up is up.

    With jogged=true the points are the corners of a section line in plan
    (an offset section stepping round a riser or a plant item). Each leg cuts
    straight down; on the 2D section each leg sits beside the one before at
    true size, in the order walked, and a jog (a leg running the way the
    section looks) is not drawn and takes no width - so parallel legs read as
    one straight section, as a drawing office draws it. Where one solid runs on
    round a corner, no line is drawn there; left_out_on_jogs counts those.

    One undo step.

    Args:
        points (list[list[float]]): two points (a vertical cut), three (a plane),
            or with jogged=true the section line's corners.
        insert_at (list[float]): the section's lower-left corner on the sheet.
        look_towards (Optional[list[float]]): a point on the side to look at.
        jogged (bool): the points are a jogged section line's corners.
        handles (Optional[list[str]]): the solids to cut; omit for all.
        hatch (bool): hatch the cut faces.
        large_cut_area (Optional[float]): a cut face bigger than this gets a
            pattern; omit to keep AutoCAD's fill on every face.
        large_cut_scale (Optional[float]): that pattern's scale.
        large_cut_pattern (Optional[str]): that pattern; default ANSI31.
        background (bool): draw what is beyond the cut.
        keep_plane (bool): keep the section plane.
        name (Optional[str]): the block's name.
        plane_layer (Optional[str]): the plane's layer.
        layer (Optional[str]): layer for the section block, created if missing.
        color (Optional[str|int]): its colour.
        coords (str): 'world' or 'ucs' for the points.

    Returns:
        str: JSON: {"created": true, "handle": str, "block": str,
             "section_plane": str, "solids": int, "cut": int, "lines": int,
             "size": [w, h], "looking": [x, y, z], "right", "up",
             "laid_flat_from", "legs", "jogs", "left_out_on_jogs",
             "large_cut_patterned", "large_cut_unmeasured", "verified"}; legs,
             jogs and left_out_on_jogs only when jogged; large_cut_patterned
             (how many faces got the pattern) only with large_cut_area

    Examples:
        - Use when: "cut a section A-A through the plant room along this
          line and put it on the right" — two points, insert_at.
        - Use when: "section through the riser looking north" — two points
          on an east-west line, look_towards a point to the north.
        - Use when: "a plan cut of the services at 2.7 m" — three points at
          z=2700.
        - Use when: "section B-B with a jog round the riser" or "offset
          section through the AHU and the pump" — jogged=true, the section
          line's corners in plan.
        - Use when: "the coil's cut face prints solid black" — cut again with
          large_cut_area (e.g. 300000 in mm) and large_cut_scale (e.g. 10).
        - Don't use when: you want views of a part from outside, not a cut -
          autocad_flatten_views.
        - Don't use when: the solid itself should be cut in two -
          autocad_slice_solid.

    Error Handling:
        - Points that make no line or no plane are refused, with why.
        - More than three points without jogged=true, or fewer than three
          with it, are refused before AutoCAD is asked. A jogged line that
          walks back across the view (it would draw over itself) is refused:
          make it two sections.
        - A plane that cuts and sees none of the solids is refused with
          nothing changed.
        - A handle that is not a 3D solid is named, with what it is.
        - large_cut_area without large_cut_scale, either without the area,
          an area with hatch=false, or a pattern name with spaces or symbols
          is refused before AutoCAD is asked. A pattern AutoCAD does not have
          is refused by the plug-in, with nothing changed.
        - A plug-in older than large_cut_area ignores it; "warning" says so.
    """
    pattern = _large_cut_pattern(large_cut_area, large_cut_scale, large_cut_pattern, hatch)
    if jogged and len(points) < 3:
        raise AutocadError(
            "A jogged section line needs at least three corners (two legs). Two points make a straight "
            "cut: leave jogged off."
        )
    if not jogged and len(points) not in (2, 3):
        raise AutocadError(
            "A section plane takes two points (a vertical cut along the line between them) or three "
            f"(the plane through them), not {len(points)}. For a section line with jogs, give its "
            "corners with jogged=true."
        )
    cut_points = [_point(p, f"points[{i}]") for i, p in enumerate(points)]
    at = _point(insert_at, "insert_at")
    towards = _point(look_towards, "look_towards") if look_towards is not None else None

    def work() -> dict[str, Any]:
        world = _to_world(cut_points + [at] + ([towards] if towards else []), coords)
        line = world[: len(cut_points)]
        args = {
            # A jogged line goes as section_line, so an older plug-in finds no points and refuses
            # it, rather than cutting a plane through the first three corners.
            "points": None if jogged else line,
            "section_line": line if jogged else None,
            "insert_at": world[len(cut_points)],
            "look_towards": world[len(cut_points) + 1] if towards else None,
            "handles": list(handles) if handles else None,
            "hatch": hatch,
            "large_cut_area": float(large_cut_area) if pattern else None,
            "large_cut_scale": float(large_cut_scale) if pattern and large_cut_scale is not None else None,
            "large_cut_pattern": pattern,
            "background": background,
            "keep_plane": keep_plane,
            "name": name.strip() if name else None,
            "plane_layer": plane_layer,
            "layer": layer,
            "color": to_aci(color),
        }
        try:
            return _created("section_plane", args, "Cutting a section")
        except AutocadError as exc:
            # An older plug-in reads only "points", finds none, and says it needs two or three.
            if jogged and "needs two points" in str(exc):
                raise AutocadError(OLD_FOR_JOGS) from exc
            raise

    result = await run(work)
    if pattern and "large_cut_patterned" not in result:
        result["warning"] = OLD_FOR_LARGE_CUTS
    return dumps(result)


def _large_cut_pattern(area: float | None, scale: float | None, pattern: str | None, hatch: bool) -> str | None:
    """The pattern for large cut faces, upper case, or None when the setting is off (#298, D-160)."""
    if area is None:
        if scale is not None or pattern is not None:
            raise AutocadError(
                "large_cut_scale and large_cut_pattern work only with large_cut_area: the area above which "
                "a cut face gets the pattern. Nothing was changed."
            )
        return None
    if not hatch:
        raise AutocadError(
            "large_cut_area patterns the hatch on large cut faces, and hatch=false draws no hatch. Leave hatch "
            "on, or leave large_cut_area out. Nothing was changed."
        )
    if scale is None:
        raise AutocadError(
            "Give large_cut_scale with large_cut_area: the pattern's scale is not guessed (10 in a millimetre "
            "drawing puts ANSI31's lines about 32 mm apart). Nothing was changed."
        )
    name = (pattern or DEFAULT_LARGE_CUT_PATTERN).strip()
    if not _PATTERN_NAME.match(name):
        raise AutocadError(
            f"'{name}' is not a hatch pattern name: give one from AutoCAD's own list, such as ANSI31 or ANSI37. "
            "Nothing was changed."
        )
    return name.upper()
