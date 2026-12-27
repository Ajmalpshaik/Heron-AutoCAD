"""The live checks of jobs, undo and two drawings (CC, CF, CG, parts of CB and CD) judge right as right and wrong as wrong.

The recordings are written from the tools' own answer shapes; none of them was taken from a real AutoCAD.
"""

from __future__ import annotations

import asyncio

import pytest
from live_fakes import load, seq
from live_rows import Rows

checks = load("live_check_drawings")
lc = load("live_common")


def places(count):
    return [[500.0 * n, 0.0] for n in range(count)]


def finished(steps):
    return {"status": "finished", "steps_in_job": steps, "ran": {"first": 1, "last": steps, "count": steps}}


def stopped(step, why, did=False):
    return {"status": "stopped", "ran": {"first": 1, "last": step - 1, "count": step - 1},
            "stopped_at": {"step": step, "why": why, "did_its_work": did, "answer": None}}


def between(row, step):
    return stopped(step, f"The job is played in lc-{row}.dwg, and another call of this chat has checked lc-{row}-other.dwg since. "
                         f"Step {step} was not sent.")


BETWEEN = {"lc.job_reached": True, "lc.activate": None, "lc.bring_forward": None}
CUT_OFF = ("Error: This job was already played in this drawing (2026-12-27 10:00:00): step 6 was sent and its outcome is not known. "
           "Look at the drawing first.")
ALREADY = "Error: This job was already played in this drawing (2026-12-27 10:00:00): all 3 steps. start_at=1 plays the whole job again."
ELSEWHERE = ("Error: This job was played in lc-cg8.dwg (2026-12-27 10:00:00): all 3 steps. The drawing Heron last checked is lc-cg8-new.dwg. "
             "If that is the same drawing under a new name, its work is in it already. If it is another drawing, start_at=1 plays the whole job there.")
CHECKED = {"status": "checked", "steps_in_job": 12, "padlocks_needed": {"Changes": 11, "Admin": 1}}
SLIP = "Error: 1 of the 12 steps of 'lc-cc1-slip' cannot run as written, so none was sent:\n- step 11: Did you mean 'displacement'?"
MOVED = [[0.0, 3000.0], *places(30)[1:]]


def material_steps(repeat):
    first = {"result": {"name": "a", "note": "Apply it with autocad_apply_material."}}
    return {"ran": 5, "steps": [first, *[first if repeat else {"result": {"name": "b", "said_in_step": 1}}] * 4]}


MATERIALS = ["ByLayer", "Global", *(f"LC-CC8-{n}" for n in range(5))]
SHOW = {"steps": [{"tool": "autocad_draw_circle", "args": {"center": [0, 0], "radius": 11}}]}


def saved(action, name=None, steps=None, dry_run=False):
    if action == "list":
        return {"commands": []}
    if action == "show":
        return SHOW
    return {"dry_run": True, f"would_{action}": name} if dry_run else {"name": name}


def overwrites():
    """A dry run that saves all the same: the command has the new circle afterwards."""
    radius = [11]

    def answer(action, name=None, steps=None, dry_run=False):
        if action == "save" and steps:
            radius[0] = steps[0]["args"]["radius"]
        if action == "show":
            return {"steps": [{"args": {"radius": radius[0]}}]}
        return saved(action, name, steps, dry_run)

    return answer


PART_LINE = "DONE - 1 step did only part of its work (step 1); 2 added.\n\n"
PART = {"ran": 2, "steps": [], "hint": "Not every step did all of its work: step 1 (move)."}
SECOND = {
    "lc.second_chat_runs": True,
    "autocad_use_autocad": lambda pid=None, release=False: {"in_use": 4242, "connected": [{"pid": 4242}]},
    "autocad_status": {"heron": {"connected": True}}, "lc.end_second_chat": None,
}


def second_chat(refusal=ELSEWHERE, status='{"heron": {"connected": true}}'):
    def answer(tool, arguments=None, drawing=None):
        return {"autocad_status": status, "autocad_play_steps": refusal}.get(tool, "{}")

    return answer


ONLY_LOOKED = {"ran": 1, "steps": [{"result": {"would_detach": "LC-CG10"}}, {"result": {"handle": "L1"}}],
               "hint": "Not confirmed, so step 1 (autocad_manage_xref) only looked."}
OPENED = {"checked": True, "units": "Millimeters"}
REFUSED = "Error: This drawing was not checked yet. Call autocad_status first. Nothing was sent to AutoCAD."
BY_TOOL = [{"tool": "autocad_run_lisp", "calls": 3, "failed": 1}]
LISP_NO = ("NOTHING CHANGED - AutoCAD reported a LISP error, and no drawing object was added, changed or erased.\n\n"
           '{"result": null, "lisp_error": "bad argument type: consp 5"}')
CURVES = {"flat": [{"handle": "F1", "ObjectName": "AcDb2dPolyline"}], "mesh": [{"handle": "M1", "ObjectName": "AcDbPolygonMesh"}],
          "three_d": [{"handle": "P1", "ObjectName": "AcDb3dPolyline"}, {"handle": "P2", "ObjectName": "AcDb3dPolyline"}]}


def listed(flat=("F1",), three=("P1", "P2"), short=None):
    def answer(entity_type, summary_only=False):
        found = flat if entity_type == "polyline2d" else three
        if summary_only:
            return {"total_matching": len(found) if short is None else short}
        return {"entities": [{"handle": h} for h in found], "total_matching": len(found)}

    return answer


def linked(url, count=5):
    return {"changed": count, "objects": [{"handle": f"C{n}", "after": [{"url": url}]} for n in range(count)]}


def links(url):
    return {"objects": [{"handle": f"C{n}", "links": [{"url": url}]} for n in range(5)]}


FIRST, SECOND_URL = "https://example.com/first", "https://example.com/second"
SHEETS = ["LC-CD9-1", "LC-CD9-2", "LC-CD9-3"]

GOOD = {
    "CB3": {"autocad_open_drawing": OPENED, "autocad_draw_line": {"handle": "L1"}, "lc.exists": True},
    "CB4": {"autocad_open_drawing": lambda path, read_only=False: {"checked": not read_only}, "autocad_draw_line": REFUSED,
            "lc.objects": 0, "lc.is_open_for_reading_only": True},
    "CB5": {"autocad_gaps": seq({"by_tool": []}, {"by_tool": BY_TOOL}), "autocad_run_lisp": LISP_NO},
    "CB8": {"lc.by_hand_layer": None, "autocad_create_layout": {"created": True}, "lc.by_hand_variable": "Model",
            "autocad_draw_line": {"handle": "L1"}, "lc.by_hand_text": "T1", "autocad_get_extents": seq(
                {"min": [1000, 2000, 0], "max": [4000, 6000, 0]},
                {"min": [50, 130, 0], "max": [70, 133, 0], "note": "It is only on sheets, in sheet units."})},
    "CC1": {"autocad_play_steps": seq(CHECKED, SLIP), "lc.objects": 0},
    "CC2": {"autocad_play_steps": seq({"status": "paused", "next_step": 20}, finished(32)), "lc.circles": MOVED},
    "CC3": {"autocad_play_steps": "Error: Admin is off in AutoCAD, and 1 of the steps need it (step 6). No step was sent.", "lc.objects": 0},
    "CC5": {"autocad_play_steps": CUT_OFF, "lc.job_reached": True, "lc.circles": places(6)},
    "CC6": {**BETWEEN, "autocad_play_steps": stopped(7, "another drawing is in front", None), "lc.circles": seq([], places(6))},
    "CC7": {"autocad_play_steps": seq(finished(3), ALREADY), "lc.circles": places(3)},
    "CC8": {"autocad_sequence": material_steps(False), "lc.names_in": MATERIALS},
    "CD9": {"autocad_draw_line": {"handle": "L1"}, "autocad_sheet_set": {"count": 3, "complete": True}, "lc.by_hand_undo": None,
            "lc.tabs": seq(["Model", "Layout1"], ["Model", "Layout1", *SHEETS], ["Model", "Layout1"], ["Model", "Layout1"])},
    "CD10": {"autocad_draw_circle": seq(*({"handle": f"C{n}"} for n in range(5))), "lc.by_hand_undo": None,
             "autocad_hyperlinks": seq(linked(FIRST), linked(SECOND_URL)), "autocad_list_hyperlinks": links(FIRST)},
    "CF4": {"lc.by_hand_old_curves": CURVES, "autocad_list_entities": listed()},
    "CF5": {"lc.by_hand_old_curves": CURVES, "autocad_total_length": {"total_length": 2200.0, "rows": [{"layer": "0", "count": 2}]}},
    "CG1": {"lc.by_hand_layer": None, "lc.by_hand_current_layer": None, "lc.read_props": {"Layer": "LC-CG1"}, "autocad_sequence": {
        "steps": [{"result": {"handle": "C1"}}], "warning": "Not used: 'layer' in steps 1. Put it in args.layer."}},
    "CG2": {"autocad_saved_command": saved},
    "CG3": {"lc.by_hand_layer": None, "lc.by_hand_lock": None, "autocad_draw_circle": {"handle": "C1"}, "lc.objects": 4,
            "autocad_sequence": PART_LINE + lc.json.dumps(PART), "lc.circles": [[0.0, 1000.0], [500.0, 0.0], [1000.0, 0.0]]},
    "CG5": {**BETWEEN, "autocad_play_steps": between("cg5", 7), "lc.circles": seq([], places(6))},
    "CG6": {"autocad_play_steps": finished(11), "lc.drawing_names": ["lc-cg6-new.dwg"], "lc.circles": places(10)},
    "CG7": {**BETWEEN, "autocad_play_steps": finished(40), "lc.save_as": "lc-cg7-new.dwg", "lc.drawing_names": ["lc-cg7-new.dwg"],
            "lc.circles": places(40)},
    "CG8": {**SECOND, "autocad_play_steps": finished(3), "lc.save_as": "lc-cg8-new.dwg", "lc.second_chat": second_chat(),
            "lc.circles": places(3)},
    "CG10": {"lc.activate": None, "autocad_attach_xref": {"handle": "X1"}, "autocad_sequence": ONLY_LOOKED, "lc.exists": True,
             "lc.names_in": ["LC-CG10"]},
    "CG11": {**BETWEEN, "autocad_play_steps": between("cg11", 14), "lc.circles": seq([], places(10))},
}
BAD = [
    ("CB3", {"autocad_open_drawing": {"checked": False, "units": "mm"}}, "checked is False"),
    ("CB3", {"autocad_draw_line": REFUSED}, "not checked yet"),
    ("CB3", {"lc.exists": False}, "not in the drawing"),
    ("CB4", {"autocad_draw_line": {"handle": "L1"}}, "expected a refusal"),
    ("CB4", {"lc.objects": seq(0, 1)}, "something was drawn"),
    ("CB4", {"autocad_open_drawing": {"checked": True}}, "opened read-only"),
    ("CB5", {"autocad_gaps": {"by_tool": []}}, "the report counted"),
    ("CB5", {"autocad_run_lisp": "DONE - 0 added.\n\n{}"}, "for code that failed"),
    ("CB8", {"autocad_get_extents": {"min": [50, 50, 0], "max": [4000, 6000, 0]}}, "not that of the line"),
    ("CB8", {"autocad_get_extents": seq({"min": [1000, 2000], "max": [4000, 6000]}, {"min": [50, 130]})}, "no note"),
    ("CC1", {"autocad_play_steps": seq({**CHECKED, "padlocks_needed": {"Changes": 12}}, SLIP)}, "padlocks_needed"),
    ("CC1", {"autocad_play_steps": CHECKED}, "expected a refusal"),
    ("CC1", {"lc.objects": 10}, "a dry run drew 10"),
    ("CC2", {"lc.circles": [*MOVED, [500.0, 0.0]]}, "31 circles"),
    ("CC2", {"lc.circles": places(30)}, "the first ones"),
    ("CC2", {"autocad_play_steps": {"status": "paused", "next_step": 2}}, "not finished"),
    ("CC3", {"autocad_play_steps": finished(6)}, "not refused for Admin"),
    ("CC3", {"lc.objects": 5}, "5 object(s) were drawn"),
    ("CC5", {"autocad_play_steps": finished(40)}, "played again after a cancel"),
    ("CC5", {"lc.circles": [*places(6), [2500.0, 0.0]]}, "7 circles at 6 places"),
    ("CC6", {"autocad_play_steps": finished(40)}, "though another drawing was opened"),
    ("CC6", {"lc.circles": [[0.0, 0.0]]}, "in the other drawing"),
    ("CC6", {"lc.circles": seq([], places(8))}, "has 8 circles"),
    ("CC7", {"autocad_play_steps": finished(3)}, "expected a refusal"),
    ("CC7", {"lc.circles": [*places(3), *places(3)]}, "6 circles"),
    ("CC8", {"autocad_sequence": material_steps(True)}, "the sentence stands in steps"),
    ("CC8", {"lc.names_in": MATERIALS[:4]}, "2 of the five materials"),
    ("CD9", {"lc.tabs": seq(["Model"], ["Model", *SHEETS], ["Model", *SHEETS[:2]], ["Model", *SHEETS[:2]])}, "one Ctrl+Z left"),
    ("CD9", {"autocad_sheet_set": {"count": 2, "complete": False}}, "count 2"),
    ("CD10", {"autocad_list_hyperlinks": links(SECOND_URL)}, "after one Ctrl+Z"),
    ("CD10", {"autocad_hyperlinks": seq(linked(FIRST), linked(SECOND_URL, 4))}, "changed 4"),
    ("CF4", {"autocad_list_entities": listed(flat=("F1", "P1"))}, "polyline2d"),
    ("CF4", {"autocad_list_entities": listed(three=("P1", "P2", "M1"))}, "polyline3d"),
    ("CF4", {"autocad_list_entities": listed(short=4)}, "summary_only"),
    ("CF5", {"autocad_total_length": {"total_length": 5000.0, "rows": [{"count": 4}]}}, "total_length is 5000"),
    ("CG1", {"lc.read_props": {"Layer": "0"}}, "not on the current one"),
    ("CG1", {"autocad_sequence": {"steps": [{"result": {"handle": "C1"}}]}}, "the warning does not name"),
    ("CG2", {"autocad_saved_command": overwrites()}, "has radius 22"),
    ("CG3", {"lc.circles": places(3)}, "the circles are at"),
    ("CG3", {"autocad_sequence": "DONE - 2 added.\n\n" + lc.json.dumps(PART)}, "the first line does not say it"),
    ("CG5", {"autocad_play_steps": finished(40)}, "though another drawing came to the front"),
    ("CG5", {"autocad_play_steps": stopped(7, "it stopped")}, "does not name both drawings"),
    ("CG5", {"lc.circles": [[0.0, 0.0]]}, "in the other drawing"),
    ("CG6", {"autocad_play_steps": stopped(7, "the drawing has another name")}, "not finished"),
    ("CG6", {"lc.circles": places(5)}, "5 circles, not 10"),
    ("CG7", {"autocad_play_steps": stopped(7, "the drawing has another name")}, "not finished"),
    ("CG7", {"lc.circles": places(39)}, "39 circles"),
    ("CG8", {"lc.second_chat": second_chat(refusal='{"status": "finished"}')}, "expected a refusal"),
    ("CG8", {"lc.circles": places(6)}, "6 circles"),
    ("CG10", {"lc.names_in": []}, "the xref is gone"),
    ("CG10", {"autocad_sequence": {**ONLY_LOOKED, "ran": 2}}, "ran is 2"),
    ("CG11", {"autocad_play_steps": between("cg11", 5)}, "not a list"),
    ("CG11", {"autocad_play_steps": finished(70)}, "though another drawing came to the front"),
    ("CG11", {"lc.circles": [[0.0, 0.0]]}, "in the other drawing"),
]
NOT_RUN = [
    ("CC5", {"lc.job_reached": False}, "could not be cancelled"),
    ("CC5", {"autocad_play_steps": "Error: This job was already played in this drawing (x): it got to step 5."}, "between two steps"),
    ("CC6", {"lc.job_reached": False}, "did not come to step"),
    ("CG5", {"lc.job_reached": False}, "did not come to step"),
    ("CG2", {"autocad_saved_command": lambda action: {"commands": [{"name": checks.COMMAND}]}}, "already"),
    ("CG8", {"lc.second_chat": second_chat(status='{"heron": {"connected": true, "in_use_by_another_chat": true}}')}, "could not take"),
    ("CF4", {"lc.by_hand_old_curves": {**CURVES, "flat": [{"handle": "F1", "ObjectName": "AcDbPolyline"}]}}, "other objects"),
]

ROWS = Rows(checks, GOOD, BAD, NOT_RUN)


def test_every_row_has_a_recording_it_passes_and_one_it_fails():
    ROWS.complete()


@pytest.mark.parametrize("row", GOOD)
def test_a_right_drawing_passes(monkeypatch, row):
    verdict = ROWS.play(monkeypatch, row)
    assert verdict.passed, verdict.evidence
    assert verdict.called("closed")[0]["names"], "the row worked in no drawing of its own"


@pytest.mark.parametrize(("row", "change", "words"), BAD)
def test_a_wrong_drawing_fails(monkeypatch, row, change, words):
    verdict = ROWS.play(monkeypatch, row, change)
    assert not verdict.passed and not verdict.refused, verdict.evidence
    assert words in verdict.evidence


@pytest.mark.parametrize(("row", "change", "words"), NOT_RUN)
def test_a_set_up_that_is_not_there_is_not_run(monkeypatch, row, change, words):
    verdict = ROWS.play(monkeypatch, row, change)
    assert verdict.refused, verdict.evidence
    assert words in verdict.evidence


def test_a_job_that_was_over_too_soon_is_not_a_pass(monkeypatch):
    """The job ended before the runner could act: nothing was measured, so the row is not run."""

    async def reached(path, step, seconds=12.0):
        await asyncio.sleep(0.05)
        return True

    row = ROWS.checks["CG7"]
    monkeypatch.setattr(checks, "_play_raw", _at_once)
    monkeypatch.setattr(checks.lc, "job_reached", reached)
    with pytest.raises(lc.Refused, match="over before"):
        asyncio.run(checks._during(lc.Context(), None, 5, None))
    assert row.group == "CG"


async def _at_once(ctx, path, **asked):
    return "{}"


@pytest.mark.parametrize("status", ["finished", "stopped"])
def test_a_job_that_ends_while_the_runner_acts(monkeypatch, status):
    """Finished in that moment: it may have been too late to stop it, so not run. Stopped: that is the answer to judge."""

    async def plays(ctx, path, **asked):
        await asyncio.sleep(0.05)
        return lc.json.dumps({"status": status})

    async def reached(path, step, seconds=12.0):
        return True

    monkeypatch.setattr(checks, "_play_raw", plays)
    monkeypatch.setattr(checks.lc, "job_reached", reached)
    job = checks._during(lc.Context(), None, 5, lambda: asyncio.sleep(0.2))
    if status == "stopped":
        assert asyncio.run(job)["status"] == "stopped"
    else:
        with pytest.raises(lc.Refused, match="came to its end"):
            asyncio.run(job)


def test_the_saved_command_of_the_row_is_always_deleted(monkeypatch):
    verdict = ROWS.play(monkeypatch, "CG2", {"autocad_saved_command": overwrites()})
    last = verdict.called("autocad_saved_command")[-1]
    assert last["action"] == "delete" and not last.get("dry_run")


def test_the_job_files_leave_no_record(monkeypatch):
    forgotten = []
    monkeypatch.setattr(checks.lc, "forget_job", lambda path: forgotten.append(path.name))
    ROWS.play(monkeypatch, "CC7", {"lc.circles": []})
    assert forgotten == ["lc-cc7.json", "lc-cc7.json"]  # before the row, and after it failed


def test_the_second_chat_is_ended_also_when_the_row_fails(monkeypatch):
    verdict = ROWS.play(monkeypatch, "CG8", {"lc.second_chat": second_chat(refusal="{}")})
    assert verdict.called("lc.end_second_chat")
