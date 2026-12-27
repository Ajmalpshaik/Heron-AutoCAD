"""Live rows of the oldest groups (A, D, J, K, M, N, Q, AA, AB, AC, AE) that nobody had scripted yet.

Run by ``live_check.py``; see ``live_common.py`` for the rules every check keeps.

Most of them were left to an eye. Here a row measures the part that can be read back from the drawing, a file or
a picture, and its evidence says what was not looked at. The expected numbers are worked out here from the row,
never taken from what a tool answers.

A row whose names or counts are drawing-wide works in a new drawing of the runner's own, closed again without
saving. The few things no tool reads or does are functions here that start with ``_by_hand`` or ``_read``, so a
test can stand in for them.
"""

from __future__ import annotations

import io
import json
import re
import struct
import zipfile
import zlib
from pathlib import Path
from typing import Any

import live_common as lc
from live_check_early import (
    _along,
    _apply,
    _at,
    _cube,
    _folder,
    _for_lights,
    _light,
    _lisp,
    _pdf_sheets,
    closes_what_it_opens,
)
from live_check_open_issues import (
    data,
    do,
    drawn,
    entity,
    picture,
    props,
    read,
    refused,
    sheet,
    viewport,
)
from live_common import Check, Context, Refused, body, expect, near, near_point

from autocad_mcp.acad import xlsx
from autocad_mcp.tools import (
    advanced,
    between_drawings,
    blocks,
    dimensions_edit,
    document,
    draw,
    drawing_tools,
    edit2d,
    labels,
    layer_states,
    lighting,
    materials,
    modify,
    query,
    resources,
    settings,
    sheets,
    solids,
    tables,
    takeoff,
    views,
)

_ADMIN = frozenset({"admin"})
_PUBLISH = frozenset({"publish"})
_ERASES = frozenset({"no_erase_question"})

_OFF = "The erase question was off, so no box opened"


async def _to_tab(ctx: Context, name: str) -> None:
    await lc.by_hand_variable(ctx, "CTAB", name)


# ---------------------------------------------------------------------------
# What no tool reads or does
# ---------------------------------------------------------------------------


async def _by_hand_definition(
    ctx: Context, block: str, *, drop: tuple[str, ...] = (), move: dict[str, list[float]] | None = None,
    add: tuple[tuple[str, str, list[float]], ...] = (),
) -> None:
    """Edit a block's attribute definitions, as in the Block Editor: ``drop`` tags, ``move`` them, ``add`` (tag, default, at)."""

    def edit(doc: Any) -> None:
        from autocad_mcp.core.variants import apoint

        block_ = doc.Blocks.Item(block)
        parts = [block_.Item(i) for i in range(int(block_.Count))]
        for part in parts:
            if str(part.ObjectName) != "AcDbAttributeDefinition":
                continue
            tag = str(part.TagString).upper()
            if tag in drop:
                part.Delete()
            elif tag in (move or {}):
                part.InsertionPoint = apoint(*(move or {})[tag])
        for tag, default, at in add:
            block_.AddAttribute(25.0, 0, tag, apoint(*at), tag, default)

    await lc._by_hand(ctx, f"edit the block {block}", edit)


async def _read_attributes(ctx: Context, handle: str) -> dict[str, dict[str, Any]]:
    """An insert's attributes, as ATTEDIT lists them: {tag: {"text", "at", "field"}}. ``field``: it holds one."""

    def read(doc: Any) -> dict[str, dict[str, Any]]:
        found: dict[str, dict[str, Any]] = {}
        for att in doc.HandleToObject(handle).GetAttributes():
            field = False
            if bool(att.HasExtensionDictionary):
                own = att.GetExtensionDictionary()
                field = any(str(own.GetName(own.Item(i))) == "ACAD_FIELD" for i in range(int(own.Count)))
            found[str(att.TagString).upper()] = {
                "text": str(att.TextString), "at": [round(float(v), 6) for v in att.InsertionPoint], "field": field,
            }
        return found

    return await lc._by_hand(ctx, "read an insert's attributes", read)


async def _read_lines_in(ctx: Context, block: str) -> list[list[list[float]]]:
    """The lines inside a block definition: [[x, y], [x, y]] each."""

    def read(doc: Any) -> list[list[list[float]]]:
        inside, found = doc.Blocks.Item(block), []
        for i in range(int(inside.Count)):
            part = inside.Item(i)
            if str(part.ObjectName) == "AcDbLine":
                found.append([[float(v) for v in end[:2]] for end in (part.StartPoint, part.EndPoint)])
        return found

    return await lc._by_hand(ctx, f"read the lines in {block}", read)


async def _read_owner(ctx: Context, handle: str) -> str:
    """The space an object is in: "Model", or the sheet's name."""

    def read(doc: Any) -> str:
        return str(doc.ObjectIdToObject(doc.HandleToObject(handle).OwnerID).Layout.Name)

    return await lc._by_hand(ctx, "find which space an object is in", read)


async def _by_hand_freeze_in(ctx: Context, port: str, layer: str) -> list[str]:
    """Freeze a layer in one viewport (VP Freeze) and say which layers that viewport freezes afterwards.

    No tool does it and COM has no property for it. AutoCAD takes it as one 1003 more, before the last two closing
    brackets of the viewport's own ACAD data; the read back is the viewport's list of frozen layers (group 331).
    """
    said = await _lisp(ctx, (
        "((lambda (/ vp ty vl tl ll nr) (vl-load-com) "
        f'(setq vp (vlax-ename->vla-object (handent "{port}"))) (vla-GetXData vp "ACAD" \'ty \'vl) '
        "(setq tl (append (reverse (cddr (reverse (vlax-safearray->list ty)))) (list 1003 1002 1002)) "
        "ll (append (reverse (cddr (reverse (vlax-safearray->list vl)))) "
        f'(mapcar \'vlax-make-variant (list "{layer}" "}}" "}}"))) nr (cons 0 (1- (length tl)))) '
        "(vla-SetXData vp (vlax-safearray-fill (vlax-make-safearray vlax-vbInteger nr) tl) "
        "(vlax-safearray-fill (vlax-make-safearray vlax-vbVariant nr) ll)) "
        "(vla-Display vp :vlax-false) (vla-Display vp :vlax-true) "
        "(mapcar \'(lambda (gp) (cdr (assoc 2 (entget (cdr gp))))) "
        f'(vl-remove-if-not \'(lambda (gp) (= 331 (car gp))) (entget (handent "{port}"))))))'))
    return [] if said == "nil" else said.strip("()").split()


async def _read_order(ctx: Context, space: str, handles: list[str]) -> list[str]:
    """These objects as the screen stacks them, the bottom one first.

    The space's own draw order table (ACAD_SORTENTS, what DRAWORDER writes) gives some objects another object's
    handle to sort by; one it does not name sorts by its own.
    """
    said = await _lisp(ctx, (
        "((lambda (/ bk dt en ls) (vl-load-com) (setq bk (vla-get-Block (vla-Item (vla-get-Layouts "
        f'(vla-get-ActiveDocument (vlax-get-acad-object))) "{space}")) '
        "dt (if (= :vlax-true (vla-get-HasExtensionDictionary bk)) (dictsearch (vlax-vla-object->ename "
        '(vla-GetExtensionDictionary bk)) "ACAD_SORTENTS"))) (foreach gp dt (cond ((= 331 (car gp)) (setq en (cdr gp))) '
        "((and en (= 5 (car gp))) (setq ls (cons (list (cdr (assoc 5 (entget en))) (cdr gp)) ls) en nil)))) "
        '(if ls ls "none")))'))
    keys = {own.upper(): sort.upper() for own, sort in re.findall(r"\(([0-9A-Fa-f]+) ([0-9A-Fa-f]+)\)", said)}
    return sorted(handles, key=lambda h: int(keys.get(h.upper(), h), 16))


async def _by_hand_turn_sheet(ctx: Context, sheet_name: str, turns: int) -> None:
    """Page Setup > Drawing orientation of a sheet: 0 as it lies, 1 turned 90 degrees."""

    def turn(doc: Any) -> None:
        doc.Layouts.Item(sheet_name).PlotRotation = turns

    await lc._by_hand(ctx, "turn a sheet's page setup", turn)


async def _read_visible(ctx: Context, handles: list[str]) -> list[bool]:
    """Properties > Visible of each object: No while it is hidden."""
    return await lc._by_hand(ctx, "read which objects are visible", lambda doc: [bool(doc.HandleToObject(h).Visible) for h in handles])


Box = tuple[float, float, float, float]


def _span(points: list[tuple[float, float]]) -> Box:
    xs, ys = [p[0] for p in points], [p[1] for p in points]
    return min(xs), min(ys), max(xs), max(ys)


def _pdf_drawing(path: Path) -> tuple[Box, list[Box]]:
    """(the area the plot is clipped to, the box round each stroke), in points, of a one-page PDF from AutoCAD's own plotter.

    It writes one scale (``0.12 0 0 0.12 0 0 cm``), one clip path (``W n``) and then plain moves and lines.
    """
    try:
        raw = path.read_bytes()
    except OSError as exc:
        raise lc.Failed(f"there is no PDF at {path.name}") from exc
    for packed in re.findall(rb"stream\r?\n(.*?)\r?\nendstream", raw, re.S):
        try:
            text = zlib.decompress(packed)
        except zlib.error:
            continue
        scale, clip, found, points = re.search(rb"([\d.]+) 0 0 ([\d.]+) 0 0 cm", text), None, [], []
        if not scale:
            continue
        by = float(scale.group(1))
        for x, y, step, cut in re.findall(rb"(-?[\d.]+) (-?[\d.]+) ([ml])\b|(\bW n)", text):
            if cut:
                clip, points = clip or _span(points), []
                continue
            if step == b"m" and points:
                found.append(_span(points))
                points = []
            points.append((float(x) * by, float(y) * by))
        if points:
            found.append(_span(points))
        if clip and found:
            return clip, found
    raise Refused("this PDF is not written the way the runner can read (one scale, one clip, plain lines): look at it instead")


def _lean(picture: Any) -> tuple[float, float]:
    """Where the weight of a drawing lies inside its own box in the picture: (0 left to 1 right, 0 top to 1 bottom)."""
    box = lc.ink(picture)
    expect(box is not None, "the picture is empty")
    width, step, rows = lc._png_rows(picture if isinstance(picture, bytes) else picture.data)
    paper = rows[0][:step]
    spots = [(x, y) for y in range(box.top, box.bottom + 1) for x in range(box.left, box.right + 1)
             if rows[y][x * step:(x + 1) * step] != paper]
    return (sum(x - box.left for x, _ in spots) / len(spots) / max(box.right - box.left, 1),
            sum(y - box.top for _, y in spots) / len(spots) / max(box.bottom - box.top, 1))


# ---------------------------------------------------------------------------
# A31, M1, M2, M8, N11 - reads, showing, diagnosing and an unasked erase
# ---------------------------------------------------------------------------


MOST_US = 5  # three reads may leave an empty step each


@closes_what_it_opens
async def a31_reads_leave_no_undo_step(ctx: Context) -> str:
    await lc.fresh(ctx)
    before = await lc.by_hand_line([0, -1000], [5000, -1000])
    count, setup = await lc.objects(ctx), await lc.page_setups(ctx, ["Model"])
    out = await data(ctx, labels.autocad_batch_labels(height=100, labels=[
        {"text": f"PART {n + 1}", "arrow": [0, 300 * n], "position": [2000, 300 * n + 100]} for n in range(15)
    ]))
    expect(out.get("created") == 15 and await lc.objects(ctx) > count, f"the label column was not drawn: created {out.get('created')}")
    told = len(lc.addin_log_lines())
    await data(ctx, query.autocad_list_entities())
    await data(ctx, document.autocad_get_variable(name="DIMSCALE"))
    pictures, _ = await picture(ctx, area="extents", width_px=600)
    expect(lc.ink(pictures[0]) is not None, "the preview is empty")
    full = await lc.objects(ctx)
    # A selection and a preview leave an empty step of AutoCAD's own each (known limit 26): those U's take nothing.
    left, presses = full, 0
    while left == full and presses < MOST_US:
        await lc.by_hand_undo(ctx)
        left, presses = await lc.objects(ctx), presses + 1
    said = lc.addin_log_lines()[told:]
    expect(left == count, f"{presses} U after three reads leaves {left} objects, not the {count} from before the label column")
    expect(await lc.exists(before), "the U that took the labels took the line drawn before them as well")
    now = await lc.page_setups(ctx, ["Model"])
    expect(now == setup, f"the page setup of the Model tab changed: {setup} to {now}")
    await lc.by_hand_undo(ctx)
    expect(not await lc.exists(before), "a second U did not take the line drawn before the labels: it undid a read")
    paused = sum("undo paused for a read" in line for line in said)
    ended = sum("undo resumed (end)" in line for line in said)
    others = [line.split("undo resumed ")[-1] for line in said if "undo resumed (" in line and "(end)" not in line]
    expect(paused >= 3 and ended == paused and not others,
           f"the plug-in's log has 'undo paused for a read' {paused} times and 'undo resumed (end)' {ended} times, others {others}")
    return (f"after a list, a variable and a preview, U number {presses} took the whole column of 15 labels in one go (back to {count} objects; "
            f"the U's before it took nothing: AutoCAD's own empty steps) and the next U the line drawn before it; the page setup is unchanged; the log pairs all {paused} pauses with an end. The preview has "
            "the drawing in it, and was not looked at closer")


CIRCLES = tuple({"type": "circle", "center": [500 * n, 0], "radius": 100} for n in range(3))


@closes_what_it_opens
async def m1_three_circles_are_selected_and_zoomed_to(ctx: Context) -> str:
    await lc.fresh(ctx)
    circles = await drawn(ctx, *CIRCLES)
    line = await lc.by_hand_line([0, 5000], [1000, 5000])
    await data(ctx, document.autocad_zoom(mode="window", corner1=[90000, 90000], corner2=[91000, 91000]))
    away, count = await lc.view(ctx), await lc.objects(ctx)
    out = await data(ctx, document.autocad_show(handles=circles))
    expect(out.get("shown") == 3 and not out.get("not_found") and not out.get("not_selectable"), f"it answered {str(out)[:160]}")
    seen, screen = await lc.view(ctx), await lc.variable("SCREENSIZE")
    high = float(seen["VIEWSIZE"])
    wide = high * float(screen[0]) / float(screen[1])
    expect(near_point(seen["VIEWCTR"][:2], [500, 0], 1.0) and wide >= 1200 and high >= 200,
           f"the view is {wide:.0f} x {high:.0f} round {seen['VIEWCTR']}, not over the three circles (it was round {away['VIEWCTR']})")
    expect(wide <= 1700 or high <= 300, f"the view is {wide:.0f} x {high:.0f}: the circles are small in it, not zoomed to")
    picked = await data(ctx, query.autocad_get_selection(include_geometry=False))
    expect(sorted(picked.get("handles") or []) == sorted(circles), f"selected are {picked.get('handles')}, not the three circles")
    expect(await lc.objects(ctx) == count and await lc.exists(line), "showing them changed the drawing")
    again = await data(ctx, document.autocad_show(handles=circles))
    expect(again.get("shown") == 3, f"shown again, it answered {str(again)[:120]}")
    await lc.by_hand_undo(ctx)
    expect(all([await lc.exists(h) for h in circles]), "one Ctrl+Z after showing them took a circle away")
    taken = "took back the line drawn before (showing left no step)" if not await lc.exists(line) else "took back a step of the view or the selection, and no object"
    return (f"the three circles are what AutoCAD has selected and the view went to them; the drawing has as many objects; one Ctrl+Z {taken}. "
            "Changes was on: that it works with Changes off was not tried, and the grips were not looked at")


@closes_what_it_opens
async def m2_the_circles_alone_then_everything_again(ctx: Context) -> str:
    name = await lc.fresh(ctx, "lc-m2.dwg")
    circles = await drawn(ctx, *CIRCLES)
    (other,) = await drawn(ctx, {"type": "rectangle", "corner1": [0, 1000], "corner2": [1000, 1500]})

    async def shows() -> tuple[list[bool], bool]:
        """Properties > Visible of the three circles and the rectangle, and whether a plot of the rectangle's place has it."""
        pictures, _ = await picture(ctx, area="window", corner1=[-200, 800], corner2=[1200, 1700], width_px=400)
        return await _read_visible(ctx, [*circles, other]), lc.ink(pictures[0]) is not None

    async def hidden() -> str:
        out = await data(ctx, document.autocad_show(handles=circles, isolate=True))
        expect(out.get("shown") == 3 and out.get("isolated") is True, f"isolate answered {str(out)[:160]}")
        visible, plotted = await shows()
        expect(visible[:3] == [True] * 3, f"isolating the circles hid one of them: {visible[:3]}")
        if visible[3] and plotted:
            raise Refused("neither Properties > Visible nor a plot says that the rectangle is hidden: look at the screen for this row")
        return "Properties > Visible is No" if not visible[3] else "a plot leaves it out"

    try:
        how = await hidden()
    finally:
        ended = await data(ctx, document.autocad_show(end_isolation=True))
    expect(ended.get("isolation_ended") is True, f"ending the isolation answered {str(ended)[:120]}")
    back = await shows()
    expect(back == ([True] * 4, True), f"after end_isolation not everything is back: {back}")
    await hidden()
    await lc.save_active(ctx)
    await lc.close_drawing(ctx, name)
    await lc.open_drawing(ctx, _folder(ctx) / name)
    await data(ctx, document.autocad_status())
    back = await shows()
    expect(back == ([True] * 4, True), f"saved while isolated and opened again, not everything shows: {back}")
    return (f"with isolate the three circles stay visible and the rectangle is hidden ({how}); end_isolation brought it back; isolated "
            "again, saved, closed and opened, everything shows. The screen itself was not looked at")


async def m8_diagnose_says_healthy_while_connected(ctx: Context) -> str:
    report = json.loads(await resources.diagnose_heron())
    acads = report.get("autocads_connected") or []
    ours = [a for a in acads if a.get("plugin_version") == ctx.padlocks.get("plugin")] if ctx.padlocks.get("plugin") else acads
    expect(ours, f"no connected AutoCAD with the plug-in in front ({ctx.padlocks.get('plugin')}) is in the report: {acads}")
    version = str(ours[0].get("acad_version") or "")
    expect(version, "the report gives no AutoCAD version")
    lines = [c.get("detail", "") for c in report.get("checks") or [] if c.get("check") == "AutoCAD connected" and c.get("state") == "PASS"]
    expect(any(version in line and str(ours[0]["plugin_version"]) in line for line in lines),
           f"no passed line names AutoCAD {version} and its plug-in: {lines}")
    if report.get("health") != "HEALTHY":
        raise Refused(f"this PC reads {report.get('health')} for something that has to be fixed first: {'; '.join(report.get('to_fix') or [])[:300]}")
    return (f"connected: HEALTHY, AutoCAD {version} with plug-in {ours[0]['plugin_version']}, server {report.get('server_version')}. With "
            "AutoCAD closed (WARNING, press the Heron button) it was not tried: the runner needs AutoCAD open")


async def n11_a_line_is_erased_without_asking(ctx: Context) -> str:
    o = lc.origin("N11")
    await lc.in_front(ctx)
    line = await lc.by_hand_line(_at(o, 0, 0), _at(o, 1000, 0))
    raw = await do(ctx, modify.autocad_delete_entities(handles=[line], confirm=True))
    out, first = read(raw), lc.first_line(raw)
    expect(out.get("deleted") == 1, f"deleted {out.get('deleted')}, not 1")
    expect(not await lc.exists(line), "it says the line was deleted, and the line is still there")
    expect(first.startswith("DONE - 0 added, 0 changed, 1 erased."), f"the first line is: {first[:200]}")
    note = str(out.get("heron_note") or "")
    expect("without asking" in note and "Settings" in note, f"the note does not say it was not asked, and why: {note[:240] or 'none'}")
    await lc.by_hand_undo(ctx)
    expect(await lc.exists(line), "one Ctrl+Z did not bring the line back")
    return (f"the line stayed erased; '{first[:120]}'; the note says it stays erased without asking because the erase question is off in "
            "Settings; one Ctrl+Z brought it back. That no box opened: the answer came with nobody at the PC to press one")


# ---------------------------------------------------------------------------
# D17, D19, D20, D22, J5, J6 - viewports, plots and page setups
# ---------------------------------------------------------------------------


@closes_what_it_opens
async def d17_a_locked_viewport_keeps_its_scale(ctx: Context) -> str:
    await lc.fresh(ctx)
    await drawn(ctx, {"type": "rectangle", "corner1": [0, 0], "corner2": [5000, 4000]})
    await sheet(ctx, "LC-D17", "A3")
    await _to_tab(ctx, "LC-D17")
    port = await viewport(ctx, "LC-D17", [2500.0, 2000.0], [200.0, 150.0], (150.0, 100.0))

    async def looks() -> tuple[dict[str, Any], list[float]]:
        """The viewport's own scale and lock, and the view inside it."""
        inside = await lc.view(ctx)
        return await props(ctx, port, "CustomScale", "DisplayLocked"), [*inside["VIEWCTR"][:2], inside["VIEWSIZE"]]

    async def zoom() -> str:
        return str(await do(ctx, document.autocad_zoom(mode="window", corner1=[0, 0], corner2=[500, 400])))

    await lc.by_hand_into_viewport(ctx, port)
    own, seen = await looks()
    expect(own.get("DisplayLocked") is True, "the viewport is not locked to begin with")
    said = await zoom()
    now, there = await looks()
    expect(now == own, f"zoomed inside, the locked viewport went from {own} to {now}")
    expect(near_point(there, seen, 0.01), f"zoomed inside, the locked viewport's view went from {seen} to {there}")
    await lc.by_hand_set(port, "DisplayLocked", False)
    await zoom()
    free, _ = await looks()
    if near(free.get("CustomScale"), own["CustomScale"], 1e-6):
        raise Refused("the same zoom does not change the viewport unlocked either, so it says nothing about the lock")
    how = "the zoom was refused" if said.startswith("Error:") else "the zoom was answered"
    return (f"inside a locked 1:50 viewport {how} and changed nothing: the same scale, centre and height, still locked. Unlocked, the same "
            f"zoom takes its scale from {own['CustomScale']:g} to {free['CustomScale']:g}. The mouse wheel was not tried")


@closes_what_it_opens
async def d19_a_plotted_view_and_a_viewport_show_the_same(ctx: Context) -> str:
    await lc.fresh(ctx)
    low, high = [1000.0, 500.0], [3000.0, 1500.0]
    # A frame well inside the view gives the scale of the plot; two lines far longer than the view show where it ends.
    await drawn(ctx, {"type": "rectangle", "corner1": [1200, 700], "corner2": [2800, 1300]},
                {"type": "line", "start": [-9000, 1000], "end": [13000, 1000]},
                {"type": "line", "start": [2000, -9000], "end": [2000, 11000]})
    await data(ctx, views.autocad_save_view(name="LC-D19", corner1=low, corner2=high))
    pdf = _folder(ctx) / "lc-d19.pdf"
    out = await data(ctx, document.autocad_export(path=str(pdf), paper_size="A3", area="view", view_name="LC-D19"))
    expect(out.get("area") == "view", f"it plotted the {out.get('area')}")
    clip, strokes = _pdf_drawing(pdf)
    frame = next((s for s in strokes if s[3] - s[1] > 1 and near((s[2] - s[0]) / (s[3] - s[1]), 1600 / 600, 0.02)), None)
    expect(frame is not None, "the frame inside the view is not in the PDF")
    size = (frame[2] - frame[0]) / 1600
    every = _span([(x, y) for s in strokes for x, y in ((s[0], s[1]), (s[2], s[3]))])
    seen = [max(clip[0], every[0]), max(clip[1], every[1]), min(clip[2], every[2]), min(clip[3], every[3])]
    corners = [1200 + (seen[0] - frame[0]) / size, 700 + (seen[1] - frame[1]) / size,
               1200 + (seen[2] - frame[0]) / size, 700 + (seen[3] - frame[1]) / size]
    expect(all(near(got, want, 10) for got, want in zip(corners, [*low, *high], strict=True)),
           f"the PDF shows {[round(c) for c in corners]} of the drawing, not the saved view {[*low, *high]}")
    await sheet(ctx, "LC-D19", "A3")
    await _to_tab(ctx, "LC-D19")
    made = await data(ctx, sheets.autocad_add_viewport(layout="LC-D19", view_name="LC-D19", scale="1:10", paper_centre=[200, 150],
                                                       paper_width=200, paper_height=100))
    shape = await props(ctx, str(made["handle"]), "Width", "Height")
    await lc.by_hand_into_viewport(ctx, str(made["handle"]))
    inside = await lc.view(ctx)
    tall = float(inside["VIEWSIZE"])
    wide = tall * float(shape["Width"]) / float(shape["Height"])
    x, y = inside["VIEWCTR"][:2]
    window = [x - wide / 2, y - tall / 2, x + wide / 2, y + tall / 2]
    expect(all(near(got, want, 10) for got, want in zip(window, [*low, *high], strict=True)),
           f"the viewport shows {[round(c) for c in window]} of the drawing, not the saved view {[*low, *high]}")
    return (f"the saved view is 1000,500 to 3000,1500; the PDF shows {[round(c) for c in corners]} of the drawing (from the lines and the "
            f"clip in it) and the viewport {[round(c) for c in window]}: the same area. Neither was looked at")


@closes_what_it_opens
async def d20_a_sheet_plots_at_full_size(ctx: Context) -> str:
    await lc.fresh(ctx)
    await drawn(ctx, {"type": "rectangle", "corner1": [0, 0], "corner2": [20000, 15000]})
    await sheet(ctx, "LC-D20", "A1")
    await _to_tab(ctx, "LC-D20")
    # A 760 x 520 border and a 180 x 60 title block in its corner, in the sheet's own millimetres.
    await drawn(ctx, {"type": "rectangle", "corner1": [20, 20], "corner2": [780, 540]},
                {"type": "rectangle", "corner1": [600, 20], "corner2": [780, 80]}, space="paper")
    setup = await lc.page_setups(ctx, ["LC-D20"])
    pdf = _folder(ctx) / "lc-d20.pdf"
    out = await data(ctx, document.autocad_export(path=str(pdf), area="layout", scale="1:1"))
    expect(out.get("layout") == "LC-D20" and out.get("area") == "layout", f"it plotted the {out.get('area')} of {out.get('layout')}")
    pages, papers = _pdf_sheets(pdf)
    a1 = [round(841 / 25.4 * 72), round(594 / 25.4 * 72)]
    expect(pages == 1 and papers and near_point(sorted(papers[0]), sorted(a1), 2), f"the PDF has {pages} page(s) of {papers} points, not one A1 {a1}")
    sizes = [((s[2] - s[0]) / 72 * 25.4, (s[3] - s[1]) / 72 * 25.4) for s in _pdf_drawing(pdf)[1]]
    for what, want in (("border", (760, 520)), ("title block", (180, 60))):
        expect(any(near_point(size, want, 0.3) for size in sizes),
               f"no {want[0]} x {want[1]} mm {what} in the PDF: the biggest thing in it is {max(sizes)[0]:.1f} x {max(sizes)[1]:.1f} mm")
    after = await lc.page_setups(ctx, ["LC-D20"])
    expect(after == setup, f"the layout's page setup was not put back: {setup} to {after}")
    return ("one A1 page, with the 760 x 520 mm border and the 180 x 60 mm title block of the sheet at full size in it, and the layout's "
            "page setup as it was. The sheet is one the runner made, not the D-101 of the register; the page was not looked at")


@closes_what_it_opens
async def d22_one_refused_setting_leaves_the_rest_in(ctx: Context) -> str:
    await lc.fresh(ctx)
    was = await lc.variable("CANNOSCALE")
    # 1:33 is in no drawing's scale list, so AutoCAD refuses it for CANNOSCALE; DIMSCALE and LTSCALE take any number.
    out = await data(ctx, settings.autocad_drawing_setup(scale="1:33", point_size=7, linear_precision=3))
    failed = out.get("failed") or []
    if not failed and await lc.variable("CANNOSCALE") != was:
        raise Refused("this AutoCAD took 1:33 for CANNOSCALE, so nothing was refused: the row needs another setting it refuses")
    expect([row.get("variable") for row in failed] == ["CANNOSCALE"] and failed[0].get("reason"),
           f"'failed' lists {failed}, not CANNOSCALE alone with AutoCAD's reason")
    now = {name: await lc.variable(name) for name in ("DIMSCALE", "LTSCALE", "PDSIZE", "LUPREC", "CANNOSCALE")}
    want = {"DIMSCALE": 33, "LTSCALE": 33, "PDSIZE": 7, "LUPREC": 3}
    expect(all(near(float(now[name]), value, 1e-6) for name, value in want.items()), f"the rest did not land: {now}")
    expect(now["CANNOSCALE"] == was, f"CANNOSCALE went from {was} to {now['CANNOSCALE']} though it is in 'failed'")
    named = sorted(str(row.get("variable")) for row in out.get("changed") or [])
    expect(set(want) <= set(named), f"'changed' lists {named}, not all of {sorted(want)}")
    return (f"CANNOSCALE refused 1:33 and stands in 'failed' ('{str(failed[0]['reason'])[:80]}'), still {was}; DIMSCALE and LTSCALE 33, "
            "PDSIZE 7 and LUPREC 3 landed. The refusal is of a scale that is not in the list, not of a variable a release has read-only")


@closes_what_it_opens
async def j5_an_a3_sheet_is_made_with_the_pdf_plotter(ctx: Context) -> str:
    await lc.fresh(ctx)
    await sheet(ctx, "J5", "A3")
    expect("J5" in await lc.tabs(ctx), "there is no tab J5")
    setup = (await lc.page_setups(ctx, ["J5"]))["J5"]
    media = str(setup.get("CanonicalMediaName"))
    sides = sorted(float(v) for v in re.findall(r"\d+\.\d+", media))
    expect(setup.get("ConfigName") == "DWG To PDF.pc3", f"its plotter is {setup.get('ConfigName')}")
    expect(near_point(sides, [297, 420], 1), f"its paper is {media}, not A3")
    return f"the tab J5 is there, on DWG To PDF.pc3 with the paper {media}. It did not fail here, so the words of a failure were not seen"


@closes_what_it_opens
async def j6_a_turned_page_setup_previews_upright(ctx: Context) -> str:
    await lc.fresh(ctx)
    await sheet(ctx, "LC-J6", "A3")
    await _to_tab(ctx, "LC-J6")
    # Wide and low, with its weight in the top left corner: turned or upside down, the picture says so.
    _, corner = await drawn(ctx, {"type": "rectangle", "corner1": [50, 50], "corner2": [350, 150]},
                            {"type": "rectangle", "corner1": [50, 110], "corner2": [130, 150]}, space="paper")
    await data(ctx, draw.autocad_add_hatch(boundary_handles=[corner], pattern="SOLID", space="paper"))

    async def upright(when: str) -> None:
        pictures, _ = await picture(ctx, area="window", corner1=[20, 20], corner2=[380, 180], width_px=600)
        found = lc.ink(pictures[0])
        expect(found is not None, f"{when}: the preview is empty")
        across, down = _lean(pictures[0])
        expect(near(found.shape, 3.0, 0.15), f"{when}: the 300 x 100 outline is {found.shape:.2f} times as wide as high in the picture")
        expect(across < 0.4 and down < 0.45, f"{when}: the filled corner lies at {across:.2f} across and {down:.2f} down, not top left")

    await _by_hand_turn_sheet(ctx, "LC-J6", 0)
    await upright("with the page setup at 0")
    await _by_hand_turn_sheet(ctx, "LC-J6", 1)
    await upright("with the page setup at 90")
    turns = (await lc.page_setups(ctx, ["LC-J6"]))["LC-J6"].get("PlotRotation")
    expect(turns == 1, f"after the preview the page setup's rotation is {turns}, not 1 (90 degrees)")
    return ("with PlotRotation at 90 the preview has the 300 x 100 outline three times as wide as high with its filled corner top left, "
            "as with 0; the page setup still says 90 afterwards")


# ---------------------------------------------------------------------------
# AE9, AE11, AE14, K5, K9, Q4 - lights, a web file, an image on a face, AutoLISP's borrowed variables
# ---------------------------------------------------------------------------


async def _light_facts(ctx: Context, handle: str) -> str:
    """What the drawing itself holds of a light, not through the light list: its name, and 1 for on."""
    return await _lisp(ctx, f'(mapcar (function (lambda (c) (cdr (assoc c (entget (handent "{handle}")))))) (list 1 290))')


async def _lamps(ctx: Context, block: str, lamp: str) -> list[dict[str, Any]]:
    """Two lights in model space and one in a block with three inserts: the rows the light list has of them."""
    await _for_lights(ctx)
    await data(ctx, lighting.autocad_add_light(position=[0, 0, 3000], intensity=1500, name="LC-POINT"))
    await data(ctx, lighting.autocad_add_light(position=[2000, 0, 3000], intensity=800, intensity_unit="lm", kind="spot", on=False, name="LC-SPOT"))
    inside = await data(ctx, lighting.autocad_add_light(position=[0, 5000, 3000], intensity=600, name=lamp))
    await data(ctx, blocks.autocad_make_block(name=block, handles=[str(inside["handle"])], base_point=[0, 5000]))
    for x in (3000, 6000):
        await data(ctx, draw.autocad_insert_block(block_name=block, position=[x, 5000]))
    return (await data(ctx, lighting.autocad_list_lights())).get("lights") or []


def _name_in(rows: Any, block: str) -> str:
    """The name of the light in this block. AutoCAD numbers it ('LC-LAMP 1') when the light goes into the block."""
    names = [str(row.get("name")) for row in rows if row.get("block") == block]
    expect(len(names) == 1 and names[0].startswith("LC-LAMP"), f"the block {block} has the lights {names} in the list, not its one lamp")
    return names[0]


@closes_what_it_opens
async def ae9_the_light_list_is_what_the_drawing_holds(ctx: Context) -> str:
    rows = {str(row.get("name")): row for row in await _lamps(ctx, "LC-AE9-LAMP", "LC-LAMP")}
    lamp = _name_in(rows.values(), "LC-AE9-LAMP")
    expect(sorted(rows) == sorted([lamp, "LC-POINT", "LC-SPOT"]), f"the list has {sorted(rows)}, not the three lights drawn")
    want = {"LC-POINT": (True, 1500, "cd", None, None), "LC-SPOT": (False, 800, "lm", None, None), lamp: (True, 600, "cd", "LC-AE9-LAMP", 3)}
    for name, (on, strong, unit, block, inserts) in want.items():
        row = rows[name]
        got = (row.get("on"), row.get("intensity"), row.get("intensity_unit"), row.get("block"), row.get("inserts"))
        expect(got[0] is on and near(got[1], strong, 0.01) and got[2:] == (unit, block, inserts),
               f"{name} is listed as {got}, not {(on, strong, unit, block, inserts)}")
        held = await _light_facts(ctx, str(row["handle"]))
        expect(held.strip("()") == f"{name} {int(on)}", f"{name} is {held} in the drawing itself (name, 1 for on)")
    listed = await data(ctx, lighting.autocad_list_lights())
    sun = listed.get("sun") or {}
    own = {name: await lc.variable(name) for name in ("SUNSTATUS", "LATITUDE", "LONGITUDE", "TIMEZONE")}
    expect(sun.get("on") is bool(int(own["SUNSTATUS"])) and int(sun.get("timezone")) == int(own["TIMEZONE"]) and all(
        near(sun.get(key), float(own[key.upper()]), 1e-4) for key in ("latitude", "longitude")), f"the sun is listed as {sun}, and AutoCAD holds {own}")
    said = {}
    for value in (1, 0):
        await lc.by_hand_variable(ctx, "DEFAULTLIGHTING", value)
        out = await data(ctx, lighting.autocad_list_lights())
        expect(out.get("default_lighting") is bool(value), f"with DEFAULTLIGHTING {value} it lists default_lighting {out.get('default_lighting')}")
        said[value] = "DEFAULTLIGHTING 1" in str(out.get("warning"))
    expect(said[1] and not said[0], f"the default lighting warning comes with 1: {said[1]}, and with 0: {said[0]}")
    return ("three lights listed as the drawing holds them (name and on or off read from the lights themselves, intensity and unit as drawn), the "
            f"one in the block once with its block's name and 3 inserts; the sun is {'on' if sun.get('on') else 'off'} at {sun.get('latitude')}, "
            f"{sun.get('longitude')} as AutoCAD's own variables; the warning comes with DEFAULTLIGHTING 1 only. The sun's date and time ({sun.get('date')} "
            f"{sun.get('time')}) and AutoCAD's two palettes were not looked at")


@closes_what_it_opens
async def ae11_a_light_in_a_block_goes_off_in_every_insert(ctx: Context) -> str:
    lamp = _name_in(await _lamps(ctx, "LC-AE11-LAMP", "LC-LAMP"), "LC-AE11-LAMP")

    async def states() -> dict[str, Any]:
        rows = (await data(ctx, lighting.autocad_list_lights())).get("lights") or []
        return {str(row.get("name")): (row.get("on"), row.get("inserts"), str(row.get("handle"))) for row in rows}

    before = await states()
    expect(before[lamp][:2] == (True, 3), f"the light in the block starts as {before[lamp]}")
    out = await data(ctx, lighting.autocad_switch_lights(turn_off=[lamp]))
    after = await states()
    await lc.by_hand_undo(ctx)
    back = await states()
    expect(out.get("changed") == 1, f"switching one light changed {out.get('changed')}")
    expect(after[lamp] == (False, *before[lamp][1:]), f"after turn_off the light in the block is {after[lamp]}")
    expect({n: s for n, s in after.items() if n != lamp} == {n: s for n, s in before.items() if n != lamp}, f"another light changed: {after}")
    expect(back == before, f"after one Ctrl+Z the lights are {back}, not {before}")
    await data(ctx, lighting.autocad_switch_lights(turn_off=[lamp]))
    held = await _light_facts(ctx, after[lamp][2])
    expect(held.strip("()") == f"{lamp} 0", f"the light in the block's definition reads {held} (name, 1 for on)")
    return ("switched off by its name, the light is off in the block's definition itself, which all 3 inserts show, and no other light "
            "changed; one Ctrl+Z switched it on again. The view was not looked at: that the inserts go dark on screen is not measured")


async def ae14_exposure_and_white_balance_are_set(ctx: Context) -> str:
    names = ("EXPVALUE", "EXPWHITEBALANCE")

    async def held() -> list[Any]:
        exposure = (await data(ctx, lighting.autocad_list_lights())).get("exposure") or {}
        return [exposure.get("exposure"), exposure.get("white_balance")]

    was = await held()
    before = {} if None in was else {name: await lc.variable(name) for name in names}  # as AutoCAD keeps them: one may be a whole number
    raw = await do(ctx, lighting.autocad_set_render_exposure(exposure=7, white_balance=4500))
    if str(body(raw)).startswith("Error:"):
        said = refused(raw, "RENDEREXPOSURE", "setting the exposure")
        now = await held()
        expect(now == was, f"it was refused, and the exposure went from {was} to {now}")
        return f"this AutoCAD has no variable for it: refused naming RENDEREXPOSURE ('{said[:120]}'), nothing changed"
    try:
        out = read(raw)
        expect(not out.get("not_set"), f"part of it was refused: {out.get('not_set')}")
        now, own = await held(), [float(await lc.variable(name)) for name in names]
        for got, where in ((now, "the light list says"), (own, "AutoCAD's own variables are")):
            expect(near(got[0], 7, 1e-6) and near(got[1], 4500, 0.5), f"{where} {got}, not 7 and 4500")
    finally:
        for name, value in before.items():
            await lc.by_hand_variable(ctx, name, value)
    return (f"exposure {was[0]:g} to 7 and white balance {was[1]:g} to 4500, in the light list and in EXPVALUE and EXPWHITEBALANCE; both put "
            "back. No render was made and the RENDEREXPOSURE palette was not looked at: brighter and cooler is for the eye")


# A small photometric file of the runner's own: one lamp of 1000 lm, brightest straight down, nothing sideways.
IES = """IESNA:LM-63-1995
[TEST] LC
[MANUFAC] LC
TILT=NONE
1 1000 1 5 1 1 2 0 0 0
1 1 10
0 22.5 45 67.5 90
0
400 350 200 60 0
"""


@closes_what_it_opens
async def k5_a_web_light_holds_its_file(ctx: Context) -> str:
    await _for_lights(ctx)
    path = _folder(ctx) / "lc-k5.ies"
    path.write_text(IES, encoding="ascii", newline="\r\n")
    made = await data(ctx, lighting.autocad_add_light(kind="web", web_file=str(path), position=[0, 0, 3000], intensity=1000, intensity_unit="lm"))
    held = str(made.get("web_file") or "")
    expect(held and Path(held).name.lower() == path.name, f"the web light holds the file {held or 'none'}, not {path.name}")
    row = await _light(ctx, str(made["handle"]))
    expect(row.get("kind") == "web" and near(row.get("intensity"), 1000, 0.01) and row.get("intensity_unit") == "lm",
           f"it is listed as a {row.get('kind')} light of {row.get('intensity')} {row.get('intensity_unit')}")
    aim = [float(a) - b for a, b in zip(row.get("target") or [0, 0, 3000], (0, 0, 3000), strict=True)]
    expect(near_point(row.get("position"), [0, 0, 3000], 1e-3) and _along(aim, [0, 0, -1]), f"it stands or aims wrong: {row}")
    return (f"a web light of 1000 lm at 3000, aimed down, and the light itself holds {path.name} (a small file the runner wrote, not a "
            "maker's). Properties and the web glyph on screen were not looked at")


def _two_colours(path: Path) -> str:
    """An image for a material: its left half red, its right half green."""

    def part(kind: bytes, content: bytes) -> bytes:
        return struct.pack(">I", len(content)) + kind + content + struct.pack(">I", zlib.crc32(kind + content))

    row = b"\0" + bytes([230, 20, 20]) * 32 + bytes([20, 200, 20]) * 32
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + part(b"IHDR", struct.pack(">IIBBBBB", 64, 64, 8, 2, 0, 0, 0))
                     + part(b"IDAT", zlib.compress(row * 64)) + part(b"IEND", b""))
    return str(path)


def _tints(shot: Any) -> tuple[float, float]:
    """How much of a picture is clearly red, and clearly green."""
    width, step, rows = lc._png_rows(shot if isinstance(shot, bytes) else shot.data)
    if step < 3:
        return 0.0, 0.0
    red = green = 0
    for row in rows:
        for at in range(0, width * step, step):
            r, g, b = row[at:at + 3]
            red += r > 60 and r > 1.5 * max(g, b)
            green += g > 60 and g > 1.5 * max(r, b)
    return red / (width * len(rows)), green / (width * len(rows))


@closes_what_it_opens
async def k9_an_image_shows_on_the_faces(ctx: Context) -> str:
    await lc.fresh(ctx)
    box = await _cube(ctx, 0, 1000)
    await data(ctx, materials.autocad_create_material(name="LC-K9-PLAIN", diffuse_rgb=[230, 20, 20]))
    await _apply(ctx, "LC-K9-PLAIN", box)
    await data(ctx, solids.autocad_set_3d_view(direction="sw_iso", visual_style="realistic"))

    async def shares() -> tuple[float, float]:
        pictures, _ = await picture(ctx, area="extents", width_px=300)
        return _tints(pictures[0])

    red, green = await shares()
    if red < 0.05 or green > 0.01:
        raise Refused(f"a plain red material does not come out red in a plotted realistic view here ({red:.0%} red, {green:.0%} green): look at the row")
    await data(ctx, materials.autocad_create_material(name="Teak", texture=_two_colours(_folder(ctx) / "lc-k9.png"), texture_size=1000))
    await _apply(ctx, "Teak", box)
    red, green = await shares()
    expect(red > 0.02 and green > 0.02, f"the red and green image is not on the faces: {red:.0%} of the picture is red and {green:.0%} green")
    return (f"with a half red, half green image as Teak, the box in a realistic preview is {red:.0%} red and {green:.0%} green; with a plain red "
            "material before it, it was red alone. A .png of the runner's own, not a wood photo; how it is laid on the faces was not looked at")


# What the row does with a layer, through the drawing's own objects: no command is typed, so none can stay open.
_LAYER_OFF = ('(progn (vl-load-com) (vla-put-LayerOn (vla-item (vla-get-Layers (vla-get-ActiveDocument (vlax-get-acad-object))) "LC-Q4") '
              ":vlax-false) (+ 1 2))")


async def q4_a_lisp_call_gives_the_settings_back(ctx: Context) -> str:
    mine = {"OSMODE": 4133, "USERS1": "LC-Q4 one", "USERS2": "LC-Q4 two"}
    await lc.by_hand_layer(ctx, "LC-Q4")
    was = {name: await lc.by_hand_variable(ctx, name, value) for name, value in mine.items()}
    try:
        for what, asked, answer in (
            ("a layer switched off", _LAYER_OFF, "3"),
            ("a sum", "(+ 1 2)", "3"),
            ("an error", '(car "a")', None),
        ):
            out = await data(ctx, advanced.autocad_run_lisp(expression=asked))
            right = str(out.get("result")) == answer if answer else bool(out.get("lisp_error"))
            expect(right and out.get("timed_out") is False, f"{what} answered {str(out)[:160]}")
            now = {name: await lc.variable(name) for name in mine}
            expect(now == mine, f"after {what} they read {now}, not {mine} as before the call")
    finally:
        for name, value in was.items():
            await lc.by_hand_variable(ctx, name, value)
    return ("OSMODE 4133 and the words in USERS1 and USERS2 were the same after a layer switched off, a sum and an error by AutoLISP, "
            "each read through Heron. A light drawing: the heavy realistic one of Q2 was not tried")


# ---------------------------------------------------------------------------
# AA14, AB4, AB8 - draw order, dimension breaks, a layer frozen in one viewport
# ---------------------------------------------------------------------------


async def _stack(ctx: Context, space: str) -> str:
    """Two lines and a hatch over them, sent back, then a line above it and one under it. What it proved."""
    tab = "Model" if space == "model" else "LC-AA14"
    low, high, outline = await drawn(
        ctx, {"type": "line", "start": [0, 30], "end": [200, 30]}, {"type": "line", "start": [0, 70], "end": [200, 70]},
        {"type": "rectangle", "corner1": [50, 0], "corner2": [150, 100]}, space=space,
    )
    hatch = str((await data(ctx, draw.autocad_add_hatch(boundary_handles=[outline], pattern="SOLID", space=space)))["handle"])
    every = [low, high, outline, hatch]
    first = await _read_order(ctx, tab, every)
    if first != every:
        raise Refused(f"{tab}: the hatch drawn last is not on top to begin with ({first}), so there is nothing to send back")

    async def after(what: str, handles: list[str], order: str, reference: str | None = None) -> list[str]:
        await data(ctx, edit2d.autocad_draw_order(handles=handles, order=order, reference=reference))
        now = await _read_order(ctx, tab, every)
        expect(sorted(now) == sorted(every), f"{tab}, {what}: the stack reads {now}")
        return now

    now = await after("the hatch sent back", [hatch], "back")
    expect(now[0] == hatch, f"{tab}: the hatch sent back is number {now.index(hatch) + 1} from the bottom, not the first")
    now = await after("a line under the hatch", [low], "under", hatch)
    expect(now.index(low) == now.index(hatch) - 1, f"{tab}: asked under the hatch, the line is not just below it: {now}")
    now = await after("the line above the hatch", [low], "above", hatch)
    expect(now.index(low) == now.index(hatch) + 1, f"{tab}: asked above the hatch, the line is not just above it: {now}")
    return tab


@closes_what_it_opens
async def aa14_a_hatch_goes_behind_the_lines_in_a_new_drawing(ctx: Context) -> str:
    await lc.fresh(ctx)
    await _stack(ctx, "model")
    await sheet(ctx, "LC-AA14", "A3")
    await _to_tab(ctx, "LC-AA14")
    await _stack(ctx, "paper")
    return ("in a new drawing, in model space and on a sheet: a hatch drawn over two lines went to the bottom of AutoCAD's own "
            "draw order table (ACAD_SORTENTS, what DRAWORDER writes); then a line went just under it and just above it. The "
            "table was read, not the screen")


def _dimension(start: float, y: float, layer: str | None = None) -> Any:
    """Measure 2000 along x between two points at height ``start``, the dimension line at height ``y``."""
    return draw.autocad_add_dimension(dimension_type="aligned", point1=[0, start], point2=[2000, start],
                                      text_position=[1000, y], layer=layer)


def _gaps(lines: list[list[list[float]]], y: float) -> list[tuple[float, float]]:
    """Where a dimension line at height ``y`` is open: (from, to) for each hole between its pieces."""
    runs = sorted(sorted((a[0], b[0])) for a, b in lines if near(a[1], y, 0.01) and near(b[1], y, 0.01))
    holes, end = [], None
    for left, right in runs:
        if end is not None and left > end + 1e-6:
            holes.append((end, left))
        end = right if end is None else max(end, right)
    return holes


@closes_what_it_opens
async def ab4_dimensions_break_where_the_pipes_cross(ctx: Context) -> str:
    await lc.fresh(ctx)
    heights = {}
    for start, y in ((0.0, 500.0), (-50.0, -500.0)):  # one up, one down: they do not cross each other
        made = await data(ctx, _dimension(start, y))
        heights[str(made["handle"])] = y
    dims, pipes = list(heights), {}
    for x in (600.0, 1400.0):
        pipes[x] = (await drawn(ctx, {"type": "line", "start": [x, -800], "end": [x, 1600]}))[0]

    async def holes(handle: str) -> list[tuple[float, float]]:
        name = await _lisp(ctx, f'(cdr (assoc 2 (entget (handent "{handle}"))))')
        lines = await _read_lines_in(ctx, name)
        expect(lines, f"the dimension {handle} shows no line at all")
        return _gaps(lines, heights[handle])

    async def broken(where: list[float], when: str) -> float:
        wide = set()
        for handle in dims:
            found = await holes(handle)
            middles = [(a + b) / 2 for a, b in found]
            expect(len(found) == len(where) and all(near(m, x, 0.01) for m, x in zip(middles, where, strict=True)),
                   f"{when}: the dimension line at {heights[handle]:g} is open at {middles}, not at {where}")
            wide |= {round(b - a, 3) for a, b in found}
        expect(len(wide) == 1, f"{when}: the gaps are not all one size: {sorted(wide)}")
        return wide.pop()

    for handle in dims:
        expect(await holes(handle) == [], f"the dimension {handle} has a gap before anything was broken")
    out = await data(ctx, dimensions_edit.autocad_break_dimensions(handles=dims))
    expect(out.get("broken") == dims, f"it answered broken {out.get('broken')}, not both dimensions")
    size = await broken([600.0, 1400.0], "after the break")
    expect(int(await lc.variable("CMDACTIVE") or 0) == 0, "AutoCAD is still in a command after the break")
    await data(ctx, modify.autocad_move_entities(handles=[pipes[600.0]], displacement=[200, 0]))
    await broken([800.0, 1400.0], "after a pipe was moved 200")

    await lc.by_hand_layer(ctx, "LC-AB4-LOCKED")
    shut = str((await data(ctx, _dimension(1000.0, 1300.0, layer="LC-AB4-LOCKED")))["handle"])
    heights[shut] = 1300.0
    await lc.by_hand_lock(ctx, "LC-AB4-LOCKED")
    refused(await do(ctx, dimensions_edit.autocad_break_dimensions(handles=[dims[0], pipes[1400.0]])), "not a dimension", "a line in the list")
    refused(await do(ctx, dimensions_edit.autocad_break_dimensions(handles=[shut])), "locked layer", "a dimension on a locked layer")
    expect(await holes(shut) == [], "the refused dimension was broken")
    await broken([800.0, 1400.0], "after the two refusals")

    out = await data(ctx, dimensions_edit.autocad_break_dimensions(handles=dims, remove=True))
    expect(out.get("unbroken") == dims, f"it answered unbroken {out.get('unbroken')}, not both dimensions")
    for handle in dims:
        expect(await holes(handle) == [], f"after remove=true the dimension {handle} still has a gap")
    expect(int(await lc.variable("CMDACTIVE") or 0) == 0, "AutoCAD is still in a command after the remove")
    return (f"both dimension lines open {size:g} wide, centred on each of the two pipes, and no command left open; a pipe moved 200 "
            "took its gaps with it; a line in the list and a dimension on a locked layer were refused and nothing changed; "
            "remove=true closed every gap. Read from the lines AutoCAD draws the dimensions with, not from the screen")


@closes_what_it_opens
async def ab8_a_layer_frozen_in_one_viewport_is_merged(ctx: Context) -> str:
    await lc.fresh(ctx)
    for name in ("DUCT", "M-DUCT"):
        await lc.by_hand_layer(ctx, name)
    ducts = await drawn(ctx, *({"type": "line", "start": [0, y], "end": [1000, y], "layer": "DUCT"} for y in (0, 200)))
    await sheet(ctx, "LC-AB8", "A3")
    await _to_tab(ctx, "LC-AB8")
    port = await viewport(ctx, "LC-AB8", [500.0, 100.0], [200.0, 150.0], (150.0, 100.0))
    frozen = await _by_hand_freeze_in(ctx, port, "DUCT")
    if [name.upper() for name in frozen] != ["DUCT"]:
        raise Refused(f"the runner could not freeze DUCT in the viewport (it freezes {frozen}), so there is nothing to try")
    await _to_tab(ctx, "Model")
    out = await data(ctx, layer_states.autocad_merge_layers(layers=["DUCT"], into="M-DUCT", confirm=True))
    on = [(await props(ctx, handle, "Layer")).get("Layer") for handle in ducts]
    expect(on == ["M-DUCT"] * 2 and not out.get("failed"), f"after the merge the two ducts are on {on}, failed {out.get('failed')}")
    left = "DUCT" in await lc.names_in(ctx, "Layers")
    if out.get("removed") == ["DUCT"]:
        expect(not left and not out.get("kept"), f"it says DUCT was removed: in the layer list {left}, kept {out.get('kept')}")
        how = "DUCT was removed all the same"
    else:
        why = next((str(row.get("why") or "") for row in out.get("kept") or [] if row.get("layer") == "DUCT"), "")
        expect(left and len(why.split()) > 3, f"removed {out.get('removed')}, kept {out.get('kept')}, DUCT in the layer list {left}")
        how = f"DUCT was kept, and the answer says why: '{why[:200]}'"
    return f"DUCT frozen in one viewport: both ducts went to M-DUCT and none is left on DUCT; {how}. {_OFF}"


# ---------------------------------------------------------------------------
# AC3, AC4, AC5 - attributes brought in step with a changed block
# ---------------------------------------------------------------------------


async def _tagged(ctx: Context, block: str, attributes: list[dict[str, Any]]) -> None:
    """A round block with these attributes, its circle kept beside the inserts to come."""
    (circle,) = await drawn(ctx, {"type": "circle", "center": [0, 0], "radius": 100})
    await data(ctx, blocks.autocad_make_block(name=block, handles=[circle], base_point=[0, 0], keep_originals=True, attributes=attributes))


async def _placed(ctx: Context, block: str, at: list[float], tag: str, value: str, layer: str | None = None) -> str:
    made = await data(ctx, draw.autocad_insert_block(block_name=block, position=at, attributes={tag: value}, layer=layer))
    return str(made["handle"])


@closes_what_it_opens
async def ac3_a_changed_definition_reaches_four_tags(ctx: Context) -> str:
    await lc.fresh(ctx)
    block, names = "VALVE TAG", ["V-101", "V-102", "V-103", "V-104"]
    await _tagged(ctx, block, [{"tag": "TAG", "default": "V-101", "position": [0, 0], "height": 25},
                               {"tag": "SIZE", "default": "DN50", "position": [0, -60], "height": 25}])
    valves = [await _placed(ctx, block, [1000.0 * n, 1000.0], "TAG", name) for n, name in enumerate(names)]
    await _by_hand_definition(ctx, block, drop=("SIZE",), add=(("FLOW", "2.5 l/s", [0, -120, 0]),))

    async def typed() -> list[dict[str, str]]:
        return [{tag: a["text"] for tag, a in (await _read_attributes(ctx, handle)).items()} for handle in valves]

    old = [{"TAG": name, "SIZE": "DN50"} for name in names]
    new = [{"TAG": name, "FLOW": "2.5 l/s"} for name in names]
    now = await typed()
    expect(now == old, f"before the sync the four carry {now}")
    count = await lc.objects(ctx)
    dry = await data(ctx, blocks.autocad_sync_attributes(block=block, dry_run=True))
    said = {str(row.get("handle")): row for row in dry.get("inserts") or []}
    expect(sorted(said) == sorted(valves), f"the dry run lists the inserts {sorted(said)}, not the four {sorted(valves)}")
    for handle, name in zip(valves, names, strict=True):
        row = said[handle]
        expect(row.get("keep") == {"TAG": name} and row.get("add") == {"FLOW": "2.5 l/s"} and row.get("drop") == ["SIZE"],
               f"the dry run says of {name}: keep {row.get('keep')}, add {row.get('add')}, drop {row.get('drop')}")
    expect(await typed() == old and await lc.objects(ctx) == count, "the dry run changed the drawing")
    out = await data(ctx, blocks.autocad_sync_attributes(block=block))
    expect(out.get("touched") == 4, f"the sync touched {out.get('touched')}, not 4")
    now = await typed()
    expect(now == new, f"after the sync the four carry {now}")
    flows = [(await _read_attributes(ctx, handle))["FLOW"]["at"] for handle in valves]
    expect(all(near_point(at, [1000.0 * n, 880.0], 1e-3) for n, at in enumerate(flows)),
           f"the FLOW attributes sit at {flows}, not 120 under each valve")
    await lc.by_hand_undo(ctx)
    back = await typed()
    expect(back == old, f"after one Ctrl+Z the four carry {back}")
    return ("the dry run listed four inserts, each keeping its own TAG, gaining FLOW and losing SIZE, and changed nothing; then each "
            f"reads its own V-10x with FLOW 2.5 l/s 120 under it and no SIZE; one Ctrl+Z brought SIZE back on all four. {_OFF}. "
            "The definition was edited by the runner, not in the Block Editor")


async def _changed_copies(ctx: Context) -> tuple[str, list[str]]:
    """Three copies of one of AutoCAD's sample dynamic blocks, each with a tag and each changed by one of its choices."""
    for path in (await lc.dynamic_block_files(ctx))[:2]:
        try:
            brought = await data(ctx, drawing_tools.autocad_import_from_drawing(path=path, kind="blocks"))
        except lc.Failed:
            continue  # this sample could not be read, which is not what the row measures
        names = [n for n in [*(brought.get("imported") or []), *(brought.get("skipped_existing") or [])] if not n.startswith("*")]
        for name in names[:10]:
            await _by_hand_definition(ctx, name, add=(("LC_TAG", "T-0", [0, 0, 0]),))
            copies = [await _placed(ctx, name, [5000.0 * n, 0.0], "LC_TAG", f"T-{n + 1}") for n in range(3)]
            if all([await _changed(ctx, handle) for handle in copies]):
                return name, copies
            for handle in copies:
                await lc.by_hand_erase(ctx, handle)
    raise Refused("no dynamic block to try it on: AutoCAD's own sample blocks (Sample, Dynamic Blocks) are not on this PC or could not be changed")


async def _changed(ctx: Context, handle: str) -> bool:
    """Another value for the first choice a dynamic block has. True when AutoCAD now keeps it as a *U copy."""
    try:
        found = (await data(ctx, takeoff.autocad_get_dynamic_properties(handle=handle))).get("properties") or []
        for prop in found:
            others = [v for v in prop.get("allowed") or [] if v != prop.get("value")]
            if prop.get("read_only") or prop.get("name") == "Origin" or not others:
                continue
            await data(ctx, takeoff.autocad_set_dynamic_properties(handle=handle, values={prop["name"]: others[0]}))
            return (await lc.stored_block(ctx, handle)).upper().startswith("*U")
    except lc.Failed:
        pass  # not a dynamic block, or not one that takes the change: the next one is tried
    return False


@closes_what_it_opens
async def ac4_changed_copies_of_a_dynamic_block_are_synced(ctx: Context) -> str:
    await lc.fresh(ctx)
    block, copies = await _changed_copies(ctx)

    async def tags() -> list[dict[str, Any]]:
        return [(await _read_attributes(ctx, handle)).get("LC_TAG") or {} for handle in copies]

    before = await tags()
    expect([a.get("text") for a in before] == ["T-1", "T-2", "T-3"], f"before the sync the three read {before}")
    step = [120.0, -80.0]
    await _by_hand_definition(ctx, block, move={"LC_TAG": [*step, 0.0]})
    out = await data(ctx, blocks.autocad_sync_attributes(block=block))
    expect(out.get("touched") == 3, f"the sync touched {out.get('touched')}, not 3")
    after = await tags()
    expect([a.get("text") for a in after] == ["T-1", "T-2", "T-3"], f"after the sync the three read {[a.get('text') for a in after]}")
    for n, handle in enumerate(copies):
        scale = float((await props(ctx, handle, "XEffectiveScaleFactor")).get("XEffectiveScaleFactor") or 1.0)
        moved = [after[n]["at"][i] - before[n]["at"][i] for i in range(2)]
        expect(near_point(moved, [v * scale for v in step], 1e-3),
               f"T-{n + 1} moved by {moved}, not the {step} its definition moved (scale {scale:g})")
    stored = [await lc.stored_block(ctx, handle) for handle in copies]
    expect(all(name.upper().startswith("*U") for name in stored), f"after the sync the copies are stored as {stored}")
    return (f"three changed copies of '{block}' ({', '.join(stored)}): all 3 touched, T-1 to T-3 kept, and each attribute moved the "
            "120, -80 its definition moved. The definition was edited by the runner, not in the Block Editor")


@closes_what_it_opens
async def ac5_a_locked_insert_and_a_field_are_left_alone(ctx: Context) -> str:
    await lc.fresh(ctx)
    block = "LC-AC5-PUMP"
    await _tagged(ctx, block, [{"tag": "TAG", "default": "P-0", "position": [0, 0], "height": 25}])
    await lc.by_hand_layer(ctx, "LC-AC5-LOCKED")
    plain = await _placed(ctx, block, [1000.0, 0.0], "TAG", "P-1")
    shut = await _placed(ctx, block, [2000.0, 0.0], "TAG", "P-2", layer="LC-AC5-LOCKED")
    field = await _placed(ctx, block, [3000.0, 0.0], "TAG", "P-3")
    await lc.by_hand_attribute(ctx, field, {"TextString": '%<\\AcVar Date \\f "yyyy">%'})
    await lc.by_hand_lock(ctx, "LC-AC5-LOCKED")

    async def tag(handle: str) -> dict[str, Any]:
        return (await _read_attributes(ctx, handle)).get("TAG") or {}

    before = {handle: await tag(handle) for handle in (plain, shut, field)}
    if not before[field].get("field"):
        raise Refused("AutoCAD made no field of the runner's field code in the attribute, so there is no field to keep")
    await _by_hand_definition(ctx, block, move={"TAG": [0.0, 150.0, 0.0]})
    out = await data(ctx, blocks.autocad_sync_attributes(block=block))
    skipped = out.get("skipped") or []
    expect(out.get("touched") == 2 and [row.get("handle") for row in skipped] == [shut] and "locked" in str(skipped[0].get("why")),
           f"touched {out.get('touched')}, skipped {skipped}: not two touched and the locked one skipped for its layer")
    kept = (out.get("synced") or {}).get("kept_as_they_were")
    expect(kept == 1, f"kept_as_they_were is {kept}, not 1 (the field)")
    after = {handle: await tag(handle) for handle in (plain, shut, field)}
    expect(after[plain].get("text") == "P-1" and near_point(after[plain].get("at"), [1000, 150, 0], 1e-3),
           f"the plain one reads {after[plain]}, not P-1 where the definition has it now")
    expect(after[shut] == before[shut], f"the insert on the locked layer went from {before[shut]} to {after[shut]}")
    expect(after[field] == before[field], f"the attribute with the field went from {before[field]} to {after[field]}")
    return ("the insert on a locked layer is in 'skipped' for its layer and unchanged; the plain one moved to where the definition has "
            f"TAG now and kept P-1; the one with a date field still holds it (it shows {after[field]['text']}) and is counted as kept as it was")


# ---------------------------------------------------------------------------
# AC10, AC16 - a date in a sheet, objects copied from another drawing's sheet
# ---------------------------------------------------------------------------

# 21 December 2025, as Excel stores a date: days since 30 December 1899.
_DATE = 46012


def _date_book(path: Path) -> None:
    """A workbook with a real date in B2, as Excel stores one (Heron's own writer only writes text)."""
    with zipfile.ZipFile(io.BytesIO(xlsx.write([("Sheet1", [["TAG", "DATE", "NOTE"], ["P-1", "", "new"]], None)]))) as made:
        parts = {name: made.read(name).decode("utf-8") for name in made.namelist()}
    page, styles = "xl/worksheets/sheet1.xml", "xl/styles.xml"
    parts[page] = re.sub(r'(<c r="A2".*?</c>)(<c r="B2".*?</c>|<c r="B2"[^>]*/>)?', rf'\1<c r="B2" s="3"><v>{_DATE}</v></c>', parts[page])
    parts[styles] = parts[styles].replace('<cellXfs count="3">', '<cellXfs count="4">').replace(
        "</cellXfs>", '<xf numFmtId="14" fontId="0" fillId="0" borderId="0" xfId="0" applyNumberFormat="1"/></cellXfs>')
    path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as out:
        for name, text in parts.items():
            out.writestr(name, text)


async def ac10_a_date_cell_is_left_empty_and_listed(ctx: Context) -> str:
    book = _folder(ctx) / "LC-AC10" / "pumps.xlsx"
    _date_book(book)
    out = await data(ctx, tables.autocad_table_from_excel(path=str(book), position=_at(lc.origin("AC10"), 0, 0), link=False))
    expect(out.get("created") is True and out.get("linked") is False, f"created {out.get('created')}, linked {out.get('linked')}")
    told = out.get("excel_converted") or []
    expect([row.get("cell") for row in told] == ["B2"] and "date" in str(told[0].get("shown_as")),
           f"excel_converted lists {told}, not the one date in B2")
    cells = (await lc.table_facts(ctx, str(out["handle"]), [[1, 0], [1, 1], [1, 2]])).get("cells") or []
    texts = [cell.get("text") for cell in cells]
    expect(texts == ["P-1", "", "new"], f"the table's second row reads {texts}, not P-1, nothing, new")
    return (f"a date in B2 ({_DATE} shown as a date): the table was filled, that cell is empty with P-1 and new beside it, and "
            f"excel_converted lists B2 as '{told[0].get('shown_as')}'. The workbook was written by the runner, not saved by Excel")


@closes_what_it_opens
async def ac16_sheet_objects_land_on_the_other_drawing_s_sheet(ctx: Context) -> str:
    await lc.other_drawing(ctx, "LC-AC16", "pump-room.dwg")
    first = (await lc.tabs(ctx))[0]
    await _to_tab(ctx, first)
    frame, pipe = await drawn(ctx, {"type": "rectangle", "corner1": [20, 20], "corner2": [60, 40], "layer": "M-EQPT"},
                              {"type": "line", "start": [60, 30], "end": [120, 30], "layer": "M-EQPT"}, space="paper")
    await data(ctx, blocks.autocad_make_block(name="LC-AC16-SKID", handles=[frame], base_point=[20, 20], keep_originals=True))
    placed = await data(ctx, draw.autocad_insert_block(block_name="LC-AC16-SKID", position=[20, 20], layer="M-EQPT", space="paper"))
    skid = str(placed["handle"])
    expect(await _read_owner(ctx, skid) == first and await _read_owner(ctx, pipe) == first,
           "the objects to copy are not on pump-room.dwg's sheet")
    await lc.other_drawing(ctx, "LC-AC16", "plan.dwg")
    await sheet(ctx, "LC-AC16", "A3")
    await _to_tab(ctx, "LC-AC16")
    count = await lc.objects(ctx)
    out = await data(ctx, between_drawings.autocad_copy_from_drawing(
        source="pump-room", handles=[skid, pipe], base_point=[0, 0], to_point=[100, 50], space="paper"))
    new = [str(h) for h in out.get("handles") or []]
    expect(out.get("copied") == 2 and len(new) == 2, f"copied {out.get('copied')}, handles {new}")
    owners = [await _read_owner(ctx, handle) for handle in new]
    expect(owners == ["LC-AC16"] * 2, f"they landed on {owners}, not on plan.dwg's sheet LC-AC16")
    expect(await lc.objects(ctx) == count, "something came into plan.dwg's model space as well")
    found = {str(ent.get("type")): ent for ent in [await entity(ctx, handle) for handle in new]}
    block, line = found.get("block") or {}, found.get("line") or {}
    expect(block.get("block_name") == "LC-AC16-SKID" and near_point(block.get("insertion_point"), [120, 70], 1e-6),
           f"the skid came as {block.get('block_name')} at {block.get('insertion_point')}, not at 120,70")
    expect(near_point(line.get("start"), [160, 80], 1e-6) and near_point(line.get("end"), [220, 80], 1e-6),
           f"the pipe runs from {line.get('start')} to {line.get('end')}, not from 160,80 to 220,80")
    expect("M-EQPT" in await lc.names_in(ctx, "Layers"), "the layer M-EQPT did not come along")
    return ("a block and a line from pump-room.dwg's sheet landed on the sheet in front in plan.dwg, 100,50 from where they were, with "
            "their layer; its model space kept its count. Ctrl+Z was not tried here (AC14 has it)")


CHECKS: tuple[Check, ...] = (
    Check("A31", "A", "Reads leave no undo step", a31_reads_leave_no_undo_step),
    Check("AE9", "AE", "The light list is what the drawing holds", ae9_the_light_list_is_what_the_drawing_holds, _ADMIN),
    Check("AE11", "AE", "A light in a block goes off in every insert", ae11_a_light_in_a_block_goes_off_in_every_insert, _ADMIN),
    Check("AE14", "AE", "Exposure and white balance are set", ae14_exposure_and_white_balance_are_set),
    Check("D17", "D", "A locked viewport keeps its scale", d17_a_locked_viewport_keeps_its_scale),
    Check("D19", "D", "A plotted view and a viewport show the same", d19_a_plotted_view_and_a_viewport_show_the_same, _PUBLISH),
    Check("D20", "D", "A sheet plots at full size", d20_a_sheet_plots_at_full_size, _PUBLISH),
    Check("D22", "D", "One refused setting leaves the rest in", d22_one_refused_setting_leaves_the_rest_in),
    Check("J5", "J", "An A3 sheet is made with the PDF plotter", j5_an_a3_sheet_is_made_with_the_pdf_plotter),
    Check("J6", "J", "A turned page setup previews upright", j6_a_turned_page_setup_previews_upright),
    Check("K5", "K", "A web light holds its file", k5_a_web_light_holds_its_file),
    Check("K9", "K", "An image shows on the faces", k9_an_image_shows_on_the_faces),
    Check("M1", "M", "Three circles are selected and zoomed to", m1_three_circles_are_selected_and_zoomed_to),
    Check("M2", "M", "The circles alone, then everything again", m2_the_circles_alone_then_everything_again),
    Check("M8", "M", "Diagnose says HEALTHY while connected", m8_diagnose_says_healthy_while_connected),
    Check("N11", "N", "A line is erased without asking", n11_a_line_is_erased_without_asking, _ERASES),
    Check("Q4", "Q", "A LISP call gives the settings back", q4_a_lisp_call_gives_the_settings_back, _ADMIN),
    Check("AA14", "AA", "A hatch goes behind the lines, in model space and on a sheet",
          aa14_a_hatch_goes_behind_the_lines_in_a_new_drawing, _ADMIN),
    Check("AB4", "AB", "Dimensions break where the pipes cross, and close again", ab4_dimensions_break_where_the_pipes_cross, _ADMIN),
    Check("AB8", "AB", "A layer frozen in one viewport is merged", ab8_a_layer_frozen_in_one_viewport_is_merged, _ERASES | _ADMIN),
    Check("AC3", "AC", "A changed definition reaches four tags", ac3_a_changed_definition_reaches_four_tags, _ERASES),
    Check("AC4", "AC", "Changed copies of a dynamic block are synced", ac4_changed_copies_of_a_dynamic_block_are_synced),
    Check("AC5", "AC", "A locked insert and a field are left alone", ac5_a_locked_insert_and_a_field_are_left_alone),
    Check("AC10", "AC", "A date cell is left empty and listed", ac10_a_date_cell_is_left_empty_and_listed),
    Check("AC16", "AC", "Sheet objects land on the other drawing's sheet", ac16_sheet_objects_land_on_the_other_drawing_s_sheet),
)

# The rows of these groups that only a person can answer have their reason in the older file of each group.
BY_EYE: dict[str, str] = {}
