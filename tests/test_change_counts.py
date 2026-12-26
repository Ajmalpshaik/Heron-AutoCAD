"""What the plug-in counted is named by type and never pinned on the job (D-162).

#302: the modeller's own erases were said to be the job's. #310: a view or a save said
"34 changed" and nobody could tell which. #338: one viewport deleted was counted as 2 erased.
#327: the undo refusal listed every possible reason. #337: one answer, two undo instructions.
"""

from __future__ import annotations

import asyncio
import json
import re
from pathlib import Path

import pytest
import test_gate
from test_gate import FakeBridge, answered, call, make_tool

from autocad_mcp.core import answers, gate
from autocad_mcp.core.answers import Facts, line
from autocad_mcp.core.bridge import RUN_UNKNOWN, Bridge
from autocad_mcp.core.errors import OutcomeUnknown
from autocad_mcp.core.risk import Risk
from autocad_mcp.tools import activity, document

env = test_gate.env


def row(what, kind, count, during="", handles=()):
    return {"what": what, "type": kind, "count": count, "during": during, "handles": list(handles)}


def counted(added=0, modified=0, erased=0, objects=None):
    found = {"added": added, "modified": modified, "erased": erased, "erased_handles": []}
    if objects is not None:
        found["objects"] = objects
    return found


# --- the first line names what was counted -------------------------------------


def said(text, count, **more):
    return line(Facts(text, ok=True, outcome="done", counted=count, wrote=True, **more))


def test_the_line_names_changed_and_erased_objects_by_type():
    count = counted(modified=3, erased=2, objects=[
        row("modified", "viewport", 3), row("erased", "viewport", 1), row("erased", "polyline", 1)])
    assert said('{"result": "nil"}', count, can_count=False) == (
        "DONE - 0 added, 3 changed, 2 erased. Changed: 3 viewports. Erased: 1 polyline, 1 viewport. "
        "Counted while the job ran, the modeller's own work in that time included."
    )


def test_a_command_or_autolisp_has_no_number_of_its_own_so_the_line_says_whose_the_count_may_be():
    # #302: a LISP that only joined strings, and the modeller's two erases. The line alone must not
    # read as if the LISP erased them: it is what a chat passes on.
    words = "the modeller's own work in that time included"
    assert words in said('{"result": "ab"}', counted(erased=2), can_count=False)
    assert words in said('{"result": "ab"}', counted(modified=1), can_count=False)
    assert words not in said('{"result": "ab"}', counted(added=3), can_count=False)  # nothing there before is touched
    assert words not in said('{"moved": 2}', counted(modified=2))  # a typed tool: its number is the check


def test_the_same_type_in_two_commands_is_said_once():
    count = counted(modified=3, objects=[row("modified", "hatch", 2, "ERASE"), row("modified", "hatch", 1)])
    assert said("{}", count).endswith("Changed: 3 hatches.")


def test_many_types_name_the_five_biggest_and_count_the_rest():
    kinds = ["line", "arc", "circle", "text", "table", "leader", "region"]
    count = counted(modified=28, objects=[row("modified", kind, n) for n, kind in enumerate(kinds, start=1)])
    assert said("{}", count).endswith("Changed: 7 regions, 6 leaders, 5 tables, 4 texts, 3 circles and 3 more.")


@pytest.mark.parametrize("objects", [None, [], [row("modified", "line", 2)]])
def test_a_plug_in_that_names_nothing_or_not_all_leaves_the_line_as_it_was(objects):
    assert said("{}", counted(modified=3, objects=objects)) == "DONE - 0 added, 3 changed, 0 erased."


def test_only_added_objects_leave_the_line_word_for_word_as_before():
    assert said('{"handle": "2A"}', counted(added=1, objects=[])) == "DONE - 1 added, 0 changed, 0 erased."


def test_a_count_above_the_tools_own_number_says_what_else_is_in_it():
    first = said('{"moved": 1}', counted(modified=45))
    assert first.startswith("DONE - 0 added, 45 changed, 0 erased. The tool's own number is 1 (moved)")
    assert "the modeller's work in that time included" in first


@pytest.mark.parametrize("text", ['{"moved": 45}', '{"moved": true}', '{"changed": ["a"]}', '{"moved": "1"}', "moved 1"])
def test_no_own_number_or_the_same_one_adds_nothing(text):
    assert said(text, counted(modified=45)) == "DONE - 0 added, 45 changed, 0 erased."


def test_a_save_says_its_count_is_not_an_edit_it_made():
    first = said('{"saved": "x"}', counted(modified=11), can_count=False, writes_files=True)
    assert first.startswith("DONE - 0 added, 11 changed, 0 erased. ")
    assert "asks for no edit" in first and "by the modeller" in first
    assert "asks for no edit" not in said('{"saved": "x"}', counted(), can_count=False, writes_files=True)


# --- the answer lists them, with handles and the command -----------------------


def test_the_answer_lists_the_changed_and_erased_objects(env):
    objects = [row("modified", "viewport", 2, "AUTOLISP", ["2F", "31"])]
    FakeBridge.counted = counted(modified=2, objects=objects)
    lisp, _ = make_tool("autocad_run_lisp", '{"result": "nil"}')
    result = json.loads(answered(call(lisp), "DONE"))
    assert result["heron_changes"] == {"added": 0, "modified": 2, "erased": 0}  # as before
    assert result["heron_objects"] == objects


def test_an_older_plug_in_adds_no_list(env):
    FakeBridge.counted = counted(modified=2)
    lisp, _ = make_tool("autocad_run_lisp", '{"result": "nil"}')
    assert "heron_objects" not in json.loads(answered(call(lisp), "DONE"))


def test_a_save_through_the_gate_says_it_asks_for_no_edit(env):
    FakeBridge.counted = counted(modified=11, objects=[row("modified", "viewport", 11)])
    save, _ = make_tool("autocad_save_drawing", '{"saved": "x"}')
    first = answers.split(call(save))[0]
    assert "Changed: 11 viewports." in first and "asks for no edit" in first


# --- erased while the job ran, never "the job erased" --------------------------


def test_an_erase_note_never_says_the_job_did_it_nor_orders_ctrl_z(env):
    # #302: the modeller erased two objects by hand while a read-only LISP ran.
    FakeBridge.counted = counted(erased=2, objects=[row("erased", "line", 2, "ERASE", ["A", "B"])])
    FakeBridge.erase_answer = {"answer": "keep_erased", "restored": 0, "asked": False}
    lisp, _ = make_tool("autocad_run_lisp", '{"result": "nil"}')
    whole = call(lisp)
    note = json.loads(answered(whole, "DONE"))["heron_note"]
    assert "The job erased" not in whole
    assert note.startswith("2 object(s) were erased while this job ran (2 lines, while AutoCAD was in ERASE)")
    assert "the modeller's own work" in note
    assert "Ctrl+Z in AutoCAD brings them back" not in note
    assert "look first" in note


def test_an_erase_above_the_tools_own_number_names_the_second_object(env):
    # #338: one viewport asked for, two objects counted.
    objects = [row("erased", "viewport", 1, "", ["2F"]), row("erased", "VX_TABLE_RECORD object", 1, "", ["30"])]
    FakeBridge.counted = counted(erased=2, objects=objects)
    FakeBridge.erase_answer = {"answer": "keep_erased", "restored": 0, "asked": False}
    erase, _ = make_tool("autocad_delete_entities", '{"deleted": 1}')
    whole = call(erase)
    result = json.loads(answered(whole, "DONE"))
    first = answers.split(whole)[0]
    assert "Erased: 1 viewport, 1 VX_TABLE_RECORD object. The tool's own number is 1 (deleted);" in first
    assert result["heron_objects"] == objects


def test_erased_objects_brought_back_are_no_longer_named(env):
    FakeBridge.counted = counted(modified=1, erased=2, objects=[
        row("modified", "table", 1), row("erased", "line", 2, "ERASE")])
    FakeBridge.erase_answer = {"answer": "restored", "restored": 1}
    erase, _ = make_tool("autocad_run_lisp", '{"result": "nil"}')
    whole = call(erase)
    assert "Erased:" not in answers.split(whole)[0]
    result = json.loads(answered(whole, "DONE"))
    assert result["heron_objects"] == [row("modified", "table", 1)]
    assert "2 object(s) were erased while this job ran" in result["heron_note"]


def test_a_mismatch_never_skips_the_erase_question(env):
    FakeBridge.counted = counted(erased=2, objects=[row("erased", "line", 2, "ERASE")])
    erase, _ = make_tool("autocad_delete_entities", '{"deleted": 1}')
    call(erase)
    assert [c[0] for c in FakeBridge.calls].count("ask_erase") == 1


# --- the bridge's side ---------------------------------------------------------


def reply(**more):
    return {"ok": True, "counted": True, "added": 0, "modified": 1, "erased": 1, "erasedHandles": ["B"], **more}


def test_the_bridge_reads_the_optional_list(monkeypatch):
    objects = [row("modified", "line", 1, "MOVE", ["A"]), row("erased", "arc", 1, "", ["B"])]
    monkeypatch.setattr(Bridge, "call", lambda self, op, **fields: reply(objects=objects))
    assert Bridge(1).changes("j")["objects"] == objects


@pytest.mark.parametrize("objects", ["x", [1, {}, {"what": "added", "type": "line", "count": 1}, {"what": "erased", "type": "", "count": 1}]])
def test_the_bridge_leaves_out_what_it_cannot_read(monkeypatch, objects):
    monkeypatch.setattr(Bridge, "call", lambda self, op, **fields: reply(objects=objects))
    assert not Bridge(1).changes("j").get("objects")


def test_the_bridge_with_an_older_plug_in_is_as_before(monkeypatch):
    monkeypatch.setattr(Bridge, "call", lambda self, op, **fields: reply())
    assert Bridge(1).changes("j") == {"added": 0, "modified": 1, "erased": 1, "erased_handles": ["B"]}


# --- #327: the undo refusal names the one reason -------------------------------


@pytest.fixture
def fresh(monkeypatch):
    monkeypatch.setattr(gate, "_last_change", None)
    monkeypatch.setattr(gate, "_no_undo", gate.NO_CHANGE_YET)


def refusal() -> str:
    text = answers.body(asyncio.run(activity.autocad_undo_last()))
    assert text.startswith("Error: Heron has no change of its own to undo in this chat: "), text
    assert text.endswith("Nothing was changed.")
    return text


def changed(env):
    made, _ = make_tool("autocad_create_material", '{"created": true, "handle": "2A"}')
    call(made)
    assert gate.last_change() is not None


def test_no_change_yet_is_the_reason(fresh):
    assert "none yet" in refusal()


def test_the_refusal_reads_as_one_sentence_after_the_last_change(env, fresh):
    changed(env)
    call(make_tool("autocad_send_command", "{}")[0])
    assert re.search(r"its last change was '[^']+' \(\S+\); a raw command came after it", refusal())


def test_a_lisp_before_any_change_is_not_blamed(env, fresh):
    call(make_tool("autocad_run_lisp", '{"result": "1"}')[0])
    assert "none yet" in refusal()


def test_an_autolisp_call_is_named_even_when_nothing_was_counted(env, fresh):
    changed(env)
    FakeBridge.counted = counted()
    call(make_tool("autocad_run_lisp", '{"result": "0"}')[0])
    assert gate.last_change() is None  # the rule itself is as it was
    why = refusal()
    assert "an AutoLISP call came after it" in why and "layers, styles and settings are not counted" in why
    assert "save" not in why and "discarded" not in why and "UNDO mark" not in why


def test_the_first_reason_stays_the_reason(env, fresh):
    changed(env)
    call(make_tool("autocad_run_lisp", '{"result": "0"}')[0])
    call(make_tool("autocad_save_drawing", '{"saved": "x"}')[0])
    assert "an AutoLISP call came after it" in refusal()


@pytest.mark.parametrize(
    ("tool", "words"),
    [("autocad_send_command", "a raw command came after it"),
     ("autocad_purge", "purge")],
)  # fmt: skip
def test_each_later_job_is_named(env, fresh, tool, words):
    changed(env)
    call(make_tool(tool, "{}")[0])
    assert words.lower() in refusal().lower()


def test_a_later_save_is_named(env, fresh, monkeypatch):
    """The real tool: the stand-in that stood here counted its own write, and the real one told nobody (#417)."""
    saved = []

    class Doc:
        Name, FullName, ReadOnly = "a.dwg", env["drawing"], False

        def Save(self):
            saved.append(1)

        def GetVariable(self, name):
            return 0

    async def at_once(work):
        return work()

    for module in (document, activity):  # the undo too: were it not refused, it would look for the real drawing
        monkeypatch.setattr(module, "get_doc", Doc)
        monkeypatch.setattr(module, "run", at_once)
    changed(env)
    said = call(document.autocad_save_drawing)
    assert said.startswith("DONE - ") and saved == [1], said
    assert "a save, an export or another file job" in refusal()


def test_a_discard_is_the_reason(env, fresh):
    FakeBridge.ask_to_keep, FakeBridge.answer = True, "discard"
    call(make_tool("autocad_draw_line")[0])
    assert "was taken back at the question in AutoCAD" in refusal()


def test_undo_the_whole_change_is_a_reason_of_its_own_not_an_unclean_end(env, fresh):
    env["back_on_undo"] = {"B"}  # the new shape is gone, and the erased one is back only after the undo
    FakeBridge.counted = {**counted(added=1, erased=1), "erased_handles": ["B"]}
    FakeBridge.erase_answer = {"answer": "undo_whole"}
    whole = call(make_tool("autocad_join_curves", '{"new_handles": ["N"]}')[0])
    assert whole.startswith("NOTHING CHANGED"), whole
    FakeBridge.counted = None
    why = refusal()
    assert "was taken back at the question in AutoCAD" in why and "did not end cleanly" not in why


def test_a_failed_change_is_the_reason(env, fresh):
    call(make_tool("autocad_draw_line", "Error: boom")[0])
    assert "did not end cleanly" in refusal()


def test_a_dry_run_is_the_reason(fresh):
    gate._remember("autocad_draw_line", Risk.CHANGE, r"C:\a.dwg", True, "done", 0.0, None, "{}", None, True, False)
    gate._remember("autocad_draw_line", Risk.CHANGE, r"C:\a.dwg", True, "dry_run", 0.0, None, "{}", None, True, True, True)
    assert "a dry run" in refusal()


def test_objects_brought_back_are_the_reason(env, fresh):
    FakeBridge.counted = counted(erased=1)
    FakeBridge.erase_answer = {"answer": "restored", "restored": 1}
    call(make_tool("autocad_delete_entities", '{"deleted": 1}')[0])
    FakeBridge.counted = None
    assert "brought back" in refusal()


def test_an_empty_marked_job_is_the_reason(env, fresh):
    changed(env)
    FakeBridge.ask_to_keep = True
    call(make_tool("autocad_move_entities", "Error: no handles", writes=False)[0])
    assert "put an UNDO mark down and wrote nothing" in refusal()


def test_already_undone_is_the_reason(env, fresh):
    changed(env)
    gate._remember("autocad_undo_last", Risk.CHANGE, r"C:\a.dwg", True, "done", 0.0, None, "{}", None, True, False)
    assert "already undone" in refusal()


def test_the_activity_list_says_the_same_reason(env, fresh):
    changed(env)
    listed = json.loads(answers.body(asyncio.run(activity.autocad_activity())))
    assert listed["undo_last"]["possible"] is True and "why" not in listed["undo_last"]
    call(make_tool("autocad_run_lisp", '{"result": "0"}')[0])
    listed = json.loads(answers.body(asyncio.run(activity.autocad_activity())))
    assert listed["undo_last"]["possible"] is False
    assert "an AutoLISP call came after it" in listed["undo_last"]["why"]


# --- #337: one undo instruction ------------------------------------------------


def test_the_words_for_no_mark_hold_for_the_kind_of_job():
    failed = {"ok": False, "outcome": "failed", "counted": counted(modified=4), "wrote": True}
    change = line(Facts("Error: boom", **failed))
    raw = line(Facts("Error: boom", **failed, can_count=False))
    assert answers.NO_MARK in change and "Ask to Keep" in change
    # Ask to Keep never puts a mark down before a command, AutoLISP or a save: do not say it does.
    assert answers.NO_MARK_RAW in raw and "Ask to Keep" not in raw
    for text in (change, raw):
        assert answers.BY_HAND in text and "last step" not in text


@pytest.mark.parametrize(("undo_on", "words"), [(True, answers.MARK_HELD), (False, answers.BY_HAND)])
def test_a_change_kept_unasked_never_promises_one_ctrl_z(env, undo_on, words):
    # The question may have zoomed first: an undo step of its own after the job.
    FakeBridge.ask_to_keep, FakeBridge.answer, env["undo_on"] = True, "unknown", undo_on
    note = json.loads(answered(call(make_tool("autocad_draw_line")[0]), "DONE"))["heron_note"]
    assert "could not ask" in note and words in note and "One Ctrl+Z" not in note


UNKNOWN_BODIES = {
    "a busy AutoCAD": str(OutcomeUnknown()),
    "a plug-in that did not answer": RUN_UNKNOWN.format(seconds=300, details="no answer"),
}


@pytest.mark.parametrize("body", UNKNOWN_BODIES.values(), ids=UNKNOWN_BODIES.keys())
@pytest.mark.parametrize("marked", [True, False])
def test_an_unknown_outcome_gives_one_undo_instruction(env, body, marked):
    # The line under the tool's own words is the one place: with a mark it is UNDO Back, without one BY_HAND.
    FakeBridge.ask_to_keep = marked
    whole = call(make_tool("autocad_draw_line", "Error: " + body)[0])
    first, rest = answers.split(whole)[0], answers.body(whole)
    assert first.startswith("OUTCOME UNKNOWN")
    assert (answers.MARK_HELD if marked else answers.BY_HAND) in first
    assert "Ctrl+Z" not in rest and "UNDO" not in rest


def test_no_outcome_unknown_message_in_the_code_gives_its_own_undo_instruction():
    # Every message that starts "Outcome unknown" gets the gate's line above it, and its instruction with it.
    # Any other wording: tests/test_layers_and_answers_1226.py looks at every text in the tools.
    root = Path(answers.__file__).parents[1]
    named = [path.name for path in root.rglob("*.py")
             if re.search(r"one Ctrl\+Z (reverses it|takes (it|the merge|the writes))", path.read_text(encoding="utf-8"))]
    assert not named, named


def test_a_lisp_error_gives_one_undo_instruction_in_both_places(monkeypatch):
    from test_run_lisp_errors import Doc

    from autocad_mcp.tools import advanced

    async def here(fn):
        return fn()

    monkeypatch.setattr(advanced, "run", here)
    monkeypatch.setattr(advanced, "get_doc", lambda: Doc(error_at=1))
    monkeypatch.setattr(advanced, "require_idle", lambda doc: None)
    text = asyncio.run(advanced.autocad_run_lisp.__wrapped__(expression="(foo)"))
    first = line(Facts(text, ok=True, outcome="done", counted=counted(modified=4), wrote=True, can_count=False))
    note = json.loads(text)["note"]
    assert answers.BY_HAND in first and answers.BY_HAND in note
    for where in (first, note):
        assert "one Ctrl+Z" not in where and where.count("Ctrl+Z") == 1
