"""Photometric lights: point, spot, web (IES) and distant (D-42).

AutoCAD's COM interface has no light object, and typing the LIGHT commands
means answering prompts that change between releases, so the Heron plug-in
makes the light through AutoCAD's .NET API: one Light object, every setting
written in one transaction.

A light drawn here can be turned into a block with autocad_make_block with the
rest of a fitting (a downlight's can and its light together): that tool copies
whatever objects it is given, lights included, and a light inside a block
still shines when the block is inserted.
"""

from __future__ import annotations

import math
import os
from typing import Annotated, Any, Literal

from pydantic import Field

from ..acad.render import (
    CONE_MAX_DEGREES,
    EXPOSURE_MAX,
    EXPOSURE_MIN,
    KELVIN_MAX,
    KELVIN_MIN,
    LIGHT_ACCURACY,
    RENDER_BY,
    RENDER_LEVELS_MAX,
    RENDER_MINUTES_MAX,
    RENDER_VARIABLES,
    SUN_YEAR_MAX,
    SUN_YEAR_MIN,
    WHITE_BALANCE_MAX,
    WHITE_BALANCE_MIN,
    check_rgb,
    julian_day,
    ms_after_midnight,
    parse_date,
    parse_time,
    render_quality_plan,
    same_way,
    sun_angle,
    timezone_code,
    timezone_offset,
    unit_vector,
)
from ..core.bridge import OLD_PLUGIN
from ..core.connection import get_doc, require_idle, run
from ..core.errors import AutocadError, OutcomeUnknown, com_message, raise_if_busy
from ..core.registry import dumps, mcp, tool_errors, tool_meta, undo_mark
from ..core.variants import set_variable
from ._shared import (
    COORDS_OPT,
    LAYER_OPT,
    before_after,
    in_plugin,
    plugin_created,
    plugin_read,
    ucs_for,
    world_coords,
    world_direction,
)

# What each intensity unit is, as the plug-in names AutoCAD's methods.
INTENSITY_METHOD = {"cd": "peak_intensity", "lm": "flux", "lux": "illuminance"}

LIGHTING_UNITS_WORDS = {
    0: "0 (generic lighting: the cd, lm and Kelvin values are ignored)",
    1: "1 (American photometric units, foot-candles)",
    2: "2 (international photometric units, lux)",
}


def lighting_units_warning(value: Any) -> str | None:
    """What to tell the modeller when LIGHTINGUNITS is not 2; None when it is."""
    try:
        units = int(value)
    except (TypeError, ValueError):
        return (
            "LIGHTINGUNITS could not be read, so it is not known whether these photometric "
            "values (cd, lm, Kelvin) will be used. Check it in AutoCAD; 2 is wanted."
        )
    if units == 2:
        return None
    said = LIGHTING_UNITS_WORDS.get(units, str(units))
    return (
        f"LIGHTINGUNITS is {said}. Lights here are set in international photometric units, so set "
        "LIGHTINGUNITS to 2 (type LIGHTINGUNITS in AutoCAD, or autocad_set_variable with the Admin "
        "padlock); until then the render will not light as asked."
    )


@mcp.tool(name="autocad_add_light", **tool_meta("Add A Light"))
@tool_errors
async def autocad_add_light(
    position: Annotated[
        list[float],
        Field(description="Where the lamp is, [x, y, z]. Give z: a downlight sits at ceiling height, e.g. [2400, 1800, 2950]."),
    ],
    intensity: Annotated[
        float,
        Field(gt=0, description="How bright: a number in intensity_unit. A 10 W LED downlight is about 800 lm; a 1 m cove strip about 400 lm."),
    ],
    kind: Annotated[
        Literal["point", "spot", "web", "distant"],
        Field(
            default="point",
            description=(
                "'point' shines all round (a bulb, a pendant), 'spot' a cone (a downlight, an "
                "up or down wall light), 'web' follows a maker's IES file (the most real "
                "downlight), 'distant' parallel rays from far off (sun, moonlight)."
            ),
        ),
    ] = "point",
    intensity_unit: Annotated[
        Literal["cd", "lm", "lux"] | None,
        Field(
            default=None,
            description="'lm' (lumens, as on the lamp box) or 'cd' (candela) for point, spot and web; 'lux' for distant. Omit: cd, or lux for distant.",
        ),
    ] = None,
    target: Annotated[
        list[float] | None,
        Field(default=None, description="The point a spot, web or distant light aims at, [x, y, z]. Give this or direction; omit both to aim straight down."),
    ] = None,
    direction: Annotated[
        list[float] | None,
        Field(default=None, description="Instead of target: the way it shines, e.g. [0, 0, 1] for an up-light, [0, 0, -1] down."),
    ] = None,
    kelvin: Annotated[
        float | None,
        Field(default=None, ge=KELVIN_MIN, le=KELVIN_MAX, description="Lamp colour temperature: 2700-3000 warm white, 4000 neutral, 6500 daylight. Omit for 3000 K unless rgb is given."),
    ] = None,
    rgb: Annotated[
        list[int] | None,
        Field(default=None, description="Instead of kelvin: a coloured light, [red, green, blue] 0-255, laid as a filter over a 6500 K daylight lamp."),
    ] = None,
    hotspot: Annotated[
        float,
        Field(default=44.0, gt=0, le=CONE_MAX_DEGREES, description="Spot only: the bright inner cone, in DEGREES across."),
    ] = 44.0,
    falloff: Annotated[
        float,
        Field(default=50.0, gt=0, le=CONE_MAX_DEGREES, description="Spot only: the outer cone where the light fades to nothing, in DEGREES across. At least the hotspot."),
    ] = 50.0,
    web_file: Annotated[
        str | None,
        Field(default=None, description="Web only: the maker's .ies photometric file, a full path on this PC."),
    ] = None,
    on: Annotated[bool, Field(default=True, description="Switched on. False keeps the light but dark.")] = True,
    shadows: Annotated[bool, Field(default=True, description="Casts shadows in a render.")] = True,
    name: Annotated[
        str | None,
        Field(default=None, description="The light's name as AutoCAD's light list shows it, e.g. 'LIVING-DL-01'. Omit for Pointlight1, Spotlight2..."),
    ] = None,
    layer: Annotated[str | None, LAYER_OPT] = None,
    coords: Annotated[str, COORDS_OPT] = "world",
) -> str:
    """Add a real photometric light (point, spot, web or distant) for a render.

    The lamp is set as a lighting designer would: brightness in lumens or
    candela, colour in Kelvin, the cone of a spot in degrees, or a maker's IES
    file. Put it inside a block with the fitting's geometry
    (autocad_make_block) and every insert of the fitting lights up.

    Lights only show in a render or a realistic visual style with default
    lighting off, and only as asked when LIGHTINGUNITS is 2: the tool reads
    LIGHTINGUNITS and warns when it is not.

    One undo step. Done by Heron's plug-in in AutoCAD (COM has no light).

    Args:
        position (list[float]): the lamp, [x, y, z].
        intensity (float): brightness in intensity_unit.
        kind (str): point, spot, web or distant.
        intensity_unit (Optional[str]): cd, lm or lux.
        target / direction (Optional[list[float]]): where it aims.
        kelvin / rgb: the light's colour.
        hotspot / falloff (float): a spot's cones, in degrees.
        web_file (Optional[str]): the .ies file for a web light.
        on (bool): switched on.
        shadows (bool): casts shadows.
        name (Optional[str]): the light's name.
        layer (Optional[str]): layer for the light, created if missing.
        coords (str): 'world' or 'ucs' for position, target and direction.

    Returns:
        str: JSON: {"created": true, "handle": str, "name": str, "kind": str,
             "intensity": float, "intensity_unit": str, "lighting_units": int,
             "verified": bool, "warning"?: str}

    Examples:
        - Use when: "put a 10 W warm white LED downlight over the dining
          table" — kind='spot', intensity=800, intensity_unit='lm',
          kelvin=3000, aimed straight down.
        - Use when: "add the up and down wall light on the gate pillar" — two
          spots, direction [0, 0, 1] and [0, 0, -1].
        - Use when: "use the Philips IES file for the bedroom downlights" —
          kind='web', web_file='C:/IES/philips-dl.ies'.
        - Use when: "add a light in the cove for a night render" — a point
          light every metre or so, or a glowing strip material
          (autocad_create_material with luminance).
        - Don't use when: the strip itself must glow in the picture — make a
          self-illuminated material with autocad_create_material and apply it.
        - Don't use when: the light is there and must be brighter, warmer or
          aimed elsewhere — autocad_change_light.
        - Don't use when: the light is already drawn and only needs copying —
          autocad_copy_entities, or make the fitting a block and
          autocad_insert_block.

    Error Handling:
        - A web light without a .ies file that exists is refused.
        - A falloff smaller than the hotspot is refused.
        - lux for a point, spot or web light, or cd / lm for a distant one, is
          refused: say which unit the number is in.
        - Needs the Heron plug-in 1.4.0 or newer in AutoCAD.
    """
    if len(position) != 3:
        raise AutocadError("position must be [x, y, z]: a light needs its height.")
    if target is not None and direction is not None:
        raise AutocadError("Give target or direction, not both.")
    for label, value in (("target", target), ("direction", direction)):
        if value is not None and len(value) != 3:
            raise AutocadError(f"{label} must be [x, y, z].")
    if kind == "point" and (target is not None or direction is not None):
        raise AutocadError("A point light shines all round and has no aim. Leave out target and direction, or use kind='spot'.")
    if kelvin is not None and rgb is not None:
        raise AutocadError("Give kelvin or rgb, not both.")
    colour = check_rgb(rgb, "rgb")

    unit = intensity_unit or ("lux" if kind == "distant" else "cd")
    if kind == "distant" and unit != "lux":
        raise AutocadError("A distant light is set in lux. Give intensity_unit='lux'.")
    if kind != "distant" and unit == "lux":
        raise AutocadError("A point, spot or web light is set in lm (lumens) or cd (candela), not lux.")

    if kind == "spot" and falloff < hotspot:
        raise AutocadError(
            f"The falloff ({falloff:g} degrees) must be at least the hotspot ({hotspot:g} degrees): "
            "the light fades out beyond the bright cone, not inside it."
        )

    web = None
    if kind == "web":
        if not web_file:
            raise AutocadError("A web light needs the maker's .ies file: give web_file.")
        web = os.path.normpath(os.path.abspath(os.path.expanduser(web_file.strip())))
        if not web.lower().endswith(".ies"):
            raise AutocadError(f"'{web}' is not an .ies file.")
        if not os.path.isfile(web):
            raise AutocadError(f"There is no file at '{web}'.")
    elif web_file:
        raise AutocadError("web_file is for kind='web' only.")

    label = name.strip() if name and name.strip() else None

    def work() -> dict[str, Any]:
        doc = get_doc()
        require_idle(doc)
        ucs = ucs_for(doc, coords)
        at = world_coords(position, ucs)
        args: dict[str, Any] = {
            "kind": kind,
            "position": at,
            "intensity": float(intensity),
            "intensity_method": INTENSITY_METHOD[unit],
            "on": bool(on),
            "shadows": bool(shadows),
            "name": label,
            "layer": layer,
        }
        if colour is not None:
            args["rgb"] = colour
        else:
            args["kelvin"] = float(kelvin if kelvin is not None else 3000.0)
        if kind != "point":
            if target is not None:
                aim = world_coords(target, ucs)
                unit_vector([a - b for a, b in zip(aim, at, strict=True)], "target - position")
            else:
                way = unit_vector(world_direction(direction or [0.0, 0.0, -1.0], ucs), "direction")
                aim = [a + b for a, b in zip(at, way, strict=True)]
            args["target"] = aim
        if kind == "spot":
            args["hotspot"] = math.radians(hotspot)
            args["falloff"] = math.radians(falloff)
        if web:
            args["web_file"] = web

        try:
            units = doc.GetVariable("LIGHTINGUNITS")
        except BaseException as exc:  # noqa: BLE001 - reported as unknown below
            raise_if_busy(exc)
            units = None
        payload = plugin_created(doc, in_plugin("add_light", args, "A light"))
        payload["intensity_unit"] = unit
        try:
            payload["lighting_units"] = int(units)
        except (TypeError, ValueError):
            payload["lighting_units"] = None
        warning = lighting_units_warning(units)
        if warning:
            payload["warning"] = (payload["warning"] + " " + warning) if payload.get("warning") else warning
        payload["note"] = (
            "Lights show in a render, or in the realistic visual style with default lighting "
            "off (DEFAULTLIGHTING 0). To light every fitting, make the light and the fitting "
            "one block with autocad_make_block."
        )
        return payload

    return dumps(await run(work))


# ---------------------------------------------------------------------------
# The lights in the drawing, the sun and the exposure (D-86, D-87)
#
# These tools set a render up; Heron has no tool that renders (D-87, #158). The
# modeller presses Render.
# ---------------------------------------------------------------------------

# Read with the lights, so one answer says why a render is dark.
LIGHTING_VARIABLES = (
    "DEFAULTLIGHTING",
    "LIGHTINGUNITS",
    "SUNSTATUS",
    "LATITUDE",
    "LONGITUDE",
    "TIMEZONE",
    "EXPVALUE",
    "EXPWHITEBALANCE",
)

OLD_LIGHT_LIST = (
    "The Heron plug-in in this AutoCAD gives no aim, filter colour or shadow setting for the lights. "
    "Update Heron and restart AutoCAD to see them."
)

DEFAULT_LIGHTING_ON = (
    "Default lighting is on (DEFAULTLIGHTING 1), so the viewport shows AutoCAD's own two lights, "
    "not these lights or the sun. Turn it off with autocad_switch_lights(default_lighting=false)."
)

NO_EXPOSURE_VARIABLE = (
    "This AutoCAD did not answer for {name}, so the exposure cannot be set from the chat here. "
    "Set it in the Render Environment & Exposure palette (type RENDEREXPOSURE). Nothing was changed."
)

PRESS_RENDER = "This does not render: press Render in AutoCAD (Visualize tab) when the view looks right."


def _read_var(doc: Any, name: str) -> Any:
    try:
        return doc.GetVariable(name)
    except BaseException as exc:  # noqa: BLE001 - a variable this AutoCAD lacks reads as None
        raise_if_busy(exc)
        return None


def _number(value: Any) -> float | None:
    try:
        return round(float(value), 6)
    except (TypeError, ValueError):
        return None


def _whole(value: Any) -> int | None:
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def _flag(value: Any) -> bool | None:
    whole = _whole(value)
    return None if whole is None else bool(whole)


def _clock(text: Any) -> tuple[int, int, int] | None:
    """'10:30:00' as (hour, minute, second), or None."""
    try:
        parts = [int(p) for p in str(text).split(":")]
    except ValueError:
        return None
    if len(parts) == 2:
        parts.append(0)
    return (parts[0], parts[1], parts[2]) if len(parts) == 3 else None


def sun_summary(sun: dict[str, Any] | None, variables: dict[str, Any]) -> dict[str, Any]:
    """The sun as one answer: on or off and the place from the variables, the date and time from its object.

    ``dxf`` is what the SUN object's groups 91 (Julian day) and 92 (ms after
    midnight) should hold for that date and time, so a live check can compare.
    """
    out: dict[str, Any] = {
        "on": _flag(variables.get("SUNSTATUS")),
        "latitude": _number(variables.get("LATITUDE")),
        "longitude": _number(variables.get("LONGITUDE")),
        "timezone": _whole(variables.get("TIMEZONE")),
        "utc_offset": timezone_offset(variables.get("TIMEZONE")),
    }
    if not sun:
        return out
    if out["on"] is None:
        out["on"] = sun.get("on")
    elif sun.get("on") is not None and bool(sun["on"]) != out["on"]:
        out["sun_object_on"] = bool(sun["on"])
    for key in ("date", "time", "daylight_saving", "azimuth", "altitude"):
        if key in sun:
            out[key] = sun[key]
    clock = _clock(sun.get("time"))
    angle = _worked_out(sun, out)
    if angle is not None and not same_way((out.get("azimuth"), out.get("altitude")), angle):
        # AutoCAD answers with the angles its sun object holds, and it had not worked them out: 30 and 60 for
        # every date, time and place (live, 2026-12-26).
        out["azimuth"], out["altitude"] = angle
        out["angle_from"] = SUN_WORKED_OUT
    try:
        year, month, day = parse_date(str(sun.get("date")))
        if clock is not None:
            out["dxf"] = {
                "91_julian_day": julian_day(year, month, day),
                "92_ms_after_midnight": ms_after_midnight(*clock),
            }
    except AutocadError:
        pass
    return out


SUN_WORKED_OUT = "worked out by Heron from the date, time and place: AutoCAD had not worked out its own yet"


def _worked_out(sun: dict[str, Any], place: dict[str, Any]) -> tuple[float, float] | None:
    """Where the sun stands, from its date, time and place; None when one of them is not known."""
    clock = _clock(sun.get("time"))
    if clock is None or None in (place["latitude"], place["longitude"], place["utc_offset"]):
        return None
    try:
        day = parse_date(str(sun.get("date")))
    except AutocadError:
        return None
    hours = ms_after_midnight(*clock) / 3_600_000 - place["utc_offset"] - (1 if sun.get("daylight_saving") else 0)
    return sun_angle(day, hours, place["latitude"], place["longitude"])


NO_SUN_ANGLE = (
    "The sun's azimuth and altitude are left out: {why}. autocad_list_lights gives them."
)
# What moves the sun in the sky: when none of these changed, the same angle is the right one.
SUN_MOVERS = ("date", "time", "daylight_saving")


def _with_true_angle(
    set_sun: dict[str, Any] | None, was: dict[str, Any] | None, now: dict[str, Any] | None, moved_place: bool, why: str | None
) -> tuple[dict[str, Any] | None, str | None]:
    """The sun after the change, and why its angle is missing when it is (#321).

    The angle in ``set_sun``'s own report is never used: AutoCAD gave the one
    from before the change there. ``now`` is a separate read once the change is
    in; an angle that is still exactly the one in ``was``, though the sun moved,
    may be old too, so it is left out as well.
    """
    if not now:
        kept = {k: v for k, v in (set_sun or {}).items() if k not in ("azimuth", "altitude", "on")}
        return kept or None, f"the sun could not be read again after the change ({why or 'no sun was found'})"
    if "azimuth" not in now or "altitude" not in now:
        return now, "Heron in AutoCAD did not give them"
    moved = moved_place or any((was or {}).get(k) != now.get(k) for k in SUN_MOVERS)
    if was and moved and all(was.get(k) == now[k] for k in ("azimuth", "altitude")):
        return {k: v for k, v in now.items() if k not in ("azimuth", "altitude")}, (
            "AutoCAD still gave the angle from before the change"
        )
    return now, None


def light_summary(report: dict[str, Any], variables: dict[str, Any]) -> dict[str, Any]:
    """What autocad_list_lights answers: the lights, the sun, default lighting and the exposure."""
    lights = [dict(row) for row in (report.get("lights") or [])]
    lit = sum(1 for row in lights if row.get("on"))
    in_blocks = sum(1 for row in lights if row.get("block"))
    payload: dict[str, Any] = {
        "count": len(lights),
        "on": lit,
        "off": len(lights) - lit,
        "in_model_space": len(lights) - in_blocks,
        "in_blocks": in_blocks,
        "lights": lights,
        "default_lighting": _flag(variables.get("DEFAULTLIGHTING")),
        "lighting_units": _whole(variables.get("LIGHTINGUNITS")),
        "sun": sun_summary(report.get("sun"), variables),
        "exposure": {
            "exposure": _number(variables.get("EXPVALUE")),
            "white_balance": _number(variables.get("EXPWHITEBALANCE")),
        },
    }
    if lights and not any("shadows" in row for row in lights):
        payload["note"] = OLD_LIGHT_LIST
    if not report.get("sun") and report.get("sun_note"):
        payload["sun"]["note"] = report["sun_note"]
    if payload["exposure"]["exposure"] is None:
        payload["exposure"]["note"] = (
            "EXPVALUE did not answer: this AutoCAD may keep the exposure only in the Render "
            "Environment & Exposure palette (RENDEREXPOSURE)."
        )
    warnings: list[str] = []
    if payload["default_lighting"]:
        warnings.append(DEFAULT_LIGHTING_ON)
    if lights:
        units = lighting_units_warning(variables.get("LIGHTINGUNITS"))
        if units:
            warnings.append(units)
        if lit == 0 and not payload["sun"].get("on"):
            warnings.append("Every light is off and so is the sun: a render will be dark.")
    if warnings:
        payload["warning"] = " ".join(warnings)
    return payload


def _set_var(doc: Any, name: str, value: Any, done: list[str], not_set: list[str]) -> None:
    try:
        set_variable(doc, name, value)
    except BaseException as exc:  # noqa: BLE001 - one refusal is said, the rest still go
        raise_if_busy(exc)
        not_set.append(f"{name} ({com_message(exc)})")
    else:
        done.append(name)


def _refuse_none_took(asked: list[str], done: list[str], not_set: list[str], before: dict[str, Any], now: dict[str, Any]) -> None:
    """Refuse when AutoCAD took not one of the variables asked for: an answer with "not_set" alone read as DONE (#402)."""
    refused = {item.split(" (", 1)[0] for item in not_set}
    same = all(name not in done or (before.get(name) is not None and _number(before[name]) == _number(now.get(name)))
               for name in asked)  # fmt: skip
    if asked and refused.issuperset(asked) and same:
        raise AutocadError(f"AutoCAD would not take what was asked: {'; '.join(not_set)}. Nothing was changed.")


def _like(before: Any, value: float) -> Any:
    """A number in the type the variable already holds: AutoCAD keeps some as whole numbers."""
    if isinstance(before, int) and not isinstance(before, bool):
        return int(round(value))
    return float(value)


@mcp.tool(name="autocad_list_lights", **tool_meta("List The Lights", read_only=True, idempotent=True))
@tool_errors
async def autocad_list_lights() -> str:
    """Every light in the drawing with on / off and brightness, plus the sun, default lighting and exposure.

    Like AutoCAD's Lights in Model palette, from the chat: each light's
    handle, name, kind (point, spot, web, distant), on or off, intensity and
    its unit (cd, lm, lux), colour in Kelvin, shadows, layer and position. A
    spot or web light shows the target it aims at; a distant light has no
    place, only the direction it shines. A value AutoCAD does not give is left
    out. Lights inside a block definition are listed too, with the block's name
    and how many inserts it has (their points are the block's own): switching
    one switches it in every insert.

    It also says why a render may be dark: default lighting on, every light
    off, LIGHTINGUNITS not 2, and the sun's on / off, date, time and place.

    Changes nothing. Done by Heron's plug-in (COM has no light object).

    Returns:
        str: JSON: {"count", "on", "off", "in_model_space", "in_blocks",
             "lights": [{"handle", "name", "kind", "on", "intensity",
             "intensity_unit", "kelvin"?, "lamp_preset"?, "filter_rgb"?,
             "shadows"?, "layer", "position"?, "target"?, "targeted"?: false,
             "direction"?, "block"?, "inserts"?}],
             "default_lighting": bool, "lighting_units": int,
             "sun": {"on", "date", "time", "daylight_saving", "latitude",
             "longitude", "timezone", "utc_offset", "azimuth", "altitude",
             "angle_from"?: str (Heron worked the angle out), "dxf"}, "exposure": {"exposure", "white_balance"},
             "warning"?: str}

    Examples:
        - Use when: "which lights are on in the villa?" — before a night render.
        - Use when: "why is my render black?" — it names default lighting,
          lights off or the sun.
        - Use when: "what is the sun set to?" — date, time and place.
        - Use when: "where do the distant lights aim?" — each one's direction.
        - Don't use when: you want to switch them — autocad_switch_lights.
        - Don't use when: you want a new light — autocad_add_light.
        - Don't use when: you want one brighter or aimed elsewhere —
          autocad_change_light.

    Error Handling:
        - Needs the Heron plug-in with the list_lights operation; an older one
          says it does not have it.
        - A variable this AutoCAD does not have reads as null.
    """

    def work() -> dict[str, Any]:
        doc = get_doc()
        report = in_plugin("list_lights", {}, "Listing the lights", changes=False)
        variables = {name: _read_var(doc, name) for name in LIGHTING_VARIABLES}
        return light_summary(report, variables)

    return dumps(await run(work))


@mcp.tool(name="autocad_switch_lights", **tool_meta("Switch Lights, Sun And Default Lighting", idempotent=True))
@tool_errors
async def autocad_switch_lights(
    turn_on: Annotated[
        list[str] | None,
        Field(default=None, description="Lights to switch on, by name or handle from autocad_list_lights. A name that is in several blocks switches all of them."),
    ] = None,
    turn_off: Annotated[
        list[str] | None,
        Field(default=None, description="Lights to switch off, by name or handle."),
    ] = None,
    all_lights: Annotated[
        Literal["on", "off"] | None,
        Field(default=None, description="Every light in the drawing on, or every one off. Instead of turn_on / turn_off."),
    ] = None,
    sun: Annotated[
        bool | None,
        Field(default=None, description="The sun on (true) or off (false), as SUNSTATUS. Off for a night render."),
    ] = None,
    default_lighting: Annotated[
        bool | None,
        Field(default=None, description="AutoCAD's default lighting on or off (DEFAULTLIGHTING). Off, so the viewport shows your lights and the sun."),
    ] = None,
) -> str:
    """Switch lights on or off, and the sun and AutoCAD's default lighting, like the Lights in Model palette.

    Name the lights or give their handles (autocad_list_lights lists them), or
    switch all of them at once. A light inside a block definition switches in
    every insert of that block. If one name is not found nothing is switched,
    and the answer lists the lights there are.

    The sun (SUNSTATUS) and default lighting (DEFAULTLIGHTING) are plain
    variables of the current viewport; default lighting is switched first, so
    turning the sun on with default lighting off asks AutoCAD nothing.

    One undo step. It does not render: press Render in AutoCAD.

    Args:
        turn_on / turn_off (Optional[list[str]]): lights by name or handle.
        all_lights (Optional[str]): 'on' or 'off' for every light.
        sun (Optional[bool]): the sun on or off.
        default_lighting (Optional[bool]): default lighting on or off.

    Returns:
        str: JSON: {"changed": int, "lights": [{"handle", "name", "on", ...}],
             "set": [str], "sun": bool, "default_lighting": bool,
             "not_set"?: [str], "warning"?: str}

    Examples:
        - Use when: "night render: sun off, default lighting off, all the
          downlights on" — sun=false, default_lighting=false, all_lights='on'.
        - Use when: "turn off the pendant over the dining table" —
          turn_off=['DINING-PENDANT'].
        - Use when: "daylight render only" — all_lights='off', sun=true,
          default_lighting=false.
        - Don't use when: the light is too bright, the wrong colour or badly
          aimed — autocad_change_light changes it; this only switches.
        - Don't use when: you want the sun's date and time — autocad_set_sun.

    Error Handling:
        - A light name that is not in the drawing refuses the whole switch and
          lists the names there are; nothing is changed.
        - A light on a locked layer refuses the switch: unlock the layer.
        - A variable AutoCAD refuses is in "not_set"; the rest are set. When
          nothing at all was taken, the answer is an error.
    """
    lights_asked = bool(turn_on or turn_off or all_lights)
    if not lights_asked and sun is None and default_lighting is None:
        raise AutocadError("Nothing to switch. Give turn_on, turn_off, all_lights, sun or default_lighting.")
    if all_lights and (turn_on or turn_off):
        raise AutocadError("Give all_lights or the lights by name, not both.")
    both = sorted({w.strip().lower() for w in turn_on or []} & {w.strip().lower() for w in turn_off or []} - {""})
    if both:
        raise AutocadError(f"{', '.join(both)} cannot be switched both on and off. Say which.")

    def work() -> dict[str, Any]:
        doc = get_doc()
        require_idle(doc)
        done: list[str] = []
        not_set: list[str] = []
        report: dict[str, Any] = {}
        asked_for = [name for name, value in (("DEFAULTLIGHTING", default_lighting), ("SUNSTATUS", sun)) if value is not None]
        was = {name: _read_var(doc, name) for name in asked_for}
        with undo_mark(doc):
            if lights_asked:
                args: dict[str, Any] = {"all": all_lights}
                if turn_on:
                    args["on"] = [str(w) for w in turn_on]
                if turn_off:
                    args["off"] = [str(w) for w in turn_off]
                report = in_plugin("switch_lights", args, "Switching lights")
            # Default lighting first: the sun is then switched on in a viewport
            # that already shows user lighting.
            if default_lighting is not None:
                _set_var(doc, "DEFAULTLIGHTING", 1 if default_lighting else 0, done, not_set)
            if sun is not None:
                _set_var(doc, "SUNSTATUS", 1 if sun else 0, done, not_set)
            try:  # inside the mark: a regen after it is an undo step of its own (D-196)
                doc.Regen(1)  # acAllViewports: a light inside a block shows its new state in every insert
            except BaseException:  # noqa: BLE001 - the switch is done either way
                pass

        payload: dict[str, Any] = {
            "changed": int(report.get("changed", 0)),
            "lights": report.get("lights", []),
            "set": done,
            "sun": _flag(_read_var(doc, "SUNSTATUS")),
            "default_lighting": _flag(_read_var(doc, "DEFAULTLIGHTING")),
        }
        for name, asked, now in (("SUNSTATUS", sun, payload["sun"]), ("DEFAULTLIGHTING", default_lighting, payload["default_lighting"])):
            if asked is not None and name in done and now is not None and now != asked:
                not_set.append(f"{name} (it reads {int(now)} after being set to {int(asked)})")
        if not lights_asked:
            _refuse_none_took(asked_for, done, not_set, was, {name: _read_var(doc, name) for name in asked_for})
        if not_set:
            payload["not_set"] = not_set
        if payload["default_lighting"]:
            payload["warning"] = DEFAULT_LIGHTING_ON
        payload["note"] = PRESS_RENDER
        return payload

    return dumps(await run(work))


NEW_PLUGIN_FOR_LIGHTS = (
    "Changing a light that is already in the drawing needs a newer Heron plug-in than the one in this "
    "AutoCAD. Update Heron and restart AutoCAD, then try again. Nothing was changed."
)

# The facts of a light a change can move, in the order the answer lists them.
LIGHT_FACTS = (
    "intensity", "intensity_unit", "kelvin", "lamp_preset", "filter_rgb",
    "position", "target", "targeted", "direction", "shadows",
)  # fmt: skip
WHITE = [255, 255, 255]
# The plug-in gives Kelvin to 3 decimals and the rest to 6 or 9: no closer than it is told.
FACT_WITHIN = {"kelvin": 1e-3}


def _light_fact(row: dict[str, Any], fact: str) -> Any:
    """One fact of a light; a filter that is not listed is a white one, a target grip that is not is there."""
    default = {"filter_rgb": WHITE, "targeted": True}.get(fact)
    return row.get(fact, default)


def _alike(a: Any, b: Any, within: float = 1e-6) -> bool:
    if isinstance(a, bool) or isinstance(b, bool) or a is None or b is None or isinstance(a, str) or isinstance(b, str):
        return a == b
    if isinstance(a, (list, tuple)) and isinstance(b, (list, tuple)):
        return len(a) == len(b) and all(_alike(x, y, within) for x, y in zip(a, b, strict=True))
    return abs(float(a) - float(b)) <= within + 1e-9 * max(abs(float(a)), abs(float(b)))


def light_rows(changed: list[dict[str, Any]], now: dict[str, dict[str, Any]]) -> list[dict[str, Any]]:
    """Each value the change moved, old and new, one row per light and value."""
    rows = []
    for item in changed:
        before = item.get("before") or {}
        handle = str(before.get("handle", ""))
        after = now.get(handle) or item.get("after") or {}
        for fact in LIGHT_FACTS:
            old, new = _light_fact(before, fact), _light_fact(after, fact)
            if not _alike(old, new):
                rows.append({"handle": handle, "property": fact, "from": old, "to": new})
    return rows


def _asked_facts(args: dict[str, Any], kind: str) -> dict[str, Any]:
    """What the light's own facts must read after the change, from what was sent to the plug-in."""
    asked = {
        "intensity": args.get("intensity"), "kelvin": args.get("kelvin"),
        "filter_rgb": args.get("rgb"), "shadows": args.get("shadows"),
    }  # fmt: skip
    if kind == "distant":
        asked["direction"] = args.get("direction")
        if args.get("target") is not None and args.get("position") is not None:
            asked["direction"] = unit_vector([a - b for a, b in zip(args["target"], args["position"], strict=True)], "target - position")
    else:
        asked.update(position=args.get("position"), target=args.get("target"))
    return {fact: value for fact, value in asked.items() if value is not None}


def lights_not_taken(changed: list[dict[str, Any]], now: dict[str, dict[str, Any]], args: dict[str, Any]) -> list[str]:
    """What reads back different from what was asked for, or from what the plug-in wrote, light by light."""
    wrong = []
    for item in changed:
        wrote = dict(item.get("after") or {})
        wrote.update(_asked_facts(args, str(wrote.get("kind"))))
        handle = str(wrote.get("handle", ""))
        found = now.get(handle)
        if found is None:
            wrong.append(f"{wrote.get('name') or handle} is not in the light list")
            continue
        for fact in LIGHT_FACTS:
            want, got = _light_fact(wrote, fact), _light_fact(found, fact)
            if not _alike(want, got, FACT_WITHIN.get(fact, 1e-6)):
                wrong.append(f"{wrote.get('name') or handle}: {fact} was set to {want} and reads {got}")
    return wrong


@mcp.tool(name="autocad_change_light", **tool_meta("Change A Light", idempotent=True))
@tool_errors
async def autocad_change_light(
    lights: Annotated[
        list[str],
        Field(min_length=1, description="The lights to change, by name or handle from autocad_list_lights. A name that is in several blocks changes all of them."),
    ],
    intensity: Annotated[
        float | None,
        Field(default=None, gt=0, description="New brightness, a number in the light's own unit unless intensity_unit is given."),
    ] = None,
    intensity_unit: Annotated[
        Literal["cd", "lm", "lux"] | None,
        Field(default=None, description="Only with intensity: 'lm' or 'cd' for point, spot and web, 'lux' for distant. Omit to keep the light's unit."),
    ] = None,
    kelvin: Annotated[
        float | None,
        Field(default=None, ge=KELVIN_MIN, le=KELVIN_MAX, description="New lamp colour temperature: 2700-3000 warm white, 4000 neutral, 6500 daylight. A filter colour the light has stays."),
    ] = None,
    rgb: Annotated[
        list[int] | None,
        Field(default=None, description="New filter colour over the lamp, [red, green, blue] 0-255; [255, 255, 255] takes the filter off. For the colour autocad_add_light's rgb gives, pass kelvin=6500 too."),
    ] = None,
    target: Annotated[
        list[float] | None,
        Field(default=None, description="New point to aim at, [x, y, z], for a spot or web light. For a distant light give position too, or use direction."),
    ] = None,
    direction: Annotated[
        list[float] | None,
        Field(default=None, description="Instead of target: the way it shines, e.g. [0, 0, -1] down or [1, 1, -1] from the south-west."),
    ] = None,
    position: Annotated[
        list[float] | None,
        Field(default=None, description="New place of the lamp, [x, y, z]; one light only. It goes on aiming at the same point."),
    ] = None,
    shadows: Annotated[bool | None, Field(default=None, description="Cast shadows in a render (true) or not (false).")] = None,
    coords: Annotated[str, COORDS_OPT] = "world",
) -> str:
    """Change a light that is already there: brightness, colour, aim, place or shadows.

    Only what you pass changes. The lights are named as in
    autocad_switch_lights, and if one is not found nothing changes. The answer
    gives every value before and after, read again from AutoCAD once the change
    is in. To make a light "twice as strong", read its intensity with
    autocad_list_lights first.

    A light inside a block changes in every insert of that block; its place
    and aim are the block's own, so those are refused here.

    One undo step. It does not render: press Render in AutoCAD.

    Args:
        lights (list[str]): lights by name or handle.
        intensity (Optional[float]) / intensity_unit (Optional[str]): brightness.
        kelvin (Optional[float]) / rgb (Optional[list[int]]): lamp and filter colour.
        target / direction (Optional[list[float]]): where it aims.
        position (Optional[list[float]]): where the lamp is.
        shadows (Optional[bool]): casts shadows.
        coords (str): 'world' or 'ucs' for position, target and direction.

    Returns:
        str: JSON: {"changed": int, "lights": [as in autocad_list_lights],
             "before_after": [{"handle", "property", "from", "to"}],
             "warning"?: str, "note": str}

    Examples:
        - Use when: "make the south-west light stronger" — intensity=45000.
        - Use when: "the downlights are too yellow, make them 4000 K" —
          kelvin=4000.
        - Use when: "aim the spot at the painting" — target.
        - Use when: "no shadows from the fill light" — shadows=false.
        - Don't use when: it only needs switching on or off —
          autocad_switch_lights.
        - Don't use when: there is no such light yet — autocad_add_light.
        - Don't use when: the whole picture is too dark —
          autocad_set_render_exposure.

    Error Handling:
        - lux for a point, spot or web light, or cd / lm for a distant one, is
          refused; so is an aim for a point light, and a place for a distant
          one on its own. All of the lights change, or none.
        - If a value reads back different from what was set, the answer is
          "Outcome unknown" and says both.
        - A light on a locked layer refuses the change: unlock the layer.
        - Done by Heron's plug-in in AutoCAD; an older one is told to update.
    """
    named = [str(w).strip() for w in lights if str(w).strip()]
    if not named:
        raise AutocadError("Say which lights to change, by name or handle (autocad_list_lights lists them).")
    if all(v is None for v in (intensity, kelvin, rgb, target, direction, position, shadows)):
        if intensity_unit is not None:
            raise AutocadError("intensity_unit needs the new intensity with it: a number in that unit.")
        raise AutocadError("Say what to change: intensity, kelvin, rgb, target, direction, position or shadows.")
    if intensity_unit is not None and intensity is None:
        raise AutocadError("intensity_unit needs the new intensity with it: a number in that unit.")
    if target is not None and direction is not None:
        raise AutocadError("Give target or direction, not both.")
    for label, value in (("target", target), ("direction", direction), ("position", position)):
        if value is not None and len(value) != 3:
            raise AutocadError(f"{label} must be [x, y, z].")
    colour = check_rgb(rgb, "rgb")

    def work() -> dict[str, Any]:
        doc = get_doc()
        require_idle(doc)
        ucs = ucs_for(doc, coords)
        args: dict[str, Any] = {
            "lights": named,
            "intensity": None if intensity is None else float(intensity),
            "intensity_method": INTENSITY_METHOD[intensity_unit] if intensity_unit else None,
            "kelvin": None if kelvin is None else float(kelvin),
            "rgb": colour,
            "position": None if position is None else world_coords(position, ucs),
            "target": None if target is None else world_coords(target, ucs),
            "direction": None if direction is None else unit_vector(world_direction(direction, ucs), "direction"),
            "shadows": shadows,
        }
        try:
            with undo_mark(doc):
                report = in_plugin("change_light", args, "Changing a light")
                changed = [dict(item) for item in report.get("lights") or []]
                read, why = plugin_read("list_lights")
                now = {str(row.get("handle")): dict(row) for row in (read or {}).get("lights") or []}
                after = [now.get(str((item.get("after") or {}).get("handle"))) or item.get("after") or {} for item in changed]
                if any(row.get("block") for row in after):
                    try:  # inside the mark: a regen after it is an undo step of its own (D-196)
                        doc.Regen(1)  # acAllViewports: the light shows its new state in every insert
                    except BaseException:  # noqa: BLE001 - the change is done either way
                        pass
        except AutocadError as exc:
            if str(exc) == OLD_PLUGIN or "does not have the operation" in str(exc):
                raise AutocadError(NEW_PLUGIN_FOR_LIGHTS) from exc
            raise
        if read is not None:
            wrong = lights_not_taken(changed, now, args)
            if wrong:
                raise OutcomeUnknown(
                    "Outcome unknown: the change was written, but it reads back different: " + "; ".join(wrong)
                    + ". Look at autocad_list_lights."
                )
        payload: dict[str, Any] = {"changed": len(changed), "lights": after}
        payload.update(before_after(light_rows(changed, now)))
        warnings: list[str] = []
        if read is None:
            warnings.append(f"The change was made, but the lights could not be read again afterwards ({why}). Check with autocad_list_lights.")
        if changed and (intensity is not None or kelvin is not None or colour is not None):
            units = lighting_units_warning(_read_var(doc, "LIGHTINGUNITS"))
            if units:
                warnings.append(units)
        filtered = [str(row.get("name") or row.get("handle")) for row in after if row.get("filter_rgb")]
        if kelvin is not None and colour is None and filtered:
            warnings.append(
                f"{', '.join(filtered)} still has a filter colour over the lamp, so it will not look like a plain "
                f"{kelvin:g} K white; rgb=[255, 255, 255] takes the filter off."
            )
        if warnings:
            payload["warning"] = " ".join(warnings)
        payload["note"] = PRESS_RENDER
        return payload

    return dumps(await run(work))


@mcp.tool(name="autocad_set_sun", **tool_meta("Set The Sun's Date, Time And Place"))
@tool_errors
async def autocad_set_sun(
    date: Annotated[
        str | None,
        Field(default=None, description="The day, as year-month-day, e.g. '2026-06-21' (midsummer) or '2026-12-21'."),
    ] = None,
    time: Annotated[
        str | None,
        Field(default=None, description="The clock time at the site, 24-hour, e.g. '10:30' or '16:45'."),
    ] = None,
    latitude: Annotated[
        float | None,
        Field(default=None, ge=-90, le=90, description="Degrees, north positive: Doha 25.29, Dubai 25.20, Kochi 9.93."),
    ] = None,
    longitude: Annotated[
        float | None,
        Field(default=None, ge=-180, le=180, description="Degrees, east of Greenwich positive: Doha 51.53, Dubai 55.27, Kochi 76.27."),
    ] = None,
    utc_offset: Annotated[
        float | None,
        Field(default=None, description="The site's time zone in hours from UTC: Qatar 3, UAE 4, India 5.5. Sets TIMEZONE."),
    ] = None,
    daylight_saving: Annotated[
        bool | None,
        Field(default=None, description="Whether the clock time is summer time. The Gulf and India have none: false."),
    ] = None,
    on: Annotated[
        bool | None,
        Field(default=None, description="Switch the sun on (true) or off (false) too, as SUNSTATUS."),
    ] = None,
) -> str:
    """Set the sun for a daylight render: the date, the clock time and the place, then read them back.

    The place is the drawing's LATITUDE, LONGITUDE and TIMEZONE; the date and
    time live on the current model viewport's sun, which Heron's plug-in sets
    (AutoCAD has no variable for them). Only what is given changes: a time on
    its own keeps the sun's date. The answer is read back from AutoCAD once the
    change is in, with the sun's azimuth and altitude as AutoCAD works them out;
    if they cannot be read again they are left out, never given from before.

    One undo step. It does not render: press Render in AutoCAD.

    Args:
        date (Optional[str]): 'YYYY-MM-DD'.
        time (Optional[str]): 'HH:MM', 24-hour, at the site.
        latitude / longitude (Optional[float]): the site, in degrees.
        utc_offset (Optional[float]): the time zone, hours from UTC.
        daylight_saving (Optional[bool]): summer time.
        on (Optional[bool]): the sun on or off.

    Returns:
        str: JSON: {"set": [str], "sun_made": bool, "sun": {"on", "date",
             "time", "daylight_saving", "latitude", "longitude", "timezone",
             "utc_offset", "azimuth"?, "altitude"?, "angle_from"?,
             "angle_note"?, "dxf"},
             "not_set"?: [str], "warning"?: str}

    Examples:
        - Use when: "set the sun for Doha, 21 June at 10 in the morning" —
          date='2026-06-21', time='10:00', latitude=25.29, longitude=51.53,
          utc_offset=3.
        - Use when: "make it late afternoon" — time='16:30' only; the date
          and place stay.
        - Use when: "turn the sun on for the daylight render" — on=true (and
          autocad_switch_lights(default_lighting=false)).
        - Don't use when: you only want to know what it is set to —
          autocad_list_lights reads the sun too.
        - Don't use when: it is a night render — autocad_switch_lights(sun=false).

    Error Handling:
        - A date or time that does not exist, or a UTC offset that is not a
          time zone, is refused before anything changes.
        - It works on the Model tab only: a layout is refused.
        - If the sun's date is refused after the place was set, the place is
          put back as it was, so nothing is changed; if it will not go back,
          the answer is "Outcome unknown" and names what stayed.
    """
    if latitude is not None and not -90 <= latitude <= 90:
        raise AutocadError("The latitude must be -90 to 90 degrees, north positive.")
    if longitude is not None and not -180 <= longitude <= 180:
        raise AutocadError("The longitude must be -180 to 180 degrees, east positive.")
    dated = parse_date(date) if date is not None else None
    if dated and not SUN_YEAR_MIN <= dated[0] <= SUN_YEAR_MAX:
        raise AutocadError(f"The sun's year must be {SUN_YEAR_MIN}-{SUN_YEAR_MAX}. Nothing was changed.")
    timed = parse_time(time) if time is not None else None
    zone = timezone_code(float(utc_offset)) if utc_offset is not None else None
    if all(v is None for v in (dated, timed, latitude, longitude, zone, daylight_saving, on)):
        raise AutocadError("Nothing to set. Give a date, time, latitude, longitude, utc_offset, daylight_saving or on.")

    sun_args: dict[str, Any] = {}
    if dated:
        sun_args.update(year=dated[0], month=dated[1], day=dated[2])
    if timed:
        sun_args.update(hour=timed[0], minute=timed[1])
    if daylight_saving is not None:
        sun_args["daylight_saving"] = bool(daylight_saving)
    place: dict[str, Any] = {}
    if latitude is not None:
        place["LATITUDE"] = float(latitude)
    if longitude is not None:
        place["LONGITUDE"] = float(longitude)
    if zone is not None:
        place["TIMEZONE"] = zone

    def work() -> dict[str, Any]:
        doc = get_doc()
        require_idle(doc)
        if _whole(_read_var(doc, "TILEMODE")) == 0:
            raise AutocadError("The sun belongs to the model: switch to the Model tab, then ask again. Nothing was changed.")
        done: list[str] = []
        not_set: list[str] = []
        report: dict[str, Any] = {}
        was: dict[str, Any] | None = None
        place_was = {name: _read_var(doc, name) for name in place}
        on_was = {"SUNSTATUS": _read_var(doc, "SUNSTATUS")} if on is not None else {}
        if sun_args or place:
            read, _ = plugin_read("list_lights")
            was = (read or {}).get("sun")
        with undo_mark(doc):
            for name, value in place.items():
                _set_var(doc, name, value, done, not_set)
            if sun_args:
                try:
                    report = in_plugin("set_sun", sun_args, "Setting the sun's date and time")
                except AutocadError as exc:
                    if done:
                        raise _place_after_refusal(doc, exc, place_was, done) from exc
                    raise
                done.append("sun date and time" if (dated or timed) else "daylight saving")
            if on is not None:
                _set_var(doc, "SUNSTATUS", 1 if on else 0, done, not_set)

        variables = {name: _read_var(doc, name) for name in LIGHTING_VARIABLES}
        read, why = plugin_read("list_lights")
        moved_place = any(place_was[name] != variables.get(name) for name in place)
        now = (read or {}).get("sun")
        sun_object, no_angle = _with_true_angle(
            report.get("sun"), was, now, moved_place, why or (read or {}).get("sun_note")
        )
        if sun_object and sun_args and "SUNSTATUS" in done:
            # SUNSTATUS, read back below, is what says on or off here.
            sun_object = {key: value for key, value in sun_object.items() if key != "on"}
        summary = sun_summary(sun_object, variables)
        if no_angle and "azimuth" not in summary:
            summary["angle_note"] = NO_SUN_ANGLE.format(why=no_angle.rstrip("."))
        asked_sun = report.get("sun") or {}
        for key in SUN_MOVERS:
            if now and key in asked_sun and now.get(key) != asked_sun[key]:
                not_set.append(f"sun {key.replace('_', ' ')} (it reads {now.get(key)} after being set to {asked_sun[key]})")
        for name, key in (("LATITUDE", "latitude"), ("LONGITUDE", "longitude")):
            if name in done and summary[key] is not None and abs(summary[key] - place[name]) > 1e-6:
                not_set.append(f"{name} (it reads {summary[key]:g} after being set to {place[name]:g})")
        if "TIMEZONE" in done and summary["timezone"] is not None and summary["timezone"] != zone:
            not_set.append(f"TIMEZONE (it reads {summary['timezone']} after being set to {zone})")
        if on is not None and "SUNSTATUS" in done and summary["on"] is not None and summary["on"] != on:
            not_set.append(f"SUNSTATUS (it reads {int(summary['on'])} after being set to {int(on)})")
        if not sun_args:
            _refuse_none_took([*place, *on_was], done, not_set, {**place_was, **on_was}, variables)

        payload: dict[str, Any] = {"set": done, "sun_made": bool(report.get("sun_made", False)), "sun": summary}
        if not_set:
            payload["not_set"] = not_set
        warnings: list[str] = []
        if summary.get("on") and _flag(variables.get("DEFAULTLIGHTING")):
            warnings.append(DEFAULT_LIGHTING_ON)
        if summary.get("on") is False and (dated or timed):
            warnings.append("The sun is off, so the date and time show only once it is on (on=true).")
        if warnings:
            payload["warning"] = " ".join(warnings)
        payload["note"] = PRESS_RENDER
        return payload

    return dumps(await run(work))


@mcp.tool(name="autocad_set_render_exposure", **tool_meta("Set The Render Exposure", idempotent=True))
@tool_errors
async def autocad_set_render_exposure(
    exposure: Annotated[
        float | None,
        Field(
            default=None, ge=EXPOSURE_MIN, le=EXPOSURE_MAX,
            description="Exposure (EV), -6 to 21. LOWER is BRIGHTER: try 7 or 8 for a dark interior, 12 to 14 for a sunny exterior.",
        ),
    ] = None,
    white_balance: Annotated[
        float | None,
        Field(
            default=None, ge=WHITE_BALANCE_MIN, le=WHITE_BALANCE_MAX,
            description="White balance in Kelvin, 1000-20000 (6500 neutral). Lower cools the picture, higher warms it.",
        ),
    ] = None,
) -> str:
    """Set the render's Exposure and White balance, as in the Render Environment & Exposure palette.

    Written to AutoCAD's EXPVALUE and EXPWHITEBALANCE variables, then read
    back. The old LOGEXP... variables are not used: they are gone in 2027. If
    this AutoCAD has no EXPVALUE, nothing changes and the answer says to use
    the palette (RENDEREXPOSURE).

    One undo step. It does not render: press Render in AutoCAD.

    Args:
        exposure (Optional[float]): EV, -6 to 21; lower is brighter.
        white_balance (Optional[float]): Kelvin, 1000-20000.

    Returns:
        str: JSON: {"exposure": {"from", "to"}?, "white_balance": {"from",
             "to"}?, "before_after": [{"variable", "property", "from", "to"}],
             "not_set"?: [str], "note": str}

    Examples:
        - Use when: "the render is too dark" — exposure one or two lower than
          it is (autocad_list_lights shows the current one).
        - Use when: "the night render looks too yellow" — white_balance a
          little lower than the lamps' Kelvin.
        - Don't use when: the lights themselves are wrong — autocad_change_light
          or autocad_switch_lights.
        - Don't use when: the picture is grainy — autocad_set_render_quality.

    Error Handling:
        - Values outside the ranges are refused before anything changes.
        - A variable this AutoCAD does not have refuses the call, naming the
          palette instead; nothing is changed.
        - When AutoCAD takes not one of the values, the answer is an error.
    """
    wanted = {name: value for name, value in (("EXPVALUE", exposure), ("EXPWHITEBALANCE", white_balance)) if value is not None}
    if not wanted:
        raise AutocadError("Nothing to set. Give exposure, white_balance or both.")
    if exposure is not None and not EXPOSURE_MIN <= exposure <= EXPOSURE_MAX:
        raise AutocadError(f"The exposure must be {EXPOSURE_MIN:g} to {EXPOSURE_MAX:g} (lower is brighter).")
    if white_balance is not None and not WHITE_BALANCE_MIN <= white_balance <= WHITE_BALANCE_MAX:
        raise AutocadError(f"The white balance must be {WHITE_BALANCE_MIN:g}-{WHITE_BALANCE_MAX:g} K (6500 is neutral).")
    keys = {"EXPVALUE": "exposure", "EXPWHITEBALANCE": "white_balance"}

    def work() -> dict[str, Any]:
        doc = get_doc()
        require_idle(doc)
        before = {name: _read_var(doc, name) for name in wanted}
        for name, value in before.items():
            if value is None:
                raise AutocadError(NO_EXPOSURE_VARIABLE.format(name=name))
        done: list[str] = []
        not_set: list[str] = []
        with undo_mark(doc):
            for name, value in wanted.items():
                _set_var(doc, name, _like(before[name], float(value)), done, not_set)
        payload: dict[str, Any] = {}
        after: dict[str, Any] = {}
        for name in wanted:
            now = after[name] = _number(_read_var(doc, name))
            payload[keys[name]] = {"from": _number(before[name]), "to": now}
            if name in done and now is not None and abs(now - float(wanted[name])) > 0.5:
                not_set.append(f"{name} (it reads {now:g} after being set to {float(wanted[name]):g})")
        _refuse_none_took(list(wanted), done, not_set, before, after)
        if all(value is not None for value in after.values()):
            payload.update(before_after([
                {"variable": name, "property": keys[name], "from": _number(before[name]), "to": after[name]}
                for name in wanted if _number(before[name]) != after[name]
            ]))  # fmt: skip
        if not_set:
            payload["not_set"] = not_set
        payload["note"] = PRESS_RENDER
        return payload

    return dumps(await run(work))


# ---------------------------------------------------------------------------
# How long and how exactly the render works (#331, D-169)
# ---------------------------------------------------------------------------

PRESET_NOTE = (
    "Before rendering, look in the Render Presets Manager (RPREF) that the current preset shows these values: "
    "picking another preset afterwards may bring its own back. The picture size is set there too."
)


def _render_values(doc: Any) -> dict[str, int | None]:
    return {name: _whole(_read_var(doc, name)) for name in RENDER_VARIABLES}


def render_quality_answer(values: dict[str, int | None]) -> dict[str, Any]:
    """The four variables in plain words: how the render ends, the number that counts, the light accuracy."""
    target = values.get("RENDERTARGET")
    out: dict[str, Any] = {"render_by": RENDER_BY.get(target) if target is not None else None}
    if target == 0:
        out["levels"] = values.get("RENDERLEVEL")
    elif target == 1:
        out["minutes"] = values.get("RENDERTIME")
    out["light_accuracy"] = next((k for k, v in LIGHT_ACCURACY.items() if v == values.get("RENDERLIGHTCALC")), None)
    out["variables"] = dict(values)
    return out


def _put_back(doc: Any, before: dict[str, Any], names: list[str]) -> list[str]:
    """Write the old values back, last first. Returns the ones that do not read as before. Never raises."""
    failed = []
    for name in reversed(names):
        try:
            set_variable(doc, name, before[name])
            if _number(doc.GetVariable(name)) != _number(before[name]):
                failed.append(name)
        except BaseException:  # noqa: BLE001 - named in "Outcome unknown" by the caller
            failed.append(name)
    return failed


def _place_after_refusal(doc: Any, exc: AutocadError, was: dict[str, Any], names: list[str]) -> AutocadError:
    """The answer when the sun's date was refused after its place was written: the place goes back (#385).

    Settings are not in the plug-in's count, so an error that only said "the
    place was already set" stood under a first line saying nothing was changed.
    """
    words = str(exc).replace("Nothing was changed.", "").strip()
    if "Outcome unknown" in words:
        # The date itself may be in: nothing is taken back on a guess, and what is known is said.
        return OutcomeUnknown(f"{words} The place was set before it ({', '.join(names)}).")
    failed = _put_back(doc, was, names)
    if not failed:
        return AutocadError(f"{words} The place was put back as it was. Nothing was changed.")
    return OutcomeUnknown(
        f"Outcome unknown: {words} The sun's date and time were not changed, but the place was set, and AutoCAD "
        "would not put back " + ", ".join(f"{name} (it was {'not read' if was[name] is None else was[name]})" for name in failed) + "."
    )


def _set_together(doc: Any, wanted: dict[str, int], before: dict[str, int | None]) -> None:
    """Write the variables and read each back; if one will not take, put them all back and refuse."""
    tried: list[str] = []
    why = ""
    for name, value in wanted.items():
        tried.append(name)
        try:
            set_variable(doc, name, value)
            now = _whole(doc.GetVariable(name))
        except BaseException as exc:  # noqa: BLE001 - busy or refused: put back first, then said
            why = f"AutoCAD would not take {name} = {value} ({com_message(exc)})"
            break
        if now != value:
            why = f"{name} reads {now} after being set to {value}"
            break
    if not why:
        return
    failed = _put_back(doc, before, tried)
    if not failed:
        raise AutocadError(f"{why.rstrip('.')}. Every render setting was put back as it was; nothing was changed.")
    raise OutcomeUnknown(
        f"Outcome unknown: {why.rstrip('.')}, and AutoCAD would not put back "
        + ", ".join(f"{name} (it was {before[name]})" for name in failed)
        + ". Look at the Render Presets Manager (RPREF)."
    )


@mcp.tool(name="autocad_set_render_quality", **tool_meta("Set The Render Quality", idempotent=True))
@tool_errors
async def autocad_set_render_quality(
    quality: Annotated[
        Literal["draft", "good", "best"] | None,
        Field(
            default=None,
            description=(
                "'draft' = 1 level, simplified light (a quick look); 'good' = 5 levels, basic light (what a new "
                "drawing has); 'best' = 10 levels, advanced light with reflections and refraction (slow)."
            ),
        ),
    ] = None,
    levels: Annotated[
        int | None,
        Field(default=None, ge=1, le=RENDER_LEVELS_MAX, description="Stop after this many passes, 1-50; more is cleaner and slower. Instead of minutes; over quality's own number."),
    ] = None,
    minutes: Annotated[
        int | None,
        Field(default=None, ge=1, le=RENDER_MINUTES_MAX, description="Stop after this many minutes instead of after a number of levels, e.g. 10, 60, or 720 overnight."),
    ] = None,
    light_accuracy: Annotated[
        Literal["simplified", "basic", "advanced"] | None,
        Field(
            default=None,
            description=(
                "How exactly light and materials are worked out: 'simplified' (Low in AutoCAD's palette: no bounced "
                "light), 'basic' (Draft: bounced light, no reflection or refraction), 'advanced' (High: all of them)."
            ),
        ),
    ] = None,
) -> str:
    """Set the render quality: draft, good or best, or a number of levels or minutes, and the light accuracy.

    Written to the variables behind AutoCAD's Render Presets Manager
    (RENDERTARGET, RENDERLEVEL, RENDERTIME, RENDERLIGHTCALC) and read back.
    Levels and minutes each switch AutoCAD to stop by that number, so the
    number given is the one used. They are set together: if AutoCAD refuses
    one, all are put back. Only what is given changes: light_accuracy alone
    keeps the levels or minutes.

    The picture's size in pixels has no variable: the modeller picks it in the
    Render Presets Manager. One undo step. It does not render: press Render
    in AutoCAD.

    Args:
        quality (Optional[str]): 'draft', 'good' or 'best'.
        levels (Optional[int]): 1-50.
        minutes (Optional[int]): 1-32767.
        light_accuracy (Optional[str]): 'simplified', 'basic' or 'advanced'.

    Returns:
        str: JSON: {"render_by": "levels" | "time" | "until stopped",
             "levels"?: int, "minutes"?: int, "light_accuracy": str,
             "variables": {name: int}, "before_after": [{"variable",
             "property", "from", "to"}], "note": str}

    Examples:
        - Use when: "set up the best render quality" — quality='best'.
        - Use when: "a quick draft render to check the lights" — quality='draft'.
        - Use when: "render 20 levels" — levels=20.
        - Use when: "let it render for half an hour, best quality" —
          quality='best', minutes=30.
        - Don't use when: the picture is too dark or too bright —
          autocad_set_render_exposure.
        - Don't use when: a glass or metal look is wrong — its material may be;
          autocad_create_material.

    Error Handling:
        - levels with minutes, or a number out of range, is refused before
          anything changes.
        - A variable this AutoCAD does not have refuses the call, naming the
          Render Presets Manager instead; nothing is changed.
        - If AutoCAD refuses one, or it reads back different, every one is put
          back; one that cannot be put back is named under "Outcome unknown".
    """
    wanted = render_quality_plan(quality, levels, minutes, light_accuracy)

    def work() -> dict[str, Any]:
        doc = get_doc()
        require_idle(doc)
        before = _render_values(doc)
        for name in wanted:
            if before[name] is None:
                raise AutocadError(
                    f"This AutoCAD did not answer for {name}, so the render quality cannot be set from the chat "
                    "here. Set it in the Render Presets Manager (type RPREF). Nothing was changed."
                )
        change = {name: value for name, value in wanted.items() if before[name] != value}
        if change:
            with undo_mark(doc):
                _set_together(doc, change, before)
        now = _render_values(doc)
        payload = render_quality_answer(now)
        payload.update(before_after([
            {"variable": name, "property": "value", "from": before[name], "to": now[name]}
            for name in RENDER_VARIABLES
            if before[name] != now[name]
        ]))
        payload["note"] = f"{PRESS_RENDER} {PRESET_NOTE}"
        return payload

    return dumps(await run(work))
