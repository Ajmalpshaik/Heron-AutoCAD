# 01 - Overview and principles

> **Heron AI for AutoCAD.** The AutoCAD member of the Heron AI family ([D-12](DECISIONS.md)).

## What it is for

A BIM / MEP modeller should be able to say what drawing they want and have it appear in the AutoCAD
they already use, without learning AutoLISP, VBA, the COM object model or MCP. Heron AI for AutoCAD is the
piece that turns Claude's tool calls into AutoCAD work.

It is used in conversation: Claude calls the `autocad_*` tools one request at a time, *"move these
1200 to the right"*, and draws straight into the open drawing. No script or file is made.

## Principles

| # | Principle | What it means in practice |
|---|---|---|
| 1 | **Your drawing, live** | The server works on the drawing you have open. Nothing happens in a hidden copy |
| 2 | **One call, one undo** | Every tool call is one undo group. One Ctrl+Z reverses it. The exceptions are a sequence and a played job: one step at a time |
| 3 | **Ask before destroying** | Delete tools need `confirm=true`; without it they show what would go. After an erase, Heron asks whether to keep it |
| 4 | **Units first** | `autocad_status` reports the drawing units before any coordinate is trusted |
| 5 | **Never hang AutoCAD** | Commands that open a modal dialog are refused, with the command-line form named |
| 6 | **Say how to fix it** | Errors name the action that clears them: *"press Esc in AutoCAD"* |
| 7 | **Look before claiming** | A drawing is checked from a PNG or PDF plot, not assumed right |
| 8 | **Invisible until connected** | No chat can reach an AutoCAD nobody pressed Heron in |
| 9 | **Padlocks decide, not the request** | A tool's level is set in code; the modeller's padlocks decide what runs |
| 10 | **Show when touching** | A banner while Heron reads or changes the drawing; a line on the command line after |

## What it will never do

- Work with AutoCAD LT. LT has no COM Automation interface to attach to (see [SETUP](SETUP.md)).
- Work without its plug-in. The server is a program outside AutoCAD that draws over COM. The Heron plug-in inside
  AutoCAD guards and shows ([D-14](DECISIONS.md)), and does the jobs COM has no call for
  ([D-40](DECISIONS.md), [the list](06-heron-plugin.md#6a-what-the-plug-in-does-itself-plug-in-120)).
- Press Render. Heron sets the camera, sun, lights and quality up; you press Render ([D-87](DECISIONS.md)).
- Drive Revit. Revit work belongs to Heron AI for Revit, a separate repository.
- Change a drawing while the Changes padlock is off.
- Hide a change from undo.

## Scope today

Full AutoCAD on Windows. The Heron plug-in targets AutoCAD 2020 to 2027 ([D-13](DECISIONS.md),
[D-159](DECISIONS.md) for 2020). It has been run only in 2027; before there was a plug-in, the COM tools were also
used in 2020. Drawing, editing and measuring in 2D and 3D; layers, blocks, styles; sheets, viewports and PDFs;
attributes, tables and Excel; standards checks and check lists; previews; any command; any AutoLISP. Every
tool: [TOOL-CATALOGUE](TOOL-CATALOGUE.md). What an ordinary AutoCAD ribbon has and Heron does not:
[12](12-autocad-ribbon-coverage.md).
