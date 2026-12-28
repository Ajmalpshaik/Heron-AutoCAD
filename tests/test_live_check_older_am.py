"""The older rows of live_check_older_am judge right as right and wrong as wrong.

The recordings are written from the tools' own answer shapes; none of them was taken from a real AutoCAD.
The previews are painted here from what the drawing would show at each place.
"""

from __future__ import annotations

import asyncio
import math
import tempfile
import types
import zipfile
from collections.abc import Callable
from pathlib import Path
from typing import Any

import numpy as np
import pytest
from live_fakes import Raw, Verdict, load, play, seq
from live_rows import ctx_with

from autocad_mcp.acad import layer_standard as layer_rules
from autocad_mcp.acad import pictures
from autocad_mcp.acad.pdf_import import page_count
from autocad_mcp.tools.advanced import lisp_chunks
from autocad_mcp.tools.convert import plan_remap

checks = load("live_check_older_am")
lc = load("live_common")
runner = load("live_check")

CHECKS = {check.row: check for check in checks.CHECKS}
OWN = ("settings", "sheet_objects", "links_of", "out_of_commands", "layer_as", "layer_facts", "flat_solid", "by_kind", "dress", "_staging", "_model_in_front")


FILE_STAMP = lc.file_stamp  # the rows that write files have real ones, in a temporary folder


def refusal(words: str) -> str:
    return f"REFUSED - nothing was changed.\n\nError: {words} Nothing was changed."


def made(operations, **_):
    return {"created": len(operations), "handles": [f"H{n}" for n in range(len(operations))]}


def run(monkeypatch: Any, row: str, answers: dict[str, Any], **padlocks: Any) -> Verdict:
    """One row against its recording; the drawings it opens have to be closed again."""
    ctx = ctx_with(**padlocks)
    own: dict[str, Any] = {"out_of_commands": ""}

    def standing_in(name: str) -> Callable:
        def stand_in(*args: Any, **more: Any) -> Any:
            assert name in own, f"{row} called {name}, which the recording does not cover"
            value = own[name]
            given = [a for a in args if a is not ctx]
            return value(*given, **more) if callable(value) else value

        async def later(*args: Any, **more: Any) -> Any:
            return stand_in(*args, **more)

        return stand_in if name == "_staging" else later

    for name in OWN:
        monkeypatch.setattr(checks, name, standing_in(name))

    def fresh(name: str | None = None, check: bool = True) -> str:
        ctx.extra.append(Path(name).name if name else f"Drawing{len(ctx.extra) + 2}.dwg")
        if name:
            path = ctx.folder / name
            path.write_bytes(b"AC1032 drawing")
        return ctx.extra[-1]

    base = {
        "lc.in_front": None, "lc.fresh": fresh, "lc.close_drawing": lambda name: ctx.extra.remove(name), "lc.save_active": None,
        "lc.open_drawing": lambda path: ctx.extra.append(Path(path).name),
        "autocad_status": {}, "lc.file_stamp": FILE_STAMP,
    }
    with tempfile.TemporaryDirectory() as folder:
        ctx.folder = Path(folder)
        answers = answers["with_ctx"](ctx) if "with_ctx" in answers else dict(answers)
        own.update(answers.pop("own", {}))
        with monkeypatch.context() as patch:
            verdict = play(patch, CHECKS[row], {**base, **answers}, ctx)
    assert ctx.extra == [], f"{row} left drawings open: {ctx.extra}"
    return verdict


def seen(dark: Callable[..., Any]) -> Callable[..., Raw]:
    """autocad_preview, painting ``dark(x, y)`` over the window it is asked for."""

    def preview(area, corner1, corner2, width_px):
        assert area == "window"
        (x1, y1), (x2, y2) = corner1[:2], corner2[:2]
        wide, tall = width_px, round(width_px * (y2 - y1) / (x2 - x1))
        x = x1 + (np.arange(wide) + 0.5) * (x2 - x1) / wide
        y = y2 - (np.arange(tall) + 0.5) * (y2 - y1) / tall
        grid = dark(*np.meshgrid(x, y))
        pixels = np.where(grid[:, :, None], 0, 255).astype(np.uint8).repeat(3, axis=2)
        return Raw([types.SimpleNamespace(data=pictures.write(pixels)), "{}"])

    return preview


def within(low, high):
    return lambda x, y: (x >= low[0]) & (x <= high[0]) & (y >= low[1]) & (y <= high[1])


def box(low, high):
    return {"bounding_box": {"min": [*low, 0], "max": [*high, 0]}}


class Undo:
    """The drawing as a list of states, newest last: each Ctrl+Z drops one."""

    def __init__(self, *states: dict[str, Any]) -> None:
        self.states = list(states)

    @property
    def now(self) -> dict[str, Any]:
        return self.states[-1]

    def add(self, **change: Any) -> None:
        self.states.append({**self.now, **change})

    def press(self) -> None:
        if len(self.states) > 1:
            self.states.pop()


# -- AQ -----------------------------------------------------------------------

ON_A_SHEET = refusal("Tiled viewports are on the Model tab, and this is a layout. Switch to the Model tab, or use autocad_add_viewport.")


def aq7(answer=ON_A_SHEET, tab="LC-AQ7", after=1, tiles=1):
    counts = iter([1, after])
    return {
        "autocad_create_layout": {"created": True}, "lc.by_hand_variable": "Model",
        "autocad_tiled_viewports": lambda layout=None: answer if layout else {"tiles": tiles},
        "own": {"sheet_objects": lambda name: next(counts), "settings": {"CTAB": tab}},
    }


def aq8(second=(("https://www.autodesk.com", ""),), undone=(("C:\\Temp\\test.pdf", "Data sheet"),)):
    first = [["C:\\Temp\\test.pdf", "Data sheet"]]
    reads = iter([first, [list(link) for link in second], [list(link) for link in undone]])
    return {
        "lc.by_hand_line": "K", "lc.by_hand_block": None, "autocad_insert_block": {"handle": "B"}, "autocad_hyperlinks": {"changed": 1},
        "lc.by_hand_undo": None, "lc.exists": True, "own": {"links_of": lambda handle: next(reads)},
    }


def aq10(head=b"(DWF V06.00)PK", setup_after=None, dwf_shift=0.0, turned=False, edge=False):
    setups = {"LC-AQ10": {"ConfigName": "None", "PlotType": 5}}
    attached: list[str] = []

    def export(path, area, scale):
        assert area == "layout" and scale == "1:1"
        Path(path).write_bytes(head + b"..." if path.endswith("dwf") else b"%PDF-1.7")
        return {"exported": True}

    def attach(path, insertion):
        attached.append(Path(path).suffix)
        return {"handle": attached[-1]}

    def sheet(x, y):
        """The sheet at scale 1, with a frame line and a title block, in the window it is attached at."""
        shift = dwf_shift if attached[-1] == ".dwf" else 0.0
        x = x - shift
        y = 297 - y if turned and attached[-1] == ".dwf" else y
        frame = within([20, 20], [380, 260])(x, y) & ~within([22, 22], [378, 258])(x, y)
        shown = frame | within([280, 30], [370, 70])(x, y)
        return shown | ~within([2, 2], [418, 295])(x, y) if edge else shown

    return {
        "autocad_create_layout": {"created": True}, "lc.by_hand_variable": "Model", "autocad_batch_draw": made,
        "lc.page_setups": seq(setups, setup_after or setups), "autocad_export": export, "autocad_attach_underlay": attach,
        "autocad_get_entity": box([0, 0], [420, 297]), "autocad_preview": seen(sheet), "lc.by_hand_erase": None,
        "own": {"flat_solid": "S"},
    }


def aq15(extra=1, place_undone=(37.795, -122.394), eats_line=False, never=False):
    home = {"LATITUDE": 37.795, "LONGITUDE": -122.394}
    lines = seq("K", "L")
    undo = Undo({"lines": {"K"}, "located": False, "place": home}, {"lines": {"K", "L"}, "located": False, "place": home})

    def locate(latitude, longitude):
        undo.now["place"] = home
        undo.add(located=True, place={"LATITUDE": latitude, "LONGITUDE": longitude})
        for _ in range(extra):
            undo.add()
        if eats_line:
            undo.states[1]["lines"] = {"K"}
        undo.states[1]["place"] = dict(zip(home, place_undone, strict=True)) if place_undone else home
        if never:
            undo.states[:2] = [undo.now] * 9
        return {"made": True, "located": True}

    before = {"first": True}

    def settings(*names):
        if before.pop("first", None):
            return dict(home)
        return dict(undo.now["place"])

    return {
        "lc.by_hand_line": lines, "autocad_geo_location": locate, "autocad_get_geo_location": lambda: {"located": undo.now["located"]},
        "lc.by_hand_undo": lambda: undo.press(), "lc.exists": lambda handle: handle in undo.now["lines"], "own": {"settings": settings},
    }


def aq16(undo_answer=None, line_goes=False, split_goes=False, note="Ctrl+Z does not take a split back: layout='one' does."):
    state = {"tiles": 1, "lines": {"K", "F"}}

    def tiles(layout=None):
        if layout:
            state["tiles"] = 1 if layout == "one" else 2
        return {"tiles": state["tiles"], "note": note}

    def draw(start, end):
        state["lines"].add("L")
        return {"handle": "L"}

    def last():
        if line_goes:
            state["lines"].discard("L")
        if split_goes:
            state["tiles"] = 1
        return undo_answer or refusal("Heron zoomed or split the view since, so Ctrl+Z would undo that first.")

    return {
        "lc.by_hand_line": seq("K", "F"), "autocad_tiled_viewports": tiles, "lc.by_hand_undo": lambda: state["lines"].discard("F"),
        "autocad_draw_line": draw,
        "lc.exists": lambda handle: handle in state["lines"], "autocad_undo_last": last,
    }


NOTHING_LOG = "10:00:01 operation update_table_links touched nothing: aborted, no undo step"


def aq17(new=(NOTHING_LOG,), extra=1, eats=False):
    undo = Undo({"lines": {"K"} - ({"K"} if eats else set())}, {"lines": {"K", "L"}}, *[{"lines": {"K", "L"}}] * extra)
    old = ["09:00 " + NOTHING_LOG]
    return {
        "lc.by_hand_line": seq("K", "L"), "lc.addin_log_lines": seq(old, [*old, *new]), "autocad_update_table_links": {"updated": [], "not_linked": []},
        "lc.by_hand_undo": lambda: undo.press(), "lc.exists": lambda handle: handle in undo.now["lines"],
    }


# -- AW and AX ----------------------------------------------------------------


def lisp(**answers):
    """autocad_run_lisp by the start of the expression; the call that shows AutoCAD is free answers 23."""

    def reply(expression):
        lisp_chunks(expression)  # the real check of what may be sent: a bare name is refused
        if expression == "(+ 20 3)":
            return answers.get("after", {"result": "23", "timed_out": False})
        for start, value in answers.get("said", {}).items():
            if expression.startswith(start):
                return value
        raise AssertionError(f"no recording for {expression}")

    return reply


CAMERA = {"result": "nil", "timed_out": False, "cancelled_command": "CAMERA", "note": "left in CAMERA"}
LINE = {"result": None, "timed_out": False, "lisp_error": "bad argument type: consp 5", "cancelled_command": "LINE",
        "note": "AutoCAD reported a LISP error: bad argument type: consp 5. It also left AutoCAD inside LINE; that was cancelled."}
THREE = {"result": "3", "timed_out": False}
CAR = {"result": None, "timed_out": False, "lisp_error": "bad argument type: consp 5"}


def aw5(said=CAMERA, osmode=4133, **own):
    return {"lc.by_hand_variable": 191, "autocad_run_lisp": lisp(said={"(command": said}), "own": {"settings": {"OSMODE": osmode}, **own}}


def aw6(said=LINE, objects=0, after=None, **own):
    more = {"after": after} if after else {}
    return {"autocad_run_lisp": lisp(said={"(progn": said}, **more), "lc.objects": objects, "own": own}


def aw7(said=None):
    return {"autocad_run_lisp": lisp(said={"(+ 1 2)": THREE, "(setq a": said or {**CAR, "lisp_error": "extra cdrs in dotted pair on input"}})}


def aw8(car=CAR, held="nil"):
    return {"autocad_run_lisp": lisp(said={"(setq heron-h": {"result": "#<USUBR>", "timed_out": False}, "(car 5)": car,
                                           "(progn heron-h)": {"result": held, "timed_out": False}, "(if *error*": {"result": "1", "timed_out": False}})}


def aw10(low=(1035.278, 1035.278), size=(141.111, 70.556), layer="LC-AW10-PDF", mode_after=1, left=1):
    was = {"PDFIMPORTFILTER": 8, "PDFIMPORTMODE": 1}
    return {
        "lc.by_hand_line": "K", "lc.objects": seq(1, 5, left), "lc.exists": True, "lc.by_hand_undo": None, "lc.read_props": {"Layer": layer},
        "autocad_import_pdf": {"imported": 4, "by_type": {"LWPOLYLINE": 2, "HATCH": 1, "MTEXT": 1},
                               "box": {"min": list(low), "max": [low[0] + size[0], low[1] + size[1]]}},
        "own": {"settings": iter_settings(was, {**was, "PDFIMPORTMODE": mode_after}), "by_kind": {"AcDbLine": ["K"], "AcDbPolyline": ["P1", "P2"]},
                "layer_facts": None},
    }


def iter_settings(*answers):
    left = list(answers)
    return lambda *names: left.pop(0)


UNKNOWN_LISP = 'OUTCOME UNKNOWN - AutoCAD reported a LISP error.\n\n{"lisp_error": "bad argument type: consp 5"}'
LOOK, ESC = "Look at the drawing before trying again.", "Press Esc in AutoCAD, then try again."


def ax7(raw=UNKNOWN_LISP, more=("outcome_unknown",)):
    def report(counts):
        return {"failures": [{"reason": reason, "count": count, "what_to_do": LOOK if reason == "outcome_unknown" else ESC} for reason, count in counts.items()]}

    before = {"outcome_unknown": 2, "autocad_busy": 1}
    return {"autocad_gaps": seq(report(before), report({r: n + (r in more) for r, n in before.items()})), "autocad_run_lisp": raw}


# -- AT -----------------------------------------------------------------------

WORDS_AT2 = "Gaine soufflée, coude 45°, Ø250"


def at2(description=None, findings=()):
    kept: dict[str, Any] = {}

    def remap(layer_standard, dry_run):
        text = Path(layer_standard).read_bytes()
        assert "coude 45°".encode("cp1252") in text and not text.startswith(b"\xef\xbb\xbf")
        kept["description"] = description or WORDS_AT2
        return {"moved": 0}

    return {"lc.by_hand_layer": None, "autocad_batch_draw": made, "autocad_remap_layers": remap, "autocad_check_standards": {"findings": list(findings)},
            "own": {"layer_facts": lambda name: kept}}


DIFFERS = "layer_standard_differs"
AT4 = {
    "COLOUR": (DIFFERS, "colour 1 here, 3 in the standard"), "WEIGHT": (DIFFERS, "lineweight 0.18 mm here, 0.35 mm in the standard"),
    "PLOT": (DIFFERS, "does not plot here, plots in the standard"), "WORDS": (DIFFERS, "description 'Return duct' here, 'Supply duct' in the standard"),
    "GONE": ("layer_standard_missing", "the layer standard needs this layer; this drawing does not have it"),
    "EXTRA": ("layer_not_in_layer_standard", "this drawing has this layer; the layer standard does not list it"),
}


def at4(source=None, **change):
    found = {name: row for name, row in {**AT4, **change}.items() if row}
    return {
        "autocad_check_standards": lambda layer_standard: {
            "passed": False, "layer_standard": {"source": source or f"the layer standard {layer_standard}"},
            "findings": [{"rule": rule, "layer": f"LC-AT4-{name}", "detail": detail} for name, (rule, detail) in found.items()]},
        "own": {"layer_as": None},
    }


def at6(dry_moves=("H0", "H4"), pattern_moves=False, lineweight=50, undone=True):
    new, old, iden = "LC-AT6-HVAC-DUCT", "LC-AT6-MECH-DUCT", "LC-AT6-MECH-DUCT-IDEN"
    first = {"on": {"H0": old, "H1": new, "H2": iden, "H3": "0", "H4": old}, "facts": {"color": 7, "description": ""}}
    state = dict(first)

    def remap(layer_standard, dry_run=True):
        if dry_run:
            return {"dry_run": True, "moves_sample": [{"handle": h, "to": new} for h in dry_moves]}
        on = {**first["on"], "H0": new, "H4": new}
        if pattern_moves:
            on["H2"] = new
        state.update(on=on, facts={"color": 4, "linetype": "Continuous", "lineweight": lineweight, "plot": True, "description": "Supply air duct"})
        return {"moved": 2, "failed": []}

    return {
        "autocad_batch_draw": made, "lc.by_hand_line": "K", "lc.exists": True, "autocad_remap_layers": remap,
        "lc.read_props": lambda handle, names: {"Layer": state["on"][handle]},
        "lc.by_hand_undo": lambda: state.update(first) if undone else None, "own": {"layer_facts": lambda name: state["facts"]},
    }


# -- AV and AJ ----------------------------------------------------------------

A_SHEETS = refusal("'DETAIL-A' is a view of a layout (a sheet), not of the model, so replace=true does not replace it.")
VIEW = "((2 . DETAIL-A) (70 . 1) (40 . 100.0) (10 200.0 150.0) (41 . 160.0))"


def av5(answers=(A_SHEETS, A_SHEETS), after=VIEW, listed=("DETAIL-A",), made_view="1", first=VIEW):
    reads = iter([first, after, after])

    def reply(expression):
        lisp_chunks(expression)
        value = made_view if "entmake" in expression else next(reads)
        return {"result": value, "timed_out": False}

    return {"autocad_run_lisp": reply, "autocad_save_view": seq(*answers), "autocad_list_views": {"views": [{"name": name} for name in listed]}}


STOPPED = "The drawing in front changed after step 2: this sequence works in lc-aj8-a.dwg, and lc-aj8-b.dwg is in front now."


def aj8(ran=2, hint=STOPPED, stray=0, stray_layer="0", ours=None, reached=True):
    front = {"name": "a"}

    def bring(name):
        front["name"] = name

    def objects():
        return (500 * ran if ours is None else ours) if front["name"].endswith("a.dwg") else stray

    return {
        "autocad_sequence": {"ran": ran, "steps": [], "hint": hint}, "lc.has_layer": reached, "lc.bring_forward": bring,
        "lc.objects": objects, "lc.names_in": ["0", stray_layer],
    }


# -- AD -----------------------------------------------------------------------


def ad3(height=21000.0, page=(4000, 2000), layer=None, undo_count=1, dwf=(420, 297), unit=25.4 / 72):
    lines, state = seq("K"), {"handle": "", "kind": "", "layer": "", "pressed": 0}

    def attach(path, insertion, layer, width=None, page=None, scale=1, rotation=0):
        kind = Path(path).suffix
        state.update(handle=kind, layer=layer, pressed=0, kind=kind)
        return {"handle": kind}

    def there(handle):
        return handle == "K" or state["pressed"] < undo_count

    def props(handle, names):
        return {"Layer": layer or state["layer"], "ImageWidth": 42000.0, "ImageHeight": height}

    def entity(handle):
        wide, tall = (2 * page[1] * unit, 2 * page[0] * unit) if handle == ".pdf" else dwf
        x = 5000 - wide if handle == ".pdf" else 5000
        return box([x, 3000], [x + wide, 3000 + tall])

    return {
        "autocad_create_layout": {"created": True}, "lc.by_hand_variable": "Model", "autocad_batch_draw": made, "autocad_export": {"exported": True},
        "lc.by_hand_line": lines, "autocad_attach_underlay": attach, "lc.read_props": props, "lc.exists": there, "autocad_get_entity": entity,
        "lc.by_hand_undo": lambda: state.update(pressed=state["pressed"] + 1),
    }


def clipping(whole, clipped, stays=False, **more):
    """Preview before the clip, with it, and after it came off."""
    state = {"shows": whole}

    def clip(handle, corners=None, boundary=None, remove=False):
        state["shows"] = clipped if not remove or stays else whole
        return {"handle": handle, "clipped": not remove, "points": 40}

    return {"autocad_clip_reference": clip, "autocad_preview": seen(lambda x, y: state["shows"](x, y)), **more}


def ad4(low=(500, 250), high=(1500, 750), stays=False):
    return clipping(within([0, 0], [2000, 1000]), within(low, high), stays, autocad_attach_underlay={"handle": "P"})


def ad5(bulge=400.0, turned=30.0):
    turn = math.radians(turned)

    def page(x, y):
        a = ((x - 5000) * math.cos(turn) + (y - 2000) * math.sin(turn)) / 2
        b = (-(x - 5000) * math.sin(turn) + (y - 2000) * math.cos(turn)) / 2
        return within([0, 0], [2000, 1000])(a, b)

    real = math.radians(30)
    cx, cy = 5000 + 2 * (1000 * math.cos(real) - 500 * math.sin(real)), 2000 + 2 * (1000 * math.sin(real) + 500 * math.cos(real))

    def clipped(x, y):
        square = within([cx - 400, cy - 400], [cx + 400, cy + 400])(x, y)
        return page(x, y) & (square | (((x - cx - 400) ** 2 + (y - cy) ** 2 <= bulge**2) & (x >= cx)))

    return clipping(page, clipped, autocad_attach_xref={"handle": "X"}, autocad_batch_draw=made, own={"flat_solid": "S"}, **{"lc.by_hand_bulge": None})


def ad6(clip_turned=False, stays=False, shift=0.0):
    wide, tall, slant = 705.556, 352.778, math.sqrt(0.5)

    def local(x, y):
        return (x - 1000) * slant + (y - 1000) * slant, -(x - 1000) * slant + (y - 1000) * slant

    def page(x, y):
        return within([0, 0], [wide, tall])(*local(x, y))

    cx, cy = 1000 + (wide - tall) / 2 * slant, 1000 + (wide + tall) / 2 * slant

    def clipped(x, y):
        if clip_turned:
            a, b = local(x, y)
            return within([wide / 2 - 0.3 * tall, 0.3 * tall], [wide / 2 + 0.3 * tall, 0.7 * tall])(a, b)
        return within([cx - 0.3 * tall + shift, cy - 0.2 * tall], [cx + 0.3 * tall + shift, cy + 0.2 * tall])(x, y)

    return clipping(page, clipped, stays, autocad_attach_underlay={"handle": "U"},
                    autocad_get_entity=box([1000 - tall * slant, 1000], [1000 + wide * slant, 1000 + (wide + tall) * slant]))


SQUARES = ([0, 400, 800, 1200], 300)
PACKED = ("lc-child.dwg", "lc-grandchild.dwg", "lc-photo.png", "lc-page.pdf", "lc-inner.png", "simplex.shx", "transmittal report.txt")


def project(row, *, missing=None, status="loaded", hides=None, leave_out=None, paths=None, stage=(), rewrites=True, touched=False, bare=None):
    """AD10 and AD14: the drawing with its references, its pack, and the packed drawing opened again."""

    def with_ctx(ctx: Any) -> dict[str, Any]:
        folder: Path = ctx.folder
        host, state = f"lc-{row}.dwg", {"changed": False, "stagings": 0}
        refs = folder / row / "elsewhere"
        names = [n for n in PACKED if n != leave_out]

        def etransmit(as_zip=True):
            if state["changed"]:
                return refusal("This drawing has changes that are not saved yet.")
            pack = folder / row / "job" / (f"lc-{row} - Transmittal" + (".zip" if as_zip else ""))
            table = "" if leave_out == "ctb" else "PlotStyles/acad.ctb"
            if as_zip:
                with zipfile.ZipFile(pack, "w") as out:
                    for name in [host, *names, *([table] if table else [])]:
                        out.writestr(name, "x")
            else:
                pack.mkdir()
                (pack / host).write_bytes(b"AC1032 packed")
            if touched:
                (folder / row / "job" / host).write_bytes(b"AC1032 written again")
            return {"pack": str(pack), "missing": missing or [], "paths": paths or {"rewritten": True}}

        def opened(path):
            state["from"] = Path(path).parent
            ctx.extra.append(Path(path).name)

        def tree():
            home = state.get("from")
            if home is None:
                rows = [(name, str(refs / f"{name}.dwg"), str(refs / f"{name}.dwg")) for name in ("lc-child", "lc-grandchild")]
            else:
                saved = "{}.dwg" if rewrites else str(refs / "{}.dwg")
                rows = [(name, saved.format(name), str((home if rewrites else refs) / f"{name}.dwg")) for name in ("lc-child", "lc-grandchild")]
            child, grand = ({"name": n, "saved_path": s, "found_path": f, "status": status if home else "loaded", "children": []} for n, s, f in rows)
            child["children"] = [grand]
            return {"xrefs": [child, {**grand, "also_inside": ["lc-child"]}]}  # as AutoCAD lists it

        def lisp_path(expression):
            state["changed"] = True
            name = "lc-photo.png" if "IMG" in expression else "lc-page.pdf"
            value = name if state.get("from") and rewrites else str(refs / name)
            if bare is not None and not state.get("from"):
                value = bare
            return {"result": value, "timed_out": False}

        def staging():
            state["stagings"] += 1
            return set() if state["stagings"] == 1 else set(stage)

        def dark(x, y):
            starts, size = SQUARES
            if state.get("sheet", True):
                return np.zeros_like(x, dtype=bool)  # the drawing was saved with its sheet in front, and that is empty
            grid = within([1600, 0], [1952.8, 352.8])(x, y) if hides != "pdf" else np.zeros_like(x, dtype=bool)
            for start in starts:
                if start != hides:
                    grid |= within([start, 0], [start + size, size])(x, y)
            return grid

        return {
            "autocad_attach_xref": {"handle": "X"}, "autocad_attach_underlay": {"handle": "U"}, "autocad_get_entity": box([1600, 0], [1952.8, 352.8]),
            "autocad_create_layout": {"created": True}, "autocad_etransmit": etransmit, "autocad_xref_tree": tree, "autocad_run_lisp": lisp_path,
            "autocad_preview": seen(dark), "lc.open_drawing": opened,
            "lc.save_active": lambda: state.update(changed=False),
            "own": {"flat_solid": "S", "dress": "acad.ctb", "by_kind": {"AcDbRasterImage": ["IMG"], "AcDbPdfReference": ["PDF"]}, "_staging": staging, "_model_in_front": lambda *_: state.update(sheet=False)},
        }

    return {"with_ctx": with_ctx}


def test_a_project_whose_pdf_stays_is_moved_away_all_the_same(tmp_path, monkeypatch):
    refs, away = tmp_path / "refs", tmp_path / "away"
    refs.mkdir()
    for name in (checks.PAGE, "lc-child.dwg"):
        (refs / name).write_text("x")
    real = Path.rename

    def rename(self, to):
        if self == refs or self.name in held:
            raise PermissionError
        return real(self, to)

    monkeypatch.setattr(Path, "rename", rename)
    held = {checks.PAGE}
    assert asyncio.run(checks._move_away(refs, away)) is True
    assert [p.name for p in refs.iterdir()] == [checks.PAGE] and (away / "lc-child.dwg").is_file()
    held = {"lc-child.dwg"}
    real(away / "lc-child.dwg", refs / "lc-child.dwg")
    with pytest.raises(checks.Refused, match="lc-child.dwg"):
        asyncio.run(checks._move_away(refs, away))


# -- right answers pass, wrong ones fail --------------------------------------

GOOD: dict[str, Callable[..., dict[str, Any]]] = {
    "AQ7": aq7, "AQ8": aq8, "AQ10": aq10, "AQ15": aq15, "AQ16": aq16, "AQ17": aq17, "AW5": aw5, "AW6": aw6, "AW7": aw7, "AW8": aw8, "AW10": aw10,
    "AX7": ax7, "AT2": at2, "AT4": at4, "AT6": at6, "AV5": av5, "AJ8": aj8, "AD3": ad3, "AD4": ad4, "AD5": ad5, "AD6": ad6,
    "AD10": lambda **more: project("ad10", **more), "AD14": lambda **more: project("ad14", **more),
}

DONE_UNDO = {"undone": "a line", "removed": ["L"]}

# (row, what is different, words of the evidence)
BAD: list[tuple[str, dict[str, Any], str]] = [
    ("AQ7", {"answer": {"tiles": 2}}, "expected a refusal"),
    ("AQ7", {"answer": refusal("Tiled viewports are on the Model tab.")}, "autocad_add_viewport"),
    ("AQ7", {"tab": "Model"}, "the tab in front"),
    ("AQ7", {"after": 3}, "3 objects"),
    ("AQ7", {"tiles": 2}, "2 viewports"),
    ("AQ8", {"second": (("C:\\Temp\\test.pdf", "Data sheet"), ("https://www.autodesk.com", ""))}, "not only"),
    ("AQ8", {"undone": ()}, "after one Ctrl+Z"),
    ("AQ10", {"head": b"AutoCAD DWF 5.5"}, "not a DWF 6"),
    ("AQ10", {"setup_after": {"LC-AQ10": {"ConfigName": "DWF6 ePlot.pc3", "PlotType": 5}}}, "page setup was"),
    ("AQ10", {"dwf_shift": 30.0}, "the frame lies at"),
    ("AQ10", {"dwf_shift": 30.0, "edge": True}, "the frame lies at"),
    ("AQ10", {"turned": True}, "the frame lies at"),
    ("AQ10", {"turned": True, "edge": True}, "the frame lies at"),
    ("AQ15", {"eats_line": True}, "took the line drawn by hand"),
    ("AQ15", {"never": True}, "the location is still there"),
    ("AQ15", {"place_undone": (25.29, 51.53)}, "after it, not"),
    ("AQ16", {"split_goes": True}, "it undid the split"),
    ("AQ16", {"note": "Click in a viewport"}, "does not say what Ctrl+Z does"),
    ("AQ16", {"line_goes": True}, "the line is gone"),
    ("AQ16", {"undo_answer": DONE_UNDO}, "the line is there"),
    ("AQ17", {"new": ("10:00:01 operation update_table_links committed",)}, "does not say it touched nothing"),
    ("AQ17", {"new": ()}, "new lines: none"),
    ("AQ17", {"extra": 5}, "is still there"),
    ("AQ17", {"eats": True}, "took the line drawn by hand before"),
    ("AW5", {"said": {"result": "nil", "timed_out": False}}, "cancelled_command is None"),
    ("AW5", {"osmode": 0}, "OSMODE is 0"),
    ("AW5", {"out_of_commands": "CAMERA"}, "left inside CAMERA"),
    ("AW6", {"said": {**LINE, "lisp_error": None}}, "no lisp_error"),
    ("AW6", {"said": {**LINE, "cancelled_command": None}}, "not LINE"),
    ("AW6", {"said": {**LINE, "note": "AutoCAD reported a LISP error: bad argument type: consp 5."}}, "does not say both"),
    ("AW6", {"after": {"result": None, "timed_out": True}}, "the next call answered None"),
    ("AW7", {"said": THREE}, "the result of the call before it"),
    ("AW8", {"car": THREE}, "no lisp_error"),
    ("AW10", {"low": (1000.0, 1000.0)}, "not 100 points in"),
    ("AW10", {"size": (105.83, 105.83)}, "not page 2's frame"),
    ("AW10", {"layer": "0"}, "not everything is on"),
    ("AW10", {"mode_after": 0}, "the settings were"),
    ("AW10", {"left": 3}, "one Ctrl+Z left 3"),
    ("AX7", {"more": ("autocad_busy",)}, "does not say to look at the drawing"),
    ("AX7", {"raw": 'DONE - no drawing object was changed.\n\n{"result": "1"}'}, "not OUTCOME UNKNOWN"),
    ("AX7", {"more": ()}, "counts more of []"),
    ("AT2", {"description": "Gaine souffl\ufffde, coude 45\ufffd, \ufffd250"}, "description reads"),
    ("AT2", {"findings": [{"layer": "LC-AT2-DUCT"}]}, "still finds"),
    ("AT4", {"RIGHT": (DIFFERS, "colour 3 here, 4 in the standard")}, "it finds"),
    ("AT4", {"PLOT": None}, "it finds"),
    ("AT4", {"WEIGHT": (DIFFERS, "colour 3 here, 4 in the standard")}, "LC-AT4-WEIGHT is said to have"),
    ("AT4", {"source": "the generic MEP example"}, "not the CSV"),
    ("AT6", {"dry_moves": ("H0", "H2", "H4")}, "the dry run would move"),
    ("AT6", {"pattern_moves": True}, "the five lines are on"),
    ("AT6", {"lineweight": -3}, "reads"),
    ("AT6", {"undone": False}, "after one Ctrl+Z"),
    ("AV5", {"answers": ({"saved": "DETAIL-A", "replaced": True}, A_SHEETS)}, "expected a refusal"),
    ("AV5", {"answers": (A_SHEETS, refusal("AutoCAD did not say which tab the view 'DETAIL-A' belongs to."))}, "but not for"),
    ("AV5", {"after": VIEW.replace("(70 . 1)", "(70 . 0)")}, "the view reads"),
    ("AV5", {"listed": ("PLAN",)}, "not DETAIL-A"),
    ("AJ8", {"hint": "Step 3 failed."}, "does not say the drawing in front changed"),
    ("AJ8", {"stray": 500}, "the other drawing has 500 objects"),
    ("AJ8", {"stray_layer": "LC-AJ8-3"}, "LC-AJ8-3"),
    ("AJ8", {"ours": 1200}, "has 1200 lines, not 1000"),
    ("AD3", {"height": 42000.0}, "not 42000 x 21000"),
    ("AD3", {"page": (3000, 3000)}, "not page 2"),
    ("AD3", {"unit": 1.0}, "neither inches"),
    ("AD3", {"layer": "0"}, "is on 0"),
    ("AD3", {"undo_count": 2}, "one Ctrl+Z did not take"),
    ("AD3", {"dwf": (297, 420)}, "not an A3"),
    ("AD4", {"low": (0, 0), "high": (2000, 1000)}, "outside the rectangle"),
    ("AD4", {"low": (700, 250)}, "inside the rectangle does not show"),
    ("AD4", {"stays": True}, "after the clip came off does not show"),
    ("AD5", {"bulge": 0.0}, "the arc's middle"),
    ("AD5", {"bulge": 460.0}, "just outside the arc"),
    ("AD5", {"turned": 90.0}, "before the clip"),
    ("AD6", {"clip_turned": True}, "out to its corners"),
    ("AD6", {"shift": 60.0}, "out to its corners"),
    ("AD6", {"stays": True}, "after the clip came off"),
    ("AD10", {"leave_out": "lc-grandchild.dwg"}, "lc-grandchild.dwg"),
    ("AD10", {"leave_out": "ctb"}, "PlotStyles/acad.ctb"),
    ("AD10", {"missing": [{"kind": "image", "name": "lc-photo.png"}]}, "these are missing"),
    ("AD10", {"status": "not found"}, "is not found"),
    ("AD10", {"hides": 800}, "the picture does not show"),
    ("AD10", {"hides": "pdf"}, "the PDF does not show"),
    ("AD14", {"paths": {"rewritten": False, "why": "update the plug-in"}}, "paths.rewritten is False"),
    ("AD14", {"stage": ("heron-etransmit-abc",)}, "is left in the temporary folder"),
    ("AD14", {"touched": True}, "file was written"),
    ("AD14", {"rewrites": False}, "not bare file names"),
    ("AD14", {"hides": 1200}, "the xref's own picture does not show"),
]

NOT_RUN: list[tuple[str, dict[str, Any], str]] = [
    ("AV5", {"made_view": "0"}, "could not make a view"),
    ("AV5", {"first": VIEW.replace("(70 . 1)", "(70 . 0)")}, "could not make a view"),
    ("AJ8", {"ran": 6}, "all six steps"),
    ("AD14", {"bare": "lc-photo.png"}, "not saved with a full path"),
]


def recording(row: str, change: dict[str, Any]) -> dict[str, Any]:
    return GOOD[row](**change)


def test_every_row_has_a_recording_it_passes_and_one_it_fails():
    assert set(GOOD) == set(CHECKS) == {row for row, _, _ in BAD}
    assert checks.BY_EYE == {}


@pytest.mark.parametrize("row", sorted(GOOD))
def test_a_right_answer_passes(monkeypatch, row):
    verdict = run(monkeypatch, row, recording(row, {}))
    assert verdict.passed, f"{row}: {verdict.evidence}"


@pytest.mark.parametrize(("row", "change", "words"), BAD, ids=lambda v: v if isinstance(v, str) else None)
def test_a_wrong_answer_fails(monkeypatch, row, change, words):
    verdict = run(monkeypatch, row, recording(row, change))
    assert not verdict.passed and not verdict.refused, f"{row} let it through: {verdict.evidence}"
    assert words in verdict.evidence, verdict.evidence


@pytest.mark.parametrize(("row", "change", "words"), NOT_RUN, ids=lambda v: v if isinstance(v, str) else None)
def test_a_set_up_that_is_not_there_is_not_a_failure(monkeypatch, row, change, words):
    verdict = run(monkeypatch, row, recording(row, change))
    assert verdict.refused and words in verdict.evidence, verdict.evidence


def test_presses_on_empty_steps_are_written_down_not_failed(monkeypatch):
    assert "went with one Ctrl+Z" in run(monkeypatch, "AQ17", aq17(extra=0)).evidence
    assert "went with 2 Ctrl+Z (1 of them on an empty step)" in run(monkeypatch, "AQ17", aq17(extra=1)).evidence
    assert "the location went with 2 Ctrl+Z" in run(monkeypatch, "AQ15", aq15(extra=1)).evidence


def test_an_undo_that_takes_the_line_and_leaves_the_split_is_right_too(monkeypatch):
    verdict = run(monkeypatch, "AQ16", aq16(undo_answer=DONE_UNDO, line_goes=True))
    assert verdict.passed and "took the line away and left the split" in verdict.evidence, verdict.evidence


def test_what_autolisp_does_is_written_down(monkeypatch):
    assert "timed_out true" in run(monkeypatch, "AW7", aw7({"result": None, "timed_out": True})).evidence
    assert "refused" in run(monkeypatch, "AW7", aw7(refusal("AutoCAD refused the expression."))).evidence
    assert "the handler did not run" in run(monkeypatch, "AW8", aw8()).evidence
    assert "the handler RAN" in run(monkeypatch, "AW8", aw8(held='"bad argument type"')).evidence


def test_a_step_stopped_inside_is_right_too(monkeypatch):
    inside = "Step 3 was refused, so Heron typed none of this input. What the job did before it stays."
    for ours in (1000, 1200):
        verdict = run(monkeypatch, "AJ8", aj8(hint=inside, ours=ours))
        assert verdict.passed, verdict.evidence
    assert not run(monkeypatch, "AJ8", aj8(hint=inside, ours=1600)).passed


def test_a_row_that_fails_still_presses_esc(monkeypatch):
    pressed = []
    answers = aw6(said={**LINE, "lisp_error": None}, out_of_commands=lambda: pressed.append(1) or "")
    assert not run(monkeypatch, "AW6", answers).passed and pressed


def test_the_pdf_the_rows_write_is_a_pdf_with_its_pages(tmp_path):
    path = checks.write_pdf(tmp_path / "two.pdf", *checks.AW10_PAGES)
    data = path.read_bytes()
    assert page_count(str(path)) == 2
    start = int(data.rsplit(b"startxref\n", 1)[1].split()[0])
    assert data[start:].startswith(b"xref")
    places = [int(line[:10]) for line in data[start:].split(b"\n")[3:] if line.endswith(b" n ")]
    assert len(places) == 7
    for number, place in enumerate(places, start=1):
        assert data[place:].startswith(f"{number} 0 obj".encode())


def test_the_black_picture_is_black(tmp_path):
    pixels = pictures.read(checks.black_png(tmp_path / "b.png", 6, 3).read_bytes())
    assert pixels.shape[:2] == (3, 6) and not pixels[:, :, :3].any()


def test_the_runner_has_these_rows_and_no_reason_for_them():
    assert set(CHECKS) <= {check.row for check in runner.CHECKS}
    assert not set(CHECKS) & set(runner.BY_EYE)


# -- the rows' own files through Heron's own readers --------------------------


def test_the_csv_of_at4_gives_the_findings_the_row_wants(monkeypatch):
    kept: list[dict[str, Any]] = [{"name": "0", "color": 7}]

    def layer_as(name, color, lineweight, plot, description):
        kept.append({"name": name, "color": color, "linetype": "Continuous", "lineweight": lineweight, "plottable": plot, "description": description})

    def answer(layer_standard=None):
        found = layer_rules.check(kept, layer_rules.read_file(Path(layer_standard)))
        return {"passed": not found, "findings": found, "layer_standard": {"source": f"the layer standard {layer_standard}"}}

    verdict = run(monkeypatch, "AT4", {"autocad_check_standards": answer, "own": {"layer_as": layer_as}})
    assert verdict.passed, verdict.evidence


def test_the_csv_of_at2_keeps_its_words(monkeypatch):
    kept: dict[str, Any] = {}

    def remap(layer_standard, dry_run):
        rules = layer_rules.remap_rules(layer_rules.read_file(Path(layer_standard)))
        kept.update(plan_remap([{"handle": "H0", "layer": "LC-AT2-DUCT"}], rules)["layers"]["LC-AT2-DUCT"])
        return {"moved": 0}

    verdict = run(monkeypatch, "AT2", {**at2(), "autocad_remap_layers": remap, "own": {"layer_facts": lambda name: kept}})
    assert verdict.passed, verdict.evidence


def test_the_csv_of_at6_moves_the_two_lines(monkeypatch):
    seen_moves: list[Any] = []
    recorded = at6()
    remap = recorded["autocad_remap_layers"]

    def real(layer_standard, dry_run=True):
        rules = layer_rules.remap_rules(layer_rules.read_file(Path(layer_standard)))
        on = ["LC-AT6-MECH-DUCT", "LC-AT6-HVAC-DUCT", "LC-AT6-MECH-DUCT-IDEN", "0", "LC-AT6-MECH-DUCT"]
        plan = plan_remap([{"handle": f"H{n}", "layer": layer} for n, layer in enumerate(on)], rules)
        seen_moves.append([(move["handle"], move["to"]) for move in plan["moves"]])
        return {"dry_run": True, "moves_sample": plan["moves"]} if dry_run else remap(layer_standard, dry_run)

    verdict = run(monkeypatch, "AT6", {**recorded, "autocad_remap_layers": real})
    assert verdict.passed, verdict.evidence
    assert seen_moves == [[("H0", "LC-AT6-HVAC-DUCT"), ("H4", "LC-AT6-HVAC-DUCT")]] * 2


# -- the runner's own hands, on a drawing made of plain objects ----------------


class Items(list):
    Count = property(len)

    def Item(self, key):  # noqa: N802 - AutoCAD's own names
        return next(item for item in self if item.Name == key) if isinstance(key, str) else self[key]


def drawing(**more: Any) -> Any:
    sent: list[str] = []
    variables = {"CMDACTIVE": 0, "CMDNAMES": "", "OSMODE": 191, **more}

    def send(text):
        sent.append(text)
        variables["CMDACTIVE"] = variables.get("stays", 0)

    def add_layer(name):
        layer = types.SimpleNamespace(Name=name, color=7, Linetype="Continuous", Lineweight=-3, Plottable=True, Description="")
        layers.append(layer)
        return layer

    layers = Items([types.SimpleNamespace(Name="0", color=7, Linetype="Continuous", Lineweight=-3, Plottable=True, Description="")])
    layers.Add = add_layer
    solid = types.SimpleNamespace(Handle="S1", ObjectName="AcDbTrace")
    block = types.SimpleNamespace(Count=3, AddSolid=lambda a, b, c, d: solid)
    tables = ("Office.ctb", "acad.ctb", "acad.stb")
    layouts = Items([types.SimpleNamespace(Name=name, Block=block, RefreshPlotDeviceInfo=lambda: None, GetPlotStyleTableNames=lambda: tables,
                                           StyleSheet="") for name in ("Model", "LC")])
    space = Items([solid])
    space.AddText = lambda text, at, height: types.SimpleNamespace(StyleName="")
    link = types.SimpleNamespace(URL="https://www.autodesk.com", URLDescription="site")
    return types.SimpleNamespace(
        sent=sent, GetVariable=variables.__getitem__, SendCommand=send, Layers=layers, Layouts=layouts, ModelSpace=space,
        TextStyles=types.SimpleNamespace(Add=lambda name: types.SimpleNamespace(fontFile="")),
        HandleToObject=lambda handle: types.SimpleNamespace(Hyperlinks=Items([link])),
    )


def by_hand(monkeypatch: Any, doc: Any, work: Any) -> Any:
    async def do_it(ctx: Any, what: str, hands: Callable[[Any], Any]) -> Any:
        return hands(doc)

    monkeypatch.setattr(checks.lc, "_by_hand", do_it)
    return asyncio.run(work)


def test_what_the_runner_reads_and_makes_by_hand(monkeypatch):
    doc = drawing()
    assert by_hand(monkeypatch, doc, checks.settings(None, "OSMODE")) == {"OSMODE": 191}
    assert by_hand(monkeypatch, doc, checks.sheet_objects(None, "LC")) == 3
    assert by_hand(monkeypatch, doc, checks.links_of(None, "B")) == [["https://www.autodesk.com", "site"]]
    by_hand(monkeypatch, doc, checks.layer_as(None, "LC-1", 3, 35, False, "Supply duct"))
    facts = {"color": 3, "linetype": "Continuous", "lineweight": 35, "plot": False, "description": "Supply duct"}
    assert by_hand(monkeypatch, doc, checks.layer_facts(None, "lc-1")) == facts
    assert by_hand(monkeypatch, doc, checks.layer_facts(None, "LC-2")) is None
    assert by_hand(monkeypatch, doc, checks.flat_solid(None, [0, 0], [10, 10])) == "S1"
    assert by_hand(monkeypatch, doc, checks.by_kind(None)) == {"AcDbTrace": ["S1"]}
    assert by_hand(monkeypatch, doc, checks.dress(None, "LC")) == "acad.ctb" == doc.Layouts.Item("LC").StyleSheet


def test_esc_is_pressed_only_when_it_is_needed_or_asked(monkeypatch):
    free, busy = drawing(), drawing(CMDACTIVE=1, CMDNAMES="CAMERA")
    assert by_hand(monkeypatch, free, checks.out_of_commands(None)) == "" and free.sent == []
    assert by_hand(monkeypatch, free, checks.out_of_commands(None, always=True)) == "" and free.sent == ["\x1b\x1b"]
    assert by_hand(monkeypatch, busy, checks.out_of_commands(None)) == "CAMERA" and busy.sent == ["\x1b\x1b"]
