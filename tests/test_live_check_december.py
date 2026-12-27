"""The December rows of live_check_december judge right as right and wrong as wrong.

The recordings are written from the tools' own answer shapes; none of them was taken from a real AutoCAD.
"""

from __future__ import annotations

import tempfile
from pathlib import Path
from typing import Any

import pytest
from live_fakes import Raw, Verdict, load, play, seq
from live_rows import ctx_with, png

from autocad_mcp.tools import text_tools

checks = load("live_check_december")
lc = load("live_common")
runner = load("live_check")

OWN = ("owner_of", "by_hand_solid", "by_hand_arc_dimension", "by_hand_2d_polyline")
CHECKS = {check.row: check for check in checks.CHECKS}


def at(row, x=0.0, y=0.0):
    o = lc.origin(row)
    return [o[0] + x, o[1] + y]


def made(operations, **_):
    return {"created": len(operations), "handles": [f"H{n}" for n in range(len(operations))]}


def refusal(words):
    return f"REFUSED - nothing was changed.\n\nError: {words} Nothing was changed."


def entities(by_handle):
    return lambda handle: by_handle[handle]


def box(low, high, **more):
    return {"bounding_box": {"min": [*low], "max": [*high]}, **more}


def run(monkeypatch: Any, row: str, answers: dict[str, Any], **padlocks: Any) -> Verdict:
    """One row against its recording; the drawings it opens have to be closed again."""
    ctx = ctx_with(**padlocks)
    own = answers.pop("own", {})

    def missing(*_: Any) -> Any:
        raise AssertionError("an own helper was called that the recording does not cover")

    for name in OWN:
        value = own.get(name)

        async def fake(*args: Any, value: Any = value) -> Any:
            if value is None:
                missing()
            return value(*args[1:]) if callable(value) else value

        monkeypatch.setattr(checks, name, fake)

    def fresh(name: str | None = None, check: bool = True) -> str:
        ctx.extra.append(name or "Scratch2.dwg")
        return ctx.extra[-1]

    with tempfile.TemporaryDirectory() as folder:
        ctx.folder = Path(folder)

        async def new_drawing(_ctx: Any) -> str:
            return fresh()

        async def other_drawing(_ctx: Any, sub: str, name: str = "other.dwg") -> Path:
            fresh(name)
            return ctx.folder / sub / name

        async def open_drawing(_ctx: Any, path: Path) -> str:
            return fresh(Path(path).name)

        async def close_drawing(_ctx: Any, name: str) -> None:
            ctx.extra.remove(name)

        base = {"lc.in_front": None}
        real_play_helpers = {"new_drawing": new_drawing, "other_drawing": other_drawing,
                             "open_drawing": open_drawing, "close_drawing": close_drawing}
        with monkeypatch.context() as patch:
            check = CHECKS[row]

            async def with_drawings(context: Any) -> str:
                for name, helper in real_play_helpers.items():
                    patch.setattr(lc, name, helper)
                return await check.run(context)

            verdict = play(patch, with_drawings, {**base, **answers}, ctx)
    assert ctx.extra == [], f"{row} left drawings open: {ctx.extra}"
    return verdict


# -- the recordings -----------------------------------------------------------

SHOT = png([[255, 255, 255, 255], [255, 0, 0, 255], [255, 255, 255, 255]])


def br3(shots=5, **info):
    return {
        "autocad_batch_draw": made,
        "autocad_create_layout": {"created": True},
        "autocad_add_viewport": {"handle": "VP"},
        "lc.by_hand_variable": "Model",
        "autocad_preview": Raw([*[SHOT] * shots, lc.json.dumps({"extents_note": "measured by the plug-in", **info})]),
    }


BV2_TYPES = {"B": "3dsolid", "S": "solid", "M": "multiline", "D": "arcdimension"}


def bv2(solid_also=()):
    def listed(entity_type, limit):
        found = [h for h, t in BV2_TYPES.items() if t == entity_type]
        if entity_type == "solid":
            found += list(solid_also)
        return {"entities": [{"handle": h} for h in found]}

    return {
        "autocad_add_solid": {"handle": "B"},
        "autocad_draw_multiline": {"handle": "M"},
        "autocad_get_entity": lambda handle: {"type": BV2_TYPES[handle]},
        "autocad_list_entities": listed,
        "own": {"by_hand_solid": "S", "by_hand_arc_dimension": "D"},
    }


def bv6(extra=()):
    def found(query, match, compact, limit, layer=None):
        texts = ["DN50", "DN65", *extra] if layer else ["DN50", "DN65", "DN100 FLOW", *extra]
        return {"total_matching": len(texts), "rows": [f"A{n} | text | L | 1,2 | {t}" for n, t in enumerate(texts)]}

    return {"autocad_batch_draw": made, "autocad_find_text": found}


LIGHT = {"handle": "IN", "block": "LC-BW5-LAMP", "inserts": 3, "kelvin": 3000.0, "intensity": 1500.0}
KELVIN = {**LIGHT, "kelvin": 4000.0}
SHUT = {"handle": "L2", "intensity": 1500.0}


def bw5(shut_after=SHUT, aim=None):
    return {
        "lc.by_hand_variable": 1,
        "lc.by_hand_lock": None,
        "autocad_add_light": seq({"handle": "L1"}, {"handle": "L2"}),
        "autocad_make_block": {"handle": "R"},
        "autocad_insert_block": {"handle": "I"},
        "autocad_list_lights": seq(*[{"lights": [r]} for r in (LIGHT, KELVIN, SHUT, shut_after, KELVIN)]),
        "autocad_change_light": seq(
            {"changed": 1},
            aim or refusal("The light is inside the block 'LC-BW5-LAMP', so it cannot be aimed."),
            refusal("The light is on a locked layer."),
        ),
    }


CI2_BLOCK = box([80, 80, 0], [200, 120, 0], block_name="LC-CI2-BLK", type="block")


def ci2(objects=1, undone=(True, True, False)):
    return {
        "autocad_create_layout": {"created": True},
        "lc.by_hand_variable": "Model",
        "autocad_batch_draw": made,
        "lc.objects": objects,
        "autocad_make_block": {"handle": "BR", "space": "LC-CI2"},
        "autocad_get_entity": CI2_BLOCK,
        "lc.exists": seq(False, False, *undone),
        "lc.by_hand_undo": None,
        "own": {"owner_of": "LC-CI2"},
    }


def ci3(first=None):
    return {
        "autocad_create_layout": {"created": True},
        "lc.by_hand_variable": "Model",
        "autocad_batch_draw": made,
        "lc.by_hand_lock": None,
        "autocad_make_block": seq(
            first or refusal("Some are on a locked layer (LC-CI3-LOCKED) and cannot be erased."),
            refusal("Those objects are not all in one space."),
        ),
        "lc.names_in": ["*Model_Space"],
        "lc.exists": True,
    }


CI4_ENTITIES = {
    "A": {"insertion_point": [100, 100, 0]}, "B": {"insertion_point": [200, 100, 0]}, "C": {"insertion_point": [300, 100, 0]},
    "T": box([194.166667, 103.666667, 0], [205.833333, 108.666667, 0], text="300"),  # as AutoCAD 2027 gave it
}


def ci4(owner="LC-CI4"):
    return {
        "lc.by_hand_block": None,
        "autocad_create_layout": {"created": True},
        "lc.by_hand_variable": "Model",
        "autocad_batch_draw": made,
        "lc.objects": 0,
        "autocad_place_along": {"placed": 3, "handles": ["A", "B", "C"], "space": "LC-CI4"},
        "autocad_label_segment_lengths": {"labels": 1, "items": [{"handle": "T"}]},
        "autocad_get_entity": entities(CI4_ENTITIES),
        "own": {"owner_of": owner},
    }


def ci6(unit=r"AHU-07{\C1;}", room=r"{\H25;ROOM 30}"):
    return {
        "autocad_add_mtext": seq({"handle": "R"}, {"handle": "U"}),
        "autocad_find_replace_text": seq({"replaced": 1}, {"replaced": 1, "across_format": 1}),
        "autocad_get_entity": seq({"text": room}, {"text": unit}),
    }


def ci8(raised=1100):
    shapes = {"0": (at("CI8"), at("CI8", 1000, 500)), "1": (at("CI8", 1500, 0), at("CI8", 2000, 500)),
              "2": (at("CI8", 3000, 0), at("CI8", 3500, 500))}

    def draw(operations, coords):
        return {"created": 3, "handles": [f"{coords}{n}" for n in range(3)], "not_used": {"operations": {"bulges": {}}}}

    def read(handle):
        z = raised if handle.startswith("ucs") else 100
        low, high = shapes[handle[-1]]
        return box([*low, z], [*high, z], vertex_count=4, length=3000.0)

    return {"autocad_batch_draw": draw, "autocad_set_ucs": {}, "autocad_get_entity": read}


def ci9(vertices=4):
    corners = [at("CI9"), at("CI9", 1000, 0), at("CI9", 1000, 600), at("CI9", 0, 600)]
    return {"autocad_get_entity": {"type": "polyline2d", "vertices": corners[:vertices]}, "own": {"by_hand_2d_polyline": "P"}}


def ci10(*reads):
    reads = reads or ("30", "25", "30", "30")
    return {
        "autocad_batch_draw": made,
        "autocad_find_replace_text": {"replaced": 1},
        "autocad_get_entity": seq(*[{"text": t} for t in reads]),
    }


def ci11(total=1):
    return {
        "autocad_batch_draw": made,
        "autocad_add_multileader": {"handle": "M"},
        "autocad_add_table": {"handle": "T"},
        "autocad_count_text": {"total": total, "not_counted": [text_tools._NOT_COUNTED]},
        "autocad_find_text": {"total_matching": 3, "matches": [{"source": s} for s in ("text", "mleader", "table")]},
    }


def ci12(layer_made=False):
    return {
        "autocad_batch_draw": seq(made, refusal("The layer name 'B/AD' contains /, which AutoCAD does not allow.")),
        "lc.by_hand_block": None,
        "lc.objects": 1,
        "autocad_make_block": refusal("The layer name 'A/B' contains /, which AutoCAD does not allow."),
        "autocad_place_along": seq(refusal("No block named 'LC-CI12-POST' in this drawing."),
                                   refusal("The layer name 'A/B' contains /, which AutoCAD does not allow.")),
        "lc.exists": True,
        "lc.names_in": ["LC-CI12-DOT"],
        "lc.has_layer": layer_made,
    }


def cj1(dash_left=True):
    return {
        "autocad_batch_draw": made,
        "autocad_list_layers": {"layers": [{"name": "LC-CJ1.DUCT", "entity_count": 2}, {"name": "LC-CJ1-DUCT", "entity_count": 2}]},
        "autocad_delete_layer": {"deleted": True, "entities_deleted": 2},
        "lc.has_layer": seq(False, True),
        "lc.exists": seq(False, False, dash_left, True),
    }


def cj2(second=None):
    return {
        "lc.by_hand_layer": None,
        "lc.by_hand_block": None,
        "autocad_batch_draw": made,
        "autocad_delete_layer": seq({"deleted": False, "cannot_delete": ["used inside the block 'LC-CJ2-BLK'"]},
                                    second or refusal("The layer is used inside the block 'LC-CJ2-BLK'.")),
        "lc.exists": True,
        "lc.has_layer": True,
    }


def cj5(left_behind=False):
    return {
        "autocad_create_layer": seq(refusal("No linetype 'LC-NO-SUCH-LINETYPE' in the drawing or in AutoCAD's files."),
                                    {"created": True}, {"created": False, "current": True}),
        "lc.has_layer": left_behind,
        "lc.layer_property": "HIDDEN",
        "lc.by_hand_variable": "0",
    }


def cj6(deleted=False):
    return {
        "autocad_batch_draw": made,
        "lc.by_hand_lock": None,
        "autocad_modify_entity": {"modified": 1, "handles": ["H0"], "failed": [
            {"handle": "H1", "property": "color", "reason": "it is on the locked layer 'LC-CJ6-LOCKED' (refused)"}]},
        "autocad_get_entity": seq({"color": 1}, {"color": 256}),
        "autocad_mirror_entities": {"mirrored": 2, "originals_deleted": deleted, "originals_kept": ["H1"]},
        "lc.exists": seq(True, False),
    }


SETUP = {"LC-CJ8-A": {"CanonicalMediaName": "ISO_A1"}, "LC-CJ8-B": {"CanonicalMediaName": "ISO_A1"}}


def cj8(after=SETUP):
    return {
        "autocad_create_layout": {"created": True},
        "lc.page_setups": seq(SETUP, after),
        "autocad_page_setup": refusal("No plot style table 'lc-no-such.ctb'."),
    }


def cj10(after=(5, 5)):
    return {
        "lc.objects": seq(5, *after, 6),
        "autocad_draw_line": seq(refusal("No linetype 'HIDEN'."), refusal("The layer name 'A/B' contains /."), {"handle": "L"}),
        "lc.has_layer": False,
        "autocad_get_entity": {"linetype": "HIDDEN", "layer": "LC-CJ10"},
    }


def cj11(line="DONE - exposure 8.8 -> 12."):
    return {
        "autocad_get_variable": seq({"value": 8.8}, {"value": 12.0}, {"value": 8.8}),
        "autocad_set_render_exposure": seq(f"{line}\n\n{{}}", "NOTHING CHANGED - it already was 12.\n\n{}", "DONE - back.\n\n{}"),
        "lc.by_hand_variable": 8.8,
    }


def cj12(duct_frozen=False):
    def read(layer, name):
        pipe = layer == "LC-CJ12-PIPE"
        return (True if pipe else duct_frozen) if name == "Freeze" else not pipe

    failed = [{"name": "LC-CJ12-DUCT", "property": "frozen", "reason": "it is the current layer"}]
    return {
        "lc.by_hand_layer": None,
        "lc.by_hand_variable": "0",
        "autocad_set_layer_state": seq({"failed": failed, "hint": "'LC-CJ12-DUCT' is the current layer."},
                                       {"failed": failed}, {}),
        "lc.layer_property": read,
    }


UNDONE = {"undone": "Draw Circle", "removed": ["H"]}


def ck8(undo=None):
    return {
        "autocad_draw_circle": {"handle": "C"},
        "autocad_get_variable": {"value": 1.0},
        "autocad_set_variable": {"set": True},
        "autocad_undo_last": undo or refusal("Its last change was 'Write System Variable'; 'Write System Variable' came after it."),
        "lc.exists": True,
        "lc.by_hand_variable": 2.0,
    }


def ck10(line="REFUSED - the tool turned the job down; nothing was changed."):
    return {"autocad_create_layer": f"{line}\n\nError: No linetype 'LC-NO-SUCH-LINETYPE'.", "lc.has_layer": False}


SEQUENCE = {"ran": 3, "steps": [{"ok": True, "result": {"handle": h}} for h in "abc"]}


def ck13_off(*counts):
    return {
        "lc.objects": seq(*(counts or (0, 3, 3, 3, 2, 1, 0))),
        "autocad_sequence": SEQUENCE,
        "autocad_undo_last": refusal("Its last change ran several steps: Ctrl+Z takes them back one at a time."),
        "lc.by_hand_undo": None,
    }


def ck13_on(removed=("a", "b", "c")):
    return {
        "lc.objects": seq(0, 3, 3, 0, 0),
        "autocad_sequence": SEQUENCE,
        "autocad_undo_last": {"undone": "Run Several Tools", "removed": list(removed)},
    }


def ck19(first=None):
    return {
        "autocad_draw_circle": seq({"handle": "C1"}, {"handle": "C2"}),
        "autocad_save_drawing": {"saved": True},
        "autocad_create_linetype": {"created": True},
        "autocad_undo_last": seq(
            first or refusal("A save, an export or another file job came after it ('Save Drawing', 12:00)."),
            refusal("A save, an export or another file job came after it ('Create A Linetype', 12:01)."),
        ),
        "lc.exists": True,
    }


def ck21(undo=None):
    return {
        "autocad_draw_circle": {"handle": "C"},
        "lc.save_active": None,
        "autocad_status": {"connected": True},
        "autocad_undo_last": undo or refusal("ck21.dwg was closed and opened again since Heron's last change in it."),
        "lc.exists": True,
    }


def four(row, sources=("text", "mleader", "dimension", "table")):
    where = {"text": at(row), "mleader": at(row, 2000, 0), "dimension": at(row, 4520, -480), "table": at(row, 7000, 2000)}
    return {"total_matching": len(sources), "matches": [{"source": s, "position": [*where[s], 0]} for s in sources]}


def cl(row, **more):
    return {
        "lc.by_hand_block": None,
        "autocad_insert_block": {"handle": "I"},
        "autocad_batch_draw": made,
        "autocad_add_multileader": {"handle": "M"},
        "autocad_add_dimension": {"handle": "D"},
        "autocad_add_table": {"handle": "T"},
        "autocad_find_text": more.pop("found", None) or {**four(row), **more},
    }


def cl1(**more):
    return cl("CL1", **{"in_blocks": {"searched": False, "names": ["LC-CL-BLK"]}, **more})


def cl2(copies=2):
    return cl("CL2", in_blocks={"searched": True, "blocks": [{"block": "LC-CL-BLK", "copies": copies}]})


def cl5(said="1 multileader with a block in place of text (a balloon): the values in it were not searched."):
    return cl("CL5", not_searched=[said])


def cl9(total=4628.32, left=None):
    return {
        "autocad_batch_draw": made,
        "autocad_draw_spline": {"handle": "S"},
        "autocad_measure": {"total_length": 3000.0, "length_not_counted": left or {"circle": 1, "spline": 1}},
        "autocad_total_length": {"total_length": total},
    }


def cl10(count=2):
    return {
        "autocad_batch_draw": made,
        "autocad_list_entities": {"total_matching": count, "entities": [{"handle": "H0"}, {"handle": "H1"}]},
        "autocad_measure": {"entity_count": 2, "total_length": 2000.0},
        "autocad_total_length": {"total_length": 2000.0},
        "autocad_delete_entities": {"deleted": 0, "would_delete": 2, "by_layer": {"LC-CL10.DUCT": 2}},
        "lc.exists": True,
    }


GOOD = {
    "BR3": br3, "BV2": bv2, "BV6": bv6, "BW5": bw5, "CI2": ci2, "CI3": ci3, "CI4": ci4, "CI6": ci6, "CI8": ci8, "CI9": ci9,
    "CI10": ci10, "CI11": ci11, "CI12": ci12, "CJ1": cj1, "CJ2": cj2, "CJ5": cj5, "CJ6": cj6, "CJ8": cj8, "CJ10": cj10,
    "CJ11": cj11, "CJ12": cj12, "CK8": ck8, "CK10": ck10, "CK13": ck13_off, "CK19": ck19, "CK21": ck21, "CL1": cl1,
    "CL2": cl2, "CL5": cl5, "CL9": cl9, "CL10": cl10,
}

# (row, what is different, words the verdict has to say)
BAD = [
    ("BR3", lambda: br3(shots=1), "close-ups"),
    ("BR3", lambda: br3(extents_note="the drawing has no extents (nothing drawn)"), "nothing is drawn"),
    ("BV2", lambda: bv2(solid_also=["B"]), "not only the"),
    ("BV6", lambda: bv6(extra=["SEE DN50"]), "total_matching"),
    ("BW5", lambda: bw5(shut_after={**SHUT, "intensity": 500.0}), "locked light went"),
    ("BW5", lambda: bw5(aim={"changed": 1}), "expected a refusal"),
    ("CI2", lambda: ci2(objects=seq(1, 3, 3)), "model space went"),
    ("CI2", lambda: ci2(undone=(True, False, False)), "one Undo"),
    ("CI3", lambda: ci3(first={"created": True}), "expected a refusal"),
    ("CI4", lambda: ci4(owner="Model"), "not on the sheet"),
    ("CI6", lambda: ci6(unit=r"{\C1;AHU-07}"), "inside the red part"),
    ("CI6", lambda: ci6(room="ROOM 30"), "height it had"),
    ("CI8", lambda: ci8(raised=100), "at Z 1100"),
    ("CI9", lambda: ci9(vertices=3), "four corners"),
    ("CI10", lambda: ci10("30", "30", "30", "30"), "read"),
    ("CI11", lambda: ci11(total=3), "not the one text"),
    ("CI12", lambda: ci12(layer_made=True), "NEW-A"),
    ("CJ1", lambda: cj1(dash_left=False), "dash lines"),
    ("CJ2", lambda: cj2(second={"deleted": True}), "expected a refusal"),
    ("CJ5", lambda: cj5(left_behind=True), "left its layer"),
    ("CJ6", lambda: cj6(deleted=True), "originals_deleted"),
    ("CJ8", lambda: cj8(after={**SETUP, "LC-CJ8-A": {"CanonicalMediaName": "ISO_A3"}}), "reads differently"),
    ("CJ10", lambda: cj10(after=(6, 6)), "after two refusals"),
    ("CJ11", lambda: cj11(line="DONE - 1 change."), "does not name the exposure"),
    ("CJ12", lambda: cj12(duct_frozen=True), "Freeze reads"),
    ("CK8", lambda: ck8(undo=UNDONE), "expected a refusal"),
    ("CK10", lambda: ck10(line="NOTHING CHANGED - the job ran."), "not REFUSED"),
    ("CK13", lambda: ck13_off(0, 3, 3, 3, 0), "not one circle at a time"),
    ("CK19", lambda: ck19(first=UNDONE), "expected a refusal"),
    ("CK21", lambda: ck21(undo=UNDONE), "expected a refusal"),
    ("CK19", lambda: ck19(first=refusal("A save, an export or another file job came after it ('Export', 12:00).")), "name the save"),
    ("CL1", lambda: cl1(found=four("CL1", ("text", "mleader", "table"))), "dimension"),
    ("CL2", lambda: cl2(copies=1), "2 copies"),
    ("CL5", lambda: cl5(said="Not searched, because the text would not be read."), "balloon"),
    ("CL9", lambda: cl9(total=3000.0), "not 3000 + 628.32"),
    ("CL9", lambda: cl9(left={"circle": 1}), "length_not_counted"),
    ("CL10", lambda: cl10(count=5), "list: 5"),
]


def test_every_row_has_a_right_and_a_wrong_recording():
    assert set(GOOD) == set(CHECKS)
    assert {row for row, _, _ in BAD} == set(CHECKS)


@pytest.mark.parametrize("row", sorted(GOOD))
def test_the_right_answer_passes(monkeypatch, row):
    verdict = run(monkeypatch, row, GOOD[row]())
    assert verdict.passed, verdict.evidence


@pytest.mark.parametrize(("row", "answers", "words"), BAD, ids=[f"{row}-{n}" for n, (row, _, _) in enumerate(BAD)])
def test_a_wrong_answer_fails(monkeypatch, row, answers, words):
    verdict = run(monkeypatch, row, answers())
    assert not verdict.passed and not verdict.refused, verdict.evidence
    assert words in verdict.evidence, verdict.evidence


def test_ck13_with_ask_to_keep_on_takes_all_three(monkeypatch):
    verdict = run(monkeypatch, "CK13", ck13_on(), ask_to_keep=True)
    assert verdict.passed, verdict.evidence
    verdict = run(monkeypatch, "CK13", ck13_on(removed=("c",)), ask_to_keep=True)
    assert not verdict.passed and "removed" in verdict.evidence, verdict.evidence


@pytest.mark.parametrize(("raw", "red"), [
    (r"AHU-07{\C1;}", False), (r"{\C1;AHU-07}", True), (r"{\C1;01}AHU-07", False), (r"\C1;AHU-07", True),
])
def test_what_is_red(raw, red):
    assert checks._red_at(raw, raw.index("AHU-07")) is red


def test_the_rows_need_what_they_use():
    needs = {check.row: set(check.needs) for check in checks.CHECKS}
    assert needs["CK8"] == {"admin"} and needs["CK19"] == {"publish"}
    assert needs["CK21"] == {"new_plugin"} and needs["BR3"] == set()
    assert needs["BW5"] == {"new_plugin", "no_erase_question"}
    for row in ("CI2", "CI3", "CI12", "CJ1", "CJ2", "CJ6"):
        assert needs[row] == {"no_erase_question"}, row
    assert [check.row for check in checks.CHECKS if check.keeps] == ["CK13"]


def test_the_runner_has_every_row_once_and_none_left_by_hand():
    by_hand = load("live_check_open_issues").BY_EYE
    assert not set(CHECKS) & set(by_hand)
    assert set(CHECKS) <= {check.row for check in runner.CHECKS}
