"""A drawing that was closed is never read afterwards by the plug-in (D-191).

AutoCAD frees a closed drawing. Heron asked about one that was saved and closed at once, and AutoCAD ended with an
access violation in DocumentCollection.GetDocument (2026-12-09 and 2026-12-27). No try/catch stops that, so the only cure
is not to ask. AutoCAD itself is not here: these tests read the source.
"""

from __future__ import annotations

import re
from pathlib import Path

ADDIN = Path(__file__).resolve().parents[1] / "autocad" / "Heron.AutoCAD.Addin"


def source(name: str) -> str:
    text = (ADDIN / name).read_text(encoding="utf-8-sig").replace("\r\n", "\n")
    return re.sub(r"//[^\n]*", "", text)


def test_the_work_after_a_save_gets_only_the_drawings_address():
    text = source("DrawingWatch.cs")
    posted = re.findall(r"IdleQueue\.Post\((.*?)\);\n", text, re.S)
    assert posted == ["() => SaySaved(key)"]
    assert "GetDocument(" not in text, "asks AutoCAD about a database that may be freed"


def test_a_closed_drawing_takes_its_waiting_save_with_it():
    text = source("DrawingWatch.cs")
    detach = text[text.index("void Detach(") : text.index("void OnCreated(")]
    assert "JustSaved.Remove(Key(doc))" in detach
    said = text[text.index("void SaySaved(") :]
    assert said.index("JustSaved.Remove(key)") < said.index("AcApp.DocumentManager")


def test_the_palettes_undo_asks_first_whether_the_drawing_is_open():
    text = source("HeronPalette.cs")
    let_go = text[text.index("void Unhook()") : text.index("void Finish(")]
    assert let_go.index("DrawingWatch.IsOpen(doc)") < let_go.index("doc.CommandWillStart -=")
    count = text[text.index("int StillThere(") :]
    assert count.index("DrawingWatch.IsOpen(doc)") < count.index("doc.Database")
