"""Annotative objects and their annotation scales (#108, D-81), no AutoCAD.

The scale rules are plain functions; the tools are checked up to the pipe:
what they ask the plug-in for, and how the new annotative option on the text,
dimension and multileader tools behaves, including when it cannot be done.
"""

from __future__ import annotations

import asyncio
import json

import pytest
import pythoncom

from autocad_mcp.core.risk import Risk, risk_of
from autocad_mcp.tools import _shared, annotate, annotation_scales, dimensions, draw
from autocad_mcp.tools.annotation_scales import (
    paper_height,
    parse_scale,
    scale_args,
    scale_rows,
    with_paper_heights,
)


class TestParse:
    def test_a_ratio_reads_as_paper_to_drawing_units(self):
        assert parse_scale(" 1 : 50 ") == {"name": "1:50", "paper": 1.0, "drawing": 50.0}
        assert parse_scale("2:1") == {"name": "2:1", "paper": 2.0, "drawing": 1.0}

    def test_any_other_name_is_looked_up_by_name(self):
        assert parse_scale('1/4" = 1\'-0"') == {"name": '1/4" = 1\'-0"', "paper": 0.0, "drawing": 0.0}

    @pytest.mark.parametrize("bad", ["", "0:50", "1:0"])
    def test_refusals(self, bad):
        with pytest.raises(ValueError):
            parse_scale(bad)


class TestRequest:
    def test_scales_go_as_names_with_their_ratios(self):
        assert scale_args(add=["1:50", "1:100"]) == {
            "add": ["1:50", "1:100"], "add_paper": [1.0, 1.0], "add_drawing": [50.0, 100.0],
        }

    def test_remove_and_annotative(self):
        args = scale_args(remove=["1:20"], annotative=True)
        assert args == {"annotative": True, "remove": ["1:20"], "remove_paper": [1.0], "remove_drawing": [20.0]}

    def test_making_an_object_plain_cannot_add_scales(self):
        with pytest.raises(ValueError, match="annotative=false"):
            scale_args(add=["1:50"], annotative=False)

    def test_one_scale_cannot_be_added_and_removed(self):
        with pytest.raises(ValueError, match="both added and removed"):
            scale_args(add=["1:50"], remove=["2:100"])  # the same ratio under another name

    def test_nothing_asked_is_refused(self):
        with pytest.raises(ValueError, match="say what to change"):
            scale_args()

    def test_only_a_ratio_can_be_added_to_the_drawings_list(self):
        assert scale_args(add=["1:25"], create_missing=True)["create_missing"] is True
        with pytest.raises(ValueError, match="paper:drawing"):
            scale_args(add=["HALF"], create_missing=True)


class TestHeights:
    def test_a_model_height_reads_on_paper_through_the_scale(self):
        assert paper_height(125.0, {"paper": 1.0, "drawing": 50.0}) == 2.5
        assert paper_height(125.0, None) is None and paper_height(None, {"paper": 1, "drawing": 50}) is None

    def test_only_an_annotative_object_with_a_height_gets_one(self):
        rows = with_paper_heights(
            [{"handle": "1", "annotative": "yes", "height": 250.0}, {"handle": "2", "annotative": "no", "height": 250.0},
             {"handle": "3", "annotative": "yes"}],
            {"name": "1:100", "paper": 1.0, "drawing": 100.0},
        )
        assert rows[0]["paper_height"] == 2.5 and "paper_height" not in rows[1] and "paper_height" not in rows[2]


class TestBeforeAfter:
    def test_each_change_is_one_row_and_no_change_is_none(self):
        rows = scale_rows([
            {"handle": "1", "annotative": "yes", "annotative_was": "no", "scales": ["1:50"], "scales_were": []},
            {"handle": "2", "annotative": "yes", "annotative_was": "yes", "scales": ["1:50", "1:100"], "scales_were": ["1:50"]},
            {"handle": "3", "annotative": "yes", "annotative_was": "yes", "scales": ["1:50"], "scales_were": ["1:50"]},
        ])
        assert rows == [
            {"handle": "1", "property": "annotative", "from": "no", "to": "yes"},
            {"handle": "1", "property": "annotation scales", "from": "none", "to": "1:50"},
            {"handle": "2", "property": "annotation scales", "from": "1:50", "to": "1:50, 1:100"},
        ]


# ---------------------------------------------------------------------------
# The tools, up to the pipe
# ---------------------------------------------------------------------------


class FakePlugin:
    def __init__(self):
        self.calls: list = []
        self.refuse: str | None = None
        self.skip: set[str] = set()

    def __call__(self, operation, args):
        self.calls.append((operation, dict(args)))
        if self.refuse:
            raise annotation_scales.AutocadError(self.refuse)
        current = {"name": "1:50", "paper": 1.0, "drawing": 50.0}
        if operation == "annotation_scales":
            return {"current": current, "scales": [current], "anno_all_visible": False,
                    "objects": [{"handle": h, "type": "mtext", "annotative": "yes", "scales": ["1:50"], "height": 125.0}
                                for h in args["handles"]]}
        if operation == "set_annotation_scales":
            objects = [{"handle": h, "type": "text", "annotative": "yes", "scales": ["1:50", *args.get("add", [])],
                        "height": 125.0, "annotative_was": "no", "scales_were": []}
                       for h in args["handles"] if h not in self.skip]
            skipped = [{"handle": h, "why": "a line cannot be annotative"} for h in args["handles"] if h in self.skip]
            return {"current": current, "objects": objects, "scales_created": [], "skipped": skipped}
        raise AssertionError(operation)


class Made:
    def __init__(self, handle):
        self.Handle, self.ObjectName, self.Layer, self.Measurement = handle, "AcDbText", "0", 3000.0
        self.written: dict = {}

    def __setattr__(self, name, value):
        if name not in ("Handle", "ObjectName", "Layer", "Measurement", "written"):
            self.written[name] = value
        object.__setattr__(self, name, value)

    def AddLeader(self):  # noqa: N802 - COM name
        return 1

    def AddLeaderLine(self, cluster, points):  # noqa: N802 - COM name
        return 1


BUSY = pythoncom.com_error(-2147418111, "Call was rejected by callee.", None, None)
STYLE_SIZES = {"TextHeight": 2.5, "ArrowheadSize": 2.0, "TextGap": 0.625}


def divides_by_fifty(cad, stuck: bool = False, busy_read: str = "", busy_write: str = "") -> None:
    """The fake as AutoCAD 2027 did it on 2026-12-27: a dimension's sizes are divided by the scale (1:50)."""

    class Dimension(Made):
        def __init__(self, handle):
            super().__init__(handle)
            for name, size in STYLE_SIZES.items():
                object.__setattr__(self, name, size)

        def __getattribute__(self, name):
            if name == "TextHeight" and object.__getattribute__(self, "Handle") == busy_read:
                raise BUSY
            return object.__getattribute__(self, name)

        def __setattr__(self, name, value):
            if name in STYLE_SIZES and self.Handle == busy_write:
                raise BUSY
            if not (stuck and name in STYLE_SIZES):
                super().__setattr__(name, value)

    def make(*args):
        cad.doc.ModelSpace.made.append(Dimension(f"2A{len(cad.doc.ModelSpace.made)}"))
        return cad.doc.ModelSpace.made[-1]

    def plugin(operation, args):
        answer = cad(operation, args)
        for row in answer["objects"]:
            for name, size in STYLE_SIZES.items():
                object.__setattr__(cad.doc.HandleToObject(row["handle"]), name, size / 50.0)
        return answer

    cad.doc.ModelSpace.AddDimRotated = cad.doc.ModelSpace.AddDimAligned = make
    cad.runner = plugin


class Space:
    def __init__(self):
        self.made: list[Made] = []

    def _make(self, *args):
        made = Made(f"2A{len(self.made)}")
        self.made.append(made)
        return made

    AddText = AddMText = AddDimRotated = AddDimAligned = _make  # noqa: N815 - COM names

    def AddMLeader(self, points, index):  # noqa: N802 - COM name
        return (self._make(), 0)


class Doc:
    dimscale = 50.0

    def __init__(self):
        self.ModelSpace = self.PaperSpace = Space()

    def GetVariable(self, name):  # noqa: N802 - COM name
        return {"UCSORG": (0.0, 0.0, 0.0), "UCSXDIR": (1.0, 0.0, 0.0), "UCSYDIR": (0.0, 1.0, 0.0),
                "DIMSCALE": self.dimscale, "CANNOSCALE": "1:50"}[name]

    def StartUndoMark(self):  # noqa: N802 - COM name
        pass

    def EndUndoMark(self):  # noqa: N802 - COM name
        pass

    def HandleToObject(self, handle):  # noqa: N802 - COM name
        return next(m for m in self.ModelSpace.made if m.Handle == handle)


@pytest.fixture
def cad(monkeypatch):
    fake = FakePlugin()
    doc = Doc()

    async def run(fn):
        return fn()

    for module in (annotation_scales, draw, dimensions, annotate):
        monkeypatch.setattr(module, "run", run)
        monkeypatch.setattr(module, "get_doc", lambda: doc)
        monkeypatch.setattr(module, "require_idle", lambda d: None)
    monkeypatch.setattr(draw, "apply_properties", lambda *a, **k: {})
    monkeypatch.setattr(annotate, "apply_properties", lambda *a, **k: {})
    monkeypatch.setattr(draw, "created_payload", lambda entity, notes, **extra: {"handle": entity.Handle, **extra})
    monkeypatch.setattr(_shared, "plugin_runner", lambda: fake.runner)
    fake.doc, fake.runner = doc, fake
    return fake


def call(coro):
    answer = asyncio.run(coro)
    assert not answer.startswith("Error"), answer
    return json.loads(answer)


def error(coro):
    answer = asyncio.run(coro)
    assert answer.startswith("Error"), answer
    return answer


class TestScalesTools:
    def test_listing_adds_the_paper_height_and_cannoscale(self, cad):
        out = call(annotation_scales.autocad_list_annotation_scales(handles=["2A"]))
        assert cad.calls == [("annotation_scales", {"handles": ["2A"]})]
        assert out["cannoscale"] == "1:50" and out["objects"][0]["paper_height"] == 2.5

    def test_without_the_plug_in_the_listing_still_gives_cannoscale(self, cad, monkeypatch):
        monkeypatch.setattr(_shared, "plugin_runner", lambda: None)
        out = call(annotation_scales.autocad_list_annotation_scales())
        assert out["cannoscale"] == "1:50" and "plug-in" in out["note"]

    def test_setting_sends_the_request_and_lists_each_change(self, cad):
        out = call(annotation_scales.autocad_annotation_scales(handles=["2A"], add=["1:100"], add_missing_to_drawing=True))
        assert cad.calls == [("set_annotation_scales", {"handles": ["2A"], "add": ["1:100"], "add_paper": [1.0],
                                                        "add_drawing": [100.0], "create_missing": True})]
        assert {"handle": "2A", "property": "annotative", "from": "no", "to": "yes"} in out["before_after"]

    def test_a_contradiction_is_refused_before_the_plug_in_is_asked(self, cad):
        assert "Nothing was changed" in error(annotation_scales.autocad_annotation_scales(handles=["2A"], annotative=False, add=["1:50"]))
        assert cad.calls == []


class TestAnnotativeOption:
    def test_text_is_made_annotative_after_it_is_drawn(self, cad):
        out = call(draw.autocad_add_text(text="NOTE", position=[0, 0], height=125, annotative=True))
        assert cad.calls == [("set_annotation_scales", {"handles": ["2A0"], "annotative": True})]
        assert out["annotative"] is True and out["annotation_scales"] == ["1:50"] and out["paper_height"] == 2.5

    def test_without_annotative_the_plug_in_is_not_asked(self, cad):
        out = call(draw.autocad_add_text(text="NOTE", position=[0, 0], height=125))
        assert cad.calls == [] and "annotative" not in out

    def test_without_the_plug_in_nothing_is_drawn(self, cad, monkeypatch):
        monkeypatch.setattr(_shared, "plugin_runner", lambda: None)
        assert "plug-in" in error(draw.autocad_add_mtext(text="N", position=[0, 0], width=1000, annotative=True))
        assert cad.doc.ModelSpace.made == []

    def test_a_plug_in_that_fails_after_drawing_warns_and_never_errors(self, cad):
        cad.refuse = "Heron in AutoCAD does not have the operation 'set_annotation_scales'."
        out = call(draw.autocad_add_mtext(text="N", position=[0, 0], width=1000, annotative=True))
        assert out["annotative"] is False and "drawn, but not made annotative" in out["warning"]
        assert len(cad.doc.ModelSpace.made) == 1  # drawn once, not twice

    def test_an_annotative_dimension_keeps_dimscale_off(self, cad):
        call(draw.autocad_add_dimension(dimension_type="horizontal", point1=[0, 0], point2=[3000, 0], annotative=True))
        assert "ScaleFactor" not in cad.doc.ModelSpace.made[0].written

    def test_a_dimension_that_fails_to_go_annotative_gets_dimscale_not_left_tiny(self, cad):
        cad.refuse = "Heron in AutoCAD did not get to the request within 30 s."
        out = call(draw.autocad_add_dimension(dimension_type="horizontal", point1=[0, 0], point2=[3000, 0], annotative=True))
        assert cad.doc.ModelSpace.made[0].written["ScaleFactor"] == 50.0
        assert out["annotative"] is False and "DIMSCALE instead" in out["warning"]

    def test_a_run_whose_annotative_step_failed_gets_dimscale_on_those_only(self, cad):
        cad.skip = {"2A1"}
        out = call(dimensions.autocad_dimension_run(points=[[0, 0], [3000, 0], [7500, 0]], offset=500, annotative=True))
        made = cad.doc.ModelSpace.made
        assert "ScaleFactor" not in made[0].written and made[1].written["ScaleFactor"] == 50.0
        assert "DIMSCALE instead" in out["warning"]

    def test_a_plain_dimension_still_gets_dimscale(self, cad):
        call(draw.autocad_add_dimension(dimension_type="horizontal", point1=[0, 0], point2=[3000, 0]))
        assert cad.doc.ModelSpace.made[0].written["ScaleFactor"] == 50.0

    def test_a_dimension_run_is_made_annotative_in_one_request(self, cad):
        out = call(dimensions.autocad_dimension_run(points=[[0, 0], [3000, 0], [7500, 0]], offset=500, annotative=True))
        assert cad.calls == [("set_annotation_scales", {"handles": ["2A0", "2A1"], "annotative": True})]
        assert all("ScaleFactor" not in d.written for d in cad.doc.ModelSpace.made)
        assert out["annotative"] is True and out["dim_scale"] is None

    def test_one_that_could_not_be_made_annotative_is_named(self, cad):
        cad.skip = {"2A1"}
        out = call(dimensions.autocad_dimension_run(points=[[0, 0], [3000, 0], [7500, 0]], offset=500, annotative=True))
        assert out["annotative"] is False and "2A1" in out["warning"] and "cannot be annotative" in out["warning"]

    def test_a_dimension_keeps_its_styles_sizes_on_paper(self, cad):
        """Row AB10: AutoCAD made the 2.5 mm text 0.05 (2.5 / 50), so it was drawn 2.5 units high, not 125."""
        divides_by_fifty(cad)
        out = call(draw.autocad_add_dimension(dimension_type="horizontal", point1=[0, 0], point2=[3000, 0],
                                              text_override="<> TYP", annotative=True))
        made = cad.doc.ModelSpace.made[0]
        assert {n: getattr(made, n) for n in STYLE_SIZES} == STYLE_SIZES
        assert made.TextOverride == "<> TYP" and "ScaleFactor" not in made.written
        assert out["annotative"] is True and "warning" not in out

    def test_every_dimension_of_a_run_keeps_them(self, cad):
        divides_by_fifty(cad)
        call(dimensions.autocad_dimension_run(points=[[0, 0], [3000, 0], [7500, 0]], offset=500, annotative=True))
        assert [getattr(d, n) for d in cad.doc.ModelSpace.made for n in STYLE_SIZES] == [*STYLE_SIZES.values()] * 2

    def test_a_dimension_that_stayed_plain_is_not_touched(self, cad):
        divides_by_fifty(cad)
        cad.skip = {"2A1"}
        call(dimensions.autocad_dimension_run(points=[[0, 0], [3000, 0], [7500, 0]], offset=500, annotative=True))
        plain = cad.doc.ModelSpace.made[1]
        assert plain.written["ScaleFactor"] == 50.0 and not set(STYLE_SIZES) & set(plain.written)

    def test_sizes_autocad_does_not_take_back_are_said(self, cad):
        divides_by_fifty(cad, stuck=True)
        out = call(draw.autocad_add_dimension(dimension_type="horizontal", point1=[0, 0], point2=[3000, 0], annotative=True))
        assert out["annotative"] is True and "2A0" in out["warning"] and "too small" in out["warning"]

    @pytest.mark.parametrize("busy", [{"busy_read": "2A1"}, {"busy_write": "2A1"}])
    def test_a_busy_autocad_is_said_and_the_other_dimensions_are_still_put_right(self, cad, busy):
        """They are drawn already: an error would send the chat round to draw them twice."""
        divides_by_fifty(cad, **busy)
        out = call(dimensions.autocad_dimension_run(points=[[0, 0], [3000, 0], [7500, 0], [9000, 0]], offset=500, annotative=True))
        assert out["annotative"] is True and out["handles"] == ["2A0", "2A1", "2A2"]
        assert out["warning"].startswith("2A1 drawn and annotative, but AutoCAD was busy") and "second time" in out["warning"]
        assert [cad.doc.ModelSpace.made[i].TextGap for i in (0, 2)] == [0.625, 0.625]

    @pytest.mark.parametrize(("dimscale", "text"), [(1.0, 0.05), (0.05, 0.05), (0.0, 2.5), (50.0, 2.5)])
    def test_only_sizes_that_are_paper_sizes_are_put_back(self, cad, dimscale, text):
        """DIMSCALE 1: the style holds sizes in the model, and dividing those by the scale is right."""
        divides_by_fifty(cad)
        cad.doc.dimscale = dimscale
        out = call(draw.autocad_add_dimension(dimension_type="horizontal", point1=[0, 0], point2=[3000, 0], annotative=True))
        assert cad.doc.ModelSpace.made[0].TextHeight == text and "warning" not in out

    @pytest.mark.parametrize(("own_scale", "text"), [(1.0, 0.05), (20.0, 2.5)])
    def test_a_named_style_goes_by_its_own_scale(self, cad, monkeypatch, own_scale, text):
        divides_by_fifty(cad)
        draw_it = cad.doc.ModelSpace.AddDimAligned

        def styled(*args):
            made = draw_it(*args)
            object.__setattr__(made, "ScaleFactor", own_scale)
            return made

        cad.doc.ModelSpace.AddDimRotated = cad.doc.ModelSpace.AddDimAligned = styled
        monkeypatch.setattr(dimensions, "find_dim_style", lambda doc, name: name)
        call(dimensions.autocad_dimension_run(points=[[0, 0], [3000, 0]], offset=500, dim_style="ROOMS", annotative=True))
        assert cad.doc.ModelSpace.made[0].TextHeight == text

    def test_a_multileader_can_be_annotative(self, cad):
        out = call(annotate.autocad_add_multileader(landing=[100, 100], arrows=[[0, 0]], text="N", annotative=True))
        assert cad.calls == [("set_annotation_scales", {"handles": ["2A0"], "annotative": True})]
        assert out["annotative"] is True


def test_levels():
    assert risk_of("autocad_list_annotation_scales") is Risk.READ
    assert risk_of("autocad_annotation_scales") is Risk.CHANGE


def test_a_tools_own_warning_survives_a_failed_read_back():
    """created_payload used to write its read-back warning over the one the tool gave."""

    class Unreadable:
        Handle, Layer, ObjectName = "2A", "0", "AcDbText"

        @property
        def Document(self):  # noqa: N802 - COM name
            raise RuntimeError("busy")

    out = _shared.created_payload(Unreadable(), {}, warning="2A drawn, but not made annotative: busy.")
    assert out["verified"] is False
    assert out["warning"].startswith("2A drawn, but not made annotative") and "could not be read back" in out["warning"]
