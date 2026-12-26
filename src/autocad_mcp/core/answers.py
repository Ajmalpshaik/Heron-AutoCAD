"""The one plain line a change job's answer starts with (D-62).

Heron AI for Revit ends every change with one line the modeller can trust
without reading the rest. Heron for AutoCAD does the same, from the gate, so
no tool has to remember it:

- DONE: the job ran and was kept.
- NOTHING CHANGED: the job ran, or was discarded or rolled back, and the
  drawing is as it was.
- REFUSED: nothing was done. Heron or the plug-in said no before anything was
  sent, or the tool itself turned the job down. A job that failed after it began
  to write is REFUSED only when its error says "Nothing was changed" (the tool
  put back what it had set) or "Nothing was sent" (the plug-in never took it).
  Layers, styles and settings are not counted, so a count of 0 alone does not
  prove it (D-184).
- OUTCOME UNKNOWN: something went wrong after a write began, so part of it may
  be in the drawing. The line says whether Heron's UNDO mark is there to go
  back to.

The facts come from the plug-in's own count of what the job did (D-50) and
from whether a write began at all; never from what the tool says it did. When
AutoCAD went busy, the line also says which command it is in, from the
plug-in's command tracker (#47), and what the plug-in counted so far. The
counts are drawing objects only: a layer, a style or a setting is not an
object, so a job that wrote and counted nothing is DONE, said with care,
unless the tool itself lists every value it changed (``before_after``). A
tool that makes or removes a table entry (a layer, a layer state) lists it as
a row too, so the line can name it: "DONE - layer M-DUCT created; ..." (D-158).

The count is of everything that changed while the job ran, whoever did it:
AutoCAD's own updates and the modeller's work in that time are in it. So the
line names the changed and erased objects by type when the plug-in says them,
and says so when the count is above the tool's own number (D-162).
"""

from __future__ import annotations

import json
from collections.abc import Container
from dataclasses import dataclass
from typing import Any

DONE = "DONE"
NOTHING_CHANGED = "NOTHING CHANGED"
REFUSED = "REFUSED"
OUTCOME_UNKNOWN = "OUTCOME UNKNOWN"
WORDS = (OUTCOME_UNKNOWN, NOTHING_CHANGED, REFUSED, DONE)  # longest first, for split()

MARK_HELD = "Heron put an UNDO mark down before this job: UNDO > Back returns the drawing to before it."
# The one undo instruction for a job with no UNDO mark (#337). No number of steps is promised: the
# settings a tool puts back after its undo group may be steps of their own.
BY_HAND = (
    "Look at the drawing; to take back what this job did, press Ctrl+Z one step at a time until it "
    "is gone, and stop there."
)
NO_MARK = "Heron put no UNDO mark down before this job (it does with Ask to Keep on, or a dry run). " + BY_HAND
# An Admin job never gets a mark, Ask to Keep on or off. Nor does one that writes a file, but that one is
# told nothing about undo: no undo takes a file away, and what it would take is the modeller's own work.
NO_MARK_RAW = "Heron puts no UNDO mark down before a command, AutoLISP or a setting. " + BY_HAND
# A tool that writes a file ends its error with this once it has looked: no new file, and an earlier one as it was.
NO_NEW_FILE = "No new file was written."
COUNT_IS_ALL = (
    "the count is everything that changed while the job ran, AutoCAD's own updates and "
    "the modeller's work in that time included"
)
# A command or AutoLISP gives no number of its own to hold the count against (#302).
COUNTED_WHILE = "Counted while the job ran, the modeller's own work in that time included."
ASKS_NO_EDIT = (
    "This job writes a file and asks for no edit: the count is what changed while it ran, by AutoCAD "
    "itself or by the modeller."
)
NOT_COUNTED_NOTE = "layers, styles and settings are not counted, so read the answer below"


@dataclass
class Facts:
    """What the gate knows about one job when it answers."""

    text: str  # the tool's own answer (after Keep or Discard)
    ok: bool  # the tool did not answer "Error: ..."
    outcome: str  # the gate's outcome: done, failed, unknown, discarded, refused
    counted: dict[str, Any] | None = None  # the plug-in's count (D-50), or None
    wrote: bool = False  # a write began (undo_mark or a plug-in operation)
    marked: bool = False  # Heron's UNDO mark was put down before the job
    can_count: bool = True  # Change level: a job whose effect is drawing objects
    refused_by_heron: bool = False  # refused before anything was sent
    note: str | None = None  # a sentence the gate adds (a dry run, a discard that could not run)
    word: str | None = None  # the gate already knows the word (a dry run, a failed discard)
    busy: bool = False  # the job ended on a busy AutoCAD (#47)
    where: str = ""  # where that busy AutoCAD is, from busy_where(); "" when not known
    writes_files: bool = False  # Publish level: a job that writes a file and edits no drawing object


LISP = "AUTOLISP"  # the name the plug-in's command tracker gives a LISP evaluation


def busy_where(known: bool, command: str | None) -> str:
    """Where a busy AutoCAD is, in a few words, from the plug-in's command tracker (#47).

    "" when the plug-in cannot tell (an older plug-in, or not reachable).
    """
    if not known:
        return ""
    if not command:
        return "it is in no command now, so a redraw or a box held it"
    if command.strip().upper() == LISP:
        return "it is still evaluating AutoLISP"
    return f"it is still in the {command.strip().upper()} command"


def busy_note(known: bool, command: str | None) -> str:
    """The sentence a read's answer gets when AutoCAD was busy (a change says it in the plain line)."""
    where = busy_where(known, command)
    if not where:
        return ""
    if not command:
        return f"AutoCAD was busy: {where}. Close any box open in AutoCAD, then try again."
    return f"AutoCAD was busy: {where}. Let it finish, or press Esc in AutoCAD, then try again."


def _in(facts: Facts) -> str:
    return f" ({facts.where})" if facts.where else ""


def _so_far(facts: Facts, total: int | None, unknown: str) -> str:
    """What the plug-in counted so far, after a busy or unanswered job; ``unknown`` when it could not count."""
    if total:
        return f", after {counts(facts.counted)} so far."
    if total == 0:
        return f"; the plug-in counted no drawing object added, changed or erased so far ({NOT_COUNTED_NOTE})."
    return f", {unknown}"


def _timed_out(text: str) -> bool:
    """The tool answered, but says it never heard how the job ended (autocad_run_lisp's wait)."""
    payload = _payload(text)
    return isinstance(payload, dict) and payload.get("timed_out") is True


def _left_as_it_was(text: str) -> bool:
    """The error itself says so: the tool put back what it had set, or the plug-in was never given its part.

    A tool writes "Nothing was changed" only when it has proven it (D-184); the plug-in, of an operation it
    undid whole (D-143).
    """
    said = text.lower()
    return "nothing was changed" in said or "nothing was sent to autocad" in said


def _file_job_failed(facts: Facts, unknown: bool) -> tuple[str, str]:
    """A save, a PDF or another file job that failed after it began to write (#417, D-184)."""
    if NO_NEW_FILE in facts.text:
        return REFUSED, "no new file was written, see the error below."
    if not unknown:
        how = "the job failed after it began to write"
    elif _says_busy(facts):
        how = f"AutoCAD went busy part-way{_in(facts)}"
    else:
        how = "AutoCAD did not say how the job ended"
    return OUTCOME_UNKNOWN, f"{how}, so a file may have been written: see the error below, and look at the file before it is used."


def _lisp_error(text: str) -> bool:
    """The tool answered with AutoCAD's own LISP error message (autocad_run_lisp, #157)."""
    payload = _payload(text)
    return isinstance(payload, dict) and bool(payload.get("lisp_error"))


def _stopped_part_way(text: str) -> str:
    """For code sent in pieces (autocad_run_lisp, D-76): "piece 2 of 5" when it stopped early, else ""."""
    payload = _payload(text)
    if not isinstance(payload, dict):
        return ""
    total, finished = payload.get("chunks"), payload.get("chunks_finished")
    if not isinstance(total, int) or not isinstance(finished, int) or finished >= total:
        return ""
    return f"piece {min(finished + 1, total)} of {total}"


def _left_open(text: str) -> str:
    """The command the code left waiting at a prompt, which Heron then cancelled (autocad_run_lisp), else ""."""
    payload = _payload(text)
    return str(payload.get("cancelled_command") or "") if isinstance(payload, dict) else ""


def _left_waiting(text: str) -> bool:
    """A raw command that is still open and waits for input (autocad_send_command): it did not finish."""
    payload = _payload(text)
    return isinstance(payload, dict) and payload.get("command_active") is True and payload.get("completed") is False


# The key a tool counts or lists its own finished work under, beside "failed".
_WORKED = (
    "arrayed", "changed", "consumed", "copied", "created", "deleted", "done", "handles", "matched_handles", "mirrored",
    "modified", "moved", "new_handles", "offset", "ran", "rotated", "scaled",
)  # fmt: skip


def _none_worked(text: str) -> bool:
    """Every part of the job failed: the tool lists failures and, beside them, nothing that worked (#359)."""
    payload = _payload(text)
    if not _part_failed(text) or payload.get("before_after") or payload.get("only_looked"):
        return False
    done = [payload[key] for key in _WORKED if key in payload]
    return bool(done) and not any(done)


def _why_none_worked(text: str) -> str:
    """The failed parts' own reasons, for the log's reason word: from "failed", or from a sequence's steps."""
    payload = _payload(text)
    rows = payload["failed"] if isinstance(payload["failed"], list) else payload.get("steps")
    rows = [row for row in rows or [] if isinstance(row, dict)]
    said = [row.get("reason") or row.get("why") or (row.get("result") if row.get("ok") is False else "") for row in rows]
    return "\n".join(words for words in said if isinstance(words, str) and words)


def _says_busy(facts: Facts) -> bool:
    """A busy spell ended this job, and the answer itself says so (not one step of many that went on)."""
    return facts.busy and "busy" in facts.text


def _total(counted: dict[str, Any] | None) -> int | None:
    if counted is None:
        return None
    return sum(int(counted.get(key, 0)) for key in ("added", "modified", "erased"))


def counts(counted: dict[str, Any]) -> str:
    """'2 added, 1 changed, 0 erased' from the plug-in's count."""
    return (
        f"{int(counted.get('added', 0))} added, {int(counted.get('modified', 0))} changed, "
        f"{int(counted.get('erased', 0))} erased"
    )


_NAMED_MOST = 5  # types the line names; the rest are counted


def _plural(count: int, word: str) -> str:
    """'1 viewport', '3 hatches', '2 bodies'."""
    if count == 1:
        return f"1 {word}"
    if word.endswith(("s", "x", "ch", "sh")):
        return f"{count} {word}es"
    if word.endswith("y") and word[-2:-1] not in "aeiou":
        return f"{count} {word[:-1]}ies"
    return f"{count} {word}s"


def named(counted: dict[str, Any] | None, what: str) -> str:
    """The counted objects by type, "3 viewports, 1 table"; "" when the plug-in did not name them all.

    ``what`` is "modified" or "erased". An older plug-in names none; after a
    restore the names no longer match the count, and none is better than wrong.
    """
    rows = [row for row in (counted or {}).get("objects") or [] if row["what"] == what]
    if not rows or sum(row["count"] for row in rows) != int(counted.get(what, 0)):
        return ""
    totals: dict[str, int] = {}
    for row in rows:
        totals[row["type"]] = totals.get(row["type"], 0) + row["count"]
    by_size = sorted(totals.items(), key=lambda item: (-item[1], item[0].lower()))
    said = ", ".join(_plural(count, kind) for kind, count in by_size[:_NAMED_MOST])
    more = sum(count for _, count in by_size[_NAMED_MOST:])
    return said + (f" and {more} more" if more else "")


def during(counted: dict[str, Any] | None, what: str) -> str:
    """The command(s) AutoCAD was in when these were counted, "ERASE"; "" when in none, or not said."""
    rows = [row for row in (counted or {}).get("objects") or [] if row["what"] == what]
    return ", ".join(dict.fromkeys(row["during"] for row in rows if row["during"]))


# The number a tool gives for its own work, by what the plug-in would count it as.
_OWN_NUMBERS = {
    "modified": ("moved", "rotated", "scaled", "modified", "changed"),
    "erased": ("deleted",),
}


def _own_number(text: str, counted: dict[str, Any], what: str) -> str:
    """"The tool's own number is 1 (moved): ..." when the plug-in counted more than that; else ""."""
    payload = _payload(text)
    if not isinstance(payload, dict):
        return ""
    for key in _OWN_NUMBERS[what]:
        own = payload.get(key)
        if type(own) is int:  # not a bool, a list or a name: some tools use the same key for those
            if own < int(counted.get(what, 0)):
                return f" The tool's own number is {own} ({key}); {COUNT_IS_ALL}."
            return ""
    return ""


def _counted_names(facts: Facts) -> str:
    """After the counts: what was changed and erased, by type, and whose it may be (D-162)."""
    said = "".join(
        f" {word}: {names}."
        for what, word in (("modified", "Changed"), ("erased", "Erased"))
        if (names := named(facts.counted, what))
    )
    if facts.writes_files:
        return f"{said} {ASKS_NO_EDIT}"
    if not facts.can_count:
        return f"{said} {COUNTED_WHILE}" if facts.counted["modified"] or facts.counted["erased"] else said
    own = _own_number(facts.text, facts.counted, "modified") or _own_number(facts.text, facts.counted, "erased")
    return said + own


def _payload(text: str) -> Any:
    try:
        return json.loads(text)
    except ValueError:
        return None


def _lists_nothing(text: str) -> bool:
    """The tool listed every value it changed, and the list is empty."""
    payload = _payload(text)
    if not isinstance(payload, dict) or "before_after" not in payload:
        return False
    listed = payload["before_after"]
    return isinstance(listed, list) and not listed and not payload.get("before_after_more")


# A row whose "from" is one of these says a table entry was made or removed:
# {"layer": "M-DUCT", "property": "layer", "from": "not there", "to": "created"}.
_ENTRY_STATES = ("not there", "there", "replaced")
_LISTED_MOST = 3  # rows the line names; the rest are counted
_ROW_LONGEST = 80  # characters one named row may take in the line


def _said_row(row: dict[str, Any]) -> str:
    """One before_after row in a few words: 'layer M-DUCT created', 'layer M-DUCT color 7 -> 4'."""
    kind = next((key for key in row if key not in ("property", "from", "to")), "")
    name, prop = row.get(kind, ""), row.get("property", "")
    old, new = row.get("from"), row.get("to")
    if old in _ENTRY_STATES:
        said = f"{prop} {name} {new}"
    elif kind == "variable":
        said = f"{name if prop == 'value' else prop} {old} -> {new}"
    else:
        said = f"{kind} {name} {prop} {old} -> {new}"
    said = " ".join(said.split())
    return said if len(said) <= _ROW_LONGEST else said[: _ROW_LONGEST - 3] + "..."


def _listed(text: str) -> str:
    """The values the tool listed as changed (before_after), named in a few words; "" when none."""
    payload = _payload(text)
    if not isinstance(payload, dict):
        return ""
    rows = payload.get("before_after")
    if not isinstance(rows, list) or not rows:
        return ""
    named = [_said_row(row) for row in rows[:_LISTED_MOST] if isinstance(row, dict)]
    if not named:
        return ""
    more = len(rows) - len(named)
    extra = payload.get("before_after_more")
    if isinstance(extra, int):
        more += extra
    return ", ".join(named) + (f" and {more} more" if more > 0 else "")


def _previewed(text: str) -> bool:
    payload = _payload(text)
    return isinstance(payload, dict) and (payload.get("dry_run") is True or payload.get("confirmed") is False)


def _part_failed(text: str) -> bool:
    payload = _payload(text)
    if not isinstance(payload, dict):
        return False
    failed = payload.get("failed")
    return bool(failed) and not isinstance(failed, bool)


def _script_stopped(text: str) -> bool:
    """A batch whose script did not run to its end (autocad_batch_draw): fewer objects than asked."""
    payload = _payload(text)
    return isinstance(payload, dict) and "requested" in payload and (
        payload.get("completed") is False or bool(payload.get("missing"))
    )


# --- one step of many: what its own answer says of itself (D-176, D-180) -------------

_ENDED_EARLY = ("lisp_error", "timed_out", "cancelled_command")
_FAILED_PARTS = ("failed", "failures", "errors")
ONLY_LOOKED = "It only looked and changed nothing: its answer says it is not confirmed."


def shortly(value: Any) -> str:
    text = value if isinstance(value, str) else json.dumps(value, default=str)
    return text if len(text) <= 300 else f"{text[:300]}..."


def not_finished(answer: dict[str, Any], expected: Container[str] = ()) -> str | None:
    """Why this change did not run to its end, by its own answer, as a sentence; None when it did.

    ``expected`` holds the fields a job wants exactly so. "missing" counts only
    beside "requested": operations of a batch that never reached AutoCAD. In
    other answers it is a list the tool was asked to make.
    """
    for key in _ENDED_EARLY:
        if answer.get(key) and key not in expected:
            return f"Its answer says {key}: {shortly(answer[key])}."
    if answer.get("completed") is False and "completed" not in expected:
        return "Its answer says it is not completed."
    if "requested" in answer and answer.get("missing") and "missing" not in expected:
        return f"Its answer says missing: {shortly(answer['missing'])}."
    pieces, finished = answer.get("chunks"), answer.get("chunks_finished")
    if isinstance(pieces, int) and isinstance(finished, int) and finished < pieces:
        return f"Only {finished} of the {pieces} pieces of its code finished."
    return None


def only_looked(answer: dict[str, Any], expected: Container[str] = ()) -> str | None:
    """Why this change did nothing at all: ``confirm`` was left out, so its tool only said what it would do (#421)."""
    return ONLY_LOOKED if answer.get("confirmed") is False and "confirmed" not in expected else None


def failed_parts(answer: dict[str, Any], expected: Container[str] = ()) -> tuple[str, int] | None:
    """(the field, how many) when this change says parts of it failed though it ran to its end; None when none did."""
    for key in _FAILED_PARTS:
        value = answer.get(key)
        if value and key not in expected:
            return key, value if type(value) is int else len(value) if isinstance(value, (list, dict)) else 1
    return None


def _steps_in_part(text: str) -> int:
    """How many steps of a sequence did only part of their work."""
    payload = _payload(text)
    count = payload.get("failed_in_part") if isinstance(payload, dict) else None
    return count if type(count) is int else 0


def _steps_that_looked(text: str) -> int:
    """How many steps of a sequence only looked; 0 when another one failed, which that would hide."""
    payload = _payload(text)
    count = payload.get("only_looked") if isinstance(payload, dict) and not payload.get("failed") else None
    return count if type(count) is int else 0


def _published_with_warning(text: str) -> bool:
    """A file was published, but not cleanly: the tool says why in its ``warning`` (#334)."""
    payload = _payload(text)
    return isinstance(payload, dict) and payload.get("published") is True and bool(payload.get("warning"))


def line(facts: Facts) -> str:
    """The first line of the answer: one of WORDS, a dash, one plain sentence."""
    total = _total(facts.counted)
    said = ("Outcome unknown" in facts.text) or facts.outcome == "unknown"

    if facts.word:
        word, why = facts.word, facts.note or ""
    elif facts.refused_by_heron:
        word, why = REFUSED, "nothing was sent to AutoCAD."
    elif facts.outcome == "discarded":
        word, why = NOTHING_CHANGED, "the modeller chose Discard, so the drawing is back as it was."
    elif facts.writes_files and (said or (facts.wrote and not facts.ok)):
        word, why = _file_job_failed(facts, said)
    elif said:
        word = OUTCOME_UNKNOWN
        if _says_busy(facts):
            why = f"AutoCAD went busy part-way{_in(facts)}" + _so_far(
                facts, total, "and the plug-in could not count what changed, so part of it may be in the drawing."
            )
        else:
            why = "AutoCAD did not say how the job ended, so part of it may be in the drawing."
            if total:
                why = f"the job did not finish, and {counts(facts.counted)} so far."
    elif not facts.ok:
        if total and not facts.writes_files:
            word, why = OUTCOME_UNKNOWN, f"the job failed part-way{_in(facts)}, after {counts(facts.counted)}."
        elif total is None and facts.wrote:
            word = OUTCOME_UNKNOWN
            why = "the job failed after it began to write, and the plug-in could not count what changed."
        elif facts.wrote and not _left_as_it_was(facts.text):
            word = OUTCOME_UNKNOWN
            why = (
                "the job failed after it began to write. No drawing object was counted, but layers, styles and "
                "settings are not counted, so one of them may have changed."
            )
        elif _says_busy(facts) and "stayed busy" in facts.text:
            word, why = REFUSED, f"AutoCAD stayed busy{_in(facts)} and never took the request; nothing was changed."
        elif "did not answer Heron" in facts.text:
            word, why = REFUSED, "AutoCAD did not answer; nothing was changed."
        else:
            word, why = REFUSED, "the tool turned the job down; nothing was changed."
    elif _timed_out(facts.text):
        # The tool answered, but never heard how the job ended: not DONE.
        word = OUTCOME_UNKNOWN
        opening = (
            f"AutoCAD stayed busy{_in(facts)} and never let Heron read how the job ended"
            if facts.busy
            else "AutoCAD did not answer within the wait, so the job may still have run"
        )
        why = opening + _so_far(facts, total, "and the plug-in could not count what changed.")
    elif _lisp_error(facts.text):
        # AutoCAD raised a LISP error and the code stopped there: never DONE. Pieces before it ran.
        if total == 0 and facts.can_count:
            word = NOTHING_CHANGED
            why = "AutoCAD reported a LISP error, and no drawing object was added, changed or erased."
        else:
            word = OUTCOME_UNKNOWN
            why = "AutoCAD reported a LISP error and the code stopped there; what ran before it is in the drawing" + _so_far(
                facts, total, "and the plug-in could not count what changed."
            )
    elif _stopped_part_way(facts.text):
        # Code sent in pieces that stopped early: the pieces before it ran, the rest never did.
        word = OUTCOME_UNKNOWN
        why = f"the code stopped at {_stopped_part_way(facts.text)}; the pieces before it ran" + _so_far(
            facts, total, "and the plug-in could not count what changed."
        )
    elif _left_open(facts.text):
        # The code came to its end, but a command in it did not: Heron cancelled that one (D-184).
        word = OUTCOME_UNKNOWN
        why = (
            f"the code left the {_left_open(facts.text)} command waiting at a prompt, and Heron cancelled it, so that "
            "command did not finish"
        ) + _so_far(facts, total, "and the plug-in could not count what changed.")
    elif _left_waiting(facts.text):
        # The raw command is still open: what it will do is not known yet, so never DONE (#359).
        word = OUTCOME_UNKNOWN
        why = "AutoCAD is still in a command and waits for input, so the command did not finish" + _so_far(
            facts, total, "and the plug-in could not count what changed."
        )
    elif not total and (total == 0 or not facts.wrote) and _none_worked(facts.text):
        word, why = NOTHING_CHANGED, "every part of the job failed, see 'failed' below."
    elif total:
        word, why = DONE, counts(facts.counted) + "."
        if _script_stopped(facts.text):
            why = counts(facts.counted) + "; the batch did not finish, see 'hint' below."
        elif _part_failed(facts.text):
            why = counts(facts.counted) + "; some parts failed, see 'failed' below."
        why += _counted_names(facts)
    elif facts.can_count and (not facts.wrote or (total == 0 and _lists_nothing(facts.text))):
        word = NOTHING_CHANGED
        if _previewed(facts.text):
            why = "a dry run: the drawing is as it was; the answer says what the job would do."
        elif looked := _steps_that_looked(facts.text):
            some = "1 step only looked at what it" if looked == 1 else f"{looked} steps only looked at what they"
            why = f"{some} would do, see 'hint' below."
        else:
            why = "the job ran and changed nothing in the drawing."
    elif facts.writes_files and not facts.wrote and _previewed(facts.text):
        # Every tool that writes a file tells the gate since #417, so "nothing was written" is known.
        word, why = NOTHING_CHANGED, "a dry run: nothing was written; the answer says what the job would do."
    elif total == 0:
        listed = _listed(facts.text)
        if listed:
            # A layer, a style or a setting the tool itself listed: name it (D-158).
            word, why = DONE, f"{listed}; no drawing object was added, changed or erased."
        else:
            word, why = DONE, f"no drawing object was added, changed or erased ({NOT_COUNTED_NOTE})."
    else:
        listed = _listed(facts.text)
        word, why = DONE, "Heron's plug-in did not count the changes (an older plug-in)."
        if listed:
            why = f"{listed}; {why}"

    in_part = _steps_in_part(facts.text) if word == DONE else 0
    if in_part:
        some = "1 step did only part of its work" if in_part == 1 else f"{in_part} steps did only part of their work"
        why = f"{why.removesuffix('.')}; {some}, see 'hint' below."
    if word == DONE and _published_with_warning(facts.text):
        why = f"the file is written, but check it before it is used, see 'warning' below; {why}"
    if facts.note and not facts.word:
        why = f"{why} {facts.note}"
    if facts.writes_files and total and not facts.ok and not facts.word:
        why = f"{why} {counts(facts.counted)} meanwhile. {ASKS_NO_EDIT}"
    if word == OUTCOME_UNKNOWN and not facts.word and not facts.writes_files:
        no_mark = NO_MARK if facts.can_count else NO_MARK_RAW
        why = f"{why} {MARK_HELD if facts.marked else no_mark}"
    return f"{word} - {why}".strip()


def failure(facts: Facts) -> tuple[str, str] | None:
    """(outcome, reason words) for the log when an answer without "Error:" is not a job that worked (#359, D-175).

    None: it worked, or part of it did. Kept beside line(), whose words it must
    agree with: the log never says "done" under a line that says OUTCOME
    UNKNOWN, or that AutoCAD reported a LISP error. The words are only for the
    log's reason word and are fixed here where the answer holds the user's own
    code (audit.reason_of).
    """
    text = facts.text
    if "Outcome unknown" in text or _timed_out(text):
        return "unknown", "Outcome unknown."
    if _lisp_error(text):
        return "failed", "AutoCAD reported a LISP error."
    if _stopped_part_way(text) or _left_open(text) or _left_waiting(text):
        return "unknown", "Outcome unknown."
    total = _total(facts.counted)
    if not total and (total == 0 or not facts.wrote) and _none_worked(text):
        return "failed", _why_none_worked(text)
    return None


def with_line(result: Any, first: str) -> Any:
    """The answer with its plain line first. Pictures and other content stay as they are."""
    if not isinstance(result, str):
        return result
    return f"{first}\n\n{result}" if result else first


def split(text: str) -> tuple[str | None, str]:
    """(the plain line, the rest) of an answer; (None, text) when it has none."""
    if not isinstance(text, str):
        return None, text
    head, _, rest = text.partition("\n")
    if any(head == word or head.startswith(word + " - ") for word in WORDS):
        return head, rest.removeprefix("\n")
    return None, text


def body(text: Any) -> Any:
    """The answer without its plain line: what scripts and tests parse."""
    return split(text)[1] if isinstance(text, str) else text
