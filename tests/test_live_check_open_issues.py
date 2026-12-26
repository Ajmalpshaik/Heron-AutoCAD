"""The live checks of the open issues judge a right answer as right and a wrong one as wrong, without AutoCAD.

For each row: a recording it passes, and at least one that it fails. The recordings
are written from the tools' own answer shapes; none of them was taken from a real AutoCAD.
"""

from __future__ import annotations

import asyncio
import types

import pytest
from live_fakes import Raw, load, play, seq

checks = load("live_check_open_issues")
runner = load("live_check")
lc = load("live_common")

BY_ROW = {check.row: check for check in checks.CHECKS}
PNG = types.SimpleNamespace(data=b"\x89PNG\r\n\x1a\n" + b"0" * 30)

HIS_WORK = ("Error: Heron's last change is not the newest one: the drawing changed after it (your own work, or another "
            "program), so undoing it could take your work with it. Nothing was changed.")
FACTS = {"Layers": 3, "CLAYER": "0", "UNDOMARKS": 0}


def ctx_with(**padlocks) -> lc.Context:
    return lc.Context(version="27.0", padlocks={"changes": True, "admin": True, "publish": True, "ask_to_keep": False,
                                                "erase_question": False, "plugin": "1.9.2", **padlocks})


def shots(**info):
    return Raw([PNG, lc.json.dumps(info)])


# --- CK ----------------------------------------------------------------------------------------

CK23 = {
    "lc.in_front": None,
    "lc.objects": 7,
    "lc.drawing_facts": FACTS,
    "autocad_draw_circle": seq({"handle": "C1"}, {"handle": "C2"}),
    "autocad_undo_last": seq({"undone": "Draw Circle", "removed": ["C1"]}, HIS_WORK, HIS_WORK),
    "lc.exists": lambda handle: handle == "C2",
    "lc.by_hand_layer": None,
    "lc.has_layer": True,
}
CK18 = {
    "lc.in_front": None,
    "lc.drawing_facts": FACTS,
    "autocad_draw_circle": seq({"handle": "C1"}, {"handle": "C2"}),
    "autocad_create_layer": {"name": "LC-CK18-HERON", "created": True},
    "autocad_undo_last": {"undone": "x"},
    "lc.exists": False,
    "lc.has_layer": False,
    "autocad_preview": shots(size="640 x 480"),
}

# row -> (the recording it passes, [(what is wrong, the answers that differ)])
ROWS = {
    "CK23": (CK23, [
        ("the first undo is refused", {"autocad_undo_last": HIS_WORK}),
        ("the circle stays", {"lc.exists": True}),
        ("something else went too", {"lc.objects": seq(7, 6)}),
        ("the layer was undone", {"lc.has_layer": False}),
        ("the circle under the layer was undone", {"lc.exists": False}),
        ("the second undo is allowed", {"autocad_undo_last": {"undone": "Draw Circle"}}),
    ]),
    "CK18": (CK18, [
        ("a refusal", {"autocad_undo_last": HIS_WORK}),
        ("the circle stays", {"lc.exists": True}),
        ("the layer stays", {"lc.has_layer": True}),
        ("refused after the preview", {"autocad_undo_last": seq({"undone": "a"}, {"undone": "b"}, HIS_WORK)}),
    ]),
}
WRONG = [(row, what, answers) for row, (_, wrong) in ROWS.items() for what, answers in wrong]


class TestEachRow:
    def test_every_row_has_a_right_and_a_wrong_recording(self):
        assert sorted(ROWS) == sorted(BY_ROW)
        assert all(wrong for _, wrong in ROWS.values())

    @pytest.mark.parametrize("row", sorted(ROWS))
    def test_a_right_answer_passes(self, monkeypatch, row):
        verdict = play(monkeypatch, BY_ROW[row], ROWS[row][0], ctx_with())
        assert verdict.passed, verdict.evidence

    @pytest.mark.parametrize(("row", "what", "answers"), WRONG, ids=[f"{r}-{w}" for r, w, _ in WRONG])
    def test_a_wrong_answer_fails(self, monkeypatch, row, what, answers):
        verdict = play(monkeypatch, BY_ROW[row], {**ROWS[row][0], **answers}, ctx_with())
        assert not verdict.passed and not verdict.refused, f"{what}: {verdict.evidence}"


class TestUndoRows:
    @pytest.mark.parametrize(("asks", "now", "other"), [(False, "off", "on"), (True, "on", "off")])
    def test_the_evidence_says_the_plugin_and_which_half_was_measured(self, monkeypatch, asks, now, other):
        said = play(monkeypatch, BY_ROW["CK23"], CK23, ctx_with(ask_to_keep=asks)).evidence
        assert f"plug-in 1.9.2, Ask to Keep {now}" in said and f"Not read: the same with Ask to Keep {other}" in said

    def test_another_reason_for_the_refusal_proves_nothing(self, monkeypatch):
        busy = "Error: AutoCAD is busy. Nothing was changed."
        verdict = play(monkeypatch, BY_ROW["CK23"], {**CK23, "autocad_undo_last": seq({"undone": "x"}, busy)}, ctx_with())
        assert verdict.refused and "another reason" in verdict.evidence

    def test_a_refusal_names_what_reads_differently(self, monkeypatch):
        after = {**FACTS, "CLAYER": "M-DUCT"}
        verdict = play(monkeypatch, BY_ROW["CK18"], {**CK18, "autocad_undo_last": HIS_WORK, "lc.drawing_facts": seq(FACTS, after)},
                       ctx_with())
        assert "CLAYER 0 to M-DUCT" in verdict.evidence

    def test_discard_is_not_a_failure(self, monkeypatch):
        verdict = play(monkeypatch, BY_ROW["CK18"], {**CK18, "autocad_draw_circle": "Error: Discarded: nothing was kept."}, ctx_with())
        assert verdict.refused and "press Keep" in verdict.evidence


class TestWhichPlugin:
    """1.10.0 and a build from main carry one number: the ping's hold tells them apart."""

    def _kind(self, monkeypatch, version, ping=None):
        from autocad_mcp.core import bridge, diagnose, sessions

        def call(self, op, **kwargs):
            if isinstance(ping, Exception):
                raise ping
            return ping

        monkeypatch.setattr(diagnose, "report", lambda: {"autocads_connected": [{"pid": 11}]})
        monkeypatch.setattr(sessions, "chosen", lambda: None)
        monkeypatch.setattr(bridge.Bridge, "call", call)
        return asyncio.run(lc.plugin_kind({"plugin_version": version}))

    def test_an_older_number_is_the_older_one(self, monkeypatch):
        kind = self._kind(monkeypatch, "1.9.2", RuntimeError("not asked"))
        assert kind == {"plugin": "1.9.2", "new_plugin": False, "old_plugin": True}

    def test_before_1_8_0_is_neither(self, monkeypatch):
        kind = self._kind(monkeypatch, "1.7.0")
        assert kind["new_plugin"] is False and kind["old_plugin"] is False

    @pytest.mark.parametrize(("ping", "new", "old"), [({"hold": {}}, True, False), ({"ok": True}, False, True),
                                                      (RuntimeError("busy"), None, False)])
    def test_1_10_0_is_told_by_its_ping(self, monkeypatch, ping, new, old):
        kind = self._kind(monkeypatch, "1.10.0", ping)
        assert (kind["new_plugin"], kind["old_plugin"]) == (new, old)

    def test_no_version_is_not_known(self, monkeypatch):
        assert self._kind(monkeypatch, None) == {"plugin": "", "new_plugin": None, "old_plugin": False}

    def test_a_row_for_the_newer_plugin_is_not_run_with_the_older_one(self):
        needs = frozenset({"new_plugin", "publish"})
        assert lc.unmet(needs, {"new_plugin": False, "publish": True}) == "not run: needs the newer plug-in"
        assert "Publish on" in lc.unmet(needs, {"new_plugin": None, "publish": False})
        assert lc.unmet(needs, {"new_plugin": True, "publish": True}) is None

    def test_a_tool_that_says_the_plugin_is_too_old_is_not_a_failure(self):
        for words in ("Changing a viewport needs a newer Heron plug-in than the one", "the plug-in does not have the operation 'x'"):
            with pytest.raises(lc.Refused, match="not run: needs the newer plug-in"):
                checks.read(f"Error: {words}")
        with pytest.raises(lc.Failed):
            checks.read("Error: Nothing was published: the file is open.")


class TestAskToKeepOn:
    """CK18 and CK23 have a half with Ask to Keep on: the runner goes on for those alone, and writes nothing."""

    def _ready(self, monkeypatch, wanted):
        from autocad_mcp.tools import document

        async def status(**kwargs):
            return '{"version": "27.0", "heron": {"connected": true, "plugin_version": "1.9.2"}}'

        async def padlocks():
            return {"changes": True, "publish": False, "admin": False, "ask_to_keep": True}

        monkeypatch.setattr(document, "autocad_status", status)
        monkeypatch.setattr(lc, "read_padlocks", padlocks)
        ctx = lc.Context()
        return asyncio.run(runner.ready(ctx, wanted)), ctx

    def test_the_two_rows_run(self, monkeypatch, capsys):
        code, ctx = self._ready(monkeypatch, [BY_ROW["CK23"], BY_ROW["CK18"]])
        assert code is None and ctx.padlocks["old_plugin"] is True
        assert "Press Keep" in capsys.readouterr().out

    def test_with_any_other_row_it_stops(self, monkeypatch, capsys):
        other = next(check for check in runner.CHECKS if not check.keeps)
        assert self._ready(monkeypatch, [BY_ROW["CK23"], other])[0] == 2
        assert self._ready(monkeypatch, [])[0] == 2

    def test_only_the_undo_rows_say_they_do(self):
        assert {check.row for check in runner.CHECKS if check.keeps} == {"CK18", "CK23"}


class _Doc:
    def __init__(self, name, path=""):
        self.Name, self.FullName, self.closed, self.active = name, path, False, False

    def Close(self, save):
        assert save is False
        self.closed = True

    def Activate(self):
        self.active = True


class _App:
    def __init__(self, *docs):
        self.docs = list(docs)
        self.Documents = types.SimpleNamespace(Item=lambda i: [d for d in self.docs if not d.closed][i])

    def __getattribute__(self, name):
        if name == "Documents":
            documents = object.__getattribute__(self, "Documents")
            documents.Count = len([d for d in self.docs if not d.closed])
            return documents
        return object.__getattribute__(self, name)


class TestTheModellersDrawingsAreSafe:
    """A drawing is the runner's by its name and its place, never by its name alone."""

    def _ctx(self, tmp_path):
        ctx = lc.Context(scratch="Drawing2.dwg", folder=tmp_path / "ours", extra=["lc-bq4.dwg"])
        ctx.folder.mkdir()
        return ctx

    def test_what_is_ours(self, tmp_path):
        ctx = self._ctx(tmp_path)
        ours = [_Doc("Drawing2.dwg"), _Doc("Drawing2.dwg", "Drawing2.dwg"), _Doc("lc-bq4.dwg", str(ctx.folder / "bq4" / "lc-bq4.dwg"))]
        his = [_Doc("Drawing1.dwg"), _Doc("Drawing2.dwg", str(tmp_path / "Job" / "Drawing2.dwg")),
               _Doc("lc-bq4.dwg", str(tmp_path / "lc-bq4.dwg"))]
        assert all(lc.is_ours(ctx, doc) for doc in ours)
        assert not any(lc.is_ours(ctx, doc) for doc in his)

    def test_a_drawing_of_the_same_name_is_not_closed(self, tmp_path, monkeypatch):
        ctx = self._ctx(tmp_path)
        his, ours = _Doc("Drawing2.dwg", str(tmp_path / "Job" / "Drawing2.dwg")), _Doc("Drawing2.dwg")
        app = _App(his, ours)

        async def run(work):
            return work()

        monkeypatch.setattr(runner, "get_app", lambda: app)
        monkeypatch.setattr(runner, "run", run)
        asyncio.run(runner.close_scratch(ctx, "Drawing2.dwg"))
        assert ours.closed and not his.closed and his.active

    def test_nothing_is_done_by_hand_in_another_drawing(self, tmp_path, monkeypatch):
        from autocad_mcp.core import connection

        async def run(work):
            return work()

        monkeypatch.setattr(connection, "run", run)
        monkeypatch.setattr(connection, "get_doc", lambda: _Doc("Drawing2.dwg", str(tmp_path / "Job" / "Drawing2.dwg")))
        ctx = self._ctx(tmp_path)
        for job in (lc.in_front(ctx), lc.by_hand_layer(ctx, "X"), lc.objects(ctx)):
            with pytest.raises(lc.Refused, match="another drawing") as said:
                asyncio.run(job)
            assert "Job" not in str(said.value), "the modeller's own names stay out of the evidence"

    def test_a_tool_is_not_called_in_another_drawing(self, monkeypatch):
        def another(**kwargs):
            raise lc.Refused("another drawing came to the front")

        verdict = play(monkeypatch, BY_ROW["CK18"], {**CK18, "lc.in_front": another}, ctx_with())
        assert verdict.refused and verdict.called("autocad_draw_circle") == []
