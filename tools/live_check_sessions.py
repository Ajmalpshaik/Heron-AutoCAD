"""Live checks for several AutoCADs and several chats at once (groups BP, BS, BX, CB1, CB2, CB6, CB7, CD1-CD8).

Run by ``live_check.py``; see ``live_common.py`` for the rules every check keeps.

Two AutoCADs: the rows that need them say so when only one is connected. They never
start or close an AutoCAD. In the second one they work in a new drawing, saved at once
in the runner's own folder and closed again while that AutoCAD is still the one picked;
then the first is picked again, also when the row failed.

Two chats: to the plug-in one process is one chat, so the second chat is a Python
process of its own (``live_second_chat.py``), started and ended by the row.
"""

from __future__ import annotations

import asyncio
import re
from collections.abc import Awaitable, Callable
from contextlib import suppress
from functools import wraps
from typing import Any

import live_common as lc
from live_check_drawings import (
    close_all_but,
    in_a_saved_drawing,
    second_chat_in,
    second_chat_out,
)
from live_check_open_issues import data, do, read, refused, there
from live_common import Check, Context, Refused, expect

from autocad_mcp.core import releases
from autocad_mcp.tools import activity, document, draw

# ---------------------------------------------------------------------------
# BP - a parameter the tool does not have
# ---------------------------------------------------------------------------


async def _line(ctx: Context, y: float) -> str:
    return str((await data(ctx, draw.autocad_draw_line(start=[0, y], end=[1000, y])))["handle"])


def _nothing_sent(said: str, what: str) -> None:
    expect(lc.first_line(said) == "REFUSED - nothing was sent to AutoCAD.", f"{what}: the first line is '{lc.first_line(said)[:140]}'")


@in_a_saved_drawing("lc-bp1.dwg")
async def bp1_a_wrong_name_is_refused(ctx: Context) -> str:
    raw = await lc.as_chat(ctx, "autocad_list_layers", {"pattern": "E-*"})
    _nothing_sent(raw, "a list with 'pattern'")
    said = lc.refusal(raw)
    expect("no parameter 'pattern'" in said, f"it does not name 'pattern': {said[:200]}")
    expect("It takes:" in said and "name" in said.split("It takes:")[1], f"it does not say what the tool takes: {said[:240]}")
    return f"'{lc.first_line(raw)}' Then: '{said[:150]}'; no layer list"


@in_a_saved_drawing("lc-bp2.dwg")
async def bp2_dryrun_is_not_dry_run(ctx: Context) -> str:
    kept, last = await _line(ctx, 0), await _line(ctx, 500)
    raw = await lc.as_chat(ctx, "autocad_delete_entities", {"handles": [kept], "confirm": True, "dryrun": True})
    _nothing_sent(raw, "an erase with 'dryrun'")
    said = lc.refusal(raw)
    expect("Did you mean 'dry_run'?" in said, f"it does not offer dry_run: {said[:200]}")
    expect(await there(ctx, kept), "it refused, and the line is gone all the same")
    # A step the refused call had left would be what this Ctrl+Z takes, and the last line would stay.
    await lc.by_hand_undo(ctx)
    now = [await there(ctx, kept), await there(ctx, last)]
    expect(now == [True, False], f"after one Ctrl+Z the two lines are there: {now}, so the refused call left an undo step")
    tried = str(lc.body(await lc.as_chat(ctx, "autocad_delete_entities", {"handles": [kept], "confirm": True, "dry_run": True})))
    expect(not tried.startswith("Error:"), f"the real dry run was refused: {tried[:200]}")
    expect(await there(ctx, kept), "the dry run erased the line")
    return ("refused, asking for 'dry_run'; the line stays, and one Ctrl+Z took the line drawn before it, so there was no new "
            "undo step; with dry_run=true a dry run, and the line stays")


@in_a_saved_drawing("lc-bp3.dwg")
async def bp3_a_wrong_name_in_a_step_stops_all(ctx: Context) -> str:
    await _line(ctx, 0)
    said = lc.refusal(await lc.as_chat(ctx, "autocad_sequence", {"steps": [
        {"tool": "autocad_draw_line", "args": {"start": [0, 500], "end": [1000, 500]}},
        {"tool": "autocad_list_layers", "args": {"pattern": "E-*"}},
    ]}))
    expect(re.search(r"step 2\b", said, re.IGNORECASE) and "pattern" in said, f"it does not name step 2 and 'pattern': {said[:200]}")
    count = await lc.objects(ctx)
    expect(count == 1, f"the drawing has {count} objects, not the one line from before")
    return f"refused naming step 2 ('{said[:150]}...'); the second line was not drawn"


# ---------------------------------------------------------------------------
# BS - two AutoCADs
# ---------------------------------------------------------------------------


async def _pick(ctx: Context, pid: int) -> None:
    """Pick that AutoCAD and look at it, as a chat does. Not through ``do``: another drawing can be in front there."""
    out = read(await document.autocad_use_autocad(pid=pid))
    expect(out.get("in_use") == pid, f"process {pid} was asked for, and in use is {out.get('in_use')}")
    read(await document.autocad_status())


async def _two(ctx: Context) -> tuple[int, int]:
    """The process numbers of the AutoCAD this run works in, and of another one with Heron pressed."""
    out = read(await document.autocad_use_autocad())
    others = [int(row["pid"]) for row in out.get("connected") or [] if row["pid"] != out.get("in_use")]
    if out.get("in_use") is None or not others:
        raise Refused("needs a second AutoCAD: open one more, press Heron in it, and turn Changes on there")
    return int(out["in_use"]), others[0]


TwoRow = Callable[[Context, int, int], Awaitable[str]]


def in_two_autocads(name: str) -> Callable[[TwoRow], Callable[[Context], Awaitable[str]]]:
    """A new drawing of the runner's own in each: ``<name>-a.dwg`` in the first, ``<name>-b.dwg`` in the second.

    The row starts with the first AutoCAD picked. Both drawings are closed in their own AutoCAD, and the
    first is picked again, however the row ends.
    """

    def around(row: TwoRow) -> Callable[[Context], Awaitable[str]]:
        @wraps(row)
        async def run(ctx: Context) -> str:
            first, second = await _two(ctx)
            already = list(ctx.extra)
            await lc.fresh(ctx, f"{name}-a.dwg")
            in_first = list(ctx.extra)
            try:
                await _pick(ctx, second)
                locks = await lc.read_padlocks() or {}
                if not locks.get("changes") or locks.get("ask_to_keep"):
                    raise Refused("in the second AutoCAD, turn Changes on and Ask to Keep off, then run the row again")
                await lc.fresh(ctx, f"{name}-b.dwg")
                await _pick(ctx, first)
                return await row(ctx, first, second)
            finally:
                in_second = [n for n in ctx.extra if n not in in_first]
                try:
                    if in_second:
                        await _pick(ctx, second)
                        await close_all_but(ctx, in_first)
                finally:
                    await _pick(ctx, first)
                    await close_all_but(ctx, [*already, *in_second])

        return run

    return around


async def bs1_no_autocad_picked_is_asked(ctx: Context) -> str:
    first, _ = await _two(ctx)
    pids = [int(row["pid"]) for row in read(await document.autocad_use_autocad())["connected"]]
    await lc.no_autocad_picked()
    try:
        # Only a look: a change without a pick could land in a drawing of the modeller's if Heron had a fault here.
        said = refused(await document.autocad_status(), f"{len(pids)} AutoCADs are connected to Heron", "a look with no AutoCAD picked")
    finally:
        await _pick(ctx, first)
    missing = [pid for pid in pids if f"process {pid}" not in said]
    expect(not missing, f"process {missing} is not named: {said[:260]}")
    expect(len(re.findall(r"AutoCAD 20\d\d", said)) >= len(pids), f"not each one has its year: {said[:260]}")
    expect(len(re.findall(r"in front|no drawing open", said)) >= len(pids), f"not each one has its drawing: {said[:260]}")
    return f"refused: '{said[:230]}...'. Not read: a change with none picked, which the runner does not send"


@in_two_autocads("lc-bs2")
async def bs2_a_circle_lands_in_the_autocad_picked(ctx: Context, first: int, second: int) -> str:
    await _pick(ctx, second)
    await data(ctx, draw.autocad_draw_circle(center=[0, 0], radius=100))
    in_second = await lc.circles(ctx)
    await _pick(ctx, first)
    in_first = await lc.circles(ctx)
    expect(in_second == [[0.0, 0.0]] and in_first == [], f"circles in process {second}: {in_second}, in process {first}: {in_first}")
    return f"process {second} was picked: the circle is in its drawing, and nothing in process {first}"


@in_two_autocads("lc-bs3")
async def bs3_each_circle_lands_where_it_was_sent(ctx: Context, first: int, second: int) -> str:
    where = {second: [100.0, 0.0], first: [200.0, 0.0]}
    for pid, centre in where.items():
        await _pick(ctx, pid)
        await data(ctx, draw.autocad_draw_circle(center=centre, radius=50))
    for pid, centre in where.items():
        await _pick(ctx, pid)
        got = await lc.circles(ctx)
        expect(got == [centre], f"process {pid} has circles at {got}, and {centre} was sent there")
    return f"one circle to process {second}, then one to process {first}: each is in its own AutoCAD and in no other. With two AutoCADs, not three"


@in_two_autocads("lc-bs5")
async def bs5_an_undo_does_not_cross_over(ctx: Context, first: int, second: int) -> str:
    mine = str((await data(ctx, draw.autocad_draw_circle(center=[0, 0], radius=100)))["handle"])
    await _pick(ctx, second)
    line = await _line(ctx, 0)
    await _pick(ctx, first)
    said = refused(await do(ctx, activity.autocad_undo_last()), "another AutoCAD", "an undo after the other AutoCAD was picked")
    expect(str(second) in said, f"it does not name process {second}: {said[:200]}")
    expect(await there(ctx, mine), f"it refused, and the circle in process {first} is gone")
    await _pick(ctx, second)
    expect(await there(ctx, line), f"it refused, and the line in process {second} is gone")
    return f"refused: '{said[:170]}'; both drawings are as they were. The two drawings have different names here, not Drawing1.dwg twice"


# ---------------------------------------------------------------------------
# BS, CB - two chats in one AutoCAD
# ---------------------------------------------------------------------------


async def _second_chat_draws(ctx: Context) -> int:
    """A second chat takes this AutoCAD and draws a circle in the runner's drawing. The AutoCAD's process number."""
    pid = await second_chat_in(ctx)
    said = str(lc.body(await lc.second_chat(ctx, "autocad_draw_circle", {"center": [0, 0], "radius": 100})))
    if said.startswith("Error:"):
        raise Refused(f"the second chat could not draw: {said[:160]}")
    if await lc.circles(ctx) != [[0.0, 0.0]]:
        raise Refused("the second chat's circle is not in the runner's drawing, so there is no second chat at work")
    return pid


QUIET = 2.5  # seconds: before two of them the plug-in says "just now", and the row wants the seconds


async def _heron(ctx: Context) -> dict[str, Any]:
    return (await data(ctx, document.autocad_status())).get("heron") or {}


@in_a_saved_drawing("lc-bs7.dwg")
async def bs7_another_chats_autocad_is_refused(ctx: Context) -> str:
    try:
        await _second_chat_draws(ctx)
        await asyncio.sleep(QUIET)
        said = str((await _heron(ctx)).get("message"))
        for words in ("in use by another chat", "3 quiet minutes", "HERONFREE"):
            expect(words in said, f"the status does not say '{words}': {said[:260]}")
        ago = re.search(r"(\d+ min )?\d+ s ago", said)
        expect(ago, f"it does not say how long ago the other chat worked: {said[:260]}")
        refused(await do(ctx, draw.autocad_draw_line(start=[0, 0], end=[100, 0])), "in use by another chat", "a line while another chat works")
        count = await lc.objects(ctx)
        expect(count == 1, f"the drawing has {count} objects, not the other chat's circle alone")
    finally:
        await second_chat_out(ctx)
    return f"the look says: '{said[:170]}...'; a line is refused and not drawn"


@in_a_saved_drawing("lc-bs8.dwg")
async def bs8_a_chat_that_ended_holds_nothing(ctx: Context) -> str:
    try:
        await _second_chat_draws(ctx)
        if not (await _heron(ctx)).get("in_use_by_another_chat"):
            raise Refused("the second chat was not holding this AutoCAD, so its end proves nothing")
        await lc.end_second_chat()
        heron = await _heron(ctx)
        expect(not heron.get("in_use_by_another_chat"), f"it is still held after that chat ended: {str(heron.get('message'))[:200]}")
        line = await _line(ctx, 500)
        expect(await there(ctx, line), "the line is not in the drawing")
    finally:
        await second_chat_out(ctx)
    return "the second chat's process was ended; this chat's next look worked at once, and a line was drawn, with no 3 minutes"


@in_a_saved_drawing("lc-bs9.dwg")
async def bs9_a_chat_lets_go_when_asked(ctx: Context) -> str:
    try:
        pid = await _second_chat_draws(ctx)
        if not (await _heron(ctx)).get("in_use_by_another_chat"):
            raise Refused("the second chat was not holding this AutoCAD, so letting go proves nothing")
        said = lc.parse(await lc.second_chat(ctx, "autocad_use_autocad", {"release": True}))
        expect(pid in (said.get("released") or []), f"it says it let go of {said.get('released')}, not of process {pid}")
        heron = await _heron(ctx)
        expect(not heron.get("in_use_by_another_chat"), f"it let go, and it is still held: {str(heron.get('message'))[:200]}")
        line = await _line(ctx, 500)
        expect(await there(ctx, line), "the line is not in the drawing")
    finally:
        await second_chat_out(ctx)
    return f"the second chat says: '{str(said.get('note'))[:110]}'; this chat worked at once, the other one still running"


@in_a_saved_drawing("lc-cb2.dwg")
async def cb2_a_look_says_another_chat_has_it(ctx: Context) -> str:
    try:
        await _second_chat_draws(ctx)
        out = await data(ctx, document.autocad_status())
    finally:
        await second_chat_out(ctx)
    heron = out.get("heron") or {}
    expect(heron.get("connected") is True and heron.get("in_use_by_another_chat") is True,
           f"connected {heron.get('connected')}, in_use_by_another_chat {heron.get('in_use_by_another_chat')}")
    expect("HERONFREE" in str(heron.get("message")), f"it does not say how to free it: {str(heron)[:200]}")
    told = [name for name in out if name != "heron"]
    expect("lc-cb2.dwg" not in str(out) and not {"units", "drawing", "ucs"} & set(told), f"it tells about the drawing: {told}")
    return "connected true, in_use_by_another_chat true, how to free it, and nothing about the drawing"


async def cb1_the_two_versions_are_compared(ctx: Context) -> str:
    heron = await _heron(ctx)
    said, plugin, newest = str(heron.get("versions")), str(ctx.padlocks.get("plugin") or ""), releases.RELEASES[-1][0]
    expect(plugin and plugin in said, f"it does not name the plug-in's version, {plugin or 'not known'}: {said[:200]}")
    if plugin == newest:
        expect(said.startswith("MATCH"), f"with plug-in {plugin}, the one of this release, it says: {said[:200]}")
        return f"'{said[:120]}...'. Not read: with an older plug-in installed"
    if plugin not in [pair[0] for pair in releases.RELEASES]:
        raise Refused(f"plug-in {plugin} is in no release, so neither answer of the row can come")
    expect(said.startswith("DIFFERENT RELEASES") and "The plug-in is the older part" in said, f"with the older plug-in {plugin} it says: {said[:200]}")
    return f"with an older plug-in: '{said[:160]}...'. Not read: with the plug-in of this release"


# ---------------------------------------------------------------------------
# CD - the shared log
# ---------------------------------------------------------------------------

_LOG_START = re.compile(r"\d\d:\d\d:\d\d\.\d{3} \[\d+:\d+\] ")
LOG_CIRCLES = 12


def log_faults(lines: list[str]) -> list[str]:
    """Lines that are not one whole line of one AutoCAD: no start of their own, or a second start inside."""
    return [line[:120] for line in lines if line.strip() and (not _LOG_START.match(line) or len(_LOG_START.findall(line)) != 1)]


@in_two_autocads("lc-cd8")
async def cd8_two_autocads_write_whole_lines(ctx: Context, first: int, second: int) -> str:
    theirs = str(ctx.folder / "lc-cd8-b.dwg") if ctx.folder else ""
    try:
        for tool, asked in (("autocad_use_autocad", {"pid": second}), ("autocad_status", {})):
            said = str(lc.body(await lc.second_chat(ctx, tool, asked, drawing=theirs)))
            if said.startswith("Error:") or "in_use_by_another_chat" in said:
                raise Refused(f"the second chat could not work in process {second}: {said[:160]}")
        before = len(lc.addin_log_lines())

        async def there_too() -> None:
            for n in range(LOG_CIRCLES):
                await lc.second_chat(ctx, "autocad_draw_circle", {"center": [500 * n, 0], "radius": 100}, drawing=theirs)

        async def here() -> None:
            for n in range(LOG_CIRCLES):
                await data(ctx, draw.autocad_draw_circle(center=[500 * n, 0], radius=100))

        await asyncio.gather(there_too(), here())
        new = lc.addin_log_lines()[before:]
    finally:
        if lc.second_chat_runs():
            with suppress(Exception):
                await lc.second_chat(ctx, "autocad_use_autocad", {"release": True, "pid": second}, drawing=theirs)
        await lc.end_second_chat()
    faults = log_faults(new)
    expect(not faults, f"{len(faults)} line(s) are not whole: {faults[:2]}")
    begun = {pid: sum(1 for line in new if f"[{pid}:" in line and "begin autocad_draw_circle" in line) for pid in (first, second)}
    expect(all(n == LOG_CIRCLES for n in begun.values()), f"{LOG_CIRCLES} circles were asked for in each, and the log has begun {begun}")
    return f"{len(new)} new lines, each whole and with its process number; {LOG_CIRCLES} circles begun in process {first} and as many in process {second}"


_NEW = frozenset({"new_plugin"})
_TWO = frozenset({"second_autocad", "new_plugin"})

CHECKS: tuple[Check, ...] = (
    Check("BP1", "BP", "a wrong parameter name is refused", bp1_a_wrong_name_is_refused),
    Check("BP2", "BP", "dryrun is not dry_run", bp2_dryrun_is_not_dry_run, frozenset({"no_erase_question"})),
    Check("BP3", "BP", "a wrong name in a step stops all", bp3_a_wrong_name_in_a_step_stops_all),
    Check("BS1", "BS", "no AutoCAD picked is asked about", bs1_no_autocad_picked_is_asked, _TWO),
    Check("BS2", "BS", "a circle lands in the AutoCAD picked", bs2_a_circle_lands_in_the_autocad_picked, _TWO),
    Check("BS3", "BS", "each circle lands where it was sent", bs3_each_circle_lands_where_it_was_sent, _TWO),
    Check("BS5", "BS", "an undo does not cross over", bs5_an_undo_does_not_cross_over, _TWO),
    Check("BS7", "BS", "another chat's AutoCAD is refused", bs7_another_chats_autocad_is_refused, _NEW),
    Check("BS8", "BS", "a chat that ended holds nothing", bs8_a_chat_that_ended_holds_nothing, _NEW),
    Check("BS9", "BS", "a chat lets go when asked", bs9_a_chat_lets_go_when_asked, _NEW),
    Check("CB1", "CB", "the two versions are compared", cb1_the_two_versions_are_compared),
    Check("CB2", "CB", "a look says another chat has it", cb2_a_look_says_another_chat_has_it, _NEW),
    Check("CD8", "CD", "two AutoCADs write whole log lines", cd8_two_autocads_write_whole_lines, _TWO),
)

_BRING_BACK = "somebody has to press Bring them back in the erase question"
_SETTINGS = "somebody has to look at the Settings window"

BY_EYE: dict[str, str] = {
    "BP4": "is an ordinary job in each program in use (Claude Desktop, Claude Code), asked for in a chat there",
    "BS4": "somebody has to leave an Open box standing in one AutoCAD while another one works",
    "BS6": "an AutoCAD has to be closed by its X, which the runner never does",
    "BS10": "takes longer than a row may, and ends with a Ctrl+S pressed by hand",
    "BS11": "needs an older plug-in in every AutoCAD, and AutoCAD started again",
    "BX1": _SETTINGS + ", move it, and start AutoCAD again",
    "BX2": _SETTINGS + " on two screens, and unplug one of them",
    "BX3": _SETTINGS + " with Windows shown at 200%",
    "BX4": _SETTINGS + ", press Admin and Changes, and see the colours",
    "BX5": _SETTINGS + " and use only the keyboard in it",
    "BX6": _SETTINGS + " with Windows Narrator on, and listen",
    "BX7": _SETTINGS + " while the PC's administrator holds Publish off",
    "BX8": _SETTINGS + " after its place file was spoiled",
    "BX9": "somebody has to look at Bridge Status and the Keep box",
    "BX10": "only the modeller may press Make this my default, say Yes to Windows, and start AutoCAD again",
    "BX11": "only the modeller may press Make this my default, and say No to Windows",
    "BX12": "only the modeller may save the normal start again, and start AutoCAD again",
    "CB6": "needs a long render started by hand, and the runner never renders",
    "CB7": "AutoCAD has to be closed while the chat is connected",
    "CD1": _BRING_BACK,
    "CD2": _BRING_BACK + ", after an erase by hand and a save",
    "CD3": _BRING_BACK + ", with a drawing opened read-only",
    "CD4": _BRING_BACK + ", for a block and after a purge",
    "CD5": "comes right after CD1, which needs a press in the erase question",
    "CD6": "somebody has to press Heron while a long job runs, and then Ctrl+S",
    "CD7": "somebody has to press Heron while a long job runs, and then Ctrl+S",
}
