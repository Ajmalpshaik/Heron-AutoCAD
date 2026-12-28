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
CI, CJ, CK, CL: the open issues of December 2026), ``live_check_december.py`` (more rows of those BR to CL
groups), ``live_check_newer_tools.py`` (BO, BY, CA, CE),
``live_check_drawings.py`` (CC, CF, CG and parts of CB, CD: jobs, undo, two drawings open),
``live_check_sessions.py`` (BP, BS, BX and parts of CB, CD: what a chat sends, a second chat, a second AutoCAD),
``live_check_compare.py`` (rows of AS, AU, BB, BE, BI, BJ, BK: the plug-in's answer against the same call over COM),
``live_check_older_pc.py`` (S, and the rows of BC, BL, BQ to BV and CI to CM that were left to a person)
``live_check_everyday.py`` (CN and CO: the everyday tools that had no row, and options no row had used)
and ``live_check_heron.py`` (M to Z, AG, AJ, RV: Heron's own behaviour). Every check calls Heron's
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
    # Counted by live_check.ready: the runner never starts an AutoCAD, and never closes one.
    "second_autocad": ("second_autocad", True, "a second AutoCAD open, with Heron pressed in it"),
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

    The number alone cannot tell: a build from main between 1.10.0 and 1.11.0 says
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


async def by_hand_read(ctx: Context, name: str) -> Any:
    """A system variable as it is now, read without a tool."""
    return await _by_hand(ctx, f"read {name}", lambda doc: doc.GetVariable(name))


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


AFTER_SAVE = 1.5  # seconds AutoCAD is left idle between a save and the close of that drawing
SAVED_LATELY = 60.0


def saved_lately(paths: list[str], now: float) -> bool:
    """Whether one of these files was written in the last minute. A path of a drawing never saved is no file."""
    for path in paths:
        stamp = file_stamp(Path(path)) if os.path.dirname(path) else None
        if stamp and now - stamp[1] < SAVED_LATELY:
            return True
    return False


async def settle(ctx: Context, name: str | None = None) -> None:
    """Before the runner closes its own drawing (or all of them): leave AutoCAD idle when one was saved lately.

    The plug-in of 1.10.0 looks at a saved drawing again when AutoCAD is next idle, and AutoCAD
    ended itself when the drawing was closed before that (measured 2026-12-27, D-191).
    """
    import asyncio
    import time

    from autocad_mcp.core.connection import get_app, run

    def paths() -> list[str]:
        app = get_app()
        opened = [app.Documents.Item(i) for i in range(int(app.Documents.Count))]
        return [str(doc.FullName or "") for doc in opened if is_ours(ctx, doc) and name in (None, str(doc.Name))]

    if saved_lately(await run(paths), time.time()):
        await asyncio.sleep(AFTER_SAVE)
        await document.autocad_status()  # one read through Heron: AutoCAD answered, so it was idle


async def close_drawing(ctx: Context, name: str) -> None:
    """Close one of the runner's own drawings without saving, as the modeller does by hand. No status check."""
    from autocad_mcp.core.connection import get_app, run

    if name not in ctx.extra:
        raise Failed(f"the runner closes only its own drawings, not {name}")
    await settle(ctx, name)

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


# ---------------------------------------------------------------------------
# For the groups of December 2026 (BO to CG): views, blocks, tables, old curves
# ---------------------------------------------------------------------------


async def fresh(ctx: Context, name: str | None = None, check: bool = True) -> str:
    """A new metric drawing of the runner's own, in front. Its name.

    With ``name`` it is saved under it in the runner's folder. ``check=False``:
    no autocad_status after it, as when the modeller opens one while Heron works.
    """
    import tempfile

    from autocad_mcp.core.connection import get_app, run

    target = None
    if name:
        if ctx.folder is None:
            ctx.folder = Path(tempfile.mkdtemp(prefix="heron-live-check-"))
        target = ctx.folder / name

    def make() -> str:
        doc = get_app().Documents.Add("acadiso.dwt")
        if target is not None:
            doc.SaveAs(str(target))
        doc.Activate()
        return str(doc.Name)

    made = await run(make)
    ctx.extra.append(made)
    if check:
        await recheck()
    return made


async def bring_forward(ctx: Context, name: str) -> None:
    """Click on the tab of one of the runner's own drawings: in front, and no autocad_status after it."""
    from autocad_mcp.core.connection import get_app, run

    def go() -> None:
        doc = _doc_named(ctx, get_app(), name)
        if doc is None:
            raise Failed(f"the drawing {name} is not open any more")
        doc.Activate()

    await run(go)


async def names_in(ctx: Context, table: str) -> list[str]:
    """The names in one of the drawing's tables (Blocks, Layers, TextStyles, DimStyles, SectionPlanes ...), sorted."""

    def read(doc: Any) -> list[str]:
        found = getattr(doc, table)
        return sorted(str(found.Item(i).Name) for i in range(int(found.Count)))

    return await _by_hand(ctx, f"list the drawing's {table}", read)


async def layer_property(ctx: Context, layer: str, name: str) -> Any:
    """One property of a layer (Material, Lock), as the Layer Properties Manager shows it."""
    return await _by_hand(ctx, f"read a layer's {name}", lambda doc: _plain(getattr(doc.Layers.Item(layer), name)))


async def by_hand_lock(ctx: Context, layer: str, locked: bool = True) -> None:
    """Lock or unlock a layer in the Layer Properties Manager."""

    def turn(doc: Any) -> None:
        doc.Layers.Item(layer).Lock = locked

    await _by_hand(ctx, "lock a layer", turn)


async def by_hand_current_layer(ctx: Context, layer: str) -> None:
    def turn(doc: Any) -> None:
        doc.ActiveLayer = doc.Layers.Item(layer)

    await _by_hand(ctx, "make a layer current", turn)


async def by_hand_dim_style(ctx: Context, style: str) -> int:
    """Make a dimension style current. DIMANNO after it: 1 for an annotative style."""

    def turn(doc: Any) -> int:
        doc.ActiveDimStyle = doc.DimStyles.Item(style)
        return int(doc.GetVariable("DIMANNO"))

    return await _by_hand(ctx, f"make the dimension style {style} current", turn)


async def view(ctx: Context) -> dict[str, Any]:
    """The view on the screen, as AutoCAD's own variables give it, rounded so two reads can be compared."""

    def read(doc: Any) -> dict[str, Any]:
        found: dict[str, Any] = {}
        for name in ("VIEWDIR", "TARGET", "VIEWCTR", "VIEWSIZE", "VIEWTWIST", "PERSPECTIVE", "WORLDUCS"):
            try:
                value = _plain(doc.GetVariable(name))
            except Exception:  # noqa: BLE001 - one this AutoCAD does not give
                continue
            if isinstance(value, list):
                value = [round(float(v), 4) for v in value]
            found[name] = round(value, 4) if isinstance(value, float) else value
        return found

    return await _by_hand(ctx, "read the view", read)


async def by_hand_view(ctx: Context, direction: list[float], target: list[float]) -> None:
    """Look from another side at another point, as 3DORBIT leaves the view."""

    def turn(doc: Any) -> None:
        from autocad_mcp.core.variants import apoint

        port = doc.ActiveViewport
        port.Direction = apoint(*direction)
        port.Target = apoint(*target)
        doc.ActiveViewport = port

    await _by_hand(ctx, "turn the view", turn)


async def by_hand_twist(ctx: Context) -> None:
    """A plan view of the current UCS: with a turned UCS that is a twisted view, and AutoCAD asks nothing more."""
    import time

    def turn(doc: Any) -> None:
        # Where PLAN is turned down, its answer C would start CIRCLE instead: only where it works.
        if str(doc.GetVariable("CTAB")).lower() != "model" or int(doc.GetVariable("PERSPECTIVE") or 0):
            raise Refused("the runner types PLAN only on the Model tab with perspective off")
        doc.SendCommand("_.PLAN _C ")
        deadline = time.monotonic() + 5.0
        while int(doc.GetVariable("CMDACTIVE") or 0):
            if time.monotonic() >= deadline:
                doc.SendCommand("\x1b\x1b")
                raise Refused("AutoCAD was still in the PLAN command after 5 s, and the runner pressed Esc")
            time.sleep(0.1)

    await _by_hand(ctx, "twist the view", turn)


async def by_hand_into_viewport(ctx: Context, handle: str) -> None:
    """Double-click into a viewport of the sheet in front."""

    def enter(doc: Any) -> None:
        doc.HandleToObject(handle).Display(True)
        doc.MSpace = True

    await _by_hand(ctx, "go into a viewport", enter)


async def by_hand_out_of_viewport(ctx: Context) -> None:
    """Double-click outside the viewport: back on the sheet. CVPORT 1 is refused over COM (D-211)."""

    def leave(doc: Any) -> None:
        doc.MSpace = False

    await _by_hand(ctx, "leave a viewport", leave)


async def by_hand_block(ctx: Context, name: str, parts: list[dict[str, Any]]) -> None:
    """A block definition, as BEDIT makes one, with nothing placed. An existing one gets the parts added.

    A part: {"kind": "line" | "circle" | "text" | "insert", "layer", "color", and "at", "to", "radius", "text", "height", "block"}.
    """

    def make(doc: Any) -> None:
        from autocad_mcp.core.variants import apoint

        had = {str(doc.Blocks.Item(i).Name).lower() for i in range(int(doc.Blocks.Count))}
        block = doc.Blocks.Item(name) if name.lower() in had else doc.Blocks.Add(apoint(0, 0, 0), name)
        for part in parts:
            at = apoint(*part.get("at", (0, 0, 0)))
            if part["kind"] == "line":
                one = block.AddLine(at, apoint(*part["to"]))
            elif part["kind"] == "circle":
                one = block.AddCircle(at, float(part["radius"]))
            elif part["kind"] == "text":
                one = block.AddText(part["text"], at, float(part.get("height", 100)))
            else:
                one = block.InsertBlock(at, part["block"], 1.0, 1.0, 1.0, 0.0)
            if "layer" in part:
                one.Layer = part["layer"]
            if "color" in part:
                one.Color = int(part["color"])

    await _by_hand(ctx, "make a block", make)


async def block_parts(ctx: Context, name: str) -> list[dict[str, Any]]:
    """What is inside a block definition, read from AutoCAD itself: one row a part, with the properties it has."""

    def read(doc: Any) -> list[dict[str, Any]]:
        block, rows = doc.Blocks.Item(name), []
        for i in range(int(block.Count)):
            part, row = block.Item(i), {}
            for what in ("ObjectName", "Layer", "Color", "TextString", "Name", "PatternName", "PatternScale"):
                try:
                    row[what] = _plain(getattr(part, what))
                except Exception:  # noqa: BLE001 - this kind of part has none
                    continue
            rows.append(row)
        return rows

    return await _by_hand(ctx, "read a block's parts", read)


async def stored_block(ctx: Context, handle: str) -> str:
    """The definition a placed block shows now: its own name, or *U12 for a changed copy of a dynamic block."""
    return await _by_hand(ctx, "read a placed block", lambda doc: str(doc.HandleToObject(handle).Name))


async def by_hand_text(ctx: Context, words: str, at: list[float], layer: str = "0", sheet: str | None = None) -> str:
    """A line of text drawn without Heron, in model space or on a sheet. Its handle."""

    def write(doc: Any) -> str:
        from autocad_mcp.core.variants import apoint

        space = doc.Layouts.Item(sheet).Block if sheet else doc.ModelSpace
        text = space.AddText(words, apoint(*at), 50.0)
        text.Layer = layer
        return str(text.Handle)

    return await _by_hand(ctx, "write a text", write)


async def circles(ctx: Context) -> list[list[float]]:
    """The centre [x, y] of every circle in the model space of the runner's drawing, in the order they were drawn."""

    def read(doc: Any) -> list[list[float]]:
        found = []
        space = doc.ModelSpace
        for i in range(int(space.Count)):
            one = space.Item(i)
            if str(one.ObjectName) == "AcDbCircle":
                found.append([round(float(v), 4) for v in one.Center[:2]])
        return found

    return await _by_hand(ctx, "read the circles", read)


async def table_facts(ctx: Context, handle: str, cells: list[list[int]]) -> dict[str, Any]:
    """A table as its Properties show it: the margins, and for each [row, column] its alignment, height and text."""

    def read(doc: Any) -> dict[str, Any]:
        table = doc.HandleToObject(handle)
        return {
            "horizontal": round(float(table.HorzCellMargin), 6), "vertical": round(float(table.VertCellMargin), 6),
            "cells": [
                {"alignment": int(table.GetCellAlignment(row, column)),
                 "height": round(float(table.GetCellTextHeight(row, column)), 6),
                 "text": str(table.GetText(row, column))}
                for row, column in cells
            ],
        }  # fmt: skip

    return await _by_hand(ctx, "read the table", read)


async def by_hand_old_curves(ctx: Context, o: tuple[float, float]) -> dict[str, list[dict[str, Any]]]:
    """An old-style 2D polyline, two 3D polylines and a polygon mesh. {"flat", "three_d", "mesh"}: handle, ObjectName, Length."""

    def draw(doc: Any) -> dict[str, list[dict[str, Any]]]:
        from autocad_mcp.core.variants import double_array

        def at(*points: tuple[float, float, float]) -> Any:
            return double_array([v for x, y, z in points for v in (o[0] + x, o[1] + y, z)])

        def said(one: Any) -> dict[str, Any]:
            row = {"handle": str(one.Handle), "ObjectName": str(one.ObjectName)}
            try:
                row["Length"] = float(one.Length)
            except Exception:  # noqa: BLE001 - a mesh has none
                pass
            return row

        space = doc.ModelSpace
        return {
            "flat": [said(space.AddPolyline(at((0, 0, 0), (1000, 0, 0), (1000, 500, 0))))],
            "three_d": [said(space.Add3DPoly(at((0, 1000, 0), (300, 1000, 400)))),
                        said(space.Add3DPoly(at((0, 2000, 0), (1000, 2000, 0), (1000, 2000, 700))))],
            "mesh": [said(space.Add3DMesh(3, 3, at(*[(500.0 * i, 3000 + 500.0 * j, 100.0 * i * j)
                                                     for i in range(3) for j in range(3)])))],
        }  # fmt: skip

    return await _by_hand(ctx, "draw the old-style curves", draw)


async def is_open_for_reading_only(ctx: Context) -> bool:
    return await _by_hand(ctx, "read how the drawing was opened", lambda doc: bool(doc.ReadOnly))


# ---------------------------------------------------------------------------
# As a chat sends it, a job on the way, and a second chat
# ---------------------------------------------------------------------------


def all_tools() -> None:
    """Every tool on the server, as in a chat: autocad_play_steps and as_chat go through the server's own door."""
    from autocad_mcp.tools import register_all

    register_all()


def words_of(result: Any) -> str:
    """The text of what the server gives back for a call; pictures are left out."""
    content = getattr(result, "content", result)
    blocks = content if isinstance(content, (list, tuple)) else [content]
    return "\n\n".join(b.text for b in blocks if isinstance(getattr(b, "text", None), str))


async def as_chat(ctx: Context, tool: str, arguments: dict[str, Any]) -> str:
    """One call through the server's own door, where a parameter the tool does not have is refused (D-161). Its text."""
    from autocad_mcp.core.registry import mcp

    all_tools()
    await in_front(ctx)
    try:
        return words_of(await mcp.call_tool(tool, arguments, None))
    except Exception as exc:  # noqa: BLE001 - what the chat would be told
        return f"Error: {exc}"


async def job_reached(path: Path, step: int, seconds: float = 12.0) -> bool:
    """Wait until autocad_play_steps has begun that step of the job, read from Heron's own record of it. False: not in time."""
    import asyncio
    import time

    from autocad_mcp.acad import play_record

    until = time.monotonic() + seconds
    while time.monotonic() < until:
        record = play_record.load(Path(path))
        if max(record.cut_off or 0, record.last) >= step:
            return True
        await asyncio.sleep(0.03)
    return False


def forget_job(path: Path) -> None:
    """Remove Heron's record of a job the runner wrote itself."""
    from autocad_mcp.acad import play_record

    play_record.record_file(Path(path)).unlink(missing_ok=True)


def autocads_connected() -> int:
    """How many AutoCADs have Heron pressed. The runner never starts one."""
    from autocad_mcp.core import sessions
    from autocad_mcp.core.bridge import bridge_enabled

    return len(sessions.connected()) if bridge_enabled() else 1


WHICH_AUTOCAD = "Run it again with --autocad and the process number of the one to work in (Bridge Status on the Heron tab shows it)."
AUTOCAD_OPTION = {"type": int, "metavar": "PROCESS", "help": "with two AutoCADs connected: the one to work in"}


def _autocad_line(acad: dict[str, Any]) -> str:
    drawing = f", {acad['drawing']} in front" if acad.get("drawing") else ""
    return f"  process {acad['pid']}: AutoCAD {acad.get('acad_version') or '?'}{drawing}"


async def autocad_settled(pid: int | None, use_autocad: Callable[[int | None], Awaitable[str]]) -> bool:
    """True when it is clear which AutoCAD the script works in; False when it must stop, having said why.

    ``use_autocad`` calls the autocad_use_autocad tool, in this process or in the
    server under test, and gives its answer as text.
    """
    answer = await use_autocad(pid)
    if answer.startswith("Error"):
        print(answer if pid is None else f"Cannot work in process {pid}: {answer}")
        return False
    found = json.loads(answer).get("connected") or []
    if pid is None and len(found) > 1:
        print(f"{len(found)} AutoCADs are connected to Heron, and this script will not pick one:")
        print("\n".join(_autocad_line(acad) for acad in found))
        print(WHICH_AUTOCAD)
        return False
    return True


async def autocad_settled_here(pid: int | None) -> bool:
    """``autocad_settled`` for a script that runs Heron's tools in its own process."""
    return await autocad_settled(pid, lambda wanted: document.autocad_use_autocad(pid=wanted))


async def no_autocad_picked() -> None:
    """As a new chat: no AutoCAD picked for it yet."""
    from autocad_mcp.core import gate, sessions

    sessions.forget()
    gate.reset()


class SecondChat:
    """Another Python process with Heron's tools in it: to the plug-in it is another chat (tools/live_second_chat.py).

    Started and ended by the row that needs it; it works only in the runner's own drawing and never outlives the run.
    """

    LONGEST = 25.0  # seconds one answer may take

    def __init__(self) -> None:
        import subprocess
        import uuid

        env = {**os.environ, "HERON_CONVERSATION_ID": uuid.uuid4().hex, "PYTHONIOENCODING": "utf-8"}
        self.process = subprocess.Popen(
            [sys.executable, str(ROOT / "tools" / "live_second_chat.py")], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL, text=True, encoding="utf-8", env=env, cwd=str(ROOT),
        )  # fmt: skip

    def ask(self, tool: str, arguments: dict[str, Any], drawing: str) -> str:
        assert self.process.stdin and self.process.stdout
        self.process.stdin.write(json.dumps({"tool": tool, "arguments": arguments, "drawing": drawing}) + "\n")
        self.process.stdin.flush()
        line = self.process.stdout.readline()
        if not line:
            raise Refused("the second chat ended before it answered")
        return str(json.loads(line)["answer"])

    def end(self) -> None:
        self.process.kill()
        self.process.wait(timeout=10)


_second: SecondChat | None = None


async def second_chat(ctx: Context, tool: str, arguments: dict[str, Any] | None = None, drawing: str | None = None) -> str:
    """One call from the second chat, started by the first of them. The answer's text.

    ``drawing`` is the runner's own drawing that chat works in, by its whole path; left out, the one
    in front here. It is needed when that chat works in another AutoCAD than the runner.
    """
    import asyncio

    global _second
    if drawing is None:
        drawing = await _by_hand(ctx, "read its own drawing's name", lambda doc: str(doc.FullName or "") or str(doc.Name))
    if _second is None:
        _second = await asyncio.to_thread(SecondChat)
    try:
        return await asyncio.wait_for(asyncio.to_thread(_second.ask, tool, arguments or {}, drawing), SecondChat.LONGEST)
    except asyncio.TimeoutError as exc:
        await end_second_chat()
        raise Refused(f"the second chat did not answer {tool} in {SecondChat.LONGEST:.0f} s, and was ended") from exc


def second_chat_runs() -> bool:
    return _second is not None


async def end_second_chat() -> None:
    """End the second chat's process, as Task Manager would. Nothing when there is none."""
    import asyncio

    global _second
    chat, _second = _second, None
    if chat is not None:
        await asyncio.to_thread(chat.end)


# ---------------------------------------------------------------------------
# What a picture of autocad_preview shows, without an eye
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class Ink:
    """What is not background in a picture: the box round it in pixels, and the thickest column and row of it."""

    width: int
    height: int
    left: int
    right: int
    top: int
    bottom: int
    column: int  # most pixels drawn in one column
    row: int  # and in one row

    @property
    def shape(self) -> float:
        return (self.right - self.left + 1) / (self.bottom - self.top + 1)

    @property
    def fills(self) -> float:
        """How much of the picture's width the drawing takes."""
        return (self.right - self.left + 1) / self.width

    @property
    def thick(self) -> float:
        """Thickest the drawing is both ways, as a part of the picture's shorter side: a line is thin one way, an arrowhead is not."""
        return min(self.column, self.row) / min(self.width, self.height)


def _png_rows(png: bytes) -> tuple[int, int, list[bytes]]:
    """(width, bytes a pixel, the rows of pixels) of a PNG as AutoCAD's plotter writes it: 8 bits, not interlaced."""
    import zlib

    if png[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError("not a PNG")
    at, packed, head = 8, [], b""
    while at + 8 <= len(png):
        size, kind = int.from_bytes(png[at:at + 4], "big"), png[at + 4:at + 8]
        if kind == b"IHDR":
            head = png[at + 8:at + 8 + size]
        elif kind == b"IDAT":
            packed.append(png[at + 8:at + 8 + size])
        at += size + 12
    width, height = int.from_bytes(head[:4], "big"), int.from_bytes(head[4:8], "big")
    if head[8] != 8 or head[12]:
        raise ValueError("a PNG of another kind")
    step = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}[head[9]]
    raw, line = zlib.decompress(b"".join(packed)), width * step
    rows, before = [], bytes(line)
    for y in range(height):
        start = y * (line + 1)
        how, now = raw[start], bytearray(raw[start + 1:start + 1 + line])
        if how == 1:
            for i in range(step, line):
                now[i] = (now[i] + now[i - step]) & 255
        elif how == 2:
            now = bytearray((a + b) & 255 for a, b in zip(now, before, strict=True))
        elif how == 3:
            for i in range(line):
                now[i] = (now[i] + (((now[i - step] if i >= step else 0) + before[i]) >> 1)) & 255
        elif how == 4:
            for i in range(line):
                a, b, c = (now[i - step], before[i], before[i - step]) if i >= step else (0, before[i], 0)
                pa, pb, pc = abs(b - c), abs(a - c), abs(a + b - 2 * c)
                now[i] = (now[i] + (a if pa <= pb and pa <= pc else b if pb <= pc else c)) & 255
        before = bytes(now)
        rows.append(before)
    return width, step, rows


def ink(picture: Any) -> Ink | None:
    """What is drawn in one picture (an Image, or its PNG bytes); None when it is one colour. The first pixel is background."""
    width, step, rows = _png_rows(picture if isinstance(picture, bytes) else picture.data)
    paper = rows[0][:step]
    empty, columns, most, ys = paper * width, [0] * width, 0, []
    for y, row in enumerate(rows):
        if row == empty:
            continue
        drawn = [x for x in range(width) if row[x * step:(x + 1) * step] != paper]
        ys.append(y)
        most = max(most, len(drawn))
        for x in drawn:
            columns[x] += 1
    if not ys:
        return None
    xs = [x for x, n in enumerate(columns) if n]
    return Ink(width, len(rows), xs[0], xs[-1], ys[0], ys[-1], max(columns), most)


# ---------------------------------------------------------------------------
# For the groups G, H and K: a block's inserts, an arc corner, a named view
# ---------------------------------------------------------------------------


async def block_inserts(ctx: Context, name: str) -> list[list[float]]:
    """Where each block reference inside a block definition sits: [x, y, rotation in radians]."""

    def read(doc: Any) -> list[list[float]]:
        block, found = doc.Blocks.Item(name), []
        for i in range(int(block.Count)):
            part = block.Item(i)
            if str(part.ObjectName) == "AcDbBlockReference":
                at = part.InsertionPoint
                found.append([float(at[0]), float(at[1]), float(part.Rotation)])
        return found

    return await _by_hand(ctx, "read a block's inserts", read)


async def by_hand_bulge(ctx: Context, handle: str, vertex: int, bulge: float) -> None:
    """Turn one segment of a polyline into an arc, as PEDIT does."""

    def bend(doc: Any) -> None:
        doc.HandleToObject(handle).SetBulge(vertex, bulge)

    await _by_hand(ctx, "make a polyline segment an arc", bend)


async def by_hand_restore_view(ctx: Context, name: str) -> None:
    """Bring a saved view back as VIEW, Restore does, with no command typed.

    Typed -VIEW waited here for a key (2026-12-27: a view's name may hold spaces, so a
    space does not end it), and nobody is there to press one at night.
    """

    def restore(doc: Any) -> None:
        port = doc.ActiveViewport
        port.SetView(doc.Views.Item(name))
        doc.ActiveViewport = port

    await _by_hand(ctx, "restore a saved view", restore)
