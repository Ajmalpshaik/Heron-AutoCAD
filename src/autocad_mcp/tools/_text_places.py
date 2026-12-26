"""The places autocad_find_text looks in beside text, mtext and attributes (#388, D-185).

Multileaders, the typed words of a dimension, table cells, and text drawn inside
a block. The plug-in's text read does not give their words, only their handles, so
the words are read over COM, up to MOST_READ reads in one answer. What was not
looked at is always said.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Callable, Iterator
from typing import Any

from ..acad.answer_size import cut_to_fit
from ..acad.entities import describe, resolve_handle, short_text, short_type
from ..acad.selection import (
    discard_selection_set,
    filter_pairs,
    iter_selection,
    select_filtered,
    wildcard_match,
)
from ..core.errors import AutocadError, raise_if_busy
from ..core.gate import stopped_by_modeller
from ..core.variants import point_to_list
from ._shared import faster_read, layer_pattern
from .text_tools import _BlockSearch, _named_blocks_with, _that_fit

KINDS = ("mleader", "dimension", "table")
MOST_READ = 20_000  # texts read over COM in one answer
STOP_ASKED_EVERY = 500  # objects read between two looks at HERONSTOP
BLOCK_ROWS_ROOM = 12_000  # characters kept for the texts found inside blocks

Hits = Callable[[str], bool]
_NEVER = "Never searched here: text inside an xref (open that drawing) and the attribute values of a block nested in a block."


def _try(getter: Callable[[], Any]) -> Any:
    try:
        return getter()
    except BaseException as exc:  # noqa: BLE001 - it will not say
        raise_if_busy(exc)
        return None


def _texts(entity: Any, kind: str) -> Iterator[tuple[str | None, str]]:
    """(the cell "row,column" or None, the words) of one object. Raises when it will not be read."""
    if kind == "table":
        for row in range(int(entity.Rows)):
            for column in range(int(entity.Columns)):
                yield f"{row},{column}", str(entity.GetText(row, column))
    else:
        yield None, str(entity.TextOverride if kind == "dimension" else entity.TextString)


def _position(entity: Any, kind: str) -> list[float]:
    """Where to look: a multileader's arrow point, a dimension's text, a table's corner; [] when it will not say."""
    if kind == "mleader":
        arrows = describe(entity).get("arrow_points") or [[]]
        return arrows[0]
    return point_to_list(_try(lambda: entity.TextPosition if kind == "dimension" else entity.InsertionPoint) or [])


def _match(entity: Any, kind: str, cell: str | None, words: str) -> dict[str, Any]:
    row = {
        "handle": str(entity.Handle), "type": kind, "layer": str(entity.Layer), "text": words,
        "position": _position(entity, kind), "source": kind,
    }  # fmt: skip
    return row if cell is None else {**row, "cell": cell}


def _balloon(entity: Any, kind: str) -> bool:
    """A multileader with a block in place of text."""
    return kind == "mleader" and _try(lambda: int(entity.ContentType)) == 1


def _counted(counts: Counter[str]) -> str:
    return ", ".join(f"{n} {kind}{'' if n == 1 else 's'}" for kind, n in counts.items())


def _handles(filters: list[list[tuple[int, Any]]]) -> list[list[str]] | None:
    """The handles of each kind from the plug-in, or None: select them over COM.

    entity_texts gives a handle for everything a filter picks, the words only
    for texts. A selection over COM would cost the modeller an undo step.
    """
    read = faster_read("entity_texts", {"filters": [[[code, value] for code, value in pairs] for pairs in filters]})
    try:
        groups = [[str(row[0]) for row in group] for group in (read or {})["groups"]]
    except (KeyError, IndexError, TypeError):  # no plug-in, or an answer of another shape
        return None
    return groups if len(groups) == len(KINDS) else None


class OtherPlaces:
    """Labels, dimensions and tables, looked through once; ``said`` then tells what was left out."""

    def __init__(
        self, doc: Any, layer: str | None, hits: Hits, keep: Callable[[Callable[[], dict[str, Any]]], None], plugin: bool
    ) -> None:
        self.read = self.looked = 0
        self.left: Counter[str] = Counter()  # not looked at: too many
        self.unread: Counter[str] = Counter()  # AutoCAD would not read them
        self.balloons = 0  # multileaders that hold a block in place of text
        on = layer_pattern(doc, layer) if layer else None
        handles = _handles([filter_pairs(kind, on) for kind in KINDS]) if plugin else None
        for i, kind in enumerate(KINDS):
            if handles is not None:
                for n, handle in enumerate(handles[i]):
                    if self.read >= MOST_READ:
                        self.left[kind] += len(handles[i]) - n
                        break
                    try:
                        entity = resolve_handle(doc, handle)
                    except AutocadError as exc:  # gone since the plug-in read it
                        raise_if_busy(exc)
                        self.unread[kind] += 1
                        continue
                    self._look(entity, kind, hits, keep)
                continue
            name = f"MCP_FIND_{kind}"
            sel = select_filtered(doc, kind, on, name=name)
            try:
                for n, entity in enumerate(iter_selection(sel)):
                    if self.read >= MOST_READ:
                        self.left[kind] += int(sel.Count) - n  # counted, not fetched one by one
                        break
                    self._look(entity, kind, hits, keep)
            finally:
                discard_selection_set(doc, name)

    def _look(self, entity: Any, kind: str, hits: Hits, keep: Callable[[Callable[[], dict[str, Any]]], None]) -> None:
        self.looked += 1
        if self.looked % STOP_ASKED_EVERY == 0 and stopped_by_modeller():
            raise AutocadError("Stopped with HERONSTOP while searching. Nothing was changed.")
        try:
            if kind == "table":
                cells = int(entity.Rows) * int(entity.Columns)
                if self.read + cells > MOST_READ:
                    self.left[kind] += 1
                    return
            for cell, words in _texts(entity, kind):
                self.read += 1
                if words and hits(words):  # a dimension without typed words, an empty cell: nothing to find
                    keep(lambda e=entity, k=kind, c=cell, w=words: _match(e, k, c, w))
                elif not words and _balloon(entity, kind):
                    self.balloons += 1
        except BaseException as exc:  # noqa: BLE001 - one odd object does not stop the search
            raise_if_busy(exc)
            if _balloon(entity, kind):
                self.balloons += 1
            else:
                self.unread[kind] += 1

    def said(self) -> list[str]:
        """What a match may still be hidden in, in words; [] when every one was read."""
        out = []
        if self.left:
            out.append(f"Too many to read in one answer, so not searched: {_counted(self.left)}. Search layer by layer.")
        if self.balloons:
            out.append(
                f"{self.balloons} multileader{'' if self.balloons == 1 else 's'} with a block in place of text (a balloon): "
                "the values in it were not searched."
            )
        if self.unread:
            out.append(f"Not searched, because the text would not be read: {_counted(self.unread)}.")
        return out


def inside_blocks(doc: Any, layer: str | None, hits: Hits, look: bool) -> dict[str, Any]:
    """The answer's "in_blocks": the text drawn inside block definitions, looked through when asked, else named.

    It belongs to the block, not to the drawing, so it is never in the list of
    matches: no selection sees it, and every copy of the block shows it (#341).
    """
    found: list[dict[str, Any]] = []
    wanted = layer_pattern(doc, layer) if layer else None
    silent: Counter[str] = Counter()  # would not be read

    def unread() -> dict[str, str]:
        """{"not_read": what a match may still be hidden in}; {} for none."""
        return {"not_read": f"The text of these would not be read: {_counted(silent)}."} if silent else {}

    def search(part: Any, block: str, definition: str) -> None:
        kind = short_type(part)
        if kind not in ("text", "mtext", *KINDS):
            return
        try:
            on = str(part.Layer)
            if wanted and not wildcard_match(wanted, on):
                return
            who = {"block": block, "part": str(part.Handle), "source": kind, "layer": on}
            for cell, words in _texts(part, kind):
                if not words and _balloon(part, kind):
                    silent["multileader with a block in it"] += 1
                elif words and hits(words):
                    row = {**who, "text": words, **({} if cell is None else {"cell": cell})}
                    found.append({"row": row, "definition": definition})
        except BaseException as exc:  # noqa: BLE001 - one odd object does not stop the search
            raise_if_busy(exc)
            silent[kind] += 1

    if look:
        blocks = _BlockSearch(doc, search)
        rows = [hit["row"] for hit in found]
        shown = _that_fit(rows, BLOCK_ROWS_ROOM // 2, 3)
        reported = blocks.report(found)
        listed = _that_fit(reported, BLOCK_ROWS_ROOM // 3, 3)
        return {
            "searched": True,
            "definitions": blocks.looked,
            "match_count": len(rows),
            "blocks_with_match": len(reported),
            "blocks": listed,
            "matches": shown,
            "truncated": len(shown) < len(rows) or len(listed) < len(reported),
            "note": f"These are not in total_matching. {_NEVER}",
            **unread(),
        }

    def matches(part: Any) -> bool:
        before = len(found)
        search(part, "", "")
        return len(found) > before

    names = _named_blocks_with(doc, matches)
    if names is None:
        note = "Text drawn inside block definitions was not searched: too much for a quick look. in_blocks=true searches it."
    elif names:
        note = (
            f"The text drawn inside {len(names)} block(s) holds a match that is not in the list: in_blocks=true gives it."
        )
    else:
        note = "A quick look at the text drawn inside the drawing's named blocks found no match."
    result: dict[str, Any] = {"searched": False, "blocks_with_match": None if names is None else len(names)}
    if names:
        result["names"] = [short_text(name) for name in names[:10]]
    return cut_to_fit({**result, "note": f"{note} {_NEVER}", **unread()})
