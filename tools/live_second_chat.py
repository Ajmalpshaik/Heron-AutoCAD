"""A second chat for the live checks: Heron's own tools in a Python process of their own.

To the plug-in, one process is one chat (D-61), so "another chat uses this
AutoCAD" can only be measured with a second process. ``live_common.second_chat``
starts this file, sends it one call at a time and ends it again; nobody runs it
by hand, and it does nothing by itself.

In:  one line of JSON for each call: {"tool", "arguments", "drawing"}
Out: one line of JSON for each answer: {"answer": the tool's own text}

``drawing`` is the runner's own scratch drawing. A call that is not only a look at
the connection is sent only while that drawing is in front, so this process never
works in a drawing of the modeller's either. It ends when its input ends.
"""

from __future__ import annotations

import asyncio
import json
import sys
from typing import Any

import live_common as lc

# These read or pick, and change nothing in a drawing.
ANYWHERE = {"autocad_status", "autocad_use_autocad"}


def same_drawing(front: str, wanted: str) -> bool:
    return bool(wanted) and front.casefold() == wanted.casefold()


async def front_drawing() -> str:
    from autocad_mcp.core.connection import get_doc, run

    def look() -> str:
        doc = get_doc()
        return str(doc.FullName or "") or str(doc.Name)

    return await run(look)


async def answer(call: dict[str, Any]) -> str:
    from autocad_mcp.core.registry import mcp

    tool = str(call["tool"])
    try:
        if tool not in ANYWHERE and not same_drawing(await front_drawing(), str(call.get("drawing") or "")):
            return "Error: the runner's own drawing is not in front, so the second chat sent nothing."
        return lc.words_of(await mcp.call_tool(tool, call.get("arguments") or {}, None))
    except Exception as exc:  # noqa: BLE001 - said to the runner, which judges it
        return f"Error: {exc}"


async def serve(lines: Any, out: Any) -> None:
    lc.all_tools()
    while True:
        line = await asyncio.to_thread(lines.readline)
        if not line:
            return
        out.write(json.dumps({"answer": await answer(json.loads(line))}) + "\n")
        out.flush()


def main() -> None:
    # Only answers go to the pipe: a stray print of a tool goes to the error stream.
    out, sys.stdout = sys.stdout, sys.stderr
    asyncio.run(serve(sys.stdin, out))


if __name__ == "__main__":
    main()
