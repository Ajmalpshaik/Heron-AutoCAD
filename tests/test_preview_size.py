"""The preview's picture size fits the shape of what is plotted, not the width alone (#315, D-163).

The PNG plotter offers a fixed list of sizes, many of them upright or nearly
square. By width alone an A1 landscape sheet at width_px=1200 went on
1200 x 1600 (half the picture blank) and a tall window on 640 x 480.
"""

from __future__ import annotations

import json

import pytest
from test_preview_extents import PreviewDoc, PreviewLayout

from autocad_mcp.tools import document
from autocad_mcp.tools.document import _picture_size

SIZES = {
    "Sun Hi-Res": (1600, 1280), "Sun Hi-Res up": (1280, 1600), "XGA Hi-Res wide": (1600, 1200),
    "XGA Hi-Res": (1200, 1600), "HD": (1280, 1080), "Super XGA wide": (1280, 1024), "Super XGA": (1024, 1280),
    "Sun Standard": (1152, 900), "XGA": (1024, 768), "XGA up": (768, 1024), "SVGA": (800, 600),
    "SVGA up": (600, 800), "VGA": (640, 480), "VGA up": (480, 640),
}  # fmt: skip
NAMES = tuple(f"{k.replace(' ', '_')}_({w}.00_x_{h}.00_Pixels)" for k, (w, h) in SIZES.items())


def chosen(shape, width_px, names=NAMES):
    found = document._PIXEL_MEDIA.search(_picture_size(names, shape, width_px))
    return float(found.group(1)), float(found.group(2))


def drawn_width(shape, picture):
    return min(picture[0], picture[1] * shape)


def test_an_a1_landscape_sheet_at_1200_is_not_put_on_an_upright_picture():
    assert chosen(841 / 594, 1200) == (1280, 1024)  # was 1200 x 1600, half of it blank


def test_an_a1_landscape_sheet_at_1400_is_not_smaller_than_asked():
    assert chosen(841 / 594, 1400) == (1600, 1200)  # was 1280 x 1080


def test_a_tall_window_goes_on_an_upright_picture():
    picture = chosen(170 / 530, 700)  # was 640 x 480: 154 pixels of window
    assert picture == (1200, 1600)
    assert drawn_width(170 / 530, picture) > 500


def test_a_wide_model_view_at_1000_is_landscape():
    assert chosen(1000 / 600, 1000) == (1024, 768)  # was 1024 x 1280


def test_the_default_width_gives_an_upright_sheet_its_most_pixels():
    assert chosen(594 / 841, 1600) == (1200, 1600)  # was 1600 x 1280


def test_a_wide_drawing_at_the_default_width_takes_the_less_blank_of_two_1600s():
    assert chosen(841 / 594, 1600) == (1600, 1200)


def test_a_small_picture_asked_for_stays_small():
    assert chosen(841 / 594, 640) == (640, 480)


@pytest.mark.parametrize("shape", [None, 0.0, -1.0, float("nan"), float("inf")])
def test_an_unknown_shape_keeps_the_choice_by_width(shape):
    assert chosen(shape, 700) == (640, 480)


def test_no_size_in_pixels_is_no_choice():
    assert _picture_size(("ISO_A3_(420.00_x_297.00_MM)",), 1.4, 1600) is None


def test_a_huge_size_someone_added_to_the_plotter_is_not_taken_unasked():
    names = (*NAMES, "User1_(6000.00_x_8000.00_Pixels)")
    assert chosen(594 / 841, 1600, names) == (1200, 1600)
    assert chosen(594 / 841, 4000, names) == (6000, 8000)  # asked for a big one


class ManySizes(PreviewLayout):
    def GetCanonicalMediaNames(self):
        return NAMES if self.state["ConfigName"] == document.PNG_PLOTTER else super().GetCanonicalMediaNames()


@pytest.fixture
def make_doc(monkeypatch):
    def make(**kwargs):
        fake = PreviewDoc(**kwargs)
        fake.ActiveLayout = ManySizes(fake.events, kwargs.get("model", True))

        async def run(fn):
            return fn()

        monkeypatch.setattr(document, "run", run)
        monkeypatch.setattr(document, "get_doc", lambda: fake)
        return fake

    return make


async def _pixels(**kwargs):
    return json.loads((await document.autocad_preview(detail=1, **kwargs))[-1])["pixels"]


async def test_the_extents_are_known_before_the_size_is_chosen(make_doc):
    doc = make_doc()
    assert await _pixels(width_px=1200) == [1280, 1024]
    assert "1280.00_x_1024.00" in doc.Plot.calls[0]["layout"]["CanonicalMediaName"]


async def test_a_window_is_sized_by_its_own_corners(make_doc):
    make_doc()
    assert await _pixels(area="window", corner1=[0, 0], corner2=[170, 530], width_px=700) == [1200, 1600]


async def test_the_current_model_view_is_sized_by_the_screen(make_doc):
    doc = make_doc(view_dir=(-1.0, -1.0, 1.0))
    doc.vars["SCREENSIZE"] = (1500.0, 900.0)
    assert await _pixels(area="view", width_px=1000) == [1024, 768]


async def test_a_view_whose_shape_is_not_known_keeps_the_choice_by_width(make_doc):
    make_doc()  # no SCREENSIZE to read
    assert (await _pixels(area="view", width_px=1000))[0] == 1024


async def test_the_page_setup_still_goes_back(make_doc):
    doc = make_doc()
    before = doc.ActiveLayout.state["CanonicalMediaName"], doc.ActiveLayout.state["ConfigName"]
    await _pixels(width_px=1200)
    assert (doc.ActiveLayout.state["CanonicalMediaName"], doc.ActiveLayout.state["ConfigName"]) == before
