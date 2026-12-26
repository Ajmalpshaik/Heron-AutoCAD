"""Tools that read the drawing: list, inspect, search, measure, summarise.

These are the tools an agent reaches for before changing anything, so they all
return entity handles — the identity the modify and delete tools accept.
"""

from __future__ import annotations

import math
import re
from collections import Counter
from collections.abc import Callable, Iterable
from typing import Annotated, Any, Literal

from pydantic import Field, StrictInt

from ..acad.answer_size import ENVELOPE, MOST_CHARS, Room, cut_to_fit
from ..acad.entities import (
    ROW_COLUMNS,
    bounding_box,
    describe,
    real_block_name,
    resolve_handle,
    short_point,
    short_row,
    short_text,
    short_type,
    short_type_name,
)
from ..acad.selection import (
    ENTITY_TYPE_ALIASES,
    OneClass,
    block_pattern,
    class_asked_for,
    discard_selection_set,
    dxf_type_for,
    filter_pairs,
    iter_selection,
    known_type,
    select_filtered,
    unmapped_class,
    wildcard_match,
)
from ..acad.text import seen, unformat
from ..acad.units import unit_name
from ..core.connection import get_doc, run
from ..core.errors import AutocadError, raise_if_busy
from ..core.registry import dumps, mcp, to_aci, tool_errors, tool_meta
from ..core.variants import point_to_list
from ._placed_blocks import plugin_placed_blocks
from ._shared import faster_read, layer_pattern
from ._text_places import BLOCK_ROWS_ROOM, KINDS, OtherPlaces, inside_blocks
from .takeoff import plugin_lengths
from .text_tools import plugin_texts

# Listing every entity in a large drawing would swamp the agent's context, so
# results are paginated and this is the ceiling on one page.
MAX_PAGE = 500
# The characters one more handle takes in autocad_get_selection's answer.
HANDLE_ROOM = 30


def entity_summary(
    total: int, classes: Iterable[tuple[str, int]], layers: Iterable[tuple[str, int]]
) -> dict[str, Any]:
    """The summary_only answer, from class and layer counts in the order first met.

    Pure, and the only place that answer is made: COM counts the objects one
    by one, the plug-in counts them in one go (D-114), and both hand their
    counts here, so the two give the same answer, key order and all.
    """
    by_type: Counter[str] = Counter()
    for name, count in classes:
        by_type[short_type_name(str(name))] += int(count)
    by_layer: Counter[str] = Counter()
    for name, count in layers:
        by_layer[str(name)] += int(count)
    return {
        "total_matching": int(total),
        "by_type": dict(by_type.most_common()),
        "by_layer": dict(by_layer.most_common()),
    }


def box_around(boxes: Iterable[dict[str, list[float]] | None]) -> tuple[list[float], list[float]] | None:
    """The box round every box given (None ones skipped), or None when none was given. Pure."""
    lo = [math.inf, math.inf, math.inf]
    hi = [-math.inf, -math.inf, -math.inf]
    measured = False
    for box in boxes:
        if not box:
            continue
        measured = True
        for axis in range(3):
            lo[axis] = min(lo[axis], float(box["min"][axis]))
            hi[axis] = max(hi[axis], float(box["max"][axis]))
    return (lo, hi) if measured else None


def extents_answer(lo: list[float], hi: list[float], units: str, count: int, layer: str | None) -> dict[str, Any]:
    """The autocad_get_extents answer. Pure: the same whoever measured the box."""
    return {
        "min": [round(v, 6) for v in lo],
        "max": [round(v, 6) for v in hi],
        "width": round(hi[0] - lo[0], 6),
        "height": round(hi[1] - lo[1], 6),
        "center": [round((lo[0] + hi[0]) / 2, 6), round((lo[1] + hi[1]) / 2, 6)],
        "units": units,
        "entity_count": count,
        "scope": f"layer '{layer}'" if layer else "whole drawing",
    }


def _shown_in(rows: int, offset: int, total: int, short: str) -> str:
    """Why a page is shorter than asked for, and how to go on (#304, #311)."""
    return (
        f"Only {rows} given, so the chat can read the answer; {total} match. Go on with offset={offset + rows}, "
        f"or ask for {short}."
    )


# EXTMIN/EXTMAX are bigger than the drawing when an edge is this share of its size further out.
STORED_SHARE = 0.001


def _stored_extents(doc: Any) -> tuple[list[float], list[float]] | None:
    """EXTMIN and EXTMAX, or None when they hold no box (AutoCAD keeps 1E+20 for an empty one)."""
    lo, hi = point_to_list(doc.GetVariable("EXTMIN")), point_to_list(doc.GetVariable("EXTMAX"))
    if len(lo) != 3 or len(hi) != 3 or any(a > b for a, b in zip(lo, hi, strict=True)):
        return None
    return lo, hi


def _stored_note(doc: Any, lo: list[float], hi: list[float]) -> str | None:
    """A word on AutoCAD's own stored extents when they are not the box measured, else None."""
    try:
        # On a sheet EXTMIN is that sheet's: nothing to compare with.
        stored = _stored_extents(doc) if int(doc.GetVariable("TILEMODE")) == 1 else None
    except BaseException as exc:  # noqa: BLE001 - only a note is lost
        raise_if_busy(exc)
        return None
    if stored is None:
        return None
    slack = max(b - a for a, b in zip(lo, hi, strict=True)) * STORED_SHARE + 1e-6
    size = f"{[round(v, 3) for v in stored[0]]} to {[round(v, 3) for v in stored[1]]}"
    if any(old < new - slack for old, new in zip(stored[0], lo, strict=True)) or any(
        old > new + slack for old, new in zip(stored[1], hi, strict=True)
    ):
        return (
            f"AutoCAD's own stored extents (EXTMIN/EXTMAX) are bigger, {size}: they can still reach where "
            "something was, and shrink only on ZOOM Extents. The box here is measured from the objects in the drawing now."
        )
    if any(new < old - slack for old, new in zip(stored[0], lo, strict=True)) or any(
        new > old + slack for old, new in zip(stored[1], hi, strict=True)
    ):
        return (
            f"AutoCAD's own stored extents (EXTMIN/EXTMAX) are smaller, {size}: they leave out what is on a frozen "
            "layer, for one. The box here is measured from every object in model space."
        )
    return None


STORED_ONLY = (
    "This is AutoCAD's stored box (EXTMIN/EXTMAX), not measured from the objects: after something far away is "
    "erased or moved it can stay too big until ZOOM Extents. Heron's plug-in 1.9.0 or newer, connected, measures "
    "the objects themselves; or give a layer, whose objects are always measured."
)


def _plugin_box(measured: dict[str, Any]) -> tuple[list[float], list[float]] | None:
    """The box of the plug-in's entity_extents, rounded as bounding_box rounds COM's corners; None without one."""
    box = {"min": point_to_list(measured.get("min") or []), "max": point_to_list(measured.get("max") or [])}
    return box_around([box]) if len(box["min"]) == 3 and len(box["max"]) == 3 else None


NOTHING_ATTACHED = (
    "Nothing is attached to this leader now. AutoCAD does not say whether something was before, so this is not "
    "proof that its text was erased; and a text near it is not proof that it belongs to it."
)


def _filter_args(pairs: list[tuple[int, Any]]) -> dict[str, Any]:
    """The selection filter as the plug-in takes it: [[code, value], ...] (D-114)."""
    return {"filter": [[code, value] for code, value in pairs]}


def _layer_empty(layer: str) -> AutocadError:
    return AutocadError(
        f"Layer '{layer}' has no geometry, so it has no extents. "
        "Check the layer name with autocad_list_layers."
    )


def _of_one_class(counted: dict[str, Any], wanted: str | None) -> dict[str, Any] | None:
    """The plug-in's count when it is of the class asked for alone; None: count over COM (#363).

    The plug-in's filter takes 2D and 3D polylines together and gives the
    layers of all of them, so a mixed count cannot be taken apart here.
    """
    if wanted is None:
        return counted
    total = int(counted.get("total", 0))
    of_it = sum(int(count) for name, count in counted.get("by_class", []) if name == wanted)
    named = [str(name) for name, _ in counted.get("by_class", [])]
    if not of_it and sum(int(n) for _, n in counted.get("by_class", [])) == total and not any(
        not name or "Proxy" in name or "Zombie" in name for name in named
    ):
        return {"total": 0}  # every object said its class, and none is of this one
    return counted if of_it == total else None


# short_type names of the curves autocad_total_length can measure.
_MEASURED_CURVES = {"line", "polyline", "polyline2d", "polyline3d", "arc", "circle", "ellipse", "spline"}


ONLY_ON_SHEETS = (
    "The layer has nothing in model space: this is the box of its objects on the sheets, in the sheets' own "
    "coordinates, all sheets together."
)


def _measure_layer(doc: Any, layer: str, model_only: bool) -> tuple[int, tuple[list[float], list[float]] | None]:
    """(how many objects the layer has in model space, or in every space, their box): by the plug-in, else over COM (D-114)."""
    on = layer_pattern(doc, layer)
    space = "Model" if model_only else None
    measured = faster_read("entity_extents", _filter_args(filter_pairs(None, on, None, None, space)))
    if measured is not None:
        return int(measured.get("total", 0)), _plugin_box(measured)
    sel = select_filtered(doc, None, on, None, None, space=space)
    try:
        count = int(sel.Count)
        return count, box_around(bounding_box(entity) for entity in iter_selection(sel)) if count else None
    finally:
        discard_selection_set(doc)


def _drawing_unmeasured(count: int) -> AutocadError:
    return AutocadError(
        f"Model space has {count} object(s), but none with extents (rays and construction lines run for "
        "ever), so the drawing has no extents."
    )


def _layer_unmeasured(layer: str, count: int) -> AutocadError:
    return AutocadError(
        f"Layer '{layer}' has {count} object(s), but none with extents (rays and construction "
        "lines run for ever), so it has no extents."
    )


@mcp.tool(
    name="autocad_list_entities",
    **tool_meta("List Drawing Entities", read_only=True, idempotent=True),
)
@tool_errors
async def autocad_list_entities(
    entity_type: Annotated[
        str | None,
        Field(
            default=None,
            description=(
                "Filter by type: line, circle, arc, polyline, text, mtext, "
                "block, dimension, hatch, ellipse, spline, point, leader, "
                "mleader, viewport, table, image, region, 3dsolid (a 3D "
                "solid; 'solid' is the flat 2D one). Any type name an answer "
                "gives works here too, a class such as 'AecDbDuct' (AutoCAD "
                "MEP, Architecture) included: write it exactly so. Every object "
                "is then asked for its class, which is slower. Omit for all "
                "types."
            ),
        ),
    ] = None,
    layer: Annotated[
        str | None,
        Field(
            default=None,
            description=(
                "Filter by layer name. AutoCAD wildcards work: 'A-*' matches "
                "every layer starting with A-. Omit for all layers."
            ),
        ),
    ] = None,
    block_name: Annotated[
        str | None,
        Field(
            default=None,
            description=(
                "Filter block references by block name, e.g. 'DOOR-SINGLE'; "
                "'DOOR*' works. A dynamic block's changed copies are found "
                "by the block's own name. Implies entity_type='block'."
            ),
        ),
    ] = None,
    color: Annotated[
        str | StrictInt | None,
        Field(
            default=None,
            description="Filter by colour name or AutoCAD Color Index number.",
        ),
    ] = None,
    summary_only: Annotated[
        bool,
        Field(
            default=False,
            description=(
                "Return only counts grouped by type and by layer, with no "
                "per-entity detail. Use this first on an unfamiliar drawing — "
                "it is one small response instead of thousands of entities."
            ),
        ),
    ] = False,
    include_geometry: Annotated[
        bool,
        Field(
            default=True,
            description=(
                "Include coordinates, radii, lengths and text content. Turn "
                "off for a compact handle/type/layer listing."
            ),
        ),
    ] = True,
    limit: Annotated[
        int,
        Field(default=50, description="Maximum entities to return.", ge=1, le=MAX_PAGE),
    ] = 50,
    offset: Annotated[
        int,
        Field(default=0, description="Entities to skip, for paging.", ge=0),
    ] = 0,
    compact: Annotated[
        bool,
        Field(
            description=(
                "One short line per entity in 'rows' (handle | type | layer | "
                "main points) instead of 'entities'. Use it for a long list: "
                "about five times as many fit in one answer."
            ),
        ),
    ] = False,
) -> str:
    """List entities in the active drawing, filtered by type, layer or colour.

    Filtering happens inside AutoCAD rather than in Python, so this stays fast
    on drawings with tens of thousands of entities.

    On an unfamiliar drawing, call it once with summary_only=true to learn what
    is there, then again with filters to get the entities you actually need.
    The summary is counted by Heron's plug-in inside AutoCAD in one go; with an
    older plug-in it is counted over COM, slower, with the same answer.

    An answer is never longer than the chat can read: when the entities asked
    for do not fit, the page ends early, "has_more" is true, "next_offset" says
    where to go on and "size_note" says so. compact=true fits many more.

    Args:
        entity_type (Optional[str]): Type filter, e.g. "circle".
        layer (Optional[str]): Layer filter, wildcards allowed.
        block_name (Optional[str]): Block-name filter for block references.
        color (Optional[str | int]): Colour name or ACI number filter.
        summary_only (bool): Return counts only, no per-entity detail.
        include_geometry (bool): Include geometric and text properties.
        limit (int): Page size, 1-500.
        offset (int): Entities to skip, for paging.
        compact (bool): One short line per entity, in "rows".

    Returns:
        str: JSON. With summary_only=false:
        {
          "total_matching": int,      # matches before paging
          "count": int,               # entities in this response
          "offset": int,
          "has_more": bool,
          "next_offset": int | null,
          "filters": {...},           # what was actually applied
          "entities": [
            {"handle": str, "type": str, "layer": str, "color": int, ...}
          ]                           # extra keys depend on the entity type
        }
        A block has "block_name", its real name, and "stored_name" (*U12) when
        it is a changed copy of a dynamic block. A leader has "arrow_point",
        "vertices" and "attached_text": {"handle", "type", "text"}, or null when
        nothing is attached now (null does not say whether something was).
        A mleader has "arrow_points", "leader_lines" and its "text".
        An entity too long by itself has "cut": {"vertices": {"shown", "of"}}.

        With compact=true, "columns" and "rows" in place of "entities":
          "rows": ["1A4 | line | A-WALL | 0,0 > 3000,0", ...]

        With summary_only=true:
        {
          "total_matching": int,
          "by_type": {"line": int, "circle": int, ...},
          "by_layer": {"0": int, "A-WALL": int, ...}
        }

    Examples:
        - Use when: "what's in this drawing?" -> summary_only=true.
        - Use when: "list every circle on layer HOLES" ->
          entity_type="circle", layer="HOLES".
        - Use when: "give me the handles of all 400 pipes on this layer" ->
          layer=..., compact=true, limit=500.
        - Use when: "which leaders have lost their text?" ->
          entity_type="leader", compact=true: rows ending "no text attached".
          That is not proof the text was erased; check with the modeller
          before deleting any.
        - Don't use when: you already have a handle (use autocad_get_entity).
    """
    aci = to_aci(color)
    odd_class = unmapped_class(entity_type)  # no filter knows it: every object is asked for its class (#388)
    if entity_type and not odd_class and not known_type(entity_type):
        raise AutocadError(
            f"'{entity_type}' is not a type this server recognises. Use one "
            "of: " + ", ".join(sorted(ENTITY_TYPE_ALIASES)) + ", or a class name exactly as an answer gives it ('AecDbDuct')."
        )
    resolved_type = entity_type or ("block" if block_name else None)
    filter_type = None if odd_class else resolved_type
    silent = 0  # objects that would not say their class, when a class name is asked for

    def noted(answer: dict[str, Any]) -> dict[str, Any]:
        """A class name that found nothing may be misspelt: said, never only counted as none."""
        notes = []
        if odd_class and not answer["total_matching"]:
            notes.append(
                f"No object found is of the class '{odd_class}'. A class name must be written exactly as an answer gives "
                "it; summary_only=true without entity_type lists the ones in the drawing."
            )
        if silent:
            notes.append(f"{silent} object(s) would not say what they are, so they are not in this answer.")
        return {**answer, "type_note": " ".join(notes)} if notes else answer

    def by_name() -> bool:
        """Block references asked for by name: only their real name tells (#301)."""
        return bool(block_name) and dxf_type_for(resolved_type or "block") == "INSERT"

    def page(total: int, item: Callable[[int], Any]) -> dict[str, Any]:
        """The entities from offset on, as many as were asked for and fit (#311)."""
        entities: list[Any] = []
        room = Room()
        full = False
        for i in range(offset, min(offset + limit, total)):
            info = describe(item(i), include_geometry=include_geometry)
            row = short_row(info, include_geometry) if compact else info
            if not room.take(row):
                full = True
                if not entities and not compact:  # one object too long on its own: its main parts, and what was cut
                    entities.append(cut_to_fit(info))
                break
            entities.append(row)
        end = offset + len(entities)
        answer: dict[str, Any] = {
            "total_matching": total,
            "count": len(entities),
            "offset": offset,
            "has_more": end < total,
            "next_offset": end if end < total else None,
            "filters": {
                "entity_type": resolved_type,
                "layer": layer,
                "block_name": block_name,
                "color": aci,
            },
        }
        if full and end < min(offset + limit, total):
            short = "less with include_geometry=false" if compact else "compact=true"
            answer["size_note"] = _shown_in(len(entities), offset, total, short)
        if compact:
            answer["columns"] = f"{ROW_COLUMNS} | main points" if include_geometry else ROW_COLUMNS
            answer["rows"] = entities
        else:
            answer["entities"] = entities
        return answer

    def work() -> dict[str, Any]:
        nonlocal silent
        doc = get_doc()
        on = layer_pattern(doc, layer) if layer else None
        named = block_pattern(doc, block_name) if block_name else None
        if named and by_name():
            # The plug-in gives every block's real name in one go; COM, a few
            # round trips each, only for an older one.
            placed = plugin_placed_blocks(named, on, aci)
            if placed is not None:
                if summary_only:
                    classes = [("AcDbBlockReference", len(placed))] if placed else []
                    return cut_to_fit(entity_summary(len(placed), classes, [(b.layer, 1) for b in placed]))
                return page(len(placed), lambda i: resolve_handle(doc, placed[i].handle))
        elif summary_only or odd_class:
            # Every object in the drawing is looked at: the plug-in counts them
            # in one go; COM, three round trips each, only for an older one.
            counted = faster_read("count_entities", _filter_args(filter_pairs(filter_type, on, named, aci)))
            if counted is not None:
                counted = _of_one_class(counted, odd_class or class_asked_for(resolved_type))
            if odd_class and counted is not None and not counted["total"] and not summary_only:
                return page(0, lambda i: None)
            if counted is not None and summary_only:
                return cut_to_fit(
                    entity_summary(counted.get("total", 0), counted.get("by_class", []), counted.get("by_layer", []))
                )

        sel = select_filtered(doc, filter_type, on, named, aci)
        try:
            if odd_class:
                sel = OneClass(sel, odd_class, keep_silent=False)
                silent = sel.silent
            total = int(sel.Count)
            if not summary_only:
                return page(total, sel.Item)

            by_class: Counter[str] = Counter()
            layers: Counter[str] = Counter()
            for entity in iter_selection(sel):
                try:
                    by_class[str(entity.ObjectName)] += 1
                except BaseException as exc:  # noqa: BLE001
                    raise_if_busy(exc)
                    by_class[""] += 1
                try:
                    layers[str(entity.Layer)] += 1
                except BaseException as exc:  # noqa: BLE001
                    raise_if_busy(exc)
                    layers["<unknown>"] += 1
            return cut_to_fit(entity_summary(total, by_class.items(), layers.items()))
        finally:
            discard_selection_set(doc)

    return dumps(noted(await run(work)))


@mcp.tool(
    name="autocad_get_entity",
    **tool_meta("Inspect Entity", read_only=True, idempotent=True),
)
@tool_errors
async def autocad_get_entity(
    handle: Annotated[
        str,
        Field(
            description=(
                "The entity's handle, e.g. '1A4'. Handles come from "
                "autocad_list_entities, autocad_get_selection, or the tool "
                "that created the entity."
            ),
            min_length=1,
        ),
    ],
) -> str:
    """Read every available property of one entity, including its extents.

    Args:
        handle (str): The entity handle.

    Returns:
        str: JSON with the common properties (handle, type, layer, color,
             linetype), the type-specific geometry (for a circle: center,
             radius, area; for text: text, height, rotation_degrees; for a
             block: block_name, insertion_point, scale, attributes; for a
             leader: arrow_point, vertices and attached_text, the handle and
             words of the text it is attached to, or null when nothing is
             attached now; for a mleader: arrow_points, leader_lines and
             text), plus:
        {
          "bounding_box": {"min": [x,y,z], "max": [x,y,z]},
          "size": {"width": float, "height": float}
        }
        One with thousands of vertices is cut to what the chat can read, and
        "cut" says so: {"vertices": {"shown": int, "of": int}}.

    Examples:
        - Use when: you have a handle and need its exact coordinates.
        - Use when: "which text does this leader point from?"
        - Don't use when: you want many entities (use autocad_list_entities).
    """

    def work() -> dict[str, Any]:
        doc = get_doc()
        entity = resolve_handle(doc, handle)
        info = describe(entity, include_geometry=True)
        box = bounding_box(entity)
        if box:
            info["bounding_box"] = box
            info["size"] = {
                "width": round(box["max"][0] - box["min"][0], 6),
                "height": round(box["max"][1] - box["min"][1], 6),
            }
        if info["type"] == "leader" and info["attached_text"] is None and "attached_text_unread" not in info:
            info["attached_text_note"] = NOTHING_ATTACHED
        return cut_to_fit(info)

    return dumps(await run(work))


@mcp.tool(
    name="autocad_get_selection",
    **tool_meta("Get User's Selection", read_only=True, idempotent=True),
)
@tool_errors
async def autocad_get_selection(
    include_geometry: Annotated[
        bool,
        Field(default=True, description="Include coordinates and dimensions."),
    ] = True,
    limit: Annotated[
        int,
        Field(default=100, description="Maximum entities to return.", ge=1, le=MAX_PAGE),
    ] = 100,
) -> str:
    """Read whatever the user currently has selected in AutoCAD.

    This is how a request like "move what I've selected" or "what did I just
    pick?" gets grounded: the user selects in AutoCAD, then this returns the
    handles to act on.

    The selection must be made BEFORE any command runs — AutoCAD clears it once
    a command starts. If it comes back empty, ask the user to select the
    objects and try again.

    Args:
        include_geometry (bool): Include geometric properties.
        limit (int): Maximum entities to return.

    Returns:
        str: JSON: {"count": int, "truncated": bool, "handles": [str],
             "entities": [{...}]}
             A count of 0 means nothing is selected. When the entities do
             not all fit in one answer, "entities" stops early and
             "size_note" says so; "handles" still has every one up to limit.

    Examples:
        - Use when: "change the colour of what I've selected".
        - Don't use when: you can identify the entities by filter instead
          (use autocad_list_entities).
    """

    def work() -> dict[str, Any]:
        doc = get_doc()
        sel = doc.PickfirstSelectionSet
        total = int(sel.Count)
        if total == 0:
            return {
                "count": 0,
                "truncated": False,
                "handles": [],
                "entities": [],
                "hint": (
                    "Nothing is selected in AutoCAD. Ask the user to select the "
                    "objects first, then call this again. Note that AutoCAD "
                    "clears the selection whenever a command runs."
                ),
            }
        entities: list[dict[str, Any]] = []
        handles: list[str] = []
        # Every handle fits, whatever is left out: they are what the chat acts on.
        most = MOST_CHARS - ENVELOPE - HANDLE_ROOM * min(total, limit)
        room = Room(most)
        full = False
        for i in range(min(total, limit)):
            entity = sel.Item(i)
            if full:
                handles.append(str(entity.Handle))
                continue
            info = describe(entity, include_geometry=include_geometry)
            handles.append(info["handle"])
            if room.take(info):
                entities.append(info)
                continue
            full = True
            if not entities:  # one object too long on its own
                entities.append(cut_to_fit(info, most))
        answer = {
            "count": total,
            "truncated": total > len(entities),
            "handles": handles,
            "entities": entities,
        }
        if full and len(entities) < len(handles):
            answer["size_note"] = (
                f"Only the first {len(entities)} are described, so the chat can read the answer; 'handles' has "
                f"{len(handles)}. Use include_geometry=false, or autocad_get_entity on one handle."
            )
        return answer

    return dumps(await run(work))


def _text_test(query: str, match: str) -> Callable[[str], bool]:
    """Whether a text is one asked for, by autocad_find_text's 'match' (#304).

    In the text as stored, without its formatting codes, or as it is seen: %%c50 is Ø50 (#409).
    """
    if match == "wildcard":
        wanted = query.strip()
        # With "~" (all but these) one more reading would let in what is to be left out.
        shown = not any(part.lstrip().startswith("~") for part in wanted.split(","))
        return lambda value: (
            wildcard_match(wanted, unformat(value)) or wildcard_match(wanted, value) or (shown and wildcard_match(wanted, seen(value)))
        )
    if match == "regex":
        try:
            pattern = re.compile(query, re.IGNORECASE)
        except re.error as exc:
            raise AutocadError(f"'{query}' is not a regular expression that can be read: {exc}.") from exc
        return lambda value: bool(pattern.search(unformat(value)) or pattern.search(seen(value)))
    needle = query.strip().lower()

    def contains(value: str) -> bool:
        """Codes and line breaks can split a word."""
        return (
            needle in value.lower()
            or needle in " ".join(unformat(value).split()).lower()
            or needle in " ".join(seen(value).split()).lower()
        )

    return contains


def _match_row(info: dict[str, Any]) -> str:
    """A text match as one line; an attribute's says its tag and its block."""
    row = f"{info['handle']} | {info['type']} | {info['layer']} | {short_point(info['position'])} | {short_text(info['text'])}"
    if info["source"] == "attribute":
        row += f" ({info['attribute_tag']} of {info['block_name']})"
    elif "cell" in info:
        row += f" (cell {info['cell']})"
    return row


def _name_of(ref: Any) -> str:
    """The real name of a block that text was found in; COM is asked only for a changed dynamic copy (*U12).

    The plug-in's text read gives the stored name, so the object itself says
    the real one; when it will not, the stored name stands.
    """
    stored = str(ref.Name)
    if not stored.startswith("*"):
        return stored
    try:
        return real_block_name(resolve_handle(get_doc(), str(ref.Handle)), stored)
    except BaseException as exc:  # noqa: BLE001 - the stored name is still the drawing's own
        raise_if_busy(exc)
        return stored


@mcp.tool(
    name="autocad_find_text",
    **tool_meta("Find Text In Drawing", read_only=True, idempotent=True),
)
@tool_errors
async def autocad_find_text(
    query: Annotated[
        str,
        Field(
            description=(
                "Text to search for, e.g. 'FFL' or 'ROOM 12'. Matching is "
                "case-insensitive and matches any part of the string, unless "
                "'match' says otherwise."
            ),
            min_length=1,
        ),
    ],
    include_attributes: Annotated[
        bool,
        Field(
            default=True,
            description=(
                "Also search block attribute values, where door numbers, room "
                "tags and equipment references usually live."
            ),
        ),
    ] = True,
    limit: Annotated[
        int,
        Field(default=50, description="Maximum matches to return.", ge=1, le=MAX_PAGE),
    ] = 50,
    layer: Annotated[
        str | None,
        Field(
            description=(
                "Only texts (and blocks with attributes) on this layer; "
                "wildcards work, 'M-*'. Omit for all layers."
            ),
        ),
    ] = None,
    match: Annotated[
        Literal["contains", "wildcard", "regex"],
        Field(
            description=(
                "How 'query' is read: contains (any part of the text), "
                "wildcard (the whole text, AutoCAD's wildcards: 'DN*', "
                "'##x##', a comma between alternatives) or regex (a regular "
                "expression, as 'pattern' in autocad_count_text: '^DN ?50$')."
            ),
        ),
    ] = "contains",
    compact: Annotated[
        bool,
        Field(
            description=(
                "One short line per match in 'rows' (handle | type | layer | "
                "position | text) instead of 'matches'. Use it when there "
                "are many."
            ),
        ),
    ] = False,
    offset: Annotated[
        int,
        Field(description="Matches to skip, for paging.", ge=0),
    ] = 0,
    in_blocks: Annotated[
        bool,
        Field(
            description=(
                "True: also the text drawn inside block definitions (a "
                "legend made as a block), given apart in 'in_blocks'. "
                "Slower: every block is read."
            ),
        ),
    ] = False,
) -> str:
    """Search all text for a string: text, mtext, attributes, multileaders and tables.

    This is the fastest way to locate something described by its label — a room
    name, a level marker, a drawing note, an equipment tag. Multileaders, table
    cells and the typed words of a dimension are searched too; the measured
    number of a dimension is not text.

    Text drawn inside a block belongs to the block, not to the drawing. It is
    searched with in_blocks=true; without it a quick look says whether blocks
    hold a match. Never searched: xrefs, attribute definitions, the attributes
    of a block nested in a block, and tolerances.

    An answer is never longer than the chat can read: when the matches asked
    for do not fit, it stops early and "next_offset" says where to go on.
    compact=true fits several hundred.

    Args:
        query (str): Substring to look for, case-insensitive.
        include_attributes (bool): Also search block attribute values.
        limit (int): Maximum matches to return.
        layer (Optional[str]): Only this layer, wildcards allowed.
        match (str): "contains" (default), "wildcard" or "regex". The last two
            read a text without its formatting codes. A sign typed as a code
            (%%c50) is found as Ø50 and as %%c50.
        compact (bool): One short line per match, in "rows".
        offset (int): Matches to skip, for paging.
        in_blocks (bool): Also text drawn inside block definitions.

    Returns:
        str: JSON: {"query": str, "count": int, "truncated": bool,
             "total_matching": int, "offset": int, "next_offset": int | null,
             "searched": [str],            # the places looked in
             "not_searched": [str],        # only when something was left out
             "in_blocks": {"searched": false, "blocks_with_match": int | null, "names", "note"}
                 or {"searched": true, "match_count": int, "blocks_with_match": int, "blocks": [{block, texts, copies}],
                     "matches": [{block, part, source, layer, text}], "truncated", "note"},
             "matches": [{"handle": str, "type": str, "layer": str,
                          "text": str, "position": [x, y, z],
                          "source": "text" | "mtext" | "attribute" |
                                    "mleader" | "dimension" | "table",
                          "attribute_tag": str,     # attribute matches only
                          "block_name": str,        # attribute matches only
                          "cell": "row,column"}]}   # table matches only, from 0
             A block counts once, by its first attribute that matches; a table
             once for each cell. A multileader's position is its arrow. With
             compact=true, "columns" and "rows" in place of "matches":
             "rows": ["1A4 | text | M-TEXT | 1200,350 | DN50", ...]
             Long text is cut there, and an attribute shows its tag and block.

    Examples:
        - Use when: "where does it say FFL on this drawing?"
        - Use when: "find the block tagged D-101".
        - Use when: "find every pipe size text" -> query="DN*",
          match="wildcard", compact=true, limit=500.
        - Use when: 0 found, and "in_blocks" names blocks with a match ->
          in_blocks=true.
        - Don't use when: only how many of each value there are is wanted
          (use autocad_count_text).
    """
    hits = _text_test(query, match)

    def work() -> dict[str, Any]:
        matches: list[Any] = []
        total = 0
        room = Room(MOST_CHARS - ENVELOPE - (BLOCK_ROWS_ROOM if in_blocks else 0))
        full = False
        kinds = ["text", "mtext"] + (["block"] if include_attributes else [])
        # Every text and every attribute is looked at: the plug-in reads them in
        # one go, as the COM objects they stand for (D-134), and the same loop
        # below reads them; COM, a round trip per property, only for an older one.
        doc = get_doc()
        on = layer_pattern(doc, layer) if layer else None
        found = plugin_texts([filter_pairs(kind, on) for kind in kinds], kinds)

        def keep(make: Callable[[], dict[str, Any]]) -> None:
            """Count a match, and add it when it is on this page and fits."""
            nonlocal total, full
            total += 1
            if full or not offset < total <= offset + limit:
                return
            info = make()
            row = _match_row(info) if compact else info
            if room.take(row):
                matches.append(row)
                return
            full = True
            if not matches and not compact:  # one text too long on its own
                matches.append(cut_to_fit(info))

        silent = 0  # blocks that would not give their attributes

        def scan(type_filter: str, entities: Iterable[Any]) -> None:
            nonlocal silent
            for entity in entities:
                if type_filter == "block":
                    try:
                        if not bool(entity.HasAttributes):
                            continue
                        attributes = entity.GetAttributes()
                    except BaseException as exc:  # noqa: BLE001
                        raise_if_busy(exc)
                        silent += 1
                        continue
                    for att in attributes:
                        value = str(att.TextString)
                        if hits(value):
                            keep(
                                lambda e=entity, a=att, v=value: {
                                    "handle": str(e.Handle),
                                    "type": "block",
                                    "layer": str(e.Layer),
                                    "text": v,
                                    "position": point_to_list(e.InsertionPoint),
                                    "source": "attribute",
                                    "attribute_tag": str(a.TagString),
                                    "block_name": _name_of(e),
                                }
                            )
                            break
                else:
                    value = str(entity.TextString)
                    if hits(value):
                        keep(
                            lambda e=entity, v=value: {
                                "handle": str(e.Handle),
                                "type": type_filter,
                                "layer": str(e.Layer),
                                "text": v,
                                "position": point_to_list(e.InsertionPoint),
                                "source": type_filter,
                            }
                        )

        if found is not None:
            for kind, entities in zip(kinds, found, strict=True):
                scan(kind, entities)
        else:
            for kind in kinds:
                sel = select_filtered(doc, kind, on, name=f"MCP_FIND_{kind}")
                try:
                    scan(kind, iter_selection(sel))
                finally:
                    discard_selection_set(doc, f"MCP_FIND_{kind}")
        others = OtherPlaces(doc, layer, hits, keep, plugin=found is not None)
        if silent:
            others.unread["block"] = silent

        end = offset + len(matches)
        answer: dict[str, Any] = {
            "query": query,
            "count": len(matches),
            "truncated": end < total,
            "total_matching": total,
            "offset": offset,
            "next_offset": end if end < total else None,
            "searched": ["text", "mtext", *(["attribute"] if include_attributes else []), *KINDS],
        }
        if left_out := others.said():
            answer["not_searched"] = left_out
        answer["in_blocks"] = inside_blocks(doc, layer, hits, in_blocks)
        if full and end < min(offset + limit, total):
            short = "a narrower query or layer" if compact else "compact=true"
            answer["size_note"] = _shown_in(len(matches), offset, total, short)
        if compact:
            answer["columns"] = f"{ROW_COLUMNS} | position | text"
            answer["rows"] = matches
        else:
            answer["matches"] = matches
        return answer

    return dumps(await run(work))


@mcp.tool(
    name="autocad_get_extents",
    **tool_meta("Get Drawing Extents", read_only=True, idempotent=True),
)
@tool_errors
async def autocad_get_extents(
    layer: Annotated[
        str | None,
        Field(
            default=None,
            description=(
                "Measure the extents of one layer's geometry in model space only. "
                "Omit for the whole drawing."
            ),
        ),
    ] = None,
) -> str:
    """Find the bounding box of the drawing's geometry.

    Use this to size a sheet, place a title block clear of the drawing, or work
    out where to put new geometry relative to what already exists. The objects
    are measured by Heron's plug-in inside AutoCAD in one go, those on frozen
    and switched-off layers too. With an older plug-in one layer's objects are
    measured over COM, slower, with the same answer, but the whole drawing's
    box is then the one AutoCAD keeps (EXTMIN/EXTMAX), which can stay too big
    after something far away was erased: "note" says so.

    Args:
        layer (Optional[str]): Restrict to one layer's geometry in model
            space. A layer used only on sheets is measured there, and "note"
            says so.

    Returns:
        str: JSON: {"min": [x, y, z], "max": [x, y, z], "width": float,
             "height": float, "center": [x, y], "units": str,
             "entity_count": int, "scope": str,
             "note": str}      # only when AutoCAD's own box differs, or is all there is

    Error Handling:
        - Returns an empty-drawing error when there is no geometry to measure,
          rather than the meaningless extents AutoCAD reports for a blank file.
        - A layer holding only rays or construction lines has no extents
          either, and says so.

    Examples:
        - Use when: "how big is this drawing" before choosing a sheet size or
          a viewport scale.
        - Use when: something plots tiny: a stray object far from the rest
          shows up here.
    """

    def work() -> dict[str, Any]:
        doc = get_doc()
        try:
            units = unit_name(int(doc.GetVariable("INSUNITS")))
        except BaseException as exc:  # noqa: BLE001
            raise_if_busy(exc)
            units = "unknown"

        note: str | None = None
        if layer:
            # Model space alone, as for the whole drawing: a sheet has coordinates of its own.
            count, found = _measure_layer(doc, layer, model_only=True)
            if count == 0:
                count, found = _measure_layer(doc, layer, model_only=False)
                note = ONLY_ON_SHEETS if count else None
            if count == 0:
                raise _layer_empty(layer)
            if found is None:
                raise _layer_unmeasured(layer, count)
            lo, hi = found
        else:
            count = int(doc.ModelSpace.Count)
            if count == 0:
                raise AutocadError(
                    "Model space is empty, so the drawing has no extents. Draw "
                    "something first."
                )
            # The objects themselves, measured by the plug-in: EXTMIN/EXTMAX grow
            # as things are drawn but shrink only on ZOOM Extents, not on a regen,
            # so after an erase they can be far too big (D-151, #308).
            measured = faster_read("entity_extents", {"filter": [[410, "Model"]]})
            if measured is not None and int(measured.get("total", 0)) > 0:
                found = _plugin_box(measured)
                if found is None:
                    raise _drawing_unmeasured(count)
                note = _stored_note(doc, *found)
            else:
                doc.Regen(1)
                found = _stored_extents(doc)
                if found is None:
                    raise _drawing_unmeasured(count)
                note = STORED_ONLY
            lo, hi = found

        answer = extents_answer(lo, hi, units, count, layer)
        if note:
            answer["note"] = note
        return answer

    return dumps(await run(work))


@mcp.tool(
    name="autocad_measure",
    **tool_meta("Measure Distance Or Totals", read_only=True, idempotent=True),
)
@tool_errors
async def autocad_measure(
    point1: Annotated[
        list[float] | None,
        Field(
            default=None,
            description="First point as [x, y], for a point-to-point measurement.",
        ),
    ] = None,
    point2: Annotated[
        list[float] | None,
        Field(
            default=None,
            description="Second point as [x, y], for a point-to-point measurement.",
        ),
    ] = None,
    handles: Annotated[
        list[str] | None,
        Field(
            default=None,
            description=(
                "Entity handles to total up instead. Returns summed length and "
                "summed area across them."
            ),
        ),
    ] = None,
    layer: Annotated[
        str | None,
        Field(
            default=None,
            description=(
                "Total the length and area of every entity on this layer. "
                "A circle, an ellipse or a spline adds no length here: for a "
                "take-off of runs use autocad_total_length."
            ),
        ),
    ] = None,
) -> str:
    """Measure a distance between points, or total lengths and areas.

    Three modes, picked by which arguments you pass:
      - point1 + point2: straight-line distance and bearing between them.
      - handles: summed length and area of those specific entities.
      - layer: summed length and area of everything on that layer.

    Args:
        point1 (Optional[list[float]]): First point for a distance.
        point2 (Optional[list[float]]): Second point for a distance.
        handles (Optional[list[str]]): Entities to total.
        layer (Optional[str]): Layer whose entities to total.

    Returns:
        str: JSON. Point-to-point mode:
        {"mode": "distance", "distance": float, "dx": float, "dy": float,
         "angle_degrees": float, "units": str}

        Totalling mode:
        {"mode": "totals", "entity_count": int, "total_length": float,
         "total_area": float, "units": str, "by_type": {"line": int, ...},
         "counted_length": int, "counted_area": int,
         "length_not_counted": {"circle": int, ...}, "length_note": str}  # only when a curve's length is left out

    Examples:
        - Use when: "how far is it from 0,0 to 3000,4000?" -> point1/point2.
        - Use when: "total length of everything on layer PIPE-CWS" -> layer.

    Error Handling:
        - Returns an error naming the three modes if no usable combination of
          arguments is given.
    """
    if point1 and point2:
        mode = "distance"
    elif handles:
        mode = "handles"
    elif layer:
        mode = "layer"
    else:
        raise AutocadError(
            "Nothing to measure. Pass either point1 and point2 for a distance, "
            "or 'handles' for specific entities, or 'layer' to total a layer."
        )

    def work() -> dict[str, Any]:
        doc = get_doc()
        try:
            units = unit_name(int(doc.GetVariable("INSUNITS")))
        except BaseException as exc:  # noqa: BLE001
            raise_if_busy(exc)
            units = "unknown"

        if mode == "distance":
            dx = float(point2[0]) - float(point1[0])
            dy = float(point2[1]) - float(point1[1])
            dz = (float(point2[2]) if len(point2) > 2 else 0.0) - (
                float(point1[2]) if len(point1) > 2 else 0.0
            )
            return {
                "mode": "distance",
                "distance": round(math.sqrt(dx * dx + dy * dy + dz * dz), 6),
                "distance_2d": round(math.hypot(dx, dy), 6),
                "dx": round(dx, 6),
                "dy": round(dy, 6),
                "dz": round(dz, 6),
                "angle_degrees": round(math.degrees(math.atan2(dy, dx)) % 360.0, 6),
                "units": units,
            }

        if mode == "handles":
            targets = [resolve_handle(doc, h) for h in handles]
        else:
            # Every object on the layer is read: the plug-in in one go, as the
            # COM objects they stand for (D-134); COM, a few round trips each,
            # only for an older plug-in or a class it cannot stand for.
            on = layer_pattern(doc, layer) if layer else None
            targets = plugin_lengths(filter_pairs(None, on, None, None))
            if targets is None:
                sel = select_filtered(doc, None, on, None, None)
                try:
                    targets = list(iter_selection(sel))
                finally:
                    discard_selection_set(doc)
            if not targets:
                raise AutocadError(
                    f"Layer '{layer}' has no entities on it. Check the name with "
                    "autocad_list_layers."
                )

        total_length = 0.0
        total_area = 0.0
        counted_length = 0
        counted_area = 0
        by_type: Counter[str] = Counter()
        no_length: Counter[str] = Counter()

        for entity in targets:
            kind = short_type(entity)
            by_type[kind] += 1
            # Curves expose Length; arcs use ArcLength instead. Take whichever
            # the entity has, and only once.
            for prop in ("Length", "ArcLength"):
                try:
                    total_length += float(getattr(entity, prop))
                    counted_length += 1
                    break
                except BaseException as exc:  # noqa: BLE001 - type has no length
                    raise_if_busy(exc)
                    continue
            else:
                if kind in _MEASURED_CURVES:
                    no_length[kind] += 1
            try:
                total_area += float(entity.Area)
                counted_area += 1
            except BaseException as exc:  # noqa: BLE001 - type has no area
                raise_if_busy(exc)

        answer = {
            "mode": "totals",
            "scope": f"layer '{layer}'" if mode == "layer" else "given handles",
            "entity_count": len(targets),
            "total_length": round(total_length, 6),
            "total_area": round(total_area, 6),
            "counted_length": counted_length,
            "counted_area": counted_area,
            "by_type": dict(by_type.most_common()),
            "units": units,
            "note": (
                "total_length sums entities that have a length (lines, arcs, "
                "polylines); total_area sums those that have an area (circles, "
                "closed polylines, hatches, and an open polyline or an arc as "
                "if a straight line closed it). Entities without either are "
                "counted in entity_count but contribute nothing."
            ),
        }
        if no_length:
            answer["length_not_counted"] = dict(no_length.most_common())
            answer["length_note"] = (
                "The length of these is not in total_length. autocad_total_length measures them: a circle by its "
                "circumference, an ellipse and a spline along the curve."
            )
        return answer

    return dumps(await run(work))
