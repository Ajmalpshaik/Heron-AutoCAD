"""Live checks that ask one tool twice: once with the plug-in's fast read, once over COM (AS, AU, BB, BE, BI, BJ, BK).

Run by ``live_check.py``; see ``live_common.py`` for the rules every check keeps.

The rows compare the plug-in's answer, character by character, with the same call on a
server started with ``--no-bridge``. One process can do both. Every fast way of a tool goes
through ``_shared.faster_read`` or ``_shared.faster_change``, and both first ask
``_shared.plugin_runner``: None means "no plug-in in this job", and the tool then reads over
COM. That is all ``--no-bridge`` changes for them. ``the_way`` puts None in that one place
for one call and puts the real one back in a ``finally``.

- The gate is never touched. It keeps its own way to the plug-in: the second call too is
  begun, looked at by the padlocks and ended by the plug-in (tests/test_live_check_compare.py
  holds it to that, through the real gate).
- A comparison counts only when the two calls really went two ways (``went_two_ways``): the
  plug-in answered the first one and says so in its own log; the second asked for the fast
  way, was turned away, and no operation of the plug-in ran. Otherwise the row is not run.
- A pass also needs numbers worked out here from what the runner drew: two empty answers
  are the same text too.

What the runner draws is a small plan of its own, never a real project drawing: the rows
that ask for one say so in their evidence.
"""

from __future__ import annotations

import csv
import io
import json
import math
import re
import time
from collections.abc import Awaitable, Callable, Coroutine, Iterator
from contextlib import contextmanager
from dataclasses import dataclass, field
from functools import wraps
from pathlib import Path
from typing import Any

import live_common as lc
from live_check_drawings import close_all_but
from live_check_open_issues import _changed_dynamic_block, data, do
from live_common import Check, Context, Failed, Refused, expect, near

import autocad_mcp.tools._shared as _shared
from autocad_mcp.acad import attribute_sheet as sheet_file
from autocad_mcp.core import connection
from autocad_mcp.core.answers import body
from autocad_mcp.tools import (
    attribute_sheet,
    drawing_report,
    layer_states,
    layers,
    query,
    standards,
    surfaces,
    takeoff,
    text_tools,
)

Call = Callable[[], Coroutine[Any, Any, Any]]
Row = Callable[[Context], Awaitable[str]]


# ---------------------------------------------------------------------------
# One call, with the plug-in's fast way or without it
# ---------------------------------------------------------------------------


@dataclass
class Asked:
    """One operation a tool asked the plug-in for: what came back, or why it did not."""

    operation: str
    answer: dict[str, Any] | None = None
    error: str | None = None


@dataclass
class Way:
    """How one call of a tool went."""

    text: str = ""
    ran: list[Asked] = field(default_factory=list)  # the plug-in's operations the tool asked for
    turned_away: int = 0  # times it asked for the plug-in and was told there is none
    selections: int = 0  # selections made over COM
    logged: list[str] | None = None  # the operations in the plug-in's own log; None: there is no log to read
    seconds: float = 0.0

    def answer(self, operation: str) -> dict[str, Any]:
        """What the plug-in answered to that operation the first time; {} for nothing."""
        return next((a.answer for a in self.ran if a.operation == operation and a.answer is not None), {})


@contextmanager
def the_way(com: bool) -> Iterator[Way]:
    """Watch what a tool asks the plug-in for; with ``com`` it is told there is no plug-in, as with --no-bridge.

    Only the tools' own door to the plug-in's operations. The gate's is another one, and stays.
    """
    way, real = Way(), _shared.plugin_runner

    def runner() -> Callable[..., dict[str, Any]] | None:
        if com:
            way.turned_away += 1
            return None
        job = real()
        if job is None:
            return None

        def ask(operation: str, args: dict[str, Any], *timeout: float) -> dict[str, Any]:
            asked = Asked(operation)
            way.ran.append(asked)
            try:
                asked.answer = job(operation, args, *timeout)
            except BaseException as exc:
                asked.error = f"{type(exc).__name__}: {exc}"
                raise
            return asked.answer

        return ask

    _shared.plugin_runner = runner
    try:
        yield way
    finally:
        _shared.plugin_runner = real


_OPERATION = re.compile(r"operation (\w+) on (.+)$")


def logged_since(ctx: Context, before: int) -> list[str] | None:
    """The operations the plug-in's log has for the runner's own drawings since that line; None with no log at all."""
    lines = lc.addin_log_lines()
    if not lines:
        return None
    new = lines[before:] if len(lines) >= before else lines  # a new day, a new file
    ours = {str(name).casefold() for name in (ctx.scratch, *ctx.extra) if name}
    found = [match for match in map(_OPERATION.search, new) if match]
    return [match[1] for match in found if re.split(r"[\\/]", match[2].strip())[-1].casefold() in ours]


async def one_way(ctx: Context, call: Call, com: bool) -> Way:
    """One call of a tool in the runner's own drawing, and how it went."""
    lines, chosen = len(lc.addin_log_lines()), connection.selections()
    with the_way(com) as way:
        started = time.monotonic()
        way.text = str(await do(ctx, call()))
        way.seconds = time.monotonic() - started
    way.selections = connection.selections() - chosen
    way.logged = logged_since(ctx, lines)
    return way


# ---------------------------------------------------------------------------
# Judging two calls
# ---------------------------------------------------------------------------

_OLD = ("does not have the operation", "and the one running is older", "filters a read only by")


def by_plugin(way: Way, operation: str, used: bool | None = True, selects: bool = True) -> None:
    """The first call: the plug-in was asked for the operation, answered, and its log has it.

    ``used``: True when its answer is the one the tool gives (nothing selected over COM); False when
    the row says the tool must not trust it and read over COM instead; None when the row leaves it open.
    """
    asked = [a for a in way.ran if a.operation == operation]
    if not asked:
        raise Refused(f"not run: the tool never asked the plug-in for {operation} (an older plug-in, or --no-bridge), "
                      "so there was nothing to compare")
    said = next((a.error for a in asked if a.error), None)
    if said and any(words in said for words in _OLD):
        raise Refused(f"{lc.NOT_THE_NEWER_PLUGIN}: this one has no {operation}")
    expect(not said, f"the plug-in was asked for {operation} and could not do it: {clean_words(said or '')[:200]}")
    if way.logged is None:
        raise Refused("not run: the plug-in's log could not be read, so nothing shows that the plug-in did it")
    expect(operation in way.logged, f"the plug-in's log has no line 'operation {operation}' for this call: {way.logged}")
    if used and selects:
        expect(way.selections == 0, f"the plug-in answered {operation}, but the tool did not use it and read over COM")
    if used is False:
        expect(way.selections > 0, f"the plug-in's answer to {operation} was used, where the row says the tool reads over COM")


def over_com(way: Way, selects: bool = True) -> None:
    """The second call: it asked for the fast way, was turned away, and the plug-in did nothing for it."""
    ran = [a.operation for a in way.ran] + (way.logged or [])
    if ran or not way.turned_away or (selects and not way.selections):
        raise Refused(f"not run: the second call did not take the COM way (the plug-in did {ran or 'nothing'}, turned away "
                      f"{way.turned_away} time(s), {way.selections} selection(s) over COM), so nothing was compared")


def clean_words(text: str) -> str:
    """Words for the evidence, without a folder of this PC in them: the register is public."""
    return re.sub(r"[A-Za-z]:[\\/][^\"\n]*[\\/]", "<folder>/", text)


def plain(raw: str, apart: tuple[str, ...] = ()) -> str:
    """The tool's own answer: without the plain first line and the notes the gate adds (heron...)."""
    words = body(raw)
    try:
        found = json.loads(words)
    except ValueError:
        return words
    if isinstance(found, dict):
        found = {key: value for key, value in found.items() if not key.startswith("heron") and key not in apart}
    return json.dumps(found, indent=1)


def first_difference(one: str, other: str) -> str:
    at = next((i for i, (a, b) in enumerate(zip(one, other, strict=False)) if a != b), min(len(one), len(other)))
    start = max(0, at - 50)
    return clean_words(f"at character {at} the plug-in has ...{one[start:at + 60]!r} and COM ...{other[start:at + 60]!r}")


def _rounded(text: str) -> str:
    """Long numbers to 12 figures: the same areas added up in another order differ in the 16th (row BB2)."""
    return re.sub(r"-?\d+\.\d+(?:[eE][-+]?\d+)?",
                  lambda m: repr(float(f"{float(m.group()):.12g}")) if len(m.group()) > 14 else m.group(), text)


def same(fast: str, com: str, what: str, apart: tuple[str, ...] = ()) -> None:
    one, other = plain(fast, apart), plain(com, apart)
    if one != other and _rounded(one) == _rounded(other):
        return
    expect(one == other, f"{what} differs: {first_difference(one, other)}")


@dataclass
class Both:
    """The two answers to one question, the same text; ``data`` is that answer (a CSV text under "text")."""

    data: dict[str, Any]
    fast: Way
    com: Way


async def both_ways(ctx: Context, what: str, call: Call, operation: str, used: bool | None = True,
                    selects: bool = True, apart: tuple[str, ...] = ()) -> Both:
    """Ask the same tool with the plug-in and over COM, prove it went two ways, and compare the answers as text.

    ``selects=False`` for a tool that reads over COM without a selection: there the count of them shows nothing.
    ``apart``: keys of the answer that have to differ (the name of the file each call writes), left out of it.
    """
    fast = await one_way(ctx, call, com=False)
    data = lc.parse(fast.text) if not body(fast.text).startswith("Error:") else {"error": lc.refusal(fast.text)}
    if "error" in data and any(w in str(data["error"]).lower() for w in ("padlock", "press heron", "not connected")):
        raise Refused(clean_words(str(data["error"])))
    by_plugin(fast, operation, used, selects)
    com = await one_way(ctx, call, com=True)
    over_com(com, selects)
    same(fast.text, com.text, what, apart)
    if "error" in data:
        raise Failed(f"{what} was refused, both ways: {clean_words(str(data['error']))[:200]}")
    return Both(data, fast, com)


HOW = ("Both ways in one process: the plug-in's log shows '{}' for the first call; for the second its fast read was "
       "withheld and it read over COM (not a second --no-bridge server)")
PLAN = "Not read: a real project drawing; this was a small plan the runner drew"


def how(*operations: str) -> str:
    return HOW.format("', '".join(f"operation {name}" for name in operations))


# ---------------------------------------------------------------------------
# What the rows draw: by hand, over COM, in a new drawing of the runner's own
# ---------------------------------------------------------------------------


def in_its_own_drawing(row: Row) -> Row:
    """The row counts whole drawings, so it works in new ones of the runner's own, closed again without saving."""

    @wraps(row)
    async def run(ctx: Context) -> str:
        already = list(ctx.extra)
        try:
            return await row(ctx)
        finally:
            await close_all_but(ctx, already)

    return run


def _curve(space: Any, p: dict[str, Any]) -> Any:
    from autocad_mcp.core.variants import apoint, double_array

    kind, at = p["kind"], apoint(*p.get("at", (0, 0, 0)))
    flat = [float(v) for x, y in p.get("points", ()) for v in (x, y)] if kind == "polyline" else [
        float(v) for q in p.get("points", ()) for v in (*q, 0.0)[:3]]
    if kind == "line":
        return space.AddLine(at, apoint(*p["to"]))
    if kind == "circle":
        return space.AddCircle(at, float(p["radius"]))
    if kind == "arc":
        return space.AddArc(at, float(p["radius"]), math.radians(p["start"]), math.radians(p["end"]))
    if kind == "ellipse":
        one = space.AddEllipse(at, apoint(float(p["major"]), 0, 0), float(p["ratio"]))
        if "end" in p:
            one.StartAngle, one.EndAngle = 0.0, math.radians(p["end"])
        return one
    if kind == "spline":
        one = space.AddSpline(double_array(flat), apoint(1, 1, 0), apoint(1, 1, 0))
        if p.get("control") or "weight" in p:
            one.PurgeFitData()  # only its control points are left, as SPLINE CV makes one
        if "weight" in p:
            one.SetWeight(1, float(p["weight"]))
        return one
    one = {"polyline": space.AddLightWeightPolyline, "polyline2d": space.AddPolyline,
           "polyline3d": space.Add3DPoly}[kind](double_array(flat))
    one.Closed = bool(p.get("closed", False))
    return one


def _dimension(space: Any, p: dict[str, Any]) -> Any:
    from autocad_mcp.core.variants import apoint

    points = [apoint(*q) for q in p["points"]]
    adds = {
        "rotated": lambda: space.AddDimRotated(*points, 0.0),
        "aligned": lambda: space.AddDimAligned(*points),
        "angular": lambda: space.AddDimAngular(*points),
        "radial": lambda: space.AddDimRadial(*points, 100.0),
        "diameter": lambda: space.AddDimDiametric(*points, 100.0),
        "arc length": lambda: space.AddDimArc(*points),
        "ordinate": lambda: space.AddDimOrdinate(*points, True),
    }
    return adds[p["how"]]()


def _definition(doc: Any, p: dict[str, Any]) -> None:
    from autocad_mcp.core.variants import apoint

    block = doc.Blocks.Add(apoint(0, 0, 0), p["name"])
    for part in p["parts"]:
        _one(doc, block, part)


def _one(doc: Any, space: Any, p: dict[str, Any]) -> Any:
    """One object of a row's own contents, drawn over COM in a space or in a block definition."""
    from autocad_mcp.core.variants import apoint, object_array

    kind, at = p["kind"], apoint(*p.get("at", (0, 0, 0)))
    if kind == "text":
        one = space.AddText(p["text"], at, 50.0)
        if p.get("centred"):
            one.Alignment = 1
            one.TextAlignmentPoint = at
    elif kind == "mtext":
        one = space.AddMText(at, 5000.0, p["text"])
    elif kind == "insert":
        one = space.InsertBlock(at, p["block"], 1.0, 1.0, 1.0, 0.0)
        values = p.get("values") or {}
        for attribute in one.GetAttributes() if values or "attributes_on" in p else ():
            if str(attribute.TagString) in values:
                attribute.TextString = values[str(attribute.TagString)]
            if "attributes_on" in p:
                doc.Layers.Add(p["attributes_on"])
                attribute.Layer = p["attributes_on"]
    elif kind == "minsert":
        one = space.AddMInsertBlock(at, p["block"], 1.0, 1.0, 1.0, 0.0, 2, 3, 1000.0, 1000.0)
    elif kind == "xref":
        one = space.AttachExternalReference(p["path"], p["block"], at, 1.0, 1.0, 1.0, 0.0, False)
    elif kind == "attribute":
        one = space.AddAttribute(50.0, int(p.get("mode", 0)), p["tag"], at, p["tag"], p.get("text", ""))
        if p.get("multiline"):
            one.MTextAttribute = True
        if p.get("centred"):
            one.Alignment = 1
            one.TextAlignmentPoint = at
    elif kind == "box":
        one = space.AddBox(at, *[float(v) for v in p["size"]])
    elif kind == "hatch":
        one = space.AddHatch(0, "SOLID", True)
        edge = _curve(space, {"kind": "polyline", "closed": True, "points": p["points"]})
        doc.Layers.Add(p["edge_on"])
        edge.Layer = p["edge_on"]
        one.AppendOuterLoop(object_array([edge]))
        one.Evaluate()
    elif kind == "viewport":
        one = space.AddPViewport(at, 100.0, 80.0)
    elif kind == "dimension":
        one = _dimension(space, p)
    else:
        one = _curve(space, p)
        if "rows" in p:
            one.ArrayRectangular(int(p["rows"]), int(p["columns"]), 1, 200.0, 200.0, 0.0)
    if "layer" in p:
        doc.Layers.Add(p["layer"])
        one.Layer = p["layer"]
    if "color" in p:
        one.Color = int(p["color"])
    if "linetype" in p:
        one.Linetype = p["linetype"]
    return one


async def build(ctx: Context, parts: list[dict[str, Any]]) -> list[str]:
    """Draw a row's own contents over COM, without Heron; the handle of each part, "" for a block definition.

    "sheet": 1 or 2 puts a part on that sheet of the drawing; the Model tab is in front again at the end.
    """

    def draw(doc: Any) -> list[str]:
        from autocad_mcp.core.connection import mark_writing

        mark_writing()  # half drawn is not drawn again when AutoCAD is busy: the row would count it twice
        tabs = [doc.Layouts.Item(i) for i in range(int(doc.Layouts.Count))]
        sheets = sorted((t for t in tabs if not t.ModelType), key=lambda t: int(t.TabOrder))
        handles, front = [], 0
        try:
            for part in parts:
                if part["kind"] == "block":
                    _definition(doc, part)
                    handles.append("")
                    continue
                if (wanted := part.get("sheet", 0)) and wanted != front:
                    doc.ActiveLayout = sheets[wanted - 1]
                    front = wanted
                handles.append(str(_one(doc, doc.PaperSpace if wanted else doc.ModelSpace, part).Handle))
        finally:
            if front:
                doc.ActiveLayout = next(t for t in tabs if t.ModelType)
        return handles

    return await lc._by_hand(ctx, "draw the row's own objects", draw)


async def strip(ctx: Context, block: str) -> int:
    """Delete the attribute definitions of a block, as BEDIT does with no ATTSYNC after it. How many."""

    def take(doc: Any) -> int:
        inside = doc.Blocks.Item(block)
        found = [part for part in (inside.Item(i) for i in range(int(inside.Count)))
                 if str(part.ObjectName) == "AcDbAttributeDefinition"]
        for part in found:
            part.Delete()
        return len(found)

    return await lc._by_hand(ctx, "delete a block's attribute definitions", take)


async def attributes(ctx: Context, handle: str) -> dict[str, Any]:
    """What COM itself gives for a placed block's attributes, by tag; a place is from the block's insertion point."""

    def look(doc: Any) -> dict[str, Any]:
        ref = doc.HandleToObject(handle)
        base = ref.InsertionPoint

        def facts(one: Any) -> dict[str, Any]:
            fields = False
            if bool(one.HasExtensionDictionary):
                kept = one.GetExtensionDictionary()
                fields = any(str(kept.GetName(kept.Item(i))) == "ACAD_FIELD" for i in range(int(kept.Count)))
            left = int(one.Alignment) == 0
            return {"text": str(one.TextString), "field": fields, "multiline": bool(one.MTextAttribute),
                    "insertion": [float(a) - float(b) for a, b in zip(one.InsertionPoint, base, strict=True)][:2],
                    "alignment": None if left else [
                        float(a) - float(b) for a, b in zip(one.TextAlignmentPoint, base, strict=True)][:2]}

        return {"has": bool(ref.HasAttributes), "listed": {str(a.TagString): facts(a) for a in ref.GetAttributes()},
                "constant": [str(a.TagString) for a in ref.GetConstantAttributes()]}

    return await lc._by_hand(ctx, "read a block's attributes", look)


async def colour_book(ctx: Context, handle: str) -> str | None:
    """Give an object a colour of one of AutoCAD's colour books; its name, or None when no book is on this PC."""

    def paint(doc: Any) -> str | None:
        version = str(doc.Application.Version).split(".")[0]
        for book, name in (("RAL CLASSIC", "RAL 1006"), ("DIC COLOR GUIDE(R)", "DIC 43"),
                           ("PANTONE(R) solid coated", "PANTONE 130 C")):
            colour = doc.Application.GetInterfaceObject(f"AutoCAD.AcCmColor.{version}")
            try:
                colour.SetColorBookColor(book, name)
                doc.HandleToObject(handle).TrueColor = colour
                if str(doc.HandleToObject(handle).TrueColor.BookName):
                    return f"{book}, {name}"
            except Exception:  # noqa: BLE001 - this book is not here
                continue
        return None

    return await lc._by_hand(ctx, "give a colour of a colour book", paint)


# ---------------------------------------------------------------------------
# The small plan several rows read
# ---------------------------------------------------------------------------

RED = 1
QUARTER = 500 * math.pi / 2  # an arc of 90 degrees and radius 500


def _attribute(tag: str, y: float, **more: Any) -> dict[str, Any]:
    return {"kind": "attribute", "tag": tag, "at": (0, y), **more}


def _valve(x: float, tag: str, size: str, layer: str, **more: Any) -> dict[str, Any]:
    return {"kind": "insert", "block": "LC-Valve", "at": (x, 3000), "layer": layer,
            "values": {"TAG": tag, "SIZE": size}, **more}


BLOCKS: list[dict[str, Any]] = [
    {"kind": "block", "name": "LC-Valve", "parts": [
        {"kind": "circle", "radius": 100}, _attribute("TAG", 150), _attribute("SIZE", 250)]},
    {"kind": "block", "name": "LC-Title", "parts": [
        {"kind": "line", "to": (180, 0)}, _attribute("SHEET_NO", 10), _attribute("REV", 80)]},
]
MODEL: list[dict[str, Any]] = [
    *[{"kind": "line", "at": (0, 500 * i), "to": (3000, 500 * i), "layer": "M-DUCT"} for i in range(4)],
    {"kind": "polyline", "points": [(4000, 0), (5000, 0), (5000, 500)], "layer": "M-DUCT"},
    {"kind": "circle", "at": (6000, 0), "radius": 100, "layer": "M-DUCT"},
    {"kind": "arc", "at": (8000, 0), "radius": 500, "start": 0, "end": 90, "layer": "M-PIPE"},
    _valve(0, "V-1", "DN50", "M-PIPE"), _valve(1000, "V-2", "DN50", "M-PIPE"), _valve(2000, "V-3", "DN80", "M-PIPE"),
    _valve(3000, "E-1", "DN80", "E-POWER", color=RED),
    {"kind": "text", "text": "DN50", "at": (0, 5000), "layer": "E-POWER"},
    {"kind": "mtext", "text": r"{\fArial|b1;DUCT} RISER\PLEVEL 1", "at": (0, 6000), "layer": "E-POWER"},
    {"kind": "dimension", "how": "aligned", "points": [(0, 0), (3000, 0), (1500, -500)], "layer": "E-POWER"},
    {"kind": "line", "at": (0, 7000), "to": (100, 7000), "layer": "0", "color": RED, "linetype": "Continuous"},
]
SHEETS: list[dict[str, Any]] = [
    part for n in (1, 2) for part in (
        {"kind": "insert", "block": "LC-Title", "at": (10, 10), "layer": "G-TITLE", "sheet": n,
         "values": {"SHEET_NO": f"M-10{n}", "REV": "A"}},
        {"kind": "viewport", "at": (150, 120), "layer": "G-TITLE", "sheet": n})
]
# The plan as counted by hand: what each answer has to say of it.
MODEL_TYPES = {"line": 5, "block": 4, "polyline": 1, "circle": 1, "arc": 1, "text": 1, "mtext": 1, "dimension": 1}
REPORT_TYPES = {("block reference" if kind == "block" else kind): count for kind, count in MODEL_TYPES.items()}  # its own word
MODEL_TOTAL = 15
DUCT_LENGTH = 4 * 3000 + 1500 + 2 * math.pi * 100  # four lines, the polyline, the circle's edge
RED_LINE = len(BLOCKS) + len(MODEL) - 1  # its place in the list, for its handle
RED_VALVE = len(BLOCKS) + 10


async def small_plan(ctx: Context, name: str | None = None) -> list[str]:
    """A new drawing with the plan on 4 layers, two sheets, a title block and a viewport on each. The handles."""
    await lc.fresh(ctx, name)
    return await build(ctx, [*BLOCKS, *MODEL, *SHEETS])


def rows_by(answer: dict[str, Any], key: str) -> dict[Any, dict[str, Any]]:
    return {row.get(key): row for row in answer.get("rows") or []}


def count_of(answer: dict[str, Any], block: str) -> int:
    return sum(int(row["count"]) for row in answer.get("rows") or [] if row.get("block") == block)


# ---------------------------------------------------------------------------
# AS - counts and extents
# ---------------------------------------------------------------------------


def _plan_is_counted(found: dict[str, Any]) -> None:
    types = dict(found.get("by_type") or {})
    views = types.pop("viewport", 0)
    want = {**MODEL_TYPES, "block": MODEL_TYPES["block"] + 2}
    expect(types == want, f"model space and the two title blocks are {want}, and the answer says {types}")
    expect(views >= 2, f"two viewports were put on the sheets, and the answer counts {views}")
    expect(found.get("total_matching") == MODEL_TOTAL + 2 + views, f"the total is {found.get('total_matching')}")
    on = found.get("by_layer") or {}
    expect((on.get("M-DUCT"), on.get("M-PIPE"), on.get("E-POWER"), on.get("G-TITLE")) == (6, 4, 4, 4),
           f"6, 4, 4 and 4 objects were drawn on the four layers, and the answer says {on}")


@in_its_own_drawing
async def as1_the_summary_is_the_same_both_ways(ctx: Context) -> str:
    await small_plan(ctx)
    both = await both_ways(ctx, "the summary", lambda: query.autocad_list_entities(summary_only=True), "count_entities")
    _plan_is_counted(both.data)
    return (f"{both.data['total_matching']} objects, {len(both.data['by_type'])} types, the 2 title blocks and the "
            f"viewports of 2 sheets among them: the same text, key order too. {how('count_entities')}. {PLAN}")


@in_its_own_drawing
async def as2_a_filtered_summary_is_the_same_both_ways(ctx: Context) -> str:
    await small_plan(ctx)
    said = []
    for asked, want, operation in (
        ({"layer": "M-*"}, 10, "count_entities"), ({"layer": "m-duct"}, 6, "count_entities"),
        ({"entity_type": "dimension"}, 1, "count_entities"), ({"block_name": "LC-Valve"}, 4, "block_attributes"),
        ({"color": "red"}, 2, "count_entities"), ({"layer": "LC-NOT-THERE"}, 0, "count_entities"),
    ):
        both = await both_ways(ctx, f"the summary of {asked}",
                               lambda asked=asked: query.autocad_list_entities(summary_only=True, **asked), operation)
        got = both.data.get("total_matching")
        expect(got == want, f"{asked}: {want} drawn, and the answer says {got}")
        said.append(f"{next(iter(asked.values()))}: {got}")
    return f"six filters, each the same text both ways ({', '.join(said)}). {how('count_entities', 'block_attributes')}. {PLAN}"


MANY = 2000


def _quicker(both: Both, what: str) -> str:
    """Pass: the plug-in needs at most half the time. Both times are said."""
    said = f"{what}: {both.fast.seconds:.2f} s with the plug-in, {both.com.seconds:.2f} s over COM"
    expect(both.fast.seconds * 2 <= both.com.seconds, f"the plug-in is not clearly faster. {said}")
    return said


@in_its_own_drawing
async def as3_the_plugin_counts_faster(ctx: Context) -> str:
    await lc.fresh(ctx)
    await build(ctx, [{"kind": "line", "to": (100, 0), "layer": "M-DUCT", "rows": 40, "columns": MANY // 40}])
    both = await both_ways(ctx, "the summary", lambda: query.autocad_list_entities(summary_only=True), "count_entities")
    expect((both.data.get("by_type") or {}).get("line") == MANY, f"{MANY} lines were drawn: {both.data.get('by_type')}")
    return f"{_quicker(both, f'{MANY} lines')}, the same text. {how('count_entities')}. Not timed: the 20,000 objects of the row"


SOLID: list[dict[str, Any]] = [
    {"kind": "block", "name": "LC-Post", "parts": [{"kind": "circle", "radius": 50}]},
    {"kind": "line", "to": (1000, 0), "layer": "LC-AS4"},
    {"kind": "text", "text": "AHU", "at": (100, 100), "layer": "LC-AS4"},
    {"kind": "insert", "block": "LC-Post", "at": (700, 500), "layer": "LC-AS4"},
    {"kind": "box", "at": (500, 1000, 250), "size": (200, 200, 500), "layer": "LC-AS4"},
]


def _extents_are_right(found: dict[str, Any]) -> None:
    got = [*(found.get("min") or [None] * 3), *(found.get("max") or [None] * 3)]
    expect(len(got) == 6 and all(near(g, w, 1e-3) for g, w in zip(got, (0, 0, 0, 1000, 1100, 500), strict=True)),
           f"the box is 0,0,0 to 1000,1100,500 and the answer says {got}")
    expect(near(found.get("width"), 1000, 1e-3) and near(found.get("height"), 1100, 1e-3),
           f"1000 wide and 1100 high, and the answer says {found.get('width')} and {found.get('height')}")
    expect(found.get("entity_count") == 4, f"4 objects on the layer, and the answer says {found.get('entity_count')}")


@in_its_own_drawing
async def as4_a_layers_extents_are_the_same_both_ways(ctx: Context) -> str:
    await lc.fresh(ctx)
    await build(ctx, SOLID)
    both = await both_ways(ctx, "the extents", lambda: query.autocad_get_extents(layer="LC-AS4"), "entity_extents")
    _extents_are_right(both.data)
    return ("a line, a text, a block and a 3D box: min 0,0,0, max 1000,1100,500, 1000 x 1100, 4 objects, the same text "
            f"to the last digit. {how('entity_extents')}")


async def _one_undo(ctx: Context, reads: list[tuple[str, Call, str]]) -> str:
    """A line by hand, the reads one way, one Ctrl+Z: the line has to go. Then the same the other way."""
    other = (await build(ctx, [{"kind": "line", "at": (0, 9000), "to": (50, 9000)}]))[0]
    for _, call, _ in reads:
        await one_way(ctx, call, com=True)  # the first selection set of a drawing is a step of its own, not the read's
    left, looks, presses = [], [], 0
    for com, words in ((False, "with the plug-in"), (True, "over COM")):
        await lc.in_front(ctx)
        line = await lc.by_hand_line([0, 10000], [1000, 10000])
        for what, call, operation in reads:
            way = await one_way(ctx, call, com)
            expect(not way.text.startswith("Error:"), f"{what} {words} was refused: {clean_words(way.text)[:160]}")
            if com:
                over_com(way, selects=False)
                looks.append(way.selections)
            else:
                by_plugin(way, operation)
        await lc.by_hand_undo(ctx)
        await lc.in_front(ctx)
        if com:
            # AutoCAD keeps an empty step for each selection over COM (known limit 26): counted, not a fault.
            presses = 1
            while await lc.exists(line) and presses < 4 + 3 * sum(looks):
                await lc.by_hand_undo(ctx)
                await lc.in_front(ctx)
                presses += 1
        if await lc.exists(line):
            left.append(words)
        expect(await lc.exists(other), f"one Ctrl+Z after the reads {words} took more than the line drawn last")
    expect(not left, f"one Ctrl+Z did not take the line drawn before the reads {' and '.join(left)}: a read left an undo step "
                     f"({sum(looks)} selections over COM)")
    names = " and ".join(what for what, _, _ in reads)
    return (f"a line by hand, {names}, one Ctrl+Z: the line went with the plug-in, and an older line stayed. Read over COM instead "
            f"({sum(looks)} selections, which AutoCAD keeps as empty steps) it took {presses}. "
            f"{how(*dict.fromkeys(op for _, _, op in reads))}")


@in_its_own_drawing
async def as6_the_counts_leave_no_undo_step(ctx: Context) -> str:
    await lc.fresh(ctx)
    await build(ctx, SOLID)
    return await _one_undo(ctx, [
        ("the summary", lambda: query.autocad_list_entities(summary_only=True), "count_entities"),
        ("the extents", lambda: query.autocad_get_extents(layer="LC-AS4"), "entity_extents"),
    ])


@in_its_own_drawing
async def as10_the_report_counts_model_space_the_same(ctx: Context) -> str:
    await small_plan(ctx)
    both = await both_ways(ctx, "the drawing report", lambda: drawing_report.autocad_drawing_report(), "count_entities",
                           selects=False)
    space = both.data.get("model_space") or {}
    expect(space.get("total") == MODEL_TOTAL and space.get("by_type") == REPORT_TYPES,
           f"model space holds {MODEL_TOTAL}, {REPORT_TYPES}, and the report says {space}")
    return (f"model_space is {MODEL_TOTAL} objects of {len(MODEL_TYPES)} types, the sheets' title blocks and viewports not in it: "
            f"the whole report is the same text. {how('count_entities')}. {PLAN}")


# ---------------------------------------------------------------------------
# AU - blocks
# ---------------------------------------------------------------------------


@in_its_own_drawing
async def au1_blocks_count_the_same_both_ways(ctx: Context) -> str:
    await small_plan(ctx)
    name, change = await _changed_dynamic_block(ctx, (0.0, 20000.0))
    both = await both_ways(ctx, "the count by name", lambda: takeoff.autocad_count_blocks(), "block_references")
    expect(count_of(both.data, name) == 3, f"3 copies of the dynamic block, one changed, and {count_of(both.data, name)} counted")
    expect((count_of(both.data, "LC-Valve"), count_of(both.data, "LC-Title")) == (4, 2),
           "4 valves and 2 title blocks were placed, and the answer says otherwise")
    expect(not any(str(r["block"]).startswith("*") for r in both.data["rows"]), "a changed copy is counted under its *U name")
    on = await both_ways(ctx, "the count by layer",
                         lambda: takeoff.autocad_count_blocks(group_by="name_layer", layer="M-*"), "block_references")
    expect(on.data == {"total": 3, "rows": [{"block": "LC-Valve", "layer": "M-PIPE", "count": 3}]},
           f"3 valves are on M-*, and the answer says {on.data}")
    return (f"{both.data['total']} blocks, '{name}' 3 times with {change} on one, counted under its own name; 3 on M-*; "
            f"the same text both times. {how('block_references')}. {PLAN}, with one of AutoCAD's own dynamic blocks")


@in_its_own_drawing
async def au2_dynamic_sizes_count_the_same_both_ways(ctx: Context) -> str:
    await lc.fresh(ctx)
    name, change = await _changed_dynamic_block(ctx, (0.0, 0.0))
    sized = await both_ways(ctx, "the count by properties",
                            lambda: takeoff.autocad_count_blocks(group_by="name_properties"), "block_references")
    seen = await both_ways(ctx, "the count by visibility",
                           lambda: takeoff.autocad_count_blocks(group_by="name_visibility"), "block_references")
    for what, both in (("properties", sized), ("visibility", seen)):
        expect(count_of(both.data, name) == 3, f"3 copies, and by {what} {count_of(both.data, name)} are counted")
    mine = [r for both in (sized, seen) for r in both.data["rows"] if r["block"] == name]
    expect(len(mine) >= 3, "the changed copy is in the same row as the other two, by properties and by visibility")
    values = [v for r in mine for v in [*(r.get("properties") or {}).values(), r.get("visibility")] if v is not None]
    kinds = sorted({type(v).__name__ for v in values})
    return (f"3 copies of '{name}', one with {change}: the same text by properties and by visibility, the changed one on its own. "
            f"Values met: {', '.join(kinds)} (a float is written 50.0; a kind not named here was not in this block). {how('block_references')}")


@in_its_own_drawing
async def au3_nested_blocks_count_the_same_both_ways(ctx: Context) -> str:
    await lc.fresh(ctx)
    await build(ctx, [
        {"kind": "block", "name": "LC-Desk", "parts": [{"kind": "line", "to": (100, 0)}]},
        {"kind": "block", "name": "LC-Room", "parts": [
            {"kind": "insert", "block": "LC-Desk", "at": (200 * i, 0)} for i in range(3)]},
        {"kind": "insert", "block": "LC-Room"}, {"kind": "insert", "block": "LC-Room", "at": (5000, 0)},
        {"kind": "insert", "block": "LC-Desk", "at": (0, 5000)},
    ])
    both = await both_ways(ctx, "the nested count", lambda: takeoff.autocad_count_blocks(include_nested=True), "block_references")
    got = (both.data.get("total"), count_of(both.data, "LC-Desk"), count_of(both.data, "LC-Room"))
    expect(got == (9, 7, 2), f"2 rooms of 3 desks and 1 loose desk are 9 blocks, 7 desks, 2 rooms, and the answer says {got}")
    return f"2 rooms with 3 desks each and 1 loose desk: 7 desks, 2 rooms, 9 in all, the same text. {how('block_references')}"


XREF = "LC-Xref"


async def _with_an_xref(ctx: Context, row: str) -> None:
    """A new drawing with a second one of the runner's attached as an xref, a MINSERT and a block on a sheet."""
    other = await lc.fresh(ctx, f"{row}-xref.dwg")
    await build(ctx, [{"kind": "line", "to": (1000, 0)}])
    await lc.save_active(ctx)
    await lc.close_drawing(ctx, other)
    await lc.fresh(ctx)
    await build(ctx, [
        *BLOCKS, {"kind": "block", "name": "LC-Post", "parts": [{"kind": "circle", "radius": 50}]},
        {"kind": "block", "name": "LC-Spare", "parts": [{"kind": "line", "to": (10, 0)}]},
        {"kind": "xref", "block": XREF, "path": str(ctx.folder / other), "at": (0, 0)},
        {"kind": "minsert", "block": "LC-Post", "at": (5000, 0)},
        {"kind": "insert", "block": "LC-Post", "at": (50, 50), "sheet": 1},
        _valve(0, "V-1", "DN50", "M-PIPE"),
    ])


def _listed(answer: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {str(b["name"]): b for b in answer.get("blocks") or []}


@in_its_own_drawing
async def au4_the_block_list_is_the_same_both_ways(ctx: Context) -> str:
    await _with_an_xref(ctx, "AU4")
    dynamic, _ = await _changed_dynamic_block(ctx, (0.0, 20000.0))
    said = []
    for asked in ({}, {"include_unused": True}, {"include_counts": False}):
        counted = asked.get("include_counts", True)
        both = await both_ways(ctx, f"the list with {asked or 'nothing asked'}",
                               lambda asked=asked: layers.autocad_list_blocks(**asked), "block_definitions", selects=counted)
        found = _listed(both.data)
        xref, valve, changed = found.get(XREF) or {}, found.get("LC-Valve") or {}, found.get(dynamic) or {}
        expect(xref.get("is_xref") is True and str(xref.get("path", "")).lower().endswith("au4-xref.dwg"),
               "the xref is not in the list with its path")
        expect(valve.get("attribute_tags") == ["TAG", "SIZE"], f"the valve's tags are TAG, SIZE: {valve.get('attribute_tags')}")
        expect(changed.get("dynamic") is True, f"'{dynamic}' is not listed as a dynamic block")
        if counted:
            expect((changed.get("instances"), valve.get("instances")) == (3, 1),
                   f"3 dynamic blocks and 1 valve were placed: {changed.get('instances')} and {valve.get('instances')}")
        expect(("LC-Spare" in found) is bool(asked), f"a block placed nowhere, with {asked or 'nothing asked'}: listed {'LC-Spare' in found}")
        said.append(str(both.data.get("count")))
    return (f"three calls ({', '.join(said)} blocks), each the same text: the xref with its path, tags in order, "
            f"'{dynamic}' dynamic and placed 3 times under its own name. {how('block_definitions')}")


@in_its_own_drawing
async def au6_the_plugin_reads_blocks_faster(ctx: Context) -> str:
    await lc.fresh(ctx)
    await build(ctx, [{"kind": "block", "name": "LC-Post", "parts": [{"kind": "circle", "radius": 50}]},
                      {"kind": "insert", "block": "LC-Post"}])
    await copies(ctx, "LC-Post", MANY - 1)
    count = await both_ways(ctx, "the count", lambda: takeoff.autocad_count_blocks(group_by="name_properties"), "block_references")
    expect(count.data.get("total") == MANY, f"{MANY} blocks were placed, and {count.data.get('total')} are counted")
    names = await both_ways(ctx, "the list", lambda: layers.autocad_list_blocks(), "block_definitions")
    expect((_listed(names.data).get("LC-Post") or {}).get("instances") == MANY, f"the list does not say {MANY} of them")
    return (f"{MANY} blocks, the same text; {_quicker(count, 'count_blocks')}; {_quicker(names, 'list_blocks')}. "
            f"{how('block_references', 'block_definitions')}. Not timed: the row's 5,000 blocks, and blocks with dynamic properties")


async def copies(ctx: Context, block: str, count: int) -> None:
    """The same block placed many times more, in rows of 50."""

    def place(doc: Any) -> None:
        from autocad_mcp.core.connection import mark_writing
        from autocad_mcp.core.variants import apoint

        mark_writing()
        space = doc.ModelSpace
        for i in range(1, count + 1):
            space.InsertBlock(apoint(200.0 * (i % 50), 200.0 * (i // 50), 0), block, 1.0, 1.0, 1.0, 0.0)

    await lc._by_hand(ctx, "place the block many times", place)


@in_its_own_drawing
async def au7_a_minsert_a_sheets_block_and_an_xref_count_the_same(ctx: Context) -> str:
    await _with_an_xref(ctx, "AU7")
    both = await both_ways(ctx, "the count", lambda: takeoff.autocad_count_blocks(), "block_references")
    got = [count_of(both.data, name) for name in ("LC-Post", XREF, "LC-Valve")]
    expect(got == [2, 1, 1] and both.data.get("total") == 4,
           f"a MINSERT and a sheet's block of one name, an xref and a valve are 2, 1, 1: the answer says {got} of {both.data.get('total')}")
    names = await both_ways(ctx, "the list", lambda: layers.autocad_list_blocks(), "block_definitions")
    placed = {name: b.get("instances") for name, b in _listed(names.data).items()}
    expect((placed.get("LC-Post"), placed.get(XREF)) == (2, 1), f"the list says {placed}")
    return ("a MINSERT of 2 x 3 (1 reference), the same block on a sheet and an xref: 2 and 1 in both tools, the same text "
            f"both ways. {how('block_references', 'block_definitions')}")


@in_its_own_drawing
async def au8_the_block_counts_leave_no_undo_step(ctx: Context) -> str:
    await lc.fresh(ctx)
    await build(ctx, [*BLOCKS, *MODEL])
    return await _one_undo(ctx, [
        ("the count by name", lambda: takeoff.autocad_count_blocks(), "block_references"),
        ("the count by layer", lambda: takeoff.autocad_count_blocks(group_by="name_layer", layer="M-*"), "block_references"),
        ("the list", lambda: layers.autocad_list_blocks(), "block_definitions"),
        ("the whole list", lambda: layers.autocad_list_blocks(include_unused=True), "block_definitions"),
        ("the list without counts", lambda: layers.autocad_list_blocks(include_counts=False), "block_definitions"),
    ])


# ---------------------------------------------------------------------------
# BB - lengths and texts
# ---------------------------------------------------------------------------


def _is(got: Any, want: float, what: str) -> None:
    expect(near(got, want, 1e-3), f"{what}: {want:.4f} worked out from what was drawn, and the answer says {got}")


@in_its_own_drawing
async def bb1_a_plans_lengths_are_the_same_both_ways(ctx: Context) -> str:
    await small_plan(ctx)
    circle = math.pi * 100**2
    for group in ("layer", "type", "none"):
        both = await both_ways(ctx, f"the lengths by {group}",
                               lambda group=group: takeoff.autocad_total_length(layer="M-*", group_by=group), "entity_lengths")
        _is(both.data.get("total_length"), DUCT_LENGTH + QUARTER, "the total length")
        _is(both.data.get("total_area"), circle, "the total area")
        if group == "layer":
            rows = rows_by(both.data, "layer")
            _is((rows.get("M-DUCT") or {}).get("length"), DUCT_LENGTH, "the length on M-DUCT")
            _is((rows.get("M-PIPE") or {}).get("length"), QUARTER, "the length on M-PIPE")
    return (f"M-*: {DUCT_LENGTH + QUARTER:.4f} long and {circle:.4f} of area by layer, by type and in one, the same text to the "
            f"last digit. {how('entity_lengths')}. {PLAN}")


CURVES: list[dict[str, Any]] = [
    {"kind": "line", "to": (1000, 0)},
    {"kind": "polyline", "points": [(0, 1000), (1000, 1000), (1000, 1500)]},
    {"kind": "polyline", "points": [(2000, 1000), (3000, 1000), (3000, 1500), (2000, 1500)], "closed": True},
    {"kind": "polyline2d", "points": [(0, 2000), (1000, 2000), (1000, 2700)]},
    {"kind": "polyline3d", "points": [(0, 3000, 0), (300, 3000, 400)]},
    {"kind": "polyline3d", "points": [(2000, 3000, 0), (2300, 3000, 0), (2300, 3400, 0)], "closed": True},
    {"kind": "arc", "at": (0, 5000), "radius": 500, "start": 0, "end": 90},
    {"kind": "circle", "at": (3000, 5000), "radius": 100},
]


@in_its_own_drawing
async def bb2_every_curve_measures_the_same_both_ways(ctx: Context) -> str:
    await lc.fresh(ctx)
    await build(ctx, CURVES)
    both = await both_ways(ctx, "the lengths by type", lambda: takeoff.autocad_total_length(group_by="type"), "entity_lengths")
    rows = rows_by(both.data, "type")
    for kind, count, length, area in (
        ("AcDbLine", 1, 1000, 0), ("AcDbPolyline", 2, 1500 + 3000, 1000 * 500), ("AcDb2dPolyline", 1, 1700, 0),
        ("AcDb3dPolyline", 2, 500 + 1200, 0), ("AcDbArc", 1, QUARTER, 0),
        ("AcDbCircle", 1, 2 * math.pi * 100, math.pi * 100**2),
    ):
        row = rows.get(kind) or {}
        expect(row.get("count") == count and row.get("unmeasured") == 0, f"{kind}: {count} drawn, and the answer says {row}")
        _is(row.get("length"), length, f"{kind}, length")
        _is(row.get("area"), area, f"{kind}, area")
    return ("8 curves of 6 types, every length as worked out; area of the circle and the closed polyline only, none for the "
            f"closed 3D polyline and the open ones; the same text. {how('entity_lengths')}")


@in_its_own_drawing
async def bb3_splines_and_ellipses_measure_the_same_both_ways(ctx: Context) -> str:
    await lc.fresh(ctx)
    wave = [(0, 0), (1000, 800), (2000, 0), (3000, 800)]
    handles = await build(ctx, [
        {"kind": "spline", "points": wave}, {"kind": "spline", "points": [(x, y + 2000) for x, y in wave], "control": True},
        {"kind": "spline", "points": [(x, y + 4000) for x, y in wave], "weight": 3},
        {"kind": "ellipse", "at": (6000, 0), "major": 1000, "ratio": 0.5},
        {"kind": "ellipse", "at": (6000, 3000), "major": 1000, "ratio": 0.5, "end": 90},
    ])
    await lc.in_front(ctx)
    rational = [bool((await lc.read_props(h, ["IsRational"])).get("IsRational")) for h in handles[:3]]
    if rational != [False, False, True]:
        raise Refused(f"the runner could not make one rational spline of three: {rational}")
    both = await both_ways(ctx, "the lengths by type", lambda: takeoff.autocad_total_length(group_by="type"), "entity_lengths")
    rows = rows_by(both.data, "type")
    around = 4844.224110  # an ellipse of 1000 x 500 (half axes), and a quarter of it
    ellipse, spline = rows.get("AcDbEllipse") or {}, rows.get("AcDbSpline") or {}
    expect((ellipse.get("count"), ellipse.get("unmeasured")) == (2, 0), f"2 ellipses were drawn: {ellipse}")
    _is(ellipse.get("length"), around * 1.25, "the ellipses' length")
    expect(ellipse.get("area") == 0, f"an ellipse has no area in this answer, and it says {ellipse.get('area')}")
    chord = 3 * math.hypot(1000, 800)
    expect((spline.get("count"), spline.get("unmeasured")) == (3, 0), f"3 splines were drawn: {spline}")
    expect(3 * 3104 < float(spline.get("length") or 0) < 3 * 1.4 * chord,
           f"three waves of 3000 x 800 cannot be {spline.get('length')} long")
    return (f"a fit-point, a control-point and a rational spline ({spline['length']:.3f}) and a full ellipse with a quarter of one "
            f"({ellipse['length']:.3f}, worked out {around * 1.25:.3f}, no area): the same text to the last digit. {how('entity_lengths')}. "
            "The splines' length was only held to a range")


@in_its_own_drawing
async def bb4_a_mixed_layer_measures_the_same_both_ways(ctx: Context) -> str:
    await lc.fresh(ctx)
    on = {"layer": "LC-BB4"}
    await build(ctx, [
        {"kind": "block", "name": "LC-Post", "parts": [{"kind": "circle", "radius": 50}]},
        {"kind": "line", "to": (1000, 0), **on}, {"kind": "line", "at": (0, 100), "to": (500, 100), **on},
        {"kind": "circle", "at": (0, 1000), "radius": 100, **on},
        {"kind": "polyline", "points": [(0, 2000), (1000, 2000), (1000, 2500)], **on},
        {"kind": "arc", "at": (0, 4000), "radius": 500, "start": 0, "end": 90, **on},
        {"kind": "ellipse", "at": (0, 6000), "major": 1000, "ratio": 0.5, **on},
        {"kind": "hatch", "points": [(0, 8000), (200, 8000), (200, 8200), (0, 8200)], "edge_on": "LC-EDGE", **on},
        {"kind": "text", "text": "DN50", "at": (0, 9000), **on}, {"kind": "insert", "block": "LC-Post", "at": (0, 9500), **on},
    ])
    both = await both_ways(ctx, "the measure", lambda: query.autocad_measure(layer="LC-BB4"), "entity_lengths")
    found = both.data
    # Areas: circle, the polyline and the arc as if a straight line closed them, ellipse, hatch.
    area = math.pi * 100**2 + 1000 * 500 / 2 + 500**2 / 2 * (math.pi / 2 - 1) + math.pi * 1000 * 500 + 200 * 200
    _is(found.get("total_length"), 1000 + 500 + 1500 + QUARTER, "the total length, no circle and no ellipse in it")
    _is(found.get("total_area"), area, "the total area")
    want = {"line": 2, "circle": 1, "polyline": 1, "arc": 1, "ellipse": 1, "hatch": 1, "text": 1, "block": 1}
    expect(found.get("by_type") == want and found.get("entity_count") == 9, f"9 objects, {want}: the answer says {found.get('by_type')}")
    expect((found.get("counted_length"), found.get("counted_area")) == (4, 5),
           f"4 have a length and 5 an area, and the answer says {found.get('counted_length')} and {found.get('counted_area')}")
    return (f"9 objects: length {found['total_length']} of 4, area {found['total_area']} of 5, as worked out; the same text, by_type in "
            f"the same order. {how('entity_lengths')}")


@in_its_own_drawing
async def bb5_a_surface_or_a_mesh_is_read_over_com(ctx: Context) -> str:
    await lc.fresh(ctx)
    await build(ctx, [{"kind": "line", "to": (1000, 0), "layer": "LC-BB5"}])
    await data(ctx, surfaces.autocad_add_surface(kind="planar", corners=[[0, 1000], [500, 1500]], layer="LC-BB5"))
    await data(ctx, surfaces.autocad_add_mesh(shape="box", base=[2000, 0], length=100, width=100, height=100, layer="LC-BB5"))
    both = await both_ways(ctx, "the measure", lambda: query.autocad_measure(layer="LC-BB5"), "entity_lengths", used=False)
    expect(both.data.get("entity_count") == 3, f"a line, a surface and a mesh are 3, and the answer says {both.data.get('entity_count')}")
    _is(both.data.get("total_length"), 1000, "the total length")
    return (f"a line, a planar surface and a mesh box ({', '.join(both.data.get('by_type') or {})}): the plug-in was asked, its answer was "
            f"not used and the tool selected over COM; the same text as with no plug-in. {how('entity_lengths')}")


WORDS: list[dict[str, Any]] = [
    *BLOCKS,
    {"kind": "text", "text": "LC-WORD left", "at": (100, 0), "layer": "M-TEXT"},
    {"kind": "text", "text": "LC-WORD centred", "at": (5000, 1000), "centred": True, "layer": "M-TEXT"},
    {"kind": "mtext", "text": r"{\fArial|b1;LC-WORD} bold\Psecond line \S1/2;", "at": (0, 3000), "layer": "M-TEXT"},
    _valve(0, "LC-WORD tag", "DN50", "M-PIPE"),
]


@in_its_own_drawing
async def bb6_a_search_is_the_same_both_ways(ctx: Context) -> str:
    await lc.fresh(ctx)
    handles = await build(ctx, WORDS)
    whole = await both_ways(ctx, "the search", lambda: query.autocad_find_text(query="LC-WORD"), "entity_texts")
    found = {str(m["handle"]): m for m in whole.data.get("matches") or []}
    expect(whole.data.get("total_matching") == 4 and set(found) == set(handles[-4:]),
           f"2 texts, an mtext and a tag hold the word, and {whole.data.get('total_matching')} were found")
    coded = str(found[handles[-2]].get("text"))
    expect("\\P" in coded and "\\S1/2;" in coded, f"the mtext lost its codes: {coded[:80]!r}")
    centred, left = found[handles[-3]].get("position") or [0], found[handles[-4]].get("position") or [0]
    expect(near(left[0], 100, 1e-3), f"the left-aligned text starts at 100, and the answer says {left}")
    expect(centred[0] < 5000 - 50, f"a text centred on 5000 starts left of it, and the answer says {centred}")
    first = await both_ways(ctx, "the first match", lambda: query.autocad_find_text(query="LC-WORD", limit=1), "entity_texts")
    expect((first.data.get("count"), first.data.get("total_matching")) == (1, 4), "limit=1 gives 1 match of 4, and it does not")
    bare = await both_ways(ctx, "the search without attributes",
                           lambda: query.autocad_find_text(query="LC-WORD", include_attributes=False), "entity_texts")
    expect(bare.data.get("total_matching") == 3, f"3 without the tag, and the answer says {bare.data.get('total_matching')}")
    return ("a left and a centred text, an mtext with a font, bold, a line break and a stacked fraction, and a tag: 4 found, 1 of 4 with "
            f"limit=1, 3 without attributes, the same text three times, the centred text at {centred[0]}. {how('entity_texts')}. "
            "Not looked at: a field in the mtext, and a tag on a changed dynamic block")


@in_its_own_drawing
async def bb7_text_counts_are_the_same_both_ways(ctx: Context) -> str:
    await lc.fresh(ctx)
    await build(ctx, [
        *BLOCKS, {"kind": "text", "text": "DN50"}, {"kind": "text", "text": "dn50", "at": (0, 200)},
        {"kind": "mtext", "text": r"{\fArial|b1;DN50}", "at": (0, 400)}, {"kind": "text", "text": "LEVEL 1", "at": (0, 600)},
        _valve(0, "V-1", "DN50", "M-PIPE"), _valve(1000, "V-2", "DN50", "M-PIPE"), _valve(2000, "V-3", "DN80", "M-PIPE"),
    ])
    tags = {"V-1": 1, "V-2": 1, "V-3": 1}
    for asked, want, total in (
        ({}, {"DN50": 5, "DN80": 1, "LEVEL 1": 1, **tags}, None),
        ({"source": "attributes", "tag": "SIZE"}, {"DN50": 2, "DN80": 1}, None),
        ({"pattern": "^DN"}, {"DN50": 5, "DN80": 1}, None),
        ({"normalise": False, "source": "text"}, {"DN50": 1, "dn50": 1, r"{\fArial|b1;DN50}": 1, "LEVEL 1": 1}, None),
        ({"sum_numeric": True, "source": "attributes", "tag": "SIZE"}, {"DN50": 2, "DN80": 1}, 180),
    ):
        both = await both_ways(ctx, f"the count with {asked or 'nothing asked'}",
                               lambda asked=asked: text_tools.autocad_count_text(**asked), "entity_texts")
        expect(both.data.get("counts") == want, f"{asked or 'nothing asked'}: {want} was drawn, and the answer says {both.data.get('counts')}")
        expect(both.data.get("sum") == total, f"DN50 twice and DN80 add up to 180, and the answer says {both.data.get('sum')}")
    return (f"five counts (all, one tag, a pattern, as typed, the sum 180), each as drawn and the same text. {how('entity_texts')}. "
            "Not read: a real project drawing; the texts were drawn by the runner")


ODD_BLOCKS: list[dict[str, Any]] = [
    {"kind": "block", "name": "LC-Notes", "parts": [_attribute("NOTE", 0, text="ONE", multiline=True)]},
    {"kind": "block", "name": "LC-Fixed", "parts": [_attribute("FIXED", 0, text="ALWAYS", mode=2), _attribute("TAG", 100, text="F-1")]},
    *BLOCKS,
    {"kind": "insert", "block": "LC-Notes"}, {"kind": "insert", "block": "LC-Fixed", "at": (2000, 0)},
    _valve(4000, "V-1", "DN50", "M-PIPE"),
]


def _odd_facts(notes: dict[str, Any], fixed: dict[str, Any]) -> str:
    expect("NOTE" in notes["listed"], f"COM does not list the multiline attribute: {list(notes['listed'])}")
    if not notes["listed"]["NOTE"]["multiline"] or "FIXED" not in [*fixed["listed"], *fixed["constant"]]:
        raise Refused("not run: the runner could not make a block with a multiline attribute and one with a constant attribute")
    return (f"COM's TextString of the multiline attribute is {notes['listed']['NOTE']['text']!r}; the constant one is "
            f"{'' if 'FIXED' in fixed['listed'] else 'NOT '}in GetAttributes ({len(fixed['constant'])} in GetConstantAttributes)")


@in_its_own_drawing
async def bb8_odd_attributes_are_counted_over_com(ctx: Context) -> str:
    await lc.fresh(ctx)
    handles = await build(ctx, ODD_BLOCKS)
    notes, fixed = await attributes(ctx, handles[-3]), await attributes(ctx, handles[-2])
    said = _odd_facts(notes, fixed)
    both = await both_ways(ctx, "the count", lambda: text_tools.autocad_count_text(source="attributes"), "entity_texts", used=False)
    counts = both.data.get("counts") or {}
    expect(all(counts.get(word) == 1 for word in ("F-1", "V-1", "DN50")), f"three plain attributes were filled, and the counts are {counts}")
    net = [a for group in both.fast.answer("entity_texts").get("groups") or [] for row in group for a in row[5] or [] if a[0] == "NOTE"]
    if not net:
        raise Refused("not run: the plug-in's own answer did not hold the multiline attribute, so the two could not be put side by side")
    alike = "matches" if net[0][1] == notes["listed"]["NOTE"]["text"] else f"does not match .NET's {net[0][1]!r} in"
    return (f"the plug-in was asked, its answer not used, the tool read over COM: the same text. Written down: {said}; "
            f"COM's text {alike} the plug-in's answer. {how('entity_texts')}")


async def _stripped(ctx: Context, fixed_too: bool = False) -> dict[str, Any]:
    """A valve whose block lost its attribute definitions after it was placed. What COM says of its attributes."""
    await lc.fresh(ctx)
    more = [{"kind": "block", "name": "LC-Fixed", "parts": [_attribute("FIXED", 0, text="ALWAYS", mode=2)]},
            {"kind": "insert", "block": "LC-Fixed", "at": (2000, 0)}] if fixed_too else []
    handles = await build(ctx, [*BLOCKS, *more, _valve(0, "V-1", "DN50", "M-PIPE")])
    if await strip(ctx, "LC-Valve") != 2:
        raise Refused("the runner could not delete the block's two attribute definitions")
    return {"valve": await attributes(ctx, handles[-1]), "fixed": await attributes(ctx, handles[-2]) if fixed_too else None}


def _stays(valve: dict[str, Any]) -> str:
    return (f"with its definitions deleted, COM's HasAttributes is {valve['has']} and GetAttributes lists "
            f"{', '.join(valve['listed']) or 'nothing'}")


@in_its_own_drawing
async def bb9_attributes_without_definitions_count_the_same(ctx: Context) -> str:
    facts = await _stripped(ctx)
    both = await both_ways(ctx, "the count", lambda: text_tools.autocad_count_text(source="attributes"), "entity_texts")
    expect(both.data.get("counts") == {"DN50": 1, "V-1": 1}, f"the reference still has V-1 and DN50, and the answer says {both.data.get('counts')}")
    expect(facts["valve"]["has"], "COM's HasAttributes says no for a reference that has two")
    return f"2 attributes counted both ways, the same text; {_stays(facts['valve'])}. {how('entity_texts')}"


# ---------------------------------------------------------------------------
# BE - attributes
# ---------------------------------------------------------------------------


@in_its_own_drawing
async def be1_attributes_are_listed_the_same_both_ways(ctx: Context) -> str:
    handles = await small_plan(ctx)
    both = await both_ways(ctx, "the list", lambda: standards.autocad_extract_attributes(), "block_attributes")
    rows = rows_by(both.data, "handle")
    first = rows.get(handles[len(BLOCKS) + 7]) or {}
    expect(both.data.get("count") == 6 and len(rows) == 6, f"4 valves and 2 title blocks, and {both.data.get('count')} are listed")
    expect(first.get("attributes") == {"TAG": "V-1", "SIZE": "DN50"} and first.get("insertion") == [0, 3000, 0],
           f"the first valve is V-1, DN50 at 0,3000,0, and the answer says {first}")
    sheets = sorted(r["attributes"].get("SHEET_NO", "") for r in rows.values() if r["block"] == "LC-Title")
    expect(sheets == ["M-101", "M-102"], f"the two title blocks are M-101 and M-102: {sheets}")
    table = await both_ways(ctx, "the CSV", lambda: standards.autocad_extract_attributes(output="csv"), "block_attributes")
    lines = list(csv.reader(io.StringIO(str(table.data.get("text") or ""))))
    expect(len(lines) == 7 and [line[1] for line in lines[1:]] == [r["handle"] for r in both.data["rows"]],
           f"the CSV has {len(lines)} lines, not a heading and the same 6 blocks in the same order")
    return ("4 valves in model space and a title block on each of 2 sheets: 6 rows in the same order, as JSON and as CSV, the same text. "
            f"{how('block_attributes')}. {PLAN}")


@in_its_own_drawing
async def be2_a_filtered_list_is_the_same_both_ways(ctx: Context) -> str:
    await small_plan(ctx)
    name, _ = await _changed_dynamic_block(ctx, (0.0, 20000.0))
    lower = await both_ways(ctx, "the list by name", lambda: standards.autocad_extract_attributes(block_name="lc-VALVE"), "block_attributes")
    expect(lower.data.get("count") == 4 and {r["block"] for r in lower.data["rows"]} == {"LC-Valve"},
           f"4 blocks called LC-Valve, asked for as lc-VALVE: {lower.data.get('count')} listed")
    on = await both_ways(ctx, "the list by layer", lambda: standards.autocad_extract_attributes(layer="E-*"), "block_attributes")
    expect([r["attributes"].get("TAG") for r in on.data.get("rows") or []] == ["E-1"], f"one valve, E-1, is on E-*: {on.data}")
    every = await both_ways(ctx, "the whole list", lambda: standards.autocad_extract_attributes(), "block_attributes")
    listed = [r for r in every.data["rows"] if r["block"] == name]
    expect(not any(str(r["block"]).startswith("*") for r in every.data["rows"]), "a changed copy is listed under its *U name")
    expect(len(listed) in (0, 3), f"3 copies of '{name}' were placed, and {len(listed)} are listed")
    said = (f"the dynamic block '{name}' listed 3 times under its own name" if listed else
            f"NOT looked at: a changed dynamic block with attributes (AutoCAD's sample '{name}' has none)")
    return f"4 by a name in other case, 1 on E-*, the same text each time; {said}. {how('block_attributes')}. {PLAN}"


async def _two_workbooks(ctx: Context, call: Call) -> tuple[Both, list[dict[str, str]]]:
    """The export both ways: the same rows on both sheets of the two workbooks. Those rows."""
    both = await both_ways(ctx, "the export", call, "block_attributes", apart=("saved",))
    paths = [str(lc.parse(way.text).get("saved") or "") for way in (both.fast, both.com)]
    expect(paths[0] != paths[1] and all(paths), "the two exports did not write two workbooks")
    one, other = (workbook(path) for path in paths)
    expect(one == other, "the two workbooks do not hold the same rows")
    expect(one[1] is not None and [dict(r) for r in one[0]] == [dict(r) for r in one[1]], "'As exported' is not the 'Attributes' sheet")
    return both, one[0]


def workbook(path: str) -> tuple[list[dict[str, str]], list[dict[str, str]] | None]:
    """The rows on 'Attributes' and on 'As exported' of a workbook the runner's own drawing was exported to."""
    return sheet_file.read_workbook(Path(path).read_bytes())


@in_its_own_drawing
async def be3_two_exports_hold_the_same_rows(ctx: Context) -> str:
    await small_plan(ctx, "BE3-plan.dwg")
    await lc.save_active(ctx)
    _, rows = await _two_workbooks(ctx, lambda: attribute_sheet.autocad_export_attribute_sheet())
    titles = {r.get("SHEET_NO"): r.get("Layout") for r in rows if r.get("Block") == "LC-Title"}
    valves = [r.get("Layout") for r in rows if r.get("Block") == "LC-Valve"]
    expect(len(rows) == 6 and valves == ["Model"] * 4, f"6 rows, the 4 valves on Model: {len(rows)} rows, {valves}")
    names = await lc.tabs(ctx)
    expect(set(titles) == {"M-101", "M-102"} and len(set(titles.values())) == 2 and set(titles.values()) <= set(names) - {"Model"},
           f"each title block names its own sheet: {titles}")
    return (f"two workbooks with the same 6 rows on 'Attributes' and on 'As exported'; the title blocks say "
            f"{' and '.join(sorted(map(str, titles.values())))}, the valves Model. {how('block_attributes')}. {PLAN}")


@in_its_own_drawing
async def be6_odd_attributes_are_listed_over_com(ctx: Context) -> str:
    await lc.fresh(ctx)
    handles = await build(ctx, ODD_BLOCKS)
    said = _odd_facts(await attributes(ctx, handles[-3]), await attributes(ctx, handles[-2]))
    both = await both_ways(ctx, "the whole list", lambda: standards.autocad_extract_attributes(), "block_attributes", used=False)
    expect(both.data.get("count") == 3, f"3 blocks with attributes, and {both.data.get('count')} are listed")
    third = await both_ways(ctx, "the list of the third block", lambda: standards.autocad_extract_attributes(block_name="LC-Valve"),
                            "block_attributes")
    expect(third.data.get("count") == 1, f"1 valve, and {third.data.get('count')} are listed")
    return (f"all blocks: the plug-in was asked, its answer not used, read over COM, the same text; the third block alone: its answer was "
            f"used, the same text. Written down: {said}. {how('block_attributes')}")


@in_its_own_drawing
async def be7_blocks_without_their_definitions_are_listed_over_com(ctx: Context) -> str:
    facts = await _stripped(ctx, fixed_too=True)
    both = await both_ways(ctx, "the list", lambda: standards.autocad_extract_attributes(), "block_attributes", used=False)
    valve = [r["attributes"] for r in both.data.get("rows") or [] if r["block"] == "LC-Valve"]
    expect(valve == ([{"TAG": "V-1", "SIZE": "DN50"}] if facts["valve"]["has"] else []),
           f"COM's HasAttributes is {facts['valve']['has']}, and the valve is listed as {valve}")
    follows = "the attributes on the reference" if facts["valve"]["has"] else "the definition"
    return (f"the plug-in was asked, its answer not used, the tool read over COM: the same text. Written down: only a constant definition: "
            f"COM's HasAttributes is {facts['fixed']['has']}; {_stays(facts['valve'])}, so it follows {follows}. {how('block_attributes')}")


@in_its_own_drawing
async def be8_an_invisible_attribute_is_listed_both_ways(ctx: Context) -> str:
    await lc.fresh(ctx, "BE8-hidden.dwg")
    await build(ctx, [
        {"kind": "block", "name": "LC-Hidden", "parts": [_attribute("CODE", 0, text="X-77", mode=1), _attribute("TAG", 100, text="H-1")]},
        {"kind": "insert", "block": "LC-Hidden"}])
    await lc.save_active(ctx)
    both = await both_ways(ctx, "the list", lambda: standards.autocad_extract_attributes(), "block_attributes")
    got = [r["attributes"] for r in both.data.get("rows") or []]
    expect(got == [{"CODE": "X-77", "TAG": "H-1"}], f"the hidden CODE is X-77, and the answer says {got}")
    _, rows = await _two_workbooks(ctx, lambda: attribute_sheet.autocad_export_attribute_sheet())
    expect([(r.get("CODE"), r.get("TAG")) for r in rows] == [("X-77", "H-1")], "the workbooks do not hold the hidden value")
    return f"an invisible attribute CODE = X-77 is in the list and in both workbooks, the same text and rows. {how('block_attributes')}"


FILE_NAME = '%<\\AcVar Filename \\f "%fn2">%'


async def _title_with_a_field(ctx: Context) -> tuple[str, str]:
    """A title block whose FILE attribute is a field with the drawing's name. (its handle, what the field shows)."""
    await lc.fresh(ctx)
    handle = (await build(ctx, [
        {"kind": "block", "name": "LC-Sheet", "parts": [_attribute("FILE", 0), _attribute("REV", 100, text="A")]},
        {"kind": "insert", "block": "LC-Sheet", "values": {"FILE": FILE_NAME}}]))[-1]
    shown = (await attributes(ctx, handle))["listed"].get("FILE") or {}
    if not shown.get("field"):
        raise Refused("the runner could not make an attribute with a field in it over COM; do this row by hand")
    return handle, str(shown["text"])


@in_its_own_drawing
async def be10_a_field_reads_the_same_both_ways(ctx: Context) -> str:
    _, shown = await _title_with_a_field(ctx)
    both = await both_ways(ctx, "the list", lambda: standards.autocad_extract_attributes(block_name="LC-Sheet"), "block_attributes")
    got = [r["attributes"] for r in both.data.get("rows") or []]
    expect(got == [{"FILE": shown, "REV": "A"}] and "%<" not in shown, f"the field shows {shown!r}, and the answer says {got}")
    dry = await both_ways(ctx, "the planned change",
                          lambda: text_tools.autocad_set_attributes(block_name="LC-Sheet", values={"REV": "B"}, dry_run=True), "block_attributes")
    planned = [(c["tag"], c["old"], c["new"]) for c in dry.data.get("changes") or []]
    expect(planned == [("REV", "A", "B")] and dry.data.get("changed") == 0, f"only REV A to B is planned, nothing written: {planned}")
    return (f"a file-name field reads {shown!r} both ways, and a dry run of REV = B plans that cell only, the same text. "
            f"{how('block_attributes')}. Not looked at: a sheet-number and a date field")


# ---------------------------------------------------------------------------
# BI - standards
# ---------------------------------------------------------------------------


def _handles_of(answer: dict[str, Any], rule: str) -> set[str]:
    return {str(f["handle"]) for f in answer.get("findings") or [] if f.get("rule") == rule}


@in_its_own_drawing
async def bi1_a_plans_findings_are_the_same_both_ways(ctx: Context) -> str:
    handles = await small_plan(ctx)
    rules = {"forbid_entities_on_layer_0": True, "require_bylayer_color": True, "require_bylayer_linetype": True}
    both = await both_ways(ctx, "the check", lambda: standards.autocad_check_standards(rules=dict(rules)), "entity_properties")
    line, valve = handles[RED_LINE], handles[RED_VALVE]
    expect(line in _handles_of(both.data, "entity_on_layer_0"), "the line on layer 0 is not found")
    expect(_handles_of(both.data, "bylayer_color") == {line, valve}, "the two red objects are not the ones found")
    expect(_handles_of(both.data, "bylayer_linetype") == {line}, "the one line with its own linetype is not the one found")
    expect(all("colour 1 " in f["detail"] for f in both.data["findings"] if f["rule"] == "bylayer_color"), "red is colour 1, and a finding says otherwise")
    return (f"{both.data['checked']['entities']} objects on 5 layers in model space and on 2 sheets, {len(both.data['findings'])} findings, my 2 red "
            f"objects, 1 linetype and 1 line on layer 0 among them, the same text in the same order. {how('entity_properties')}. {PLAN}")


@in_its_own_drawing
async def bi2_a_true_colour_is_checked_over_com(ctx: Context) -> str:
    await lc.fresh(ctx)
    lines = await build(ctx, [{"kind": "line", "at": (0, 100 * i), "to": (1000, 100 * i), "layer": "M-DUCT"} for i in range(3)])
    await lc.in_front(ctx)
    await lc.by_hand_true_colour(lines[0], [12, 34, 56])
    book = await colour_book(ctx, lines[1])
    if book is None:
        raise Refused("not run: none of the colour books the runner knows is on this PC, so there is no colour-book line")
    both = await both_ways(ctx, "the colour check",
                           lambda: standards.autocad_check_standards(rules={"require_bylayer_color": True}), "entity_properties", used=False)
    expect(_handles_of(both.data, "bylayer_color") == set(lines[:2]), "the two coloured lines are not the ones found")
    zero = await both_ways(ctx, "the layer check",
                           lambda: standards.autocad_check_standards(rules={"forbid_entities_on_layer_0": True}), "entity_properties")
    expect(not _handles_of(zero.data, "entity_on_layer_0") & set(lines), "a line on M-DUCT is reported on layer 0")
    colours = [(await lc.read_props(handle, ["Color"])).get("Color") for handle in lines[:2]]
    return (f"the colour rule: the plug-in was asked, its answer not used, read over COM, the same text; the layer rule: its answer was used, "
            f"the same text. Written down: COM's Color is {colours[0]} for RGB 12,34,56 and {colours[1]} for {book}. {how('entity_properties')}")


def _dimensions() -> list[dict[str, Any]]:
    """One of each kind, 5,000 apart, and the first and the fourth drawn once more on top of themselves."""
    kinds = [("rotated", [(0, 0), (1000, 0), (500, 300)]), ("aligned", [(0, 0), (1000, 500), (400, 600)]),
             ("angular", [(0, 0), (1000, 0), (0, 1000), (500, 500)]), ("radial", [(0, 0), (500, 0)]),
             ("diameter", [(500, 0), (-500, 0)]), ("arc length", [(0, 0), (500, 0), (0, 500), (500, 500)]),
             ("ordinate", [(0, 0), (0, 500)])]
    made = [{"kind": "dimension", "how": how_, "points": [(x + 5000 * i, y) for x, y in points]}
            for i, (how_, points) in enumerate(kinds)]
    return [*made, dict(made[0]), dict(made[3])]


@in_its_own_drawing
async def bi3_overlapping_dimensions_are_the_same_both_ways(ctx: Context) -> str:
    await lc.fresh(ctx)
    d = await build(ctx, _dimensions())
    both = await both_ways(ctx, "the check", lambda: standards.autocad_check_standards(rules={"forbid_overlapping_dimensions": True}),
                           "entity_properties")
    pairs = {frozenset((str(f["handle"]), str(f["other"]))) for f in both.data.get("findings") or []}
    expect(pairs == {frozenset((d[0], d[7])), frozenset((d[3], d[8]))},
           "the rotated and the radial dimension were drawn twice, so 2 pairs overlap; the answer has "
           f"{sorted(tuple(sorted(d.index(h) if h in d else h for h in p)) for p in pairs)}")
    boxed = [row[5] for row in both.fast.answer("entity_properties").get("entities") or [] if row[0] in d]
    expect(len(boxed) == 9 and all(boxed), f"the plug-in gave a box for {sum(map(bool, boxed))} of the 9 dimensions")
    return ("rotated, aligned, angular, radial, diameter, arc length and ordinate, two of them drawn twice: exactly those 2 overlaps, the ordinate one told as not checked, the same "
            f"text. The 9 boxes themselves are not in the answer; they were not compared one by one. {how('entity_properties')}")


@in_its_own_drawing
async def bi4_a_capped_check_is_the_same_both_ways(ctx: Context) -> str:
    await lc.fresh(ctx)
    mine = set(await build(ctx, [
        {"kind": "line", "at": (0, 100 * i), "to": (1000, 100 * i), "layer": "M-DUCT", "color": RED} for i in range(60)]))
    clean = await both_ways(ctx, "the linetype check", lambda: standards.autocad_check_standards(
        rules={"require_bylayer_linetype": True}, max_entities=50), "entity_properties")
    expect("Only the first 50 objects were read" in str(clean.data.get("warning")), f"it does not say so: {clean.data.get('warning')}")
    expect("passed" in clean.data and clean.data["passed"] is None, f"nothing found in a part is not decided, and passed is {clean.data.get('passed')}")
    red = await both_ways(ctx, "the colour check", lambda: standards.autocad_check_standards(
        rules={"require_bylayer_color": True}, max_entities=50), "entity_properties")
    found = _handles_of(red.data, "bylayer_color")
    read = (red.data.get("checked") or {}).get("entities")
    expect(read == 50 and found <= mine and len(found) >= 45, f"50 read, all but a few of them my red lines: {read} read, {len(found)} found")
    return (f"60 red lines, 50 read: 'Only the first 50 objects were read', passed null; the colour rule names the same {len(found)} lines both "
            f"ways. {how('entity_properties')}. {PLAN} of one kind of object")


# ---------------------------------------------------------------------------
# BJ - merging layers, BK - writing attributes
# ---------------------------------------------------------------------------


@in_its_own_drawing
async def bj1_a_merges_count_is_the_same_both_ways(ctx: Context) -> str:
    a, b = {"layer": "LC-OLD-A"}, {"layer": "LC-OLD-B"}
    await lc.fresh(ctx)
    await build(ctx, [
        {"kind": "block", "name": "LC-Old", "parts": [{"kind": "line", "to": (100, 0), **a}, _attribute("TAG", 100, text="T", **b)]},
        {"kind": "line", "to": (1000, 0), **a}, {"kind": "line", "at": (0, 100), "to": (1000, 100), **a},
        {"kind": "circle", "at": (0, 1000), "radius": 100, **b}, {"kind": "line", "to": (100, 0), "sheet": 1, **a},
        {"kind": "line", "at": (0, 200), "to": (1000, 200), "layer": "LC-NEW"},
        {"kind": "insert", "block": "LC-Old", "layer": "LC-NEW"}, {"kind": "insert", "block": "LC-Old", "at": (500, 0), "layer": "LC-NEW"},
    ])
    await lc.by_hand_current_layer(ctx, "LC-OLD-B")
    await lc.by_hand_lock(ctx, "LC-OLD-A")
    both = await both_ways(ctx, "the merge's count", lambda: layer_states.autocad_merge_layers(
        layers=["LC-OLD-A", "LC-OLD-B"], into="LC-NEW"), "layer_objects")
    want = {"LC-OLD-A": {"drawing": 3, "blocks": 1, "attributes": 0}, "LC-OLD-B": {"drawing": 1, "blocks": 1, "attributes": 2}}
    expect(both.data.get("counts") == want and both.data.get("would_move") == 8, f"{want} was drawn, and the answer says {both.data.get('counts')}")
    expect(both.data.get("confirmed") is False, "it says it was confirmed, and nobody did")
    left = await lc.names_in(ctx, "Layers")
    expect({"LC-OLD-A", "LC-OLD-B"} <= set(left), "an old layer went without confirm")
    return ("8 objects on two old layers, one locked, the other current: 4 in model space and on a sheet, 2 in a block, 2 attributes, the "
            f"same counts per layer and place, the same text; both layers still there. {how('layer_objects')}. Not read: a real project drawing")


@in_its_own_drawing
async def bj6_an_attribute_without_its_definition_is_counted_over_com(ctx: Context) -> str:
    await lc.fresh(ctx)
    handle = (await build(ctx, [
        *BLOCKS, {"kind": "line", "to": (1000, 0), "layer": "LC-OLD-A"}, {"kind": "line", "to": (0, 1000), "layer": "LC-NEW"},
        _valve(0, "V-1", "DN50", "LC-NEW", attributes_on="LC-OLD-A")]))[-1]
    if await strip(ctx, "LC-Valve") != 2:
        raise Refused("the runner could not delete the block's two attribute definitions")
    both = await both_ways(ctx, "the merge's count", lambda: layer_states.autocad_merge_layers(layers=["LC-OLD-A"], into="LC-NEW"),
                           "layer_objects", used=None)
    count = (both.data.get("counts") or {}).get("LC-OLD-A") or {}
    expect((count.get("drawing"), count.get("blocks")) == (1, 0), f"one line is on the old layer, and the answer says {count}")
    has = (await attributes(ctx, handle))["has"]
    expect(count.get("attributes") == (2 if has else 0), f"COM's HasAttributes is {has}, and {count.get('attributes')} attributes are counted")
    return (f"the plug-in was asked, its answer not used, the tool read over COM: the same text. Written down: COM's read lists "
            f"{count['attributes']} of the 2 attributes left on the reference. {how('layer_objects')}")


def _asked_to_write(way: Way) -> None:
    if not any(a.operation == "write_attributes" for a in way.ran):
        raise Refused(f"{lc.NOT_THE_NEWER_PLUGIN}: this one was not asked to write the cells")


def _wrote_by_plugin(way: Way) -> None:
    by_plugin(way, "block_attributes")
    by_plugin(way, "write_attributes")


@in_its_own_drawing
async def bk4_a_centred_attribute_stays_centred_both_ways(ctx: Context) -> str:
    await lc.fresh(ctx)
    title = {"kind": "block", "name": "LC-Sheet", "parts": [
        _attribute("NO", 0, text="1"), {**_attribute("REV", 200, text="A", centred=True), "at": (1000, 200)}]}
    refs = (await build(ctx, [title, *[
        {"kind": "insert", "block": "LC-Sheet", "at": (5000 * i, 0), "values": {"NO": str(i + 1)}} for i in range(2)]]))[1:]
    placed = []
    for i, com in enumerate((False, True)):
        way = await one_way(ctx, lambda i=i: text_tools.autocad_set_attributes(
            block_name="LC-Sheet", key="NO", rows=[{"NO": str(i + 1), "REV": "REVISION C1"}]), com)
        done = lc.parse(way.text)
        expect(done.get("changed") == 1, f"one REV was to be written, and the answer says {done.get('changed')}")
        if com:
            over_com(way)
        else:
            _wrote_by_plugin(way)
        placed.append((await attributes(ctx, refs[i]))["listed"]["REV"])
    fast, slow = placed
    for one in placed:
        expect(one["text"] == "REVISION C1", f"REV reads {one['text']!r}")
        expect(bool(one["alignment"]) and all(near(g, w, 1e-6) for g, w in zip(one["alignment"], (1000, 200), strict=True)),
               f"the text was centred on 1000,200 of the block, and is on {one['alignment']}")
        expect(one["insertion"][0] < 1000 - 25, f"a centred text starts left of its point, and this one at {one['insertion'][0]}")
    expect(all(near(g, w, 1e-6) for g, w in zip(fast["insertion"], slow["insertion"], strict=True)),
           f"the text starts at {fast['insertion']} by the plug-in and at {slow['insertion']} over COM")
    return (f"two equal title blocks, REV 'A' to 'REVISION C1', one each way: centred on 1000,200 both, the text starting at "
            f"{fast['insertion'][0]:.4f} both. {how('block_attributes', 'write_attributes')}. Not looked at: a right-aligned one")


@in_its_own_drawing
async def bk5_a_field_is_written_over_com(ctx: Context) -> str:
    handle, shown = await _title_with_a_field(ctx)
    way = await one_way(ctx, lambda: text_tools.autocad_set_attributes(block_name="LC-Sheet", values={"FILE": "M-101.dwg"}), com=False)
    done = lc.parse(way.text)
    by_plugin(way, "block_attributes")
    _asked_to_write(way)
    said = next((a.error for a in way.ran if a.operation == "write_attributes" and a.error), None)
    expect(said and "field" in said, f"the plug-in did not refuse the cell as a field: {clean_words(said or 'it was not asked, or wrote it')[:160]}")
    expect({"block_attributes", "write_attributes"} <= set(way.logged or ()), f"the plug-in's log does not show both: {way.logged}")
    now = (await attributes(ctx, handle))["listed"]["FILE"]
    expect(done.get("changed") == 1 and now["text"] == "M-101.dwg", f"the cell was to read M-101.dwg, and reads {now['text']!r}")
    return (f"the plug-in's log shows 'operation block_attributes' and 'operation write_attributes', and it refused the cell as a field; the tool "
            f"wrote it over COM: {shown!r} to 'M-101.dwg'. Written down: the field is {'still there' if now['field'] else 'gone, the attribute is plain text'}")


@in_its_own_drawing
async def bk6_a_locked_block_stops_the_sheet_or_its_cell(ctx: Context) -> str:
    drawing = await lc.fresh(ctx, "BK6-locked.dwg")
    refs = (await build(ctx, [*BLOCKS, _valve(0, "V-1", "DN50", "M-OPEN", attributes_on="M-OPEN"),
                              _valve(1000, "V-2", "DN50", "M-SHUT", attributes_on="M-SHUT")]))[2:]
    path = ctx.folder / f"{Path(drawing).stem}-edited.csv"
    path.write_text("Handle,TAG\n" + "".join(f"{h},NEW-{i}\n" for i, h in enumerate(refs, 1)), encoding="utf-8")
    await lc.by_hand_lock(ctx, "M-SHUT")

    async def tags() -> list[str]:
        return [(await attributes(ctx, h))["listed"]["TAG"]["text"] for h in refs]

    fast = await one_way(ctx, lambda: attribute_sheet.autocad_apply_attribute_sheet(path=str(path)), com=False)
    by_plugin(fast, "block_attributes")
    _asked_to_write(fast)
    said = lc.refusal(fast.text)
    expect(refs[1].lower() in said.lower() and ("nothing was changed" in said.lower() or "nothing was written" in said.lower()),
           f"it does not say which block would not take the cell and that nothing was changed: {clean_words(said)[:200]}")
    now = await tags()
    expect(now == ["V-1", "V-2"], f"the plug-in refused the sheet, and the tags are {now}")
    com = await one_way(ctx, lambda: attribute_sheet.autocad_apply_attribute_sheet(path=str(path)), com=True)
    over_com(com)
    done = lc.parse(com.text)
    expect(done.get("changed") == 1 and [f.get("handle") for f in done.get("failed") or []] == [refs[1]],
           f"over COM one cell is written and the locked one is under failed: {done.get('changed')} changed, {len(done.get('failed') or [])} failed")
    now = await tags()
    expect(now == ["NEW-1", "V-2"], f"the tags are {now}")
    return (f"with the plug-in: '{clean_words(said)[:150]}', both tags as they were; over COM: NEW-1 written, the block on the locked layer under "
            f"'failed'. {how('block_attributes', 'write_attributes')}. Not looked at: that the refusal left no undo step")


_NEW = frozenset({"new_plugin"})
_FILES = frozenset({"publish"})

CHECKS: tuple[Check, ...] = (
    Check("AS1", "AS", "the summary of a plan with two sheets, both ways", as1_the_summary_is_the_same_both_ways),
    Check("AS2", "AS", "six filtered summaries, both ways", as2_a_filtered_summary_is_the_same_both_ways),
    Check("AS3", "AS", "the plug-in counts clearly faster than COM", as3_the_plugin_counts_faster),
    Check("AS4", "AS", "the extents of a layer, both ways", as4_a_layers_extents_are_the_same_both_ways),
    Check("AS6", "AS", "the counts leave no undo step", as6_the_counts_leave_no_undo_step),
    Check("AS10", "AS", "the drawing report's model space, both ways", as10_the_report_counts_model_space_the_same),
    Check("AU1", "AU", "blocks by name and by layer, both ways", au1_blocks_count_the_same_both_ways),
    Check("AU2", "AU", "dynamic blocks by size and visibility, both ways", au2_dynamic_sizes_count_the_same_both_ways),
    Check("AU3", "AU", "blocks inside blocks, both ways", au3_nested_blocks_count_the_same_both_ways),
    Check("AU4", "AU", "the block list with an xref, both ways", au4_the_block_list_is_the_same_both_ways),
    Check("AU6", "AU", "the plug-in reads blocks clearly faster", au6_the_plugin_reads_blocks_faster),
    Check("AU7", "AU", "a MINSERT, a sheet's block and an xref", au7_a_minsert_a_sheets_block_and_an_xref_count_the_same),
    Check("AU8", "AU", "the block counts leave no undo step", au8_the_block_counts_leave_no_undo_step),
    Check("BB1", "BB", "a plan's lengths and areas, both ways", bb1_a_plans_lengths_are_the_same_both_ways),
    Check("BB2", "BB", "one of every curve measured both ways", bb2_every_curve_measures_the_same_both_ways),
    Check("BB3", "BB", "splines and ellipses measured both ways", bb3_splines_and_ellipses_measure_the_same_both_ways),
    Check("BB4", "BB", "a layer of mixed objects, both ways", bb4_a_mixed_layer_measures_the_same_both_ways),
    Check("BB5", "BB", "a surface and a mesh are read over COM", bb5_a_surface_or_a_mesh_is_read_over_com, _NEW),
    Check("BB6", "BB", "a text search, three times both ways", bb6_a_search_is_the_same_both_ways),
    Check("BB7", "BB", "five text counts, each both ways", bb7_text_counts_are_the_same_both_ways),
    Check("BB8", "BB", "multiline and constant attributes counted over COM", bb8_odd_attributes_are_counted_over_com),
    Check("BB9", "BB", "attributes whose definitions are gone, both ways", bb9_attributes_without_definitions_count_the_same),
    Check("BE1", "BE", "the attribute list and its CSV, both ways", be1_attributes_are_listed_the_same_both_ways),
    Check("BE2", "BE", "attributes by name and layer, both ways", be2_a_filtered_list_is_the_same_both_ways),
    Check("BE3", "BE", "two attribute workbooks with the same rows", be3_two_exports_hold_the_same_rows, _FILES),
    Check("BE6", "BE", "multiline and constant attributes listed over COM", be6_odd_attributes_are_listed_over_com),
    Check("BE7", "BE", "blocks without their definitions listed over COM", be7_blocks_without_their_definitions_are_listed_over_com),
    Check("BE8", "BE", "an invisible attribute, both ways", be8_an_invisible_attribute_is_listed_both_ways, _FILES),
    Check("BE10", "BE", "a field in a title block, both ways", be10_a_field_reads_the_same_both_ways),
    Check("BI1", "BI", "a plan's standards findings, both ways", bi1_a_plans_findings_are_the_same_both_ways),
    Check("BI2", "BI", "a true colour is checked over COM", bi2_a_true_colour_is_checked_over_com),
    Check("BI3", "BI", "overlapping dimensions of seven kinds, both ways", bi3_overlapping_dimensions_are_the_same_both_ways),
    Check("BI4", "BI", "a check of 50 objects only, both ways", bi4_a_capped_check_is_the_same_both_ways),
    Check("BJ1", "BJ", "what a layer merge would move, both ways", bj1_a_merges_count_is_the_same_both_ways),
    Check("BJ6", "BJ", "an attribute without its definition, counted over COM", bj6_an_attribute_without_its_definition_is_counted_over_com),
    Check("BK4", "BK", "a centred attribute stays centred both ways", bk4_a_centred_attribute_stays_centred_both_ways),
    Check("BK5", "BK", "a field attribute is written over COM", bk5_a_field_is_written_over_com),
    Check("BK6", "BK", "a locked block under an edited sheet", bk6_a_locked_block_stops_the_sheet_or_its_cell),
)

BY_EYE: dict[str, str] = {}
