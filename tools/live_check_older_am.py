"""Live checks for older rows of AD, AJ, AQ, AT, AV, AW and AX that had no script until now.

Run by ``live_check.py``; see ``live_common.py`` for the rules every check keeps.

Every row works in new drawings of the runner's own, closed again without saving. The
PDF, picture and CSV files they need are written here, in the runner's folder in %TEMP%;
nothing is written to Heron's own folder, the Plotters folder or the modeller's standard.

What shows on the screen (a clip, a page, a packed xref) is measured in a preview: how
much of a small area of the drawing is dark. Where a row counts Ctrl+Z, a line drawn by
hand before it must still be there, so a press never took more than it should.
"""

from __future__ import annotations

import asyncio
import json
import math
import os
import re
import struct
import tempfile
import zipfile
import zlib
from collections.abc import Awaitable, Callable
from contextlib import suppress
from dataclasses import dataclass
from functools import wraps
from pathlib import Path
from typing import Any

import live_common as lc
from live_check_early import _folder, _lisp, closes_what_it_opens
from live_check_open_issues import (
    _to_tab,
    data,
    do,
    drawn,
    entity,
    picture,
    refused,
    sheet,
)
from live_common import Check, Context, Failed, Refused, expect, near

from autocad_mcp.acad import pictures
from autocad_mcp.core.answers import body
from autocad_mcp.tools import (
    activity,
    advanced,
    cleanup,
    convert,
    document,
    draw,
    explain,
    geo_location,
    hyperlinks,
    model_viewports,
    pdf_import,
    sequence,
    standards,
    tables,
    views,
    xrefs,
)

_PUBLISH = frozenset({"publish"})
_ADMIN = frozenset({"admin"})
MOST_PRESSES = 4  # Ctrl+Z for one step of Heron's: a write lock can leave an empty step of AutoCAD's own beside it


# ---------------------------------------------------------------------------
# Read or made over COM, only in the runner's own drawing
# ---------------------------------------------------------------------------


async def settings(ctx: Context, *names: str) -> dict[str, Any]:
    """AutoCAD's variables, with nothing left in the undo list."""
    return await lc._by_hand(ctx, "read the settings", lambda doc: {name: lc._plain(doc.GetVariable(name)) for name in names})


async def sheet_objects(ctx: Context, name: str) -> int:
    """How many objects are on one sheet."""
    return await lc._by_hand(ctx, "count the objects on a sheet", lambda doc: int(doc.Layouts.Item(name).Block.Count))


async def links_of(ctx: Context, handle: str) -> list[list[str]]:
    """The hyperlinks an object carries, as HYPERLINK shows them: address and description."""

    def read(doc: Any) -> list[list[str]]:
        links = doc.HandleToObject(handle).Hyperlinks
        found = [links.Item(i) for i in range(int(links.Count))]
        return [[str(link.URL), str(link.URLDescription)] for link in found]

    return await lc._by_hand(ctx, "read an object's hyperlinks", read)


async def out_of_commands(ctx: Context, always: bool = False) -> str:
    """The command AutoCAD was still in, and Esc pressed; "" when it was free. A command that stays open fails the row.

    ``always``: Esc all the same. A half-read AutoLISP form waits for its bracket with no command open.
    """
    import time

    def leave(doc: Any) -> str:
        if not int(doc.GetVariable("CMDACTIVE") or 0):
            if always:
                try:
                    doc.SendCommand("\x1b\x1b")
                except Exception as exc:  # noqa: BLE001 - AutoCAD can answer an Esc at a free prompt with this
                    if "Invalid input" not in str(exc):
                        raise
            return ""
        name = str(doc.GetVariable("CMDNAMES") or "a command")
        doc.SendCommand("\x1b\x1b")
        deadline = time.monotonic() + 3.0
        while int(doc.GetVariable("CMDACTIVE") or 0):
            if time.monotonic() >= deadline:
                raise Failed(f"AutoCAD is still inside {name}, and Esc did not end it: press Esc by hand before the next row")
            time.sleep(0.1)
        return name

    return await lc._by_hand(ctx, "see whether AutoCAD is free", leave)


async def layer_as(ctx: Context, name: str, color: int, lineweight: int, plot: bool, description: str) -> None:
    """A layer set as the modeller sets one in the Layer Properties Manager."""

    def make(doc: Any) -> None:
        layer = doc.Layers.Add(name)
        layer.color, layer.Lineweight, layer.Plottable, layer.Description = color, lineweight, plot, description

    await lc._by_hand(ctx, "make a layer", make)


async def layer_facts(ctx: Context, name: str) -> dict[str, Any] | None:
    """What the Layer Properties Manager shows for a layer; None when there is none."""

    def read(doc: Any) -> dict[str, Any] | None:
        for i in range(int(doc.Layers.Count)):
            layer = doc.Layers.Item(i)
            if str(layer.Name).lower() == name.lower():
                return {"color": int(layer.color), "linetype": str(layer.Linetype), "lineweight": int(layer.Lineweight),
                        "plot": bool(layer.Plottable), "description": str(layer.Description)}
        return None

    return await lc._by_hand(ctx, "read a layer", read)


async def flat_solid(ctx: Context, low: list[float], high: list[float], tab: str = "Model") -> str:
    """A black flat SOLID over a rectangle, on the Model tab or a sheet. Its handle."""

    def fill(doc: Any) -> str:
        from autocad_mcp.core.variants import apoint

        corners = [(low[0], low[1]), (high[0], low[1]), (low[0], high[1]), (high[0], high[1])]
        return str(doc.Layouts.Item(tab).Block.AddSolid(*[apoint(x, y, 0) for x, y in corners]).Handle)

    return await lc._by_hand(ctx, "draw a flat SOLID", fill)


async def by_kind(ctx: Context) -> dict[str, list[str]]:
    """The handles in model space under their AutoCAD class (AcDbRasterImage ...)."""

    def read(doc: Any) -> dict[str, list[str]]:
        found: dict[str, list[str]] = {}
        for i in range(int(doc.ModelSpace.Count)):
            item = doc.ModelSpace.Item(i)
            found.setdefault(str(item.ObjectName), []).append(str(item.Handle))
        return found

    return await lc._by_hand(ctx, "list the objects by class", read)


async def dress(ctx: Context, name: str) -> str:
    """An SHX text style with a text in it, and a plot style table on the sheet. The table's name.

    Only a table this PC already has is used: the Plotters folder is never written to.
    """

    def work(doc: Any) -> str:
        from autocad_mcp.core.variants import apoint

        style = doc.TextStyles.Add("LC-SHX")
        style.fontFile = "simplex.shx"
        doc.ModelSpace.AddText("SHX", apoint(0, -200, 0), 50.0).StyleName = "LC-SHX"
        layout = doc.Layouts.Item(name)
        layout.RefreshPlotDeviceInfo()
        here = sorted(str(table) for table in layout.GetPlotStyleTableNames() if str(table).lower().endswith(".ctb"))
        if not here:
            raise Refused("this PC has no .ctb plot style table to put on the sheet")
        table = next((name for name in here if name.lower() == "acad.ctb"), here[0])  # AutoCAD's own before an office's
        layout.StyleSheet = table
        return table

    return await lc._by_hand(ctx, "put an SHX style and a plot style table in its drawing", work)


# ---------------------------------------------------------------------------
# Files the rows need
# ---------------------------------------------------------------------------


def write_pdf(path: Path, *pages: tuple[int, int, str]) -> Path:
    """A PDF of these pages: width and height in points (72 to an inch), and what is drawn on each."""
    kids = " ".join(f"{4 + 2 * n} 0 R" for n in range(len(pages)))
    parts = ["<< /Type /Catalog /Pages 2 0 R >>", f"<< /Type /Pages /Kids [{kids}] /Count {len(pages)} >>",
             "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"]
    for n, (wide, high, marks) in enumerate(pages):
        parts.append(f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {wide} {high}] /Contents {5 + 2 * n} 0 R "
                     "/Resources << /Font << /F1 3 0 R >> >> >>")
        parts.append(f"<< /Length {len(marks)} >>\nstream\n{marks}\nendstream")
    out, places = b"%PDF-1.4\n", []
    for number, part in enumerate(parts, start=1):
        places.append(len(out))
        out += f"{number} 0 obj\n{part}\nendobj\n".encode("ascii")
    start = len(out)
    out += f"xref\n0 {len(parts) + 1}\n0000000000 65535 f \n".encode("ascii")
    out += "".join(f"{place:010d} 00000 n \n" for place in places).encode("ascii")
    out += f"trailer\n<< /Size {len(parts) + 1} /Root 1 0 R >>\nstartxref\n{start}\n%%EOF\n".encode("ascii")
    path.write_bytes(out)
    return path


def black_page(wide: int, high: int) -> tuple[int, int, str]:
    return wide, high, f"0 g 0 0 {wide} {high} re f"


def black_png(path: Path, wide: int, high: int) -> Path:
    """A picture that is black all over."""

    def part(kind: bytes, content: bytes) -> bytes:
        return struct.pack(">I", len(content)) + kind + content + struct.pack(">I", zlib.crc32(kind + content))

    path.write_bytes(b"\x89PNG\r\n\x1a\n" + part(b"IHDR", struct.pack(">IIBBBBB", wide, high, 8, 0, 0, 0, 0))
                     + part(b"IDAT", zlib.compress(bytes(wide + 1) * high)) + part(b"IEND", b""))
    return path


# ---------------------------------------------------------------------------
# Shared by the rows
# ---------------------------------------------------------------------------


@dataclass
class Shot:
    """A preview of a window: which of its pixels are dark, and where each lies in the drawing."""

    dark: Any
    each: float  # pixels to a drawing unit
    left: float  # x of the picture's first column
    top: float  # y of its first row

    def share(self, x1: float, y1: float, x2: float, y2: float) -> float:
        """How much of this rectangle of the drawing is dark, 0 to 1."""
        columns = slice(max(0, round((x1 - self.left) * self.each)), max(0, round((x2 - self.left) * self.each)))
        rows = slice(max(0, round((self.top - y2) * self.each)), max(0, round((self.top - y1) * self.each)))
        part = self.dark[rows, columns]
        expect(part.size, f"the picture does not reach {x1:.0f},{y1:.0f} to {x2:.0f},{y2:.0f}")
        return float(part.mean())

    def at(self, x: float, y: float, half: float) -> float:
        return self.share(x - half, y - half, x + half, y + half)


async def shot(ctx: Context, low: list[float], high: list[float], width_px: int = 600) -> Shot:
    found, _ = await picture(ctx, area="window", corner1=low, corner2=high, width_px=width_px)
    pixels = pictures.read(found[0].data)
    expect(pixels is not None, "the preview is not a PNG Heron can read")
    dark = pixels[:, :, :3].min(axis=2) < 200  # an underlay or an xref can show faded, so grey counts as shown
    tall, wide = dark.shape
    each = pictures.density((low, high), (wide, tall))
    # The window lies in the middle of the picture.
    return Shot(dark, each, (low[0] + high[0]) / 2 - wide / 2 / each, (low[1] + high[1]) / 2 + tall / 2 / each)


def _shows(got: float, what: str) -> None:
    expect(got > 0.95, f"{what} does not show: {got:.0%} of it is dark")


def _hidden(got: float, what: str) -> None:
    expect(got < 0.05, f"{what} still shows: {got:.0%} of it is dark")


async def _box(ctx: Context, handle: str) -> tuple[list[float], list[float]]:
    found = (await entity(ctx, handle)).get("bounding_box") or {}
    expect(found.get("min") and found.get("max"), f"AutoCAD gives no box for {handle}")
    return [float(v) for v in found["min"][:2]], [float(v) for v in found["max"][:2]]


async def _presses(ctx: Context, done: Callable[[], Awaitable[bool]], keeps: str, what: str) -> int:
    """How many Ctrl+Z it took until ``done``; the line ``keeps`` has to be there after each of them."""
    for count in range(1, MOST_PRESSES + 1):
        await lc.by_hand_undo(ctx)
        expect(await lc.exists(keeps), f"Ctrl+Z number {count} took the line drawn by hand before, not {what}")
        if await done():
            return count
    raise Failed(f"after {MOST_PRESSES} Ctrl+Z {what} is still there")


def _gone(handle: str) -> Callable[[], Awaitable[bool]]:
    async def look() -> bool:
        return not await lc.exists(handle)

    return look


def _times(count: int) -> str:
    return "one Ctrl+Z" if count == 1 else f"{count} Ctrl+Z ({count - 1} of them on an empty step)"


async def _one_press(ctx: Context, handle: str, keeps: str, what: str) -> None:
    await lc.by_hand_undo(ctx)
    expect(not await lc.exists(handle), f"one Ctrl+Z did not take {what} away")
    expect(await lc.exists(keeps), f"the Ctrl+Z for {what} also took the line drawn by hand before it")


# ---------------------------------------------------------------------------
# AQ - the ribbon's gaps: viewports, links, a DWF, a location, empty undo steps
# ---------------------------------------------------------------------------


@closes_what_it_opens
async def aq7_a_split_on_a_sheet_is_refused(ctx: Context) -> str:
    await lc.fresh(ctx)
    name = "LC-AQ7"
    await sheet(ctx, name, "A3")
    await _to_tab(ctx, name)
    before = await sheet_objects(ctx, name)
    said = refused(await do(ctx, model_viewports.autocad_tiled_viewports(layout="two_vertical")), "Model tab", "the split on a sheet")
    expect("autocad_add_viewport" in said, f"the refusal does not point at autocad_add_viewport: {said[:200]}")
    tab = (await settings(ctx, "CTAB"))["CTAB"]
    expect(tab == name, f"the tab in front is {tab}, not {name}")
    after = await sheet_objects(ctx, name)
    expect(after == before, f"the sheet has {after} objects, not the {before} from before")
    await _to_tab(ctx, "Model")
    tiles = (await data(ctx, model_viewports.autocad_tiled_viewports())).get("tiles")
    expect(tiles == 1, f"the Model tab has {tiles} viewports, not 1")
    return f"refused: '{said[:150]}'; the sheet stayed in front with its {before} object(s), the Model tab has one viewport. Changes off was not tried"


@closes_what_it_opens
async def aq8_a_second_link_replaces_the_first(ctx: Context) -> str:
    await lc.fresh(ctx)
    pdf, site = "C:\\Temp\\test.pdf", "https://www.autodesk.com"
    keeps = await lc.by_hand_line([0, 0], [100, 0])
    await lc.by_hand_block(ctx, "LC-AQ8", [{"kind": "circle", "at": [0, 0, 0], "radius": 50}])
    block = str((await data(ctx, draw.autocad_insert_block(block_name="LC-AQ8", position=[500, 0])))["handle"])
    out = await data(ctx, hyperlinks.autocad_hyperlinks(handles=[block], url=pdf, description="Data sheet"))
    expect(out.get("changed") == 1, f"the first link answered {str(out)[:160]}")
    first = await links_of(ctx, block)
    expect(first == [[pdf, "Data sheet"]], f"the block carries {first}, not {pdf} with 'Data sheet'")
    out = await data(ctx, hyperlinks.autocad_hyperlinks(handles=[block], url=site))
    expect(out.get("changed") == 1, f"the second link answered {str(out)[:160]}")
    second = await links_of(ctx, block)
    expect([link[0] for link in second] == [site], f"the block carries {second}, not only {site}")
    await lc.by_hand_undo(ctx)
    expect(await lc.exists(block) and await lc.exists(keeps), "the Ctrl+Z took the block or the line with it")
    back = await links_of(ctx, block)
    expect(back == first, f"after one Ctrl+Z the block carries {back}, not {first}")
    return (f"the block carried {pdf} with 'Data sheet', then only {site}, and one Ctrl+Z put the first back, all read from the object. "
            "The hover text and Ctrl+click opening the PDF were not looked at")


def _ink_box(seen: Shot, low: list[float], high: list[float]) -> list[float]:
    """Where the drawn part lies in the underlay from low to high, as shares of its width and height.

    Its outer 2% is left out: AutoCAD can draw the underlay's own frame there, round a PDF and
    not round a DWF (PDFFRAME, DWFFRAME). The picture has another shape than the sheet, so it is
    cut to the sheet first.
    """
    columns = slice(max(0, round((low[0] - seen.left) * seen.each)), round((high[0] - seen.left) * seen.each))
    rows = slice(max(0, round((seen.top - high[1]) * seen.each)), round((seen.top - low[1]) * seen.each))
    seen.dark = seen.dark[rows, columns]
    tall, wide = seen.dark.shape
    x, y = max(2, wide // 50), max(2, tall // 50)
    seen.dark = seen.dark[y:-y, x:-x]
    tall, wide = seen.dark.shape
    across, down = seen.dark.any(axis=0).nonzero()[0], seen.dark.any(axis=1).nonzero()[0]
    expect(len(across) and len(down), "nothing shows in the picture of the sheet")
    return [round(float(share), 3) for share in (across[0] / wide, across[-1] / wide, down[0] / tall, down[-1] / tall)]


@closes_what_it_opens
async def aq10_a_dwf_of_a_sheet_shows_what_its_pdf_shows(ctx: Context) -> str:
    folder, name = _folder(ctx), "LC-AQ10"
    await lc.fresh(ctx, "lc-aq10.dwg")
    await sheet(ctx, name, "A3")
    await _to_tab(ctx, name)
    await drawn(ctx, {"type": "rectangle", "corner1": [20, 20], "corner2": [380, 260]}, space="paper")
    # The title block. The frame lies off the middle of the sheet, so a turned or mirrored page moves it.
    await flat_solid(ctx, [280, 30], [370, 70], name)
    before = await lc.page_setups(ctx, [name])
    files = [folder / "lc-aq10.dwf", folder / "lc-aq10.pdf"]
    for path in files:
        out = await data(ctx, document.autocad_export(path=str(path), area="layout", scale="1:1"))
        expect(out.get("exported") is True and lc.file_stamp(path), f"no {path.suffix} was written: {str(out)[:160]}")
    after = await lc.page_setups(ctx, [name])
    expect(after == before, f"the sheet's page setup was {before[name]} and is {after[name]}")
    head = files[0].read_bytes()[:14]
    expect(head.startswith(b"(DWF V06.00)PK"), f"the file is not a DWF 6 package: it starts {head!r}")
    await _to_tab(ctx, "Model")
    seen = []
    for path in files:
        made = await data(ctx, xrefs.autocad_attach_underlay(path=str(path), insertion=[0, 0]))
        low, high = await _box(ctx, str(made["handle"]))
        shown = await shot(ctx, low, high)
        await lc.by_hand_erase(ctx, str(made["handle"]))
        seen.append((_ink_box(shown, low, high), (high[0] - low[0]) / (high[1] - low[1]), float(shown.dark.mean())))
    (dwf, shape, dark), (pdf, pdf_shape, pdf_dark) = seen
    worst = max(abs(a - b) for a, b in zip(dwf, pdf, strict=True))
    expect(worst < 0.02 and abs(shape / pdf_shape - 1) < 0.02, f"the frame lies at {dwf} in the DWF and at {pdf} in the PDF (sheets {shape:.3f} and {pdf_shape:.3f})")
    expect(abs(dark - pdf_dark) < 0.02, f"{dark:.1%} of the DWF is dark, and {pdf_dark:.1%} of the PDF")
    return (f"a DWF 6 file of {files[0].stat().st_size:,} bytes; attached in AutoCAD its frame and title block lie where the PDF's do "
            f"(within {worst:.1%} of the sheet); the page setup is unchanged. Not looked at: Autodesk Viewer or Design Review, and Publish off")


@closes_what_it_opens
async def aq15_a_location_goes_with_ctrl_z_and_the_line_stays(ctx: Context) -> str:
    await lc.fresh(ctx)
    keeps = await lc.by_hand_line([0, 0], [100, 0])
    line = await lc.by_hand_line([0, 500], [100, 500])
    was = await settings(ctx, "LATITUDE", "LONGITUDE")
    out = await data(ctx, geo_location.autocad_geo_location(latitude=25.29, longitude=51.53))
    expect(out.get("made") is True, f"made is {out.get('made')}: {str(out)[:160]}")
    placed = await settings(ctx, "LATITUDE", "LONGITUDE")
    expect(near(placed["LATITUDE"], 25.29, 1e-4) and near(placed["LONGITUDE"], 51.53, 1e-4), f"the drawing's place reads {placed}")

    async def no_place() -> bool:
        return (await data(ctx, geo_location.autocad_get_geo_location())).get("located") is False

    count = await _presses(ctx, no_place, line, "the location")
    back = await settings(ctx, "LATITUDE", "LONGITUDE")
    expect(all(near(back[name], was[name], 1e-6) for name in was), f"LATITUDE and LONGITUDE read {back} after it, not {was}")
    more = await _presses(ctx, _gone(line), keeps, "the line drawn by hand")
    return (f"made true; the location went with {_times(count)}, LATITUDE and LONGITUDE are back to {was['LATITUDE']}, {was['LONGITUDE']} "
            f"and the line was still there; the line then went with {_times(more)}")


@closes_what_it_opens
async def aq16_undo_never_takes_only_the_split(ctx: Context) -> str:
    await lc.fresh(ctx)
    keeps = await lc.by_hand_line([0, 0], [100, 0])

    async def tiles() -> int:
        return int((await data(ctx, model_viewports.autocad_tiled_viewports())).get("tiles") or 0)

    async def split() -> None:
        out = await data(ctx, model_viewports.autocad_tiled_viewports(layout="two_vertical"))
        expect(await tiles() == 2, "the Model tab was not split in two")
        expect("Ctrl+Z does not take a split back" in str(out.get("note")), f"the answer does not say what Ctrl+Z does: {out.get('note')}")

    # AutoCAD puts no undo step down for a split made over COM: Ctrl+Z goes to the work before it.
    first = await lc.by_hand_line([0, 900], [100, 900])
    await split()
    count = await _presses(ctx, _gone(first), keeps, "the line drawn before the split")
    await data(ctx, model_viewports.autocad_tiled_viewports(layout="one"))
    expect(await tiles() == 1, "layout='one' did not put one viewport back")
    line = str((await data(ctx, draw.autocad_draw_line(start=[0, 500], end=[100, 500])))["handle"])
    await split()
    raw = await do(ctx, activity.autocad_undo_last())
    there, now = await lc.exists(line), await tiles()
    expect(now == 2, f"autocad_undo_last left {now} viewport(s) and the line {'there' if there else 'gone'}: it undid the split")
    if str(body(raw)).startswith("Error:"):
        said = lc.refusal(raw)
        expect(there, f"it refused ('{said[:140]}'), and the line is gone")
        expect("nothing was changed" in said.lower(), f"the refusal does not say nothing was changed: {said[:200]}")
        how = f"refused, with the line and the split both there: '{said[:170]}'"
    else:
        expect(not there, f"it says the change was undone, and the line is there: {str(body(raw))[:160]}")
        how = "took the line away and left the split"
    expect(await lc.exists(keeps), "the line drawn by hand before is gone")
    return f"by hand {_times(count)} after a split took the line drawn before it, as the answer says; layout='one' puts one viewport back. After a line and a split autocad_undo_last {how}. The palette's Undo was not pressed"


@closes_what_it_opens
async def aq17_a_job_with_nothing_to_do_and_ctrl_z(ctx: Context) -> str:
    await lc.fresh(ctx)
    keeps = await lc.by_hand_line([0, 0], [100, 0])
    line = await lc.by_hand_line([0, 500], [100, 500])
    before = lc.addin_log_lines()
    out = await data(ctx, tables.autocad_update_table_links())
    expect(not out.get("updated"), f"a drawing with no table says it updated {out.get('updated')}")
    log = lc.addin_log_lines()
    new = log[len(before):] if log[:len(before)] == before else log  # another day's log began meanwhile
    said = [row for row in new if "touched nothing: aborted, no undo step" in row]
    expect(said, f"the plug-in's log does not say it touched nothing; its new lines: {' / '.join(new)[-200:] or 'none'}")
    count = await _presses(ctx, _gone(line), keeps, "the line drawn by hand")
    return f"the log says '{said[-1][-90:]}'; the line drawn by hand then went with {_times(count)}. The Undo drop-down was not looked at"


# ---------------------------------------------------------------------------
# AW, AX - AutoLISP that fails or leaves a command open
# ---------------------------------------------------------------------------


def leaves_autocad_free(row: Callable[[Context], Awaitable[str]]) -> Callable[[Context], Awaitable[str]]:
    """In a new drawing of its own; however the row ends, no command is left open for the next one."""

    @closes_what_it_opens
    @wraps(row)
    async def run(ctx: Context) -> str:
        await lc.fresh(ctx)
        try:
            said = await row(ctx)
        except BaseException:
            await out_of_commands(ctx)
            raise
        left = await out_of_commands(ctx)
        expect(not left, f"AutoCAD was left inside {left}; the runner pressed Esc")
        return said

    return run


async def _run_lisp(ctx: Context, expression: str) -> dict[str, Any]:
    return await data(ctx, advanced.autocad_run_lisp(expression=expression))


async def _still_answers(ctx: Context) -> None:
    left = await out_of_commands(ctx)
    expect(not left, f"AutoCAD was left inside {left}; the runner pressed Esc")
    again = await _run_lisp(ctx, "(+ 20 3)")
    expect(again.get("result") == "23", f"the next call answered {again.get('result')!r}, not 23")


@leaves_autocad_free
async def aw5_an_open_camera_command_is_cancelled(ctx: Context) -> str:
    snaps = 4133  # end, centre, intersection and extension, running
    was = await lc.by_hand_variable(ctx, "OSMODE", snaps)
    try:
        out = await _run_lisp(ctx, '(command "_.CAMERA" "0,0,0" "1,1,1")')
        expect(str(out.get("cancelled_command")).upper() == "CAMERA", f"cancelled_command is {out.get('cancelled_command')}: {str(out)[:160]}")
        await _still_answers(ctx)
        now = (await settings(ctx, "OSMODE"))["OSMODE"]
        expect(now == snaps, f"OSMODE is {now}, not {snaps}")
    finally:
        await lc.by_hand_variable(ctx, "OSMODE", was)
    return f"cancelled_command CAMERA; AutoCAD was free, the next call answered, OSMODE stayed {snaps}"


@leaves_autocad_free
async def aw6_an_error_with_a_line_command_open(ctx: Context) -> str:
    out = await _run_lisp(ctx, '(progn (command "_.LINE" "0,0") (car 5))')
    error, note = str(out.get("lisp_error") or ""), str(out.get("note") or "")
    expect(error, f"no lisp_error came back: {str(out)[:200]}")
    expect(str(out.get("cancelled_command")).upper() == "LINE", f"cancelled_command is {out.get('cancelled_command')}, not LINE")
    expect(error in note and "LINE" in note, f"the note does not say both: {note[:200]}")
    await _still_answers(ctx)
    expect(await lc.objects(ctx) == 0, "a line was drawn")
    return f"lisp_error '{error}' and cancelled_command LINE, both in the note; AutoCAD was free and the next call answered"


@leaves_autocad_free
async def aw7_a_form_autolisp_may_not_read(ctx: Context) -> str:
    first = await _run_lisp(ctx, "(+ 1 2)")
    expect(first.get("result") == "3", f"(+ 1 2) answered {first.get('result')!r}")
    raw = await do(ctx, advanced.autocad_run_lisp(expression="(setq a '(1 . 2 3))"))
    if str(body(raw)).startswith("Error:"):
        how = f"refused: '{lc.refusal(raw)[:140]}'"
    else:
        out = lc.parse(raw)
        expect(str(out.get("result")) != "3", "it answered 3, the result of the call before it")
        if out.get("lisp_error"):
            how = f"lisp_error '{out['lisp_error']}'"
        elif out.get("timed_out"):
            how = "timed_out true"
        else:
            how = f"the value {str(out.get('result'))[:60]!r}, so AutoLISP does read this form"
    await out_of_commands(ctx, always=True)  # a reader still waiting for a bracket would take the next call's code
    await _still_answers(ctx)
    return f"after (+ 1 2) = 3 the form '(1 . 2 3) came back with {how}, never the 3 of the call before; the next call answered"


@leaves_autocad_free
async def aw8_an_error_handler_of_the_offices_own(ctx: Context) -> str:
    await _run_lisp(ctx, "(setq heron-h nil *error* (lambda (m) (setq heron-h m)))")
    out = await _run_lisp(ctx, "(car 5)")
    expect(out.get("lisp_error"), f"no lisp_error came back: {str(out)[:200]}")
    # The bare name the row gives is refused as no whole form, so it is asked for inside one.
    held = (await _run_lisp(ctx, "(progn heron-h)")).get("result")
    kept = (await _run_lisp(ctx, "(if *error* 1 0)")).get("result")
    ran = "the handler did not run (heron-h is nil)" if held == "nil" else f"the handler RAN: heron-h is {str(held)[:80]}"
    still = "still set" if kept == "1" else "no longer set"
    return f"lisp_error '{out['lisp_error']}'; {ran}; *error* is {still} after it. In a drawing of its own, so no other drawing has this handler"


PDF_SETTINGS = ("PDFIMPORTFILTER", "PDFIMPORTMODE", "FILEDIA", "OSMODE", "AUNITS", "ANGBASE", "ANGDIR")
# Page 1 is square and page 2 twice as wide as high, so the box says which page came in.
AW10_PAGES = (
    (612, 612, "2 w 100 100 300 300 re S"),
    (612, 432, "2 w 100 100 400 200 re S 100 200 m 500 200 l S 0 g 150 120 50 50 re f BT /F1 24 Tf 250 240 Td (AHU 01) Tj ET"),
)


@leaves_autocad_free
async def aw10_a_pdf_page_imports_as_before(ctx: Context) -> str:
    pdf, layer = write_pdf(_folder(ctx) / "lc-aw10.pdf", *AW10_PAGES), "LC-AW10-PDF"
    keeps = await lc.by_hand_line([0, 0], [100, 0])
    before, was = await lc.objects(ctx), await settings(ctx, *PDF_SETTINGS)
    out = await data(ctx, pdf_import.autocad_import_pdf(path=str(pdf), page=2, insertion=[1000, 1000], scale=1, layer=layer))
    count = out.get("imported")
    now = await lc.objects(ctx)
    expect(count and now == before + count, f"it says {count} imported, and the drawing has {now - before} more objects")
    expect(sum((out.get("by_type") or {}).values()) == count, f"by_type {out.get('by_type')} does not add up to {count}")
    low, high = (out.get("box") or {}).get("min"), (out.get("box") or {}).get("max")
    expect(low and high, "it gives no box for what came in")
    wide, tall = high[0] - low[0], high[1] - low[1]
    each = wide / 400  # drawing units to a point of the page
    expect(near(wide / tall, 2, 0.05), f"what came in is {wide:.2f} x {tall:.2f}, not page 2's frame, twice as wide as high")
    expect(all(near(low[i] - 1000, 100 * each, 3 * each) for i in (0, 1)), f"the frame starts at {low}, not 100 points in from 1000,1000")
    after = await settings(ctx, *PDF_SETTINGS)
    expect(after == was, f"the settings were {was} and are {after}")
    facts = [await lc.read_props(handle, ["Layer"]) for handles in (await by_kind(ctx)).values() for handle in handles if handle != keeps]
    expect(facts and all(fact.get("Layer") == layer for fact in facts), f"not everything is on {layer}: {facts[:4]}")
    await lc.by_hand_undo(ctx)
    left = await lc.objects(ctx)
    expect(left == before and await lc.exists(keeps), f"one Ctrl+Z left {left} objects, not the {before} from before")
    expect(await layer_facts(ctx, layer) is None, f"one Ctrl+Z left the layer {layer}")
    return (f"page 2 came in at 1000,1000 as {count} objects ({out['by_type']}) on {layer}, one point of the page {each:.5f} units; "
            "the seven settings are as before, and one Ctrl+Z took all of it and the layer. A PDF the runner wrote, with a standard font, not an embedded TrueType one")


def _reasons(report: dict[str, Any]) -> dict[str, tuple[int, str]]:
    return {str(row.get("reason")): (int(row.get("count") or 0), str(row.get("what_to_do"))) for row in report.get("failures") or []}


@leaves_autocad_free
async def ax7_an_unknown_outcome_is_never_answered_with_try_again(ctx: Context) -> str:
    before = _reasons(await data(ctx, explain.autocad_gaps(days=1)))
    raw = await do(ctx, advanced.autocad_run_lisp(expression="(car 5)"))
    line = lc.first_line(raw)
    expect(line.startswith("OUTCOME UNKNOWN"), f"the job's first line is '{line[:120]}', not OUTCOME UNKNOWN")
    after = _reasons(await data(ctx, explain.autocad_gaps(days=1)))
    more = [(reason, advice) for reason, (count, advice) in after.items() if count > before.get(reason, (0, ""))[0]]
    expect(len(more) == 1, f"the report counts more of {[reason for reason, _ in more]}, not of one reason")
    reason, advice = more[0]
    expect("drawing" in advice.lower(), f"the advice for {reason} does not say to look at the drawing: {advice}")
    expect("press esc" not in advice.lower(), f"the advice for {reason} says to press Esc: {advice}")
    return f"an AutoLISP error ended OUTCOME UNKNOWN; autocad_gaps counts it under {reason} and says: '{advice}'. After a discarded job (AX3) it was not tried"


# ---------------------------------------------------------------------------
# AT - a layer standard from a CSV, for one call
# ---------------------------------------------------------------------------

AT_HEAD = "layer,color,linetype,lineweight,plot,description,replaces,required"
NOT_OFFICE = ("The CSV was named by its path; loading it as the office's own standard (layer_standard='office') was not tried, "
              "because that writes the modeller's file")


def _csv(ctx: Context, name: str, *rows: str, encoding: str = "utf-8-sig") -> Path:
    path = _folder(ctx) / name
    path.write_bytes("\r\n".join((AT_HEAD, *rows, "")).encode(encoding))
    return path


@closes_what_it_opens
async def at2_a_plain_csv_keeps_accents_and_the_degree_sign(ctx: Context) -> str:
    await lc.fresh(ctx)
    layer, words = "LC-AT2-DUCT", "Gaine soufflée, coude 45°, Ø250"
    path = _csv(ctx, "lc-at2.csv", f'{layer},3,Continuous,0.35,yes,"{words}",,', encoding="cp1252")
    await lc.by_hand_layer(ctx, layer)
    await drawn(ctx, {"type": "line", "start": [0, 0], "end": [100, 0], "layer": layer})
    await data(ctx, convert.autocad_remap_layers(layer_standard=str(path), dry_run=False))
    got = (await layer_facts(ctx, layer) or {}).get("description")
    expect(got == words, f"the layer's description reads {got!r}, not {words!r}")
    found = (await data(ctx, standards.autocad_check_standards(layer_standard=str(path), flag_extra=False))).get("findings")
    expect(found == [], f"the check still finds {found}")
    return (f"a CSV in Windows' own letters, as Excel's plain CSV is, gave the layer the description {words!r} exactly, and the check agrees. "
            f"The CSV was written by the runner, not saved from Excel. {NOT_OFFICE}")


@closes_what_it_opens
async def at4_each_finding_is_a_layer_that_differs(ctx: Context) -> str:
    await lc.fresh(ctx)
    names = {name: f"LC-AT4-{name}" for name in ("RIGHT", "COLOUR", "WEIGHT", "PLOT", "WORDS", "GONE", "EXTRA")}
    path = _csv(ctx, "lc-at4.csv", *[f"{names[name]},3,Continuous,0.35,yes,Supply duct,,yes" for name in names if name != "EXTRA"])
    right = {"color": 3, "lineweight": 35, "plot": True, "description": "Supply duct"}
    wrong = {"RIGHT": {}, "COLOUR": {"color": 1}, "WEIGHT": {"lineweight": 18}, "PLOT": {"plot": False}, "WORDS": {"description": "Return duct"}, "EXTRA": {}}
    for name, change in wrong.items():
        await layer_as(ctx, names[name], **{**right, **change})
    out = await data(ctx, standards.autocad_check_standards(layer_standard=str(path)))
    source = str((out.get("layer_standard") or {}).get("source"))
    expect(str(path) in source, f"the source reads '{source}', not the CSV")
    got = {str(row.get("layer")): (str(row.get("rule")), str(row.get("detail"))) for row in out.get("findings") or []}
    want = {names["COLOUR"]: "colour 1", names["WEIGHT"]: "lineweight", names["PLOT"]: "does not plot", names["WORDS"]: "Return duct",
            names["GONE"]: "does not have it", names["EXTRA"]: "does not list it"}
    expect(set(got) == set(want), f"it finds {sorted(got)}, not {sorted(want)}")
    for layer, words in want.items():
        rule, detail = got[layer]
        # A layer with one thing different has one part in its detail.
        expect(words in detail and (rule != "layer_standard_differs" or ";" not in detail), f"{layer} is said to have: {detail}")
    expect(out.get("passed") is False, f"passed is {out.get('passed')}")
    return f"six findings, each the one thing that was made different (colour, lineweight, plot, description, a missing layer, one not listed); the right layer has none; the source names the CSV. {NOT_OFFICE}"


@closes_what_it_opens
async def at6_a_remap_moves_only_what_is_on_old_layers(ctx: Context) -> str:
    await lc.fresh(ctx)
    old, new, kept = "LC-AT6-MECH-DUCT", "LC-AT6-HVAC-DUCT", "LC-AT6-MECH-DUCT-IDEN"
    path = _csv(ctx, "lc-at6.csv", f"{new},4,Continuous,0.50,yes,Supply air duct,LC-AT6-MECH-DUCT*,", "LC-AT6-*-IDEN,2,,,,,,")
    on = [old, new, kept, "0", old]
    lines = await drawn(ctx, *({"type": "line", "start": [0, 100 * n], "end": [100, 100 * n], "layer": layer} for n, layer in enumerate(on)))
    keeps = await lc.by_hand_line([0, 900], [100, 900])

    async def layers_now() -> list[Any]:
        return [(await lc.read_props(handle, ["Layer"])).get("Layer") for handle in lines]

    was = await layer_facts(ctx, new)
    plan = await data(ctx, convert.autocad_remap_layers(layer_standard=str(path)))
    moves = sorted(str(move.get("handle")) for move in plan.get("moves_sample") or [])
    expect(plan.get("dry_run") is True and moves == sorted([lines[0], lines[4]]), f"the dry run would move {moves}, not the two lines on {old}")
    expect(await layers_now() == on and await layer_facts(ctx, new) == was, "the dry run changed the drawing")
    out = await data(ctx, convert.autocad_remap_layers(layer_standard=str(path), dry_run=False))
    expect(out.get("moved") == 2 and not out.get("failed"), f"it says {out.get('moved')} moved, failed {out.get('failed')}")
    now = await layers_now()
    expect(now == [new, new, kept, "0", new], f"the five lines are on {now}")
    facts = await layer_facts(ctx, new)
    want = {"color": 4, "linetype": "Continuous", "lineweight": 50, "plot": True, "description": "Supply air duct"}
    expect(facts == want, f"{new} reads {facts}, not {want}")
    await lc.by_hand_undo(ctx)
    expect(await layers_now() == on, f"after one Ctrl+Z the lines are on {await layers_now()}")
    expect(await layer_facts(ctx, new) == was and await lc.exists(keeps), f"after one Ctrl+Z {new} reads {await layer_facts(ctx, new)}, not {was}")
    return (f"the dry run and the run moved only the two lines on the old layer; the ones on {new}, on layer 0 and on a layer a pattern row covers "
            f"(which the old name's * also fits) stayed; the layer got the CSV's values, and one Ctrl+Z put all of it back. {NOT_OFFICE}")


# ---------------------------------------------------------------------------
# AV, AJ - a sheet's view, and another drawing coming to the front
# ---------------------------------------------------------------------------

AV5_VIEW = (
    "(if (entmake (list '(0 . \"VIEW\") '(100 . \"AcDbSymbolTableRecord\") '(100 . \"AcDbViewTableRecord\") '(2 . \"DETAIL-A\") "
    "'(70 . 1) '(40 . 100.0) '(10 200.0 150.0) '(41 . 160.0) '(11 0.0 0.0 1.0) '(12 0.0 0.0 0.0) '(42 . 50.0) '(43 . 0.0) "
    "'(44 . 0.0) '(50 . 0.0) '(71 . 0) '(281 . 0) '(72 . 0))) 1 0)"
)
# Its name, the paper space mark (70), height, middle and width: an answer holds at most 460 characters.
AV5_READ = """(mapcar (function (lambda (c) (assoc c (tblsearch "VIEW" "DETAIL-A")))) '(2 70 40 10 41))"""


@closes_what_it_opens
async def av5_a_view_of_a_sheet_is_not_replaced(ctx: Context) -> str:
    await lc.fresh(ctx)
    made = await _lisp(ctx, AV5_VIEW)
    before = await _lisp(ctx, AV5_READ)
    if made != "1" or not re.search(r"\(70 \. 1\)", before):
        raise Refused(f"the runner could not make a view of paper space, so there was nothing to try: {before[:120]}")
    said = []
    for asked in ({"corner1": [0, 0], "corner2": [100, 50]}, {"from_screen": True}):
        raw = await do(ctx, views.autocad_save_view(name="DETAIL-A", replace=True, **asked))
        words = refused(raw, "is a view of a layout (a sheet)", f"replacing the sheet's view with {sorted(asked)}")
        expect("nothing was changed" in words.lower(), f"the refusal does not say nothing was changed: {words[:200]}")
        said.append(words)
        now = await _lisp(ctx, AV5_READ)
        expect(now == before, f"the view reads {now[:160]}, not {before[:160]}")
    listed = [view.get("name") for view in (await data(ctx, views.autocad_list_views())).get("views") or []]
    expect("DETAIL-A" in listed, f"autocad_list_views lists {listed}, not DETAIL-A")
    return f"refused with two corners and from the screen: '{said[0][:150]}'; DETAIL-A is still listed and reads as before. The view was made by AutoLISP, not with VIEW, New, and no sheet viewport uses it"


@closes_what_it_opens
async def aj8_another_drawing_in_front_stops_a_sequence(ctx: Context) -> str:
    other = await lc.fresh(ctx, "lc-aj8-b.dwg")
    ours = await lc.fresh(ctx, "lc-aj8-a.dwg")
    lines = [{"type": "line", "start": [0, 10 * n], "end": [1000, 10 * n]} for n in range(500)]
    steps = [{"tool": "autocad_batch_draw", "args": {"operations": [{**line, "layer": f"LC-AJ8-{step}"} for line in lines]}} for step in range(1, 7)]
    lc.all_tools()
    running = asyncio.create_task(do(ctx, sequence.autocad_sequence(steps=steps)))
    try:
        for _ in range(600):
            if running.done():
                raise Refused("the sequence was over before the other drawing could be brought to the front; run the row again")
            if await lc.has_layer(ctx, "LC-AJ8-2"):
                break
            await asyncio.sleep(0.02)
        await lc.bring_forward(ctx, other)
        out = lc.parse(await asyncio.wait_for(running, 25))
    finally:
        if not running.done():
            running.cancel()
            with suppress(asyncio.CancelledError, Exception):
                await running
    ran, words = int(out.get("ran") or 0), json.dumps(out)
    if ran == 6:
        raise Refused("all six steps had been sent before the other drawing came to the front; run the row again")
    between, inside = "drawing in front changed after step" in words, "none of this input" in words
    plugins = "lc-aj8-b.dwg is in front now" in words and "was not sent to AutoCAD" in words  # the plug-in saw it first
    expect(between or inside or plugins, f"it stopped after {ran} steps and does not say the drawing in front changed: {words[-600:]}")
    stray = [await lc.objects(ctx), [name for name in await lc.names_in(ctx, "Layers") if name.startswith("LC-AJ8")]]
    expect(stray == [0, []], f"the other drawing has {stray[0]} objects and the layers {stray[1]}")
    await lc.bring_forward(ctx, ours)
    got = await lc.objects(ctx)
    # A step stopped between two pieces of its own input leaves the pieces before it.
    most = 500 * ran if between else 500 * (ran + 1)
    expect(500 * ran <= got <= most, f"{ran} steps ran, and its own drawing has {got} lines, not {500 * ran}")
    how = str(out.get("hint"))[:170] if between else "a step's input was refused, so none of it was typed"
    return f"stopped after step {ran} of 6: '{how}'; {got} lines in its own drawing, no object and no new layer in the other one"


# ---------------------------------------------------------------------------
# AD - underlays, clips and eTransmit
# ---------------------------------------------------------------------------

INCH = {"inches": 1 / 72, "millimetres": 25.4 / 72}  # one point of a PDF page


@closes_what_it_opens
async def ad3_a_picture_a_pdf_page_and_a_dwf_come_in_as_asked(ctx: Context) -> str:
    folder, name = _folder(ctx), "LC-AD3"
    await lc.fresh(ctx, "lc-ad3.dwg")
    await sheet(ctx, name, "A3")
    await _to_tab(ctx, name)
    await drawn(ctx, {"type": "rectangle", "corner1": [20, 20], "corner2": [380, 260]}, space="paper")
    dwf = folder / "lc-ad3.dwf"
    await data(ctx, document.autocad_export(path=str(dwf), area="layout", scale="1:1"))
    await _to_tab(ctx, "Model")
    keeps = await lc.by_hand_line([0, -500], [100, -500])
    at = [5000.0, 3000.0]

    async def attach(path: Path, layer: str, **asked: Any) -> tuple[str, dict[str, Any]]:
        out = await data(ctx, xrefs.autocad_attach_underlay(path=str(path), insertion=at, layer=layer, **asked))
        handle = str(out["handle"])
        on = (await lc.read_props(handle, ["Layer"])).get("Layer")
        expect(on == layer, f"{path.name} is on {on}, not {layer}")
        return handle, out

    handle, _ = await attach(black_png(folder / "lc-ad3.png", 64, 32), "LC-AD3-PNG", width=42000)
    size = await lc.read_props(handle, ["ImageWidth", "ImageHeight"])
    expect(near(size.get("ImageWidth"), 42000, 0.01) and near(size.get("ImageHeight"), 21000, 0.01), f"the picture is {size}, not 42000 x 21000")
    await _one_press(ctx, handle, keeps, "the picture")

    # Page 1 is square and page 2 twice as wide as high: turned 90 degrees it stands up, left of the point.
    pdf = write_pdf(folder / "lc-ad3.pdf", black_page(3000, 3000), black_page(4000, 2000))
    handle, _ = await attach(pdf, "LC-AD3-PDF", page="2", scale=2, rotation=90)
    low, high = await _box(ctx, handle)
    wide, tall = high[0] - low[0], high[1] - low[1]
    unit = next((unit for unit, point in INCH.items() if abs(tall / (2 * 4000 * point) - 1) < 0.005), None)
    expect(near(tall / wide, 2, 0.01), f"the page shown is {wide:.1f} x {tall:.1f}, not page 2 stood on end")
    expect(unit, f"page 2 is {tall:.2f} long at scale 2: neither inches ({8000 / 72:.2f}) nor millimetres ({8000 / 72 * 25.4:.2f})")
    slack = tall / 200
    expect(near(high[0], at[0], slack) and near(low[1], at[1], slack), f"its corner is at {high[0]:.2f},{low[1]:.2f}, not {at}")
    await _one_press(ctx, handle, keeps, "the PDF page")

    handle, out = await attach(dwf, "LC-AD3-DWF")
    low, high = await _box(ctx, handle)
    shape = (high[0] - low[0]) / (high[1] - low[1])
    expect(near(shape, 420 / 297, 0.05), f"the DWF sheet is {shape:.3f} times as wide as high, not an A3")
    await _one_press(ctx, handle, keeps, "the DWF sheet")
    return (f"the picture is 42000 x 21000; page 2 of the PDF stands at the point asked, turned 90 degrees and twice its printed size in {unit}; the DWF "
            f"without a page took '{out.get('page') or 'its first sheet, not named'}'; each on its layer and gone with one Ctrl+Z. A DGN was not tried: there is no such file here")


@closes_what_it_opens
async def ad4_a_clipped_picture_shows_only_inside(ctx: Context) -> str:
    await lc.fresh(ctx)
    png = black_png(_folder(ctx) / "lc-ad4.png", 64, 32)
    out = await data(ctx, xrefs.autocad_attach_underlay(path=str(png), insertion=[0, 0], width=2000))
    handle, inside = str(out["handle"]), (520, 270, 1480, 730)
    outside = ((20, 20, 480, 980), (1520, 20, 1980, 980), (520, 20, 1480, 230), (520, 770, 1480, 980))

    async def whole(when: str) -> None:
        seen = await shot(ctx, [-100, -100], [2100, 1100])
        _shows(seen.share(20, 20, 1980, 980), f"the whole picture {when}")

    await whole("before the clip")
    made = await data(ctx, xrefs.autocad_clip_reference(handle=handle, corners=[[500, 250], [1500, 750]]))
    expect(made.get("clipped") is True, f"the clip answered {str(made)[:140]}")
    seen = await shot(ctx, [-100, -100], [2100, 1100])
    _shows(seen.share(*inside), "the picture inside the rectangle")
    for part in outside:
        _hidden(seen.share(*part), f"the picture outside the rectangle, at {part}")
    gone = await data(ctx, xrefs.autocad_clip_reference(handle=handle, remove=True))
    expect(gone.get("clipped") is False, f"taking the clip off answered {str(gone)[:140]}")
    await whole("after the clip came off")
    return "measured in three previews: the whole picture, then only the inside of 500,250 to 1500,750, then the whole picture again"


@closes_what_it_opens
async def ad5_an_xref_is_clipped_to_a_polyline_with_an_arc(ctx: Context) -> str:
    folder = _folder(ctx)
    child = await lc.fresh(ctx, "lc-ad5-ref.dwg")
    await flat_solid(ctx, [0, 0], [2000, 1000])
    await lc.save_active(ctx)
    await lc.close_drawing(ctx, child)
    await lc.fresh(ctx)
    out = await data(ctx, xrefs.autocad_attach_xref(path=str(folder / child), name="LC-AD5", insertion=[5000, 2000], scale=2, rotation=30))
    turn = math.radians(30)  # the middle of the xref, 1000,500 in its own drawing
    x = 5000 + 2 * (1000 * math.cos(turn) - 500 * math.sin(turn))
    y = 2000 + 2 * (1000 * math.sin(turn) + 500 * math.cos(turn))
    # A square with half a circle of radius 400 on its right side, all of it on the xref.
    corners = [[x - 400, y - 400], [x + 400, y - 400], [x + 400, y + 400], [x - 400, y + 400]]
    (outline,) = await drawn(ctx, {"type": "polyline", "points": corners, "closed": True})
    await lc.by_hand_bulge(ctx, outline, 1, 1.0)
    slant = math.cos(math.radians(45))
    inside = {"the square": (x, y, 300), "the arc's middle": (x + 600, y, 100),
              "just inside the arc": (x + 400 + 370 * slant, y + 370 * slant, 10)}
    outside = {"just outside the arc": (x + 400 + 430 * slant, y + 430 * slant, 10), "right of the arc": (x + 900, y, 50),
               "left of the square": (x - 550, y, 100), "above the square": (x, y + 550, 100)}
    window = [x - 1000, y - 700], [x + 1000, y + 700]
    seen = await shot(ctx, *window, width_px=1000)
    for what, place in {**inside, **outside}.items():
        _shows(seen.at(*place), f"the xref before the clip, {what},")
    made = await data(ctx, xrefs.autocad_clip_reference(handle=str(out["handle"]), boundary=outline))
    expect(made.get("clipped") is True and int(made.get("points") or 0) > 8, f"the clip answered {str(made)[:140]}")
    seen = await shot(ctx, *window, width_px=1000)
    for what, place in inside.items():
        _shows(seen.at(*place), f"the clipped xref, {what},")
    for what, place in outside.items():
        _hidden(seen.at(*place), f"the clipped xref, {what},")
    return (f"at 5000,2000, scale 2, turned 30 degrees: the xref shows only inside the polyline, within 30 units of an arc of radius 400 "
            f"({made['points']} points). Measured in two previews; XCLIP's own Generate polyline was not used")


@closes_what_it_opens
async def ad6_a_turned_pdf_is_clipped_where_asked(ctx: Context) -> str:
    await lc.fresh(ctx)
    pdf = write_pdf(_folder(ctx) / "lc-ad6.pdf", black_page(4000, 2000))
    out = await data(ctx, xrefs.autocad_attach_underlay(path=str(pdf), insertion=[1000, 1000], scale=0.5, rotation=45))
    handle, slant = str(out["handle"]), math.cos(math.radians(45))
    low, high = await _box(ctx, handle)
    # Turned 45 degrees round its lower left corner, the page's height goes left of the point and its width right.
    tall, wide = (1000 - low[0]) / slant, (high[0] - 1000) / slant
    expect(tall > 0 and near(wide / tall, 2, 0.02) and near(low[1], 1000, tall / 100), f"the page spans {low} to {high}: not 2 to 1, turned 45 degrees at 1000,1000")
    x, y = 1000 + (wide - tall) / 2 * slant, 1000 + (wide + tall) / 2 * slant  # the page's middle
    half = (0.3 * tall, 0.2 * tall)
    along = 0.7 * wide * slant / 2
    outside = {"along the page to the right": (x + along, y + along), "along the page to the left": (x - along, y - along),
               "right of the rectangle": (x + 0.38 * tall, y), "above the rectangle": (x, y + 0.28 * tall)}
    window = [low[0], low[1]], [high[0], high[1]]

    async def whole(when: str) -> None:
        seen = await shot(ctx, *window)
        for what, place in {"in the middle": (x, y), **outside}.items():
            _shows(seen.at(*place, 0.03 * tall), f"the page {when}, {what},")

    await whole("before the clip")
    corners = [[x - half[0], y - half[1]], [x + half[0], y + half[1]]]
    made = await data(ctx, xrefs.autocad_clip_reference(handle=handle, corners=corners))
    expect(made.get("clipped") is True, f"the clip answered {str(made)[:140]}")
    seen, edge = await shot(ctx, *window), 0.02 * tall
    _shows(seen.share(x - half[0] + edge, y - half[1] + edge, x + half[0] - edge, y + half[1] - edge), "the page inside the rectangle, out to its corners,")
    for what, place in outside.items():
        _hidden(seen.at(*place, 0.03 * tall), f"the page {what}")
    gone = await data(ctx, xrefs.autocad_clip_reference(handle=handle, remove=True))
    expect(gone.get("clipped") is False, f"taking the clip off answered {str(gone)[:140]}")
    await whole("after the clip came off")
    return "a page turned 45 degrees at scale 0.5: the clip lies square on the rectangle asked in the drawing, not turned with the page, and the whole page shows again after remove. Measured in three previews"


@dataclass
class Project:
    host: str
    home: Path
    refs: Path
    ctb: str
    pdf_box: tuple[list[float], list[float]]


CHILD, GRAND, PICTURE, PAGE, INNER = "lc-child.dwg", "lc-grandchild.dwg", "lc-photo.png", "lc-page.pdf", "lc-inner.png"


async def _project(ctx: Context, row: str) -> Project:
    """A saved drawing with an xref that holds a drawing and a picture, a picture, a PDF, an SHX style and a .ctb; it is in front."""
    home, refs = _folder(ctx) / row / "job", _folder(ctx) / row / "elsewhere"
    for folder in (home, refs):
        folder.mkdir(parents=True, exist_ok=True)
    name = await lc.fresh(ctx, f"{row}/elsewhere/{GRAND}")
    await flat_solid(ctx, [400, 0], [700, 300])
    await lc.save_active(ctx)
    await lc.close_drawing(ctx, name)
    name = await lc.fresh(ctx, f"{row}/elsewhere/{CHILD}")
    await flat_solid(ctx, [0, 0], [300, 300])
    await data(ctx, xrefs.autocad_attach_xref(path=str(refs / GRAND)))
    await data(ctx, xrefs.autocad_attach_underlay(path=str(black_png(refs / INNER, 32, 32)), insertion=[1200, 0], width=300))
    await lc.save_active(ctx)
    await lc.close_drawing(ctx, name)
    host = await lc.fresh(ctx, f"{row}/job/lc-{row}.dwg")
    await data(ctx, xrefs.autocad_attach_xref(path=str(refs / CHILD)))
    await data(ctx, xrefs.autocad_attach_underlay(path=str(black_png(refs / PICTURE, 32, 32)), insertion=[800, 0], width=300))
    page = await data(ctx, xrefs.autocad_attach_underlay(path=str(write_pdf(refs / PAGE, black_page(1000, 1000))), insertion=[1600, 0]))
    box = await _box(ctx, str(page["handle"]))
    await sheet(ctx, "LC-SHEET", "A3")
    ctb = await dress(ctx, "LC-SHEET")
    await lc.save_active(ctx)
    return Project(host, home, refs, ctb, box)


async def _references(ctx: Context) -> list[dict[str, Any]]:
    """Every xref of the drawing in front, the nested ones too, each once: a row that is also inside another is left out."""
    found: list[dict[str, Any]] = []

    def take(rows: list[dict[str, Any]]) -> None:
        for row in rows:
            if not row.get("also_inside"):
                found.append(row)
                take(row.get("children") or [])

    take((await data(ctx, xrefs.autocad_xref_tree())).get("xrefs") or [])
    return found


async def _model_in_front(ctx: Context) -> None:
    def leave(doc: Any) -> None:
        doc.ActiveLayout = doc.Layouts.Item("Model")

    await lc._by_hand(ctx, "put model space in front", leave)


async def _all_found(ctx: Context, project: Project, pack: Path) -> None:
    """The packed drawing in front loads both xrefs from the pack, and every black square shows."""
    rows = await _references(ctx)
    expect(len(rows) == 2, f"the packed drawing has {len(rows)} xrefs, not the drawing and the one inside it")
    for row in rows:
        found = str(row.get("found_path") or "")
        there = os.path.normcase(os.path.realpath(os.path.dirname(found))) == os.path.normcase(os.path.realpath(pack))
        expect(row.get("status") == "loaded" and found and there,
               f"the xref {row.get('name')} is {row.get('status')}, from '{found}', not from the pack")
    low, high = project.pdf_box
    places = {"the xref": (150, 150, 100), "the xref inside it": (550, 150, 100), "the picture": (950, 150, 100), "the xref's own picture": (1350, 150, 100),
              "the PDF": ((low[0] + high[0]) / 2, (low[1] + high[1]) / 2, (high[0] - low[0]) / 4)}
    # The drawing was saved with its sheet in front, and a preview shows the space that is in front.
    await _model_in_front(ctx)
    seen = await shot(ctx, [-50, -50], [high[0] + 50, max(350, high[1] + 50)], width_px=1200)
    for what, place in places.items():
        _shows(seen.at(*place), what)


def _is_held(path: Path) -> bool:
    """Windows will not let the file be renamed: something has it open."""
    aside = path.with_name(path.name + ".lc")
    try:
        path.rename(aside)
        aside.rename(path)
    except OSError:
        return True
    return False


async def _move_away(folder: Path, to: Path) -> bool:
    """The project's folder under another name, all its drawings closed; True when its PDF had to stay.

    AutoCAD goes on holding a PDF after the drawing that showed it is closed. Then every other file is moved, and
    the row looks which PDF AutoCAD opens next. Any other file that stays is no failure of Heron's: not run.
    """
    for tries_left in range(5, -1, -1):  # AutoCAD lets go of a picture a moment after its drawing is closed
        try:
            await asyncio.to_thread(folder.rename, to)
            return False
        except OSError:
            if tries_left:
                await asyncio.sleep(0.5)
    left = []
    for path in sorted(p for p in folder.rglob("*") if p.is_file()):
        there = to / path.relative_to(folder)
        there.parent.mkdir(parents=True, exist_ok=True)
        try:
            await asyncio.to_thread(path.rename, there)
        except OSError:
            left.append(path.name)
    if set(left) - {PAGE}:
        raise Refused(f"Windows would not let these files of the project be moved away: {sorted(set(left) - {PAGE})}")
    return bool(left)


def _pdf_words(stayed: bool, pack: Path) -> str:
    """What is known of the PDF when the project's own could not be moved: AutoCAD holds the pack's copy open."""
    if not stayed:
        return ""
    expect(_is_held(pack / PAGE), "AutoCAD did not open the pack's PDF: the page it shows is the project's own, which could not be moved away")
    return " (the project's PDF stayed, since AutoCAD goes on holding it; it has the pack's own PDF open now)"


@closes_what_it_opens
async def ad10_a_pack_opens_where_the_project_is_not(ctx: Context) -> str:
    project = await _project(ctx, "ad10")
    out = await data(ctx, cleanup.autocad_etransmit())
    expect(not out.get("missing"), f"it says these are missing: {out.get('missing')}")
    pack = Path(str(out.get("pack")))
    expect(pack.suffix.lower() == ".zip" and pack.is_file(), f"there is no zip at {pack.name}")
    with zipfile.ZipFile(pack) as packed:
        names = packed.namelist()
        plain = {name.replace("\\", "/").rsplit("/", 1)[-1].lower() for name in names}
        want = {project.host.lower(), CHILD, GRAND, PICTURE, PAGE, INNER, "transmittal report.txt", "simplex.shx"}
        expect(want <= plain, f"the zip has no {sorted(want - plain)}; it holds {names}")
        expect(any(name.replace("\\", "/").lower().endswith(f"plotstyles/{project.ctb.lower()}") for name in names), f"the zip has no PlotStyles/{project.ctb}: {names}")
        office = _folder(ctx) / "ad10-other-office"
        packed.extractall(office)
    await lc.close_drawing(ctx, project.host)
    # The project's folder is not there any more, as on the other PC.
    stayed = await _move_away(project.refs.parent, _folder(ctx) / "ad10-away")
    (drawing,) = office.rglob(project.host)
    await lc.open_drawing(ctx, drawing)
    await lc.recheck()
    await _all_found(ctx, project, drawing.parent)
    pdf = _pdf_words(stayed, drawing.parent)
    return (f"the zip holds {len(names)} files: the drawing, both xrefs, two pictures, the PDF, simplex.shx, PlotStyles/{project.ctb} and the report; with the "
            f"project's folder moved away{pdf}, the unzipped drawing loads both xrefs from the pack and every picture, PDF and xref shows. "
            "A PNG, not a JPG; on this PC, which has the font and the .ctb itself, so finding those two on another PC was not looked at")


def _staging() -> set[str]:
    return {path.name for path in Path(tempfile.gettempdir()).glob("heron-etransmit-*")}


async def _saved_as(ctx: Context, handle: str) -> str:
    """The path a picture or an underlay has saved in the drawing."""
    return await _lisp(ctx, f'(cdr (assoc 1 (entget (cdr (assoc 340 (entget (handent "{handle}")))))))')


async def _saved_paths(ctx: Context) -> dict[str, str]:
    """What each reference of the drawing in front has saved as its path."""
    paths = {str(row.get("name")): str(row.get("saved_path")) for row in await _references(ctx)}
    kinds = await by_kind(ctx)
    for what, kind in (("picture", "AcDbRasterImage"), ("PDF", "AcDbPdfReference")):
        handles = kinds.get(kind) or []
        expect(len(handles) == 1, f"the drawing has {len(handles)} {what}(s), not 1")
        paths[what] = await _saved_as(ctx, handles[0])
    return paths


@closes_what_it_opens
async def ad14_a_pack_has_bare_names_and_the_original_is_untouched(ctx: Context) -> str:
    project = await _project(ctx, "ad14")
    before = await _saved_paths(ctx)
    short = [name for name, path in before.items() if not os.path.isabs(path)]
    if short:
        raise Refused(f"these are not saved with a full path, so the row has nothing to rewrite: {short}")
    await lc.save_active(ctx)  # AutoLISP's reads mark the drawing changed, and a pack is made of a saved one
    file = project.home / project.host
    stamp, staging, version = lc.file_stamp(file), _staging(), file.read_bytes()[:6]
    out = await data(ctx, cleanup.autocad_etransmit(as_zip=False))
    pack, paths = Path(str(out.get("pack"))), out.get("paths") or {}
    expect(pack.is_dir(), f"there is no folder at {pack.name}")
    expect(paths.get("rewritten") is True, f"paths.rewritten is {paths.get('rewritten')}: {str(paths.get('why'))[:160]}")
    left = _staging() - staging
    expect(not left, f"the working folder {sorted(left)} is left in the temporary folder")
    expect(lc.file_stamp(file) == stamp, "the original drawing's file was written")
    now = await _saved_paths(ctx)
    expect(now == before, f"the original's paths are {now}, not {before}")
    packed = pack / project.host
    expect(packed.is_file() and packed.read_bytes()[:6] == version, f"the packed drawing is not a {version!r} as the original")
    await lc.close_drawing(ctx, project.host)
    # Away with the first files: what the packed drawing shows can then only come from the pack.
    stayed = await _move_away(project.refs, _folder(ctx) / "ad14-away")
    await lc.open_drawing(ctx, packed)
    await lc.recheck()
    bare = await _saved_paths(ctx)
    long = {name: path for name, path in bare.items() if os.path.basename(path) != path}
    expect(not long, f"these saved paths in the pack are not bare file names: {long}")
    await _all_found(ctx, project, pack)
    pdf = _pdf_words(stayed, pack)
    return (f"paths.rewritten true; the packed {version.decode('ascii', 'replace')} drawing has {sorted(bare.values())} as saved paths, and with the first files moved away{pdf} "
            "everything loads from the pack, the xref's own picture too; the original's file and paths are unchanged and no working folder is left. Read from the drawing, not in the XREF palette. A PNG, not a JPG")


CHECKS: tuple[Check, ...] = (
    Check("AQ7", "AQ", "a split on a sheet is refused", aq7_a_split_on_a_sheet_is_refused),
    Check("AQ8", "AQ", "a second link replaces the first", aq8_a_second_link_replaces_the_first),
    Check("AQ10", "AQ", "a DWF of a sheet shows what its PDF shows", aq10_a_dwf_of_a_sheet_shows_what_its_pdf_shows, _PUBLISH),
    Check("AQ15", "AQ", "a location goes with Ctrl+Z, the line stays", aq15_a_location_goes_with_ctrl_z_and_the_line_stays),
    Check("AQ16", "AQ", "undo never takes only the split", aq16_undo_never_takes_only_the_split),
    Check("AQ17", "AQ", "a job with nothing to do, then Ctrl+Z", aq17_a_job_with_nothing_to_do_and_ctrl_z),
    Check("AW5", "AW", "an open CAMERA command is cancelled", aw5_an_open_camera_command_is_cancelled, _ADMIN),
    Check("AW6", "AW", "an error with a LINE command open", aw6_an_error_with_a_line_command_open, _ADMIN),
    Check("AW7", "AW", "a form AutoLISP may not read", aw7_a_form_autolisp_may_not_read, _ADMIN),
    Check("AW8", "AW", "an error handler of the office's own", aw8_an_error_handler_of_the_offices_own, _ADMIN),
    Check("AW10", "AW", "a PDF page imports as before", aw10_a_pdf_page_imports_as_before),
    Check("AX7", "AX", "an unknown outcome is never 'try again'", ax7_an_unknown_outcome_is_never_answered_with_try_again, _ADMIN),
    Check("AT2", "AT", "a plain CSV keeps accents and the degree sign", at2_a_plain_csv_keeps_accents_and_the_degree_sign),
    Check("AT4", "AT", "each finding is a layer that differs", at4_each_finding_is_a_layer_that_differs),
    Check("AT6", "AT", "a remap moves only what is on old layers", at6_a_remap_moves_only_what_is_on_old_layers),
    Check("AV5", "AV", "a view of a sheet is not replaced", av5_a_view_of_a_sheet_is_not_replaced, _ADMIN),
    Check("AJ8", "AJ", "another drawing in front stops a sequence", aj8_another_drawing_in_front_stops_a_sequence),
    Check("AD3", "AD", "a picture, a PDF page and a DWF come in as asked", ad3_a_picture_a_pdf_page_and_a_dwf_come_in_as_asked, _PUBLISH),
    Check("AD4", "AD", "a clipped picture shows only inside", ad4_a_clipped_picture_shows_only_inside),
    Check("AD5", "AD", "an xref is clipped to a polyline with an arc", ad5_an_xref_is_clipped_to_a_polyline_with_an_arc),
    Check("AD6", "AD", "a turned PDF is clipped where asked", ad6_a_turned_pdf_is_clipped_where_asked),
    Check("AD10", "AD", "a pack opens where the project is not", ad10_a_pack_opens_where_the_project_is_not, _PUBLISH),
    Check("AD14", "AD", "a pack has bare names, the original is untouched", ad14_a_pack_has_bare_names_and_the_original_is_untouched,
          _PUBLISH | _ADMIN),
)

BY_EYE: dict[str, str] = {}
