"""The help a chat reads names only inputs and tools that exist (seen in 2026-12: draw_ellipse said major_axis)."""

from __future__ import annotations

import asyncio
import importlib
import pkgutil
import re

import autocad_mcp.tools
from autocad_mcp.core.registry import mcp

for _module in pkgutil.iter_modules(autocad_mcp.tools.__path__):
    importlib.import_module(f"autocad_mcp.tools.{_module.name}")
TOOLS = {tool.name: (set((getattr(tool, "input_schema", None) or tool.inputSchema)["properties"]), tool.description or "")
         for tool in asyncio.run(mcp.list_tools())}
# name=value after an arrow in an example: what to call this tool with.
CALL = re.compile(r"->((?:(?!->|- Use when|- Don't use|\n\s*\n).)*)", re.S)
NAMED = re.compile(r"(?<![\w.(])([a-z][a-z_0-9]*)=(?!=)")
OTHER = re.compile(r"\b(autocad_[a-z0-9_]+)\(([^()]*)\)")


def test_every_tool_is_read():
    assert len(TOOLS) > 200


def test_a_call_written_out_for_a_tool_uses_its_inputs():
    wrong = [f"{name}: {tool}({word}=...)" for name, (_, words) in TOOLS.items() for tool, inside in OTHER.findall(words) if tool in TOOLS
             for word in re.findall(r"(?:^|[,\s])([a-z][a-z_0-9]*)=", inside) if word not in TOOLS[tool][0]]
    assert not wrong


def test_an_example_uses_the_tools_own_inputs():
    wrong = []
    for name, (inputs, words) in TOOLS.items():
        for said in CALL.findall(words):
            said = OTHER.sub("", said)
            wrong += [f"{name}: {word}=" for word in NAMED.findall(said) if word not in inputs]
    assert not wrong


def test_the_help_names_no_tool_that_is_not_there():
    # autocad_default is a value autocad_geo_location answers, not a tool.
    named = {(name, tool) for name, (_, words) in TOOLS.items() for tool in re.findall(r"\bautocad_[a-z0-9_]*[a-z0-9]\b(?!_)", words)}
    assert not [pair for pair in named if pair[1] not in TOOLS and pair[1] != "autocad_default"]
