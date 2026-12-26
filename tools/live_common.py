"""What every live check shares: reading a tool's answer, judging it, the padlocks
a row needs, and the few things the runner does in AutoCAD itself.

The checks themselves live in ``live_check.py`` (groups D, E, F) and in one file
per later area: ``live_check_edits.py`` (AA), ``live_check_layers.py`` (AB),
``live_check_blocks.py`` (AC, Y), ``live_check_render.py`` (AE), ``live_check_drawing.py`` (AP, AM),
``live_check_mep3d.py`` (AH), ``live_check_styles.py`` (AN, AL), ``live_check_ribbon2.py`` (AQ), ``live_check_cleanup.py`` (AD), ``live_check_reads.py`` (AS, AO),
``live_check_sheets.py`` (AF), ``live_check_drawtools.py`` (AI), ``live_check_solids.py`` (AR),
``live_check_standards.py`` (AT), ``live_check_setup.py`` (AK, AY), ``live_check_plugin_reads.py`` (AU, BB, BE),
``live_check_keepbox.py`` (AV, AX, AZ, BC), ``live_check_textsafety.py`` (AW, BA, BF),
``live_check_bugfixes.py`` (BD), ``live_check_lengthen.py`` (BH), ``live_check_open_issues.py`` (BQ, BR, BT, BV, BW,
CI, CJ, CK, CL: the open issues of December 2026) and ``live_check_heron.py`` (M to Z, AG, AJ, RV:
Heron's own behaviour). Every check calls Heron's
tools the way a chat does, through the gate, and **measures** the answer: a
count, a size, a refusal's words, a value read back.

Two rules keep the offline tests honest (``tests/live_fakes.py`` plays recorded
answers into the checks):

- A check calls a tool as ``module.autocad_name(...)``, never a function
  imported on its own, so a test can put a recorded answer in its place.
- Anything the runner does in AutoCAD without Heron - its own scratch drawings,
  a line "the modeller" draws by hand, reading a property no tool reports - is a
  function here, called as ``lc.name(...)``, so a test can stand in for it too.
"""

from __future__ import annotations

import json
import math
import os
import re
import sys
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))

from autocad_mcp.core.answers import body, split  # noqa: E402
from autocad_mcp.tools import document  # noqa: E402

TOLERANCE = 1e-4


class Failed(Exception):
    """A row that did not measure up. The message is the evidence."""


class Refused(Exception):
    """A row the padlocks or the machine would not let run."""


def parse(raw: Any) -> dict[str, Any]:
    """A tool result as data. An 'Error: ...' reply becomes the right exception.

    A change job's answer starts with one plain line (DONE, REFUSED, ...: D-62): it is dropped here.
    """
    if not isinstance(raw, str):
        return raw
    raw = body(raw)
    if raw.startswith("Error:"):
        low = raw.lower()
        if any(word in low for word in ("padlock", "press heron", "not connected", "admin", "publish")):
            raise Refused(raw[7:].strip())
        raise Failed(raw[7:].strip())
    try:
        return json.loads(raw)
    except ValueError:
        return {"text": raw}


def expect(condition: Any, message: str) -> None:
    if not condition:
        raise Failed(message)


def near(got: float | None, want: float, tol: float = TOLERANCE) -> bool:
    return got is not None and abs(float(got) - float(want)) <= tol


def near_point(got: Any, want: Any, tol: float = 1e-6) -> bool:
    """Two points the same to tol, comparing as many coordinates as both have (x, y or x, y, z)."""
    if not got or not want:
        return False
    return all(abs(float(a) - float(b)) <= tol for a, b in zip(got, want, strict=False))


def refusal(raw: Any) -> str:
    """The message from a reply that must be a refusal; raises if it was allowed."""
    raw = body(raw)
    expect(isinstance(raw, str) and raw.startswith("Error:"), f"expected a refusal, got: {str(raw)[:120]}")
    return raw[7:].strip()


def first_line(raw: Any) -> str:
    """The plain first line of a change job's answer (DONE - ..., NOTHING CHANGED - ...), or ''."""
    head, _ = split(raw) if isinstance(raw, str) else (None, raw)
    return head or ""


def dist(a: Any, b: Any) -> float:
    return math.dist([float(v) for v in a[:2]], [float(v) for v in b[:2]])


# ---------------------------------------------------------------------------
# What a row needs, beyond Changes on and Ask to Keep off
# ---------------------------------------------------------------------------

# The runner never moves a padlock (D-59): only the modeller's click does. A row
# that needs one in the other position is reported "not run this time" and the
# result already in the register is left alone.
NEEDS: dict[str, tuple[str, bool, str]] = {
    "admin": ("admin", True, "Admin on (Settings, or type HERONADMIN)"),
    "no_admin": ("admin", False, "Admin off"),
    "publish": ("publish", True, "Publish on (Settings, or type HERONPUBLISH)"),
    "no_publish": ("publish", False, "Publish off"),
    # With it on, Heron asks about every erase and waits for the modeller's answer.
    "no_erase_question": ("erase_question", False, "\"Ask before keeping erased objects\" off (Settings)"),
    # Which plug-in AutoCAD runs, read by plugin_kind below: not a padlock, but a row needs it the same way.
    "new_plugin": ("new_plugin", True, "the newer plug-in"),
    "old_plugin": ("old_plugin", True, "a plug-in of 1.8.0 to 1.10.0, before the newer one is installed"),
}

NOT_THE_NEWER_PLUGIN = "not run: needs the newer plug-in"


def unmet(needs: frozenset[str], padlocks: dict[str, Any]) -> str | None:
    """Why a row cannot run with the padlocks as they are, or None when it can."""
    missing = [NEEDS[n][2] for n in sorted(needs) if padlocks.get(NEEDS[n][0]) is not NEEDS[n][1]]
    if not missing:
        return None
    if "new_plugin" in needs and padlocks.get("new_plugin") is not True:
        others = [words for words in missing if words != NEEDS["new_plugin"][2]]
        return NOT_THE_NEWER_PLUGIN + (" (and " + " and ".join(others) + ")" if others else "")
    return "not run this time: it needs " + " and ".join(missing)


def describe_needs(needs: frozenset[str]) -> str:
    return " and ".join(NEEDS[n][2].split(" (")[0] for n in sorted(needs))


# ---------------------------------------------------------------------------
# The rows
# ---------------------------------------------------------------------------


@dataclass
class Context:
    """What the checks share: the version, the padlocks, the scratch drawings, a few things passed along."""

    version: str = "unknown"
    store: dict[str, Any] = field(default_factory=dict)
    padlocks: dict[str, Any] = field(default_factory=dict)
    scratch: str | None = None  # the scratch drawing's name, as AutoCAD lists it
    folder: Path | None = None  # the runner's own folder, once a row needed a saved drawing
    extra: list[str] = field(default_factory=list)  # other drawings the runner opened


@dataclass(frozen=True)
class Check:
    row: str
    group: str
    title: str
    run: Callable[[Context], Awaitable[str]]
    needs: frozenset[str] = frozenset()
    keeps: bool = False  # it also runs with Ask to Keep on, the modeller pressing Keep each time


_GROUP = re.compile(r"^([A-Z]+)\d")


def group_of(row: str) -> str:
    """The group a row id belongs to: 'AA' for AA12, 'E' for E4, 'A' for A8e."""
    match = _GROUP.match(row)
    return match.group(1) if match else row


async def entity_count() -> int:
    """Model-space entities, read from status so it costs no undo step."""
    status = parse(await document.autocad_status())
    return int((status.get("active_drawing") or {}).get("model_space_entities") or 0)


async def variable(name: str) -> Any:
    return parse(await document.autocad_get_variable(name=name)).get("value")


async def recheck() -> dict[str, Any]:
    """autocad_status again: the gate wants the units checked in a drawing it has not seen."""
    return parse(await document.autocad_status())


# ---------------------------------------------------------------------------
# Done in AutoCAD by the runner itself, not through Heron
# ---------------------------------------------------------------------------
#
# Kept to the few things no tool does: the runner's own scratch drawings, a
# change "the modeller" makes by hand, and reading back a property no tool
# reports. None of them goes near the modeller's own drawings.


def _plain(value: Any) -> Any:
    if hasattr(value, "Red") and hasattr(value, "Blue"):
        return [int(value.Red), int(value.Green), int(value.Blue)]
    if isinstance(value, (tuple, list)):
        return [_plain(v) for v in value]
    if isinstance(value, (bool, int, float, str)) or value is None:
        return value
    return str(value)


async def read_padlocks() -> dict[str, Any] | None:
    """The padlocks of the AutoCAD this run works in, read from its plug-in (D-59); None when it cannot tell.

    With the plug-in switched off (HERON_AUTOCAD_BRIDGE=off, a developer's run)
    there are no padlocks: every level is open and nothing asks.
    """
    import asyncio

    from autocad_mcp.core import diagnose, sessions
    from autocad_mcp.core.bridge import bridge_enabled
    from autocad_mcp.tools import explain

    if not bridge_enabled():
        return {"changes": True, "publish": True, "admin": True, "ask_to_keep": False, "held": [], "bridge": "off",
                "erase_question": False}
    return await asyncio.to_thread(explain.padlocks_now, diagnose.report(), sessions.chosen())


async def plugin_kind(heron: dict[str, Any]) -> dict[str, Any]:
    """Which plug-in AutoCAD runs: its version as autocad_status gives it, and whether it is the newer one.

    The newer one cannot be told by its number yet: a build from main still says
    1.10.0, as the released one does. Its ping says whose hold it is (D-165),
    which 1.10.0 and older do not. None for new_plugin: it could not be told.
    """
    import asyncio

    from autocad_mcp.core import diagnose, sessions
    from autocad_mcp.core.bridge import Bridge, older

    version = str(heron.get("plugin_version") or "")
    kind: dict[str, Any] = {"plugin": version, "new_plugin": None, "old_plugin": False}
    if not version:
        return kind
    if older(version, "1.10.0"):
        kind["new_plugin"] = False
    else:

        def ping() -> bool:
            pids = [acad["pid"] for acad in diagnose.report().get("autocads_connected") or []]
            pid = sessions.chosen() if sessions.chosen() in pids else (pids[0] if len(pids) == 1 else None)
            if pid is None:
                raise LookupError("which AutoCAD is not known")
            return isinstance(Bridge(pid).call("ping").get("hold"), dict)

        try:
            kind["new_plugin"] = await asyncio.to_thread(ping)
        except Exception:  # noqa: BLE001 - not known: the rows that need to know are left out
            return kind
    kind["old_plugin"] = kind["new_plugin"] is False and not older(version, "1.8.0") and older(version, "1.10.1")
    return kind


def _whole(path: str) -> str:
    return os.path.normcase(os.path.realpath(path))


def is_ours(ctx: Context, doc: Any) -> bool:
    """Whether an open drawing is one the runner made: by its name, and by where it is.

    The name alone is not enough: a drawing of the modeller's can have the same
    one. The runner's are never saved, or are saved in its own folder.
    """
    if str(doc.Name) not in [ctx.scratch, *ctx.extra]:
        return False
    path = str(doc.FullName or "")
    if not os.path.dirname(path):
        return True
    return ctx.folder is not None and _whole(path).startswith(_whole(str(ctx.folder)) + os.sep)


def _our_doc(ctx: Context) -> Any:
    """The drawing in front, only when it is the runner's own; else the row stops with nothing done."""
    from autocad_mcp.core.connection import get_doc

    doc = get_doc()
    if not is_ours(ctx, doc):
        raise Refused("another drawing came to the front, so the row stopped there: do not click in AutoCAD during the run")
    return doc


async def _by_hand(ctx: Context, what: str, work: Callable[[Any], Any]) -> Any:
    """Do something in the runner's own drawing, never in another one. AutoCAD refusing it is not Heron's failure."""
    from autocad_mcp.core.connection import run

    try:
        return await run(lambda: work(_our_doc(ctx)))
    except (Failed, Refused):
        raise
    except Exception as exc:  # noqa: BLE001 - the row could not be set up, which says nothing about Heron
        raise Refused(f"the runner could not {what} ({type(exc).__name__}: {str(exc)[:120]})") from exc


async def in_front(ctx: Context) -> None:
    """Stop the row unless the drawing in front is one of the runner's own."""
    await _by_hand(ctx, "read which drawing is in front", lambda doc: None)


async def objects(ctx: Context) -> int:
    """How many objects are in the model space of the runner's drawing."""
    return await _by_hand(ctx, "count the objects", lambda doc: int(doc.ModelSpace.Count))


async def drawing_facts(ctx: Context) -> dict[str, Any]:
    """The facts Heron compares before it undoes (layers, styles, current settings, UCS, view, marks): read, nothing sent."""
    from autocad_mcp.core import undo_trace

    return await _by_hand(ctx, "read the drawing's settings", undo_trace.read)


async def has_layer(ctx: Context, name: str) -> bool:
    def look(doc: Any) -> bool:
        return any(str(doc.Layers.Item(i).Name).lower() == name.lower() for i in range(int(doc.Layers.Count)))

    return await _by_hand(ctx, "list the layers", look)


async def by_hand_layer(ctx: Context, name: str) -> None:
    """A new layer, as the modeller makes one in the Layer Properties Manager, not through Heron."""
    await _by_hand(ctx, "make a layer", lambda doc: str(doc.Layers.Add(name).Name))


async def by_hand_erase(ctx: Context, handle: str) -> None:
    """Erase one object as the modeller does with E: no Heron, so no erase question."""
    await _by_hand(ctx, "erase an object", lambda doc: doc.HandleToObject(handle).Delete())


async def by_hand_undo(ctx: Context) -> None:
    """One Ctrl+Z (the U command) in the runner's own drawing, waited for. Never leaves a command open."""
    import time

    def undo(doc: Any) -> None:
        doc.SendCommand("_.U ")
        deadline = time.monotonic() + 10.0
        while int(doc.GetVariable("CMDACTIVE") or 0):
            if time.monotonic() >= deadline:
                doc.SendCommand("\x1b\x1b")
                raise Refused("AutoCAD was still in a command 10 s after one Ctrl+Z, and the runner pressed Esc")
            time.sleep(0.1)

    await _by_hand(ctx, "press Ctrl+Z once", undo)


async def by_hand_variable(ctx: Context, name: str, value: Any) -> Any:
    """Type a setting as the modeller does (CTAB, LIGHTINGUNITS, a render setting). What it was before."""

    def write(doc: Any) -> Any:
        from autocad_mcp.core.variants import set_variable

        was = doc.GetVariable(name)
        set_variable(doc, name, value)
        return _plain(was)

    return await _by_hand(ctx, f"set {name}", write)


async def by_hand_leader(ctx: Context, points: list[list[float]], words: str | None) -> dict[str, Any]:
    """An old-style LEADER as the modeller types one, with an MText on it or with none. {"leader", "text"}: handles."""

    def draw(doc: Any) -> dict[str, Any]:
        from autocad_mcp.core.variants import apoint, double_array

        space = doc.ModelSpace
        text = space.AddMText(apoint(*points[-1]), 1000.0, words) if words is not None else None
        # None itself: AutoCAD takes it, and no VARIANT of it can be made (measured 2026-12-26).
        leader = space.AddLeader(double_array([v for point in points for v in point]), text, 2)  # acLineWithArrow
        return {"leader": str(leader.Handle), "text": None if text is None else str(text.Handle)}

    return await _by_hand(ctx, "draw a leader", draw)


async def by_hand_attribute(ctx: Context, handle: str, values: dict[str, Any]) -> dict[str, Any]:
    """Set properties of a placed block's first attribute, as in Properties, and read them back (with its place)."""

    def write(doc: Any) -> dict[str, Any]:
        attribute = doc.HandleToObject(handle).GetAttributes()[0]
        for name, value in values.items():
            setattr(attribute, name, value)
        return {name: _plain(getattr(attribute, name)) for name in (*values, "TextString", "InsertionPoint", "Layer")}

    return await _by_hand(ctx, "change an attribute", write)


async def table_cell(ctx: Context, handle: str, *words: str) -> str:
    """The text of the first cell that holds one of the words, with its format codes when AutoCAD gives them; '' for none."""

    def find(doc: Any) -> str:
        table = doc.HandleToObject(handle)
        for row in range(int(table.Rows)):
            for column in range(int(table.Columns)):
                text = str(table.GetText(row, column))
                if any(word in text for word in words):
                    return text
        return ""

    return await _by_hand(ctx, "read a table cell", find)


async def by_hand_look(ctx: Context, handle: str, direction: list[float]) -> None:
    """Turn the view inside a viewport (an isometric one, say), as the modeller does with the ViewCube in it."""
    from autocad_mcp.core.variants import apoint

    def turn(doc: Any) -> None:
        doc.HandleToObject(handle).Direction = apoint(*direction)

    await _by_hand(ctx, "turn a viewport's view", turn)


async def main_viewport(ctx: Context, sheet: str) -> str:
    """The handle of a sheet's own main viewport: the first object AutoCAD keeps on every sheet that was opened."""

    def find(doc: Any) -> str:
        first = doc.Layouts.Item(sheet).Block.Item(0)
        if str(first.ObjectName) != "AcDbViewport":
            raise LookupError(f"the first object on the sheet is a {first.ObjectName}")
        return str(first.Handle)

    return await _by_hand(ctx, "find the sheet's main viewport", find)


async def tabs(ctx: Context) -> list[str]:
    """The sheets' names in the order of their tabs, model space left out."""

    def names(doc: Any) -> list[str]:
        found = [doc.Layouts.Item(i) for i in range(int(doc.Layouts.Count))]
        return [str(t.Name) for t in sorted(found, key=lambda t: int(t.TabOrder)) if str(t.Name) != "Model"]

    return await _by_hand(ctx, "list the sheets", names)


async def page_setups(ctx: Context, sheets: list[str]) -> dict[str, dict[str, Any]]:
    """What Page Setup shows for each sheet, read from AutoCAD itself; a value it will not give is left out."""

    def read(doc: Any) -> dict[str, dict[str, Any]]:
        found: dict[str, dict[str, Any]] = {}
        for sheet in sheets:
            layout = doc.Layouts.Item(sheet)
            facts: dict[str, Any] = {}
            for name in ("ConfigName", "CanonicalMediaName", "StyleSheet", "PlotType", "CenterPlot", "UseStandardScale",
                         "StandardScale", "PlotRotation"):
                try:
                    facts[name] = _plain(getattr(layout, name))
                except Exception:  # noqa: BLE001 - one value less
                    continue
            for name, ask in (("CustomScale", "GetCustomScale"), ("Window", "GetWindowToPlot")):
                try:
                    facts[name] = _plain(getattr(layout, ask)())
                except Exception:  # noqa: BLE001 - this AutoCAD does not give it to a script
                    continue
            found[sheet] = facts
        return found

    return await _by_hand(ctx, "read the page setups", read)


async def saved_page_setups(ctx: Context) -> list[str]:
    """The names in the Page Setup Manager."""
    return await _by_hand(
        ctx, "list the saved page setups",
        lambda doc: [str(doc.PlotConfigurations.Item(i).Name) for i in range(int(doc.PlotConfigurations.Count))],
    )


async def dynamic_block_files(ctx: Context) -> list[str]:
    """AutoCAD's own sample drawings of dynamic blocks, metric ones first; [] when they are not installed."""

    def find(doc: Any) -> list[str]:
        folder = Path(str(doc.Application.Path)) / "Sample"
        found = [str(p) for p in folder.glob("*/Dynamic Blocks/*.dwg")] if folder.is_dir() else []
        return sorted(found, key=lambda p: ("Metric" not in p, p))

    return await _by_hand(ctx, "look for AutoCAD's own sample blocks", find)


def _doc_named(ctx: Context, app: Any, name: str) -> Any:
    """The runner's own drawing of that name, never one of the modeller's with the same name."""
    for i in range(int(app.Documents.Count)):
        doc = app.Documents.Item(i)
        if str(doc.Name) == name and is_ours(ctx, doc):
            return doc
    return None


async def save_scratch(ctx: Context) -> Path:
    """Save the scratch drawing into the runner's own folder (once), for rows that need a drawing on disk.

    The folder is new and empty, in %TEMP%, and is removed at the end of the
    run. Checked again with autocad_status, since the drawing's name changes.
    """
    import tempfile

    from autocad_mcp.core.connection import get_app, run

    if ctx.folder is None:
        ctx.folder = Path(tempfile.mkdtemp(prefix="heron-live-check-"))
    target = ctx.folder / "project" / "live-check.dwg"
    target.parent.mkdir(parents=True, exist_ok=True)
    if ctx.scratch and ctx.scratch.lower() == target.name.lower():
        return target

    def save() -> str:
        doc = _doc_named(ctx, get_app(), str(ctx.scratch))
        if doc is None:
            raise Failed(f"the runner's own drawing {ctx.scratch} is not open any more")
        doc.Activate()
        doc.SaveAs(str(target))
        return str(doc.Name)

    ctx.scratch = await run(save)
    await recheck()
    return target


async def other_drawing(ctx: Context, folder: str, name: str = "other.dwg") -> Path:
    """A second scratch drawing, saved in its own folder of the runner's folder, made active and checked."""
    import tempfile

    from autocad_mcp.core.connection import get_app, run

    if ctx.folder is None:
        ctx.folder = Path(tempfile.mkdtemp(prefix="heron-live-check-"))
    target = ctx.folder / folder / name
    target.parent.mkdir(parents=True, exist_ok=True)

    def make() -> str:
        app = get_app()
        doc = app.Documents.Add()
        doc.SaveAs(str(target))
        doc.Activate()
        return str(doc.Name)

    made = await run(make)
    ctx.extra.append(made)
    await recheck()
    return target


async def new_drawing(ctx: Context) -> str:
    """Another new drawing, never saved, made active and checked. Its name (Drawing2.dwg ...)."""
    from autocad_mcp.core.connection import get_app, run

    def make() -> str:
        doc = get_app().Documents.Add()
        doc.Activate()
        return str(doc.Name)

    made = await run(make)
    ctx.extra.append(made)
    await recheck()
    return made


async def save_active(ctx: Context) -> None:
    """Save the active drawing where it is: only ever one of the runner's own, already saved in its folder."""

    def save(doc: Any) -> None:
        if not os.path.dirname(str(doc.FullName or "")):
            raise Failed(f"the runner's own drawing {doc.Name} was never saved in its folder")
        doc.Save()

    await _by_hand(ctx, "save its own drawing", save)


async def save_as(ctx: Context, target: Path) -> str:
    """Save As the active drawing, as the modeller does by hand (not through Heron). Its new name. No status check."""
    from autocad_mcp.core.connection import get_doc, run

    def save() -> tuple[str, str]:
        doc = get_doc()
        was = str(doc.Name)
        if was not in [ctx.scratch, *ctx.extra]:
            raise Failed(f"the runner saves only its own drawings, not {was}")
        doc.SaveAs(str(target))
        return was, str(doc.Name)

    was, now = await run(save)
    ctx.extra = [now if n == was else n for n in ctx.extra]
    if ctx.scratch == was:
        ctx.scratch = now
    return now


async def close_drawing(ctx: Context, name: str) -> None:
    """Close one of the runner's own drawings without saving, as the modeller does by hand. No status check."""
    from autocad_mcp.core.connection import get_app, run

    if name not in ctx.extra:
        raise Failed(f"the runner closes only its own drawings, not {name}")

    def close() -> None:
        app = get_app()
        for i in range(int(app.Documents.Count)):
            doc = app.Documents.Item(i)
            if str(doc.Name) == name and is_ours(ctx, doc):
                doc.Close(False)
                return

    await run(close)
    ctx.extra.remove(name)


async def open_drawing(ctx: Context, path: Path) -> str:
    """Open a drawing from the runner's own folder, as the modeller does by hand, and leave it in front. No status check."""
    from autocad_mcp.core.connection import get_app, run

    def open_it() -> str:
        doc = get_app().Documents.Open(str(path))
        doc.Activate()
        return str(doc.Name)

    opened = await run(open_it)
    ctx.extra.append(opened)
    return opened


async def activate(ctx: Context, name: str | None = None) -> None:
    """Make a drawing active (the scratch drawing when no name is given) and check it again."""
    from autocad_mcp.core.connection import get_app, run

    wanted = name or ctx.scratch

    def go() -> None:
        doc = _doc_named(ctx, get_app(), str(wanted))
        if doc is None:
            raise Failed(f"the drawing {wanted} is not open any more")
        doc.Activate()

    await run(go)
    await recheck()


async def drawing_names() -> list[str]:
    """The drawings open in AutoCAD, by name."""
    from autocad_mcp.core.connection import get_app, run

    def names() -> list[str]:
        app = get_app()
        return [str(app.Documents.Item(i).Name) for i in range(int(app.Documents.Count))]

    return await run(names)


async def read_props(handle: str, names: list[str]) -> dict[str, Any]:
    """Read properties no tool reports (Lineweight, ConstantWidth, TrueColor ...); None for one it lacks."""
    from autocad_mcp.acad.entities import resolve_handle
    from autocad_mcp.core.connection import get_doc, run

    def read() -> dict[str, Any]:
        entity = resolve_handle(get_doc(), handle)
        out: dict[str, Any] = {}
        for name in names:
            try:
                out[name] = _plain(getattr(entity, name))
            except BaseException:  # noqa: BLE001 - a property this object does not have
                out[name] = None
        return out

    return await run(read)


async def exists(handle: str) -> bool:
    """Whether an object with this handle is in the active drawing (not erased)."""
    from autocad_mcp.core.connection import get_doc, run

    def look() -> bool:
        try:
            entity = get_doc().HandleToObject(handle)
        except BaseException:  # noqa: BLE001 - no such handle, or erased
            return False
        return entity is not None

    return await run(look)


async def by_hand_line(start: list[float], end: list[float]) -> str:
    """A line drawn as the modeller draws one: the LINE command, not through Heron. Its handle.

    A line added through COM is no undo step of its own: it can join the step before it, so one Ctrl+Z took
    more than the line (measured 2026-12-26). A command's always is one.
    """
    from autocad_mcp.core.connection import get_doc, run

    def draw() -> str:
        doc = get_doc()
        first, last = (",".join(f"{float(v):.6f}" for v in (*point, 0.0)[:3]) for point in (start, end))
        doc.SendCommand(f"_.LINE _NON *{first} _NON *{last}  ")
        return str(doc.ModelSpace.Item(doc.ModelSpace.Count - 1).Handle)

    return await run(draw)


async def by_hand_set(handle: str, name: str, value: Any) -> dict[str, Any]:
    """Set one COM property straight on an object, as Heron's own code does, and time it (#270).

    Answers ``{"error": "<type>: <words>" or None, "seconds": <how long>}``; never raises.
    """
    import time

    from autocad_mcp.acad.entities import resolve_handle
    from autocad_mcp.core.connection import get_doc, run

    def write() -> None:
        setattr(resolve_handle(get_doc(), handle), name, value)

    started = time.monotonic()
    try:
        await run(write)
        error = None
    except BaseException as exc:  # noqa: BLE001 - the answer is what the row measures
        error = f"{type(exc).__name__}: {exc}"
    return {"error": error, "seconds": round(time.monotonic() - started, 2)}


async def by_hand_get(handle: str, name: str) -> dict[str, Any]:
    """Read one COM member straight off an object, as Heron's own code does, and time it (#280).

    Answers ``{"error": "<type>: <words>" or None, "seconds": <how long>}``; never raises.
    """
    import time

    from autocad_mcp.acad.entities import resolve_handle
    from autocad_mcp.core.connection import get_doc, run

    def read() -> None:
        getattr(resolve_handle(get_doc(), handle), name)

    started = time.monotonic()
    try:
        await run(read)
        error = None
    except BaseException as exc:  # noqa: BLE001 - the answer is what the row measures
        error = f"{type(exc).__name__}: {exc}"
    return {"error": error, "seconds": round(time.monotonic() - started, 2)}


async def by_hand_group(handles: list[str], name: str) -> str:
    """A group made as the modeller makes one with GROUP (name '*' for an unnamed one), not through Heron."""
    from autocad_mcp.core.connection import get_doc, run
    from autocad_mcp.core.variants import object_array

    def make() -> str:
        doc = get_doc()
        group = doc.Groups.Add(name)
        group.AppendItems(object_array([doc.HandleToObject(h) for h in handles]))
        return str(group.Name)

    return await run(make)


async def by_hand_width(handle: str, segment: int, start: float, end: float) -> None:
    """Give one polyline segment a tapering width, as the modeller does in Properties (no tool sets one)."""
    from autocad_mcp.acad.entities import resolve_handle
    from autocad_mcp.core.connection import get_doc, run

    def taper() -> None:
        resolve_handle(get_doc(), handle).SetWidth(segment, float(start), float(end))

    await run(taper)


async def by_hand_true_colour(handle: str, rgb: list[int]) -> None:
    """Give an object a true colour (RGB), as the modeller does in Properties (no tool sets one)."""
    from autocad_mcp.acad.entities import resolve_handle
    from autocad_mcp.core.connection import get_app, get_doc, run

    def paint() -> None:
        entity = resolve_handle(get_doc(), handle)
        version = str(get_app().Version).split(".")[0]
        colour = get_app().GetInterfaceObject(f"AutoCAD.AcCmColor.{version}")
        colour.SetRGB(int(rgb[0]), int(rgb[1]), int(rgb[2]))
        entity.TrueColor = colour

    await run(paint)


def origin(row: str) -> tuple[float, float]:
    """A spot in the scratch drawing that belongs to one row, so no two rows' objects meet.

    Far from where groups D, E and F draw (x below 100,000): x from 2,000,000
    by group, y by row number.
    """
    group = group_of(row)
    rank = sum((ord(c) - 64) * 27**i for i, c in enumerate(reversed(group)))
    tail = row[len(group):]
    number = int(re.sub(r"\D", "", tail) or 0)
    extra = 5000.0 if tail and tail[-1].isalpha() else 0.0
    return 2_000_000.0 + 100_000.0 * rank, 10_000.0 * number + extra


def files_in(folder: Path, pattern: str = "*") -> list[str]:
    """The names of the files in a folder that match a pattern, sorted; [] when there is no folder."""
    try:
        return sorted(p.name for p in Path(folder).glob(pattern) if p.is_file())
    except OSError:
        return []


def addin_log_lines() -> list[str]:
    """Today's lines of the plug-in's own log (``%LOCALAPPDATA%\\Heron\\autocad\\logs``, named by the UTC date); [] when there is none."""
    from datetime import datetime, timezone

    base = os.environ.get("LOCALAPPDATA") or str(Path.home() / "AppData" / "Local")
    name = f"addin-{datetime.now(timezone.utc):%Y%m%d}.log"
    try:
        return (Path(base) / "Heron" / "autocad" / "logs" / name).read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return []


def file_stamp(path: Path) -> tuple[int, float] | None:
    """(size, modified time) of a file, or None when there is none."""
    try:
        stat = path.stat()
    except OSError:
        return None
    return stat.st_size, stat.st_mtime
