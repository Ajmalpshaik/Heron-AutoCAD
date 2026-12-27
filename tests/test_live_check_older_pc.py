"""The rows of live_check_older_pc judge right as right and wrong as wrong.

The recordings are written from the tools' own answer shapes; none of them was taken from a real AutoCAD.
"""

from __future__ import annotations

import inspect
import math
import os
import re
import tempfile
import zlib
from pathlib import Path
from typing import Any

import pytest
from live_fakes import Sequence, Verdict, load, play, seq
from live_rows import BLANK, ctx_with, png, shots

checks = load("live_check_older_pc")
lc = load("live_common")
runner = load("live_check")

CHECKS = {check.row: check for check in checks.CHECKS}
OWN = ("owner_of", "by_hand_text_style", "by_hand_layer_colour", "by_hand_ucs", "by_hand_sheet", "sheet_objects",
       "paper_in_inches", "layer_flags", "xref_paths", "hold_open", "build")
SHOT = png([[255, 255, 255, 255], [255, 0, 0, 255], [255, 255, 255, 255]])
OTHER_SHOT = png([[255, 255, 255, 255], [255, 0, 255, 255], [255, 255, 255, 255]])


def refusal(words: str) -> str:
    return f"REFUSED - nothing was changed.\n\nError: {words} Nothing was changed."


def made(operations: list[Any], **_: Any) -> dict[str, Any]:
    return {"created": len(operations), "handles": [f"H{n}" for n in range(len(operations))]}


def box(low: list[float], high: list[float], **more: Any) -> dict[str, Any]:
    return {"bounding_box": {"min": [*low, 0], "max": [*high, 0]}, **more}


def settings(**start: Any) -> dict[str, Any]:
    """AutoCAD's variables for one run: read by the tool, written by the runner's own hand."""
    now = {"CTAB": "Model", "CLAYER": "0", "CMDACTIVE": 0, "INSUNITS": 4, **start}

    def write(name: str, value: Any) -> Any:
        was, now[name] = now.get(name), value
        return was

    return {"now": now, "autocad_get_variable": lambda name: {"value": now[name]}, "lc.by_hand_variable": write}


def run(monkeypatch: Any, row: str, answers: dict[str, Any], **padlocks: Any) -> Verdict:
    """One row against its recording; every drawing it opens has to be closed again."""
    ctx = ctx_with(**padlocks)
    own, packs = answers.pop("own", {}), answers.pop("packs", None)
    answers.pop("now", None)

    def recorded(name: str) -> Any:
        async def fake(*args: Any) -> Any:
            if name not in own:
                raise AssertionError(f"the check called {name}, which the recording does not cover")
            value = own[name]
            if isinstance(value, Sequence):
                value = value.items.pop(0)
            return value(*[a for a in args if a is not ctx]) if callable(value) else value

        return fake

    def opened(name: str | None = None, check: bool = True) -> str:
        ctx.extra.append(name or f"Drawing{len(ctx.extra) + 2}.dwg")
        if name:
            (ctx.folder / name).write_bytes(b"AC1032 " + name.encode())
        return ctx.extra[-1]

    base = {
        "lc.in_front": None, "lc.fresh": opened, "lc.new_drawing": lambda: opened(), "lc.activate": None, "lc.save_active": None,
        "lc.close_drawing": lambda name: ctx.extra.remove(name), "lc.open_drawing": lambda path: ctx.extra.append(Path(path).name),
    }
    with tempfile.TemporaryDirectory() as folder, monkeypatch.context() as patch:
        ctx.folder = Path(folder)
        for name in OWN:
            assert inspect.iscoroutinefunction(getattr(checks, name)), name
            patch.setattr(checks, name, recorded(name))
        if packs is not None:
            patch.setattr(checks, "_packs_left", lambda: packs.pop(0))
        verdict = play(patch, CHECKS[row], {**base, **answers}, ctx)
    assert ctx.extra == [], f"{row} left drawings open: {ctx.extra}"
    return verdict


# -- S ------------------------------------------------------------------------


def s4(kind=1, area=600000.0, name=None):
    return {
        "autocad_batch_draw": made,
        "autocad_add_hatch": lambda boundary_handles, pattern, scale: {"handle": pattern},
        "lc.read_props": lambda handle, names: {"ObjectName": "AcDbHatch", "PatternName": name or handle, "PatternType": kind, "Area": area},
    }


def s5(typed=True, set_up=True):
    out = settings(LIMMAX=[420.0, 297.0], LIMMIN=[0.0, 0.0])

    def type_it(name, value):
        if typed:
            out["now"][name] = [float(v) for v in value.split(",")]
        return {"name": name}

    def set_it(limits):
        if set_up:
            out["now"].update(LIMMIN=limits[0], LIMMAX=limits[1])
        return {"changed": [], "failed": []}

    return {**out, "autocad_set_variable": type_it, "autocad_drawing_setup": set_it}


def s6(left=("Standard",), active=0):
    return {**settings(CMDACTIVE=active), "autocad_purge": {"purged": "text_styles"},
            "lc.names_in": seq(["LC-S6-UNUSED", "Standard"], list(left)), "own": {"by_hand_text_style": None}}


C, S = math.cos(math.radians(23)), math.sin(math.radians(23))
WIDE, DEEP = 1000 * C + 600 * S, 1000 * S + 600 * C


def s7(size=(WIDE, DEEP), moved=(1000 * C, 1000 * S), halves=(8e7, 4e7), ring=math.pi * 120000 * 1000, measured=(1000.0, 1500.0), turn=23.0):
    held = {"B2": halves[0], "B3": halves[1], "R": ring}
    dims = {"D1": measured[0], "D2": measured[1]}
    return {
        "autocad_set_ucs": {"set": "ok"},
        "autocad_add_solid": seq({"handle": "B1"}, {"handle": "B2"}),
        "autocad_get_entity": seq(box([0, 0], list(size)), box(list(moved), [moved[0] + size[0], moved[1] + size[1]])),
        "autocad_transform_3d": {"count": 1},
        "autocad_slice_solid": {"sliced": 1, "results": [{"handle": "B2", "new_handle": "B3"}]},
        "autocad_batch_draw": made,
        "autocad_extrude_profile": {"handle": "R"},
        "autocad_dimension_run": {"handles": ["D1", "D2"]},
        "lc.read_props": lambda handle, names: (
            {"Volume": held[handle]} if handle in held else {"Measurement": dims[handle]}),
        "autocad_run_lisp": {"result": f'"{math.radians(turn):.8f}"', "timed_out": False},
    }


LONG = "Form 1 of 1 is 2100 characters on its own; AutoCAD freezes on a longer line. Split it: define helpers with defun."


def s10(first=None, bound="nil"):
    return {"autocad_run_lisp": seq(first or refusal(LONG), {"result": bound, "timed_out": False})}


# -- BC -----------------------------------------------------------------------

STAYS = ("1 object(s) were erased while this job ran, and they stay erased without asking: the erase question (Ask before "
         "keeping erased objects) is off in Heron's Settings.")


def bc8(note=STAYS, there=("H0",), length=2000.0):
    return {"autocad_batch_draw": made, "autocad_join_curves": {"joined": 2, "handle": "H0", "heron_note": note},
            "lc.exists": lambda handle: handle in there, "lc.read_props": {"Length": length}}


ALL_ON = {"0": [True, False, False], "MECH|M-DUCT": [True, False, False], "MECH|M-PIPE": [True, False, False], "LC-BC10-OWN": [True, False, False]}
ONLY_DUCT = {name: [name == "MECH|M-DUCT", False, False] for name in ALL_ON}


def bc10(isolated=ONLY_DUCT, back=ALL_ON, current="0"):
    out = settings()
    calls = []

    def isolate(layers=None, action="isolate"):
        calls.append(action)
        if action == "isolate":
            out["now"]["CLAYER"] = current
        return {"action": action}

    return {**out, "autocad_batch_draw": made, "autocad_attach_xref": {"name": "MECH"}, "autocad_isolate_layers": isolate,
            "own": {"layer_flags": seq(ALL_ON, ALL_ON, isolated, back)}}


FREEZE = ("every layer kept belongs to an xref (MECH|M-DUCT), and AutoCAD will neither make an xref's layer current nor freeze the "
          "current layer '0'. Use others='off' or others='lock', or keep one of this drawing's own layers too.")


def bc11(said=FREEZE, after=ALL_ON, states=()):
    return {**settings(), "autocad_batch_draw": made, "autocad_attach_xref": {"name": "MECH"},
            "autocad_isolate_layers": refusal(said), "autocad_list_layers": {"layers": [], "layer_states": states},
            "own": {"layer_flags": seq(ALL_ON, ALL_ON, after)}}


# -- BL -----------------------------------------------------------------------


def bl1(spaces=None, note="The sheet 'BL-1' was in front; the Model tab was put in front for this batch and 'BL-1' put back after it.",
        port_after=2, tab_after="BL-1"):
    where = {"L": "Model", "P1": "BL-1", "P2": "BL-1", "SLOT": "Model", "CLOUD": "Model", **(spaces or {})}
    out = settings(CVPORT=1)
    now = out["now"]
    papers = ["P1", "P2"]

    def make_sheet(name, paper_size, activate):
        now["CTAB"] = name
        return {"created": True}

    def draw(operations, space="model"):
        if space == "model":
            now["CTAB"] = tab_after
            return {"created": 1, "handles": ["L"], "space": "model", "layout": "Model", "space_note": note}
        if now["CVPORT"] > 1:
            now["CVPORT"] = port_after
        return {"created": 1, "handles": [papers.pop(0)], "space": "paper", "layout": "BL-1"}

    return {**out, "autocad_create_layout": make_sheet, "autocad_batch_draw": draw, "autocad_add_viewport": {"handle": "VP"},
            "lc.by_hand_into_viewport": lambda handle: now.update(CVPORT=2), "lc.by_hand_out_of_viewport": lambda: now.update(CVPORT=1), "autocad_make_shape": {"handles": ["SLOT"]},
            "autocad_add_revision_cloud": {"handles": ["CLOUD"]}, "own": {"owner_of": lambda handle: where[handle]}}


def bl3(changed=None, windows=1, takes_numbers=True, scale=50.0):
    out = settings(LAYOUTCREATEVIEWPORT=1, DIMSCALE=1.0)
    now = out["now"]

    def set_up(new_layout_viewport):
        now["LAYOUTCREATEVIEWPORT"] = 0
        return {"changed": [{"variable": "LAYOUTCREATEVIEWPORT", "from": 1, "to": 0}] if changed is None else changed}

    def chat(tool, arguments):
        if not takes_numbers:
            return "Error: Input validation error: 1 is not of type 'string'"
        now[arguments["name"]] = scale if arguments["name"] == "DIMSCALE" else arguments["value"]
        return lc.json.dumps({"name": arguments["name"]})

    return {**out, "autocad_drawing_setup": set_up, "lc.as_chat": chat,
            "own": {"by_hand_sheet": None, "sheet_objects": [{"handle": f"V{n}", "kind": "AcDbViewport", "block": ""} for n in range(windows)]}}


def bl5(count=1, kinds=("block",), **drew):
    return {
        "autocad_create_drawing": seq({"name": "Drawing8.dwg"}, {"name": "Drawing9.dwg"}),
        "autocad_status": {"active_drawing": {}}, "autocad_zoom": {"zoomed": "extents"}, "autocad_run_lisp": {"result": '"Model"'},
        "autocad_batch_draw": lambda operations: {**made(operations), **drew}, "lc.objects": count,
        "autocad_make_block": {"handle": "B"}, "autocad_list_entities": {"entities": [{"type": kind} for kind in kinds]},
    }


OUTSIDE = ("The window [300000, 0] to [310000, 8000] is outside everything in the sheet 'BL-6' (paper space, in sheet units), whose "
           "extents run [0, 0] to [841, 594]: the picture is likely blank. If the window is in model coordinates, pass layout='Model'.")
SETUPS = {"Model": {"PlotType": 0}, "BL-6": {"PlotType": 5}}


def bl6(first=BLANK, warning=OUTSIDE, second=SHOT, put_back=True, after=None):
    out = settings()
    pictures = [shots(first, layout="BL-6", window_warning=warning),
                shots(second, layout="Model", layout_switched="'Model' was put in front for the picture and 'BL-6' put back."),
                shots(SHOT, layout="BL-6", layout_switched="'BL-6' was put in front for the picture and 'Model' put back.")]

    def look(**asked):
        if not put_back:
            out["now"]["CTAB"] = "Model"
        return pictures.pop(0)

    return {**out, "autocad_batch_draw": made, "autocad_create_layout": {"created": True}, "autocad_add_viewport": {"handle": "VP"},
            "lc.page_setups": seq(SETUPS, after or SETUPS), "autocad_preview": look}


def bl7(tall=92.0, height=None, grew="The text wrapped, so the rows grew past row_height.", planned=56.0, bottom=None):
    x, y = lc.origin("BL7")
    height = tall if height is None else height
    return {
        "autocad_add_table": {"handle": "T", "planned_height": planned, "height": height, "grew": grew,
                              "extents": {"min": [x, y - tall if bottom is None else bottom, 0], "max": [x + 60, y, 0]}},
        "autocad_get_entity": box([x, y - tall], [x + 60, y]),
        "lc.read_props": {"Height": tall, "Width": 60.0, "Rows": 7},
    }


# -- BQ, BR -------------------------------------------------------------------


def bq8(counted=1, second=None, first_there=True):
    here = [False, True, first_there]
    return {
        "autocad_batch_draw": made,
        "autocad_delete_entities": {"deleted": 1, "heron_changes": {"added": 0, "modified": 0, "erased": counted}},
        "lc.exists": lambda handle: here.pop(0), "lc.by_hand_undo": None, "lc.objects": 1,
        "autocad_run_lisp": "NOTHING CHANGED - it ran.\n\n" + lc.json.dumps({"result": "nil", "heron_changes": second or {}}),
    }


TABS = "This drawing has no tab named 'E-999'. Tabs: Model, E-104, Layout1."


def br5(opens=True, wrong=TABS):
    out = settings()
    now = out["now"]

    def show(layout):
        if layout == "E-999":
            return f"Error: {wrong}"
        was = now["CTAB"]
        if opens:
            now["CTAB"] = layout
        return {"shown": 0, "layout": layout, "switched": True, "was": was}

    return {**out, "autocad_create_layout": {"created": True}, "lc.objects": 0, "autocad_show": show}


LOOKED = ("Heron zoomed or showed objects since its last change (the Keep or Discard question zooms too), and Heron put no UNDO mark "
          "down before it, so one step back would undo the zoom instead. Look at the drawing, and use Ctrl+Z yourself if you want it gone.")
HIS = ("Heron's last change is not the newest one: the drawing changed after it (your own work, or another program), so undoing it "
       "could take your work with it. Look at the drawing, and use Ctrl+Z yourself if you want it gone.")


def br6(answer=None, there=False):
    return {**settings(), "autocad_create_layout": {"created": True}, "autocad_draw_line": {"handle": "L"},
            "autocad_show": {"layout": "LC-BR6"}, "autocad_undo_last": answer or {"undone": "Draw Line", "removed": ["L"]},
            "lc.exists": there}


NO_RENDER = "This picture is a plot in the view's visual style ('Realistic'), not a render."


def br7(styles=("Hidden", "Realistic", "Realistic"), note=NO_RENDER, last=OTHER_SHOT):
    return {
        "autocad_add_solid": {"handle": "B"}, "autocad_switch_lights": {"changed": 0}, "autocad_set_sun": {"set": ["time"]},
        "autocad_set_3d_view": {"zoomed": True},
        "autocad_preview": seq(*[shots(p, visual_style=s, lighting_note=note) for p, s in zip((SHOT, SHOT, last), styles, strict=True)]),
    }


# -- BT -----------------------------------------------------------------------


def bt7(looks=((12000.0, 4000.0), (7000.0, 6000.0)), note="You were working inside a viewport; Heron went back to the sheet.", own_sheet=True):
    out = settings(CVPORT=1)
    now, notes = out["now"], [note, None]

    def change(handle, centre):
        now["CVPORT"] = 1
        if own_sheet:
            now["CTAB"] = "LC-BT7-A"
        said = notes.pop(0)
        return {"changed": True, **({"space_note": said} if said else {})}

    return {**out, "autocad_batch_draw": made, "autocad_create_layout": {"created": True}, "autocad_add_viewport": {"handle": "VP"},
            "lc.by_hand_into_viewport": lambda handle: now.update(CVPORT=2), "lc.by_hand_out_of_viewport": lambda: now.update(CVPORT=1), "autocad_change_viewport": change,
            "lc.view": seq(*[{"VIEWCTR": [*at, 0.0]} for at in looks])}


INCH = "This sheet is measured in inches and the drawing in millimetres, so AutoCAD's own number is smaller."


def bt10(per=25.4, note=INCH, annotation=None):
    def answer(ratio):
        said = {"handle": "VP", "scale_set": 1 / ratio / per, "annotation_scale": annotation or f"1:{ratio}"}
        return {**said, "scale_note": note} if note else said

    held = [1 / 50 / per, 1 / 20 / per, 1 / 50 / per]
    return {**settings(), "autocad_batch_draw": made, "autocad_create_layout": {"created": True}, "autocad_page_setup": {"changed": 1},
            "autocad_add_viewport": lambda **asked: answer(50),
            "autocad_change_viewport": lambda handle, scale: answer(int(scale.split(":")[1])),
            "lc.read_props": lambda handle, names: {"CustomScale": held.pop(0)},
            "own": {"paper_in_inches": seq(False, True)}}


def bt11(after=0.02, first=0.02, **more):
    return {**settings(), "autocad_batch_draw": made, "autocad_create_layout": {"created": True},
            "autocad_add_viewport": {"handle": "VP", "scale_set": first, **more},
            "autocad_change_viewport": {"annotation_scale": "1:100"},
            "lc.read_props": seq({"CustomScale": first}, {"CustomScale": after}), "own": {"paper_in_inches": False}}


# -- BU -----------------------------------------------------------------------


def pdf(*titles: str, pages: int = 1) -> bytes:
    marks = b"\n".join(b"<< /Title (" + t.encode() + b") >>" for t in titles)
    return b"%PDF-1.7\n" + b"<< /Type /Page >>\n" * pages + b"stream\n" + zlib.compress(marks) + b"\nendstream\n%%EOF"


def bu2(second=("lc-bu2", "LC-BU2-1", "LC-BU2-2"), first=("lc-bu2", "LC-BU2-1", "LC-BU2-2")):
    turns = [first, second]

    def publish(path, layouts, overwrite=False):
        Path(path).write_bytes(pdf(*turns.pop(0), pages=2))
        return {"published": True, "replaced": overwrite}

    return {"autocad_batch_draw": made, "autocad_create_layout": {"created": True}, "autocad_add_viewport": {"handle": "VP"},
            "lc.by_hand_text": "T", "autocad_publish_pdf": publish}


HELD = "NOT replaced: the PDF could not be written over (it is used by another process). It is most likely open in a PDF viewer."


def bu3(words=HELD, spoils=False, keeps_new=True, leaves=False):
    def publish(path, layouts, overwrite=False):
        target = Path(path)
        if not overwrite:
            target.write_bytes(pdf("lc-bu3"))
            return {"published": True}
        if spoils:
            target.write_bytes(pdf("something else"))
        if keeps_new:
            target.with_name(f"{target.stem} (new).pdf").write_bytes(pdf("lc-bu3 new"))
        if leaves:
            (target.parent / "~heron-1").mkdir()
        return f"REFUSED - nothing was changed.\n\nError: {words}" if words else "DONE - published.\n\n{\"published\": true}"

    return {"autocad_batch_draw": made, "autocad_create_layout": {"created": True}, "autocad_add_viewport": {"handle": "VP"},
            "lc.by_hand_text": "T", "autocad_publish_pdf": publish, "own": {"hold_open": lambda path: lambda: None}}


# -- BV, CI, CJ, CL -----------------------------------------------------------


def bv5(full=160, note="Only 160 given, so the chat can read the answer; 520 match.", lines=500, width=200):
    def chat(tool, arguments):
        if arguments.get("compact"):
            return lc.json.dumps({"total_matching": 520, "rows": [f"{n:X} | line | LC-BV5 | 0,{n}" for n in range(lines)]})
        rows = [{"handle": f"{n:X}", "words": "x" * width} for n in range(full)]
        return lc.json.dumps({"total_matching": 520, "entities": rows, "next_offset": full, "size_note": note})

    return {"autocad_batch_draw": made, "lc.as_chat": chat}


FOUND = {"\u00d850": ["%%c50", "\u00d850"], "45\u00b0": ["45%%d"], "\u00d880": ["%%c80"], "%%c50": ["%%c50"]}
APART = [{"text": "\u00d850", "values": ["%%C50", "\u00d850"], "total": 2}]


def ci13(found=None, apart=APART, total=3):
    hits = {**FOUND, **(found or {})}
    return {"autocad_find_text": lambda query: {"total_matching": len(hits[query]), "matches": [{"text": t} for t in hits[query]]},
            "autocad_count_text": {"total": total, "counts": {}, "counted_apart": apart}, "own": {"build": ["", "A", "B", "C", "D"]}}


GONE_BUT_KEPT = ("Error: AutoCAD would not delete the layer 'LC-CJ4' (object is referenced), so it is still there. Something still uses "
                 "it, a viewport or a layer filter perhaps. 1 object(s) that were on it are erased.")


def cj4(answer=None, layer=False, array=False):
    return {"autocad_batch_draw": made, "autocad_associative_array": {"handle": "ARR"},
            "autocad_delete_layer": answer or {"deleted": True, "entities_deleted": 1}, "lc.has_layer": layer, "lc.exists": array, "lc.objects": seq(3, 2)}


def on_sheet(*handles: str) -> list[dict[str, str]]:
    return [{"handle": "V", "kind": "AcDbViewport", "block": ""}, *[{"handle": h, "kind": "AcDbBlockReference", "block": "LC-TITLE"} for h in handles]]


SHUT = "The old title block cannot be taken off: it is on the locked layer 'LC-CJ7-TITLE' on LC-CJ7. Unlock the layer, then ask again."


def cj7(shut=None, still=("T1",), now=("T2",), replaced=1):
    return {**settings(), "lc.by_hand_block": None, "lc.by_hand_lock": None, "autocad_create_layout": {"created": True},
            "autocad_place_title_block": seq({"count": 1}, shut or refusal(SHUT), {"count": 1, "placed": [{"replaced": replaced}]}),
            "own": {"sheet_objects": seq(on_sheet("T1"), on_sheet(*still), on_sheet(*now))}}


def cj9(place=25.3, clock="15:30:00", **said):
    return {**settings(LATITUDE=place, LONGITUDE=51.5), "autocad_set_sun": {"set": ["LATITUDE"], **said},
            "autocad_list_lights": {"sun": {"date": "2026-06-21", "time": clock, "utc_offset": 3.0}}}


def cj13(found=("T1",), warning="Named more than once, and given one title block each: LC-CJ13."):
    return {**settings(), "lc.by_hand_block": None, "autocad_create_layout": {"created": True},
            "autocad_place_title_block": {"count": 1, "named_twice": ["LC-CJ13"], "warning": warning},
            "own": {"sheet_objects": on_sheet(*found)}}


EXACTLY = "No object found is of the class 'AecDbDuckt'. A class name must be written exactly as an answer gives it."


def cl8(total=0, note=EXACTLY):
    return {"autocad_list_entities": {"total_matching": total, "entities": [], "type_note": note}}


# -- CK -----------------------------------------------------------------------


def ck7(second=None, there=("C", "BY-HAND")):
    return {"autocad_draw_circle": {"handle": "C"}, "lc.by_hand_line": "BY-HAND", "lc.exists": lambda handle: handle in there,
            "autocad_undo_last": seq(refusal(HIS), second or refusal(HIS))}


def ck16(refuses=10, styles=("LC-CK16-STYLE",), circle=True):
    out = settings(UCSORG=[500.0, 0.0, 0.0])
    asked = [refusal(HIS)] * refuses + [lc.json.dumps({"undone": "Draw Circle"})] * (10 - refuses)
    return {**out, "autocad_draw_circle": {"handle": "C"}, "lc.exists": circle, "autocad_undo_last": seq(*asked),
            "lc.by_hand_layer": None, "lc.has_layer": True, "lc.by_hand_current_layer": lambda layer: out["now"].update(CLAYER=layer),
            "lc.names_in": seq(list(("LC-CK16-STYLE",)), list(styles)), "lc.layer_property": 1,
            "own": {"by_hand_text_style": None, "by_hand_layer_colour": None, "by_hand_ucs": None}}


def ck24(second=None, there=True):
    return {"autocad_batch_draw": made, "autocad_status": {}, "autocad_draw_circle": {"handle": "C"}, "lc.by_hand_line": "L",
            "lc.exists": there, "autocad_undo_last": seq(refusal(HIS), second or refusal(HIS))}


def ck25(first=None, second=None, tabs=("LC-CK25", "LC-CK25-NEW")):
    looked = "You zoomed, saved or looked at something else after Heron's last change. Look at the drawing, and use Ctrl+Z yourself."
    return {**settings(), "autocad_create_layout": {"created": True}, "autocad_draw_circle": seq({"handle": "C1"}, {"handle": "C2"}),
            "autocad_undo_last": seq(first or refusal(looked), second or refusal(HIS)), "lc.exists": True, "lc.tabs": list(tabs),
            "own": {"by_hand_sheet": None}}


# -- CM -----------------------------------------------------------------------


def cm8(saved="lc-cm8-ref.dwg", rewritten=True, packed=("lc-cm8.dwg", "lc-cm8-ref.dwg"), spoils=False, packs=(set(), set())):
    def pack(as_zip, folder, name):
        target = Path(folder) / name
        target.mkdir()
        for one in packed:
            (target / one).write_bytes(b"packed")
        if spoils:
            host = Path(folder).parent / "lc-cm8.dwg"
            os.chmod(host, 0o666)
        return {"pack": str(target), "packed": [{"kind": "drawing", "to": one} for one in packed], "paths": {"rewritten": rewritten}}

    return {"autocad_batch_draw": made, "autocad_attach_xref": {"name": "LC-CM8-REF"}, "autocad_open_drawing": {"opened": True},
            "autocad_status": {}, "autocad_etransmit": pack, "packs": [set(p) for p in packs], "own": {"xref_paths": {"LC-CM8-REF": saved}}}


GOOD = {
    "S4": s4, "S5": s5, "S6": s6, "S7": s7, "S10": s10, "BC8": bc8, "BC10": bc10, "BC11": bc11, "BL1": bl1, "BL3": bl3, "BL5": bl5,
    "BL6": bl6, "BL7": bl7, "BQ8": bq8, "BR5": br5, "BR6": br6, "BR7": br7, "BT7": bt7, "BT10": bt10, "BT11": bt11, "BU2": bu2,
    "BU3": bu3, "BV5": bv5, "CI13": ci13, "CJ4": cj4, "CJ7": cj7, "CJ9": cj9, "CJ13": cj13, "CK7": ck7, "CK16": ck16, "CK24": ck24,
    "CK25": ck25, "CL8": cl8, "CM8": cm8,
}

UNDID = lc.json.dumps({"undone": "Draw Circle", "removed": ["C"]})

BAD = [
    ("S4", lambda: s4(kind=0), "pattern type is 0"),
    ("S4", lambda: s4(name="SOLID"), "ANSI31: the hatch's pattern is SOLID"),
    ("S4", lambda: s4(area=300000.0), "covers 300000.0"),
    ("S5", lambda: s5(typed=False), "set_variable: LIMMAX reads"),
    ("S5", lambda: s5(set_up=False), "drawing_setup: LIMMAX reads"),
    ("S6", lambda: s6(left=("LC-S6-UNUSED", "Standard")), "still there"),
    ("S6", lambda: s6(active=1), "still in a command"),
    ("S7", lambda: s7(size=(1000.0, 600.0)), "not along the UCS X"),
    ("S7", lambda: s7(moved=(1000.0, 0.0)), "the move went"),
    ("S7", lambda: s7(halves=(1.1e8, 1e7)), "the slice left volumes"),
    ("S7", lambda: s7(ring=1.0), "did not turn about the UCS X"),
    ("S7", lambda: s7(measured=(998.6, 1302.6)), "the dimensions measure"),
    ("S7", lambda: s7(turn=0.0), "are turned"),
    ("S10", lambda: s10(first={"result": "x"}), "expected a refusal"),
    ("S10", lambda: s10(bound="T"), "reached AutoCAD"),
    ("BC8", lambda: bc8(note="1 object(s) were erased."), "without asking"),
    ("BC8", lambda: bc8(there=("H0", "H1")), "still there"),
    ("BC8", lambda: bc8(length=1000.0), "not 2000"),
    ("BC10", lambda: bc10(isolated=ALL_ON), "the layers still seen"),
    ("BC10", lambda: bc10(current="LC-BC10-OWN"), "the current layer is LC-BC10-OWN"),
    ("BC10", lambda: bc10(back=ONLY_DUCT), "after unisolate"),
    ("BC11", lambda: bc11(said="AutoCAD would not freeze the layer."), "not for MECH|M-DUCT"),
    ("BC11", lambda: bc11(after=ONLY_DUCT), "changed a layer"),
    ("BC11", lambda: bc11(states=[{"name": "HERON-ISOLATE"}]), "the layer states hold"),
    ("BL1", lambda: bl1(spaces={"L": "BL-1"}), "the line is not in model space"),
    ("BL1", lambda: bl1(note=None), "space_note reads"),
    ("BL1", lambda: bl1(tab_after="Model"), "not in front again"),
    ("BL1", lambda: bl1(spaces={"P2": "Model"}), "from inside a viewport"),
    ("BL1", lambda: bl1(port_after=1), "the viewport is not active again"),
    ("BL1", lambda: bl1(spaces={"CLOUD": "BL-1"}), "the revision cloud is not in model space"),
    ("BL3", lambda: bl3(changed=[]), "'changed' says"),
    ("BL3", lambda: bl3(windows=2), "opened with 1 viewport"),
    ("BL3", lambda: bl3(takes_numbers=False), "not of type"),
    ("BL3", lambda: bl3(scale=1.0), "DIMSCALE reads"),
    ("BL5", lambda: bl5(count=2), "2 objects in the drawing"),
    ("BL5", lambda: bl5(kinds=("block", "polyline")), "the drawing holds"),
    ("BL6", lambda: bl6(warning=None), "window_warning reads"),
    ("BL6", lambda: bl6(first=SHOT), "not blank"),
    ("BL6", lambda: bl6(second=BLANK), "the line does not show"),
    ("BL6", lambda: bl6(put_back=False), "BL-6 is not in front again"),
    ("BL6", lambda: bl6(after={**SETUPS, "Model": {"PlotType": 4}}), "a page setup changed"),
    ("BL7", lambda: bl7(height=56.0), "height is 56.0"),
    ("BL7", lambda: bl7(grew=None), "'grew' is missing"),
    ("BL7", lambda: bl7(planned=64.0), "planned_height"),
    ("BL7", lambda: bl7(bottom=lc.origin("BL7")[1] - 56), "extents.min"),
    ("BQ8", lambda: bq8(counted=0), "0 counted erased"),
    ("BQ8", lambda: bq8(second={"added": 0, "erased": 1}), "is counted"),
    ("BQ8", lambda: bq8(first_there=False), "first drawing is gone"),
    ("BR5", lambda: br5(opens=False), "is in front and the answer says"),
    ("BR5", lambda: br5(wrong="There is no tab 'E-999'."), "does not list the tabs"),
    ("BR6", lambda: br6(there=True), "still there"),
    ("BR6", lambda: br6(answer=refusal("AutoCAD is in a command."), there=True), "not for the view"),
    ("BR6", lambda: br6(answer=refusal(LOOKED), there=False), "the line is gone"),
    ("BR7", lambda: br7(styles=("Hidden", "Hidden", "Hidden")), "visual_style says Hidden"),
    ("BR7", lambda: br7(note=None), "lighting_note reads"),
    ("BT7", lambda: bt7(looks=((5000.0, 2000.0), (7000.0, 6000.0))), "aimed at 12000,4000"),
    ("BT7", lambda: bt7(looks=((12000.0, 4000.0), (12000.0, 4000.0))), "aimed at 7000,6000"),
    ("BT7", lambda: bt7(note=None), "no space_note"),
    ("BT7", lambda: bt7(own_sheet=False), "is on screen"),
    ("BT10", lambda: bt10(per=1.0), "CustomScale is 0.02"),
    ("BT10", lambda: bt10(note=None), "no scale_note"),
    ("BT10", lambda: bt10(annotation="1:1"), "the annotation scale is 1:1"),
    ("BT11", lambda: bt11(first=0.02 / 25.4), "not 0.02"),
    ("BT11", lambda: bt11(scale_note=INCH), "there is a scale_note"),
    ("BT11", lambda: bt11(after=0.01), "moved the viewport's scale"),
    ("BU2", lambda: bu2(second=("~heron-4f2a", "LC-BU2-1", "LC-BU2-2")), "temporary folder"),
    ("BU2", lambda: bu2(second=("lc-bu2", "LC-BU2-1")), "the titles changed"),
    ("BU3", lambda: bu3(words=None), "it says DONE"),
    ("BU3", lambda: bu3(words="Publishing failed."), "does not say NOT replaced"),
    ("BU3", lambda: bu3(spoils=True), "not the one from before"),
    ("BU3", lambda: bu3(keeps_new=False), "there is no PDF"),
    ("BU3", lambda: bu3(leaves=True), "a temporary folder is left"),
    ("BV5", lambda: bv5(note=None), "size_note None"),
    ("BV5", lambda: bv5(full=500, note="none"), "500 of 500 rows"),
    ("BV5", lambda: bv5(lines=300), "compact gave 300"),
    ("BV5", lambda: bv5(full=450, width=300), "characters long"),
    ("CI13", lambda: ci13(found={"\u00d850": ["\u00d850"]}), "a search for \u00d850"),
    ("CI13", lambda: ci13(found={"45\u00b0": ["45\u00b0"]}), "a search for 45\u00b0"),
    ("CI13", lambda: ci13(apart=[]), "counted_apart reads"),
    ("CI13", lambda: ci13(total=2), "the count is 2"),
    ("CJ4", lambda: cj4(layer=True), "it says deleted"),
    ("CJ4", lambda: cj4(answer=GONE_BUT_KEPT, layer=False), "the layer is gone"),
    ("CJ4", lambda: cj4(answer=GONE_BUT_KEPT, layer=True, array=True), "does not say nothing changed"),
    ("CJ4", lambda: cj4(answer=refusal("The layer is still there."), layer=True), "does not say so"),
    ("CJ7", lambda: cj7(shut={"count": 1}), "expected a refusal"),
    ("CJ7", lambda: cj7(still=("T1", "T2")), "after the refusal"),
    ("CJ7", lambda: cj7(now=("T1", "T2")), "after the layer was unlocked"),
    ("CJ7", lambda: cj7(replaced=0), "'replaced' reads"),
    ("CJ9", lambda: cj9(place=0.0), "LATITUDE reads"),
    ("CJ9", lambda: cj9(clock="12:00:00"), "the sun reads"),
    ("CJ9", lambda: cj9(not_set=["TIMEZONE"]), "not_set names"),
    ("CJ13", lambda: cj13(found=("T1", "T2")), "2 title blocks"),
    ("CJ13", lambda: cj13(warning=None), "the warning reads"),
    ("CK7", lambda: ck7(second=UNDID), "expected a refusal"),
    ("CK7", lambda: ck7(there=("C",)), "drawn by hand is gone"),
    ("CK7", lambda: ck7(there=("BY-HAND",)), "the circle is gone"),
    ("CK16", lambda: ck16(refuses=6), "expected a refusal"),
    ("CK16", lambda: ck16(styles=()), "a new text style is gone"),
    ("CK16", lambda: ck16(circle=False), "the circle is gone"),
    ("CK24", lambda: ck24(second=UNDID), "expected a refusal"),
    ("CK24", lambda: ck24(there=False), "is gone"),
    ("CK25", lambda: ck25(first=UNDID), "expected a refusal"),
    ("CK25", lambda: ck25(second=refusal(LOOKED)), "not for your own work"),
    ("CK25", lambda: ck25(tabs=("LC-CK25",)), "the new sheet is gone"),
    ("CL8", lambda: cl8(note=None), "type_note reads"),
    ("CL8", lambda: cl8(total=4), "4 objects"),
    ("CM8", lambda: cm8(saved="C:\\folder\\lc-cm8-ref.dwg"), "not the bare file name"),
    ("CM8", lambda: cm8(rewritten=False), "'paths' says"),
    ("CM8", lambda: cm8(packed=("lc-cm8.dwg",)), "the pack lists"),
    ("CM8", lambda: cm8(spoils=True), "not read-only any more"),
    ("CM8", lambda: cm8(packs=(set(), {"heron-etransmit-1"})), "left in the temporary folder"),
]

NOT_RUN = [
    ("BC11", lambda: bc11(states=None), "layer states could not be read"),
    ("BU2", lambda: bu2(first=(), second=()), "no title or bookmark"),
    ("BT10", lambda: {**bt10(), "own": {"paper_in_inches": False}}, "would not be measured in inches"),
    ("BT11", lambda: {**bt11(), "autocad_get_variable": {"value": 1}}, "not in millimetres"),
]


def test_every_row_has_a_right_and_a_wrong_answer():
    assert set(GOOD) == set(CHECKS)
    assert {row for row, _, _ in BAD} == set(CHECKS)


@pytest.mark.parametrize("row", GOOD)
def test_the_right_answer_passes(monkeypatch, row):
    verdict = run(monkeypatch, row, GOOD[row]())
    assert verdict.passed, verdict.evidence


@pytest.mark.parametrize(("row", "answers", "words"), BAD, ids=[f"{row}-{n}" for n, (row, _, _) in enumerate(BAD)])
def test_a_wrong_answer_fails(monkeypatch, row, answers, words):
    verdict = run(monkeypatch, row, answers())
    assert not verdict.passed and not verdict.refused, verdict.evidence
    assert words in verdict.evidence, verdict.evidence


@pytest.mark.parametrize(("row", "answers", "words"), NOT_RUN, ids=[row for row, _, _ in NOT_RUN])
def test_what_cannot_be_set_up_is_not_run(monkeypatch, row, answers, words):
    verdict = run(monkeypatch, row, answers())
    assert verdict.refused and words in verdict.evidence, verdict.evidence


@pytest.mark.parametrize(("row", "answers", "words"), [
    ("CJ4", lambda: cj4(answer=GONE_BUT_KEPT, layer=True), "the array was erased and the layer stayed"),
    ("CJ4", lambda: cj4(answer=refusal("The layer is used inside a block."), layer=True, array=True), "refused before anything was erased"),
    ("BR6", lambda: br6(answer=refusal(LOOKED), there=True), "refused because of the view step"),
    ("BR7", lambda: br7(last=SHOT), "the same, byte for byte"),
    ("BL5", lambda: bl5(retried="AutoCAD had not started the batch"), "sent twice (retried)"),
    ("CK25", lambda: ck25(first=refusal(HIS)), "calls the look your own work"),
])
def test_the_other_right_answers_are_told_apart(monkeypatch, row, answers, words):
    verdict = run(monkeypatch, row, answers())
    assert verdict.passed and words in verdict.evidence, verdict.evidence


@pytest.mark.parametrize("was", [0, 1])
@pytest.mark.parametrize(("answers", "passes"), [(bl3, True), (lambda: bl3(windows=2), False)])
def test_the_setting_autocad_keeps_is_put_back(monkeypatch, answers, passes, was):
    """LAYOUTCREATEVIEWPORT outlives the drawing: it is what it was, however the row ends."""
    recording = answers()
    now = recording["now"]
    now["LAYOUTCREATEVIEWPORT"] = was
    assert run(monkeypatch, "BL3", recording).passed is passes
    assert now["LAYOUTCREATEVIEWPORT"] == was


def test_the_ucs_is_world_again_after_a_failure(monkeypatch):
    verdict = run(monkeypatch, "S7", s7(size=(1000.0, 600.0)))
    assert verdict.called("autocad_set_ucs")[-1] == {"mode": "world"}


def test_the_form_it_sends_is_2100_characters_long(monkeypatch):
    form = run(monkeypatch, "S10", s10()).called("autocad_run_lisp")[0]["expression"]
    assert len(form) == 2100 and form.count("(") == form.count(")") == 1


@pytest.mark.parametrize(("raw", "titles"), [
    (b"<< /Title (Plan \\(A\\)) >>", ["Plan (A)"]),
    (b"<< /Title <FEFF0041002D0031> >>", ["A-1"]),
    (b"<< /Title (\\376\\377\\000B) >>", ["B"]),
    (b"nothing here", []),
])
def test_the_titles_of_a_pdf(raw, titles):
    assert checks._pdf_titles(raw) == titles


@pytest.mark.parametrize(("raw", "named"), [
    (b"/Title (~Heron-12)", True), ("~heron-12".encode("utf-16-be"), True), (b"a heron-12", False)])
def test_heron_s_folder_is_seen_in_a_pdf(raw, named):
    assert checks._names_heron(raw) is named


def test_packed_words_of_a_pdf_are_unpacked(tmp_path):
    path = tmp_path / "one.pdf"
    path.write_bytes(pdf("hidden title") + b"\nstream\nnot packed this way\nendstream")
    assert b"hidden title" not in path.read_bytes() and checks._pdf_titles(checks._pdf_words(path)) == ["hidden title"]


@pytest.mark.skipif(os.name != "nt", reason="holds a file the way Windows does")
def test_a_held_file_can_be_read_and_not_replaced(tmp_path):
    import asyncio

    path = tmp_path / "held.pdf"
    path.write_bytes(b"old")
    let_go = asyncio.run(checks.hold_open(path))
    try:
        assert path.read_bytes() == b"old"
        with pytest.raises(OSError):
            path.write_bytes(b"new")
        with pytest.raises(OSError):
            path.replace(tmp_path / "moved.pdf")
    finally:
        let_go()
    path.write_bytes(b"new")
    assert path.read_bytes() == b"new"


def test_the_rows_need_what_they_use():
    needs = {check.row: set(check.needs) for check in checks.CHECKS}
    for row in ("S5", "S6", "S10", "BL3"):
        assert needs[row] == {"admin"}, row
    for row in ("BL5", "BQ8"):
        assert needs[row] == {"admin", "no_erase_question"}, row
    for row in ("BC8", "CJ4", "CJ7"):
        assert needs[row] == {"no_erase_question"}, row
    for row in ("BU2", "BU3", "CM8"):
        assert needs[row] == {"publish"}, row
    assert needs["BC11"] == needs["CK16"] == {"new_plugin"} and not any(check.keeps for check in checks.CHECKS)


def test_no_row_types_a_command_or_leaves_one_open():
    """These rows only click by COM: nothing is typed at AutoCAD's command line."""
    text = Path(checks.__file__).read_text(encoding="utf-8")
    assert "SendCommand" not in text and "autocad_send_command" not in text
    assert not re.search(r"\(command", text)


def test_the_runner_has_every_row_once_and_none_left_to_a_person():
    assert not set(CHECKS) & set(runner.BY_EYE)
    assert set(CHECKS) <= {check.row for check in runner.CHECKS}
    assert checks.BY_EYE == {}
