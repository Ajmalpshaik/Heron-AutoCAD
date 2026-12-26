"""What is inside a block definition (#324, #341, D-173).

A selection sees only what stands in model space and on the sheets. A part
drawn inside a block belongs to the block's definition, and every placed copy
shows the same one: changing it there changes every copy. These helpers walk
the definitions that are this drawing's own, over COM.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterator
from typing import Any

from ..acad.answer_size import Room
from ..acad.entities import real_block_name, short_type
from ..core.errors import raise_if_busy

AC_COLOR_BY_RGB = 194
MOST_PARTS_READ = 5000  # parts one answer reads, about five COM calls each

FOLLOWS = (
    "ByLayer follows the part's own layer; a part on layer 0 takes the layer the block is placed on. "
    "ByBlock takes what the placed block itself has. Anything else stays as it is inside the block."
)


def own_block(name: str, block: Any) -> bool:
    """A definition this drawing owns: not a sheet, not an xref, not something from inside an xref (SITE|LAMP).

    One AutoCAD will not tell apart is not taken: a change must never go into another drawing's block.
    """
    if not name.strip() or "|" in name:
        return False
    try:
        return not (bool(block.IsLayout) or bool(block.IsXRef))
    except BaseException as exc:  # noqa: BLE001 - it will not say
        raise_if_busy(exc)
        return False


def own_definitions(doc: Any) -> Iterator[tuple[str, Any]]:
    """The drawing's own named blocks: (name, definition). AutoCAD's own * ones are left out.

    Those are the sheets, the drawn lines of dimensions and tables (made again
    from the object itself) and changed copies of dynamic blocks, which a
    caller that wants them asks for by name.
    """
    blocks = doc.Blocks
    for i in range(int(blocks.Count)):
        block = blocks.Item(i)
        name = str(block.Name)
        if not name.startswith("*") and own_block(name, block):
            yield name, block


# ---- what a definition is made of (#324) -----------------------------------------


def _followed(value: str) -> str:
    """ByLayer and ByBlock always spelt so, whatever case AutoCAD gives them in."""
    return {"bylayer": "ByLayer", "byblock": "ByBlock"}.get(value.lower(), value)


def _read(getter: Any) -> Any:
    try:
        return getter()
    except BaseException as exc:  # noqa: BLE001 - a part without it
        raise_if_busy(exc)
        return None


def part_color(part: Any) -> str | int | None:
    """ByLayer, ByBlock, a colour number, or 'RGB r,g,b' for a true colour."""
    number = _read(lambda: int(part.Color))
    if number in (0, 256):
        return "ByBlock" if number == 0 else "ByLayer"
    true = _read(lambda: part.TrueColor)
    if true is not None and _read(lambda: int(true.ColorMethod)) == AC_COLOR_BY_RGB:
        return _read(lambda: f"RGB {int(true.Red)},{int(true.Green)},{int(true.Blue)}") or number
    return number


def contents_of(block: Any, room: Room, most: int = MOST_PARTS_READ) -> tuple[dict[str, Any], int]:
    """The parts of a definition counted by type, layer, colour and material; and how many were read."""
    total = int(block.Count)
    read = min(total, max(most, 0))
    groups: Counter[tuple[Any, ...]] = Counter()
    types: Counter[str] = Counter()
    nested: Counter[str] = Counter()
    for j in range(read):
        part = block.Item(j)
        kind = short_type(part)
        types[kind] += 1
        if kind == "block":
            nested[_read(lambda p=part: real_block_name(p)) or "?"] += 1
        material = _read(lambda p=part: str(p.Material))
        layer = _read(lambda p=part: str(p.Layer))
        groups[(kind, layer, part_color(part), _followed(material) if material else None)] += 1
    found: dict[str, Any] = {"parts": total, "by_type": dict(types.most_common())}
    if read < total:
        found["parts_read"] = read
        found["cut_note"] = f"Only the first {read} of {total} parts were read; the counts are of those."
    room.take(found, 4)
    if nested:
        found["nested_blocks"] = {name: n for name, n in nested.most_common() if room.take({name: n}, 4)}
        if len(nested) > len(found["nested_blocks"]):
            found["nested_blocks_more"] = len(nested) - len(found["nested_blocks"])
    rows: list[dict[str, Any]] = []
    for (kind, layer, color, material), count in groups.most_common():
        row = {"type": kind, "layer": layer, "color": color, "material": material, "count": count}
        if not room.take(row, 5):
            found["groups_more"] = len(groups) - len(rows)
            break
        rows.append(row)
    found["groups"] = rows
    return found, read
