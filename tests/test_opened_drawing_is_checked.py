"""A drawing Heron itself opened, its units read, is ready for a change (#309, D-175). No AutoCAD.

The guard (#48, D-98) stays whole for everything else: a drawing the modeller opened, or opened
again after Heron did, a read-only one, one whose units AutoCAD would not give, another AutoCAD.
"""

from __future__ import annotations

import asyncio
import json
from types import SimpleNamespace

import pytest
import test_drawing_events
from test_drawing_events import MARK, A, B, Plugin, change, history

from autocad_mcp.core import gate
from autocad_mcp.core.drawing_events import Mark, not_opened_here
from autocad_mcp.core.registry import tool_errors
from autocad_mcp.tools import document

plugged = test_drawing_events.plugged

OPENED = ({"kind": "opened", "drawing": B}, {"kind": "activated", "drawing": B})
ANSWER = {"opened": True, "name": "b.dwg", "path": B, "units": "millimeters", "read_only": False, "model_space_entities": 3}


@pytest.fixture
def opening(plugged, monkeypatch):
    """Heron opens B while A was the checked one: B comes to the front, and the plug-in says so."""
    monkeypatch.setattr(Plugin, "drawing_seq_at_begin", 4, raising=False)
    state = {"events": OPENED, "active": B, "front": B, "answer": dict(ANSWER), "pid_after": 1234, "lost": False}

    def run_open() -> dict:
        async def tool() -> str:
            Plugin.log = history(*state["events"], active=state["active"], lost=state["lost"])
            plugged["drawing"], plugged["pid"] = state["front"], state["pid_after"]
            return json.dumps(state["answer"])

        tool.__name__ = "autocad_open_drawing"
        answer = json.loads(asyncio.run(tool_errors(tool)()))
        Plugin.log = history()
        return answer

    state["run"] = run_open
    return state


def test_a_drawing_heron_opened_is_ready_for_the_next_change(opening):
    answer = opening["run"]()
    assert answer["checked"] is True
    assert "autocad_status is not needed" in answer["heron_note"]
    assert gate._last_drawing == B and gate._checked_mark == Mark(1234, "e1", 6)
    assert "REFUSED" not in change()


def test_opening_the_first_drawing_of_a_chat_counts_too(opening):
    gate.reset()
    opening["run"]()
    assert "REFUSED" not in change()


def test_the_project_notes_status_would_give_come_with_it(opening, monkeypatch):
    monkeypatch.setattr(gate.project_notes, "for_status", lambda drawing: {"scale": "1:50"} if drawing == B else None)
    assert opening["run"]()["project_notes"] == {"scale": "1:50"}


# --- the guard stays whole -------------------------------------------------------


def refused_next(opening, why: str):
    answer = opening["run"]()
    assert answer["checked"] is False and "Call autocad_status" in answer["heron_note"]
    assert why in answer["heron_note"], answer["heron_note"]
    assert gate._last_drawing == A and gate._checked_mark == MARK
    assert change().startswith("REFUSED")


def test_a_read_only_open_is_not_checked(opening):
    opening["answer"]["read_only"] = True
    refused_next(opening, "read-only")


@pytest.mark.parametrize("units", ["unknown", "", None])
def test_units_autocad_would_not_give_are_not_checked(opening, units):
    opening["answer"]["units"] = units
    refused_next(opening, "units")


def test_a_drawing_the_modeller_already_had_open_is_not_checked(opening):
    # AutoCAD only brings it to the front: no "opened" event, so it is the modeller's copy in memory.
    opening["events"] = ({"kind": "activated", "drawing": B},)
    refused_next(opening, "already open")


def test_opened_by_heron_then_closed_and_opened_by_hand_during_the_job(opening):
    opening["events"] = (*OPENED, {"kind": "closed", "drawing": B}, {"kind": "opened", "drawing": B})
    refused_next(opening, "closed or opened again")


def test_another_drawing_in_front_at_the_end_is_not_checked(opening):
    opening["events"], opening["active"], opening["front"] = (*OPENED, {"kind": "activated", "drawing": A}), A, A
    answer = opening["run"]()
    assert answer["checked"] is False and "another drawing is in front" in answer["heron_note"]
    assert gate._checked_mark == MARK


def test_another_autocad_in_front_at_the_end_is_not_checked(opening):
    opening["pid_after"] = 999
    refused_next(opening, "another drawing is in front")


def test_events_that_dropped_off_unread_are_not_a_yes(opening):
    opening["lost"] = True
    refused_next(opening, "cannot tell")


def test_a_plugin_that_cannot_tell_leaves_it_to_status(opening, monkeypatch):
    monkeypatch.setattr(Plugin, "drawing_seq_at_begin", None, raising=False)
    refused_next(opening, "cannot tell")


def test_the_same_path_opened_again_by_hand_afterwards_is_refused(opening):
    opening["run"]()
    Plugin.log = {**history(), "seq": 8, "events": [
        {"seq": 7, "kind": "closed", "drawing": B, "was": "", "at": "10:05:00"},
        {"seq": 8, "kind": "opened", "drawing": B, "was": "", "at": "10:06:00"}]}
    result = change()
    assert result.startswith("REFUSED") and "closed at 10:05:00 and opened again" in result


def test_the_same_drawing_in_another_autocad_is_refused(opening, plugged):
    opening["run"]()
    plugged["pid"] = 999
    assert "another AutoCAD is in front" in change()


def test_a_drawing_the_modeller_switches_to_afterwards_is_refused(opening, plugged):
    opening["run"]()
    plugged["drawing"] = A
    assert "The active drawing changed from" in change()


def test_with_the_plugin_checks_off_nothing_is_added(opening, monkeypatch):
    monkeypatch.setenv("HERON_AUTOCAD_BRIDGE", "off")
    assert "checked" not in opening["run"]()
    assert gate._last_drawing == A


def test_a_failed_open_adds_nothing(plugged):
    async def tool() -> str:
        return "Error: No file exists at 'x'."

    tool.__name__ = "autocad_open_drawing"
    assert asyncio.run(tool_errors(tool)()) == "Error: No file exists at 'x'."
    assert gate._last_drawing == A


def test_a_switch_still_needs_a_new_check(opening, plugged):
    # autocad_switch_drawing brings the modeller's own drawing forward and reads no units (D-175).
    async def tool() -> str:
        plugged["drawing"] = B
        return json.dumps({"active_drawing": "b.dwg", "path": B})

    tool.__name__ = "autocad_switch_drawing"
    assert "checked" not in json.loads(asyncio.run(tool_errors(tool)()))
    assert "The active drawing changed from" in change()


def test_the_judge_compares_names_without_case():
    assert not_opened_here(B, history({"kind": "opened", "drawing": B.upper()}, active=B.lower())) == ""


# --- the tool itself ----------------------------------------------------------------


def test_open_gives_the_ucs_warning_status_would_give(monkeypatch, tmp_path):
    path = tmp_path / "plan.dwg"
    path.write_bytes(b"x")
    values = {"INSUNITS": 4, "UCSORG": (100.0, 0.0, 0.0), "UCSXDIR": (1.0, 0.0, 0.0), "UCSYDIR": (0.0, 1.0, 0.0)}
    doc = SimpleNamespace(
        Name="plan.dwg", FullName=str(path), ReadOnly=False, ModelSpace=SimpleNamespace(Count=2), GetVariable=values.__getitem__
    )
    monkeypatch.setattr(document, "get_app", lambda **_: SimpleNamespace(Documents=SimpleNamespace(Open=lambda *_: doc)))

    async def here(fn):
        return fn()

    monkeypatch.setattr(document, "run", here)
    answer = json.loads(asyncio.run(document.autocad_open_drawing.__wrapped__(path=str(path))))
    assert answer["units"] == "millimeters" and "UCS" in answer["ucs_advice"]
    values["UCSORG"] = (0.0, 0.0, 0.0)
    assert "ucs_advice" not in json.loads(asyncio.run(document.autocad_open_drawing.__wrapped__(path=str(path))))
