"""Plain text from MText (Lee Mac's UnFormat String idea, Heron's own code).

MText stores formatting inline: fonts, heights, colours, underline, stacked
fractions and grouping braces. Searches, counts and comparisons need the words
only, so this strips the codes and keeps the escaped characters.

``replace_words`` changes the words and nothing else (D-182): the text is cut
into units, each a visible character or a code, the match is made on the
characters, and every code is written back as it was.
"""

from __future__ import annotations

import re
from collections.abc import Callable
from typing import NamedTuple

_SLASH, _OPEN, _CLOSE = "\x00S", "\x00O", "\x00C"
_STACK = re.compile(r"\\S([^;]*?)[\^#/]([^;]*?);")
_VALUE_CODES = re.compile(r"\\[ACcFfHQTWp][^;\\]*;")
_SWITCH_CODES = re.compile(r"\\[LlOoKk]")


def unformat(text: str, keep_paragraphs: bool = False, for_mtext: bool = False) -> str:
    """The words of an MText string, without its formatting codes.

    keep_paragraphs: True keeps \\P line breaks (for writing the text back);
    False turns them into spaces (for searching and counting).
    for_mtext: a visible brace or backslash stays escaped, so the words can go
    back into an MText and still be seen there.
    """
    s = str(text).replace("\\\\", _SLASH).replace("\\{", _OPEN).replace("\\}", _CLOSE)
    s = _STACK.sub(r"\1/\2", s)
    s = _VALUE_CODES.sub("", s)
    s = _SWITCH_CODES.sub("", s)
    s = s.replace("\\~", " ").replace("\\X", "\\P")
    s = s.replace("\\P", "\x00P") if keep_paragraphs else s.replace("\\P", " ")
    s = s.replace("{", "").replace("}", "")
    escape = "\\" if for_mtext else ""
    s = s.replace("\x00P", "\\P").replace(_SLASH, escape + "\\").replace(_OPEN, escape + "{").replace(_CLOSE, escape + "}")
    return re.sub(r"[ \t]+", " ", s).strip()


# ---- find and replace on the words (D-182) ---------------------------------------


class Unit(NamedTuple):
    """One piece of a text as it is stored: a visible character, or a code (``shown`` is None)."""

    raw: str
    shown: str | None = None
    stack: int = 0  # which stacked fraction it is in; 0: none
    divider: bool = False  # the bar of that fraction


class Replaced(NamedTuple):
    after: str
    count: int = 0  # matches replaced
    across: int = 0  # of them, those that ran across a change of format
    left: list[str] = []  # noqa: RUF012 - why each other match was left as it is; never written to


_PERCENT = {"c": "\u00d8", "d": "\u00b0", "p": "\u00b1", "%": "%", "u": None, "o": None, "k": None}
_BREAKS = "PXN"  # \P new line, \X under the dimension line, \N next column
_NAMES_A_CODE = re.compile(r"\\\\[A-Za-z~]|%%[0-9A-Za-z%]")  # in a pattern: \\P, %%c


def units(raw: str, mtext: bool) -> tuple[list[Unit], str | None]:
    """The text cut into characters and codes, and what is wrong with its codes (None: nothing).

    ``mtext``: read MText codes too; a one-line text has the %% codes and \\U+ only.
    A backslash that starts no known code is a character, as ``unformat`` has it.
    """
    found: list[Unit] = []
    wrong: str | None = None
    stack = at = 0

    def simple(i: int) -> Unit | None:
        """A code that means the same in every kind of text."""
        if raw.startswith("%%", i) and i + 2 < len(raw):
            if re.match(r"\d{3}", raw[i + 2 : i + 5]):
                return Unit(raw[i : i + 5], chr(int(raw[i + 2 : i + 5])))
            if raw[i + 2].lower() in _PERCENT:
                return Unit(raw[i : i + 3], _PERCENT[raw[i + 2].lower()])
        if hexed := re.match(r"\\U\+([0-9A-Fa-f]{4})", raw[i : i + 7]):
            return Unit(hexed.group(), chr(int(hexed.group(1), 16)))
        if far := re.match(r"\\M\+\d[0-9A-Fa-f]{4}", raw[i : i + 8]):
            return Unit(far.group(), "\ufffd")
        return None

    while at < len(raw):
        char, pair = raw[at], raw[at : at + 2]
        unit = simple(at)
        if unit is None and mtext:
            if len(pair) == 2 and char == "\\":
                if pair[1] in "\\{}":
                    unit = Unit(pair, pair[1])
                elif pair[1] == "~":
                    unit = Unit(pair, " ")
                elif pair[1] in _BREAKS:
                    unit = Unit(pair, "\n")
                elif pair[1] in "LlOoKk":
                    unit = Unit(pair)
                elif pair[1] == "S":
                    fraction = re.match(r"\\S((?:\\.|[^;\\])*);", raw[at:], re.DOTALL)
                    if fraction:
                        stack += 1
                        found.append(Unit(pair, None, stack))
                        found.extend(_fraction(fraction.group(1), stack))
                        found.append(Unit(";", None, stack))
                        at += fraction.end()
                        continue
                    wrong = "a stacked fraction in it is never closed"
                elif pair[1] in "ACcFfHQTWp":
                    code = re.match(r"\\[A-Za-z][^;\\]*;", raw[at:])
                    if code:
                        unit = Unit(code.group())
                    else:
                        wrong = f"a format code in it ({pair}) is never closed"
            elif char in "{}":
                unit = Unit(char)
            elif pair in ("^I", "^J"):
                unit = Unit(pair, "\t" if pair == "^I" else "\n")
        found.append(unit or Unit(char, char))
        at += len(found[-1].raw)
    return found, wrong


def seen(raw: str) -> str:
    """The words on one line as AutoCAD shows them: ``unformat``, with a sign typed as a code (%%c, \\U+00B2) as the sign.

    For matching only (#409): ``unformat`` keeps such a code, as counts and Clean MText always gave it.
    """
    if "%%" not in raw and "\\U+" not in raw:
        return unformat(raw)  # nearly every text: no walk through its characters
    return " ".join("".join(unit.shown or "" for unit in units(raw, True)[0]).split())


def _braces_match(parts: list[Unit]) -> bool:
    depth = 0
    for unit in parts:
        if unit.shown is None and unit.raw in "{}":
            depth += 1 if unit.raw == "{" else -1
            if depth < 0:
                return False
    return depth == 0


def _fraction(inner: str, stack: int) -> list[Unit]:
    """What stands in a stacked fraction: characters, and its bar, shown as '/' whichever kind it is."""
    found: list[Unit] = []
    for part in re.findall(r"\\.|\^ |.", inner, re.DOTALL):
        bar = part[0] in "/#^" and not any(unit.divider for unit in found)
        found.append(Unit(part, "/" if bar else part[-1], stack, bar))
    return found


def _written(new: str, matched: list[Unit], mtext: bool) -> str:
    """The new words as they are stored: a character the match held as a code (%%c, \\~, \\{) stays that code."""
    held: dict[str, set[str]] = {}
    for unit in matched:
        held.setdefault(str(unit.shown), set()).add(unit.raw)
    codes = {shown: next(iter(raws)) for shown, raws in held.items() if len(raws) == 1 and raws != {shown}}
    if mtext:
        # A code given on purpose (\P, {\H5;x}) is written as given; what is no code is escaped, to be seen.
        parts, wrong = units(new, True)
        no_code = wrong or not _braces_match(parts) or Unit("\\", "\\") in parts
        if no_code or codes.keys() & set("\\{}"):
            codes.update({char: "\\" + char for char in "\\{}"})
    return new.translate(str.maketrans(codes))


def _in_fraction(new: str, matched: list[Unit]) -> list[Unit] | None:
    """New characters for a match inside one stacked fraction; None when it would no longer be that fraction."""
    stack, bar = matched[0].stack, next((unit for unit in matched if unit.divider), None)
    if re.search(r"[;\\{}^%]", new) or len(re.findall(r"[/#]", new)) != (1 if bar else 0):
        return None
    return [bar if char in "/#" and bar else Unit(char, char, stack) for char in new]


def replace_words(raw: str, find: re.Pattern[str], new: Callable[[re.Match[str]], str], mtext: bool) -> Replaced:
    """The text with every match among its visible characters replaced, and every code kept.

    A match that runs across a change of format is replaced too: the new words
    stand where it began and take that format. One that cannot be replaced
    without breaking a code or a stacked fraction is left, with its reason. A
    ``find`` that holds a code itself, and matches no visible words, is matched
    on the stored text, as asked.
    """
    parts, wrong = units(raw, mtext)
    seen = [i for i, unit in enumerate(parts) if unit.shown is not None]
    matches = list(find.finditer("".join(str(parts[i].shown) for i in seen)))
    if not matches:
        if _NAMES_A_CODE.search(find.pattern):
            after, count = find.subn(new, raw)
            return Replaced(after, count, 0, [])
        return Replaced(raw, 0, 0, [])
    if wrong:
        return Replaced(raw, 0, 0, [wrong])
    stead: dict[int, list[Unit]] = {}  # unit number -> what stands there now
    after_last: list[Unit] = []
    count = across = 0
    left: list[str] = []
    for match in matches:
        places = seen[match.start() : match.end()]
        held = [parts[i] for i in places]
        if not places:  # between two characters, or behind the last one: the new words are put in there
            before = seen[match.start()] if match.start() < len(seen) else None
            if before is not None and parts[before].stack:
                left.append("the place is in a stacked fraction")
                continue
            fresh = units(_written(new(match), [], mtext), mtext)[0]
            if before is None:
                after_last = fresh
            else:
                stead[before] = [*fresh, parts[before]]
            count += 1
            continue
        stacks = {unit.stack for unit in held}
        if stacks != {0}:
            inside = _in_fraction(new(match), held) if len(stacks) == 1 else None
            if inside is None:
                left.append("the match is part of a stacked fraction, which the new words would break")
                continue
            fresh = inside
        else:
            fresh = units(_written(new(match), held, mtext), mtext)[0]
            across += places[-1] - places[0] >= len(places)
        first = places[0]
        put_before = stead[first][:-1] if first in stead else []  # an empty match just before this one
        stead.update({i: [] for i in places})
        stead[first] = [*put_before, *fresh]
        count += 1
    if not count:
        return Replaced(raw, 0, 0, left)
    end = seen[-1] if seen else len(parts) - 1
    result: list[Unit] = []
    for i, unit in enumerate(parts):
        result.extend(stead.get(i, [unit]))
        if i == end:
            result.extend(after_last)
    if not parts:
        result = after_last
    after = "".join(unit.raw for unit in result)
    again, broken = units(after, mtext)
    if broken or [(u.raw, u.shown) for u in again] != [(u.raw, u.shown) for u in result]:
        return Replaced(raw, 0, 0, ["the new words would join what stands beside them into a format code"])
    return Replaced(after, count, across, left)
