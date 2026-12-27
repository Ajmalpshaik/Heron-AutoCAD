"""The rows that erase (AA, AB, AC, AD, AI, AP, AQ, AR, BC, BD, BG) judge right from recorded answers.

The recording is a little drawing kept in memory: each tool's recorded answer
also changes it, so the runner's own reads and Ctrl+Z have something to read.
A "flaw" makes one of those answers wrong, and the row must then FAIL.
"""

from __future__ import annotations

import copy
import json
import math
from typing import Any

import pytest
from live_fakes import load, play

erasing = load("live_check_erasing")
lc = load("live_common")
CHECKS = {c.row: c for c in erasing.CHECKS}


class Drawing:
    def __init__(self, flaw: str | None = None):
        self.flaw = flaw
        self.state: dict[str, Any] = {"things": {}, "layers": {"0"}, "blocks": set(), "items": {}, "part": None}
        self.past: list[dict[str, Any]] = []
        self.drawn = 0

    @property
    def things(self) -> dict[str, dict[str, Any]]:
        return self.state["things"]

    def add(self, **props: Any) -> str:
        self.drawn += 1
        handle = f"H{self.drawn}"
        self.things[handle] = props
        return handle

    def mark(self) -> None:
        """A job's undo step begins."""
        self.past.append(copy.deepcopy(self.state))

    def undo(self, **_: Any) -> dict[str, Any]:
        if self.flaw != "undo":
            self.state = self.past.pop()
        return {"undone": True}

    def shape(self, op: dict[str, Any]) -> str:
        kind = op["type"]
        props: dict[str, Any] = {"type": kind, "Layer": op.get("layer", "0"), "Color": op.get("color", 256),
                                 "Linetype": "ByLayer", "op": op}
        if kind == "line":
            props["Length"] = math.dist(op["start"], op["end"])
        if kind == "circle":
            props["Center"] = [*op["center"], 0.0]
            props["Radius"] = op["radius"]
        return self.add(**props)

    def batch_draw(self, operations: list[dict[str, Any]], **_: Any) -> dict[str, Any]:
        handles = [self.shape(op) for op in operations]
        return {"created": len(handles), "handles": handles}

    def answers(self, **more: Any) -> dict[str, Any]:
        base = {
            "autocad_batch_draw": self.batch_draw,
            "lc.in_front": None,
            "lc.objects": lambda: len(self.things),
            "lc.exists": lambda handle: handle in self.things,
            "lc.read_props": lambda handle, names: {n: self.things[handle].get(n) for n in names},
            "lc.by_hand_undo": lambda: self.undo() and None,
            "lc.by_hand_block": lambda name, parts: self.state["blocks"].add(name),
            "lc.names_in": lambda table: sorted(self.state["layers" if table == "Layers" else "blocks"]),
            "autocad_insert_block": self.insert,
        }
        base.update(more)
        return base

    def insert(self, block_name: str, position: list[float], attributes: dict | None = None, **_: Any) -> dict[str, Any]:
        return {"handle": self.add(type="insert", Name=block_name, at=position, attributes=attributes or {},
                                   attr_layer="0")}


def said(payload: dict[str, Any], erased: int = 0, first: str = "DONE - Heron in AutoCAD did it.") -> str:
    payload = {**payload, "heron_changes": {"added": 0, "modified": 0, "erased": erased}}
    return f"{first}\n\n{json.dumps(payload)}"


def origin(row: str) -> tuple[float, float]:
    return lc.origin(row)


# ---- the tools' recorded answers ------------------------------------------------


def trim_circle(d: Drawing, handle: str) -> str:
    circle = d.things[handle]
    d.mark()
    del d.things[handle]
    arc = d.add(type="arc", ObjectName="AcDbArc", Center=circle["Center"], Radius=100.0, StartAngle=math.pi,
                ArcLength=100 * math.pi, Length=100 * math.pi, Layer=circle["Layer"],
                Color=1 if d.flaw == "look" else circle["Color"], Linetype=circle["Linetype"])
    return said({"done": 1, "objects": [{"handle": handle, "replaced_by": arc}]}, 1)


def explode(d: Drawing):
    def answer(handles: list[str], allow_attribute_loss: bool = False, **_: Any) -> str:
        handle = handles[0]
        values = d.things[handle]["attributes"]
        if values and not allow_attribute_loss and d.flaw != "skip":
            reason = f"it has attributes (TAG={values['TAG']}); exploded, they would show their tag names"
            return said({"exploded": 0, "objects": [], "skipped": [{"handle": handle, "reason": reason}]},
                        first="NOTHING CHANGED - skipped.")
        d.mark()
        del d.things[handle]
        pieces = [d.add(type="line") for _ in range(4)]
        row = {"handle": handle, "new_handles": pieces}
        if values:
            row["attributes"] = values
        return said({"exploded": 1, "objects": [row], "skipped": []}, 1)

    return answer


def join_two(d: Drawing):
    def answer(handles: list[str]) -> str:
        a, b = handles
        d.mark()
        d.things[a]["Length"] = 1800.0
        del d.things[b]
        if d.flaw == "twice":  # Ctrl+Z gives B back but leaves A long under it
            d.past[-1]["things"][a]["Length"] = 1800.0
        return said({"joined": 2, "handle": a, "kind": "line", "removed": [b]}, 1)

    return answer


def sequence_run(d: Drawing, a: str, b: str) -> str:
    d.mark()
    c = d.add(type="line", Length=500.0)
    d.things[a]["Length"] = 1800.0
    del d.things[b]
    first = "NOTHING CHANGED - nothing." if d.flaw == "line" else "DONE - Heron in AutoCAD did it."
    steps = [{"result": {"handle": c}}, {"result": {"handle": a}}]
    return said({"ran": 2, "failed": 0, "steps": steps}, 1, first)


def add_solid(d: Drawing):
    def answer(shape: str, base: list[float], layer: str, color: int, **sizes: Any) -> dict[str, Any]:
        volume = (sizes["length"] * sizes["width"] * sizes["height"] if shape == "box"
                  else math.pi * sizes["radius"] ** 2 * sizes["height"])
        return {"handle": d.add(type="solid", Volume=float(volume), Layer=layer, Color=color)}

    return answer


def path_point(path: dict[str, Any], distance: float) -> tuple[list[float], float]:
    """A place along the path and its heading in radians."""
    if path["type"] == "arc":
        angle = distance / path["radius"]
        return ([path["center"][0] + path["radius"] * math.cos(angle),
                 path["center"][1] + path["radius"] * math.sin(angle)], angle + math.pi / 2)
    points = path.get("points") or [path["start"], path["end"]]
    for a, b in zip(points, points[1:], strict=False):
        leg = math.dist(a, b)
        if distance <= leg + 1e-9:
            return ([a[0] + (b[0] - a[0]) * distance / leg, a[1] + (b[1] - a[1]) * distance / leg],
                    math.atan2(b[1] - a[1], b[0] - a[0]))
        distance -= leg
    raise AssertionError("off the end of the path")


def path_length(path: dict[str, Any]) -> float:
    if path["type"] == "arc":
        return path["radius"] * math.radians(path["end_angle"] - path["start_angle"])
    points = path.get("points") or [path["start"], path["end"]]
    return sum(math.dist(a, b) for a, b in zip(points, points[1:], strict=False))


def make_array(d: Drawing):
    def answer(handles: list[str], pattern: str, **asked: Any) -> str:
        source = d.things[handles[0]]
        at = source["at"] if source["type"] == "insert" else source["Center"][:2]
        items: list[dict[str, Any]] = []
        if pattern == "path":
            path = d.things[asked["path"]]["op"]
            total = path_length(path)
            count = asked.get("count") or int(total / asked["spacing"] + 1e-9) + 1
            step = asked.get("spacing") or total / (count - 1)
            start = path_point(path, 0)[1]
            for i in range(count):
                point, heading = path_point(path, min(i * step, total))
                turn = heading - start if asked.get("align_items", True) and d.flaw != "align" else 0.0
                items.append({"centre": point, "rotation": turn})
        elif pattern == "rectangular":
            sign = -1 if d.flaw == "direction" else 1
            items = [{"centre": [at[0] + c * sign * asked["column_spacing"], at[1] + r * sign * asked["row_spacing"]],
                      "rotation": 0.0}
                     for r in range(asked["rows"]) for c in range(asked["columns"])]
        else:
            centre, count = asked["center"], asked["count"]
            fill = asked.get("fill_angle", 360)
            if d.flaw == "radians":
                fill = math.degrees(fill) % 360
            step = fill / count if fill == 360 else fill / (count - 1)
            radius = math.dist(at, centre)
            for i in range(count):
                angle = math.radians(step * i)
                items.append({"centre": [centre[0] + radius * math.cos(angle), centre[1] + radius * math.sin(angle)],
                              "rotation": angle if asked.get("rotate_items", True) else 0.0})
        if d.flaw == "count":
            items = items[:-1]
        d.mark()
        del d.things[handles[0]]
        made = d.add(type="array")
        d.state["items"][made] = items
        return said({"created": True, "handle": made, "associative": True, "items": len(items)}, 1)

    return answer


def add_region(d: Drawing):
    def answer(handles: list[str], erase_outlines: bool = False) -> str:
        first = d.things[handles[0]]
        if d.state.get("locked") == first["Layer"] and d.flaw != "locked":
            return f"Error: {handles[0]} is on the locked layer '{first['Layer']}', so it could not be erased."
        if len(handles) == 6 and d.flaw != "loose_ignored":
            return "Error: AutoCAD would not make a region from these."
        if len(handles) >= 5:
            areas = [1_000_000.0, math.pi * 200**2]
        else:
            areas = [500_000.0]
        d.mark()
        if erase_outlines:
            for handle in handles:
                del d.things[handle]
        regions = [{"handle": d.add(type="region", Area=area)} for area in areas]
        return said({"created": len(regions), "regions": regions}, len(handles) if erase_outlines else 0)

    return answer


# ---- one recording a row --------------------------------------------------------


def aa3(d: Drawing) -> dict[str, Any]:
    o = origin("AA3")

    def trim(handles: list[str], **_: Any) -> str:
        if d.things[handles[0]]["type"] == "circle":
            return trim_circle(d, handles[0])
        d.mark()
        flat = [600, 500, 0, 500, 0, 0, 600, 0]
        d.things[handles[0]].update(
            Closed=False, Length=2200.0 if d.flaw == "long" else 1700.0,
            Coordinates=[v + o[i % 2] for i, v in enumerate(flat)])
        return said({"done": 1, "objects": [{"handle": handles[0], "cut_away": 1}]})

    return d.answers(autocad_trim_extend=trim)


def aa10(d: Drawing) -> dict[str, Any]:
    o = origin("AA10")

    def join(handles: list[str]) -> str:
        if len(handles) == 2:
            a, b = handles
            d.mark()
            d.things[a]["Length"] = 1000.0
            del d.things[b]
            return said({"joined": 2, "handle": a, "kind": "line", "removed": [b]}, 1)
        d.mark()
        for handle in handles:
            del d.things[handle]
        flat = [0, 0, 500, 0, 700, -200, 700, -500]
        chord = d.flaw == "flat_arc"
        made = d.add(type="polyline", Layer="LC-AA10", Coordinates=[v + o[i % 2] for i, v in enumerate(flat)],
                     Length=1082.842712 if chord else 500 + 100 * math.pi + 300)
        return said({"joined": 3, "handle": made, "kind": "polyline", "removed": handles}, 3)

    return d.answers(autocad_join_curves=join)


def aa13(d: Drawing) -> dict[str, Any]:
    return d.answers(autocad_explode=explode(d), autocad_make_block={"created": True, "handle": None})


def ab7(d: Drawing) -> dict[str, Any]:
    def layer(name: str) -> None:
        d.state["layers"].add(name)

    def part(name: str, parts: list[dict[str, Any]]) -> None:
        d.state["part"] = parts[0]["layer"]

    def attribute(handle: str, values: dict[str, Any]) -> dict[str, Any]:
        if values:
            d.things[handle]["attr_layer"] = values["Layer"]
        return {"Layer": d.things[handle]["attr_layer"]}

    def draw_line(layer: str, **_: Any) -> dict[str, Any]:
        return {"handle": d.add(type="line", Layer=layer)}

    def merge(layers: list[str], into: str, confirm: bool = False) -> str:
        if not confirm:
            counts = {"DUCT": {"drawing": 3, "blocks": 1, "attributes": 1}}
            return said({"confirmed": False, "would_move": 5, "counts": counts}, first="NOTHING CHANGED - listed.")
        d.mark()
        for thing in d.things.values():
            for key in ("Layer", "attr_layer"):
                if thing.get(key) == "DUCT":
                    thing[key] = into
        if d.flaw != "block":
            d.state["part"] = into
        d.state["layers"].discard("DUCT")
        return said({"confirmed": True, "moved": 5, "removed": ["DUCT"]}, 1)

    return d.answers(**{
        "lc.fresh": "Own.dwg", "lc.close_drawing": None, "lc.by_hand_layer": layer, "lc.by_hand_block": part,
        "lc.by_hand_attribute": attribute, "lc.by_hand_lock": None, "lc.layer_property": True,
        "lc.block_parts": lambda name: [{"Layer": d.state["part"]}],
        "autocad_draw_line": draw_line, "autocad_make_block": {"created": True, "handle": None},
        "autocad_merge_layers": merge,
    })


def ac1(d: Drawing) -> dict[str, Any]:
    def block(name: str, handles: list[str], **_: Any) -> str:
        d.mark()
        del d.things[handles[0]]
        d.state["blocks"].add(name)
        insert = d.add(type="insert", Name=name, InsertionPoint=[0.0, 0.0, 0.0])
        return said({"created": True, "handle": insert, "block": name}, 1)

    return d.answers(autocad_make_block=block, **{"lc.fresh": "Own.dwg", "lc.close_drawing": None})


def ac1_attributes(flaw: str | None) -> dict[str, Any]:
    hidden = flaw != "visible"
    return {
        "definitions": {
            "TAG": {"text": "V-101", "invisible": False, "constant": False},
            "SIZE": {"text": "DN50", "invisible": hidden, "constant": False},
            "MAKE": {"text": "ACME", "invisible": False, "constant": True},
        },
        "insert": {
            "TAG": {"text": "V-101", "invisible": False, "at": [0.0, 0.0, 0.0]},
            "SIZE": {"text": "DN50", "invisible": hidden, "at": [0.0, -150.0, 0.0]},
        },
    }


def ad2(d: Drawing) -> dict[str, Any]:
    def overkill(handles: list[str], confirm: bool = False, **_: Any) -> str:
        kept, *gone = handles
        if not confirm:
            return said({"confirmed": False, "plan_id": "p1", "erase": [{"handle": h} for h in gone],
                         "change": [{"handle": kept}]}, first="NOTHING CHANGED - listed.")
        d.mark()
        for handle in gone:
            del d.things[handle]
        if d.flaw != "stretch":
            d.things[kept]["Length"] = 1500.0
        return said({"confirmed": True}, 3)

    return d.answers(autocad_overkill=overkill)


AI7_SWEPT = math.pi / 2 - math.acos((500 * math.sqrt(0.5) - 70) / 500)


def ai7(d: Drawing) -> dict[str, Any]:
    o = origin("AI7")
    calls: list[int] = []

    def cut(block_handles: list[str], **_: Any) -> str:
        calls.append(1)
        if len(calls) == 1:
            piece = d.add(type="polyline")
            return said({"broken": 1, "new_handles": [piece], "removed": [], "skipped": []})
        loop = next(h for h, t in d.things.items() if t.get("op", {}).get("closed"))
        d.things[loop].update(Closed=False, Length=600 * math.pi - 600 * math.asin(70 / 300))
        new = [d.add(type="polyline")] if d.flaw == "two_pieces" else []
        return said({"broken": 1, "new_handles": new, "removed": [], "skipped": []})

    def info(handle: str) -> dict[str, Any]:
        arc = {"kind": "arc", "centre": [o[0] + 1000, o[1] + 500], "radius": 500.0}
        segments = [{"kind": "line"}] + ([] if d.flaw == "chord" else [arc])
        return {"segments": segments, "total_length": 1000 + 500 * AI7_SWEPT}

    return d.answers(autocad_break_at_blocks=cut, autocad_polyline_info=info)


def ap3(d: Drawing) -> dict[str, Any]:
    def lock(layer: str, locked: bool = True) -> None:
        d.state["locked"] = layer

    def draw(operations: list[dict[str, Any]], **_: Any) -> dict[str, Any]:
        out = d.batch_draw(operations)
        d.state["locked"] = None
        return out

    return d.answers(autocad_add_region=add_region(d), autocad_batch_draw=draw, **{"lc.by_hand_lock": lock})


def arrayed(d: Drawing) -> dict[str, Any]:
    return d.answers(autocad_associative_array=make_array(d))


def ar12(d: Drawing) -> dict[str, Any]:
    def union(operation: str, handle: str, others: list[str]) -> str:
        d.mark()
        d.things[handle]["Volume"] = 2.0 * erasing.BOX_VOLUME
        del d.things[others[0]]
        return said({"consumed": others}, 1)

    def separate(handle: str) -> str:
        solid = d.things[handle]
        if solid["Volume"] == erasing.BOX_VOLUME:
            return f"Error: {handle} is one piece already: there is nothing to separate."
        d.mark()
        solid["Volume"] = float(erasing.BOX_VOLUME)
        new = d.add(type="solid", Volume=float(erasing.BOX_VOLUME), Layer=solid["Layer"],
                    Color=1 if d.flaw == "colour" else solid["Color"])
        return said({"piece_count": 2, "pieces": [{"handle": handle}, {"handle": new}]})

    return d.answers(autocad_add_solid=add_solid(d), autocad_solid_boolean=union, autocad_separate_solid=separate)


def bc1(d: Drawing) -> dict[str, Any]:
    return d.answers(autocad_join_curves=join_two(d))


def bc3(d: Drawing) -> dict[str, Any]:
    return d.answers(autocad_join_curves=join_two(d), autocad_undo_last=d.undo)


def bc4(d: Drawing) -> dict[str, Any]:
    return d.answers(autocad_explode=explode(d))


def bc5(d: Drawing) -> dict[str, Any]:
    def broken(handle: str, **_: Any) -> str:
        d.mark()
        del d.things[handle]
        arc = d.add(type="arc", Length=(100 if d.flaw == "half" else 150) * math.pi)
        return said({"replaced_by": arc}, 1)

    return d.answers(autocad_trim_extend=lambda handles, **_: trim_circle(d, handles[0]), autocad_break_curve=broken)


def bc7(d: Drawing) -> dict[str, Any]:
    def delete(handles: list[str], confirm: bool) -> str:
        d.mark()
        for handle in handles:
            del d.things[handle]
        return said({"deleted": 2, "handles": handles}, 0 if d.flaw == "uncounted" else 2)

    return d.answers(autocad_delete_entities=delete)


def bd2(d: Drawing) -> dict[str, Any]:
    def create(name: str) -> dict[str, Any]:
        d.state["layers"].add(name)
        return {"created": True, "name": name}

    def delete(name: str, confirm: bool) -> str:
        d.mark()
        d.state["layers"].discard(name)
        return said({"deleted": True, "layer": name}, 0 if d.flaw == "uncounted" else 1)

    return d.answers(autocad_create_layer=create, autocad_delete_layer=delete,
                     **{"lc.has_layer": lambda name: name in d.state["layers"]})


def bg2(d: Drawing) -> dict[str, Any]:
    def run(steps: list[dict[str, Any]]) -> str:
        return sequence_run(d, *steps[1]["args"]["handles"])

    return d.answers(autocad_sequence=run, autocad_undo_last=d.undo)


def bg4(d: Drawing) -> dict[str, Any]:
    def saved(action: str, name: str, inputs: dict | None = None, **_: Any) -> Any:
        if action == "run":
            return sequence_run(d, inputs["a"], inputs["b"])
        return {"action": action, "name": name}

    return d.answers(autocad_saved_command=saved, autocad_undo_last=d.undo)


def bg5(d: Drawing) -> dict[str, Any]:
    def boolean(operation: str, handle: str, others: list[str]) -> str:
        d.mark()
        if operation == "union":
            d.things[handle]["Volume"] = (2.0 if d.flaw == "volume" else 1.5) * erasing.BOX_VOLUME
        else:
            d.things[handle]["Volume"] -= math.pi * 100**2 * 100
        del d.things[others[0]]
        return said({"consumed": others}, 1)

    return d.answers(autocad_add_solid=add_solid(d), autocad_solid_boolean=boolean)


def bg6(d: Drawing) -> dict[str, Any]:
    def block(name: str, handles: list[str], keep_originals: bool = False, **_: Any) -> str:
        d.mark()
        d.state["blocks"].add(name)
        if keep_originals:
            if d.flaw == "erased":
                del d.things[handles[0]]
            return said({"created": True, "handle": None}, 1 if d.flaw == "erased" else 0)
        del d.things[handles[0]]
        return said({"created": True, "handle": d.add(type="insert", Name=name)}, 1)

    return d.answers(autocad_make_block=block)


def bg8(d: Drawing) -> dict[str, Any]:
    return d.answers(autocad_add_region=add_region(d))


# row -> (its recording, the flaws that must each FAIL it)
ROWS: dict[str, tuple[Any, tuple[str, ...]]] = {
    "AA3": (aa3, ("undo", "long", "look")),
    "AA10": (aa10, ("undo", "flat_arc")),
    "AA13": (aa13, ("undo", "skip")),
    "AB7": (ab7, ("undo", "block")),
    "AC1": (ac1, ("undo", "visible")),
    "AD2": (ad2, ("undo", "stretch")),
    "AI7": (ai7, ("chord", "two_pieces")),
    "AP3": (ap3, ("undo", "locked")),
    "AQ1": (arrayed, ("undo", "count")),
    "AQ2": (arrayed, ("undo", "align")),
    "AQ3": (arrayed, ("undo", "direction")),
    "AQ4": (arrayed, ("undo", "radians")),
    "AR12": (ar12, ("undo", "colour")),
    "BC1": (bc1, ("undo", "twice")),
    "BC3": (bc3, ("undo",)),
    "BC4": (bc4, ("undo",)),
    "BC5": (bc5, ("undo", "half")),
    "BC7": (bc7, ("undo", "uncounted")),
    "BD2": (bd2, ("undo", "uncounted")),
    "BG2": (bg2, ("undo", "line")),
    "BG4": (bg4, ("undo",)),
    "BG5": (bg5, ("undo", "volume")),
    "BG6": (bg6, ("undo", "erased")),
    "BG7": (arrayed, ("undo", "count")),
    "BG8": (bg8, ("undo",)),
}


def run_row(monkeypatch: Any, row: str, flaw: str | None = None):
    drawing = Drawing(flaw)

    async def items(ctx: Any, handle: str) -> list[dict[str, Any]]:
        return drawing.state["items"][handle]

    async def attributes(ctx: Any, handle: str, block: str) -> dict[str, Any]:
        return ac1_attributes(flaw)

    monkeypatch.setattr(erasing, "array_items", items)
    monkeypatch.setattr(erasing, "attributes_as_made", attributes)
    return play(monkeypatch, CHECKS[row], ROWS[row][0](drawing))


def test_every_row_has_a_recording():
    assert set(ROWS) == set(CHECKS)
    assert erasing.BY_EYE == {}


@pytest.mark.parametrize("row", ROWS)
def test_the_right_answers_pass(monkeypatch, row):
    verdict = run_row(monkeypatch, row)
    assert verdict.passed, verdict.evidence


@pytest.mark.parametrize(("row", "flaw"), [(row, flaw) for row, (_, flaws) in ROWS.items() for flaw in flaws])
def test_a_wrong_answer_fails(monkeypatch, row, flaw):
    verdict = run_row(monkeypatch, row, flaw)
    assert not verdict.passed and not verdict.refused, verdict.evidence


def test_a_loose_line_that_addregion_ignores_also_passes(monkeypatch):
    verdict = run_row(monkeypatch, "AP3", "loose_ignored")
    assert verdict.passed, verdict.evidence
    assert "ignored it" in verdict.evidence


@pytest.mark.parametrize("row", ROWS)
def test_every_row_needs_the_erase_question_off(row):
    assert CHECKS[row].needs == {"no_erase_question"}


def test_the_saved_command_is_deleted_even_when_the_row_fails(monkeypatch):
    verdict = run_row(monkeypatch, "BG4", "undo")
    assert [c["action"] for c in verdict.called("autocad_saved_command")] == ["save", "run", "delete"]
