"""When AutoCAD stops answering COM: is it gone, or running and not answering (#328, D-175)? No AutoCAD.

Why it once failed for ten seconds with AutoCAD running is not known. The words now say only what
Windows and the plug-in can tell, and nothing is tried a second time because of them.
"""

from __future__ import annotations

import pytest
from test_disconnected import disconnected

from autocad_mcp.core import answers, audit, bridge, connection, processes, sessions
from autocad_mcp.core.bridge import BridgeRefused
from autocad_mcp.core.errors import AutocadError, OutcomeUnknown


@pytest.fixture
def acad(monkeypatch):
    """An AutoCAD the last call went to, process 4242: running, its plug-in answering, in no command."""
    state = {"pid": 4242, "alive": True, "program": "acad.exe", "ping": {"ok": True, "command": ""}, "pings": 0, "tries": 0}

    def call(self, op, timeout=5.0, **fields):
        assert op == "ping" and self.pid == state["pid"]
        state["pings"] += 1
        if isinstance(state["ping"], Exception):
            raise state["ping"]
        return state["ping"]

    monkeypatch.setenv("HERON_AUTOCAD_BRIDGE", "on")
    monkeypatch.setattr(connection, "RETRY_ATTEMPTS", 3)
    monkeypatch.setattr(connection, "RETRY_DELAY", 0)
    monkeypatch.setattr(sessions, "worked_in", lambda: state["pid"])
    monkeypatch.setattr(bridge, "_alive", lambda pid: state["alive"])
    monkeypatch.setattr(processes, "program", lambda pid: state["program"])
    monkeypatch.setattr(bridge.Bridge, "call", call)
    return state


def fails(state) -> str:
    def work():
        state["tries"] += 1
        raise disconnected()

    with pytest.raises(AutocadError) as caught:
        connection._with_retry(work)
    assert state["tries"] == 3  # the words add no try
    return str(caught.value)


def test_running_and_the_plugin_answers_in_a_command(acad):
    acad["ping"] = {"ok": True, "command": "RENDER"}
    said = fails(acad)
    assert "AutoCAD is still running (process 4242) but did not answer Heron" in said
    assert "in the RENDER command" in said
    assert "Lost the COM connection" not in said and "crash" not in said
    assert audit.reason_of(said) == "autocad_busy"


def test_running_and_in_no_command(acad):
    said = fails(acad)
    assert "still running" in said and "in no command" in said and "box" in said
    assert "crash" not in said  # not known, so not said


def test_running_and_an_older_plugin_that_names_no_command(acad):
    acad["ping"] = {"ok": True}
    said = fails(acad)
    assert "still running" in said and "Heron's plug-in in it does answer" in said and "command now" not in said


def test_running_and_the_plugin_silent_too(acad):
    acad["ping"] = BridgeRefused("Heron in AutoCAD did not answer within 5 s.")
    said = fails(acad)
    assert "still running" in said and "plug-in did not answer either" in said and "recovery box" in said
    assert audit.reason_of(said) == "autocad_busy"


@pytest.mark.parametrize(("alive", "program"), [(False, None), (True, "notepad.exe")])
def test_gone_or_its_number_is_another_programs_now(acad, alive, program):
    acad["alive"], acad["program"] = alive, program
    said = fails(acad)
    assert "Lost the COM connection to AutoCAD" in said and "no longer running (process 4242)" in said
    assert "press Heron" in said and "still running" not in said
    assert acad["pings"] == 0
    assert audit.reason_of(said) == "no_autocad"


def test_a_program_windows_will_not_name_is_not_called_gone(acad):
    acad["program"] = None
    assert "still running" in fails(acad)


def test_not_knowing_which_autocad_it_says_so(acad):
    acad["pid"] = None
    said = fails(acad)
    assert "Lost the COM connection to AutoCAD" in said and "cannot tell whether AutoCAD is still running" in said
    assert acad["pings"] == 0 and audit.reason_of(said) == "no_autocad"


def test_the_autocad_worked_in_before_is_remembered_when_its_file_is_cleared_meanwhile(acad, monkeypatch):
    # A closed AutoCAD's address file is removed on the first try, and with it the number.
    seen = iter([4242, None])
    monkeypatch.setattr(sessions, "worked_in", lambda: next(seen))
    acad["alive"] = False
    assert "no longer running (process 4242)" in fails(acad)


def test_with_the_plugin_checks_off_the_plugin_is_not_asked(acad, monkeypatch):
    monkeypatch.setenv("HERON_AUTOCAD_BRIDGE", "off")
    said = fails(acad)
    assert "still running" in said and "plug-in" not in said and acad["pings"] == 0


def test_after_a_write_began_it_is_still_outcome_unknown_and_never_run_twice(acad):
    def work():
        acad["tries"] += 1
        connection.mark_writing()
        raise disconnected()

    with pytest.raises(OutcomeUnknown):
        connection._with_retry(work)
    assert acad["tries"] == 1


def test_the_first_line_does_not_say_the_tool_turned_it_down(acad):
    text = "Error: " + fails(acad)
    first = answers.line(answers.Facts(text, ok=False, outcome="failed", counted={"added": 0, "modified": 0, "erased": 0}))
    assert first == "REFUSED - AutoCAD did not answer, so the request never reached it; nothing was changed."
