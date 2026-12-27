"""The zip's Install.ps1 puts Heron's files in, back and away (#374, #376, D-181).

Each test makes up a Windows profile and an unzipped release under tmp_path and runs the real
Install.ps1 in Windows PowerShell 5.1, as Install.bat does. Nothing of this PC is touched. The
"newest release" list comes from a small web server on this PC: no network.
"""

from __future__ import annotations

import http.server
import json
import shutil
import subprocess
import threading
from pathlib import Path

import pytest
from test_install_connect import (  # noqa: F401
    CSC,
    INSTALL_PS1,
    POWERSHELL,
    Profile,
    no_autocad,
    pytestmark,
)

SLEEPER = "static class S { static void Main() { System.Threading.Thread.Sleep(120000); } }"
MARK = "[ZoneTransfer]\r\nZoneId=3\r\n"


@pytest.fixture(scope="module")
def sleeper(tmp_path_factory) -> Path:
    """A program that only waits, to stand in for Heron's running server."""
    if not CSC.is_file():
        pytest.skip("no .NET Framework C# compiler here to build the stand-in server")
    folder = tmp_path_factory.mktemp("sleeper")
    (folder / "s.cs").write_text(SLEEPER, encoding="ascii")
    built = subprocess.run([str(CSC), "/nologo", "/target:exe", f"/out:{folder / 's.exe'}", str(folder / "s.cs")],
                           capture_output=True, text=True, timeout=120)  # fmt: skip
    assert built.returncode == 0, built.stdout + built.stderr
    return folder / "s.exe"


class Pc(Profile):
    """A made-up profile with a release unzipped beside it, and the modeller's own files in Heron's folder."""

    def __init__(self, root: Path):
        super().__init__(root)
        self.server.unlink()
        self.target = self.roaming / "Autodesk" / "ApplicationPlugins" / "HeronAutoCAD.bundle"
        self.own = self.server.parent / "commands" / "mine.json"
        self.own.parent.mkdir()
        self.own.write_text("{}", encoding="ascii")

    def bundle(self, folder: Path, version: str, *more: str) -> None:
        for name in ("R24/Heron.AutoCAD.Addin.dll", *more):
            file = folder / "Contents" / name
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_text(f"{name} {version}", encoding="ascii")
        (folder / "PackageContents.xml").write_text(f'<A AppVersion="{version}" />', encoding="ascii")

    def release(self, version: str, *more: str) -> Path:
        folder = self.root / f"release {version}"
        self.bundle(folder / "HeronAutoCAD.bundle", version, *more)
        (folder / "autocad-mcp.exe").write_text(f"server {version}", encoding="ascii")
        shutil.copy(INSTALL_PS1, folder / "Install.ps1")
        shutil.copy(INSTALL_PS1.parent / "CheckForUpdate.bat", folder / "CheckForUpdate.bat")
        return folder

    def installed(self) -> dict[str, str]:
        """Every file under the two folders Heron installs in, but for Claude's, and what it holds."""
        found = {}
        for at in (self.target.parent, self.server.parent):
            for path in at.rglob("*") if at.exists() else ():
                if path.is_file():
                    found[path.relative_to(self.root).as_posix()] = path.read_text(encoding="ascii", errors="replace")
        return found

    def version(self) -> str:
        """The version that is whole: the bundle, its DLL and the server all say it."""
        said = {
            (self.target / "PackageContents.xml").read_text(encoding="ascii").split('"')[1],
            (self.target / "Contents" / "R24" / "Heron.AutoCAD.Addin.dll").read_text(encoding="ascii").split()[-1],
            self.server.read_text(encoding="ascii").split()[-1],
        }
        assert len(said) == 1, f"mixed versions: {said}"
        return said.pop()

    def start(self, script: Path, *switches: str, answer: str = "") -> subprocess.CompletedProcess:
        import os

        env = {k: v for k, v in os.environ.items() if k.upper() not in ("PSMODULEPATH", "CLAUDE_CONFIG_DIR")}
        env.update(APPDATA=str(self.roaming), LOCALAPPDATA=str(self.local), USERPROFILE=str(self.home), HOME=str(self.home),
                   PATH=os.pathsep.join([str(self.bin), str(POWERSHELL.parents[2]), str(POWERSHELL.parent)]))  # fmt: skip
        return subprocess.run([str(POWERSHELL), "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(script), *switches],
                              env=env, input=answer, capture_output=True, text=True, timeout=180, cwd=str(self.root))  # fmt: skip

    def install(self, version: str, *more: str) -> subprocess.CompletedProcess:
        return self.start(self.release(version, *more) / "Install.ps1")


@pytest.fixture
def pc(tmp_path, no_autocad) -> Pc:  # noqa: F811
    return Pc(tmp_path)


def held(path: Path):
    """A file open the way another program holds it: it cannot be deleted, moved or renamed."""
    return open(path, "rb")


def no_leftovers(pc: Pc) -> None:
    assert not [name for name in pc.installed() if ".heron-" in name]


# --- as before -------------------------------------------------------------------


def test_a_first_install_an_update_a_rollback_and_a_removal(pc):
    done = pc.install("1.0.0")
    assert done.returncode == 0, done.stdout + done.stderr
    assert pc.version() == "1.0.0" and "Done." in done.stdout

    done = pc.install("1.1.0")
    assert done.returncode == 0, done.stdout + done.stderr
    assert pc.version() == "1.1.0" and "Updating Heron from 1.0.0 to 1.1.0" in done.stdout
    no_leftovers(pc)

    script = pc.root / "release 1.1.0" / "Install.ps1"
    assert "Nothing was changed" in pc.start(script, "-Rollback").stdout
    assert pc.version() == "1.1.0", "just Enter keeps it"
    done = pc.start(script, "-Rollback", answer="y\n")
    assert done.returncode == 0 and "Back on 1.0.0" in done.stdout, done.stdout + done.stderr
    assert pc.version() == "1.0.0"
    no_leftovers(pc)

    assert "Nothing was removed" in pc.start(script, "-Uninstall").stdout
    assert pc.version() == "1.0.0"
    done = pc.start(script, "-Uninstall", answer="y\n")
    assert done.returncode == 0 and "removed" in done.stdout, done.stdout + done.stderr
    assert pc.installed() == {"Local/Heron/autocad/commands/mine.json": "{}"}, "the modeller's own files, and only those"


# --- 4: the mark Windows puts on downloaded files ---------------------------------


def test_what_it_installs_is_not_marked_as_from_the_internet(pc):
    # AutoCAD 2020-2024 (.NET Framework) may refuse a DLL with that mark. Only Heron's copies lose it.
    release = pc.release("1.0.0", "R26/System.Text.Json.dll")
    files = [release / "autocad-mcp.exe", *(p for p in (release / "HeronAutoCAD.bundle").rglob("*") if p.is_file())]
    others = pc.target.parent / "Other.bundle" / "Other.dll"
    others.parent.mkdir(parents=True)
    others.write_text("x", encoding="ascii")
    for file in (*files, others, pc.own):
        Path(f"{file}:Zone.Identifier").write_text(MARK, encoding="ascii")

    done = pc.start(release / "Install.ps1")

    assert done.returncode == 0, done.stdout + done.stderr
    placed = [pc.server, *(p for p in pc.target.rglob("*") if p.is_file())]
    assert len(placed) == len(files)
    assert [str(p) for p in placed if Path(f"{p}:Zone.Identifier").exists()] == []
    for file in (*files, others, pc.own):
        assert Path(f"{file}:Zone.Identifier").exists(), f"not Heron's to change: {file}"


# --- 5: look first, and all or nothing ---------------------------------------------


@pytest.mark.parametrize("switches", [(), ("-Rollback",), ("-Uninstall",)], ids=["install", "rollback", "uninstall"])
def test_a_running_heron_server_is_seen_before_anything_is_changed(pc, sleeper, switches):
    pc.install("1.0.0")
    pc.install("1.1.0")
    shutil.copy(sleeper, pc.server)
    before = pc.installed()
    release = pc.release("1.2.0")
    running = subprocess.Popen([str(pc.server)])
    try:
        done = pc.start(release / "Install.ps1", *switches, answer="y\n")
        assert running.poll() is None, "Heron never stops a program for the modeller"
    finally:
        running.kill()
        running.wait()
    assert done.returncode == 1, done.stdout + done.stderr
    assert "Claude is using Heron's server" in done.stdout and "Quit Claude Desktop" in done.stdout
    assert "close Claude Code" in done.stdout and "Nothing was " in done.stdout
    assert "Windows said" not in done.stdout
    assert pc.installed() == before


def test_heron_running_from_another_folder_does_not_stop_it(pc, sleeper):
    other = pc.root / "dev" / "autocad-mcp.exe"
    other.parent.mkdir()
    shutil.copy(sleeper, other)
    running = subprocess.Popen([str(other)])
    try:
        assert pc.install("1.0.0").returncode == 0
    finally:
        running.kill()
        running.wait()
    assert pc.version() == "1.0.0"


def test_an_install_that_fails_puts_everything_back(pc):
    pc.install("1.0.0")
    pc.install("1.1.0")
    before = pc.installed()
    release = pc.release("1.2.0", "R26/locked.dll")

    with held_alone(release / "HeronAutoCAD.bundle" / "Contents" / "R26" / "locked.dll"):  # half the copy is done by then
        done = pc.start(release / "Install.ps1")

    assert done.returncode == 1, done.stdout
    assert "Everything was put back" in done.stdout and "1.1.0" in done.stdout
    assert pc.installed() == before, "the plug-in, the server and the version kept for Rollback.bat"


def test_a_plug_in_file_in_use_changes_nothing(pc):
    pc.install("1.0.0")
    before = pc.installed()
    release = pc.release("1.1.0")
    with held(pc.target / "Contents" / "R24" / "Heron.AutoCAD.Addin.dll"):
        done = pc.start(release / "Install.ps1")
        assert done.returncode == 1 and "Everything was put back" in done.stdout, done.stdout
        removed = pc.start(release / "Install.ps1", "-Uninstall", answer="y\n")
        assert removed.returncode == 1 and "Everything was put back" in removed.stdout, removed.stdout
    assert pc.installed() == before


def test_a_failure_between_the_plug_in_and_the_server_puts_the_plug_in_back(pc):
    pc.install("1.0.0")
    before = pc.installed()
    release = pc.release("1.1.0")
    with held(pc.server):  # the plug-in is already changed when the server cannot be
        done = pc.start(release / "Install.ps1")
    assert done.returncode == 1 and "Everything was put back as it was: Heron 1.0.0" in done.stdout, done.stdout
    assert pc.installed() == before


def test_a_first_install_that_fails_leaves_nothing(pc):
    before = pc.installed()
    release = pc.release("1.0.0")
    with held_alone(release / "autocad-mcp.exe"):
        done = pc.start(release / "Install.ps1")
    assert done.returncode == 1, done.stdout
    assert "Heron is not installed" in done.stdout and "Everything was put back" not in done.stdout
    assert pc.installed() == before


def test_a_rollback_that_fails_keeps_the_newer_version(pc):
    pc.install("1.0.0")
    pc.install("1.1.0")
    before = pc.installed()
    with held_alone(pc.server.parent / "previous" / "autocad-mcp.exe"):
        done = pc.start(pc.root / "release 1.1.0" / "Install.ps1", "-Rollback", answer="y\n")
    assert done.returncode == 1 and "Everything was put back" in done.stdout, done.stdout
    assert pc.installed() == before


def test_an_install_cut_off_half_way_is_repaired_by_the_next(pc):
    # The power went while the new files were being copied: the old ones stand aside.
    pc.install("1.0.0")
    pc.target.rename(f"{pc.target}.heron-old")
    pc.server.rename(f"{pc.server}.heron-old")
    done = pc.install("1.1.0")
    assert done.returncode == 0 and "Updating Heron from 1.0.0 to 1.1.0" in done.stdout, done.stdout + done.stderr
    assert pc.version() == "1.1.0"
    assert (pc.server.parent / "previous" / "autocad-mcp.exe").read_text(encoding="ascii") == "server 1.0.0"
    no_leftovers(pc)


def test_a_zip_over_a_setup_install_renews_the_scripts_the_setup_keeps(pc):
    # The setup's Start menu entry and uninstaller run these from the server's folder.
    scripts = ("Install.ps1", "CheckForUpdate.bat")
    folder = pc.server.parent
    pc.install("1.0.0")
    assert not [name for name in scripts if (folder / name).exists()], "a zip install puts no script there"
    (folder / "unins000.exe").write_text("x", encoding="ascii")
    for name in scripts:
        (folder / name).write_text("the older setup's", encoding="ascii")
    done = pc.install("1.1.0")
    assert done.returncode == 0, done.stdout + done.stderr
    for name in scripts:
        assert (folder / name).read_bytes() == (pc.root / "release 1.1.0" / name).read_bytes(), name


def test_an_install_over_the_setup_says_how_heron_is_removed_then(pc):
    pc.install("1.0.0")
    (pc.server.parent / "unins000.exe").write_text("x", encoding="ascii")
    done = pc.install("1.1.0")
    assert done.returncode == 0, done.stdout + done.stderr
    assert "Windows Settings > Apps" in done.stdout and "double-click Uninstall.bat" not in done.stdout


def held_alone(path: Path):
    """A file no other program can even read, so copying it fails."""
    import win32con
    import win32file

    handle = win32file.CreateFile(str(path), win32con.GENERIC_READ, 0, None, win32con.OPEN_EXISTING, 0, None)

    class Held:
        def __enter__(self):
            return self

        def __exit__(self, *_):
            handle.Close()

    return Held()


# --- 2: is there a newer one? ------------------------------------------------------


def release_row(version: str, draft: bool = False) -> dict:
    return {"tag_name": f"v{version}", "draft": draft, "prerelease": True, "html_url": f"https://example.test/{version}"}


def check_update(pc: Pc, rows: list[dict] | None) -> str:
    """Install.ps1 -CheckUpdate with GitHub's answer given by a web server on this PC."""
    body = json.dumps(rows).encode()

    class Answer(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(200 if rows is not None else 404)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *_):
            pass

    with http.server.HTTPServer(("127.0.0.1", 0), Answer) as web:
        threading.Thread(target=web.serve_forever, daemon=True).start()
        text = INSTALL_PS1.read_bytes().decode("ascii")
        real = "https://api.github.com/repos/Ajmalpshaik/Heron-AutoCAD/releases?per_page=10"
        assert text.count(real) == 1
        script = pc.root / "check.ps1"
        script.write_bytes(text.replace(real, f"http://127.0.0.1:{web.server_port}/releases").encode("ascii"))
        try:
            done = pc.start(script, "-CheckUpdate")
        finally:
            web.shutdown()
    assert done.returncode == 0, done.stdout + done.stderr
    return done.stdout


@pytest.fixture
def with_1_9_2(tmp_path) -> Pc:
    pc = Pc(tmp_path)  # it never looks for AutoCAD: it may be open
    pc.bundle(pc.target, "1.9.2")
    return pc


def test_a_newer_version_is_found_among_several_releases(with_1_9_2):
    said = check_update(with_1_9_2, [release_row(v) for v in ("1.10.0", "1.9.2", "1.9.1")])
    assert "A newer version is out: 1.10.0" in said and "https://example.test/1.10.0" in said


def test_one_release_and_the_newest_installed_are_said_right(with_1_9_2):
    assert "A newer version is out: 1.10.0" in check_update(with_1_9_2, [release_row("1.10.0")])
    assert "You have the newest version (1.9.2)" in check_update(with_1_9_2, [release_row(v) for v in ("1.9.2", "1.9.1")])


def test_the_highest_number_is_the_newest_and_a_draft_is_not_one(with_1_9_2):
    rows = [release_row("2.0.0", draft=True), release_row("1.8.3"), release_row("1.10.0"), {**release_row("0"), "tag_name": "nightly"}]
    assert "A newer version is out: 1.10.0" in check_update(with_1_9_2, rows)


@pytest.mark.parametrize("rows", [None, [], [release_row("2.0.0", draft=True)]], ids=["404", "empty", "only a draft"])
def test_no_release_is_said_only_when_there_is_none(with_1_9_2, rows):
    assert "No Heron release has been published" in check_update(with_1_9_2, rows)
