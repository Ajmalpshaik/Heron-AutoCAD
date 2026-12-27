"""A window preview frames world corners whatever the screen shows (#299, D-160).

On 2026-12-06 (fan-coil CAD blocks, AutoCAD 2027) the drawing was left in a
south-west iso view after autocad_set_3d_view, and a window preview over
world-XY corners showed the wrong part of the drawing. Setting the view to top
first gave the right picture. So, in model space, a window preview out of plan
now takes its picture from a plan view of the world and puts the modeller's
view back afterwards. What COM cannot put back without a command (a UCS other
than World, a twisted view) is refused in plain words, before anything changes.
"""

from __future__ import annotations

import json
from types import SimpleNamespace

import pytest
from test_preview_extents import PreviewDoc

from autocad_mcp.tools import document

ISO = (-1.0, -1.0, 1.0)


# What the screen shows: the numbers a view must have again after the picture.
SCREEN = {"TARGET": (2500.0, 1200.0, 300.0), "VIEWCTR": (2550.0, 1250.0, 0.0), "VIEWSIZE": 5200.0}


class Viewport:
    """The active model viewport as COM gives it: the view from BEFORE the last zoom and orbit (seen live)."""

    def __init__(self, direction, events):
        self.events = events
        self.state = {
            "Direction": (0.0, 0.0, 1.0),
            "Target": (0.0, 0.0, 0.0),
            "Center": (40.0, -15.0),
            "Height": 700.0,
            "Width": 1200.0,
        }

    def __getattr__(self, name):
        state = self.__dict__.get("state", {})
        if name in state:
            return state[name]
        raise AttributeError(name)

    def __setattr__(self, name, value):
        if name in ("events", "state"):
            object.__setattr__(self, name, value)
            return
        value = tuple(value.value) if hasattr(value, "value") else value
        self.state[name] = value
        self.events.append(("view", name, value))


class Doc3D(PreviewDoc):
    """A drawing whose screen is a 3D view; the screen follows the viewport once it is made active again."""

    def __init__(self, view_dir=ISO, perspective=0, **kwargs):
        super().__init__(view_dir=view_dir, **kwargs)
        self.vars["PERSPECTIVE"] = perspective
        self.vars.update(SCREEN)
        self.Application = SimpleNamespace(ZoomCenter=self._zoom_centre)
        self.refuse_zoom = False
        self.viewport = Viewport(view_dir, self.events)
        self.refuse_direction = False

    def _zoom_centre(self, centre, height):
        if self.refuse_zoom:
            return
        self.vars.update(VIEWCTR=tuple(centre.value), VIEWSIZE=height)
        self.events.append(("call", "ZoomCenter"))

    @property
    def ActiveViewport(self):  # noqa: N802 - COM's name
        return self.viewport

    @ActiveViewport.setter
    def ActiveViewport(self, viewport):  # noqa: N802 - COM's name
        if self.refuse_direction:
            return
        state = viewport.state
        self.vars.update(VIEWDIR=state["Direction"], TARGET=state["Target"],
                         VIEWCTR=(*state["Center"], 0.0), VIEWSIZE=state["Height"])
        self.events.append(("call", "ActiveViewport"))

    def SetVariable(self, name, value):
        super().SetVariable(name, value)
        self.events.append(("setvar", name, value))


@pytest.fixture
def make_doc(monkeypatch):
    def make(**kwargs):
        fake = Doc3D(**kwargs)

        async def run(fn):
            return fn()

        monkeypatch.setattr(document, "run", run)
        monkeypatch.setattr(document, "get_doc", lambda: fake)
        return fake

    return make


def _info(result) -> dict:
    return json.loads(result[-1])


async def _window(**kwargs):
    return await document.autocad_preview(area="window", corner1=[0, 0], corner2=[400, 200], **kwargs)


class TestAWindowIn3DIsTakenFromPlan:
    async def test_the_picture_is_plotted_while_the_screen_looks_straight_down(self, make_doc):
        doc = make_doc()
        await _window(detail=1)
        assert len(doc.Plot.calls) == 1
        plotted = doc.events.index(("call", "PlotToFile"))
        down = doc.events.index(("view", "Direction", (0.0, 0.0, 1.0)))
        assert down < plotted
        # The window is the world corners asked for.
        assert doc.ActiveLayout.state["windows"] == [([0.0, 0.0], [400.0, 200.0])]

    async def test_the_modellers_view_is_put_back_after(self, make_doc):
        doc = make_doc()
        info = _info(await _window(detail=1))
        # What the screen showed, not what the viewport object said (rows BO1, BO15; D-196).
        assert doc.vars["VIEWDIR"] == ISO
        assert {name: doc.vars[name] for name in SCREEN} == SCREEN
        plotted = doc.events.index(("call", "PlotToFile"))
        assert doc.events.index(("view", "Direction", ISO)) > plotted
        assert "plan view" in info["view_note"] and "put back" in info["view_note"]
        assert "warning" not in info

    async def test_a_perspective_view_is_plotted_flat_and_put_back_in_perspective(self, make_doc):
        doc = make_doc(perspective=1)
        await _window(detail=1)
        assert doc.events.index(("setvar", "PERSPECTIVE", 0)) < doc.events.index(("call", "PlotToFile"))
        assert doc.vars["PERSPECTIVE"] == 1
        # Turned on before the zoom, AutoCAD moves the camera (row BO2).
        assert doc.events.index(("call", "ZoomCenter")) < doc.events.index(("setvar", "PERSPECTIVE", 1))

    async def test_a_zoom_that_does_not_come_back_is_said(self, make_doc):
        doc = make_doc()
        doc.refuse_zoom = True
        assert "the view's zoom" in _info(await _window(detail=1))["warning"]

    async def test_close_ups_of_the_window_now_split_as_in_plan(self, make_doc):
        doc = make_doc()
        info = _info(await _window(detail=2))
        assert len(doc.Plot.calls) == 5
        assert "detail_skipped" not in info

    async def test_a_plan_view_is_left_alone(self, make_doc):
        doc = make_doc(view_dir=(0.0, 0.0, 1.0))
        info = _info(await _window(detail=1))
        assert not [event for event in doc.events if event[0] == "view"]
        assert "view_note" not in info

    async def test_a_sheet_window_is_left_alone_in_any_model_view(self, make_doc):
        doc = make_doc(model=False)
        info = _info(await _window(detail=1))
        assert not [event for event in doc.events if event[0] == "view"]
        assert "view_note" not in info

    async def test_an_extents_preview_in_3d_is_left_as_it_was(self, make_doc):
        doc = make_doc()
        await document.autocad_preview(detail=1)
        assert not [event for event in doc.events if event[0] == "view"]

    async def test_a_view_that_will_not_turn_to_plan_is_refused_and_put_back(self, make_doc):
        doc = make_doc()
        doc.refuse_direction = True
        result = await _window(detail=1)
        assert isinstance(result, str) and result.startswith("Error:")
        assert "plan" in result and "Nothing was changed" in result
        assert not doc.Plot.calls
        assert doc.vars["VIEWDIR"] == ISO


class TestWhatCannotBePutBackIsRefused:
    async def test_a_ucs_other_than_world_is_refused_naming_the_fix(self, make_doc):
        doc = make_doc(view_dir=(0.0, 0.0, 1.0))
        doc.vars["WORLDUCS"] = 0
        result = await _window(detail=1)
        assert isinstance(result, str) and result.startswith("Error:")
        assert "autocad_set_ucs" in result and "area='view'" in result and "Nothing was changed" in result
        assert not doc.Plot.calls
        assert not [event for event in doc.events if event[0] == "view"]

    async def test_a_twisted_view_is_refused_naming_the_fix(self, make_doc):
        doc = make_doc(view_dir=(0.0, 0.0, 1.0))
        doc.vars["VIEWTWIST"] = 0.5
        result = await _window(detail=1)
        assert isinstance(result, str) and result.startswith("Error:")
        assert "PLAN" in result and "area='view'" in result
        assert not doc.Plot.calls


class TestTheViewTurnIsAnUndoStep:
    """The turn to plan and back are view steps in AutoCAD's undo list, as a zoom is (D-143, D-160)."""

    @pytest.fixture
    def last(self, monkeypatch):
        from autocad_mcp.core import gate

        change = {"views_since": 0, "marked": False}
        monkeypatch.setattr(gate, "_last_change", change)
        return change

    async def test_a_window_taken_from_plan_counts_as_a_step_since_the_last_change(self, make_doc, last):
        make_doc()
        await _window(detail=1)
        # Unmarked, one UNDO step back would now be the view, so autocad_undo_last refuses.
        assert last["views_since"] == 1

    async def test_a_window_in_plan_is_no_step(self, make_doc, last):
        make_doc(view_dir=(0.0, 0.0, 1.0))
        await _window(detail=1)
        assert last["views_since"] == 0
