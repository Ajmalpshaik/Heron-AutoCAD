# Changelog

What each version of Heron brings, newest first, in plain words. The long technical text of the older ones is in
[docs/history](docs/history/), linked under each version.

| Version | Date | In one line |
|---|---|---|
| [Unreleased](#unreleased) | not out yet | Nothing yet |
| [1.11.0](#1110---2026-12-28---several-autocads-long-jobs-and-an-undo-that-leaves-your-work-alone) | 2026-12-28 | Several AutoCADs at once, long prepared jobs, better finding, and an undo that leaves your work alone |
| [1.10.0](#1100---2026-12-13---a-build-for-autocad-2020-and-safer-batches) | 2026-12-13 | A build for AutoCAD 2020, and safer batches |
| [1.9.2](#192---2026-12-03---wipeouts-flat-views-and-sections-work-again) | 2026-12-03 | Wipeouts, flat views and sections work again |
| [1.9.1](#191---2026-12-01---the-same-tools-as-190) | 2026-12-01 | The same tools as 1.9.0 |
| [1.9.0](#190---2026-11-24---faster-on-big-drawings-safer-undo) | 2026-11-24 | Faster on big drawings, safer undo |
| [1.8.1](#181---2026-11-22---the-setup-finds-the-claude-app) | 2026-11-22 | The setup finds the Claude app |
| [1.8.0](#180---2026-11-22---the-first-release-on-github) | 2026-11-22 | The first release on GitHub |
| [Older](#before-the-first-github-release) | to 2026-10-26 | Before the first release on GitHub |

**To update from any older version,** run the newest setup once, with AutoCAD and Claude closed. You need none of the versions in between:
[how to update](docs/INSTALL.md#8-update).

> [!IMPORTANT]
> **Three things do not work in 1.8.0 to 1.10.0.** **AutoCAD can close by itself** when a drawing is saved and closed at once: wait a few
> seconds between the two (#439). **Check for a newer Heron** says that no release is out: look at the
> [releases page](https://github.com/Ajmalpshaik/Heron-AutoCAD/releases) yourself, once. **Run** in the Heron palette fails: ask Claude to run the
> saved command. All three work from 1.11.0 on (#439, #374, #373): update once.

- **A release has two numbers.** The plug-in inside AutoCAD and the server for the chat are counted separately. A release is named after its plug-in.
- **Not run in AutoCAD** means that only offline tests passed. What has been checked since, and in which AutoCAD, is in
  [NEEDS-CHECKING](docs/NEEDS-CHECKING.md).

## Unreleased

Nothing yet.

## 1.11.0 - 2026-12-28 - Several AutoCADs, long jobs, and an undo that leaves your work alone

Plug-in 1.11.0, server 1.13.0. **Install both together: the setup does that** ([how to update](docs/INSTALL.md#8-update)).
**[plug-in]** = the part inside AutoCAD does this. With an older plug-in, a job it cannot do says so.

**How far it was checked.** In AutoCAD 2027 only, on one PC. Of the 1069 live checks 768 passed, 1 fails (CM12, AutoCAD's own doing), and **291 have never
been run**. The builds for AutoCAD 2020 to 2026 are made and tested without AutoCAD. A line that does not say "seen working" may be tested without
AutoCAD only: which check passed is in [NEEDS-CHECKING](docs/NEEDS-CHECKING.md), groups BO to CO for this release.

**Known and not solved:**
- `autocad_publish_pdf` with `include_model` can leave out of the *Model* page what was drawn last (#486). The answer says so. `autocad_export` makes that PDF right.
- AutoCAD ended by itself once, inside its own PDF publisher (#487). About 40 more PDFs did not bring it back, and the cause is not known. Save before you publish.

**Look at these before you update:** the first list under [Changed](#changed) says where Heron now stops, or leaves something alone, and used to go on.

### In short

- **Several AutoCADs** open at once: name the one you mean, by its year and its drawing.
- **A long prepared job** plays from a file, in parts, and goes on where it stopped.
- **"Undo that" leaves your own work alone**, as far as Heron can see it. It is refused more often: use Ctrl+Z then.
- **Finding is better:** text in labels, tables, dimensions and blocks, and Ø, ° and ± as you see them.
- **Changed without drawing again:** a viewport already on a sheet, and a light already in the model.
- **Run in the palette, and the check for a newer Heron, work** in an installed Heron.
- **A misspelt option is refused**, no longer ignored. An old saved command with one now stops and says so.

### Added

**Make this my default (Settings)**
- The five switches can start as you set them, at every AutoCAD start and without asking (#444) **[plug-in]**. Windows asks once for
  permission when you save it. Without a saved default the safe start stays: the padlocks off. How to:
  [Keep your switches for every start](docs/guides/buttons-and-padlocks.md#keep-your-switches-for-every-start).

**New tools (4; Heron now has 204)**
- `autocad_play_steps`: plays a long prepared job from a file, in parts, and carries on where it stopped. It
  stops at the first step that did not go right, and says which one (#313).
- `autocad_change_viewport`: moves, resizes, rescales, turns or re-aims a viewport already on a sheet (#342)
  **[plug-in]**.
- `autocad_change_light`: changes the brightness, colour, aim, place or shadows of a light that is already there
  (#325) **[plug-in]**.
- `autocad_set_render_quality`: `draft`, `good` or `best`, or your own levels or minutes. You still press
  Render yourself (#331).

**Several AutoCADs and several chats**
- Two or three AutoCADs open at once: each one can be chosen, named by its year and its drawing (#346)
  **[plug-in]**. With an older plug-in, the second AutoCAD needs a saved drawing open.
- A chat can let go of an AutoCAD itself: `autocad_use_autocad(release=true)` (#343) **[plug-in]**.

**Seeing and finding**
- `autocad_show(layout=...)` opens a sheet tab; no padlock is needed (#318).
- `autocad_list_blocks(contents=...)` says what a block is made of (#324).
- `autocad_find_text` can look on one layer, use wildcards, and give the next page of a long answer (#311).
- `autocad_list_entities(compact=true)` gives one short line for each object (#304).
- `autocad_list_layers` takes a `name` filter and shows each layer's material (#314, #323).
- `autocad_list_lights` also gives where a light aims, its shadows and its colour (#326) **[plug-in]**.
- `autocad_status` says in `versions` whether the plug-in and the server came in one release (#306).
- `autocad_find_text` also looks in multileaders, table cells and the typed words of a dimension, and says when a
  block holds the word. `in_blocks=true` lists those (#388).
- `autocad_list_entities` takes a class name from an answer, such as `AecDbDuct`, as the type (#388).
- `autocad_measure` says how many circles, ellipses and splines are not in the length (#388), and
  `autocad_count_text` says which texts it did not count (#408).

**Drawing and changing**
- `autocad_find_replace_text(in_blocks=true)` also changes text drawn inside blocks (#341).
- `autocad_delete_entities` can erase by a rule (layer, type, text or block name). It counts first and erases
  only when you agree to that count (#305).
- `autocad_create_layer(material=...)` puts a render material on a layer (#323).
- `autocad_add_table` sets the alignment of each column, and the cell margins (#317).
- `autocad_section_plane` can give big cut faces a pattern instead of a solid black fill: `large_cut_area` with
  `large_cut_scale` (#298) **[plug-in]**.

### Changed

**Heron now stops, or leaves something alone, where it used to go on**
- **"Undo that" is refused more often. Use Ctrl+Z then, and do not ask again.** Refused when Heron is not sure that
  only its own last change would go: after your own work, after a setting, an audit, a save or another file job, and
  after one refusal (until Heron's next change). With Ask to Keep off also after a zoom, and after a job of several
  steps (#397, #398, #417).
- **After you stop a call in the chat, the next one may say that a question is still open.** Answer the question in
  AutoCAD; then the chat can go on (#396).
- **A saved command or a sequence stops at a step that did not finish**, such as a batch that drew only half. The next
  steps would build on what is missing. A step where only some objects failed (a locked layer) still goes on, and
  the answer and the palette name it (#370).
- **A layer with very many dimensions may not be deleted in one go.** Heron looks first for uses inside blocks, and stops
  at 5,000 objects (about 1,000 dimensions): it then refuses and erases nothing. Two ways on: erase the objects first
  with `autocad_delete_entities`, or merge the layer into another one with `autocad_merge_layers` (#402).
- **`autocad_place_title_block(replace_existing=true)` is refused when the old title block is on a locked layer.** Before,
  the new one was put on top of the old one (#384).
- **Flatten and break at blocks leave some objects alone, and name them.** Flatten does not move 3D polylines, solids,
  dimensions or tilted work (use AutoCAD's FLATTEN for those). Break at blocks leaves whole a line on another sheet, on
  a locked layer, on a tilted plane, or with a width that changes (#389, #390).
- **A wrong linetype, or a layer name AutoCAD cannot take, is refused before anything is drawn** (#402).
- **A played job asks when the drawing has another name than before**, so it is not drawn twice after a Save As (#370).
- **`autocad_find_text` is slower in big drawings**, since it now looks in more places. The answer says what was not
  searched (#388).
- **In a batch with `coords="ucs"`, a height in the corners of a polyline, rectangle or hatch is not used**, as in world
  coordinates. Use `elevation`. The answer says so (#393).

**Other changes**
- **A wrong option is refused, not ignored.** A call with a parameter the tool does not have is REFUSED, with "Did you
  mean ...", and nothing is sent. Before, it ran without that option (#314). **An old saved command or prepared step
  with a wrong option now stops and says so.**
- **A saved command or a sequence says which step only looked.** Some tools only say what they would do until
  `confirm=true` is given (delete, detach or bind an xref, overkill, delete or merge a layer). Such a step was counted
  as done; now it is not, and the answer and the palette name it. The steps after it still run (#421).
- **`autocad_saved_command` says when you gave it something it does not use**, such as new steps with a run (#421).
- **A name that is not used inside a list is told.** The work is still done, and `not_used` says what was left out,
  such as a `linetype` on a line in a batch (#366).
- **The first line of an answer names what changed and what was erased**, not only how many (#310, #338)
  **[plug-in]**. It says "erased while this job ran", because AutoCAD does not say who erased an object (#302).
- **A copied sheet keeps its own page setup** (#339), and its tab goes last, or where you ask with `after` or
  `position` (#340).
- **A chat that was closed or killed lets go of AutoCAD at once**, no longer after 3 minutes. The refusal says how to
  free it, and a long job is not interrupted by another chat (#316, #343) **[plug-in]**.
- **The preview's size follows the shape of the drawing**, so a landscape sheet is no longer half blank (#315).
- **Close-ups of a small preview come in less than half the time** (#344, D-200). They are cut from one plot instead of plotted one by one: about
  6 seconds instead of 14. Seen in AutoCAD 2027. At the usual size it needs a bigger paper size in the PNG plotter
  ([how to add it](docs/05-known-limits.md)).
- **The Settings window** opens where you left it, always whole on the screen, and works from the keyboard. A
  padlock that is on but does nothing because Changes is off shows amber, not red. It remembers its place only:
  the padlocks still start off (#353) **[plug-in]**.
- **A drawing Heron opened itself is ready to work in.** It no longer asks for `autocad_status` first (#309).
- **Long lists come in pages** that fit the chat, with `next_offset` for the next page (#304, #311).
- **Quiet answers are quieter:** the same tip is said once, while warnings and failures are kept (#332).
- **`autocad_gaps` gives a real reason** where it used to say "other" (#307), and counts AutoLISP errors and
  time-outs as failures (#359).
- **The documents are easier to read:** steps first, seven short [guides](docs/README.md), and a [help page](docs/TROUBLESHOOTING.md) with
  a table of messages. The [tool catalogue](docs/TOOL-CATALOGUE.md) is a short list now, with a page for each group.
  Every page says first what it is for and where to look. The old long texts are kept word for word in
  [docs/history](docs/README.md#old-texts).
- **The tool pages say which release first had the plug-in part of a tool.** They said 1.10.0 for every one.

### Fixed

**From the second live run (AutoCAD 2027, 2026-12-27)**
- **AutoCAD no longer waits for your Esc** when a command from the chat lacks an answer, or AutoLISP asks for a click: Heron ends it after a few
  seconds and says which one. Work that takes long is left alone. Seen working in AutoCAD 2027 (#468, D-210).
- **Views without the typed `-VIEW`:** `autocad_save_view(from_screen=true)` takes a name with spaces, and `autocad_zoom(mode='view')` goes back to a
  saved view, a camera view too. Seen working in AutoCAD 2027 (#468). Saving a camera view or a turned view from the screen **[plug-in]**.
- `autocad_send_command` takes `_.-LAYER` and the like: with the dot it was refused as the form that opens a box (#468).
- **AutoCAD no longer ends by itself when a drawing is saved and closed at once** (#439) **[plug-in]**. Seen working there: ten
  drawings in a row.
- "Undo that" after setting the sun says that it is undone. It said OUTCOME UNKNOWN, though the sun was back **[plug-in]**. Seen working there.
- A scale that cannot be set because a sheet is in front says so. Not run in AutoCAD.
- **Nothing is drawn in the wrong drawing when you click another one while Heron works** (D-197). One step of a job could land
  there. Now the job stops and names both drawings. Seen working there.
- **A picture of a window, taken while you look at the drawing in 3D, leaves your view as it was.** The zoom, and in perspective the camera,
  came back different, and nothing said so (D-196). Seen working there.
- **Labels work in an annotative dimension style.** They failed, and left the text and a line behind. Seen working there.
- **One Ctrl+Z takes back new text inside blocks, a draw order or a light change.** It took two, and the first seemed to do nothing. Seen working
  there for text in blocks.
- The Settings window's place is remembered as soon as you let go of it, not only when you close it **[plug-in]**. Seen working there.
- **Binding an xref keeps its layers apart, inserting it merges them** (#456). Up to 1.10.0 it was the wrong way round: `bind` merged
  them. Seen working there.
- **A double line has the width you ask for** (`autocad_draw_multiline`, #456). It was drawn 1 wide until AutoCAD updated it, and `top` or
  `bottom` stayed on the centre line. Seen working there.
- `autocad_add_wipeout` with `frames` really sets the frames (#456). AutoCAD refused it, and the answer said so. Seen working there.
- **A box AutoCAD opens during a job no longer stays open until you press OK** (#454) **[plug-in]**. Heron closes such boxes, but missed
  about one in five, and the job waited. Now it also looks for the box itself. Seen working there.
- **One long AutoLISP form no longer freezes AutoCAD** (#452). From about 1,540 characters, AutoCAD 2027 never came back. Heron now
  refuses a form over 1,450 and says to split it. It allowed 1,750. Seen working there.
- **A camera view has the lens you ask for, as AutoCAD measures it** **[plug-in]**. 24 mm came out as 21.5 to 26 mm, depending on the
  shape of the window. A view you saved before keeps its size: make it again with `replace=true`. Seen working there.
- **The sun can be set for India, Nepal, Iran and every other place on a half hour.** AutoCAD refused the time zone Heron gave, and
  nothing changed. Seen working there.
- **Walls can be made** (`autocad_add_polysolid`) **[plug-in]**. AutoCAD refused every path but a single LINE. An arc too tight for the
  wall is refused with the radius it needs. Seen working there.
- **The drawing can be placed on the map** (`autocad_geo_location`) **[plug-in]**. Every placement was refused. Without a coordinate
  system it now takes the UTM zone of the place, where a metre drawn is a metre on the ground. Seen working there.
- **A jogged section shows every leg** **[plug-in]**. Only the first cut was drawn, and an angled leg would have come out too short. Seen
  working there.
- **`autocad_save_view` with `replace=true` replaces a model view** **[plug-in]**. It was always refused. Seen working there.
- **A table can be linked to a cell range in Excel** **[plug-in]**. AutoCAD refused the link's name for its colon. The link is now called
  "Heron pumps Sheet1 A1-D6". Seen working there.
- **AutoCAD goes on answering after a boundary trace** (`autocad_trace_boundary`, #457). After a second trace it answered no program until
  somebody typed or clicked. Seen working there.
- **Placing a drawing on the map no longer leaves the sun somewhere else.** AutoCAD moved it by itself, and the answer said so. Seen
  working there.

- **A PDF of the extents holds what was drawn last** (`autocad_export`, and `autocad_save_drawing` before a publish, #486). AutoCAD plots the extents it worked out
  last, so new objects could be left out with nothing said. Seen working in AutoCAD 2027 for a sheet, and for model space in the export. **Not solved:**
  model space in `autocad_publish_pdf` with `include_model`, when its own page setup plots the extents. AutoCAD's publisher takes the extents it had before,
  whatever is done first. The answer now says so, and names `autocad_export`, which makes that PDF right.
- **Every sheet of a set is copied from its template** (`autocad_sheet_set`, `autocad_create_layout` with `copy_from`, #485). From the second copy on AutoCAD
  could refuse it ("NullObjectId"). Seen working in AutoCAD 2027.
- **Tidy takes lines without length too** (`autocad_tidy_entities`, `delete_empty`, #483). Only blank text went; a line or polyline of length 0 stayed. Seen
  working in AutoCAD 2027.
- **An offset goes to the side you ask for** (`autocad_offset_entities`, #481). A plus distance goes to the left of the way a line or polyline was drawn, and
  makes a closed outline bigger. Up to 1.10.0 a polyline went to the right, and an outline drawn clockwise got smaller. **If you turned the sign round for that,
  turn it back.** Seen working in AutoCAD 2027.
- `autocad_regen` leaves one empty undo step, not two. The help of `autocad_draw_ellipse` and `autocad_add_field_label` names the right inputs.
- A picture hatch that is all cut by its outline leaves no unused block behind **[plug-in]**. Seen in AutoCAD's console, not in AutoCAD itself.
- **A revision cloud bulges outward** (`autocad_add_revision_cloud`, #461). Up to 1.10.0 every cloud had its arcs curving inward. A cloud
  drawn before stays as it is: draw it again.
- **The text in a service linetype no longer touches the dash** (`autocad_create_linetype`, #462). Wide letters such as CHWS had too small a gap.
  A linetype made before keeps its gap: make it again with `replace=true`.
- **AutoCAD goes on answering after a publish to PDF** (#463). Sometimes it answered no program until somebody typed or clicked.
- **Ctrl+Z after an AutoLISP or typed command job no longer changes your settings** (#476). The first press took nothing back and left your running
  snaps off, or no file and attribute windows. Now one press takes the job. If yours are off: set your snaps in Drafting Settings, `FILEDIA` 1, `ATTDIA` 1.
- **A pack of a drawing with pictures has bare file names as saved paths** (`autocad_etransmit`, #478) **[plug-in]**. The drawings kept their old full paths, and the
  answer said they were rewritten. Seen working in AutoCAD 2027. The answer now names each drawing whose paths were not rewritten.
- **A PDF page comes in as lines** (`autocad_import_pdf`, #471, #475). AutoCAD 2027 refused every import. It is one Ctrl+Z, and in a turned UCS the page
  has the angle you ask for.
- **A link keeps its description** (`autocad_hyperlinks`, #473). Up to 1.10.0 it was always lost: set the link again to give it one.
- **Drawing on a sheet works when you are inside a viewport** (`autocad_batch_draw` with `space='paper'`, #470). It was refused.
- **A locked viewport keeps its scale** (#472). A zoom by Heron inside one changed it. Now `autocad_zoom` and `autocad_set_3d_view` say no there. `autocad_show`
  and the palette's Show select without zooming **[plug-in]**.
- **A sheet you turn to portrait or landscape turns on screen too** (`autocad_page_setup`, #475). It stayed the old way round until a regen.
- **A sheet's own printer sizes are read before the page is set up** (`autocad_page_setup`, #464). Right after a new sheet or a change of printer, a size
  the printer has was refused.
- A pack no longer calls a Windows font such as Arial missing (`autocad_etransmit`, #474).
- `autocad_xref_tree` counts a nested xref once. It was counted twice when AutoCAD lists it in the drawing too (#478).
- **A picture hatch stays inside an outline that is not a rectangle** (`autocad_super_hatch`, #477) **[plug-in]**. In an L-shaped room the pictures also showed in the
  missing corner, and the first column could plot black. With an older plug-in the answer says so.
- `autocad_add_viewport` without a place to look says so, and starts nothing. It said OUTCOME UNKNOWN (#474).
- The answer to a split of the screen says that Ctrl+Z does not take it back, and `autocad_delete_layer` says how to free a layer an erased array still holds (#474).
- **A refused hatch says "nothing was changed"** when that is so. It called it a half-done job.
- **An ordinate dimension no longer counts as lying on every other one** (`autocad_check_standards`, `autocad_checklist`, #466). It is left out of the
  overlap check, the answer says how many were, and calls the check "not decided".

**Found in the two live runs and fixed since** (D-192, D-198, D-199, D-201, D-205, D-206)
- **Associative arrays work: a grid, a ring and along a path** (`autocad_associative_array`, #465, D-208) **[plug-in]**. Every one was refused before,
  with nothing changed. Seen working in AutoCAD 2027.
- **A message with only an OK button no longer holds a job up** **[plug-in]** (#459, D-206). Heron could not close it, nor press Cancel or No on
  the newer Windows boxes.
- A refused table cell names the Excel sheet too: AutoCAD calls the cells of a linked table "locked". Seen working in AutoCAD 2027.
- One Ctrl+Z after turning a distant light takes the direction back too, as Heron reads it **[plug-in]**. Seen working in AutoCAD 2027.
- **Splitting the screen** (`autocad_tiled_viewports`): `one` really goes back to one, `three_left` and `three_right` are no longer the wrong way
  round, and a second split starts from the view you were looking at. The arrangements were seen right in AutoCAD 2027.
- **A sheet measured in inches gets its frame, title block and viewport in the right size.** Heron took the paper's millimetres for inches.
  Seen right in AutoCAD 2027 for the frame and the viewport.
- **A viewport on a sheet measured in inches has the scale you asked for** when the drawing is in millimetres (#421) **[plug-in]**. 1:50 came out
  25.4 times off. If you typed 1:1270 to get 1:50 there, type 1:50 now.
- **"A3" finds the A3 of a printer that calls it `psk:ISOA3`,** and never takes Super A3 or A3 Extra for it (#421) **[plug-in]**. Not run in AutoCAD.
- A job whose start was never answered no longer stays in AutoCAD for up to 20 minutes (#421) **[plug-in]**.
- **A new annotative dimension has the text and arrow size of its style on paper.** At 1:50 it was drawn 50 times too small. A style
  with its sizes in the model (DIMSCALE 1) keeps them, as before. One you made too small before with `annotative=true` stays small: draw it again. Seen working in AutoCAD 2027.
- A table without a title no longer has its first row merged into one cell.
- A distant light keeps its place, target and direction the same, so that undo can take the whole change back **[plug-in]**.
- A paper size that is refused names the printer the sheet really has, and how to change it.

**Install, update and the palette**
- A newer zip run over a setup install now also renews the setup's own `Install.ps1` and `CheckForUpdate.bat`, so the Start menu's update
  check and the uninstaller are the new ones. Before, the old ones stayed, and after 1.8.0 uninstalling could leave the entry of the
  Microsoft Store Claude app (#441).
- **Run** in the Heron palette works in an installed Heron. Up to 1.10.0 it worked only from the source folder (#373).
- **Check for a newer Heron** finds the newest release. 1.8.0 to 1.10.0 always say there is none: until you have updated
  once, look at the [releases page](https://github.com/Ajmalpshaik/Heron-AutoCAD/releases) yourself (#374).
- The example layer standard comes with an installed Heron (#375).
- With the zip, installing, going back and removing first look whether AutoCAD or Heron's server runs. If an install fails,
  everything is put back. No answer to the question no longer counts as a yes. Removing a setup install also removes the
  files of a newer zip put over it (#376).

**Found and fixed in the first live run (AutoCAD 2027, 2026-12-26), and seen working there**
- "Undo that" also works after Heron has only looked at the drawing since. AutoCAD keeps empty undo steps for a look, and
  one step back undid nothing while Heron said it was done. When Heron cannot tell, it says OUTCOME UNKNOWN (#397).
- A batch after AutoLISP, a command or an undo starts at once or after 3 seconds. It waited 15 to 75 seconds, or never came.
- The render quality can be set: AutoCAD refused every value (#331).
- The sun's azimuth and altitude are right. AutoCAD gave 30 and 60 for every date and place (#321).
- An AutoLISP error after a `(command ...)` is told as an error, no longer as done.
- A layer that held dimensions can be deleted with them (#379).
- Aligning texts that are in line already leaves no undo step (#263).

**Found in that run, fixed, and seen working there the same night**
- Setting a UCS works a second time in the same drawing, and far from the origin (site coordinates). Going back to world waits
  until AutoCAD has done it.
- A clash check gives the volume of each clash also when it does not draw them.
- Copying from another open drawing to a new place works. The copies came in, and then could not be moved. A copy that
  AutoCAD does not let move (a locked layer) is now named in the answer.
- A profile that lies flat in the plane of its route is refused with the way to stand it up. The message spoke of a "revolve".

**Found in that run and fixed since**
- **A view saved from two corners or from objects shows that area.** Up to now it had the right size, but the middle of the screen
  as its middle. Save such views again: `autocad_save_view` with `replace=true`. Seen working in AutoCAD 2027.
- When AutoCAD refuses the annotation scale, Heron says why: the scale is not in the drawing's own list, as in every drawing
  made from an inch template.

**Layers**
- Deleting layer M.DUCT no longer touches M-DUCT: `.` was read as a wildcard. The same for the object counts, the
  filters and the searches of the other tools (#379, #387, #388, #404).
- What stops a layer from going (locked, used inside a block) is looked for before anything is erased (#379).
- A refused layer is not left behind half made, nor is a linetype loaded for it (#380, #402).
- A refused change says AutoCAD's own reason, and names the locked layer. A mirror says which originals stayed (#381, #382, #402).

**Drawing, blocks and text**
- Flatten puts both ends of a line at the height, not only the first (#389).
- Break at blocks works only in the block's own space, keeps the height, and never leaves a line half cut (#390).
- Make block, blocks along a run and length labels go on the sheet you work on. The originals are erased only after
  the new block is in (#391).
- Find and replace changes the words you see, and keeps height, font and colour. What it could not change is in
  `not_replaced` (#392).
- A batch draws the same shapes with a UCS set as without one (#393).
- An old-style 2D polyline gives its right corners (#394).
- A linetype or hatch pattern written over an earlier one no longer spoils it when the write fails (#417).
- Find text and count text find Ø50, 45° and ±5 as you see them, also when the drawing holds them as `%%c50`, `45%%d`
  and `%%p5`. Count text says when one text is counted apart because its sign is written in two ways (#409).
- Clean MText keeps braces and backslashes that you see, and no longer stops at the first locked text (PR #405).

**Sheets and PDFs**
- A long PDF, or another long operation, is watched to its real end: the count and the box watch no longer stop while
  AutoCAD still works, and for a job that changes the drawing the guard on saving stays on too (#413 to #415)
  **[plug-in]**. A PDF is now waited for 30 minutes, not 5.
- A folder pack (eTransmit) that failed half-way is named as such, so you do not send it (#417).
- Publishing a PDF again with `overwrite=true` now really replaces it. Before, Heron could say "published" with the old file
  still there. If the PDF is open in a viewer, the new one is kept as `<name> (new).pdf` (#334) **[plug-in]**. With an
  older plug-in the server now says NOT published.
- A page setup with a window plot area works. When AutoCAD refuses a page setup, every sheet is put back (#335),
  also one that was named twice (#383). A sheet named twice gets one title block (#402).

**Finding and measuring**
- A dynamic block whose size or look was changed is found by its real name (#301).
- `3dsolid` and `multiline` are accepted as types (#312).
- A leader says where it points and which text is attached to it (#303, still open: see the live row BV3).
- The drawing's extents are measured, so an erased far-away object no longer counts (#308; needs plug-in 1.9.0 or newer).
- A layer's extents are those of model space, as the whole drawing's are.
- Find and replace says when matching text sits inside blocks and was not changed (#341). One text that
  AutoCAD refuses no longer loses the others.
- `entity_type` `polyline2d` and `polyline3d` are two different types; both used to find the same objects (#363).

**Pictures, lights and materials**
- A window preview taken while the screen shows a 3D view frames the right place (#299).
- An empty preview says whether nothing is drawn or it could not be measured (#345), and says that a preview does not
  show the light of a render (#329).
- `autocad_set_sun` gives the sun's angle after the change, not before it (#321). When the date is refused, the place is
  put back too (#385).
- Render exposure, the sun switch and the light switch no longer say DONE when AutoCAD took nothing (#402).
- A refused material says what the objects are and what to do (#322).

**Labels and blocks**
- A label's arrow always shows; when there is no room for one, the answer says so (#336).
- Importing one block, or blocks of one size, from another drawing works (#297).

**Undo, erasing and saving**
- A played job no longer reads from another drawing that you brought to the front while it runs. It stops there, so
  what it read there is not used on the wrong objects, and says which drawing to bring back (#421).
- "Bring them back" puts each object back in the drawing it was erased from, and says what could not come back
  (#358) **[plug-in]**.
- With two drawings open, "Undo the whole change", Discard and a dry run go back only in the drawing Heron changed.
  When another one is in front, nothing is undone and the answer says how to do it by hand (#369).
- Disconnecting in the middle of a job no longer leaves your own Ctrl+S blocked (#358) **[plug-in]**.
- Stopping a call in the chat (Esc or Stop) now ends its job: your own Ctrl+S and Plot work again and other chats can
  get in. A question that was open stays yours: press Discard late, and the work is still taken back (#396). With the
  new plug-in, a job it hears nothing of for 20 minutes is ended too, and the guard stays until AutoCAD is done when
  the chat's program closes **[plug-in]**.
- A call that waited behind a stopped one hears why after about 10 seconds (#419).
- "Undo that" no longer takes work you drew yourself when it is asked a second time. It looks whether what Heron made is
  really gone, and a job of several steps is no longer called undone after one step (#397).
- "Undo that" also sees a layer, style, layout or UCS you made or deleted, and another current layer or setting. It then
  leaves your work alone (#397, #416, #418).
- The new plug-in also sees a layer you only renamed, froze or recoloured, a page setup, a draw order, what you did while
  Heron was only reading, and another chat's job in between (#397, #416) **[plug-in]**. With 1.10.0 or older use Ctrl+Z
  after such work. A page setup applied inside the Plot box is not seen with any plug-in
  ([known limits](docs/05-known-limits.md#46-a-call-you-stop-in-the-chat-has-its-own-limits)).
- A save, a PDF or another file job that fails says whether a file may have been written, and never tells you to press
  Ctrl+Z for it. A save you stopped stays stopped (#417).
- After an unknown outcome there is one undo instruction, not two that disagree (#337, #386), and a refused undo says which
  job came after (#327).
- Trying out `autocad_saved_command` with `dry_run=true` no longer saves or deletes the command (#370).
- A played job stays in the drawing it began in, follows a Save As, and stops when you bring erased objects back (#370).

**Windows and palette**
- Turning Ask to Keep off while a job runs no longer keeps, unasked, what that job erased **[plug-in]**.
- If AutoCAD disconnects Heron before you press Cancel on its "Save changes?" box, Heron connects again by itself **[plug-in]**.
- Bridge Status says "Stopped" while Stop Heron now is on **[plug-in]**.
- Undo on the palette types nothing into a command you have open: it asks for Esc first **[plug-in]**.
- A saved command that is saved again in the chat gets a new form on the palette, no old values **[plug-in]**.
- A viewport on a locked layer is refused before the screen jumps to its sheet, and the layer is named **[plug-in]**.
- The banner is placed again after it opens, for an AutoCAD on a second screen with other scaling **[plug-in]**.
- The banner belongs to AutoCAD's window, as in Heron for Revit: at its top in the middle, moved and minimised with it **[plug-in]**.
- A look of the plug-in leaves no empty undo step any more, so your next Ctrl+Z does something **[plug-in]**.
- Listing the layer states of a drawing that has none gives an empty list, not an error **[plug-in]**.
- `autocad_etransmit` packs a read-only drawing with its paths rewritten, and leaves no copy in the temp folder.

**Connection and log**
- The first line says OUTCOME UNKNOWN, not REFUSED, when a job failed after it had begun to change layers, styles or
  settings, and when AutoLISP left a command open (#399).
- A new drawing is made once, also when AutoCAD is busy just after it (#398).
- An AutoCAD that Windows does not let Heron look at, such as one run as Administrator, is no longer taken for closed
  (#400).
- An AutoCAD that another chat is using is shown as connected and in use, not as missing (#306).
- When AutoCAD runs but does not answer, the message says so instead of "gone" (#328, still open: the cause is not known).
- Two AutoCADs no longer lose lines in the shared log (#358) **[plug-in]**.
- A step in a sequence with `"false"` in quotes is now taken as no (#313).

## 1.10.0 - 2026-12-13 - A build for AutoCAD 2020, and safer batches

Plug-in 1.10.0, server 1.12.0. **Install both together: the setup does that.** Nothing new in this release was run in AutoCAD when it came
out, and the build for AutoCAD 2020 has never been run at all (there was no PC with it).

- **New:** a build for AutoCAD 2020. PDF import still refuses 2020.
- **New:** `autocad_preview` can show any tab, not only the one on screen.
- **New:** `autocad_drawing_setup(new_layout_viewport=false)`: new sheets come without AutoCAD's own viewport.
- **Changed:** a batch, a shape or a revision cloud goes into model space unless you ask for the sheet. Before, it could land on the sheet you had
  just made.
- **Changed:** a full paper name works, such as `ISO_full_bleed_A1_(841.00_x_594.00_MM)`, as well as `ISO A1`.
- **Changed:** a table's answer gives its real size on the drawing.
- **Fixed:** hatching several separate outlines gives one hatch for each, and leaves the islands empty.
- **Fixed:** a new layer says DONE, not NOTHING CHANGED.
- **Fixed:** a batch that AutoCAD never started is called off and sent once more, never drawn twice.

[Full text of 1.10.0](docs/history/changelog-1.9-and-1.10.md#1100---2026-12-13---a-build-for-autocad-2020-the-fixes-from-the-live-run-of-2026-12-02)

## 1.9.2 - 2026-12-03 - Wipeouts, flat views and sections work again

Plug-in 1.9.2, server 1.11.1. **Install both together:** the new wipeout needs both. Checked in AutoCAD 2027 on 2026-12-03 with a test build:
the wipeout, and the rows AH14, AH22 and AH23. Two checks (G5 as a whole, and G6) were not run.

- **Fixed:** `autocad_add_wipeout` makes its wipeout. In a live run with 1.9.0 it made none, on every try.
- **Fixed:** `autocad_flatten_views` and `autocad_section_plane` no longer stop at "InvalidInput". If AutoCAD refuses a later step, the answer
  names it.

[Full text of 1.9.2](docs/history/changelog-1.9-and-1.10.md#192---2026-12-03---the-wipeout-and-flat-views--section-fixes)

## 1.9.1 - 2026-12-01 - The same tools as 1.9.0

Plug-in 1.9.1, server 1.11.0. The tools and the code are those of 1.9.0. Only the version number of the plug-in went up. You have 1.9.0? This one
gives you nothing new.

[Full text of 1.9.1](docs/history/changelog-1.9-and-1.10.md#191---2026-12-01---the-same-tools-as-190-released-again)

## 1.9.0 - 2026-11-24 - Faster on big drawings, safer undo

Plug-in 1.9.0, server 1.11.0, 200 tools. **Install both together: many of the changes need both.** Nothing new in this release was run in AutoCAD
when it came out. Wipeouts, flat views and sections fail in it: take 1.9.2 or newer.

- **New:** `autocad_lengthen` makes a line, an arc or a polyline longer or shorter.
- **New:** hidden lines in flat views, and a section line with jogs.
- **New:** overkill can tidy a polyline that goes back over itself.
- **Changed:** much faster on big drawings. Counts, lengths, texts, attributes, the standards check and the layer merge are done inside AutoCAD in
  one go. An older plug-in gives the same answer, slower.
- **Changed:** writing attributes and merging layers is all or nothing.
- **Changed:** join, explode, trim and break ask *"Keep the change, or undo the whole change?"*
- **Changed:** fillet and chamfer also work with arcs and the ends of polylines.
- **Changed:** eTransmit points the packed drawings at the files packed beside them.
- **Fixed:** a preview no longer shows the sheet small because of an object that was erased.
- **Fixed:** the palette's Undo stops at the job's own mark, and a job that changed nothing leaves no undo step.
- **Fixed:** a property that AutoCAD will not set is said at once, no longer after ten seconds as "busy".
- **Fixed:** a line break, a tab or Esc inside a name or a text can no longer run as a command.
- **Fixed:** a CSV with semicolons, as Excel saves it on many PCs, is read in its columns.
- **Fixed:** on a shared server, only your own AutoCAD stops the setup.

[Full text of 1.9.0](docs/history/changelog-1.9-and-1.10.md#190---2026-11-24---faster-reads-safer-undo-and-the-fixes-since-181)

## 1.8.1 - 2026-11-22 - The setup finds the Claude app

Plug-in 1.8.1, server 1.10.2. **You have 1.8.0 and only the Claude app on your PC?** Its setup could not connect Claude: run a newer setup.
Except for the setup, its changes were only tested offline when it came out.

- **New:** a fifth switch in Settings, **Ask before keeping erased objects**. It is on at every start. An office can make it start off.
- **Changed:** the setup never replaces an `autocad` entry that is already in Claude, and keeps a copy of each file it changes.
- **Changed:** the buttons in the palette's Activity show only where they can do something.
- **Fixed:** the setup finds Claude also when only the Claude app is installed (#233).
- **Fixed:** new viewports, sheets turned by 90 degrees, and tools that worked on another sheet than the one on screen.

[Full text of 1.8.1](docs/history/changelog-1.8.md#181---2026-11-22---the-setup-connects-the-claude-app-233)

## 1.8.0 - 2026-11-22 - The first release on GitHub

Plug-in 1.8.0, server 1.10.1, 199 tools (1.6.0 had 107). It came out as a pre-release and was made a full release the same day. Much of it was
not checked in AutoCAD, and nothing at all in AutoCAD 2021 to 2026. The files are not code-signed.

Two things in it do not work: see the [note on top](#changelog).

- **Install:** a setup program for your own Windows user, with no administrator password, removed from Windows Settings > Apps. Or a zip.
- **Safety:** the padlocks are off at every AutoCAD start and are kept in no file. AutoCAD always starts disconnected. An office can hold a padlock
  off. *Stop Heron now*. A command or AutoLISP can no longer save or plot by the back door. Heron asks after it erased something.
- **Answers:** every change begins with DONE, NOTHING CHANGED, REFUSED or OUTCOME UNKNOWN. A dry run for changes. "Undo that" for Heron's last
  change.
- **Looks:** the ribbon, the windows and the banner are like Heron AI for Revit, and there is a docked **Heron palette**.
- **Remembering:** answers for each project, check lists before an issue, saved commands, a Companion page, and *why* a job cannot run.
- **2D:** trim, extend, fillet, break, join, stretch, explode, splines, multilines, wipeouts, arrays, regions, groups. Drawing in your own UCS.
- **Layers, blocks and tables:** layer states, isolate, merge, an office layer standard, attributes to Excel and back, tables from Excel.
- **Sheets:** a whole drawing list made into sheets, clipped viewports, and one PDF of many sheets or drawings.
- **Files from others:** PDF import, underlays, overkill, eTransmit, and DXF or DWG files read with AutoCAD closed.
- **3D:** loft, fillet, shell, press-pull, duct runs, pipe spools, flat views, sections, surfaces, meshes.
- **Render set-up:** camera, sun, lights, materials. **Removed:** `autocad_render`. You press Render yourself.
- **Fixed:** a busy AutoCAD no longer gives a wrong answer, and many faults found in live drawing sessions.

[Full text of 1.8.0](docs/history/changelog-1.8.md#180---2026-11-22---the-first-github-release-a-pre-release)

---

## Before the first GitHub release

These versions were never a release on GitHub. Up to 1.6.0 the version is the server's.

| Version | What it brought | Full text |
|---|---|---|
| **1.6.0**, 2026-10-26 | 107 tools. Oval solids, sweep along a path, slicing, clash check, moving and turning in 3D. A tool can be asked for in plain words, tested on 67 sentences | [1.6.0](docs/history/changelog-1.0-to-1.6.md#160---2026-10-26---the-rest-of-3d-and-finding-a-tool-measured) |
| **1.5.0**, 2026-10-26 | No new tools. Every one of the 101 says when to use it, and when not | [1.5.0](docs/history/changelog-1.0-to-1.6.md#150---2026-10-26---every-tool-says-when-to-use-it) |
| **1.4.0**, 2026-10-26 | A script that checks tools in a real AutoCAD and writes down the result, and four job prompts | [1.4.0](docs/history/changelog-1.0-to-1.6.md#140---2026-10-26---the-live-checks-run-themselves-and-four-job-prompts) |
| **1.3.0**, 2026-10-26 | 24 shapes by name, runs of dimensions, multileaders, tables, revision clouds, the first 3D solids | [1.3.0](docs/history/changelog-1.0-to-1.6.md#130---2026-10-26---complex-geometry-annotation-and-3d) |
| **1.2.0**, 2026-10-26 | Working in your UCS, sheets with title blocks and scaled viewports, saved views, drawing settings, an import made into a shop drawing, several tools in one call | [1.2.0](docs/history/changelog-1.0-to-1.6.md#120---2026-10-26---sheets-coordinates-and-shop-drawings) |
| **1.1.0**, 2026-10-26 | The name **Heron AI for AutoCAD**, and the plug-in: ribbon, padlocks, banner, Keep or Discard. Take-off, text and label tools: 75 in all | [1.1.0](docs/history/changelog-1.0-to-1.6.md#110---2026-10-26---heron-ai-for-autocad) |
| 2026-10-19 to 2026-10-26 | The PDF export works in AutoCAD 2027, the first drawing packages, the repository made public | [from here on](docs/history/changelog-1.0-to-1.6.md#2026-10-26---repository-and-documentation) |
| **1.0.0**, 2026-08-25 | The first version, with 50 tools | [1.0.0](docs/history/changelog-1.0-to-1.6.md#100---2026-08-25) |
