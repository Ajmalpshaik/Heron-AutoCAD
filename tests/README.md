# tests

For developers and AI agents. These are the Python tests of Heron's server and of the tools in `tools/`. The C# tests of the plug-in
are in [`autocad/Heron.AutoCAD.Bridge.Tests`](../autocad/README.md).

| I want to | Go to |
|---|---|
| run the tests | [Run them](#run-them) |
| know how they stay away from a real AutoCAD | [No offline test reaches AutoCAD](#no-offline-test-reaches-autocad) |
| find the test of a subject | [Which file tests what](#which-file-tests-what) |
| write a new one | [Rules](#rules) |

---

## Run them

**Offline.** This is what CI runs, and it needs no AutoCAD:

```bash
.venv\Scripts\python.exe -m pytest -m "not live"
```

**One file,** while you work:

```bash
.venv\Scripts\python.exe -m pytest tests/test_gate.py
```

**The plug-in's tests:**

```bash
dotnet test autocad/Heron.AutoCAD.Bridge.Tests
```

**Live**, only on your own PC, with AutoCAD and a drawing open. Each test works in a drawing of its own:

```bash
.venv\Scripts\python.exe -m pytest -m live
```

How many tests there are: `pytest --collect-only -q`.

**On Linux:** `PYTHONPATH=src python -m pytest -m "not live"`. The tests that need Windows itself are reported skipped with the
reason, and so is the bridge's named-pipe test in C# (`[WindowsFact]`). Windows CI runs them all.

## Rules

- **Never edit a test just to make it pass.**
- **A passing offline test is not a proof that AutoCAD does the same.** What only AutoCAD can prove gets a row in
  [NEEDS-CHECKING](../docs/NEEDS-CHECKING.md).
- A new subject gets a file of its own, and its first lines say what it covers. Add it to the tables below.

## No offline test reaches AutoCAD

These files keep it so, and are not tests themselves:

| File | What it does |
|---|---|
| `conftest.py` | For every test: switches the bridge off, and moves `%LOCALAPPDATA%` and `%APPDATA%` to a temp folder. Off Windows it puts the stand-ins in `winstubs/` on the path. On Windows it puts a limit on the wait in Python's own `socketpair`, where full runs stood still ([D-179](../docs/DECISIONS.md)) |
| `no_autocad.py`, `childguard/` | Close every road to a real AutoCAD that is open, for the tests and for a Python script a test starts (`childguard/sitecustomize.py`). So fake the drawing, or mark the test `live` (D-179) |
| `fake_autocad.py` | A real Windows process that stands in for one AutoCAD |
| `live_fakes.py`, `live_rows.py`, `recordings/` | Play recorded AutoCAD answers into a live check |
| `winstubs/` | Stand-ins for pywin32, used **only** where it is not installed ([README](winstubs/README.md), [D-72](../docs/DECISIONS.md)) |

---

## Which file tests what

Only `test_live.py` needs AutoCAD. "Fake" means that the test plays the part of AutoCAD, of the plug-in or of both. "D-175" is an
entry in [DECISIONS](../docs/DECISIONS.md) and "#41" an issue. Click a subject to open it.

<details>
<summary><b>The gate, the padlocks and the connection</b></summary>

| File | Covers |
|---|---|
| `test_gate.py` | Gate order, audit line, wrong-drawing guard, Keep or Discard, no retry after a write began, read-back |
| `test_heron.py` | Every tool has a level, `--read-only`, `autocad_preview` (also through the MCP layer) |
| `test_bridge.py` | The Python end of the pipe, against a fake plug-in: address file, dead-AutoCAD clean-up, token, refusals, hung-pipe timeout |
| `test_padlocks_from_plugin.py` | The padlocks read from the connected AutoCAD, not from a file; `autocad_why` naming a Windows policy hold (D-59, D-60) |
| `test_padlock_guard.py` | The guard hook for Claude Code in `.claude/`: refuses writing Heron's settings file or its policy key (D-59) |
| `test_publish_guard.py` | A raw command or AutoLISP may not save, plot or export (D-47) |
| `test_dialog_answer.py` | A command can name one button for one box it expects (#101, D-74) |
| `test_several_autocads.py`, `test_sessions.py` | Two and three AutoCADs: each reached by its process, a busy one, one that is gone, the words to choose by, a job staying where it began, letting go of the hold (D-49, D-164, D-165) |
| `test_other_session_words.py` | The refusal "another AutoCAD session" names both drawings and the call that clears it |
| `test_drawing_events.py`, `test_opened_drawing_is_checked.py` | The wrong-drawing guard reads the plug-in's document events (D-98); a drawing Heron opened is ready, every other opening still needs `autocad_status` (D-175) |
| `test_closed_drawing_never_read.py`, `test_job_stays_in_its_drawing.py` | A drawing that was closed is never read again (D-191); a change goes into the drawing the gate checked, or nowhere (D-197) |
| `test_stopped_call.py` | A call the chat stops at every point, a question left open, the chat's program closing (D-184) |
| `test_tools_tell_the_gate.py`, `test_writes_are_told.py` | A tool that writes tells the gate so, and a failed file job never says "press Ctrl+Z" (D-184) |
| `test_diagnose.py` | Diagnose Heron, and `autocad_show` |

</details>

<details>
<summary><b>A busy or a lost AutoCAD</b></summary>

| File | Covers |
|---|---|
| `test_busy_answers.py` | A busy answer names the command AutoCAD is in, and whether the change happened (#47) |
| `test_busy_autocad_1118.py` | A short busy moment does not stop a run |
| `test_busy_refusals.py`, `test_busy_sweep.py`, `test_busy_block_table_light_copy.py` | Busy goes up as busy, never as a failure, a missing name or a default (D-100, D-128) |
| `test_disconnected.py`, `test_lost_or_not_answering.py` | A lost pointer is built again; AutoCAD gone, or running and silent: the words, and no extra try (D-175) |
| `test_member_missing.py`, `test_property_refused.py` | A property the object does not have, or will not set, answers at once (D-153, D-149) |
| `test_undo_command_retry.py` | A busy retry never sends UNDO, U, REDO, MREDO or OOPS twice (D-15) |

</details>

<details>
<summary><b>What a change answers, undo, and the log</b></summary>

| File | Covers |
|---|---|
| `test_answers.py` | The plain first line of every change (DONE / NOTHING CHANGED / REFUSED / OUTCOME UNKNOWN), and dry runs (D-62, D-63) |
| `test_change_counts.py` | What was counted is named by type and never pinned on the job; the one reason an undo is refused; one undo instruction (D-162) |
| `test_before_after.py` | Old -> new for each object on the modify, attribute, find-replace, dynamic block, layer and variable tools; no undo step when nothing differs |
| `test_undo_guard.py`, `test_undo_in_the_right_drawing.py` | Undo Heron's last change is refused when anything of the modeller's came in between that Heron can see (D-184); UNDO Back and the look after it, only in the drawing with Heron's mark (D-179) |
| `test_undo_groups.py`, `test_regen_inside_undo_mark.py` | One job is one undo step, with the settings Heron puts in for it (D-211) and its regen (D-196) |
| `test_honest_log.py` | A failure that comes back as an answer is logged as one; a change undone whole counts nothing (D-175) |
| `test_quiet.py`, `test_progress.py` | Quiet answers (#44); the "still working" notes |
| `test_unknown_inputs.py`, `test_unused_names.py` | A parameter the tool does not have is refused (D-161); a name inside a list that it does not read is refused, or named in the answer (D-178) |
| `test_memory_and_checks.py`, `test_companion.py` | Check lists, project notes, activity and undo-last (D-52 to D-54); the Companion page (D-71) |
| `test_why_and_gaps.py` | `autocad_why`, `autocad_gaps`, the reason words of the audit, its fallback folder (D-67) |

</details>

<details>
<summary><b>Commands, AutoLISP and batches</b></summary>

| File | Covers |
|---|---|
| `test_batch_chunks.py`, `test_quiet_pieces.py`, `test_lisp_split.py`, `test_lisp_long_lines.py` | AutoLISP sent in short pieces, never loaded from a file, cut only between its forms (D-76, D-98); no line that AutoCAD freezes on (D-202) |
| `test_left_open.py` | A command left waiting is ended by Heron, one that works is left alone, and views need no typing (D-210) |
| `test_batch_fills.py`, `test_batch_space.py`, `test_batch_ucs_same.py`, `test_batch_first_start.py` | The batch's text, hatch and dimension steps (D-96); the space asked for; the same object in world and in a set UCS (D-182); a batch typed but never started is sent once more |
| `test_lisp_control_chars.py`, `test_typed_text.py` | Text can never end its AutoLISP string early (#207); control characters refused on the command line (D-133) |
| `test_run_lisp_errors.py`, `test_run_lisp_guard.py`, `test_run_lisp_expect_retry.py` | A LISP error answered at once with AutoCAD's own message; no command left open; a named button asked for once |
| `test_sequence.py`, `test_step_names.py`, `test_step_outcomes.py` | `autocad_sequence`; what a step does not use is named, and a step that did not finish counts as failed (D-180) |
| `test_steps_file.py`, `test_play_steps.py`, `test_play_record.py`, `test_play_drawing.py` | A long prepared job: its file, the steps through the real gate, how far it got (D-176), and that it stays in its drawing (D-180) |
| `test_object_array.py` | A flat list for AutoCAD, also of objects that are collections |

</details>

<details>
<summary><b>Drawing, text, labels and dimensions</b></summary>

| File | Covers |
|---|---|
| `test_offline.py` | All tools registered, input checks, AutoLISP made, VARIANT and unit helpers |
| `test_shapes.py`, `test_shapes3d.py` | The shapes by name; the duct run and the pipe spool |
| `test_drafting.py`, `test_drafting_plugin.py`, `test_draw_extra.py` | Splines, multilines, wipeouts (D-97); construction lines, regions, donuts, divide and measure (D-108) |
| `test_coords.py`, `test_draw_ucs.py` | The UCS sums, and `coords='ucs'` on the draw and modify tools (D-96) |
| `test_hatch_loops.py`, `test_patterns.py` | Separate hatch pieces and islands; `.pat` and `.lin` files |
| `test_annotate.py`, `test_annotation_scales.py`, `test_create_styles_plugin.py` | Revision clouds; annotative objects (D-81); multileader and table styles (D-104, D-105) |
| `test_label.py`, `test_label_arrow_room.py`, `test_batch_labels.py` | The leader rules (TLD), room for the arrowhead (#336), many labels in one step |
| `test_dimension_run.py`, `test_dim_style_run.py`, `test_dimensions_edit.py` | Runs of dimensions and centre marks; a named style; DIMSPACE and DIMBREAK (D-80) |
| `test_tables.py`, `test_table_size.py`, `test_add_table_columns.py`, `test_missing_style_cleanup.py` | Tables from Excel and cell edits (D-83); a table's real size; alignment for each column (#317); a missing style leaves nothing behind |
| `test_text_tools.py`, `test_replace_visible_words.py`, `test_find_signs.py` | Text tools; find and replace on the words seen, every format code kept; a sign typed as a code (`%%c50`) found as Ø50 and as typed (D-182) |
| `test_drafting_rules.py`, `test_settings.py` | The drafting rules ship inside Heron; drawing settings in plain words |

</details>

<details>
<summary><b>Finding, measuring and editing</b></summary>

| File | Covers |
|---|---|
| `test_find_and_list.py`, `test_find_text_places.py` | Blocks by real name, type names, answers that fit the chat, extents after an erase (D-168); the text search in labels, dimensions, tables and blocks, and what it says it left out (D-185) |
| `test_takeoff.py`, `test_geometry.py`, `test_geometry_tools.py` | Counts, lengths and areas; the geometry behind them; field labels, blocks along a run and from a CSV |
| `test_polyline_kinds.py`, `test_old_polyline_corners.py` | 2D and 3D polylines told apart (D-179); the corners of the three kinds of polyline (D-182) |
| `test_edit2d_geometry.py`, `test_edit2d_tools.py`, `test_edit2d_lengthen.py`, `test_break_arcs.py` | The 2D edits (D-78, D-79, D-144); breaks at blocks on arcs (D-97) |
| `test_offset_side.py` | An offset goes to the side it says, whatever the curve (D-212) |
| `test_delete_by_rule.py` | Erasing by handle as always, and by a rule: refusals, the agreed count, what stays (D-174) |
| `test_overkill.py`, `test_cleanup_refs.py`, `test_convert.py`, `test_flatten_heights.py` | Overkill (#112); boundary, eTransmit, underlays and clips; an import made into a shop drawing; `flatten_z` (D-182) |
| `test_own_space.py` | Blocks along a run and length labels stay on the sheet they are on (D-182) |
| `test_addons.py`, `test_adn_tools.py` | The small additions from the [Lee Mac study](../docs/08-lee-mac-study.md) and the [ADN study](../docs/11-adn-repos-study.md) |
| `test_ribbon_gaps_part2.py` | Associative arrays, tiled viewports, hyperlinks, geographic location (D-110, D-111) |

</details>

<details>
<summary><b>Layers, blocks, references and files</b></summary>

| File | Covers |
|---|---|
| `test_layer_states.py`, `test_plugin_merge_layers.py`, `test_layer_material.py` | Layer states, isolate, merge (D-81, D-147); a layer's material (D-173) |
| `test_layers_and_answers_1226.py`, `test_layer_names_as_given.py` | Deleting a layer touches only that layer, refusals with their true reason, and no name used as a wildcard unasked (D-183); a layer named with `.` or `#` is that layer only (D-182) |
| `test_layer_standard.py` | The layer standard file, the example that ships, the office's own CSV (D-120) |
| `test_make_block.py`, `test_block_attributes.py`, `test_block_insides.py`, `test_list_blocks.py`, `test_insert_path.py` | Making a block; its attributes and ATTSYNC (D-82); what is inside one (D-173); counting by real name; a `.dwg` path that AutoCAD takes |
| `test_attribute_sheet.py` | Attributes to Excel and back (D-69) |
| `test_xrefs.py`, `test_drawing_tools.py`, `test_drawing_copy.py` | Xrefs; styles and layouts from another drawing; objects copied between drawings (D-83) |
| `test_read_file.py`, `test_pdf_import.py` | DXF and DWG files with AutoCAD closed (D-92); PDF Import (D-106) |
| `test_plugin_reads.py`, `test_plugin_block_reads.py`, `test_plugin_attribute_reads.py`, `test_plugin_length_text_reads.py`, `test_plugin_standards_reads.py`, `test_plugin_attribute_writes.py` | What the plug-in reads or writes in one go gives the same answer as over COM (D-114, D-127, D-134, D-138, D-145, D-148) |

</details>

<details>
<summary><b>Sheets, PDF and preview</b></summary>

| File | Covers |
|---|---|
| `test_export.py` | The PDF export order that works on AutoCAD 2027 (D-04) |
| `test_sheets.py`, `test_sheet_arithmetic.py`, `test_sheets_plugin.py` | Paper, scales, frames, viewport windows; sheets by the plug-in, the drawing list, one PDF from several drawings (D-90, D-91) |
| `test_sheet_changes_1226.py`, `test_sheet_tab_bugs.py`, `test_create_layout_cleanup.py`, `test_layout_viewport_variable.py` | Page setup by window, true sheet copies, changing a viewport (D-166); a new sheet's page setup (D-141); no half-made sheet; the variable LAYOUTCREATEVIEWPORT |
| `test_show_layout.py`, `test_save_view_layout.py` | A tab brought to the front (D-163); a saved view never deletes a layout's view (D-128) |
| `test_preview_extents.py`, `test_preview_fresh_extents.py`, `test_preview_sheet_extents.py`, `test_preview_layout.py`, `test_preview_window_3d.py`, `test_preview_size.py`, `test_preview_honest.py`, `test_preview_one_plot.py` | The preview: a full sheet (D-102), its close-ups cut from one plot (#344), extents that are not stale (D-151, D-154), a named tab, a window in 3D (D-160), the picture's shape, and what it says when it is blank (D-163) |

</details>

<details>
<summary><b>3D and render set-up</b></summary>

| File | Covers |
|---|---|
| `test_solids.py`, `test_solids_3d.py`, `test_solid_shapes_faces.py`, `test_plugin_tools.py` | Solids, pyramid, polysolid and the solid edits by the plug-in (D-112, D-113); super hatch |
| `test_model_views.py` | Flat views, a section plane, surfaces, meshes, super hatch tiles (D-95) |
| `test_render_setup.py`, `test_render_view.py`, `test_light_tools_gate_1226.py` | Lights and materials (D-42); camera, sun and exposure (D-86, D-87); the first line of the light tools (D-169) |

</details>

<details>
<summary><b>Checks and saved work</b></summary>

| File | Covers |
|---|---|
| `test_standards.py` | Standards rules, attribute CSV, resources and prompts |
| `test_checklists_qa.py`, `test_checklist_gather.py`, `test_shared_checklists.py`, `test_check_folder.py` | Check lists: NO DATA, coverage, reports never overwriting, the wording of PASS (D-64, D-65); a failed read is never a silent PASS; shared lists (D-93); a folder of drawings (D-70) |
| `test_saved_and_release.py`, `test_palette.py` | Saved commands (D-55), update and rollback, the release build; the palette's Run (D-68) |
| `test_session_fixes_1109.py`, `test_sac2_fixes_1122.py` | Faults found in two live drawing sessions (D-125) |

</details>

<details>
<summary><b>Finding a tool, install, release and the repository</b></summary>

| File | Covers |
|---|---|
| `test_find_tool.py`, `test_tool_index.py`, `test_tool_catalogue.py`, `test_export_capabilities.py` | The right tool found in a modeller's words; every tool has its "Use when"; the catalogue pages are not stale; the list for Heron AI's registry (D-122) |
| `test_help_names_real_inputs.py` | The help a chat reads names only inputs and tools that exist |
| `test_plugin_bundle.py`, `test_installer.py`, `test_installer_polish.py`, `test_brand_and_installer.py`, `test_signing.py` | The bundle, the installer refusing while AutoCAD runs, the one-file setup (D-99), the brand colours, signing prepared but not used |
| `test_install_files.py`, `test_install_connect.py` | The real `Install.ps1` in made-up user folders: install, update, go back, remove, a failure half-way put back, the update check (D-181); connecting Claude (D-126) |
| `test_installed_server.py`, `test_releases.py` | The server as one `.exe`, and the files a release must carry (D-181); which plug-in and server belong together, and that a raised version needs its line (D-175) |
| `test_settings_window.py` | The Settings window's text can be read, and it remembers only its place (D-170) |
| `test_folders.py`, `test_checkout_import.py` | Heron's folders stay absolute with `%LOCALAPPDATA%` and `%APPDATA%` unset; the tests test this checkout's own code |
| `test_structure.py`, `test_check_secrets.py`, `test_memory_check.py` | `tools/check_structure.py`, `tools/check_secrets.py`, `tools/memory_check.py` |
| `test_no_autocad_guard.py`, `test_socketpair_guard.py` | The guards of the test run itself: each road to a real AutoCAD is closed, and a test that swallows the error still fails; a lost local connection is made again and said (D-179) |

</details>

<details>
<summary><b>Live tests, and the live-check runner</b></summary>

`test_live.py` is the only file that needs AutoCAD: real drawing round trips, marked `live`.

`tools/live_check.py` runs rows of [NEEDS-CHECKING](../docs/NEEDS-CHECKING.md) in a real AutoCAD. The files below test the runner
without AutoCAD: a good recorded answer must give PASS and a bad one FAIL. A recording is test data, never a proof from AutoCAD.

| File | Covers |
|---|---|
| `test_live_check.py`, `test_live_results.py` | The runner agrees with the register; writing results back without damaging it |
| `test_live_common.py`, `test_which_autocad.py` | What the live checks share; the check scripts never choose between two connected AutoCADs |
| `test_live_findings_1226.py`, `test_live_rows_1226.py` | What the live run of 2026-12-26 found (D-190) |
| `test_live_check_edits.py`, `test_live_check_lengthen.py`, `test_live_check_layers.py`, `test_live_check_blocks.py`, `test_live_check_cleanup.py` | 2D edits, lengthen, layers, blocks and tables, clean-up |
| `test_live_check_drawing.py`, `test_live_check_drawtools.py`, `test_live_check_styles.py`, `test_live_check_standards.py`, `test_live_check_textsafety.py` | Drawing tools, styles, the layer standard, text safety |
| `test_live_check_sheets.py`, `test_live_check_mep3d.py`, `test_live_check_solids.py`, `test_live_check_render.py`, `test_live_check_ribbon2.py` | Sheets, 3D for MEP, solids, render set-up, arrays and viewports |
| `test_live_check_heron.py`, `test_live_check_keepbox.py`, `test_live_check_bugfixes.py`, `test_live_check_open_issues.py` | Heron's own behaviour, views and show, bugs the runner found, rows for issues that are still open |
| `test_live_check_reads.py`, `test_live_check_plugin_reads.py`, `test_live_check_setup.py` | The plug-in's reads; groups where the runner only writes the reason a row was not run |
| `test_live_check_early.py`, `test_live_check_older_ad.py`, `test_live_check_older_am.py`, `test_live_check_older_pc.py`, `test_live_check_older_vb.py`, `test_live_check_erasing.py`, `test_live_check_december.py` | Rows of the older groups and of December 2026; the rows that erase |
| `test_live_check_newer_tools.py`, `test_live_check_drawings.py`, `test_live_check_sessions.py`, `test_live_check_wording.py` | The newer groups: tools, jobs and undo, several AutoCADs and chats, Heron's own words |
| `test_live_check_compare.py`, `test_live_check_everyday.py`, `test_live_check_judged.py` | The plug-in's answer against COM's; the everyday tools (CN, CO); rows that were once left to an eye |

</details>

---

**See also:** [The gates](../CONTRIBUTING.md#the-gates) · [the server](../src/autocad_mcp/README.md) · [the plug-in](../autocad/README.md)
