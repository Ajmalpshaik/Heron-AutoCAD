# 01 - Overview and principles

What Heron AI for AutoCAD is for, the rules it keeps, and what it will never do. For anyone who wants to know Heron before using or changing it. To
start using it, go to [INSTALL](INSTALL.md) and [First use](guides/first-use.md).

## What it is for

You are a BIM or MEP modeller. You say in the chat what you want, *"move these 1200 to the right"*, and it happens in the AutoCAD you already use, in the
drawing you have open. You need no AutoLISP and no programming. No script is made for you to load.

Heron is the piece between Claude and AutoCAD. Claude decides what to do; Heron does it, one step at a time, inside the limits you set. It is the
AutoCAD member of the Heron AI family ([D-12](DECISIONS.md)).

## Principles

| # | Principle | What it means for you |
|---|---|---|
| 1 | **Your drawing, live** | Heron works on the drawing you have open, never in a hidden copy |
| 2 | **One call, one undo** | One Ctrl+Z takes back one change, even 500 objects. A sequence, a saved command and a prepared job are undone one step at a time |
| 3 | **Ask before destroying** | A delete first shows what would go (`confirm=true` does it). After an erase, Heron asks whether to keep it |
| 4 | **Units first** | Heron reads the drawing's units with `autocad_status` before it trusts any number |
| 5 | **Never hang AutoCAD** | A command that opens a box and waits is refused, and the form that needs no box is named |
| 6 | **Say how to fix it** | An error says what clears it: *"press Esc in AutoCAD"* |
| 7 | **Look before claiming** | Heron takes a picture of the result before it says the work is done |
| 8 | **Invisible until connected** | No chat can reach an AutoCAD in which nobody pressed **Heron** |
| 9 | **Padlocks decide, not the request** | What each tool needs is set in the code. Your padlocks decide what runs |
| 10 | **Show when touching** | A banner while Heron reads or changes the drawing, and a line on the command line after |

## What it will never do

- **Change a drawing while the Changes padlock is off**, or turn a padlock on by itself.
- **Hide a change from undo.** A file it saved or plotted is the one thing Ctrl+Z cannot take back, so that needs a padlock of its own.
- **Press Render.** Heron sets the camera, sun, lights and quality up. You press Render ([D-87](DECISIONS.md)).
- **Work with AutoCAD LT.** LT has no way in for another program ([why](SETUP.md#1-check-you-can-run-this)).
- **Work without its plug-in.** The plug-in guards and shows ([D-14](DECISIONS.md)), and does the jobs COM has no call for ([D-40](DECISIONS.md),
  [the list](06-heron-plugin.md#6a-what-the-plug-in-does-itself-plug-in-120)).
- **Drive Revit.** That is Heron AI for Revit, a separate repository.

## Scope today

**Full AutoCAD on Windows, 2020 to 2027** ([D-13](DECISIONS.md); [D-159](DECISIONS.md) for 2020). The plug-in has been run only in **2027**. Before there was
a plug-in, the COM tools were also used in 2020. What has been checked, and with what result: [NEEDS-CHECKING](NEEDS-CHECKING.md).

| Heron can | Look at |
|---|---|
| draw, edit and measure in 2D and 3D | [10 - Geometry, annotation and 3D](10-geometry-annotation-3d.md) |
| make sheets, viewports and PDFs | [09 - Sheets and coordinates](09-sheets-and-coordinates.md) |
| work with layers, blocks, styles, attributes, tables and Excel | [15 - Attribute sheets](15-sheets-folders-companion.md) |
| check a drawing against a standard or a check list | [Checks and reports](tools/checks-and-reports.md) |
| run any command and any AutoLISP, with the Admin padlock on | [Buttons and padlocks](guides/buttons-and-padlocks.md) |

Every tool: [the tool catalogue](TOOL-CATALOGUE.md). What the AutoCAD ribbon has and Heron does not: [12](12-autocad-ribbon-coverage.md).

---

**Next:** [02 - Architecture](02-architecture.md) · [What Heron cannot do](guides/what-heron-cannot-do.md) · [All documents](README.md)
