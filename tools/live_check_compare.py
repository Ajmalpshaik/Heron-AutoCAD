"""Live checks that ask one tool twice: once with the plug-in's fast read, once over COM (AS, AU, BB, BE, BI, BJ, BK).

Run by ``live_check.py``; see ``live_common.py`` for the rules every check keeps.

The rows compare the plug-in's answer, character by character, with the same call on a
server started with ``--no-bridge``. One process can do both. Every fast way of a tool goes
through ``_shared.faster_read`` or ``_shared.faster_change``, and both first ask
``_shared.plugin_runner``: None means "no plug-in in this job", and the tool then reads over
COM. That is all ``--no-bridge`` changes for them. ``the_way`` puts None in that one place
for one call and puts the real one back in a ``finally``.

- The gate is never touched. It keeps its own way to the plug-in: the second call too is
  begun, looked at by the padlocks and ended by the plug-in (tests/test_live_check_compare.py
  holds it to that, through the real gate).
- A comparison counts only when the two calls really went two ways (``went_two_ways``): the
  plug-in answered the first one and says so in its own log; the second asked for the fast
  way, was turned away, and no operation of the plug-in ran. Otherwise the row is not run.
- A pass also needs numbers worked out here from what the runner drew: two empty answers
  are the same text too.

What the runner draws is a small plan of its own, never a real project drawing: the rows
that ask for one say so in their evidence.
"""

from __future__ import annotations

import json
import math
import re
import time
from collections.abc import Awaitable, Callable, Coroutine, Iterator
from contextlib import contextmanager
from dataclasses import dataclass, field
from functools import wraps
from typing import Any

import live_common as lc
from live_check_open_issues import do
from live_common import Check, Context, Failed, Refused, expect, near

import autocad_mcp.tools._shared as _shared
from autocad_mcp.core import connection
from autocad_mcp.core.answers import body

Call = Callable[[], Coroutine[Any, Any, Any]]
Row = Callable[[Context], Awaitable[str]]


# ---------------------------------------------------------------------------
# One call, with the plug-in's fast way or without it
# ---------------------------------------------------------------------------


@dataclass
class Asked:
    """One operation a tool asked the plug-in for: what came back, or why it did not."""

    operation: str
    answer: dict[str, Any] | None = None
    error: str | None = None


@dataclass
class Way:
    """How one call of a tool went."""

    text: str = ""
    ran: list[Asked] = field(default_factory=list)  # the plug-in's operations the tool asked for
    turned_away: int = 0  # times it asked for the plug-in and was told there is none
    selections: int = 0  # selections made over COM
    logged: list[str] | None = None  # the operations in the plug-in's own log; None: there is no log to read
    seconds: float = 0.0

    def answer(self, operation: str) -> dict[str, Any]:
        """What the plug-in answered to that operation the first time; {} for nothing."""
        return next((a.answer for a in self.ran if a.operation == operation and a.answer is not None), {})


@contextmanager
def the_way(com: bool) -> Iterator[Way]:
    """Watch what a tool asks the plug-in for; with ``com`` it is told there is no plug-in, as with --no-bridge.

    Only the tools' own door to the plug-in's operations. The gate's is another one, and stays.
    """
    way, real = Way(), _shared.plugin_runner

    def runner() -> Callable[..., dict[str, Any]] | None:
        if com:
            way.turned_away += 1
            return None
        job = real()
        if job is None:
            return None

        def ask(operation: str, args: dict[str, Any], *timeout: float) -> dict[str, Any]:
            asked = Asked(operation)
            way.ran.append(asked)
            try:
                asked.answer = job(operation, args, *timeout)
            except BaseException as exc:
                asked.error = f"{type(exc).__name__}: {exc}"
                raise
            return asked.answer

        return ask

    _shared.plugin_runner = runner
    try:
        yield way
    finally:
        _shared.plugin_runner = real


_OPERATION = re.compile(r"operation (\w+) on (.+)$")


def logged_since(ctx: Context, before: int) -> list[str] | None:
    """The operations the plug-in's log has for the runner's own drawings since that line; None with no log at all."""
    lines = lc.addin_log_lines()
    if not lines:
        return None
    new = lines[before:] if len(lines) >= before else lines  # a new day, a new file
    ours = {str(name).casefold() for name in (ctx.scratch, *ctx.extra) if name}
    found = [match for match in map(_OPERATION.search, new) if match]
    return [match[1] for match in found if re.split(r"[\\/]", match[2].strip())[-1].casefold() in ours]


async def one_way(ctx: Context, call: Call, com: bool) -> Way:
    """One call of a tool in the runner's own drawing, and how it went."""
    lines, chosen = len(lc.addin_log_lines()), connection.selections()
    with the_way(com) as way:
        started = time.monotonic()
        way.text = str(await do(ctx, call()))
        way.seconds = time.monotonic() - started
    way.selections = connection.selections() - chosen
    way.logged = logged_since(ctx, lines)
    return way


# ---------------------------------------------------------------------------
# Judging two calls
# ---------------------------------------------------------------------------

_OLD = ("does not have the operation", "and the one running is older", "filters a read only by")


def by_plugin(way: Way, operation: str, used: bool | None = True, selects: bool = True) -> None:
    """The first call: the plug-in was asked for the operation, answered, and its log has it.

    ``used``: True when its answer is the one the tool gives (nothing selected over COM); False when
    the row says the tool must not trust it and read over COM instead; None when the row leaves it open.
    """
    asked = [a for a in way.ran if a.operation == operation]
    if not asked:
        raise Refused(f"not run: the tool never asked the plug-in for {operation} (an older plug-in, or --no-bridge), "
                      "so there was nothing to compare")
    said = next((a.error for a in asked if a.error), None)
    if said and any(words in said for words in _OLD):
        raise Refused(f"{lc.NOT_THE_NEWER_PLUGIN}: this one has no {operation}")
    expect(not said, f"the plug-in was asked for {operation} and could not do it: {clean_words(said or '')[:200]}")
    if way.logged is None:
        raise Refused("not run: the plug-in's log could not be read, so nothing shows that the plug-in did it")
    expect(operation in way.logged, f"the plug-in's log has no line 'operation {operation}' for this call: {way.logged}")
    if used and selects:
        expect(way.selections == 0, f"the plug-in answered {operation}, but the tool did not use it and read over COM")
    if used is False:
        expect(way.selections > 0, f"the plug-in's answer to {operation} was used, where the row says the tool reads over COM")


def over_com(way: Way, selects: bool = True) -> None:
    """The second call: it asked for the fast way, was turned away, and the plug-in did nothing for it."""
    ran = [a.operation for a in way.ran] + (way.logged or [])
    if ran or not way.turned_away or (selects and not way.selections):
        raise Refused(f"not run: the second call did not take the COM way (the plug-in did {ran or 'nothing'}, turned away "
                      f"{way.turned_away} time(s), {way.selections} selection(s) over COM), so nothing was compared")


def clean_words(text: str) -> str:
    """Words for the evidence, without a folder of this PC in them: the register is public."""
    return re.sub(r"[A-Za-z]:[\\/][^\"\n]*[\\/]", "<folder>/", text)


def plain(raw: str) -> str:
    """The tool's own answer: without the plain first line and the notes the gate adds (heron...)."""
    words = body(raw)
    try:
        found = json.loads(words)
    except ValueError:
        return words
    if isinstance(found, dict):
        found = {key: value for key, value in found.items() if not key.startswith("heron")}
    return json.dumps(found, indent=1)


def first_difference(one: str, other: str) -> str:
    at = next((i for i, (a, b) in enumerate(zip(one, other, strict=False)) if a != b), min(len(one), len(other)))
    start = max(0, at - 50)
    return clean_words(f"at character {at} the plug-in has ...{one[start:at + 60]!r} and COM ...{other[start:at + 60]!r}")


def same(fast: str, com: str, what: str) -> None:
    one, other = plain(fast), plain(com)
    expect(one == other, f"{what} differs: {first_difference(one, other)}")


@dataclass
class Both:
    """The two answers to one question, the same text; ``data`` is that answer (a CSV text under "text")."""

    data: dict[str, Any]
    fast: Way
    com: Way


async def both_ways(ctx: Context, what: str, call: Call, operation: str, used: bool | None = True,
                    selects: bool = True) -> Both:
    """Ask the same tool with the plug-in and over COM, prove it went two ways, and compare the answers as text.

    ``selects=False`` for a tool that reads over COM without a selection: there the count of them shows nothing.
    """
    fast = await one_way(ctx, call, com=False)
    data = lc.parse(fast.text) if not body(fast.text).startswith("Error:") else {"error": lc.refusal(fast.text)}
    if "error" in data and any(w in str(data["error"]).lower() for w in ("padlock", "press heron", "not connected")):
        raise Refused(clean_words(str(data["error"])))
    by_plugin(fast, operation, used, selects)
    com = await one_way(ctx, call, com=True)
    over_com(com, selects)
    same(fast.text, com.text, what)
    if "error" in data:
        raise Failed(f"{what} was refused, both ways: {clean_words(str(data['error']))[:200]}")
    return Both(data, fast, com)


HOW = ("Both ways in one process: the plug-in's log shows '{}' for the first call; for the second its fast read was "
       "withheld and it read over COM (not a second --no-bridge server)")
PLAN = "Not read: a real project drawing; this was a small plan the runner drew"


def how(*operations: str) -> str:
    return HOW.format("', '".join(f"operation {name}" for name in operations))


CHECKS: tuple[Check, ...] = ()

BY_EYE: dict[str, str] = {}
