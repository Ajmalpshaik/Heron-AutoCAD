"""Erase by a rule: what a layer, a type, a text or a block name picks, counted first (#305, D-174).

This erases work, so every doubt is settled by erasing less: an empty or
catch-all rule is refused, an object that will not say what it is stays, and
one function (matching) finds the objects for the count the modeller agrees to
and for the erase, so both mean the same objects. The plug-in's faster reads
are not used here for the same reason.
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field
from typing import Any

from ..acad.answer_size import Room
from ..acad.entities import (
    OBJECT_NAME_MAP,
    describe,
    real_block_name,
    short_row,
    short_text,
    short_type_name,
)
from ..acad.selection import (
    ENTITY_TYPE_ALIASES,
    _alternatives,
    discard_selection_set,
    dxf_type_for,
    iter_selection,
    known_type,
    literal_pattern,
    select_filtered,
    wildcard_match,
)
from ..acad.text import unformat
from ..core.connection import get_space
from ..core.errors import AutocadError, com_message, raise_if_busy
from ..core.gate import stopped_by_modeller

STOP_ASKED_EVERY = 200  # objects erased between two looks at HERONSTOP
MOST_SAMPLE = 10
MOST_FAILED = 50
_TEXTS = {"TEXT": "text", "MTEXT": "mtext"}


def _narrow(pattern: str) -> bool:
    """Whether a pattern names something: a letter or a digit in every alternative, and none that begins with ~."""
    for part in _alternatives(pattern):
        plain, i = False, 0
        while i < len(part):
            c = part[i]
            if c == "`":
                i += 1
                plain = plain or i < len(part)
            elif c == "[" and "]" in part[i + 1 :]:
                i = part.index("]", i + 1)
            else:
                plain = plain or c.isalnum()
            i += 1
        if part.startswith("~") or not plain:
            return False
    return bool(_alternatives(pattern))


@dataclass(frozen=True)
class EraseRule:
    """The rule as the modeller gave it; what is not given does not narrow."""

    layer: str | None = None
    entity_type: str | None = None
    text: str | None = None
    block_name: str | None = None

    def given(self) -> dict[str, str]:
        named = {"layer": self.layer, "entity_type": self.entity_type, "text": self.text, "block_name": self.block_name}
        return {key: value.strip() for key, value in named.items() if value is not None}

    def check(self) -> None:
        """Refuse a rule that is empty, catches everything, or cannot mean anything."""
        given = self.given()
        for key, value in given.items():
            if not value:
                raise AutocadError(f"'{key}' is empty. Leave it out, or say what it is. Nothing was erased.")
        kind = given.get("entity_type")
        if kind and (not known_type(kind) or any(c in kind for c in "*?#@~.[]`,")):
            raise AutocadError(
                f"'{kind}' is not a type this server recognises. Use one of: "
                + ", ".join(sorted(ENTITY_TYPE_ALIASES)) + ". Nothing was erased."
            )  # fmt: skip
        dxf = dxf_type_for(kind) if kind else None
        if dxf == "VIEWPORT":
            raise AutocadError(
                "Viewports are never erased by a rule: every sheet has one of its own that must stay. "
                "Give their handles. Nothing was erased."
            )
        if "text" in given and ("block_name" in given or (dxf and dxf not in _TEXTS)):
            raise AutocadError(
                "'text' is for text and mtext only; it cannot go with block_name or another type. Nothing was erased."
            )
        if "block_name" in given and dxf and dxf != "INSERT":
            raise AutocadError(f"'block_name' is for blocks, not for {kind}. Nothing was erased.")
        if not kind and not any(_narrow(value) for value in given.values()):
            raise AutocadError(
                "That rule matches everything, or everything but something, and Heron does not erase by such a "
                "rule. Name a layer, a type, a text or a block (wildcards are fine beside a letter or a digit: "
                "'M-*'). Nothing was erased."
            )


@dataclass
class Match:
    entity: Any
    type: str
    layer: str
    text: str | None = None
    block: str | None = None
    xref: bool = False
    away: bool = False  # in another space than the one asked for


def _most(key: str, counted: Counter[Any], room: int) -> dict[str, Any]:
    """{key: the most common and how many}, and key_more for those that do not fit; {} for none."""
    left, shown = Room(room), {}
    for value, count in counted.most_common():
        if not left.take({value: count}, 2):
            return {key: shown, f"{key}_more": len(counted) - len(shown)}
        shown[value] = count
    return {key: shown} if shown else {}


@dataclass
class Found:
    """What a rule picks now, and what it leaves alone though it matches."""

    space: str  # as the answer says it
    space_name: str  # as the next call can name it
    matches: list[Match] = field(default_factory=list)
    hidden: Counter[str] = field(default_factory=Counter)
    locked: Counter[str] = field(default_factory=Counter)
    left: Counter[str] = field(default_factory=Counter)

    def left_out(self) -> dict[str, Any]:
        return {**_most("on_locked_layers", self.locked, 2_000), **dict(self.left)}


def _space(doc: Any, wanted: str) -> tuple[str, str, Any]:
    """(as said, as a next call names it, the space's object id or None for all of them)."""
    name = wanted.strip()
    sheets = [doc.Layouts.Item(i) for i in range(int(doc.Layouts.Count))]
    names = {str(sheet.Name).lower(): sheet for sheet in sheets}
    if name.lower() == "current" and name.lower() not in names:
        # The variables, not COM's ActiveSpace, which lags the tab on screen (D-125).
        # CVPORT 1 on a sheet is the paper itself; any other is a viewport the modeller is inside.
        if int(doc.GetVariable("TILEMODE")) == 1 or int(doc.GetVariable("CVPORT")) != 1:
            name = "model"
        else:
            tab = str(doc.GetVariable("CTAB"))
            return f"sheet {tab}", tab, get_space(doc, "paper").ObjectID
    if name.lower() == "model":
        return "model space", "model", doc.ModelSpace.ObjectID
    if name.lower() in names:
        sheet = names[name.lower()]
        return f"sheet {sheet.Name}", str(sheet.Name), sheet.Block.ObjectID
    if name.lower() == "all":
        return "model space and every sheet", "all", None
    listed = ", ".join(str(sheet.Name) for sheet in sheets if str(sheet.Name).lower() != "model")
    raise AutocadError(
        f"There is no sheet called '{name}'. 'space' is current, model, all or a sheet's name: {listed}. "
        "Nothing was erased."
    )


def _exists(table: Any, name: str) -> bool:
    try:
        return str(table.Item(name).Name).casefold() == name.casefold()
    except BaseException as exc:  # noqa: BLE001 - not there
        raise_if_busy(exc)
        return False


def _select(doc: Any, rule: dict[str, str], layer: str | None) -> list[Any]:
    """Everything the rule may mean, in every space; copied out, since the selection set is shared."""
    kind = rule.get("entity_type") or ("block" if "block_name" in rule else None)
    kinds = [kind] if kind or "text" not in rule else ["text", "mtext"]
    found: list[Any] = []
    for one in kinds:
        try:
            found += list(iter_selection(select_filtered(doc, one, layer, rule.get("block_name"))))
        finally:
            discard_selection_set(doc)
    return found


def _of_type(kind: str, entity_class: str, short: str) -> bool:
    """AutoCAD's filter knows one POLYLINE for the 2D, the 3D and the mesh one; the type asked for is one of them."""
    if kind.lower().startswith("acdb"):
        return kind.lower() == entity_class.lower()
    return kind not in OBJECT_NAME_MAP.values() or kind == short


def matching(doc: Any, asked: EraseRule, space: str) -> Found:
    """The objects a rule picks now. The count and the erase both come from here.

    A name that exists exactly means only that one, whatever wildcard
    characters are in it: layer A.B is never also A-B.
    """
    rule = asked.given()
    said, name, home = _space(doc, space)
    found = Found(said, name)
    layers = {}
    for i in range(int(doc.Layers.Count)):
        row = doc.Layers.Item(i)
        layers[str(row.Name).lower()] = (bool(row.Lock), bool(row.Freeze) or not bool(row.LayerOn))
    layer = rule.get("layer")
    one_layer = layer is not None and layer.lower() in layers
    block = rule.get("block_name")
    one_block = block is not None and _exists(doc.Blocks, block)
    kind = rule.get("entity_type", "").lower() or None
    xrefs: dict[str, bool] = {}
    matches: list[Match] = []
    for entity in _select(doc, rule, literal_pattern(layer) if one_layer and layer else layer):
        try:
            of_class = str(entity.ObjectName)
            match = Match(entity, short_type_name(of_class), str(entity.Layer))
            if kind and not _of_type(kind, of_class, match.type):
                continue
            if layer is not None and not (
                match.layer.casefold() == layer.casefold() if one_layer else wildcard_match(layer, match.layer)
            ):
                continue
            if match.type == "block":
                stored = str(entity.Name)
                match.block = real_block_name(entity, stored)
                if one_block and block and block.casefold() not in (match.block.casefold(), stored.casefold()):
                    continue
                if stored not in xrefs:
                    xrefs[stored] = bool(doc.Blocks.Item(stored).IsXRef)
                match.xref = xrefs[stored]
            elif match.type in _TEXTS.values():
                match.text = unformat(str(entity.TextString)).strip()
            match.away = home is not None and entity.OwnerID != home
            layers[match.layer.lower()]  # a layer that is not in the table: not read right, so it stays
        except BaseException as exc:  # noqa: BLE001 - it will not say what it is: it stays
            raise_if_busy(exc)
            found.left["could_not_be_read"] += 1
            continue
        if "text" in rule and not (match.text is not None and _says(rule["text"], match.text)):
            continue
        matches.append(match)
    exact = rule.get("text", "").casefold()
    if exact and any((m.text or "").casefold() == exact for m in matches):
        matches = [m for m in matches if (m.text or "").casefold() == exact]
    for match in matches:
        locked, hidden = layers[match.layer.lower()]
        if match.away:
            found.left["in_other_spaces"] += 1
        elif match.type == "viewport":
            found.left["viewports"] += 1
        elif match.xref:
            found.left["xrefs"] += 1
        elif locked:
            found.locked[match.layer] += 1
        else:
            found.matches.append(match)
            if hidden:
                found.hidden[match.layer] += 1
    return found


def _says(pattern: str, words: str) -> bool:
    return words.casefold() == pattern.casefold() or wildcard_match(pattern, words)


def _counts(matches: list[Match]) -> dict[str, Any]:
    """How many by type, by layer, by block and by wording; the most common first, as many as fit."""
    return {
        "by_type": {},
        "by_layer": {},
        **_most("by_type", Counter(m.type for m in matches), 6_000),
        **_most("by_layer", Counter(m.layer for m in matches), 6_000),
        **_most("by_block", Counter(m.block for m in matches if m.block is not None), 6_000),
        **_most("by_text", Counter(short_text(m.text) for m in matches if m.text is not None), 9_000),
    }


def _about(asked: EraseRule, found: Found) -> dict[str, Any]:
    about: dict[str, Any] = {"rule": asked.given(), "space": found.space}
    if found.left_out():
        about["left_out"] = found.left_out()
    return {**about, **_most("on_hidden_layers", found.hidden, 2_000)}


def preview(asked: EraseRule, found: Found) -> dict[str, Any]:
    """What the rule would erase, for the modeller to say yes or no to. Nothing is erased."""
    count = len(found.matches)
    answer = {"deleted": 0, "would_delete": count, "confirmed": False, "expected_count": count,
              **_about(asked, found), **_counts(found.matches)}  # fmt: skip
    if not count:
        answer["next_step"] = "Nothing matches the rule here, so there is nothing to erase."
        return answer
    answer["sample"] = [short_row(describe(m.entity)) for m in found.matches[:MOST_SAMPLE]]
    answer["next_step"] = (
        f"Nothing was erased. Show the user these counts. Once they agree, call again with the same rule, "
        f"space='{found.space_name}', confirm=true and expected_count={count}. If the count has changed by then, "
        "nothing is erased."
    )
    return answer


def check_count(found: Found, expected: int) -> None:
    """Refuse when the rule no longer picks as many objects as the modeller agreed to."""
    count = len(found.matches)
    if count != expected:
        raise AutocadError(
            f"The rule matches {count} object(s) in {found.space} now, not the {expected} agreed to, so nothing was "
            "erased. Call again without confirm, show the user the new counts, and ask again."
        )


def erase(asked: EraseRule, found: Found) -> dict[str, Any]:
    """Erase what was found, inside the caller's undo mark; the answer counts what really went."""
    gone: list[Match] = []
    failed: list[dict[str, str]] = []
    reached = 0
    for match in found.matches:
        if reached and reached % STOP_ASKED_EVERY == 0 and stopped_by_modeller():
            break
        reached += 1
        try:
            match.entity.Delete()
        except BaseException as exc:  # noqa: BLE001 - reported, and the others still go
            raise_if_busy(exc)
            if len(failed) < MOST_FAILED:
                handle = str(getattr(match.entity, "Handle", "?"))
                failed.append({"handle": handle, "type": match.type, "layer": match.layer, "reason": com_message(exc)})
            continue
        gone.append(match)
    answer = {"deleted": len(gone), "confirmed": True, **_about(asked, found), **_counts(gone)}
    refused = reached - len(gone)
    if refused:
        answer["failed"] = failed
        answer["failed_count"] = refused
    if reached < len(found.matches):
        answer["stopped"] = True
        answer["not_reached"] = len(found.matches) - reached
    return answer
