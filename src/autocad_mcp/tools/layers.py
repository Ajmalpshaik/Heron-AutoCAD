"""Tools for layers, blocks and styles — the drawing's organisational tables."""

from __future__ import annotations

from collections.abc import Iterable
from typing import Annotated, Any

from pydantic import Field, StrictInt

from ..acad.answer_size import Room
from ..acad.props import LINEWEIGHTS
from ..acad.selection import (
    block_name_matches,
    discard_selection_set,
    filter_pairs,
    iter_selection,
    literal_pattern,
    select_filtered,
    wildcard_match,
)
from ..acad.tables import describe_layer, ensure_layer, ready_properties, validate_name
from ..core.connection import get_doc, run
from ..core.errors import (
    AutocadError,
    OutcomeUnknown,
    com_message,
    is_retryable,
    raise_if_busy,
)
from ..core.registry import dumps, mcp, to_aci, tool_errors, tool_meta, undo_mark
from ._block_insides import FOLLOWS, MOST_PARTS_READ, contents_of
from ._shared import before_after, faster_read, same_value
from .layer_states import _merge_items, layer_state_list, plugin_merge_items
from .materials import match_name, material_names


def _layer_material(layer: Any) -> str | None:
    """The layer's material as AutoCAD names it, or None when it will not say (#323).

    Read here and not in describe_layer: that row is compared with a standard,
    a checklist and a DXF file's layers, which know no material.
    """
    try:
        return str(layer.Material)
    except BaseException as exc:  # noqa: BLE001 - said as null in the answer
        raise_if_busy(exc)
        return None


def _material_for_layer(doc: Any, wanted: str) -> str:
    """The drawing's own spelling of a material a layer can have, or a refusal."""
    clean = wanted.strip()
    if clean.lower() in ("", "bylayer", "byblock"):
        raise AutocadError(
            f"A layer needs a material of its own, not '{clean}'. 'Global' is AutoCAD's plain one, which a "
            "new layer starts with. Nothing was changed."
        )
    available = [n for n in material_names(doc) if n.lower() not in ("bylayer", "byblock")]
    real = match_name(clean, available)
    if real is None:
        raise AutocadError(
            f"There is no material called '{clean}' in this drawing. "
            + (f"It has: {', '.join(sorted(available))}. " if available else "It has none. ")
            + "Make it with autocad_create_material first. Nothing was changed."
        )
    return real


@mcp.tool(
    name="autocad_list_layers",
    **tool_meta("List Layers", read_only=True, idempotent=True),
)
@tool_errors
async def autocad_list_layers(
    include_entity_counts: Annotated[
        bool,
        Field(
            default=False,
            description=(
                "Count the entities on each layer. Slower on a large drawing, "
                "since it walks every layer's contents."
            ),
        ),
    ] = False,
    name: Annotated[
        str | None,
        Field(
            min_length=1,
            description=(
                "Only the layers of this name; AutoCAD's wildcards work: 'E-*' is every layer "
                "starting with E-, 'E-*,L-*' two groups. Omit for all layers."
            ),
        ),
    ] = None,
) -> str:
    """List every layer with its colour, linetype, material and visibility state.

    Reading the layer list first is the reliable way to use the drawing's own
    naming convention instead of inventing new layers alongside it.

    Args:
        include_entity_counts (bool): Also count entities per layer.
        name (Optional[str]): Only these layers, wildcards allowed.

    Returns:
        str: JSON: {"count": int, "total_layers": int, "current_layer": str, "layers": [
             {"name": str, "color": int, "linetype": str, "lineweight": int,
              "on": bool, "frozen": bool, "locked": bool, "plottable": bool,
              "material": str | null, "entity_count": int}],
             "layer_states": [{"name": str, "remembers": [str], "description": str}]}
             "count" is the layers listed (those that match "name", when given),
             "total_layers" all the layers in the drawing. "material" is null
             when AutoCAD would not say it.
             "entity_count" appears only when include_entity_counts is true.
             "layer_states" (the saved layer states) is read by Heron's plug-in;
             null, with a note, when it cannot be read.

    Examples:
        - Use when: "what layers does this drawing use?"
        - Use when: before drawing, to match the existing naming convention.
        - Use when: "which layer states are saved in this drawing?" — they come
          back in "layer_states"; autocad_layer_states saves and restores them.
        - Use when: "show me only the electrical layers" -> name="E-*".
        - Use when: "which material does this layer have?" before a render.
    """

    def work() -> dict[str, Any]:
        doc = get_doc()
        layers = []
        total = int(doc.Layers.Count)
        wanted = name.strip() if name is not None else None
        for i in range(total):
            layer = doc.Layers.Item(i)
            if wanted is not None:
                real = str(layer.Name)
                if real.lower() != wanted.lower() and not wildcard_match(wanted, real):
                    continue
            info = describe_layer(layer)
            info["material"] = _layer_material(layer)
            if include_entity_counts and info["name"]:
                # The name as plain text: '.', '#' and '@' in it are wildcards to the filter (#379).
                sel = select_filtered(doc, layer=literal_pattern(info["name"]), name="MCP_LAYER_COUNT")
                try:
                    info["entity_count"] = int(sel.Count)
                finally:
                    discard_selection_set(doc, "MCP_LAYER_COUNT")
            layers.append(info)
        filtered: dict[str, Any] = {}
        if wanted is not None:
            filtered["filter"] = wanted
            if not layers:
                filtered["note"] = f"None of the drawing's {total} layers matches '{wanted}'."
        return {
            "count": len(layers),
            "total_layers": total,
            **filtered,
            "current_layer": str(doc.ActiveLayer.Name),
            "layers": sorted(layers, key=lambda item: item["name"].lower()),
            # Saved layer states, through the plug-in (#107, D-81).
            **layer_state_list(),
        }

    return dumps(await run(work))


@mcp.tool(
    name="autocad_create_layer",
    **tool_meta("Create Layer", idempotent=True),
)
@tool_errors
async def autocad_create_layer(
    name: Annotated[
        str,
        Field(
            description=(
                "Layer name, e.g. 'A-WALL' or 'M-DUCT-SUPPLY'. Cannot contain "
                "< > / \\ \" : ; ? * | , = `"
            ),
            min_length=1,
            max_length=255,
        ),
    ],
    color: Annotated[
        str | StrictInt | None,
        Field(
            default=None,
            description="Colour name or AutoCAD Color Index number 0-255.",
        ),
    ] = None,
    linetype: Annotated[
        str | None,
        Field(
            default=None,
            description="Linetype, e.g. 'CONTINUOUS', 'HIDDEN', 'CENTER'.",
        ),
    ] = None,
    lineweight: Annotated[
        int | None,
        Field(
            default=None,
            description=(
                "Lineweight in hundredths of a millimetre: 25 is 0.25 mm, 50 "
                "is 0.50 mm. Use -1 for ByLayer default."
            ),
        ),
    ] = None,
    make_current: Annotated[
        bool,
        Field(
            default=False,
            description="Make this the current layer, so new geometry lands on it.",
        ),
    ] = False,
    material: Annotated[
        str | None,
        Field(
            description=(
                "The layer's material, for renders and realistic views: one already in the drawing "
                "(autocad_list_materials). Objects whose own material is ByLayer show it, parts inside "
                "blocks too. 'Global' is AutoCAD's plain one."
            ),
        ),
    ] = None,
) -> str:
    """Create a layer, or update one that already exists.

    Safe to call repeatedly: an existing layer is updated with whatever
    properties you pass rather than raising an error.

    Args:
        name (str): Layer name.
        color (Optional[str | int]): Colour name or ACI number.
        linetype (Optional[str]): Linetype name.
        lineweight (Optional[int]): Lineweight in hundredths of a millimetre.
        make_current (bool): Also make it the current layer.
        material (Optional[str]): A material already in the drawing.

    Returns:
        str: JSON: {"name": str, "created": bool, "current": bool,
             "color": int, "linetype": str, "lineweight": int, ...,
             "material": str,      # only when a material was asked for
             "before_after": [{layer, property, from, to}]}
             "created" is false when the layer already existed and was updated;
             "current" is whether it is the drawing's current layer now.
             A new layer is one row: property "layer", from "not there" to
             "created". When the layer's values could not be read first,
             "before_after" is left out: what changed is not known.

    Examples:
        - Use when: "make a layer M-HVAC-DUCT, cyan, dashed".
        - Use when: "give everything on this layer the painted metal material,
          the equipment blocks too" -> name=<the layer>, material=<its name>.
          Parts with a material of their own keep it:
          autocad_list_blocks(contents=<block>) shows which.
          autocad_apply_material sets objects.
        - Don't use when: you are sorting out a whole import - the layers come
          out of autocad_remap_layers already.

    Error Handling:
        - A linetype, lineweight or material AutoCAD does not have is refused
          before the layer is made. A later refusal takes back what was
          written, or says what it could not take back.
    """
    validate_name(name, "layer")
    aci = to_aci(color)
    linetype = validate_name(linetype, "linetype") if linetype else None
    if lineweight is not None and lineweight not in (*LINEWEIGHTS, -1, -2, -3):
        raise AutocadError(
            f"'{lineweight}' is not a lineweight AutoCAD accepts. Use one of "
            + ", ".join(str(w) for w in LINEWEIGHTS)
            + ", or -1 for the default. Nothing was changed."
        )

    def work() -> dict[str, Any]:
        doc = get_doc()
        rows: list[dict[str, Any]] = []
        # Checked before anything is written: a wrong name must not leave a new layer behind.
        surface = _material_for_layer(doc, material) if material is not None else None
        existing = _existing_layer(doc, name)
        had = _layer_material(existing) if surface is not None and existing is not None else None
        now: dict[str, Any] | None = None
        if existing is not None:
            try:
                now = {"color": int(existing.Color), "linetype": str(existing.Linetype),
                       "lineweight": int(existing.Lineweight), "name": str(existing.Name),
                       "current": str(doc.ActiveLayer.Name)}  # fmt: skip
            except BaseException as exc:  # noqa: BLE001 - could not look: write as before, list nothing
                raise_if_busy(exc)
                now = None
        if existing is not None and now is not None:
            # First look: what the layer has now. Asked for what it already has,
            # nothing is written and no empty undo step is left (D-62).
            wanted = {"color": aci, "linetype": linetype, "lineweight": lineweight}
            rows = [{"layer": now["name"], "property": key, "from": now[key], "to": value}
                    for key, value in wanted.items() if value is not None and not same_value(now[key], value)]  # fmt: skip
            if surface is not None and not same_value(had, surface):
                rows.append({"layer": now["name"], "property": "material", "from": had, "to": surface})
            current = same_value(now["current"], now["name"])
            if not rows and (not make_current or current):
                info = describe_layer(existing)
                info.update(created=False, current=current, **before_after([]))
                if surface is not None:
                    info["material"] = had
                return info
        with undo_mark(doc):
            # First: a wrong name must not leave a new layer behind (#380).
            loaded = linetype if ready_properties(doc, name, linetype) else None
            layer, created, step = None, False, "a place in the drawing"
            try:
                layer, created = ensure_layer(doc, name)
                previous = str(doc.ActiveLayer.Name)
                if aci is not None:
                    step = f"the colour {aci}"
                    layer.Color = aci
                if linetype:
                    step = f"the linetype '{linetype}'"
                    layer.Linetype = linetype
                if lineweight is not None:
                    step = f"the lineweight {lineweight}"
                    layer.Lineweight = int(lineweight)
                if surface is not None:
                    step = f"the material '{surface}'"
                    layer.Material = surface
                if make_current:
                    step = "the place of the current layer"
                    doc.ActiveLayer = layer
            except BaseException as exc:  # noqa: BLE001 - taken back, then said
                if is_retryable(exc):
                    raise
                more = {"Material": had} if had else {}
                raise _layer_refused(doc, layer, name.strip(), step, created, now, more, loaded, exc) from exc
            if make_current and not same_value(previous, str(layer.Name)):
                rows.append({"variable": "CLAYER", "property": "current layer", "from": previous, "to": str(layer.Name)})

        if created:
            # A layer is a table entry, not a drawing object: the plug-in does not count it,
            # so the row is what says it was made (D-158).
            rows.insert(0, {"layer": str(layer.Name), "property": "layer", "from": "not there", "to": "created"})
        info = describe_layer(layer)
        info["created"] = created
        info["current"] = same_value(str(doc.ActiveLayer.Name), str(layer.Name))
        if surface is not None:
            info["material"] = _layer_material(layer)
        if created or now is not None:
            info.update(before_after(rows))
        # else: the layer was there but never read first, so the rows are not every change;
        # none is listed, and the plain line says DONE with care (D-158).
        return info

    return dumps(await run(work))


def _layer_refused(
    doc: Any, layer: Any, name: str, step: str, created: bool, was: dict[str, Any] | None, more: dict[str, Any],
    loaded: str | None, exc: BaseException,
) -> AutocadError:  # fmt: skip
    """What to say when AutoCAD refused part of a layer: taken back, so nothing changed, or what stayed (#380).

    ``layer`` is None when it could not be made; ``was`` is how an existing one
    read before, None when it could not be read; ``loaded`` is the linetype
    this call loaded for it, taken out again too (#402).
    """
    why = str(exc) if isinstance(exc, AutocadError) else com_message(exc)
    said = f"AutoCAD would not give the layer '{name}' {step}: {why.rstrip('.')}."
    try:
        if created:
            layer.Delete()
        elif layer is None:
            pass
        elif was is None:
            raise AutocadError("how it was could not be read")
        else:
            old = {"Color": was["color"], "Linetype": was["linetype"], "Lineweight": was["lineweight"], **more}
            for prop, value in old.items():
                if not same_value(getattr(layer, prop), value):
                    setattr(layer, prop, value)
    except BaseException as back:  # noqa: BLE001 - said below, whatever it was
        what = "The new layer is in the drawing" if created else "Part of the change may be on the layer"
        return OutcomeUnknown(f"Outcome unknown: {said} {what}, and it could not be taken back ({com_message(back)}).")
    if loaded:
        try:
            doc.Linetypes.Item(loaded).Delete()
        except BaseException as back:  # noqa: BLE001 - said, never "nothing was changed" over it
            return OutcomeUnknown(
                f"Outcome unknown: {said} The layers are as they were, but the linetype '{loaded}' was loaded for "
                f"it and would not go out again ({com_message(back)})."
            )
    return AutocadError(f"{said} Nothing was changed.")


@mcp.tool(
    name="autocad_set_layer_state",
    **tool_meta("Set Layer Visibility And Lock", idempotent=True),
)
@tool_errors
async def autocad_set_layer_state(
    name: Annotated[
        str,
        Field(
            description=(
                "Layer name, or a wildcard such as 'A-*' to act on every layer "
                "starting with A-."
            ),
            min_length=1,
        ),
    ],
    on: Annotated[
        bool | None,
        Field(
            default=None,
            description="Turn the layer on (visible) or off (hidden).",
        ),
    ] = None,
    frozen: Annotated[
        bool | None,
        Field(
            default=None,
            description=(
                "Freeze or thaw. Freezing hides the layer and excludes it from "
                "regeneration, which is faster than off on a big drawing."
            ),
        ),
    ] = None,
    locked: Annotated[
        bool | None,
        Field(
            default=None,
            description="Lock or unlock. A locked layer is visible but uneditable.",
        ),
    ] = None,
    plottable: Annotated[
        bool | None,
        Field(
            default=None,
            description="Include the layer when plotting, or exclude it.",
        ),
    ] = None,
) -> str:
    """Turn layers on or off, freeze, lock or exclude them from plotting.

    Only the states you pass are changed. Wildcards let one call cover a whole
    discipline prefix.

    Args:
        name (str): Layer name or wildcard pattern.
        on (Optional[bool]): Visible or hidden.
        frozen (Optional[bool]): Frozen or thawed.
        locked (Optional[bool]): Locked or unlocked.
        plottable (Optional[bool]): Plotted or not.

    Returns:
        str: JSON: {"matched": int, "changed": [str], "state": {...},
             "before_after": [{layer, property, from, to}], "already": int,
             "failed": [{"name": str, "property": str, "reason": str}]}
             A layer AutoCAD changed in part is in "changed" and in "failed".

    Examples:
        - Use when: "hide all the MEP layers" -> name="M-*", on=false.
        - Use when: "unlock A-WALL so I can edit it" -> name="A-WALL",
          locked=false.

    Error Handling:
        - A state AutoCAD refuses is in "failed" with its reason, one row per
          layer and state, and the rest are done. It will not freeze the
          current layer; the hint says so only when that was the one refused.
    """
    wanted = {"on": on, "frozen": frozen, "locked": locked, "plottable": plottable}
    if all(v is None for v in wanted.values()):
        raise AutocadError(
            "No state change requested. Pass at least one of: on, frozen, "
            "locked, plottable."
        )

    def work() -> dict[str, Any]:
        doc = get_doc()
        pattern = name.strip()
        wildcard = "*" in pattern or "?" in pattern

        targets = []
        for i in range(doc.Layers.Count):
            layer = doc.Layers.Item(i)
            layer_name = str(layer.Name)
            if wildcard:
                import fnmatch

                if fnmatch.fnmatch(layer_name.lower(), pattern.lower()):
                    targets.append(layer)
            elif layer_name.lower() == pattern.lower():
                targets.append(layer)

        if not targets:
            raise AutocadError(
                f"No layer matches '{name}'. List the drawing's layers with "
                "autocad_list_layers."
            )

        changed: list[str] = []
        failed: list[dict[str, str]] = []
        rows: list[dict[str, Any]] = []
        names = {"on": "LayerOn", "frozen": "Freeze", "locked": "Lock", "plottable": "Plottable"}
        # First look: each layer's state now. Only a state that differs is
        # written; nothing to write opens no undo step (D-62).
        plans = []
        for layer in targets:
            todo = [(key, bool(getattr(layer, names[key])), bool(value))
                    for key, value in wanted.items() if value is not None]  # fmt: skip
            todo = [(key, old, new) for key, old, new in todo if old != new]
            if todo:
                plans.append((layer, todo))
        current = str(doc.ActiveLayer.Name) if plans else ""
        held_as_current = False
        if plans:
            with undo_mark(doc):
                for layer, todo in plans:
                    layer_name = str(layer.Name)
                    took = False
                    for key, old, new in todo:
                        try:
                            setattr(layer, names[key], new)
                        except BaseException as exc:  # noqa: BLE001 - said per layer and state, the rest go on
                            raise_if_busy(exc)
                            why = str(exc) if isinstance(exc, AutocadError) else com_message(exc)
                            if key == "frozen" and new and same_value(layer_name, current):
                                held_as_current = True
                                why = f"it is the current layer ({why})"
                            failed.append({"name": layer_name, "property": key, "reason": why})
                        else:
                            took = True
                            rows.append({"layer": layer_name, "property": key, "from": old, "to": new})
                    if took:
                        changed.append(layer_name)

        result: dict[str, Any] = {
            "matched": len(targets),
            "changed": changed,
            "state": {k: v for k, v in wanted.items() if v is not None},
            **before_after(rows),
        }
        already = len(targets) - len(plans)
        if already:
            result["already"] = already
            result["already_note"] = f"{already} layer(s) were already in that state; nothing was written to them."
        if failed:
            result["failed"] = failed
            if held_as_current:
                result["hint"] = (
                    f"'{current}' is the current layer. Make another layer current first with "
                    "autocad_set_current_layer, then ask again."
                )
        return result

    return dumps(await run(work))


@mcp.tool(
    name="autocad_set_current_layer",
    **tool_meta("Set Current Layer", idempotent=True),
)
@tool_errors
async def autocad_set_current_layer(
    name: Annotated[
        str,
        Field(
            description="Layer to make current. Created if it does not exist.",
            min_length=1,
        ),
    ],
) -> str:
    """Set the layer that new geometry goes on by default.

    Only needed when drawing several things onto one layer — the drawing tools
    all take a 'layer' argument that overrides this per call.

    Args:
        name (str): Layer name.

    Returns:
        str: JSON: {"current_layer": str, "created": bool, "previous": str}

    Examples:
        - Use when: you are about to draw several things by hand and want them
          on the right layer without saying so each time.
        - Don't use when: you are drawing through these tools - every draw tool
          takes its own layer, which is safer.
    """

    def work() -> dict[str, Any]:
        doc = get_doc()
        previous = str(doc.ActiveLayer.Name)
        if same_value(previous, name.strip()):
            # Already current (and so not frozen): nothing written, no empty undo step (D-62).
            return {"current_layer": previous, "created": False, "previous": previous, **before_after([])}
        rows: list[dict[str, Any]] = []
        with undo_mark(doc):
            layer, created = ensure_layer(doc, name)
            if created:
                rows.append({"layer": str(layer.Name), "property": "layer", "from": "not there", "to": "created"})
            if bool(layer.Freeze):
                layer.Freeze = False
                rows.append({"layer": str(layer.Name), "property": "frozen", "from": True, "to": False})
            doc.ActiveLayer = layer
        rows.append({"variable": "CLAYER", "property": "current layer", "from": previous, "to": str(doc.ActiveLayer.Name)})
        return {
            "current_layer": str(doc.ActiveLayer.Name),
            "created": created,
            "previous": previous,
            **before_after(rows),
        }

    return dumps(await run(work))


@mcp.tool(
    name="autocad_delete_layer",
    **tool_meta("Delete Layer", destructive=True),
)
@tool_errors
async def autocad_delete_layer(
    name: Annotated[
        str, Field(description="Layer to delete.", min_length=1)
    ],
    delete_contents: Annotated[
        bool,
        Field(
            default=False,
            description=(
                "Delete every entity on the layer first. Without this, a layer "
                "holding geometry cannot be removed."
            ),
        ),
    ] = False,
    confirm: Annotated[
        bool,
        Field(
            default=False,
            description="Must be true for the deletion to run.",
        ),
    ] = False,
) -> str:
    """Delete a layer, optionally deleting the geometry on it.

    AutoCAD will not delete layer 0, the current layer, an xref's layer, or a
    layer that still holds entities. Set delete_contents=true to clear it
    first — that destroys the geometry. Only what is on this one layer goes:
    the name is never read as a wildcard. When the layer could not go anyway
    (it is locked, or used inside a block), nothing is erased.

    Args:
        name (str): Layer to delete.
        delete_contents (bool): Delete the entities on it first.
        confirm (bool): Must be true to proceed.

    Returns:
        str: JSON: {"deleted": bool, "layer": str, "entities_deleted": int}
             With confirm=false: a preview of what the call would remove, with
             "cannot_delete": str when AutoCAD would refuse, and why.

    Examples:
        - Use when: an import left empty layers behind and you are tidying up.
        - Don't use when: you only want it out of the way - freeze or turn it
          off with autocad_set_layer_state. Deleting takes the geometry too if
          you ask it to.
        - Don't use when: the objects should stay - autocad_merge_layers moves
          them to another layer, inside blocks too, and removes the empty one.

    Error Handling:
        - If AutoCAD refuses after the contents were erased, the error says how
          many are erased, which would not go, and that the layer is still there.
    """

    def work() -> dict[str, Any]:
        doc = get_doc()
        target = name.strip()
        try:
            layer = doc.Layers.Item(target)
        except BaseException as exc:  # noqa: BLE001
            raise_if_busy(exc)
            raise AutocadError(
                f"No layer named '{target}' exists. List them with "
                "autocad_list_layers."
            ) from None

        if target == "0":
            raise AutocadError(
                "Layer 0 is built into every AutoCAD drawing and cannot be "
                "deleted."
            )
        if target.lower() == str(doc.ActiveLayer.Name).lower():
            raise AutocadError(
                f"'{target}' is the current layer, so AutoCAD will not delete "
                "it. Make another layer current first with "
                "autocad_set_current_layer."
            )

        if "|" in target:
            raise AutocadError(
                f"'{target}' belongs to an xref, and AutoCAD will not delete an xref's layer. Nothing was changed."
            )

        # The name as plain text: '.', '#' and '@' in it are wildcards to the filter (#379).
        sel = select_filtered(doc, layer=literal_pattern(target), name="MCP_LAYER_DELETE")
        try:
            entity_count = int(sel.Count)
            if confirm and entity_count and not delete_contents:
                raise AutocadError(
                    f"Layer '{target}' still holds {entity_count} entities, "
                    "so AutoCAD will not delete it. Pass "
                    "delete_contents=true to remove them first, or move "
                    "them with autocad_modify_entity."
                )
            # What would stop AutoCAD is looked for before anything is erased (#379).
            stops = ""
            if entity_count and bool(layer.Lock):
                stops = (
                    f"Layer '{target}' is locked, so the {entity_count} object(s) on it cannot be erased. Unlock it "
                    "with autocad_set_layer_state first."
                )
            elif entity_count or not confirm:
                stops = _used_in_blocks(doc, target)
            if not confirm:
                preview = {
                    "deleted": False,
                    "layer": target,
                    "would_delete_entities": entity_count,
                    "confirmed": False,
                    "next_step": (
                        f"Layer '{target}' holds {entity_count} entities. Nothing "
                        "was changed. Confirm with the user, then call again "
                        "with confirm=true"
                        + (
                            " and delete_contents=true to remove the geometry too."
                            if entity_count
                            else "."
                        )
                    ),
                }
                if stops:
                    preview["cannot_delete"] = stops
                    preview["next_step"] = f"{stops} Nothing was changed."
                return preview
            if stops:
                raise AutocadError(f"{stops} Nothing was changed.")

            stayed: list[str] = []
            with undo_mark(doc):
                for i in range(entity_count - 1, -1, -1):
                    entity = sel.Item(i)
                    handle = str(entity.Handle)
                    try:
                        _off_the_layer(doc, entity)
                        entity.Delete()
                    except BaseException as exc:  # noqa: BLE001 - counted and said below
                        raise_if_busy(exc)
                        _back_on_the_layer(entity, target)
                        stayed.append(f"{handle} ({com_message(exc)})")
                gone = entity_count - len(stayed)
                erased = f"{gone} object(s) that were on it are erased." if gone else "Nothing was changed."
                if stayed:
                    raise AutocadError(
                        f"The layer '{target}' is still there: {len(stayed)} of the {entity_count} object(s) on it "
                        f"would not go: {', '.join(stayed[:10])}{' and more' if len(stayed) > 10 else ''}. {erased}"
                    )
                try:
                    layer.Delete()
                except BaseException as exc:  # noqa: BLE001 - said, with what is gone already
                    raise_if_busy(exc)
                    used = "" if entity_count else _used_in_blocks(doc, target)  # looked at above when it held objects
                    raise AutocadError(
                        f"AutoCAD would not delete the layer '{target}' ({com_message(exc)}), so it is still there. "
                        + (f"{used} " if used else STILL_USED)
                        + erased
                    ) from exc

            row = {"layer": target, "property": "layer", "from": f"there, {entity_count} object(s) on it", "to": "deleted"}
            return {
                "deleted": True,
                "layer": target,
                "entities_deleted": entity_count,
                "confirmed": True,
                **before_after([row]),
            }
        finally:
            discard_selection_set(doc, "MCP_LAYER_DELETE")

    return dumps(await run(work))


MOST_USES_READ = 200  # objects inside blocks asked for their block's name, once one that counts is found
MOST_USES_LOOKED = 5000  # and when none is found: three calls to AutoCAD each, so then it is said, not guessed (#402)
MOST_BLOCKS_NAMED = 5


def _off_the_layer(doc: Any, entity: Any) -> None:
    """Put a dimension on layer 0 just before it is erased, so that nothing hidden of it keeps its old layer.

    AutoCAD draws a dimension as a hidden block of its own (*D1, *D2 ...) with the lines on the dimension's
    layer, and keeps that block after the dimension is erased, so the layer stayed "referenced" (live check CJ14,
    2026-12-26). The block follows its dimension to another layer. Such a block is never deleted here: AutoCAD
    deletes one of a living dimension too when it is asked.
    """
    if "Dimension" not in str(entity.ObjectName):
        return
    try:
        if not bool(doc.Layers.Item("0").Lock):  # it could not be erased from there
            entity.Layer = "0"
    except BaseException as exc:  # noqa: BLE001 - then the layer may stay, and that is said
        raise_if_busy(exc)


def _back_on_the_layer(entity: Any, name: str) -> None:
    """An object that would not go is left as it was."""
    try:
        if str(entity.Layer).lower() != name.lower():
            entity.Layer = name
    except BaseException as exc:  # noqa: BLE001 - it is named as not gone either way
        raise_if_busy(exc)


# An array's own hidden block stays in the drawing after the array is erased, and holds the layer (CJ4).
STILL_USED = (
    "Something still uses it: a viewport, a layer filter, or the hidden block an erased array leaves behind. For the "
    "array, autocad_purge(target='blocks') frees the layer, but it takes every unused block definition with it: ask the "
    "modeller first, then delete the empty layer again. "
)


def _used_in_blocks(doc: Any, layer: str) -> str:
    """Why AutoCAD would keep the layer though everything placed on it went: what blocks have on it. "" for nothing.

    Left out: an attribute of a block that is itself on the layer, which goes
    with its block, and AutoCAD's own * definitions (the drawn lines of a
    dimension, an array's), which may go with their object. When not all of
    them could be looked at, that is the answer: nothing is erased on a guess.
    """
    items = plugin_merge_items([layer])
    if items is None:
        items = [item for item, _ in _merge_items(doc, [layer])]
    blocks: dict[str, None] = {}
    attributes = unread = 0
    inside = [item for item in items if item["where"] != "drawing"]
    for looked, item in enumerate(inside):
        if looked >= MOST_USES_READ and (blocks or attributes):
            break
        if looked >= MOST_USES_LOOKED:
            unread += len(inside) - looked
            break
        try:
            owner = doc.ObjectIdToObject(doc.HandleToObject(item["handle"]).OwnerID)
            if item["where"] == "attributes":
                attributes += not same_value(str(owner.Layer), layer)
            elif not str(owner.Name).startswith("*"):
                blocks[str(owner.Name)] = None
        except BaseException as exc:  # noqa: BLE001 - its block could not be told: counted, see above
            raise_if_busy(exc)
            unread += 1
    if not blocks and not attributes:
        if not unread:
            return ""
        return (
            f"{len(inside)} objects inside blocks are on layer '{layer}', and Heron could not tell for {unread} of them "
            "whether AutoCAD would keep the layer for it, so nothing is erased on a guess. Either erase the objects "
            "on the layer with autocad_delete_entities and then delete the empty layer, or use autocad_merge_layers."
        )
    where = []
    if blocks:
        names = list(blocks)
        where.append(f"inside the block(s) {', '.join(names[:MOST_BLOCKS_NAMED])}"
                     + (" and more" if len(names) > MOST_BLOCKS_NAMED else ""))  # fmt: skip
    if attributes:
        where.append("by attributes of blocks placed on other layers")
    return (
        f"Layer '{layer}' is also used {' and '.join(where)}, so AutoCAD will not delete it. autocad_merge_layers "
        "moves everything on it, inside blocks too, to another layer and then removes it."
    )


def _existing_layer(doc: Any, name: str) -> Any:
    """The layer of that name, or None when it is not there (or AutoCAD would not say)."""
    try:
        return doc.Layers.Item(name.strip())
    except BaseException as exc:  # noqa: BLE001 - not there: ensure_layer then decides
        raise_if_busy(exc)
        return None


def _count_by_effective_name(doc: Any) -> dict[str, int]:
    """Placed references per block, by real name.

    A dynamic block's changed copies are renamed *U.. by AutoCAD, so a
    selection filtered on the block's name misses them; EffectiveName does not.
    One pass over every insert, instead of one selection per definition.
    """
    counts: dict[str, int] = {}
    sel = select_filtered(doc, "block", name="MCP_BLOCK_COUNT")
    try:
        for ref in iter_selection(sel):
            try:
                name = str(getattr(ref, "EffectiveName", None) or ref.Name).lower()
            except BaseException as exc:  # noqa: BLE001 - not a block reference after all
                raise_if_busy(exc)
                continue
            counts[name] = counts.get(name, 0) + 1
    finally:
        discard_selection_set(doc, "MCP_BLOCK_COUNT")
    return counts


def listed_block(name: str, is_layout: bool) -> bool:
    """A definition the listing shows: not blank, not anonymous (*U12, *Model_Space), not a layout."""
    return bool(name.strip()) and not name.startswith("*") and not is_layout


def block_info(
    name: str,
    entity_count: int | None,
    is_xref: bool,
    path: str | None,
    dynamic: bool,
    tags: list[str],
    instances: dict[str, int] | None,
    include_unused: bool,
) -> dict[str, Any] | None:
    """One definition as autocad_list_blocks shows it, read over COM or by the plug-in (D-127).

    None when it is left out: not placed anywhere and include_unused is off.
    instances is None when the counts were not asked for.
    """
    info: dict[str, Any] = {"name": name, "entity_count": entity_count, "is_xref": is_xref}
    if is_xref:
        info["path"] = path
    info["dynamic"] = dynamic
    if tags:
        info["attribute_tags"] = tags
    if instances is not None:
        info["instances"] = instances.get(name.lower(), 0)
        if not include_unused and info["instances"] == 0:
            return None
    return info


def listed_blocks(blocks: Iterable[dict[str, Any] | None]) -> dict[str, Any]:
    kept = [info for info in blocks if info is not None]
    return {"count": len(kept), "blocks": sorted(kept, key=lambda item: item["name"].lower())}


def blocks_from_plugin(read: dict[str, Any], include_counts: bool, include_unused: bool) -> dict[str, Any]:
    """The listing from the plug-in's block_definitions (#194), built as the COM path builds it.

    ValueError when the answer is not one this server reads the same way as
    COM (a plug-in that ignored "counts", say): the tool then reads over COM.
    """
    definitions = read.get("definitions")
    if not isinstance(definitions, list) or (include_counts and not isinstance(read.get("instances"), list)):
        raise ValueError("an answer without its definitions, or without the counts asked for")
    instances: dict[str, int] | None = None
    if include_counts:
        instances = {}
        for name, count in read["instances"]:
            key = str(name).lower()
            instances[key] = instances.get(key, 0) + int(count)
    blocks = []
    for item in definitions:
        name = str(item["name"])
        if not listed_block(name, bool(item.get("layout", False))):
            continue
        is_xref = bool(item["xref"])
        blocks.append(
            block_info(
                name,
                int(item["count"]),
                is_xref,
                str(item["path"]) if is_xref else None,
                bool(item["dynamic"]),
                [str(tag) for tag in item["tags"]],
                instances,
                include_unused,
            )
        )
    return listed_blocks(blocks)


def _plugin_blocks(include_counts: bool, include_unused: bool) -> dict[str, Any] | None:
    """The listing read by the plug-in in one go (#194); None: read it over COM."""
    args: dict[str, Any] = {"filter": [[code, value] for code, value in filter_pairs("block")]}
    if include_counts:
        args["counts"] = True
    read = faster_read("block_definitions", args)
    if read is None:
        return None
    try:
        return blocks_from_plugin(read, include_counts, include_unused)
    except (TypeError, ValueError, KeyError):  # not an answer this server reads the same way as COM
        return None


@mcp.tool(
    name="autocad_list_blocks",
    **tool_meta("List Block Definitions", read_only=True, idempotent=True),
)
@tool_errors
async def autocad_list_blocks(
    include_counts: Annotated[
        bool,
        Field(
            default=True,
            description="Count how many times each block is placed in the drawing.",
        ),
    ] = True,
    include_unused: Annotated[
        bool,
        Field(
            default=False,
            description="Include block definitions that are not placed anywhere.",
        ),
    ] = False,
    contents: Annotated[
        str | None,
        Field(
            min_length=1,
            description=(
                "Say what is inside the block of this name ('VALVE*' for several): its parts counted "
                "by type, layer, colour and material, and the blocks nested in it. Only these blocks "
                "are then listed, placed or not."
            ),
        ),
    ] = None,
) -> str:
    """List the block definitions available in the drawing.

    Use this before autocad_insert_block to get exact names, and to see what
    attributes each block expects.

    Anonymous blocks (names starting with *) and layout blocks are always
    excluded — they are AutoCAD internals, not blocks a user would insert.

    Args:
        include_counts (bool): Count placed instances of each block.
        include_unused (bool): Include definitions with no instances.
        contents (Optional[str]): Name or wildcard of the blocks to look inside.

    Returns:
        str: JSON: {"count": int, "blocks": [{"name": str,
             "entity_count": int,           # entities in the definition
             "instances": int,              # times placed in the drawing
             "is_xref": bool,
             "dynamic": bool,               # a dynamic block
             "attribute_tags": [str],
             "path": str}]}                 # xrefs only
             With contents, each block also has "contents": {"parts": int,
             "by_type": {type: int}, "nested_blocks": {name: int}, "groups":
             [{"type", "layer", "color", "material", "count"}]}, where color and
             material are "ByLayer", "ByBlock" or the part's own.

    Examples:
        - Use when: "what blocks can I insert?"
        - Use when: "how many door blocks are in this drawing?"
        - Use when: "what is this block made of?" or "will a layer colour or
          material reach the parts inside?" -> contents='PUMP'.
    """

    def listing(include_unused: bool) -> dict[str, Any]:
        # Every placed block and every definition's items are looked at: the
        # plug-in reads them in one go; COM, a round trip each, only for an older one.
        listed = _plugin_blocks(include_counts, include_unused)
        if listed is not None:
            return listed
        doc = get_doc()
        instances = _count_by_effective_name(doc) if include_counts else None
        blocks = []
        for i in range(doc.Blocks.Count):
            block = doc.Blocks.Item(i)
            name = str(block.Name)
            # Blank names come in with some library drawings; nothing can insert them.
            is_layout = False
            if listed_block(name, False):
                try:
                    is_layout = bool(block.IsLayout)
                except BaseException as exc:  # noqa: BLE001
                    raise_if_busy(exc)
            if not listed_block(name, is_layout):
                continue

            entity_count: int | None
            try:
                entity_count = int(block.Count)
            except BaseException as exc:  # noqa: BLE001
                raise_if_busy(exc)
                entity_count = None
            path = None
            try:
                is_xref = bool(block.IsXRef)
                if is_xref:
                    path = str(block.Path)
            except BaseException as exc:  # noqa: BLE001
                raise_if_busy(exc)
                is_xref = False
            try:
                dynamic = bool(block.IsDynamicBlock)
            except BaseException as exc:  # noqa: BLE001
                raise_if_busy(exc)
                dynamic = False

            # Attribute definitions inside the block tell the caller which tags
            # autocad_insert_block can fill in.
            tags = []
            try:
                for j in range(int(block.Count)):
                    item = block.Item(j)
                    if str(item.ObjectName) == "AcDbAttributeDefinition":
                        tags.append(str(item.TagString))
            except BaseException as exc:  # noqa: BLE001
                raise_if_busy(exc)

            blocks.append(block_info(name, entity_count, is_xref, path, dynamic, tags, instances, include_unused))

        return listed_blocks(blocks)

    def work() -> dict[str, Any]:
        if contents is None:
            return listing(include_unused)
        found = [info for info in listing(True)["blocks"] if block_name_matches(contents, info["name"])]
        if not found:
            raise AutocadError(f"This drawing has no block called '{contents.strip()}'. autocad_list_blocks lists them.")
        return _with_contents(get_doc(), found)

    return dumps(await run(work))


_LEAST_ROOM = 1_500  # characters a block needs at least, to say what is in it


def _with_contents(doc: Any, blocks: list[dict[str, Any]]) -> dict[str, Any]:
    """The blocks with what is inside each, as many as one answer holds (#324)."""
    room, left, shown = Room(), MOST_PARTS_READ, []
    for info in blocks:
        if left <= 0 or room.left < _LEAST_ROOM or not room.take(info, 3):
            break
        if info["is_xref"]:
            info["contents"] = None
            info["contents_note"] = "An xref: its parts are in another drawing. Open that one to look inside."
        else:
            info["contents"], read = contents_of(doc.Blocks.Item(info["name"]), room, left)
            left -= read
        shown.append(info)
    answer: dict[str, Any] = {"count": len(blocks), "blocks": shown, "contents_note": FOLLOWS}
    if len(shown) < len(blocks):
        answer["size_note"] = (
            f"{len(blocks) - len(shown)} more blocks match and are not shown, so the answer stays readable. "
            "Name fewer at a time in 'contents'."
        )
    return answer


@mcp.tool(
    name="autocad_list_styles",
    **tool_meta("List Text And Dimension Styles", read_only=True, idempotent=True),
)
@tool_errors
async def autocad_list_styles() -> str:
    """List the drawing's text styles, dimension styles and loaded linetypes.

    Read this before adding annotation so new text and dimensions match what
    the drawing already uses, rather than defaulting to Standard.

    Returns:
        str: JSON: {"current_text_style": str, "current_dimension_style": str,
             "text_styles": [{"name": str, "font": str, "height": float,
                              "width_factor": float}],
             "dimension_styles": [str],
             "linetypes": [str]}

    Examples:
        - Use when: a text or dimension style is named in a standard and you
          need to know whether this drawing has it.
        - Use when: before autocad_create_styles, so you do not replace one
          that is already right.
    """

    def work() -> dict[str, Any]:
        doc = get_doc()

        text_styles = []
        for i in range(doc.TextStyles.Count):
            style = doc.TextStyles.Item(i)
            entry: dict[str, Any] = {"name": str(style.Name)}
            for key, getter in (
                ("font", lambda s=style: str(s.fontFile)),
                ("height", lambda s=style: round(float(s.Height), 6)),
                ("width_factor", lambda s=style: round(float(s.Width), 6)),
            ):
                try:
                    entry[key] = getter()
                except BaseException as exc:  # noqa: BLE001
                    raise_if_busy(exc)
            text_styles.append(entry)

        dim_styles = [
            str(doc.DimStyles.Item(i).Name) for i in range(doc.DimStyles.Count)
        ]
        linetypes = [
            str(doc.Linetypes.Item(i).Name) for i in range(doc.Linetypes.Count)
        ]

        result = {
            "text_styles": sorted(text_styles, key=lambda s: s["name"].lower()),
            "dimension_styles": sorted(dim_styles, key=str.lower),
            "linetypes": sorted(linetypes, key=str.lower),
        }
        try:
            result["current_text_style"] = str(doc.ActiveTextStyle.Name)
        except BaseException as exc:  # noqa: BLE001
            raise_if_busy(exc)
        try:
            result["current_dimension_style"] = str(doc.ActiveDimStyle.Name)
        except BaseException as exc:  # noqa: BLE001
            raise_if_busy(exc)
        return result

    return dumps(await run(work))
