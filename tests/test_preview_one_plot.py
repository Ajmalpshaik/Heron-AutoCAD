"""The close-ups of a preview cut from one big plot instead of five plots (#344).

The plotter here draws: lines a pixel wide (as AutoCAD's own thin lines are at any picture size), small
letters and a filled part, in world units, fitted to the paper and centred. So a close-up cut from the
big plot can be held, pixel by pixel, against the plot of its own it had before.
"""

from __future__ import annotations

import functools
import json
import os
import re
import struct
import time
import zlib

import pytest
from test_preview_extents import PreviewDoc, PreviewLayout

from autocad_mcp.acad import pictures, plotter_files
from autocad_mcp.tools import document

np = pytest.importorskip("numpy")

STOCK = ("Sun_Hi-Res_(1600.00_x_1280.00_Pixels)", "XGA_Hi-Res_(1600.00_x_1200.00_Pixels)", "VGA_(640.00_x_480.00_Pixels)")
SHEET = ((0.0, 0.0, 0.0), (800.0, 600.0, 0.0))
# Upright and level lines, one on the seam between the close-ups, one at the sheet's own edge.
UPRIGHT, LEVEL = (0.0, 100.2, 101.4, 399.8, 640.0), (0.1, 299.9, 450.3, 599.0)
# A letter E 2.5 high, in the top right quarter: strokes a unit has pixels for only in a close-up.
LETTER = [(600.0, 500.0, 600.4, 502.5)] + [(600.0, y, 601.6, y + 0.4) for y in (500.0, 501.05, 502.1)]
FILLED = [(700.0, 50.0, 730.0, 80.0)]


def plotted(low, high, size, channels=4):
    """What the plotter writes for a window: a white page, the window fitted and centred on it."""
    width, height = int(size[0]), int(size[1])
    each = min(width / (high[0] - low[0]), height / (high[1] - low[1]))
    left, top = (width - (high[0] - low[0]) * each) / 2, (height - (high[1] - low[1]) * each) / 2
    x = low[0] + (np.arange(width) + 0.5 - left) / each
    y = high[1] - (np.arange(height) + 0.5 - top) / each
    page = np.full((height, width, channels), 255, np.uint8)
    inside = ((x >= low[0]) & (x <= high[0]))[None, :] & ((y >= low[1]) & (y <= high[1]))[:, None]

    def ink(where, colour):
        page[where & inside, :3] = colour

    half = 0.5 / each
    for at in UPRIGHT:
        ink(((x > at - half) & (x <= at + half))[None, :] & np.ones(height, bool)[:, None], (200, 0, 0))
    for at in LEVEL:
        ink(((y > at - half) & (y <= at + half))[:, None] & np.ones(width, bool)[None, :], (0, 0, 200))
    for x0, y0, x1, y1 in LETTER + FILLED:
        ink(((x >= x0) & (x <= x1))[None, :] & ((y >= y0) & (y <= y1))[:, None], (0, 0, 0))
    return page


@functools.lru_cache(maxsize=40)
def written(low, high, size):
    return pictures.write(plotted(low, high, size))


class DrawingPlot:
    """PlotToFile that draws. ``spoil`` changes what it writes for the big picture."""

    def __init__(self, doc):
        self.doc, self.calls, self.QuietErrorMode, self.spoil = doc, [], False, None

    def PlotToFile(self, path):
        state = dict(self.doc.ActiveLayout.state)
        self.calls.append(state)
        size = tuple(float(v) for v in re.search(r"\(([\d.]+)[_ ]x[_ ]([\d.]+)", state["CanonicalMediaName"]).groups())
        if state["PlotType"] == document.AC_WINDOW:
            low, high = state["Window"]
        else:
            low, high = self.doc.vars["EXTMIN"][:2], self.doc.vars["EXTMAX"][:2]
        assert state["StandardScale"] == document.AC_SCALE_TO_FIT and state["UseStandardScale"] and state["CenterPlot"]
        assert state["PlotRotation"] == 0
        data = written(tuple(low), tuple(high), size)
        if self.spoil and path.endswith("-all.png"):
            data = self.spoil(data)
        if data is not None:
            with open(path, "wb") as fh:
                fh.write(data)


class SizedLayout(PreviewLayout):
    """A layout whose sizes are the plotter's; another plotter's size falls back to the first there is."""

    def names(self):
        return self.state["sizes"].get(self.state["ConfigName"], ())

    def GetCanonicalMediaNames(self):
        return self.names()

    def RefreshPlotDeviceInfo(self):
        super().RefreshPlotDeviceInfo()
        if self.names() and self.state["CanonicalMediaName"] not in self.names():
            self.state["CanonicalMediaName"] = self.names()[0]


class Files:
    def __init__(self, folder):
        self.PrinterConfigPath = str(folder)
        self.PrinterDescPath = os.path.join(folder, "PMP Files")


@pytest.fixture
def make_doc(monkeypatch):
    def make(sizes=STOCK, **kwargs):
        fake = PreviewDoc(**{"extents": SHEET, **kwargs})
        fake.ActiveLayout = SizedLayout(fake.events, kwargs.get("model", True))
        fake.ActiveLayout.state["sizes"] = {document.PNG_PLOTTER: tuple(sizes)}
        fake.Plot = DrawingPlot(fake)

        async def run(fn):
            return fn()

        monkeypatch.setattr(document, "run", run)
        monkeypatch.setattr(document, "get_doc", lambda: fake)
        monkeypatch.setattr(document, "_no_big_picture", set())
        return fake

    return make


async def preview(**asked):
    out = await document.autocad_preview(**{"detail": 2, **asked})
    assert isinstance(out, list), out
    return [pictures.read(image.data) for image in out[:-1]], json.loads(out[-1])


def added(*sizes):
    return STOCK + tuple(f"UserDefinedRaster_({w}.00_x_{h}.00Pixels)" for w, h in sizes)


def without_times(info):
    return {key: value for key, value in info.items() if key != "plot_seconds"}


def ink_of(picture):
    return (picture[:, :, :3].min(axis=2) < 255).sum()


def pages_apart(one, other):
    """The share of inked pixels of ``one`` with nothing within a pixel of them in ``other``."""
    inked, near = (p[:, :, :3].min(axis=2) < 255 for p in (one, other))
    grown = near.copy()
    for down in (-1, 0, 1):
        for across in (-1, 0, 1):
            grown |= np.roll(near, (down, across), (0, 1))
    return (inked & ~grown).sum() / max(1, inked.sum())


class TestTheCloseUpsComeFromOnePlot:
    async def test_two_plots_where_there_were_five(self, make_doc):
        doc = make_doc(added((3300, 2480)))
        shown, info = await preview()
        assert len(shown) == 5
        assert len(doc.Plot.calls) == 2 and len(info["plot_seconds"]) == 2
        # The whole is the plot it always was: AutoCAD's own extents, at the usual size.
        assert doc.Plot.calls[0]["PlotType"] == document.AC_EXTENTS
        assert "1600.00" in doc.Plot.calls[0]["CanonicalMediaName"]
        assert "3300.00" in doc.Plot.calls[1]["CanonicalMediaName"]

    async def test_nine_close_ups_are_one_plot_too(self, make_doc):
        doc = make_doc(added((4600, 3450)))
        shown, info = await preview(detail=3)
        assert len(shown) == 10 and len(doc.Plot.calls) == 2
        assert [part["part"] for part in info["detail"]][4] == "centre"

    async def test_they_are_the_same_pixels_as_plots_of_their_own(self, make_doc, monkeypatch):
        # 1100 x 825 for each: the big plot is then exactly 2100 x 1575 and nothing is rounded.
        names = ("One_(1100.00_x_825.00_Pixels)",)
        make_doc(names)
        apart, said_apart = await preview(width_px=1100)
        make_doc((*names, "Two_(2100.00_x_1575.00_Pixels)"))
        monkeypatch.setattr(document, "_picture_size", lambda *_: names[0])
        together, said = await preview(width_px=1100)
        assert len(said["plot_seconds"]) == 2 and len(said_apart["plot_seconds"]) == 5
        for one, other in zip(apart, together, strict=True):
            assert np.array_equal(one, other)
        assert without_times(said) == without_times(said_apart)

    async def test_the_answer_says_the_same_and_the_corners_are_the_same(self, make_doc):
        make_doc()
        _, before = await preview()
        make_doc(added((3055, 2291)))
        _, after = await preview()
        assert len(after["plot_seconds"]) == 2
        assert without_times(after) == without_times(before)

    async def test_rounding_moves_nothing_by_more_than_a_pixel(self, make_doc):
        make_doc()
        apart, _ = await preview()
        make_doc(added((3055, 2291)))
        together, _ = await preview()
        for one, other in zip(apart, together, strict=True):
            assert one.shape == other.shape
            assert pages_apart(one, other) == 0 and pages_apart(other, one) == 0

    async def test_thin_lines_and_small_text_keep_their_ink(self, make_doc):
        make_doc()
        apart, _ = await preview()
        make_doc(added((3300, 2480)))
        together, _ = await preview()
        assert np.array_equal(apart[0], together[0])  # the whole is not a scaled picture: it is the same plot
        for one, other in zip(apart[1:], together[1:], strict=True):
            assert ink_of(other) >= ink_of(one)
            # Not one colour that was not there: nothing was greyed by scaling.
            assert np.array_equal(np.unique(other.copy().view(np.uint32)), np.unique(one.copy().view(np.uint32)))

    async def test_a_size_that_is_sharper_is_said_as_it_is(self, make_doc):
        make_doc()
        _, before = await preview()
        make_doc(added((3600, 2700)))
        shown, after = await preview()
        assert shown[1].shape[1] > 1600
        assert after["detail_smallest_clear_text"] < before["detail_smallest_clear_text"]
        assert after["pixels"] == before["pixels"]

    async def test_a_window_upright_and_off_the_origin(self, make_doc, monkeypatch):
        monkeypatch.setattr(document, "_picture_size", lambda *_: "One_(1100.00_x_825.00_Pixels)")
        names = ("One_(1100.00_x_825.00_Pixels)",)
        asked = {"area": "window", "corner1": [560, 580], "corner2": [780, 30], "width_px": 1100}
        make_doc(names)
        apart, _ = await preview(**asked)
        doc = make_doc((*names, "Two_(2000.00_x_1575.00_Pixels)"))
        together, _ = await preview(**asked)
        assert len(doc.Plot.calls) == 2
        for one, other in zip(apart, together, strict=True):
            assert one.shape == other.shape
            assert pages_apart(one, other) == 0 and pages_apart(other, one) == 0

    async def test_a_small_preview_needs_no_added_size(self, make_doc):
        doc = make_doc((*STOCK, "Super_XGA_(1280.00_x_1024.00_Pixels)"))
        _, info = await preview(width_px=640)
        assert info["pixels"] == [640, 480] and len(doc.Plot.calls) == 2


class TestWithoutABigPictureItIsAsBefore:
    @pytest.mark.parametrize("extents", [SHEET, ((0.0, 0.0, 0.0), (594.0, 841.0, 0.0)), ((0.0, 0.0, 0.0), (100.0, 100.0, 0.0))])
    async def test_the_size_the_docs_name_is_never_the_first_pictures(self, make_doc, extents):
        # However AutoCAD spells it. 05-known-limits section 33 tells a modeller to add these two.
        named = ("User_(3300.00_x_2480.00_Pixels)", "User_(2480.00_x_3300.00_Pixels)", "XGA_Hi-Res_(1200.00_x_1600.00_Pixels)")
        doc = make_doc(STOCK + named, extents=extents)
        _, info = await preview()
        assert max(info["pixels"]) == 1600 and len(doc.Plot.calls) == 2

    async def test_the_plotters_own_sizes_are_too_small(self, make_doc):
        doc = make_doc()
        await preview()
        assert len(doc.Plot.calls) == 5

    async def test_sizes_too_small_or_far_too_big_are_left_alone(self, make_doc):
        doc = make_doc(added((3000, 2250), (6000, 4500)))
        await preview()
        assert len(doc.Plot.calls) == 5

    @pytest.mark.parametrize("spoil", [
        lambda data: None,
        lambda data: b"",
        lambda data: data[:4000],
        lambda data: b"BM not a png at all",
        lambda data: pictures.write(np.zeros((900, 1200, 4), np.uint8)),
    ], ids=["not written", "empty", "cut short", "not a png", "another size"])  # fmt: skip
    async def test_a_big_plot_that_went_wrong(self, make_doc, spoil):
        make_doc()
        wanted, said = await preview()
        doc = make_doc(added((3300, 2480)))
        doc.Plot.spoil = spoil
        got, info = await preview()
        assert len(doc.Plot.calls) == 6
        assert all(np.array_equal(a, b) for a, b in zip(wanted, got, strict=True))
        assert without_times(info) == without_times(said)
        # It is not tried again: the next preview costs what it always did.
        await preview()
        assert len(doc.Plot.calls) == 11

    async def test_a_big_plot_autocad_refuses(self, make_doc):
        doc = make_doc(added((3300, 2480)))

        def refuse(data):
            raise OSError("Exception occurred.")

        doc.Plot.spoil = refuse
        shown, info = await preview()
        assert len(shown) == 5 and "warning" not in info
        assert all("1600.00" in call["CanonicalMediaName"] for call in doc.Plot.calls[2:])

    async def test_the_page_setup_goes_back(self, make_doc):
        doc = make_doc(added((3300, 2480)))
        keys = ("ConfigName", "CanonicalMediaName", "PlotType", "StandardScale", "PlotRotation", "CenterPlot")
        before = {key: doc.ActiveLayout.state[key] for key in keys}
        await preview()
        assert {key: doc.ActiveLayout.state[key] for key in keys} == before


# A plotter's two files, cut down to what the code reads. Not AutoCAD's own.
PC3 = 'meta{\n user_defined_model_pathname="C:\\somewhere\\PublishToWeb PNG.pmp\n user_defined_model_basename="\n}\nmedia{\n size{\n  name="A\n }\n}\n'
PMP = (
    'meta{\n user_defined_model_pathname="C:\\somewhere\\PublishToWeb PNG.pmp\n}\nmod{\n media{\n  abilities="1\n }\n}\n'
    'udm{\n calibration{\n  _x=1.0\n }\n media{\n  abilities="1\n  size{\n   0{\n    name="UserDefinedRaster (90.00 x 60.00Pixels)\n'
    '   }\n  }\n  description{\n   0{\n    name="UserDefinedRaster Landscape\n   }\n  }\n }\n}\nhidden{\n media{\n  abilities="1\n }\n}\n'
)


@pytest.fixture
def plotters(tmp_path):
    tmp_path /= "Plotters"  # the audit log of the test goes beside it
    (tmp_path / "PMP Files").mkdir(parents=True)
    (tmp_path / document.PNG_PLOTTER).write_bytes(plotter_files.pack(PC3))
    (tmp_path / "PMP Files" / "PublishToWeb PNG.pmp").write_bytes(plotter_files.pack(PMP))
    return tmp_path


class OwnLayout(SizedLayout):
    """Knows a plotter of Heron's own only from its files, as AutoCAD does."""

    def names(self):
        name = self.state["ConfigName"]
        if not name.startswith("Heron preview"):
            return super().names()
        folder = self.state["plotters"]
        pc3 = plotter_files.unpack((folder / name).read_bytes())
        model = re.search(r'user_defined_model_pathname="(.*)', pc3).group(1)
        with open(model, "rb") as fh:
            sizes = re.findall(r'(?m)^    name="(UserDefinedRaster \(.*\))$', plotter_files.unpack(fh.read()))
        return STOCK + tuple(size.replace(" ", "_") for size in sizes)


def left_in(folder):
    return sorted(p.name for p in folder.rglob("*") if p.is_file())


class TestAPlotterOfHeronsOwn:
    @pytest.fixture
    def own_doc(self, make_doc, plotters, monkeypatch):
        doc = make_doc()
        sizes = doc.ActiveLayout.state["sizes"]
        doc.ActiveLayout = OwnLayout(doc.events, True)
        doc.ActiveLayout.state.update(sizes=sizes, plotters=plotters)
        preferences = type("Preferences", (), {"Files": Files(plotters)})()
        doc.Application = type("Application", (), {"Preferences": preferences})()
        monkeypatch.setattr(document, "OWN_PLOTTER", True)
        return doc

    async def test_off_until_it_was_seen_to_work(self):
        assert document.OWN_PLOTTER is False

    async def test_the_size_is_made_for_the_picture_and_taken_away(self, own_doc, plotters):
        before = left_in(plotters)
        shown, info = await preview()
        assert len(shown) == 5 and len(own_doc.Plot.calls) == 2 and "warning" not in info
        assert own_doc.Plot.calls[1]["ConfigName"].startswith("Heron preview 3055x")
        assert own_doc.ActiveLayout.state["ConfigName"] == "Microsoft Print to PDF"
        assert left_in(plotters) == before

    async def test_its_close_ups_are_those_plotted_one_by_one(self, own_doc, monkeypatch):
        together, said = await preview()
        monkeypatch.setattr(document, "OWN_PLOTTER", False)
        apart, before = await preview()
        assert len(own_doc.Plot.calls) == 7
        assert without_times(said) == without_times(before)
        for one, other in zip(apart, together, strict=True):
            assert one.shape == other.shape
            assert pages_apart(one, other) == 0 and pages_apart(other, one) == 0

    @pytest.mark.parametrize("break_it", [
        lambda folder: (folder / document.PNG_PLOTTER).unlink(),
        lambda folder: (folder / document.PNG_PLOTTER).write_bytes(b"something else"),
        lambda folder: (folder / "PMP Files" / "PublishToWeb PNG.pmp").unlink(),
        lambda folder: (folder / "PMP Files" / "PublishToWeb PNG.pmp").write_bytes(plotter_files.pack("meta{\n}\n")),
    ], ids=["no pc3", "another kind of pc3", "no pmp", "a pmp with no place for sizes"])  # fmt: skip
    async def test_files_it_does_not_know(self, own_doc, plotters, break_it):
        break_it(plotters)
        before = left_in(plotters)
        shown, info = await preview()
        assert len(shown) == 5 and len(own_doc.Plot.calls) == 5 and "warning" not in info
        assert left_in(plotters) == before

    async def test_autocad_does_not_list_the_size(self, own_doc, plotters, monkeypatch):
        monkeypatch.setattr(OwnLayout, "names", SizedLayout.names)
        before = left_in(plotters)
        shown, _ = await preview()
        assert len(shown) == 5 and len(own_doc.Plot.calls) == 5
        assert left_in(plotters) == before
        monkeypatch.setattr(document, "_own_plotter", lambda *_: pytest.fail("tried again"))
        await preview()

    async def test_a_big_plot_that_failed_goes_back_to_the_usual_plotter(self, own_doc, plotters):
        before = left_in(plotters)
        own_doc.Plot.spoil = lambda data: None
        shown, _ = await preview()
        assert len(shown) == 5 and len(own_doc.Plot.calls) == 6
        assert {call["ConfigName"] for call in own_doc.Plot.calls[2:]} == {document.PNG_PLOTTER}
        assert left_in(plotters) == before

    async def test_a_file_that_will_not_go_is_said(self, own_doc, monkeypatch):
        monkeypatch.setattr(plotter_files, "_removed", lambda path: False)
        _, info = await preview()
        assert "Heron preview 3055x" in info["warning"]


class TestThePlotterFiles:
    def test_a_file_packs_and_unpacks(self):
        assert plotter_files.unpack(plotter_files.pack(PMP)) == PMP

    @pytest.mark.parametrize("spoil", [lambda d: d[:70], lambda d: b"PIAFILEVERSION_3.0" + d[18:], lambda d: d[:48] + b"\0" * 12 + d[60:]])
    def test_a_file_of_another_kind_is_refused(self, spoil):
        with pytest.raises(plotter_files.NotThisKind):
            plotter_files.unpack(spoil(plotter_files.pack(PMP)))

    def test_only_the_added_sizes_change(self):
        text = plotter_files.with_one_size(PMP, 3055, 2291)
        assert "90.00" not in text and text.count("3055.00 x 2291.00") == 2
        assert text.startswith(PMP[:PMP.index("  size{")]) and text.endswith(PMP[PMP.index("hidden{"):])

    @pytest.mark.parametrize("value, kept", [
        (320000.0, '320000.00000 (      "($T&Z0 )'),
        (1307921.0, "1307921.0000 (     !'U,T%>S )"),
        (479577.0, "479577.00000 (     &1%'4$5R@)"),
        (479892.0, "479892.00000 (     %!*'4$F] )"),
    ])  # fmt: skip
    def test_the_numbers_are_kept_as_autocad_keeps_them(self, value, kept):
        # As AutoCAD 2027's own files have them. The last character carries two bits; the rest of it is chance.
        assert plotter_files._number(value)[:-2] == kept[:-2]

    def test_only_old_files_of_herons_are_cleared(self, plotters):
        names = ("Heron preview 3055x2291 0123abcd.pc3", "Heron preview mine.pc3", "Office.pc3")
        for name in names:
            (plotters / name).write_bytes(b"")
            os.utime(plotters / name, (time.time() - 9000,) * 2)
        fresh = plotters / "Heron preview 3055x2291 ffffffff.pc3"
        fresh.write_bytes(b"")
        made = plotter_files.OwnPlotter(str(plotters), str(plotters / "PMP Files"), document.PNG_PLOTTER, 100, 50)
        assert made.remove() == []
        assert not (plotters / names[0]).exists() and fresh.exists()
        assert (plotters / names[1]).exists() and (plotters / names[2]).exists()


def packed(pixels, kinds):
    """A PNG whose rows use these filters: what a plotter may write."""
    height, width, channels = pixels.shape
    here = pixels.astype(np.int16)
    left, above, corner = (np.zeros_like(here) for _ in range(3))
    left[:, 1:], above[1:], corner[1:, 1:] = here[:, :-1], here[:-1], here[:-1, :-1]
    toward = left + above - corner
    to_left, to_above, to_corner = abs(toward - left), abs(toward - above), abs(toward - corner)
    paeth = np.where((to_left <= to_above) & (to_left <= to_corner), left, np.where(to_above <= to_corner, above, corner))
    guesses = (np.zeros_like(here), left, above, (left + above) >> 1, paeth)
    rows = b"".join(bytes([kind]) + ((here[r] - guesses[kind][r]) & 255).astype(np.uint8).tobytes() for r, kind in enumerate(kinds))
    head = struct.pack(">IIBBBBB", width, height, 8, {1: 0, 2: 4, 3: 2, 4: 6}[channels], 0, 0, 0)
    out = pictures.SIGNATURE
    for kind, body in ((b"IHDR", head), (b"IDAT", zlib.compress(rows)), (b"IEND", b"")):
        out += struct.pack(">I", len(body)) + kind + body + struct.pack(">I", zlib.crc32(kind + body))
    return out


class TestReadingAPicture:
    @pytest.mark.parametrize("channels", [1, 2, 3, 4])
    @pytest.mark.parametrize("kinds", [(0,), (1,), (2,), (3,), (4,), (0, 1, 2), (4, 3, 2, 1, 0)])
    def test_every_filter(self, channels, kinds):
        pixels = np.random.default_rng(7).integers(0, 256, (23, 37, channels), dtype=np.uint8)
        found = pictures.read(packed(pixels, [kinds[r % len(kinds)] for r in range(23)]))
        assert np.array_equal(found, pixels)

    def test_a_filter_there_is_not(self):
        data = packed(np.zeros((1, 1, 3), np.uint8), [0])
        at = data.index(b"IDAT")
        assert pictures.read(data[:at - 4] + struct.pack(">I", 12) + b"IDAT" + zlib.compress(b"\x09\0\0\0") + b"\0" * 4) is None

    def test_a_piece_past_the_edge_is_white_there(self):
        piece = pictures.cut(np.zeros((10, 10, 3), np.uint8), -2, 8, 6, 4, (6, 6))
        assert piece[1, 1].tolist() == [255] * 3 and piece[1, 2].tolist() == [0] * 3 and piece[3, 3].tolist() == [255] * 3
