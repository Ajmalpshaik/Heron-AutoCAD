"""What a preview says when AutoCAD gives no extents, the picture is blank, or lights are on (D-163).

#345: PEXTMIN/PEXTMAX held no box for a full sheet, and the answer said "nothing
drawn" without asking the plug-in; a window far off a sheet came back white with
no word. #329: with the sun on, the answer never said that a preview is no render.
#319, #344: how long AutoCAD's plotter took for each picture is in the answer.
"""

from __future__ import annotations

import json
import struct
import zlib

import pytest
from test_preview_extents import PreviewDoc

from autocad_mcp.tools import document

NO_BOX = {"PEXTMIN": (1e20, 1e20, 1e20), "PEXTMAX": (-1e20, -1e20, -1e20)}
NO_MODEL_BOX = ((1e20, 1e20, 1e20), (-1e20, -1e20, -1e20))
SHEET = {"layout_viewports": "left out", "total": 4, "measured": 3, "min": [0.0, 0.0, 0.0], "max": [841.0, 594.0, 0.0]}


class Block:
    def __init__(self, *kinds):
        self.kinds = kinds
        self.Count = len(kinds)

    def Item(self, i):
        return type("Thing", (), {"ObjectName": self.kinds[i]})()


@pytest.fixture
def preview(monkeypatch):
    def make(measured=None, block=None, vars=None, style=None, picture=None, **kwargs):
        fake = PreviewDoc(**kwargs)
        fake.vars.update(vars or {})
        if block is not None:
            fake.ActiveLayout.state["Block"] = block
        fake.asked = []

        async def run(fn):
            return fn()

        def faster_read(operation, args):
            fake.asked.append(operation)
            return measured

        def plugin_read(operation, args=None):
            fake.asked.append(operation)
            return ({"visual_style": style}, None) if style else (None, "no plug-in")

        monkeypatch.setattr(document, "run", run)
        monkeypatch.setattr(document, "get_doc", lambda: fake)
        monkeypatch.setattr(document, "faster_read", faster_read)
        monkeypatch.setattr(document, "plugin_read", plugin_read)
        if picture is not None:
            monkeypatch.setattr(document, "_read_png", lambda path: picture)
        return fake

    return make


async def info(**kwargs) -> dict:
    return json.loads((await document.autocad_preview(**kwargs))[-1])


def png(rows, width, depth=8, colour=2, filters=None, interlace=0):
    """A PNG of the given rows of raw (already filtered) bytes."""
    def chunk(kind, body):
        return struct.pack(">I", len(body)) + kind + body + struct.pack(">I", zlib.crc32(kind + body))

    raw = b"".join(bytes([f]) + r for f, r in zip(filters or [0] * len(rows), rows, strict=True))
    head = struct.pack(">IIBBBBB", width, len(rows), depth, colour, 0, 0, interlace)
    data = zlib.compress(raw)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", head) + chunk(b"IDAT", data[:7]) + chunk(b"IDAT", data[7:])
            + chunk(b"IEND", b""))


WHITE = png([b"\xff" * 30] * 6, 10)
DRAWN = png([b"\xff" * 30] * 5 + [b"\xff" * 27 + b"\x00" * 3], 10)


class TestASheetWithNoStoredExtents:
    async def test_the_plug_ins_measurement_gives_the_close_ups(self, preview):
        doc = preview(measured=SHEET, model=False, vars=NO_BOX)
        got = await info(detail=2)
        assert "detail_skipped" not in got
        assert len(got["detail"]) == 4
        assert got["plotted"]["max"] == [841.0, 594.0]
        assert "no extents" in got["extents_note"] and "Sheet-01" in got["extents_note"]
        # The numbers and the picture are of the same place: a window over the measured box.
        assert doc.Plot.calls[0]["layout"]["Window"] == ([0.0, 0.0], [841.0, 594.0])

    async def test_model_space_is_measured_the_same_way(self, preview):
        preview(measured={k: v for k, v in SHEET.items() if k != "layout_viewports"}, extents=NO_MODEL_BOX)
        got = await info(detail=2)
        assert len(got["detail"]) == 4

    async def test_not_measured_is_said_as_that_not_as_nothing_drawn(self, preview):
        preview(measured=None, model=False, vars=NO_BOX, block=Block("AcDbViewport", "AcDbBlockReference"))
        got = await info(detail=2)
        assert "could not be measured" in got["detail_skipped"]
        assert "nothing drawn" not in got["detail_skipped"]

    async def test_a_block_that_will_not_answer_is_not_called_empty(self, preview):
        preview(measured=None, model=False, vars=NO_BOX)
        assert "could not be measured" in (await info(detail=2))["detail_skipped"]

    @pytest.mark.parametrize(
        ("model", "kinds"), [(True, ()), (False, ()), (False, ("AcDbViewport",))]
    )
    async def test_nothing_drawn_is_said_when_the_space_is_known_empty(self, preview, model, kinds):
        # A sheet's own overall viewport is the screen, not something drawn on it.
        preview(measured=None, model=model, vars=NO_BOX, extents=NO_MODEL_BOX, block=Block(*kinds))
        assert "nothing drawn" in (await info(detail=2))["detail_skipped"]


class TestAWindowThatShowsNothing:
    async def test_a_sheet_with_no_stored_extents_still_warns(self, preview):
        preview(measured=SHEET, model=False, vars=NO_BOX)
        got = await info(area="window", corner1=[23700, -2200], corner2=[25000, -1500], detail=1)
        assert "outside everything" in got["window_warning"]
        assert "layout='Model'" in got["window_warning"]

    async def test_a_window_inside_the_stored_extents_asks_the_plug_in_nothing(self, preview):
        doc = preview(measured=SHEET, model=False)
        await info(area="window", corner1=[0, 0], corner2=[100, 100], detail=1)
        assert "entity_extents" not in doc.asked

    async def test_a_white_picture_is_said_whatever_the_extents_say(self, preview):
        preview(measured=None, model=False, vars=NO_BOX, picture=WHITE)
        got = await info(area="window", corner1=[23700, -2200], corner2=[25000, -1500], detail=1)
        assert "one colour" in got["window_warning"] and "layout='Model'" in got["window_warning"]

    async def test_a_white_extents_picture_is_said_too(self, preview):
        preview(picture=WHITE)
        got = await info(detail=1)
        assert "one colour" in got["blank_note"] and "window_warning" not in got

    async def test_a_picture_with_something_in_it_is_not(self, preview):
        preview(picture=DRAWN)
        got = await info(area="window", corner1=[0, 0], corner2=[100, 100], detail=1)
        assert "window_warning" not in got and "blank_note" not in got


class TestOneColour:
    @pytest.mark.parametrize(
        ("filters", "rows"),
        [
            ([0, 0, 0], [b"\x40\x50\x60" * 4] * 3),
            ([1, 1, 1], [b"\x40\x50\x60" + bytes(9)] * 3),
            ([2, 2, 2], [b"\x40\x50\x60" * 4, bytes(12), bytes(12)]),
            ([4, 4, 4], [b"\x40\x50\x60" + bytes(9), bytes(12), bytes(12)]),
            # Average: half of left and above are taken away.
            ([3, 3, 3], [b"\x41\x50\x60" + b"\x21\x28\x30" * 3, b"\x21\x28\x30" + bytes(9), b"\x21\x28\x30" + bytes(9)]),
        ],
    )
    def test_every_png_filter_is_read(self, filters, rows):
        assert document._one_colour(png(rows, 4, filters=filters))
        spoiled = rows[:-1] + [rows[-1][:-1] + bytes([rows[-1][-1] ^ 1])]
        assert not document._one_colour(png(spoiled, 4, filters=filters))

    def test_a_row_of_another_colour_is_seen(self):
        assert not document._one_colour(png([b"\xff" * 12, b"\x00" * 12], 4))

    @pytest.mark.parametrize("data", [b"", b"%PDF-1.7 fake", WHITE[:40], WHITE[:60]])
    def test_what_is_not_a_whole_png_is_not_called_blank(self, data):
        assert not document._one_colour(data)

    def test_interlaced_is_not_judged(self):
        assert not document._one_colour(png([b"\xff" * 12] * 2, 4, interlace=1))


class TestThePreviewIsNoRender:
    async def test_with_default_lighting_off_the_style_is_named(self, preview):
        preview(vars={"DEFAULTLIGHTING": 0, "SUNSTATUS": 1}, style="Hidden", view_dir=(-1.0, -1.0, 1.0))
        got = await info(area="view")
        assert got["visual_style"] == "Hidden"
        assert "'Hidden'" in got["lighting_note"] and "shows no light" in got["lighting_note"]
        assert "Render" in got["lighting_note"]

    async def test_a_shaded_style_is_not_promised_to_follow_the_sun(self, preview):
        preview(vars={"DEFAULTLIGHTING": 0, "SUNSTATUS": 0}, style="Realistic")
        note = (await info(area="view"))["lighting_note"]
        assert "'Realistic'" in note and "not a render" in note and "shows no light" not in note

    async def test_a_style_that_cannot_be_read_is_said(self, preview):
        preview(vars={"DEFAULTLIGHTING": 0, "SUNSTATUS": 1})
        got = await info(area="view")
        assert got["visual_style"] is None and "could not be read" in got["lighting_note"]

    @pytest.mark.parametrize("vars", [{}, {"DEFAULTLIGHTING": 1, "SUNSTATUS": 0}])
    async def test_an_ordinary_drawing_gets_no_word_and_no_extra_read(self, preview, vars):
        doc = preview(vars=vars, style="2D Wireframe")
        got = await info(area="view")
        assert "lighting_note" not in got and "visual_style" not in got
        assert "current_view" not in doc.asked

    async def test_a_sheet_gets_none(self, preview):
        preview(model=False, vars={"DEFAULTLIGHTING": 0, "SUNSTATUS": 1}, style="Realistic")
        assert "lighting_note" not in await info(detail=1)


async def test_the_answer_says_how_long_each_picture_took(preview):
    preview()
    got = await info(detail=2)
    assert len(got["plot_seconds"]) == 5 and all(s >= 0 for s in got["plot_seconds"])
