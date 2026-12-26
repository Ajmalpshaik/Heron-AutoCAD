"""Placed blocks by their real name, read by the plug-in in one go (#301, D-168).

A dynamic block's changed copies are kept under *U names, so a drawing's own
filter cannot find them by the block's name. The plug-in's block_attributes
(1.9.0) already sends every block reference's handle, stored name, real name
and layer; this keeps the ones asked for. Without it, select_filtered with a
block_name does the same over COM (acad/selection.py), a few round trips each.
"""

from __future__ import annotations

from typing import Any, NamedTuple

from ..acad.selection import block_name_matches, filter_pairs
from ._shared import faster_read


class PlacedBlock(NamedTuple):
    handle: str
    name: str
    layer: str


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
            found.append(PlacedBlock(handle, real, on_layer))
    return found
