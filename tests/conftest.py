"""Shared test settings.

The Heron bridge is switched off for every test unless a test turns it back
on: the offline suites exercise tools against fake COM objects and have no
plug-in to ask. tests/test_gate.py turns it on with a fake bridge.
"""

from __future__ import annotations

import importlib
import importlib.util
import os
import socket
import sys
import warnings
from pathlib import Path

import pytest

# pywin32 installs only on Windows. Off Windows, stand-ins let the offline
# suite collect and run (tests/winstubs/README.md, issue #102); on Windows
# they are never used.
WINSTUBS = Path(__file__).resolve().parent / "winstubs"
if importlib.util.find_spec("pythoncom") is None:
    sys.path.insert(0, str(WINSTUBS))
    importlib.import_module("_ctypes_names")  # the ctypes names message_filter.py needs

# This checkout's own server code. pyproject.toml's pytest `pythonpath` puts it first for the
# tests themselves; script_env() does the same for a script a test starts (#35).
SRC = Path(__file__).resolve().parents[1] / "src"


# ---- a run that stands still in Python's own socketpair (D-179) ---------------
#
# Windows has no socketpair, so Python makes one: it listens on 127.0.0.1, connects to itself and waits in
# accept() with no time limit. Every asyncio event loop starts with one, so the tests make thousands. On
# 2026-12-26 full runs of several sessions stood still for ever in that accept(), each at another test, with no
# Heron code on the stack. The connection had not arrived. WHY Windows lost it is NOT proven: many test runs
# side by side is only what was seen together with it.
#
# So the wait has a limit here, and the pair is then made again on a new port, with a warning in the summary.
# Only the making of the pair is touched, for the tests alone: a wait anywhere else, in Heron or in a test,
# stands still as before and shows with -o faulthandler_timeout=120.
PAIR_WAIT, PAIR_TRIES = 10.0, 3
_Socket = socket.socket


def _pair(wait: float) -> tuple[socket.socket, socket.socket]:
    with _Socket(socket.AF_INET, socket.SOCK_STREAM) as listening:
        listening.bind(("127.0.0.1", 0))
        listening.listen()
        listening.settimeout(wait)
        near = _Socket(socket.AF_INET, socket.SOCK_STREAM)
        try:
            near.setblocking(False)
            try:
                near.connect(listening.getsockname())
            except (BlockingIOError, InterruptedError):
                pass
            near.setblocking(True)
            far, _ = listening.accept()
        except BaseException:
            near.close()
            raise
    far.setblocking(True)
    # As Python does: never a connection of some other program.
    if far.getsockname() != near.getpeername() or near.getsockname() != far.getpeername():
        far.close()
        near.close()
        raise ConnectionError("Unexpected peer connection")
    return far, near


def guarded_socketpair(family=socket.AF_INET, type=socket.SOCK_STREAM, proto=0, *, wait=PAIR_WAIT):  # noqa: A002
    """socket.socketpair with a limit on its wait; anything but the plain kind goes to Python's own."""
    if (family, type, proto) != (socket.AF_INET, socket.SOCK_STREAM, 0):
        return _own_socketpair(family, type, proto)
    for attempt in range(1, PAIR_TRIES + 1):
        try:
            return _pair(wait)
        except TimeoutError:
            warnings.warn(
                f"A local connection never arrived within {wait:g} s (try {attempt} of {PAIR_TRIES}): "
                "Python's socketpair would have waited for ever.",
                RuntimeWarning,
                stacklevel=2,
            )
    raise TimeoutError(f"socketpair: {PAIR_TRIES} local connections in a row never arrived. This is Windows, not the test.")


_own_socketpair = socket.socketpair
if sys.platform == "win32":
    socket.socketpair = guarded_socketpair


def script_env() -> dict[str, str]:
    """The environment for a script a test starts: this checkout's src first, and the stand-ins where pywin32 is missing."""
    env = dict(os.environ)
    first = [str(SRC)] + ([str(WINSTUBS)] if str(WINSTUBS) in sys.path else [])
    env["PYTHONPATH"] = os.pathsep.join(filter(None, [*first, env.get("PYTHONPATH", "")]))
    return env


@pytest.fixture(autouse=True)
def _bridge_off_by_default(monkeypatch, tmp_path):
    monkeypatch.setenv("HERON_AUTOCAD_BRIDGE", "off")
    # Keep audit lines and address files out of the real user profile.
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    # And the plug-in folder (%APPDATA%) away from the real profile too (#134).
    monkeypatch.setenv("APPDATA", str(tmp_path / "Roaming"))
    # Never let an offline test reach a real AutoCAD that happens to be open:
    # the gate's own look at AutoCAD reports "none" (tests/test_gate.py fakes it).
    from autocad_mcp.core import gate
    from autocad_mcp.core.errors import AutocadError

    async def no_autocad():
        raise AutocadError("offline test: no AutoCAD")

    monkeypatch.setattr(gate, "_probe", no_autocad)
    # The drawing a test's _mark() went into is never the next test's (#369).
    for remembered in ("_marked_in", "_open_drawings"):
        monkeypatch.setattr(gate, remembered, None)
