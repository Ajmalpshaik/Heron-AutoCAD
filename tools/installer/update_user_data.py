"""Made-up saved things of a modeller, for Check-Update.ps1 (GitHub's machine only).

``write`` runs with the OLD release's source first on PYTHONPATH, so the files are
made by that version's own code, where it keeps them. ``read`` runs with this
code's source: the new version must still understand each one. It prints one PASS
or FAIL line per thing, which Check-Update.ps1 counts.

Both take the folder that holds the source expected, and a folder to use as the
office's shared check list folder. They work under %LOCALAPPDATA% and %APPDATA%.
Nothing here sets an option of the plug-in or anything about its padlocks.
"""

from __future__ import annotations

import asyncio
import json
import os
import sys
from pathlib import Path

DRAWING = r"C:\HeronTrial\Project A\plan.dwg"
NOTE = "1:75"
COMMAND = "trial circle"
STEPS = [{"tool": "autocad_draw_circle", "args": {"center": [0, 0], "radius": "{{radius}}"}}]
INPUTS = {"radius": {"description": "made-up radius", "example": 75}}
MY_LIST = "trial issue list"
MY_CHECKS = [{"check": "nothing_on_layer_0", "severity": "high"}, {"check": "text_heights", "params": {"heights": [2.5, 3.5]}}]
OFFICE_LIST = "trial office list"
LAYERS = ["M-TRIAL-DUCT", "M-TRIAL-PIPE"]


def modules(source: str):
    """Heron's modules, imported from ``source`` and from nowhere else."""
    import autocad_mcp

    found = Path(autocad_mcp.__file__).resolve()
    if not found.is_relative_to(Path(source).resolve()):
        raise SystemExit(f"autocad_mcp came from {found}, not from {source}")
    from autocad_mcp.core import project_notes
    from autocad_mcp.tools import checklists, layer_standard, saved_commands

    return project_notes, saved_commands, checklists, layer_standard


def write(source: str, office: Path) -> None:
    project_notes, saved_commands, checklists, layer_standard = modules(source)
    project_notes.write(DRAWING, "scale", NOTE, said="made up for the update trial")

    tool = saved_commands.autocad_saved_command
    save = getattr(tool, "__wrapped__", tool)
    asyncio.run(save(action="save", name=COMMAND, steps=STEPS, inputs=INPUTS, description="made up for the update trial"))

    checklists.save(MY_LIST, MY_CHECKS)
    checklists.save_project_changes(DRAWING, MY_LIST, [{"id": "nothing_on_layer_0", "severity": "low"}])
    office.mkdir(parents=True, exist_ok=True)
    record = {"name": OFFICE_LIST, "checks": [{"check": "bylayer_colour"}]}
    (office / "trial-office-list.json").write_text(json.dumps(record), encoding="utf-8")
    checklists.set_office_folder(str(office))
    checklists.load(OFFICE_LIST)  # keeps this PC's copy of the office list

    csv = office.parent / "trial-layers.csv"
    csv.write_text("layer,color\n" + "".join(f"{layer},3\n" for layer in LAYERS), encoding="utf-8")
    layer_standard._import(str(csv))
    layer_standard._import(str(csv))  # the second keeps the first as office-layers.previous.json

    # What the plug-in, the server's own running and the modeller put there, in their own shapes.
    local = Path(os.environ["LOCALAPPDATA"]) / "Heron" / "autocad"
    roaming = Path(os.environ["APPDATA"]) / "Heron" / "autocad"
    for path, text in (
        (local / "settings-window-place.json", '{"left": 120, "top": 80}\n'),
        (local / "logs" / "heron-trial.log", "made-up log line\n"),
        (local / "audit" / "audit-202601.jsonl", '{"made_up": true}\n'),
        (local / "support" / "trial.pat", "*TRIAL, made up\n0, 0,0, 0,5\n"),
        (local / "played" / "trial-0123456789ab.jsonl", '{"made_up": true}\n'),
        (roaming / "trial-own-file.txt", "made-up file of the modeller's own, in the roaming folder\n"),
    ):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")


def read(source: str, office: Path) -> None:
    project_notes, saved_commands, checklists, layer_standard = modules(source)

    def check(what: str, test) -> None:
        try:
            ok = bool(test())
        except Exception as exc:  # a file the new code cannot read is the finding
            ok = False
            what = f"{what} ({type(exc).__name__}: {exc})"
        print(f"{'PASS' if ok else 'FAIL'}  new code reads {what}")

    def command() -> bool:
        record = saved_commands.load(COMMAND)
        saved_commands.check(record["name"], record["steps"], record["inputs"])  # it can still be run
        return record["steps"] == STEPS and COMMAND in [r["name"] for r in saved_commands.saved()]

    check("the project note", lambda: project_notes.read(DRAWING)["notes"]["scale"]["value"] == NOTE)
    check("the saved command, and would still run it", command)
    check("this PC's check list", lambda: [c["check"] for c in checklists.load(MY_LIST)["checks"]] == [c["check"] for c in MY_CHECKS])
    check("the project's change to the list",
          lambda: checklists.project_changes(DRAWING, MY_LIST)["changes"][0]["severity"] == "low")  # fmt: skip
    check("the office check list folder", lambda: checklists.office_folder() == office)
    check("the office's check list", lambda: checklists.load(OFFICE_LIST)["checks"][0]["check"] == "bylayer_colour")
    check("the office layer standard",
          lambda: [row["layer"] for row in layer_standard.resolve("office")[0]["layers"]] == LAYERS)  # fmt: skip


if __name__ == "__main__":
    {"write": write, "read": read}[sys.argv[1]](sys.argv[2], Path(sys.argv[3]))
