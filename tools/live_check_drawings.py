"""Live checks for jobs played from a file, undo, and two drawings open (groups CC, CF, CG, and CB3-CB5, CB8, CD9, CD10).

Run by ``live_check.py``; see ``live_common.py`` for the rules every check keeps.

Every drawing these rows open, bring to the front, save under a new name or close is
one of the runner's own, in its own folder in %TEMP%. The jobs they play are files
they write there; Heron's own record of a job, and a saved command, are removed
again when the row ends.

"While a part runs" is measured with two things at once in this one chat: the job, and
the runner bringing another of its own drawings to the front between two steps. The
runner waits on Heron's record of the job, so it acts while steps are being sent; when
the job was over before it could, the row says "not run", never PASS.
"""

from __future__ import annotations

import asyncio
import json
from collections.abc import Awaitable, Callable
from contextlib import suppress
from functools import wraps
from pathlib import Path
from typing import Any

import live_common as lc
from live_check_open_issues import data, do, props, read, refused, sheet, there
from live_common import Check, Context, Refused, expect, near, near_point

from autocad_mcp.tools import (
    advanced,
    document,
    draw,
    explain,
    hyperlinks,
    play_steps,
    query,
    saved_commands,
    sequence,
    sheet_set,
    takeoff,
    xrefs,
)


def in_a_saved_drawing(name: str) -> Callable[[Callable[[Context], Awaitable[str]]], Callable[[Context], Awaitable[str]]]:
    """The row works in a new metric drawing saved under this name in the runner's folder, closed again at the end."""

    def around(row: Callable[[Context], Awaitable[str]]) -> Callable[[Context], Awaitable[str]]:
        @wraps(row)
        async def run(ctx: Context) -> str:
            already = list(ctx.extra)
            await lc.fresh(ctx, name)
            try:
                return await row(ctx)
            finally:
                await close_all_but(ctx, already)

        return run

    return around


async def close_all_but(ctx: Context, already: list[str]) -> None:
    """Close every drawing the row opened, however far it came."""
    for name in [n for n in ctx.extra if n not in already]:
        await lc.close_drawing(ctx, name)


def _in_folder(ctx: Context, name: str) -> Path:
    if ctx.folder is None:
        raise Refused("the runner has no folder of its own yet")
    return ctx.folder / name


# ---------------------------------------------------------------------------
# Jobs
# ---------------------------------------------------------------------------


def _circles(count: int, first: int = 0) -> list[dict[str, Any]]:
    return [{"name": f"c{n}", "tool": "autocad_draw_circle", "args": {"center": [500 * n, 0], "radius": 100}}
            for n in range(first, first + count)]


def _places(count: int) -> list[list[float]]:
    return [[500.0 * n, 0.0] for n in range(count)]


def _write_job(ctx: Context, name: str, steps: list[dict[str, Any]]) -> Path:
    path = _in_folder(ctx, f"{name}.json")
    path.write_text(json.dumps({"name": name, "steps": steps}), encoding="utf-8")
    lc.forget_job(path)
    ctx.store.setdefault("jobs", []).append(path)
    return path


def forgets_its_jobs(row: Callable[[Context], Awaitable[str]]) -> Callable[[Context], Awaitable[str]]:
    """Remove Heron's records of the jobs this row wrote, however it ends."""

    @wraps(row)
    async def run(ctx: Context) -> str:
        try:
            return await row(ctx)
        finally:
            for path in ctx.store.pop("jobs", []):
                lc.forget_job(path)

    return run


async def _play_raw(ctx: Context, path: Path, **asked: Any) -> Any:
    lc.all_tools()
    return await do(ctx, play_steps.autocad_play_steps(path=str(path), **asked))


async def _play(ctx: Context, path: Path, **asked: Any) -> dict[str, Any]:
    return read(await _play_raw(ctx, path, **asked))


async def _during(ctx: Context, path: Path, step: int, act: Callable[[], Awaitable[Any]]) -> dict[str, Any]:
    """Play the job, and do ``act`` once it has begun that step. The job's own answer."""
    playing = asyncio.create_task(_play_raw(ctx, path))
    try:
        if not await lc.job_reached(path, step):
            raise Refused(f"the job did not come to step {step} in time, so nothing could be done while it ran")
        if playing.done():
            raise Refused("the job was over before anything could be done while it ran; run the row again")
        await act()
        cut_in = not playing.done()
        out = read(await asyncio.wait_for(playing, 25))
        if out.get("status") == "finished" and not cut_in:
            raise Refused("the job came to its end while the runner was still at it, which shows nothing; run the row again")
        return out
    finally:
        if not playing.done():
            playing.cancel()
            with suppress(asyncio.CancelledError, Exception):
                await playing


def _finished(out: dict[str, Any], steps: int) -> None:
    expect(out.get("status") == "finished", f"the job is {out.get('status')}, not finished: {str(out.get('stopped_at'))[:200]}")
    expect((out.get("ran") or {}).get("last") == steps, f"the last step it ran is {(out.get('ran') or {}).get('last')}, not {steps}")


def _stopped_between(out: dict[str, Any], ours: str, other: str) -> int:
    """The job stopped at a step it did not send, and names both drawings. That step's number."""
    expect(out.get("status") == "stopped", f"the job is {out.get('status')}, though another drawing came to the front")
    stop = out.get("stopped_at") or {}
    said = f"{stop.get('why')} {stop.get('answer')}"
    expect(ours in said and other in said, f"it does not name both drawings, {ours} and {other}: {said[:240]}")
    expect(stop.get("did_its_work") is False, f"of the step it stopped at it says did_its_work {stop.get('did_its_work')}")
    return int(stop["step"])


async def _no_circle_in(ctx: Context, name: str) -> None:
    await lc.bring_forward(ctx, name)
    stray = await lc.circles(ctx)
    expect(not stray, f"{len(stray)} circle(s) of the job are in the other drawing")


async def second_chat_in(ctx: Context) -> int:
    """This chat lets go of its AutoCAD, and a second chat picks it. The AutoCAD's process number."""
    pid = (await data(ctx, document.autocad_use_autocad())).get("in_use")
    if pid is None:
        raise Refused("Heron does not say which AutoCAD this chat works in, so a second chat cannot be put there")
    await data(ctx, document.autocad_use_autocad(release=True))
    for tool, asked in (("autocad_use_autocad", {"pid": pid}), ("autocad_status", {})):
        said = lc.body(await lc.second_chat(ctx, tool, asked))
        if said.startswith("Error:") or "in_use_by_another_chat" in said:
            raise Refused(f"the second chat could not take this AutoCAD: {said[:160]}")
    return int(pid)


async def second_chat_out(ctx: Context) -> None:
    """End the second chat and take the AutoCAD back for the next row. It lets go first, so nothing has to wait."""
    if lc.second_chat_runs():
        with suppress(Exception):
            await lc.second_chat(ctx, "autocad_use_autocad", {"release": True})
    await lc.end_second_chat()
    await lc.recheck()


async def _back_to(ctx: Context, name: str) -> list[list[float]]:
    await lc.activate(ctx, name)
    return await lc.circles(ctx)


# ---------------------------------------------------------------------------
# CC - a long prepared job played from a file
# ---------------------------------------------------------------------------

LISP_ONE = {"name": "sum", "tool": "autocad_run_lisp", "args": {"expression": "(+ 1 2)"}}
MOVE_FIRST = {"name": "move", "tool": "autocad_move_entities", "args": {"handles": ["{{c0.handle}}"], "displacement": [0, 3000]}}


@forgets_its_jobs
@in_a_saved_drawing("lc-cc1.dwg")
async def cc1_a_job_is_checked_and_a_slip_named(ctx: Context) -> str:
    steps = [*_circles(10), MOVE_FIRST, LISP_ONE]
    out = await _play(ctx, _write_job(ctx, "lc-cc1", steps), dry_run=True)
    expect(out.get("status") == "checked" and out.get("steps_in_job") == 12, f"status {out.get('status')}, {out.get('steps_in_job')} steps")
    expect(out.get("padlocks_needed") == {"Changes": 11, "Admin": 1}, f"padlocks_needed is {out.get('padlocks_needed')}")
    slip = [*_circles(10), {**MOVE_FIRST, "args": {"handles": ["{{c0.handle}}"], "displacment": [0, 3000]}}, LISP_ONE]
    said = refused(await _play_raw(ctx, _write_job(ctx, "lc-cc1-slip", slip), dry_run=True), "displacement", "a job with a misspelled parameter")
    expect("11" in said, f"step 11 is not named: {said[:200]}")
    count = await lc.objects(ctx)
    expect(count == 0, f"a dry run drew {count} object(s)")
    return "12 steps checked, 11 need Changes and 1 Admin; with 'displacment' step 11 is named with the right spelling; nothing drawn. Not read: the same with AutoCAD closed"


@forgets_its_jobs
@in_a_saved_drawing("lc-cc2.dwg")
async def cc2_a_job_goes_on_after_a_pause(ctx: Context) -> str:
    count = 30
    path = _write_job(ctx, "lc-cc2", [*_circles(count), MOVE_FIRST, LISP_ONE])
    out = await _play(ctx, path, max_seconds=5)
    parts = 1
    while out.get("status") == "paused" and parts < 5:
        out, parts = await _play(ctx, path, start_at=out["next_step"], max_seconds=5), parts + 1
    _finished(out, count + 2)
    want = [[0.0, 3000.0], *_places(count)[1:]]
    got = await lc.circles(ctx)
    expect(sorted(got) == sorted(want), f"{len(got)} circles, {len({tuple(c) for c in got})} places, for {count}; the first ones: {sorted(got)[:3]}")
    paused = "it was never paused" if parts == 1 else f"paused {parts - 1} time(s) and gone on with start_at"
    return f"{count} circles, a move and an AutoLISP step in {parts} part(s): every circle is there once, the first one moved, status finished ({paused}). Not read: the 'still working' notes"


@forgets_its_jobs
@in_a_saved_drawing("lc-cc3.dwg")
async def cc3_admin_off_is_said_before_the_first_step(ctx: Context) -> str:
    raw = await _play_raw(ctx, _write_job(ctx, "lc-cc3", [*_circles(5), LISP_ONE]))
    said = str(lc.body(raw))
    expect(said.startswith("Error:") and "Admin is off" in said, f"it is not refused for Admin: {said[:200]}")
    expect("step 6" in said, f"it does not name the step that needs it: {said[:200]}")
    count = await lc.objects(ctx)
    expect(count == 0, f"{count} object(s) were drawn before Admin was missed")
    return f"refused before the first step ('{said[7:120]}...'), and nothing is drawn"


@forgets_its_jobs
@in_a_saved_drawing("lc-cc5.dwg")
async def cc5_a_cancelled_job_is_not_played_twice(ctx: Context) -> str:
    path = _write_job(ctx, "lc-cc5", _circles(40))
    playing = asyncio.create_task(_play_raw(ctx, path))
    reached = await lc.job_reached(path, 5)
    if not reached or playing.done():
        await asyncio.wait({playing}, timeout=20)
        raise Refused("the job could not be cancelled while it ran; run the row again")
    playing.cancel()
    with suppress(asyncio.CancelledError):
        await playing
    raw = await _play_raw(ctx, path)
    said = str(lc.body(raw))
    expect(said.startswith("Error:"), f"the job was played again after a cancel: {said[:160]}")
    if "outcome is not known" not in said and "it got to step" in said:
        raise Refused("the cancel came just between two steps, so there is no step that was sent and not answered; run the row again")
    expect("was sent and its outcome is not known" in said, f"it does not say which step was sent and not answered: {said[:240]}")
    await asyncio.sleep(1.0)
    got = await lc.circles(ctx)
    expect(len(got) == len({tuple(c) for c in got}) < 40, f"{len(got)} circles at {len({tuple(c) for c in got})} places after the cancel")
    return f"cancelled after {len(got)} circles; played again it is refused: '{said[7:170]}...'; no circle is there twice"


@forgets_its_jobs
@in_a_saved_drawing("lc-cc6.dwg")
async def cc6_another_drawing_opened_stops_the_job(ctx: Context) -> str:
    path, opened = _write_job(ctx, "lc-cc6", _circles(40)), []

    async def open_another() -> None:
        opened.append(await lc.fresh(ctx, "lc-cc6-other.dwg", check=False))

    out = await _during(ctx, path, 5, open_another)
    expect(out.get("status") == "stopped", f"the job is {out.get('status')}, though another drawing was opened")
    stop = out["stopped_at"]
    await _no_circle_in(ctx, opened[0])
    got = await _back_to(ctx, "lc-cc6.dwg")
    expect(got == _places(int(stop["step"]) - 1), f"it stopped at step {stop['step']}, and its own drawing has {len(got)} circles")
    return f"it stopped at step {stop['step']} ('{str(stop.get('why'))[:130]}...'); {len(got)} circles in its own drawing, none in the other"


@forgets_its_jobs
@in_a_saved_drawing("lc-cc7.dwg")
async def cc7_a_finished_job_is_not_played_again(ctx: Context) -> str:
    path = _write_job(ctx, "lc-cc7", _circles(3))
    _finished(await _play(ctx, path), 3)
    said = refused(await _play_raw(ctx, path), "already played in this drawing", "a finished job played again")
    expect("all 3 steps" in said and "(20" in said, f"it does not say when it was played: {said[:200]}")
    got = await lc.circles(ctx)
    expect(got == _places(3), f"the drawing has {len(got)} circles, not 3")
    return f"refused: '{said[:120]}...'; still three circles"


@in_a_saved_drawing("lc-cc8.dwg")
async def cc8_a_sentence_that_repeats_is_given_once(ctx: Context) -> str:
    steps = [{"tool": "autocad_create_material", "args": {"name": f"LC-CC8-{n}", "diffuse_rgb": [20 * n, 100, 100]}} for n in range(5)]
    out = await data(ctx, sequence.autocad_sequence(steps=steps, quiet=True))
    expect(out.get("ran") == 5, f"{out.get('ran')} of 5 steps ran")
    made = [name for name in await lc.names_in(ctx, "Materials") if name.startswith("LC-CC8-")]
    expect(len(made) == 5, f"the drawing has {len(made)} of the five materials")
    texts = [json.dumps(row.get("result")) for row in out["steps"]]
    full = [n for n, text in enumerate(texts) if "Apply it with" in text]
    short = [n for n, text in enumerate(texts) if "said_in_step" in text]
    expect(full == [0] and short == [1, 2, 3, 4], f"the sentence stands in steps {full}, and said_in_step in {short} (counted from 0)")
    return "five materials made; 'Apply it with ...' stands in the first step only, the other four say said_in_step"


# ---------------------------------------------------------------------------
# CG - what steps did not use or finish, and a job that stays in its drawing
# ---------------------------------------------------------------------------


@in_a_saved_drawing("lc-cg1.dwg")
async def cg1_a_name_beside_args_is_said(ctx: Context) -> str:
    await lc.by_hand_layer(ctx, "LC-CG1")
    await lc.by_hand_current_layer(ctx, "LC-CG1")
    out = await data(ctx, sequence.autocad_sequence(
        steps=[{"tool": "autocad_draw_circle", "args": {"center": [0, 0], "radius": 100}, "layer": "0"}]))
    circle = str(out["steps"][0]["result"]["handle"])
    on = (await props(ctx, circle, "Layer"))["Layer"]
    expect(on == "LC-CG1", f"the circle is on layer {on}, not on the current one")
    said = str(out.get("warning"))
    expect("'layer'" in said and "args.layer" in said, f"the warning does not name 'layer' and args.layer: {said[:200]}")
    return f"the circle is on the current layer; the warning: '{said[:140]}'"


COMMAND = "lc live check cg2"


@in_a_saved_drawing("lc-cg2.dwg")
async def cg2_a_dry_run_keeps_the_saved_command(ctx: Context) -> str:
    old = [{"tool": "autocad_draw_circle", "args": {"center": [0, 0], "radius": 11}}]
    new = [{"tool": "autocad_draw_circle", "args": {"center": [0, 0], "radius": 22}}]

    async def radius() -> Any:
        shown = await data(ctx, saved_commands.autocad_saved_command(action="show", name=COMMAND))
        return shown["steps"][0]["args"]["radius"]

    listed = (await data(ctx, saved_commands.autocad_saved_command(action="list"))).get("commands") or []
    if any(row.get("name") == COMMAND for row in listed):
        raise Refused(f"there is a saved command '{COMMAND}' already; delete it first")
    await data(ctx, saved_commands.autocad_saved_command(action="save", name=COMMAND, steps=old))
    try:
        out = await data(ctx, saved_commands.autocad_saved_command(action="save", name=COMMAND, steps=new, dry_run=True))
        expect(out.get("would_save") == COMMAND, f"save with dry_run says {str(out)[:120]}")
        now = await radius()
        expect(now == 11, f"after the dry run of save the command has radius {now}")
        out = await data(ctx, saved_commands.autocad_saved_command(action="delete", name=COMMAND, dry_run=True))
        expect(out.get("would_delete") == COMMAND, f"delete with dry_run says {str(out)[:120]}")
        expect(await radius() == 11, "after the dry run of delete the old command is not there as it was")
    finally:
        await data(ctx, saved_commands.autocad_saved_command(action="delete", name=COMMAND))
    return "both dry runs say what they would do, and show gives the old command each time. The command was the runner's own, and is deleted"


@in_a_saved_drawing("lc-cg3.dwg")
async def cg3_a_step_done_in_part_is_said(ctx: Context) -> str:
    await lc.by_hand_layer(ctx, "LC-CG3")
    made = []
    for n, layer in enumerate(("0", "LC-CG3", "LC-CG3")):
        made.append(str((await data(ctx, draw.autocad_draw_circle(center=[500 * n, 0], radius=100, layer=layer)))["handle"]))
    await lc.by_hand_lock(ctx, "LC-CG3")
    raw = await do(ctx, sequence.autocad_sequence(steps=[
        {"tool": "autocad_move_entities", "args": {"handles": made, "displacement": [0, 1000]}},
        {"tool": "autocad_draw_line", "args": {"start": [0, 5000], "end": [100, 5000]}},
    ]))
    out, line = read(raw), lc.first_line(raw)
    got = await lc.circles(ctx)
    expect(got == [[0.0, 1000.0], [500.0, 0.0], [1000.0, 0.0]], f"the circles are at {got}")
    expect(await lc.objects(ctx) == 4, "the line was not drawn")
    expect("1 step did only part of its work" in line, f"the first line does not say it: {line[:200]}")
    expect("step 1" in str(out.get("hint")), f"the hint does not name step 1: {out.get('hint')}")
    return f"one circle moved, the two on the locked layer stayed, the line is drawn. First line: '{line[:150]}'"


async def _job_and_other(ctx: Context, name: str) -> str:
    """A second drawing of the runner's own, open behind the job's."""
    other = await lc.fresh(ctx, f"{name}-other.dwg")
    await lc.activate(ctx, f"{name}.dwg")
    return other


@forgets_its_jobs
@in_a_saved_drawing("lc-cg5.dwg")
async def cg5_a_second_agent_in_another_drawing_stops_the_job(ctx: Context) -> str:
    other = await _job_and_other(ctx, "lc-cg5")
    path = _write_job(ctx, "lc-cg5", _circles(40))
    out = await _during(ctx, path, 5, lambda: lc.activate(ctx, other))
    step = _stopped_between(out, "lc-cg5.dwg", other)
    await _no_circle_in(ctx, other)
    got = await _back_to(ctx, "lc-cg5.dwg")
    expect(got == _places(step - 1), f"it stopped at step {step}, and its own drawing has {len(got)} circles")
    return f"stopped at step {step}, naming both drawings: '{str(out['stopped_at']['why'])[:140]}...'; {len(got)} circles in its own drawing, none in the other"


@forgets_its_jobs
@in_a_saved_drawing("lc-cg6.dwg")
async def cg6_a_job_goes_on_after_its_own_save_as(ctx: Context) -> str:
    target = _in_folder(ctx, "lc-cg6-new.dwg")
    ctx.extra.append(target.name)  # the name this drawing has after the job's own Save As
    path = _write_job(ctx, "lc-cg6", [*_circles(5), {"name": "save", "tool": "autocad_save_drawing", "args": {"path": str(target)}},
                                      *_circles(5, 5)])
    _finished(await _play(ctx, path), 11)
    expect(target.name in await lc.drawing_names(), "the drawing in front is not the new file")
    got = await lc.circles(ctx)
    expect(got == _places(10), f"the new file has {len(got)} circles, not 10")
    return "ten circles with a Save As after the fifth: the job went on to the end in the new file"


@forgets_its_jobs
@in_a_saved_drawing("lc-cg7.dwg")
async def cg7_a_job_goes_on_after_a_save_as_by_hand(ctx: Context) -> str:
    target = _in_folder(ctx, "lc-cg7-new.dwg")
    path = _write_job(ctx, "lc-cg7", _circles(40))
    _finished(await _during(ctx, path, 5, lambda: lc.save_as(ctx, target)), 40)
    expect(target.name in await lc.drawing_names(), "the drawing was not saved under the new name")
    got = await lc.circles(ctx)
    expect(got == _places(40), f"the new file has {len(got)} circles, not 40")
    return "forty circles with a Save As by the runner while they were drawn: the job went on to the end in the new file"


@forgets_its_jobs
@in_a_saved_drawing("lc-cg8.dwg")
async def cg8_a_new_chat_is_told_where_the_job_was_played(ctx: Context) -> str:
    path = _write_job(ctx, "lc-cg8", _circles(3))
    _finished(await _play(ctx, path), 3)
    await lc.save_as(ctx, _in_folder(ctx, "lc-cg8-new.dwg"))
    try:
        await second_chat_in(ctx)
        said = refused(await lc.second_chat(ctx, "autocad_play_steps", {"path": str(path)}), "This job was played in lc-cg8.dwg", "the job in a new chat")
    finally:
        await second_chat_out(ctx)
    for words in ("lc-cg8-new.dwg", "same drawing under a new name", "start_at=1"):
        expect(words in said, f"the choices do not hold '{words}': {said[:260]}")
    got = await lc.circles(ctx)
    expect(got == _places(3), f"the drawing has {len(got)} circles, not 3")
    return f"a second chat is refused: '{said[:170]}...', with both choices; still three circles"


@in_a_saved_drawing("lc-cg10.dwg")
async def cg10_a_step_that_only_looked_is_said(ctx: Context) -> str:
    host = _in_folder(ctx, "lc-cg10.dwg").name
    await lc.fresh(ctx, "lc-cg10-xref.dwg")
    await lc.close_drawing(ctx, "lc-cg10-xref.dwg")
    await lc.activate(ctx, host)
    xref = await data(ctx, xrefs.autocad_attach_xref(path=str(_in_folder(ctx, "lc-cg10-xref.dwg")), name="LC-CG10"))
    out = await data(ctx, sequence.autocad_sequence(steps=[
        {"tool": "autocad_manage_xref", "args": {"name": "LC-CG10", "action": "detach"}},
        {"tool": "autocad_draw_line", "args": {"start": [0, 0], "end": [100, 0]}},
    ]))
    expect(await there(ctx, str(xref["handle"])) and "LC-CG10" in await lc.names_in(ctx, "Blocks"), "the xref is gone, though nobody confirmed")
    line = str(out["steps"][1]["result"].get("handle") or "")
    expect(line and await there(ctx, line), "the line was not drawn")
    expect(out.get("ran") == 1, f"ran is {out.get('ran')}, not 1")
    expect("step 1" in str(out.get("hint")) and "only looked" in str(out.get("hint")), f"the hint is: {out.get('hint')}")
    return f"the xref is still there and the line is drawn; ran is 1; the hint: '{str(out['hint'])[:140]}'"


@forgets_its_jobs
@in_a_saved_drawing("lc-cg11.dwg")
async def cg11_a_read_step_stays_in_its_drawing_too(ctx: Context) -> str:
    other = await _job_and_other(ctx, "lc-cg11")
    # More lists than the row's ten: the drawing has to change while they are being asked for.
    lists = [{"tool": "autocad_list_layers", "args": {"include_entity_counts": True}} for _ in range(60)]
    path = _write_job(ctx, "lc-cg11", [*_circles(10), *lists])
    out = await _during(ctx, path, 13, lambda: lc.bring_forward(ctx, other))
    step = _stopped_between(out, "lc-cg11.dwg", other)
    expect(step > 10, f"it stopped at step {step}, which is a circle, not a list")
    await _no_circle_in(ctx, other)
    got = await _back_to(ctx, "lc-cg11.dwg")
    expect(got == _places(10), f"its own drawing has {len(got)} circles, not 10")
    return f"stopped at list step {step} and named both drawings, so no list was read from the other one. With 10 circles and 60 lists, for the time to switch"


# ---------------------------------------------------------------------------
# CB - an opened drawing, the log, a layer's box
# ---------------------------------------------------------------------------


async def _on_disk(ctx: Context, name: str) -> Path:
    """A metric drawing of the runner's own on disk, closed again."""
    await lc.fresh(ctx, name)
    await lc.close_drawing(ctx, name)
    return _in_folder(ctx, name)


async def _heron_opens(ctx: Context, path: Path, **asked: Any) -> dict[str, Any]:
    ctx.extra.append(path.name)  # ours from the moment it is open, so a stop closes it too
    return await data(ctx, document.autocad_open_drawing(path=str(path), **asked))


async def cb3_an_opened_drawing_can_be_drawn_in_at_once(ctx: Context) -> str:
    already = list(ctx.extra)
    try:
        path = await _on_disk(ctx, "lc-cb3.dwg")
        out = await _heron_opens(ctx, path)
        expect(out.get("checked") is True, f"checked is {out.get('checked')}: {str(out.get('heron_note'))[:160]}")
        expect("milli" in str(out.get("units")).lower() or "mm" in str(out.get("units")).lower(), f"its units are said to be {out.get('units')}")
        line = await data(ctx, draw.autocad_draw_line(start=[0, 0], end=[100, 0]))
        expect(await there(ctx, str(line["handle"])), "the line is not in the drawing")
    finally:
        await close_all_but(ctx, already)
    return f"checked is true, units {out['units']}, and a line was drawn with no autocad_status in between"


async def cb4_a_drawing_heron_did_not_open_is_checked_first(ctx: Context) -> str:
    already, said = list(ctx.extra), []

    async def stopped(what: str) -> None:
        before = await lc.objects(ctx)
        raw = await do(ctx, draw.autocad_draw_line(start=[0, 0], end=[100, 0]))
        words = refused(raw, "autocad_status", what)
        expect(await lc.objects(ctx) == before, f"{what}: it was refused, and something was drawn")
        said.append(f"{what}: '{words[:90]}...'")

    try:
        path = await _on_disk(ctx, "lc-cb4.dwg")
        await _heron_opens(ctx, path)
        await lc.close_drawing(ctx, path.name)
        await lc.open_drawing(ctx, path)
        await stopped("closed and opened again by hand")
        await lc.close_drawing(ctx, path.name)
        by_hand = await _on_disk(ctx, "lc-cb4-by-hand.dwg")
        await lc.open_drawing(ctx, by_hand)
        await stopped("opened only by hand")
        await lc.close_drawing(ctx, by_hand.name)
        locked = await _on_disk(ctx, "lc-cb4-read-only.dwg")
        out = await _heron_opens(ctx, locked, read_only=True)
        expect(out.get("checked") is False and await lc.is_open_for_reading_only(ctx), f"opened read-only: checked is {out.get('checked')}")
        await stopped("opened read-only by Heron")
    finally:
        await close_all_but(ctx, already)
    return "refused each time, asking for autocad_status first. " + "; ".join(said)


def _lisp_failures(report: dict[str, Any]) -> int:
    return sum(int(row.get("failed", 0)) for row in report.get("by_tool") or [] if row.get("tool") == "autocad_run_lisp")


@in_a_saved_drawing("lc-cb5.dwg")
async def cb5_a_failed_autolisp_is_counted(ctx: Context) -> str:
    before = _lisp_failures(await data(ctx, explain.autocad_gaps(days=1)))
    raw = await do(ctx, advanced.autocad_run_lisp(expression="(car 5)"))
    line = lc.first_line(raw)
    expect(line and not line.startswith("DONE"), f"the first line is '{line[:120]}', for code that failed")
    expect("error" in line.lower() or "fail" in line.lower(), f"the first line does not say it failed: {line[:160]}")
    after = _lisp_failures(await data(ctx, explain.autocad_gaps(days=1)))
    expect(after == before + 1, f"the report counted {before} failed autocad_run_lisp before and {after} after")
    return f"first line: '{line[:130]}'; the report counts one failed autocad_run_lisp more ({before} to {after})"


@in_a_saved_drawing("lc-cb8.dwg")
async def cb8_a_layers_box_is_of_model_space(ctx: Context) -> str:
    for layer in ("LC-CB8-BOTH", "LC-CB8-SHEET"):
        await lc.by_hand_layer(ctx, layer)
    await sheet(ctx, "LC-CB8", "A3")
    await lc.by_hand_variable(ctx, "CTAB", "Model")
    await data(ctx, draw.autocad_draw_line(start=[1000, 2000], end=[4000, 6000], layer="LC-CB8-BOTH"))
    for n, layer in enumerate(("LC-CB8-BOTH", "LC-CB8-SHEET")):
        await lc.by_hand_text(ctx, "NOTE", [50, 50 + 80 * n, 0], layer=layer, sheet="LC-CB8")
    both = await data(ctx, query.autocad_get_extents(layer="LC-CB8-BOTH"))
    expect(near_point(both.get("min"), [1000, 2000], 1.0) and near_point(both.get("max"), [4000, 6000], 1.0),
           f"the box is {both.get('min')} to {both.get('max')}, not that of the line in model space")
    alone = await data(ctx, query.autocad_get_extents(layer="LC-CB8-SHEET"))
    expect("sheets" in str(alone.get("note")), f"there is no note about the sheets: {alone.get('note')}")
    expect(near(alone["min"][0], 50, 60), f"the second box is {alone.get('min')}, not where the text on the sheet is")
    return f"the first box is the model space line alone; the second has the note '{str(alone['note'])[:90]}...'"


# ---------------------------------------------------------------------------
# CD - one Ctrl+Z after a job of many parts
# ---------------------------------------------------------------------------


@in_a_saved_drawing("lc-cd9.dwg")
async def cd9_three_new_sheets_go_with_one_undo(ctx: Context) -> str:
    await data(ctx, draw.autocad_draw_line(start=[0, 0], end=[20000, 10000]))
    before, wanted = await lc.tabs(ctx), [f"LC-CD9-{n}" for n in (1, 2, 3)]
    out = await data(ctx, sheet_set.autocad_sheet_set(
        sheets=[{"number": name, "title": "LIVE CHECK", "corner1": [0, 0], "corner2": [20000, 10000]} for name in wanted], paper_size="A3"))
    expect(out.get("count") == 3 and out.get("complete") is True, f"count {out.get('count')}, complete {out.get('complete')}")
    now = await lc.tabs(ctx)
    expect(all(name in now for name in wanted), f"the sheets are {now}")
    await lc.by_hand_undo(ctx)
    left = [name for name in await lc.tabs(ctx) if name in wanted]
    after = await lc.tabs(ctx)
    expect(not left and after == before, f"one Ctrl+Z left {left or after}, and before the job the sheets were {before}")
    return "three sheets with their viewports made in one call, and all three gone with one Ctrl+Z"


@in_a_saved_drawing("lc-cd10.dwg")
async def cd10_five_links_go_back_with_one_undo(ctx: Context) -> str:
    handles = [str((await data(ctx, draw.autocad_draw_circle(center=[500 * n, 0], radius=100)))["handle"]) for n in range(5)]
    first, second = "https://example.com/first", "https://example.com/second"

    async def links() -> list[list[str]]:
        rows = {row["handle"]: [link["url"] for link in row["links"]]
                for row in (await data(ctx, hyperlinks.autocad_list_hyperlinks(handles=handles))).get("objects") or []}
        return [rows.get(handle, []) for handle in handles]

    for url in (first, second):
        out = await data(ctx, hyperlinks.autocad_hyperlinks(handles=handles, url=url))
        expect(out.get("changed") == 5 and not out.get("failed"), f"{url}: changed {out.get('changed')}, failed {out.get('failed')}")
    # Not read back in between: a look through Heron could leave a step of its own, and one Ctrl+Z would only take that.
    after = [url for row in out["objects"] for url in (link["url"] for link in row["after"])]
    expect(after == [second] * 5, f"after the second call the answer reads back {after}")
    await lc.by_hand_undo(ctx)
    got = await links()
    expect(got == [[first]] * 5, f"after one Ctrl+Z the links are {got}")
    return "five objects had their link changed in one call, and all five have the first one again after one Ctrl+Z"


# ---------------------------------------------------------------------------
# CF - two kinds of old polyline
# ---------------------------------------------------------------------------


async def _old_curves(ctx: Context) -> dict[str, list[dict[str, Any]]]:
    made = await lc.by_hand_old_curves(ctx, (0.0, 0.0))
    kinds = {what: [row["ObjectName"] for row in rows] for what, rows in made.items()}
    if kinds != {"flat": ["AcDb2dPolyline"], "three_d": ["AcDb3dPolyline"] * 2, "mesh": ["AcDbPolygonMesh"]}:
        raise Refused(f"AutoCAD made other objects than the row needs: {kinds}")
    return made


@in_a_saved_drawing("lc-cf4.dwg")
async def cf4_two_kinds_of_old_polyline_are_told_apart(ctx: Context) -> str:
    made = await _old_curves(ctx)
    for kind, what in (("polyline2d", "flat"), ("polyline3d", "three_d")):
        want = sorted(row["handle"] for row in made[what])
        listed = await data(ctx, query.autocad_list_entities(entity_type=kind))
        got = sorted(str(row["handle"]) for row in listed.get("entities") or [])
        expect(got == want and listed.get("total_matching") == len(want), f"{kind}: listed {got}, and AutoCAD made {want}")
        short = await data(ctx, query.autocad_list_entities(entity_type=kind, summary_only=True))
        expect(short.get("total_matching") == len(want), f"{kind} with summary_only: {short.get('total_matching')}, not {len(want)}")
    return "one polyline2d and two polyline3d, in the list and in the summary; the mesh is in neither"


@in_a_saved_drawing("lc-cf5.dwg")
async def cf5_the_length_of_the_3d_polylines_alone(ctx: Context) -> str:
    await _old_curves(ctx)
    want = 500.0 + 1700.0  # 300 along and 400 up; 1000 along and 700 up
    out = await data(ctx, takeoff.autocad_total_length(entity_type="polyline3d"))
    expect(near(out.get("total_length"), want, 0.01), f"total_length is {out.get('total_length')}, not {want:g}")
    count = sum(int(row.get("count", 0)) for row in out.get("rows") or [])
    expect(count == 2, f"it measured {count} objects, not 2")
    return f"2 objects, {out['total_length']:g} in all: the two 3D polylines measured in space, and nothing of the flat one or the mesh"


_ADMIN = frozenset({"admin"})

CHECKS: tuple[Check, ...] = (
    Check("CB3", "CB", "an opened drawing can be drawn in at once", cb3_an_opened_drawing_can_be_drawn_in_at_once),
    Check("CB4", "CB", "a drawing Heron did not open is checked first", cb4_a_drawing_heron_did_not_open_is_checked_first),
    Check("CB5", "CB", "a failed AutoLISP is counted", cb5_a_failed_autolisp_is_counted, _ADMIN),
    Check("CB8", "CB", "a layer's box is of model space", cb8_a_layers_box_is_of_model_space),
    Check("CC1", "CC", "a job is checked and a slip named", cc1_a_job_is_checked_and_a_slip_named),
    Check("CC2", "CC", "a job goes on after a pause", cc2_a_job_goes_on_after_a_pause, _ADMIN),
    Check("CC3", "CC", "Admin off is said before the first step", cc3_admin_off_is_said_before_the_first_step, frozenset({"no_admin"})),
    Check("CC5", "CC", "a cancelled job is not played twice", cc5_a_cancelled_job_is_not_played_twice),
    Check("CC6", "CC", "another drawing opened stops the job", cc6_another_drawing_opened_stops_the_job),
    Check("CC7", "CC", "a finished job is not played again", cc7_a_finished_job_is_not_played_again),
    Check("CC8", "CC", "a sentence that repeats is given once", cc8_a_sentence_that_repeats_is_given_once),
    Check("CD9", "CD", "three new sheets go with one undo", cd9_three_new_sheets_go_with_one_undo),
    Check("CD10", "CD", "five links go back with one undo", cd10_five_links_go_back_with_one_undo),
    Check("CF4", "CF", "two kinds of old polyline are told apart", cf4_two_kinds_of_old_polyline_are_told_apart),
    Check("CF5", "CF", "the length of the 3D polylines alone", cf5_the_length_of_the_3d_polylines_alone),
    Check("CG1", "CG", "a name beside args is said", cg1_a_name_beside_args_is_said),
    Check("CG2", "CG", "a dry run keeps the saved command", cg2_a_dry_run_keeps_the_saved_command),
    Check("CG3", "CG", "a step done in part is said", cg3_a_step_done_in_part_is_said),
    Check("CG5", "CG", "a second agent in another drawing stops the job", cg5_a_second_agent_in_another_drawing_stops_the_job),
    Check("CG6", "CG", "a job goes on after its own Save As", cg6_a_job_goes_on_after_its_own_save_as, frozenset({"publish"})),
    Check("CG7", "CG", "a job goes on after a Save As by hand", cg7_a_job_goes_on_after_a_save_as_by_hand),
    Check("CG8", "CG", "a new chat is told where the job was played", cg8_a_new_chat_is_told_where_the_job_was_played),
    Check("CG10", "CG", "a step that only looked is said", cg10_a_step_that_only_looked_is_said),
    Check("CG11", "CG", "a read step stays in its drawing too", cg11_a_read_step_stays_in_its_drawing_too),
)

_ERASE_BOX = "somebody has to press a button in the erase question while the job waits"

BY_EYE: dict[str, str] = {
    "CC4": "somebody has to type HERONSTOP in AutoCAD while a part runs",
    "CF1": _ERASE_BOX,
    "CF2": "needs Ask to Keep on, and somebody to press Discard in AutoCAD",
    "CF3": _ERASE_BOX + ", in a drawing pulled out into a window of its own",
    "CG4": "the saved command has to be run from the Heron palette, and its colour seen",
    "CG9": _ERASE_BOX,
}
