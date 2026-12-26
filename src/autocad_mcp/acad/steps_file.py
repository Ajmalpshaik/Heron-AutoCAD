"""A long prepared job on disk: its steps read, their shape checked, their answers compared (#313, D-176).

autocad_play_steps plays a job of any length from a file. This module is the
part of it that needs no AutoCAD and no tool: it reads the file or folder,
says everything that is wrong with the way it is written, fills a step with
the handles an earlier step gave, and compares an answer with what the job
expects.

A steps file is data, never code and never an authority. Nothing in it is
evaluated; a field it does not know is refused, not skipped; and the only
values one step can hand to another are handles and numbers, so a text read
out of a drawing can never end up inside a step's AutoLISP.

The file is a list of steps, one step, or a job:

    {"name": "Plant room", "drawing": "M-101.dwg", "steps": [
      {"name": "post", "tool": "autocad_draw_circle", "args": {"center": [0, 0], "radius": 50}},
      {"tool": "autocad_move_entities", "args": {"handles": ["{{post.handle}}"], "displacement": [100, 0]},
       "expect": {"moved": 1}}]}

A folder is its own .json files in the order a person would number them.
"""

from __future__ import annotations

import hashlib
import json
import math
import re
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from ..core import inputs

MAX_BYTES = 10_000_000  # all the files of a job together
MAX_FILES = 1_000
MAX_STEPS = 5_000
MAX_DEPTH = 40
LONGEST_NAME = 80
STEP_KEYS = ("tool", "args", "arguments", "name", "label", "expect", "note")
JOB_KEYS = ("name", "drawing", "note", "steps")
# {{post.handle}}. AutoCAD's own text codes also use double braces, but with a backslash inside.
_REFERENCE = re.compile(r"\{\{\s*([^{}\\]+?)\s*\}\}")
_FIELD = re.compile(r"\w+(\.\w+)*")
_HANDLE = re.compile(r"[0-9A-Fa-f]{1,16}")


class StepsFileError(Exception):
    """The steps file or folder cannot be read as a job."""


@dataclass
class Step:
    number: int  # in the whole job, from 1
    place: str  # the file it is in
    tool: str = ""
    args: dict[str, Any] = field(default_factory=dict)
    name: str | None = None
    label: str | None = None
    expect: dict[str, Any] | str | None = None

    @property
    def where(self) -> str:
        return f"Step {self.number}{f' {self.name!r}' if self.name else ''} ({self.place})"


@dataclass
class Job:
    name: str
    path: Path
    drawing: str | None
    steps: list[Step]
    fingerprint: str
    wrong: dict[int, str] = field(default_factory=dict)  # by step number: every badly made step, in words
    wanted: dict[int, set[str]] = field(default_factory=dict)  # by step number: the answer fields later steps use
    by_name: dict[str, Step] = field(default_factory=dict)

    @property
    def problems(self) -> list[str]:
        return [self.wrong[number] for number in sorted(self.wrong)]

    def number_of(self, start: str | int) -> int:
        """The number of the step ``start`` names, by its number or its name."""
        text = str(start).strip()
        if text.isdecimal():
            if not 1 <= int(text) <= len(self.steps):
                raise StepsFileError(f"There is no step {text}: this job has steps 1 to {len(self.steps)}.")
            return int(text)
        step = self.by_name.get(text.lower())
        if step is None:
            near = inputs.closest(text, [s.name for s in self.by_name.values() if s.name])
            raise StepsFileError(
                f"There is no step called {inputs.quoted(text)} in this job."
                + (f" Did you mean {near!r}?" if near else " Give a step's name or its number.")
            )
        return step.number


# --- reading -----------------------------------------------------------------------


def read(path: Path) -> Job:
    """The job at ``path``. Raises StepsFileError when it is no job; its badly made steps are in ``wrong``."""
    files = _files(path)
    digest = hashlib.sha256()
    found: list[tuple[str, Any]] = []
    names: list[str] = []
    drawings: dict[str, str] = {}
    room = MAX_BYTES
    for file in files:
        raw = _bytes(file, room)
        room -= len(raw)
        digest.update(file.name.encode("utf-8") + b"\0" + raw + b"\0")
        head, steps = _steps_in(file.name, _parsed(file.name, raw))
        if isinstance(head.get("name"), str) and head["name"].strip():
            names.append(head["name"].strip())
        if isinstance(head.get("drawing"), str) and head["drawing"].strip():
            drawings.setdefault(head["drawing"].strip().lower(), head["drawing"].strip())
        found.extend((file.name, step) for step in steps)
    if len(drawings) > 1:
        raise StepsFileError(f"These steps are for two drawings: {', '.join(sorted(drawings.values()))}. One job works in one drawing.")
    if not found:
        raise StepsFileError(f"{path.name} holds no steps.")
    if len(found) > MAX_STEPS:
        raise StepsFileError(f"{len(found)} steps is more than one job takes (at most {MAX_STEPS}). Split it into several jobs.")
    job = Job(
        name=names[0] if path.is_file() and names else (path.stem if path.is_file() else path.name),
        path=path,
        drawing=next(iter(drawings.values()), None),
        steps=[Step(number, place) for number, (place, _) in enumerate(found, 1)],
        fingerprint=digest.hexdigest(),
    )
    for step, (_, given) in zip(job.steps, found, strict=True):
        wrong = _take(step, given, job)
        if wrong:
            job.wrong[step.number] = f"{step.where} {wrong}"
    for step in job.steps:
        linked = _link(step, job)
        if linked:
            job.wrong[step.number] = f"{step.where} {' It '.join(linked)}"
    return job


def _files(path: Path) -> list[Path]:
    if path.is_dir():
        files = [p for p in path.iterdir() if p.is_file() and p.suffix.lower() == ".json"]
        if not files:
            raise StepsFileError(f"There is no .json file in {path}. A job's folder holds its steps as .json files.")
        if len(files) > MAX_FILES:
            raise StepsFileError(f"{path} holds {len(files)} .json files; a job takes at most {MAX_FILES}.")
        return sorted(files, key=lambda p: _numbered(p.name))
    if not path.is_file():
        raise StepsFileError(f"There is no file or folder at {path}.")
    if path.suffix.lower() != ".json":
        raise StepsFileError(f"{path.name} is not a .json file. Steps are kept as JSON.")
    return [path]


def _numbered(name: str) -> list[tuple[int, int, str]]:
    """2-doors before 10-walls."""
    return [(0, int(part), "") if part.isdecimal() else (1, 0, part) for part in re.split(r"([0-9]+)", name.lower()) if part]


def _bytes(file: Path, room: int) -> bytes:
    try:
        with open(file, "rb") as handle:
            raw = handle.read(room + 1)
    except OSError as exc:
        raise StepsFileError(f"Could not read {file.name}: {exc.strerror or type(exc).__name__}.") from None
    if len(raw) > room:
        raise StepsFileError(f"The steps are too big: a job's files are at most {MAX_BYTES // 1_000_000} MB together. Split the job.")
    return raw


def _parsed(name: str, raw: bytes) -> Any:
    """The file's JSON. What is wrong is said by its place, never by repeating the file."""
    try:
        data = json.loads(raw.decode("utf-8-sig"), object_pairs_hook=_once, parse_constant=_no_constant)
    except StepsFileError as exc:
        raise StepsFileError(f"{name} {exc}") from None
    except RecursionError:
        raise StepsFileError(f"{name} is nested too deep to be a list of steps.") from None
    except UnicodeDecodeError:
        raise StepsFileError(f"{name} is not saved as UTF-8 text.") from None
    except json.JSONDecodeError as exc:
        raise StepsFileError(f"{name} is not valid JSON: {exc.msg} at line {exc.lineno}, column {exc.colno}.") from None
    except ValueError:  # a number of thousands of digits
        raise StepsFileError(f"{name} is not valid JSON.") from None
    level = [data]
    for _ in range(MAX_DEPTH):
        below: list[Any] = []
        for value in level:
            if isinstance(value, float) and not math.isfinite(value):
                raise StepsFileError(f"{name} holds a value that is not a number AutoCAD can take (too big).")
            below.extend(value.values() if isinstance(value, dict) else value if isinstance(value, list) else ())
        if not below:
            return data
        level = below
    raise StepsFileError(f"{name} is nested too deep to be a list of steps.")


def _once(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for key, value in pairs:
        if key in out:
            raise StepsFileError(f"gives {inputs.quoted(key)} twice in one place, so it can be read two ways.")
        out[key] = value
    return out


def _no_constant(word: str) -> Any:
    raise StepsFileError(f"holds {word}, which is not a number AutoCAD can take.")


def _steps_in(name: str, data: Any) -> tuple[dict[str, Any], list[Any]]:
    """(the job's own fields, its steps) of one file."""
    if isinstance(data, list):
        return {}, data
    if isinstance(data, dict) and "steps" in data:
        strange = [key for key in data if key not in JOB_KEYS]
        if strange:
            raise StepsFileError(f"{name}: a job has no {inputs.quoted(strange[0])}. It takes {_listed(JOB_KEYS)}.")
        if not isinstance(data["steps"], list):
            raise StepsFileError(f"{name}: 'steps' must be a list.")
        for key in ("name", "drawing"):
            if not isinstance(data.get(key, ""), str):
                raise StepsFileError(f"{name}: '{key}' must be text.")
        return data, data["steps"]
    if isinstance(data, dict) and "tool" in data:
        return {}, [data]
    raise StepsFileError(f"{name} holds no steps: it must be a list of steps, one step with a 'tool', or an object with 'steps'.")


def _listed(names: tuple[str, ...]) -> str:
    return ", ".join(f"'{name}'" for name in names)


def _take(step: Step, given: Any, job: Job) -> str | None:
    """Fill ``step`` from the file. What is wrong with it, in words after its name, or None."""
    if not isinstance(given, dict):
        return "is not an object with a 'tool'."
    name = given.get("name")
    if name is not None:
        if not isinstance(name, str) or not name.strip() or len(name) > LONGEST_NAME or re.search(r"[{}\\\r\n]", name):
            return f"has a name that cannot be used: a name is text of at most {LONGEST_NAME} characters, with no braces."
        if name.strip().isdecimal():
            return "has a name of only digits, which would be read as a step's number."
        name = name.strip()
        if name.lower() in job.by_name:
            return f"has a name that is already the name of step {job.by_name[name.lower()].number}: {inputs.quoted(name)}."
        step.name = name
        job.by_name[name.lower()] = step
    for key in given:
        if key not in STEP_KEYS:
            near = inputs.closest(key, STEP_KEYS)
            return (
                f"has no {inputs.quoted(key)}: a step takes {_listed(STEP_KEYS)}; every parameter of the tool goes "
                "inside 'args'." + (f" Did you mean '{near}'?" if near else "")
            )
    if "args" in given and "arguments" in given:
        return "gives both 'args' and 'arguments'. Put every parameter in 'args'."
    tool, args = given.get("tool"), given.get("args", given.get("arguments"))
    if not isinstance(tool, str) or not tool.strip():
        return "has no 'tool'. Give the tool's name, e.g. 'autocad_draw_line'."
    if args is not None and not isinstance(args, dict):
        return "has 'args' that are not an object: they must be an object of the tool's parameters."
    expect = given.get("expect")
    if expect is not None and not (isinstance(expect, (dict, str)) and expect):
        return "has an 'expect' that is neither the answer's fields with their values nor a text the answer must hold."
    label = given.get("label")
    step.tool, step.args, step.expect = tool.strip(), args or {}, expect
    step.label = str(label).strip()[:LONGEST_NAME] or None if label is not None else None
    return None


# --- one step using what another gave -------------------------------------------------


def _split(token: str, job: Job) -> tuple[Step | None, str]:
    """(the step, the field) of the inside of a reference: a step's name may hold dots itself."""
    at = len(token)
    while (at := token.rfind(".", 0, at)) > 0:
        step = job.by_name.get(token[:at].strip().lower())
        if step is not None:
            return step, token[at + 1 :].strip()
    return None, ""


def _link(step: Step, job: Job) -> list[str]:
    """Note what ``step`` uses of earlier steps in ``job.wanted``. Returns what cannot work."""
    wrong: list[str] = []
    for text, token in _tokens(step.args):
        shown = inputs.quoted("{{" + token + "}}")
        source, path = _split(token, job)
        if source is None:
            if "." in token:
                wrong.append(f"uses {shown}, but there is no step with that name in this job.")
            continue  # {{NAME}}: a text of the drawing's own, not a reference
        if source.number >= step.number:
            wrong.append(f"uses {shown}, but step {source.number} does not run before it.")
        elif not _FIELD.fullmatch(path):
            wrong.append(f"uses {shown}, which names no field of that step's answer, such as {{{{{source.name}.handle}}}}.")
        elif _kind(path) == "handles" and _REFERENCE.fullmatch(text.strip()) is None:
            wrong.append(f"puts {shown}, a list, inside a text. Use one of them: {{{{{source.name}.{path}.0}}}}.")
        else:
            job.wanted.setdefault(source.number, set()).add(path)
    return wrong


def uses(step: Step, job: Job) -> list[tuple[Step, str]]:
    """Every (earlier step, field of its answer) a step takes a value from."""
    found = [_split(token, job) for _, token in _tokens(step.args)]
    return [(source, path) for source, path in found if source is not None]


def _tokens(value: Any) -> list[tuple[str, str]]:
    """Every (whole text, reference inside it) in a step's arguments."""
    if isinstance(value, str):
        return [(value, match.group(1)) for match in _REFERENCE.finditer(value)]
    items = value.values() if isinstance(value, dict) else value if isinstance(value, list) else ()
    return [found for item in items for found in _tokens(item)]


def fill(value: Any, job: Job, give: Callable[[Step, str], Any]) -> Any:
    """A step's arguments with every reference replaced by ``give(step, field)``.

    A text that is nothing but a reference becomes the value itself (a list
    stays a list); inside a longer text it is written out.
    """
    if isinstance(value, dict):
        return {key: fill(item, job, give) for key, item in value.items()}
    if isinstance(value, list):
        return [fill(item, job, give) for item in value]
    if not isinstance(value, str):
        return value
    whole = _REFERENCE.fullmatch(value.strip())
    if whole:
        source, path = _split(whole.group(1), job)
        return give(source, path) if source else value

    def written(match: re.Match[str]) -> str:
        source, path = _split(match.group(1), job)
        return str(give(source, path)) if source else match.group(0)

    return _REFERENCE.sub(written, value)


def _kind(path: str) -> str:
    """What a field may hand on: "handles", "handle" or "number", from its name."""
    parts = path.split(".")
    word = next((part for part in reversed(parts) if not part.isdecimal()), "").lower()
    if word.endswith("handles") and not parts[-1].isdecimal():
        return "handles"
    return "handle" if word.endswith(("handle", "handles")) else "number"


def sample(step: Step, path: str) -> Any:
    """A value of the right kind, to check a step that uses another one's answer before either has run."""
    return {"handles": ["1F"], "handle": "1F"}.get(_kind(path), 1)


def usable(value: Any, path: str) -> str | None:
    """None when a value may be handed to a later step; else why not. Only handles and numbers may (D-176)."""
    kind = _kind(path)
    if kind == "handles":
        good = isinstance(value, list) and all(isinstance(v, str) and _HANDLE.fullmatch(v) for v in value)
        return None if good else "is not a list of handles"
    if kind == "handle":
        return None if isinstance(value, str) and _HANDLE.fullmatch(value) else "is not a handle"
    number = isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)
    return None if number else "is not a number (only handles and numbers can be handed to another step)"


# --- an answer against what the job expects ---------------------------------------------


def look(answer: Any, path: str) -> Any:
    """The field at ``path`` ("rows.0.handle") of an answer. Raises KeyError when it is not there."""
    for part in path.split("."):
        if isinstance(answer, dict) and part in answer:
            answer = answer[part]
        elif isinstance(answer, list) and part.isdecimal() and int(part) < len(answer):
            answer = answer[int(part)]
        else:
            raise KeyError(path)
    return answer


def compare(answer: Any, text: str, expect: dict[str, Any] | str) -> list[str]:
    """What in an answer is not as the job expects, in words; [] when all of it is."""
    if isinstance(expect, str):
        return [] if expect in text else [f"the answer does not hold {expect[:200]!r}"]
    wrong = []
    for path, wanted in expect.items():
        try:
            got = look(answer, path)
        except KeyError:
            wrong.append(f"the answer has no {inputs.quoted(path)}")
            continue
        if not _same(got, wanted):
            wrong.append(f"{path}: expected {_short(wanted)}, got {_short(got)}")
    return wrong


def _same(got: Any, wanted: Any) -> bool:
    if isinstance(got, bool) or isinstance(wanted, bool):
        return got is wanted
    if isinstance(got, (int, float)) and isinstance(wanted, (int, float)):
        return math.isclose(got, wanted, rel_tol=1e-6, abs_tol=1e-6)
    if isinstance(got, list) and isinstance(wanted, list):
        return len(got) == len(wanted) and all(_same(g, w) for g, w in zip(got, wanted, strict=True))
    if isinstance(got, dict) and isinstance(wanted, dict):
        return got.keys() == wanted.keys() and all(_same(got[key], wanted[key]) for key in wanted)
    return type(got) is type(wanted) and got == wanted


def _short(value: Any) -> str:
    text = repr(value)
    return text if len(text) <= 200 else f"{text[:200]}..."
