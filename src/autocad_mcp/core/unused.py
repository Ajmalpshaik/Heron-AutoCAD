"""What was not used inside the objects of a list is named in the answer (D-178, #366).

A parameter a *tool* does not have is refused (``inputs.py``, D-161). A name
inside an object - ``linetype`` on a line of a batch, ``font_name`` in a text
style - is not: the work is done as before, and the answer says which names
were not used, so nobody believes the line is dashed.

**The code that reads an item is itself the list of names it takes.**
``watch`` hands the tool the same objects, each remembering which names the
code asked it for; ``find`` then says which given names nobody asked for. So
there is no second list to forget: a field that is read only for some types, or
only when another is left out (a diameter beside a radius), comes out right by
itself. Two things the code around it must keep:

- read every name of an item before giving up on it (a style already in the
  drawing), or its good names are named too;
- copy an item with ``.copy()``, which goes on remembering. Copying it whole
  any other way, or walking over all its names, counts as using them all.

Only names are said, never a value.
"""

from __future__ import annotations

from collections.abc import Iterable, Iterator, Mapping
from typing import Any, NamedTuple

from . import inputs

WARNING, NOT_USED, NOT_USED_MORE = "warning", "not_used", "not_used_more"
MOST_ITEMS = 10  # item numbers listed per name; "count" says how many there were
SAID_ITEMS = 3  # and in the sentence
SAID_NAMES = 5


class Item(dict):
    """A dict that remembers which names it was asked for, those it does not have included."""

    __slots__ = ("asked", "walked")

    def __init__(self, given: Any = (), asked: set[Any] | None = None) -> None:
        super().__init__(given)
        self.asked: set[Any] = set() if asked is None else asked
        self.walked = False  # read as a map of the user's own names ({layer name: {...}})

    def __getitem__(self, name: Any) -> Any:
        self.asked.add(name)
        return super().__getitem__(name)

    def __contains__(self, name: Any) -> bool:
        self.asked.add(name)
        return super().__contains__(name)

    def get(self, name: Any, default: Any = None) -> Any:
        self.asked.add(name)
        return super().get(name, default)

    def pop(self, name: Any, *default: Any) -> Any:
        self.asked.add(name)
        return super().pop(name, *default)

    def copy(self) -> Item:
        return Item(whole(self), self.asked)

    def _all(self) -> None:
        self.walked = True
        self.asked.update(names(self))

    def __iter__(self) -> Iterator[Any]:
        self._all()
        return super().__iter__()

    def keys(self) -> Any:
        self._all()
        return super().keys()

    def values(self) -> Any:
        self._all()
        return super().values()

    def items(self) -> Any:
        self._all()
        return super().items()


def watch(value: Any) -> Any:
    """The same value, its objects (and the objects in them) remembering what they are asked."""
    if isinstance(value, dict):
        return Item({name: watch(inner) for name, inner in value.items()})
    if isinstance(value, list) and any(isinstance(inner, dict) for inner in value):
        return [watch(inner) for inner in value]
    return value


def names(item: Mapping[Any, Any]) -> Any:
    """The names an item was given, without counting as asking for them."""
    return dict.keys(item)


def whole(item: Any) -> dict[Any, Any]:
    """A plain copy, without counting as asking for anything (dict.copy would walk its keys)."""
    return dict(dict.items(item)) if isinstance(item, dict) else dict(item)


def takes(item: Any, known: Iterable[Any]) -> None:
    """These names are used, by a table the code works from rather than one by one."""
    if isinstance(item, Item):
        item.asked.update(known)


class Unused(NamedTuple):
    """One name nobody asked for, in one item."""

    where: str  # the parameter, "operations"; "operations.holes" for an object inside an item
    name: Any
    item: Any = None  # its number (for a hole, its operation's), or the user's own name for it; None when there is only one object
    meant: str | None = None
    first: int | None = None  # what the first item is numbered, as the tool's own refusals count


def find(where: str, items: Any, first: int = 0, never: Iterable[str] = ()) -> list[Unused]:
    """What nobody asked for in these watched items, once the tool has read them.

    ``never``: names the tool uses inside itself, not to be suggested.
    A name given as null asks for nothing, so it is not told.
    """
    found: list[Unused] = []
    guesses: dict[tuple[Any, tuple[str, ...]], str | None] = {}

    def look(path: str, item: Any, number: Any) -> None:
        if not isinstance(item, Item):
            return
        given = whole(item)
        open_names: tuple[str, ...] | None = None
        for name, value in given.items():
            if name not in item.asked:
                if value is None:
                    continue
                if open_names is None:
                    open_names = tuple(sorted(n for n in item.asked if isinstance(n, str) and n not in given and n not in never))
                if (name, open_names) not in guesses:
                    guesses[name, open_names] = inputs.closest(name, open_names)
                found.append(Unused(path, name, number, guesses[name, open_names], first))
            elif item.walked:
                look(path, value, inputs.short(name))
            else:
                for inner in value if isinstance(value, list) else [value]:
                    look(f"{path}.{name}", inner, number)

    if isinstance(items, dict):
        look(where, items, None)
    else:
        for number, item in enumerate(items or [], first):
            look(where, item, number)
    return found


def _said(where: str, name: str, row: dict[str, Any], first: int | None) -> str:
    text = f"{inputs.quoted(name)} in {where}"
    if row.get("items"):
        if "." in where and isinstance(row["items"][0], int):
            text += " of item"  # an object inside an item goes by the item's number
        listed = ", ".join(str(item) for item in row["items"][:SAID_ITEMS])
        more = row["count"] - min(len(row["items"]), SAID_ITEMS)
        text += f" {listed}" + (f" and {more} more" if more else "")
        if first is not None and isinstance(row["items"][0], int):
            text += f" (counted from {first})"
    return text + (f", did you mean '{row['did_you_mean']}'?" if "did_you_mean" in row else "")


def say(result: Any, *found: list[Unused]) -> Any:
    """The answer with what was not used, first in it: a plain ``warning`` and ``not_used``.

    ``not_used`` is {where: {name: {"count", "items", "did_you_mean"}}}: objects
    and short lists only, because a quiet answer keeps those and cuts lists of
    objects (core/quiet.py). An answer with nothing to say comes back as it is.
    """
    rows = [row for one in found for row in one]
    if not rows or not isinstance(result, dict):
        return result
    groups: dict[tuple[str, Any], list[Unused]] = {}
    for row in rows:
        groups.setdefault((row.where, row.name), []).append(row)
    listed: dict[str, dict[str, Any]] = {}
    sentences: list[str] = []
    for (where, name), same in list(groups.items())[: inputs.MOST_NAMES]:
        numbers = list(dict.fromkeys(row.item for row in same if row.item is not None))
        entry: dict[str, Any] = {}
        if numbers:
            entry = {"count": len(numbers), "items": numbers[:MOST_ITEMS]}
        meant = next((row.meant for row in same if row.meant), None)
        if meant:
            entry["did_you_mean"] = meant
        listed.setdefault(where, {})[inputs.short(name)] = entry
        sentences.append(_said(where, name, entry, same[0].first))
    said = "; ".join(sentences[:SAID_NAMES])
    if len(groups) > SAID_NAMES:
        said += f"; and {len(groups) - SAID_NAMES} more names, see '{NOT_USED}'"
    warning = f"Not used, because this tool does not read it there: {said}{'' if said.endswith('?') else '.'} The rest was taken as given."
    if result.get(WARNING):
        warning = f"{warning} {result[WARNING]}"
    told: dict[str, Any] = {WARNING: warning, NOT_USED: listed}
    if len(groups) > inputs.MOST_NAMES:
        told[NOT_USED_MORE] = len(groups) - inputs.MOST_NAMES
    return {**told, **{key: value for key, value in result.items() if key not in told}}
