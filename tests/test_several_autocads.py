"""Two or three AutoCADs open at once (issue #346, D-164), and letting go of one (D-165). No AutoCAD.

The first part starts real Windows processes that stand in for AutoCAD
(fake_autocad.py): the server finds each by its process number through Windows'
own list, exactly as it does with the plug-in. The rest is faked in this process.
"""

from __future__ import annotations

import asyncio
import json
import os
import subprocess
import sys
import time
from pathlib import Path

import no_autocad
import pytest
import pythoncom
import win32file
import win32pipe
from conftest import script_env

from autocad_mcp.core import bridge, connection, diagnose, gate, processes, sessions
from autocad_mcp.core.bridge import NOTHING_SENT
from autocad_mcp.core.errors import AutocadError
from autocad_mcp.tools import activity, document

on_windows = pytest.mark.skipif(sys.platform != "win32", reason="real Windows processes and Windows' list of running objects")
BUSY = pythoncom.com_error(-2147418111, "Call was rejected by callee.", None, None)
NOBODY = pythoncom.com_error(-2147221021, "Operation unavailable", None, None)


def acad(pid: int, version: str = "26.0s (LMS Tech)", **more) -> dict:
    return {"pid": pid, "acad_version": version, "plugin_version": "1.10.0", "protocol_version": 1,
            "connected_since": "2026-12-26T08:00:00Z", **more}  # fmt: skip


@pytest.fixture
def connected(monkeypatch):
    """The AutoCADs whose Heron button is pressed: edit the list in a test. No plug-in answers for them."""
    monkeypatch.setenv("HERON_AUTOCAD_BRIDGE", "on")
    found: list[dict] = []
    monkeypatch.setattr(diagnose, "connected_autocads", lambda folder=None: list(found))
    monkeypatch.setattr(sessions, "FRESH", 0.0)
    sessions.forget()
    connection.invalidate()
    gate.reset()
    yield found
    sessions.forget()
    connection.invalidate()
    gate.reset()


@pytest.fixture
def no_first_autocad(monkeypatch):
    """Windows' "the running AutoCAD" answers none, so a real one open on this PC is never asked."""

    def nobody(prog):
        raise NOBODY

    monkeypatch.setattr(connection.win32com.client, "GetActiveObject", nobody)
    monkeypatch.setattr(connection, "_app_of_process", lambda pid: None)


# ---------------------------------------------------------------------------
# Real processes, Windows' real list
# ---------------------------------------------------------------------------


@pytest.fixture
def start():
    """Start a stand-in AutoCAD; every one is ended with the test."""
    running = []

    def start(drawing: str, *flags: str) -> int:
        process = subprocess.Popen(
            [sys.executable, str(Path(__file__).with_name("fake_autocad.py")), drawing, *flags],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, env=script_env(),
        )  # fmt: skip
        running.append(process)
        pid = int(process.stdout.readline())
        no_autocad.own_autocads.add(pid)  # the guard lets this test reach its own stand-ins, and no other
        return pid

    yield start
    no_autocad.own_autocads.clear()
    asyncio.run(connection.run(connection.invalidate))  # its pointer goes on the thread that made it, before its process
    for process in running:
        process.stdin.close()
        try:
            process.wait(10)
        except subprocess.TimeoutExpired:
            process.kill()
        process.stdout.close()


def _which(pid: int) -> int:
    """Pick that one, then ask the AutoCAD the tools would get for its own process number."""
    sessions.choose(pid)
    return asyncio.run(connection.run(lambda: connection.get_app().Ping()))


@on_windows
def test_each_of_three_autocads_is_reached_with_only_an_unsaved_drawing(connected, no_first_autocad, start):
    pids = [start("Drawing1.dwg", "listed") for _ in range(3)]
    connected.extend(acad(pid) for pid in pids)
    # In any order, and back again: each pick reaches that one and no other.
    for pid in (pids[2], pids[0], pids[1], pids[0]):
        assert _which(pid) == pid


@on_windows
def test_one_that_is_not_listed_is_said_so_and_no_other_is_used(connected, no_first_autocad, start):
    listed, older = start("Drawing1.dwg", "listed"), start("Drawing1.dwg")
    connected.extend([acad(listed), acad(older)])
    with pytest.raises(AutocadError) as caught:
        _which(older)
    words = str(caught.value)
    assert str(older) in words and "Update Heron's plug-in" in words and words.endswith(NOTHING_SENT)
    assert _which(listed) == listed


@on_windows
def test_a_process_is_told_from_a_later_one_with_the_same_number(start):
    pid = start("Drawing1.dwg")
    created = processes.created(pid)
    assert created and processes.created(os.getpid()) not in (None, created)
    assert processes.program(pid) and processes.program(pid).endswith(".exe")
    assert not processes.is_another(pid, {"processCreated": created})
    assert processes.is_another(pid, {"processCreated": created - 1})
    assert processes.created(4_000_000) is None and not processes.is_another(4_000_000, {"processCreated": 1})


# ---------------------------------------------------------------------------
# Finding that AutoCAD: order, and one that is busy
# ---------------------------------------------------------------------------


class App:
    def __init__(self, pid: int) -> None:
        self.pid = pid
        self.Documents = type("Docs", (), {"Count": 1})()


def _pid(app):
    if isinstance(app, BaseException):
        raise app
    return app.pid


def test_the_first_autocad_with_a_box_open_does_not_block_the_one_picked(monkeypatch):
    """AutoCAD 1 has a dialog open and turns every call away; the work is for AutoCAD 2, which is free."""
    monkeypatch.setattr(connection, "_by_heron_name", lambda pid: None)  # an older plug-in
    monkeypatch.setattr(connection.win32com.client, "GetActiveObject", lambda prog: BUSY)
    monkeypatch.setattr(connection, "_pid_of", _pid)
    monkeypatch.setattr(connection, "_app_of_process", lambda pid: App(pid))
    assert connection._AppCache()._dispatch(False, 2222).pid == 2222


def test_busy_and_not_found_elsewhere_is_busy_never_no_drawing_open(monkeypatch):
    monkeypatch.setattr(connection, "_by_heron_name", lambda pid: None)
    monkeypatch.setattr(connection.win32com.client, "GetActiveObject", lambda prog: BUSY)
    monkeypatch.setattr(connection, "_pid_of", _pid)
    monkeypatch.setattr(connection, "_app_of_process", lambda pid: None)
    with pytest.raises(pythoncom.com_error):  # goes up to the retry, which asks again
        connection._AppCache()._dispatch(False, 2222)


class Moniker:
    def __init__(self, name: str) -> None:
        self.name = name

    def GetDisplayName(self, context, left):  # noqa: N802 - pywin32's own name
        return self.name


def _table(monkeypatch, entries: dict[str, object]):
    """Windows' list of running objects, with these drawings: each a stand-in Application, or an error."""

    class Table:
        def EnumRunning(self):  # noqa: N802
            return [Moniker(name) for name in entries]

        def GetObject(self, moniker):  # noqa: N802
            found = entries[moniker.name]
            document = type("Doc", (), {"Application": found})()
            return type("Unknown", (), {"QueryInterface": lambda self, iid: document})()

    monkeypatch.setattr(connection.pythoncom, "GetRunningObjectTable", lambda: Table())
    monkeypatch.setattr(connection.win32com.client, "Dispatch", lambda document: document)
    monkeypatch.setattr(connection, "_pid_of", _pid)


def test_a_drawing_of_a_busy_autocad_does_not_end_the_search(monkeypatch):
    _table(monkeypatch, {r"C:\a.dwg": BUSY, r"C:\b.dwg": App(2222)})
    assert connection._app_of_process(2222).pid == 2222


def test_a_busy_autocad_is_never_reported_as_having_no_drawing_open(monkeypatch):
    _table(monkeypatch, {r"C:\a.dwg": App(1111), r"C:\b.dwg": BUSY})
    with pytest.raises(pythoncom.com_error):
        connection._app_of_process(2222)
    _table(monkeypatch, {r"C:\a.dwg": App(1111)})
    assert connection._app_of_process(2222) is None


def test_an_autocad_run_as_administrator_is_said_plainly(connected, no_first_autocad, monkeypatch):
    connected.extend([acad(1111), acad(2222, elevated=True, running_object="Heron.AutoCAD.2222")])
    monkeypatch.setattr(connection, "_by_heron_name", lambda pid: None)
    monkeypatch.setattr(processes, "elevated", lambda: False)
    with pytest.raises(AutocadError) as caught:
        connection._AppCache()._dispatch(False, 2222)
    assert "as Administrator" in str(caught.value) and str(caught.value).endswith(NOTHING_SENT)


# ---------------------------------------------------------------------------
# The address files: one whose AutoCAD is gone never counts as an AutoCAD
# ---------------------------------------------------------------------------


def _address(folder: Path, pid: int, **fields) -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{pid}.json"
    path.write_text(json.dumps({"pid": pid, "pipeName": "p", "acadVersion": "26.0", "addinVersion": "1.10.0",
                                "protocolVersion": 1, "token": "t", **fields}), encoding="utf-8")  # fmt: skip
    return path


@pytest.fixture
def windows(monkeypatch):
    """What Windows says of processes 1111 (the owner's AutoCAD) and 2222 (another program, now)."""
    seen = {1111: (1000, "acad.exe"), 2222: (134114400000000000, "notepad.exe")}
    monkeypatch.setattr(bridge, "_alive", lambda pid: pid in seen)
    monkeypatch.setattr(diagnose, "_alive", lambda pid: pid in seen)
    monkeypatch.setattr(processes, "created", lambda pid: seen[pid][0] if pid in seen else None)
    monkeypatch.setattr(processes, "program", lambda pid: seen[pid][1] if pid in seen else None)
    return seen


def test_a_crashed_autocads_file_is_not_a_second_autocad(tmp_path, windows):
    """Its process number now belongs to another program: one AutoCAD is connected, not two."""
    mine = _address(tmp_path, 1111, processCreated=1000)
    left = _address(tmp_path, 2222, processCreated=999)
    assert [found["pid"] for found in diagnose.connected_autocads(tmp_path)] == [1111]
    assert mine.exists() and not left.exists()


def test_a_closed_autocads_file_is_cleared_away(tmp_path, windows):
    left = _address(tmp_path, 3333)
    assert diagnose.connected_autocads(tmp_path) == []
    assert not left.exists()


# 134114400000000000 is 2025-12-29 00:00 UTC, in Windows' own count.
@pytest.mark.parametrize(
    ("started", "program", "another"),
    [
        ("2025-12-20T09:06:12.5914641Z", "notepad.exe", True),  # the file is older than the process
        ("2025-12-20T09:06:12.5914641Z", "acad.exe", False),  # an AutoCAD: a clock put right can do this too
        ("2025-12-20T09:06:12.5914641Z", None, False),  # Windows does not say which program
        ("2025-12-28T23:59:59Z", "notepad.exe", False),  # within the slack
        ("2025-12-29T08:00:00.0000000Z", "notepad.exe", False),
        ("yesterday", "notepad.exe", False),
        ("", "notepad.exe", False),
    ],
)
def test_an_older_plug_ins_file_is_judged_only_when_sure(windows, started, program, another):
    windows[2222] = (134114400000000000, program)
    assert processes.is_another(2222, {"startedAt": started}) is another


def test_the_bridge_too_never_talks_to_a_left_over_address(tmp_path, monkeypatch, windows):
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    folder = tmp_path / "Heron" / "autocad" / "bridges"
    left = _address(folder, 2222, processCreated=999)
    assert bridge.Bridge(2222).find() is None and not left.exists()
    _address(folder, 1111, processCreated=1000)
    assert bridge.Bridge(1111).find() is not None


def _windows_says(monkeypatch, error: int, pipe: int | None) -> None:
    """OpenProcess fails with ``error``; asked for Heron's pipe, Windows says ``pipe`` (None: it is there and free)."""

    def fails(code):
        def ask(*_):
            if code is not None:
                raise bridge.pywintypes.error(code, "Windows", "no")

        return ask

    monkeypatch.setattr(bridge.win32api, "OpenProcess", fails(error))
    monkeypatch.setattr(bridge.win32pipe, "WaitNamedPipe", fails(pipe))


def test_a_number_now_held_by_a_windows_service_is_not_an_autocad(tmp_path, monkeypatch):
    """Windows refuses a look at a service, and it has no pipe of Heron's: not an AutoCAD that is connected.

    Its file stays (#400): the refusal alone is no proof that the AutoCAD is gone. It goes when the number is free.
    """
    left = _address(tmp_path, 2222)
    _windows_says(monkeypatch, error=5, pipe=2)
    assert diagnose.connected_autocads(tmp_path) == [] and left.exists()
    _windows_says(monkeypatch, error=87, pipe=2)
    assert diagnose.connected_autocads(tmp_path) == [] and not left.exists()


@pytest.mark.parametrize("pipe", [None, 121, 5])
def test_an_autocad_windows_does_not_let_us_look_at_is_kept(tmp_path, monkeypatch, pipe):
    """Run as Administrator, by an access list of its own: its plug-in's pipe says it is there (#400)."""
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    folder = tmp_path / "Heron" / "autocad" / "bridges"
    path = _address(folder, 2222)
    _windows_says(monkeypatch, error=5, pipe=pipe)
    assert [found["pid"] for found in diagnose.connected_autocads(folder)] == [2222]
    assert bridge.Bridge(2222).find() is not None and path.exists()


def test_the_bridge_deletes_no_address_on_a_doubt(tmp_path, monkeypatch):
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    path = _address(tmp_path / "Heron" / "autocad" / "bridges", 2222)
    _windows_says(monkeypatch, error=5, pipe=2)
    assert bridge.Bridge(2222).find() is None and path.exists()


def test_an_older_plugin_is_updated_by_a_release_not_by_a_build():
    """Who has a release has no tools/build_plugin.py."""
    for said in (bridge.OLD_PLUGIN, bridge.OLD_EXPECT):
        assert "Install the newest Heron release" in said and "tools/" not in said and "ebuild" not in said


# ---------------------------------------------------------------------------
# Which one: said so a modeller can tell them apart
# ---------------------------------------------------------------------------


@pytest.fixture
def in_front(monkeypatch):
    """The drawing in front of each AutoCAD, as its plug-in says it: None when it cannot."""
    drawings: dict[int, str | None] = {}
    monkeypatch.setattr(bridge.Bridge, "front_drawing", lambda self, timeout=1.0: drawings.get(self.pid))
    return drawings


def test_the_refusal_names_each_by_its_year_and_the_drawing_in_front(connected, in_front):
    connected.extend([acad(1111), acad(2222), acad(3333, "24.3s (LMS Tech)")])
    in_front.update({1111: "Plan.dwg", 2222: "Drawing1.dwg", 3333: ""})
    with pytest.raises(AutocadError) as caught:
        sessions.target()
    words = str(caught.value)
    assert "3 AutoCADs are connected to Heron" in words
    assert "AutoCAD 2027 with Plan.dwg in front (process 1111)" in words
    assert "AutoCAD 2027 with Drawing1.dwg in front (process 2222)" in words
    assert "AutoCAD 2024 with no drawing open (process 3333)" in words
    assert "Bridge Status" in words and words.endswith(NOTHING_SENT)


def test_a_second_one_connected_later_is_still_asked_about_and_says_where_the_chat_was(connected, in_front):
    connected.append(acad(1111))
    assert sessions.target() == 1111
    connected.append(acad(2222))
    with pytest.raises(AutocadError) as caught:
        sessions.target()
    assert "This chat worked in process 1111 until now" in str(caught.value)


def test_the_list_gives_the_drawing_in_front_of_each(connected, in_front):
    connected.extend([acad(1111), acad(2222)])
    in_front.update({1111: "Plan.dwg"})
    listed = json.loads(asyncio.run(document.autocad_use_autocad()))
    assert [entry["drawing"] for entry in listed["connected"]] == ["Plan.dwg", None]
    picked = json.loads(asyncio.run(document.autocad_use_autocad(pid=1111)))
    assert "Plan.dwg" in picked["note"]


# ---------------------------------------------------------------------------
# A job stays where it began
# ---------------------------------------------------------------------------


def test_a_job_goes_on_in_its_own_autocad_when_heron_is_pressed_in_another(connected):
    connected.append(acad(1111))
    sessions.stay_in(1111)
    connected.append(acad(2222))
    assert sessions.target() == 1111
    connected.pop(0)  # disconnected mid-job: never on to the other one
    assert sessions.target() == 1111
    sessions.stay_in(None)
    connected.append(acad(3333))
    with pytest.raises(AutocadError):
        sessions.target()


def test_the_picked_one_disconnected_still_stops_its_job(connected):
    connected.extend([acad(1111), acad(2222)])
    sessions.choose(1111)
    sessions.stay_in(1111)
    assert sessions.target() == 1111
    connected.pop(0)
    with pytest.raises(AutocadError, match="has closed or was disconnected"):
        sessions.target()


# ---------------------------------------------------------------------------
# Undo Heron's last change: not in another AutoCAD
# ---------------------------------------------------------------------------


def test_the_last_change_of_one_autocad_is_never_undone_in_another(connected, monkeypatch):
    """Both show Drawing1.dwg: the name alone says nothing. UNDO there would take the modeller's work."""
    connected.extend([acad(1111), acad(2222)])
    monkeypatch.setattr(gate, "_last_change", {"what": "Draw Line", "at": "09:00:00", "drawing": "Drawing1.dwg", "pid": 1111,
                                               "created": ["2A"], "marked": True, "views_since": 0})  # fmt: skip
    sent = []

    async def run(work):
        return work()

    doc = type("Doc", (), {"FullName": "", "Name": "Drawing1.dwg", "SendCommand": lambda self, text: sent.append(text)})()
    monkeypatch.setattr(activity, "run", run)
    monkeypatch.setattr(activity, "get_doc", lambda: doc)
    monkeypatch.setattr(gate, "changed_by_modeller_since", lambda: False)
    undo_last = activity.autocad_undo_last.__wrapped__  # the tool itself, inside a job in the picked AutoCAD
    sessions.choose(2222)
    with pytest.raises(AutocadError) as caught:
        asyncio.run(undo_last())
    assert sent == [] and "1111" in str(caught.value) and str(caught.value).endswith("Nothing was changed.")
    sessions.choose(1111)
    asyncio.run(undo_last())
    assert sent == ["_.UNDO _Back "]


# ---------------------------------------------------------------------------
# Letting go of the hold (#343), and what a refusal says (#316)
# ---------------------------------------------------------------------------


@pytest.fixture
def plugins(monkeypatch):
    """Each AutoCAD's plug-in: what it answers to an op, and what it was asked."""
    answers: dict[tuple[int, str], dict] = {}
    asked: list[tuple[int, str]] = []

    def call(self, op, timeout=5.0, **fields):
        asked.append((self.pid, op))
        reply = answers.get((self.pid, op))
        if isinstance(reply, Exception):
            raise reply
        return reply if reply is not None else {"ok": True, "known": False}

    monkeypatch.setattr(bridge.Bridge, "call", call)
    return type("Plugins", (), {"answers": answers, "asked": asked})()


def test_release_lets_go_only_through_the_plug_in_and_picks_nothing(connected, plugins):
    connected.extend([acad(1111), acad(2222)])
    plugins.answers[(1111, "release")] = {"ok": True, "released": True, "hold": {"state": "free"}}
    plugins.answers[(2222, "release")] = {"ok": True, "released": False, "hold": {"state": "other"}}
    answer = json.loads(asyncio.run(document.autocad_use_autocad(release=True)))
    assert answer["released"] == [1111] and "1111" in answer["note"]
    assert [op for op in plugins.asked if op[1] == "release"] == [(1111, "release"), (2222, "release")]
    assert sessions.chosen() is None


def test_release_of_one_names_only_that_one(connected, plugins):
    connected.extend([acad(1111), acad(2222)])
    plugins.answers[(2222, "release")] = {"ok": True, "released": True, "hold": {"state": "free"}}
    answer = json.loads(asyncio.run(document.autocad_use_autocad(pid=2222, release=True)))
    assert answer["released"] == [2222] and sessions.chosen() is None
    assert (1111, "release") not in plugins.asked


def test_release_when_this_chat_holds_none_says_so(connected, plugins):
    connected.append(acad(1111))
    plugins.answers[(1111, "release")] = {"ok": True, "released": False, "hold": {"state": "other"}}
    answer = json.loads(asyncio.run(document.autocad_use_autocad(release=True)))
    assert answer["released"] == [] and "was not holding" in answer["note"]


def test_release_with_an_older_plug_in_says_what_it_does_not_know(connected, plugins):
    connected.append(acad(1111))
    plugins.answers[(1111, "release")] = {"ok": True}
    answer = json.loads(asyncio.run(document.autocad_use_autocad(release=True)))
    assert answer["released"] == [] and "older" in answer["note"] and "does not hold it now" in answer["note"]


def test_release_that_could_not_be_asked_says_so(connected, plugins):
    connected.append(acad(1111))
    plugins.answers[(1111, "release")] = bridge.BridgeRefused("Could not reach Heron in AutoCAD.")
    answer = json.loads(asyncio.run(document.autocad_use_autocad(release=True)))
    assert answer["released"] == [] and "Could not reach Heron" in answer["note"]


def test_moving_to_another_autocad_lets_go_of_the_one_left(connected, plugins):
    connected.extend([acad(1111), acad(2222)])
    asyncio.run(document.autocad_use_autocad(pid=1111))
    assert sessions.target() == 1111  # a job there
    asyncio.run(document.autocad_use_autocad(pid=1111))
    assert not [op for op in plugins.asked if op[1] == "release"]
    asyncio.run(document.autocad_use_autocad(pid=2222))
    assert [op for op in plugins.asked if op[1] == "release"] == [(1111, "release")]


def test_an_older_plug_ins_refusal_is_told_how_to_free_it(plugins):
    plugins.answers[(1111, "begin")] = {"ok": False, "refusedBy": "InUse",
                                        "message": "This AutoCAD is in use by another chat. Nothing was sent to AutoCAD."}  # fmt: skip
    with pytest.raises(bridge.BridgeRefused) as caught:
        bridge.Bridge(1111).begin("autocad_draw_line", "change", "Draw Line", "a.dwg")
    words = str(caught.value)
    assert words.startswith("This AutoCAD is in use by another chat.") and words.endswith(NOTHING_SENT)
    assert "Free this AutoCAD" in words and "3 quiet minutes" in words
    assert caught.value.refused_by == "InUse"


def test_a_newer_plug_ins_refusal_is_passed_on_as_it_is(plugins):
    said = ("This AutoCAD is in use by another chat. That chat last used it 40 s ago. It frees itself after 3 quiet minutes. "
            "To free it now, press Free this AutoCAD on the Heron tab in AutoCAD (or type HERONFREE). Nothing was sent to AutoCAD.")
    plugins.answers[(1111, "begin")] = {"ok": False, "refusedBy": "InUse", "message": said}
    with pytest.raises(bridge.BridgeRefused) as caught:
        bridge.Bridge(1111).begin("autocad_draw_line", "change", "Draw Line", "a.dwg")
    assert str(caught.value) == said


def test_the_audit_still_knows_every_new_refusal():
    from autocad_mcp.core.audit import reason_of

    assert reason_of("Error: This AutoCAD is in use by another chat. A job of that chat is running right now.") == "in_use"


# ---------------------------------------------------------------------------
# A real pipe that nobody serves, or that never answers
# ---------------------------------------------------------------------------


@pytest.fixture
def pipes(tmp_path, monkeypatch):
    """Real address files under a folder of the test's own; every process number counts as a live AutoCAD."""
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    monkeypatch.setattr(bridge, "_alive", lambda pid: True)
    monkeypatch.setattr(processes, "is_another", lambda pid, address: False)
    folder = tmp_path / "Heron" / "autocad" / "bridges"
    silent = []

    def address(pid: int, *, silent_pipe: bool = False) -> None:
        name = f"heron.autocad.test.{os.getpid()}.{pid}"
        if silent_pipe:
            silent.append(win32pipe.CreateNamedPipe(rf"\\.\pipe\{name}", win32pipe.PIPE_ACCESS_DUPLEX, 0, 1, 4096, 4096, 0, None))
        _address(folder, pid, pipeName=name)

    yield address
    for handle in silent:
        win32file.CloseHandle(handle)


@on_windows
def test_an_autocad_that_does_not_answer_never_hides_the_choice(connected, pipes):
    """One pipe is gone, the other never answers: still "which one?", in about a second each."""
    connected.extend([acad(1111), acad(2222)])
    pipes(1111)
    pipes(2222, silent_pipe=True)
    began = time.monotonic()
    with pytest.raises(AutocadError) as caught:
        sessions.target()
    assert time.monotonic() - began < 5
    assert "AutoCAD 2027 (process 1111); AutoCAD 2027 (process 2222)" in str(caught.value)


@on_windows
def test_letting_go_of_an_autocad_nobody_answers_in_is_said_in_words(connected, pipes):
    connected.append(acad(1111))
    pipes(1111)
    answer = json.loads(asyncio.run(document.autocad_use_autocad(release=True)))
    assert answer["released"] == [] and "Process 1111: Could not reach Heron in AutoCAD." in answer["note"]
