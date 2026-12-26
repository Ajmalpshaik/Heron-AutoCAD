# tests

The main files. There are many more, about one for each tool or fix: the first lines of each say what it covers.

| File | Needs AutoCAD | Covers |
|---|---|---|
| `test_offline.py` | No | Tool registration, input checks, LISP generation, VARIANT and unit helpers |
| `test_export.py` | No (fake COM) | The PDF export order that works on AutoCAD 2027 ([D-04](../docs/DECISIONS.md)) |
| `test_heron.py` | No | Risk levels complete, `--read-only`, `autocad_preview` (incl. through the MCP layer) |
| `test_bridge.py` | No (fake plug-in pipe) | Address file, dead-AutoCAD clean-up, token, refusals, hung-pipe timeout |
| `test_several_autocads.py` | No (`fake_autocad.py`: real Windows processes that stand in for AutoCAD) | Two and three AutoCADs: each reached by its process, a busy one, one that is gone, the words to choose by, a job staying where it began, letting go of the hold ([D-164, D-165](../docs/DECISIONS.md)) |
| `test_answers.py` | No (faked bridge and COM) | The plain first line of every change answer (DONE / NOTHING CHANGED / REFUSED / OUTCOME UNKNOWN), and dry runs |
| `test_stopped_call.py` | No (faked bridge and COM; the MCP library's own server) | A call the chat stops at every point, a question left open, the chat's program closing ([D-184](../docs/DECISIONS.md)) |
| `test_undo_guard.py`, `test_tools_tell_the_gate.py` | No (faked bridge and COM) | Undo Heron's last change is refused when anything of the modeller's came in between that Heron can see ([D-184](../docs/DECISIONS.md)) |
| `test_writes_are_told.py` | No (faked bridge and COM) | A tool that writes a file, a style or a new drawing tells the gate so, and a failed file job never says "press Ctrl+Z" ([D-184](../docs/DECISIONS.md)) |
| `test_before_after.py` | No (fake COM) | Old -> new per object on the modify, attribute, find-replace, dynamic block, layer and variable tools; no undo step when nothing differs |
| `test_honest_log.py` | No | A failure that comes back as an answer is logged as one; a change undone whole counts nothing ([D-175](../docs/DECISIONS.md)) |
| `test_releases.py` | No | Which plug-in and server belong together, and that a raised version needs its line ([D-175](../docs/DECISIONS.md)) |
| `test_opened_drawing_is_checked.py` | No (faked bridge and COM) | A drawing Heron opened is ready; every other opening still needs `autocad_status` ([D-175](../docs/DECISIONS.md)) |
| `test_lost_or_not_answering.py` | No | AutoCAD gone, or running and silent: the words, and no extra try ([D-175](../docs/DECISIONS.md)) |
| `test_gate.py` | No (faked bridge and COM) | Gate order, audit line, wrong-drawing guard, Keep or Discard, no retry after a write began, read-back |
| `test_change_counts.py` | No (faked bridge and COM) | What was counted is named by type and never pinned on the job, the one reason an undo is refused, one undo instruction ([D-162](../docs/DECISIONS.md)) |
| `test_undo_in_the_right_drawing.py` | No (fake drawings, faked bridge) | UNDO Back and the look after it, only in the drawing with Heron's mark; what is not proven is said ([D-179](../docs/DECISIONS.md)) |
| `test_polyline_kinds.py` | No (fake COM and plug-in) | `polyline2d` and `polyline3d` told apart: lists, pages, counts, lengths ([D-179](../docs/DECISIONS.md)) |
| `test_no_autocad_guard.py` | No | The guard in `no_autocad.py`: each road to a real AutoCAD is closed, and a test that swallows the error still fails ([D-179](../docs/DECISIONS.md)) |
| `test_socketpair_guard.py` | No (Windows only) | The limit in `conftest.py`: a lost local connection is made again and said, never hidden ([D-179](../docs/DECISIONS.md)) |
| `test_find_and_list.py` | No (fake COM and plug-in) | Blocks by real name, type names, leaders, answers that fit the chat, the text search, extents after an erase ([D-168](../docs/DECISIONS.md)) |
| `test_install_files.py` | No (Windows; made-up user folders) | The real `Install.ps1`: install, update, go back, remove, a failure half-way put back, the update check ([D-181](../docs/DECISIONS.md)) |
| `test_installed_server.py` | No | The installed server: the palette's Run from a new and an old plug-in, and the files a release must carry ([D-181](../docs/DECISIONS.md)) |
| `test_step_names.py`, `test_step_outcomes.py`, `test_play_drawing.py` | No (faked bridge and COM) | What a step does not use is named, a step that did not finish counts as failed, a played job stays in its drawing ([D-180](../docs/DECISIONS.md)) |
| `test_find_signs.py` | No (fake COM and plug-in) | A sign typed as a code (`%%c50`) is found as Ø50 and as typed, the answers keep the text as stored, a count says when one text is counted apart ([D-182](../docs/DECISIONS.md)) |
| `test_find_text_places.py` | No (fake COM and plug-in) | The text search in labels, dimensions, tables and blocks, and what it says it left out; a class name as a type; what measure leaves out ([D-185](../docs/DECISIONS.md)) |
| `test_layer_material.py` | No (fake COM) | A layer's material set and listed, the layer name filter, the refusal that names `solids_only` ([D-173](../docs/DECISIONS.md)) |
| `test_block_insides.py` | No (fake COM) | What a block is made of, and its text found and changed ([D-173](../docs/DECISIONS.md)) |
| `test_delete_by_rule.py` | No (fake COM) | Erasing by handle as always, and by a rule: refusals, the agreed count, what stays ([D-174](../docs/DECISIONS.md)) |
| `test_flatten_heights.py` | No (fake COM) | `flatten_z`: both ends of a line, and what cannot be flat is named ([D-182](../docs/DECISIONS.md)) |
| `test_layer_names_as_given.py` | No (fake COM) | A layer named with `.` or `#` is that layer only, in the text, tidy and geometry tools ([D-182](../docs/DECISIONS.md)) |
| `test_own_space.py` | No (fake COM) | Blocks along a run and length labels stay on the sheet they are on ([D-182](../docs/DECISIONS.md)) |
| `test_replace_visible_words.py` | No (fake COM) | Find and replace on the words seen, every format code kept ([D-182](../docs/DECISIONS.md)) |
| `test_batch_ucs_same.py` | No | A batch step is the same object in world and in a set UCS, with the same names unused ([D-182](../docs/DECISIONS.md)) |
| `test_old_polyline_corners.py` | No (fake COM) | The corners of the three kinds of polyline ([D-182](../docs/DECISIONS.md)) |
| `test_unused_names.py` | No (fake COM and plug-in) | Every tool parameter that takes objects: a name it does not read is refused, or named in the answer ([D-178](../docs/DECISIONS.md)) |
| `test_layers_and_answers_1226.py` | No (fake COM) | Deleting a layer touches only that layer; refusals with their true reason; and over all tool files: no name given to a filter as a wildcard unasked, no undo advice beside the gate's ([D-183](../docs/DECISIONS.md)) |
| `test_standards.py` | No | Standards rules, attribute CSV, resources and prompts |
| `test_checklists_qa.py` | No | Check lists: NO DATA, coverage, office and project lists, reports never overwriting, PASS wording (D-64, D-65) |
| `test_plugin_bundle.py` | No | Bundle layout, PackageContents.xml, installer refusing while AutoCAD runs |
| `test_folders.py` | No | Every Heron folder stays absolute with `%LOCALAPPDATA%` / `%APPDATA%` unset (#43, #134) |
| `test_why_and_gaps.py` | No | `autocad_why`, `autocad_gaps`, the audit reason words, the audit folder fallback ([D-67](../docs/DECISIONS.md)) |
| `test_padlock_guard.py` | No | The Claude Code guard hook in `.claude/`: refuses writing `heron-autocad.config` or the Heron policy key ([D-59](../docs/DECISIONS.md)) |
| `test_padlocks_from_plugin.py` | No (faked bridge) | The padlocks read from the connected AutoCAD's ping, not a file; `autocad_why` naming a Windows policy hold ([D-59, D-60](../docs/DECISIONS.md)) |
| `test_structure.py` | No | `tools/check_structure.py` |
| `test_live.py` | **Yes**, marked `live` | Real drawing round trips |
| `no_autocad.py`, `childguard/` | | No offline test, and no Python script it starts, can reach a real AutoCAD that is open: fake the drawing, or mark the test `live`. `childguard/sitecustomize.py` is the part for scripts ([D-179](../docs/DECISIONS.md)) |
| `conftest.py` | | Switches the bridge off and moves `%LOCALAPPDATA%` to a temp folder for every test; off Windows, puts the pywin32 stand-ins in `winstubs/` on the path; on Windows, a limit on the wait in Python's own `socketpair`, where full runs stood still ([D-179](../docs/DECISIONS.md)) |
| `winstubs/` | | Stand-ins for pywin32, used **only** where it is not installed (Linux): just enough to import and to fake COM ([README](winstubs/README.md), [D-72](../docs/DECISIONS.md)) |

The C# tests are in [`autocad/Heron.AutoCAD.Bridge.Tests`](../autocad/README.md).

```bash
.venv\Scripts\python.exe -m pytest -m "not live"
```

```bash
dotnet test autocad/Heron.AutoCAD.Bridge.Tests
```

On Linux the same suites run with `PYTHONPATH=src python -m pytest -m "not live"`; the tests that
need Windows itself are reported skipped with the reason, and the bridge's named-pipe test is
skipped the same way (`[WindowsFact]`). Windows CI runs them all.

With AutoCAD open: `.venv\Scripts\python.exe -m pytest -m live`. How many tests there are:
`pytest --collect-only -q`. Never edit a test just to make it pass.
