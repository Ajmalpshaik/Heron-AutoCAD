"""Rows D9, D10 and D29 of the live checks, which failed on 2026-12-26 for the check's own reasons,
and the plug-in's side of rows AB10, AC7, AE2 and BW3: what cannot be tested without AutoCAD is at
least there, in the right order.
"""

from __future__ import annotations

import re
from pathlib import Path

from live_fakes import load, play

from autocad_mcp.tools import sequence

live_check = load("live_check")
lc = load("live_common")
ADDIN = Path(__file__).resolve().parents[1] / "autocad" / "Heron.AutoCAD.Addin"


def source(name: str) -> str:
    return (ADDIN / name).read_text(encoding="utf-8")


def between(text: str, start: str, end: str) -> str:
    assert text.count(start) == 1, f"{start!r} is there {text.count(start)} times"
    return text.split(start)[1].split(end)[0]


def context(**store) -> lc.Context:
    ctx = lc.Context(version="27.0", padlocks={"changes": True, "admin": True, "publish": True})
    ctx.store.update(store)
    return ctx


def sheet(paper, **more):
    return {"created": True, "layout": "LC-A1", "paper": {"paper": paper}, "sheet": {"frame": [], "drawing_space": []}, **more}


def test_d9_has_the_paper_of_d8_also_when_d8_judged_it_wrong(monkeypatch):
    """D8 failed on the size and never kept it, so D9 stopped with KeyError: 'a1_paper'."""
    ctx = context()
    first = play(monkeypatch, live_check.d8_a_sheet_is_made_with_its_paper,
                 {"autocad_create_layout": sheet([33.1102, 23.3858])}, ctx)
    assert not first.passed
    second = play(monkeypatch, live_check.d9_a_copied_sheet_carries_its_setup,
                  {"autocad_create_layout": sheet([33.1102, 23.3858])}, ctx)
    assert second.passed, second.evidence


def test_d9_says_so_when_there_is_no_paper_to_compare_with(monkeypatch):
    verdict = play(monkeypatch, live_check.d9_a_copied_sheet_carries_its_setup, {}, context(layout="LC-A1"))
    assert not verdict.passed and "D8 did not read back" in verdict.evidence


def test_d10_names_the_plotter_as_the_register_does(monkeypatch):
    rows = [{"name": n, "written": {"paper_size": "ISO full bleed A3"}} for n in ("Layout1", "Layout2")]
    verdict = play(monkeypatch, live_check.d10_page_setup_reaches_every_sheet,
                   {"autocad_page_setup": {"count": 2, "layouts": rows}})
    assert verdict.passed, verdict.evidence
    assert verdict.called("autocad_page_setup")[0]["plotter"] == "DWG To PDF.pc3"


def test_d29_uses_a_step_that_a_locked_layer_really_stops(monkeypatch):
    """AutoCAD draws a new line on a locked layer without a word; changing one there is refused."""
    counts = iter([10, 12])

    async def count() -> int:
        return next(counts)

    monkeypatch.setattr(live_check, "entity_count", count)
    verdict = play(monkeypatch, live_check.d29_a_step_that_fails_at_run_time_stops_the_rest, {
        "autocad_batch_draw": {"created": 1, "handles": ["2A"]},
        "autocad_set_layer_state": {},
        "autocad_sequence": {"ran": 2, "failed": 1, "skipped": 1, "hint": "Stopped at step 3."},
    })
    assert verdict.passed, verdict.evidence
    planned = sequence.plan_steps(verdict.called("autocad_sequence")[0]["steps"])
    third = planned[2]
    assert third["tool"] == "autocad_edit_vertex" and third["args"]["handle"] == "2A"


class TestThePlugInsSide:
    def test_a_data_link_takes_its_name_from_the_tested_rule(self):
        """AC7: AutoCAD refused the ':' of A1:D6 at DataLink.Name."""
        assert re.search(r"Name = FreeName\(links, LinkName\.For\(", source("ExcelTables.cs"))

    def test_a_dimension_is_drawn_again_once_it_has_its_scale(self):
        """AB10: after every scale is on it, and only when something was written."""
        body = between(source("AnnotationScales.cs"), "public static RunResult Set(", "private static List<AnnotationScale> Scales(")
        redraw = body.index("dimension.RecomputeDimensionBlock(true)")
        assert body.rindex("obj.RemoveContext(scale)") < redraw < body.rindex("objects.Add(")
        assert "obj.IsWriteEnabled && obj is Dimension dimension" in body

    def test_a_camera_starts_from_the_view_on_screen(self):
        """AE2: a blank view record says nothing of the visual style."""
        body = between(source("RenderView.cs"), "public static RunResult AddCameraView(", "public static RunResult SetSun(")
        assert "using (var look = doc.Editor.GetCurrentView())" in body
        assert "using (var look = new ViewTableRecord())" not in body

    def test_a_distant_lights_target_says_the_same_as_its_direction(self):
        """BW3: Direction alone does not come back with undo, and the target stayed 0,0,0."""
        made = source("RenderSetup.cs").split("if (type == Gi.DrawableType.DistantLight)")[1].split("}")[0]
        assert made.index("light.TargetLocation = target") < made.index("light.Direction = aim")
        changed = between(source("RenderView.cs"), 'if (kind.Kind == "distant")', "if (!kind.Aimed)")
        order = [changed.index(line) for line in ("light.Position = place", "light.TargetLocation = goal", "light.Direction = way")]
        assert order == sorted(order) and "LightAim.Target(" in changed
