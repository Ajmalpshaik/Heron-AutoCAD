"""The 'another AutoCAD session' refusal names both drawings and the one call that clears it (2026-12-02).

After a good run in one chat, autocad_run_lisp was refused "AutoCAD was
started again, or another AutoCAD is in front, since Heron checked
<the other chat's drawing>": the modeller could not tell which drawing was
meant, or what to do. The refusal stays (the units must be checked again);
the sentence now names the drawing checked and the one in front, and says to
call autocad_status.
"""

from __future__ import annotations

from test_drawing_events import MARK, A, B, history

from autocad_mcp.core.bridge import NOTHING_SENT
from autocad_mcp.core.drawing_events import judge, other_session


def test_it_names_the_drawing_checked_and_the_one_in_front():
    refusal = judge(A, B, MARK, 1234, history(epoch="e2")).refusal
    assert "Heron last checked a.dwg" in refusal
    assert "b.dwg is in front now" in refusal


def test_it_says_plainly_to_call_status_on_the_drawing_in_front():
    refusal = judge(A, B, MARK, 999, history()).refusal
    assert "Call autocad_status now. It checks b.dwg and gives its units" in refusal
    assert refusal.endswith(NOTHING_SENT)


def test_the_same_name_in_a_new_session_is_said_so():
    refusal = judge(A, A, MARK, 1234, history(epoch="e2")).refusal
    assert "a.dwg is in front now, the same name but opened in that new session" in refusal


def test_no_drawing_in_front():
    assert "no drawing is in front now" in other_session(A, "")
    assert "It checks the drawing in front" in other_session(A, "")
