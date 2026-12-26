"""The plug-in and server versions that belong together, said in one field (#306, D-175)."""

from __future__ import annotations

import importlib.util
import json
import re
from pathlib import Path

import pytest
import test_gate
from test_gate import FakeBridge, call, make_tool

from autocad_mcp import __version__
from autocad_mcp.core import diagnose, gate, releases
from autocad_mcp.core.bridge import BridgeRefused

ROOT = Path(__file__).resolve().parents[1]
env = test_gate.env
PLUGIN = re.search(r"<Version>([^<]+)<", (ROOT / "autocad" / "Directory.Build.props").read_text(encoding="utf-8")).group(1)


def test_raising_a_version_without_its_pair_fails():
    # The one place: when this fails, add the new pair as the last line of releases.py.
    assert releases.unpaired(PLUGIN, __version__) == ""


@pytest.mark.parametrize("pair", [("99.0.0", __version__), (PLUGIN, "99.0.0")])
def test_a_raised_version_is_named_with_the_file_to_edit(pair):
    said = releases.unpaired(*pair)
    assert "releases.py" in said and "99.0.0" in said and "last line" in said


@pytest.mark.parametrize(
    ("last", "file"),
    [(("1.11.0", "1.12.0"), "src/autocad_mcp/__init__.py"), (("1.10.0", "1.13.0"), "Directory.Build.props"),
     (("1.11.0", "1.9.9"), "src/autocad_mcp/__init__.py")],
    ids=["only the plug-in", "only the server", "the server down"],
)  # fmt: skip
def test_raising_only_one_of_the_two_is_refused_with_the_file_to_edit(monkeypatch, last, file):
    # A plug-in-only release would carry a changed server under its old number (#378).
    monkeypatch.setattr(releases, "RELEASES", (("1.10.0", "1.12.0"), last))
    said = releases.unpaired(*last)
    assert file in said and last[0] in said and last[1] in said and "raise its version too" in said


def test_raising_both_passes_also_from_9_to_10(monkeypatch):
    monkeypatch.setattr(releases, "RELEASES", (("1.9.9", "1.9.9"), ("1.10.0", "1.10.0")))
    assert releases.unpaired("1.10.0", "1.10.0") == ""


def test_the_release_script_stops_before_it_builds_anything(monkeypatch):
    monkeypatch.syspath_prepend(str(ROOT / "tools"))
    spec = importlib.util.spec_from_file_location("make_release_s13", ROOT / "tools" / "make_release.py")
    make_release = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(make_release)
    monkeypatch.setattr(releases, "RELEASES", (("1.0.0", "1.0.0"),))
    monkeypatch.setattr(make_release.build_plugin, "main", lambda: pytest.fail("it built a release"))
    with pytest.raises(SystemExit, match="releases.py"):
        make_release.main()


def test_the_structure_check_asks_too(monkeypatch):
    spec = importlib.util.spec_from_file_location("check_structure_s13", ROOT / "tools" / "check_structure.py")
    check = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(check)
    assert check.version_pair(ROOT) == []
    monkeypatch.setattr(releases, "RELEASES", (("1.0.0", "1.0.0"),))
    assert len(check.version_pair(ROOT)) == 1


def test_the_structure_check_reads_pyproject_as_well(tmp_path):
    spec = importlib.util.spec_from_file_location("check_structure_s18", ROOT / "tools" / "check_structure.py")
    check = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(check)
    (tmp_path / "autocad").mkdir()
    (tmp_path / "autocad" / "Directory.Build.props").write_text(f"<Version>{PLUGIN}</Version>", encoding="utf-8")
    (tmp_path / "pyproject.toml").write_text('version = "0.0.1"\n', encoding="utf-8")
    assert [p for p in check.version_pair(tmp_path) if "pyproject.toml says server 0.0.1" in p]


def test_no_pair_and_no_plugin_is_listed_twice():
    assert len({plugin for plugin, _ in releases.RELEASES}) == len(releases.RELEASES)


@pytest.mark.parametrize("pair", releases.RELEASES)
def test_every_release_belongs_together(pair):
    said = releases.pairing(*pair)
    assert said.startswith("MATCH - ") and "numbered separately" in said


def test_an_older_plugin_is_the_part_to_update():
    said = releases.pairing("1.9.2", "1.12.0")
    assert said.startswith("DIFFERENT RELEASES - ")
    assert "The plug-in is the older part" in said and "start AutoCAD again" in said and "numbered separately" in said


def test_an_older_server_is_the_part_to_update():
    said = releases.pairing("1.10.0", "1.11.0")
    assert said.startswith("DIFFERENT RELEASES - ")
    assert "The server is the older part" in said and "reopen the chat" in said


@pytest.mark.parametrize("pair", [("1.11.0", "1.12.0"), ("1.5.0", "1.12.0"), ("1.10.0", "2.0.0"), ("9.9.9-dev", "1.0.0")])
def test_a_version_it_does_not_have_is_not_known_never_a_mismatch(pair):
    said = releases.pairing(*pair)
    assert said.startswith("NOT KNOWN - ") and "older part" not in said and "numbered separately" in said


# --- in autocad_status ----------------------------------------------------------


def status_with(monkeypatch, address):
    monkeypatch.setattr(FakeBridge, "find", lambda self: address)
    return json.loads(call(make_tool("autocad_status", '{"connected": true}', writes=False)[0]))["heron"]


def test_status_says_it_in_one_field(env, monkeypatch):
    heron = status_with(monkeypatch, {"addinVersion": PLUGIN})
    assert heron["versions"].startswith("MATCH - ")
    assert (heron["plugin_version"], heron["server_version"]) == (PLUGIN, __version__)


def test_status_says_nothing_about_a_pair_when_the_plugin_gives_no_version(env, monkeypatch):
    assert "versions" not in status_with(monkeypatch, {"pipeName": "p"})


def test_diagnose_says_a_pair_from_different_releases_as_a_warning(monkeypatch, tmp_path):
    monkeypatch.setattr(diagnose, "connected_autocads", lambda folder=None: [
        {"pid": 7, "acad_version": "2027", "plugin_version": "1.9.2", "protocol_version": None}])
    monkeypatch.setattr(diagnose, "__version__", "1.12.0")
    checks = {c["check"]: c for c in diagnose.report(plugins=tmp_path)["checks"]}
    found = checks["server and plug-in from one release"]
    assert found["state"] == diagnose.WARN and "The plug-in is the older part" in found["detail"]


# --- another chat holds AutoCAD (rest of #316) -----------------------------------

IN_USE = "This AutoCAD is in use by another chat. That chat last used it 20 seconds ago. Nothing was sent to AutoCAD."


def test_status_is_connected_when_another_chat_holds_autocad(env, monkeypatch):
    def begin(self, *args):
        raise BridgeRefused(IN_USE, "InUse")

    monkeypatch.setattr(FakeBridge, "begin", begin)
    monkeypatch.setattr(FakeBridge, "find", lambda self: {"addinVersion": PLUGIN})
    gate.reset()
    tool, calls = make_tool("autocad_status", '{"active_drawing": {"name": "secret.dwg"}}', writes=False)
    answer = json.loads(call(tool))
    assert calls == [] and "active_drawing" not in answer  # nothing of the drawing is read out
    heron = answer["heron"]
    assert heron["connected"] is True and heron["in_use_by_another_chat"] is True and heron["message"] == IN_USE
    assert heron["versions"].startswith("MATCH - ")
    line = test_gate.audit_lines()[-1]
    assert (line["outcome"], line["reason"]) == ("refused", "in_use")
    assert gate._last_drawing is None  # its units were not read: a change is still refused


def test_status_is_connected_when_autocad_is_busy_with_an_earlier_job(env, monkeypatch):
    """A job whose server gave up waiting goes on in AutoCAD: "not connected" would send him to press Heron (#413)."""
    busy = "AutoCAD is still busy with 'Publish', which Heron asked for earlier. Nothing was sent to AutoCAD."

    def begin(self, *args):
        raise BridgeRefused(busy, "Busy")

    monkeypatch.setattr(FakeBridge, "begin", begin)
    monkeypatch.setattr(FakeBridge, "find", lambda self: {"addinVersion": PLUGIN})
    answer = json.loads(call(make_tool("autocad_status", '{"active_drawing": {"name": "secret.dwg"}}', writes=False)[0]))
    assert "active_drawing" not in answer
    heron = answer["heron"]
    assert heron["connected"] is True and heron["busy_with_an_earlier_job"] is True and heron["message"] == busy
    assert "in_use_by_another_chat" not in heron


@pytest.mark.parametrize("refusal", [BridgeRefused("Changes is off. Nothing was sent.", "Changes"), BridgeRefused(IN_USE)])
def test_only_the_plugins_own_word_counts_as_in_use(env, monkeypatch, refusal):
    def begin(self, *args):
        raise refusal

    monkeypatch.setattr(FakeBridge, "begin", begin)
    heron = json.loads(call(make_tool("autocad_status", "{}", writes=False)[0]))["heron"]
    assert heron["connected"] is False and "in_use_by_another_chat" not in heron


