"""A failure is logged as a failure, and the log agrees with the answer's first line (#359, D-175).

A LISP error, a time-out and code that stopped part-way come back as JSON, not as "Error: ...", so
they used to be logged "done": autocad_gaps never counted them.
"""

from __future__ import annotations

import asyncio
import json

import pytest
import test_gate
from test_gate import FakeBridge, audit_lines, call, ends, make_tool

from autocad_mcp.core import answers, audit, gate
from autocad_mcp.core.errors import AutocadError
from autocad_mcp.tools import activity

env = test_gate.env

NONE = {"added": 0, "modified": 0, "erased": 0, "erased_handles": []}
SECRET = '(command "_.TEXT" "Client name, press Esc, busy")'
LISP_ERROR = json.dumps({"expression": SECRET, "result": None, "timed_out": False, "lisp_error": "bad argument type: numberp: nil"})
TIMED_OUT = json.dumps({"expression": SECRET, "result": None, "timed_out": True, "note": "did not answer within the wait"})
STOPPED = json.dumps({"expression": SECRET, "result": "nil", "timed_out": False, "chunks": 5, "chunks_finished": 2})
WAITING = json.dumps({"sent": "_.LINE 0,0", "completed": False, "command_active": True, "note": "still waiting"})


@pytest.mark.parametrize("bridge", ["on", "off"])
@pytest.mark.parametrize(
    ("tool", "answer", "outcome", "reason", "word"),
    [
        ("autocad_run_lisp", LISP_ERROR, "failed", "bad_lisp", "OUTCOME UNKNOWN"),
        ("autocad_run_lisp", TIMED_OUT, "unknown", "outcome_unknown", "OUTCOME UNKNOWN"),
        ("autocad_run_lisp", STOPPED, "unknown", "outcome_unknown", "OUTCOME UNKNOWN"),
        ("autocad_send_command", WAITING, "unknown", "outcome_unknown", "OUTCOME UNKNOWN"),
    ],
)
def test_a_failure_answered_as_json_is_counted_by_gaps(env, monkeypatch, bridge, tool, answer, outcome, reason, word):
    monkeypatch.setenv("HERON_AUTOCAD_BRIDGE", bridge)
    FakeBridge.counted = dict(NONE)
    whole = call(make_tool(tool, answer)[0])
    if bridge == "on":
        assert whole.startswith(word + " - "), whole
        assert ends()[-1][2:] == (False, outcome)
    line = audit_lines()[-1]
    assert (line["ok"], line["outcome"], line["reason"]) == (False, outcome, reason)
    assert "Client" not in json.dumps(line)
    summed = audit.summary(1)
    assert [r["failed"] for r in summed["by_tool"]] == [1]
    assert [f["reason"] for f in summed["failures"]] == [reason]


def test_a_lisp_that_worked_is_still_done(env):
    FakeBridge.counted = dict(NONE)
    call(make_tool("autocad_run_lisp", json.dumps({"result": "3", "timed_out": False, "chunks": 2, "chunks_finished": 2}))[0])
    assert audit_lines()[-1]["outcome"] == "done" and ends()[-1][2:] == (True, "done")


def test_a_failed_lisp_still_stops_undo_of_the_change_before_it(env):
    # What ran before the LISP error is in the drawing: one undo step back is not Heron's change.
    gate._last_change = None
    call(make_tool("autocad_draw_line")[0])
    assert gate.last_change() is not None
    FakeBridge.counted = dict(NONE)
    call(make_tool("autocad_run_lisp", LISP_ERROR)[0])
    assert gate.last_change() is None
    with pytest.raises(AutocadError, match="AutoLISP call came after it"):
        asyncio.run(activity.autocad_undo_last.__wrapped__())


# --- a job of many parts of which none worked --------------------------------


@pytest.mark.parametrize(
    ("tool", "answer", "reason"),
    [
        ("autocad_batch_draw", {"created": 0, "failed": 4, "requested": 4, "handles": [], "completed": True}, "other"),
        ("autocad_move_entities", {"moved": 0, "handles": [], "failed": [{"handle": "2A", "reason": "AutoCAD rejected the operation"}]},
         "autocad_rejected"),
        ("autocad_sequence", {"ran": 0, "failed": 1, "skipped": 2, "steps": [
            {"index": 0, "ok": False, "result": "Error: No layer named 'X'"}, {"index": 1, "ok": None}]}, "not_found"),
    ],
)
def test_a_job_whose_every_part_failed_is_a_failure(env, tool, answer, reason):
    FakeBridge.counted = dict(NONE)
    whole = call(make_tool(tool, json.dumps(answer))[0])
    assert whole.startswith("NOTHING CHANGED - every part of the job failed"), whole
    line = audit_lines()[-1]
    assert (line["ok"], line["outcome"], line["reason"]) == (False, "failed", reason)


@pytest.mark.parametrize(
    "answer",
    [
        {"created": 3, "failed": 1, "requested": 4, "handles": ["A", "B", "C"]},
        {"ran": 2, "failed": 1, "skipped": 0, "steps": []},
        {"changed": [{"variable": "OSMODE"}], "failed": [{"variable": "X", "reason": "no"}]},
        {"moved": 2, "handles": ["A", "B"]},
        {"handle": "2A", "failed": []},
    ],
)
def test_a_job_that_did_some_of_it_keeps_its_line_and_its_log(env, answer):
    # The palette's Undo and autocad_undo_last need "done": what did land must stay undoable.
    FakeBridge.counted = {**NONE, "modified": 2} if "changed" not in answer else dict(NONE)
    whole = call(make_tool("autocad_sequence", json.dumps(answer))[0])
    assert whole.startswith("DONE - "), whole
    assert audit_lines()[-1]["outcome"] == "done"


def test_a_batch_the_script_did_not_finish_says_so_in_the_first_line(env):
    FakeBridge.counted = {**NONE, "added": 3}
    answer = {"created": 3, "failed": 0, "requested": 9, "handles": ["A", "B", "C"], "completed": False, "error": "bad argument"}
    first = answers.split(call(make_tool("autocad_batch_draw", json.dumps(answer))[0]))[0]
    assert first.startswith("DONE - 3 added") and "did not finish" in first and "'hint' below" in first


# --- a failed replace job, undone whole ----------------------------------------


def test_a_replace_job_undone_whole_shows_no_erased_count(env, monkeypatch):
    # It failed part-way after an erase; "undid the whole change" stood beside "erased": 1.
    async def there(handles):
        return [h for h in handles if h == "B"]

    monkeypatch.setattr(gate, "_still_there", there)
    FakeBridge.counted = {"added": 1, "modified": 0, "erased": 1, "erased_handles": ["B"]}
    FakeBridge.erase_answer = {"answer": "undo_whole"}
    gate._activity.clear()
    whole = call(make_tool("autocad_explode", "Error: it stopped part-way")[0])
    first, rest = answers.split(whole)
    assert first.startswith("NOTHING CHANGED") and "undid the whole change" in first
    assert 'heron_changes: {"added": 0, "modified": 0, "erased": 0}' in rest
    assert '"erased": 1' not in rest
    assert gate.activity()[0]["changes"] == {"added": 0, "modified": 0, "erased": 0}
    assert audit_lines()[-1]["outcome"] == "failed"
