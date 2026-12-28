"""The tool catalogue (docs/TOOL-CATALOGUE.md and docs/tools/) covers every tool and is not stale. No AutoCAD."""

from __future__ import annotations

import asyncio
import importlib.util
import sys
from pathlib import Path

import pytest

from autocad_mcp.core.registry import mcp
from autocad_mcp.tools import register_all

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"


def _load(name="make_tool_catalogue"):
    spec = importlib.util.spec_from_file_location(name, ROOT / "tools" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


maker = _load()


def _capabilities():
    return _load("export_capabilities")


@pytest.fixture(scope="module")
def names():
    register_all()
    return sorted(t.name for t in asyncio.run(mcp.list_tools()))


@pytest.fixture(scope="module")
def pages():
    return maker.generate()


@pytest.fixture(scope="module")
def generated(pages):
    """The text of every group page, one after another."""
    return "\n".join(text for name, text in pages.items() if name != maker.INDEX)


def _on_disk():
    return "\n".join(path.read_text(encoding="utf-8") for path in sorted((DOCS / "tools").glob("*.md")))


def test_every_tool_is_in_a_group(names):
    assert set(names) == set(maker.GROUP_OF)


def test_catalogue_names_every_tool(names):
    assert maker.missing_from(_on_disk(), names) == [], "run python tools/make_tool_catalogue.py"
    index = (DOCS / maker.INDEX).read_text(encoding="utf-8")
    assert f"**{len(names)}** tools" in index
    # Each tool is listed once, and its link opens the page that has its section.
    for name in names:
        page = maker.page_of(next(title for key, title, _ in maker.GROUPS if key == maker.GROUP_OF[name]))
        assert index.count(f"| [`{name}`]({page}#{name}) |") == 1, name
        assert f"### `{name}`" in (DOCS / page).read_text(encoding="utf-8"), name


def test_missing_tool_is_caught(names):
    text = _on_disk().replace("### `autocad_loft`", "### `autocad_lost`")
    assert maker.missing_from(text, names) == ["autocad_loft"]


def test_catalogue_is_not_stale(pages):
    assert maker.stale_pages(pages) == [], "run python tools/make_tool_catalogue.py"


def test_a_changed_a_missing_and_a_left_over_page_are_stale(pages):
    first, second = list(pages)[1:3]
    changed = {name: text for name, text in pages.items() if name != second} | {first: "x", "tools/new.md": "x"}
    assert maker.stale_pages(changed) == sorted([first, second, "tools/new.md"])


def test_every_section_has_every_part(generated):
    parts = ("**What it does.**", "**The problem it solves.**", "**Where to find it.**", "**How to use it.**",
             "**What it needs from you.**", "**The result to expect.**", "**Limits and versions.**", "**Live proof.**")
    sections = generated.split("\n### `")[1:]
    assert sections
    for section in sections:
        for part in parts:
            assert part in section, section.splitlines()[0]


def test_proof_lines_come_from_the_register(generated):
    # Every section ends in a proof line, and a tool that no register row names says so.
    assert generated.count("**Live proof.**") == len(maker.GROUP_OF)
    assert "**NO ROW**" in generated or "**NOT RUN**" in generated


def test_a_played_job_is_not_called_one_undo_step(generated):
    # Each of its steps is a call of its own, and its dry run sends nothing (D-176).
    section = generated.split("\n### `autocad_play_steps`")[1].split("\n### `")[0]
    assert "It is one undo step" not in section and "UNDO mark" not in section
    assert "no single undo" in section and "sends nothing" in section
    assert "It is one undo step" in generated.split("\n### `autocad_batch_draw`")[1].split("\n### `")[0]


def test_a_sequence_and_a_saved_command_are_not_one_undo_step_either(generated):
    # Each step keeps its own (tools/sequence.py), and their dry run checks the steps and runs none (D-180).
    for tool in ("autocad_sequence", "autocad_saved_command"):
        section = generated.split(f"\n### `{tool}`")[1].split("\n### `")[0]
        assert "It is one undo step" not in section and "UNDO mark" not in section, tool
        assert "an undo step of its own" in section and "runs none" in section, tool


def test_no_page_comes_near_githubs_render_limit(pages):
    # GitHub stops rendering a Markdown file at 512 KB, and a page is hard to read long before that.
    for name, text in pages.items():
        assert len(text.encode("utf-8")) < 200_000, f"{name}: split its group in _G"


def test_every_plugin_operation_has_the_release_it_first_came_in():
    # A new operation has to be added under None ("in no release yet"), and moved to its number at the release.
    listed = [name for names in maker.OPERATIONS_SINCE.values() for name in names]
    assert len(listed) == len(set(listed))
    assert set(listed) == set(_capabilities().plugin_operations())


def test_the_newest_operation_decides_which_plugin_a_tool_needs():
    assert maker.first_plugin(["add_light"]) == "1.8.0"
    assert maker.first_plugin(["add_light", "add_wipeout"]) == "1.9.2"
    assert maker.first_plugin(["change_light", "add_light"]) == "1.11.0"
