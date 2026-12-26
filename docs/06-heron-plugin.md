# 06 - The Heron plug-in in AutoCAD

What the modeller sees, what each switch allows, and how the plug-in and the server talk. Code:
[`autocad/`](../autocad/README.md). Decision: [D-12 to D-14](DECISIONS.md).

## 1. The ribbon

Tab **Heron**, panel **AI Bridge**: two buttons, the same layout and icons as Heron for Revit
([D-44](DECISIONS.md)).

| Button | What it does | Command |
|---|---|---|
| **Heron** (top half) | Connect, or disconnect. No pop-up when it works: the icon is the answer (orange heron = connected, black = not) | `HERON` |
| **Heron** (arrow) -> Bridge Status | The state, the Changes card, and Connect / Disconnect | `HERONSTATUS` |
| **Heron** (arrow) -> Heron palette | Opens or closes the docked Heron palette: Activity and Saved commands ([section 10](#10-the-heron-palette-plug-in-160-d-68)) | `HERONPALETTE` |
| **Heron** (arrow) -> Stop Heron now | The emergency stop ([D-51](DECISIONS.md)): every chat is refused at once, a running job stops at its next request to the plug-in, and Esc is pressed for the command running now. Sticky until picked again. What AutoCAD already has queued (one batch) still finishes | `HERONSTOP` |
| **Heron** (arrow) -> Free this AutoCAD | Lets another chat use this AutoCAD now, whichever chat holds it (not while Heron itself is working in AutoCAD for it, or a question to you is open). Changes nothing in a drawing | `HERONFREE` |
| **Settings** | The five switches in one window: per switch its padlock picture, its name, one line, and an ON / OFF button (red ON for a padlock, green ON for Ask to Keep and the erase question, amber ON for Admin or Publish while Changes is off, since it does nothing then; HELD when a Windows policy holds it off). It opens where you left it ([D-170](DECISIONS.md)) | `HERONSETTINGS` |

| Switch in Settings | What it does | Command |
|---|---|---|
| **Changes** | Allows drawing, modifying, layers, deleting | `HERONCHANGES` |
| **Admin** | Allows any command, AutoLISP, system variables, purge, audit (needs Changes) | `HERONADMIN` |
| **Publish** | Allows save, Save As, export and plot (needs Changes) | `HERONPUBLISH` |
| **Ask to Keep** | After each change, ask Keep or Discard. Its line says **Keeping the rest of this job** while a "keep the rest" answer holds | `HERONASKTOKEEP` |
| **Ask before keeping erased objects** | The erase question ([D-50](DECISIONS.md), [D-123](DECISIONS.md)): after a job erases anything, ask **Bring them back** or **Keep them erased** (for join, explode, trim, break and the other tools that replace objects, and a sequence holding one: **Undo the whole change** or **Keep the change**, [D-136](DECISIONS.md), [D-140](DECISIONS.md)). **ON at every AutoCAD start.** Off, what a job erases stays erased with no box, and the chat's answer says it was kept without asking | `HERONASKERASE` |

- AutoCAD starts **disconnected** every time; only your press of **Heron** connects it
  ([D-73](DECISIONS.md)). Until you
  connect, a chat can learn only that AutoCAD is running and not connected: `autocad_status` returns
  no drawing name, path or contents, and every other tool is refused.
- **Turning a padlock on asks first; turning it off never asks.** Ask to Keep and the erase question
  are the other way round: switching the question *off* is what asks.
- Reading and viewing (status, lists, measure, preview, zoom, switch drawing) need no padlock, only
  the connection.
- **The padlocks live only in this AutoCAD's memory** ([D-59](DECISIONS.md)). Every time AutoCAD
  starts, Changes, Admin, Publish and Ask to Keep are **off** and the erase question is **on**. Only your click
  turns one on: in Settings, or in the same question `HERONCHANGES` / `HERONADMIN` /
  `HERONPUBLISH` open. No file can turn one on, so a chat that can write files cannot unlock itself.
- **Each open AutoCAD has its own padlocks.** Turning Changes on in one does not turn it on in another.
- `%APPDATA%\Heron\autocad\heron-autocad.config` now keeps only `ui.activityBanner`. The
  padlock lines an older plug-in wrote there (`write.enabled`, `publish.enabled`, `admin.enabled`,
  `write.askBeforeKeeping`) and `bridge.autoConnect` are **ignored**; you may delete them.
  A file that cannot be read means the banner on.

### A Windows policy can hold a padlock off

For an office that installs Heron for many modellers ([D-60](DECISIONS.md)). The PC's administrator
sets DWORD values under `HKLM\SOFTWARE\Policies\Heron\AutoCAD`:

| Value | 0 means |
|---|---|
| `AllowChanges` | Changes stays off |
| `AllowAdmin` | Admin stays off |
| `AllowPublish` | Publish stays off |
| `AskBeforeErasing` | the erase question starts **off** at every AutoCAD start ([D-123](DECISIONS.md)); not a hold: a click in Settings turns it on until AutoCAD restarts |

Any other value, or no value, leaves that padlock to the modeller (and starts the erase question on). A held padlock shows **HELD** in
Settings with the line "A Windows policy on this PC holds this off.", and cannot be pressed. A chat
asking for it is told the policy holds it. A policy pushed while AutoCAD runs applies at the next
call and turns that padlock off; when the policy is lifted, the padlock stays off until you turn it
on. Ask to Keep has no policy. Only an administrator can write `HKLM`, so no chat can lift a hold.

### The guard for Claude Code in this repository

`.claude/settings.json` runs `.claude/hooks/guard_padlocks.py` before every edit and shell command
Claude Code makes here. It refuses one that would write `heron-autocad.config` or the policy key.
It is a second guard: the first is that no file can turn a padlock on.

Every Heron window - Bridge Status, Settings, the switch question and Keep or Discard - is drawn in
Heron for Revit's window style ([D-45](DECISIONS.md)): a dark card with a coloured strip on top, a
header with the orange heron and "Heron  *name*", an ✕, and flat brand buttons in a dark footer. Esc
or the ✕ closes, and dragging the header moves it. Settings opens again where you left it, always whole on a
screen; that place is the only thing it remembers, never a switch ([D-170](DECISIONS.md)). With the keyboard, Tab
moves an orange ring and Alt with an underlined letter presses that switch. Turning a padlock on (or Ask to Keep off) asks in
that style first: the padlock picture, "Turn Changes on?", a tick for what still protects you, a
warning sign for what Ctrl+Z cannot take back, then **Leave off** and an amber **Turn on**.

## 2. Bridge Status

| State | Lamp and headline | Says | Buttons |
|---|---|---|---|
| Connected | orange, **Connected** | A chat can reach this AutoCAD session. Nothing in your drawings changes unless Changes is on. | Disconnect, **Close** (default) |
| Not connected | grey, **Not connected** | This AutoCAD is private. No chat can read your drawings or change them until you connect. | Close, **Connect this session** (default) |
| Did not start | red, **Heron did not start** | the error | Open log folder, **Close** (default) |

Below: the Changes card (amber ON, grey OFF), then THIS SESSION (pipe, process, AutoCAD, add-in and
protocol versions), the address file, and **Copy details** in the footer. Enter presses the lit
button, so it never disconnects.

## 3. The activity banner

Heron for Revit's status bar ([D-45](DECISIONS.md)): a smoked-glass card with rounded corners that
slides down near the top of the AutoCAD window the moment a job is accepted. While a job runs it is
orange, with a sheen travelling across it, an aura turning on its rim and a breathing glow.

| Top line | Colour | Second line |
|---|---|---|
| Heron AI  ·  Reading | orange | the drawing  ·  the job, and the time so far beside three dots |
| Heron AI  ·  Changing | orange | the same; the word says whether the drawing is being touched |
| Heron AI  ·  Done | green | the drawing  ·  what was done, and the time it took |
| Heron AI  ·  Needs attention | red | the drawing  ·  why it stopped |

The outcome stays up for 1.4 s, then the card slides away. The card runs on its own thread (it keeps painting while AutoCAD is busy), lets clicks pass through,
and never takes focus. Afterwards the command line keeps a line: `Heron: Draw Line. Done in 0.4 s`.
Switch it off with `"ui.activityBanner": false` in the config file.

## 3a. A box AutoCAD opens during a job

While a Heron job runs, the plug-in watches for a box AutoCAD opens (a file dialog, "Save
changes?", an error message) and closes it the safe way: **Cancel**, else **No**, else **Esc** -
never OK or Yes ([D-66](DECISIONS.md)). The chat is told: "AutoCAD showed 'Select File'; Heron
closed it with Cancel, nothing was kept from that step." It never touches a window that was open
before the job began, a Heron window, or anything outside a job. A box you open yourself while
the banner shows a job is closed too, so wait for the banner to go
([05 §25](05-known-limits.md#25-the-dialog-watch-closes-every-new-box-in-a-job)).

**One named answer (plug-in 1.7.0, [D-74](DECISIONS.md)).** When the modeller has said the answer
to a box a command will ask ("yes, purge them"), `autocad_send_command` or `autocad_run_lisp` can
name it: `expect_box="Purge - Confirm Purge", press="Yes"`. The plug-in presses that button only
on a box with exactly that title, only once, and only in that call; every other box is still
cancelled. The chat is told "Heron pressed Yes on it, as this call asked". Only an Admin job may
do this, because the button may be Yes or OK.

## 4. Keep or Discard

With Ask to Keep on, the plug-in says so when the job begins, and the server puts an **UNDO mark**
down before the work. After a call that really changed something (a delete *preview* is not asked
about), Heron selects and zooms to what it made (up to 500 objects), then asks
**"Keep what Heron just did?"**:

- **Keep it** - it stays as one undo step.
- **Discard it** - UNDO back to the mark puts the drawing (and the view) back. Heron then checks the
  new objects are really gone before telling the chat `Discarded: nothing was kept.`; if they are
  not, or UNDO is off in the drawing (UNDOCTL), it says so instead.
- **Keep, and keep the rest of this job without asking** - no more questions until 10 quiet minutes.

Closing the box, pressing Esc, or no answer within 9 minutes (the box closes itself) all mean
**discard**. If the plug-in cannot be asked at all (the pipe broke), the change is **kept** and the
chat is told so: nothing is ever undone on a guess.

## 5. One chat at a time

"Chat" here means one server connection: in Claude Code each chat starts its own server, so it is
one chat; Claude Desktop and the HTTP transport serve several chats from one server, which then count
as one. A second one is refused with *"This AutoCAD is in use by another chat."*, then how long ago that
chat used it and how to free it; `autocad_status` answers `connected: true` with
`in_use_by_another_chat: true`. The hold is per AutoCAD and ends ([D-165](DECISIONS.md)):

- at once when that chat is closed or its process is gone;
- when that chat lets go itself (`autocad_use_autocad` with `release`), or picks another AutoCAD;
- after 3 quiet minutes, which do not count while its job runs or a question to you is open;
- when you press **Free this AutoCAD** (`HERONFREE`) or disconnect.

Disconnect in the middle of a job and Heron ends that job by itself, once AutoCAD has been in no command
for 3 seconds: the banner goes, and your own Ctrl+S saves again ([D-177](DECISIONS.md)).

Stop a call in the chat (Esc or Stop) and its job ends too, once what AutoCAD had begun is finished. A question that is
open stays yours to answer ([D-184](DECISIONS.md)). **Both are in no release yet.** With 1.10.0 or older:

- your own save or plot can stay refused: [what helps](TROUBLESHOOTING.md#after-you-stop-a-chat-your-own-save-or-plot-is-refused);
- a PDF of more than 5 minutes is not watched to its end: publish it to a new file name and
  [look at every sheet](TROUBLESHOOTING.md#a-pdf-that-takes-more-than-5-minutes);
- use Ctrl+Z, not "undo that", once you have [done anything yourself](TROUBLESHOOTING.md#undo-that-is-refused).

With several AutoCADs open, press Heron in each one a chat may work in. Each chat works in the one picked
for it; Heron never guesses and never moves on by itself ([D-49](DECISIONS.md), [D-164](DECISIONS.md)).

## 6. How the server and the plug-in talk (protocol 1)

| Piece | Where |
|---|---|
| Pipe | `\\.\pipe\heron.autocad.<AutoCAD pid>`, current Windows user only |
| Address file | `%LOCALAPPDATA%\Heron\autocad\bridges\<pid>.json`: pid, pipe, versions, token, start time, when the process was created, whether it runs as Administrator, its name in Windows' list. Written on connect, deleted on disconnect; a file whose AutoCAD is gone, or whose number now belongs to another program, is deleted by the server |
| Windows' list | `Heron.AutoCAD.<AutoCAD pid>` in the running objects, on connect only: how the server reaches exactly this AutoCAD ([D-164](DECISIONS.md)) |
| Token | 24 random bytes, new on every connect, compared in constant time |
| Message | one JSON line each way: `{op, token, client, conversation, ...}` |
| Ops | `ping` (also says which padlocks are on and which a Windows policy holds, read-only, [D-59](DECISIONS.md); the command AutoCAD is in; `quietLimit`, the longest line `send_quiet` types, [D-98](DECISIONS.md); `hold`: free, yours or other, and how long quiet, [D-165](DECISIONS.md)), `info`, `release` (only the asking chat's own hold; `released` says whether it let go), `begin`, `end`, `ask_keep`, `send_quiet` (batch input, echo off, only inside a running change job, [D-22](DECISIONS.md); refused once another drawing came to the front during the job, or for a line over `quietLimit`), `run` (one of the plug-in's own operations, below, [D-40](DECISIONS.md)), `dialogs` (the boxes the dialog watch closed in this job, [D-66](DECISIONS.md)), `expect_dialog` (an Admin job names one button for one box it expects, [D-74](DECISIONS.md)), `drawings` (the drawing events after a number, read only, section 6b, [D-98](DECISIONS.md)) |

**Units first ([D-19](DECISIONS.md)).** Nothing is changed in a drawing until Heron has run
`autocad_status` on it, which reports its units. A switch to another drawing needs a new status check
before the next change. So does the same drawing closed and opened again, or a restarted AutoCAD;
a Save As of it does not (section 6b). A drawing Heron itself made or opened is ready when the answer
says so: `autocad_open_drawing` reads its units and gives `checked: true` ([D-175](DECISIONS.md)).

For each tool call the server ([`core/gate.py`](../src/autocad_mcp/core/gate.py)):

1. looks up the AutoCAD process behind COM (from its main window) and reads that AutoCAD's address file;
2. refuses a change if Heron has not checked this drawing's units with `autocad_status` yet, or the active drawing changed since, or the plug-in's drawing events say it was closed since or AutoCAD was restarted (section 6b);
3. sends `begin {tool, risk, summary, drawing}`: the plug-in checks token, hold and padlock, shows
   the banner and answers whether it will ask Keep or Discard (`askToKeep`), or refuses naming the
   padlock;
4. runs the tool over COM, as one undo group (`autocad_sequence`: one per step) - or, for what COM has no call for, asks the plug-in
   to do it with `run` (section 6a);
5. if `begin` said it will ask and the call wrote something, sends `ask_keep`; on Discard, UNDO back to the mark put down before step 4, only when the drawing with that mark is in front ([D-179](DECISIONS.md));
6. sends `end` (with `marked`: whether its UNDO mark is really there, [D-130](DECISIONS.md), and `wrote`: whether the job wrote anything, [D-184](DECISIONS.md)), and writes the audit line.

Every refusal ends with **"Nothing was sent to AutoCAD."**: refusals happen before anything in the
drawing is read or changed. The one thing Heron does first is look up which AutoCAD and which
drawing is active (for the guard and the audit line).

## 6a. What the plug-in does itself (plug-in 1.2.0)

Some jobs have no COM call (loft, solid edges and faces, lights, linked Excel tables, ...), and some reads are much
slower over COM. The plug-in does those through AutoCAD's .NET API ([D-40](DECISIONS.md)). The server sends
`run {job, operation, args}`; the plug-in:

1. refuses unless `job` is this chat's running job and its level covers the operation (a Read job
   may list a solid's faces and edges, nothing more), and checks the padlock again: one turned
   off since `begin` holds. The one-chat hold stays with this chat while the operation runs;
2. refuses any operation not on its list (`Heron.AutoCAD.Bridge/PluginOperations.cs`);
3. waits up to 30 s for AutoCAD to be free, then on the main thread checks the active drawing is
   the one the job began on;
4. does the operation under a document lock in one transaction, and answers what it did. A
   refusal or an AutoCAD error drops the whole transaction: **"Nothing was changed."**

| Operation | Tool | AutoCAD .NET call |
|---|---|---|
| `solid_topology` (Read) | `autocad_list_solid_faces_and_edges` | Brep faces and edges |
| `loft` | `autocad_loft` | `Solid3d.CreateLoftedSolid` |
| `fillet_edges` | `autocad_fillet_solid_edges` | `Solid3d.FilletEdges` |
| `chamfer_edges` | `autocad_chamfer_solid_edges` | `Solid3d.ChamferEdges` |
| `shell` | `autocad_shell_solid` | `Solid3d.ShellBody` |
| `press_pull` | `autocad_press_pull_faces` | `Solid3d.ExtrudeFaces` |
| `thicken` | `autocad_thicken_surface` | `Surface.Thicken` |
| `add_pyramid` | `autocad_add_pyramid` | `Solid3d.CreatePyramid`, read back by its corners, turned and moved ([D-112](DECISIONS.md)) |
| `add_polysolid` | `autocad_add_polysolid` | `Curve.GetOffsetCurvesGivenPlaneNormal`, `Region.CreateFromCurves`, `Solid3d.CreateExtrudedSolid` (the API has no polysolid call) |
| `offset_faces` | `autocad_edit_solid_faces` (offset) | `Solid3d.OffsetFaces` ([D-113](DECISIONS.md)) |
| `taper_faces` | `autocad_edit_solid_faces` (taper) | `Solid3d.TaperFaces` |
| `move_faces` | `autocad_edit_solid_faces` (move) | `Solid3d.TransformFaces` |
| `delete_faces` | `autocad_edit_solid_faces` (delete) | `Solid3d.RemoveFaces` |
| `imprint_solid` | `autocad_imprint_solid` | `Solid3d.ImprintEntity` |
| `separate_solid` | `autocad_separate_solid` | `Solid3d.SeparateBody` |
| `super_hatch` | `autocad_super_hatch` | a block of tiles, one reference, a spatial filter (XCLIP) |
| `add_light`, `change_light`, `switch_lights`, `list_lights` (Read) | `autocad_add_light`, `autocad_change_light`, `autocad_switch_lights`, `autocad_list_lights` | `Light` ([D-42](DECISIONS.md), [D-87](DECISIONS.md), [D-169](DECISIONS.md)) |
| `create_material` | `autocad_create_material` | `Material` ([D-42](DECISIONS.md)) |
| `set_sun`, `add_camera_view` | `autocad_set_sun`, `autocad_add_camera_view` | `Sun`; a named `ViewTableRecord` ([D-86](DECISIONS.md), [D-87](DECISIONS.md)) |
| `current_view` (Read) | `autocad_set_3d_view`, `autocad_preview` | the view on screen and its visual style ([D-86](DECISIONS.md)) |
| `create_layout`, `active_sheet` (Read) | `autocad_create_layout`, `autocad_sheet_set`; `autocad_status`, `autocad_publish_pdf` | `LayoutManager` ([D-90](DECISIONS.md), [D-166](DECISIONS.md)) |
| `add_viewport`, `change_viewport`, `read_viewport` (Read) | `autocad_add_viewport`, `autocad_sheet_set`, `autocad_change_viewport` | `Viewport` ([D-90](DECISIONS.md), [D-166](DECISIONS.md)) |
| `flat_views`, `section_plane` | `autocad_flatten_views`, `autocad_section_plane` | `Section` ([D-95](DECISIONS.md)) |
| `loft_surface`, `planar_surface`, `network_surface`, `add_mesh` | `autocad_loft`, `autocad_add_surface`, `autocad_add_mesh` | `Surface`, `PlaneSurface`, `SubDMesh` ([D-95](DECISIONS.md)) |
| `associative_array` | `autocad_associative_array` | `AssocArray.CreateArray` ([D-110](DECISIONS.md)) |
| `geo_location` (Read), `set_geo_location` | `autocad_get_geo_location`, `autocad_geo_location` | `GeoLocationData` ([D-111](DECISIONS.md)) |
| `publish_pdf` (Publish) | `autocad_publish_pdf` | `Publisher.PublishExecute`; an old PDF is swapped by `Bridge/PdfSwap.cs` ([D-41](DECISIONS.md), [D-91](DECISIONS.md), [D-167](DECISIONS.md)) |
| `show` (View) | the palette's Select and Zoom, `autocad_show` | `Editor.SetImpliedSelection`, the current view |
| `layer_state_names` (Read) | `autocad_list_layers`, `autocad_isolate_layers` | `LayerStateManager.GetLayerStateNames`, its mask and description ([D-81](DECISIONS.md)) |
| `layer_state` | `autocad_layer_states`, `autocad_isolate_layers` | `LayerStateManager.SaveLayerState` / `RestoreLayerState` / `DeleteLayerState` |
| `layer_objects` (Read) | `autocad_merge_layers` (#199) | `Editor.SelectAll` with each old layer's filter, every `BlockTableRecord` but layouts and xrefs, every block reference's `AttributeCollection`: each object on an old layer as handle, layer and place; `unsure` for an attribute whose definition defines none ([D-147](DECISIONS.md)) |
| `merge_layers` | `autocad_merge_layers` (#199) | One transaction: `Database.Clayer` to the new layer if an old one was current, old layers unlocked, each planned object's `LayerId`, then `Database.Purge` and `Erase` for each old layer nothing uses, the rest locked again. One object that will not move aborts all of it ([D-147](DECISIONS.md)) |
| `write_attributes` | `autocad_set_attributes`, `autocad_apply_attribute_sheet` (#200) | One transaction: each planned [handle, tag, text] sets every attribute with that tag on that block reference (`AttributeReference.TextString`, then `AdjustAlignment` for text that is not left-aligned). A block gone, a tag gone or an attribute AutoCAD will not take aborts all of it; a multiline, constant or field attribute hands every cell back to COM ([D-148](DECISIONS.md)) |
| `dimension_lines` (Read) | `autocad_space_dimensions` | `RotatedDimension` / `AlignedDimension`: direction and `DimLinePoint` ([D-80](DECISIONS.md)) |
| `move_dimension_lines` | `autocad_space_dimensions` | `DimLinePoint`, then `RecomputeDimensionBlock` |
| `annotation_scales` (Read) | `autocad_list_annotation_scales` | the `ACDB_ANNOTATIONSCALES` collection, `Database.Cannoscale`, `DBObject.HasContext` |
| `set_annotation_scales` | `autocad_annotation_scales` and `annotative=true` on the text, dimension and multileader tools | `DBObject.Annotative`, `AddContext`, `RemoveContext` |
| `sync_attributes` | `autocad_sync_attributes` | `AttributeReference.SetAttributeFromBlock`, `AttributeCollection.AppendAttribute` (ATTSYNC, [D-82](DECISIONS.md)) |
| `excel_table` | `autocad_table_from_excel` | `DataLinkManager.AddDataLink`, `Cell.SetDataLink` ([D-83](DECISIONS.md)) |
| `update_table_links` | `autocad_update_table_links` | `Table.UpdateDataLink(SourceToData, SkipFormat)` |
| `close_multiline` | `autocad_draw_multiline(closed=true)` | `Mline.IsClosed` (MLINE's Close: the last corner mitred, [D-97](DECISIONS.md)) |
| `add_cv_spline` | `autocad_draw_spline(method="control_points")` | `new Spline(degree, control points, knots)`; the knots are worked out by the server ([D-97](DECISIONS.md)) |
| `add_wipeout` | `autocad_add_wipeout` | `new Wipeout()`, `SetFrom(corners, Vector3d.ZAxis)` with the first corner again at the end, in the space the server names; the outline checked by `WipeoutCheck` ([D-156](DECISIONS.md), #291) |
| `edit_spline_fit_points` | `autocad_edit_spline` | `Spline.SetFitPointAt`, `InsertFitPointAt`, `RemoveFitPointAt`, then the fit points read back against the plan ([D-97](DECISIONS.md)) |
| `count_entities` (Read) | `autocad_list_entities(summary_only=true)`; with `space: model`, `autocad_drawing_report`'s count (#193) | `Editor.SelectAll` with the same DXF filter COM uses; each object's class and layer ([D-114](DECISIONS.md)) |
| `entity_extents` (Read) | `autocad_get_extents`, one layer or all of model space ([D-168](DECISIONS.md)); the extents preview | `Editor.SelectAll`, `Entity.GeometricExtents` ([D-114](DECISIONS.md)) |
| `block_references` (Read) | `autocad_count_blocks` (#192) | `Editor.SelectAll` with COM's INSERT filter; each reference's real name (`DynamicBlockTableRecord`), layer and `DynamicBlockReferencePropertyCollection`, each value with its type; with `nested`, the block references in every definition that is not a layout or an xref ([D-127](DECISIONS.md)) |
| `block_definitions` (Read) | `autocad_list_blocks` (#194) | Each named `BlockTableRecord`: items, `IsFromExternalReference` and `PathName`, `IsDynamicBlock`, attribute tags; with `counts`, the references per real name ([D-127](DECISIONS.md)) |
| `entity_lengths` (Read) | `autocad_total_length`, `autocad_measure(layer=...)` (#195) | `Editor.SelectAll` with COM's filter (and only the `classes` asked for); each object's class, layer, `Line` / `Polyline` / `Polyline2d` / `Polyline3d` / `Arc.Length`, `Circle.Circumference`, `Curve` / `Hatch` / `Region.Area`, the closed flag, a spline's `NurbsData` and an ellipse's radii and parameters. The server keeps only what COM gives for each class ([D-134](DECISIONS.md)) |
| `entity_texts` (Read) | `autocad_count_text`, `autocad_find_text` (#197) | `Editor.SelectAll` once per filter in `filters`; each `DBText.TextString` / `MText.Contents` (formatting codes left in), `Position` / `Location`, a block reference's `Name` and its `AttributeCollection` in order, each attribute's tag, text and multiline / constant flags ([D-134](DECISIONS.md)) |
| `block_attributes` (Read) | `autocad_list_entities(block_name=...)` ([D-168](DECISIONS.md)), `autocad_extract_attributes`, `autocad_export_attribute_sheet`, the reads of `autocad_set_attributes` and `autocad_apply_attribute_sheet` (#198) | `Editor.SelectAll` with COM's INSERT filter; every block reference's handle, `Name`, real name (`DynamicBlockTableRecord`, as COM's EffectiveName), layer, `Position`, the `Layout.LayoutName` of its owner, its definition's `HasAttributeDefinitions` and its `AttributeCollection` in order, each attribute's tag, text and invisible / constant / multiline flags. Asked inside a Change or Publish job too; the writes are `write_attributes`, or COM for an older plug-in ([D-138](DECISIONS.md), [D-148](DECISIONS.md)) |
| `entity_properties` (Read) | `autocad_check_standards`' entity rules (#196) | `Editor.SelectAll` of all of the drawing, up to `limit` objects (the rest counted, not opened, as `total`); each object's handle, class, layer, colour as COM's Color number (null for a true colour or a colour book), `Linetype`, and for a class whose name holds `box_classes`, the x and y of its `GeometricExtents`. The rules stay in the server ([D-145](DECISIONS.md)) |
| `multileader_style` | `autocad_create_styles(multileader_styles=...)` | `MLeaderStyle`, `PostMLeaderStyleToDb`; the rules in `Bridge/StylePlans.cs` ([D-104](DECISIONS.md)) |
| `table_style` | `autocad_create_styles(table_styles=...)` | `TableStyle.SetTextHeight` / `SetAlignment` per row type, `PostTableStyleToDatabase` |
| `attach_underlay` | `autocad_attach_underlay` (PDF, DWF, DGN) | `PdfDefinition` / `DwfDefinition` / `DgnDefinition` in the drawing's dictionary, loaded, and a `PdfReference` / `DwfReference` / `DgnReference` ([D-84](DECISIONS.md)) |
| `clip_reference` | `autocad_clip_reference` (xref, block, underlay) | an XCLIP spatial filter in the block's own coordinates, or `UnderlayReference.SetClipBoundary` in the underlay's own |
| `trace_boundary` | `autocad_trace_boundary` | `Editor.TraceBoundary` after a zoom to the window and a count of the objects in it; never -BOUNDARY or BPOLY typed ([D-84](DECISIONS.md)) |
| `list_dependencies` (Read) | `autocad_etransmit` | images, underlays and fonts of the drawing and each loaded xref, each layout's plot style, found with `HostApplicationServices.FindFile` ([D-85](DECISIONS.md)) |
| `retarget_pack_paths` (Publish) | `autocad_etransmit` | a packed copy (only a .dwg in a `heron-etransmit-` folder, never a drawing open in AutoCAD) read as a side `Database` (`ReadDwgFile`, `CloseInput`); each xref `PathName`, `RasterImageDef` and `UnderlayDefinition.SourceFileName` set to the bare name of a file in the pack, saved in its own version; the rule in `Bridge/PackPaths.cs` ([D-150](DECISIONS.md)) |

An older plug-in answers that it does not know `run`; the tool then says to update the plug-in.
If no answer comes within 300 s (30 minutes for `publish_pdf`) the result is "Outcome unknown": the operation may still
have run. The plug-in keeps the job's `end` until the operation is back, so its guard holds that long, and refuses every
`begin` until then (`refusedBy: Busy`, [D-184](DECISIONS.md)).

**Reads the plug-in does faster than COM (plug-in 1.8.0, [D-114](DECISIONS.md)).** `count_entities`
and `entity_extents` are not "COM has no call for it": COM can do them, but one round trip per
object. With an older plug-in, or one that cannot do the read, the tool reads over COM instead and
gives the same answer; a stop or "Outcome unknown" is said, not read again. **Plug-in 1.9.0**
([D-155](DECISIONS.md)) carries the reads that came after 1.8.1: `block_references` and
`block_definitions` ([D-127](DECISIONS.md)), `entity_lengths` and `entity_texts`
([D-134](DECISIONS.md)), `block_attributes` ([D-138](DECISIONS.md)), `entity_properties`
([D-145](DECISIONS.md)) and `layer_objects` ([D-147](DECISIONS.md)), and the space filter (DXF 410)
on `entity_extents` that the preview uses ([D-151](DECISIONS.md), [D-154](DECISIONS.md)). Plug-ins
1.8.0 and 1.8.1 say they do not have them (they refuse 410 as the read's own refusal). The block,
length, text, attribute, standards and merge tools then read over COM, with the same answer. The
extents preview then frames EXTMIN/EXTMAX (PEXTMIN/PEXTMAX on a sheet) as before, which can still
reach an object that was erased, and `autocad_get_extents` gives that stored box with a note
([D-168](DECISIONS.md)): both fixes need plug-in 1.9.0. The server still asks a 1.8.x
plug-in: one built from source between 1.8.1 and 1.9.0 says 1.8.1 and may have them. Which tools come next:
[13 - Moving tools into the plug-in](13-moving-tools-into-the-plug-in.md).

## 6b. Drawing events (plug-in, [D-98](DECISIONS.md), #48)

The plug-in writes down what happens to the drawings the moment AutoCAD says it: a drawing
**opened**, **came to the front**, was **saved** (a Save As says the old name too) or **closed**.
AutoCAD's automatic save (`.sv$`) and backups are left out. Each event has a number; the 200 newest
are kept, in this AutoCAD's memory only.

| Who reads them | What for |
|---|---|
| The server, op `drawings {since}` | `autocad_status` notes where the list stands. A later change asks for what came after: the checked drawing **closed** (and perhaps opened again), the drawing in front **opened** since, or **another AutoCAD session** (a restart), means "call autocad_status first"; the opening `autocad_open_drawing` did itself does not ([D-175](DECISIONS.md)); a **Save As** of it is followed with no new check |
| `send_quiet` | Once another drawing came to the front during the job (or its drawing closed), the batch input is refused and not typed: "The drawing in front changed while this job ran ... so Heron typed none of this input." The server never types it over COM instead. The plug-in waits up to 10 s for AutoCAD to get to the input, checks the drawing in front once more, and only then answers: typed, refused, or not started in time (never typed later) |
| The palette's Activity tab | Drawn again at every event (section 10) |

A plug-in built before this has no `drawings` op: the guard then compares names only, as before.

## 7. Files on disk

| What | Where |
|---|---|
| The plug-in | `%APPDATA%\Autodesk\ApplicationPlugins\HeronAutoCAD.bundle` |
| Padlocks | Nowhere on disk: this AutoCAD's memory only ([D-59](DECISIONS.md)) |
| The banner on or off (AutoCAD never connects at start, [D-73](DECISIONS.md)) | `%APPDATA%\Heron\autocad\heron-autocad.config` |
| Padlock policy (administrator) | `HKLM\SOFTWARE\Policies\Heron\AutoCAD` ([D-60](DECISIONS.md)) |
| Address files | `%LOCALAPPDATA%\Heron\autocad\bridges\` |
| Add-in log | `%LOCALAPPDATA%\Heron\autocad\logs\addin-YYYYMMDD.log`, one a day for every AutoCAD on this PC. A line is the time (UTC), `[process:thread]`, the message; up to 1.10.0 only `[thread]` ([D-177](DECISIONS.md)) |
| Audit (server) | `%LOCALAPPDATA%\Heron\autocad\audit\audit-YYYYMM.jsonl` |
| Saved commands (server) | `%LOCALAPPDATA%\Heron\autocad\commands\*.json` |
| Where the server runs from (for the palette) | `%LOCALAPPDATA%\Heron\autocad\server.json` |
| Where the Settings window was left (two numbers, no switch; delete it to open over AutoCAD again) | `%LOCALAPPDATA%\Heron\autocad\settings-window-place.json` |
| A palette Run's request, deleted after | `%LOCALAPPDATA%\Heron\autocad\palette\` |

## 8. Versions

| AutoCAD | Build | Bundle folder | Proven live? |
|---|---|---|---|
| 2020 | .NET Framework 4.7 ([D-159](DECISIONS.md)) | `Contents/R23` | see [NEEDS-CHECKING](NEEDS-CHECKING.md) |
| 2021-2024 | .NET Framework 4.8 | `Contents/R24` | see [NEEDS-CHECKING](NEEDS-CHECKING.md) |
| 2025-2026 | .NET 8 | `Contents/R25` | see [NEEDS-CHECKING](NEEDS-CHECKING.md) |
| 2027 | .NET 10 | `Contents/R26` | see [NEEDS-CHECKING](NEEDS-CHECKING.md) |

## 9. For developers

`--no-bridge` (or `HERON_AUTOCAD_BRIDGE=off`) runs the server without asking the plug-in: no
padlocks, no banner, no Keep or Discard. The wrong-drawing guard and the audit still run.
`autocad_status` then says Heron is off. Never use it for real work.

## What a job really did, and erasures ([D-50](DECISIONS.md))

While a Change, Admin or Publish job runs, the plug-in counts every object appended, modified and
erased from AutoCAD's own database events, whoever did it: a typed tool, a raw command, AutoLISP or
a purge. **Whoever did it includes you**: an object you erase or move by hand while a job runs is in
the count too, and so is what AutoCAD updates by itself. AutoCAD does not say whose a change is, so
Heron never says "the job erased" ([D-162](DECISIONS.md)). The count comes back to the chat as
`heron_changes`; `heron_objects` beside it names the changed and erased ones by type, up to ten
handles each, and the command AutoCAD was in (`ERASE`, `AUTOLISP > ERASE`; empty when in none). A
plug-in of 1.10.0 or older gives the numbers only. Anything erased while the job ran is asked about
in a Heron box, **whether Ask to Keep is on or off**: *Bring them back* (Enter, Esc, closing the box
or no answer in 9 minutes) or *Keep them erased*. When Ask to Keep is on, its Keep or Discard
question already covers the erase, so it is not asked twice. A chat can set `confirm=true` by
itself; it cannot answer this box.

*Bring them back* puts each object back in the drawing it was erased from, in front or not
([D-177](DECISIONS.md)). What cannot come back (that drawing is closed now, or AutoCAD refuses) is said with
its count, drawing and reason, to the chat and on the command line. A plug-in of 1.10.0 or older looks only
in the drawing in front.

Four tools replace objects: join, explode, and a circle trimmed or broken into an arc write the new
shape, then erase the old one. For them the box asks *Undo the whole change* (Enter, Esc, closing
the box or no answer) or *Keep the change* ([D-136](DECISIONS.md)): bringing back only the erased
object would leave the old and the new shape on top of each other, so anything but Keep goes back to
Heron's UNDO mark and the drawing is exactly as it was before the tool ran. These four always get
the mark, and are refused before anything is sent when AutoCAD cannot take one (UNDO off).

Since [D-140](DECISIONS.md) the same goes for a solid boolean (union, subtract, intersect), an
associative array, a block made in place of its objects, and regions made with `erase_outlines`; and
for `autocad_sequence` or a saved command with any of these among its steps, where Undo the whole
change takes back the whole sequence.

## The plain line a change job answers with ([D-62](DECISIONS.md))

Every Change, Admin or Publish answer starts with one line, before anything else:

| Line | Means |
|---|---|
| `DONE - 2 added, 1 changed, 0 erased. Changed: 1 table.` | The job ran and was kept. The numbers are the plug-in's own count above, with the changed and erased objects by type. When the count is above the tool's own number, the job only writes a file (a save, a PDF), or it is a command or AutoLISP, the line says so: the rest is AutoCAD's own updates or your work in that time. |
| `NOTHING CHANGED - ...` | The job ran and changed nothing, was a dry run, or the modeller chose Discard. The drawing is as it was. |
| `REFUSED - ...` | Nothing was done: Heron or the plug-in said no before anything was sent, or the tool turned the job down. |
| `OUTCOME UNKNOWN - ...` | It went wrong after a write began, so part of it may be in the drawing. The line says whether Heron's UNDO mark is there to go back to. |

The count is of drawing objects only. A job that made a layer or set a variable wrote something the
count cannot see, so it says `DONE - no drawing object was added, changed or erased (...)`, never
NOTHING CHANGED. With `--no-bridge` there is no count and no line.

## A dry run of any change ([D-63](DECISIONS.md))

`dry_run=true` on any change tool runs the job for real inside Heron's UNDO mark, reports what it
did, then goes back to the mark and checks the new objects are gone. Nothing is asked and nothing is
kept: the answer starts `NOTHING CHANGED - a dry run: it would have made ...`. Tools that had a dry
run of their own keep it (a preview that writes nothing). A save, an export, a publish, a command or
AutoLISP refuses a dry run, because an UNDO mark cannot take back a file or a command. UNDO must be
on in the drawing.

## 10. The Heron palette (plug-in 1.6.0, [D-68](DECISIONS.md))

`HERONPALETTE`, or Heron (arrow) -> **Heron palette**, opens one palette docked on the right with two
tabs, in Heron's window style. Press it again to close it. The palette's own title bar is
AutoCAD's.

### Activity

Heron's recent changes in this AutoCAD, newest first, from every chat (30 kept; reads and zooms are
left out). Each row: what the job was, the time, the drawing, what became of it (done, discarded,
stopped, undone), and what the plug-in counted: *made 3, changed 1, erased 0*.

It updates live with the drawings too ([D-98](DECISIONS.md), section 6b): the top line says
**In front: plan.dwg**, the drawing events sit between the jobs as one quiet line each (*b.dwg
came to the front*, *Drawing1.dwg saved as plan.dwg*, *b.dwg closed*; the 15 newest), and a job
whose drawing is not the one in front says **not in front**.

A card shows only the buttons that can act ([D-124](DECISIONS.md)): a save, an export, a refused
job or a job that made and changed nothing has no buttons at all.

| Button | What it does | Shown when | When the press still says no |
|---|---|---|---|
| **Select** | Selects what the job made or changed (up to 500) | the job left objects to show, and was not discarded or undone | a job is running; another drawing is in front |
| **Zoom** | The same, and zooms to it. Leaves no undo step of its own | the same | the same |
| **Undo** | Undoes the job: `UNDO Back` to its mark when the server says at `end` that it put one down ([D-130](DECISIONS.md)), else one `UNDO 1`; then checks that what it made is gone | Heron's newest job, a drawing change that ended done and changed something (see below) | see below |

Select and Zoom work whichever chat holds this AutoCAD. They select only drawing objects in the
space in front ([D-132](DECISIONS.md)): a style, a layer, an object on another layout or the Model
tab, or one inside a block definition is left out, and the line under the list says how many and
why. A job whose only objects are a style's arrow block says "Nothing of this job can be selected
here". **Undo is yours**, like Ctrl+Z: no padlock is
needed and it works on any chat's job, but only by the D-54 rule, so that your own work is not taken
with it. **A plug-in of 1.10.0 or older sees only drawn objects:** use Ctrl+Z after a layer, style or setting of
your own ([what stays unseen](05-known-limits.md#46-a-call-you-stop-in-the-chat-has-its-own-limits)). The button is
not shown when:

- it is not Heron's newest change here, or the job is still running;
- it ran an AutoCAD command, AutoLISP or a save (Admin or Publish), was discarded, did not finish
  cleanly, changed nothing, or was itself an undo;
- Heron put no UNDO mark down before it and zoomed or showed objects since (one step back would undo
  the zoom);
- Heron put no UNDO mark down before it and the erase question brought erased objects back after it
  (one step back would erase them again, [#244](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/244)).

There is a mark only when the server says so at `end`. With Ask to Keep on, the server still puts no
mark down when AutoCAD is in a command, and it never says "marked" for a job it did not mark; an older
server that says nothing counts as no mark ([D-130](DECISIONS.md)).

When it is shown, the press still refuses, and says why, when:

- a job is running, or another palette Undo is waiting;
- the drawing in front is another one;
- anything changed in a drawing outside Heron's jobs since it ended (your own work, or another
  program), or Heron cannot tell;
- UNDO is off or keeps one step only (UNDOCTL).

After a palette Undo, a chat's `autocad_undo_last` is refused: the drawing changed since.

### Saved commands

> **Run does not work in an installed Heron up to 1.10.0.** It is fixed for the next release
> ([D-181](DECISIONS.md)). Until you have that one, ask Claude in the chat to run the saved command.

The commands saved in a chat (`autocad_saved_command`, D-55). One saved in a chat shows here within
about 2 seconds, without a restart. Type in **Search** to narrow the list; pick one; fill its inputs
(a starred one has no default and must be filled; the grey hint is the example); press **Run** (or
Enter in a box).

A value takes its example's type: a number box takes a number ("1200", always with a dot for
decimals), a list box takes the list as in the example (`[0, 0]`), a yes/no box takes yes or no. A
wrong value is named and nothing is sent.

**Run goes through Heron's gate, the same as a chat.** The palette starts a copy of Heron's server
for that one run, which comes to the plug-in as a chat of its own: it checks the units with
`autocad_status`, then runs the command with the Changes padlock, Ask to Keep, the erase question and
Stop Heron now all in force, and frees this AutoCAD when done. So:

- Heron must be connected (pressed), and Heron's server must have run once on this PC (any chat): it
  writes where it runs from to `server.json`, which is how the palette finds it.
- While a chat holds this AutoCAD, Run is refused with "in use by another chat"; press
  **Free this AutoCAD**, or wait 3 quiet minutes.
- The answer is one line under the header: *Done: 'plinth', 2 of 2 step(s).*, or the refusal in the
  gate's own words. Run stops at a step that did not finish, and says in red when a step did only part of its work
  ([D-180](DECISIONS.md)).
- The run always has the plug-in's checks on and is never another chat: the palette sets
  `HERON_AUTOCAD_BRIDGE=on` and drops `HERON_CONVERSATION_ID` and `CLAUDE_CODE_SESSION_ID` from what
  AutoCAD's own environment would pass on, and the server refuses a palette run with the checks off.
- While a palette Undo waits for AutoCAD to run it, no chat's job may begin: the chat is told "The
  modeller is undoing a Heron change from the Heron palette right now. Try again in a moment." (at
  most one minute), so the UNDO can never land inside another job (#138).
- An Undo that AutoCAD has not started within 30 s (a command or a box in the way) is given up, and
  the line says so; a job whose end never reached the plug-in stops blocking Select, Zoom and Undo
  after 20 minutes without a sign of life from it.
