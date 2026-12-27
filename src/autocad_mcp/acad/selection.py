"""Selection sets and DXF filters.

Scanning ModelSpace item by item is O(n) across an out-of-process COM boundary
and gets slow past a few thousand entities. A filtered selection set pushes the
matching down into AutoCAD, so listing "all doors on A-DOOR" stays fast in a
large drawing.
"""

from __future__ import annotations

import re
from collections.abc import Iterable
from functools import lru_cache
from typing import Any

from ..core.connection import count_selection
from ..core.errors import raise_if_busy
from ..core.variants import int_array, variant_array
from .entities import OBJECT_NAME_MAP, real_block_name

# DXF group codes used in selection filters.
DXF_ENTITY_TYPE = 0
DXF_TEXT_VALUE = 1
DXF_BLOCK_NAME = 2
DXF_LINETYPE = 6
DXF_LAYER = 8
DXF_COLOR = 62
DXF_SPACE = 410  # "Model", or a sheet's name

# AutoCAD AcSelect modes.
SELECT_WINDOW = 0
SELECT_CROSSING = 1
SELECT_PREVIOUS = 3
SELECT_LAST = 4
SELECT_ALL = 5

# Friendly names an agent may use -> the DXF type string AutoCAD filters on.
# Every short name this server reports (entities.OBJECT_NAME_MAP) is here, so a
# type read off one answer can go into the next call (#312). 'solid' is the flat
# 2D SOLID; a 3D solid is '3dsolid'.
ENTITY_TYPE_ALIASES = {
    "line": "LINE",
    "circle": "CIRCLE",
    "arc": "ARC",
    "polyline": "LWPOLYLINE",
    "lwpolyline": "LWPOLYLINE",
    "polyline2d": "POLYLINE",
    "polyline3d": "POLYLINE",
    "text": "TEXT",
    "mtext": "MTEXT",
    "block": "INSERT",
    "blockreference": "INSERT",
    "insert": "INSERT",
    # Arc-length and jogged radius dimensions have DXF names of their own.
    "dimension": "DIMENSION,ARC_DIMENSION,LARGE_RADIAL_DIMENSION",
    "hatch": "HATCH",
    "ellipse": "ELLIPSE",
    "spline": "SPLINE",
    "point": "POINT",
    "solid": "SOLID",
    "3dsolid": "3DSOLID",
    "region": "REGION",
    "multiline": "MLINE",
    "leader": "LEADER",
    "mleader": "MULTILEADER",
    "viewport": "VIEWPORT",
    "attdef": "ATTDEF",
    "ray": "RAY",
    "xline": "XLINE",
    "table": "ACAD_TABLE",
    "wipeout": "WIPEOUT",
    "image": "IMAGE",
}

# A class this server has no short name for is reported by its AutoCAD class
# name ('AcDbFace'), so that name is taken back too, as its DXF type.
CLASS_DXF_NAMES = {
    "AcDbFace": "3DFACE",
    "AcDbTrace": "TRACE",
    "AcDbPolygonMesh": "POLYLINE",
    "AcDbPolyFaceMesh": "POLYLINE",
    "AcDbSubDMesh": "MESH",
    "AcDbHelix": "HELIX",
    "AcDbFcf": "TOLERANCE",
    "AcDbShape": "SHAPE",
    "AcDbBody": "BODY",
    "AcDbLight": "LIGHT",
    "AcDbSurface": "SURFACE",
    "AcDbExtrudedSurface": "EXTRUDEDSURFACE",
    "AcDbRevolvedSurface": "REVOLVEDSURFACE",
    "AcDbSweptSurface": "SWEPTSURFACE",
    "AcDbLoftedSurface": "LOFTEDSURFACE",
    "AcDbPlaneSurface": "PLANESURFACE",
    "AcDbNurbSurface": "NURBSURFACE",
    "AcDbOle2Frame": "OLE2FRAME",
    "AcDbPdfReference": "PDFUNDERLAY",
    "AcDbDwfReference": "DWFUNDERLAY",
    "AcDbDgnReference": "DGNUNDERLAY",
}
_DXF_BY_CLASS = {
    **{name.lower(): ENTITY_TYPE_ALIASES[short] for name, short in OBJECT_NAME_MAP.items()},
    **{name.lower(): dxf for name, dxf in CLASS_DXF_NAMES.items()},
}

# AutoCAD's filter has one name, POLYLINE, for four kinds of object: the old-style 2D polyline, the 3D one and
# two meshes. A type asked for that is one of them is told apart by its class after the selection (#363, D-179).
_ONE_CLASS = {
    asked.lower(): name
    for name, short in {**OBJECT_NAME_MAP, **dict.fromkeys(CLASS_DXF_NAMES, "")}.items()
    if _DXF_BY_CLASS[name.lower()] == "POLYLINE"
    for asked in (name, short) if asked
}

TEMP_SELSET_NAME = "MCP_TEMP_SELSET"


def _known_dxf(entity_type: str) -> str | None:
    key = entity_type.strip().lower()
    return ENTITY_TYPE_ALIASES.get(key) or _DXF_BY_CLASS.get(key)


def known_type(entity_type: str) -> bool:
    """True for a type name a tool can filter on: a short name, a class name this
    server reports, or a DXF name given in capitals."""
    return _known_dxf(entity_type) is not None or entity_type.strip().isupper()


_CLASS_NAME = re.compile(r"[A-Z][A-Za-z]{1,7}Db[A-Z0-9]\w*")


def unmapped_class(entity_type: str | None) -> str | None:
    """A class name an answer gives for which this server knows no DXF name ('AecDbDuct'), else None (#388).

    No filter can hold it: select without the type, and keep that class
    (OneClass). A tool that changes or erases does not take such a name.
    """
    name = (entity_type or "").strip()
    return name if name and not known_type(name) and _CLASS_NAME.fullmatch(name) else None


def class_asked_for(entity_type: str | None) -> str | None:
    """The one AutoCAD class this type means when AutoCAD's filter cannot tell it from others; None: it can."""
    return _ONE_CLASS.get(entity_type.strip().lower()) if entity_type else None


def dxf_type_for(entity_type: str) -> str:
    """Resolve a friendly type name to the DXF name used in filters."""
    return _known_dxf(entity_type) or entity_type.strip().upper()


# ---- names the way AutoCAD's own filters read them ------------------------------

_SPECIAL = frozenset("#@.*?~[]-`,")


def literal_pattern(name: str) -> str:
    """A name as a selection filter value that matches only that name (` makes the next character plain)."""
    return "".join("`" + c if c in _SPECIAL else c for c in name)


def block_pattern(doc: Any, block_name: str) -> str:
    """The block a modeller named, as the value a selection takes: a block of exactly that name means only that one.

    Block DOOR.1 is never also DOOR-1, though '.' is a wildcard. Anything else
    keeps AutoCAD's wildcards ('DOOR*'). As _shared.layer_pattern for layers (#379).
    """
    wanted = block_name.strip()
    if not any(c in wanted for c in "#@.~["):
        return wanted
    try:
        real = str(doc.Blocks.Item(wanted).Name)
    except BaseException as exc:  # noqa: BLE001 - no such block: a pattern
        raise_if_busy(exc)
        return wanted
    return literal_pattern(real) if real.casefold() == wanted.casefold() else wanted


def _alternatives(pattern: str) -> list[str]:
    """The pattern cut at its commas; one after a ` or inside [...] does not cut."""
    parts, start, i, inside = [], 0, 0, False
    while i < len(pattern):
        c = pattern[i]
        if c == "`":
            i += 1
        elif c == "[" and not inside:
            inside = "]" in pattern[i + 1 :]
        elif c == "]":
            inside = False
        elif c == "," and not inside:
            parts.append(pattern[start:i])
            start = i + 1
        i += 1
    return [part for part in [*parts, pattern[start:]] if part]


def _bracket(body: str) -> str:
    """The inside of [...] as a regular expression's character class."""
    invert, body = body.startswith("~"), body.removeprefix("~")
    out, i = "", 0
    while i < len(body):
        if body[i] == "`" and i + 1 < len(body):
            i += 1
            out += re.escape(body[i])
        elif body[i] == "-" and 0 < i < len(body) - 1:
            out += "-"
        else:
            out += re.escape(body[i])
        i += 1
    return f"[{'^' if invert else ''}{out}]"


_ONE = {"#": r"\d", "@": r"[^\W\d_]", ".": r"[\W_]", "*": ".*", "?": "."}


@lru_cache(maxsize=64)
def _wildcards(pattern: str) -> tuple[tuple[bool, re.Pattern[str]], ...]:
    """(leave out, expression) for each alternative of the pattern."""
    found = []
    for part in _alternatives(pattern):
        leave_out = part.startswith("~") and len(part) > 1
        text, out, i = part[1:] if leave_out else part, "", 0
        while i < len(text):
            c = text[i]
            close = text.find("]", i + 2) if c == "[" else -1
            if c == "`" and i + 1 < len(text):
                i += 1
                out += re.escape(text[i])
            elif close > 0:
                out += _bracket(text[i + 1 : close])
                i = close
            else:
                out += _ONE.get(c) or re.escape(c)
            i += 1
        try:
            found.append((leave_out, re.compile(out, re.IGNORECASE | re.DOTALL)))
        except re.error:  # a range the wrong way round, [z-a]: matches nothing, as in AutoCAD
            continue
    return tuple(found)


def wildcard_match(pattern: str, value: str) -> bool:
    """Whether the whole value matches, with the wildcards of AutoCAD's own filters (WCMATCH); case ignored.

    # a digit, @ a letter, . neither, * anything, ? one character, [abc] [a-c]
    [~abc] one of (not of) these, ~ first: anything but this, a comma between
    alternatives, ` makes the next character plain.
    """
    return any((rule.fullmatch(value) is None) == leave_out for leave_out, rule in _wildcards(pattern))


# ---- blocks by their real name (#301, D-168) ------------------------------------

# AutoCAD keeps a changed copy of a dynamic block under a name of its own (*U12):
# DXF code 2 holds that name, so a filter on the block's name misses the copy.
_CHANGED_COPIES = "`*U*"


def block_name_filter(block_name: str) -> str:
    """The DXF 2 filter value that can hold every copy of the block: a first sieve only.

    It lets in every dynamic block's changed copies; block_name_matches then
    keeps the right ones. The name goes in both as given (its wildcards work)
    and as plain text, so a name with # or [ in it is found too.
    """
    wanted = block_name.strip()
    plain = literal_pattern(wanted)
    return ",".join([wanted, *([plain] if plain != wanted else []), _CHANGED_COPIES])


def block_name_matches(block_name: str, real: str, stored: str | None = None) -> bool:
    """Whether a placed block is one of those asked for; case ignored, AutoCAD's wildcards work.

    ``real`` is the name the modeller knows (COM's EffectiveName), ``stored``
    the one the drawing keeps (COM's Name, *U12 for a changed dynamic copy). A
    stored *U name counts only when it was asked for as such.
    """
    wanted = block_name.strip()
    if wanted.casefold() == real.strip().casefold() or wildcard_match(wanted, real):
        return True
    if not stored or not stored.startswith("*") or stored == real:
        return False
    if wanted.casefold() == stored.casefold():
        return True
    return any(part.startswith("`*") and wildcard_match(part, stored) for part in _alternatives(wanted))


def _selects_blocks(entity_type: str | None) -> bool:
    return not entity_type or dxf_type_for(entity_type) == "INSERT"


class NamedBlocks(list):
    """The block references of a selection that have the name asked for, read like a selection set (Count, Item)."""

    def __init__(self, sel_set: Any, block_name: str) -> None:
        super().__init__()
        for ref in iter_selection(sel_set):
            try:
                stored = str(ref.Name)
                real = real_block_name(ref, stored)
            except BaseException as exc:  # noqa: BLE001 - it will not say its name
                raise_if_busy(exc)
                continue
            if block_name_matches(block_name, real, stored):
                self.append(ref)

    @property
    def Count(self) -> int:  # noqa: N802 - COM's name
        return len(self)

    def Item(self, index: int) -> Any:  # noqa: N802 - COM's name
        return self[index]


class OneClass(NamedBlocks):
    """The objects of a selection that are of one class, read like a selection set (#363).

    One that will not say its class stays in: the tool that reads it says so,
    and none is left out without a word. With keep_silent=False, for a selection
    no filter narrowed first, it stays out and is counted in ``silent``.
    """

    def __init__(self, sel_set: Any, class_name: str, keep_silent: bool = True) -> None:
        list.__init__(self)
        self.silent = 0
        for entity in iter_selection(sel_set):
            try:
                other = str(entity.ObjectName) != class_name
            except BaseException as exc:  # noqa: BLE001 - it will not say
                raise_if_busy(exc)
                self.silent += 1
                other = not keep_silent
            if not other:
                self.append(entity)


def filter_pairs(
    entity_type: str | None = None,
    layer: str | None = None,
    block_name: str | None = None,
    color: int | None = None,
    space: str | None = None,
) -> list[tuple[int, Any]]:
    """The (DXF code, value) pairs a selection filters on; empty selects everything.

    The one place the filter is worked out: COM gets it as a VARIANT pair
    (build_filter), the plug-in as the same pairs in JSON (D-114), so both
    select exactly the same objects.

    Layer and block-name values keep AutoCAD's own wildcards: "A-*" matches
    every layer starting with A-.

    With block_name the pairs are a first sieve, not the answer: they also let
    in the changed copies of every dynamic block, which only their real name
    tells apart (block_name_filter). select_filtered keeps the right ones; a
    plug-in read must do it with block_name_matches. block_name means block
    references unless another type is given.

    The type is a first sieve too where class_asked_for names a class: a
    plug-in read must keep that class only.

    space is "Model" or a sheet's name; without it every space is in. A
    plug-in of 1.8.1 or older refuses that pair (READS_1_9), so the read then
    goes over COM.
    """
    pairs: list[tuple[int, Any]] = []
    if block_name and not entity_type:
        entity_type = "block"
    if entity_type:
        pairs.append((DXF_ENTITY_TYPE, dxf_type_for(entity_type)))
    if layer:
        pairs.append((DXF_LAYER, layer.strip()))
    if block_name:
        blocks = _selects_blocks(entity_type)
        pairs.append((DXF_BLOCK_NAME, block_name_filter(block_name) if blocks else block_name.strip()))
    if color is not None:
        pairs.append((DXF_COLOR, int(color)))
    if space:
        pairs.append((DXF_SPACE, space))
    return pairs


def build_filter(
    entity_type: str | None = None,
    layer: str | None = None,
    block_name: str | None = None,
    color: int | None = None,
    space: str | None = None,
) -> tuple[Any | None, Any | None]:
    """Build the (codes, values) VARIANT pair a selection set filters on.

    Returns (None, None) when nothing was requested, which tells AutoCAD to
    select everything.
    """
    pairs = filter_pairs(entity_type, layer, block_name, color, space)
    if not pairs:
        return None, None
    return int_array([code for code, _ in pairs]), variant_array([value for _, value in pairs])


def make_selection_set(doc: Any, name: str = TEMP_SELSET_NAME) -> Any:
    """Get the scratch selection set, creating it only if it does not exist.

    Adding or deleting a named selection set changes the drawing database, and
    AutoCAD charges an undo step for it — measured. Creating and deleting one
    per read would mean the user's Ctrl+Z undoes Claude *looking* at the
    drawing instead of their own last edit, which is both baffling and useless.

    So the set is created once per drawing and emptied for reuse afterwards.
    AutoCAD also refuses to add a name that is already taken, which the reuse
    path handles for free.
    """
    count_selection()
    try:
        existing = doc.SelectionSets.Item(name)
        existing.Clear()
        return existing
    except BaseException as exc:  # noqa: BLE001 - not created yet, fall through
        raise_if_busy(exc)
    return doc.SelectionSets.Add(name)


def discard_selection_set(doc: Any, name: str = TEMP_SELSET_NAME) -> None:
    """Empty the scratch selection set, keeping the set itself for reuse.

    Deliberately not a Delete: see make_selection_set for why deleting costs
    the user an undo step.
    """
    try:
        doc.SelectionSets.Item(name).Clear()
    except BaseException:  # noqa: BLE001 - nothing to clear
        pass


def select_filtered(
    doc: Any,
    entity_type: str | None = None,
    layer: str | None = None,
    block_name: str | None = None,
    color: int | None = None,
    name: str = TEMP_SELSET_NAME,
    space: str | None = None,
) -> Any:
    """Select every entity in the drawing matching the given filter.

    With block_name the answer is a NamedBlocks list, read like the selection
    set: the blocks whose real name matches, a dynamic block's changed copies
    (*U12) included (#301). An old-style polyline is told from a 3D one or a
    mesh by its class (#363).
    """
    sel = make_selection_set(doc, name)
    codes, values = build_filter(entity_type, layer, block_name, color, space)
    if codes is None:
        sel.Select(SELECT_ALL)
    else:
        sel.Select(SELECT_ALL, None, None, codes, values)
    if block_name and _selects_blocks(entity_type):
        return NamedBlocks(sel, block_name)
    one = class_asked_for(entity_type)
    return OneClass(sel, one) if one else sel


def iter_selection(sel_set: Any) -> Iterable[Any]:
    """Yield each entity in a selection set."""
    for i in range(sel_set.Count):
        yield sel_set.Item(i)
