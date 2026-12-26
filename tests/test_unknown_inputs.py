"""A parameter the tool does not have is refused before anything is sent (D-161, #314).

The calls here go the way a host's do: an MCP client, the server's own
tools/call handler, and the SDK's argument check.
"""

from __future__ import annotations

import asyncio
import json

import pytest
import test_gate
from mcp.client import Client

from autocad_mcp.core import answers, audit, gate, inputs
from autocad_mcp.core.bridge import NOTHING_SENT
from autocad_mcp.core.errors import AutocadError
from autocad_mcp.core.registry import mcp
from autocad_mcp.tools import register_all, saved_commands, sequence
from autocad_mcp.tools.sequence import plan_steps

register_all()
TOOLS = sorted(mcp._tool_manager.list_tools(), key=lambda tool: tool.name)
env = test_gate.env

LINE = {"tool": "autocad_draw_line", "args": {"start": [0, 0], "end": [100, 0]}}
DELETE = {"handles": ["A1"], "confirm": True}


def over_mcp(name: str, arguments: dict | None):
    async def main():
        async with Client(mcp) as client:
            return await client.call_tool(name, arguments)

    return asyncio.run(main())


@pytest.fixture
def reached(monkeypatch):
    """The calls that got as far as the gate; none of them goes further."""
    calls: list[tuple[str, dict]] = []

    async def guarded(tool, work, dry_run=False, args=None):
        calls.append((tool, dict(args or {}, dry_run=dry_run or (args or {}).get("dry_run", False))))
        return "through"

    monkeypatch.setattr(gate, "guarded", guarded)
    return calls


@pytest.fixture
def lines(monkeypatch):
    kept: list[dict] = []
    monkeypatch.setattr(audit, "record", lambda **fields: kept.append(fields))
    return kept


# ---- one call, the way a host sends it ---------------------------------------


def test_a_filter_the_layer_list_does_not_have_is_refused(reached):
    text = over_mcp("autocad_list_layers", {"pattern": "E-*"}).content[0].text
    first, body = answers.split(text)
    assert first == "REFUSED - nothing was sent to AutoCAD."
    assert body.startswith("Error: autocad_list_layers has no parameter 'pattern'. It takes: include_entity_counts")
    assert body.endswith(NOTHING_SENT) and "E-*" not in text
    assert reached == []


def test_a_misspelt_dry_run_never_erases(reached):
    text = over_mcp("autocad_delete_entities", {**DELETE, "dryrun": True}).content[0].text
    assert text.startswith("REFUSED - ")
    assert "has no parameter 'dryrun'. Did you mean 'dry_run'?" in text and "handles, " in text
    assert NOTHING_SENT in text
    assert reached == []


def test_the_refusal_has_the_shape_of_any_text_answer(reached):
    refused = over_mcp("autocad_list_layers", {"pattern": "E-*"})
    answered = over_mcp("autocad_list_layers", {})
    assert refused.is_error is answered.is_error
    assert refused.structured_content == {"result": refused.content[0].text}
    assert answered.structured_content == {"result": "through"}


@pytest.mark.parametrize("tool", TOOLS, ids=lambda tool: tool.name)
def test_every_tool_refuses_a_parameter_it_does_not_have(tool, reached, lines):
    text = over_mcp(tool.name, {"zz_not_a_parameter": "secret value"}).content[0].text
    assert text.startswith("REFUSED - nothing was sent to AutoCAD.")
    assert f"{tool.name} has no parameter 'zz_not_a_parameter'." in text and NOTHING_SENT in text
    assert all(name in text for name in inputs.takes(tool))
    assert "secret value" not in text and reached == []
    assert [(line["tool"], line["outcome"], line["reason"]) for line in lines] == [(tool.name, "refused", "bad_input")]


@pytest.mark.parametrize("tool", TOOLS, ids=lambda tool: tool.name)
def test_every_parameter_a_tool_has_is_let_through(tool):
    """The names shown to the chat are the names the SDK's own check reads."""
    fields = tool.fn_metadata.arg_model.model_fields.items()
    assert set(inputs.takes(tool)) == {field.alias or name for name, field in fields}
    assert inputs.unknown(tool, dict.fromkeys(inputs.takes(tool))) is None


def test_the_audit_line_is_a_refusal_without_the_made_up_name(reached, lines):
    over_mcp("autocad_delete_entities", {**DELETE, "dryrun": True})
    assert len(lines) == 1 and lines[0]["risk"] == "change" and lines[0]["ok"] is False
    assert "dryrun" not in json.dumps(lines) and "A1" not in json.dumps(lines)
    assert lines[0]["reason"] in audit.REASONS


# ---- what is not refused --------------------------------------------------------


def test_what_a_host_adds_itself_is_not_refused(reached):
    assert over_mcp("autocad_list_layers", {"_meta": {"progressToken": 7}}).content[0].text == "through"
    # A tool with no parameters: some hosts send this one, since they cannot send none.
    assert over_mcp("autocad_list_views", {"random_string": "x"}).content[0].text == "through"
    assert over_mcp("autocad_list_views", None).content[0].text == "through"
    assert over_mcp("autocad_delete_entities", {**DELETE, "dry_run": True}).content[0].text == "through"
    assert reached[-1] == ("autocad_delete_entities", {**reached[-1][1], "confirm": True, "dry_run": True})


def test_the_filler_is_refused_by_a_tool_that_has_parameters(reached):
    assert over_mcp("autocad_list_layers", {"random_string": "x"}).content[0].text.startswith("REFUSED - ")


def test_a_tool_that_is_not_there_keeps_the_sdks_own_answer():
    result = over_mcp("autocad_nope", {"pattern": "x"})
    assert result.is_error and "Unknown tool" in result.content[0].text


def test_a_missing_parameter_keeps_the_sdks_own_answer(reached):
    result = over_mcp("autocad_move_entities", {"displacement": [1, 0]})
    assert result.is_error and "handles" in result.content[0].text and reached == []


# ---- the words -------------------------------------------------------------------


def tool(name: str):
    return mcp._tool_manager.get_tool(name)


@pytest.mark.parametrize("name", ["dryrun", "dryRun", "dry-run", "DRY_RUN", "dry_runn"])
def test_the_parameter_that_was_meant_is_named(name):
    assert "Did you mean 'dry_run'?" in inputs.unknown(tool("autocad_delete_entities"), {name: True})


def test_nothing_is_suggested_when_nothing_is_close():
    assert "Did you mean" not in inputs.unknown(tool("autocad_list_layers"), {"pattern": 1})


def test_several_unknown_names_are_all_said():
    said = inputs.unknown(tool("autocad_delete_entities"), {"dryrun": True, "handle": "A1", "zzz": 1})
    assert "has no parameters 'dryrun', 'handle', 'zzz'." in said
    assert "'dry_run' for 'dryrun'?" in said and "'handles' for 'handle'?" in said


def test_a_dry_run_of_a_read_and_a_tool_with_no_parameters():
    assert "not a change tool" in inputs.unknown(tool("autocad_list_layers"), {"dry_run": True})
    assert inputs.unknown(tool("autocad_list_views"), {"x": 1}).endswith("It takes no parameters.")


def test_a_long_or_broken_name_stays_one_short_line():
    said = inputs.unknown(tool("autocad_list_views"), {"a\nb" * 500: 1, **{f"n{i}": 1 for i in range(50)}})
    assert "\n" not in said and "and 43 more" in said and len(said) < 400


# ---- steps: sequence, saved commands, the palette ----------------------------------


def test_a_step_with_an_unknown_parameter_stops_the_plan():
    with pytest.raises(AutocadError) as exc:
        plan_steps([LINE, LINE, {"tool": "autocad_delete_entities", "args": {**DELETE, "dryrun": True}}])
    said = str(exc.value)
    assert said.startswith("Step 3 ('autocad_delete_entities'): autocad_delete_entities has no parameter 'dryrun'.")
    assert "Did you mean 'dry_run'?" in said and said.endswith("Nothing was run.")


def test_a_sequence_with_one_bad_step_runs_none_of_them(env, monkeypatch):
    """The unknown name used to fail only when its step came, with the steps before it already drawn."""
    ran = []

    async def call(step, args):
        ran.append(step.name)
        return "{}"

    monkeypatch.setattr(sequence, "_call", call)
    steps = [LINE, {"tool": "autocad_list_layers", "args": {"pattern": "E-*"}}]
    text = over_mcp("autocad_sequence", {"steps": steps}).content[0].text
    assert text.startswith("REFUSED - ") and "Step 2 ('autocad_list_layers')" in text
    assert ran == []


@pytest.mark.parametrize(
    "stray",
    [
        {"args": DELETE, "dry_run": True},  # it was dropped there, and the step ran for real
        {"args": DELETE, "dryRun": True},
        {"args": DELETE, "arguments": {"dry_run": True}},  # both spellings: the second was dropped
        {"params": DELETE},  # the arguments under another name, in a step with none
    ],
)
def test_what_a_step_would_lose_beside_its_args_is_refused(stray):
    with pytest.raises(AutocadError) as exc:
        plan_steps([{"tool": "autocad_delete_entities", **stray}])
    said = str(exc.value)
    assert "Step 1" in said and f"'{list(stray)[-1]}'" in said and "'args'" in said and "Nothing was run." in said


def test_a_steps_own_notes_are_still_allowed():
    """A saved command that ran before still runs, a note named like a parameter included."""
    notes = {"label": "wall", "comment": "north side", "index": 1, "layer": "walls", "from": {"sheet": "E-101"}}
    planned = plan_steps([{**LINE, **notes, "dry_run": False}])
    assert planned[0]["label"] == "wall" and planned[0]["args"] == LINE["args"]
    # The layer list has no dry run to lose.
    plan_steps([{"tool": "autocad_list_layers", "args": {}, "dry_run": True}])


def test_a_saved_command_with_an_unknown_parameter_is_neither_saved_nor_run(env):
    bad = [{"tool": "autocad_list_layers", "args": {"pattern": "{{which}}"}}]
    with pytest.raises(AutocadError, match="no parameter 'pattern'"):
        saved_commands.check("bad", bad, {"which": {"example": "E-*"}})
    folder = saved_commands.commands_dir()
    folder.mkdir(parents=True)
    record = {"name": "old one", "inputs": {"which": {"example": "E-*"}}, "steps": bad}
    (folder / "old-one.json").write_text(json.dumps(record), encoding="utf-8")
    # The palette's own way in: the tool itself, not a host's call.
    text = asyncio.run(saved_commands.autocad_saved_command(action="run", name="old one", inputs={"which": "E-*"}))
    assert text.startswith("REFUSED - ") and "no parameter 'pattern'" in text and "Nothing was run." in text


def test_installing_twice_checks_once():
    class Server:
        async def call_tool(self, name, arguments, context=None): ...

    server = Server()
    inputs.install(server)
    once = server.call_tool
    inputs.install(server)
    assert server.call_tool is once


def test_a_steps_refusal_is_audited_with_the_same_reason():
    with pytest.raises(AutocadError) as exc:
        plan_steps([{"tool": "autocad_list_layers", "args": {"pattern": "E-*"}}])
    assert audit.reason_of(f"Error: {exc.value}") == "bad_input"
