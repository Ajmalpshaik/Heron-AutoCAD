"""Live rows of the older groups that had no script: previews, publishing, PDF import, attribute sheets, merges (Y to BK).

Run by ``live_check.py``; see ``live_common.py`` for the rules every check keeps.

Every row works in new drawings of the runner's own, closed again without saving, with files only in the runner's
temporary folder. What a row expects is worked out here from what it drew, never taken from what the tool answers.
Rows that ask for a real project drawing get a small one the runner makes, and say so. When a row's own instrument
sees nothing (no reader for a file, a picture that cannot be read) it says "not run", never "failed".
"""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from pathlib import Path
from typing import Any

import live_common as lc
from live_check_compare import build, in_its_own_drawing
from live_check_early import _pdf_sheets
from live_check_judged import _drop_sheets, _folder, _publish, _sheet
from live_check_open_issues import data, do, drawn, picture
from live_common import Check, Context, expect, near

from autocad_mcp.tools import (
    between_drawings,
    blocks,
    draw,
    layers,
    publish,
    sheets,
    solids,
    xrefs,
)
from autocad_mcp.tools import document as documents

Row = Callable[[Context], Awaitable[str]]


# ---------------------------------------------------------------------------
# What no tool reads
# ---------------------------------------------------------------------------


async def model_objects(ctx: Context) -> list[dict[str, Any]]:
    """Every object of model space, read from AutoCAD itself without a selection (that would be an undo step).

    {"type", "layer", "handle", "box": [x1, y1, x2, y2]}, with "ends" for a line and "text" for a text.
    """

    def read(doc: Any) -> list[dict[str, Any]]:
        space, rows = doc.ModelSpace, []
        for i in range(int(space.Count)):
            one = space.Item(i)
            row: dict[str, Any] = {"type": str(one.ObjectName), "layer": str(one.Layer), "handle": str(one.Handle)}
            try:
                low, high = one.GetBoundingBox()
                row["box"] = [float(low[0]), float(low[1]), float(high[0]), float(high[1])]
            except Exception:  # noqa: BLE001 - an empty text has no extents
                row["box"] = None
            if row["type"] == "AcDbLine":
                row["ends"] = [[float(v) for v in one.StartPoint][:2], [float(v) for v in one.EndPoint][:2]]
            if row["type"] in ("AcDbText", "AcDbMText"):
                row["text"] = str(one.TextString)
            rows.append(row)
        return rows

    return await lc._by_hand(ctx, "read what is in model space", read)


async def layer_handle(ctx: Context, layer: str) -> str:
    return await lc._by_hand(ctx, "read a layer's handle", lambda doc: str(doc.Layers.Item(layer).Handle))


def ink_inside(shot: Any, edge: float = 0.03) -> int:
    """How many pixels are drawn inside the outermost thing in a picture: its frame, a strip of its size left out."""
    whole = lc.ink(shot)
    if whole is None:
        return 0
    _, step, rows = lc._png_rows(shot if isinstance(shot, bytes) else shot.data)
    paper = rows[0][:step]
    across, down = (int((high - low) * edge) + 2 for low, high in ((whole.left, whole.right), (whole.top, whole.bottom)))
    return sum(1 for row in rows[whole.top + down:whole.bottom - down + 1] for x in range(whole.left + across, whole.right - across + 1)
               if row[x * step:(x + 1) * step] != paper)


# ---------------------------------------------------------------------------
# BD, AM, AF - previews and what is on screen
# ---------------------------------------------------------------------------


async def _screen(ctx: Context) -> dict[str, Any]:
    """Which way the screen looks: the part of the view a preview has to put back."""
    found = await lc.view(ctx)
    return {name: found.get(name) for name in ("VIEWDIR", "VIEWTWIST", "WORLDUCS")}


@in_its_own_drawing
async def bd3_a_window_in_a_3d_view_is_taken_from_plan(ctx: Context) -> str:
    await lc.fresh(ctx)
    await drawn(ctx, {"type": "rectangle", "corner1": [500, 500], "corner2": [4500, 3500]})
    window = {"area": "window", "corner1": [0, 0], "corner2": [5000, 4000], "detail": 2}
    seen, kept = {}, {}
    for direction in ("sw_iso", "top"):
        await data(ctx, solids.autocad_set_3d_view(direction=direction))
        before = await _screen(ctx)
        shots, info = await picture(ctx, **window)
        after = await _screen(ctx)
        expect(not info.get("warning"), f"in {direction} something was not put back: {info.get('warning')}")
        expect(after == before, f"in {direction} the screen looked {before} and now {after}")
        expect(len(shots) == 5 and len(info.get("detail") or []) == 4,
               f"in {direction} {len(shots)} pictures came, not the window and four close-ups: {info.get('detail_skipped')}")
        expect(bool(info.get("view_note")) == (direction == "sw_iso"), f"in {direction} view_note is {info.get('view_note')!r}")
        seen[direction], kept[direction] = lc.ink(shots[0]), [(p["corner1"], p["corner2"]) for p in info["detail"]]
    expect(kept["sw_iso"] == kept["top"], f"the close-ups cover other corners in the 3D view: {kept}")
    for direction, ink in seen.items():
        expect(ink and near(ink.shape, 4000 / 3000, 0.05),
               f"the 4000 x 3000 rectangle is drawn {ink.shape if ink else 'nowhere'} wide to high in {direction}: not seen from above")
    return ("in sw_iso and in plan: the window and four close-ups of the same corners, the 4000 x 3000 rectangle seen from above in both; "
            "in sw_iso view_note says the picture is taken from plan, and the 3D view was back after it. The row asks for one picture and "
            "detail_skipped in the 3D view: that is how it was before #299")


async def _a1_sheet_in_model(ctx: Context) -> str:
    """A new drawing with an A1 frame (841 x 594) in model space, 2.5 high text and lines in each quarter."""
    name = await lc.fresh(ctx)
    await drawn(ctx, {"type": "rectangle", "corner1": [0, 0], "corner2": [841, 594]}, *(
        part for x, y in ((100, 420), (520, 420), (100, 120), (520, 120)) for part in (
            {"type": "text", "position": [x, y], "text": "PANEL DB-01", "height": 2.5},
            {"type": "line", "start": [x, y - 20], "end": [x + 200, y - 20]},
            {"type": "rectangle", "corner1": [x, y + 20], "corner2": [x + 200, y + 80]})))
    return name


def _a1(box: dict[str, Any]) -> bool:
    return near(box.get("width"), 841, 2) and near(box.get("height"), 594, 2)


@in_its_own_drawing
async def am1_a_whole_sheet_preview_shows_what_is_in_it(ctx: Context) -> str:
    await _a1_sheet_in_model(ctx)
    shots, info = await picture(ctx)
    box, pixels, clear = info.get("plotted") or {}, info.get("pixels"), info.get("smallest_clear_text")
    expect(_a1(box), f"plotted is {box.get('width')} x {box.get('height')}, not the frame's 841 x 594")
    expect(pixels and clear, f"pixels {pixels}, smallest_clear_text {clear}")
    whole = lc.ink(shots[0])
    expect(whole, "the first picture is one colour")
    inside = ink_inside(shots[0])
    expect(inside > whole.width, f"only {inside} pixels are drawn inside the frame: the picture shows the frame and not what is in it")
    cause = "too few pixels for 2.5 mm text (close-ups are AM2, AM7)" if float(clear) > 2.5 else "2.5 mm text should read"
    return (f"plotted {box['width']:g} x {box['height']:g}, pixels {pixels[0]} x {pixels[1]}, smallest_clear_text {clear}, tip: "
            f"{str(info.get('tip') or 'none')[:90]}. The first picture shows the contents ({inside} pixels inside the frame): {cause}. "
            "This was an A1 sheet the runner drew in Model, not the SLD of 2026-10-28")


@in_its_own_drawing
async def am7_a_whole_sheet_gets_its_close_ups_by_itself(ctx: Context) -> str:
    await _a1_sheet_in_model(ctx)
    size = await lc.variable("TEXTSIZE")
    shots, info = await picture(ctx)
    added = str(info.get("detail_added") or "")
    expect(len(shots) == 5, f"{len(shots)} pictures came with no detail asked, not 5; smallest_clear_text {info.get('smallest_clear_text')}")
    expect("sheet" in added.lower() and "TEXTSIZE" in added, f"detail_added does not name the sheet and TEXTSIZE: {added!r}")
    empty = [n for n, shot in enumerate(shots[1:], 1) if not lc.ink(shot)]
    expect(not empty, f"close-up {empty} is one colour, and each quarter has a text and lines")
    alone, one = await picture(ctx, detail=1)
    expect(len(alone) == 1 and one.get("tip") and not one.get("detail_added"),
           f"with detail=1: {len(alone)} picture(s), tip {one.get('tip')!r}, detail_added {one.get('detail_added')!r}")
    await lc.fresh(ctx)
    await drawn(ctx, {"type": "rectangle", "corner1": [0, 0], "corner2": [200, 150]},
                {"type": "text", "position": [20, 20], "text": "DETAIL A", "height": 2.5})
    small, detail = await picture(ctx)
    expect(len(small) == 1 and not detail.get("detail_added"),
           f"a 200 x 150 detail gave {len(small)} pictures, detail_added {detail.get('detail_added')!r}")
    return (f"an A1 sheet with TEXTSIZE {size:g}: 5 pictures and '{added[:60]}...', the close-ups read text down to "
            f"{info.get('detail_smallest_clear_text')}; detail=1: one picture and a tip; a 200 x 150 detail: one picture, nothing added. "
            "The runner's own sheet, not the SLD; whether the 2.5 mm text reads was not looked at")


@in_its_own_drawing
async def af22_a_new_sheet_is_what_a_preview_and_a_pdf_show(ctx: Context) -> str:
    await lc.fresh(ctx)
    for name, paper, corner in (("LC-WIDE", "A3", [300, 80]), ("LC-TALL", "A1", [130, 500])):
        await _sheet(name, paper)
        await data(ctx, draw.autocad_draw_rectangle(corner1=[30, 30], corner2=corner, space="paper"))
    await lc.by_hand_variable(ctx, "CTAB", "LC-WIDE")
    made = await data(ctx, sheets.autocad_create_layout(name="LC-AF22", copy_from="LC-TALL"))
    expect(made.get("created"), f"the sheet was not made: {made}")
    shots, info = await picture(ctx, detail=1)
    pdf = _folder(ctx) / "af22.pdf"
    out = await data(ctx, documents.autocad_export(path=str(pdf), area="layout"))
    expect(info.get("layout") == "LC-AF22" and out.get("layout") == "LC-AF22",
           f"the preview shows {info.get('layout')}, the PDF {out.get('layout')}, not the new sheet LC-AF22")
    ink = lc.ink(shots[0])
    expect(ink and ink.shape < 1, f"the picture is {ink.shape if ink else 'empty'} wide to high: the sheet before it, not the new one")
    pages, sizes = _pdf_sheets(pdf)
    expect(pages == 1, f"the PDF has {pages} pages")
    if sizes:
        expect(max(sizes[0]) > 2000, f"the PDF's page is {sizes[0]} points, not an A1: the A3 sheet before it was plotted")
    notes = [str(i["layout_note"])[:80] for i in (info, out) if i.get("layout_note")]
    return (f"right after the new tab: the preview and the PDF both say LC-AF22, the picture shows its tall frame (the sheet before it had a "
            f"wide one), the PDF's page is {sizes[0] if sizes else 'not readable'} points; layout_note: {notes or 'none'}. The sheet was made "
            "with copy_from, so that it had something on it")


GREEN = 3
BY_LAYER = 256


@in_its_own_drawing
async def af24_a_blocks_parts_keep_their_layer_and_colour(ctx: Context) -> str:
    await lc.fresh(ctx)
    layer, name = "M-COND-DET", "LC-AF24"
    await data(ctx, layers.autocad_create_layer(name=layer, color="green"))
    parts = await drawn(ctx, *({"type": "polyline", "points": [[x, 0], [x + 300, 0], [x + 300, 200]], "layer": layer} for x in (0, 400)))
    made = await data(ctx, blocks.autocad_make_block(name=name, handles=parts, base_point=[0, 0]))
    inside = await lc.block_parts(ctx, name)
    expect(len(inside) == 2, f"the block holds {len(inside)} parts, not 2")
    wrong = [p for p in inside if p.get("Layer") != layer or p.get("Color") != BY_LAYER]
    expect(not wrong, f"not on {layer} by layer: {wrong}")
    colour = await lc.layer_property(ctx, layer, "Color")
    expect(colour == GREEN, f"{layer} is colour {colour}, not green")
    expect(made.get("handle") and await lc.exists(made["handle"]), "no copy of the block was put where the parts were")
    shots, _ = await picture(ctx, area="window", corner1=[-50, -50], corner2=[750, 250], detail=1)
    ink = lc.ink(shots[0])
    expect(ink and near(ink.shape, 700 / 200, 0.1), f"the picture shows {ink.shape if ink else 'nothing'}, not the block's 700 x 200")
    return (f"both parts are on {layer}, colour ByLayer, the layer green; the preview round it shows the block's 700 x 200. The colour of "
            "the thin lines in the preview was not looked at. The parts were read in the block itself, not with autocad_list_entities")


# ---------------------------------------------------------------------------
# BD5 - copying from another open drawing
# ---------------------------------------------------------------------------


@in_its_own_drawing
async def bd5_a_layers_handle_is_not_a_drawn_object(ctx: Context) -> str:
    source = await lc.other_drawing(ctx, "bd5", "pump-room.dwg")
    skid = (await build(ctx, [
        {"kind": "block", "name": "LC-SKID", "parts": [{"kind": "polyline", "points": [(0, 0), (900, 0), (900, 600)], "closed": True}]},
        {"kind": "insert", "block": "LC-SKID", "at": (1000, 1000), "layer": "M-EQPM"}]))[-1]
    layer = await layer_handle(ctx, "M-EQPM")
    await lc.fresh(ctx)
    asked = {"source": source.name, "base_point": [0, 0]}
    raw = await do(ctx, between_drawings.autocad_copy_from_drawing(handles=[layer], **asked))
    said = lc.refusal(raw)
    expect("drawn object" in said and layer in said and "AcDbLayerTableRecord" in said,
           f"the layer's handle {layer} was not refused by name and type: {said[:200]}")
    dry = await data(ctx, between_drawings.autocad_copy_from_drawing(handles=[skid], dry_run=True, **asked))
    want = [{"handle": skid.upper(), "type": "AcDbBlockReference", "layer": "M-EQPM"}]
    expect(dry.get("dry_run") is True and dry.get("source_objects") == want, f"source_objects is {dry.get('source_objects')}, not {want}")
    expect(await lc.objects(ctx) == 0, "something was copied")
    return ("a layer's handle was refused as not a drawn object, by its handle and type AcDbLayerTableRecord; the dry run with the skid "
            "lists it as an AcDbBlockReference on M-EQPM; nothing was copied by either")


# ---------------------------------------------------------------------------
# AF - publishing a folder that has something wrong
# ---------------------------------------------------------------------------


async def _to_publish(ctx: Context, folder: str, name: str, attached: Path | None = None) -> Path:
    """A saved and closed drawing with one sheet S1 (a word on it), and an xref when one is given."""
    (_folder(ctx) / folder).mkdir(parents=True, exist_ok=True)
    opened = await lc.fresh(ctx, f"{folder}/{name}")
    if attached is not None:
        await data(ctx, xrefs.autocad_attach_xref(path=str(attached), insertion=[0, 0]))
    await _sheet("S1")
    await lc.by_hand_text(ctx, name, [50, 50], sheet="S1")
    await lc.by_hand_variable(ctx, "CTAB", "Model")
    await _drop_sheets(ctx, ["Layout1", "Layout2"])
    await _save_and_close(ctx, opened)
    return _folder(ctx) / folder / name


async def _save_and_close(ctx: Context, name: str) -> None:
    await lc.save_active(ctx)
    await lc.settle(ctx, name)
    await lc.close_drawing(ctx, name)


async def _reference(ctx: Context, folder: str, name: str, attached: Path | None = None) -> Path:
    """A drawing to be attached: a line, perhaps an xref of its own; saved and closed."""
    (_folder(ctx) / folder).mkdir(parents=True, exist_ok=True)
    opened = await lc.fresh(ctx, f"{folder}/{name}")
    await drawn(ctx, {"type": "line", "start": [0, 0], "end": [1000, 0]})
    if attached is not None:
        await data(ctx, xrefs.autocad_attach_xref(path=str(attached), insertion=[0, 0]))
    await _save_and_close(ctx, opened)
    return _folder(ctx) / folder / name


async def _not_published(ctx: Context, folder: str, pdf: Path, *words: str) -> str:
    """Publishing the folder is refused with every one of these words, and no PDF is there. What it said."""
    said = lc.refusal(await do(ctx, publish.autocad_publish_pdf(path=str(pdf), folder=str(_folder(ctx) / folder))))
    missing = [w for w in words if w.lower() not in said.lower()]
    expect(not missing, f"the refusal does not say {missing}: {said[-260:]}")
    expect(not pdf.is_file(), "it was refused, and a PDF was written all the same")
    return said


@in_its_own_drawing
async def af13_an_unsaved_drawing_stops_the_folder(ctx: Context) -> str:
    first = await _to_publish(ctx, "af13", "M-1.dwg")
    second = await _to_publish(ctx, "af13", "M-2.dwg")
    await lc.open_drawing(ctx, second)
    await lc.recheck()
    before = [lc.file_stamp(p) for p in (first, second)]
    await drawn(ctx, {"type": "line", "start": [0, 0], "end": [500, 0]})
    said = await _not_published(ctx, "af13", _folder(ctx) / "af13-set.pdf", second.name, "unsaved changes")
    expect(first.name.lower() not in said.lower(), f"it names {first.name} too, which has nothing unsaved")
    expect([lc.file_stamp(p) for p in (first, second)] == before, "a drawing file changed on disk")
    return f"a folder of two, {second.name} open with a line not saved: refused naming it and 'unsaved changes', no PDF, no .dwg changed"


@in_its_own_drawing
async def af14_a_missing_xref_stops_the_folder_until_unloaded(ctx: Context) -> str:
    plan = await _reference(ctx, "af14-refs", "ARCH-PLAN.dwg")
    host = await _to_publish(ctx, "af14", "M-1.dwg", plan)
    away, pdf = plan.with_name("moved away.dwg"), _folder(ctx) / "af14-set.pdf"
    await lc.fresh(ctx)
    plan.rename(away)
    await _not_published(ctx, "af14", pdf, host.name, "ARCH-PLAN", "cannot be found")
    away.rename(plan)  # opened with its xref missing, AutoCAD would ask what to do about it
    await lc.open_drawing(ctx, host)
    await lc.recheck()
    await data(ctx, xrefs.autocad_manage_xref(name="ARCH-PLAN", action="unload"))
    await _save_and_close(ctx, host.name)
    plan.rename(away)
    await lc.fresh(ctx)
    out = await _publish(path=str(pdf), folder=str(host.parent))
    expect(len(out.get("pages") or []) == 1 and _pdf_sheets(pdf)[0] == 1, f"one sheet was to come out: {out.get('pages')}")
    return ("the xref's file renamed: refused naming M-1.dwg and ARCH-PLAN, no PDF. Unloaded in the drawing and saved, its file still "
            "away: published, one page. The drawing was opened to unload it with the file back in its place; the page was not looked at")


@in_its_own_drawing
async def af18_a_missing_nested_xref_is_named(ctx: Context) -> str:
    survey = await _reference(ctx, "af18-refs", "SURVEY.dwg")
    plan = await _reference(ctx, "af18-refs", "ARCH-PLAN.dwg", survey)
    host = await _to_publish(ctx, "af18", "M-1.dwg", plan)
    away, pdf = survey.with_name("moved away.dwg"), _folder(ctx) / "af18-set.pdf"
    await lc.fresh(ctx)
    survey.rename(away)
    await _not_published(ctx, "af18", pdf, host.name, "ARCH-PLAN|SURVEY")
    away.rename(survey)
    out = await _publish(path=str(pdf), folder=str(host.parent))
    expect(len(out.get("pages") or []) == 1 and _pdf_sheets(pdf)[0] == 1, f"one sheet was to come out: {out.get('pages')}")
    return "the nested xref's file renamed: refused naming M-1.dwg and ARCH-PLAN|SURVEY, no PDF; put back, the folder published, one page"


_PUBLISH = frozenset({"publish"})
_ERASES = frozenset({"no_erase_question"})

CHECKS: tuple[Check, ...] = (
    Check("AF13", "AF", "an unsaved drawing stops the folder", af13_an_unsaved_drawing_stops_the_folder, _PUBLISH),
    Check("AF14", "AF", "a missing xref stops the folder until unloaded", af14_a_missing_xref_stops_the_folder_until_unloaded, _PUBLISH),
    Check("AF18", "AF", "a missing nested xref is named", af18_a_missing_nested_xref_is_named, _PUBLISH),
    Check("AF22", "AF", "a new sheet is what is shown", af22_a_new_sheet_is_what_a_preview_and_a_pdf_show, _PUBLISH),
    Check("AF24", "AF", "a block's parts keep layer and colour", af24_a_blocks_parts_keep_their_layer_and_colour, _ERASES),
    Check("AM1", "AM", "a whole sheet preview shows its contents", am1_a_whole_sheet_preview_shows_what_is_in_it),
    Check("AM7", "AM", "a whole sheet gets its close-ups", am7_a_whole_sheet_gets_its_close_ups_by_itself),
    Check("BD3", "BD", "a window in a 3D view is taken from plan", bd3_a_window_in_a_3d_view_is_taken_from_plan),
    Check("BD5", "BD", "a layer's handle is not a drawn object", bd5_a_layers_handle_is_not_a_drawn_object),
)

BY_EYE: dict[str, str] = {}
