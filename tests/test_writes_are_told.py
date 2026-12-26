"""A tool that writes a file, a style or a new drawing tells the gate so (#417, D-184).

The gate compares ``connection.write_count()`` before and after a job. A tool
that did not count its write was logged as "stopped before anything was
written" when a file was there, and "undo that" after a save was let through.
"""

from __future__ import annotations

import ast
import asyncio
import json
import threading
from pathlib import Path

import pytest
import test_gate
import test_stopped_call
from test_gate import audit_lines

import autocad_mcp
from autocad_mcp.core import connection, gate
from autocad_mcp.core.errors import AutocadError, CalledOff
from autocad_mcp.core.risk import RISK, Risk
from autocad_mcp.tools import (
    _shared,
    activity,
    attribute_sheet,
    checklist_share,
    checklists,
    document,
    patterns,
    publish,
)

env = test_gate.env
at_gate = test_stopped_call.at_gate

# --- every tool that may write, by its code -------------------------------------

ROOT = Path(autocad_mcp.__file__).parent
MARKERS = {"mark_writing", "count_write", "undo_mark", "one_write"}
# These run other tools, each of which is in this list by itself.
RUN_OTHER_TOOLS = {"autocad_play_steps", "autocad_saved_command", "autocad_sequence"}


class Code:
    """The server's functions, with the names each module can see, so a call is followed to its definition."""

    def __init__(self) -> None:
        self.trees: dict[str, ast.Module] = {}
        for path in ROOT.rglob("*.py"):
            parts = path.relative_to(ROOT).with_suffix("").parts
            self.trees[".".join(parts[:-1] if parts[-1] == "__init__" else parts)] = ast.parse(path.read_text(encoding="utf-8"))
        self.names = {module: self._names(module) for module in self.trees}

    def _names(self, module: str) -> dict[str, tuple]:
        found: dict[str, tuple] = {}
        package = module.split(".")[:-1]
        for node in ast.walk(self.trees[module]):
            if isinstance(node, ast.ImportFrom) and node.level:
                base = package[: len(package) - (node.level - 1)] + (node.module.split(".") if node.module else [])
                for name in node.names:
                    whole = ".".join([*base, name.name])
                    found[name.asname or name.name] = ("module", whole) if whole in self.trees else ("name", ".".join(base), name.name)
        for node in self.trees[module].body:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                found[node.name] = ("def", module, node)
        return found

    def find(self, module: str, name: str) -> tuple | None:
        hit = self.names.get(module, {}).get(name)
        return self.find(hit[1], hit[2]) if hit and hit[0] == "name" else hit

    def tells(self, module: str, function: ast.AST, seen: set) -> bool:
        """Does this function, or one it uses, count a write? Its decorators and defaults are not its work."""
        if (module, function.name) in seen:
            return False
        seen.add((module, function.name))
        for node in (n for statement in function.body for n in ast.walk(statement)):
            name, where = None, module
            if isinstance(node, ast.Name):
                name = node.id
            elif isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name):
                base = self.find(module, node.value.id)
                if base and base[0] == "module":
                    name, where = node.attr, base[1]
            elif isinstance(node, ast.Call) and getattr(node.func, "id", "") == "in_plugin":
                read = [k for k in node.keywords if k.arg == "changes" and getattr(k.value, "value", None) is False]
                if not read:
                    return True
            if name in MARKERS:
                return True
            if name is None or name == "in_plugin":  # it counts by its argument, looked at above
                continue
            hit = self.find(where, name)
            if hit and hit[0] == "def" and self.tells(hit[1], hit[2], seen):
                return True
        return False


@pytest.fixture(scope="module")
def code() -> Code:
    return Code()


WRITERS = sorted(name for name, risk in RISK.items() if risk in (Risk.CHANGE, Risk.PUBLISH, Risk.ADMIN) and name not in RUN_OTHER_TOOLS)


@pytest.mark.parametrize("tool", [*WRITERS, "autocad_open_drawing", "autocad_create_drawing"])
def test_every_tool_that_may_write_tells_the_gate(code, tool):
    hit = next((names[tool] for names in code.names.values() if names.get(tool, ("",))[0] == "def"), None)
    assert hit is not None, f"{tool} was not found in the code"
    assert code.tells(hit[1], hit[2], set()), (
        f"{tool} writes and never says so: wrap the write in connection.one_write(), or use undo_mark"
    )


def test_the_sweep_sees_a_tool_that_only_reads(code):
    hit = code.find("tools.document", "autocad_list_drawings")
    assert not code.tells(hit[1], hit[2], set())


# --- the write itself ----------------------------------------------------------


def test_one_write_counts_what_was_done_and_not_what_failed():
    before = connection.write_count()
    with connection.one_write():
        assert connection.write_count() == before
    assert connection.write_count() == before + 1
    with pytest.raises(AutocadError), connection.one_write():
        raise AutocadError("AutoCAD refused it.")
    assert connection.write_count() == before + 1
    with pytest.raises(AutocadError), connection.one_write():
        raise AutocadError("Outcome unknown: no answer.")
    assert connection.write_count() == before + 2, "nobody knows how it ended, so it may be there"


def test_one_write_does_not_begin_for_a_stopped_call(monkeypatch):
    ticket = connection.Ticket()
    ticket.call_off()
    monkeypatch.setattr(connection._attempt, "ticket", ticket, raising=False)
    did = []
    with pytest.raises(CalledOff), connection.one_write():
        did.append(1)
    assert did == []


class Doc:
    """An open, saved drawing, and every write that reached it."""

    def __init__(self, folder: Path) -> None:
        self.writes: list[tuple] = []
        self.Name, self.FullName = "a.dwg", str(folder / "a.dwg")
        self.ReadOnly = False
        doc = self

        class Linetypes:
            Count = 0

            def Load(self, name, path):
                doc.writes.append(("load", name))

        class Files:
            SupportPath = "C:\\x"

            def __setattr__(self, name, value):
                doc.writes.append((name, value))
                object.__setattr__(self, name, value)

        self.Linetypes = Linetypes()
        self.ModelSpace = type("Space", (), {"Count": 0})()
        self.Application = type("App", (), {"Preferences": type("P", (), {"Files": Files()})()})()

    def Save(self):
        self.writes.append(("save",))

    def SaveAs(self, path):
        self.writes.append(("save as", path))

    def GetVariable(self, name):
        return 0


async def at_once(work):
    return work()


@pytest.fixture
def doc(monkeypatch, tmp_path):
    found = Doc(tmp_path)
    app = type("App", (), {"Documents": type("Docs", (), {"Open": lambda self, *_: found, "Add": lambda self, *_: found})()})()
    for module in (document, patterns, publish, attribute_sheet, checklist_share):
        monkeypatch.setattr(module, "run", at_once)
        monkeypatch.setattr(module, "get_doc", lambda: found)
    monkeypatch.setattr(document, "get_app", lambda **_: app)
    monkeypatch.setattr(document, "_units_of", lambda _: "millimetres")
    monkeypatch.setattr(document, "current_ucs", lambda _: None)
    monkeypatch.setattr(document, "ucs_advice", lambda _: "")
    monkeypatch.setattr(patterns, "support_folder", lambda: tmp_path / "support")
    return found


def told(tool) -> int:
    """How many writes the gate heard of from this call. The bare tool: the gate has tests of its own."""
    before = connection.write_count()
    json.loads(asyncio.run(tool))
    return connection.write_count() - before


def bare(tool, **args):
    return tool.__wrapped__(**args)


def test_a_save_is_told(doc, tmp_path):
    assert told(bare(document.autocad_save_drawing, path=None)) == 1
    assert told(bare(document.autocad_save_drawing, path=str(tmp_path / "b.dwg"))) == 1
    assert [w[0] for w in doc.writes] == ["save", "save as"]


def test_a_save_that_was_refused_is_not(doc, tmp_path):
    before = connection.write_count()
    with pytest.raises(AutocadError):
        asyncio.run(bare(document.autocad_save_drawing, path=str(tmp_path / "no folder" / "b.dwg")))
    assert connection.write_count() == before and doc.writes == []


def test_a_drawing_opened_or_made_is_told(doc, tmp_path):
    (tmp_path / "x.dwg").write_bytes(b"AC1032")
    assert told(bare(document.autocad_open_drawing, path=str(tmp_path / "x.dwg"), read_only=False)) == 1
    assert told(bare(document.autocad_create_drawing, template=None)) == 1


def test_a_linetype_file_and_its_load_are_told(doc):
    args = {"name": "CHWS", "dashes": [12.0, -3.0]}
    assert told(patterns.autocad_create_linetype.__wrapped__(**args, load=False)) == 1
    assert told(patterns.autocad_create_linetype.__wrapped__(**args, dry_run=True)) == 0
    assert told(patterns.autocad_create_linetype.__wrapped__(**args, replace=True)) == 2
    assert doc.writes == [("load", "CHWS")]


def test_a_linetype_that_would_not_load_has_still_left_its_file(doc, monkeypatch):
    def refuse(name, path):
        raise RuntimeError("bad definition")

    monkeypatch.setattr(doc.Linetypes, "Load", refuse, raising=False)
    before = connection.write_count()
    with pytest.raises(AutocadError, match="is written to"):
        asyncio.run(patterns.autocad_create_linetype.__wrapped__(name="CHWS", dashes=[12.0, -3.0]))
    assert connection.write_count() == before + 1


def test_a_hatch_pattern_and_the_support_path_are_told(doc):
    assert told(patterns.autocad_create_hatch_pattern.__wrapped__(name="INS", add_to_support_path=False)) == 1
    assert told(patterns.autocad_create_hatch_pattern.__wrapped__(name="INS2")) == 2
    assert told(patterns.autocad_create_hatch_pattern.__wrapped__(name="INS3")) == 1  # the folder is on the path now


def test_an_attribute_sheet_is_told(doc, monkeypatch):
    refs = [{"handle": "1A", "block": "CAMERA", "layout": "Model", "layer": "0", "attributes": {"TAG": "C1"}}]
    monkeypatch.setattr(attribute_sheet, "_attribute_refs", lambda *_: (refs, None))
    monkeypatch.setattr(attribute_sheet.attribute_sheet, "workbook", lambda *_: b"xlsx")
    assert told(attribute_sheet.autocad_export_attribute_sheet.__wrapped__(block_name=None, layer=None)) == 1


def test_a_checklist_report_is_told(monkeypatch, tmp_path):
    report = {"checklist": "before issue", "verdict": "PASS", "coverage": "1 of 1"}

    async def run_list(*_):
        return report, str(tmp_path / "a.dwg")

    monkeypatch.setattr(checklists, "run_list", run_list)
    monkeypatch.setattr(checklists.checklist_report, "workbook", lambda *_: b"xlsx")
    monkeypatch.setattr(checklists.checklist_report, "page", lambda *_: "<html>")
    assert told(checklists.autocad_checklist_report.__wrapped__(name="before issue", max_entities=10)) >= 1
    assert len(list(tmp_path.iterdir())) == 2


def test_a_shared_checklist_is_told_when_it_was_written(doc, tmp_path):
    target = tmp_path / "list.json"
    before = connection.write_count()
    checklist_share.write_over(target, {"a": 1}, None)
    assert connection.write_count() == before + 1
    with pytest.raises(AutocadError):
        checklist_share.write_over(target, {"a": 2}, None)  # a teammate's file came first
    assert connection.write_count() == before + 1


def test_a_shared_checklist_is_finished_before_the_gate_goes_on(at_gate, monkeypatch):
    """It was written on a thread nobody waited for: a stopped call was logged as if there were no file."""
    writing, go, wrote = threading.Event(), threading.Event(), []

    def share(*_):
        with connection.one_write():
            writing.set()
            go.wait(5)
            wrote.append(1)
        return {"written": True}

    monkeypatch.setattr(checklist_share, "share_office_list", share)
    test_stopped_call.stopped(
        checklist_share.autocad_share_checklist, writing, then=go.set, share="office_list", name="x", checks=None, changes=None, replace=False
    )
    assert wrote == [1] and audit_lines()[-1]["stopped"] == gate.STOPPED_WORKING


@pytest.fixture
def plugin(doc, monkeypatch, tmp_path):
    asked: list = []

    def runner(operation, args, timeout=None):
        asked.append(timeout)
        said = asked_for["answer"]
        if isinstance(said, Exception):
            raise said
        (tmp_path / "set.pdf").write_bytes(b"%PDF-1.7 new")
        return {"published": True, "path": args["path"], "count": 1, "sheets": ["M-101"]}

    asked_for = {"answer": None, "asked": asked}
    monkeypatch.setattr(_shared, "plugin_runner", lambda: runner)
    monkeypatch.setattr(publish, "boxes_so_far", list)
    return asked_for


def published(tmp_path) -> int:
    before = connection.write_count()
    try:
        asyncio.run(publish.autocad_publish_pdf.__wrapped__(path=str(tmp_path / "set.pdf")))
    except AutocadError:
        pass
    return connection.write_count() - before


def test_a_pdf_is_told_and_waited_for_longer(plugin, tmp_path):
    """A set of many sheets takes more than the five minutes an operation is waited for (#413)."""
    assert published(tmp_path) == 1
    assert plugin["asked"] == [publish.PUBLISH_TIMEOUT] and publish.PUBLISH_TIMEOUT >= 1800


@pytest.mark.parametrize(("said", "count"), [
    ("Outcome unknown: Heron in AutoCAD did not answer.", 1),
    ("The layout 'X' is not in this drawing. Nothing was published.", 0),
])  # fmt: skip
def test_a_pdf_that_may_be_there_is_told_and_one_refused_is_not(plugin, tmp_path, said, count):
    plugin["answer"] = AutocadError(said)
    assert published(tmp_path) == count


# --- through the gate: the log, the first line and the undo ------------------------


def test_a_stopped_save_says_that_it_was_at_work(at_gate, monkeypatch, tmp_path):
    saving, go = threading.Event(), threading.Event()
    found = Doc(tmp_path)

    def save():
        saving.set()
        go.wait(5)
        found.writes.append(("save",))

    monkeypatch.setattr(found, "Save", save)
    monkeypatch.setattr(document, "get_doc", lambda: found)
    test_stopped_call.stopped(document.autocad_save_drawing, saving, then=go.set)
    assert found.writes == [("save",)]
    assert audit_lines()[-1]["stopped"] == gate.STOPPED_WORKING


@pytest.mark.parametrize("writes", [True, False])
def test_the_plugin_hears_at_the_end_whether_the_job_wrote(env, monkeypatch, writes):
    """What it counted in the time of a job that wrote nothing is the modeller's (#416)."""
    told = []
    monkeypatch.setattr(test_gate.FakeBridge, "end", lambda self, *args: told.append(args))
    asyncio.run(test_gate.make_tool("autocad_draw_line", writes=writes)[0]())
    job, ok, outcome, _title, _ms, marked, wrote = told[0]
    assert (job, ok, outcome, marked, wrote) == ("job1", True, "done", False, writes)


def test_a_save_stopped_before_it_began_saves_nothing(at_gate, monkeypatch, tmp_path):
    looking, go = threading.Event(), threading.Event()
    found = Doc(tmp_path)

    def get_doc():
        looking.set()
        go.wait(5)
        return found

    monkeypatch.setattr(document, "get_doc", get_doc)
    test_stopped_call.stopped(document.autocad_save_drawing, looking, then=go.set)
    assert found.writes == [] and audit_lines()[-1]["stopped"] == gate.STOPPED_BEFORE


@pytest.fixture
def drew_a_line(env, doc, monkeypatch):
    """Heron drew a line, and anything typed at AutoCAD's command line is kept."""
    sent: list[str] = []
    monkeypatch.setattr(doc, "SendCommand", sent.append, raising=False)
    monkeypatch.setattr(activity, "get_doc", lambda: doc)
    monkeypatch.setattr(activity, "run", at_once)
    monkeypatch.setattr(activity.sessions, "target", lambda: None)
    monkeypatch.setattr(gate, "_last_change", None)
    monkeypatch.setattr(test_gate.FakeBridge, "since_last", lambda self, job: False, raising=False)
    env["drawing"] = doc.FullName
    gate.reset(looked_at=doc.FullName)
    line, _ = test_gate.make_tool("autocad_draw_line")
    asyncio.run(line())
    assert gate.last_change() is not None
    return sent


@pytest.mark.parametrize("job", [
    lambda: document.autocad_save_drawing(),
    lambda: patterns.autocad_create_linetype(name="CHWS", dashes=[12.0, -3.0]),
], ids=["a save", "a loaded linetype"])  # fmt: skip
def test_after_a_real_save_or_a_loaded_linetype_undo_that_is_refused(drew_a_line, job):
    """tests/test_change_counts.py showed it with a stand-in that counted its write: the real tools did not (#417)."""
    said = asyncio.run(job())
    assert said.startswith("DONE - "), said
    undone = asyncio.run(activity.autocad_undo_last())
    assert undone.startswith("REFUSED") and "a save, an export or another file job came after it" in undone
    assert drew_a_line == []


@pytest.mark.parametrize("job", [
    lambda folder: document.autocad_save_drawing(),
    lambda folder: patterns.autocad_create_linetype(name="CHWS", dashes=[12.0, -3.0]),
    lambda folder: patterns.autocad_create_hatch_pattern(name="INS"),
    lambda folder: publish.autocad_publish_pdf(path=str(folder / "set.pdf")),
], ids=["a save", "a linetype", "a hatch pattern", "a PDF"])  # fmt: skip
def test_no_file_job_is_asked_about_or_called_discarded(drew_a_line, plugin, monkeypatch, tmp_path, job):
    """The gate knows of the write now, but UNDO takes no file away: with Ask to Keep on there is still no question."""
    monkeypatch.setattr(test_gate.FakeBridge, "ask_to_keep", True)
    monkeypatch.setattr(test_gate.FakeBridge, "answer", "discard")
    test_gate.FakeBridge.calls.clear()
    said = asyncio.run(job(tmp_path))
    assert said.startswith("DONE - "), said
    assert "ask_keep" not in [asked[0] for asked in test_gate.FakeBridge.calls]
    assert drew_a_line == [] and audit_lines()[-1]["outcome"] == "done"


@pytest.mark.parametrize(("tool", "args"), [
    (patterns.autocad_create_linetype, {"name": "CHWS", "dashes": [12.0, -3.0]}),
    (patterns.autocad_create_hatch_pattern, {"name": "INS"}),
])  # fmt: skip
def test_a_dry_run_of_a_pattern_tool_leaves_no_file_and_undo_as_it_was(drew_a_line, doc, tmp_path, tool, args):
    before = connection.write_count()
    said = asyncio.run(tool(**args, dry_run=True))
    assert said.startswith("NOTHING CHANGED - a dry run: nothing was written") and "file_text" in said, said
    assert connection.write_count() == before and doc.writes == [] and not (tmp_path / "support").exists()
    assert drew_a_line == [] and gate.last_change() is not None
