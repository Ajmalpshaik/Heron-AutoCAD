"""The files the server reads that are not Python (#375, D-181).

PyInstaller packs the Python by itself, never these, so the server built as one .exe carries a
file only when it is named here: tools/make_release.py packs this list, then starts the new exe
with --check-files and stops when one is missing. tests/test_installed_server.py fails for a data
file that is not on the list.
"""

from __future__ import annotations

from pathlib import Path

_PACKAGE = Path(__file__).resolve().parents[1]

DATA_FILES: tuple[str, ...] = ("data/layer-standard-example-mep.csv",)


def missing(package: Path = _PACKAGE) -> list[str]:
    """The files of the list that are not where the server looks for them."""
    return [name for name in DATA_FILES if not (package / name).is_file()]
