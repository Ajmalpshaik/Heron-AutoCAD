"""Run by Python at start-up in every Python script a test starts: tests/no_autocad.py closes the roads there too."""

import importlib.util
import os
import sys
from pathlib import Path

if os.environ.get("HERON_TEST_REACHED_FILE"):
    if importlib.util.find_spec("_ctypes_names"):  # off Windows: tests/winstubs is on the path
        importlib.import_module("_ctypes_names")
    if importlib.util.find_spec("pythoncom"):  # without pywin32 there is no road
        _spec = importlib.util.spec_from_file_location("no_autocad", Path(__file__).resolve().parents[1] / "no_autocad.py")
        _guard = importlib.util.module_from_spec(_spec)
        sys.modules["no_autocad"] = _guard
        _spec.loader.exec_module(_guard)
        _guard.install(child=True)
