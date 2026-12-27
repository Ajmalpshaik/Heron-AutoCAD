"""The older rows of live_check_older_vb judge right as right and wrong as wrong.

The recordings are written from the tools' own answer shapes; none of them was taken from a real AutoCAD.
"""

from __future__ import annotations

import copy
import inspect
import json
import re
import tempfile
from pathlib import Path
from typing import Any

import pytest
from live_fakes import Verdict, load, play, seq
from live_rows import BLANK, ctx_with, outline, shots

checks = load("live_check_older_vb")
lc = load("live_common")
compare = load("live_check_compare")
xlsx = checks._read_workbook.__globals__["xlsx"]
runner = load("live_check")

CHECKS = {check.row: check for check in checks.CHECKS}
# What the module itself or another file of the runner asks AutoCAD for: "own.name" in a recording stands in for it.
OWN = ("model_objects", "layer_handle", "build", "_sheet", "_publish", "_drop_sheets", "_pdf_sheets", "small_plan", "attributes",
       "on_layers", "one_way")


def made(operations, **_):
    return {"created": len(operations), "handles": [f"H{n}" for n in range(len(operations))]}


def refused(words):
    return f"REFUSED - nothing was changed.\n\nError: {words}"


def run(monkeypatch: Any, row: str, answers: Any, **padlocks: Any) -> Verdict:
    """One row against its recording; the drawings it opens have to be closed again."""
    ctx = ctx_with(**padlocks)
    if callable(answers):
        answers = answers(ctx)
    own = {key[4:]: value for key, value in answers.items() if key.startswith("own.")}
    answers = {key: value for key, value in answers.items() if not key.startswith("own.")}
    assert set(own) <= set(OWN), set(own) - set(OWN)

    def stand_in(name: str) -> Any:
        given = own.get(name)
        left = list(given.items) if type(given).__name__ == "Sequence" else None

        def answer(*args: Any, **kwargs: Any) -> Any:
            assert name in own, f"the check called {name}, which the recording does not cover"
            value = left.pop(0) if left is not None else given
            if isinstance(value, Exception):
                raise value
            return value(*[a for a in args if a is not ctx], **kwargs) if callable(value) else value

        async def later(*args: Any, **kwargs: Any) -> Any:
            value = answer(*args, **kwargs)
            return await value if inspect.isawaitable(value) else value

        return answer if name == "_pdf_sheets" else later

    with tempfile.TemporaryDirectory() as folder, monkeypatch.context() as patch:
        ctx.folder = Path(folder)

        def fresh(name: str | None = None, check: bool = True) -> str:
            if name:
                (ctx.folder / name).write_bytes(b"dwg")
            ctx.extra.append(Path(name).name if name else f"Drawing{len(ctx.extra) + 2}.dwg")
            return ctx.extra[-1]

        def other(folder: str, name: str = "other.dwg") -> Path:
            (ctx.folder / folder).mkdir(parents=True, exist_ok=True)
            fresh(f"{folder}/{name}")
            return ctx.folder / folder / name

        def opened(path: Path) -> str:
            assert Path(path).is_file(), f"{path} was opened and is not there"
            ctx.extra.append(Path(path).name)
            return ctx.extra[-1]

        for name in OWN:
            patch.setattr(checks, name, stand_in(name))
        patch.setattr(compare, "one_way", checks.one_way)  # both_ways asks through its own file
        base = {"lc.in_front": None, "lc.fresh": fresh, "lc.other_drawing": other, "lc.open_drawing": opened,
                "lc.close_drawing": lambda name: ctx.extra.remove(name), "lc.save_active": None, "lc.settle": None,
                "autocad_batch_draw": made}
        patch.setattr(lc, "recheck", _nothing)  # not one a recording can hold
        verdict = play(patch, CHECKS[row], {**base, **answers}, ctx)
    assert ctx.extra == [], f"{row} left drawings open: {ctx.extra}"
    return verdict


async def _nothing(*_: Any) -> dict[str, Any]:
    return {}


# -- the recordings -----------------------------------------------------------

PARTS = [{"picture": n + 2, "part": p, "corner1": [n, 0], "corner2": [n + 1, 1]}
         for n, p in enumerate(("top left", "top right", "bottom left", "bottom right"))]
PLAN_SHOT = outline(4, 3, 24, 18)  # 4 to 3, as the 4000 x 3000 rectangle from above
FULL = outline(1, 1, 38, 22, filled=True)
FRAME = outline(1, 1, 38, 22)
A1 = {"plotted": {"min": [0, 0], "max": [841, 594], "width": 841, "height": 594}, "pixels": [1600, 1200], "smallest_clear_text": 3.1}


def previews(*given):
    """One answer a call, whatever is asked."""
    return seq(*[lambda answer=answer, **_: answer for answer in given])


def bd3(iso=None, top=None, views=None):
    return {
        "autocad_set_3d_view": {"ok": True},
        "lc.view": views or seq({"VIEWDIR": [-1, -1, 1]}, {"VIEWDIR": [-1, -1, 1]}, {"VIEWDIR": [0, 0, 1]}, {"VIEWDIR": [0, 0, 1]}),
        "autocad_preview": previews(iso or shots(*[PLAN_SHOT] * 5, detail=PARTS, view_note="taken from plan"),
                                    top or shots(*[PLAN_SHOT] * 5, detail=PARTS)),
    }


def am7(whole=None, one=None, small=None):
    return {
        "autocad_get_variable": lambda name: {"value": 2.5},
        "autocad_preview": previews(
            whole or shots(*[FRAME] * 5, **A1, detail=PARTS, detail_smallest_clear_text=1.6,
                           detail_added="A whole sheet: text under about 3.1 ... (TEXTSIZE) is 2.5, so four close-ups were added."),
            one or shots(FRAME, **A1, tip="Text under about 3.1 does not read"),
            small or shots(FRAME, plotted={"width": 200, "height": 150})),
    }


def af22(**change):
    good = {
        "own._sheet": {"created": True}, "autocad_draw_rectangle": {"handle": "F"}, "lc.by_hand_variable": "LC-TALL",
        "autocad_create_layout": {"created": True, "layout": "LC-AF22"},
        "autocad_preview": shots(outline(2, 2, 6, 20), layout="LC-AF22"),
        "autocad_export": {"exported": True, "layout": "LC-AF22"},
        "own._pdf_sheets": (1, [(2384, 1684)]),
    }
    return {**good, **change}


def part(layer="M-COND-DET", colour=256):
    return {"ObjectName": "AcDbPolyline", "Layer": layer, "Color": colour}


def af24(**change):
    good = {
        "autocad_create_layer": {"created": True}, "autocad_make_block": {"created": True, "handle": "B1"},
        "lc.block_parts": [part(), part()], "lc.layer_property": 3, "lc.exists": True,
        "autocad_preview": shots(outline(3, 8, 35, 10)),
    }
    return {**good, **change}


def bd5(first=None, **dry):
    listed = {"source_objects": [{"handle": "2B", "type": "AcDbBlockReference", "layer": "M-EQPM"}], "dry_run": True, **dry}
    refusal = first or refused("In pump-room.dwg, 1F (AcDbLayerTableRecord) is not a drawn object (a layer ...). Nothing was copied.")
    return {"own.build": ["", "2b"], "own.layer_handle": "1F", "lc.objects": 0,
            "autocad_copy_from_drawing": lambda handles, **asked: listed if asked.get("dry_run") else refusal}


FOLDER = {"own._sheet": {"created": True}, "lc.by_hand_text": "T", "lc.by_hand_variable": "S1", "own._drop_sheets": None}


def af13(said="'D:/x/M-2.dwg' is open in AutoCAD with unsaved changes; save it first", **change):
    return {**FOLDER, "lc.file_stamp": (1, 1.0), "autocad_publish_pdf": refused(f"Nothing was published: {said}."), **change}


def writes_a_pdf(said):
    """A refusal that leaves a PDF behind all the same."""
    def answer(path, **_):
        Path(path).write_bytes(b"%PDF")
        return refused(said)

    return answer


def missing(xref, **change):
    said = f"Nothing was published: 'D:/x/M-1.dwg' attaches '{xref}', which cannot be found, so its sheets would print without them."
    return {**FOLDER, "autocad_attach_xref": {"handle": "X"}, "autocad_publish_pdf": refused(said),
            "own._publish": {"pages": [{"drawing": "M-1.dwg", "layout": "S1"}]}, "own._pdf_sheets": (1, []), **change}


class Drawing:
    """A drawing that is written to and taken back: what the rows about one write both ways look at.

    ``wrong`` names what goes wrong: "com" writes another value over COM, "all" writes to every block, "undo" needs a
    second Ctrl+Z after the plug-in, "text" answers otherwise over COM, "dry" writes in a dry run over COM, "silent" the plug-in
    is never asked.
    """

    def __init__(self, ctx: Any, state: dict[str, Any], wrong: str = "", name: str = "plan.dwg") -> None:
        self.ctx, self.state, self.wrong, self.name = ctx, state, wrong, name
        self.steps: list[Any] = []

    async def one_way(self, call: Any, com: bool) -> Any:
        self.com = com
        text = lc.body(await call())
        found = json.loads(text)
        if com and self.wrong == "text":
            found["changed"] = found.get("changed", 0) + 1
        operations = [] if com or self.wrong == "silent" else ["block_attributes", "write_attributes", "layer_objects", "merge_layers"]
        return compare.Way(text=json.dumps(found), ran=[compare.Asked(o, answer={}) for o in operations],
                           turned_away=int(com), selections=int(com), logged=operations)

    def keep(self, state: dict[str, Any]) -> None:
        self.steps.append(self.state)
        self.state = state
        if self.wrong == "undo" and not self.com:
            self.steps.append(state)
        if self.com:
            self.steps.append(state)  # the empty step of a selection

    def undo(self) -> None:
        self.state = self.steps.pop()

    def write(self, cells: dict[tuple[str, str], str], dry: bool) -> dict[str, Any]:
        changes = [{"handle": h, "tag": tag, "old": self.state[h][tag], "new": new} for (h, tag), new in cells.items()]
        if not dry or (self.wrong == "dry" and self.com):
            after = copy.deepcopy(self.state)
            for (handle, tag), new in cells.items():
                after[handle][tag] = "?" if self.wrong == "com" and self.com else new
            if self.wrong == "all":
                after[next(iter(after))]["TAG"] = "?"
            self.keep(after)
        return {"changed": 0 if dry else len(changes), "changes": changes}

    def set_attributes(self, values: dict[str, str], block_name: str, dry_run: bool = False) -> dict[str, Any]:
        return self.write({(h, "REV"): values["REV"] for h, tags in self.state.items() if "REV" in tags}, dry_run)

    def export(self) -> dict[str, Any]:
        tags = list(dict.fromkeys(tag for one in self.state.values() for tag in one))
        rows = [["Handle", "Block", "Layout", *tags], *(
            [h.upper(), "LC-CAMERA", "Model", *(one.get(tag, "") for tag in tags)] for h, one in self.state.items())]
        path = Path(self.ctx.folder) / f"{Path(self.name).stem} - attributes - 2026-12-27.xlsx"
        path.write_bytes(xlsx.write([("Attributes", rows, None), ("As exported", rows, None), ("Read me", [["How"]], None)]))
        return {"saved": str(path)}

    def apply(self, path: str, dry_run: bool = False) -> dict[str, Any]:
        """As the real tool: its own reader and its own rules decide what is written."""
        sheet = checks.attribute_sheet.attribute_sheet
        refs = [{"handle": h.upper(), "block": "LC-CAMERA", "layout": "Model", "attributes": one} for h, one in self.state.items()]
        plan = sheet.plan(*sheet.read_workbook(Path(path).read_bytes()), refs)
        named = {h.upper(): h for h in self.state}
        out = self.write({(named[c["handle"]], c["tag"]): c["new"] for c in plan["changes"]}, dry_run)
        return {**plan, "changed": out["changed"], "would_change": len(plan["changes"]), "failed": []}

    def merge(self, **_: Any) -> dict[str, Any]:
        after = {"objects": {"LC-NEW": 11}, "layers": ["LC-NEW"], "locked": [], "current": "LC-NEW"}
        if self.wrong == "all":
            after["current"] = "LC-OLD-B"
        self.keep(after)
        return {"moved": 8, "removed": ["LC-OLD-A", "LC-OLD-B"], "kept": []}

    def answers(self) -> dict[str, Any]:
        handles = ["", *self.state]
        return {
            "own.one_way": self.one_way, "lc.by_hand_undo": self.undo, "own.build": handles,
            "own.small_plan": lambda name=None: self.opened(name),
            "own.attributes": lambda handle: {"listed": {tag: {"text": t} for tag, t in self.state[handle].items()}},
            "own.on_layers": lambda: self.state, "lc.by_hand_current_layer": None, "lc.by_hand_lock": None,
            "autocad_set_attributes": self.set_attributes, "autocad_export_attribute_sheet": self.export,
            "autocad_apply_attribute_sheet": self.apply, "autocad_merge_layers": self.merge,
        }

    def opened(self, name: str | None) -> list[str]:
        """The handles of the small plan in its own order: two valves and two title blocks are looked at."""
        self.ctx.extra.append(name or "Drawing9.dwg")
        order = [f"X{n}" for n in range(21)]
        order[9], order[10], order[-4], order[-2] = "a1", "a2", "b1", "b2"
        return order


PLAN = {"a1": {"TAG": "V-1", "SIZE": "DN50"}, "a2": {"TAG": "V-2", "SIZE": "DN50"},
        "b1": {"SHEET_NO": "M-101", "REV": "A"}, "b2": {"SHEET_NO": "M-102", "REV": "A"}}


def plan(wrong=""):
    return lambda ctx: Drawing(ctx, copy.deepcopy(PLAN), wrong).answers()


def merged(wrong="", **change):
    return lambda ctx: {**Drawing(ctx, copy.deepcopy(checks.OLD_LAYERS), wrong).answers(), **change}


def cameras(name="Y1-cameras.dwg", tags=("0050", "0051", "0052"), **change):
    def answers(ctx):
        blocks = {f"c{n}": {"TAG": tag, "SIZE": "S"} for n, tag in enumerate(tags)}
        fake = Drawing(ctx, blocks, name=name)
        return {**fake.answers(), "own.build": ["", "c0", "c1", "c2"], **change}

    return answers


def titles(answer=lambda out: out, **change):
    """Y7's three title blocks; ``answer`` spoils what the tool says."""
    def answers(ctx):
        fake = Drawing(ctx, {f"t{n}": {"SCALE": "1:50", "DATE": "2026-01-01"} for n in range(3)})
        fake.com = False
        return {**fake.answers(), "autocad_apply_attribute_sheet": lambda **asked: answer(fake.apply(**asked)), **change}

    return answers


def numbers_written(out):
    """Excel's own number written into the drawing, as before the guard."""
    moved = [{"handle": c["handle"], "tag": c["tag"], "new": c["read"]} for c in out["excel_converted"]]
    return {**out, "excel_converted": [], "changes": [*out["changes"], *moved]}


GOOD: dict[str, Any] = {
    "BD3": bd3(),
    "BD5": bd5(),
    "AM1": {"autocad_preview": shots(FULL, **A1)},
    "AM7": am7(),
    "AF22": af22(),
    "AF24": af24(),
    "AF13": af13(),
    "AF14": missing("ARCH-PLAN", autocad_manage_xref={"action": "unload"}),
    "AF18": missing("ARCH-PLAN|SURVEY"),
    "BE4": plan(),
    "BE5": plan(),
    "BJ2": merged(),
    "BJ3": merged(),
    "BK1": plan(),
    "BK3": plan(),
    "Y1": cameras(),
    "Y7": titles(),
}

BAD: list[tuple[str, Any, str]] = [
    ("BD3", bd3(iso=shots(PLAN_SHOT, detail_skipped="not a plan view")), "1 pictures"),
    ("BD3", bd3(iso=shots(*[PLAN_SHOT] * 5, detail=PARTS)), "view_note"),
    ("BD3", bd3(iso=shots(*[outline(4, 8, 30, 8)] * 5, detail=PARTS, view_note="taken from plan")), "not seen from above"),
    ("BD3", bd3(views=seq({"VIEWDIR": [-1, -1, 1]}, {"VIEWDIR": [0, 0, 1]})), "the screen looked"),
    ("BD5", bd5(first={"copied": 1, "handles": ["9"]}), "expected a refusal"),
    ("BD5", bd5(source_objects=[{"handle": "2B", "type": "AcDbLine", "layer": "0"}]), "source_objects"),
    ("BD5", {**bd5(), "lc.objects": 1}, "copied"),
    ("AM1", {"autocad_preview": shots(FRAME, **A1)}, "the frame and not what is in it"),
    ("AM1", {"autocad_preview": shots(FULL, **{**A1, "plotted": {"width": 100841, "height": 594}})}, "841 x 594"),
    ("AM7", am7(whole=shots(FRAME, **A1)), "1 pictures"),
    ("AM7", am7(whole=shots(FRAME, FRAME, BLANK, FRAME, FRAME, **A1, detail_added="A whole sheet (TEXTSIZE)")), "one colour"),
    ("AM7", am7(one=shots(FRAME, **A1)), "tip"),
    ("AM7", am7(small=shots(*[FRAME] * 5, detail_added="A whole sheet")), "200 x 150"),
    ("AF22", af22(autocad_preview=shots(outline(2, 2, 6, 20), layout="LC-WIDE")), "LC-WIDE"),
    ("AF22", af22(autocad_preview=shots(outline(2, 2, 30, 8), layout="LC-AF22")), "the sheet before it"),
    ("AF22", af22(**{"own._pdf_sheets": (1, [(1191, 842)])}), "not an A1"),
    ("AF24", af24(**{"lc.block_parts": [part(), part(layer="0")]}), "not on M-COND-DET"),
    ("AF24", af24(**{"lc.block_parts": [part(), part(colour=8)]}), "by layer"),
    ("AF24", af24(**{"lc.layer_property": 7}), "not green"),
    ("AF13", af13("'D:/x/M-1.dwg' is open in AutoCAD with unsaved changes"), "M-2.dwg"),
    ("AF13", af13(autocad_publish_pdf=writes_a_pdf("'M-2.dwg' is open with unsaved changes")), "a PDF was written"),
    ("AF14", missing("SOMETHING"), "ARCH-PLAN"),
    ("AF14", missing("ARCH-PLAN", autocad_manage_xref={}, **{"own._publish": lc.Failed("cannot be found")}), "cannot be found"),
    ("AF18", missing("ARCH-PLAN"), "ARCH-PLAN|SURVEY"),
    ("AF18", missing("ARCH-PLAN|SURVEY", **{"own._pdf_sheets": (2, [])}), "one sheet"),
    ("BE4", plan("dry"), "the dry run changed the drawing"),
    ("BE4", plan("text"), "differs"),
    ("BE5", plan("all"), "the drawing has"),
    ("BE5", plan("dry"), "the dry run changed the drawing"),
    ("BJ2", merged("text"), "differs"),
    ("BJ2", merged("undo"), "after 1 Ctrl+Z"),
    ("BJ3", merged("all"), "the merge says"),
    ("BJ3", merged("undo"), "after one Ctrl+Z"),
    ("BK1", plan("com"), "over COM"),
    ("BK1", plan("undo"), "after 1 Ctrl+Z"),
    ("BK3", plan("com"), "over COM"),
    ("BK3", plan("all"), "with the plug-in"),
    ("Y1", cameras(tags=("50", "51", "52")), "the tags read"),
    ("Y1", cameras(name="other.dwg"), "it was written as"),
    ("Y7", titles(numbers_written), "excel_converted"),
    ("Y7", titles(lambda out: {**out, "other_block": []}), "other_block"),
    ("Y7", titles(lambda out: {**out, "changed": 3}), "written"),
]

NOT_RUN: list[tuple[str, Any, str]] = [
    ("BE4", plan("silent"), "never asked the plug-in"),
    ("BK1", plan("silent"), "never asked the plug-in"),
    ("BJ3", merged(**{"own.on_layers": {"objects": {}}}), "not as it was meant"),
]


@pytest.mark.parametrize("row", sorted(GOOD))
def test_a_right_drawing_passes(monkeypatch, row):
    verdict = run(monkeypatch, row, GOOD[row])
    assert verdict.passed, verdict.evidence
    assert not re.search(r"[A-Za-z]:[\\/]", verdict.evidence), f"a folder of this PC is in the evidence: {verdict.evidence}"


@pytest.mark.parametrize(("row", "answers", "words"), BAD, ids=[f"{row}-{n}" for n, (row, _, _) in enumerate(BAD)])
def test_a_wrong_drawing_fails(monkeypatch, row, answers, words):
    verdict = run(monkeypatch, row, answers)
    assert not verdict.passed and not verdict.refused, verdict.evidence
    assert words in verdict.evidence, verdict.evidence


@pytest.mark.parametrize(("row", "answers", "words"), NOT_RUN, ids=[f"{row}-{n}" for n, (row, _, _) in enumerate(NOT_RUN)])
def test_an_instrument_that_sees_nothing_is_not_a_fail(monkeypatch, row, answers, words):
    verdict = run(monkeypatch, row, answers)
    assert verdict.refused and words in verdict.evidence, verdict.evidence


def test_every_row_is_played_both_ways():
    assert set(GOOD) == set(CHECKS)
    assert {row for row, _, _ in BAD} == set(CHECKS)


def test_the_runner_has_them_and_no_reason_against_them():
    assert checks in runner.MODULES
    assert not set(CHECKS) & set(runner.BY_EYE)


def test_ink_inside_leaves_the_frame_out():
    assert checks.ink_inside(FRAME) == 0
    assert checks.ink_inside(outline(9, 5, 20, 12)) == 0  # wherever the frame is in the picture
    assert checks.ink_inside(BLANK) == 0
    assert checks.ink_inside(FULL) > 100
