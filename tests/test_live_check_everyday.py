"""The rows of live_check_everyday judge right as right and wrong as wrong.

``recordings/everyday.json`` holds what AutoCAD 2027 answered on 2026-12-27, call by call. Each row is played once as
recorded. Then every single value a row read back from the drawing is changed, one at a time: the row has to say no.
"""

from __future__ import annotations

import copy
import json
import zlib
from pathlib import Path
from typing import Any

import pytest
from live_fakes import HELPERS, Sequence, Verdict, load, play, seq
from live_rows import ctx_with

checks = load("live_check_everyday")
lc = load("live_common")
runner = load("live_check")

# Written after the recording: AutoCAD ended before they could be recorded. They join it at their next run.
NOT_RECORDED = {f"CO{n}" for n in range(35, 41)}
CHECKS = {check.row: check for check in checks.CHECKS if check.row not in NOT_RECORDED}
RECORDED = json.loads((Path(__file__).parent / "recordings" / "everyday.json").read_text(encoding="utf-8"))
# What is read together with something the row looks at, and says nothing by itself.
NOT_JUDGED = {("CN3", "EndPoint")}
# CN17 presses Ctrl+Z until the line is gone: gone at the first press is as good as at the second.
EITHER_WAY = {("CN17", "lc.exists", 1), ("CN17", "lc.exists", 4)}


def run(monkeypatch: Any, tmp_path: Path, row: str, recorded: dict[str, list[Any]]) -> Verdict:
    ctx = ctx_with()
    ctx.folder = tmp_path
    left = copy.deepcopy(recorded)

    async def by_hand(_ctx: Any, what: str, _action: Any) -> Any:
        return left[f"by_hand:{what}"].pop(0)

    async def attributes(_handle: str) -> Any:
        return left["attributes_of"].pop(0)

    for told in recorded.get("autocad_create_linetype", []):
        said = lc.parse(told)
        (tmp_path / Path(said["file"]).name).write_text(said["file_text"], encoding="utf-8")

    def opened(**_: Any) -> str:
        ctx.extra.append(left["lc.fresh"].pop(0))
        return ctx.extra[-1]

    def other(folder: str, name: str) -> Path:
        ctx.extra.append(name)
        return tmp_path / folder / name

    answers: dict[str, Any] = {name: seq(*items) for name, items in left.items() if name.startswith(("autocad_", "lc."))}
    answers.update({"lc.in_front": None, "lc.activate": None, "lc.fresh": opened, "lc.other_drawing": other,
                    "lc.close_drawing": lambda name: ctx.extra.remove(name)})
    with monkeypatch.context() as patch:
        patch.setattr(lc, "_by_hand", by_hand)
        patch.setattr(checks, "_attributes_of", attributes)
        verdict = play(patch, CHECKS[row], answers, ctx)
    assert ctx.extra == [], f"{row} left drawings open: {ctx.extra}"
    return verdict


def other_than(value: Any) -> Any:
    if isinstance(value, bool):
        return not value
    if isinstance(value, (int, float)):
        return value + 7
    if isinstance(value, str):
        return value + "?"
    if isinstance(value, list):
        if value and isinstance(value[0], dict) and "kind" in value[0]:
            return []  # what is on a sheet
        return [other_than(v) for v in value]
    return "?" if value is None else {k: other_than(v) for k, v in value.items()}


def read_back() -> list[tuple[str, str, int, Any]]:
    """Every value a row read from the drawing itself: (row, which read, which time, which property or None)."""
    found: list[tuple[str, str, int, Any]] = []
    for row, recorded in RECORDED.items():
        for name, items in recorded.items():
            for n, item in enumerate(items):
                if (row, name, n) in EITHER_WAY:
                    continue
                if name == "lc.read_props":
                    found += [(row, name, n, key) for key in item if (row, key) not in NOT_JUDGED]
                elif name in ("lc.exists", "lc.objects", "lc.by_hand_read", "lc.names_in", "lc.drawing_names", "attributes_of", "lc.layer_property",
                              "lc.has_layer", "lc.block_parts", "lc.table_facts") or (
                        name.startswith("by_hand:read")):
                    found.append((row, name, n, None))
    return found


@pytest.mark.parametrize("row", list(CHECKS))
def test_what_autocad_answered_passes(monkeypatch, tmp_path, row):
    verdict = run(monkeypatch, tmp_path, row, RECORDED[row])
    assert verdict.passed, verdict.evidence


@pytest.mark.parametrize(("row", "name", "n", "key"), read_back())
def test_a_drawing_that_says_otherwise_fails(monkeypatch, tmp_path, row, name, n, key):
    recorded = copy.deepcopy(RECORDED[row])
    if key is None:
        recorded[name][n] = other_than(recorded[name][n])
    else:
        recorded[name][n][key] = other_than(recorded[name][n][key])
    # A wrong value may also stop the row, as when it reads once more than AutoCAD was asked.
    try:
        verdict = run(monkeypatch, tmp_path, row, recorded)
    except (AssertionError, LookupError):
        return
    assert not verdict.passed, f"{row} passed with another {key or name}: {verdict.evidence}"


def test_the_lines_of_a_pdf_are_counted_over_all_its_pages(tmp_path):
    page = b"0.12 0 0 0.12 0 0 cm\nq\n0 0 m\n9921 0 l\n0 0 l W n\n0 0 m\n901 450 l\nS\n9019 6313 m\n9920 6763 l\nS\nQ"
    pdf = tmp_path / "two.pdf"
    pdf.write_bytes(b"".join(b"<<>>\nstream\r\n" + zlib.compress(p) + b"\r\nendstream\n" for p in (page, page.replace(b"\nS\n9019", b"\n9019"))))
    assert checks.pdf_lines(pdf) == 3
    with pytest.raises(lc.Failed):
        checks.pdf_lines(tmp_path / "none.pdf")


def test_the_recording_holds_nothing_of_a_pc():
    words = json.dumps(RECORDED).lower()
    assert "users" not in words and "appdata" not in words and "@" not in words


def test_the_runner_has_every_row_and_what_it_needs():
    assert set(CHECKS) == set(RECORDED) == {f"CN{n}" for n in range(1, 18)} | {f"CO{n}" for n in range(1, 35)} <= {check.row for check in runner.CHECKS}
    assert {check.row for check in checks.CHECKS} == set(CHECKS) | NOT_RECORDED
    assert {check.row for check in checks.CHECKS if check.needs} == {"CN14"} and checks.BY_EYE == {}
    assert all(name[3:] in HELPERS for recorded in RECORDED.values() for name in recorded if name.startswith("lc."))
    assert isinstance(seq(1), Sequence)
