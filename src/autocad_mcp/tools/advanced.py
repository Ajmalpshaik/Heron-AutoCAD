"""Escape hatches: raw AutoCAD commands, AutoLISP evaluation, housekeeping.

The typed tools cover the common drafting operations. These cover everything
else — AutoCAD has hundreds of commands and a full LISP interpreter, and an
agent that can reach them is not limited to what this server anticipated.

The hazard is dialogs. A command that opens a modal dialog blocks AutoCAD's
COM interface until a human dismisses it, which hangs every later tool call.
Most such commands have a command-line form prefixed with a hyphen, and the
guards here steer callers to it.
"""

from __future__ import annotations

import contextlib
import re
import time
from typing import Annotated, Any

from pydantic import Field

from ..acad.lisp_forms import (
    CHUNK_CHARS,
    FORM_MAX_CHARS,
    LispTextError,
    chunk_forms,
    refuse_long_line,
    split_forms,
)
from ..core import answers, gate
from ..core.connection import get_doc, mark_writing, note_busy, require_idle, run
from ..core.errors import AutocadError, com_message, is_retryable, raise_if_busy
from ..core.left_open import LeftWaiting, type_in
from ..core.registry import dumps, mcp, tool_errors, tool_meta, undo_mark
from ..core.variants import set_variable

# Commands whose plain form opens a modal dialog. Each maps to the advice that
# gets the caller to a form that will not block AutoCAD.
DIALOG_COMMANDS = {
    "PURGE": "use '-PURGE', or the autocad_purge tool",
    "LAYER": "use '-LAYER', or the autocad_* layer tools",
    "INSERT": "use '-INSERT', or autocad_insert_block",
    "PLOT": "use '-PLOT', or autocad_export for PDF",
    "HATCH": "use '-HATCH', or autocad_add_hatch",
    "BHATCH": "use '-HATCH', or autocad_add_hatch",
    "STYLE": "use '-STYLE'",
    "DIMSTYLE": "use '-DIMSTYLE'",
    "LINETYPE": "use '-LINETYPE'",
    "BLOCK": "use '-BLOCK'",
    "WBLOCK": "use '-WBLOCK'",
    "ATTDEF": "use '-ATTDEF'",
    "ATTEDIT": "use '-ATTEDIT'",
    "TOOLBAR": "use '-TOOLBAR'",
    "VIEW": "use autocad_save_view to save a view, autocad_zoom(mode='view') to go back to one, "
    "or autocad_set_3d_view for top, front or an isometric",
    "UNITS": "use '-UNITS', or set INSUNITS with autocad_set_variable",
    "OPTIONS": "change the setting with autocad_set_variable instead",
    "SAVEAS": "use autocad_save_drawing",
    "OPEN": "use autocad_open_drawing",
    "NEW": "use autocad_create_drawing",
    "QUIT": "closing AutoCAD would end this session",
    "EXIT": "closing AutoCAD would end this session",
    "CLOSE": "closing the drawing may prompt to save and block AutoCAD",
}

# Commands that write the drawing or a file from it. The typed tools for these
# (autocad_save_drawing, autocad_export, autocad_publish_pdf) need the Publish
# padlock; a raw command or LISP must not get round it with Admin alone. The
# plug-in vetoes the same list inside a job (PublishGuard.cs, D-47): this is the
# first line, that is the net under it. tests/test_publish_guard.py keeps the
# two lists the same.
PUBLISH_COMMANDS = frozenset(
    {
        "SAVE", "QSAVE", "SAVEAS", "SAVEALL", "SAVETOWEBMOBILE",
        "PLOT", "PUBLISH", "BATCHPLOT", "EXPORT", "EXPORTPDF", "EXPORTDWF", "EXPORTDWFX",
        "EXPORTLAYOUT", "EXPORTTOAUTOCAD", "ETRANSMIT", "ARCHIVE", "WBLOCK",
        "DXFOUT", "STLOUT", "ACISOUT", "PDFOUT", "JPGOUT", "PNGOUT", "BMPOUT", "TIFOUT", "WMFOUT",
        "3DDWF", "3DPRINT", "SENDTO3DPRINTSERVICE", "IGESEXPORT", "STEPEXPORT",
    }
)  # fmt: skip
# ActiveX calls from LISP that save or plot without any command running.
_LISP_PUBLISH_CALLS = re.compile(
    r"\bvla-(save|saveas|wblock|export|plottofile|plottodevice)\b", re.IGNORECASE
)
_LISP_STRINGS = re.compile(r'"((?:[^"\\]|\\.)*)"')
PUBLISH_REFUSED = (
    "{what} saves, plots or exports, and that needs the Publish padlock, which a raw "
    "command or AutoLISP does not ask for. Use autocad_save_drawing, autocad_export or "
    "autocad_publish_pdf instead. Nothing was sent to AutoCAD."
)


def _plain(word: str) -> str:
    return word.strip().lstrip("#_.-+'").upper()


def publish_command_in(text: str) -> str | None:
    """The first save, plot or export command in a command string, or None."""
    for word in text.split():
        if _plain(word) in PUBLISH_COMMANDS:
            return _plain(word)
    return None


def publish_call_in_lisp(expression: str) -> str | None:
    """A save, plot or export a LISP expression would do: a vla- call, or a command name as a string.

    In LISP a command is a string of its own - (command "_.QSAVE") - so only a
    string that is nothing but the command counts: "save the date" does not.
    """
    found = _LISP_PUBLISH_CALLS.search(expression)
    if found:
        return found.group(0)
    for literal in _LISP_STRINGS.findall(expression):
        if _plain(literal) in PUBLISH_COMMANDS:
            return _plain(literal)
    return None


# Commands that operate on the undo stack itself. Everything else sent through
# autocad_send_command is wrapped in an undo mark so one tool call is one
# Ctrl+Z — but running UNDO inside an open undo group does not roll back
# reliably, and leaves AutoCAD in a state where the next call fails. These are
# sent unwrapped.
UNDO_STACK_COMMANDS = {"UNDO", "U", "REDO", "MREDO", "OOPS"}
# What a busy AutoCAD after one of those was sent answers (#42). Not "one Ctrl+Z
# reverses it": after an undo, Ctrl+Z takes back one step more.
UNDO_SENT_UNKNOWN = (
    "Outcome unknown: AutoCAD went busy as {command} was sent, so it may already have run. "
    "Heron did not send it again: sent twice, it would undo or redo one step more than asked. "
    "Look at the drawing before sending it again."
)
AUDIT_UNKNOWN = (
    "Outcome unknown: AutoCAD went busy as the audit was sent, so it may still run or have run. Heron did not send it "
    "again. Look at AutoCAD's text window (press F2) before running it again."
)

# System variables used to smuggle a LISP result back across the COM boundary.
# USERS1-5 are string variables AutoCAD reserves for exactly this purpose.
LISP_RESULT_VAR = "USERS1"
# The command an expression left open, cancelled before the result is written.
LISP_CANCELLED_VAR = "USERS2"
LISP_SENTINEL = "\x01MCP-PENDING\x01"
# CMDACTIVE bits 1 and 2: an ordinary or a transparent command waiting at a
# prompt. Bit 32 (AutoLISP running) is set while the wrapper itself runs, so it
# must not count, or the cancel loop would never see a free AutoCAD.
LISP_OPEN_COMMAND_BITS = 3
# Tries to cancel a command left open: each (command) with no arguments is one
# Esc; a nested transparent command needs two. Bounded so it can never spin.
LISP_CANCEL_TRIES = 4


# What the wrapper writes to USERS1, in front of AutoCAD's own message, when the
# expression raised a LISP error (#157). Printable on purpose: it is typed into
# AutoCAD and read back through a system variable, and a control character in
# either direction was never proven live.
LISP_ERROR_PREFIX = "~E~ "
# The longest error message kept: USERS1 holds a few hundred characters at most.
LISP_ERROR_MAX = 200


# After a (command ...) AutoLISP does not hand an error to vl-catch-all-apply: the code just stops there and
# nil comes back, which read as a job well done (live check BQ7, 2026-12-26). So the wrapper hands the value back
# in a pair, and a missing pair means the code did not get to its end.
LISP_CUT_MARK = "CUT"
LISP_CUT_SHORT = "the code stopped before its end, after a command in it; AutoCAD gave no message"


def lisp_error_in(value: Any) -> str:
    """AutoCAD's error message when ``value`` is what the wrapper writes for a LISP error, else ""."""
    text = str(value)
    if not text.startswith(LISP_ERROR_PREFIX):
        return ""
    said = text[len(LISP_ERROR_PREFIX) :].strip()
    return LISP_CUT_SHORT if said == LISP_CUT_MARK else said or "(AutoCAD gave no message)"


def lisp_wrapper(expression: str) -> str:
    """The text sent to AutoCAD for autocad_run_lisp.

    The expression is evaluated inside ``vl-catch-all-apply`` and its value kept;
    a LISP error is caught there and its message kept instead (#157), so the
    answer comes at once with AutoCAD's own words, not after the 10 s wait for a
    result that was never written. A command it left waiting at a prompt
    (DVIEW, CAMERA, a ``(command ...)`` short of its last answer) is then
    cancelled and its name kept, and only after that are the value (or the
    error) and the name written. Before this, the left-open command swallowed
    the result write and every later call waited on AutoCAD (bedroom model,
    2026-11-05). The first form clears ``heron:r`` and ``heron:c``, so an
    expression AutoLISP could not even read never shows as the value (or the
    left-open command) of an earlier call: the result write fails and the call
    times out, as it always did. The value comes back in a pair, so that an
    error after a ``(command ...)``, which AutoLISP answers with a plain nil and
    no error, is not taken for one (LISP_CUT_SHORT). The wrapper is kept short, about 500 characters: it sits on every piece, and AutoCAD answered a 2,400-character
    call only after its 10 s wait (known limit 3), which is why one form may be
    at most FORM_MAX_CHARS. On one line of more than 2,046 characters AutoCAD
    never comes back (D-202); such a line is refused here too. ``(princ)`` last, so nothing is echoed into a prompt.
    """
    is_open = f'(> (logand (getvar "CMDACTIVE") {LISP_OPEN_COMMAND_BITS}) 0)'
    return refuse_long_line(
        '(progn (vl-load-com) (setq heron:c "" heron:r nil) (princ))'
        f"(setq heron:x (vl-catch-all-apply (function (lambda () (cons 0 (progn {expression})))) nil)"
        f' heron:r (if (vl-catch-all-error-p heron:x) (strcat "{LISP_ERROR_PREFIX}"'
        f" (substr (vl-catch-all-error-message heron:x) 1 {LISP_ERROR_MAX}))"
        f' (if heron:x (vl-princ-to-string (cdr heron:x)) "{LISP_ERROR_PREFIX}{LISP_CUT_MARK}"))'
        f' heron:c (if {is_open} (getvar "CMDNAMES") ""))'
        f"(repeat {LISP_CANCEL_TRIES} (if {is_open} (command)))"
        f'(setvar "{LISP_CANCELLED_VAR}" heron:c)'
        f'(setvar "{LISP_RESULT_VAR}" heron:r)'
        "(princ)\n"
    )


# Longest piece autocad_run_lisp sends at once. The wrapper adds about 500
# characters, and AutoCAD's command line drops longer text: a ~3,000-character
# defun block arrived as nothing at all (Luxury Suite 2, 2026-11-09), while
# calls under 2,000 worked all day. Longer code is cut between its top-level
# forms into pieces under about 700 characters (#46, acad/lisp_forms.py); one
# form longer than this is refused, with a plain message, rather than failing
# silently in AutoCAD.
LISP_MAX_CHARS = FORM_MAX_CHARS
# The most code one call takes, and the most pieces it sends.
LISP_MAX_TOTAL = 12000
LISP_MAX_CHUNKS = 20
# The wait for the result: at most LISP_POLL_ATTEMPTS reads and
# LISP_POLL_ATTEMPTS x LISP_POLL_DELAY seconds. A read AutoCAD refuses while it
# redraws does not end the wait: one refused read after a layer-off or a view
# restore reported "timed out" in half a second for an expression that had run
# (Luxury Suite 3, 2026-11-18).
LISP_POLL_ATTEMPTS = 100
LISP_POLL_DELAY = 0.1
# Tries to put USERS1, USERS2 and OSMODE back while AutoCAD is busy for a moment.
LISP_RESTORE_TRIES = 5


# Both raw tools: a command or a routine that asks for a click or an answer is ended (D-210) unless this is set.
WAIT_FOR_MODELLER = Field(description=(
    "true only when the modeller sits at AutoCAD and was asked to click or type there: Heron then waits "
    "for them. Otherwise a command left waiting is ended with Esc after a few seconds."
))


def _set_patiently(doc: Any, name: str, value: Any) -> bool:
    """Set a system variable, asking again a few times while AutoCAD is busy. False if it never took."""
    for attempt in range(LISP_RESTORE_TRIES):
        try:
            set_variable(doc, name, value)
            return True
        except BaseException:  # noqa: BLE001 - busy for a moment: ask again
            if attempt + 1 < LISP_RESTORE_TRIES:
                time.sleep(LISP_POLL_DELAY)
    return False


def _get_patiently(doc: Any, name: str) -> str | None:
    """Read a system variable as text, asking again a few times while AutoCAD is busy. None if it never answered."""
    for attempt in range(LISP_RESTORE_TRIES):
        try:
            return str(doc.GetVariable(name))
        except BaseException:  # noqa: BLE001 - busy for a moment: ask again
            if attempt + 1 < LISP_RESTORE_TRIES:
                time.sleep(LISP_POLL_DELAY)
    return None


# One box a command or expression is expected to open, and the button to press
# on it (#101). Every other box is still cancelled by the dialog watch (D-66).
EXPECT_BOX = Field(description=(
    "The exact title of ONE box this is expected to open, e.g. 'Purge - Confirm Purge'. Heron "
    "presses 'press' on the first box with that title, once; every other box is still cancelled. "
    "Give both or neither. Avoid a title many boxes share, such as 'AutoCAD' or 'AutoCAD Message': "
    "the first box with it gets the button, whatever it asks."
))
PRESS = Field(description="The button to press on that box, as it reads, e.g. 'Yes' or 'OK'.")


def expectation(expect_box: str | None, press: str | None) -> tuple[str, str] | None:
    """(title, button), None for neither; refused when only one is given."""
    box, button = (expect_box or "").strip(), (press or "").strip()
    if not box and not button:
        return None
    if not box or not button:
        raise AutocadError(
            "Give both expect_box (the box's exact title) and press (the button), or neither. Nothing was sent."
        )
    return box, button


def expect(wanted: tuple[str, str] | None) -> None:
    """Before anything is sent: have the plug-in press that button on that box. Raises when it will not."""
    if wanted is None:
        return
    expecter = gate.dialog_expecter()
    if expecter is None:
        raise AutocadError(
            "Naming a button for a box needs Heron's plug-in, which is not in use for this call. "
            "Call without expect_box (the box would be cancelled). Nothing was sent."
        )
    refusal = expecter(*wanted)
    if refusal:
        raise AutocadError(refusal)


@mcp.tool(
    name="autocad_send_command",
    **tool_meta("Send AutoCAD Command", destructive=True),
)
@tool_errors
async def autocad_send_command(
    command: Annotated[
        str,
        Field(
            description=(
                "The command string, exactly as typed at AutoCAD's command "
                r"line. Use \n for Enter between arguments, e.g. "
                r"'_CIRCLE\n0,0\n50\n'. Prefix built-in commands with an "
                "underscore ('_LINE') so they work on non-English AutoCAD."
            ),
            min_length=1,
            max_length=4000,
        ),
    ],
    suppress_dialogs: Annotated[
        bool,
        Field(
            default=True,
            description=(
                "Set FILEDIA and ATTDIA to 0 for the call, so commands that "
                "would pop a file or attribute dialog use the command line "
                "instead. Restored afterwards."
            ),
        ),
    ] = True,
    expect_box: Annotated[str | None, EXPECT_BOX] = None,
    press: Annotated[str | None, PRESS] = None,
    wait_for_modeller: Annotated[bool, WAIT_FOR_MODELLER] = False,
) -> str:
    """Run any AutoCAD command by sending it to the command line.

    This is the escape hatch for anything the typed tools do not cover —
    custom LISP commands, third-party add-in commands.
    TRIM, EXTEND, FILLET, CHAMFER, BREAK, JOIN, STRETCH, BOUNDARY
    (autocad_trace_boundary) and MEASUREGEOM (autocad_measure) have their own tools.

    The command runs as if the user typed it, so it needs every argument the
    interactive command would ask for, separated by \\n. A command left waiting
    for input is ended with Esc after a few seconds, and the answer names it
    (D-210). One that is still working is left to finish.

    Prefer a typed tool when one exists: those validate their inputs, return
    the handles of what they made, and cannot leave AutoCAD mid-command.

    The command is wrapped in an undo mark so one call is one Ctrl+Z. UNDO,
    REDO, U, MREDO and OOPS are sent unwrapped, since running those inside an
    open undo group does not roll back reliably. They still count as a write:
    if AutoCAD goes busy once one is sent, the answer is OUTCOME UNKNOWN and it
    is never sent a second time.

    Args:
        command (str): Command string with \\n between arguments.
        suppress_dialogs (bool): Force command-line prompts for the call.
        wait_for_modeller (bool): the modeller will click or type the rest.

    Returns:
        str: JSON: {"sent": str, "completed": bool, "command_active": bool,
             "cancelled_command": str (only when one was left waiting),
             "note": str}
             "completed" is false when the command string was incomplete: Heron
             ended the command, and "command_active" is true only if it could not.

    Examples:
        - Use when: running a custom LISP command the office has loaded.
        - Use when: a command asks a question in a box and the modeller has
          said the answer - expect_box='Purge - Confirm Purge', press='Yes'.
        - Don't use when: a view is to be saved or shown again — never type
          -VIEW: autocad_save_view and autocad_zoom(mode='view') do it.
        - Don't use when: a typed tool exists — autocad_draw_circle beats
          sending '_CIRCLE', and autocad_fillet_chamfer, autocad_trim_extend
          and autocad_join_curves beat typing FILLET, TRIM or JOIN.

    Error Handling:
        - Refuses commands known to open a modal dialog and names the
          command-line alternative, since a dialog would hang the connection.
        - expect_box without press (or the reverse), or a plug-in older than
          1.7.0, is refused before anything is sent.
    """
    text = command.strip()
    # Look at the first token only; arguments after it are data, not commands.
    typed = text.split()[0] if text.split() else ""
    first = typed.lstrip("_-.").upper()
    if first in DIALOG_COMMANDS and "-" not in typed[: len(typed) - len(first)]:
        raise AutocadError(
            f"'{first}' opens a modal dialog, which would block AutoCAD's COM "
            "connection until someone closes it by hand. Instead, "
            f"{DIALOG_COMMANDS[first]}."
        )
    named = publish_command_in(text)
    if named:
        raise AutocadError(PUBLISH_REFUSED.format(what=named))

    try:
        # One AutoLISP form over 2,046 characters on one line freezes AutoCAD (D-202).
        payload = refuse_long_line(text) + "\n"
    except LispTextError as exc:
        raise AutocadError(f"{exc} Nothing was sent.") from exc
    wanted = expectation(expect_box, press)

    def work() -> dict[str, Any]:
        doc = get_doc()
        require_idle(doc)
        expect(wanted)

        manages_undo = first in UNDO_STACK_COMMANDS

        # Writing a system variable lands on the undo stack. For UNDO and REDO
        # that means the suppression would be the thing undone, not the user's
        # edit — and those commands never open a file or attribute dialog, so
        # there is nothing to suppress for them anyway.
        # The two settings go in and come back inside the command's own undo group: outside it the
        # first Ctrl+Z left them at 0 (#476).
        with contextlib.nullcontext() if manages_undo else undo_mark(doc, writes=False):
            saved: dict[str, Any] = {}
            if suppress_dialogs and not manages_undo:
                for var in ("FILEDIA", "ATTDIA"):
                    try:
                        saved[var] = doc.GetVariable(var)
                        doc.SetVariable(var, 0)
                    except BaseException:  # noqa: BLE001 - variable may not exist
                        pass

            cancelled = ""
            try:
                if manages_undo:
                    # No undo mark round these (see UNDO_STACK_COMMANDS), but the
                    # write is still marked: a busy signal from here on is OUTCOME
                    # UNKNOWN, never a second UNDO (#42, D-15).
                    mark_writing(UNDO_SENT_UNKNOWN.format(command=first))
                    doc.SendCommand(payload)
                else:
                    with undo_mark(doc):
                        type_in(doc, payload, for_the_modeller=wait_for_modeller)
            except LeftWaiting as exc:
                cancelled = exc.command
            finally:
                for var, value in saved.items():
                    try:
                        doc.SetVariable(var, value)
                    except BaseException:  # noqa: BLE001
                        pass

        try:
            still_active = int(doc.GetVariable("CMDACTIVE")) != 0
        except BaseException as exc:  # noqa: BLE001
            raise_if_busy(exc)
            still_active = False

        result: dict[str, Any] = {
            "sent": text,
            "completed": not still_active and not cancelled,
            "command_active": still_active,
        }
        if cancelled:
            result["cancelled_command"] = cancelled
            result["note"] = (
                f"AutoCAD waited in {cancelled} for an answer or a click, so the command string was incomplete. "
                "Heron pressed Esc and AutoCAD is free. Look at the drawing, then send the command again with every "
                "answer it asks for. If the modeller is to click or type, tell them and pass wait_for_modeller=true."
            )
        elif still_active:
            result["note"] = (
                "AutoCAD is still waiting for input, so the command string was "
                "incomplete. Press Esc in AutoCAD. Until then, other tools will "
                "report AutoCAD as busy."
            )
        else:
            result["note"] = (
                "AutoCAD does not report command output over COM. Verify the "
                "result with autocad_list_entities or autocad_get_entity."
            )
        return result

    return dumps(await run(work))


@mcp.tool(
    name="autocad_run_lisp",
    **tool_meta("Evaluate AutoLISP", destructive=True),
)
@tool_errors
async def autocad_run_lisp(
    expression: Annotated[
        str,
        Field(
            description=(
                "AutoLISP to evaluate, e.g. "
                "'(getvar \"DIMSCALE\")' or "
                "'(length (vlax-safearray->list (vla-get-coordinates obj)))'. "
                "The value of the last form is returned as text. Several "
                "top-level forms may follow one another; code longer than about "
                f"{CHUNK_CHARS} characters is cut between its top-level forms and "
                "sent in pieces, in order, as one undo step. A single form over "
                f"{LISP_MAX_CHARS} characters is refused: make helpers with defun "
                f"as separate forms. At most {LISP_MAX_TOTAL} characters in all."
            ),
            min_length=1,
            max_length=LISP_MAX_TOTAL,
        ),
    ],
    expect_box: Annotated[str | None, EXPECT_BOX] = None,
    press: Annotated[str | None, PRESS] = None,
    wait_for_modeller: Annotated[bool, WAIT_FOR_MODELLER] = False,
) -> str:
    """Evaluate AutoLISP and return the value of its last form.

    Unlike autocad_send_command, this gets a value back. AutoCAD's COM
    interface has no LISP eval, so the expression's result is stashed in the
    USERS1 system variable and read from there — which means the result comes
    back as text, and is capped at what that variable holds (a few hundred
    characters). Return an aggregate rather than a full list when the data is
    large.

    This reaches parts of the drawing database COM does not expose: extended
    entity data, dictionaries, xrecords, layer filters, custom object
    properties, and anything a loaded office LISP routine defines.

    Long code is cut for you (#46): AutoCAD's command line drops text near
    3,600 characters without a word, so code over about 700 characters, or
    several top-level forms, is sent in pieces cut only between top-level
    forms, run in order inside one undo step. A piece that fails, times out or
    leaves a command open stops the rest, and the answer says which piece.
    Comments are left out and spaces closed up, outside strings only.

    Args:
        expression (str): AutoLISP: one form, or several top-level forms.
        wait_for_modeller (bool): the code asks the modeller to click or type
            ((getpoint), (getstring), (entsel)), and they know it.

    Returns:
        str: JSON: {"expression": str, "result": str, "timed_out": bool,
             "lisp_error": str (only when the code raised a LISP error),
             "cancelled_command": str (only when one was left open), "note": str,
             "chunks": int and "chunks_finished": int (only when it was cut)}
             "result" is the last form's value rendered as a string; "nil" is
             LISP's empty/false value, not an error.

    Running object snaps are off while the expression runs (and put back
    afterwards), so points typed into ``(command ...)`` land where given. A
    command the expression leaves waiting at a prompt is cancelled before the
    result is written, and named in "cancelled_command", so AutoCAD is never
    left stuck in it. Code that waits for a click or an answer is ended with Esc
    after a few seconds (D-210), unless wait_for_modeller is true.

    Examples:
        - Use when: "what's the current dimension scale?" ->
          '(getvar "DIMSCALE")'.
        - Use when: "how many entities are on layer X?" ->
          '(sslength (ssget "_X" (list (cons 8 "X"))))'.
        - Use when: loading a routine of several defuns and calling it — send
          them together; they are cut between the defuns.
        - Don't use when: a typed tool covers it — those return structured
          data instead of a string.

    Error Handling:
        - A LISP error is answered at once: "lisp_error" holds AutoCAD's own
          message, "result" is null and the note names the piece that stopped
          (#157). The pieces after it are not sent.
        - Reports timed_out=true if AutoCAD never wrote a result, which usually
          means the expression is waiting for input or still running.
        - Unbalanced parentheses or quotes, or text outside a ( ... ) form, are
          rejected before anything is sent, since AutoCAD would otherwise sit
          waiting for the closing bracket.
        - One top-level form over LISP_MAX_CHARS (1,450) characters is refused,
          never cut: AutoCAD freezes on a longer line (D-202).
        - expect_box without press (or the reverse), or a plug-in older than
          1.7.0, is refused before anything is sent. Every box but the one
          named is still cancelled (D-66).
    """
    text = expression.strip()
    chunks = lisp_chunks(text)
    # On what is sent, not the text as typed: a '"' inside a comment would shift
    # every string after it and hide a "_.QSAVE" from the check.
    named = publish_call_in_lisp(" ".join(chunks))
    if named:
        raise AutocadError(PUBLISH_REFUSED.format(what=named))
    wanted = expectation(expect_box, press)
    total = len(chunks)
    # A busy AutoCAD makes the retry run work() again inside the same job, and the plug-in
    # takes one named button per job: asking twice would be refused and the chat told "once
    # per job" when AutoCAD was only busy (#210). So the answer is asked once, kept here.
    asked = False

    def work() -> dict[str, Any]:
        nonlocal asked
        doc = get_doc()
        require_idle(doc)
        if not asked:
            expect(wanted)
            asked = True
        runs, not_put_back = send_lisp_pieces(doc, chunks, for_the_modeller=wait_for_modeller)

        restore_note = (
            f" AutoCAD stayed too busy to put back {', '.join(not_put_back)}: "
            "check them with autocad_get_variable." if not_put_back else ""
        )
        last = runs[-1]
        finished = sum(1 for r in runs if r["value"] != LISP_SENTINEL and not r["error"])
        answer: dict[str, Any] = {"expression": text if total == 1 else _shortened(text)}

        if last["error"]:
            # A LISP error is answered at once, with AutoCAD's own words (#157).
            answer.update({"result": None, "timed_out": False, "lisp_error": last["error"]})
            note = (
                f"AutoCAD reported a LISP error: {last['error']}. The code stopped there; what it "
                f"did before the error is in the drawing. {answers.BY_HAND}"
            )
            if last["cancelled"]:
                answer["cancelled_command"] = last["cancelled"]
                note += f" It also left AutoCAD inside {last['cancelled']}; that was cancelled."
            answer["note"] = note + _where(last["number"], total) + restore_note
        elif last.get("waited"):
            answer.update({"result": None if last["value"] == LISP_SENTINEL else last["value"], "timed_out": False})
            answer["cancelled_command"] = last["waited"]
            answer["note"] = _where(last["number"], total).strip() + restore_note
        elif last["value"] == LISP_SENTINEL:
            if not last["sent"]:
                note = (
                    f"AutoCAD stayed busy before piece {last['number']} could be sent, so it and the "
                    "pieces after it were not sent."
                )
            elif not last["answered"]:
                note_busy()
                note = (
                    "AutoCAD stayed busy (redrawing, or a dialog open) for the "
                    "whole wait and never let Heron read the answer. The "
                    "expression was sent and has probably run: look at the "
                    "drawing before sending it again, or it may be done twice."
                )
            else:
                note = (
                    "AutoCAD never wrote a result within the wait. A LISP error "
                    "would have been answered at once, so the expression is "
                    "probably waiting for input or still running. A long "
                    "expression can still have run and finished after the wait: "
                    "count what landed before sending it again, or it is drawn "
                    "twice. Check AutoCAD's command line, and press Esc there if "
                    "a prompt is showing."
                )
            answer.update({"result": None, "timed_out": True, "note": note + _where(last["number"], total) + restore_note})
        else:
            answer.update({"result": last["value"], "timed_out": False})
            if last["cancelled"]:
                answer["cancelled_command"] = last["cancelled"]
                answer["note"] = (
                    f"The expression left AutoCAD inside {last['cancelled']}, waiting at a "
                    "prompt; it was cancelled so the drawing is free again. Answer "
                    "every prompt of a (command ...) call, including the last one, "
                    "in the same expression." + _where(last["number"], total)
                )
            elif total > 1:
                answer["note"] = (
                    f"The code was cut between its top-level forms into {total} pieces, run in "
                    "order as one undo step; the result is the value of the last form."
                )
            if restore_note:
                answer["note"] = (answer.get("note", "") + restore_note).strip()
        if last.get("waited"):
            answer["note"] = (
                "The code waited for somebody to click or type, and nobody did, so Heron pressed Esc and AutoCAD is "
                "free. Put every point and answer in the code. If the modeller is to give them, tell them and pass "
                f"wait_for_modeller=true. {answer['note']}"
            ).strip()
        if total > 1:
            answer["chunks"] = total
            answer["chunks_finished"] = finished
        return answer

    return dumps(await run(work))


def send_lisp_pieces(
    doc: Any, chunks: list[str], *, for_the_modeller: bool = False
) -> tuple[list[dict[str, Any]], list[str]]:
    """Send each piece in ``lisp_wrapper``, in order, inside one undo mark; (runs, variables not put back).

    What autocad_run_lisp does once its code is cut, kept here so another tool
    (autocad_import_pdf, D-106) types a command the same safe way: running
    object snaps off, a command left open cancelled and named, USERS1, USERS2
    and OSMODE put back patiently. Each run is {"number", "value", "answered",
    "cancelled", "error", "sent"} ("error" is AutoCAD's message when the piece
    raised a LISP error, else ""); the pieces after one that fails, raises a
    LISP error, times out or leaves a command open are not sent. "waited" is
    there when the piece asked for a click or an answer and was ended (D-210).
    """
    total = len(chunks)
    previous: dict[str, str] = {}
    for var in (LISP_RESULT_VAR, LISP_CANCELLED_VAR):
        try:
            previous[var] = str(doc.GetVariable(var))
        except BaseException as exc:  # noqa: BLE001
            raise_if_busy(exc)
            previous[var] = ""

    # One undo group for the pieces and the settings: outside it, putting OSMODE back was a step of its own,
    # and the first Ctrl+Z turned the modeller's running snaps off (#476).
    with undo_mark(doc, writes=False):
        # Not marked as writing yet: a refusal here is still asked again, nothing sent.
        doc.SetVariable(LISP_RESULT_VAR, LISP_SENTINEL)
        try:
            doc.SetVariable(LISP_CANCELLED_VAR, "")
        except BaseException:  # noqa: BLE001
            pass
        # Running object snaps catch the points an expression types into
        # (command ...) ("Too many objects selected for INTERSECT", 2026-11-05).
        # Off for the call, and put back through COM even if the LISP fails.
        not_put_back: list[str] = []
        osmode = None
        try:
            osmode = doc.GetVariable("OSMODE")
            doc.SetVariable("OSMODE", 0)
        except BaseException:  # noqa: BLE001
            osmode = None
        runs: list[dict[str, Any]] = []
        try:
            # One undo mark round every piece: one Ctrl+Z for the whole call.
            with undo_mark(doc):
                for number, chunk in enumerate(chunks, start=1):
                    if number > 1 and not _set_patiently(doc, LISP_RESULT_VAR, LISP_SENTINEL):
                        note_busy()
                        runs.append({"number": number, "value": LISP_SENTINEL, "answered": False,
                                     "cancelled": "", "error": "", "sent": False})
                        break
                    if number > 1:
                        _set_patiently(doc, LISP_CANCELLED_VAR, "")
                    waited = ""
                    try:
                        type_in(doc, lisp_wrapper(chunk), for_the_modeller=for_the_modeller)
                    except LeftWaiting as exc:
                        waited = exc.command
                    except BaseException as exc:  # noqa: BLE001
                        raise AutocadError(_refused(exc, number, total)) from exc
                    value, answered = _wait_for_result(doc)
                    cancelled = _get_patiently(doc, LISP_CANCELLED_VAR) or ""
                    error = lisp_error_in(value)
                    runs.append({"number": number, "value": value, "answered": answered,
                                 "cancelled": cancelled, "error": error, "sent": True,
                                 **({"waited": waited} if waited else {})})
                    if value == LISP_SENTINEL or cancelled or error or waited:
                        break
        finally:
            if osmode is not None and not _set_patiently(doc, "OSMODE", osmode):
                not_put_back.append(f"OSMODE (it was {osmode})")
            for var, old in previous.items():
                if not _set_patiently(doc, var, old):
                    not_put_back.append(var)
    return runs, not_put_back


def lisp_chunks(text: str) -> list[str]:
    """The pieces autocad_run_lisp sends for ``text``, in order (#46). Raises AutocadError, nothing sent."""
    if len(text) > LISP_MAX_TOTAL:
        raise AutocadError(
            f"The code is {len(text)} characters; one call takes at most {LISP_MAX_TOTAL}. "
            "Split it into several calls: define helpers with defun in one call, then use them "
            "in the next. Nothing was sent."
        )
    try:
        chunks = chunk_forms(split_forms(text))
    except LispTextError as exc:
        raise AutocadError(f"{exc} Nothing was sent.") from None
    if len(chunks) > LISP_MAX_CHUNKS:
        raise AutocadError(
            f"The code makes {len(chunks)} pieces of about {CHUNK_CHARS} characters; one call "
            f"sends at most {LISP_MAX_CHUNKS}. Split it into several calls. Nothing was sent."
        )
    return chunks


def _wait_for_result(doc: Any) -> tuple[str, bool]:
    """(the value written, whether a read was ever let through), within the bound.

    SendCommand usually blocks until the expression finishes, but polling
    covers the versions where it does not. A refused read is AutoCAD busy
    redrawing, not an answer: the wait goes on to its bound.
    """
    value = LISP_SENTINEL
    answered = False
    deadline = time.monotonic() + LISP_POLL_ATTEMPTS * LISP_POLL_DELAY
    for _ in range(LISP_POLL_ATTEMPTS):
        try:
            value = str(doc.GetVariable(LISP_RESULT_VAR))
            answered = True
        except BaseException:  # noqa: BLE001 - busy for a moment: keep waiting
            pass
        if value != LISP_SENTINEL or time.monotonic() >= deadline:
            break
        time.sleep(LISP_POLL_DELAY)
    return value, answered


def _refused(exc: BaseException, number: int, total: int) -> str:
    """Why sending piece ``number`` failed, and what of the code had already run."""
    ran = f" {_pieces(number - 1)} of {total} had already run." if number > 1 else ""
    if is_retryable(exc):
        # A busy AutoCAD, after the undo mark began: never sent again (D-15).
        note_busy()
        return (
            f"Outcome unknown: AutoCAD was busy as the expression was sent ({com_message(exc)}), "
            f"so it may or may not have run.{ran} Look at the drawing before sending it again."
        )
    if ran:
        # Part of the code is in the drawing already: never "nothing was changed".
        return (
            f"Outcome unknown: AutoCAD refused piece {number} of {total}: {com_message(exc)}. Check the "
            f"LISP syntax.{ran} Look at the drawing before sending the code again."
        )
    return f"AutoCAD refused the expression: {com_message(exc)}. Check the LISP syntax."


def _where(number: int, total: int) -> str:
    """For code sent in pieces: which piece stopped, and what ran before it."""
    if total == 1:
        return ""
    before = f"{_pieces(number - 1).lower()} ran" if number > 1 else "nothing before it ran"
    after = total - number
    if not after:
        return f" It was the last of {total} pieces: {before}."
    return f" It was piece {number} of {total}: {before}, and {after} more were not sent."


def _pieces(upto: int) -> str:
    return "Piece 1" if upto == 1 else f"Pieces 1 to {upto}"


def _shortened(text: str, most: int = 200) -> str:
    return text if len(text) <= most else f"{text[:most]}... ({len(text)} characters)"


# What to answer -PURGE's "Enter type of unused objects to purge" with. The
# leading underscore keeps the English option in any language of AutoCAD. Text
# styles are "textSTyles" on the prompt, so the answer is its capitals, ST.
PURGE_OPTIONS: dict[str, str] = {
    "all": "_All",
    "blocks": "_Blocks",
    "layers": "_LAyers",
    "linetypes": "_LTypes",
    "text_styles": "_ST",
    "dim_styles": "_DImstyles",
}


@mcp.tool(
    name="autocad_purge",
    **tool_meta("Purge Unused Items", destructive=True, idempotent=True),
)
@tool_errors
async def autocad_purge(
    target: Annotated[
        str,
        Field(
            default="all",
            description=(
                "What to purge: 'all', 'blocks', 'layers', 'linetypes', "
                "'text_styles', 'dim_styles'."
            ),
            pattern="^(all|blocks|layers|linetypes|text_styles|dim_styles)$",
        ),
    ] = "all",
) -> str:
    """Remove unused blocks, layers, linetypes and styles from the drawing.

    Purging only removes definitions nothing references, so it cannot delete
    visible geometry. It is the standard cleanup before issuing a drawing, and
    often shrinks the file substantially.

    Args:
        target (str): What to purge.

    Returns:
        str: JSON: {"purged": str, "layers_before": int, "layers_after": int,
             "blocks_before": int, "blocks_after": int}

    Examples:
        - Use when: "clean this drawing up before I send it".
    """
    keyword = PURGE_OPTIONS[target]

    def work() -> dict[str, Any]:
        doc = get_doc()
        require_idle(doc)
        before = {"layers": int(doc.Layers.Count), "blocks": int(doc.Blocks.Count)}
        with undo_mark(doc):
            # -PURGE is the command-line form; _N answers "verify each?" with No.
            type_in(doc, f"_.-PURGE\n{keyword}\n*\n_N\n")
        return {
            "purged": target,
            "layers_before": before["layers"],
            "layers_after": int(doc.Layers.Count),
            "blocks_before": before["blocks"],
            "blocks_after": int(doc.Blocks.Count),
            "note": (
                "Purging is not always complete in one pass — nested "
                "definitions can need a second run."
            ),
        }

    return dumps(await run(work))


@mcp.tool(
    name="autocad_regen",
    **tool_meta("Regenerate Drawing", idempotent=True),
)
@tool_errors
async def autocad_regen(
    scope: Annotated[
        str,
        Field(
            default="active",
            description="'active' regenerates the current viewport, 'all' does every one.",
            pattern="^(active|all)$",
        ),
    ] = "active",
) -> str:
    """Regenerate the drawing display.

    Worth calling after bulk edits, or when the screen no longer matches the
    data — new hatches, changed linetype scales and edited text sometimes need
    a regen to redraw correctly.

    Args:
        scope (str): "active" or "all".

    Returns:
        str: JSON: {"regenerated": str}

    Examples:
        - Use when: the screen looks wrong after a settings change - linetypes
          not showing their pattern, text the wrong size.
        - Use when: after autocad_drawing_setup changes LTSCALE.
    """

    def work() -> dict[str, Any]:
        doc = get_doc()
        # acActiveViewport == 0, acAllViewports == 1
        with undo_mark(doc):  # one empty undo step, as REGEN leaves; a bare Regen left two
            doc.Regen(0 if scope == "active" else 1)
        return {"regenerated": scope}

    return dumps(await run(work))


@mcp.tool(
    name="autocad_audit",
    **tool_meta("Audit And Repair Drawing", idempotent=True),
)
@tool_errors
async def autocad_audit(
    fix_errors: Annotated[
        bool,
        Field(
            default=True,
            description="Repair the problems found, rather than only reporting them.",
        ),
    ] = True,
) -> str:
    """Check the drawing database for errors and optionally repair them.

    Run this when a drawing behaves oddly — entities that will not select,
    commands that fail without explanation, a file that crashes on open.

    Args:
        fix_errors (bool): Repair what the audit finds.

    Returns:
        str: JSON: {"audited": true, "fixed": bool, "note": str}

    Error Handling:
        - AUDIT writes its findings to AutoCAD's text window rather than
          returning them over COM, so the counts are not available here. Check
          the .adt log file beside the drawing for the detail.

    Examples:
        - Use when: a drawing came in from outside and behaves oddly, or
          AutoCAD has reported an error in it.
        - Use when: before handing a cleaned-up import on. It needs Admin,
          because repairing changes the database itself.
    """

    def work() -> dict[str, Any]:
        doc = get_doc()
        require_idle(doc)
        mark_writing(AUDIT_UNKNOWN)  # a command is a step in AutoCAD's undo list, one that only checks too (D-184)
        type_in(doc, f"_.AUDIT\n{'_Y' if fix_errors else '_N'}\n")
        return {
            "audited": True,
            "fixed": fix_errors,
            "note": (
                "AutoCAD reports audit findings in its text window (press F2) "
                "and, when AUDITCTL is on, in an .adt log file beside the "
                "drawing. Those details are not available over COM."
            ),
        }

    return dumps(await run(work))
