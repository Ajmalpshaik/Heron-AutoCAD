"""No offline test may reach a real AutoCAD, by any road (D-179).

On 2026-12-26 an offline test, meant for a fake drawing, asked the AutoCAD the
owner had open on the same PC. Every road is closed here, where Windows is
asked, below everything a test fakes: a test that fakes the road itself puts
its own function over the guard and works as before.

A closed road raises, and it is written down as well: a tool's own error
handling may turn the error into an answer, so conftest.py fails the test at
its end. Installed once, when conftest.py is loaded, and never taken off
between tests; only a test marked ``live`` lifts it. A Python script a test
starts gets it too (childguard/sitecustomize.py).
"""

from __future__ import annotations

import contextlib
import functools
import os
import re
import sys
import threading
import traceback
from collections.abc import Iterator
from pathlib import Path
from typing import Any

CHILD_FILE = "HERON_TEST_REACHED_FILE"  # where a script a test started writes down what it reached for
TEST_PIPES = "heron.autocad.test."  # what a test calls a pipe of its own; the plug-in's is heron.autocad.<process>
PROGRAMS = ("acad.exe", "accoreconsole.exe", "acadlt.exe")
DRAWINGS = (".dwg", ".dxf", ".dwt", ".dws")
REPO = Path(__file__).resolve().parents[1]

own_autocads: set[int] = set()  # process numbers of the stand-ins a test started itself (fake_autocad.py)
_seen: list[str] = []
_lifted = 0
_installed = False


class ReachedForAutoCAD(AssertionError):
    """An offline test tried to reach a real AutoCAD."""


def reached(road: str) -> None:
    """Refuse that road and write it down, unless a live test is running."""
    if _lifted:
        return
    said = (
        f"The offline guard (tests/no_autocad.py) stopped this test: it reached for a real AutoCAD by {road}. "
        "Nothing was sent. Fake the drawing in the test."
    )
    where = [
        f"{Path(f.filename).name}:{f.lineno} {f.name}"
        for f in traceback.extract_stack()[:-1]
        if Path(f.filename).is_relative_to(REPO) and Path(f.filename).name != "no_autocad.py"
    ]
    line = f"{said} (thread {threading.current_thread().name}; {' > '.join(where[-8:])})"
    child = os.environ.get(CHILD_FILE) if _is_child else None
    if child:
        with open(child, "a", encoding="utf-8") as out:
            out.write(line + "\n")
    else:
        _seen.append(line)
    raise ReachedForAutoCAD(said)


def take(child_file: Path | None = None) -> list[str]:
    """What was reached for since the last time, in this process and in the scripts the test started."""
    found = list(_seen)
    _seen.clear()
    if child_file is not None and child_file.is_file():
        found += child_file.read_text(encoding="utf-8").splitlines()
        child_file.unlink()
    return found


@contextlib.contextmanager
def lifted() -> Iterator[None]:
    """For a test marked live."""
    global _lifted
    _lifted += 1
    try:
        yield
    finally:
        _lifted -= 1


# --- the roads -----------------------------------------------------------------


def _means_autocad(what: Any) -> bool:
    """A program name, a class number or a drawing's path that leads to AutoCAD."""
    if isinstance(what, str):
        return "autocad" in what.lower() or what.lower().endswith(DRAWINGS)
    import pythoncom

    if type(what) is type(pythoncom.IID_IDispatch):
        try:
            return "autocad" in str(pythoncom.ProgIDFromCLSID(what)).lower()
        except Exception:  # noqa: BLE001 - a class with no name
            return False
    return False


def _guarded(module: Any, name: str) -> None:
    """Close ``module.name`` for AutoCAD; anything else goes through."""
    real = getattr(module, name, None)
    if real is None:
        return

    @functools.wraps(real, updated=())
    def guard(*args: Any, **kwargs: Any) -> Any:
        if any(_means_autocad(value) for value in (*args, *kwargs.values())):
            reached(f"{module.__name__}.{name}")
        return real(*args, **kwargs)

    setattr(module, name, guard)


class _RunningObjects:
    """Windows' list of running objects, in which only a test's own stand-ins can be opened."""

    def __init__(self, real: Any) -> None:
        self._real = real

    def __getattr__(self, name: str) -> Any:
        return getattr(self._real, name)

    def EnumRunning(self) -> Any:  # noqa: N802 - pywin32's own name
        reached("Windows' list of running objects (EnumRunning)")
        return self._real.EnumRunning()

    def GetObject(self, moniker: Any) -> Any:  # noqa: N802
        import pythoncom

        name = str(moniker.GetDisplayName(pythoncom.CreateBindCtx(0), None))
        own = re.fullmatch(r"!Heron\.AutoCAD\.(\d+)", name)
        if not (own and int(own[1]) in own_autocads):
            reached(f"Windows' list of running objects ({name.rpartition(chr(92))[2]})")
        return self._real.GetObject(moniker)


def _close_com() -> None:
    import pythoncom
    import win32com.client

    # The names the server uses, then what they are made of: a new road ends in one of these too.
    for name in ("GetActiveObject", "GetObject", "Dispatch", "DispatchEx", "DispatchWithEvents"):
        _guarded(win32com.client, name)
    for name in ("GetActiveObject", "connect", "new", "CoCreateInstance", "CoCreateInstanceEx", "MkParseDisplayName"):
        _guarded(pythoncom, name)
    real_table = getattr(pythoncom, "GetRunningObjectTable", None)
    if real_table is not None:
        pythoncom.GetRunningObjectTable = lambda *args: _RunningObjects(real_table(*args))


def _close_pipes() -> None:
    import win32file
    import win32pipe

    def close(module: Any, name: str) -> None:
        real = getattr(module, name, None)
        if real is None:
            return

        @functools.wraps(real, updated=())
        def guard(path: Any, *args: Any, **kwargs: Any) -> Any:
            pipe = re.match(r"\\\\[^\\]+\\pipe\\(.*)", str(path), re.I | re.S)
            if pipe and not pipe[1].lower().startswith(TEST_PIPES):
                reached(f"the plug-in's pipe ({pipe[1]})")
            return real(path, *args, **kwargs)

        setattr(module, name, guard)

    close(win32file, "CreateFile")
    close(win32file, "CreateFileW")
    close(win32pipe, "WaitNamedPipe")
    close(win32pipe, "CallNamedPipe")


def _real_folders() -> tuple[str, ...]:
    """Heron's own folder in the real profile: the address files, the log, the settings. Asked once, before a
    test moves %LOCALAPPDATA%."""
    roots = {os.environ.get("LOCALAPPDATA") or "", os.path.join(os.path.expanduser("~"), "AppData", "Local")}
    return tuple(sorted({os.path.normcase(os.path.join(root, "Heron", "autocad")) for root in roots if os.path.isabs(root)}))


REAL_FOLDERS = _real_folders()


def _close_files_and_programs(folders: tuple[str, ...]) -> None:
    file_events = {"open", "os.listdir", "os.scandir", "os.remove", "os.rename", "os.mkdir", "os.rmdir"}

    def hook(event: str, args: tuple[Any, ...]) -> None:
        if _lifted:
            return
        if event in file_events:
            for path in args[:2]:
                if isinstance(path, (str, os.PathLike)):
                    full = os.path.normcase(os.fspath(path))
                    if isinstance(full, str) and full.startswith(folders):
                        reached("Heron's own folder in the real profile (the plug-in's address files)")
        elif event == "subprocess.Popen":
            program = args[0] or (args[1] if isinstance(args[1], str) else (args[1] or [""])[0])
            if os.path.basename(str(program).strip().strip('"')).lower().startswith(PROGRAMS):
                reached("starting the AutoCAD program")
        elif event == "os.startfile" and str(args[0]).lower().endswith((*DRAWINGS, *PROGRAMS)):
            reached("opening a drawing in Windows")

    if folders:
        sys.addaudithook(hook)  # cannot be taken off, by a test or by the code it runs


_is_child = False


def install(*, child: bool = False) -> None:
    """Close every road in this process. Safe to call twice."""
    global _installed, _is_child
    if _installed:
        return
    _installed, _is_child = True, child
    _close_com()
    _close_pipes()
    _close_files_and_programs(REAL_FOLDERS)
