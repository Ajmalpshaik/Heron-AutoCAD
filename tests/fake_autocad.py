"""A stand-in for one AutoCAD, as its own Windows process (tests/test_several_autocads.py, no AutoCAD).

It has what the server looks for: a window of its own, an Automation object that
answers HWND, Documents and SendCommand, and, when asked, the line in Windows'
list of running objects that Heron's plug-in makes on connect (D-164). It prints
its process number once it is ready and goes when its input closes.

    python fake_autocad.py "Drawing1.dwg" listed
"""

from __future__ import annotations

import os
import sys
import threading
import time

import pythoncom
import win32gui
from win32com.server.util import wrap


class Documents:
    _public_methods_ = ["Item"]
    _public_attrs_ = ["Count"]
    Count = 1

    def Item(self, index):  # noqa: N802 - AutoCAD's own name
        raise IndexError(index)


class Application:
    _public_methods_ = ["Ping"]
    _public_attrs_ = ["HWND", "Documents", "Caption"]

    def __init__(self, drawing: str) -> None:
        self.HWND = win32gui.CreateWindowEx(0, "STATIC", "Heron test stand-in", 0, 0, 0, 0, 0, 0, 0, 0, None)
        self.Documents = wrap(Documents())
        self.Caption = drawing

    def Ping(self):  # noqa: N802 - like the rest
        return os.getpid()


def main() -> None:
    drawing, listed = sys.argv[1], "listed" in sys.argv[2:]
    pythoncom.CoInitialize()
    app = wrap(Application(drawing))
    table = pythoncom.GetRunningObjectTable()
    line = None
    if listed:
        moniker = pythoncom.CreateItemMoniker("!", f"Heron.AutoCAD.{os.getpid()}")
        line = table.Register(pythoncom.ROTFLAGS_REGISTRATIONKEEPSALIVE, app, moniker)
    print(os.getpid(), flush=True)

    over = threading.Event()
    threading.Thread(target=lambda: (sys.stdin.read(), over.set()), daemon=True).start()
    until = time.monotonic() + 120  # never left behind, whatever happens to the test
    while not over.is_set() and time.monotonic() < until:
        pythoncom.PumpWaitingMessages()
        time.sleep(0.01)
    if line is not None:
        table.Revoke(line)


if __name__ == "__main__":
    main()
