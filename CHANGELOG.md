# Changelog

Newest first. Dates are when the change was made.

## Unreleased

In the code, in **no release yet**: an installed Heron (v1.10.0 or older) has none of this until the next
release is out and installed. **Tested offline only. Nothing below was run in AutoCAD**
([NEEDS-CHECKING](docs/NEEDS-CHECKING.md) groups BO to CL are NOT RUN).

**[plug-in]** = needs the plug-in of that next release too, not only the server. The other lines come with the
server. The setup brings both ([how to update](docs/INSTALL.md#8-update)). An older plug-in keeps working: a
job it cannot do says so.

### Added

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

### Fixed

**Install, update and the palette**
- **Run** in the Heron palette works in an installed Heron. Up to 1.10.0 it worked only from the source folder (#373).
- **Check for a newer Heron** finds the newest release. 1.8.0 to 1.10.0 always say there is none: until you have updated
  once, look at the [releases page](https://github.com/Ajmalpshaik/Heron-AutoCAD/releases) yourself (#374).
- The example layer standard comes with an installed Heron (#375).
- With the zip, installing, going back and removing first look whether AutoCAD or Heron's server runs. If an install fails,
  everything is put back. No answer to the question no longer counts as a yes. Removing a setup install also removes the
  files of a newer zip put over it (#376).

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
  what it read can never be used on the wrong objects (#421).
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

## 1.10.0 - 2026-12-13 - A build for AutoCAD 2020; the fixes from the live run of 2026-12-02

**Heron AI for AutoCAD plug-in 1.10.0, with server 1.12.0 inside.** Prepared for tag `v1.10.0` with
`HeronAutoCAD-1.10.0-setup.exe`, `HeronAutoCAD-1.10.0-win64.zip` and `checksums.txt`, built by
`release.yml` from the tagged code. The owner asked on 2026-12-13 for this release after the AutoCAD 2020
build. Both the plug-in and the server changed, so **install them together**. **Nothing in this release
was run in AutoCAD**: the 2020 build has never been run at all (no PC with AutoCAD 2020), and the D-157
and D-158 fixes were tested offline only. Not code-signed, by the owner's decision (#164).

**AutoCAD 2020 has a Heron build** ([D-159](docs/DECISIONS.md)): the plug-in is now built four ways.
The new one is for AutoCAD 2020 (.NET Framework 4.7, against Autodesk's 2020 reference), in
`Contents/R23` of the bundle; AutoCAD 2020 picks it by itself. It compiled with no change and the bridge
tests pass on it. **It has never been run in AutoCAD 2020: no PC with it (group BN in
[NEEDS-CHECKING](docs/NEEDS-CHECKING.md) is NO MACHINE).** PDF import still refuses 2020. AutoCAD 2019 is
not covered.

**A new layer says DONE** ([D-158](docs/DECISIONS.md)): `autocad_create_layer` answered NOTHING
CHANGED after making a layer, because the plug-in counts drawing objects and a layer is not one. A new
layer (also from `autocad_set_current_layer`) and the layer state `autocad_isolate_layers` saves or
deletes are now listed in `before_after`, and the first line names them: "DONE - layer M-DUCT created;
...". NOTHING CHANGED stays for a layer already exactly as asked. **Tested offline only; row BM1 in
[NEEDS-CHECKING](docs/NEEDS-CHECKING.md) is NOT RUN.**

**Fixes from the live run of 2026-12-02** ([D-157](docs/DECISIONS.md)): about 3,400 prepared steps
played on AutoCAD 2027 (plug-in 1.9.0, server 1.11.0) finished, but only with workarounds. These make
the workarounds unneeded. **Tested offline only; live rows BL1 to BL8 in
[NEEDS-CHECKING](docs/NEEDS-CHECKING.md) are NOT RUN.** BL4 and BL5 need the plug-in built from this
code.

- **A batch draws where it is told.** `autocad_batch_draw`, `autocad_make_shape` and
  `autocad_add_revision_cloud` take `space` (`model` by default, or `paper` for the sheet in front).
  After making a sheet, a batch used to land on that sheet at model coordinates, out of sight; now it
  goes into model space and the sheet is put back. The answer names the space and layout.
- **Hatching separate pieces works.** `autocad_add_hatch` with several separate closed outlines makes
  one hatch per piece, and an outline inside another is left empty as its island (found by point in
  polygon, so a piece in the gap of a U is not taken for an island). A hatch AutoCAD refuses is erased:
  no empty hatch on layer 0, and the answer says nothing was kept.
- **New sheets without AutoCAD's viewport, with Changes only.** `autocad_drawing_setup
  new_layout_viewport=false` sets LAYOUTCREATEVIEWPORT. `autocad_set_variable` (still Admin) takes a
  number as the value, not only text.
- **Full paper names.** `autocad_create_layout` and `autocad_page_setup` take the exact name, such as
  `ISO_full_bleed_A1_(841.00_x_594.00_MM)`, as well as `ISO A1` (server and plug-in).
- **A batch AutoCAD never starts is sent once more, safely.** If AutoCAD has not started a typed batch
  after 15 s, that try is called off (it can then never draw) and the batch is sent again; the answer
  says `retried`. The plug-in also wakes AutoCAD after typing.
- **Preview any tab.** `autocad_preview layout='Model'` (or a sheet's name) pictures that tab and puts the
  one on screen back; a window that misses everything gets `window_warning` instead of a silent blank.
- **Tables say their real size.** `autocad_add_table` answers with the table's `extents`, `width` and
  `height` as built (rows grow for wrapped text), and `grew` when they did.
- **A clearer refusal after AutoCAD restarts.** The "AutoCAD was started again" refusal names the drawing
  Heron checked and the one in front, and says to call `autocad_status`.

## 1.9.2 - 2026-12-03 - The wipeout and flat views / section fixes

**Heron AI for AutoCAD plug-in 1.9.2, with server 1.11.1 inside.** Prepared for tag `v1.9.2` with
`HeronAutoCAD-1.9.2-setup.exe`, `HeronAutoCAD-1.9.2-win64.zip` and `checksums.txt`, built by
`release.yml` from the tagged code. The owner asked on 2026-12-03 for this release after PR #293 was
merged. Both the plug-in and the server changed, so **install them together**: the new wipeout needs
both sides (an older plug-in answers "Update Heron so both sides match"). Not code-signed, by the
owner's decision (#164).

- **`autocad_add_wipeout` makes its wipeout again (#291, D-156).** Typing the WIPEOUT command made no
  wipeout on any try, so Heron's plug-in now makes it directly (new plug-in operation `add_wipeout`).
  Nothing is typed on the command line. Needs the plug-in from this change: an older one answers
  "Update Heron so both sides match".
- **`autocad_flatten_views` and `autocad_section_plane` no longer stop at "InvalidInput" (#292, D-156).**
  Heron tried to switch off the cut outline of a section plane, which AutoCAD does not allow; it no
  longer does. If AutoCAD refuses a later step, the answer now names that step.
- Run live on 2026-12-03, AutoCAD 2027, with a test build: AH14, AH22 and AH23 PASS, and the #291 outline made its wipeout. G5 as a whole and G6 are NOT RUN.

## 1.9.1 - 2026-12-01 - The same tools as 1.9.0, released again

**Heron AI for AutoCAD plug-in 1.9.1, with server 1.11.0 inside.** Prepared for tag `v1.9.1` with
`HeronAutoCAD-1.9.1-setup.exe`, `HeronAutoCAD-1.9.1-win64.zip` and `checksums.txt`, built by
`release.yml` from the tagged code. The owner asked on 2026-12-01 for a new release, marked Latest,
although 1.9.0 was already the newest. **It carries the same tools and the same code as 1.9.0:**
nothing a tool does changed. Since 1.9.0 only the session handover note changed on `main`; this
release moves the plug-in's version (`autocad/Directory.Build.props`) and the pages that name the
current release. The server stays 1.11.0 because nothing under `src/` changed (for 1.8.1 the server
moved only because its code had). **Everything in it is still tested offline only; none of it has
been run in AutoCAD: its live rows are NOT RUN.** Not code-signed, by the owner's decision (#164).
Install the plug-in and the server together, as for 1.9.0.

## 1.9.0 - 2026-11-24 - Faster reads, safer undo, and the fixes since 1.8.1

**Heron AI for AutoCAD plug-in 1.9.0, with server 1.11.0 inside.** Prepared for tag `v1.9.0` with
`HeronAutoCAD-1.9.0-setup.exe`, `HeronAutoCAD-1.9.0-win64.zip` and `checksums.txt`, built by
`release.yml` from the tagged code. It carries three waves of work merged after 1.8.1 (D-127 to D-154)
and the one new tool, `autocad_lengthen` (200 tools). **Everything in it is tested offline only; none
of it has been run in AutoCAD: its live rows are NOT RUN.** Not code-signed, by the owner's decision
(#164). Install the new plug-in with the new server: many of the changes need both.

What is new or fixed for a draftsman, in short:

- **Faster on big drawings.** Block counts and block lists, lengths and texts, block attributes (read
  and written), the standards check and the layer merge are done by the plug-in in one go inside
  AutoCAD, instead of one question per object. An older plug-in still gives the same answer, just
  slower. Attribute writes and the layer merge are all or nothing.
- **Previews show what is there.** A model or sheet preview no longer frames an object that was
  erased. This one needs the 1.9.0 plug-in: with an older one the preview is as before.
- **Undo you can trust.** Join, explode, trim, break and the other edits that replace objects ask
  "Keep the change, or undo the whole change?"; the palette's Undo stops at the job's own mark; a job
  that changed nothing leaves no undo step.
- **New and better tools.** `autocad_lengthen` (new); fillet and chamfer between lines, arcs and a
  polyline's end; overkill can tidy a polyline that goes back over itself; flat views can show
  hidden lines; a section line can jog; eTransmit points packed drawings at the files beside them;
  `autocad_set_attributes` reads a semicolon CSV.
- **Clear answers instead of "busy".** A property AutoCAD will not set, or one an object does not
  have, is said at once instead of after ten seconds as a busy AutoCAD.
- **Safer typing into AutoCAD.** Names, command text and AutoLISP text with a line break, tab or Esc
  in them are refused or made safe before they reach AutoCAD.
- **Palette and sheets.** The palette's Select and Zoom work again after a multileader style was made;
  sheet tabs, the paper scale and the status read are more robust.
- **Setup.** Only your own AutoCAD stops the setup; `checksums.txt` has plain line endings.

The entries below give each change in full.

- **The reads after 1.8.1 are named for plug-in 1.9.0 (2026-11-24, [D-155](docs/DECISIONS.md)).**
  `bridge.READS_1_9` holds `block_references`, `block_definitions`, `entity_lengths`, `entity_texts`,
  `block_attributes`, `entity_properties` and `layer_objects`, with `READS_1_9_SINCE = "1.9.0"`; the
  space filter (DXF 410) of the preview's extents read goes with them. `NEWER_READS` is empty again,
  for the next reads. The capability manifest and `docs/TOOL-CATALOGUE.md` now say "from plug-in
  1.9.0" for the tools that use them (the preview too), instead of no version. Nothing a tool does
  changed: a 1.8.x plug-in is still asked and says it does not have the read. The seven reads then
  go over COM with the same answer (D-114); the preview then frames EXTMIN/EXTMAX as before, which
  can still reach an erased object. Tested offline only.
- **A sheet's extents preview no longer frames an object that was erased (2026-11-23,
  [#281](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/281), [D-154](docs/DECISIONS.md)).** As D-151 did
  for model space: on a sheet layout `autocad_preview()` now asks the plug-in to measure what is on the sheet
  (DXF 410 with the sheet's name), leaving out the sheet's own overall viewport (the paper-space view, whose box
  is the screen, not the sheet); the floating viewports count. When that box is well inside PEXTMIN/PEXTMAX the
  picture is a window over it and `extents_note` says why. No plug-in, or one built before this change: as
  before. Needs the new plug-in. Tested offline only; live row AM9 NOT RUN (the runner measures it).
- **Reading a property an object does not have is answered at once, not as a lost connection (2026-11-23,
  [#280](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/280), [D-153](docs/DECISIONS.md)).** As D-149 did
  for sets: pywin32 gives "AutoCAD.AcDbLine.Radius" both when AutoCAD is busy and when the object has no such
  member, so a read of a line's Radius by mistake was asked again for ten seconds and came out as "Lost the COM
  connection". Only after a read has failed, the server now asks the object for the name: not there is a plain
  error at once naming it ("AutoCAD has no property or method 'Radius' on this object ... AutoCAD was not
  busy"); a busy AutoCAD is still asked again. `hasattr` and `getattr` defaults read it as "not there", as
  before. Server only. Tested offline only; live rows AL10 (the runner measures it) and AL11 NOT RUN.
- **Flat views can show hidden lines; a section line can jog (2026-11-23,
  [#171](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/171), [D-152](docs/DECISIONS.md)).**
  `autocad_flatten_views(hidden_lines=true)` also draws the hidden (obscured) lines, as FLATSHOT's "Obscured lines":
  the plug-in makes each view twice (hidden lines off, then on) and keeps what the second adds, dashed inside the
  view's block on their own layer (`hidden_layer`, default HIDDEN, made with the HIDDEN linetype if missing). A
  hidden edge right behind a visible one is not drawn twice. `autocad_section_plane(jogged=true)` takes the corners of
  a section line in plan (SECTIONPLANE's "Draw section"): each leg a vertical cut, laid beside the last at true size;
  a jog (a leg along the view) is not drawn, so an offset section reads as one straight section. A line that walks
  back across the view is refused. Both options are off by default, and then each tool asks the plug-in exactly
  what it asked before. The pure parts are in the bridge (`ObscuredLines`, `JoggedSection`). Needs the plug-in built
  from this change; an older one refuses a jogged line, and ignores hidden lines with a warning. Tested offline
  only; not tested in AutoCAD: live rows AH17-AH21 NOT RUN (the runner measures AH17, AH19, AH20 and AH21).

- **An extents preview no longer frames an object that was erased (2026-11-23,
  [#269](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/269), [D-151](docs/DECISIONS.md)).** AutoCAD shrinks
  EXTMIN/EXTMAX only on ZOOM Extents, so after an erase `autocad_preview()` could still reach the erased object
  and show the sheet small. In model space the preview now asks the plug-in to measure the objects themselves
  (its `entity_extents` filter takes the space, DXF 410); when that box is well inside EXTMIN/EXTMAX the picture
  is a window over it and `extents_note` says why. No plug-in, or an older one: as before. Needs the new
  plug-in. Tested offline only; live row AM8 NOT RUN (the runner measures it).
- **`autocad_etransmit` points the packed drawings at the files beside them (2026-11-23,
  [#160](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/160), [D-150](docs/DECISIONS.md)).** As eTransmit
  does, the xref, image and PDF / DWF / DGN underlay paths saved in the packed drawing and each packed xref
  drawing are set to the bare file name of the file in the pack. The new plug-in operation `retarget_pack_paths`
  does it in a copy opened as a side database, never in the drawing on screen: the original stays untouched.
  A name two files share, or a file that was missing, keeps its path; the answer (`paths`) and the report list
  every path set and kept. A plug-in without the operation packs as before and says so. Tested offline only;
  live rows AD14 and AD15 NOT RUN. Needs the new plug-in.
- **A property AutoCAD will not set is answered at once, not as a busy AutoCAD (2026-11-23,
  [#270](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/270), [D-149](docs/DECISIONS.md)).** pywin32 gives
  "Property '...' can not be set." both when AutoCAD is busy and when the object has no such property or turns
  the value down, so a real refusal was asked again for ten seconds and came out as "Outcome unknown: AutoCAD
  went busy" (that was #40). The server now asks the object itself: a property it does not have, or a value it
  refuses, is a plain error at once naming the property ("AutoCAD has no property 'CustomScale' on this
  object ... AutoCAD was not busy"); a busy AutoCAD is still asked again as before. Server only. Tested offline
  only; live rows AL8 (the runner measures it) and AL9 NOT RUN.
- **Attribute writes are one transaction in the plug-in: only the changed cells, all or none (2026-11-23,
  [#200](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/200), part of [#74](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/74),
  [D-148](docs/DECISIONS.md)).** After the plug-in has read the blocks (D-138), `autocad_set_attributes` and
  `autocad_apply_attribute_sheet` write their planned cells with the plug-in's new Change operation
  `write_attributes`: only the cells the modeller changed (D-69), every one in one transaction. A block gone, a tag
  gone or a cell AutoCAD will not take (a locked layer) now refuses the whole write with "Nothing was changed",
  where COM wrote the rest and listed the cell as failed. COM stays the fallback: a read over COM, an older plug-in,
  or a multiline, constant or field attribute the plug-in does not write yet. Tested offline only (both tools run
  both ways over one fake drawing, answers and attributes compared, and through the real gate); not tested in
  AutoCAD: live rows BK1-BK7 NOT RUN.
- **The layer merge is one transaction in the plug-in: all of it or none (2026-11-23,
  [#199](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/199), part of [#74](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/74),
  [D-147](docs/DECISIONS.md)).** `autocad_merge_layers` reads the objects on the old layers with the plug-in's new
  Read operation `layer_objects` (in the COM read's order, so the preview and counts are the same), then makes the
  merge with the new Change operation `merge_layers`: the planned objects moved and the empty old layers purged in
  one transaction. One object that will not move now refuses the whole merge with "Nothing was changed", where COM
  moved the rest and listed it as failed. COM stays the fallback for each half (an older plug-in, an answer it
  cannot read as COM's). The padlock, `confirm=true`, the one undo step and Keep or Discard are unchanged. New
  helper `_shared.faster_change`. Tested offline only (the merge run both ways over one fake drawing, answers and
  drawings compared, and through the real gate); not tested in AutoCAD: live rows BJ1-BJ7 NOT RUN.
- **`autocad_overkill(tidy_polylines=true)` tidies a polyline that goes back over itself (2026-11-23,
  [#159](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/159), [D-146](docs/DECISIONS.md)).** AutoCAD
  OVERKILL's "optimize segments within polylines": zero-length segments, a doubled stretch at a polyline's end
  and a zig-zag along one straight line or circle are listed under `rebuild` with the segments going, and the
  confirm (same `plan_id`, same undo step) sets that polyline's vertices and bulges again from vertices it
  already had. A spike part way along, an old-style 2D polyline and one whose width changes along it are left,
  with why. Off by default, so nothing changes for a call without it. Tested offline only; live row AD13 NOT RUN.
- **The standards check's objects are read by the plug-in in one go (2026-11-23,
  [#196](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/196), part of [#74](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/74),
  [D-145](docs/DECISIONS.md)).** `autocad_check_standards`' entity rules (nothing on layer 0, ByLayer colour and
  linetype, overlapping dimensions) ask the plug-in's new Read operation `entity_properties` for every object's
  handle, class, layer, colour, linetype and a dimension's box, instead of 5-6 COM round trips per object; the
  rules stay in Python and one loop reads COM objects and the plug-in's rows alike. COM stays the fallback: an
  older plug-in (1.8.0 and 1.8.1 do not have it), an answer it cannot read as COM's, or a true colour the colour
  rule needs. Over COM the check now reads colour and linetype only when a rule asks for them. Layers and the
  reference drawing compare stay COM's. Tested offline only (the check run both ways over one fake drawing and
  compared as text); not tested in AutoCAD: live rows BI1-BI5 NOT RUN.
- **Lengthen, and a fillet or chamfer between a line, an arc and a polyline's end (2026-11-23,
  [#154](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/154), [D-144](docs/DECISIONS.md)).** New tool
  `autocad_lengthen` makes a line, an arc or an open polyline longer or shorter at one end: by a distance
  (`delta`, negative shortens), to a `total` length or by a `percent`, at the end nearer `points` or `end`.
  An arc end runs on round its own circle; a shorter polyline is cut back over its corners, arcs kept.
  `autocad_fillet_chamfer` now takes a line and an arc, two arcs, or the ends of open polylines (each stays
  one polyline), meeting them as if they ran on; with two meeting points it names the other corner and
  `keep_points` choose. AutoCAD's CHAMFER takes no arc, so a chamfer to an arc is measured along the arc
  (the angle method is refused). Two lines answer as before. Worked out in `acad/edit2d.py`, written over
  COM, no plug-in change. 200 tools. Tested offline only; live rows BH1-BH11 NOT RUN (the runner measures
  BH1-BH9 in `tools/live_check_lengthen.py`).
- **A plug-in job that changed nothing leaves no undo step; the geographic location stays inside the
  job (2026-11-23, [#80](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/80),
  [#258](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/258), [D-143](docs/DECISIONS.md)).** Every plug-in
  operation's transaction is watched with AutoCAD's own events; one that opened, added or erased no object
  and changed no variable is aborted like a read instead of committed. A new geographic location that
  AutoCAD will not take into the job's transaction is taken off again and the job refused, instead of being
  left in the drawing outside it; if it cannot be taken off, the answer says it may still be there.
  `autocad_tiled_viewports` stays a View job (the reason is in D-143), with a test that its own undo step is
  counted after a change. The server's empty undo group is still open, as issue #263 (live row T7). Tested
  offline only; live rows AQ15-AQ17 NOT RUN. Needs the new plug-in.
- **`autocad_set_attributes(csv_path=...)` reads a semicolon CSV (2026-11-23,
  [#259](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/259)).** A CSV saved by Excel on a PC whose list
  separator is a semicolon was read as one column whose heading was the whole header line, so no row matched
  a block and nothing was written. It is now read as `autocad_table_from_excel` reads one: comma, semicolon or
  tab (`acad/attribute_sheet.csv_delimiter`), UTF-8 or else Excel's cp1252. Tested offline only.
- **The dialog watch's live rows get a way in, and the bundle leaves `.pdb` out on Linux too (2026-11-23,
  [#213](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/213), [#262](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/262),
  [D-142](docs/DECISIONS.md)).** Rows V1, V4, V6 and V7 of NEEDS-CHECKING group V typed OPEN, CLOSE and PURGE,
  which Heron refuses before sending, so no box could open. They now use AutoLISP's alert box through
  `autocad_run_lisp` with Admin on (the watch presses Esc; the box's title is read from the answer) and the
  runner measures them, each with a good and a bad recording; `DIALOG_COMMANDS` is not loosened. New helper
  `live_common.addin_log_lines()`. Not tested in AutoCAD: live rows V1, V4, V6, V7 NOT RUN. `build_plugin.py`
  ignored `*.pdb` with a case-sensitive pattern, so an upper-case `.PDB` was copied on Linux and
  `test_the_bundle_leaves_pdb_files_out` failed in cloud sessions; the ignore now ignores the letter case on every OS.
- **Sheet-tab and preview bugs (2026-11-23, [#39](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/39),
  [#40](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/40), [#41](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/41),
  [D-141](docs/DECISIONS.md)).** `autocad_create_layout` over COM no longer answers "Outcome unknown: AutoCAD
  went busy" for a sheet it made: the page setup set `CustomScale`, which a layout does not have
  (`SetCustomScale` now, also for the PDF export), and centred a layout plot, which AutoCAD refuses; the
  plot style table now gets written. `autocad_status` on a sheet tab reads the space and tab from TILEMODE
  and CTAB, says `viewport_active` when the sheet's viewport is active, and never fails on the caption or
  version; `space="paper"` draws on the sheet on screen even when COM's active layout lags it; a COM error
  in the gate's first look is an answer, not a bare "Exception occurred". `autocad_preview` of a whole
  sheet whose text cannot read in one picture adds the four close-ups by itself (`detail_added`;
  `detail=1` for one picture). Tested offline only; live rows D8, D20, D33 and AM7 NOT RUN.
- **Replace-shaped edits D-136 did not cover get the whole-change question (2026-11-23,
  [#255](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/255), [D-140](docs/DECISIONS.md)).** A join,
  explode, trim or break run as a step of `autocad_sequence` or a saved command makes the whole call a
  replace job: Heron's UNDO mark first, refused with none, and "Undo the whole change" takes back the whole
  sequence, not only the erased objects. `autocad_solid_boolean`, `autocad_associative_array`,
  `autocad_make_block` (in place of the objects) and `autocad_add_region` (with `erase_outlines`) are replace
  jobs too. The gate now gets each call's arguments from `tool_errors`. The runner gives each BG row its
  reason (a person answers the box). Tested offline only; live rows BG1-BG8 NOT RUN.
- **The live-check runner covers groups AU, AV, AW, AX, AZ, BA, BB, BC, BD, BE and BF, part 2 of
  [#222](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/222), which it closes (2026-11-23, follows [D-118](docs/DECISIONS.md)).**
  New files `tools/live_check_textsafety.py` (AW, BA, BF), `live_check_keepbox.py` (AV, AX, AZ, BC) and
  `live_check_plugin_reads.py` (AU, BB, BE) and `live_check_bugfixes.py` (BD), each with an offline test holding a good and a bad recording per
  check. 18 rows are measured: AW1-AW4, AW9, AW11-AW14, BA1, BA2, BF1, BF2, AV6, AZ6, BC13, BD4 and BD6. The other 70
  have their reason: the plug-in reads (AU, BB, BE) are compared with a second `--no-bridge` server, which the
  runner does not start; the palette, Keep and erase boxes, Ask to Keep on, UNDO off, the Options dialog, HERONSTOP
  and any command left open on purpose are a person's. AV6, AZ6 and BA2 need the Model tab in front and say "not
  run this time" with a sheet in front (the runner never switches tab). With part 1 every group of the register
  on main except the older A, B, C, G-L and S is the runner's (245 measured, 334 with a reason). `tests/test_live_check_render.py` also gets the recordings for AE2's `-VIEW _Restore` path (S11), good and bad. No rule is new
  (no D-135), no tool changed. **Run only against recorded answers, never in AutoCAD.**
- **Tool bugs found by the live-check runner, settled (2026-11-23, [#218](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/218),
  [D-137](docs/DECISIONS.md)).** A super hatch refused after attaching its xref no longer raises the
  keep-erased box (a table record made and erased in one job is no erase, in the plug-in's count).
  `autocad_preview` skips close-ups of a window in a 3D view or a turned UCS, as D-102 said.
  `autocad_table_from_excel` reads a semicolon CSV from a European Excel in its columns (one separator
  helper, shared with the attribute sheet). `autocad_copy_from_drawing` refuses a handle that names no
  drawn object in the source and names each source object's type and layer (`source_objects`).
  `autocad_super_hatch` checks its layer name before anything is sent. Three were not bugs (the
  dimension run, the table-link answer, a line's flatness), said in D-137. Six register rows reworded.
  Tested offline only; live rows BD1-BD6 NOT RUN.
- **Gate test order ([#254](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/254)).** `gate.reset()`
  forgets why the last job had no UNDO mark, so `tests/test_answers.py` then `tests/test_gate.py` pass in
  either order.
- **The live-check runner covers groups AF, AI, AK, AR, AT and AY, part 1 of
  [#222](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/222) (2026-11-23, follows [D-118](docs/DECISIONS.md)).**
  New files `tools/live_check_sheets.py` (AF), `live_check_drawtools.py` (AI), `live_check_solids.py` (AR),
  `live_check_standards.py` (AT) and `live_check_setup.py` (AK, AY), each with an offline test holding a good and
  a bad recording per check. 28 rows are measured from the tools' own answers (AF2, AF4; AI1-AI6, AI8,
  AI10-AI13; AR1-AR11; AT3, AT5, AT7, AT8) and the other 51 have their reason: the setup program, the
  installer on a shared server, anything that erases or needs Ask to Keep on, a plug-in older than the change,
  the office standard's own file, or a look at the screen. AT5 and AT7 run only on a PC with no office layer
  standard and are said as not run this time on one that has it. No rule is new (no D-135), no tool changed.
  **Run only against recorded answers, never in AutoCAD.**
- **A layer, style, block, view or other table name with a line break, tab or Esc in it is refused
  (2026-11-23, [#249](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/249), [D-139](docs/DECISIONS.md)).**
  `validate_name` now refuses any control character, on the name as given (before the ends are
  stripped), with the same plain sentence D-133 uses for a view name. Every caller was read; none
  needed a change. Tested offline only; live rows BF1-BF2 NOT RUN.
- **Block attributes read by the plug-in in one go (2026-11-23, [#198](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/198),
  [D-138](docs/DECISIONS.md)).** `autocad_extract_attributes`, `autocad_export_attribute_sheet` and the
  reads of `autocad_set_attributes` and `autocad_apply_attribute_sheet` ask the plug-in's new Read
  operation `block_attributes` instead of 7-9 COM round trips per block reference plus 2 per attribute.
  The server reads the plug-in's facts with the same loop it reads COM with (real name, block name
  matched without case, the layout each block is on, attributes in their own order). The writes stay
  COM's: only the changed blocks are looked up, by handle (#200 moves the writes). COM stays the
  fallback, with the same answer: plug-ins 1.8.0 and 1.8.1 do not have the operation, and a multiline or
  constant attribute, or attributes that do not match the block's definition, on a block the tool would
  read sends the whole read to COM. **Tested offline only** (`tests/test_plugin_attribute_reads.py` runs
  all four tools both ways over one fake drawing and compares the text; `BlockAttributeFactsTests.cs`
  the plug-in side). Live rows BE1-BE10 NOT RUN.
- **Join, explode, and a trimmed or broken circle undo the whole change unless kept; isolating an xref
  layer; destructive flags; a busy width read (2026-11-23, [#208](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/208),
  [#212](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/212), [D-136](docs/DECISIONS.md)).**
  Tested offline only: the live rows (NEEDS-CHECKING Group BC) are NOT RUN.
  - #208, Ajmal's choice: for `autocad_join_curves`, `autocad_explode`, `autocad_trim_extend` and
    `autocad_break_curve` the erase question asks "Keep the change, or undo the whole change?". Enter,
    Esc, closing it or no answer puts the drawing back exactly as it was before the tool ran (UNDO Back
    to Heron's mark, as Discard and `autocad_undo_last` do), so the old and the new shape are never left
    on top of each other, and the chat is told it was undone. These four tools now always get Heron's
    UNDO mark, and are refused before anything is sent when it cannot be put down (UNDO off). Every
    other tool's erase question is unchanged.
  - #212: isolating only xref layers never tries to make one current (`others='off'` leaves the current
    layer alone; `others='freeze'` is refused before HERON-ISOLATE is saved); trim, break and join are
    flagged destructive; `_width` lets any retryable error up instead of "width changes along it"; a
    `autocad_layer_states` example became a "Don't use when".
  - The Keep question's zoom counts as an undo step after the job only when it really zoomed, for the
    palette's Undo and for `autocad_undo_last` (refines D-130).

- **Lengths and texts read by the plug-in in one go (2026-11-23, [#195](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/195),
  [#197](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/197), [D-134](docs/DECISIONS.md)).**
  `autocad_total_length` and `autocad_measure(layer=...)` ask the plug-in's new Read operation
  `entity_lengths`, and `autocad_count_text` and `autocad_find_text` ask `entity_texts`, instead of
  7-10 COM round trips per curve and 2 per text (3 + 2 per attribute per block). The server reads the
  plug-in's facts with the same code it reads COM with, keeping only what COM gives for each class (a
  full ellipse still has no area in the take-off, a circle still adds no length in `measure`); splines
  and ellipses are still measured by the server from their definitions, and mtext keeps its formatting
  codes. COM stays the fallback, with the same answer: plug-ins 1.8.0 and 1.8.1 do not have these
  operations, and a class, number or attribute the server is not sure of sends the whole read to COM.
  **Tested offline only** (`tests/test_plugin_length_text_reads.py` runs all four tools both ways over
  one fake drawing and compares the text; `EntityFactsTests.cs` the plug-in side). Live rows BB1-BB10
  NOT RUN.
- **A view name with a line break or Esc in it is refused, and run_lisp's named box answers "busy" when
  AutoCAD was only busy (2026-11-23, [#242](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/242),
  [#210](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/210), [D-133](docs/DECISIONS.md)).**
  Tested offline only: the live rows (NEEDS-CHECKING Group BA) are NOT RUN.
  - #242: every tool that types text at the command line was read. Only `autocad_save_view` with
    `from_screen=true` typed a caller's string (the view name) with no check; a newline, Esc or tab in it
    is now refused in plain words before anything is typed or any old view is deleted (the same refusal
    applies to the corners and handles path, where a control character was never a valid name). The other paths
    (wipeout, dimension break, UCS, viewport by MVIEW, visual style) type only numbers, hex handles or
    fixed words; tests prove it. The check is one shared helper in `acad/lisp.py`, the same definition of
    "control character" as the AutoLISP side (D-129).
  - #210: a busy retry of `autocad_run_lisp` with `expect_box` no longer asks the plug-in for the named
    button a second time, so the chat gets the busy answer instead of "once per job". After HERONSTOP the
    plug-in now refuses `expect_dialog` too, as it does begin, send_quiet and run. The plug-in changed:
    rebuild and reinstall it for the second part.

- **The palette's Select and Zoom work again when a job made a multileader style's arrow block (2026-11-23,
  [#234](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/234), [D-132](docs/DECISIONS.md)).**
  Tested offline only: the live rows (NEEDS-CHECKING Group AZ, and X25) are NOT RUN. The plug-in changed.
  - Only drawing objects in the space in front are selected and zoomed to. An object inside a block
    definition (such as the arrow block AutoCAD adds for a multileader style), on another layout or the
    Model tab, or not a drawing object at all is left out, and the palette says how many and why ("3 could
    not be selected: ..."). With none selectable it says so; it never fails the click.
  - `autocad_show` answers `shown` as what is really selected, and lists the rest in `not_selectable` with
    a reason. It isolates only when something is selected.
  - The Keep or Discard question says objects are selected only when they are. Before, the same fault
    could end the question's work, and the job was then discarded without the box showing (read from
    the code).

- **A busy AutoCAD is proven not to be a wrong answer in the block, table, light and copy tools, and `autocad_save_view(replace=true)` no longer deletes a layout's view
  (2026-11-23, [#189](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/189),
  [#190](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/190), [D-128](docs/DECISIONS.md)).**
  Tested offline only: the live rows (NEEDS-CHECKING Group AV) are NOT RUN.
  - #189: D-100 had already made those `except` blocks let a busy refusal up. Each tool the issue lists
    (`autocad_sync_attributes`, `autocad_table_from_excel`, `autocad_set_table_cells`,
    `autocad_set_render_exposure`, `autocad_list_lights`, `autocad_copy_from_drawing`) now has a test with a
    stand-in drawing that refuses: it must end in "AutoCAD stayed busy" or "Outcome unknown", never in
    skipped inserts with success, cells in `not_set`, "did not answer for EXPVALUE", "no block called" or
    "has nothing with the handle". A refusal that is not busy keeps its old fallback.
  - #190: `autocad_save_view(replace=true)` refuses a layout's (sheet's) view of that name in plain words
    and never deletes it, for a window and for `from_screen`. A view counts as the Model tab's only when
    its `LayoutId` is the Model layout's `ObjectID`; if AutoCAD does not say (or says 0), it is refused too, with its own words.

- **The palette's Undo stops at the job's own UNDO mark, and three wrong answers are fixed (2026-11-23,
  [#206](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/206),
  [#209](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/209),
  [#244](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/244), [D-130](docs/DECISIONS.md)).**
  Tested offline only: the live rows (NEEDS-CHECKING Group AX) are NOT RUN.
  - The server tells the plug-in at the end of each job whether it really put its UNDO mark down. The
    palette's Undo goes back to the mark (`UNDO Back`) only then, and does one step (`UNDO 1`)
    otherwise. Before, it guessed from Ask to Keep. With AutoCAD in a command the server puts no mark
    down, so Back went past the job and took earlier work with it.
  - A busy AutoCAD while Heron reads UNDOCTL is never taken for "UNDO off". A Discard that cannot run
    gives the real reason: AutoCAD was in a command, UNDOCTL could not be read, or UNDO is off.
  - After the erase question brought objects back, the first line no longer says "erased". All back,
    and nothing else changed, is NOTHING CHANGED with a note; `heron_changes` and the activity list
    count only what is still erased.
  - After that restore, neither `autocad_undo_last` nor the palette's one-step Undo is offered: one step
    back would erase the objects again (#244). The same goes for a job asked Keep or Discard with no
    mark down: the question's zoom is the last step.
  - `autocad_undo_last` no longer says "undone" after undoing nothing. Before, a later job that put a
    mark down and wrote nothing could be the step it undid.
  - `autocad_gaps` no longer advises "try again" for an unknown outcome or a failed Discard. Doing the
    job again is what can do it twice.

- **Text sent to AutoLISP can no longer break out of its string, and a LISP error is answered at once
  (2026-11-23, [#207](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/207),
  [#157](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/157), [D-129](docs/DECISIONS.md)).**
  Tested offline only: the live rows (NEEDS-CHECKING Group AW) are NOT RUN.
  - Every control character in text that goes into an AutoLISP string (batch text, MTEXT, layer and
    style names, paths, PDF import) is written as an escape (`\n`, `\r`, `\t`, `\033`...), so an ESC
    or a line break in a text value can no longer end the string and run the rest as new input. NUL
    and the characters U+0080 to U+009F, U+2028 and U+2029 are refused with a plain message; accents,
    Arabic, Malayalam and other Unicode text pass as before. The code of `autocad_run_lisp` gets the
    same guard: a line break inside a string is an escape, a control character outside one is refused.
  - `autocad_run_lisp` runs the code inside `vl-catch-all-apply`, so a LISP error is answered at once
    with AutoCAD's own message in `lisp_error` and the piece number, instead of after the 10 s wait.
    The pieces after it are not sent. The first line is NOTHING CHANGED, or OUTCOME UNKNOWN when
    something was counted, never DONE. `autocad_import_pdf` reads the same marker.
  - A single form over 1,750 characters (it was 2,000) is refused: the wrapper grew by about 200
    characters and the text sent must stay no longer than before.
  - Not proven in AutoCAD: a `(command ...)` inside the new wrapper (AW4), and a routine's own `*error*`
    handler, which the catch bypasses (AW8).

- **Only your own AutoCAD stops the setup and `Install.bat` (2026-11-23,
  [#185](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/185), [D-131](docs/DECISIONS.md)).** On a
  shared server, a colleague's AutoCAD in their own Windows session no longer blocks your install,
  update or uninstall. Your own AutoCAD still does, in any of your sessions, connected or not. When
  Windows will not say who owns an `acad.exe`, Heron still refuses. Tested offline with made-up
  process lists; the live row on a real shared server (AY1) is NOT RUN.
- **Release polish (2026-11-23, [#232](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/232),
  [D-131](docs/DECISIONS.md)).** `checksums.txt` has LF line endings, so `sha256sum -c` works on Linux
  and macOS. The plug-in bundle no longer carries `.pdb` debug files; the release build and the
  setup check fail if one appears.
- **Block counts read by the plug-in in one go (2026-11-23, [#192](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/192),
  [#194](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/194), [D-127](docs/DECISIONS.md)).**
  `autocad_count_blocks` (with `include_nested` too) and `autocad_list_blocks` ask the plug-in's new
  Read operations `block_references` and `block_definitions` instead of a COM round trip per block,
  per dynamic property and per item inside each definition. COM stays the fallback, with the same
  answer: plug-ins 1.8.0 and 1.8.1 do not have these operations, so the tools read over COM there.
  Each dynamic property value goes with its type, so a whole-number distance is still `50.0`, not
  `50`, and a count by size does not split in two. **Tested offline only**
  (`tests/test_plugin_block_reads.py` runs both tools both ways over one fake drawing and compares
  the text; `BlockTallyTests.cs` the plug-in side). Live rows AU1-AU8 NOT RUN.

## 1.8.1 - 2026-11-22 - The setup connects the Claude app (#233)

**Heron AI for AutoCAD plug-in 1.8.1, with server 1.10.2 inside.** Tag `v1.8.1`, a full release
(GitHub's *Latest*, as the owner chose for 1.8.0), with `HeronAutoCAD-1.8.1-setup.exe`,
`HeronAutoCAD-1.8.1-win64.zip` and `checksums.txt`, built by `release.yml` from the tagged code.
It is made for [#233](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/233), and it also
carries the three changes merged after 1.8.0 (D-123, D-124 with the code fix for
[#234](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/234), D-125), so the release, `main`
and the package are one version. Those three are **tested offline only: their live rows are NOT
RUN.** Not code-signed (#164). Server 1.10.2 because `src/` changed (D-125).

- **The setup connects Claude when Claude is only the Claude desktop app (2026-11-22,
  [#233](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/233), [D-126](docs/DECISIONS.md)).**
  1.8.0's setup said `Claude Code: not found, skipped` and `Claude Desktop: not found, skipped` on
  such a PC. `Install.ps1 -Connect`, which the setup and `Install.bat` both run, now:
  - finds Claude Code also as `%USERPROFILE%\.local\bin\claude.exe` and as the copy the Claude app
    runs in its Code tab (`%LOCALAPPDATA%\Claude-Data\...\claude-code\...\claude.exe`), and adds
    the entry with that program's own `claude mcp add --scope user`; it says "connected" only
    after reading the entry back;
  - finds Claude Desktop's `claude_desktop_config.json` also in the Microsoft Store app's
    `%LOCALAPPDATA%\Claude-Data\<package>`, and skips the old `%APPDATA%\Claude` the app left;
  - **never replaces an `autocad` entry already there** (it names it), and its uninstall removes
    only an entry that starts Heron's installed server;
  - leaves Claude Desktop's file alone while the Claude app is open (the app rewrites it), and
    says to quit Claude and run it again;
  - saves each file as `<name>.heron-backup` just before it changes;
  - when nothing is found, prints the exact entry and where it goes;
  - takes `-DryRun` with `-Connect` or `-Disconnect`, to say what it would change.
  Offline: `tests/test_install_connect.py` runs the real script in Windows PowerShell 5.1 on
  made-up profiles (Store app only, `claude` on the PATH, nothing found, an entry already there,
  Claude open, dry run, uninstall), and `Check-Setup.ps1` runs the setup with a Store app folder
  in `release.yml`. Live rows AK13, AK15 and AK16 in NEEDS-CHECKING.
- **Sheets, preview and counts fixed after the SAC2 split AC set (2026-11-22, [D-125](docs/DECISIONS.md)).**
  Built and tested offline only; live rows AF19-AF24 are NOT RUN. The server part works after a
  server restart; the plug-in part needs a plug-in built from this change.
  - `autocad_add_viewport`: the plug-in no longer sets `StandardScale = CustomScale`, which AutoCAD
    refused with eInvalidInput on every viewport. Until that plug-in is installed, the server makes
    the viewport over COM when AutoCAD refuses the plug-in's (`made_by: "com"`, `plugin_note`).
  - `autocad_create_layout` and `autocad_page_setup`: a sheet's plot is no longer left turned 90
    degrees by the template, so an A1 landscape reads 841 x 594 with its frame and title block corner
    to match; `orientation` alone now turns the same sheet size round instead of being ignored; a
    turned sheet carries a note and one not the way round asked is warned.
  - `autocad_preview`, `autocad_export` and sheet tools with no layout named use the tab on screen
    (CTAB), not a stale COM active layout.
  - The plug-in no longer counts viewports AutoCAD changes itself while it switches tabs, so a
    `(setvar "CTAB" ...)` is not "1 erased" and brings no erase question.
  - `autocad_dimension_run`: `total` is the run end to end for every mode (it was 0 for an overall).
- **Activity palette: Select, Zoom and Undo only where they can act (2026-11-22, D-124).** A card
  for a save, an export, a refused job, a dry run or any job that made and changed nothing now has no buttons
  (before, a "Save Drawing ... made 0, changed 0, erased 0" card still offered all three). Select and
  Zoom show only when the job left objects to show; Undo only on Heron's newest change job that
  changed something. The remaining checks (drawing in front, a change since, UNDOCTL) still answer
  on the press. Rule in `PaletteRows.Buttons`, tested offline; live rows X26-X28 NOT RUN.
- **The erase question can be switched off (2026-11-22, Ajmal asked; [D-123](docs/DECISIONS.md)).**
  Settings has a fifth switch, **Ask before keeping erased objects** (command `HERONASKERASE`). ON,
  the default at every AutoCAD start, asks "Heron erased N objects: bring them back or keep them
  erased?" as before (D-50). OFF, what a Heron job erases stays erased with no box; turning it off
  asks first. It lives in this AutoCAD's memory only, like the padlocks (D-59): no file can turn it
  off. To have it **start off on every AutoCAD start**, the PC's administrator sets DWORD
  `AskBeforeErasing` = 0 under `HKLM\SOFTWARE\Policies\Heron\AutoCAD` (Ajmal's choice); a click in
  Settings still turns it on until AutoCAD restarts. The answer still counts what was erased, and its
  note says they were kept **without asking**, naming Settings or the administrator key, never that
  the modeller chose. The erase box now says where to switch it off. Offline: Bridge tests (both .NET
  builds) and `tests/test_gate.py`, `tests/test_padlocks_from_plugin.py`; live rows N9 to N14 in
  NEEDS-CHECKING are NOT RUN.

## 1.8.0 - 2026-11-22 - The first GitHub release (a pre-release)

**Heron AI for AutoCAD plug-in 1.8.0, with server 1.10.1 inside.** The first release on GitHub: a
**pre-release**, tag `v1.8.0`, with `HeronAutoCAD-1.8.0-setup.exe`, `HeronAutoCAD-1.8.0-win64.zip`
and `checksums.txt` (their SHA-256), built by `release.yml` on GitHub's Windows machine from the
tagged code. **Not yet checked in AutoCAD**: every live row not marked PASS in
[NEEDS-CHECKING](docs/NEEDS-CHECKING.md) is NOT RUN, and nothing at all was run in AutoCAD 2021 to
2026. **Not code-signed**, by the owner's decision (#164). Install it with
[docs/INSTALL.md](docs/INSTALL.md).

**2026-11-22:** made a full release (not a pre-release) on the owner's decision; same tag and files.

**Why 1.8.0.** The release workflow insists that the tag equals the plug-in's version
(`autocad/Directory.Build.props`), and names the zip and the setup after it. The plug-in was still
numbered 1.7.0 while its code had grown many new operations since: the faster reads
(`count_entities`, `entity_extents`, [13](docs/13-moving-tools-into-the-plug-in.md)) are
used by the server only from plug-in 1.8.0 (`READS_SINCE`, and a test insists the number is not
left between 1.7.0 and that), and an older plug-in refuses the newer tools. So the plug-in goes to
**1.8.0**. The server stays **1.10.1**: nothing in `src/` changed for this release.

- **Documentation made to match the code (2026-11-22).** New [docs/INSTALL.md](docs/INSTALL.md) for a
  modeller: requirements, the supported AutoCAD versions, where to download and how to check the
  SHA-256, install with the setup or the zip, connect Claude, first use (the `HERON` command, the
  Heron tab, padlocks off at start), the unsigned warnings and what to press, update, go back,
  uninstall. New [docs/TOOL-CATALOGUE.md](docs/TOOL-CATALOGUE.md): all **199** tools in plain words,
  grouped by job, each with the problem it solves, what to ask, the padlock it needs, the inputs, the
  result, the limits and its live-proof state. It is **made** by `tools/make_tool_catalogue.py` from
  the live tool list, `core/risk.py` and `tools/export_capabilities.py`; `tests/test_tool_catalogue.py`
  fails when a tool is missing from it or it is stale. README and SETUP now say what is real: the
  Heron button's drop-down (Bridge Status, Heron palette, Free this AutoCAD, Stop Heron now), the
  commands `HERONPALETTE` and `HERONSTOP`, AutoCAD 2021 to 2027 (SETUP said 2015+), and no personal
  folder path in an example.
- **Fixed: the update check could never see a release (found while preparing this one).**
  `CheckForUpdate.bat` and the Start menu's *Check for a newer Heron* asked GitHub for the "latest"
  release, which skips pre-releases, so for as long as every release is one it would say "no release
  has been published". It now reads the release list and takes the newest that is not a draft
  (`tools/release_files/Install.ps1`; `tests/test_installer.py`). Group AK row AK8 stays NOT RUN.
  *(Found 2026-12-26: this works only while there is one release. With two or more, 1.8.0 to 1.10.0 say there is
  none: look at the [releases page](https://github.com/Ajmalpshaik/Heron-AutoCAD/releases) yourself. Fixed for the next
  release, #374.)*


- **The office layer standard (2026-11-22, #70).** One new tool, **199** in all (with the other sessions' tools).
  `autocad_layer_standard` makes an empty CSV to fill from the office's layer list (layer, colour,
  linetype, lineweight, plot, description, the old names it replaces, required), imports it into
  `%LOCALAPPDATA%\Heron\autocad\standards\` on this PC (never into this repository), and says
  which standard is in force; it needs no AutoCAD. `autocad_check_standards(layer_standard=...)`
  checks every layer against it and `autocad_remap_layers(layer_standard=...)` moves objects off the
  old names onto its layers. A generic MEP example ships with Heron; `office` with no list loaded is
  checked against it and not decided, and a remap is refused ([D-120](docs/DECISIONS.md)). Live
  group AT NOT RUN. #70 stays open until the office's own list is imported.

- **A capability manifest for Heron AI's registry (2026-11-22, #75).** `tools/export_capabilities.py`
  writes `dist/capabilities.json`: every tool with its padlock, kind, `Use when` lines, inputs, what
  it needs of the plug-in (read from its own code, operations checked against the plug-in's list)
  and its proof state from NEEDS-CHECKING (PASS / PARTLY / NOT RUN / FAIL / NO ROW), so a registry
  can tell proven tools from unproven ones. Same file every time for the same code; every release
  zip carries it. `autocad_list_materials` is now marked read-only for MCP clients, as it only reads.
  No new tool, no runtime change, no live rows. How Heron AI would use this server, and what is
  still missing on its side: [14](docs/14-heron-ai-adapter.md) ([D-122](docs/DECISIONS.md)).

- **Pyramid, polysolid and the rest of SOLIDEDIT (2026-11-21, #182, #183, #184; part 3 of #119).**
  Five new tools done by the plug-in (**198** in all): `autocad_add_pyramid` (PYRAMID: 3 to 32
  sides, a point or a flat top, or a hopper; on the centre of its base, one side to the front),
  `autocad_add_polysolid` (POLYSOLID: a wall of a width and height along a flat path, centred,
  left, right, inside or outside), `autocad_edit_solid_faces` (offset, taper, move or delete faces,
  picked by a word or by number), `autocad_imprint_solid` and `autocad_separate_solid`. Eight new
  plug-in operations in their own files; the API has no polysolid call, so Heron builds the same
  wall from the path ([D-112](docs/DECISIONS.md), [D-113](docs/DECISIONS.md)). Live rows AR1-AR14
  NOT RUN.

- **Sheets by the plug-in, a drawing list in one call, one PDF of many drawings (2026-11-21, #64-#67, #39, #40).**
  `autocad_create_layout` and `autocad_add_viewport` are now done by the plug-in in .NET, so neither
  touches `doc.PaperSpace`, which threw on a sheet tab; COM is the fallback for an older plug-in
  (`made_by` says which), and over COM a busy moment after the layout is added is answered from
  the drawing read back instead of "Outcome unknown". `copy_from` copies a sheet with everything on
  it. Viewports can be **clipped** to an outline or a closed shape on the sheet, and get their
  **annotation scale** (default: their own scale). New tool **`autocad_sheet_set`** (**193** in all):
  a drawing list (number, title, scale, view) into sheets, viewports and filled title blocks, checked
  whole first, one undo step. `autocad_publish_pdf` takes a **folder** or a **list of drawings**,
  refusing an unsaved one or a missing xref by name. Title blocks go into the layout's own block;
  `autocad_status` names a fact it cannot read instead of failing on a sheet tab; `space="paper"`
  falls back to the active layout's block. Three new plug-in operations
  ([D-90](docs/DECISIONS.md), [D-91](docs/DECISIONS.md)). `align_to_ucs` now twists the view the other way (337 for a UCS turned 23; reasoned, AF6). Live rows AF1-AF18 NOT RUN.

- **Table and multileader follow-ups (2026-11-22, #191).** A table or multileader whose style the
  drawing lacks no longer leaves an empty table or a bare leader behind (`autocad_add_table`,
  `autocad_add_multileader`, `autocad_table_from_excel` when it fills); the refusal says nothing was
  left. `autocad_update_table_links` lists what it really returns. `autocad_make_block` is found
  again for "make a tag block with a TAG attribute" (every finder phrase now in the top three).
  Live row AN13 NOT RUN.

- **The drawing report's model space count is the plug-in's too (2026-11-22, #193).** `autocad_drawing_report` counted model space two COM round trips per object (up to 50,000). `count_entities` now takes `space: model` and the same cut-off, walks model space in COM's own order, and says so in its answer; without that, or with an older plug-in, the report counts over COM as before. Same answer either way ([D-114](docs/DECISIONS.md)). Live rows AS10-AS11 NOT RUN.

- **Check lists never PASS on a read that failed (2026-11-22, #211).** A dimension or text whose
  size could not be read makes `no_overlapping_dimensions` / `text_heights` NO DATA, and a block
  table that cannot be read makes `xrefs_found` NO DATA instead of "every xref found"
  ([D-64](docs/DECISIONS.md)). `gather` is now tested on its own.

- **The drawing tools (2026-11-21, #50, #51, #52, #55, #56).** One new tool, **192** in all (with the other sessions' tools).
  `coords="ucs"` on every `autocad_draw_*` tool, text, mtext, dimensions and blocks, and move, copy,
  rotate, scale, mirror and array: points, vertex lists and angles are read in the modeller's own
  UCS, a rectangle comes out square to it, a horizontal dimension measures along its X. A flipped
  UCS now turns angles the right way (in the batch too) and refuses text, blocks and dimensions,
  which would read mirrored ([D-96](docs/DECISIONS.md)). `autocad_batch_draw` gains **mtext**,
  **hatch** (a solid fill of its own outline, arcs and holes included) and linear **dimension**
  operations; `section_mark`, `north_arrow`, `scale_bar` and `level_mark` take `filled=true`.
  `autocad_break_at_blocks` cuts polylines with arcs and keeps each arc. `autocad_draw_multiline`
  closes with a mitred last corner, by the plug-in. `autocad_draw_spline` draws by control points
  (`method="control_points"`, `degree`), and the new `autocad_edit_spline` moves, inserts and
  removes a spline's fit points. Three new plug-in operations ([D-97](docs/DECISIONS.md)). Live rows
  AI1-AI14 NOT RUN.

- **One-file setup for modellers (2026-11-21, #73, #35, #72 prepared).** The release now also
  builds `HeronAutoCAD-<version>-setup.exe`: double-click, no administrator password, for your
  Windows user only. It puts the plug-in and the server where `Install.bat` does, sets Claude Code
  and Claude Desktop up with the same lines (`Install.ps1 -Connect`), stops while AutoCAD is open,
  updates over an older version (or a zip install), and is removed from Windows Settings > Apps,
  keeping your saved commands, check lists and logs. Built with a pinned, checked Inno Setup 6.7.3;
  the release workflow installs and removes it on GitHub's Windows machine before publishing
  ([D-99](docs/DECISIONS.md)). The zip and `Install.bat` stay until the setup passes live rows
  AK1-AK11 (NOT RUN). `Uninstall.bat` now also removes the earlier version it kept, and sends a
  setup install to Windows Apps. **Signing** is ready behind two repository secrets and skipped,
  saying *Not signed*, without them. Ajmal decided not to buy a certificate (#164): Heron stays
  unsigned, and a modeller trusts the plug-in once at its first AutoCAD load (`docs/SETUP.md`,
  Code signing). **Tests** now always import this checkout's own `src`, also in a worktree (#35).

- **The live-check runner covers groups AS and AO too (2026-11-21, D-118).** AS5 is measured (a
  layer of rays and an empty layer say why they have no extents); the other AS rows compare the plug-in
  with a second server started with --no-bridge, and the AO rows need the PDFs they name, so they have
  their reason. 198 rows measured in all, 201 with a reason.

- **The entity summary and a layer's extents are read by the plug-in in one go (2026-11-21, #74).**
  `autocad_list_entities(summary_only=true)` and `autocad_get_extents(layer=...)` looked at every
  object over COM, one or more round trips each. Plug-in 1.8.0 does both reads itself
  (`count_entities`, `entity_extents`) with the same filter, and the server builds the same answer
  from either path; an older plug-in is read over COM as before ([D-114](docs/DECISIONS.md)). A
  layer with only rays or construction lines now says it has no extents instead of answering
  Infinity. Which tools come next, ranked: [docs/13](docs/13-moving-tools-into-the-plug-in.md).
  No new tool. Live rows AS1-AS9 NOT RUN.

- **PDF Import (2026-11-21, #113).** `autocad_import_pdf` turns one page of a vendor's or
  consultant's PDF into lines, text and hatches (choose with `what`), at a point, scale and
  rotation, all on one layer if asked, and says what came in: counts by type, the box round it, the
  layers AutoCAD made. There is no API for it, so it types `-PDFIMPORT` with every answer in one
  form after checking the release (2021-2027), the file and the page, and cancels the command if
  AutoCAD still asks something; it is never left open. Pictures in the PDF are left out. 191 tools
  ([D-106](docs/DECISIONS.md)). Live rows AO1-AO10 NOT RUN.

- **The live-check runner covers group AD too (2026-11-21, D-118).** Overkill's list, a room traced
  round a column, eTransmit's refusal and list: 3 rows measured, 9 with their reason (the confirm step
  erases, the rest need files, the big plan or an eye). 197 rows measured in all, 183 with a reason.

- **Cleaning up an import and working with references (2026-11-21, #112, #104, #118, #114).**
  `autocad_overkill` finds doubled and overlapping lines, arcs and circles, lists them by handle,
  and only with `confirm=true` erases and stretches them in one undo step, then Heron's erase
  question asks the modeller; polylines are never broken. `autocad_attach_underlay` attaches an
  image or a PDF / DWF / DGN underlay; `autocad_clip_reference` clips an xref, image or underlay to
  two corners or a closed polyline. `autocad_trace_boundary` makes a closed outline round a point
  with the plug-in's `Editor.TraceBoundary` (never -BOUNDARY or BPOLY typed), inside a window, with
  an object limit and a timeout. `autocad_etransmit` packs the saved drawing with its xrefs, images,
  underlays, fonts and plot styles into a zip or folder and lists what was missing (Publish). Five
  new tools, 190 in all with main. Needs the next plug-in ([D-84](docs/DECISIONS.md), [D-85](docs/DECISIONS.md)). Live rows
  AD1-AD12 NOT RUN.

- **The live-check runner covers group AQ too (2026-11-21, D-118).** Arrays, tiled viewports,
  hyperlinks and geographic location: 6 rows measured, 8 with their reason (making an array erases
  its sources, so Heron asks). 194 rows measured in all, 174 with a reason.
- **A sequence stops when another drawing comes to the front (2026-11-21, #165).** Between its
  steps `autocad_sequence` asks the plug-in whether a drawing switch happened during the job; if
  so it stops, like HERONSTOP, so no later step lands in the other drawing ([D-98](docs/DECISIONS.md)).
  Live row AJ8 NOT RUN.

- **The live-check runner measures the new groups (2026-11-21, D-118).** `tools/live_check.py` now
  measures 122 rows of groups M to Z, AA to AP and RV as well as D, E and F (188 in all), and gives
  the other 140 rows of those groups their NOT RUN reason. It reads the padlocks first: Changes off
  or Ask to Keep on stops it, saying what to do; it never switches one. A row can need Admin or
  Publish on or off; a NOT RUN reason never overwrites a result written by hand. Every new check is
  tested offline against a good and a bad recorded answer (`tests/live_fakes.py`). Found: V1, V4 and
  V7 cannot open their box as written (#213).
- **Associative and path arrays, tiled viewports, hyperlinks, DWF, geographic location (2026-11-21,
  #175, #176, #178, #179, #180; part 2 of #119).** Six new tools (**185** in all):
  `autocad_associative_array` (ARRAY's editable path, grid and ring array, by the plug-in, refused
  if AutoCAD puts the items anywhere but where asked, [D-110](docs/DECISIONS.md)),
  `autocad_tiled_viewports` (the Model tab in 1-4 viewports, COM, a View tool),
  `autocad_hyperlinks` and `autocad_list_hyperlinks` (links on objects, COM),
  `autocad_geo_location` and `autocad_get_geo_location` (GEOGRAPHICLOCATION by the plug-in, proved
  with AutoCAD's own transform; the sun's place follows the site). `autocad_export` writes **DWF**
  through the DWF6 ePlot plotter, the PDF way ([D-111](docs/DECISIONS.md)). Plug-in operations
  `associative_array`, `geo_location`, `set_geo_location`. Live rows AQ1-AQ14 NOT RUN.

- **Multileader and table styles (2026-11-21, #68).** `autocad_create_styles` takes
  `multileader_styles` and `table_styles`, made by Heron's plug-in because COM has no call for
  either. A multileader style is Ajmal's TLD label unless asked otherwise (text style, height,
  arrow, dogleg, landing gap; the leader ends under the text; sizes as they plot with the style's
  scale). A table style sets title, header and data text heights and margins for the sheet scale,
  with text in the vertical middle of every cell. The rules are in the Bridge with their own tests
  ([D-104](docs/DECISIONS.md)). A plot style table cannot be made: AutoCAD's .NET API cannot write
  the file ([D-105](docs/DECISIONS.md), 05 §34). Two new plug-in operations, no new tool. Live rows
  AN1-AN12 NOT RUN.

- **Construction lines, regions, donuts, divide and measure (2026-11-21, #173, #174, #177, #181;
  part 1 of #119).** Four new tools (**179** in all) in `tools/draw_extra.py`: `autocad_add_construction_line`
  (XLINE or RAY, COM), `autocad_add_region` (REGION from closed outlines, COM, with area, perimeter
  and centre), `autocad_add_donut` (DONUT's closed polyline with width, Heron's maths, many centres
  in one undo step) and `autocad_divide_curve` (DIVIDE or MEASURE with points or a block, Heron's
  maths) ([D-108](docs/DECISIONS.md)). Live rows AP1-AP11 NOT RUN.

- **A preview of a full sheet (2026-11-21, #41).** `autocad_preview` now says the area it plotted
  (`plotted`, extents refreshed first), its `pixels` and the smallest text that reads
  (`smallest_clear_text`), with a `tip` when the drawing's text is smaller. `detail=2` or `3` adds 4
  or 9 overlapping close-ups of the same area, plotted as windows. A whole A1 in one picture is about
  0.5 mm a pixel, so its 2.5 mm text could not show ([D-102](docs/DECISIONS.md)). Live rows AM1-AM6
  NOT RUN; #41 stays open until AM1 names the cause.

- **A busy AutoCAD is never a false failure (2026-11-21, #36).** When AutoCAD stays busy past the
  message filter's 3 s (a dialog left open, a heavy redraw), every tool now lets the refusal go up
  as it is, so the answer is "AutoCAD stayed busy ... press Esc" or "Outcome unknown, look before
  retrying". Before, about 250 places turned it into "Could not ...", or carried on with a wrong
  value: a layer read as off, the world UCS used instead of yours, "UNDO is off" after Discard. One
  helper, `raise_if_busy`, one line per place; about 40 places carry on through it on purpose (putting
  variables back, Esc, redraws) and are listed with their reasons. A new test reads the source so
  new code cannot bring the old way back ([D-100](docs/DECISIONS.md)). Live rows AL1-AL7 NOT RUN.

- **3D for MEP (2026-11-21, #53, #54, #109, #58, #57).** `autocad_make_shape` makes a **duct run**
  (rectangular or round, a bend at every corner of the route) and a **pipe spool** (pipe lengths,
  elbows, flanges with bolt holes, and each pipe's cut length) as solids, each piece checked against
  the box it should fill ([D-94](docs/DECISIONS.md)). Four new tools done by the plug-in (**175** in
  all): `autocad_flatten_views` (plan, front and side views as 2D lines, hidden lines removed, set
  out third or first angle - FLATSHOT / SOLPROF), `autocad_section_plane` (a section plane through
  two or three points and its 2D section as a block), `autocad_add_surface` (planar or network) and
  `autocad_add_mesh` (MESH primitives, or a mesh made from a solid). `autocad_loft(surface=true)`
  lofts open outlines into a surface; `autocad_super_hatch` takes an image, an xref or a wipeout as
  the tile ([D-95](docs/DECISIONS.md)). Live rows AH1-AH16 NOT RUN.

- **Drawing events from the plug-in, and fewer batch pieces (2026-11-21, #48, #45).** The plug-in
  now writes down what happens to the drawings the moment AutoCAD says it: opened, came to the
  front, saved (a Save As with its old name), closed. The wrong-drawing guard asks for them at the
  next change: the checked drawing closed and opened again, or a restarted AutoCAD, needs
  `autocad_status` again; a Save As is followed with no new check. A batch's input is refused
  once another drawing came to the front during the job, and never typed into the wrong drawing.
  The docked palette's Activity list shows the drawing in front and the drawing events live. A
  batch through the plug-in goes in pieces up to 1,500 characters (its ping says `quietLimit`):
  about 9 `Command:` prompts instead of 25 for 41 objects, offline; over COM it stays at 600. A
  batch that came back with results missing says so (`missing`). New protocol op `drawings`; no
  new tool ([D-98](docs/DECISIONS.md)). Live rows AJ1-AJ10 NOT RUN.

- **Files with AutoCAD closed, standards against a reference drawing, check lists shared with the
  team (2026-11-21, #71, #69, #135).** Two new tools (**171** in all, with the 2D edits).
  `autocad_read_file` reads a `.dxf` on disk with AutoCAD closed - layers with object counts,
  blocks with placed counts and attribute tags, text, attribute values (JSON or CSV), extents,
  styles - and a `.dwg` / `.dws` / `.dwt` when the free ODA File Converter is installed (Heron
  finds it, never downloads it; without it, it says so plainly). It never changes the file.
  `autocad_check_standards` takes `reference=`: the office `.dws`, a template or any drawing; it
  lists the layers, text styles, dimension styles and linetypes that are missing, differ or are
  not in the standard ([D-92](docs/DECISIONS.md)). Check lists: `autocad_checklist(action=
  'office_folder')` points a PC at a shared folder for the office lists, with this PC's copy used
  (and said) when the folder cannot be reached; `autocad_share_checklist` (Publish) puts a list in
  the office folder or a project's changes in the drawing's folder, never over a teammate's file
  silently ([D-93](docs/DECISIONS.md)). **New dependency: `ezdxf`.** Install it once with Claude
  closed: `.venv\Scripts\python.exe -m pip install ezdxf`. Live rows AG1-AG15 NOT RUN.

- **Review of the 2026-11-21 merges (2026-11-21, PR #186, D-116).** Docs that still said the
  padlocks are read from a file, or that AutoCAD can connect at start, now match D-59 and D-73. A
  sequence step can no longer switch drawing or undo. The dialog watch forgets a job whose end never
  came, so a named button cannot outlive its job. Excel: error cells are never written, exported
  cells keep what is typed, rows are named by their Excel number. Three tests that could pass for
  the wrong reason now check what they say. Issues filed for the rest. Live rows RV1-RV3 NOT RUN.

- **ATTSYNC inside other blocks (2026-11-21, #156).** `autocad_sync_attributes(nested=true)` also
  syncs inserts of the block inside other blocks' definitions (a valve tag inside a skid block),
  listed with the block that holds them ([D-82](docs/DECISIONS.md)). Live row AC17 NOT RUN.

- **The everyday 2D edits (2026-11-21, #103, #49, #105, #111, #110).** Eleven new tools (169 in
  all): `autocad_trim_extend`, `autocad_fillet_chamfer` (two lines, or a polyline's corners),
  `autocad_break_curve`, `autocad_join_curves`, `autocad_edit_vertex`, `autocad_stretch`,
  `autocad_explode`, `autocad_draw_order`, `autocad_match_properties`, `autocad_list_groups` and
  `autocad_group`; `autocad_modify_entity` also sets lineweight and transparency. The geometry is
  worked out in Python (`acad/edit2d.py`, tested offline) and written by setting each object's own
  points over COM, so no command waits for a pick. One undo step each; locked layers refused before
  anything is written ([D-78](docs/DECISIONS.md), [D-79](docs/DECISIONS.md)). Live rows AA1-AA20 NOT RUN.

- **`autocad_render` removed (2026-11-21, #158).** Heron never runs the render: `-render` waits on
  prompts and can stall AutoCAD, and a scripted render has been reported to drop objects. Heron
  sets the render up (`autocad_add_camera_view`, `autocad_set_sun`, `autocad_switch_lights`,
  `autocad_set_render_exposure`) and the modeller presses Render. One tool fewer (158). Live row
  F22 is marked removed; F23 now names `autocad_run_lisp` ([D-87](docs/DECISIONS.md)).

- **Layers and annotation (2026-11-21, #37, #107, #108, #116).** Seven new tools (**159** in all, with the block, table and render tools):
  `autocad_layer_states` saves, restores and deletes named layer states (listed by
  `autocad_list_layers`); `autocad_isolate_layers` isolates the layers of picked objects and puts
  them all back; `autocad_merge_layers` moves everything off old layers, inside blocks too, and
  removes them once empty (`confirm=true`); `autocad_space_dimensions` spaces a stack of dimensions
  evenly; `autocad_break_dimensions` breaks dimensions where other objects cross them;
  `autocad_annotation_scales` and `autocad_list_annotation_scales` make objects annotative and add,
  remove and read their scales. `annotative=true` on the text, mtext, dimension, dimension run and
  multileader tools. `autocad_dimension_run` takes `dim_style`, set on each dimension with the
  style's own scale. Six new plug-in operations ([D-80](docs/DECISIONS.md),
  [D-81](docs/DECISIONS.md)). Live rows AB1-AB11 NOT RUN.

- **Setting a render up from the chat (2026-11-21, #59-#63).** Five new tools (152 with the blocks and tables tools): a named
  perspective **camera view** with an eye, a target and a lens (`autocad_add_camera_view`, 24 mm
  inside a room), the **sun's date, time and place** (`autocad_set_sun`), the **lights listed**
  with on / off and brightness, plus the sun, default lighting and exposure
  (`autocad_list_lights`), lights, the sun and **default lighting switched**
  (`autocad_switch_lights`), and the render **exposure and white balance**
  (`autocad_set_render_exposure`). `autocad_set_3d_view` now reads back the visual style the
  viewport has (`visual_style_found`). Five new plug-in operations. **None of these tools
  renders**: the modeller presses Render ([D-86](docs/DECISIONS.md), [D-87](docs/DECISIONS.md));
  `autocad_render` is removed (next entry). Live rows AE1-AE15 NOT RUN.

- **Blocks, attributes and tables (2026-11-21, #115, #117, #106).** Five new tools, **147** in all.
  `autocad_make_block` takes attribute definitions (tag, prompt, default, position, height;
  invisible, constant, preset). `autocad_sync_attributes` is ATTSYNC, done by the plug-in: every
  insert gets the block's attributes again, keeping the values already typed
  ([D-82](docs/DECISIONS.md)). `autocad_table_from_excel` puts an Excel range on the drawing as a
  table, linked with AutoCAD's Data Link by the plug-in, or filled from the sheet with the reason
  when it cannot be linked; `autocad_update_table_links` updates linked tables;
  `autocad_set_table_cells` changes cells by address (`B3`), old -> new.
  `autocad_copy_from_drawing` copies objects from another open drawing into the active one at a
  base point, saying which layers, styles and blocks came with them ([D-83](docs/DECISIONS.md)).
  Heron's tables keep text in the vertical middle of each cell, and `autocad_add_table` with no
  title no longer writes into the merged title row. Three new plug-in operations
  (`sync_attributes`, `excel_table`, `update_table_links`). Live rows AC1-AC16 NOT RUN.

- **Safer undo commands, long AutoLISP in pieces, quiet answers, busy answers that name the
  command (2026-11-21, #42 #44 #46 #47).** An UNDO, U, REDO, MREDO or OOPS sent with
  `autocad_send_command` is never sent a second time by a busy retry: the answer is OUTCOME UNKNOWN
  instead. `autocad_run_lisp` cuts long code between its top-level forms into pieces under 700
  characters, run in order as one undo step, instead of refusing over 2,000; one form over 2,000 is
  still refused ([D-76](docs/DECISIONS.md)). `quiet=true` on `autocad_sequence`,
  `autocad_batch_draw`, `autocad_dimension_run` and `autocad_add_centre_marks` answers with counts
  and handles only. When AutoCAD was busy, the first line names the command it is in, from the
  plug-in's command tracker (its ping now says `command`), and what the plug-in counted so far; a
  run_lisp wait that ran out reads OUTCOME UNKNOWN, not DONE ([D-77](docs/DECISIONS.md)). From a
  review of the change: Discard's own `UNDO _Back` is never sent twice either, a `"` in a comment
  can no longer hide a save from the run_lisp check, and `quiet` keeps `new_handles`. Live rows
  Z1-Z10 NOT RUN; the plug-in part needs a version bump before release.

- **Fixes from a review of the new tools (2026-11-21).** A value Excel turned into a date, time,
  fraction or percent (a scale typed as `1:100`) is listed and never written; a tag named HANDLE,
  BLOCK or LAYOUT keeps its own column; a row whose Block is another block here is not used, and a
  sheet from another drawing is warned about. The folder check never closes a drawing that was
  already open under another name. A dry run puts no UNDO mark down mid-command, sends no UNDO Back
  when it wrote nothing, and goes back even when cancelled ([D-75](docs/DECISIONS.md)).

- **Release scripts get Windows line endings on every machine (2026-11-21).** The `.bat`, `.ps1`
  and read-me files in `tools/release_files` were stored with Linux line endings and only got CRLF
  in a Windows checkout, so a release made on Linux or a Mac would ship them broken for `cmd`.
  `.gitattributes` now sets CRLF for them on every checkout (the stored files are unchanged), and
  their line-ending test runs on Linux too ([D-72](docs/DECISIONS.md)).
- **One Excel writer (2026-11-21).** The check list report's workbook is now written by
  `acad/xlsx.py`, the writer the attribute sheets use, instead of a second copy: a Summary sheet
  and a Check list sheet with its header row frozen ([D-65](docs/DECISIONS.md)).

- **The dialog watch can press one named button (2026-11-21, #101).** `autocad_send_command` and
  `autocad_run_lisp` take `expect_box` and `press`: the plug-in presses that button only on a box
  with exactly that title, once, in that call; every other box is still cancelled. Admin only.
  Plug-in **1.7.0**, server **1.10.0** ([D-74](docs/DECISIONS.md)). Live rows V7-V8 NOT RUN.

- **Check lists: a cut-off read is never a PASS (2026-11-21).** Found in review after PR #122:
  title blocks read from only part of a drawing (the `max_entities` cut-off) could still say PASS,
  and `autocad_check_standards` said `passed: true` after a cut-off read. Both now say not decided
  (NO DATA, `passed: null`); a failure found in the part read is still a failure
  ([D-64](docs/DECISIONS.md)). Four more phrases in the tool-finding test find the check list tools.
- **AutoCAD always starts disconnected (2026-11-21, #141).** `bridge.autoConnect` in the config
  file is ignored: only the modeller's press of Heron connects AutoCAD, so no file can let a chat
  read a drawing without a click ([D-73](docs/DECISIONS.md)). Live row R10 NOT RUN.
- **The offline gates run on Linux (2026-11-21, #102).** pywin32 stand-ins in `tests/winstubs`,
  used only where pywin32 is not installed, let the offline suite and `tools/check_structure.py`
  run in a Linux cloud session; tests that need Windows itself (named pipes, the COM message filter,
  Windows paths) are skipped there with the reason, and so is the bridge's named-pipe C# test.
  Windows CI is unchanged ([D-72](docs/DECISIONS.md)).

- **Attributes to Excel and back, a folder of drawings checked, the Companion page (2026-11-21).**
  `autocad_export_attribute_sheet` (Publish) writes every block's attributes to a new `.xlsx` next
  to the drawing; `autocad_apply_attribute_sheet` reads the edited sheet back and writes only the
  cells the modeller changed, in one undo step, old -> new; a value the drawing changed since the
  export is kept, a cell changed in both places is listed, not written ([D-69](docs/DECISIONS.md),
  #96). `autocad_check_folder` runs a check list over every drawing in a folder, each opened read
  only and closed unsaved ([D-70](docs/DECISIONS.md), #97). `autocad_companion` opens the Heron
  Companion page: one HTML file per chat with the drawing, view, selection and this chat's activity,
  rewritten after every job; no server, no script ([D-71](docs/DECISIONS.md), #91). Design:
  [docs/15](docs/15-sheets-folders-companion.md). 142 tools. Live rows Y1-Y6 NOT RUN.

- **The palette's Run can never skip the plug-in's checks (2026-11-21).** If AutoCAD was started
  with `HERON_AUTOCAD_BRIDGE=off` or a chat id in its environment, the palette's run used to inherit
  them. It now always runs with the checks on and as its own chat, and the server refuses a palette
  run with them off ([D-68](docs/DECISIONS.md)). An Undo AutoCAD has not started in 30 s is given
  up with a plain line, and a job whose end never came stops blocking the palette after 20 minutes.
  While a palette Undo waits for AutoCAD, a chat's new job is refused with "try again in a moment",
  so the UNDO never lands inside it (#138). Live rows X22-X24 NOT RUN.

- **`autocad_why` asks AutoCAD for its padlocks; the padlock guard's gaps (2026-11-21, PR #140,
  #142).** The plug-in's `ping` now says which padlocks are on and which a Windows policy holds
  (read-only). When this chat's AutoCAD answers, `autocad_why` says which padlock is really off,
  or that a policy holds it ("ask the PC's administrator"); when nothing answers it still names
  them without guessing (#134). The Claude Code guard also refuses a script that would write the
  padlock file or policy key when run later, and no longer mistakes an issue or commit message
  that only mentions the file for a write. Live row R9 NOT RUN.

- **What changed for the padlocks in plug-in 1.6.0 (#76, #77, PR #121).** Security: the padlocks
  are no longer saved in `heron-autocad.config`. Every time AutoCAD starts, Changes, Admin,
  Publish and Ask to Keep are **off**, and only your click in Settings turns one on (D-59). Old
  padlock lines in that file are ignored; it keeps only connect-at-start and the banner. Each open
  AutoCAD has its own padlocks. An office can hold a padlock off for everyone with a Windows
  policy: DWORD `AllowChanges`, `AllowAdmin` or `AllowPublish` = 0 under
  `HKLM\SOFTWARE\Policies\Heron\AutoCAD`; Settings then shows it **HELD** (D-60). Live rows R1-R8
  NOT RUN.

- **`autocad_why` never guesses a padlock; Heron's folders never become relative (2026-11-21,
  #134).** Since the padlocks moved into AutoCAD's memory (D-59), `autocad_why` could no longer
  read them and said every padlock was off. It now names the padlocks a job needs and says it
  cannot see whether they are on ([D-67](docs/DECISIONS.md)). A `dry_run` refusal shows in
  `autocad_gaps` as its own reason. Every Heron folder (audit, bridges, project notes, check
  lists, saved commands, support files, the palette's server file, the plug-in folder) now comes
  from one helper, `core/folders.py`, which falls back under the home when `%LOCALAPPDATA%` or
  `%APPDATA%` is unset, instead of a folder relative to the server (the rest of #43). Live row W2
  updated; NOT RUN.

- **Server 1.8.0 and plug-in 1.6.0 (2026-11-21).** One version for the whole batch of ideas from
  Heron AI for Revit merged today: padlocks in memory (#121), dialog watch (#100), the docked
  palette (#123) change the plug-in; server answers (#124), why / gaps (#120) and check lists
  (#122) change the server. The review check works again (#126). 138 tools.

- **Check lists for QA (2026-11-21, PR #122).** A check that cannot decide (no such title block,
  xrefs unreadable, no text to compare, or only part of the drawing read) now says **NO DATA** and
  never counts as a PASS; every run ends with a coverage line, "2 of 4 decided, 1 no data, 1 not
  run" (#84). A project can lay changes over the office check list, but only severity, target and
  on/off; each run names every check it used and whether it came from the office or the project
  (#85). New tool `autocad_checklist_report` (Publish) saves a run as a new `.xlsx` and `.html`
  next to the drawing, never overwriting an earlier one; no new package (#86). PASS means the
  checked value is met against the named source, never "complies", in `autocad_checklist`,
  `autocad_check_standards` and the new [DISCLAIMER.md](DISCLAIMER.md) (#87).
  [D-64](docs/DECISIONS.md), [D-65](docs/DECISIONS.md). Live rows U1-U10 NOT RUN.

- **A docked Heron palette: Activity and Saved commands (2026-11-21, PR #123).** `HERONPALETTE`,
  or Heron (arrow) -> **Heron palette**, opens one palette docked in AutoCAD, in Heron's window
  style ([D-68](docs/DECISIONS.md), #92, #93). **Activity** lists Heron's recent changes from every
  chat, newest first, with what was made, changed and erased, and **Select**, **Zoom** and
  **Undo** per job. Undo needs no padlock, but works only on Heron's newest change when nothing
  else changed since (the D-54 rule); otherwise it says why. **Saved commands** lists the commands
  saved in a chat (a new one shows within 2 s), fills their inputs and **Run**s one through the same
  gate, hold, padlocks and Keep or Discard as a chat. The server takes `--run-saved` for this, and
  writes `server.json` at start so the palette can find it. Live rows X1-X21 NOT RUN.
  *(Found 2026-12-26: **Run** works only with Heron run from its source folder, not in an installed release up to
  1.10.0. Fixed for the next release, #373.)*
- **Why a job cannot run, what failed and was slow, and questions get a read tool (2026-11-21,
  PR #120).** `autocad_why` takes one job in plain words and says the real reason it cannot run,
  worst first, with what to do: no tool, the plug-in not installed, nothing connected, two
  AutoCADs and none picked, server and plug-in from different releases, a plug-in older than the
  tool needs, a padlock off ([D-67](docs/DECISIONS.md), #88). `autocad_gaps` sums up the last
  1-90 days of Heron's audit log: calls per tool, failures by plain reason, the slowest jobs;
  drawings by file name only, no contents (#89). Both answer with AutoCAD closed. A refused or
  failed call's audit line now carries a reason word from a fixed list, never the message.
  `autocad://tools/find` gives a plain question ("how many...", "what...", "is there...") only
  tools that read; change tools are listed apart (#90): 84 of 97 measured phrases first (was 80).
  The audit folder no longer becomes relative when `%LOCALAPPDATA%` is unset (#43). Live rows
  W1-W8 NOT RUN.

- **How a change job answers and what it keeps (2026-11-21, PR #124).** A chat Claude reopens
  after a restart keeps its hold: the server takes Claude Code's own chat id, hashed; scripts stay
  their own chat ([D-61](docs/DECISIONS.md), #78). Every change answer now starts with one plain
  line, `DONE`, `NOTHING CHANGED`, `REFUSED` or `OUTCOME UNKNOWN`, from the plug-in's change count;
  saved commands too ([D-62](docs/DECISIONS.md), #79). `dry_run=true` on any change tool runs the
  job, reports, and goes back to Heron's UNDO mark; save, export, commands and AutoLISP refuse it
  ([D-63](docs/DECISIONS.md), #81). The modify, attribute, find-replace, dynamic block, layer and
  variable tools list old -> new per object, and no longer open an undo step when nothing differs
  (#82, and part of #80; the rest of #80 waits for live row T7). Live rows T1-T7 NOT RUN.

- **A moment of busy AutoCAD no longer stops a run (2026-11-20).** Two stops in the Luxury Suite 3
  rehearsal of 2026-11-18, both with AutoCAD having done nothing wrong. First,
  `autocad_create_layer` failed with "Call was rejected by callee" while drawing tabs were switched.
  The COM worker thread now has a message filter ([D-57](docs/DECISIONS.md)): a call AutoCAD turns
  away is asked again, up to 3 s in all per job, safe because a refused call never ran. The tool-level busy
  retry also stops at 10 s, `ensure_layer` / `ensure_linetype` no longer take a refusal for a missing
  name, and a refusal that still gets through says "AutoCAD was busy". Second, `autocad_run_lisp`
  said "timed out" in half a second during a redraw. It now waits through refused reads, and puts
  USERS1, USERS2 and OSMODE back patiently ([D-58](docs/DECISIONS.md)). Live rows Q1-Q5 NOT RUN.

- **Ideas from Heron AI for Revit, batch 4: saved commands, a safer installer, releases from
  GitHub (2026-11-15).** `autocad_saved_command` ([D-55](docs/DECISIONS.md)) keeps a proven job with
  named `{{inputs}}` and replays it through the same gate as a sequence. The release installer
  ([D-56](docs/DECISIONS.md)) says which version it replaces, keeps it for `Rollback.bat`, puts it
  back if the copy fails, checks what landed, refuses to run from an app's private folder, and
  `CheckForUpdate.bat` says whether a newer release is out without installing it.
  `tools/make_release.py` writes `checksums.txt`; `release.yml` builds and publishes a pre-release
  from a `v` tag that matches the plug-in's version. Fix: the bundle's `AppVersion` now comes from
  `Directory.Build.props` (it was typed separately and said 1.4.2 under a 1.5.0 plug-in). Live rows
  P1-P5 NOT RUN.
- **Ideas from Heron AI for Revit, batch 3: remember, check, take back (2026-11-15).**
  `autocad_project_notes` ([D-53](docs/DECISIONS.md)) keeps the modeller's answers per project folder
  and `autocad_status` hands them to the next chat, so the scale is asked once. `autocad_checklist`
  ([D-52](docs/DECISIONS.md)) saves the modeller's own checks as a named list and runs it: PASS, FAIL
  or NOT RUN per line, worst first, with the failing handles for `autocad_show`; "before issue"
  ships ready. `autocad_activity` lists what Heron did in this chat; `autocad_undo_last`
  ([D-54](docs/DECISIONS.md)) takes back Heron's last change only when the plug-in saw nothing else
  change since. Live rows O1-O7 NOT RUN.
- **Ideas from Heron AI for Revit, batch 2: the right AutoCAD, erasures, and a stop (2026-11-15).**
  `autocad_use_autocad` ([D-49](docs/DECISIONS.md)): with one AutoCAD connected Heron works in it,
  whichever COM would give; with two or more nothing is sent until one is picked; a picked one that
  closes stops Heron. The plug-in counts what each Change, Admin or Publish job really added,
  modified and erased ([D-50](docs/DECISIONS.md)), returned as `heron_changes`, and anything erased
  is asked about in AutoCAD whatever Ask to Keep says (anything but "keep them erased" brings them
  back). **Stop Heron now** / `HERONSTOP` ([D-51](docs/DECISIONS.md)) refuses every chat until lifted;
  a running sequence stops between steps and a batch is never typed over COM instead. Live rows
  N1-N8 NOT RUN.
- **Ideas from Heron AI for Revit, batch 1: safety and "is it working" (2026-11-15).** Plug-in
  **1.5.0**, server **1.7.0**. `autocad_show` (View) selects objects by handle and zooms to them,
  with `isolate` / `end_isolation`. A raw command or AutoLISP may no longer save, plot or export
  ([D-47](docs/DECISIONS.md)): `autocad_send_command` and `autocad_run_lisp` refuse QSAVE, -PLOT,
  `vla-save` and the rest with "use autocad_save_drawing", and the plug-in vetoes the same commands
  inside a Change or Admin job while Publish is off. Long calls send "Still working" progress notes,
  and "Waiting for the answer in AutoCAD" during Keep or Discard. `autocad://diagnose`
  ([D-48](docs/DECISIONS.md)) checks the install, the connection, the versions and an update the
  chat has not loaded, without AutoCAD; `autocad_status` now gives the server and plug-in versions.
  CI scans every tracked file for credentials (`tools/check_secrets.py`), and a weekly run repeats
  CI and audits the Python packages for advisories. Live rows M1-M8 NOT RUN.
- **Fixes from the Luxury Suite 2 interior set (2026-11-09, AutoCAD 2027).** `autocad_run_lisp`
  refuses expressions over 2,000 characters (a ~3,000-character one arrived as nothing) and its
  timeout note says the expression may still have run, so count before re-sending.
  `autocad_status` no longer fails whole when `doc.PaperSpace` throws: the count comes from the
  layout's block. `autocad_add_viewport` falls back to MVIEW typed with two corners when
  AddPViewport is refused. Plug-in **1.4.2**: `autocad_create_material(replace=true)` with a colour
  and no texture clears the old image. Known limit 23; live rows K16, S8-S10 NOT RUN.
- **Fix: the heron stays on top after Free this AutoCAD or Bridge Status.** AutoCAD makes a pick
  from the Heron menu the button's current item only after the pick has run, so the heron put back
  inside the pick was overwritten and "Free this AutoCAD" stayed on top; picking Heron to get it
  back disconnected (live, 2026-11-08). The ribbon now watches the button and puts the heron back
  once AutoCAD has finished with the click. Live row L12.
- **Fix: the Heron button connects again.** #21 set the Heron split button to
  `IsSynchronizedWithCurrentItem = false` to copy Revit; AutoCAD then runs the button's own (empty)
  action, so pressing Heron did nothing and only Bridge Status -> Connect worked. Back to `true`;
  Bridge Status and Free this AutoCAD put the heron back on top afterwards. Live row L11.
- **A material's texture gets its real size** ([D-46](docs/DECISIONS.md)); plug-in **1.4.1**.
  `autocad_create_material` takes `texture_size` (the real width of one image tile, in drawing
  units) and `texture_height` for a non-square image. The plug-in writes the texture's and the bump's
  map transform with 1/size on the diagonal, the fix done by hand with entmod on 2026-11-08 (walnut
  at 1000 mm, marble at 2000 mm). Without a size nothing changes, but the result now warns that the
  image repeats every 1 unit; with a size, an older plug-in that ignores it is warned about too.
  Matrix tested offline (`TextureScaleTests.cs`); live row K15 NOT RUN.
- **Every Heron window and the banner as in Heron for Revit** ([D-45](docs/DECISIONS.md)): the
  activity banner is Revit's status bar (glass card, sheen, turning aura, glow, slide in and out;
  "Heron AI · Changing" with the drawing, the job and the time; Done in green, Needs attention in
  red). Bridge Status, Settings, the Keep question and a new switch question ("Turn Changes on?",
  replacing the plain Windows box) share Revit's dark window style. The Heron menu gains **Free this
  AutoCAD** (`HERONFREE`), and the ribbon buttons have Revit's one-line hover texts. Live rows
  L7-L10, NOT RUN.
- **The ribbon and icons match Heron for Revit** ([D-44](docs/DECISIONS.md)): the Heron tab now has
  two buttons, **Heron** (Bridge Status under its arrow) and **Settings**. The Changes, Admin,
  Publish and Ask to Keep padlocks left the ribbon for the Settings window (`HERONSETTINGS`), each
  with its padlock picture and an ON / OFF button. The 10 ribbon icons and the new Settings icon are
  Heron for Revit's brand set of 2026-11-07. The refusals now say "press Settings on the Heron tab".
  Live rows group L, NOT RUN.
- **Installer Remove button and the Heron brand colours** ([D-43](docs/DECISIONS.md), #19):
  `Uninstall.bat` asks before removing anything; installer refusals in plain words; a first install
  no longer stops on Windows PowerShell 5.1 when `claude mcp remove` prints an error. The status
  window, the keep question and the banner use the Heron palette, Manrope first.

- **Lights, materials and a saved 3D view for a render** ([D-42](docs/DECISIONS.md)); plug-in
  **1.4.0**, two new tools, 128 in all (live rows group K, NOT RUN): `autocad_add_light` (a
  photometric point, spot, web or distant light: lumens or candela, Kelvin or a colour, a spot's
  cones, an IES file, on / off, shadows, name, layer; warns when LIGHTINGUNITS is not 2; done by the
  plug-in) and `autocad_create_material` (a named material from its colour, texture image,
  glossiness, reflectivity, transparency and refraction, glow in cd/m² and Kelvin, bump image,
  metal shading; done by the plug-in, and `autocad_apply_material` takes it straight away).
  `autocad_save_view(from_screen=true)` saves the view on screen, 3D angle included. Known limits
  [05 §22](docs/05-known-limits.md#22-lights-materials-the-saved-3d-view-and-the-render-set-up-have-their-own-limits).
- **The DONE card always closes.** The activity banner counted begins and ends, so one job whose
  end never came (AutoCAD left mid-command and the COM link dropped, 2026-11-05) kept every later
  "Heron AI has finished" card on screen. `BannerJobs` (Bridge, tested offline in
  `BannerJobsTests.cs`) now tracks jobs by name: an end sent twice changes nothing, the next job
  from the same chat clears a lost end, and a job older than 15 minutes no longer holds the card.
  Compiled for all three AutoCAD builds; live rows J1-J2 NOT RUN.
- **Fillet, chamfer, shell, press-pull and the face listing work again.** Every one failed on
  every solid: the Brep was built from the entity, which carries no subentity paths. It is now
  built from the solid's FullSubentityPath; the solid is read first and opened for write after.
  Live row J3 NOT RUN.
- **`autocad_run_lisp` can no longer leave AutoCAD stuck in a command.** A command the
  expression leaves at a prompt is cancelled before the result is written and named in
  `cancelled_command`; running object snaps are off for the call and put back through COM.
  Live row J4 NOT RUN.
- **`autocad_create_layout` never leaves a half-made sheet.** The plotter is retried on a
  freshly fetched layout, and a failed page setup deletes the new layout, so the call can be
  repeated. Live row J5 NOT RUN.
- **`autocad_preview` comes out upright** on a layout set to plot turned 90 degrees; the layout's
  own rotation is put back. Live row J6 NOT RUN.
- **From Autodesk's ADN-DevTech samples** ([D-41](docs/DECISIONS.md), [11](docs/11-adn-repos-study.md));
  plug-in **1.3.0**, three new tools, 126 in all (live rows group I, NOT RUN):
  `autocad_xref_tree` (every xref, nested ones under their parent, loaded / unloaded / not found,
  Read), `autocad_drawing_report` (units, layers off / frozen / locked, blocks, xrefs, styles,
  sheets and model-space counts of a received drawing, Read) and `autocad_publish_pdf` (the
  drawing's sheets in one multi-page PDF through AutoCAD's publisher, done by the plug-in, Publish).
  "AutoCAD did not get to the request" now names the command AutoCAD is in, from its command and
  LISP events. `tools/memory_check.py` measures acad.exe's Private Bytes over 100 rounds of reads.
  Known limits [05 §20](docs/05-known-limits.md#20-the-tools-from-the-adn-devtech-study-have-their-own-limits),
  including Plant 3D objects.
- **Plug-in 1.2.0: the plug-in does what COM has no call for** ([D-40](docs/DECISIONS.md)). A new
  bridge request, `run`, asks it for one operation from a fixed list, only inside this chat's
  running job, on the drawing that job began on, at a level that covers it. Each runs under a
  document lock in one transaction, so a refusal changes nothing. Eight new tools, 123 in all (live
  rows group H, NOT RUN):
  `autocad_list_solid_faces_and_edges` (numbered faces and edges, Read),
  `autocad_loft` (closed outlines in order, guides or a path, ruled, closed),
  `autocad_fillet_solid_edges` and `autocad_chamfer_solid_edges`,
  `autocad_shell_solid` (wall thickness, faces left open),
  `autocad_press_pull_faces` (flat faces by a distance, optional taper),
  `autocad_thicken_surface`, and
  `autocad_super_hatch` (a block tiled in a grid inside a closed outline, clipped like XCLIP, as
  one object). Edges and faces are picked by a word that goes by the solid's box ('top',
  'vertical', 'front') or by number. An older plug-in is told to update; no answer in time is
  "Outcome unknown", never "nothing was sent". An operation checks the padlock again when it starts
  and keeps the one-chat hold while it runs; something made but not read back at once is reported
  as made (`verified: false`), never as an error to retry. The add-in compiles for AutoCAD
  2021-2024, 2025-2026 and 2027 with 0 warnings; none of it has run in AutoCAD yet.
- `autocad_export(area="layout")` wrote no PDF in AutoCAD 2027 (2026-10-28, live row D20): it set
  `CenterPlot`, which AutoCAD refuses on a layout plot, and choosing the DWG To PDF plotter dropped
  an A1 sheet to ANSI A. A layout plot is no longer centred, and with no `paper_size` the layout's
  own sheet is kept. Two tests that failed first. Live re-run NOT RUN.
- `docs/TROUBLESHOOTING.md` no longer says the batch loads a `.lsp` from %TEMP% or tells users to
  set SECURELOAD to 0 (stale since D-21); an "Unsigned Executable File" box never comes from Heron.
- Seven new tools, 115 in all, each with offline tests (live rows group G, NOT RUN):
  `autocad_draw_spline` (fit points, ends along the first and last segments, closed, UCS),
  `autocad_draw_multiline` (MLINE walls and double-line ducts: thickness, justification, style),
  `autocad_add_wipeout` (from corners or a closed polyline; typed, as Automation has none - D-38),
  `autocad_attach_xref` and `autocad_manage_xref` (reload, unload, detach, bind, insert),
  `autocad_create_hatch_pattern` and `autocad_create_linetype` (NAME.pat / NAME.lin written in
  Heron's support folder, including ---- CHWS ---- service lines; Publish level - D-39).
  `autocad_add_hatch` now also hatches with a custom pattern. Super hatch and the 3D commands with
  no Automation call (loft, fillet, shell, press-pull) are on the ROADMAP for the plug-in.
- Fixed five tools that failed live in AutoCAD 2027 on 2026-10-28, each with a test that failed
  first:
  - `autocad_drawing_setup(scale='1:10')` failed `could not convert string to float: ':'`, and a dim
    style with `"text_style"` in `autocad_create_styles` failed the same way on `'S'`. A text value
    read from the drawing (CANNOSCALE `1:10`, DIMTXSTY `Standard`) was split into letters and each
    turned into a number. Text now stays text.
  - `autocad_add_table` text height came back `not_set` and the text was tiny: a table has no
    `TitleTextHeight` properties. Now `SetTextHeight` on the title, header and data rows, and a new
    `text_style` option (`SetTextStyle`).
  - `autocad_solid_boolean` refused real solids (`AcDb3dSolid`). The type table had no entry for a
    3D solid; adding it also fixes `autocad_slice_solid`, `autocad_check_interference` and
    `autocad_apply_material(solids_only=true)`, which had the same fault.
  - `autocad_set_3d_view(visual_style=...)` was refused: VSCURRENT is a command, not a variable. It
    is now typed as the command ([D-35](docs/DECISIONS.md)).
- Found by checking for the same faults elsewhere:
  - `scale=10` read as 10:1 (DIMSCALE 0.1). A bare number above 1 is now refused with "write '1:10'
    or '10:1'" in drawing setup, viewports, page setup, PDF export and the scale bar
    ([D-36](docs/DECISIONS.md)).
  - A dim style's precision, unit format, zero suppression and colours were sent as decimals
    (`0.0`), which AutoCAD refuses for a whole-number variable. Now whole numbers.
  - After a dim style with an `arrow_block`, the drawing's default arrow is put back with `.`, the
    way AutoCAD sets it.
- A second check of the whole server, for the same kinds of fault, found and fixed:
  - `autocad_add_solid` oval shapes (`elliptical_cylinder`, `elliptical_cone`) had no AutoCAD
    call: they fell through to the torus and always failed. Now `AddEllipticalCylinder` /
    `AddEllipticalCone` with half the length and width, made the long way and turned when wider
    than long.
  - `autocad_add_hatch` sent pattern type 0 (user-defined), which AutoCAD refuses for a named
    pattern like ANSI31. Now 1, predefined.
  - `autocad_dimension_run` ordinates: AutoCAD measures from the UCS origin, so a datum elsewhere
    drew wrong values. Now refused before drawing, naming the `autocad_set_ucs` call
    ([D-37](docs/DECISIONS.md)).
  - On a turned UCS with `coords="ucs"`: `autocad_transform_3d` (move, rotate axis, mirror),
    `autocad_slice_solid` (cut direction and the vertical planes), the revolve axis in
    `autocad_extrude_profile`, the angle of `autocad_dimension_run`, and the box, wedge and oval of
    `autocad_add_solid` now follow the UCS; the points were turned, the directions were not.
  - Point variables (`LIMMIN`, `LIMMAX` in drawing setup, any point in `autocad_set_variable`) go
    as an array of doubles; `autocad_set_variable` takes "x,y".
  - `autocad_purge(target="text_styles")` answered `_STyles`, which is not an answer the prompt's
    "textSTyles" takes; now `_ST`.
  - The selection-mode codes for Previous and Last were swapped (not used yet).
  - Live rows E13, F1, S4-S7: NOT RUN.
- Tests: two geometry tests used a nested `pytest.approx`, which pytest 9 refuses, and CI turned
  red when it picked pytest 9 up. Same values and tolerance, compared as flat coordinate lists.
- Live rows D23, D32, E18, E28, E34: NOT RUN.
- New `autocad_batch_labels`: a whole column of TLD labels in one call and one undo step, checked
  before drawing, with `arrow_scale` per view and a `crossing` report. 108 tools. Live check A30.
- Plug-in: a read (list, variable, preview and every other Read tool) no longer leaves an undo step,
  so one Ctrl+Z after Claude looked at the drawing still undoes the last change. Found in live check
  A30; [D-34](docs/DECISIONS.md), live row A31 (NOT RUN).

## 1.6.0 - 2026-10-26 - The rest of 3D, and findability proved

Two things Ajmal asked for: finish the 3D side, and show that the tools can
actually be found fast. 6 new tools, 107 in all. Detail:
[docs/03](docs/03-tools-reference.md), [D-32 / D-33](docs/DECISIONS.md),
[NEEDS-CHECKING group F](docs/NEEDS-CHECKING.md).

### Findability: he was right to doubt it

The index shipped in 1.5.0, but nobody had measured whether it works. Measured
now, on 67 phrases a modeller would really say ("how many metres of DN50 pipe
on this layer", "does the ductwork clash with the steel"):

| | right tool first | in the top three |
|---|---|---|
| First attempt | 36 / 55 | 49 / 55 |
| Now, over 107 tools | **55 / 67** | **67 / 67** |

- **New resource `autocad://tools/find/{phrase}`.** Ask in plain words, get
  the tool, its padlock and why it matched. Needs no AutoCAD.
- **`acad/findtool.py`** scores on the tools' own words: a rare word (DIMSCALE,
  flange) beats a common one (layer, set); a `Don't use when` mention counts
  **against**; and a word we guessed from yours - a plural, a synonym - counts
  less than one you typed. Both weights were picked by sweeping them against
  the 67 phrases, not by taste, and the good region is wide rather than a
  knife edge.
- **It found real documentation gaps**, which is the point: `autocad_drawing_setup`
  never said "DIMSCALE" out loud, so "set DIMSCALE and LTSCALE for 1:50" landed
  on the Admin-level `autocad_set_variable` instead. Now fixed.
- `tests/test_find_tool.py` keeps the 67 phrases as a floor, so a rename or a
  reword that costs findability fails the build.

### The rest of 3D

- **Oval shapes.** `autocad_add_solid` gains `elliptical_cylinder` and
  `elliptical_cone` - an oval duct, a tapered oval stack. They take the
  **overall** sizes; the half-axis conversion is done here, because calling out
  a 400 x 200 duct and getting 800 x 400 is the obvious trap.
- **Sweep.** `autocad_extrude_profile` gains `path_handle`: run a section along
  a route, which is how a duct, a pipe, a cable tray or a handrail is really
  modelled.
- **`autocad_slice_solid`.** Cut a solid with a plane - a real section through a
  model. Given the way a drafter says it ("horizontally at 1500", "on the
  diagonal"), with the three points AutoCAD wants worked out in pure Python and
  tested without AutoCAD.
- **`autocad_check_interference` - clash detection.** Every solid in one set
  against every in another, with the overlap volume so the worst is dealt with
  first, and `create_solids` to draw them. It is **Changes, not Read**, because
  AutoCAD builds the overlap as a real solid to measure it; with the drawing off
  each one is removed again, and row F11 exists to prove that.
- **`autocad_transform_3d`.** Move with Z, rotate about any axis, mirror in a
  plane, array up in levels. The flat modify tools only ever did XY and Z-axis
  rotation.
- **Materials.** `autocad_list_materials` and `autocad_apply_material`.
- **`autocad_render`** drives `-render`, at Admin.

### What 3D cannot do, said out loud (D-33)

Researched before building, because a guessed COM signature can destroy a
model. Three honest limits now documented in the tools themselves:

- **`SectionSolid` is not built.** No parameter list for it exists in any
  reference we could find. `autocad_slice_solid` covers sectioning instead.
- **Materials cannot be created, and carry no density.** There is no automation
  route into Autodesk's library, so an unknown name is refused *with the list of
  what the drawing does have*. And a material is appearance only - MASSPROP
  assumes density 1, so a weight is volume times a density you state.
  Assigning "Steel" does not make anything weigh.
- **Rendering has no automation call.** `-render` is the only route; its prompts
  differ between releases, and script rendering has been reported to drop
  objects. `autocad_render` says both in its own docstring. For a picture to
  look at, `autocad_preview` is instant and needs no padlock.

### Checking

- **NEEDS-CHECKING group F**: 23 new rows, 90 live rows in all.
  `tools/live_check.py --group F` measures 19 of them, including the ones that
  would catch a real error: an oval duct measuring 400 x 200 and not 800 x 400;
  a slice whose two halves add up to the original; a clash check that leaves
  the entity count unchanged; a 1000 tall column that lies down to 100 when
  tipped 90 degrees about X.
- `tests/test_solids_3d.py`: the cutting-plane arithmetic for every named plane
  and seven arbitrary normals, including the vertical case where the helper axis
  has to dodge the normal. 38 tests.
- 1812 offline tests.

## 1.5.0 - 2026-10-26 - 101 tools you can actually find

No new tools. A toolbox nobody can search is worse than a small one, and 47
of the 101 did not say what they were for.

- **Every tool now says when to use it.** All 101 carry an `Examples:`
  section whose bullets are in the words a draftsman would use - *"how many
  metres of DN50 pipe on this layer"*, *"this detail came in at 1:10, make it
  full size"* - and a **`Don't use when:`** naming the better tool where there
  is one (`autocad_count_text` points at `autocad_count_blocks`;
  `autocad_set_variable` points at `autocad_drawing_setup`, which needs only
  the Changes padlock; `autocad_delete_layer` points at freezing instead).
  47 were written for this release; one that was prose became a bullet so the
  index can read it.
- **New resource `autocad://tools`.** The whole toolbox in one place, grouped
  by the padlock it needs, each with its summary and its `Use when` lines. It
  is built from the live registry, so it cannot drift from the code - a tool
  added, renamed or re-levelled appears with no second edit. It touches no
  drawing, so unlike the other four resources it is **not gated**: it answers
  before AutoCAD is open and before Heron is pressed.
- **The server tells connecting AIs to read it**, and to prefer the tool that
  does the whole job in one call - `autocad_batch_draw` over many single
  draws, `autocad_make_shape` over building a standard shape by hand,
  `autocad_dimension_run` over one dimension at a time, `autocad_sequence`
  for a settled list of steps. One call is one undo step for the user.
- **A rule, not a habit.** `tests/test_tool_index.py` fails if any tool lacks
  a `Use when` line, if the index cannot read it, if a wrapped bullet is cut
  off mid-sentence, or if a tool is filed under the wrong padlock. AGENTS.md
  carries it as a Never. 514 new tests; 1627 offline.

### Same five levels as Heron AI's fragments

Checked against `archive/revit_encl/heron_send.py`: Heron AI sends fragments
as `run_fragment_read` / `show` / `write` / `publish` / `admin`. This server's
`core/risk.py` carries exactly those five - READ / VIEW / CHANGE / PUBLISH /
ADMIN, with VIEW being Heron's `show`. The gate is the same idea.

What differs is the unit. A Heron fragment is C# **source sent in at run
time** and compiled by Revit. A tool here is a fixed function already in the
server, with a schema, a level and tests - nothing new can be sent in except
through `autocad_run_lisp`, which is why that one is Admin. So the padlocks
behave the same, and the index above is what makes the fixed set as easy to
reach for as writing a fragment.

## 1.4.0 - 2026-10-26 - The live checks run themselves, and four job prompts

No new tools; still 101. This is the step from "built" and "tested offline"
to **proved in AutoCAD**, plus four prompts that spend the tools in the right
order. Detail: [tools/README.md](tools/README.md),
[docs/03](docs/03-tools-reference.md).

- **`tools/live_check.py`.** One command measures 46 of the 67 live rows in
  [NEEDS-CHECKING](docs/NEEDS-CHECKING.md) and writes the results back with
  their evidence. It works in a scratch drawing it makes and closes itself, so
  the drawing you have open is never touched. `--list`, `--group D|E|all`,
  `--row E4`, `--write`.
- **It measures, it does not merely run.** A cone development's arcs against
  the girths they roll onto (pi x D); a slot's perimeter against 2L + pi x W,
  and that it is one polyline; a 1:100 viewport's `CustomScale` read back off
  the viewport; a solid's base against z=0; the volume a subtract removed
  against pi x r^2 x t; that a sequence with a bad step leaves the entity
  count unchanged; that a bulge becomes a 90-degree arc and centred text is
  centred.
- **The 21 rows it cannot measure say why.** A title block .dwg, the twist
  direction, "the sheet looks right", which sheet sizes a plotter offers,
  which variables a release makes read-only - each is written **NOT RUN** with
  the reason instead of left looking unexamined. A row the padlocks refuse is
  **NOT RUN** too, never PASS.
- **`tools/live_results.py`** replaces only the last cell of a row, keeping
  leading whitespace, the trailing newline and every other cell
  byte-identical, and strips `|` and newlines from the evidence so it cannot
  break the table. Its test runs it against the real register.
- **Four job prompts** in `tools/resources.py`: `make_sheet` (layout, page
  setup, title block, viewport at a scale, saved view), `import_to_shop_drawing`
  (the IFC flow, dry run first, dimensions checked against their geometry),
  `model_part` (profile, extrude or revolve, cut, weigh - and it will not guess
  a density), `shape_from_words` (catalogue, dry run, draw, measure back).
- **Tests that keep both honest.** Every D/E row in the register is either
  measured or given a reason, or the suite fails - so adding a row forces the
  runner to account for it. And every tool a prompt names is checked against
  the registry, so a prompt cannot send the AI after a tool that was renamed.
  52 new tests; 1107 offline.

## 1.3.0 - 2026-10-26 - Complex geometry, annotation and 3D

Server only; the plug-in is unchanged at 1.1.0. 12 new tools, 101 in all.
Everything COM touches is **NOT RUN**: see
[NEEDS-CHECKING group E](docs/NEEDS-CHECKING.md). Detail:
[docs/10](docs/10-geometry-annotation-3d.md).

- **Simple words, complex geometry.** `autocad_make_shape` draws 24 named
  shapes from their dimensions: slot, rounded rectangle, hexagon sized across
  the flats, flange with its bolt circle, steel sections (i/h/c/l/t/shs/rhs/chs),
  elbow with its centreline, duct transition, stair in section or plan, ladder,
  truss, grating, gear, spiral, star, zigzag, and **the flat pattern for a
  reducer** - plus the drafting furniture (detail bubble, section mark, north
  point, scale bar, level mark, revision tag). Each shape is a pure generator
  ([D-30](docs/DECISIONS.md)) drawn through the batch engine, so the geometry is
  tested without AutoCAD, it lands as one undo step, and `coords="ucs"` works
  on all of it. `dry_run` hands back the geometry instead of drawing it.
- **Arcs stay part of their object.** `autocad_batch_draw` polylines now take
  `bulges`, so a slot, a rounded corner, an elbow and a flat pattern are each
  *one* polyline rather than a pile of loose arcs. Text now takes `align` and
  `style`, so a bubble's number sits on its point.
- **Dimension the run, not the dimension.** `autocad_dimension_run` lays out a
  whole run in one call - `chain` (AutoCAD's Continue), `baseline` stepped
  clear of itself, `overall`, or `ordinate` from a datum, on any of the three
  axes. The points are put in order first, and every span is worked out here as
  well as measured by AutoCAD, so a run that does not add up says so.
  `autocad_add_centre_marks` puts the cross on every circle and arc, by handle
  or by layer.
- **Annotation that needs more than one object.** `autocad_add_multileader` is
  one note with as many arrows as it needs, text or block content.
  `autocad_add_table` puts a schedule on the sheet as a real AutoCAD table with
  a title and headings - pair it with `autocad_extract_attributes`.
  `autocad_add_revision_cloud` clouds a boundary, a rectangle or an object's
  own extents as one polyline with bulges, its arc spacing adjusted to divide
  the boundary exactly and its bulge signed so the arcs always face outward.
- **3D.** `autocad_add_solid` (box, wedge, cylinder, cone, sphere, torus),
  placed by the centre of its **base** rather than of its bounding box, which
  is what AutoCAD's own calls do and is never what a drafter means.
  `autocad_extrude_profile` turns a closed 2D profile into a solid by extruding
  (with taper) or revolving, cleaning up the intermediate region afterwards.
  `autocad_solid_boolean` does union, subtract and intersect, checking every
  handle **before** anything is consumed and reporting the volume before and
  after. `autocad_solid_properties` reads volume, centroid, bounding box and
  moments. `autocad_draw_3d_path` draws a pipe route or a helix as one 3D
  polyline. `autocad_set_3d_view` sets a named direction and a visual style and
  needs no padlock, because it changes only what is on screen
  ([D-31](docs/DECISIONS.md)).
- Drafting rules 16-23 added to [docs/07](docs/07-drafting-rules.md) and to the
  server's own instructions.
- 402 more offline tests. The flat pattern is checked the only way that counts:
  its arcs have to be exactly as long as the girths they roll onto. Two real
  faults were found and fixed while writing them - a `color` key that was doing
  double duty as both a filter and a target colour in the layer remapper, and a
  cone-development guard that could never fire while the hazard it was meant to
  catch (a polyline bulge running away near 360 degrees) went unguarded.

## 1.2.0 - 2026-10-26 - Sheets, coordinates and shop drawings

Server only; the plug-in is unchanged at 1.1.0. 14 new tools, 89 in all. Everything COM touches is
**NOT RUN**: see [NEEDS-CHECKING group D](docs/NEEDS-CHECKING.md). Detail:
[docs/09](docs/09-sheets-and-coordinates.md).

- **The UCS, at last.** Every coordinate here is a world coordinate and the modeller's are not, so
  `autocad_status` now reports the drawing's UCS and warns in plain words when it is not the world
  one; `autocad_get_ucs`, `autocad_set_ucs` and `autocad_convert_points` (AutoLISP's `trans`) make
  it workable; and `autocad_batch_draw` takes `coords="ucs"`, converting every point and angle
  before anything is sent — a rectangle square to a turned grid comes out turned. A tilted UCS is
  refused for a flat request rather than guessed ([D-27](docs/DECISIONS.md)).
- **Sheets.** `autocad_create_layout`, `autocad_page_setup` (one sheet or all of them),
  `autocad_place_title_block` (one sheet or all of them, with per-sheet attributes) and
  `autocad_add_viewport`. The viewport's model window is worked out to the viewport's own
  proportions, so 1:50 comes out 1:50; leave the scale out and the largest standard scale that fits
  is chosen; `twist` / `align_to_ucs` makes a rotated plan read upright; and viewports lock by
  default, because an unlocked one gets scrolled and the scale on the title block stops being true.
  Frame to ISO 5457 (20 mm binding edge, 10 elsewhere, title block bottom-right).
- **One location, used everywhere.** `autocad_save_view` and `autocad_list_views` name an area once;
  `autocad_export` gained `area` (`layout`, `window`, `view`, ...) and `scale`, and
  `autocad_add_viewport` takes the same `view_name` — so the area plotted and the area in the
  viewport are the same area.
- **Drawing settings.** `autocad_drawing_setup` takes the scale once and sets DIMSCALE, the
  annotation scale and LTSCALE from it, plus units, precision, snaps, point style and limits;
  `autocad_create_styles` makes text and dimension styles, putting the drawing's own DIM variables
  back afterwards. Both write only from a fixed list in code, which is why they need Changes and not
  Admin ([D-28](docs/DECISIONS.md)), and both report every old value beside its new one.
- **An import into a shop drawing.** `autocad_remap_layers` puts everything on the right layers and
  makes those layers properly (rules match the old layer name *or* the block name, the type, the
  colour or the text; `preset="ifc"` is a starting point, `rules_path` takes an office standard);
  `autocad_tidy_entities` clears the per-object colour / linetype / lineweight overrides that make a
  layer change look like it did nothing, flattens Z, moves geometry off layer 0 and deletes the
  zero-length leftovers. Both default to `dry_run=true`.
- **`autocad_sequence`:** AutoLISP's `progn` as a tool. Several tools in one call, every step's
  arguments checked against that tool's own schema before the first one runs. It refuses Publish and
  Admin steps and a sequence inside a sequence, so it can never spend more than the Changes padlock
  ([D-29](docs/DECISIONS.md)); a test asserts that against every registered Publish and Admin tool
  by name.
- Drafting rules 9-15 added to [docs/07](docs/07-drafting-rules.md) and to the server's own
  instructions, so every AI that connects follows them.
- 286 more offline tests (`tests/test_coords.py`, `test_sheets.py`, `test_settings.py`,
  `test_convert.py`, `test_sequence.py`): all the UCS arithmetic, the sheet arithmetic, the
  plain-words-to-system-variables mapping, the layer and tidy plans, and the sequence's ceiling.

## 1.1.0 - 2026-10-26 - Heron AI for AutoCAD

- The whole Lee Mac study built (D-26): 16 more tools (attributes, numbering, text count / clean /
  replace / align, polyline info, field labels, connected runs, segment labels, place along, place
  from CSV, break at blocks, import from drawing, layouts) and 6 add-ons; 75 tools in all. Live A29.
- Take-off tools from the Lee Mac study (ideas only, our own code, D-26): `autocad_count_blocks`,
  `autocad_total_length`, `autocad_get_dynamic_properties`, `autocad_set_dynamic_properties`.
- Fixes from live check A28: `autocad_list_blocks` counts dynamic copies by real name and skips
  blank names; `.dwg` paths with forward slashes insert; a disconnected COM pointer is retried.
- Drafting rules built in: server instructions + `draw_detail` prompt + docs/07 (D-25).
- New `autocad_make_block`: parts become named blocks in place (D-24). Labels can hang right-aligned.
- New `autocad_add_label`: MTEXT + LEADER in Ajmal's TLD style (L or angled), or a MULTILEADER;
  arrows and dimensions now take DIMSCALE (D-24).

- Removed the `generators/` folder (AHU, CCTV, pole-enclosure scripts); the drawings stay on the PC,
  the scripts in git history at `a443df4` ([D-23](docs/DECISIONS.md)).

- **Live checks on AutoCAD 2027:** 18 rows PASS. From them: units must be checked before any change
  (D-19); a double-click on a padlock counts once (D-20); "press Heron" is said before the units rule;
  `HERON_CONVERSATION_ID` for scripts. Batch drawing no longer loads a file, so AutoCAD's security box is gone (D-21), and its input goes
  through the plug-in with echo off: clean command history and about 8x faster (D-22). The Keep box
  works from the keyboard (focus, blue border, Enter, Esc), and a double-click within 1.5 s counts once.

- **Renamed Heron AI for AutoCAD** ([D-12](docs/DECISIONS.md)); repository `Ajmalpshaik/Heron-AutoCAD`.
- **New plug-in** `autocad/`: ribbon tab Heron / AI Bridge, connect button (lit / dark heron),
  Changes, Publish, Admin and Ask to Keep padlocks, Bridge Status window, READING / CHANGING / DONE /
  STOPPED banner, Keep or Discard, commands `HERON*`. Builds for AutoCAD 2021-2027 ([D-13](docs/DECISIONS.md)).
  **Not yet run live** ([NEEDS-CHECKING](docs/NEEDS-CHECKING.md)).
- **Every tool is gated** by the plug-in: risk level per tool, padlocks, one chat at a time,
  wrong-drawing guard, Keep or Discard, audit log ([D-14](docs/DECISIONS.md)).
- A write AutoCAD interrupts is never re-run: "outcome unknown" instead ([D-15](docs/DECISIONS.md)).
- Created objects are read back by handle (`verified`).
- New tools: `autocad_preview` (PNG back to the AI), `autocad_check_standards`,
  `autocad_extract_attributes`. New resources `autocad://drawing/{status,layers,blocks,styles}` and
  prompts `check_standards`, `draw_from_spec`. New start options `--read-only`, `--no-bridge`.
- `tools/build_plugin.py`, `tools/install_plugin.py`, `tools/check_structure.py`; CI builds the
  plug-in three ways and runs the bridge tests.
- `pyproject.toml` now says `mcp>=2.0` (the code needs 2.x).

## 2026-10-26 - Repository and documentation

- Made the repository public ([D-10](docs/DECISIONS.md)).
- Took the generated drawings out of git, including from all past commits; they stay on the PC only
  ([D-11](docs/DECISIONS.md)).

- Put the project under git and pushed it to a private GitHub repository, `Ajmalpshaik/AutoCAD-MCP`.
- Re-arranged the folders into parts, the way Heron AI is laid out ([D-05](docs/DECISIONS.md)):
  `drawings/source/` -> `generators/`, the AHU outputs -> `drawings/AHU/`, `scripts/` -> `tools/`,
  the stopped Revit enclosure experiment -> `archive/revit_encl/`.
- Generators no longer carry a typed `D:\...` path; all folders come from `generators/paths.py`.
- Wrote the documentation set: AGENTS, CONTRIBUTING, SECURITY, a README per folder, and `docs/`
  (index, project map, overview, architecture, tools reference, generators, known limits, decisions,
  handover, roadmap).
- Added GitHub CI (ruff + offline tests on Windows), issue and pull-request templates.
- Fixed `.codex/config.toml`, which still pointed at an old folder on the owner's PC.

## 2026-10-22 - CCTV pole enclosure detail

- `generators/encl_detail.py` and `encl_run.py`: A1 installation detail of the 400x400x120 pole
  enclosure, Type A (1 camera) and Type B (2 cameras). Fibre type still TBC.

## 2026-10-21 - CCTV drawing package

- 42-sheet CCTV package for a sample B1+G+4 building to MOI SSD (Qatar) rules, `generators/cctv_*.py`.

## 2026-10-19 - Local setup repaired, PDF export fixed

- Rebuilt the broken `.venv`; pointed `.mcp.json` at it.
- `autocad_export` PDF works on AutoCAD 2027: configure the layout for the pc3, then plot with the
  path only. Accepts `paper_size` (`A3`, `A1 portrait`). Pinned by `tests/test_export.py`.
- AHU-01 11-sheet package generated, `generators/ahu_*.py`.

## 1.0.0 - 2026-08-25

- First version: 50 tools, COM worker thread, AutoLISP batch drawing, offline and live tests.
