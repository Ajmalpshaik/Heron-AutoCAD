"""A parameter the tool does not have is refused, never dropped (D-161, #314).

The MCP SDK checks the parameters a tool has and drops, without a word, the
ones it does not. So a filter that was not there answered as if it had been
used, and a misspelt safety parameter was lost: ``dryrun=true`` on a delete
ran the delete for real. ``install`` checks the raw arguments of every call
against the names the tool's own schema shows the chat, before the gate and
before anything is sent; one check for all the tools, so no tool has to
remember it. A sequence asks the same question of each step (tools/sequence.py),
which covers saved commands and the palette too: both run their steps there.

Only the names are looked at, one level deep. What is inside a list of objects
(the operations of a batch, the cells of a table) is each tool's own: it refuses
a name it does not take, or does the work and names it (``unused.py``, D-178).
"""

from __future__ import annotations

import difflib
import re
from collections.abc import Iterable
from typing import Any

from . import answers, audit
from . import bridge as bridge_module
from .risk import RISK, Risk

# What a host may put among the arguments itself; never the chat's own words.
FROM_THE_HOST = frozenset({"_meta"})
# Some hosts cannot call a tool with no parameters, and send this made-up one.
FILLER = "random_string"
LONGEST_NAME = 60  # characters of an unknown name repeated back
MOST_NAMES = 8


def plain(name: Any) -> str:
    """A parameter name as people misspell it: dryRun, dry-run and dryrun are all dry_run."""
    return re.sub(r"[^a-z0-9]", "", str(name).lower())


def takes(tool: Any) -> list[str]:
    """The parameters a registered tool has, by the names its schema gives the chat."""
    return list((tool.parameters or {}).get("properties") or {})


def closest(name: Any, allowed: Iterable[str]) -> str | None:
    """The parameter that was probably meant, or None."""
    by_plain = {plain(one): one for one in allowed}
    found = difflib.get_close_matches(plain(name), list(by_plain), n=1, cutoff=0.75)
    return by_plain[found[0]] if found else None


def short(name: Any) -> str:
    """An unknown name on one line, never long."""
    said = " ".join(str(name).split())
    return said if len(said) <= LONGEST_NAME else said[: LONGEST_NAME - 3] + "..."


def quoted(name: Any) -> str:
    """An unknown name said back: in quotes, on one line, never long."""
    return f"'{short(name)}'"


def unknown(tool: Any, arguments: dict[str, Any], *, from_host: bool = False) -> str | None:
    """What is wrong with the names of these arguments, or None when the tool has them all.

    from_host: the arguments came from an MCP host, which may add its own.
    Only names are said back, never a value.
    """
    allowed = takes(tool)
    stray = [name for name in arguments if name not in allowed]
    if from_host:
        extra = FROM_THE_HOST if allowed else FROM_THE_HOST | {FILLER}
        stray = [name for name in stray if name not in extra]
    if not stray:
        return None
    named = ", ".join(quoted(name) for name in stray[:MOST_NAMES])
    if len(stray) > MOST_NAMES:
        named += f" and {len(stray) - MOST_NAMES} more"
    said = f"{tool.name} has no parameter{'s' if len(stray) > 1 else ''} {named}."
    for name in stray[:MOST_NAMES]:
        meant = closest(name, allowed)
        if meant:
            said += f" Did you mean '{meant}'" + (f" for {quoted(name)}?" if len(stray) > 1 else "?")
        elif plain(name) == "dryrun" and RISK.get(tool.name) in (Risk.READ, Risk.VIEW):
            said += " It is not a change tool, so it has no dry run."
    return said + (f" It takes: {', '.join(allowed)}." if allowed else " It takes no parameters.")


def refusal(tool: Any, wrong: str) -> str:
    """The answer to a call refused for its names: the plain line first (D-62), then why."""
    text = f"Error: {wrong} {bridge_module.NOTHING_SENT}"
    facts = answers.Facts(text, ok=False, outcome="refused", refused_by_heron=True)
    return answers.with_line(text, answers.line(facts))


def install(server: Any) -> None:
    """Check the names of every call's arguments before the tool sees them.

    ``call_tool`` is the one place every call from a host passes with its raw
    arguments, in every mcp 2.x; past it the SDK has dropped the names it does
    not know. A tool the server does not have goes on to the SDK's own answer.
    """
    original = server.call_tool
    if getattr(original, "_heron_inputs", False):
        return

    async def call_tool(name: str, arguments: dict[str, Any], context: Any = None) -> Any:
        tool = server._tool_manager.get_tool(name)
        wrong = unknown(tool, arguments, from_host=True) if tool and arguments else None
        if wrong is None:
            return await original(name, arguments, context)
        # Audited like any refusal; the names the chat made up are not kept (D-67).
        level = RISK.get(name)
        audit.record(
            conversation=bridge_module.CONVERSATION,
            tool=name,
            risk=level.value if level else "",
            drawing="",
            ok=False,
            outcome="refused",
            ms=0,
            reason="bad_input",
        )
        # As the tool's own text answer would go back, so every host reads it the same way.
        return tool.fn_metadata.convert_result(refusal(tool, wrong))

    call_tool._heron_inputs = True  # type: ignore[attr-defined]
    server.call_tool = call_tool
