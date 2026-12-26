"""Page setup by window, true sheet copies, the tab a copy goes to, and changing a viewport
(#335, #339, #340, #342; D-166). No AutoCAD: what is checked is what each tool writes over COM or
asks the plug-in for, and what it answers from the read-back.
"""

from __future__ import annotations

import asyncio
import json

import pytest
from test_sheets_plugin import (  # noqa: F401 - the fixture is used by name
    A1,
    BUSY,
    Layout,
    call,
    drawing,
    error,
)

from autocad_mcp.core.bridge import OLD_PLUGIN
from autocad_mcp.core.registry import mcp
from autocad_mcp.core.risk import Risk, risk_of
from autocad_mcp.tools import _shared, sheets

A3 = "ISO_full_bleed_A3_(420.00_x_297.00_MM)"
PAGE = (
    "ConfigName", "CanonicalMediaName", "PlotRotation", "PlotType", "UseStandardScale",
    "StandardScale", "centred", "StyleSheet", "custom_scale", "window",
)  # fmt: skip


class Page:
    """A page setup as AutoCAD keeps it: copied whole, on a layout or in the named list."""

    def CopyFrom(self, other):
        for name in PAGE:
            if hasattr(other, name):
                object.__setattr__(self, name, getattr(other, name))


class Sheet(Page, Layout):
    """A layout that takes a window of two-number corners only, as SetWindowToPlot does."""

    ModelType = False

    def __init__(self, name, tab=1):
        super().__init__(name)
        self.TabOrder = tab
        self.PlotType = 5
        self.UseStandardScale = True
        self.StandardScale = 16
        self.StyleSheet = "monochrome.ctb"
        self.centred = False
        self.refuse_style = ""

    def __setattr__(self, name, value):
        if name == "StyleSheet" and value and value == getattr(self, "refuse_style", ""):
            raise RuntimeError("Invalid input")
        if name == "ConfigName" and hasattr(self, "ConfigName") and value != self.ConfigName:
            # Choosing another plotter drops the sheet to that plotter's own default (document.py).
            object.__setattr__(self, "CanonicalMediaName", "ANSI_A_(11.00_x_8.50_Inches)")
        super().__setattr__(name, value)

    @property
    def CenterPlot(self):
        return self.centred

    @CenterPlot.setter
    def CenterPlot(self, value):
        object.__setattr__(self, "centred", bool(value))

    def SetWindowToPlot(self, low, high):
        corners = [tuple(getattr(c, "value", c)) for c in (low, high)]
        if any(len(c) != 2 for c in corners):
            raise RuntimeError("Incorrect number of elements in SafeArray")
        object.__setattr__(self, "window", corners)

    def GetCustomScale(self):
        return self.custom_scale

    def GetCanonicalMediaNames(self):
        return (A1, A3)

    def GetLocaleMediaName(self, name):
        return name.replace("_", " ")

    def RefreshPlotDeviceInfo(self):
        pass


class Configs:
    def __init__(self):
        self.items = {}
        self.ever = []

    def Item(self, name):
        return self.items[name]

    def Add(self, name, _model):
        page = Page()
        page.Delete = lambda: self.items.pop(name)
        self.items[name] = page
        self.ever.append(name)
        return page


@pytest.fixture
def sheet(drawing):  # noqa: F811 - the fixture imported above
    doc, plugin = drawing
    doc.PlotConfigurations = Configs()
    doc.Layouts.items = [Layout("Model"), Sheet("S-01", 1), Sheet("S-02", 2)]
    doc.Layouts.items[0].TabOrder = 0
    doc.ActiveLayout = doc.Layouts.items[1]
    return doc, plugin


def page_of(layout):
    return {name: getattr(layout, name, None) for name in PAGE}


def setup(**kwargs):
    return asyncio.run(sheets.autocad_page_setup(**kwargs))


# ---------------------------------------------------------------------------
# #335: plot_area='window'
# ---------------------------------------------------------------------------


class TestWindowPlotArea:
    def test_the_window_goes_to_autocad_as_two_numbers_a_corner(self, sheet):
        doc, _ = sheet
        out = call(sheets.autocad_page_setup(layouts=["S-01"], plot_area="window", corner1=[1189, 841], corner2=[0, 0], scale="1:1", centred=True))
        layout = doc.Layouts.items[1]
        assert layout.window == [(0.0, 0.0), (1189.0, 841.0)]  # lower left first, whichever way they were given
        assert layout.PlotType == 4 and layout.centred is True
        assert out["layouts"][0]["written"]["plot_area"] == "window"
        assert out["layouts"][0]["written"]["window"] == [[0.0, 0.0], [1189.0, 841.0]]

    @pytest.mark.parametrize(
        ("bad", "said"),
        [
            ({"plot_area": "window"}, "corner1 and corner2"),
            ({"plot_area": "window", "corner1": [0, 0]}, "corner1 and corner2"),
            ({"plot_area": "window", "corner1": [0, 0], "corner2": [0, 50]}, "no area"),
            ({"plot_area": "view"}, "view_name"),
            ({"plot_area": "sheet"}, "not a plot area"),
            ({"scale": "ten"}, "not a scale"),
        ],
    )
    def test_a_request_that_cannot_work_is_refused_before_the_plotter_is_written(self, sheet, bad, said):
        doc, _ = sheet
        before = page_of(doc.Layouts.items[1])
        answer = setup(layouts=["S-01"], plotter="Other.pc3", paper_size="A3", **bad)
        assert answer.startswith("Error") and said in answer
        assert page_of(doc.Layouts.items[1]) == before

    def test_a_step_autocad_refuses_later_puts_every_sheet_back(self, sheet):
        doc, _ = sheet
        first, second = doc.Layouts.items[1:3]
        second.refuse_style = "nosuch.ctb"
        before = page_of(first), page_of(second)
        answer = setup(layouts=["S-01", "S-02"], paper_size="A3", plot_area="extents", plot_style_table="nosuch.ctb")
        assert answer.startswith("Error") and "nosuch.ctb" in answer and "put back" in answer
        assert "Outcome unknown" not in answer
        assert (page_of(first), page_of(second)) == before
        assert doc.PlotConfigurations.items == {}

    def test_when_it_cannot_be_put_back_the_answer_never_says_nothing_changed(self, sheet, monkeypatch):
        doc, _ = sheet
        layout = doc.Layouts.items[1]
        layout.refuse_style = "nosuch.ctb"
        monkeypatch.setattr(Sheet, "CopyFrom", lambda self, other: (_ for _ in ()).throw(RuntimeError("no")))
        answer = setup(layouts=["S-01"], paper_size="A3", plot_style_table="nosuch.ctb")
        # "Outcome unknown" is what makes the plain line say so, not REFUSED (core/answers.py).
        assert "Outcome unknown" in answer and "'S-01'" in answer and "nosuch.ctb" in answer

    def test_autocad_busy_part_way_puts_every_sheet_back_and_says_busy(self, sheet, monkeypatch):
        doc, _ = sheet
        first, second = doc.Layouts.items[1:3]
        before = page_of(first), page_of(second)
        real, runs = sheets._set_page, []

        def busy_on_the_second(layout, *rest, **more):
            runs.append(layout.Name)
            if layout is second:
                raise BUSY
            return real(layout, *rest, **more)

        monkeypatch.setattr(sheets, "_set_page", busy_on_the_second)
        answer = setup(layouts=["S-01", "S-02"], paper_size="A3", plot_area="extents")
        # Everything is back, so it is a plain refusal: known, not "Outcome unknown", and not run twice.
        assert answer.startswith("Error") and "busy" in answer.lower() and "put back" in answer
        assert "Outcome unknown" not in answer and runs == ["S-01", "S-02"]
        assert (page_of(first), page_of(second)) == before

    def test_the_kept_copies_are_taken_away_after_a_good_run(self, sheet):
        doc, _ = sheet
        call(sheets.autocad_page_setup(all_layouts=True, scale="fit"))
        assert len(set(doc.PlotConfigurations.ever)) == 2 and doc.PlotConfigurations.items == {}

    def test_another_plotter_keeps_the_sheet_size_when_it_offers_it(self, sheet):
        # "Only the options you pass are written": AutoCAD drops the size to the plotter's default.
        doc, _ = sheet
        call(sheets.autocad_page_setup(layouts=["S-01"], plotter="Other.pc3"))
        assert doc.Layouts.items[1].CanonicalMediaName == A1


# ---------------------------------------------------------------------------
# #339, #340: a copied sheet
# ---------------------------------------------------------------------------


def copy_plugin(doc, plugin, new=True):
    """The plug-in's CopyLayout: at tab 2, as the issue saw it; an older one resets the page too."""
    asked = []

    def run(operation, args):
        asked.append((operation, args))
        assert operation == "create_layout"
        source = next(x for x in doc.Layouts.items if x.Name == args["copy_from"])
        made = Sheet(args["name"])
        made.CopyFrom(source)
        papers = [x for x in doc.Layouts.items if x.Name != "Model"]
        if new:
            at = args.get("position") or len(papers) + 1
            page = {"kept_from": source.Name, "plot_area": "extents", "scale": "1:1", "centred": True}
        else:
            at = 2
            object.__setattr__(made, "PlotType", 5)
            object.__setattr__(made, "centred", False)
            page = {"plot_area": "layout", "scale": "1:1", "centred": False}
        for x in papers:
            if x.TabOrder >= at:
                x.TabOrder += 1
        made.TabOrder = at
        doc.Layouts.items.append(made)
        report = {"created": True, "layout": made.Name, "tab_order": at, "copied_from": source.Name, "activated": False, "page_setup": page, "paper": {"media": A1, "plotter": "DWG To PDF.pc3", "size": [841.0, 594.0], "margins": [0, 0, 0, 0], "plot_rotation_degrees": 0}}
        if new:
            report["tab_placed"] = True
        return report

    return run, asked


def tabs(doc):
    papers = [x for x in doc.Layouts.items if x.Name != "Model"]
    assert sorted(x.TabOrder for x in papers) == list(range(1, len(papers) + 1))
    return [x.Name for x in sorted(papers, key=lambda x: x.TabOrder)]


class TestACopiedSheet:
    @pytest.fixture
    def source(self, sheet):
        doc, _ = sheet
        layout = doc.Layouts.items[1]
        layout.PlotType, layout.centred = 1, True
        return sheet

    def test_the_default_plotter_is_not_forced_on_a_copy(self, source, monkeypatch):
        doc, plugin = source
        run, asked = copy_plugin(doc, plugin)
        monkeypatch.setattr(_shared, "plugin_runner", lambda: run)
        out = call(sheets.autocad_create_layout(name="S-03", copy_from="S-01", activate=False))
        assert asked[0][1] == {"name": "S-03", "copy_from": "S-01", "activate": False}
        assert out["page_setup"]["plot_area"] == "extents" and out["page_setup"]["centred"] is True

    def test_a_plotter_the_call_names_is_sent_even_when_it_is_the_default_one(self, source, monkeypatch):
        doc, plugin = source
        run, asked = copy_plugin(doc, plugin)
        monkeypatch.setattr(_shared, "plugin_runner", lambda: run)
        # Through the server, as a chat calls it: the argument has been through the schema.
        asyncio.run(mcp.call_tool("autocad_create_layout", {"name": "S-03", "copy_from": "S-01", "plotter": "DWG To PDF.pc3"}))
        asyncio.run(mcp.call_tool("autocad_create_layout", {"name": "S-04", "copy_from": "S-01"}))
        assert asked[0][1]["plotter"] == "DWG To PDF.pc3" and "plotter" not in asked[1][1]

    def test_the_schema_still_shows_the_default_plotter(self):
        tool = mcp._tool_manager.get_tool("autocad_create_layout")
        assert tool.parameters["properties"]["plotter"]["default"] == "DWG To PDF.pc3"
        json.dumps(tool.parameters)

    def test_an_older_plug_in_that_reset_the_page_is_put_right_over_com(self, source, monkeypatch):
        doc, plugin = source
        run, _ = copy_plugin(doc, plugin, new=False)
        monkeypatch.setattr(_shared, "plugin_runner", lambda: run)
        out = call(sheets.autocad_create_layout(name="S-03", copy_from="S-01", activate=False))
        made = doc.Layouts.items[-1]
        assert made.PlotType == 1 and made.centred is True
        page = out["page_setup"]
        assert page["plot_area"] == "extents" and page["centred"] is True and page["scale"] == "1:1"
        assert page["kept_from"] == "S-01"

    def test_what_the_call_asks_for_wins_over_the_source_on_an_older_plug_in(self, source, monkeypatch):
        doc, plugin = source
        run, _ = copy_plugin(doc, plugin, new=False)
        monkeypatch.setattr(_shared, "plugin_runner", lambda: run)
        call(sheets.autocad_create_layout(name="S-03", copy_from="S-01", paper_size="A3", plot_style_table="grey.ctb", activate=False))
        made = doc.Layouts.items[-1]
        assert made.CanonicalMediaName == A3 and made.StyleSheet == "grey.ctb" and made.PlotType == 1

    def test_when_com_cannot_put_it_right_the_answer_says_so(self, source, monkeypatch):
        doc, plugin = source
        run, _ = copy_plugin(doc, plugin, new=False)
        monkeypatch.setattr(_shared, "plugin_runner", lambda: run)
        real = Sheet.CopyFrom
        monkeypatch.setattr(sheets, "_pick_layout", lambda d, n: (_ for _ in ()).throw(BUSY) if n == "S-03" else next(x for x in d.Layouts.items if x.Name == n))
        out = call(sheets.autocad_create_layout(name="S-03", copy_from="S-01", activate=False))
        assert out["created"] is True and out["page_setup"]["plot_area"] == "layout"
        assert "Update Heron" in out["page_setup"]["kept_note"] and real is Sheet.CopyFrom

    def test_over_com_a_copy_keeps_its_page_and_a_new_sheet_does_not_change(self, source, monkeypatch):
        doc, _ = source
        monkeypatch.setattr(_shared, "plugin_runner", lambda: None)

        def add(name):
            layout = Sheet(name, 2)
            doc.Layouts.items.append(layout)
            return layout

        monkeypatch.setattr(doc.Layouts, "Add", add)
        out = call(sheets.autocad_create_layout(name="S-03", copy_from="S-01", activate=False))
        assert out["page_setup"]["plot_area"] == "extents" and out["page_setup"]["centred"] is True
        assert doc.Layouts.items[-1].PlotType == 1
        out = call(sheets.autocad_create_layout(name="S-04", paper_size="A1", activate=False))
        assert out["page_setup"]["plot_area"] == "layout" and out["page_setup"]["scale"] == "1:1"

    def test_a_fit_scale_is_read_back_as_fit(self, source, monkeypatch):
        doc, plugin = source
        doc.Layouts.items[1].StandardScale = 0
        run, _ = copy_plugin(doc, plugin, new=False)
        monkeypatch.setattr(_shared, "plugin_runner", lambda: run)
        out = call(sheets.autocad_create_layout(name="S-03", copy_from="S-01", activate=False))
        assert out["page_setup"]["scale"] == "fit"


class TestWhereACopyGoes:
    @pytest.mark.parametrize("new", [True, False])
    def test_a_run_of_copies_stays_in_order(self, sheet, monkeypatch, new):
        doc, plugin = sheet
        run, _ = copy_plugin(doc, plugin, new)
        monkeypatch.setattr(_shared, "plugin_runner", lambda: run)
        got = [call(sheets.autocad_create_layout(name=n, copy_from="S-01", activate=False))["tab_order"] for n in ("S-03", "S-04", "S-05")]
        assert got == [3, 4, 5] and tabs(doc) == ["S-01", "S-02", "S-03", "S-04", "S-05"]

    @pytest.mark.parametrize("new", [True, False])
    def test_after_a_named_sheet_and_at_a_position(self, sheet, monkeypatch, new):
        doc, plugin = sheet
        run, _ = copy_plugin(doc, plugin, new)
        monkeypatch.setattr(_shared, "plugin_runner", lambda: run)
        out = call(sheets.autocad_create_layout(name="S-01A", copy_from="S-01", after="s-01", activate=False))
        assert out["tab_order"] == 2 and tabs(doc) == ["S-01", "S-01A", "S-02"]
        out = call(sheets.autocad_create_layout(name="COVER", copy_from="S-01", position=1, activate=False))
        assert out["tab_order"] == 1 and tabs(doc) == ["COVER", "S-01", "S-01A", "S-02"]

    def test_both_or_an_unknown_sheet_is_refused_before_anything_is_made(self, sheet):
        doc, plugin = sheet
        assert "not both" in error(sheets.autocad_create_layout(name="X", after="S-01", position=1))
        assert "no layout named 'S-99'" in error(sheets.autocad_create_layout(name="X", after="S-99"))
        assert plugin.calls == []

    def test_a_new_sheet_with_no_place_asked_is_left_where_autocad_puts_it(self, sheet):
        doc, plugin = sheet
        call(sheets.autocad_create_layout(name="S-03", activate=False))
        assert "position" not in plugin.calls[0][1]


# ---------------------------------------------------------------------------
# #342: a viewport already on a sheet
# ---------------------------------------------------------------------------


class ViewportPlugin:
    """The plug-in with one viewport, 200 x 100 at 1:50 looking at 5000,5000, locked."""

    def __init__(self, **facts):
        self.facts = {
            "handle": "2F1", "layout": "S-01", "layer": "G-VPRT", "main": False, "plan": True, "perspective": False,
            "paper_centre": [150.0, 100.0], "paper_width": 200.0, "paper_height": 100.0, "scale_set": 0.02,
            "looking_at": [5000.0, 5000.0], "twist_degrees": 0.0, "locked": True, "on": True, "clipped": False,
            "annotation_scale": "1:50",
        }  # fmt: skip
        self.facts.update(facts)
        self.asked = []
        self.moves = True
        self.busy_after = False

    def __call__(self, operation, args):
        if operation == "read_viewport":
            if self.busy_after and self.asked:
                raise sheets.AutocadError("AutoCAD is busy.")
            return dict(self.facts)
        assert operation == "change_viewport"
        self.asked.append(args)
        for key, fact in (("paper_centre", "paper_centre"), ("paper_width", "paper_width"), ("paper_height", "paper_height"), ("scale_ratio", "scale_set"), ("look_at", "looking_at"), ("twist", "twist_degrees"), ("locked", "locked"), ("annotation_scale", "annotation_scale")):
            if key in args and (self.moves or key != "look_at"):
                self.facts[fact] = args[key]
        return {"changed": True, **self.facts}


@pytest.fixture
def viewport(sheet, monkeypatch):
    def use(**facts):
        fake = ViewportPlugin(**facts)
        monkeypatch.setattr(_shared, "plugin_runner", lambda: fake)
        return fake

    return use


class TestChangeViewport:
    def test_it_needs_the_changes_padlock(self):
        assert risk_of("autocad_change_viewport") is Risk.CHANGE

    def test_taller_and_centred_again_at_the_same_scale(self, viewport):
        fake = viewport()
        out = call(sheets.autocad_change_viewport(handle="2F1", paper_height=160, centre=[6000, 7000]))
        assert fake.asked == [{"handle": "2F1", "paper_height": 160.0, "look_at": [6000.0, 7000.0]}]
        assert out["scale"] == "1:50" and out["locked"] is True
        assert out["paper_rect"] == [50.0, 20.0, 250.0, 180.0]
        assert out["model_window"] == [1000.0, 3000.0, 11000.0, 11000.0]
        rows = {row["property"]: (row["from"], row["to"]) for row in out["before_after"]}
        assert rows == {"paper_height": (100.0, 160.0), "looking_at": ([5000.0, 5000.0], [6000.0, 7000.0])}

    def test_a_new_scale_takes_its_annotation_scale_along(self, viewport):
        fake = viewport()
        out = call(sheets.autocad_change_viewport(handle="2F1", scale="1:20"))
        assert fake.asked[0]["scale_ratio"] == pytest.approx(0.05) and fake.asked[0]["annotation_scale"] == "1:20"
        assert out["scale"] == "1:20" and out["looking_at"] == [5000.0, 5000.0]
        call(sheets.autocad_change_viewport(handle="2F1", scale="1:10", annotation_scale="none"))
        assert "annotation_scale" not in fake.asked[1]

    def test_an_area_keeps_the_scale_and_says_when_it_does_not_fit(self, viewport):
        viewport()
        out = call(sheets.autocad_change_viewport(handle="2F1", corner1=[0, 0], corner2=[20000, 2000]))
        assert out["scale"] == "1:50" and out["looking_at"] == [10000.0, 1000.0]
        assert "does not all show" in out["area_note"]

    def test_fit_takes_the_largest_standard_scale_for_the_new_size(self, viewport):
        fake = viewport()
        out = call(sheets.autocad_change_viewport(handle="2F1", corner1=[0, 0], corner2=[20000, 2000], paper_width=400, scale="fit"))
        assert out["scale"] == "1:50" and fake.asked[0]["scale_ratio"] == pytest.approx(0.02) and "area_note" not in out

    def test_fit_needs_an_area(self, viewport):
        fake = viewport()
        assert "area" in error(sheets.autocad_change_viewport(handle="2F1", scale="fit"))
        assert fake.asked == []

    def test_twist_and_lock(self, viewport):
        fake = viewport()
        out = call(sheets.autocad_change_viewport(handle="2F1", twist=-23, locked=False))
        assert fake.asked[0] == {"handle": "2F1", "twist": pytest.approx(337.0), "locked": False}
        assert out["twist_degrees"] == pytest.approx(337.0) and out["locked"] is False

    @pytest.mark.parametrize(
        ("facts", "asked", "said"),
        [
            ({"main": True}, {"scale": "1:20"}, "own main viewport"),
            ({"clipped": True, "clip_handle": "3A0"}, {"paper_width": 300}, "3A0"),
            ({"plan": False}, {"centre": [0, 0]}, "3D view"),
            ({"plan": False}, {"twist": 10}, "3D view"),
            ({"plan": False, "perspective": True}, {"scale": "1:20"}, "perspective"),
            ({}, {}, "Say what to change"),
            ({}, {"centre": [0, 0], "view_name": "GF-HVAC"}, "only one"),
        ],
    )
    def test_what_cannot_be_done_is_refused_before_any_write(self, viewport, facts, asked, said):
        fake = viewport(**facts)
        answer = error(sheets.autocad_change_viewport(handle="2F1", **asked))
        assert said in answer and fake.asked == []

    def test_a_clipped_viewport_can_still_be_scaled_and_aimed(self, viewport):
        fake = viewport(clipped=True, clip_handle="3A0")
        assert call(sheets.autocad_change_viewport(handle="2F1", scale="1:20", centre=[0, 0]))["clipped"] is True
        assert len(fake.asked) == 1

    def test_a_view_that_did_not_move_is_never_called_done(self, viewport):
        # The issue's first script: reported DONE, the view still at the old place.
        fake = viewport()
        fake.moves = False
        answer = error(sheets.autocad_change_viewport(handle="2F1", centre=[9000, 9000]))
        assert "Outcome unknown" in answer and "9000" in answer and "5000" in answer

    def test_a_small_miss_far_from_the_origin_is_seen(self, viewport):
        fake = viewport(looking_at=[500000.0, 900000.0])
        fake.moves = False
        assert "Outcome unknown" in error(sheets.autocad_change_viewport(handle="2F1", centre=[500000.3, 900000.0]))

    def test_a_scale_that_did_not_take_is_seen_at_1_5000(self, viewport, monkeypatch):
        fake = viewport(scale_set=0.0002)
        now = {**fake.facts, "scale_set": 0.00020001}
        with pytest.raises(sheets.OutcomeUnknown):
            sheets._refuse_unmoved({"handle": "2F1", "scale_ratio": 0.0002}, now, fake.facts)
        with pytest.raises(sheets.OutcomeUnknown):
            sheets._refuse_unmoved({"handle": "2F1", "paper_width": 200.0}, now, fake.facts)

    def test_a_read_back_that_fails_answers_from_the_plug_in_and_warns(self, viewport):
        fake = viewport()
        fake.busy_after = True
        out = call(sheets.autocad_change_viewport(handle="2F1", scale="1:20"))
        assert out["changed"] is True and "read back" in out["warning"]

    @pytest.mark.parametrize("words", [OLD_PLUGIN, "Heron in AutoCAD does not have the operation 'read_viewport'. Update Heron so both sides match."])
    def test_an_older_plug_in_is_told_to_update(self, drawing, words):  # noqa: F811
        _, plugin = drawing
        plugin.refuse["read_viewport"] = words
        answer = error(sheets.autocad_change_viewport(handle="2F1", scale="1:20"))
        assert "newer Heron plug-in" in answer and "Nothing was changed" in answer

    def test_nothing_different_says_nothing_changed(self, viewport):
        viewport()
        assert call(sheets.autocad_change_viewport(handle="2F1", scale="1:50"))["before_after"] == []
