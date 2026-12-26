"""The server as it is in a release: one autocad-mcp.exe, not a Python with the package (#373, #375, D-181).

The exe's own start file (LAUNCHER in tools/make_release.py) is run here with this checkout's
code, so its command line is the installed one. No AutoCAD: every request given is one Heron
cannot read, which it says before it looks for AutoCAD.
"""

from __future__ import annotations

import importlib.util
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from autocad_mcp import server
from autocad_mcp.acad import layer_standard
from autocad_mcp.core import shipped

ROOT = Path(__file__).resolve().parents[1]
TOOLS = ROOT / "tools"
PACKAGE = ROOT / "src" / "autocad_mcp"


@pytest.fixture(scope="module")
def make_release():
    spec = importlib.util.spec_from_file_location("make_release_s18", TOOLS / "make_release.py")
    module = importlib.util.module_from_spec(spec)
    sys.path.insert(0, str(TOOLS))
    try:
        spec.loader.exec_module(module)
    finally:
        sys.path.remove(str(TOOLS))
    return module


def run(command: list[str], tmp_path: Path) -> subprocess.CompletedProcess:
    env = {**os.environ, "PYTHONPATH": str(ROOT / "src"), "LOCALAPPDATA": str(tmp_path), "APPDATA": str(tmp_path)}
    # What tests/conftest.py does in this process: off Windows the stand-ins for pywin32 are needed.
    if sys.platform != "win32":
        env["PYTHONPATH"] += os.pathsep + str(ROOT / "tests" / "winstubs")
    return subprocess.run([sys.executable, *command], env=env, cwd=tmp_path, capture_output=True, text=True, timeout=120)


@pytest.fixture
def request_file(tmp_path):
    path = tmp_path / "run.json"
    path.write_text("not json", encoding="utf-8")
    return path


@pytest.mark.skipif(sys.platform != "win32", reason="the exe is a Windows program")
@pytest.mark.parametrize("words", [["-m", "autocad_mcp"], []], ids=["plug-in 1.10 and before", "this plug-in"])
def test_the_exe_takes_the_palettes_run_from_an_old_and_a_new_plug_in(make_release, tmp_path, request_file, words):
    launcher = tmp_path / "launch.py"
    launcher.write_text(make_release.LAUNCHER, encoding="utf-8")
    done = run([str(launcher), *words, "--run-saved", str(request_file), "--acad-pid", "4242"], tmp_path)
    answer = json.loads(done.stdout.strip().splitlines()[-1]) if done.stdout.strip() else done.stderr
    assert isinstance(answer, dict), answer
    assert "could not read the palette's request" in answer["message"]
    assert done.returncode == 1, "a run that did not work says so in its exit code too"


@pytest.mark.skipif(sys.platform != "win32", reason="the palette is on Windows")
def test_the_source_checkouts_python_still_runs_it(tmp_path, request_file):
    done = run(["-m", "autocad_mcp", "--run-saved", str(request_file), "--acad-pid", "4242"], tmp_path)
    assert "could not read the palette's request" in json.loads(done.stdout.strip().splitlines()[-1])["message"], done.stderr


def test_only_the_palettes_own_two_words_are_taken_off():
    assert server.command_line(["-m", "autocad_mcp", "--read-only"]) == ["--read-only"]
    assert server.command_line(["--read-only"]) == ["--read-only"]
    assert server.command_line([]) == []
    for other in (["-m", "http"], ["--read-only", "-m", "autocad_mcp"], ["-m"]):
        assert server.command_line(other) == other
        with pytest.raises(SystemExit):
            server.build_parser().parse_args(server.command_line(other))


# --- the files the server reads that are not Python ------------------------------


def test_every_file_in_the_package_that_is_not_python_is_on_the_list():
    # A new data file that is not listed would be missing from the exe without a word.
    found = {
        path.relative_to(PACKAGE).as_posix()
        for path in PACKAGE.rglob("*")
        if path.is_file() and path.suffix not in (".py", ".pyc") and path.name != "README.md"
    }
    assert found == set(shipped.DATA_FILES)
    assert shipped.missing() == []


def test_the_example_layer_standard_is_one_of_them():
    assert layer_standard.EXAMPLE_FILE.relative_to(PACKAGE).as_posix() in shipped.DATA_FILES


def test_a_missing_file_is_named(tmp_path):
    assert shipped.missing(tmp_path) == list(shipped.DATA_FILES)


def test_the_release_packs_each_file_where_the_server_looks_for_it(make_release):
    packed = make_release.data_arguments()
    for name in shipped.DATA_FILES:
        at = packed.index(f"{PACKAGE / name}{os.pathsep}{('autocad_mcp/' + name).rpartition('/')[0]}")
        assert packed[at - 1] == "--add-data"


def test_the_server_says_whether_its_files_are_there(monkeypatch, capsys):
    monkeypatch.setattr(sys, "argv", ["autocad-mcp", "--check-files"])
    assert server.main() == 0
    assert capsys.readouterr().out.strip() == "files: OK"
    monkeypatch.setattr(shipped, "missing", lambda: ["data/x.csv"])
    assert server.main() == 1
    assert "data/x.csv" in capsys.readouterr().out


def test_an_exe_without_its_files_stops_the_release(make_release, monkeypatch):
    def answer(code, out):
        return lambda *a, **k: subprocess.CompletedProcess(a[0], code, out, "")

    monkeypatch.setattr(make_release.subprocess, "run", answer(0, "files: OK\n"))
    make_release.check_server_exe(Path("autocad-mcp.exe"))
    monkeypatch.setattr(make_release.subprocess, "run", answer(1, "missing: data/x.csv\n"))
    with pytest.raises(SystemExit, match="data/x.csv"):
        make_release.check_server_exe(Path("autocad-mcp.exe"))


def test_the_release_asks_the_new_exe_before_it_is_packed_and_the_setup_check_asks_the_installed_one():
    text = (TOOLS / "make_release.py").read_text(encoding="utf-8")
    main = text[text.index("def main()"):]
    assert main.index("build_server_exe(") < main.index("check_server_exe(exe)") < main.index("make_archive")
    check = (TOOLS / "installer" / "Check-Setup.ps1").read_text(encoding="ascii")
    assert "$server --check-files" in check and "--run-saved" in check
