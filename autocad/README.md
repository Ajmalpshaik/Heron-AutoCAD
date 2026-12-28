# autocad: the plug-in inside AutoCAD

For developers and AI agents who change the C# part of Heron: the ribbon, the padlocks, the windows, and the jobs that only work from
inside AutoCAD. What a modeller sees of it is in [docs/06-heron-plugin.md](../docs/06-heron-plugin.md).

| I want to | Go to |
|---|---|
| know which project a change belongs in | [Three projects](#three-projects) |
| build it, test it, install it | [Build, test, install](#build-test-install) |
| know what I must not break | [Rules](#rules) |
| find a file | [Files of the add-in](#files-of-the-add-in), [files of the bridge](#files-of-the-bridge) |

---

## Three projects

They are in one solution, [`Heron.AutoCAD.sln`](Heron.AutoCAD.sln).

| Project | Job | Uses the AutoCAD API? |
|---|---|---|
| `Heron.AutoCAD.Bridge` | The rules: the pipe server and its protocol, the token, the padlocks, one chat at a time, every text for the chat, and the arithmetic of the plug-in's own operations | **No.** So it is tested without AutoCAD |
| `Heron.AutoCAD.Addin` | What touches AutoCAD: ribbon, commands, windows, banner, the main-thread queue, and the operations COM has no call for (3D edits, super hatch, sheets) | **Yes, the only one** |
| `Heron.AutoCAD.Bridge.Tests` | xUnit tests, also with the real Python client against the real server | No |

A request goes: chat -> Python server -> named pipe -> **Bridge** (is it allowed?) -> **Addin** (show it, do it).

## Build, test, install

Needs the .NET SDK 10.

```bash
dotnet build autocad/Heron.AutoCAD.sln -c Release
```

```bash
dotnet test autocad/Heron.AutoCAD.Bridge.Tests
```

Then make the bundle and install it, with AutoCAD closed: [`tools/build_plugin.py`](../tools/build_plugin.py),
[`tools/install_plugin.py`](../tools/install_plugin.py). The plug-in's version is in
[`Directory.Build.props`](Directory.Build.props).

The bridge and the add-in are built four times, one for each .NET that AutoCAD uses:

| Build | For AutoCAD | `AutoCAD.NET` package |
|---|---|---|
| `net47` | 2020 ([D-159](../docs/DECISIONS.md)) | 23.1.0 |
| `net48` | 2021 to 2024 | 24.0.0 |
| `net8.0-windows` | 2025 and 2026 | 25.0.1 |
| `net10.0-windows` | 2027 | 26.0.0 |

Autodesk's packages are for reference only. AutoCAD gives the real DLLs at run time. Which versions were really run is in
[NEEDS-CHECKING](../docs/NEEDS-CHECKING.md).

**The tests** run on `net472` (the lowest the xUnit runner takes, given the bridge's `net47` build), `net48` and `net10.0-windows`.
Those that use the real Python client need the repository's `.venv`, or a Python named in `HERON_TEST_PYTHON` (with `PYTHONPATH`
at `src`). Without one they are reported skipped. CI sets it, so there they fail instead ([D-177](../docs/DECISIONS.md)).

## Rules

- **The AutoCAD API stays in the add-in.** `tools/check_structure.py` fails otherwise.
- **Never touch the AutoCAD API from a pipe thread.** Queue the work through `IdleQueue`, and lock the document for anything that
  changes it.
- **Put a rule or a sum in the bridge**, where a test can reach it. The add-in only carries it out.
- **Every text the chat sees is in `Heron.AutoCAD.Bridge/Texts.cs`.** The palette's words are in `PaletteTexts.cs`.

---

## Files of the add-in

All in `Heron.AutoCAD.Addin/`. "Bridge: X" names the file in `Heron.AutoCAD.Bridge/` that holds the rules or the sums. "D-40" is an
entry in [DECISIONS](../docs/DECISIONS.md).

**Start, ribbon and windows**

| File | Owns |
|---|---|
| `HeronApplication.cs` | Load and unload; AutoCAD starts disconnected |
| `HeronActions.cs` | What the buttons and commands do; the padlock questions |
| `HeronRibbon.cs` | The tab Heron with its panel AI Bridge, the icons, made again when the workspace changes |
| `HeronCommands.cs` | `HERON`, `HERONSTATUS`, `HERONPALETTE`, `HERONFREE`, `HERONSTOP`, `HERONSETTINGS`, `HERONCHANGES`, `HERONPUBLISH`, `HERONADMIN`, `HERONASKTOKEEP`, `HERONASKERASE` |
| `HeronSettingsWindow.cs`, `HeronSwitchWindow.cs`, `HeronWindowPlacer.cs` | Settings, the question a switch asks, and where a window opens (D-170). Bridge: `SettingsRows.cs`, `WindowPlace.cs` |
| `HeronStatusWindow.cs` | Bridge Status |
| `HeronKeepQuestion.cs`, `HeronEraseQuestion.cs` | Keep or Discard; the question after an erase (D-50). Bridge: `EraseWords.cs`, `BringBack.cs` |
| `HeronPalette.cs` | The docked Heron palette (D-68): Activity (Select, Zoom, Undo, with the drawing events live, D-98) and Saved commands (Run through the server). Bridge: `ActivityLog.cs`, `PaletteRows.cs`, `SavedCommandList.cs`, `PaletteServer.cs`, `PaletteTexts.cs` |
| `HeronActivityBanner.cs` | The READING / CHANGING / DONE / STOPPED card, on its own thread, at the top of AutoCAD's window (D-189). Bridge: `BannerJobs.cs`, `BannerPlace.cs` |
| `HeronWindowStyle.cs`, `HeronBrand.cs`, `IconLoader.cs` | The look every Heron window shares; the icons |
| `HeronLog.cs` | The add-in's log, one file a day. Bridge: `LogFile.cs` |
| `Resources/*.png` | The icons, copied from Heron AI for Revit |

**Carrying a job, and watching it**

| File | Owns |
|---|---|
| `AcadJobHost.cs` | From the bridge to AutoCAD: banner, command-line line, select and zoom, Keep box, operations |
| `IdleQueue.cs` | Gets work from a pipe thread onto AutoCAD's main thread, through `Application.Idle` |
| `PluginRunner.cs` | Runs the plug-in's own operations (D-40): the right drawing, document lock, one transaction, refusals that say "Nothing was changed." Bridge: `PluginOperations.cs`, `RunArgs.cs` |
| `ShowObjects.cs` | Selects, zooms to and isolates the objects asked for. Bridge: `ShowPick.cs` |
| `ChangeWatch.cs`, `CommandWatch.cs`, `TransactionWatch.cs` | What a job really changed (D-50, D-162), which command AutoCAD is in, and what stops an operation half-way (D-143). Bridge: `JobChanges.cs`, `CommandTracker.cs`, `OperationTransaction.cs`, and `TabSwitchWindow.cs`: what AutoCAD itself changes at a tab switch is not the job's work (D-125) |
| `DialogGuard.cs` | A box AutoCAD opens during a job (D-66). Bridge: `DialogWatch.cs` |
| `PublishVeto.cs` | Stops a save or a plot inside a job while Publish is off. Bridge: `PublishGuard.cs` |
| `DrawingWatch.cs` | AutoCAD's document events (opened, came to the front, saved, closed) into the drawing events log, as they happen (D-98). Bridge: `DrawingEvents.cs` |
| `UndoSwitch.cs` | Undo recording off while a read runs and back on after, with safety nets (D-34). Bridge: `UndoPause.cs` |

**Operations: 3D**

| File | Owns |
|---|---|
| `SolidOperations.cs` | Loft, fillet and chamfer edges, shell, press-pull, thicken, and the numbered faces and edges. Bridge: `SolidPicks.cs` |
| `SolidPrimitives.cs` | Pyramid (read back by its corners, turned and placed) and polysolid (the path offset, closed and raised), D-112. Bridge: `SolidShapeMath.cs` |
| `SolidFaceEdits.cs` | Offset, taper, move and delete faces, imprint and separate (SOLIDEDIT), D-113 |
| `Surfaces.cs` | Loft to a surface, planar and network surfaces, MESH primitives and a mesh made from a solid (D-95) |
| `Sections.cs` | Flat views of solids (FLATSHOT) and a section plane with its 2D section, both through AutoCAD's Section object (D-95). Bridge: `SectionMath.cs`, `JoggedSection.cs`, `ObscuredLines.cs`; which large cut faces get a pattern: `LargeCutFill.cs` (D-160) |
| `RenderSetup.cs` | Photometric lights and materials made from their settings (D-42). Bridge: `TextureScale.cs` |
| `RenderView.cs` | The camera view, the sun's date and time, and the lights listed, switched and changed (D-86, D-87, D-169). Bridge: `RenderViewMath.cs` |

**Operations: drawing, sheets and files**

| File | Owns |
|---|---|
| `EntityReads.cs`, `BlockReads.cs` | Whole-drawing reads in one go: objects, extents, lengths, texts, blocks and their attributes (D-114, D-127, D-134, D-138). Bridge: `EntityTally.cs`, `EntityFacts.cs`, `BlockTally.cs`, `StandardFacts.cs` |
| `Drafting.cs` | A closed multiline, a spline by control points, its fit points, a wipeout (D-97, D-156). Bridge: `SplineCheck.cs`, `WipeoutCheck.cs` |
| `SuperHatch.cs` | A block, an image, an xref or a wipeout tiled in a grid, inserted once and clipped to an outline like XCLIP. Bridge: `TileGrid.cs`, `OutlineClip.cs` |
| `Boundary.cs` | BOUNDARY without typing it: `Editor.TraceBoundary`, zoomed to a window, objects counted first (D-84) |
| `AssociativeArrays.cs` | ARRAY's associative path, grid and ring array, checked before it is kept (D-110). Bridge: `ArrayPlan.cs` |
| `DimensionLines.cs` | Where the line of a linear or aligned dimension is, and moving it, for even spacing (D-80) |
| `DrawingStyles.cs` | Multileader and table styles, read back as AutoCAD holds them (D-104). Bridge: `StylePlans.cs` |
| `AnnotationScales.cs` | Annotative objects: the drawing's scale list, an object's scales, adding and removing them (D-81) |
| `LayerStates.cs` | Named layer states: save, restore (with every layer it changed), delete, list (D-81) |
| `LayerMerging.cs` | Layers merged, all or none (D-147). Bridge: `LayerMerge.cs` |
| `BlockAttributes.cs` | ATTSYNC (D-82) |
| `AttributeWrites.cs` | Attribute values written, all or none (D-148). Bridge: the file of the same name |
| `ExcelTables.cs` | Tables linked to Excel (D-83). Bridge: `LinkName.cs` |
| `Sheets.cs`, `Viewports.cs` | A sheet made or copied with its page setup and its tab placed, a viewport added; a viewport already on a sheet read and changed (D-90, D-166). Bridge: `SheetMath.cs` |
| `PublishPdf.cs` | Several sheets or drawings in one PDF (D-41, D-91, D-167). Bridge: `PublishPlan.cs`, `PdfSwap.cs` |
| `PackedCopies.cs` | eTransmit's packed copy pointed at the files beside it (D-150). Bridge: `PackPaths.cs` |
| `References.cs` | PDF, DWF and DGN underlays attached; an xref, block or underlay clipped; the files a drawing needs for eTransmit, found with AutoCAD's own search (D-84, D-85) |
| `GeoLocation.cs` | The drawing's geographic location, proved with AutoCAD's own transform (D-111). Bridge: `GeoPlace.cs` |

## Files of the bridge

All in `Heron.AutoCAD.Bridge/`. The files that hold the rules of one add-in file are named with it above. The others are the core:

| File | Owns |
|---|---|
| `BridgeServer.cs`, `BridgeIdentity.cs` | The named pipe for this Windows user only, the token, and the address file; made at connect, gone at disconnect |
| `BridgeProtocol.cs`, `Texts.cs` | One request line in, one reply line out, every rule on the way; every sentence the chat gets |
| `IJobHost.cs` | What the bridge asks of the add-in for a job |
| `Risk.cs`, `Permissions.cs` | The levels of a job, and which padlock each needs |
| `HeronPadlocks.cs` | The padlocks, Ask to Keep and the erase question, in this AutoCAD's memory only (D-59) |
| `StartSwitches.cs` | How those switches stand when AutoCAD starts: the safe start, or the modeller's own default saved in Settings (D-193) |
| `HeronPolicy.cs` | The Windows policy that can hold a padlock off (D-60) |
| `HeronConfig.cs` | The switches for one call; from the settings file only the banner counts (D-73) |
| `HeronHold.cs`, `ChatProcess.cs` | One chat at a time, and the chat's process behind it (D-165) |
| `RunningObject.cs` | This AutoCAD's own line in Windows' list of running programs, so the server finds the right one of several (D-164) |
| `OneShotWork.cs` | Work for the main thread that runs at most once: when the pipe thread stops waiting, it never runs later |
| `DrawingNames.cs`, `DrawingWork.cs` | Is this the drawing the job began on; what of the modeller's own doing counts as work an undo could take |
| `CountedObjects.cs` | What one counted object is, and what AutoCAD was doing then (D-162) |
| `RepeatClickFilter.cs` | A double-click on a switch counts as one click |

**Tests:** `Heron.AutoCAD.Bridge.Tests/` has one file for each subject, named after the file it tests or the thing that must hold.
`BridgeTests.cs` and `HoldRulesTests.cs` cover the protocol, `KilledChatTests.cs` a chat that is gone, `PadlockTests.cs` the
padlocks and the policy. `PythonFactAttribute.cs` and `WindowsFactAttribute.cs` mark a test that needs Python or Windows.

---

**See also:** [What every button does](../docs/06-heron-plugin.md) · [Changing the plug-in](../CONTRIBUTING.md#changing-the-plug-in) ·
[the Python server](../src/autocad_mcp/README.md)
