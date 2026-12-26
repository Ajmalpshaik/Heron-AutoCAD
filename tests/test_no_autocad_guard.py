"""The guard that keeps every offline test away from a real AutoCAD (no_autocad.py, D-179). No AutoCAD needed or asked."""

from __future__ import annotations

import asyncio
import os
import subprocess
import sys
from pathlib import Path

import no_autocad
import pytest
import pythoncom
import win32com.client
import win32file
import win32pipe
from conftest import script_env
from no_autocad import ReachedForAutoCAD

from autocad_mcp.core import connection

ROOT = Path(__file__).resolve().parents[1]
on_windows = pytest.mark.skipif(sys.platform != "win32", reason="Windows' own list of running objects")
PROG = connection.PROG_ID


@pytest.fixture
def caught():
    """What the guard wrote down, taken away again so that this test does not fail for it."""
    yield no_autocad.take
    no_autocad.take()


@pytest.mark.parametrize(
    "road",
    [
        lambda: win32com.client.GetActiveObject(PROG),
        lambda: win32com.client.Dispatch(PROG),
        lambda: win32com.client.Dispatch("AutoCAD.Application.26"),
        lambda: win32com.client.DispatchEx(PROG),
        lambda: win32com.client.GetObject(r"C:\jobs\plan.dwg"),
        lambda: win32com.client.GetObject(Class=PROG),
        lambda: pythoncom.connect(PROG),
        lambda: pythoncom.MkParseDisplayName(r"C:\jobs\plan.dwg"),
        lambda: win32file.CreateFile(r"\\.\pipe\heron.autocad.1234", 0, 0, None, 3, 0, None),
        lambda: win32pipe.WaitNamedPipe(r"\\.\pipe\heron.autocad.1234", 1),
        lambda: subprocess.Popen([r"C:\Program Files\Autodesk\AutoCAD 2027\acad.exe"]),
    ],
)
def test_each_road_is_closed_and_written_down(caught, road):
    with pytest.raises(ReachedForAutoCAD, match="offline guard"):
        road()
    assert len(caught()) == 1


@on_windows
def test_windows_own_list_of_running_objects_is_closed(caught):
    table = pythoncom.GetRunningObjectTable()
    with pytest.raises(ReachedForAutoCAD):
        table.EnumRunning()
    with pytest.raises(ReachedForAutoCAD):
        table.GetObject(pythoncom.CreateItemMoniker("!", "Heron.AutoCAD.1234"))
    assert len(caught()) == 2


@pytest.mark.parametrize("launch", [False, True])
def test_the_servers_own_way_ends_at_the_guard_though_it_swallows_the_error(caught, launch):
    with pytest.raises(Exception):  # noqa: B017, PT011 - whatever the server makes of it
        asyncio.run(connection.run(lambda: connection.get_app(launch_if_needed=launch)))
    assert caught()


@on_windows
@pytest.mark.parametrize("look", ["_by_heron_name", "_first_started", "_app_of_process"])
def test_a_look_for_one_particular_autocad_is_written_down_though_it_answers_none(caught, look):
    assert getattr(connection, look)(1234) is None
    assert caught()


def test_the_address_files_of_the_real_profile_are_closed(caught):
    assert no_autocad.REAL_FOLDERS
    for folder in no_autocad.REAL_FOLDERS:
        with pytest.raises(ReachedForAutoCAD):
            Path(folder, "bridges", "1234.json").read_text(encoding="utf-8")
        with pytest.raises(ReachedForAutoCAD):
            os.listdir(Path(folder, "bridges"))  # asks also where Heron was never installed; glob would not
        assert len(caught()) == 2


def test_what_is_not_autocad_goes_through(caught, tmp_path):
    (tmp_path / "plan.dwg").write_bytes(b"AC1032")
    assert (tmp_path / "plan.dwg").read_bytes() == b"AC1032"
    if sys.platform == "win32":
        assert win32com.client.Dispatch("Scripting.Dictionary").Count == 0
    assert caught() == []


@pytest.mark.parametrize("own", [True, False], ids=["script_env", "the test's own environment"])
def test_a_script_a_test_starts_is_guarded_too(caught, tmp_path, monkeypatch, own):
    if not own and sys.platform != "win32":
        pytest.skip("no pywin32 and no stand-ins on that path: there is no road")
    noted = tmp_path / "noted.txt"
    monkeypatch.setenv(no_autocad.CHILD_FILE, str(noted))
    code = f"import win32com.client\ntry: win32com.client.GetActiveObject({PROG!r})\nexcept Exception as e: print(type(e).__name__)"
    done = subprocess.run(
        [sys.executable, "-c", code], capture_output=True, text=True, timeout=60, env=script_env() if own else None
    )
    assert done.stdout.strip() == "ReachedForAutoCAD", done.stderr
    assert len(caught(noted)) == 1


def test_a_live_test_is_let_through(caught):
    with no_autocad.lifted():
        no_autocad.reached("any road")
    assert caught() == []


SAMPLE = '''
import no_autocad
import pytest
from autocad_mcp.core import connection


def test_offline_swallows_it():
    try:
        connection.get_app()
    except Exception:
        pass


def test_the_next_one_is_not_blamed():
    pass


@pytest.fixture(scope="module")
def wide():
    return no_autocad._lifted


@pytest.mark.live
def test_live(wide):
    assert wide == no_autocad._lifted == 1
'''


def test_an_offline_test_that_swallows_the_error_still_fails_and_a_live_one_does_not(tmp_path):
    """Run as pytest runs it, with this folder's conftest.py. The live sample asks AutoCAD nothing."""
    sample = tmp_path / "test_guard_sample.py"
    sample.write_text(SAMPLE, encoding="utf-8")
    done = subprocess.run(
        [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "-c", str(ROOT / "pyproject.toml"),
         "--rootdir", str(tmp_path), "--confcutdir", str(tmp_path), "-p", "conftest", str(sample)],
        capture_output=True, text=True, timeout=120, cwd=str(tmp_path),
        env={**script_env(), "PYTHONPATH": script_env()["PYTHONPATH"] + (";" if sys.platform == "win32" else ":") + str(ROOT / "tests")},
    )  # fmt: skip
    assert "3 passed, 1 error" in done.stdout, done.stdout + done.stderr
    assert "test_offline_swallows_it" in done.stdout.split("short test summary")[1]
    assert "offline guard (tests/no_autocad.py)" in done.stdout
