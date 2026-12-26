# Changelog, full text: 1.9.0 to 1.10.0

The long, technical record of these releases, for developers and for looking something up. **What each release brings, in plain
words, is in the [CHANGELOG](../../CHANGELOG.md).**

This is what was written when the work was done, so it speaks of that day: "NOT RUN" means not run in AutoCAD **then**. What has been
checked since is in [NEEDS-CHECKING](../NEEDS-CHECKING.md). The text is word for word. Only the paths of the links were
changed when it moved to this page.

- [1.10.0 - 2026-12-13 - A build for AutoCAD 2020; the fixes from the live run of 2026-12-02](#1100---2026-12-13---a-build-for-autocad-2020-the-fixes-from-the-live-run-of-2026-12-02)
- [1.9.2 - 2026-12-03 - The wipeout and flat views / section fixes](#192---2026-12-03---the-wipeout-and-flat-views--section-fixes)
- [1.9.1 - 2026-12-01 - The same tools as 1.9.0, released again](#191---2026-12-01---the-same-tools-as-190-released-again)
- [1.9.0 - 2026-11-24 - Faster reads, safer undo, and the fixes since 1.8.1](#190---2026-11-24---faster-reads-safer-undo-and-the-fixes-since-181)

---

## 1.10.0 - 2026-12-13 - A build for AutoCAD 2020; the fixes from the live run of 2026-12-02

**Heron AI for AutoCAD plug-in 1.10.0, with server 1.12.0 inside.** Prepared for tag `v1.10.0` with
`HeronAutoCAD-1.10.0-setup.exe`, `HeronAutoCAD-1.10.0-win64.zip` and `checksums.txt`, built by
`release.yml` from the tagged code. The owner asked on 2026-12-13 for this release after the AutoCAD 2020
build. Both the plug-in and the server changed, so **install them together**. **Nothing in this release
was run in AutoCAD**: the 2020 build has never been run at all (no PC with AutoCAD 2020), and the D-157
and D-158 fixes were tested offline only. Not code-signed, by the owner's decision (#164).

**AutoCAD 2020 has a Heron build** ([D-159](../DECISIONS.md)): the plug-in is now built four ways.
The new one is for AutoCAD 2020 (.NET Framework 4.7, against Autodesk's 2020 reference), in
`Contents/R23` of the bundle; AutoCAD 2020 picks it by itself. It compiled with no change and the bridge
tests pass on it. **It has never been run in AutoCAD 2020: no PC with it (group BN in
[NEEDS-CHECKING](../NEEDS-CHECKING.md) is NO MACHINE).** PDF import still refuses 2020. AutoCAD 2019 is
not covered.

**A new layer says DONE** ([D-158](../DECISIONS.md)): `autocad_create_layer` answered NOTHING
CHANGED after making a layer, because the plug-in counts drawing objects and a layer is not one. A new
layer (also from `autocad_set_current_layer`) and the layer state `autocad_isolate_layers` saves or
deletes are now listed in `before_after`, and the first line names them: "DONE - layer M-DUCT created;
...". NOTHING CHANGED stays for a layer already exactly as asked. **Tested offline only; row BM1 in
[NEEDS-CHECKING](../NEEDS-CHECKING.md) is NOT RUN.**

**Fixes from the live run of 2026-12-02** ([D-157](../DECISIONS.md)): about 3,400 prepared steps
played on AutoCAD 2027 (plug-in 1.9.0, server 1.11.0) finished, but only with workarounds. These make
the workarounds unneeded. **Tested offline only; live rows BL1 to BL8 in
[NEEDS-CHECKING](../NEEDS-CHECKING.md) are NOT RUN.** BL4 and BL5 need the plug-in built from this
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

- **The reads after 1.8.1 are named for plug-in 1.9.0 (2026-11-24, [D-155](../DECISIONS.md)).**
  `bridge.READS_1_9` holds `block_references`, `block_definitions`, `entity_lengths`, `entity_texts`,
  `block_attributes`, `entity_properties` and `layer_objects`, with `READS_1_9_SINCE = "1.9.0"`; the
  space filter (DXF 410) of the preview's extents read goes with them. `NEWER_READS` is empty again,
  for the next reads. The capability manifest and `docs/TOOL-CATALOGUE.md` now say "from plug-in
  1.9.0" for the tools that use them (the preview too), instead of no version. Nothing a tool does
  changed: a 1.8.x plug-in is still asked and says it does not have the read. The seven reads then
  go over COM with the same answer (D-114); the preview then frames EXTMIN/EXTMAX as before, which
  can still reach an erased object. Tested offline only.
- **A sheet's extents preview no longer frames an object that was erased (2026-11-23,
  [#281](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/281), [D-154](../DECISIONS.md)).** As D-151 did
  for model space: on a sheet layout `autocad_preview()` now asks the plug-in to measure what is on the sheet
  (DXF 410 with the sheet's name), leaving out the sheet's own overall viewport (the paper-space view, whose box
  is the screen, not the sheet); the floating viewports count. When that box is well inside PEXTMIN/PEXTMAX the
  picture is a window over it and `extents_note` says why. No plug-in, or one built before this change: as
  before. Needs the new plug-in. Tested offline only; live row AM9 NOT RUN (the runner measures it).
- **Reading a property an object does not have is answered at once, not as a lost connection (2026-11-23,
  [#280](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/280), [D-153](../DECISIONS.md)).** As D-149 did
  for sets: pywin32 gives "AutoCAD.AcDbLine.Radius" both when AutoCAD is busy and when the object has no such
  member, so a read of a line's Radius by mistake was asked again for ten seconds and came out as "Lost the COM
  connection". Only after a read has failed, the server now asks the object for the name: not there is a plain
  error at once naming it ("AutoCAD has no property or method 'Radius' on this object ... AutoCAD was not
  busy"); a busy AutoCAD is still asked again. `hasattr` and `getattr` defaults read it as "not there", as
  before. Server only. Tested offline only; live rows AL10 (the runner measures it) and AL11 NOT RUN.
- **Flat views can show hidden lines; a section line can jog (2026-11-23,
  [#171](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/171), [D-152](../DECISIONS.md)).**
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
  [#269](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/269), [D-151](../DECISIONS.md)).** AutoCAD shrinks
  EXTMIN/EXTMAX only on ZOOM Extents, so after an erase `autocad_preview()` could still reach the erased object
  and show the sheet small. In model space the preview now asks the plug-in to measure the objects themselves
  (its `entity_extents` filter takes the space, DXF 410); when that box is well inside EXTMIN/EXTMAX the picture
  is a window over it and `extents_note` says why. No plug-in, or an older one: as before. Needs the new
  plug-in. Tested offline only; live row AM8 NOT RUN (the runner measures it).
- **`autocad_etransmit` points the packed drawings at the files beside them (2026-11-23,
  [#160](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/160), [D-150](../DECISIONS.md)).** As eTransmit
  does, the xref, image and PDF / DWF / DGN underlay paths saved in the packed drawing and each packed xref
  drawing are set to the bare file name of the file in the pack. The new plug-in operation `retarget_pack_paths`
  does it in a copy opened as a side database, never in the drawing on screen: the original stays untouched.
  A name two files share, or a file that was missing, keeps its path; the answer (`paths`) and the report list
  every path set and kept. A plug-in without the operation packs as before and says so. Tested offline only;
  live rows AD14 and AD15 NOT RUN. Needs the new plug-in.
- **A property AutoCAD will not set is answered at once, not as a busy AutoCAD (2026-11-23,
  [#270](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/270), [D-149](../DECISIONS.md)).** pywin32 gives
  "Property '...' can not be set." both when AutoCAD is busy and when the object has no such property or turns
  the value down, so a real refusal was asked again for ten seconds and came out as "Outcome unknown: AutoCAD
  went busy" (that was #40). The server now asks the object itself: a property it does not have, or a value it
  refuses, is a plain error at once naming the property ("AutoCAD has no property 'CustomScale' on this
  object ... AutoCAD was not busy"); a busy AutoCAD is still asked again as before. Server only. Tested offline
  only; live rows AL8 (the runner measures it) and AL9 NOT RUN.
- **Attribute writes are one transaction in the plug-in: only the changed cells, all or none (2026-11-23,
  [#200](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/200), part of [#74](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/74),
  [D-148](../DECISIONS.md)).** After the plug-in has read the blocks (D-138), `autocad_set_attributes` and
  `autocad_apply_attribute_sheet` write their planned cells with the plug-in's new Change operation
  `write_attributes`: only the cells the modeller changed (D-69), every one in one transaction. A block gone, a tag
  gone or a cell AutoCAD will not take (a locked layer) now refuses the whole write with "Nothing was changed",
  where COM wrote the rest and listed the cell as failed. COM stays the fallback: a read over COM, an older plug-in,
  or a multiline, constant or field attribute the plug-in does not write yet. Tested offline only (both tools run
  both ways over one fake drawing, answers and attributes compared, and through the real gate); not tested in
  AutoCAD: live rows BK1-BK7 NOT RUN.
- **The layer merge is one transaction in the plug-in: all of it or none (2026-11-23,
  [#199](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/199), part of [#74](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/74),
  [D-147](../DECISIONS.md)).** `autocad_merge_layers` reads the objects on the old layers with the plug-in's new
  Read operation `layer_objects` (in the COM read's order, so the preview and counts are the same), then makes the
  merge with the new Change operation `merge_layers`: the planned objects moved and the empty old layers purged in
  one transaction. One object that will not move now refuses the whole merge with "Nothing was changed", where COM
  moved the rest and listed it as failed. COM stays the fallback for each half (an older plug-in, an answer it
  cannot read as COM's). The padlock, `confirm=true`, the one undo step and Keep or Discard are unchanged. New
  helper `_shared.faster_change`. Tested offline only (the merge run both ways over one fake drawing, answers and
  drawings compared, and through the real gate); not tested in AutoCAD: live rows BJ1-BJ7 NOT RUN.
- **`autocad_overkill(tidy_polylines=true)` tidies a polyline that goes back over itself (2026-11-23,
  [#159](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/159), [D-146](../DECISIONS.md)).** AutoCAD
  OVERKILL's "optimize segments within polylines": zero-length segments, a doubled stretch at a polyline's end
  and a zig-zag along one straight line or circle are listed under `rebuild` with the segments going, and the
  confirm (same `plan_id`, same undo step) sets that polyline's vertices and bulges again from vertices it
  already had. A spike part way along, an old-style 2D polyline and one whose width changes along it are left,
  with why. Off by default, so nothing changes for a call without it. Tested offline only; live row AD13 NOT RUN.
- **The standards check's objects are read by the plug-in in one go (2026-11-23,
  [#196](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/196), part of [#74](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/74),
  [D-145](../DECISIONS.md)).** `autocad_check_standards`' entity rules (nothing on layer 0, ByLayer colour and
  linetype, overlapping dimensions) ask the plug-in's new Read operation `entity_properties` for every object's
  handle, class, layer, colour, linetype and a dimension's box, instead of 5-6 COM round trips per object; the
  rules stay in Python and one loop reads COM objects and the plug-in's rows alike. COM stays the fallback: an
  older plug-in (1.8.0 and 1.8.1 do not have it), an answer it cannot read as COM's, or a true colour the colour
  rule needs. Over COM the check now reads colour and linetype only when a rule asks for them. Layers and the
  reference drawing compare stay COM's. Tested offline only (the check run both ways over one fake drawing and
  compared as text); not tested in AutoCAD: live rows BI1-BI5 NOT RUN.
- **Lengthen, and a fillet or chamfer between a line, an arc and a polyline's end (2026-11-23,
  [#154](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/154), [D-144](../DECISIONS.md)).** New tool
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
  [#258](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/258), [D-143](../DECISIONS.md)).** Every plug-in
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
  [D-142](../DECISIONS.md)).** Rows V1, V4, V6 and V7 of NEEDS-CHECKING group V typed OPEN, CLOSE and PURGE,
  which Heron refuses before sending, so no box could open. They now use AutoLISP's alert box through
  `autocad_run_lisp` with Admin on (the watch presses Esc; the box's title is read from the answer) and the
  runner measures them, each with a good and a bad recording; `DIALOG_COMMANDS` is not loosened. New helper
  `live_common.addin_log_lines()`. Not tested in AutoCAD: live rows V1, V4, V6, V7 NOT RUN. `build_plugin.py`
  ignored `*.pdb` with a case-sensitive pattern, so an upper-case `.PDB` was copied on Linux and
  `test_the_bundle_leaves_pdb_files_out` failed in cloud sessions; the ignore now ignores the letter case on every OS.
- **Sheet-tab and preview bugs (2026-11-23, [#39](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/39),
  [#40](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/40), [#41](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/41),
  [D-141](../DECISIONS.md)).** `autocad_create_layout` over COM no longer answers "Outcome unknown: AutoCAD
  went busy" for a sheet it made: the page setup set `CustomScale`, which a layout does not have
  (`SetCustomScale` now, also for the PDF export), and centred a layout plot, which AutoCAD refuses; the
  plot style table now gets written. `autocad_status` on a sheet tab reads the space and tab from TILEMODE
  and CTAB, says `viewport_active` when the sheet's viewport is active, and never fails on the caption or
  version; `space="paper"` draws on the sheet on screen even when COM's active layout lags it; a COM error
  in the gate's first look is an answer, not a bare "Exception occurred". `autocad_preview` of a whole
  sheet whose text cannot read in one picture adds the four close-ups by itself (`detail_added`;
  `detail=1` for one picture). Tested offline only; live rows D8, D20, D33 and AM7 NOT RUN.
- **Replace-shaped edits D-136 did not cover get the whole-change question (2026-11-23,
  [#255](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/255), [D-140](../DECISIONS.md)).** A join,
  explode, trim or break run as a step of `autocad_sequence` or a saved command makes the whole call a
  replace job: Heron's UNDO mark first, refused with none, and "Undo the whole change" takes back the whole
  sequence, not only the erased objects. `autocad_solid_boolean`, `autocad_associative_array`,
  `autocad_make_block` (in place of the objects) and `autocad_add_region` (with `erase_outlines`) are replace
  jobs too. The gate now gets each call's arguments from `tool_errors`. The runner gives each BG row its
  reason (a person answers the box). Tested offline only; live rows BG1-BG8 NOT RUN.
- **The live-check runner covers groups AU, AV, AW, AX, AZ, BA, BB, BC, BD, BE and BF, part 2 of
  [#222](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/222), which it closes (2026-11-23, follows [D-118](../DECISIONS.md)).**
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
  [D-137](../DECISIONS.md)).** A super hatch refused after attaching its xref no longer raises the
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
  [#222](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/222) (2026-11-23, follows [D-118](../DECISIONS.md)).**
  New files `tools/live_check_sheets.py` (AF), `live_check_drawtools.py` (AI), `live_check_solids.py` (AR),
  `live_check_standards.py` (AT) and `live_check_setup.py` (AK, AY), each with an offline test holding a good and
  a bad recording per check. 28 rows are measured from the tools' own answers (AF2, AF4; AI1-AI6, AI8,
  AI10-AI13; AR1-AR11; AT3, AT5, AT7, AT8) and the other 51 have their reason: the setup program, the
  installer on a shared server, anything that erases or needs Ask to Keep on, a plug-in older than the change,
  the office standard's own file, or a look at the screen. AT5 and AT7 run only on a PC with no office layer
  standard and are said as not run this time on one that has it. No rule is new (no D-135), no tool changed.
  **Run only against recorded answers, never in AutoCAD.**
- **A layer, style, block, view or other table name with a line break, tab or Esc in it is refused
  (2026-11-23, [#249](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/249), [D-139](../DECISIONS.md)).**
  `validate_name` now refuses any control character, on the name as given (before the ends are
  stripped), with the same plain sentence D-133 uses for a view name. Every caller was read; none
  needed a change. Tested offline only; live rows BF1-BF2 NOT RUN.
- **Block attributes read by the plug-in in one go (2026-11-23, [#198](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/198),
  [D-138](../DECISIONS.md)).** `autocad_extract_attributes`, `autocad_export_attribute_sheet` and the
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
  [#212](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/212), [D-136](../DECISIONS.md)).**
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
  [#197](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/197), [D-134](../DECISIONS.md)).**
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
  [#210](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/210), [D-133](../DECISIONS.md)).**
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
  [#234](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/234), [D-132](../DECISIONS.md)).**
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
  [#190](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/190), [D-128](../DECISIONS.md)).**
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
  [#244](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/244), [D-130](../DECISIONS.md)).**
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
  [#157](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/157), [D-129](../DECISIONS.md)).**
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
  [#185](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/185), [D-131](../DECISIONS.md)).** On a
  shared server, a colleague's AutoCAD in their own Windows session no longer blocks your install,
  update or uninstall. Your own AutoCAD still does, in any of your sessions, connected or not. When
  Windows will not say who owns an `acad.exe`, Heron still refuses. Tested offline with made-up
  process lists; the live row on a real shared server (AY1) is NOT RUN.
- **Release polish (2026-11-23, [#232](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/232),
  [D-131](../DECISIONS.md)).** `checksums.txt` has LF line endings, so `sha256sum -c` works on Linux
  and macOS. The plug-in bundle no longer carries `.pdb` debug files; the release build and the
  setup check fail if one appears.
- **Block counts read by the plug-in in one go (2026-11-23, [#192](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/192),
  [#194](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/194), [D-127](../DECISIONS.md)).**
  `autocad_count_blocks` (with `include_nested` too) and `autocad_list_blocks` ask the plug-in's new
  Read operations `block_references` and `block_definitions` instead of a COM round trip per block,
  per dynamic property and per item inside each definition. COM stays the fallback, with the same
  answer: plug-ins 1.8.0 and 1.8.1 do not have these operations, so the tools read over COM there.
  Each dynamic property value goes with its type, so a whole-number distance is still `50.0`, not
  `50`, and a count by size does not split in two. **Tested offline only**
  (`tests/test_plugin_block_reads.py` runs both tools both ways over one fake drawing and compares
  the text; `BlockTallyTests.cs` the plug-in side). Live rows AU1-AU8 NOT RUN.
