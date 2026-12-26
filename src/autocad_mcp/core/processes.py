"""What Windows says about a process: when it was made, its program, run as Administrator (D-164).

Heron's plug-in leaves an address file named by AutoCAD's process number. An
AutoCAD that crashed never deletes it, and Windows gives the number out again,
to any program: the file then reads as one more AutoCAD connected to Heron. So
a number alone is never enough to say "that AutoCAD".

Everything here answers None for "cannot tell" (Windows refused, or this is not
Windows), and None is never taken as gone or as another process.
"""

from __future__ import annotations

import ctypes
import re
import sys
from datetime import datetime, timezone
from typing import Any

_QUERY_LIMITED = 0x1000  # PROCESS_QUERY_LIMITED_INFORMATION
_PER_SECOND = 10_000_000  # Windows counts in tenths of a microsecond, from 1601
_EPOCH = datetime(1601, 1, 1, tzinfo=timezone.utc)
_SLACK = 2 * _PER_SECOND


def _kernel32() -> Any:
    from ctypes import wintypes

    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.OpenProcess.argtypes = (wintypes.DWORD, wintypes.BOOL, wintypes.DWORD)
    kernel32.OpenProcess.restype = wintypes.HANDLE
    kernel32.CloseHandle.argtypes = (wintypes.HANDLE,)
    kernel32.GetProcessTimes.argtypes = (wintypes.HANDLE, *(ctypes.POINTER(ctypes.c_ulonglong),) * 4)
    kernel32.QueryFullProcessImageNameW.argtypes = (
        wintypes.HANDLE, wintypes.DWORD, wintypes.LPWSTR, ctypes.POINTER(wintypes.DWORD),
    )  # fmt: skip
    return kernel32


def _ask(pid: int, question: Any) -> Any:
    """question(kernel32, an open handle to the process), or None when it cannot be opened."""
    if sys.platform != "win32":
        return None
    try:
        kernel32 = _kernel32()
        handle = kernel32.OpenProcess(_QUERY_LIMITED, False, pid)
        if not handle:
            return None
        try:
            return question(kernel32, handle)
        finally:
            kernel32.CloseHandle(handle)
    except (OSError, AttributeError, ValueError, ctypes.ArgumentError):
        return None


def created(pid: int) -> int | None:
    """When this process was made, in Windows' own count (a FILETIME): the same number for as long as it lives."""

    def question(kernel32: Any, handle: Any) -> int | None:
        times = [ctypes.c_ulonglong() for _ in range(4)]
        return times[0].value if kernel32.GetProcessTimes(handle, *map(ctypes.byref, times)) else None

    return _ask(pid, question)


def program(pid: int) -> str | None:
    """The file name of the program it runs, in small letters: "acad.exe"."""

    def question(kernel32: Any, handle: Any) -> str | None:
        size = ctypes.c_ulong(32768)
        path = ctypes.create_unicode_buffer(size.value)
        if not kernel32.QueryFullProcessImageNameW(handle, 0, path, ctypes.byref(size)):
            return None
        return path.value.replace("/", "\\").rsplit("\\", 1)[-1].lower() or None

    return _ask(pid, question)


def elevated() -> bool | None:
    """Does this server run as Administrator? Windows keeps such a program and a normal one apart."""
    try:
        return bool(ctypes.windll.shell32.IsUserAnAdmin()) if sys.platform == "win32" else None
    except (OSError, AttributeError):
        return None


def _in_windows_count(stamp: Any) -> int | None:
    """An address file's startedAt (UTC, to the second) in Windows' own count."""
    found = re.match(r"(\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d)(?:\.\d+)?Z$", str(stamp or ""))
    if not found:
        return None
    try:
        at = datetime.strptime(found.group(1), "%Y-%m-%dT%H:%M:%S").replace(tzinfo=timezone.utc)
    except ValueError:
        return None
    return round((at - _EPOCH).total_seconds()) * _PER_SECOND


def is_another(pid: int, address: dict[str, Any]) -> bool:
    """True only when the process with this number is surely not the AutoCAD that wrote this address file.

    A plug-in after 1.10.0 writes when its process was made: another moment is
    another process. An older one writes only when Heron was pressed, and a
    process made after that cannot have written it. A PC's clock put back can
    look the same, so for those the program must also not be AutoCAD.
    """
    now = created(pid)
    if now is None:
        return False
    written = address.get("processCreated")
    if isinstance(written, int) and not isinstance(written, bool):
        return now != written
    pressed = _in_windows_count(address.get("startedAt"))
    if pressed is None or now <= pressed + _SLACK:
        return False
    name = program(pid)
    return name is not None and not name.startswith("acad")
