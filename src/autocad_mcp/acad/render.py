"""Plain arithmetic for lights and materials: no COM, tested offline.

AutoCAD's photometric lights take a colour temperature in Kelvin directly, but
a material's glow (self-illumination) has no Kelvin setting in the API: it
glows in the material's own colour. So a warm-white LED strip is made by
turning its Kelvin into the RGB of that white, here.
"""

from __future__ import annotations

import datetime
import math
from collections.abc import Sequence
from typing import Any

from ..core.errors import AutocadError

# AutoCAD's own limits for a lamp's colour temperature.
KELVIN_MIN = 1000.0
KELVIN_MAX = 20000.0

# AutoCAD refuses a spotlight cone wider than this.
CONE_MAX_DEGREES = 160.0

# The image files AutoCAD takes as a texture or bump map.
IMAGE_EXTENSIONS = (".jpg", ".jpeg", ".png", ".tif", ".tiff", ".bmp", ".tga", ".gif")


def kelvin_to_rgb(kelvin: float) -> list[int]:
    """The RGB (0-255) of a white light at this colour temperature.

    The usual curve fitted to the black-body colours (Tanner Helland's): close
    enough to pick a warm or a cool white, not a colour-science result.
    2700 K is a warm lamp, 4000 K a neutral one, 6500 K daylight.
    """
    if not KELVIN_MIN <= kelvin <= KELVIN_MAX:
        raise AutocadError(
            f"A colour temperature of {kelvin:g} K is outside {KELVIN_MIN:g}-{KELVIN_MAX:g} K. "
            "Warm white is 2700-3000 K, neutral 4000 K, daylight 6500 K."
        )
    t = kelvin / 100.0
    if t <= 66:
        red = 255.0
        green = 99.4708025861 * math.log(t) - 161.1195681661
        blue = 0.0 if t <= 19 else 138.5177312231 * math.log(t - 10) - 305.0447927307
    else:
        red = 329.698727446 * ((t - 60) ** -0.1332047592)
        green = 288.1221695283 * ((t - 60) ** -0.0755148492)
        blue = 255.0
    return [int(round(min(255.0, max(0.0, v)))) for v in (red, green, blue)]


def check_rgb(value: Sequence[int] | None, name: str) -> list[int] | None:
    """Three whole numbers 0-255, or a refusal that names the option."""
    if value is None:
        return None
    if len(value) != 3 or any(isinstance(v, bool) or not 0 <= int(v) <= 255 for v in value):
        raise AutocadError(f"'{name}' must be three numbers 0-255, [red, green, blue], e.g. [255, 214, 170].")
    return [int(v) for v in value]


def unit_vector(vector: Sequence[float], name: str) -> list[float]:
    """A direction scaled to length 1, or a refusal when it has no length."""
    length = math.sqrt(sum(float(v) ** 2 for v in vector[:3]))
    if length < 1e-12:
        raise AutocadError(f"'{name}' has no length, so it points nowhere.")
    return [float(v) / length for v in vector[:3]]


# ---------------------------------------------------------------------------
# The sun and the render exposure (D-86, D-87)
# ---------------------------------------------------------------------------

# The render's Exposure (EV) and White balance (Kelvin), as Autodesk's help gives
# the EXPVALUE and EXPWHITEBALANCE variables (2016-2023): a lower exposure is a
# brighter picture.
EXPOSURE_MIN = -6.0
EXPOSURE_MAX = 21.0
WHITE_BALANCE_MIN = 1000.0
WHITE_BALANCE_MAX = 20000.0

# The render's quality, as Autodesk's help gives these four variables, word for word the
# same for 2016 and for every release from 2020 to 2027 (read 2026-12-26, D-169). All four
# are whole numbers saved in the drawing.
#   RENDERTARGET     0 by levels, 1 by time, 2 until the modeller stops it
#   RENDERLEVEL      0-50, used when RENDERTARGET is 0
#   RENDERTIME       1-32767 minutes, used when RENDERTARGET is 1
#   RENDERLIGHTCALC  0 simplified, 1 basic, 2 advanced
RENDER_VARIABLES = ("RENDERTARGET", "RENDERLEVEL", "RENDERTIME", "RENDERLIGHTCALC")
RENDER_BY = {0: "levels", 1: "time", 2: "until stopped"}
RENDER_LEVELS_MAX = 50
RENDER_MINUTES_MAX = 32767
LIGHT_ACCURACY = {"simplified": 0, "basic": 1, "advanced": 2}

# Heron's own three steps (D-169): (levels, light accuracy). The levels are those of
# AutoCAD's Low, Medium and High presets; 5 and basic are what a new drawing starts with.
RENDER_QUALITY = {"draft": (1, "simplified"), "good": (5, "basic"), "best": (10, "advanced")}


def sun_angle(day: tuple[int, int, int], utc_hours: float, latitude: float, longitude: float) -> tuple[float, float]:
    """The sun's azimuth (clockwise from north, -180 to 180) and altitude, in degrees.

    The Astronomical Almanac's short formula: good to about 0.01 degree from 1950 to 2050, before
    the air bends the light. ``utc_hours`` may be under 0 or over 24: the day before or after.
    """
    days = julian_day(*day) - 0.5 + utc_hours / 24 - 2451545.0  # julian_day counts from noon
    mean, anomaly = 280.460 + 0.9856474 * days, math.radians(357.528 + 0.9856003 * days)
    along = math.radians(mean + 1.915 * math.sin(anomaly) + 0.020 * math.sin(2 * anomaly))
    tilt = math.radians(23.439 - 0.0000004 * days)
    declination = math.asin(math.sin(tilt) * math.sin(along))
    ascension = math.atan2(math.cos(tilt) * math.sin(along), math.cos(along))
    hour = math.radians((18.697374558 + 24.06570982441908 * days) * 15 + longitude) - ascension
    north = math.radians(latitude)
    up = math.sin(north) * math.sin(declination) + math.cos(north) * math.cos(declination) * math.cos(hour)
    azimuth = math.atan2(
        -math.cos(declination) * math.sin(hour),
        math.sin(declination) * math.cos(north) - math.cos(declination) * math.sin(north) * math.cos(hour),
    )
    return round(math.degrees(azimuth), 2), round(math.degrees(math.asin(max(-1.0, min(1.0, up)))), 2)


def same_way(one: tuple[Any, Any], other: tuple[float, float], within: float = 1.5) -> bool:
    """Whether two (azimuth, altitude) point the same way, in degrees across the sky (near the top the azimuth alone says little)."""
    try:
        (a, h), (b, k) = (tuple(math.radians(float(v)) for v in pair) for pair in (one, other))
    except (TypeError, ValueError):
        return False
    apart = math.sin(h) * math.sin(k) + math.cos(h) * math.cos(k) * math.cos(a - b)
    return math.degrees(math.acos(max(-1.0, min(1.0, apart)))) <= within


def render_quality_plan(
    quality: str | None, levels: int | None, minutes: int | None, light_accuracy: str | None
) -> dict[str, int]:
    """The variables a render quality means, each with its value; only what was asked for.

    Levels and minutes each bring their own RENDERTARGET, so the number given is
    the one the render uses (#331: 20 levels were once set beside "by time").
    """
    if levels is not None and minutes is not None:
        raise AutocadError("Give levels or minutes, not both: AutoCAD stops a render by one of them.")
    if quality is None and levels is None and minutes is None and light_accuracy is None:
        raise AutocadError("Nothing to set. Give quality, levels, minutes or light_accuracy.")
    if quality is not None and quality not in RENDER_QUALITY:
        raise AutocadError(f"quality must be one of {', '.join(RENDER_QUALITY)}.")
    if light_accuracy is not None and light_accuracy not in LIGHT_ACCURACY:
        raise AutocadError(f"light_accuracy must be one of {', '.join(LIGHT_ACCURACY)}.")
    if levels is not None and not 1 <= levels <= RENDER_LEVELS_MAX:
        raise AutocadError(f"levels must be 1 to {RENDER_LEVELS_MAX}.")
    if minutes is not None and not 1 <= minutes <= RENDER_MINUTES_MAX:
        raise AutocadError(f"minutes must be 1 to {RENDER_MINUTES_MAX}.")
    step = RENDER_QUALITY.get(quality or "")
    if step and minutes is None and levels is None:
        levels = step[0]
    accuracy = light_accuracy or (step[1] if step else None)
    plan: dict[str, int] = {}
    if minutes is not None:
        plan.update(RENDERTIME=int(minutes), RENDERTARGET=1)
    elif levels is not None:
        plan.update(RENDERLEVEL=int(levels), RENDERTARGET=0)
    if accuracy is not None:
        plan["RENDERLIGHTCALC"] = LIGHT_ACCURACY[accuracy]
    return plan


# The whole-hour UTC offsets AutoCAD's TIMEZONE table runs between.
UTC_OFFSET_MIN = -12.0
UTC_OFFSET_MAX = 13.0

MS_PER_DAY = 24 * 60 * 60 * 1000

# The years the plug-in takes for the sun's date (SunClock in the Bridge).
SUN_YEAR_MIN = 1900
SUN_YEAR_MAX = 2200


def parse_date(text: str) -> tuple[int, int, int]:
    """'2026-06-21' as (year, month, day), or a refusal that shows the form."""
    try:
        when = datetime.date.fromisoformat(str(text).strip())
    except ValueError:
        raise AutocadError(
            f"'{text}' is not a date Heron can read. Give it as year-month-day, e.g. '2026-06-21'."
        ) from None
    return when.year, when.month, when.day


def parse_time(text: str) -> tuple[int, int]:
    """'10:30' (24-hour clock, at the site) as (hour, minute), or a refusal."""
    parts = str(text).strip().split(":")
    if len(parts) != 2 or not all(p.strip().isdigit() for p in parts):
        raise AutocadError(
            f"'{text}' is not a time Heron can read. Give the clock time at the site as "
            "hours:minutes on a 24-hour clock, e.g. '10:30' or '16:45'."
        )
    hour, minute = int(parts[0]), int(parts[1])
    if not (0 <= hour <= 23 and 0 <= minute <= 59):
        raise AutocadError(f"'{text}' is not a time of day: hours 0-23, minutes 0-59.")
    return hour, minute


def julian_day(year: int, month: int, day: int) -> int:
    """The Julian day number of a calendar date (Gregorian): 2000-01-01 is 2451545.

    What the sun object of a viewport keeps as its date (DXF group 91 of the
    SUN object). The usual integer formula; no time of day in it.
    """
    a = (14 - month) // 12
    y = year + 4800 - a
    m = month + 12 * a - 3
    return day + (153 * m + 2) // 5 + 365 * y + y // 4 - y // 100 + y // 400 - 32045


def ms_after_midnight(hour: int, minute: int, second: int = 0) -> int:
    """The clock time as milliseconds after midnight (DXF group 92 of the SUN object)."""
    if not (0 <= hour <= 23 and 0 <= minute <= 59 and 0 <= second <= 59):
        raise AutocadError(f"{hour}:{minute:02d}:{second:02d} is not a time of day.")
    return ((hour * 60 + minute) * 60 + second) * 1000


def timezone_code(utc_offset: float) -> int:
    """AutoCAD's TIMEZONE code for a UTC offset in hours: hours x 1000 plus minutes x 10.

    +3 (Doha, Riyadh) is 3000, +4 (Dubai) 4000, +5.5 (India) 5300, +5.75
    (Nepal) 5450, -3.5 (Newfoundland) -3300, as in AutoCAD's own table. AutoCAD keeps a few codes per
    offset for named places (e.g. 3001); this gives the first of them. The
    minutes must be 0, 30 or 45, as every real time zone's are.
    """
    if not UTC_OFFSET_MIN <= utc_offset <= UTC_OFFSET_MAX:
        raise AutocadError(
            f"A UTC offset of {utc_offset:g} hours is outside {UTC_OFFSET_MIN:g} to +{UTC_OFFSET_MAX:g}."
        )
    sign = -1 if utc_offset < 0 else 1
    whole_minutes = round(abs(utc_offset) * 60)
    if abs(abs(utc_offset) * 60 - whole_minutes) > 1e-6 or whole_minutes % 60 not in (0, 30, 45):
        raise AutocadError(
            f"A UTC offset of {utc_offset:g} hours is not a time zone: give whole hours, or "
            "half and three-quarter hours such as 5.5 (India) or 5.75 (Nepal)."
        )
    hours, minutes = divmod(whole_minutes, 60)
    return sign * (hours * 1000 + minutes * 10)


def timezone_offset(code: Any) -> float | None:
    """The UTC offset in hours a TIMEZONE code means, or None when it cannot be told.

    The last three digits are the minutes x 10 (300 or 450), with a last digit
    that can name one place of several at that offset (9301 is still +9:30),
    or, below 10, only that place (3001 is still +3).
    """
    try:
        value = int(code)
    except (TypeError, ValueError):
        return None
    sign = -1 if value < 0 else 1
    hours, rest = divmod(abs(value), 1000)
    if 300 <= rest < 310:
        minutes = 30
    elif 450 <= rest < 460:
        minutes = 45
    elif rest < 10:
        minutes = 0
    else:
        return None
    offset = sign * (hours + minutes / 60.0)
    return offset if UTC_OFFSET_MIN <= offset <= UTC_OFFSET_MAX else None
