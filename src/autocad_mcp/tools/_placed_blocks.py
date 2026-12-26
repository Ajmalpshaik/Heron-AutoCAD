"""Placed blocks by their real name, read by the plug-in in one go (#301, D-168).

A dynamic block's changed copies are kept under *U names, so a drawing's own
filter cannot find them by the block's name. The plug-in's block_attributes
(1.9.0) already sends every block reference's handle, stored name, real name
and layer; this keeps the ones asked for. Without it, select_filtered with a
block_name does the same over COM (acad/selection.py), a few round trips each.
"""

from __future__ import annotations

from typing import Any, NamedTuple

from ..acad.entities import real_block_name
from ..acad.selection import (
    block_name_matches,
    discard_selection_set,
    filter_pairs,
    iter_selection,
    select_filtered,
)
from ..core.errors import raise_if_busy
from ._shared import faster_read


class PlacedBlock(NamedTuple):
    handle: str
    name: str
    layer: str
    stored: str = ""  # the name the drawing keeps it under, *U12 for a changed dynamic copy


def plugin_placed_blocks(
    block_name: str, layer: str | None = None, color: int | None = None
) -> list[PlacedBlock] | None:
    """Every placed copy of the block, a dynamic block's changed copies included, in the order selected.

    block_name takes AutoCAD's wildcards, as select_filtered does. None: read
    them over COM, as when the plug-in is older or its answer is not one this
    server reads the same way.
    """
    pairs = filter_pairs("block", layer, block_name, color)
    read = faster_read("block_attributes", {"filter": [[code, value] for code, value in pairs]})
    if read is None:
        return None
    rows: Any = read.get("blocks")
    if not isinstance(rows, list):
        return None
    found = []
    for row in rows:
        if not isinstance(row, list) or len(row) < 4 or not all(isinstance(v, str) for v in row[:4]):
            return None  # a block whose real name the plug-in could not read: COM may
        handle, stored, real, on_layer = row[:4]
        if block_name_matches(block_name, real, stored):
            found.append(PlacedBlock(handle, real, on_layer, stored))
    return found


def placed_names(doc: Any) -> list[tuple[str, str]]:
    """(stored name, real name) of every block placed in model space and on the sheets (#341)."""
    read = plugin_placed_blocks("*")
    if read is not None:
        return [(block.stored, block.name) for block in read]
    found = []
    try:
        for ref in iter_selection(select_filtered(doc, "block")):
            try:
                stored = str(ref.Name)
                found.append((stored, real_block_name(ref, stored)))
            except BaseException as exc:  # noqa: BLE001 - it will not say its name
                raise_if_busy(exc)
    finally:
        discard_selection_set(doc)
    return found
