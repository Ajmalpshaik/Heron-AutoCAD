"""The older rows of live_check_older_vb judge right as right and wrong as wrong.

The recordings are written from the tools' own answer shapes; none of them was taken from a real AutoCAD.
"""

from __future__ import annotations

import asyncio
import base64
import copy
import inspect
import json
import re
import tempfile
from pathlib import Path
from typing import Any

import pytest
from live_fakes import Verdict, load, play, seq
from live_rows import BLANK, ctx_with, outline, png, shots

from autocad_mcp.core import gate

checks = load("live_check_older_vb")
lc = load("live_common")
compare = load("live_check_compare")
xlsx = checks._read_workbook.__globals__["xlsx"]
runner = load("live_check")

CHECKS = {check.row: check for check in checks.CHECKS}
# What the module itself or another file of the runner asks AutoCAD for: "own.name" in a recording stands in for it.
OWN = ("model_objects", "layer_handle", "build", "_sheet", "_publish", "_drop_sheets", "_pdf_sheets", "small_plan", "attributes",
       "on_layers", "one_way", "two_pages", "_paper_limits",
       "_l_outline", "block_segments", "_inch_drawing", "_limits", "_printed", "_changed_dynamic_block", "_true_colour_layer")


def made(operations, **_):
    return {"created": len(operations), "handles": [f"H{n}" for n in range(len(operations))]}


def refused(words):
    return f"REFUSED - nothing was changed.\n\nError: {words}"


def run(monkeypatch: Any, row: str, answers: Any, **padlocks: Any) -> Verdict:
    """One row against its recording; the drawings it opens have to be closed again."""
    ctx = ctx_with(**padlocks)
    with tempfile.TemporaryDirectory() as folder:
        ctx.folder = Path(folder)
        return _run(monkeypatch, row, answers(ctx) if callable(answers) else answers, ctx)


def _run(monkeypatch: Any, row: str, answers: dict[str, Any], ctx: Any) -> Verdict:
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

    with monkeypatch.context() as patch:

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


MARGIN = [5.0, 7.0]
SETTINGS = {"PDFIMPORTFILTER": 0, "PDFIMPORTMODE": 6, "FILEDIA": 1, "OSMODE": 4133, "AUNITS": 1, "ANGBASE": 90, "ANGDIR": 1, "CMDACTIVE": 0}


class Pdf:
    """PDF Import into a drawing. ``unit``: what a millimetre of paper becomes; ``wrong`` spoils one thing."""

    def __init__(self, ctx: Any, wrong: str = "", unit: float = 0.5) -> None:
        self.ctx, self.wrong, self.unit = ctx, wrong, unit
        self.variables, self.objects, self.layers = dict(SETTINGS), [], ["0"]
        self.path = Path(ctx.folder) / "two pages.pdf"

    def imported(self, path, page=1, insertion=(0, 0), scale=1.0, rotation=0.0, layer=None, what=("lines", "text", "hatches")):
        if "scan" in str(path):
            found = [] if self.wrong != "picture" else [{"type": "AcDbRasterImage", "layer": "0", "box": [0, 0, 1, 1]}]
            return {"imported": len(found), "note": "The page is most likely a scan (a picture)" if self.wrong != "note" else ""}
        k, on = self.unit * scale * (0.5 if self.wrong == "scale" and scale != 1 else 1), layer or "PDF_Geometry"
        if "1to100" in str(path):
            k *= 500 / 200  # the 50000 line is 500 on this paper
        x, y = (insertion[i] + (50 + MARGIN[i]) * k for i in (0, 1))
        if self.wrong == "corner":
            x += 40
        lines = [{"type": "AcDbLine", "box": [x, y, x + 200 * k, y]},
                 {"type": "AcDbPolyline", "box": [x + 250 * k, y, x + 250 * k, y + 60 * k]}]
        if "1to100" in str(path):
            lines = [{"type": "AcDbLine", "box": [x, y, x + 200 * k, y]}, {"type": "AcDbLine", "box": [x, y, x, y + 80 * k]},
                     {"type": "AcDbLine", "box": [x - 40 * k, y - 40 * k, x + 240 * k, y - 40 * k]}]  # the viewport's border
        if self.wrong == "turned":
            lines[0]["box"][3] += 100 * k
        kinds = {"lines": lines, "hatches": [{"type": "AcDbHatch", "box": [x, y + 50 * k, x + 80 * k, y + 90 * k]}],
                 "text": [{"type": "AcDbMText", "text": "{\\fArial|b0;PAGE TWO}" if page == 2 and self.wrong != "page" else "PAGE ONE",
                           "box": [x, y + 130 * k, x + 90 * k, y + 160 * k]}]}
        if self.wrong == "filter":
            what = ("lines", "text")
        came = [{"layer": on, "handle": "9", **one} for kind in what for one in kinds[kind]]
        if self.wrong == "block":
            came = [{"type": "AcDbBlockReference", "layer": on, "handle": "9", "box": [0, 0, 9, 9]}]
        if self.wrong == "settings":
            self.variables["OSMODE"] = 0
        if self.wrong == "mode":
            self.variables["PDFIMPORTMODE"] &= ~1
        self.objects = [*self.objects, *came]
        self.layers = [*self.layers, on]
        types = {}
        for one in came:
            name = {"AcDbLine": "LINE", "AcDbPolyline": "LWPOLYLINE", "AcDbHatch": "HATCH"}.get(one["type"], "MTEXT")
            types[name] = types.get(name, 0) + 1
        boxes = [one["box"] for one in came]
        return {"imported": len(came) + (self.wrong == "count"), "by_type": types, "release": 2027,
                "box": {"min": [min(b[i] for b in boxes) for i in (0, 1)], "max": [max(b[i] for b in boxes) for i in (2, 3)]}}

    def undo(self) -> None:
        self.objects, self.layers = ([] if self.wrong != "undo" else self.objects), ["0"]

    def fresh(self, name: str | None = None) -> str:
        self.objects, self.layers = [], ["0"]
        if name:
            (self.ctx.folder / name).write_bytes(b"dwg")
        self.ctx.extra.append(name or f"Drawing{len(self.ctx.extra) + 2}.dwg")
        return self.ctx.extra[-1]

    def set(self, name: str, value: Any) -> Any:
        was, self.variables[name] = self.variables.get(name), value
        return was

    def answers(self) -> dict[str, Any]:
        self.path.write_bytes(b"%PDF")
        return {
            **FOLDER, "own.two_pages": (self.path, MARGIN), "lc.fresh": self.fresh, "autocad_import_pdf": self.imported,
            "autocad_get_variable": lambda name: {"value": self.variables[name]}, "lc.by_hand_variable": self.set,
            "own.model_objects": lambda: self.objects, "lc.by_hand_undo": self.undo, "lc.names_in": lambda table: list(self.layers),
            "autocad_set_ucs": {"mode": "origin"}, "autocad_add_viewport": {"handle": "V"}, "own._publish": {"pages": [1]},
        }


def pdf(wrong="", unit=0.5, **change):
    return lambda ctx: {**Pdf(ctx, wrong, unit).answers(), **change}


def past(words="'ao4.pdf' has 2 pages; there is no page 3. Nothing was sent.", count=0):
    return {"autocad_import_pdf": refused(words), "lc.names_in": ["0"], "lc.objects": count}


def rows_picture(*filled, size=(48, 24)):
    """A picture with a bar on each of these rows."""
    return png([[0 if 4 <= x < 40 and any(a <= y <= b for a, b in filled) else 255 for x in range(size[0])] for y in range(size[1])])


def af8(high=5, scales=None, added=True, middle=True):
    """Lines at rows 2 and 18: 16 rows are the 8 mm between them, so 5 rows are 2.5 mm."""
    words = [(8, 8 + high - 1)] if middle else []
    return {
        "autocad_list_annotation_scales": seq(*(scales or ({"scales": [{"name": "1:50", "paper": 1, "drawing": 50}]},
                                                           {"scales": [{"name": "1:75", "paper": 1, "drawing": 75}]}))),
        "autocad_add_text": {"handle": "T"}, "own._sheet": {"created": True}, "autocad_annotation_scales": {"changed": 1},
        "autocad_add_viewport": {"handle": "V", "annotation_scale_added": added}, "autocad_draw_line": {"handle": "L"},
        "autocad_preview": shots(rows_picture((2, 2), *words, (18, 18))),
    }


def af9(second="1:50", tabs=("Layout1",), project="AF", zoom=0.02):
    set_of = [("M-101", "GROUND", "1:100", "V1"), ("M-102", "DETAIL", second, "V2"), ("M-000", "COVER", None, None)]
    blocks = {f"B{n}": {"DWG_NO": number, "TITLE": title, "SCALE": scale or "", "PROJECT": project}
              for n, (number, title, scale, _) in enumerate(set_of)}
    return {
        "own.build": ["", "", ""], "autocad_save_view": {"name": "LC-GROUND"}, "lc.by_hand_undo": None,
        "lc.tabs": seq(["Layout1"], ["Layout1", "M-101", "M-102", "M-000"], list(tabs)),
        "autocad_sheet_set": {"complete": True, "count": 3, "sheets": [
            {"number": number, "scale": scale, "viewport": port, "title_block": f"B{n}"} for n, (number, _, scale, port) in enumerate(set_of)]},
        "own.attributes": lambda handle: {"listed": {tag: {"text": text} for tag, text in blocks[handle].items()}},
        "lc.read_props": lambda handle, names: {"CustomScale": {"V1": 0.01, "V2": zoom}[handle]},
    }


def af23(tab=0, line=1, port=1):
    gone = set()

    def lisp(expression):
        counted = tab
        for handle, count in (("H0", line), ("P2", port)):
            if f'"{handle}"' in expression:
                gone.add(handle)
                counted = count
        return {"value": "nil", "heron_changes": {"erased": counted}}

    return {"own._sheet": {"created": True}, "autocad_add_viewport": seq({"handle": "P1"}, {"handle": "P2"}),
            "autocad_run_lisp": lisp, "lc.exists": lambda handle: handle not in gone}


def inches(ctx):
    ctx.extra.append("Drawing8.dwg")
    return "Drawing8.dwg"


def af17(paper=(34, 22), page=(2448, 1584), frame=(0.7874, 0.3937, 33.6063, 21.6063), margin=0.0):
    return lambda ctx: {"own._inch_drawing": lambda: inches(ctx), "own._printed": page,
                        "own._sheet": {"created": True, "sheet": {"paper": list(paper), "frame": list(frame)}},
                        "own._paper_limits": {"paper": [863.6, 558.8], "low": [margin, margin], "high": [margin, margin]}}


def af21(limits=((841, 594), (594, 841), (841, 594)), pages=((2384, 1684), (1684, 2384), (2384, 1684)), rotation=0, tall=(594, 841)):
    def answers(ctx):
        papers = iter((tall, (841, 594)))
        return {
            "own._inch_drawing": lambda: inches(ctx), "own._limits": seq(*limits), "own._printed": seq(*pages),
            "own._sheet": {"created": True, "sheet": {"paper": [841, 594], "orientation": "landscape", "frame": [20, 10, 831, 584]}},
            "lc.page_setups": {"AF-201": {"PlotRotation": rotation}},
            "autocad_page_setup": lambda **_: {"count": 1, "layouts": [{"name": "AF-201", "paper": {"paper": list(next(papers))}}]},
        }

    return answers


MANY = checks._tile_count(3000, 2400, (20, 20), (600, 600))


NOTE = "\nNote: " + gate._not_asked_note(1, {}, {"erased": 1})  # the gate's own words, for one erased object


def bd1(words=f"the pattern takes {MANY} tiles, and Heron makes at most 10000", blocks=("*Model_Space",), after=""):
    return {"own._l_outline": "O", "autocad_super_hatch": refused(words) + after, "lc.names_in": list(blocks), "lc.objects": 1}


def boxes(behind_joined=(), flush_joined=(), behind_apart=(500,)):
    """The four views: the outline, and the upright lines standing at these places too."""
    outline_of = [(0, 0, 0, 1000), (1000, 1000, 1000, 600), (1500, 600, 1500, 0), (0, 0, 1500, 0)]
    views = [[*outline_of, *((x, 0, x, 600) for x in at)] for at in (behind_apart, behind_joined, (500, 1000), flush_joined)]
    return {"autocad_add_solid": {"handle": "S"}, "autocad_flatten_views": {"views": [{"view": "front", "block": "F"}]},
            "own.block_segments": seq(*views)}


TILES = checks._tile_count(3000, 2400, (600, 300), (600, 300))


def ah12(notch=BLANK, tiles=TILES, left=None, inside=FULL, inner="AcDbRasterImage", note=""):
    placed = [{"type": "AcDbPolyline"}, {"type": "AcDbBlockReference"}]
    return {"own._l_outline": "O", "lc.names_in": ["*Model_Space"], "lc.by_hand_undo": None,
            "autocad_super_hatch": lambda **_: {"tiles": tiles, "block": "SUPERHATCH-1", "note": note},
            "lc.block_parts": lambda name: [{"ObjectName": inner}] if name.endswith("-TILE") else [{"ObjectName": "AcDbBlockReference", "Name": "SUPERHATCH-1-TILE"}] * TILES,
            "own.model_objects": seq(placed, left or placed[:1]), "autocad_preview": previews(shots(inside), shots(notch))}


PLAN_LAYERS = {"M-DUCT": (7, 6), "M-PIPE": (7, 4), "E-POWER": (7, 4), "LC-CYAN": (4, 0)}


def ag1(units="millimeters", colour=4, valves=4, text="DN50", rev="A", touched=False):
    def answers(ctx):
        def export(path):
            Path(path).write_text("dxf")
            return {"exported": True}

        def read(path, what, block_name=None):
            if touched:
                Path(path).write_text("dxf, changed")
            rows = {
                "layers": [{"name": n, "color": colour if n == "LC-CYAN" else c, "objects": k} for n, (c, k) in PLAN_LAYERS.items()],
                "blocks": [{"name": "LC-Valve", "placed": valves}, {"name": "LC-Title", "placed": 2}],
                "text": [{"text": text}, {"text": "DUCT RISER\nLEVEL 1"}],
                "attributes": [{"attributes": {"SHEET_NO": f"M-10{n}", "REV": rev}} for n in (1, 2)],
            }
            return {"read_by": "ezdxf, from the DXF itself", **({"rows": rows[what]} if what in rows else {
                "units": units, "objects": {"model": 15, "layouts": {}}})}

        return {"own.small_plan": [], "autocad_create_layer": {"name": "LC-CYAN"}, "autocad_export": export, "autocad_read_file": read,
                "lc.file_stamp": lambda path: path.read_text()}

    return answers


def ag4(rows=({"name": "Door", "placed": 3},), total=3):
    return {"own._changed_dynamic_block": lambda o: ("Door", "Width = 900"), "autocad_count_blocks": {"total": total}, "lc.save_active": None,
            "autocad_export": {"exported": True}, "autocad_read_file": {"rows": list(rows)}}


def found(rule, name, detail="colour 5 here, 1 in the standard"):
    return {"rule": rule, "name": name, "detail": detail}


def ag7(by="ezdxf, from the DXF itself", extra_stays=False, dxf_only=(), wall=True):
    both = [found("layer_differs_from_standard", "LC-AG7-WALL")] if wall else []
    extra = [found("layer_not_in_standard", "LC-AG7-EXTRA", "this drawing has this layer; the standard does not")]

    def check(reference, flag_extra=True):
        dxf = reference.endswith(".dxf")
        return {"reference": {"read_by": by if dxf else "AutoCAD"},
                "findings": [*both, *(extra if flag_extra or extra_stays else []), *(dxf_only if dxf else [])]}

    return {"autocad_create_layer": {"name": "x"}, "own._true_colour_layer": None,
            "autocad_export": {"exported": True}, "autocad_check_standards": check}


def ag13(state="NOT RUN", source="project", write=True, names=None):
    def answers(ctx):
        job = ctx.folder / "ag13"
        job.mkdir()
        kept = job / "Heron check list changes.json"

        def share(share, name, changes):
            if write:
                kept.write_text("{}")
            return {"written": True, "file": str(kept)}

        rows = [{"id": "xrefs_found", "state": state, "from": source, "file": names or str(kept)}, {"id": "other", "state": "PASS", "from": "office"}]
        return {"lc.other_drawing": lambda folder, name: job / name, "lc.activate": None, "autocad_share_checklist": share,
                "autocad_checklist": {"results": rows}}

    return answers


def y6(units="millimeters", row="done", more="", write=True, before=0):
    """The page as the source writes it (its own render), before and after a line is drawn."""
    from autocad_mcp.core import companion as page_of

    def answers(ctx):
        page = ctx.folder / "page.html"
        snap = {"drawing": "C:\\Temp\\Drawing1.dwg", "units": units, "layout": "Model", "view": {"centre": [0, 0], "height": 300.0},
                "selection": {"count": 0, "types": {}}}

        old = [{"at": f"09:{n:02}:00", "what": "Draw Line", "outcome": "done", "changes": {"added": 1}, "seconds": 0.1} for n in range(before)]

        def put(*activity):
            page.write_text(page_of.render({"activity": list(activity)}, snap) + more, encoding="utf-8")

        def draw_line(start, end):
            if write:
                put({"at": "10:00:00", "what": "Draw Line", "risk": "CHANGE", "outcome": row, "changes": {"added": 1}, "seconds": 0.2}, *old)
            return {"handle": "L"}

        def companion(stop=False):
            if not stop:
                put(*old)
            return {"stopped": True} if stop else {"page": str(page), "snapshot": snap}

        return {"autocad_companion": companion, "autocad_draw_line": draw_line, "lc.view": {"VIEWSIZE": 300.0}}

    return answers


GOOD: dict[str, Any] = {
    "BD3": bd3(),
    "BD5": bd5(),
    "AF8": af8(),
    "AF9": af9(),
    "AF17": af17(),
    "AF21": af21(),
    "AF23": af23(),
    "AG1": ag1(),
    "AG4": ag4(),
    "AG7": ag7(),
    "AG13": ag13(),
    "AH5": boxes(),
    "Y6": y6(),
    "AH12": ah12(),
    "BD1": bd1(),
    "AM1": {"autocad_preview": shots(FULL, **A1)},
    "AM7": am7(),
    "AF22": af22(),
    "AF24": af24(),
    "AF13": af13(),
    "AF14": missing("ARCH-PLAN", autocad_manage_xref={"action": "unload"}),
    "AF18": missing("ARCH-PLAN|SURVEY"),
    **{row: pdf() for row in ("AO2", "AO3", "AO5", "AO6", "AO7", "AO8", "AO9")},
    "AO4": past(),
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
    ("AO2", pdf("corner"), "the page's corner is not at 1000,1000"),
    ("AO2", pdf("page"), "not page 2's"),
    ("AO2", pdf("settings"), "not put back"),
    ("AO2", pdf("count"), "model space holds"),
    ("AO2", pdf("undo"), "after one Ctrl+Z"),
    ("AO3", pdf("filter"), "what=['lines'] brought in"),
    ("AO4", past("Outcome unknown: AutoCAD was still asking"), "the refusal says"),
    ("AO4", past(count=4), "came in all the same"),
    ("AO5", pdf("block"), "not loose"),
    ("AO5", pdf("mode"), "not put back"),
    ("AO6", pdf("note"), "does not say it is a scan"),
    ("AO6", pdf("picture"), "it says 1 came in"),
    ("AO7", pdf("turned"), "lies along world X"),
    ("AO7", pdf("corner"), "not at 0,5000"),
    ("AO8", pdf("corner"), "not at 0,0"),
    ("AO8", pdf(autocad_import_pdf=refused("No file exists at 'AHU'")), "No file exists"),
    ("AO9", pdf("scale"), "the 50000 line measures"),
    ("AF8", af8(high=3), "not 2.5"),
    ("AF8", af8(middle=False), "not shown at 1:75"),
    ("AF8", af8(added=None), "annotation_scale_added"),
    ("AF8", af8(scales=({"scales": []}, {"scales": []})), "not on the drawing's scale list"),
    ("AF9", af9(tabs=("Layout1", "M-101", "M-102")), "not one undo step"),
    ("AF9", af9(second="1:75"), "SCALE reads"),
    ("AF9", af9(zoom=0.01), "the viewport on M-102"),
    ("AF9", af9(project=""), "the title block of M-101"),
    ("AF17", af17(paper=(863.6, 558.8)), "not 34 x 22"),
    ("AF17", af17(page=(1584, 2448)), "the PDF's page"),
    ("AF17", af17(frame=(20, 10, 24, 12)), "the frame is"),
    ("AF17", af17(margin=5.0), "the frame is"),
    ("AF21", af21(rotation=1), "plot rotation"),
    ("AF21", af21(tall=(841, 594)), "after portrait the paper reads"),
    ("AF21", af21(limits=((841, 594),) * 3, pages=((2384, 1684),) * 3), "and the paper is wide"),
    ("AF23", af23(tab=1), "the tab switch alone counted 1"),
    ("AF23", af23(line=0), "one line erased counted 0"),
    ("AF23", af23(port=0), "one floating viewport"),
    ("AG1", ag1(units="inches"), "the units are inches"),
    ("AG1", ag1(colour=7), "the cyan layer's colour"),
    ("AG1", ag1(valves=1), "4 valves and 2 title blocks"),
    ("AG1", ag1(text="%%uDN50"), "the texts read"),
    ("AG1", ag1(rev=""), "the title blocks read"),
    ("AG1", ag1(touched=True), "size or date changed"),
    ("AG4", ag4(rows=({"name": "Door", "placed": 2}, {"name": "*U12", "placed": 1})), "under their stored names"),
    ("AG4", ag4(rows=({"name": "Door", "placed": 2},)), "the file says 2"),
    ("AG7", ag7(by="AutoCAD"), "not ezdxf"),
    ("AG7", ag7(wall=False), "not named for its colour"),
    ("AG7", ag7(dxf_only=(found("standard_layer_missing", "ADSK"),)), "do not give the same findings"),
    ("AG7", ag7(extra_stays=True), "still named as not in the standard"),
    ("AG13", ag13(write=False), "there is no"),
    ("AG13", ag13(state="PASS", source="office"), "xrefs_found is PASS from office"),
    ("AG13", ag13(names="C:/Temp/elsewhere.json"), "not the file in the job folder"),
    ("Y6", y6(units="inches"), "it reads inches"),
    ("Y6", y6(write=False), "the newest line of the page"),
    ("Y6", y6(write=False, before=3), "not one new row"),
    ("Y6", y6(row="failed"), "the newest line of the page"),
    ("Y6", y6(more="<script>1</script>"), "run or fetch something"),
    ("AH5", boxes(behind_joined=(500,)), "with join the back box's edge"),
    ("AH5", boxes(flush_joined=(1000,)), "where the flush faces meet"),
    ("AH5", boxes(behind_apart=()), "does not show through"),
    ("AH12", ah12(notch=FULL), "does not say so"),
    ("AH12", ah12(inside=BLANK), "nothing shows inside"),
    ("AH12", ah12(tiles=9), "9 tiles"),
    ("AH12", ah12(inner="AcDbLine"), "not the picture"),
    ("AH12", ah12(left=[{"type": "AcDbPolyline"}, {"type": "AcDbBlockReference"}]), "after one Ctrl+Z"),
    ("BD1", bd1(blocks=("LC-BD1-TILE",)), "still attached"),
    ("BD1", bd1(words="the image is missing"), "the refusal does not name"),
    ("BD1", bd1(after=NOTE), "counted an erase"),
]

NOT_RUN: list[tuple[str, Any, str]] = [
    ("AF8", af8(scales=({"scales": [{"name": "1:75", "paper": 1, "drawing": 75}]},)), "has 1:75"),
    ("AF21", af21(limits=((594, 841),)), "look at it"),
    ("BE4", plan("silent"), "never asked the plug-in"),
    ("BK1", plan("silent"), "never asked the plug-in"),
    ("BJ3", merged(**{"own.on_layers": {"objects": {}}}), "not as it was meant"),
]


def ah12_clipped(own=3, **more):
    """As a plug-in after 1.10.0 answers: 34 whole tiles, 3 pictures with their own clip, 3 left out (#477)."""
    answers = ah12(tiles=37, **more)
    laid = answers["autocad_super_hatch"]
    answers["autocad_super_hatch"] = lambda **said: {**laid(**said), "pictures_clipped": True}
    parts = [{"ObjectName": "AcDbBlockReference", "Name": "SUPERHATCH-1-TILE"}] * (37 - own) + [{"ObjectName": "AcDbRasterImage", "Name": ""}] * own
    answers["lc.block_parts"] = lambda name: [{"ObjectName": "AcDbRasterImage"}] if name.endswith("-TILE") else parts
    return answers


def test_pictures_with_their_own_clip_stay_inside(monkeypatch):
    verdict = run(monkeypatch, "AH12", ah12_clipped())
    assert verdict.passed and "3 of them clipped" in verdict.evidence, verdict.evidence
    for answers, words in ((ah12_clipped(notch=FULL), "though each has its own clip"), (ah12_clipped(own=2), "34 of one tile and 3")):
        verdict = run(monkeypatch, "AH12", answers)
        assert not verdict.passed and words in verdict.evidence, verdict.evidence


def test_pictures_outside_the_outline_pass_when_the_answer_says_so(monkeypatch):
    verdict = run(monkeypatch, "AH12", ah12(notch=FULL, note="If the outline is no rectangle, they show outside it too"))
    assert verdict.passed and "#477" in verdict.evidence, verdict.evidence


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


def test_the_pdfs_the_runner_writes_are_counted_as_heron_counts_them(tmp_path):
    count = checks.pdf_import.pdf.page_count
    checks.tiny_pdf(tmp_path / "two.pdf", 2)
    checks.tiny_pdf(tmp_path / "scan.pdf", 1, scan=True)
    assert (count(str(tmp_path / "two.pdf")), count(str(tmp_path / "scan.pdf"))) == (2, 1)
    raw = (tmp_path / "scan.pdf").read_bytes()
    table = int(raw.split(b"startxref\n")[1].split()[0])
    assert raw[table:].startswith(b"xref")
    for number, at in enumerate(re.findall(rb"(\d{10}) 00000 n", raw), 1):
        assert raw[int(at):].startswith(b"%d 0 obj" % number)


def test_the_two_page_pdf_is_made_once_a_run(monkeypatch, tmp_path):
    ctx = ctx_with()
    ctx.folder = tmp_path
    kept = tmp_path / "two pages.pdf"
    kept.write_bytes(b"%PDF")
    ctx.store["older_vb two pages"] = (kept, MARGIN)
    assert asyncio.run(checks.two_pages(ctx)) == (kept, MARGIN)


def test_the_embedded_picture_is_a_whole_jpeg():
    raw = base64.b64decode(checks.JPG)
    assert raw[:3] == b"\xff\xd8\xff" and raw[-2:] == b"\xff\xd9"
    at, size = 2, None
    while raw[at + 1] != 0xDA:  # every marker follows the one before it, with nothing between
        assert raw[at] == 0xFF
        if raw[at + 1] == 0xC0:
            size = (int.from_bytes(raw[at + 7:at + 9], "big"), int.from_bytes(raw[at + 5:at + 7], "big"))
        at += 2 + int.from_bytes(raw[at + 2:at + 4], "big")
    assert size == (40, 20)


@pytest.mark.parametrize(("turn", "page"), [(b"", (2384, 1684)), (b"/Rotate 90", (1684, 2384)), (b"/Rotate 0", (2384, 1684))])
def test_a_turned_pdf_page_is_read_as_it_shows(monkeypatch, tmp_path, turn, page):
    async def export(path, area):
        Path(path).write_bytes(b"<< /Type /Page /MediaBox [0 0 2384 1684] " + turn + b" >>")
        return json.dumps({"exported": True})

    ctx = ctx_with()
    ctx.folder = tmp_path
    monkeypatch.setattr(checks.documents, "autocad_export", export)
    monkeypatch.setattr(lc, "in_front", _nothing)
    assert asyncio.run(checks._printed(ctx, "sheet")) == page


def test_an_upright_line_is_found_only_where_it_stands():
    lines = [(500, 0, 500, 600)]
    assert checks.upright_at(lines, 500, 0, 600)
    assert not checks.upright_at(lines, 500, 600, 1000)
    assert not checks.upright_at(lines, 1000, 0, 600)
    assert not checks.upright_at([(0, 0, 1000, 0)], 500, 0, 600)


@pytest.mark.parametrize("before", [1, 49, 50, 60])
def test_the_companion_page_may_be_full_already(monkeypatch, before):
    """The page holds 50 rows: the oldest one falls off when a line is drawn."""
    assert run(monkeypatch, "Y6", y6(before=before)).passed


def test_a_view_of_things_the_script_cannot_read_is_not_run(monkeypatch):
    class Part:
        ObjectName = "AcDbArc"

    class Parts:
        Count = 1

        def Item(self, _index):
            return Part()

    class Doc:
        Blocks = type("Blocks", (), {"Item": lambda self, name: Parts()})()

    async def by_hand(_ctx, _what, work):
        return work(Doc())

    monkeypatch.setattr(lc, "_by_hand", by_hand)
    with pytest.raises(lc.Refused, match="AcDbArc"):
        asyncio.run(checks.block_segments(ctx_with(), "F"))
