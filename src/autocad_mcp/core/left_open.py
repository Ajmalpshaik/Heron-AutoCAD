"""A command left waiting is ended by Heron itself (D-210, #468).

AutoCAD's ``SendCommand`` does not come back while the command it typed waits for a
click or an answer, and AutoCAD refuses every other call meanwhile. Nobody may be there
to press Esc, so a thread beside the call presses it, through the plug-in, whose pipe
still answers.

It never ends work that is going on. The plug-in does an operation only when AutoCAD is
idle: inside a command that is so only while it waits for somebody. So a small read that
is answered at once, twice, with the same command open, says that AutoCAD waits; one that
is not answered says that it works (measured in AutoCAD 2027, 2026-12-27).
"""

from __future__ import annotations

import threading
from typing import Any

from . import gate
from .errors import AutocadError

# How long a typed command has before the first look, the time between looks, and how long one look waits.
GRACE = 3.0
EVERY = 1.0
LOOK_WAIT = 2.0
# How long the call waits for the thread once AutoCAD came back: a line it typed must be in before the next one.
CLOSING_WAIT = 25.0
# AutoCAD's Esc, twice, then a harmless expression: the Enter typed after the line would repeat the last command.
ESC_LINE = "\x03\x03(princ)"

WAITED = (
    "Outcome unknown: AutoCAD was left waiting in {command} for an answer or a click, and nobody gave one, so Heron "
    "pressed Esc. That command did not finish; what was done before it is in the drawing. Look at the drawing before "
    "doing it again."
)


class LeftWaiting(AutocadError):
    """AutoCAD waited for somebody inside ``command``, and Heron ended it."""

    def __init__(self, command: str) -> None:
        super().__init__(WAITED.format(command=command))
        self.command = command


class _Guard(threading.Thread):
    def __init__(self, bridge: Any, job: str) -> None:
        super().__init__(name="heron-left-open", daemon=True)
        self._bridge, self._job = bridge, job
        self.came_back = threading.Event()
        self.ended = ""

    def run(self) -> None:
        wait, before = GRACE, ""
        while not self.came_back.wait(wait):
            wait = EVERY
            command = self._waiting_in()
            if command and command == before and not self.came_back.is_set():
                if not self._bridge.send_quiet(self._job, [ESC_LINE]):
                    return  # stopped by the modeller, or a job that may not type: never tried again
                self.ended = command
                before = ""
                continue
            before = command

    def _waiting_in(self) -> str:
        """The command AutoCAD waits in, or "" when it works, is in none, or cannot be asked."""
        known, command = self._bridge.current_command()
        if not known or not command:
            return ""
        try:
            self._bridge.run(self._job, "current_view", {}, LOOK_WAIT)
        except gate.BridgeRefused:
            return ""
        except AutocadError as exc:
            if str(exc).startswith("Outcome unknown"):
                return ""  # no answer: AutoCAD is working
        return command if self._bridge.current_command() == (True, command) else ""


def type_in(doc: Any, text: str, *, for_the_modeller: bool = False) -> None:
    """``doc.SendCommand(text)`` that cannot leave AutoCAD waiting. Raises LeftWaiting when it did.

    ``for_the_modeller``: somebody was asked to click or type, so waiting is right and nothing is ended.
    Without the plug-in in this job there is no way to press Esc, and it is a plain SendCommand.
    """
    held = None if for_the_modeller else gate.job_with_plugin()
    if held is None:
        doc.SendCommand(text)
        return
    guard = _Guard(*held)
    guard.start()
    try:
        doc.SendCommand(text)
    finally:
        guard.came_back.set()
        guard.join(CLOSING_WAIT)
    if guard.ended:
        raise LeftWaiting(guard.ended)
