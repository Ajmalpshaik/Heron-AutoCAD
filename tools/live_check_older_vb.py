"""Live rows of the older groups that had no script: previews, publishing, PDF import, attribute sheets, merges (Y to BK).

Run by ``live_check.py``; see ``live_common.py`` for the rules every check keeps.

Every row works in new drawings of the runner's own, closed again without saving, with files only in the runner's
temporary folder. What a row expects is worked out here from what it drew, never taken from what the tool answers.
Rows that ask for a real project drawing get a small one the runner makes, and say so. When a row's own instrument
sees nothing (no reader for a file, a picture that cannot be read) it says "not run", never "failed".
"""

from __future__ import annotations

import base64
import html
import re
import shutil
import time
import zipfile
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import live_common as lc
from live_check_blocks import _edit, _read_workbook, _write_workbook
from live_check_compare import (
    MODEL_TOTAL,
    Way,
    _attribute,
    attributes,
    both_ways,
    build,
    by_plugin,
    how,
    in_its_own_drawing,
    one_way,
    over_com,
    same,
    small_plan,
)
from live_check_early import _pdf_sheets
from live_check_erasing import _erased
from live_check_heron import BEFORE_ISSUE, _finding
from live_check_judged import _drop_sheets, _folder, _paper_limits, _publish, _sheet
from live_check_mep3d import _l_outline, _tile_count
from live_check_open_issues import _changed_dynamic_block, data, do, drawn, picture
from live_common import Check, Context, Refused, expect, near

from autocad_mcp.tools import (
    advanced,
    annotation_scales,
    attribute_sheet,
    between_drawings,
    blocks,
    checklist_share,
    checklists,
    companion,
    coordinates,
    draw,
    files,
    layer_states,
    layers,
    pdf_import,
    publish,
    sections,
    sheet_set,
    sheets,
    solids,
    standards,
    superhatch,
    takeoff,
    text_tools,
    views,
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
    await lc.recheck()  # another drawing is in front now, and Heron asks for a new look at it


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


# ---------------------------------------------------------------------------
# Y - the attribute workbook
# ---------------------------------------------------------------------------


async def _exported(ctx: Context) -> Path:
    """The attribute workbook of the drawing in front, written beside it."""
    return Path((await data(ctx, attribute_sheet.autocad_export_attribute_sheet()))["saved"])


async def _cameras(ctx: Context, name: str, values: list[dict[str, str]]) -> list[str]:
    """A saved drawing with a camera block placed once for each set of values. The handles."""
    await lc.fresh(ctx, name)
    tags = list(values[0])
    handles = await build(ctx, [
        {"kind": "block", "name": "LC-CAMERA", "parts": [
            {"kind": "circle", "radius": 100}, *(_attribute(tag, 150 + 100 * n) for n, tag in enumerate(tags))]},
        *({"kind": "insert", "block": "LC-CAMERA", "at": (1000 * n, 0), "values": one} for n, one in enumerate(values))])
    await lc.save_active(ctx)
    return handles[1:]


@in_its_own_drawing
async def y1_the_workbook_is_written_beside_the_drawing(ctx: Context) -> str:
    tags = ["0050", "0051", "0052"]
    handles = await _cameras(ctx, "Y1-cameras.dwg", [{"TAG": tag, "SIZE": "S"} for tag in tags])
    path = await _exported(ctx)
    expect(path.parent == _folder(ctx) and re.fullmatch(r"Y1-cameras - attributes - \d{4}-\d\d-\d\d\.xlsx", path.name),
           f"it was written as {path.name}, not as '<drawing> - attributes - <date>.xlsx' beside the drawing")
    book = _read_workbook(path)
    expect(list(book) == ["Attributes", "As exported", "Read me"], f"its sheets are {list(book)}")
    column = book["Attributes"][0].index("TAG")
    got = {row[0].upper(): row[column] for row in book["Attributes"][1:]}
    expect(got == {h.upper(): tag for h, tag in zip(handles, tags, strict=True)}, f"the tags read {got}")
    expect(all(type(value) is str for value in got.values()), "a tag is stored as a number: Excel would drop its zeros")
    return (f"with Publish on: {path.name} beside the drawing, sheets {', '.join(book)}; 0050, 0051 and 0052 are stored as text. Not tried: "
            "Publish off (the runner never moves a padlock), and opening it in Excel (it was read as Heron reads it)")


# What Excel makes of 1:100 and of 31/12/2026 typed in a cell: a number, shown as a time or a date.
AS_TIME = ("0.111111111111111", 20)
AS_DATE = ("46387", 14)


def typed_in_excel(path: Path, cells: dict[str, tuple[str, int]]) -> None:
    """Turn cells of the first sheet into the numbers Excel saves for a typed time or date: {"D2": (number, number format)}."""
    with zipfile.ZipFile(path) as book:
        parts = {name: book.read(name).decode("utf-8") for name in book.namelist()}
    styles, sheet = parts["xl/styles.xml"], parts["xl/worksheets/sheet1.xml"]
    first = int(re.search(r'<cellXfs count="(\d+)"', styles)[1])
    formats = sorted({number_format for _, number_format in cells.values()})
    more = "".join(f'<xf numFmtId="{f}" fontId="0" fillId="0" borderId="0" xfId="0" applyNumberFormat="1"/>' for f in formats)
    parts["xl/styles.xml"] = styles.replace(f'<cellXfs count="{first}"', f'<cellXfs count="{first + len(formats)}"').replace(
        "</cellXfs>", more + "</cellXfs>")
    for ref, (number, number_format) in cells.items():
        cell = f'<c r="{ref}" s="{first + formats.index(number_format)}"><v>{number}</v></c>'
        sheet, found = re.subn(rf'<c r="{ref}"[^>]*?(?:/>|>.*?</c>)', cell, sheet)
        if found != 1:
            raise Refused(f"the runner could not write cell {ref} as Excel does")
    parts["xl/worksheets/sheet1.xml"] = sheet
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as book:
        for name, text in parts.items():
            book.writestr(name, text)


@in_its_own_drawing
async def y7_what_excel_converted_is_not_written(ctx: Context) -> str:
    start = {"SCALE": "1:50", "DATE": "2026-01-01"}
    scale, date, moved = await _cameras(ctx, "Y7-titles.dwg", [dict(start) for _ in range(3)])
    path = await _exported(ctx)
    book = _read_workbook(path)
    heading, handles = book["Attributes"][0], [row[0].upper() for row in book["Attributes"]]
    book["Attributes"] = _edit(book["Attributes"], {
        (scale, "SCALE"): "typed", (date, "DATE"): "typed", (scale, "DATE"): "2026-12-31",
        (moved, "Block"): "SOME-OTHER-BLOCK", (moved, "SCALE"): "1:20"})
    _write_workbook(path, book)

    def cell(handle: str, column: str) -> str:
        return f"{chr(ord('A') + heading.index(column))}{handles.index(handle.upper()) + 1}"

    typed_in_excel(path, {cell(scale, "SCALE"): AS_TIME, cell(date, "DATE"): AS_DATE})
    dry = await data(ctx, attribute_sheet.autocad_apply_attribute_sheet(path=str(path), dry_run=True))
    made = {(c["handle"].upper(), c["tag"]) for c in dry.get("excel_converted") or []}
    expect(made == {(scale.upper(), "SCALE"), (date.upper(), "DATE")}, f"excel_converted is {dry.get('excel_converted')}")
    expect([c["handle"].upper() for c in dry.get("other_block") or []] == [moved.upper()], f"other_block is {dry.get('other_block')}")
    planned = [(c["handle"].upper(), c["tag"], c["new"]) for c in dry.get("changes") or []]
    expect(planned == [(scale.upper(), "DATE", "2026-12-31")], f"the changes are {planned}, not only the one value typed as text")
    book["Attributes"] = _edit(book["Attributes"], {(scale, "SCALE"): "1:100", (date, "DATE"): ""})
    _write_workbook(path, book)
    done = await data(ctx, attribute_sheet.autocad_apply_attribute_sheet(path=str(path)))
    now = {h: (await attributes(ctx, h))["listed"] for h in (scale, date, moved)}
    read = {h: {tag: one["text"] for tag, one in listed.items()} for h, listed in now.items()}
    want = {scale: {"SCALE": "1:100", "DATE": "2026-12-31"}, date: start, moved: start}
    expect(done.get("changed") == 2 and read == want, f"{done.get('changed')} written; the blocks read {read}, not {want}")
    return ("1:100 stored as a time and a date stored as a day number are in excel_converted, the row naming another block in other_block, "
            "none of the three in changes; with 1:100 as text it is written as 1:100. The cells were written the way Excel saves them, "
            "not typed in Excel")


# ---------------------------------------------------------------------------
# BE, BK, BJ - the same write with the plug-in and over COM
# ---------------------------------------------------------------------------


@dataclass
class Written:
    """One write done twice in the same drawing, each taken back before the next."""

    data: dict[str, Any]
    fast: Way
    presses: int  # Ctrl+Z it took over COM


async def _write_both_ways(ctx: Context, what: str, call: Callable[[], Any], operations: tuple[str, ...],
                           read: Callable[[], Awaitable[Any]], want: Any, apart: tuple[str, ...] = ()) -> Written:
    """The write by the plug-in, looked at, one Ctrl+Z; then over COM, looked at and taken back; the two answers are the same text."""
    start, ways, presses = await read(), [], 0
    for com, words in ((False, "with the plug-in"), (True, "over COM")):
        way = await one_way(ctx, call, com)
        found = lc.parse(way.text)
        if com:
            over_com(way)
        else:
            for operation in operations:
                by_plugin(way, operation)
        now = await read()
        expect(now == want, f"{what} {words}: the drawing has {now}, not {want}")
        presses = 1
        await lc.by_hand_undo(ctx)
        # AutoCAD keeps an empty step for each selection over COM (known limit 26): counted, not a fault.
        while com and await read() != start and presses < 4 + 3 * way.selections:
            await lc.by_hand_undo(ctx)
            presses += 1
        back = await read()
        expect(back == start, f"{what} {words}: after {presses} Ctrl+Z the drawing has {back}, not {start}")
        ways.append((way, found))
    (fast, answer), (slow, _) = ways
    same(fast.text, slow.text, what, apart)
    return Written(answer, fast, presses)


def _back(written: Written) -> str:
    return (f"One Ctrl+Z took all of it back; over COM it took {written.presses}, with the empty steps AutoCAD keeps for its selections. "
            "Both on the same drawing, one after the other")


TITLES = (-4, -2)  # the two title blocks, in the handles of the small plan
VALVES = (9, 10)  # its first two valves


def _cells(ctx: Context, handles: list[str]) -> Callable[[], Awaitable[dict[str, dict[str, str]]]]:
    async def read() -> dict[str, dict[str, str]]:
        found = {}
        for handle in handles:
            found[handle] = {tag: one["text"] for tag, one in (await attributes(ctx, handle))["listed"].items()}
        return found

    return read


@in_its_own_drawing
async def be4_a_revision_is_read_and_written_the_same(ctx: Context) -> str:
    handles = await small_plan(ctx)
    first, second = (handles[n] for n in TITLES)
    read = _cells(ctx, [first, second])
    start = await read()

    def call(dry_run: bool = False) -> Any:
        return text_tools.autocad_set_attributes(values={"REV": "B"}, block_name="LC-Title", dry_run=dry_run)

    dry = await both_ways(ctx, "the dry run", lambda: call(True), "block_attributes")
    planned = {(c["handle"].upper(), c["tag"], c["old"], c["new"]) for c in dry.data.get("changes") or []}
    expect(dry.data.get("changed") == 0 and planned == {(h.upper(), "REV", "A", "B") for h in (first, second)},
           f"the dry run says changed {dry.data.get('changed')}, changes {sorted(planned)}")
    expect(await read() == start, "the dry run changed the drawing")
    want = {first: {"SHEET_NO": "M-101", "REV": "B"}, second: {"SHEET_NO": "M-102", "REV": "B"}}
    done = await _write_both_ways(ctx, "the write", call, ("block_attributes",), read, want)
    expect(done.data.get("changed") == 2, f"it says {done.data.get('changed')} changed")
    return (f"the dry run lists REV A to B on both sheets and changed nothing, the same text both ways; the write put B on both sheets, the "
            f"same text both ways. {_back(done)}. {how('block_attributes')}")


@in_its_own_drawing
async def bk1_a_revision_is_written_by_the_plugin(ctx: Context) -> str:
    handles = await small_plan(ctx)
    first, second = (handles[n] for n in TITLES)
    want = {first: {"SHEET_NO": "M-101", "REV": "B"}, second: {"SHEET_NO": "M-102", "REV": "B"}}
    done = await _write_both_ways(
        ctx, "the write", lambda: text_tools.autocad_set_attributes(values={"REV": "B"}, block_name="LC-Title"),
        ("block_attributes", "write_attributes"), _cells(ctx, [first, second]), want)
    expect(done.data.get("changed") == 2, f"it says {done.data.get('changed')} changed")
    return f"REV is B on both sheets, the same text both ways. {_back(done)}. {how('block_attributes', 'write_attributes')}"


async def _edited_sheet_both_ways(ctx: Context, name: str, edited: Callable[[list[str]], dict[tuple[str, str], str]],
                                  looked_at: tuple[int, ...], operations: tuple[str, ...], dry_run: bool = False) -> Written:
    """The small plan's workbook with cells changed, applied both ways: only those cells, a blank one left as it was."""
    handles = await small_plan(ctx, name)
    await lc.save_active(ctx)
    path = await _exported(ctx)
    changes = edited(handles)
    book = _read_workbook(path)
    book["Attributes"] = _edit(book["Attributes"], changes)
    _write_workbook(path, book)
    read = _cells(ctx, [handles[n] for n in looked_at])
    want = await read()
    expect(any(not value for value in changes.values()) and set(h for h, _ in changes) <= set(want), "the check blanks no cell it looks at")
    for (handle, tag), value in changes.items():
        if value:
            want[handle][tag] = value
    count = sum(bool(value) for value in changes.values())
    if dry_run:
        start = await read()
        dry = await both_ways(ctx, "the dry run", lambda: attribute_sheet.autocad_apply_attribute_sheet(path=str(path), dry_run=True),
                              "block_attributes")
        expect(dry.data.get("would_change") == count and dry.data.get("changed") == 0, f"the dry run would change {dry.data.get('would_change')}")
        expect(await read() == start, "the dry run changed the drawing")
    done = await _write_both_ways(ctx, "applying the sheet", lambda: attribute_sheet.autocad_apply_attribute_sheet(path=str(path)),
                                  operations, read, want)
    expect(done.data.get("changed") == count and not done.data.get("failed"), f"changed {done.data.get('changed')}, failed {done.data.get('failed')}")
    return done


ALL_CELLS = (*VALVES, *TITLES)


@in_its_own_drawing
async def be5_an_edited_sheet_is_applied_the_same(ctx: Context) -> str:
    def edited(handles: list[str]) -> dict[tuple[str, str], str]:
        one, two = (handles[n] for n in VALVES)
        return {(one, "TAG"): "V-9", (two, "SIZE"): "DN65", (one, "SIZE"): ""}

    done = await _edited_sheet_both_ways(ctx, "BE5-plan.dwg", edited, ALL_CELLS, ("block_attributes",), dry_run=True)
    return ("two valves' cells edited and one emptied: the dry run would change 2 and changed nothing, the apply wrote those 2 and no other "
            f"cell, the same text both ways. {_back(done)}. {how('block_attributes')}. The sheet was edited with Heron's writer, not Excel")


@in_its_own_drawing
async def bk3_an_edited_sheet_is_written_by_the_plugin(ctx: Context) -> str:
    def edited(handles: list[str]) -> dict[tuple[str, str], str]:
        one, two = (handles[n] for n in TITLES)
        return {(one, "REV"): "B", (two, "REV"): "C", (two, "SHEET_NO"): ""}

    done = await _edited_sheet_both_ways(ctx, "BK3-plan.dwg", edited, ALL_CELLS, ("block_attributes", "write_attributes"))
    return ("two REV cells edited and one SHEET_NO emptied: only the two are written, the emptied one is as it was, the same text both "
            f"ways. {_back(done)}. {how('block_attributes', 'write_attributes')}. The sheet was edited with Heron's writer, not Excel")


async def on_layers(ctx: Context) -> dict[str, Any]:
    """What is on each layer, in the whole drawing (spaces, blocks, attributes), the layers there are, the locked ones, the current one."""

    def read(doc: Any) -> dict[str, Any]:
        used: dict[str, int] = {}
        for i in range(int(doc.Blocks.Count)):
            block = doc.Blocks.Item(i)
            for j in range(int(block.Count)):
                one = block.Item(j)
                for part in (one, *(one.GetAttributes() if str(one.ObjectName) == "AcDbBlockReference" else ())):
                    if str(part.Layer).startswith("LC-"):
                        used[str(part.Layer)] = used.get(str(part.Layer), 0) + 1
        there = [doc.Layers.Item(i) for i in range(int(doc.Layers.Count))]
        return {"objects": used, "layers": sorted(str(la.Name) for la in there if str(la.Name).startswith("LC-")),
                "locked": sorted(str(la.Name) for la in there if bool(la.Lock)), "current": str(doc.ActiveLayer.Name)}

    return await lc._by_hand(ctx, "read what is on each layer", read)


OLD_LAYERS = {"objects": {"LC-OLD-A": 4, "LC-OLD-B": 4, "LC-NEW": 3}, "layers": ["LC-NEW", "LC-OLD-A", "LC-OLD-B"],
              "locked": ["LC-OLD-A"], "current": "LC-OLD-B"}
MERGED = {"objects": {"LC-NEW": 11}, "layers": ["LC-NEW"], "locked": [], "current": "LC-NEW"}


async def _two_old_layers(ctx: Context) -> None:
    """8 objects on two old layers, in model space, on a sheet, in a block and as attributes; one locked, the other current."""
    a, b, new = {"layer": "LC-OLD-A"}, {"layer": "LC-OLD-B"}, {"layer": "LC-NEW"}
    await lc.fresh(ctx)
    await build(ctx, [
        {"kind": "block", "name": "LC-Old", "parts": [{"kind": "line", "to": (100, 0), **a}, _attribute("TAG", 100, text="T", **b)]},
        {"kind": "line", "to": (1000, 0), **a}, {"kind": "line", "at": (0, 100), "to": (1000, 100), **a},
        {"kind": "circle", "at": (0, 1000), "radius": 100, **b}, {"kind": "line", "to": (100, 0), "sheet": 1, **a},
        {"kind": "line", "at": (0, 200), "to": (1000, 200), **new},
        {"kind": "insert", "block": "LC-Old", **new}, {"kind": "insert", "block": "LC-Old", "at": (500, 0), **new}])
    await lc.by_hand_current_layer(ctx, "LC-OLD-B")
    await lc.by_hand_lock(ctx, "LC-OLD-A")
    found = await on_layers(ctx)
    if found != OLD_LAYERS:
        raise Refused(f"the runner's own drawing is not as it was meant: {found}")


def _merge() -> Any:
    return layer_states.autocad_merge_layers(layers=["LC-OLD-A", "LC-OLD-B"], into="LC-NEW", confirm=True)


@in_its_own_drawing
async def bj2_a_merge_is_the_same_both_ways(ctx: Context) -> str:
    await _two_old_layers(ctx)
    done = await _write_both_ways(ctx, "the merge", _merge, ("layer_objects", "merge_layers"), lambda: on_layers(ctx), MERGED)
    expect(done.data.get("moved") == 8 and sorted(done.data.get("removed") or []) == ["LC-OLD-A", "LC-OLD-B"] and not done.data.get("kept"),
           f"it says moved {done.data.get('moved')}, removed {done.data.get('removed')}, kept {done.data.get('kept')}")
    return ("8 objects on two old layers (one locked, one current; in model space, on a sheet, in a block, attributes): all on the new "
            f"layer, the old layers gone, the new one current, the same text both ways. {_back(done)}. {how('layer_objects', 'merge_layers')}. "
            "Not tried: Ask to Keep on, with its question, its count and Discard")


@in_its_own_drawing
async def bj3_one_undo_brings_the_old_layers_back(ctx: Context) -> str:
    await _two_old_layers(ctx)
    way = await one_way(ctx, _merge, com=False)
    by_plugin(way, "merge_layers")
    done, now = lc.parse(way.text), await on_layers(ctx)
    expect(done.get("moved") == 8 and now == MERGED, f"the merge says moved {done.get('moved')}; the drawing has {now}")
    await lc.by_hand_undo(ctx)
    back = await on_layers(ctx)
    expect(back == OLD_LAYERS, f"after one Ctrl+Z: {back}, not {OLD_LAYERS}")
    return ("merged by the plug-in, then one Ctrl+Z: every object is on its old layer again (4 on each, block parts and attributes too), "
            "both old layers are back, LC-OLD-A locked, LC-OLD-B current")


# ---------------------------------------------------------------------------
# AO - a PDF page as lines
# ---------------------------------------------------------------------------

LINE_LONG, LINE_UP, LINE_AT = 200.0, 60.0, 50.0  # on page 2, in millimetres: along, upright, from the sheet's 0,0
PDF_SETTINGS = ("PDFIMPORTFILTER", "PDFIMPORTMODE", "FILEDIA", "OSMODE", "AUNITS", "ANGBASE", "ANGDIR")
DXF_NAMES = {"AcDbLine": "LINE", "AcDbPolyline": "LWPOLYLINE", "AcDb2dPolyline": "POLYLINE", "AcDbText": "TEXT", "AcDbMText": "MTEXT",
             "AcDbHatch": "HATCH", "AcDbCircle": "CIRCLE", "AcDbArc": "ARC", "AcDbEllipse": "ELLIPSE", "AcDbSpline": "SPLINE",
             "AcDbSolid": "SOLID", "AcDbTrace": "SOLID", "AcDbBlockReference": "INSERT"}
WORDS = ("AcDbText", "AcDbMText")


async def two_pages(ctx: Context) -> tuple[Path, list[float]]:
    """A two-page PDF Heron published from the runner's own A3 sheets, made once a run, and page 2's margin [x, y] in millimetres.

    Page 2: a line 200 long along the sheet from 50,50, one 60 long upright from 300,50, a filled 80 x 40 and PAGE TWO in Arial.
    """
    kept = ctx.store.get("older_vb two pages")
    if kept and kept[0].is_file():
        return kept
    name = await lc.fresh(ctx, "LC-PDF-source.dwg")
    for sheet in ("S1", "S2"):
        await _sheet(sheet)
    await lc.by_hand_variable(ctx, "CTAB", "Model")
    await _drop_sheets(ctx, ["Layout1", "Layout2"])
    fill = [(50, 100), (130, 100), (130, 140), (50, 140)]
    await build(ctx, [
        {"kind": "line", "at": (50, 50), "to": (170, 50), "sheet": 1}, {"kind": "text", "text": "PAGE ONE", "at": (50, 180), "sheet": 1},
        {"kind": "line", "at": (LINE_AT, LINE_AT), "to": (LINE_AT + LINE_LONG, LINE_AT), "sheet": 2},
        {"kind": "line", "at": (300, LINE_AT), "to": (300, LINE_AT + LINE_UP), "sheet": 2},
        {"kind": "hatch", "points": fill, "edge_on": "LC-EDGE", "sheet": 2},
        {"kind": "text", "text": "PAGE TWO", "at": (50, 180), "sheet": 2}])
    margin = (await _paper_limits(ctx, "S2"))["low"]
    await _save_and_close(ctx, name)
    path = _folder(ctx) / "two pages.pdf"
    await _publish(path=str(path), drawings=[str(_folder(ctx) / name)])
    ctx.store["older_vb two pages"] = (path, margin)
    return path, margin


async def _import(ctx: Context, path: Path, **asked: Any) -> dict[str, Any]:
    return await data(ctx, pdf_import.autocad_import_pdf(path=str(path), **asked))


def _long_line(found: list[dict[str, Any]]) -> list[float]:
    """The box of the longest thing in the page that lies flat along X: page 2's 200 line."""
    flat = [o["box"] for o in found if o["box"] and o["type"] in ("AcDbLine", "AcDbPolyline")
            and o["box"][2] - o["box"][0] > 50 * (o["box"][3] - o["box"][1])]
    expect(flat, "no line of the page lies along world X")
    return max(flat, key=lambda b: b[2] - b[0])


def _page_two(found: list[dict[str, Any]], at: tuple[float, float], margin: list[float]) -> float:
    """Page 2 is there with its lower-left corner on that point. How many drawing units its one millimetre has become."""
    line = _long_line(found)
    unit = (line[2] - line[0]) / LINE_LONG
    expect(unit > 0, "the 200 line has no length")
    want = [at[i] + (LINE_AT + margin[i]) * unit for i in (0, 1)]
    expect(near(line[0], want[0], unit) and near(line[1], want[1], unit),
           f"the 200 line starts at {line[0]:.1f},{line[1]:.1f}, not {want[0]:.1f},{want[1]:.1f}: the page's corner is not at {at[0]:g},{at[1]:g}")
    upright = [o["box"] for o in found if o["box"] and near(o["box"][3] - o["box"][1], LINE_UP * unit, unit)
               and o["box"][2] - o["box"][0] < unit]
    expect(any(near(b[0] - line[0], 250 * unit, unit) for b in upright), "the 60 line is not upright, 250 to the right of the long one's start")
    return unit


def _said(found: list[dict[str, Any]]) -> str:
    return " ".join(re.sub(r"\\[A-Za-z][^;]*;|[{}]", "", o["text"]) for o in found if o.get("text"))


@in_its_own_drawing
async def ao2_page_two_comes_in_where_asked(ctx: Context) -> str:
    path, margin = await two_pages(ctx)
    await lc.fresh(ctx)
    settings = {name: await lc.variable(name) for name in PDF_SETTINGS}
    out = await _import(ctx, path, page=2, insertion=[1000, 1000], scale=1, layer="M-PDF")
    now = {name: await lc.variable(name) for name in PDF_SETTINGS}
    expect(now == settings, f"not put back: {[f'{n} {settings[n]} is {now[n]}' for n in PDF_SETTINGS if now[n] != settings[n]]}")
    expect(int(await lc.variable("CMDACTIVE")) == 0, "a command is still open")
    found = await model_objects(ctx)
    expect(found and out.get("imported") == len(found), f"it says {out.get('imported')} came in, and model space holds {len(found)}")
    types: dict[str, int] = {}
    for one in found:
        name = DXF_NAMES.get(one["type"], one["type"])
        types[name] = types.get(name, 0) + 1
    expect(out.get("by_type") == types, f"by_type is {out.get('by_type')}, and the drawing has {types}")
    expect({o["layer"] for o in found} == {"M-PDF"}, f"what came in is on {sorted({o['layer'] for o in found})}, not only M-PDF")
    unit = _page_two(found, (1000, 1000), margin)
    boxes = [o["box"] for o in found if o["box"]]
    whole = [min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes), max(b[3] for b in boxes)]
    box = [*(out.get("box") or {}).get("min", ()), *(out.get("box") or {}).get("max", ())]
    expect(len(box) == 4 and all(near(g, w, 0.01) for g, w in zip(box, whole, strict=True)), f"box is {box}, and what came in fills {whole}")
    expect(any(o["type"] == "AcDbHatch" for o in found), "the filled rectangle did not come in as a hatch")
    expect("TWO" in _said(found) and "ONE" not in _said(found), f"the words are {_said(found)!r}, not page 2's PAGE TWO as text")
    await lc.by_hand_undo(ctx)
    left, there = await model_objects(ctx), "M-PDF" in await lc.names_in(ctx, "Layers")
    expect(not left and not there, f"after one Ctrl+Z {len(left)} objects are left, and M-PDF is {'still there' if there else 'gone'}")
    return (f"page 2 at 1000,1000 on M-PDF, {len(found)} objects ({', '.join(f'{n} {k}' for k, n in types.items())}), as imported, by_type and "
            f"box say; one millimetre of the sheet became {unit:.4g} units; {len(PDF_SETTINGS)} settings as before, no command open; one Ctrl+Z "
            "took all of it, M-PDF too. A PDF Heron published from two A3 sheets of the runner's")


@in_its_own_drawing
async def ao3_only_lines_or_only_text(ctx: Context) -> str:
    path, _ = await two_pages(ctx)
    await lc.fresh(ctx)
    for what in ("lines", "text"):
        await _import(ctx, path, page=2, what=[what], layer=f"M-{what.upper()}")
    found = await model_objects(ctx)
    lines, text = ({o["type"] for o in found if o["layer"] == f"M-{what}"} for what in ("LINES", "TEXT"))
    expect(lines and not lines & {*WORDS, "AcDbHatch"}, f"what=['lines'] brought in {sorted(lines) or 'nothing'}")
    expect(text and text <= set(WORDS), f"what=['text'] brought in {sorted(text) or 'nothing'}")
    return f"what=['lines']: {', '.join(sorted(lines))}, no text and no hatch; what=['text']: only {', '.join(sorted(text))}"


def tiny_pdf(path: Path, pages: int, scan: bool = False) -> None:
    """A small whole PDF of A4 pages: a line on each, or with ``scan`` only a grey picture, as a scanner makes one."""
    parts = [b"<< /Type /Catalog /Pages 2 0 R >>",
             f"<< /Type /Pages /Kids [{' '.join(f'{3 + 2 * n} 0 R' for n in range(pages))}] /Count {pages} >>".encode()]
    drawn_on = b"q 400 0 0 600 90 120 cm /Im0 Do Q" if scan else b"1 w 100 100 m 400 100 l S"
    picture = 3 + 2 * pages
    uses = f"<< /XObject << /Im0 {picture} 0 R >> >>" if scan else "<< >>"
    for n in range(pages):
        parts.append(f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Resources {uses} /Contents {4 + 2 * n} 0 R >>".encode())
        parts.append(b"<< /Length %d >>\nstream\n%s\nendstream" % (len(drawn_on), drawn_on))
    if scan:
        grey = bytes(90 + 20 * ((x // 4 + y // 4) % 2) for y in range(24) for x in range(16))
        parts.append(b"<< /Type /XObject /Subtype /Image /Width 16 /Height 24 /ColorSpace /DeviceGray /BitsPerComponent 8 /Length %d >>\n"
                     b"stream\n%s\nendstream" % (len(grey), grey))
    out, places = b"%PDF-1.4\n", []
    for number, part in enumerate(parts, 1):
        places.append(len(out))
        out += b"%d 0 obj\n%s\nendobj\n" % (number, part)
    table = len(out)
    out += b"xref\n0 %d\n0000000000 65535 f \n" % (len(parts) + 1) + b"".join(b"%010d 00000 n \n" % at for at in places)
    out += b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(parts) + 1, table)
    path.write_bytes(out)


@in_its_own_drawing
async def ao4_a_page_past_the_last_is_refused(ctx: Context) -> str:
    await lc.fresh(ctx)
    path = _folder(ctx) / "ao4.pdf"
    tiny_pdf(path, 2)
    layers_before = await lc.names_in(ctx, "Layers")
    said = lc.refusal(await do(ctx, pdf_import.autocad_import_pdf(path=str(path), page=3, layer="M-PDF")))
    expect("has 2 pages" in said and "Nothing was sent" in said, f"the refusal says {said[:200]}")
    expect(await lc.objects(ctx) == 0 and await lc.names_in(ctx, "Layers") == layers_before, "something came in all the same")
    return "page 3 of a two-page PDF: refused with 'has 2 pages' and 'Nothing was sent'; no object, no new layer. The PDF was written by the runner"


@in_its_own_drawing
async def ao5_import_as_block_stays_the_modellers_choice(ctx: Context) -> str:
    path, margin = await two_pages(ctx)
    await lc.fresh(ctx)
    before = int(await lc.variable("PDFIMPORTMODE"))
    try:
        await lc.by_hand_variable(ctx, "PDFIMPORTMODE", before | 1)
        out = await _import(ctx, path, page=2, insertion=[1000, 1000], layer="M-PDF")
        after = int(await lc.variable("PDFIMPORTMODE"))
        found = await model_objects(ctx)
    finally:
        await lc.by_hand_variable(ctx, "PDFIMPORTMODE", before)
    expect(after == before | 1, f"PDFIMPORTMODE was {before | 1} and is {after}: his choice was not put back")
    expect(len(found) > 1 and not any(o["type"] == "AcDbBlockReference" for o in found),
           f"the page came in as {len(found)} object(s), {sorted({o['type'] for o in found})}: not loose")
    _page_two(found, (1000, 1000), margin)
    expect(out.get("release") == 2027, f"release is {out.get('release')}")
    return (f"with Import as block on (PDFIMPORTMODE {before | 1}): {len(found)} loose objects, no block, release 2027, PDFIMPORTMODE still "
            f"{before | 1} after it (then put back to {before}). The setting was typed, not ticked in the dialog")


@in_its_own_drawing
async def ao6_a_scan_brings_nothing_in(ctx: Context) -> str:
    await lc.fresh(ctx)
    path = _folder(ctx) / "ao6 scan.pdf"
    tiny_pdf(path, 1, scan=True)
    out = await _import(ctx, path, layer="M-PDF")
    found = await model_objects(ctx)
    expect(out.get("imported") == 0 and not found, f"it says {out.get('imported')} came in, and model space holds {len(found)}")
    expect("most likely a scan" in str(out.get("note")), f"the note does not say it is a scan: {str(out.get('note'))[:160]}")
    expect(int(await lc.variable("CMDACTIVE")) == 0, "a command is still open")
    return "a PDF with only a picture on its page (written by the runner, as a scanner makes one): nothing came in, 'most likely a scan', no command open"


@in_its_own_drawing
async def ao7_a_turned_ucs_does_not_turn_the_page(ctx: Context) -> str:
    path, margin = await two_pages(ctx)
    await lc.fresh(ctx)
    await data(ctx, coordinates.autocad_set_ucs(mode="origin", origin=[700, 300], rotation=30))
    await _import(ctx, path, page=2, insertion=[0, 5000], rotation=0)
    unit = _page_two(await model_objects(ctx), (0, 5000), margin)
    return (f"with the UCS moved to 700,300 and turned 30: the page's corner is at world 0,5000 and its 200 line runs along world X "
            f"({LINE_LONG * unit:.4g} units long), its 60 line upright")


@in_its_own_drawing
async def ao8_spaces_and_accents_in_the_path(ctx: Context) -> str:
    path, margin = await two_pages(ctx)
    folder = _folder(ctx) / "Données du vendeur 01"
    folder.mkdir(exist_ok=True)
    copy = folder / "AHU 01 مخطط é.pdf"
    shutil.copyfile(path, copy)
    await lc.fresh(ctx)
    out = await _import(ctx, copy, page=2)
    found = await model_objects(ctx)
    expect(found and out.get("imported") == len(found), f"it says {out.get('imported')} came in, and model space holds {len(found)}")
    _page_two(found, (0, 0), margin)
    return f"a PDF in a folder and with a name that have spaces, accented and Arabic letters: page 2 came in whole, {len(found)} objects"


@in_its_own_drawing
async def ao9_the_scale_that_makes_a_page_true(ctx: Context) -> str:
    true = 50000.0
    name = await lc.fresh(ctx, "LC-PDF-1to100.dwg")
    await drawn(ctx, {"type": "line", "start": [0, 0], "end": [true, 0]}, {"type": "line", "start": [0, 0], "end": [0, 20000]})
    await _sheet("PLAN", "A1")
    await data(ctx, sheets.autocad_add_viewport(layout="PLAN", scale="1:100", centre=[true / 2, 10000], paper_centre=[420, 300],
                                                paper_width=700, paper_height=400))
    await lc.by_hand_variable(ctx, "CTAB", "Model")
    await _drop_sheets(ctx, ["Layout1", "Layout2"])
    await _save_and_close(ctx, name)
    pdf = _folder(ctx) / "ao9 1to100.pdf"
    await _publish(path=str(pdf), drawings=[str(_folder(ctx) / name)])
    lengths = []
    scale = 1.0
    for _ in range(2):
        await lc.fresh(ctx)
        await _import(ctx, pdf, scale=scale)
        found = [o for o in await model_objects(ctx) if o["box"]]
        along = _dimension_line(found)
        lengths.append(along)
        scale = scale * true / along if len(lengths) == 1 else scale
    expect(near(lengths[1], true, true * 0.002), f"with scale {scale:.6g} the 50000 line measures {lengths[1]:.1f}")
    return (f"a 1:100 A1 PDF: at scale=1 the 50000 line comes in {lengths[0]:.6g} long, so the scale that is right here is {scale:.6g} "
            f"(one millimetre of paper comes in as {lengths[0] / 500:.4g} units); imported again with it the line is {lengths[1]:.1f}. "
            "Measured on the object itself, not with autocad_measure")


def _dimension_line(found: list[dict[str, Any]]) -> float:
    """AO9's 50000 line: it starts where the upright 20000 one does, so the viewport's border is not taken for it."""
    flat = [o["box"] for o in found if o["box"][2] - o["box"][0] > 50 * (o["box"][3] - o["box"][1])]
    upright = [o["box"] for o in found if o["box"][3] - o["box"][1] > 50 * (o["box"][2] - o["box"][0])]
    for one in flat:
        long = one[2] - one[0]
        if any(near(u[0], one[0], long * 0.002) and near(u[3] - u[1], long * 0.4, long * 0.002) for u in upright):
            return long
    corner = [o["box"] for o in found if o["type"] == "AcDbPolyline" and near((o["box"][3] - o["box"][1]) / max(o["box"][2] - o["box"][0], 1e-9), 0.4, 0.002)]
    expect(corner, "the 50000 line and the 20000 line from its start are not in the page")
    return corner[0][2] - corner[0][0]


# ---------------------------------------------------------------------------
# AF - scales, a sheet set, tabs, inch paper
# ---------------------------------------------------------------------------


def bands(shot: Any) -> list[tuple[int, int]]:
    """The groups of rows of a picture that have something in them, from the top: [(first row, last row)]."""
    _, step, rows = lc._png_rows(shot if isinstance(shot, bytes) else shot.data)
    empty, found = rows[0][:step] * (len(rows[0]) // step), []
    for y, row in enumerate(rows):
        if row == empty:
            continue
        if found and found[-1][1] == y - 1:
            found[-1] = (found[-1][0], y)
        else:
            found.append((y, y))
    return found


@in_its_own_drawing
async def af8_a_new_scale_goes_on_the_list(ctx: Context) -> str:
    async def ratios() -> list[float]:
        listed = (await data(ctx, annotation_scales.autocad_list_annotation_scales())).get("scales") or []
        return [round(float(one["drawing"]) / float(one["paper"]), 6) for one in listed if one.get("paper")]

    await lc.fresh(ctx)
    if 75.0 in await ratios():
        raise Refused("not run: AutoCAD's template has 1:75 on its scale list already, so nothing would be added")
    text = (await data(ctx, draw.autocad_add_text(text="HHHH", position=[0, 0], height=2.5, annotative=True)))["handle"]
    await _sheet("LC-AF8")
    port = await data(ctx, sheets.autocad_add_viewport(layout="LC-AF8", scale="1:75", centre=[0, 0], paper_centre=[150, 150],
                                                       paper_width=100, paper_height=60))
    expect(port.get("annotation_scale_added") is True, f"annotation_scale_added is {port.get('annotation_scale_added')}")
    expect(75.0 in await ratios(), "1:75 is not on the drawing's scale list")
    await data(ctx, annotation_scales.autocad_annotation_scales(handles=[text], add=["1:75"]))
    for y in (148, 156):  # on the paper, 8 apart, below and above the text at 150,150
        await data(ctx, draw.autocad_draw_line(start=[148, y], end=[168, y], space="paper"))
    shots, _ = await picture(ctx, area="window", corner1=[146, 146], corner2=[170, 158], detail=1, layout="LC-AF8")
    found = bands(shots[0])
    expect(len(found) == 3, f"the picture has {len(found)} bands, not the text between its two lines: is the text not shown at 1:75?")
    top, words, low = found
    high = 8 * (words[1] - words[0] + 1) / ((low[0] + low[1]) / 2 - (top[0] + top[1]) / 2)
    expect(near(high, 2.5, 0.25), f"the text stands {high:.2f} mm high on the paper, not 2.5")
    return (f"annotation_scale_added is true and 1:75 is on the scale list; an annotative 2.5 text given 1:75 as well stands {high:.2f} mm "
            "high on the paper, measured in a preview between two lines 8 mm apart. SCALELISTEDIT was not opened")


@in_its_own_drawing
async def af9_a_sheet_set_is_one_undo_step(ctx: Context) -> str:
    await lc.fresh(ctx)
    await build(ctx, [
        {"kind": "block", "name": "LC-TTLB", "parts": [
            {"kind": "polyline", "points": [(-180, 0), (0, 0), (0, 574), (-180, 574)], "closed": True},
            *({**_attribute(tag, 0), "at": (-170, 20 + 100 * n)} for n, tag in enumerate(("DWG_NO", "TITLE", "SCALE", "PROJECT")))]}])
    await drawn(ctx, {"type": "rectangle", "corner1": [0, 0], "corner2": [30000, 20000]})
    await data(ctx, views.autocad_save_view(name="LC-GROUND", corner1=[0, 0], corner2=[30000, 20000]))
    before = await lc.tabs(ctx)
    out = await data(ctx, sheet_set.autocad_sheet_set(
        sheets=[{"number": "M-101", "title": "GROUND", "view": "LC-GROUND", "scale": "1:100"},
                {"number": "M-102", "title": "DETAIL", "view": "LC-GROUND"}, {"number": "M-000", "title": "COVER"}],
        paper_size="A1", title_block="LC-TTLB", title_block_width=180, attributes={"PROJECT": "AF"}))
    expect(out.get("complete") is True and out.get("count") == 3, f"complete {out.get('complete')}, count {out.get('count')}: {out.get('stopped')}")
    now = await lc.tabs(ctx)
    expect([t for t in now if t not in before] == ["M-101", "M-102", "M-000"], f"the tabs are {now}")
    # 30000 x 20000 in the A1 frame less the 180 strip, 631 x 574: 1:50 needs 600 x 400, 1:25 would need 1200.
    rows, want = out["sheets"], [("M-101", "GROUND", "1:100", 0.01), ("M-102", "DETAIL", "1:50", 0.02), ("M-000", "COVER", None, None)]
    for row, (number, title, scale, zoom) in zip(rows, want, strict=True):
        texts = {tag: one["text"] for tag, one in (await attributes(ctx, row["title_block"]))["listed"].items()}
        got = (texts.get("DWG_NO"), texts.get("TITLE"), texts.get("PROJECT"))
        expect(got == (number, title, "AF"), f"the title block of {number} reads {texts}")
        if scale is None:
            expect(not row.get("viewport"), f"the cover sheet has a viewport: {row.get('viewport')}")
            continue
        expect(texts.get("SCALE") == scale == row.get("scale"), f"{number}: SCALE reads {texts.get('SCALE')!r}, the answer {row.get('scale')}, not {scale}")
        kept = (await lc.read_props(row["viewport"], ["CustomScale"]))["CustomScale"]
        expect(near(kept, zoom, zoom * 1e-6), f"the viewport on {number} is at {kept}, not {zoom}")
    await lc.by_hand_undo(ctx)
    left = await lc.tabs(ctx)
    expect(left == before, f"after one Ctrl+Z the tabs are {left}, not {before}: the set is not one undo step")
    return ("three sheets by number, each title block with its number, title and PROJECT; viewports at 1:100 and the fitted 1:50, which is what "
            "SCALE says; the cover has none; one Ctrl+Z took all three sheets back. Not tried: Ask to Keep on and Discard")


@in_its_own_drawing
async def af23_a_tab_switch_is_not_an_erase(ctx: Context) -> str:
    await lc.fresh(ctx)
    line, other = await drawn(ctx, {"type": "line", "start": [0, 0], "end": [900, 0]}, {"type": "line", "start": [0, 90], "end": [900, 90]})
    ports = []
    for name in ("LC-23A", "LC-23B"):
        await _sheet(name)
        made = await data(ctx, sheets.autocad_add_viewport(layout=name, scale="1:50", centre=[450, 45], paper_centre=[150, 150],
                                                           paper_width=100, paper_height=60))
        ports.append(made["handle"])

    async def lisp(words: str) -> tuple[str, int]:
        raw = await do(ctx, advanced.autocad_run_lisp(expression=words))
        return lc.first_line(raw), _erased(lc.parse(raw))

    said, gone = await lisp('(setvar "CTAB" "LC-23A")')
    expect(gone == 0, f"the tab switch alone counted {gone} erased ({said}): is the handle it names the sheet's own viewport?")
    said, gone = await lisp(f'(progn (setvar "CTAB" "LC-23B") (entdel (handent "{line}")) (princ))')
    expect(gone == 1 and not await lc.exists(line), f"a tab switch with one line erased counted {gone}: {said}")
    said, gone = await lisp(f'(progn (entdel (handent "{ports[1]}")) (princ))')
    # AutoCAD erases its own hidden record of the viewport with it. It is counted and named, because
    # "Bring them back" needs it too.
    both = gone == 2 and "1 viewport, 1 VX_TABLE_RECORD object" in said
    expect((gone == 1 or both) and not await lc.exists(ports[1]), f"one floating viewport erased, and {gone} counted: {said}")
    expect(await lc.exists(other) and await lc.exists(ports[0]), "something else went too")
    return ("switching the tab by LISP: 0 erased; switching it and erasing one line: 1; erasing one floating viewport: "
            f"{'2, itself and the hidden record AutoCAD keeps for it, both named' if both else '1'}. The erase question "
            "is off for this run, so the count it is asked for was read, not the question itself")


async def _inch_drawing(ctx: Context) -> str:
    """A new drawing from AutoCAD's own acad.dwt (inches), in front."""
    from autocad_mcp.core.connection import get_app, run

    def make() -> str:
        doc = get_app().Documents.Add("acad.dwt")
        doc.Activate()
        return str(doc.Name)

    made = await run(make)
    ctx.extra.append(made)
    await lc.recheck()
    return made


async def _limits(ctx: Context, sheet: str) -> tuple[float, float]:
    """The size of a sheet's limits, which AutoCAD itself works out from the paper it shows."""

    def read(doc: Any) -> tuple[float, float]:
        from autocad_mcp.core.variants import set_variable

        set_variable(doc, "CTAB", sheet)
        low, high = doc.GetVariable("LIMMIN"), doc.GetVariable("LIMMAX")
        return float(high[0]) - float(low[0]), float(high[1]) - float(low[1])

    return await lc._by_hand(ctx, "read a sheet's limits", read)


async def _printed(ctx: Context, name: str) -> tuple[int, int]:
    """The page of a PDF of the sheet in front, in points, as a reader shows it (its /Rotate counted)."""
    path = _folder(ctx) / f"{name}.pdf"
    await data(ctx, documents.autocad_export(path=str(path), area="layout"))
    _, sizes = _pdf_sheets(path)
    if not sizes:
        raise Refused("not run: the PDF does not say its page size where this script can read it")
    wide, high = sizes[0]
    return (high, wide) if re.search(rb"/Rotate\s+(?:90|270)\b", path.read_bytes()) else (wide, high)


@in_its_own_drawing
async def af17_a_sheet_in_inches_is_read_in_inches(ctx: Context) -> str:
    await _inch_drawing(ctx)
    made = await _sheet("AF-ANSI", "ANSI D", plotter="DWG To PDF.pc3")
    paper, frame = made["sheet"]["paper"], made["sheet"]["frame"]
    expect(near(paper[0], 34, 0.01) and near(paper[1], 22, 0.01), f"the paper reads {paper}, not 34 x 22 inches")
    page = await _printed(ctx, "af17")
    expect(near(page[0], 34 * 72, 3) and near(page[1], 22 * 72, 3), f"the PDF's page is {page} points, not 34 x 22 inches")
    edge = await _paper_limits(ctx, "AF-ANSI")  # what the plotter cannot reach, in mm: a sheet's 0,0 is the printable corner
    reach = [(size * 25.4 - low - high) / 25.4 for size, low, high in zip((34, 22), edge["low"], edge["high"], strict=True)]
    want = [20 / 25.4, 10 / 25.4, reach[0] - 10 / 25.4, reach[1] - 10 / 25.4]
    expect(all(near(g, w, 0.01) for g, w in zip(frame, want, strict=True)),
           f"the frame is {frame}, not {[round(w, 3) for w in want]} (20 mm left, 10 mm elsewhere, in inches)")
    return (f"a drawing from acad.dwt: paper {paper[0]:g} x {paper[1]:g} inches, the PDF's page the same size, the frame "
            f"{[round(v, 2) for v in frame]} (20 mm at the left and 10 mm round it, in inches). Not tried: a template sheet that plots turned "
            "90 degrees, whose paper only shows on screen")


@in_its_own_drawing
async def af21_a_sheet_reads_the_way_round_it_is(ctx: Context) -> str:
    async def seen(step: str) -> str:
        wide, high = await _limits(ctx, "AF-201")
        page = await _printed(ctx, f"af21 {step}")
        shown, printed = ("wide" if a > b else "tall" for a, b in ((wide, high), page))
        if shown != printed:
            raise Refused(f"not run: after {step} the sheet's limits are {wide:g} x {high:g} and its PDF is {page} points, so the script "
                          "cannot say which way round the paper is on screen: look at it")
        return shown

    await _inch_drawing(ctx)
    made = await _sheet("AF-201", "A1", orientation="landscape")
    sheet = made["sheet"]
    setup = (await lc.page_setups(ctx, ["AF-201"]))["AF-201"]
    expect(not made.get("warning"), f"it warns: {made.get('warning')}")
    expect(setup.get("PlotRotation") == 0, f"Page Setup's plot rotation is {setup.get('PlotRotation')}, not 0")
    # acad.dwt works in inches, and the paper is told in the sheet's own unit.
    unit = 25.4 if sheet["paper"][0] < 100 else 1.0
    expect(sheet["orientation"] == "landscape" and all(near(g * unit, w, 0.5) for g, w in zip(sheet["paper"], (841, 594), strict=True)),
           f"the answer has {sheet['orientation']} {sheet['paper']}, not landscape 841 x 594")
    expect(all(near(g * unit, w, 0.5) for g, w in zip(sheet["frame"], (20, 10, 831, 584), strict=True)), f"the frame is {sheet['frame']}")
    looks = [await seen("landscape")]
    expect(looks == ["wide"], "the answer says landscape, and the paper is tall")
    for orientation, want, look in (("portrait", (594, 841), "tall"), ("landscape", (841, 594), "wide")):
        done = await data(ctx, sheets.autocad_page_setup(layouts=["AF-201"], orientation=orientation))
        paper = done["layouts"][0]["paper"]["paper"]
        looks.append(await seen(f"{orientation} again"))
        expect(all(near(g * unit, w, 0.5) for g, w in zip(paper, want, strict=True)), f"after {orientation} the paper reads {paper}, not {want}")
        expect(looks[-1] == look, f"after {orientation} the answer says {paper}, and the paper is {looks[-1]}")
    return (f"a drawing from acad.dwt: A1 landscape reads 841 x 594, frame 20,10 to 831,584, plot rotation 0, no warning; portrait 594 x 841, "
            f"landscape 841 x 594 again. The paper is {', '.join(looks)} by its limits in AutoCAD and by a PDF of it; the screen was not looked at")


# ---------------------------------------------------------------------------
# BD1, AH - tiles and flattened views
# ---------------------------------------------------------------------------


@in_its_own_drawing
async def bd1_a_refused_hatch_leaves_no_xref_and_no_erase(ctx: Context) -> str:
    tile = await lc.fresh(ctx, "LC-BD1-TILE.dwg")
    await drawn(ctx, {"type": "rectangle", "corner1": [0, 0], "corner2": [600, 600]})
    await _save_and_close(ctx, tile)
    await lc.fresh(ctx)
    outline = await _l_outline((0.0, 0.0), "LC-BD1")
    many = _tile_count(3000, 2400, (20, 20), (600, 600))
    raw = str(await do(ctx, superhatch.autocad_super_hatch(boundary=outline, xref=str(_folder(ctx) / tile), spacing=[20, 20])))
    said = lc.refusal(raw)
    expect(f"takes {many} tiles" in said and "at most 10000" in said, f"the refusal does not name {many} tiles and the limit: {said[:200]}")
    # With the question off, a job that erased something says so in its answer, a refused one too (the gate's note).
    erased = re.search(r"\d+ object\(s\) were erased while this job ran", raw)
    expect(not erased, f"the job counted an erase, which would open Heron's erase box: ...{raw[erased.start():][:120] if erased else ''}")
    listed = await lc.names_in(ctx, "Blocks")
    expect("LC-BD1-TILE" not in listed, "the tile drawing is still attached")
    expect(await lc.objects(ctx) == 1, "something besides the outline is in the drawing")
    return (f"refused naming {many} tiles and the limit of 10000, not a dry run; the tile drawing is not attached, and no erase was counted, so "
            "there was nothing to ask about. The erase question is off for this run: that no box opens was not seen")


async def block_segments(ctx: Context, block: str) -> list[tuple[float, float, float, float]]:
    """The straight pieces in a block, [x1, y1, x2, y2] from the lower-left corner of them all."""

    def read(doc: Any) -> tuple[list[tuple[float, float, float, float]], list[str]]:
        parts, found, other = doc.Blocks.Item(block), [], set()
        for i in range(int(parts.Count)):
            one = parts.Item(i)
            if str(one.ObjectName) == "AcDbLine":
                a, b = one.StartPoint, one.EndPoint
                found.append((float(a[0]), float(a[1]), float(b[0]), float(b[1])))
            elif str(one.ObjectName) == "AcDbPolyline":
                flat = [float(v) for v in one.Coordinates]
                corners = list(zip(flat[::2], flat[1::2], strict=True))
                corners += corners[:1] if bool(one.Closed) else []
                found += [(*a, *b) for a, b in zip(corners, corners[1:], strict=False)]
            else:
                other.add(str(one.ObjectName))
        left = min((min(x1, x2) for x1, _, x2, _ in found), default=0.0)
        low = min((min(y1, y2) for _, y1, _, y2 in found), default=0.0)
        return [(x1 - left, y1 - low, x2 - left, y2 - low) for x1, y1, x2, y2 in found], sorted(other)

    lines, others = await lc._by_hand(ctx, "read a block's lines", read)
    if others or not lines:
        raise Refused(f"not run: the view holds {others or 'nothing'}, and this script reads lines and polylines only")
    return lines


def upright_at(lines: list[tuple[float, float, float, float]], x: float, low: float, high: float) -> bool:
    """Whether an upright line stands at x anywhere between these heights."""
    return any(near(x1, x, 1) and near(x2, x, 1) and min(max(y1, y2), high) - max(min(y1, y2), low) > 1 for x1, y1, x2, y2 in lines)


@in_its_own_drawing
async def ah5_joined_boxes_hide_what_is_behind(ctx: Context) -> str:
    seen: dict[tuple[str, bool], list[tuple[float, float, float, float]]] = {}
    await lc.fresh(ctx)
    # From the front: a 1000 x 1000 box, and a lower one from x 500 to 1500, starting 300 behind its face or flush with it.
    for n, (what, back) in enumerate((("behind", 300), ("flush", 0))):
        boxes = [(await data(ctx, solids.autocad_add_solid(shape="box", base=base, length=1000, width=500, height=height)))["handle"]
                 for base, height in (([500, 5000 * n, 0], 1000), ([1000, 5000 * n + back, 0], 600))]
        for join in (False, True):
            out = await data(ctx, sections.autocad_flatten_views(handles=boxes, views=["front"], join=join,
                                                                 insert_at=[5000 + 3000 * join, 5000 * n]))
            seen[what, join] = await block_segments(ctx, out["views"][0]["block"])
    for (what, join), lines in seen.items():
        expect(upright_at(lines, 0, 0, 1000) and upright_at(lines, 1500, 0, 600), f"{what}, join={join}: the outline itself is not there: {lines}")
    expect(upright_at(seen["behind", False], 500, 0, 600), "without join the back box's edge at 500 does not show through the front one")
    expect(not upright_at(seen["behind", True], 500, 0, 600), "with join the back box's edge at 500 still shows")
    expect(upright_at(seen["flush", False], 500, 0, 600) or upright_at(seen["flush", False], 1000, 0, 600),
           "without join no line shows where the flush faces meet")
    expect(not upright_at(seen["flush", True], 500, 0, 600) and not upright_at(seen["flush", True], 1000, 0, 600),
           "with join a line still stands where the flush faces meet")
    return ("two overlapping boxes from the front, read line by line in the views' blocks: without join the back box's edge shows through the "
            "front one, with join it is gone; with their faces flush the line where they meet is there without join and gone with it")


# A plain grey picture, 40 x 20 pixels.
JPG = (
    "/9j/4AAQSkZJRgABAQEAYABgAAD/2wBDABQODxIPDRQSERIXFhQYHzMhHxwcHz8tLyUzSkFOTUlBSEZSXHZkUldvWEZIZoxob3p9hIWET2ORm4+AmnaBhH//2wBDARYXFx8bHzwh"
    "ITx/VEhUf39/f39/f39/f39/f39/f39/f39/f39/f39/f39/f39/f39/f39/f39/f39/f39/f3//wAARCAAUACgDASIAAhEBAxEB/8QAHwAAAQUBAQEBAQEAAAAAAAAAAAECAwQF"
    "BgcICQoL/8QAtRAAAgEDAwIEAwUFBAQAAAF9AQIDAAQRBRIhMUEGE1FhByJxFDKBkaEII0KxwRVS0fAkM2JyggkKFhcYGRolJicoKSo0NTY3ODk6Q0RFRkdISUpTVFVWV1hZWmNk"
    "ZWZnaGlqc3R1dnd4eXqDhIWGh4iJipKTlJWWl5iZmqKjpKWmp6ipqrKztLW2t7i5usLDxMXGx8jJytLT1NXW19jZ2uHi4+Tl5ufo6erx8vP09fb3+Pn6/8QAHwEAAwEBAQEBAQEB"
    "AQAAAAAAAAECAwQFBgcICQoL/8QAtREAAgECBAQDBAcFBAQAAQJ3AAECAxEEBSExBhJBUQdhcRMiMoEIFEKRobHBCSMzUvAVYnLRChYkNOEl8RcYGRomJygpKjU2Nzg5OkNERUZH"
    "SElKU1RVVldYWVpjZGVmZ2hpanN0dXZ3eHl6goOEhYaHiImKkpOUlZaXmJmaoqOkpaanqKmqsrO0tba3uLm6wsPExcbHyMnK0tPU1dbX2Nna4uPk5ebn6Onq8vP09fb3+Pn6/9oA"
    "DAMBAAIRAxEAPwDEooooAKKKKACiiigAooooAKKKKACiiigD/9k="
)


async def _pictures_in(ctx: Context, block: str, laid: int, crossed: int) -> set[str]:
    """The block holds that many pictures: whole ones in a small block of their own (D-95), those the outline crosses by themselves."""
    parts = await lc.block_parts(ctx, block)
    tiles = {str(p.get("Name")) for p in parts if p["ObjectName"] == "AcDbBlockReference"}
    kinds = [p["ObjectName"] for p in parts]
    expect(sorted(kinds) == ["AcDbBlockReference"] * (laid - crossed) + ["AcDbRasterImage"] * crossed and len(tiles) == 1,
           f"the block holds {len(parts)} parts, {sorted(set(kinds))}, not {laid - crossed} of one tile and {crossed} pictures with their own clip")
    return tiles


@in_its_own_drawing
async def ah12_a_picture_tile_shows_only_inside(ctx: Context) -> str:
    await lc.fresh(ctx)
    tile = _folder(ctx) / "ah12-tile.jpg"
    tile.write_bytes(base64.b64decode(JPG))
    outline = await _l_outline((0.0, 0.0), "LC-AH12")
    blocks_before = await lc.names_in(ctx, "Blocks")
    out = await data(ctx, superhatch.autocad_super_hatch(boundary=outline, image=str(tile), image_size=[600]))
    # A plug-in after 1.10.0 leaves out the pictures beyond the L's inner corner (#477): 3 across and 4 up, since
    # that corner, 1200,1200, is a corner of a picture too. So none is cut here; those are looked at below.
    clipped = bool(out.get("pictures_clipped"))
    want = _tile_count(3000, 2400, (600, 300), (600, 300)) - (12 if clipped else 0)
    expect(out.get("tiles") == want, f"{out.get('tiles')} tiles, not {want} of 600 x 300 (the picture is 40 x 20) over 3000 x 2400")
    block = str(out.get("block"))
    expect(re.fullmatch(r"SUPERHATCH-\d+", block), f"the block is called {block}")
    found = await model_objects(ctx)
    expect(sorted(o["type"] for o in found) == ["AcDbBlockReference", "AcDbPolyline"], f"the drawing holds {[o['type'] for o in found]}")
    tiles = await _pictures_in(ctx, block, want, 0)
    picture_in = [p["ObjectName"] for p in await lc.block_parts(ctx, *tiles)]
    expect(picture_in == ["AcDbRasterImage"], f"the tile holds {picture_in}, not the picture")
    await lc.by_hand_undo(ctx)
    left = await model_objects(ctx)
    expect([o["type"] for o in left] == ["AcDbPolyline"] and await lc.names_in(ctx, "Blocks") == blocks_before,
           f"after one Ctrl+Z the drawing holds {[o['type'] for o in left]}")
    # Looked at only now: a preview may leave steps of its own on AutoCAD's undo list.
    again = await data(ctx, superhatch.autocad_super_hatch(boundary=outline, image=str(tile), image_size=[700]))
    # 700 x 350: 26 of the 35 touch the L, and 11 of those cross its edge.
    more, crossed = (26, 11) if clipped else (_tile_count(3000, 2400, (700, 350), (700, 350)), 0)
    expect(again.get("tiles") == more, f"{again.get('tiles')} tiles, not {more} of 700 x 350 over 3000 x 2400")
    await _pictures_in(ctx, str(again.get("block")), more, crossed)
    inside, _ = await picture(ctx, area="window", corner1=[200, 200], corner2=[800, 650], detail=1)
    expect(lc.ink(inside[0]), "nothing shows inside the outline: are the pictures there?")
    notch, _ = await picture(ctx, area="window", corner1=[1300, 1250], corner2=[2700, 2300], detail=1)
    outside = bool(lc.ink(notch[0]))
    expect(not (outside and clipped), "the pictures show in the corner the L leaves out, though each has its own clip")
    expect(not outside or "show outside it" in str(out.get("note")),
           "the pictures show in the corner the L leaves out, and the answer does not say so")
    where = ("they also show in the corner it leaves out, as the answer's note says: AutoCAD clips a picture in a block to the rectangle round "
             "the outline (#477)" if outside else "and not in the corner it leaves out")
    return (f"one {block} with {want} pictures 600 x 300, and one Ctrl+Z took it all; laid again 700 x 350, {more} pictures of which {crossed} have a clip "
            f"of their own: in a preview they show inside the L; {where}")


# ---------------------------------------------------------------------------
# AG - files read from disk, a list shared in a job folder; Y6, the companion page
# ---------------------------------------------------------------------------


async def _dxf_of(ctx: Context, name: str) -> Path:
    """The drawing in front, written out as a DXF of this name in the runner's folder."""
    try:
        import ezdxf  # noqa: F401 - what Heron reads a DXF with
    except ImportError:
        raise Refused("not run: ezdxf, which Heron reads a DXF with, is not installed for this Python") from None
    path = _folder(ctx) / f"{name}.dxf"
    await data(ctx, documents.autocad_export(path=str(path)))
    return path


@in_its_own_drawing
async def ag1_a_dxf_is_read_from_the_disk(ctx: Context) -> str:
    async def read(what: str, **more: Any) -> dict[str, Any]:
        return await data(ctx, files.autocad_read_file(path=str(path), what=what, **more))

    await small_plan(ctx)
    await data(ctx, layers.autocad_create_layer(name="LC-CYAN", color="cyan"))
    path = await _dxf_of(ctx, "ag1")
    stamp = lc.file_stamp(path)
    plan = await read("summary")
    expect(plan.get("read_by") == "ezdxf, from the DXF itself", f"read_by says {plan.get('read_by')}")
    expect(plan.get("units") == "millimeters", f"the units are {plan.get('units')}, not millimeters")
    expect(plan["objects"]["model"] == MODEL_TOTAL, f"{plan['objects']['model']} objects in model space, not the {MODEL_TOTAL} drawn")
    on = {row["name"]: row for row in (await read("layers"))["rows"]}
    # Drawn on them in the plan: 6 on M-DUCT, an arc and three valves on M-PIPE, nothing on the new cyan layer.
    counts = [on.get(name, {}).get("objects") for name in ("M-DUCT", "M-PIPE", "LC-CYAN")]
    expect(counts == [6, 4, 0], f"M-DUCT, M-PIPE and LC-CYAN hold {counts} objects, not 6, 4 and 0")
    expect(on["LC-CYAN"].get("color") == 4, f"the cyan layer's colour reads {on['LC-CYAN'].get('color')}, not 4")
    placed = {row["name"]: row["placed"] for row in (await read("blocks"))["rows"]}
    expect((placed.get("LC-Valve"), placed.get("LC-Title")) == (4, 2), f"4 valves and 2 title blocks are placed, and it counts {placed}")
    words = [row["text"] for row in (await read("text"))["rows"]]
    expect(sorted(words) == ["DN50", "DUCT RISER\nLEVEL 1"], f"the texts read {words}")
    tags = sorted((row["attributes"].get("SHEET_NO"), row["attributes"].get("REV"))
                  for row in (await read("attributes", block_name="LC-Title"))["rows"])
    expect(tags == [("M-101", "A"), ("M-102", "A")], f"the title blocks read {tags}")
    expect(lc.file_stamp(path) == stamp, "the file's size or date changed")
    return (f"a DXF of the runner's own plan: millimeters, {MODEL_TOTAL} objects, layers with their colour and counts, 4 valves and 2 title "
            "blocks, both texts and the title block values as they were drawn; the file unchanged. AutoCAD was open all the time, so that it "
            "answers with AutoCAD closed, and starts none, was not seen; nor was a real project's file")


@in_its_own_drawing
async def ag4_a_dynamic_block_counts_under_its_own_name(ctx: Context) -> str:
    from autocad_mcp.acad.dxf_file import find_oda_converter

    made = await lc.fresh(ctx, "LC-AG4.dwg")
    name, change = await _changed_dynamic_block(ctx, (0.0, 0.0))
    here = (await data(ctx, takeoff.autocad_count_blocks(block_name=name))).get("total")
    if find_oda_converter():
        await lc.save_active(ctx)
        path, kind = _folder(ctx) / made, "the saved DWG, through the ODA File Converter"
    else:
        path, kind = await _dxf_of(ctx, "ag4"), "a DXF of it, as the ODA File Converter a DWG needs is not on this PC"
    rows = (await data(ctx, files.autocad_read_file(path=str(path), what="blocks")))["rows"]
    placed = {row["name"]: row["placed"] for row in rows}
    stored = [n for n in placed if n.startswith("*")]
    expect(not stored, f"the copies are listed under their stored names: {stored}")
    expect(placed.get(name) == here == 3, f"three were placed: the file says {placed.get(name)} and the drawing {here} of '{name}'")
    return f"three copies of the dynamic block '{name}', one with {change}: 3 under its own name in the file and in the drawing. Read from {kind}"


async def _true_colour_layer(ctx: Context, name: str, rgb: tuple[int, int, int]) -> None:
    """Give a layer a true colour, as the Layer Properties Manager does (no tool gives a layer one)."""

    def paint(doc: Any) -> None:
        layer, version = doc.Layers.Add(name), str(doc.Application.Version).split(".")[0]
        colour = doc.Application.GetInterfaceObject(f"AutoCAD.AcCmColor.{version}")
        colour.SetRGB(*rgb)
        layer.TrueColor = colour

    await lc._by_hand(ctx, "give a layer a true colour", paint)


@in_its_own_drawing
async def ag7_a_dxf_reference_says_the_same(ctx: Context) -> str:
    async def against(path: Path, **more: Any) -> dict[str, Any]:
        return await data(ctx, standards.autocad_check_standards(reference=str(path), **more))

    def named(out: dict[str, Any]) -> list[tuple[str, str]]:
        return sorted((str(f.get("rule")), str(f.get("name"))) for f in out.get("findings") or [] if "standard" in str(f.get("rule")))

    office = await lc.fresh(ctx, "LC-AG7-OFFICE.dwg")
    await data(ctx, layers.autocad_create_layer(name="LC-AG7-WALL", color="red"))
    await _true_colour_layer(ctx, "LC-AG7-TRUE", (200, 100, 50))
    dxf = await _dxf_of(ctx, "ag7")
    await _save_and_close(ctx, office)
    await lc.fresh(ctx)
    await data(ctx, layers.autocad_create_layer(name="LC-AG7-WALL", color="blue"))
    await data(ctx, layers.autocad_create_layer(name="LC-AG7-EXTRA", color="green"))
    await _true_colour_layer(ctx, "LC-AG7-TRUE", (200, 100, 50))
    out, dwg = await against(dxf), await against(_folder(ctx) / office)
    by = str((out.get("reference") or {}).get("read_by"))
    expect("ezdxf" in by, f"read_by says {by!r}, not ezdxf")
    wall = _finding(out, "layer_differs_from_standard", "LC-AG7-WALL")
    expect(wall and "colour" in str(wall.get("detail")).lower(), f"the blue wall layer was not named for its colour: {wall}")
    expect(_finding(out, "layer_not_in_standard", "LC-AG7-EXTRA"), "the layer the reference does not have was not named")
    apart = sorted(set(named(out)) ^ set(named(dwg)))
    expect(not apart, f"the DXF and the DWG of one drawing do not give the same findings: {apart[:4]}")
    few = await against(dxf, flag_extra=False)
    extra = [name for rule, name in named(few) if rule.endswith("_not_in_standard")]
    expect(not extra, f"with flag_extra=false these are still named as not in the standard: {extra}")
    expect(_finding(few, "layer_differs_from_standard", "LC-AG7-WALL"), "with flag_extra=false the wall layer's own finding went too")
    true = next((str(f.get("detail")) for f in out.get("findings") or [] if str(f.get("name")).upper() == "LC-AG7-TRUE"), "nothing")
    return (f"a DXF read by: {by}; the same {len(named(out))} findings as from the DWG of that drawing; with flag_extra=false the 'not in "
            f"standard' lines are gone and the rest stays. Of a layer with one true colour (200,100,50) in both, it says: {true[:120]}. The "
            "reference was the runner's own drawing, not the office .dws")


async def ag13_a_projects_changes_travel_in_its_folder(ctx: Context) -> str:
    first = await lc.other_drawing(ctx, "ag13", "a.dwg")
    kept = first.parent / "Heron check list changes.json"
    try:
        shared = await data(ctx, checklist_share.autocad_share_checklist(
            share="project_changes", name=BEFORE_ISSUE, changes=[{"id": "xrefs_found", "on": False}]))
        expect(kept.is_file(), f"there is no '{kept.name}' in the job folder; it says {shared.get('file')}")
        await lc.other_drawing(ctx, "ag13", "b.dwg")
        out = await data(ctx, checklists.autocad_checklist(action="run", name=BEFORE_ISSUE))
    finally:
        await lc.activate(ctx)
    row = next((r for r in out.get("results") or [] if r.get("id") == "xrefs_found"), {})
    expect(row.get("state") == "NOT RUN" and row.get("from") == "project", f"xrefs_found is {row.get('state')} from {row.get('from')}")
    expect(Path(str(row.get("file"))) == kept, f"the line names {row.get('file')}, not the file in the job folder")
    others = {r.get("from") for r in out["results"] if r.get("id") != "xrefs_found"}
    expect(others == {"office"}, f"lines nobody changed come from {sorted(map(str, others))}")
    return (f"'{kept.name}' is in the job folder; a second drawing there ran '{BEFORE_ISSUE}' with xrefs_found NOT RUN, from: project, naming "
            "that file, and every other line from: office. Both drawings were on this PC: a second PC was not tried")


async def y6_the_companion_page_follows_the_chat(ctx: Context) -> str:
    from autocad_mcp.core import companion as page_of

    was_open = page_of.enabled()
    try:
        out = await data(ctx, companion.autocad_companion())
        page, snap, view = Path(out["page"]), out["snapshot"], await lc.view(ctx)
        expect(Path(snap["drawing"]).name == ctx.scratch, f"the page is about {snap['drawing']}, not {ctx.scratch}")
        expect((snap["units"], snap["layout"]) == ("millimeters", "Model"), f"it reads {snap['units']}, {snap['layout']}")
        expect(near(snap["view"]["height"], view["VIEWSIZE"], 0.01), f"the view is {snap['view']['height']} high, not {view['VIEWSIZE']}")
        first = page.read_text(encoding="utf-8")
        for name, value in (("Drawing", snap["drawing"]), ("Units", "millimeters"), ("Layout", "Model"), ("Selection", None)):
            shown = re.search(rf"<tr><th>{name}</th><td>(.*?)</td></tr>", first)
            expect(shown and (value is None or html.unescape(shown[1]) == value), f"the page's {name} line reads {shown and shown[1]}")
        o, began = lc.origin("Y6"), time.time()
        await data(ctx, draw.autocad_draw_line(start=[o[0], o[1]], end=[o[0] + 100, o[1]]))
        now = page.read_text(encoding="utf-8")
        waited = page.stat().st_mtime - began
        before, rows = ([re.findall(r"<td>(.*?)</td>", row) for row in re.findall(r"<tr style=.*?</tr>", text)] for text in (first, now))
        top = rows[0] if rows else []
        expect(top[1:2] == ["Draw Line"] and top[3:5] == ["done", "+1 ~0 -0"], f"the newest line of the page is {top}")
        # The page keeps the newest rows only, so an old one may fall off the end.
        expect(rows[1:] == before[:len(rows) - 1] and len(rows) in (len(before) + 1, page_of.MOST_ROWS), "the line drawn is not one new row")
        reload = re.search(r'http-equiv="refresh" content="(\d+)"', now)
        expect(reload and int(reload[1]) <= 5, f"the page does not reload itself within 5 s: {reload and reload[1]}")
        fetches = re.findall(r"<script|<link|<img|<iframe|\bsrc=|\bhref=|url\(|@import", now, flags=re.I)
        expect(not fetches, f"the page would run or fetch something: {fetches}")
    finally:
        if not was_open:
            await companion.autocad_companion(stop=True)
    return (f"the page file names the drawing, millimeters, Model and the view; {max(waited, 0):.1f} s after the draw it has the row Draw Line, "
            f"done, +1, and it reloads every {reload[1]} s; it holds no script and nothing to fetch. Not looked at: the page in a browser, its dev "
            "tools, and the selection of 3 objects, which takes a hand")


_PUBLISH = frozenset({"publish"})
_ERASES = frozenset({"no_erase_question"})
_LISP_ERASES = frozenset({"admin", "no_erase_question"})

CHECKS: tuple[Check, ...] = (
    Check("AF8", "AF", "a new scale goes on the list", af8_a_new_scale_goes_on_the_list),
    Check("AF9", "AF", "a sheet set is one undo step", af9_a_sheet_set_is_one_undo_step),
    Check("AF13", "AF", "an unsaved drawing stops the folder", af13_an_unsaved_drawing_stops_the_folder, _PUBLISH),
    Check("AF14", "AF", "a missing xref stops the folder until unloaded", af14_a_missing_xref_stops_the_folder_until_unloaded, _PUBLISH),
    Check("AF17", "AF", "a sheet in inches is read in inches", af17_a_sheet_in_inches_is_read_in_inches, _PUBLISH),
    Check("AF18", "AF", "a missing nested xref is named", af18_a_missing_nested_xref_is_named, _PUBLISH),
    Check("AF21", "AF", "a sheet reads the way round it is", af21_a_sheet_reads_the_way_round_it_is, _PUBLISH),
    Check("AF22", "AF", "a new sheet is what is shown", af22_a_new_sheet_is_what_a_preview_and_a_pdf_show, _PUBLISH),
    Check("AF23", "AF", "a tab switch is not an erase", af23_a_tab_switch_is_not_an_erase, _LISP_ERASES),
    Check("AF24", "AF", "a block's parts keep layer and colour", af24_a_blocks_parts_keep_their_layer_and_colour, _ERASES),
    Check("AG1", "AG", "a DXF is read from the disk", ag1_a_dxf_is_read_from_the_disk, _PUBLISH),
    Check("AG4", "AG", "a dynamic block counts by name", ag4_a_dynamic_block_counts_under_its_own_name, _PUBLISH),
    Check("AG7", "AG", "a DXF reference says the same", ag7_a_dxf_reference_says_the_same, _PUBLISH),
    Check("AG13", "AG", "a project's changes in its folder", ag13_a_projects_changes_travel_in_its_folder, _PUBLISH),
    Check("AH5", "AH", "joined boxes hide what is behind", ah5_joined_boxes_hide_what_is_behind),
    Check("AH12", "AH", "a picture tile shows only inside", ah12_a_picture_tile_shows_only_inside),
    Check("AM1", "AM", "a whole sheet preview shows its contents", am1_a_whole_sheet_preview_shows_what_is_in_it),
    Check("AM7", "AM", "a whole sheet gets its close-ups", am7_a_whole_sheet_gets_its_close_ups_by_itself),
    Check("AO2", "AO", "page two comes in where asked", ao2_page_two_comes_in_where_asked, _PUBLISH),
    Check("AO3", "AO", "only lines, or only text", ao3_only_lines_or_only_text, _PUBLISH),
    Check("AO4", "AO", "a page past the last is refused", ao4_a_page_past_the_last_is_refused),
    Check("AO5", "AO", "Import as block stays his choice", ao5_import_as_block_stays_the_modellers_choice, _PUBLISH),
    Check("AO6", "AO", "a scan brings nothing in", ao6_a_scan_brings_nothing_in),
    Check("AO7", "AO", "a turned UCS does not turn the page", ao7_a_turned_ucs_does_not_turn_the_page, _PUBLISH),
    Check("AO8", "AO", "spaces and accents in the path", ao8_spaces_and_accents_in_the_path, _PUBLISH),
    Check("AO9", "AO", "the scale that makes a page true", ao9_the_scale_that_makes_a_page_true, _PUBLISH),
    Check("BD1", "BD", "a refused hatch leaves no xref", bd1_a_refused_hatch_leaves_no_xref_and_no_erase, _ERASES),
    Check("BD3", "BD", "a window in a 3D view is taken from plan", bd3_a_window_in_a_3d_view_is_taken_from_plan),
    Check("BD5", "BD", "a layer's handle is not a drawn object", bd5_a_layers_handle_is_not_a_drawn_object),
    Check("BE4", "BE", "a revision is read and written the same", be4_a_revision_is_read_and_written_the_same),
    Check("BE5", "BE", "an edited sheet is applied the same", be5_an_edited_sheet_is_applied_the_same, _PUBLISH),
    Check("BJ2", "BJ", "a merge is the same both ways", bj2_a_merge_is_the_same_both_ways, _ERASES),
    Check("BJ3", "BJ", "one undo brings the old layers back", bj3_one_undo_brings_the_old_layers_back, _ERASES),
    Check("BK1", "BK", "a revision is written by the plug-in", bk1_a_revision_is_written_by_the_plugin),
    Check("BK3", "BK", "an edited sheet is written by the plug-in", bk3_an_edited_sheet_is_written_by_the_plugin, _PUBLISH),
    Check("Y1", "Y", "the workbook is written beside the drawing", y1_the_workbook_is_written_beside_the_drawing, _PUBLISH),
    Check("Y6", "Y", "the companion page follows the chat", y6_the_companion_page_follows_the_chat),
    Check("Y7", "Y", "what Excel converted is not written", y7_what_excel_converted_is_not_written, _PUBLISH),
)

BY_EYE: dict[str, str] = {}
