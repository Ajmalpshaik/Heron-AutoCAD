"""What the live checks of BP, BS1 and CC1 look for is what Heron really answers: its own code, not a recording.

These answers come before anything is sent to AutoCAD, so Heron's own words can be read offline.
"""

from __future__ import annotations

import asyncio

import pytest
from live_fakes import load
from live_rows import ctx_with

lc = load("live_common")
sessions_rows = load("live_check_sessions")
drawings_rows = load("live_check_drawings")


@pytest.fixture
def at_home(monkeypatch, tmp_path):
    """The runner's own drawing is in front, and holds what the row put in it."""

    async def nothing(*args, **kwargs):
        return None

    monkeypatch.setattr(lc, "in_front", nothing)
    ctx = ctx_with()
    ctx.folder = tmp_path

    async def fresh(ctx, name=None, check=True):
        ctx.extra.append(name)
        return name

    async def close(ctx, name):
        ctx.extra.remove(name)

    monkeypatch.setattr(lc, "fresh", fresh)
    monkeypatch.setattr(lc, "close_drawing", close)
    return ctx


def test_a_wrong_name_is_refused_as_bp1_reads_it(at_home):
    said = asyncio.run(sessions_rows.bp1_a_wrong_name_is_refused(at_home))
    assert "no layer list" in said


def test_dryrun_is_refused_as_bp2_reads_it():
    raw = asyncio.run(_chat("autocad_delete_entities", {"handles": ["1A"], "confirm": True, "dryrun": True}))
    sessions_rows._nothing_sent(raw, "an erase")
    assert "Did you mean 'dry_run'?" in lc.refusal(raw)


async def _chat(tool, arguments):
    from autocad_mcp.core.registry import mcp

    lc.all_tools()
    return lc.words_of(await mcp.call_tool(tool, arguments, None))


def test_a_wrong_name_in_a_step_is_refused_as_bp3_reads_it(at_home, monkeypatch):
    async def line(ctx, y):
        return "L1"

    async def one(ctx):
        return 1

    monkeypatch.setattr(sessions_rows, "_line", line)
    monkeypatch.setattr(lc, "objects", one)
    assert "refused naming step 2" in asyncio.run(sessions_rows.bp3_a_wrong_name_in_a_step_stops_all(at_home))


def test_two_autocads_and_none_picked_as_bs1_and_the_runner_read_it(monkeypatch, capsys):
    from autocad_mcp.core import bridge, connection, diagnose, gate, sessions

    found = [{"pid": pid, "acad_version": "26.0s (LMS Tech)", "plugin_version": "1.10.0"} for pid in (11, 22)]
    monkeypatch.setenv("HERON_AUTOCAD_BRIDGE", "on")
    monkeypatch.setattr(diagnose, "connected_autocads", lambda folder=None: list(found))
    monkeypatch.setattr(sessions, "FRESH", 0.0)
    monkeypatch.setattr(bridge.Bridge, "front_drawing", lambda self, timeout=1.0: "Drawing1.dwg")

    async def pick(ctx, pid):
        sessions.stay_in(None)

    def as_new():
        sessions.forget()
        connection.invalidate()
        gate.reset()

    monkeypatch.setattr(sessions_rows, "_pick", pick)
    try:
        as_new()
        assert asyncio.run(load("live_check").ready(lc.Context())) == 1
        assert "--autocad" in capsys.readouterr().out
        sessions.choose(11)
        said = asyncio.run(sessions_rows.bs1_no_autocad_picked_is_asked(lc.Context()))
    finally:
        as_new()
    assert "process 11" in said and "process 22" in said


def test_a_dry_run_of_a_job_as_cc1_reads_it(at_home, monkeypatch):
    async def none(ctx):
        return 0

    monkeypatch.setattr(lc, "objects", none)
    said = asyncio.run(drawings_rows.cc1_a_job_is_checked_and_a_slip_named(at_home))
    assert said.startswith("12 steps checked")


def test_the_pairing_words_of_cb1():
    from autocad_mcp.core import releases

    newest = releases.RELEASES[-1]
    assert releases.pairing(*newest).startswith("MATCH") and newest[0] in releases.pairing(*newest)
    old = releases.pairing(releases.RELEASES[0][0], newest[1])
    assert old.startswith("DIFFERENT RELEASES") and "The plug-in is the older part" in old


def test_another_chats_hold_is_said_as_bs7_and_cb2_read_it():
    """The plug-in writes these words itself (Texts.cs), and the gate gives autocad_status the name."""
    from autocad_mcp.core import gate

    texts = (lc.ROOT / "autocad" / "Heron.AutoCAD.Bridge" / "Texts.cs").read_text(encoding="utf-8")
    for words in ("in use by another chat", "It frees itself after ", " quiet minutes", "HERONFREE", " s ago"):
        assert words in texts, words
    assert "in_use_by_another_chat" in gate.CONNECTED_ALL_THE_SAME.values()
