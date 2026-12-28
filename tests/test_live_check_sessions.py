"""The live checks of several AutoCADs and chats (BP, BS, parts of CB and CD) judge right as right and wrong as wrong.

The recordings are written from the tools' own answer shapes; none of them was taken from a real AutoCAD.
"""

from __future__ import annotations

import pytest
from live_fakes import load, seq
from live_rows import Rows

from autocad_mcp.core.releases import RELEASES

checks = load("live_check_sessions")
lc = load("live_common")

NOTHING = "REFUSED - nothing was sent to AutoCAD.\n\n"
NO_PATTERN = NOTHING + ("Error: autocad_list_layers has no parameter 'pattern'. It takes: name, include_entity_counts. "
                        "Nothing was sent to AutoCAD.")
NO_DRYRUN = NOTHING + "Error: autocad_delete_entities has no parameter 'dryrun'. Did you mean 'dry_run'? Nothing was sent to AutoCAD."
DRY = 'DONE - a dry run, everything was taken back.\n\n{"deleted": 1, "dry_run": true}'
STEP_2 = "Error: step 2 (autocad_list_layers) has no parameter 'pattern'. Nothing was sent to AutoCAD."

# --- two AutoCADs: process 11, where the run works, and process 22 ---------------------------------

A, B = 11, 22
_in = {"use": A}


def use(pid=None, release=False):
    if pid is not None:
        _in["use"] = pid
    return {"connected": [{"pid": A}, {"pid": B}], "in_use": _in["use"]}


def by_process(in_first, in_second):
    return lambda **_: in_first if _in["use"] == A else in_second


def status_of_many(text):
    def answer():
        return {"heron": {"connected": True}} if _in["use"] else text

    return answer


MANY = ("Error: 2 AutoCADs are connected to Heron: AutoCAD 2027 with a.dwg in front (process 11); AutoCAD 2027 with "
        "Drawing1.dwg in front (process 22). Heron will not guess which one you mean. Nothing was sent to AutoCAD.")
CROSSED = ("Error: Heron's last change was in another AutoCAD (process 22), and this chat now works in process 11. Press Ctrl+Z in "
           "that AutoCAD if you want it gone. Nothing was changed.")
TWO = {
    "autocad_use_autocad": use, "autocad_status": {"heron": {"connected": True}},
    "lc.read_padlocks": {"changes": True, "ask_to_keep": False}, "autocad_draw_circle": {"handle": "C1"},
    "autocad_draw_line": {"handle": "L1"},
}


def log(process, count, at="10:00:00.000"):
    return [f"{at} [{process}:1] begin autocad_draw_circle (Change) on x.dwg"] * count


WHOLE = [*log(A, 12), *log(B, 12), "10:00:01.000 [22:1] end 5 ok 12 ms"]
OLD_LINES = ["09:00:00.000 [7] an old line"]

# --- two chats in one AutoCAD ------------------------------------------------------------------------

HELD = {"heron": {"connected": True, "in_use_by_another_chat": True, "message": (
    "This AutoCAD is in use by another chat. It last worked 2 s ago. It frees itself after 3 quiet minutes. To free it now, press "
    "Free this AutoCAD on the Heron tab in AutoCAD (or type HERONFREE). Nothing was sent to AutoCAD.")}}
FREE = {"heron": {"connected": True}}
IN_USE = "Error: This AutoCAD is in use by another chat. It frees itself after 3 quiet minutes. Nothing was sent to AutoCAD."


def second(circle='{"handle": "C1"}', released=(A,)):
    def answer(tool, arguments=None, drawing=None):
        if tool == "autocad_draw_circle":
            return circle
        if tool == "autocad_use_autocad" and (arguments or {}).get("release"):
            return lc.json.dumps({"released": list(released), "note": "Let go of process 11: another chat can use it now."})
        return '{"heron": {"connected": true}}'

    return answer


CHAT = {"lc.second_chat_runs": True, "autocad_use_autocad": {"in_use": A, "connected": [{"pid": A}]}, "lc.second_chat": second(), "lc.end_second_chat": None,
        "lc.circles": [[0.0, 0.0]], "autocad_draw_line": {"handle": "L1"}, "lc.exists": True}
PLUGIN, SERVER = RELEASES[-1]
MATCH = {"heron": {"connected": True, "versions": f"MATCH - plug-in {PLUGIN} and server {SERVER} were released together."}}
OTHER = {"heron": {"versions": "DIFFERENT RELEASES - plug-in 1.9.2 and server 1.12.0 did not come in one release. The plug-in is the older part."}}

GOOD = {
    "BP1": {"lc.as_chat": NO_PATTERN},
    "BP2": {"autocad_draw_line": seq({"handle": "L1"}, {"handle": "L2"}), "lc.as_chat": seq(NO_DRYRUN, DRY), "lc.by_hand_undo": None,
            "lc.exists": lambda handle: handle == "L1"},
    "BP3": {"autocad_draw_line": {"handle": "L1"}, "lc.as_chat": STEP_2, "lc.objects": 1},
    "BS1": {**TWO, "autocad_status": status_of_many(MANY), "lc.no_autocad_picked": lambda: _in.update(use=None)},
    "BS2": {**TWO, "lc.circles": by_process([], [[0.0, 0.0]])},
    "BS3": {**TWO, "lc.circles": by_process([[200.0, 0.0]], [[100.0, 0.0]])},
    "BS5": {**TWO, "autocad_undo_last": CROSSED, "lc.exists": True},
    "BS7": {**CHAT, "autocad_status": seq(HELD, FREE), "autocad_draw_line": IN_USE, "lc.objects": 1},
    "BS8": {**CHAT, "autocad_status": seq(HELD, FREE, FREE)},
    "BS9": {**CHAT, "autocad_status": seq(HELD, FREE, FREE)},
    "CB1": {"autocad_status": MATCH},
    "CB2": {**CHAT, "autocad_status": seq(HELD, FREE)},
    "CD8": {**TWO, "lc.second_chat_runs": True, "lc.second_chat": second(), "lc.end_second_chat": None, "lc.addin_log_lines": seq(OLD_LINES, [*OLD_LINES, *WHOLE])},
}
BAD = [
    ("BP1", {"lc.as_chat": 'DONE\n\n{"layers": []}'}, "the first line is"),
    ("BP1", {"lc.as_chat": NOTHING + "Error: something else was wrong."}, "does not name 'pattern'"),
    ("BP2", {"lc.as_chat": NO_DRYRUN, "lc.exists": False}, "the line is gone all the same"),
    ("BP2", {"lc.exists": True}, "left an undo step"),
    ("BP2", {"lc.as_chat": seq(NO_DRYRUN, "Error: no.")}, "the real dry run was refused"),
    ("BP2", {"lc.exists": seq(True, True, False, False)}, "the dry run erased"),
    ("BP3", {"lc.objects": 2}, "has 2 objects"),
    ("BP3", {"lc.as_chat": '{"ran": 1}'}, "expected a refusal"),
    ("BP3", {"lc.as_chat": "Error: step 1 is wrong."}, "does not name step 2"),
    ("BS1", {"autocad_status": FREE}, "expected a refusal"),
    ("BS1", {"autocad_status": status_of_many("Error: 2 AutoCADs are connected to Heron: AutoCAD 2027 (process 11).")}, "[22] is not named"),
    ("BS2", {"lc.circles": by_process([[0.0, 0.0]], [])}, "circles in process 22"),
    ("BS3", {"lc.circles": by_process([[200.0, 0.0], [100.0, 0.0]], [])}, "was sent there"),
    ("BS5", {"autocad_undo_last": {"undone": "Draw Line"}}, "expected a refusal"),
    ("BS5", {"lc.exists": by_process(False, True)}, "circle in process 11 is gone"),
    ("BS5", {"lc.exists": by_process(True, False)}, "line in process 22 is gone"),
    ("BS7", {"autocad_status": FREE}, "does not say 'in use by another chat'"),
    ("BS7", {"autocad_status": {"heron": {**HELD["heron"], "message": HELD["heron"]["message"].replace("2 s ago", "a while ago")}}},
     "how long ago"),
    ("BS7", {"autocad_draw_line": {"handle": "L1"}}, "expected a refusal"),
    ("BS7", {"lc.objects": 2}, "has 2 objects"),
    ("BS8", {"autocad_status": seq(HELD, HELD, FREE)}, "still held after that chat ended"),
    ("BS8", {"lc.exists": False}, "the line is not in the drawing"),
    ("BS9", {"lc.second_chat": second(released=())}, "it let go of []"),
    ("BS9", {"autocad_status": seq(HELD, HELD, FREE)}, "it is still held"),
    ("CB1", {"autocad_status": OTHER}, "does not name the plug-in's version"),
    ("CB1", {"autocad_status": {"heron": {"versions": f"NOT KNOWN - plug-in {PLUGIN} and server {SERVER}"}}}, "the one of this release"),
    ("CB2", {"autocad_status": {"heron": {"connected": False, "message": "press Heron"}}}, "connected False"),
    ("CB2", {"autocad_status": seq({**HELD, "units": "mm"}, FREE)}, "tells about the drawing"),
    ("CD8", {"lc.addin_log_lines": seq([], [*WHOLE, "half a li" + WHOLE[0]])}, "1 line(s) are not whole"),
    ("CD8", {"lc.addin_log_lines": seq([], [*WHOLE, WHOLE[0] + WHOLE[1]])}, "1 line(s) are not whole"),
    ("CD8", {"lc.addin_log_lines": seq([], WHOLE[1:])}, "the log has begun {11: 11, 22: 12}"),
]
ALONE = {"autocad_use_autocad": {"connected": [{"pid": A}], "in_use": A}}
NOT_RUN = [
    *((row, ALONE, "needs a second AutoCAD") for row in ("BS1", "BS2", "BS3", "BS5", "CD8")),
    ("BS2", {"lc.read_padlocks": {"changes": False}}, "turn Changes on"),
    ("BS3", {"lc.read_padlocks": {"changes": True, "ask_to_keep": True}}, "Ask to Keep off"),
    ("BS7", {"lc.second_chat": second(circle="Error: Changes is off.")}, "could not draw"),
    ("BS8", {"autocad_status": FREE}, "proves nothing"),
    ("BS9", {"autocad_status": FREE}, "proves nothing"),
    ("CB2", {"lc.circles": []}, "no second chat at work"),
]

ROWS = Rows(checks, GOOD, BAD, NOT_RUN)
LOOKS_ONLY = {"BS1", "CB1"}  # they change nothing, so they need no drawing of their own
TWO_ROWS = ("BS1", "BS2", "BS3", "BS5", "CD8")


@pytest.fixture(autouse=True)
def _first_autocad(monkeypatch):
    monkeypatch.setattr(checks, "QUIET", 0)
    _in["use"] = A
    yield
    assert _in["use"] == A, "the row left the run in the other AutoCAD"


def test_every_row_has_a_recording_it_passes_and_one_it_fails():
    ROWS.complete()


@pytest.mark.parametrize("row", GOOD)
def test_a_right_drawing_passes(monkeypatch, row):
    verdict = ROWS.play(monkeypatch, row)
    assert verdict.passed, verdict.evidence
    assert verdict.called("closed")[0]["names"] or row in LOOKS_ONLY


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


@pytest.mark.parametrize("change", [{}, {"lc.circles": [], "lc.exists": False, "autocad_draw_circle": "Error: AutoCAD is busy."}])
@pytest.mark.parametrize("row", ("BS2", "BS3", "BS5"))
def test_each_drawing_is_closed_in_the_autocad_it_was_opened_in(monkeypatch, row, change):
    verdict = ROWS.play(monkeypatch, row, change)
    assert verdict.passed is (change == {})
    now, opened, closed = A, {}, {}
    for name, asked in verdict.calls:
        if name == "autocad_use_autocad" and "pid" in asked:
            now = asked["pid"]
        elif name == "lc.fresh":
            opened[asked["name"]] = now
        elif name == "lc.close_drawing":
            closed[asked["name"]] = now
    assert opened == closed and set(opened.values()) == {A, B}


def test_the_rows_for_two_autocads_say_so_when_there_is_one():
    for row in TWO_ROWS:
        assert "a second AutoCAD open" in lc.unmet(ROWS.checks[row].needs, {"new_plugin": True, "second_autocad": False})


def test_an_older_plug_in_is_the_other_half_of_the_versions_row(monkeypatch):
    verdict = ROWS.play(monkeypatch, "CB1", {"autocad_status": OTHER}, plugin="1.9.2")
    assert verdict.passed and "Not read: with the plug-in of this release" in verdict.evidence


@pytest.mark.parametrize("row", ("BS7", "BS8", "BS9", "CB2", "CD8"))
def test_the_second_chat_never_outlives_its_row(monkeypatch, row):
    verdict = ROWS.play(monkeypatch, row, {"lc.second_chat": "Error: it cannot"})
    assert not verdict.passed and verdict.called("lc.end_second_chat")
