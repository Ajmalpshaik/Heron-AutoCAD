"""What was played of a long job, kept on this PC, so it can go on after any stop (#313, D-176).

A job is played in parts, and a part can end without an answer: the chat
cancels the call, the host gives up waiting, the server is closed. So each step
is written down before it is sent and again when it has answered. A step that
began and never answered is then known for what it is: its outcome is unknown,
and it is never sent again by itself.

One small file for each job, in Heron's own folder. It keeps step numbers and
names, the drawing's name, the plain word each step answered with, and the
handles and numbers later steps asked for: never an answer or a parameter.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any

from ..core.folders import heron_local


def record_file(job: Path) -> Path:
    """The record of the job at that path: the same file however the path is written."""
    whole = os.path.normcase(os.path.abspath(job))
    slug = re.sub(r"[^a-z0-9]+", "-", job.stem.lower()).strip("-")[:40] or "job"
    return heron_local() / "played" / f"{slug}-{hashlib.sha256(whole.encode('utf-8')).hexdigest()[:12]}.jsonl"


@dataclass
class Record:
    """How far a job got. Everything here is read back from its file."""

    file: Path
    drawing: str | None = None  # where the last step was played
    fingerprint: str | None = None
    at: str | None = None  # when the last line was written
    last: int = 0  # the last step that answered
    ok: bool = True  # and whether the job could go on after it
    ran: bool = True  # whether that step did its work, so it must not be sent again
    unknown: bool = False  # its outcome is not known
    cut_off: int | None = None  # a step that began and never answered
    played: set[int] = field(default_factory=set)
    kept: dict[str, dict[str, Any]] = field(default_factory=dict)  # by step name: the fields later steps use
    writes: bool = True  # False once a line could not be written

    @property
    def begun(self) -> bool:
        return self.last > 0 or self.cut_off is not None

    def start(self, job: str, fingerprint: str, drawing: str, *, afresh: bool) -> None:
        """A part begins. ``afresh``: from step 1 or in another drawing, so what was kept is of no use."""
        if afresh:
            self.last, self.ok, self.ran, self.unknown, self.cut_off = 0, True, True, False, None
            self.played, self.kept = set(), {}
        self.fingerprint, self.drawing = fingerprint, drawing
        self._write({"job": job, "fingerprint": fingerprint, "drawing": drawing}, afresh=afresh)

    def began(self, number: int, name: str | None) -> None:
        self.cut_off = number
        self._write({"began": number, "name": name})

    def ended(self, number: int, name: str | None, *, ok: bool, ran: bool, unknown: bool, word: str,
              drawing: str | None, kept: dict[str, Any] | None = None) -> None:  # fmt: skip
        line = {"ended": number, "name": name, "ok": ok, "ran": ran, "unknown": unknown, "word": word, "drawing": drawing}
        self._take(line | ({"kept": kept} if kept else {}))
        self._write(line | ({"kept": kept} if kept else {}))

    def _take(self, line: dict[str, Any]) -> None:
        """One line's meaning, whether it was just written or is read back."""
        if "fingerprint" in line:
            self.fingerprint, self.drawing = line["fingerprint"], line.get("drawing")
        elif isinstance(line.get("began"), int):
            self.cut_off = line["began"]
        elif isinstance(line.get("ended"), int):
            self.last, self.cut_off = line["ended"], None
            self.ok, self.ran, self.unknown = (line.get(key) is True for key in ("ok", "ran", "unknown"))
            self.drawing = line.get("drawing") or self.drawing
            if self.ran:
                self.played.add(self.last)
            if isinstance(line.get("name"), str) and isinstance(line.get("kept"), dict):
                self.kept[line["name"].lower()] = line["kept"]

    def _write(self, line: dict[str, Any], *, afresh: bool = False) -> None:
        self.at = datetime.now().isoformat(timespec="seconds")
        try:
            self.file.parent.mkdir(parents=True, exist_ok=True)
            with open(self.file, "w" if afresh else "a", encoding="utf-8") as handle:
                handle.write(json.dumps({"at": self.at, **line}) + "\n")
        except OSError:
            self.writes = False


def load(job: Path) -> Record:
    """How far the job at that path got; an empty record when it never ran. A damaged line is skipped."""
    record = Record(record_file(job))
    try:
        lines = record.file.read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeDecodeError):
        return record
    for text in lines:
        try:
            line = json.loads(text)
        except ValueError:
            continue
        if isinstance(line, dict):
            record.at = line.get("at") if isinstance(line.get("at"), str) else record.at
            record._take(line)
    return record
