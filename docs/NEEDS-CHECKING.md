# Needs checking - what is built but not yet proven in a real AutoCAD

The one list of what was really checked in AutoCAD, row by row. For the owner, who runs the rows, and for anyone who wants to
know whether a thing was seen working. **A build is not a proof, and a passing offline test is not a proof.**

| I want to | Go to |
|---|---|
| know what PASS, PARTLY, NOT RUN and NO MACHINE mean | [How to read a row](#how-to-read-a-row) |
| know how much was checked | [The count](#the-count) |
| know what to run first | [Which groups to run first](#which-groups-to-run-first) |
| run the rows | [How to run the rows](#how-to-run-the-rows) |
| find the rows about one subject | [The groups by subject](#the-groups-by-subject) |
| see one tool's state | [The tool catalogue](TOOL-CATALOGUE.md): its last column is made from this page |

## How to read a row

A row says what to do, what a pass looks like, and what happened. A row is **PASS** only after it was run in the named AutoCAD and
gave what the third column says. Put the date and the AutoCAD version in the result.

| Result | Meaning |
|---|---|
| **PASS** | It was run in a real AutoCAD, and it did that. It says nothing about another AutoCAD version, or about code changed later |
| **FAIL** | It was run and did not do that. The row says what happened |
| **NOT RUN** | Not tried in AutoCAD, or not tried again since a fix. It is built and tested without AutoCAD, no more |
| **NO MACHINE** | It needs an AutoCAD version that no PC here has |
| **FAIL then PASS** | It failed, was fixed, and passed when it was run again |

**PARTLY** is not a row's result. The [tool catalogue](TOOL-CATALOGUE.md) uses it for a **tool**: some of the rows that name the tool
passed, the others are not run.

## The count

On 2026-12-27 there are **1010** rows:

| Result | Rows |
|---|---|
| **PASS**, all in AutoCAD 2027 | **444** |
| **FAIL** | **5** |
| **NOT RUN** | **552** |
| **NO MACHINE** | **8** |
| "Likely PASS", not counted as a pass (A8e) | **1** |

The FAIL rows were run on 2026-12-27. One is caused by AutoCAD itself (CM12). One is not understood: a refused fillet left an empty undo step (H4).
The other three are fixed in the code since ([D-205](DECISIONS.md)) and wait to be run again, BW3 with a newer plug-in. Three of the NOT RUN rows failed before and were not run again since their
fix: D20, X25 and AK13.

<details><summary><b>How this was counted, and how to count again</b></summary>

Counted by `register_rows` in `tools/export_capabilities.py`, the same code that gives each tool its state. It counts each table line that
starts with a row number. It leaves out F22, whose tool was removed, and groups B, C and BN, which are written in words: they repeat
rows A1 to A19 and H1 to H13 on every older AutoCAD, all NO MACHINE. It cannot read four results (`UNCLEAR`), so those were read by
eye: M3, M4 and X25 are NOT RUN, and A8e is "likely".

```bash
.venv\Scripts\python.exe -c "import sys; sys.path.insert(0, 'tools'); import collections, pathlib, export_capabilities as e; print(collections.Counter(r['state'] for r in e.register_rows(pathlib.Path('docs/NEEDS-CHECKING.md').read_text(encoding='utf-8'))))"
```

</details>

## Which groups to run first

1. **Before a newer plug-in is installed: CK23 and CK18**, then BQ9, BT9, BW9, BU7, BO9, BS11 and the second half of CH2. They check
   the new server with the older plug-in (1.10.0 or before), and cannot be done afterwards without going back.
2. **The groups in bold in the tables below, BO to CM:** the work made after v1.10.0. They decide whether the next release is safe.
   Which rows of them first, one by one: [HANDOVER](HANDOVER.md#the-live-rows-to-run-first).
3. **BL and BM:** the fixes that came with v1.10.0.
4. **BG and BC** (the box "Undo the whole change"), then **T7** (does an empty undo step stay).
5. **D, E and F:** sheets, dimensions and solids. They are the oldest rows, and the script measures many of them.
6. **B, C and BN**, as soon as there is a PC with an older AutoCAD.

## How to run the rows

**Set-up for every row:** build and install the plug-in (`tools/build_plugin.py`, close AutoCAD,
`tools/install_plugin.py`), start AutoCAD, open a scratch drawing, and connect Claude Code in this
folder. The exceptions are the rows for the older plug-in ([first in the list above](#which-groups-to-run-first)).

**Many rows run themselves** ([which groups do not](../tools/README.md#groups-to-run-by-hand); D-118). With AutoCAD open,
Heron pressed, **Changes on in Settings** and Ask to Keep off:

```bash
.venv\Scripts\python.exe tools/live_check.py --group all --write
```

It reads the padlocks first and stops, saying what to do, if Changes is off or Ask to Keep is on; it
never switches one. It works in scratch drawings it makes itself, *measures* each row (a cone
development's arcs against the girths they roll onto, a 1:100 viewport's CustomScale, a trimmed
line's ends, the first line of a change answer) and writes the answer and its evidence into the last
column here. Rows that need an eye, a click in a Heron window, a restart, the registry or a second
AutoCAD are written **NOT RUN** with the reason; `--list` names them. A row marked
`[needs Admin on]` (or Publish on or off) runs only when that padlock already is so; run again
with the padlocks set that way for those rows. A row the padlocks refuse is **NOT RUN** too, never PASS, and a
NOT RUN reason never overwrites a result already written here.

## The groups by subject

Click a letter to go to its rows. **In bold: made after v1.10.0**, so in no release yet. "Rows" and "PASS" are of 2026-12-27.

### The plug-in, its windows and its padlocks

| Group | What it checks | Rows | PASS |
|---|---|---|---|
| [A](#group-a---autocad-2027-this-pc) | Connect, padlocks, Keep or Discard, the banner, the first tools | 35 | 33 |
| [L](#group-l---ribbon-settings-window-icons-and-brand-colours-autocad-2027-this-pc) | Ribbon, Settings window, icons, colours | 12 | 4 |
| [R](#group-r---padlocks-in-memory-the-windows-policy-the-claude-code-guard-autocad-2027-this-pc) | The padlocks in memory, the Windows policy, the guard | 10 | - |
| [V](#group-v---the-dialog-watch-autocad-2027-this-pc) | Boxes AutoCAD opens while Heron works | 9 | 5 |
| [X](#group-x---the-docked-heron-palette-activity-and-saved-commands-d-68-autocad-2027-this-pc) | The docked palette: Activity and Saved commands | 28 | - |
| [AX](#group-ax---the-palettes-undo-and-the-undo-mark-answers-after-a-restore-d-130-autocad-2027-this-pc) | The palette's Undo | 8 | - |
| [AZ](#group-az---select-zoom-show-and-the-keep-question-only-drawing-objects-in-the-space-in-front-d-132-autocad-2027-this-pc) | Select, Zoom and what the Keep question shows | 6 | 1 |
| **[BX](#group-bx---the-settings-window-its-place-amber-on-keyboard-d-170-autocad-2027-this-pc)** | The Settings window: its place, amber ON, keyboard | 12 | - |

### What Heron answers, undo, and a busy AutoCAD

| Group | What it checks | Rows | PASS |
|---|---|---|---|
| [T](#group-t---how-a-change-job-answers-and-what-it-keeps-this-pc) | How a change answers, a dry run, what is kept | 7 | 5 |
| [Z](#group-z---undo-commands-long-autolisp-quiet-answers-busy-answers-autocad-2027-this-pc) | Undo commands, long AutoLISP, short answers | 10 | 5 |
| [Q](#group-q---a-busy-autocad-from-the-luxury-suite-3-rehearsal-autocad-2027-this-pc) | A busy AutoCAD, first part | 5 | - |
| [AL](#group-al---a-busy-autocad-past-the-message-filter-never-a-false-failure-autocad-2027-this-pc) | A busy AutoCAD, second part | 11 | 2 |
| [AV](#group-av---busy-refusals-in-block-table-light-and-copy-tools-save_view-and-a-sheets-view-d-128-autocad-2027-this-pc) | Busy refusals in the block, table, light and copy tools | 7 | 1 |
| [AW](#group-aw---run-lisp-control-characters-in-text-and-a-lisp-error-answered-at-once-autocad-2027-this-pc) | AutoLISP: odd characters, errors told at once | 14 | 9 |
| [BA](#group-ba---typed-text-refuses-control-characters-run_lisps-named-box-on-a-busy-retry-a-stopped-job-and-expect_dialog-d-133-autocad-2027-this-pc) | Typed text with control characters, a named box | 4 | 2 |
| [BC](#group-bc---replace-edits-undo-the-whole-change-isolate-an-xref-layer-the-keep-questions-zoom-d-136-autocad-2027-this-pc) | "Undo the whole change" for join, explode, trim, break | 13 | 1 |
| [BG](#group-bg---replace-shaped-edits-d-136-did-not-cover-steps-of-a-sequence-and-four-more-tools-d-140-autocad-2027-this-pc) | The same inside a sequence, and four more tools | 8 | - |
| [BM](#group-bm---a-new-layer-says-done-not-nothing-changed-d-158-autocad-2027-this-pc) | A new layer says DONE | 1 | - |
| **[BP](#group-bp---a-parameter-the-tool-does-not-have-is-refused-d-161-autocad-2027-this-pc)** | A wrong option is refused | 4 | 3 |
| **[BQ](#group-bq---honest-change-counts-and-one-undo-instruction-d-162-autocad-2027-this-pc)** | Honest change counts, one undo instruction | 9 | 5 |
| **[BS](#group-bs---several-autocads-at-once-and-freeing-the-one-chat-hold-d-164-d-165-autocad-2027-this-pc)** | Several AutoCADs at once, one chat at a time | 11 | 8 |
| **[CB](#group-cb---status-an-opened-drawing-the-log-a-silent-autocad-d-175-autocad-2027-this-pc)** | Status, an opened drawing, the log, a silent AutoCAD | 8 | 6 |
| **[CD](#group-cd---bring-back-in-the-right-drawing-disconnect-in-a-job-the-shared-log-d-177-autocad-2027-this-pc)** | Bring back in the right drawing, disconnect, the shared log | 10 | 2 |
| **[CE](#group-ce---names-inside-a-list-that-are-not-used-d-178-autocad-2027-this-pc)** | Names inside a list that are not used | 6 | 6 |
| **[CF](#group-cf---undo-in-the-right-drawing-and-two-kinds-of-old-polyline-d-179-autocad-2027-this-pc)** | Undo in the right drawing | 5 | 2 |
| **[CK](#group-ck---a-stopped-chat-and-undo-beside-your-own-work-d-184-autocad-2027-this-pc)** | A stopped chat, and undo beside your own work | 25 | 1 |
| **[CM](#group-cm---what-the-plug-ins-windows-say-and-do-d-187-d-189-d-191-autocad-2027-this-pc)** | What the plug-in's windows say and do | 14 | 2 |
| [S](#server-items-not-provable-offline) | Server items that need a real drawing | 10 | - |

### Drawing and editing in 2D

| Group | What it checks | Rows | PASS |
|---|---|---|---|
| [AA](#group-aa---the-everyday-2d-edits-autocad-2027-this-pc) | Trim, extend, fillet, break, join, stretch and the other everyday edits | 20 | 15 |
| [AI](#group-ai---the-drawing-tools-ucs-on-every-draw-and-modify-tool-batch-fills-arc-breaks-closed-multilines-control-point-splines-autocad-2027-this-pc) | Draw and modify in a UCS, fills in a batch, splines | 14 | 11 |
| [AP](#group-ap---the-smaller-draw-gaps-construction-line-and-ray-region-donut-divide--measure-autocad-2027-this-pc) | Construction lines, regions, donuts, divide | 11 | 9 |
| [BH](#group-bh---lengthen-fillet-and-chamfer-between-a-line-and-an-arc-d-144-autocad-2027-this-pc) | Lengthen; fillet and chamfer with an arc | 11 | 9 |
| [G](#group-g---splines-multilines-wipeouts-xrefs-pattern-and-linetype-files-autocad-2027-this-pc) | Splines, multilines, wipeouts, xrefs, patterns and linetypes | 12 | 10 |
| **[CI](#group-ci---flatten-make-block-break-at-blocks-find-and-replace-batch-in-a-ucs-d-182-autocad-2027-this-pc)** | Flatten, make block, break at blocks, find and replace | 13 | 3 |
| [J](#group-j---fixes-from-the-cassette-and-bedroom-models-banner-fillet-open-commands-layout-preview-autocad-2027-this-pc) | Fixes: banner, fillet, open commands, layout, preview | 6 | 3 |

### Layers, text, labels, tables and blocks

| Group | What it checks | Rows | PASS |
|---|---|---|---|
| [AB](#group-ab---layers-and-annotation-layer-states-isolate-merge-dimension-style-space-break-annotative-autocad-2027-this-pc) | Layer states, isolate, merge, dimension spacing and breaks, annotative | 11 | 8 |
| **[CJ](#group-cj---deleting-a-layer-refusals-and-their-reasons-d-183-autocad-2027-this-pc)** | Deleting a layer | 15 | 2 |
| [AT](#group-at---the-office-layer-standard-the-csv-the-import-the-check-and-the-remap-autocad-2027-this-pc) | The office layer standard | 8 | 4 |
| [AN](#group-an---multileader-and-table-styles-made-by-the-plug-in-autocad-2027-this-pc) | Multileader and table styles | 13 | 10 |
| **[BY](#group-by---label-arrows-and-table-alignment-and-margins-d-171-autocad-2027-this-pc)** | Label arrows, table alignment and margins | 8 | 8 |
| [AC](#group-ac---blocks-attributes-and-tables-attdef-attsync-excel-tables-cell-edits-copy-between-drawings-autocad-2027-this-pc) | Attributes, tables from Excel, copy between drawings | 18 | 10 |
| **[CA](#group-ca---inside-blocks-layer-materials-erasing-by-a-rule-d-173-d-174-autocad-2027-this-pc)** | Inside blocks, layer materials, erase by a rule | 10 | 10 |
| [BF](#group-bf---names-refuse-control-characters-d-139-autocad-2027-this-pc) | Names with control characters | 2 | 2 |

### Finding, counting and checking

| Group | What it checks | Rows | PASS |
|---|---|---|---|
| **[BV](#group-bv---finding-and-listing-real-block-names-leaders-short-answers-extents-d-168-autocad-2027-this-pc)** | Real block names, leaders, short answers, extents | 8 | 4 |
| **[CL](#group-cl---find-text-everywhere-a-class-name-as-a-type-what-measure-leaves-out-d-185-autocad-2027-this-pc)** | Find text everywhere, measure | 10 | 2 |
| [W](#group-w---finding-and-explaining-why-gaps-question-mode-autocad-2027-this-pc) | Why, gaps, questions | 8 | 4 |
| [U](#group-u---check-lists-for-qa-no-data-office-and-project-lists-reports-wording-autocad-2027-this-pc) | Check lists and their reports | 10 | 7 |
| [AS](#group-as---reads-the-plug-in-does-in-one-go-the-entity-summary-and-a-layers-extents-autocad-2027-this-pc) | Fast reads: the summary and a layer's extents | 11 | 1 |
| [AU](#group-au---block-counts-the-plug-in-reads-in-one-go-count_blocks-and-list_blocks-autocad-2027-this-pc) | Fast reads: block counts | 8 | - |
| [BB](#group-bb---lengths-and-texts-the-plug-in-reads-in-one-go-total_length-measure-count_text-find_text-d-134-autocad-2027-this-pc) | Fast reads: lengths and texts | 10 | - |
| [BE](#group-be---block-attributes-the-plug-in-reads-in-one-go-extract-export-sheet-set-apply-sheet-d-138-autocad-2027-this-pc) | Fast reads: block attributes | 10 | - |
| [BI](#group-bi---the-standards-checks-object-facts-the-plug-in-reads-in-one-go-d-145-autocad-2027-this-pc) | Fast reads: the standards check | 5 | - |
| [BK](#group-bk---attribute-writes-made-by-the-plug-in-in-one-transaction-set-attributes-apply-sheet-d-148-autocad-2027-this-pc) | Attributes written in one step | 7 | - |
| [BJ](#group-bj---the-layer-merge-read-and-made-by-the-plug-in-one-transaction-all-or-none-d-147-autocad-2027-this-pc) | Layers merged in one step | 7 | - |

### Sheets, previews, PDF and files

| Group | What it checks | Rows | PASS |
|---|---|---|---|
| [D](#group-d---sheets-coordinates-and-shop-drawings-autocad-2027-this-pc) | The UCS, sheets, title blocks, viewports, drawing settings | 33 | 25 |
| [AF](#group-af---sheets-by-the-plug-in-layouts-viewports-clip-annotation-scale-drawing-list-pdf-of-many-drawings-autocad-2027-this-pc) | Sheets made by the plug-in, a drawing list, a PDF of many drawings | 24 | 2 |
| **[BT](#group-bt---window-plot-area-true-sheet-copies-tab-order-change-a-viewport-d-166-autocad-2027-this-pc)** | Window plot area, true sheet copies, change a viewport | 14 | 7 |
| **[BU](#group-bu---a-pdf-published-again-is-really-replaced-d-167-autocad-2027-this-pc)** | A PDF published again | 7 | - |
| [AM](#group-am---a-preview-of-a-full-sheet-what-it-covered-and-close-ups-autocad-2027-this-pc) | A preview of a whole sheet | 9 | 7 |
| **[BR](#group-br---the-preview-fits-the-drawing-and-a-sheet-tab-opens-with-no-padlock-d-163-autocad-2027-this-pc)** | The preview's shape and time, a sheet tab in front | 10 | 5 |
| [I](#group-i---from-the-adn-devtech-study-xref-tree-drawing-report-multi-sheet-pdf-busy-command-autocad-2027-this-pc) | Xref tree, drawing report, several sheets in one PDF | 8 | 3 |
| [AO](#group-ao---pdf-import-a-pdf-page-as-lines-autocad-2027-this-pc) | PDF Import | 10 | - |
| [AD](#group-ad---overkill-boundary-etransmit-underlays-and-clips-autocad-2027-this-pc) | Overkill, boundary, eTransmit, underlays and clips | 15 | 4 |
| [AG](#group-ag---files-with-autocad-closed-standards-against-a-reference-drawing-shared-check-lists-autocad-2027-this-pc) | Files read with AutoCAD closed, a reference drawing, shared check lists | 15 | 3 |
| [Y](#group-y---attribute-sheets-folder-checks-the-companion-page-autocad-2027-this-pc) | Attribute sheets, folder checks, the Companion page | 7 | 3 |
| [AQ](#group-aq---associative-and-path-arrays-tiled-viewports-hyperlinks-dwf-geographic-location-autocad-2027-this-pc) | Arrays along a path, tiled viewports, hyperlinks, DWF, geographic location | 17 | 6 |

### 3D, lights and the render set-up

| Group | What it checks | Rows | PASS |
|---|---|---|---|
| [E](#group-e---geometry-annotation-and-3d-autocad-2027-this-pc) | Shapes, dimension runs, tables, solids, 3D views | 36 | 23 |
| [F](#group-f---the-rest-of-3d-oval-shapes-sweeps-slices-clashes-materials-autocad-2027-this-pc) | Oval shapes, sweeps, slices, clashes, materials | 22 | 19 |
| [H](#group-h---plug-in-operations-loft-solid-edges-and-faces-thicken-super-hatch-autocad-2027-this-pc) | Loft, solid edges and faces, super hatch | 13 | 10 |
| [AR](#group-ar---pyramid-polysolid-offset--taper--move--delete-faces-imprint-separate-autocad-2027-this-pc) | Pyramid, polysolid, more solid faces | 14 | 11 |
| [AH](#group-ah---3d-for-mep-duct-runs-pipe-spools-flat-views-sections-surfaces-meshes-super-hatch-tiles-autocad-2027-this-pc) | Duct runs, spools, flat views, sections, surfaces, meshes | 23 | 18 |
| **[BO](#group-bo---a-window-preview-in-3d-large-section-faces-patterned-one-block-imported-d-160-autocad-2027-this-pc)** | A preview window in 3D, patterned section faces | 16 | 14 |
| [K](#group-k---lights-materials-and-a-saved-3d-view-for-a-render-autocad-2027-this-pc) | Lights and materials | 16 | - |
| [AE](#group-ae---setting-a-render-up-style-read-back-camera-views-sun-lights-exposure-autocad-2027-this-pc) | Camera views, sun, exposure | 15 | 10 |
| **[BW](#group-bw---the-suns-angle-where-lights-aim-changing-a-light-render-quality-d-169-autocad-2027-this-pc)** | The sun's angle, changing a light, render quality | 9 | 5 |

### Jobs, saved commands, installing

| Group | What it checks | Rows | PASS |
|---|---|---|---|
| [M](#group-m---ideas-from-heron-ai-for-revit-batch-1-autocad-2027-this-pc) | Ideas from Heron AI for Revit, batch 1: show, save guard, progress | 8 | - |
| [N](#group-n---ideas-from-heron-ai-for-revit-batch-2-autocad-2027-this-pc) | Batch 2: which AutoCAD, the erase question, stop | 14 | - |
| [O](#group-o---ideas-from-heron-ai-for-revit-batch-3-autocad-2027-this-pc) | Batch 3: check lists, project notes, undo last | 7 | 6 |
| [P](#group-p---ideas-from-heron-ai-for-revit-batch-4-this-pc) | Batch 4: saved commands, update and go back | 5 | 1 |
| [AJ](#group-aj---drawing-events-from-the-plug-in-fewer-batch-pieces-autocad-2027-this-pc) | Drawing events, fewer pieces in a batch | 11 | 5 |
| [BD](#group-bd---tool-bugs-found-by-the-live-check-runner-d-137-autocad-2027-this-pc) | Tool faults the live script found | 6 | 2 |
| [BL](#group-bl---fixes-from-the-live-run-of-2026-12-02-d-157-autocad-2027-this-pc) | Fixes from the live run of 2026-12-02 | 8 | - |
| [RV](#group-rv---fixes-from-the-review-of-the-2026-11-21-merges-d-116-autocad-2027-this-pc) | Fixes from a review of the code | 3 | 1 |
| **[CC](#group-cc---a-long-prepared-job-played-from-a-file-d-176-autocad-2027-this-pc)** | A long prepared job played from a file | 8 | 6 |
| **[CG](#group-cg---what-steps-did-not-use-or-finish-and-a-job-that-stays-in-its-drawing-d-180-autocad-2027-this-pc)** | What steps did not use or finish | 11 | 9 |
| [AK](#group-ak---the-setup-program-update-uninstall-signing-windows-autocad-2027-this-pc) | The setup program, update, uninstall | 16 | 4 |
| [AY](#group-ay---installer-and-release-polish-d-131-a-shared-windows-server-not-this-pc) | Installer polish, on a shared Windows server | 3 | - |
| **[CH](#group-ch---run-update-check-and-example-standard-in-an-installed-heron-d-181-autocad-2027-this-pc)** | Run and the update check in an installed Heron | 9 | - |

### Other AutoCAD versions

| Group | What it checks | Rows | PASS |
|---|---|---|---|
| [B](#group-b---autocad-2025--2026-net-8-build) | AutoCAD 2025 and 2026 | in words | - |
| [C](#group-c---autocad-2021-to-2024-net-framework-48-build) | AutoCAD 2021 to 2024 | in words | - |
| [BN](#group-bn---autocad-2020-net-framework-47-build-d-159) | AutoCAD 2020 | in words | - |

## Group A - AutoCAD 2027 (this PC)

| Row | Do | Pass looks like | Result |
|---|---|---|---|
| A1 | Start AutoCAD | Tab **Heron**, panel **AI Bridge**, dark heron, four blue padlocks; command line shows nothing alarming; log file written | **PASS** 2026-10-26, AutoCAD 2027 (26.0s): tab, panel, dark heron, four padlocks off |
| A2 | Ask Claude "check the AutoCAD connection" before pressing Heron | Status answers, with `"heron": {"connected": false, ...}` and the press-Heron sentence | **PASS** 2026-10-26, AutoCAD 2027 (26.0s): after Disconnect, status returned only `heron: connected false` + press-Heron sentence, no drawing data |
| A3 | Press **Heron** | Icon lights; command line `Heron: connected...`; `%LOCALAPPDATA%\Heron\autocad\bridges\<pid>.json` exists | **PASS** 2026-10-26, AutoCAD 2027 (26.0s): icon lit/dark follows each click; address file written and removed |
| A4 | "List the layers" | READING banner (blue) appears, then DONE; the layers come back; `Heron: List Layers. Done in ...` | **PASS** 2026-10-26, AutoCAD 2027 (26.0s): reads accepted; begin/end logged |
| A5 | "Draw a line from 0,0 to 1000,0" with Changes **off** | Refused naming **Changes** and HERONCHANGES; nothing drawn; no banner | **PASS** 2026-10-26, AutoCAD 2027 (26.0s): draw and LISP refused naming Changes; drawing still empty; audit `refused` |
| A6 | Click **Changes**, answer Yes, repeat A5 | Red padlock; CHANGING banner (amber); line drawn; one Ctrl+Z removes it | **PASS** 2026-10-26, AutoCAD 2027 (26.0s): asks before turning on; CHANGING banner seen; one U removed the rectangle |
| A7 | Click **Changes** again | Off with no question | **PASS** 2026-10-26, AutoCAD 2027 (26.0s): turned off with no question |
| A8 | Ask to Keep on, Changes on, draw a circle, click **Discard it** | Circle selected and zoomed before the box; after Discard it is gone; chat says `Discarded: nothing was kept.` | **PASS** 2026-10-26, AutoCAD 2027 (26.0s): box with circle selected and zoomed; Keep kept it; Discard removed it |
| A9 | Same, click **Keep, and keep the rest...**, then draw twice more | No more boxes; ribbon reads **Keep: rest of job** (within 15 s) | **PASS** 2026-10-26, AutoCAD 2027 (26.0s): after 'keep the rest', next two draws had no box (61 / 78 ms). Ribbon label not confirmed |
| A8b | Ask to Keep on: draw, Keep; then draw again and Discard | Only the second drawing goes; the first stays; the view returns to where it was | **PASS** 2026-10-26, AutoCAD 2027 (26.0s): earlier kept circle stayed; VIEWSIZE 2080 before and after Discard (view went back) |
| A8c | Ask to Keep on: `autocad_batch_draw` with a new layer, Discard | Objects and the new layer both gone | **PASS** 2026-10-26, AutoCAD 2027 (26.0s): batch objects and its new layer both gone after Discard. See A21 |
| A8d | Ask to Keep on: delete with `confirm=false` (preview) | No Keep box; nothing undone | **PASS** 2026-10-26, AutoCAD 2027 (26.0s): `confirm=false` preview gave no box and undid nothing |
| A8e | Ask to Keep on: draw, then leave the mouse still | The Keep box appears at once, without moving the mouse | **Likely PASS** 2026-10-26: answered 8 s after the draw; not confirmed in words |
| A23 | Keep box: press Enter, and another time Esc | Enter keeps, Esc discards, arrows move between choices | **FAIL then PASS** 2026-10-26: first only the mouse worked and nothing showed the keyboard's place; now the box takes focus, a thick blue border follows the arrow keys, and Enter chose the bordered choice (Discard, removed the circle) |
| A10 | Open a second drawing in the same AutoCAD, make it active, ask to draw | Refused: active drawing changed from A to B; after "check status" the draw works | **FAIL then PASS** 2026-10-26, AutoCAD 2027 (26.0s): a fresh server let the first change through unchecked; fixed (D-19: units checked first); re-run refused before status and after switching, Drawing2 = millimetres, Drawing1 = inches |
| A11 | "Export to PDF" with Publish off, then on | Off: refused naming Publish. On: PDF written | **PASS** 2026-10-26, AutoCAD 2027 (26.0s): on wrote an A3 PDF; off refused naming Publish, no file |
| A12 | "Run the LISP (+ 1 2)" with Admin off, then on | Off: refused naming Admin. On: 3 | **PASS** 2026-10-26, AutoCAD 2027 (26.0s): on returned 3; off refused naming Admin |
| A13 | "Show me the drawing" | `autocad_preview` returns a PNG the chat can see; page setup unchanged (PAGESETUP) | **PASS** 2026-10-26, AutoCAD 2027 (26.0s): PNG received by the chat. Note: portrait, drawing at the left edge (ROADMAP) |
| A14 | Press **Heron** to disconnect, ask anything | Icon dark; address file gone; every tool refused with the press-Heron sentence | **PASS** 2026-10-26, AutoCAD 2027 (26.0s): icon dark, address file gone, tools refused with press-Heron |
| A15 | Two AutoCAD 2027 windows, connect only the second | Claude reaches the one COM attaches to; if that one is not connected, it is refused (no cross-talk) | **PASS** 2026-10-26: COM attached to the first (pid 16068); with the first connected it worked on CCTV_Package.dwg; with only the second (pid 40440) connected, every call was refused 'not connected' and nothing reached either AutoCAD. Limit: the second cannot be chosen yet (ROADMAP) |
| A16 | Second Claude session asks while the first is working | Second refused: in use by another chat; works after 3 quiet minutes | **PASS** 2026-10-26: second chat refused ('in use by another chat', no drawing data) at 1.4 min; let in after 3 quiet minutes (status + layers of CCTV_Package.dwg) |
| A17 | Switch workspace (WSCURRENT) | Heron tab comes back | **PASS** 2026-10-26, AutoCAD 2027 (26.0s): tab still there after a workspace switch |
| A18 | Bridge Status in each state | Wording and buttons as in [06 §2](06-heron-plugin.md#2-bridge-status); Enter = Close | **PASS** 2026-10-26, AutoCAD 2027 (26.0s): wording, padlock cards and versions correct; Disconnect works; Enter closed the window and stayed connected |
| A20 | Double-click a padlock | Acts once (the second click is ignored) | **FAIL then PASS** 2026-10-26: 0.86 s between clicks beat the 0.7 s window; with 1.5 s, a double-click on Ask to Keep acted once (no box) and rapid Admin clicks logged 'second click ... ignored' |
| A22 | `autocad_batch_draw` with the plug-in connected, then F2 | Only `Command:` prompts and `Heron: Batch Draw Geometry. Done in ...`; no LISP text, no coordinates | **PASS** 2026-10-26, AutoCAD 2027 (26.0s): 41 objects in 0.16-0.19 s (was 1.4 s over COM), history clean after two fixes (polyline list, helper name) |
| A21 | `autocad_batch_draw` with SECURELOAD on (default) | No security box | **FAIL then PASS** 2026-10-26, AutoCAD 2027 (26.0s): the old .lsp in %TEMP% raised 'Unsigned Executable File'; after D-21, 40 circles + a 150-point polyline drew in 1.4 s with no box. Command history fills with the LISP text (ROADMAP) |
| A24 | `autocad_add_label`, 13 labels, shape angled, on the roof pipe-support detail | Real LEADERs with arrows under MTEXT, on the text's layer | **FAIL then PASS** 2026-10-26: first drawn as splines without arrows (leader type 1); type 2 gives straight leaders with arrows under the text |
| A25 | `autocad_make_block` on a detail's parts, then insert and mirror copies | Parts become named blocks in place; copies insert; mirror makes the opposite hand | **PASS** 2026-10-26: roof pipe-support detail redrawn with 18 named blocks (anchor plan block x4, gussets mirrored), right-aligned label column, plan under elevation |
| A26 | `autocad_count_blocks` and `autocad_total_length` on valves, nuts, pipe lines, a room and a circle | Counts by name, layer and property values; lengths per layer; area only for closed shapes | **PASS** 2026-10-26 after one fix: an open polyline had reported an area (COM gives one), now closed shapes only |
| A27 | `autocad_get_dynamic_properties` / `autocad_set_dynamic_properties` on the sample "Hex Nut - Metric" | Sizes M3-M14 listed; "m6" sets M6 and the nut redraws; read-only and unknown names reported, not fatal | **PASS** 2026-10-26: count by properties then split M10 / M6 |
| A28 | `autocad_insert_block` with a C:/ forward-slash .dwg path; `autocad_list_blocks` after a dynamic nut is changed to M6 | File inserts; nut still counted 2, marked dynamic, no blank names | **PASS** 2026-10-26 |
| A29 | Every Lee Mac study tool on a test layout: import blocks from a closed DWG, place along, place from CSV, number tags, set attributes, count / total / polyline info / connected, segment and field labels, count / clean / find-replace / align text, break at block, double offset, overlapping dims, layouts | Results match hand checks | **PASS** 2026-10-26 after one fix (total length counted a leader). The field label updated itself from 22.00 m to 18.31 m after the break; the ellipse measured 9688.4 = its perimeter |
| A30 | `autocad_batch_labels`, a column of about 15 labels with `arrow_scale`, then one Ctrl+Z | All labels in one call, arrows at the given scale, `crossing` empty for a tidy column; one Ctrl+Z removes them all | **PASS** 2026-10-27, AutoCAD 2027 (26.0s): 15 labels (h 62.5, layer A30-ANNO) in one call, `arrow_scale` 25.0, `crossing` empty; arrows plot 2.5 x 25 and every leader ends under its text; a batch with label 1 missing its arrow returned `Error: label 1: 'arrow' must be [x, y].` and the count stayed 46; a second 15-label column, then one U, went 76 -> 46 objects, the first column and the pole kept. Note: a U pressed after other Heron calls (list, variable, preview) removed nothing, so those calls look like undo steps of their own |
| A19 | Run a CCTV generator sheet (`python generators/cctv_run.py png 102`) with Changes on | Draws and plots as before the folder move | **PASS** 2026-10-26: CCTV_Package.dwg (23,303 objects) opened, sheet 102 plotted to PNG correctly. Found: generators started their server without the user's environment; now passed through |
| A31 | Build and install the plug-in. Draw a 15-label column with `autocad_batch_labels`; then ask Claude to run `autocad_list_entities`, `autocad_get_variable` (DIMSCALE) and `autocad_preview`; then type U once in AutoCAD | The one U removes the whole label column (object count back to before the batch); the preview still shows the drawing and the page setup is unchanged; the Heron log has `undo paused for a read` and `undo resumed (end)` for each read; a second U undoes the step before the batch, not a read | NOT RUN |

## Group D - Sheets, coordinates and shop drawings (AutoCAD 2027, this PC)

The 14 tools added on 2026-10-26 ([09](09-sheets-and-coordinates.md)). Their arithmetic and their
planning are covered by the offline suites (`tests/test_coords.py`, `test_sheets.py`,
`test_settings.py`, `test_convert.py`, `test_sequence.py`); **everything COM touches is NOT RUN.**
Nothing below may be called working until its row says PASS with a date and a version.

**Set-up:** a scratch drawing in millimetres, Changes on, one piece of geometry in model space.

| Row | Do | Pass looks like | Result |
|---|---|---|---|
| D1 | Set a UCS by hand in AutoCAD (`UCS` > 3 point, turned about 23 degrees), then `autocad_status` | Reports `ucs.rotated` true, the rotation in degrees, and a `ucs_advice` sentence | **PASS** 2026-12-26, AutoCAD 2027 (26.0s): rotation 23.0, moved, advice present |
| D2 | `autocad_get_ucs` with that UCS set | Origin, axes and rotation match what AutoCAD's `UCSORG` / `UCSXDIR` show; `saved` lists any named UCS | **PASS** 2026-12-26, AutoCAD 2027 (26.0s): origin [1000.0, 500.0] matches UCSORG; x_axis matches UCSXDIR |
| D3 | `autocad_convert_points(points=[[100,0]], into="world")`, then draw a line to that world point | The line lands where 100,0 reads on the modeller's own screen | **PASS** 2026-12-26, AutoCAD 2027 (26.0s): ucs [100,0] -> world [1092.050, 539.073], round trip exact |
| D4 | `autocad_batch_draw(coords="ucs")` with a rectangle on that turned UCS | The rectangle is square to the UCS grid, not to the world; the drawing's UCS is unchanged | **PASS** 2026-12-26, AutoCAD 2027 (26.0s): rectangle came out at 23.0000 degrees, side 1000.0 - square to the UCS, not the world |
| D5 | `autocad_set_ucs(mode="world")`, then `mode="3point"`, then `mode="named"` back | The UCS icon moves and turns each time; one Ctrl+Z per call; `HERON-UCS` is reused, not duplicated | **PASS** 2026-12-26, AutoCAD 2027 (26.0s): failed first, then fixed (D-190) and run again: world -> saved -> named -> world all held |
| D6 | `autocad_set_ucs(mode="entity")` on a rotated block, and on a block on a tilted plane | Lines up with the block; the tilted one is refused in plain words, not guessed | **PASS** 2026-12-26, AutoCAD 2027 (26.0s): failed first, then fixed (D-190) and run again: the UCS took the block's own 30 degrees and its insertion point |
| D7 | Tilt the UCS out of the XY plane, then `autocad_batch_draw(coords="ucs")` | Refused, naming `autocad_convert_points`; nothing drawn | **PASS** 2026-12-26, AutoCAD 2027 (26.0s): failed first, then fixed (D-190) and run again: tilted UCS refused and pointed at convert_points; back to world |
| D8 | `autocad_create_layout(name="D-101", paper_size="A1", plot_style_table="monochrome.ctb")`, then the same with the plug-in turned off (`--no-bridge`) and `activate=false` | New tab; Page Setup shows A1, DWG To PDF, monochrome, scale 1:1; the answer has no `warning`, `page_setup.scale` is `1:1` and `plot_style_table` is there; the returned `sheet` frame matches what PAGESETUP shows. Was **FAIL** 2026-10-28, AutoCAD 2027 (26.0s): five A1 tabs AC-101..105 made, but every call answered `Outcome unknown: AutoCAD went busy` (also with `activate=false`). **Cause found in the code (#40, D-141):** the COM page setup set `CustomScale`, which a layout does not have (its scale is `SetCustomScale`), then centred a layout plot, which AutoCAD refuses (D20); pywin32 answers both `Property ... can not be set`, which the retry reads as busy. Both fixed; the plot style table, written after them, never got there before. Re-run NOT RUN | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): LC-A1: paper [841.0, 594.0], frame [20.0, 10.0, 831.0, 584.0] |
| D9 | `autocad_create_layout(copy_from="D-101")` | The copy carries the page setup | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): LC-A1-COPY came off LC-A1 carrying its paper [841.0, 594.0], not a default |
| D10 | `autocad_page_setup(all_layouts=true, paper_size="A1", plotter="DWG To PDF.pc3", scale="1:1")` | Every tab changes; only the options passed are different afterwards | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): 4 sheets set to A3, plot_area=layout, 1:1 |
| D11 | `autocad_page_setup` with a plotter and a sheet size AutoCAD does not have | Named in the error, with the sizes that plotter does offer; the sheet is unchanged | NOT RUN |
| D12 | `autocad_place_title_block` with a real A1 title block, `all_layouts=true`, `per_layout_attributes` | One per sheet, bottom-right inside the ISO frame, right attributes per sheet; `replace_existing` does not stack a second | **PASS** 2026-10-28, AutoCAD 2027 (26.0s), with `layouts=[5 sheets]` (not `all_layouts`) and `anchor="paper"`: one title block per sheet at 831,10, all 9 attributes set per sheet, none missing. `replace_existing` not tried |
| D13 | `autocad_add_viewport(scale="1:100", view_name=...)` | Viewport fills the frame clear of the title block; **measure a known 10 m wall on the plot: 100 mm**; the viewport is locked | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): CustomScale 0.01; 39000 drawing units across 390 paper units = 1:100 exactly; locked |
| D14 | `autocad_add_viewport` with no `scale` and a window | The reported scale is a standard one, the area fits, and the measurement matches that scale | **PASS** 2026-12-26, AutoCAD 2027 (26.0s): fitted to 1:50, window [0, 0, 9000, 6000] |
| D15 | `autocad_add_viewport(align_to_ucs=true)` on the 23 degree UCS | The plan reads upright on the sheet; nothing falls outside the frame; the reported twist matches. **If it comes out turned the wrong way, the sign of the twist in `_aim` (sheets.py) is inverted — flip it and re-run.** The twist follows VIEWTWIST, which is +23 for a plan view of a UCS turned +23, but that has only been reasoned, not measured. **2026-11-21 (D-90): the sign was flipped from the code (it is now 360 - 23 = 337); run AF6** | NOT RUN |
| D16 | `autocad_add_viewport(paper_centre=..., paper_width=..., paper_height=...)` | The viewport is where those numbers say, in paper units | **PASS** 2026-10-28, AutoCAD 2027 (26.0s): 12 viewports at 1:50, 1:20, 1:10, 1:2 and 1:1; each `paper_rect` matched the centre and size asked and the plotted sheets showed them there, locked |
| D17 | After D13, zoom inside the viewport | Refused / no change: the lock held and the scale is still true | NOT RUN |
| D18 | `autocad_save_view` from a window, then `autocad_list_views` | The corners come back the same; `zoom_to` showed the area | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): LC-AREA saved and read back as 4000.0 x 3000.0, corners exact |
| D19 | `autocad_export(area="view", view_name=...)` then `autocad_add_viewport(view_name=...)` | The PDF and the viewport show the **same** area | NOT RUN |
| D20 | `autocad_export(area="layout", scale="1:1")` on the D-101 sheet | The PDF is the sheet, title block and all, at full size; the layout's page setup is put back | **FAIL then fixed, re-run NOT RUN** 2026-10-28, AutoCAD 2027 (26.0s): `Outcome unknown: AutoCAD went busy`, no PDF. Two causes found by hand: setting `CenterPlot` on a layout plot raises, and choosing the plotter drops an A1 layout to ANSI A. `_plot_pdf` now skips `CenterPlot` for `area="layout"` and keeps the layout's own sheet when no `paper_size` is given. **A third, found 2026-11-23 (#40, D-141):** the scale was set as `CustomScale`, which a layout does not have; it is now `SetCustomScale`, so the re-run would have stopped there too |
| D21 | `autocad_drawing_setup(units="millimeters", scale="1:50", paper_text_height=2.5, osnaps=[...])` with `dry_run=true`, then false | The dry run writes nothing; the real run sets INSUNITS, DIMSCALE 50, LTSCALE 50, CANNOSCALE 1:50, TEXTSIZE 125, OSMODE; each `from`/`to` matches what SETVAR reports | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): dry run wrote nothing; then DIMSCALE 50, LTSCALE 50, TEXTSIZE 125, CANNOSCALE 1:50, OSMODE 35 |
| D22 | `autocad_drawing_setup` on a drawing where one variable is read-only for that release | That one is in `failed`; the rest still land | NOT RUN |
| D23 | `autocad_create_styles` with a text style and a dim style that has a `text_style` and a `precision`, then dimension something | The dim uses the new style at the right size; no notes on the style; **the drawing's own DIM variables are back where they were** (check DIMSCALE, DIMTXT, DIMTXSTY and DIMDEC with SETVAR). On 2026-10-28 a dim style with `"text_style": "ROMANS"` failed outright (`could not convert string to float: 'S'`); fixed, re-run NOT RUN | **PASS** 2026-12-26, AutoCAD 2027 (26.0s): LC-DIM made; the drawing's DIMSCALE/DIMTXT/DIMASZ are back at {'DIMSCALE': 50.0, 'DIMTXT': 0.18, 'DIMASZ': 0.18, 'DIMTXSTY': 'Standard', 'DIMDEC': 4} |
| D24 | `autocad_remap_layers(preset="ifc", dry_run=true)` on a real IFC or Revit export | `counts` and `by_rule` match a hand count of 3 sampled layers; nothing changed | **PASS** 2026-12-26, AutoCAD 2027 (26.0s): planned 3 moves and 3 new layers, and moved nothing |
| D25 | The same with `dry_run=false, set_bylayer=true` | Objects moved, the layers exist with the right colours, the drawing now plots in those colours; a locked layer appears in `failed` and the rest still land | **PASS** 2026-12-26, AutoCAD 2027 (26.0s): moved 3, A-WALL is colour 8 (so it plots in colour), and the locked one is in failed: On locked layer (source: AutoCAD.Application) |
| D26 | `autocad_tidy_entities(flatten_z=0, off_layer_0=..., dry_run=false)` on that import | Z is 0 throughout (check with LIST), layer 0 is empty of geometry, the plan now hatches and trims | **PASS** 2026-12-26, AutoCAD 2027 (26.0s): moved off layer 0 to LC-REVIEW and set ByLayer (colour 256) |
| D27 | `autocad_sequence` of layout + title block + viewport | All three land in order; each step's own answer comes back; Ctrl+Z backs them out one at a time | **PASS** 2026-12-26, AutoCAD 2027 (26.0s): 3 steps ran in order, each handing back its own handle |
| D28 | `autocad_sequence` with a bad argument in step 3 | Refused before step 1 runs; **the drawing is untouched** | **PASS** 2026-12-26, AutoCAD 2027 (26.0s): step 3 refused before step 1 ran; entity count unchanged at 12 |
| D29 | `autocad_sequence` with a third step that changes an object on a locked layer (moves a corner of it) | Steps 1-2 are in the drawing, that step reports the refusal, the rest are skipped, and the hint names the step | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): steps 1-2 are in the drawing (+2 objects), step 3 reported the locked layer, step 4 skipped, and the hint names step 3 |
| D30 | `autocad_sequence` containing `autocad_save_drawing`, and one containing `autocad_run_lisp` | Both refused, naming the level; nothing ran. **This is the padlock ceiling (D-29) and must be re-run whenever a tool is added** | **PASS** 2026-12-26, AutoCAD 2027 (26.0s): save_drawing refused (publish), run_lisp refused (admin), nested sequence refused |
| D31 | After the whole set, `autocad_preview` and `autocad_check_standards` | The sheet looks right and the standard passes | NOT RUN |
| D32 | `autocad_drawing_setup(scale="1:10")`, then `autocad_drawing_setup(scale=10)` | The first sets CANNOSCALE 1:10 and DIMSCALE 10 with nothing in `failed`; the second is **refused**, asking for '1:10' or '10:1', and DIMSCALE is still 10. On 2026-10-28 both failed with `could not convert string to float: ':'`; fixed, re-run NOT RUN | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): scale='1:10' set CANNOSCALE 1:10 and DIMSCALE 10; scale=10 was refused, asking for '1:10' or '10:1' |
| D33 | With a sheet tab active (after creating layouts and a Save As), `autocad_status`, then `autocad_add_table(space="paper")`; then click into the sheet's viewport (MSPACE) and `autocad_status` again | Status answers with `active_space: "paper"`, `active_layout` the tab on screen and nothing in `unreadable`; the table lands on that sheet; in the viewport, `active_space` is still `"paper"` with `viewport_active: true`. Was **FAIL** 2026-10-28, AutoCAD 2027 (26.0s): both raised a bare `Exception occurred`; status worked again once the Model tab was clicked. **Fixed offline (#39, D-141):** the space and tab come from TILEMODE and CTAB, not COM's ActiveSpace / ActiveLayout (which lagged the tab on 2026-11-22, D-125); `space="paper"` and the sheet count use the block of the sheet CTAB names when COM's layout lags or `doc.PaperSpace` throws; a COM error in the gate's first look is an answer, not a bare exception. Which of these AutoCAD hit is not known: re-run NOT RUN | NOT RUN |

## Group E - Geometry, annotation and 3D (AutoCAD 2027, this PC)

The 12 tools added on 2026-10-26 ([10](10-geometry-annotation-3d.md)). The
geometry and the layout arithmetic are covered offline (`tests/test_shapes.py`,
`test_dimension_run.py`, `test_annotate.py`, `test_solids.py` - 400 tests);
**every COM call below is NOT RUN.** Four of these methods were matched to
Autodesk's reference but have never been called from this server, and they are
marked.

**Set-up:** a scratch drawing in millimetres, Changes on, DIMSCALE set with
`autocad_drawing_setup(scale="1:10")`.

| Row | Do | Pass looks like | Result |
|---|---|---|---|
| E1 | `autocad_make_shape(shape="slot", settings={"length":120,"width":40})` then LIST it | **One** LWPOLYLINE, not a pile of arcs; measure it: 120 long, 40 wide, round both ends | **PASS** 2026-12-26, AutoCAD 2027 (26.0s): one polyline, 2 arcs of r20, perimeter 285.6637 = 2x80 + pi x 40 (285.6637) |
| E2 | `shape="rounded_rectangle"` 2400 x 1200 r50 | One polyline, overall size exactly 2400 x 1200, corners truly tangent | **PASS** 2026-12-26, AutoCAD 2027 (26.0s): 2400.0 x 1200.0 overall, 4 corner arcs of r50, one object |
| E3 | `shape="flange"` 200 OD, 8 holes, 160 PCD, bore 100, with `centreline_layer` | 11 circles; every hole centre 80 from the middle; the pitch circle on its own layer | **PASS** 2026-12-26, AutoCAD 2027 (26.0s): 11 objects; all 8 holes of r9 exactly 80 from the centre (160 PCD) |
| E4 | `shape="cone_development"` 200 to 100 over 150 | **Measure the two arcs.** Outer must be 628.3 (pi x 200), inner 314.2 (pi x 100). This is the one row that proves a flat pattern | **PASS** 2026-12-26, AutoCAD 2027 (26.0s): outer arc 628.3185 = pi x 200 (628.3185); inner arc 314.1593 = pi x 100 (314.1593) |
| E5 | `shape="stair"` 14 risers at 175, going 280, both `view="section"` and `view="plan"` | Section climbs to 3920 x 2450; plan is 3920 x 1200 with 13 tread lines | NOT RUN |
| E6 | `shape="steel_section"` for i, c, l, t, shs, chs | Each outline is the right depth and width, corners square | NOT RUN |
| E7 | `shape="detail_bubble"` with a sheet, and `shape="revision_tag"` | **The text sits centred on its point, both ways** - this is the DXF 72/73/11 justification working | **PASS** 2026-12-26, AutoCAD 2027 (26.0s): the text's box is centred 0.0000 from the bubble centre - justification took |
| E8 | `shape="scale_bar"` scale 1:50, length 100 | Bar 100 long on the paper; labels read 0 to 5000 | NOT RUN |
| E9 | `autocad_make_shape(..., coords="ucs")` on a 23 degree UCS | The shape comes out square to the UCS grid, not to the world | **PASS** 2026-12-26, AutoCAD 2027 (26.0s): failed first, then fixed (D-190) and run again: the shape came out square to the 23 degree UCS (a side at 23.000 degrees) |
| E10 | `autocad_make_shape(..., dry_run=true)` | Operations come back, nothing is drawn | **PASS** 2026-12-26, AutoCAD 2027 (26.0s): failed first, then fixed (D-190) and run again: 10 operations reported, entity count unchanged at 3 |
| E11 | `autocad_dimension_run` chain along 4 grid points, offset 500, `include_overall=true` | 4 dimensions; the three gaps on one line, the overall above; **each "measured" equals its "expected"** | **PASS** 2026-12-26, AutoCAD 2027 (26.0s): chain [3000.0, 4500.0, 4500.0] adds up to the overall 12000.0; every measured value matches |
| E12 | The same as `mode="baseline"` | Each dimension back to the first point, each on its own line stepped 500 clear | NOT RUN |
| E13 | `mode="ordinate"` with a datum, first with the UCS origin elsewhere, then after `autocad_set_ucs(mode="origin", origin=<datum>)` | **AddDimOrdinate: never called from here before.** The first is **refused** before drawing, naming the `autocad_set_ucs` call; the second gives ordinate dimensions with leaders, each `measured` equal to its `expected` (the distance from the datum). AutoCAD measures ordinates from the UCS origin, so before 2026-10-28 a datum elsewhere drew wrong values; re-run NOT RUN | **PASS** 2026-12-26, AutoCAD 2027 (26.0s): a datum off the UCS origin was refused; with the origin on it the ordinates read [0.0, 1200.0, 3600.0] |
| E14 | `axis="aligned"` on a sloping run | The true length, text offset perpendicular to the run | NOT RUN |
| E15 | `autocad_add_centre_marks(layer_filter=..., extend=...)` | A cross on every circle, centre lines running past, all on the layer asked for; `min_radius` skips the small ones | **PASS** 2026-12-26, AutoCAD 2027 (26.0s): 4 circles marked, 24 lines, all on LC-CNTR |
| E16 | `autocad_add_multileader` with **three** arrow points | One MULTILEADER, three leader lines, one note. **AddLeader / AddLeaderLine: never called from here before** | **PASS** 2026-12-26, AutoCAD 2027 (26.0s): one MULTILEADER with 3 leader lines - AddLeader and AddLeaderLine work from here |
| E17 | `autocad_add_multileader(block=...)` | The block is carried at the end of the leader | NOT RUN |
| E18 | `autocad_add_table` with a title, headers and 5 rows, `text_height` and `text_style` | A real TABLE object, editable, title and header rows filled, column widths as asked, text at the height asked on every row and nothing in `not_set`. **AddTable / SetText / SetColumnWidth: never called from here before.** On 2026-10-28 the height came back `not_set: TitleTextHeight, HeaderTextHeight, DataTextHeight` and the text was tiny; now `SetTextHeight` / `SetTextStyle` on all three row types, re-run NOT RUN. Also 2026-10-28 with `space="paper"` on a sheet tab: a bare `Exception occurred` before AddTable was reached (AddTable itself worked through LISP), see D33 | **PASS** 2026-12-26, AutoCAD 2027 (26.0s): a TABLE of 5 x 3, 13 cells filled |
| E19 | `autocad_extract_attributes` then `autocad_add_table` with those rows | The schedule appears as a table with one row per block | NOT RUN |
| E20 | `autocad_add_revision_cloud(handle=...)` with a margin | One polyline round the object, arcs bulging **outward**, even size (shorter only where one cuts a corner), no stub arc | **PASS** 2026-12-26, AutoCAD 2027 (26.0s): failed first, then fixed (D-190) and run again: one polyline of 15 arcs, 371.6 to 525.5 long (shorter only across a corner) - no stub |
| E21 | The same on a boundary traced clockwise | Arcs still bulge outward, not inward | NOT RUN |
| E22 | `autocad_add_solid` box 2400 x 1200 x 200 at the origin | **The base sits on z=0**, not z=-100. Check with LIST | **PASS** 2026-12-26, AutoCAD 2027 (26.0s): base at z=0.0, top at z=200.0, volume 5.76e+08 = 2400 x 1200 x 200 |
| E23 | `autocad_add_solid` for wedge, cylinder, cone, sphere, torus | Each the right size, base on z=0 where it has one | **PASS** 2026-12-26, AutoCAD 2027 (26.0s): volumes: cylinder 2.12058e+08, cone 2.51327e+07, sphere 6.54498e+07, wedge 3e+07, torus 2.13183e+07 |
| E24 | `autocad_extrude_profile` on a closed polyline, height 200 | A 3D solid; the intermediate REGION is **gone**; the original polyline is **still there** | **PASS** 2026-12-26, AutoCAD 2027 (26.0s): volume 1.2e+08 = 1000 x 600 x 200; the profile is still there and the region was cleaned up (63 -> 64 entities) |
| E25 | The same with a taper | The sides draw in as it rises | NOT RUN |
| E26 | `autocad_extrude_profile` with `revolve_angle=360` and an axis | A solid of revolution. **AddRevolvedSolid: never called from here before** | **PASS** 2026-12-26, AutoCAD 2027 (26.0s): revolved 360 degrees about the Y axis; volume 5.5292e+08 |
| E27 | `autocad_extrude_profile` on curves with a gap in them | Refused in plain words, naming what to check; nothing left behind | NOT RUN |
| E28 | `autocad_solid_boolean` subtract: 4 cylinders out of a plate | Holes through the plate; the cylinders gone; **volume_after is less than volume_before**. On 2026-10-28 every real solid was refused (`2E1 is a AcDb3dSolid, not a 3D solid`), and slice, clash check and `solids_only` materials had the same fault; fixed, re-run NOT RUN | **PASS** 2026-12-26, AutoCAD 2027 (26.0s): volume 1.2e+07 -> 1.19215e+07; removed 78539.8 for two 50 dia holes (expected 78539.8) |
| E29 | `autocad_solid_boolean` with a handle that is a line | Refused **before anything is consumed** - the other solids must all still be there | **PASS** 2026-12-26, AutoCAD 2027 (26.0s): a line among the solids was refused by name, and neither solid was consumed |
| E30 | `autocad_solid_boolean` subtract two solids that do not touch | The warning about the volume not changing appears | NOT RUN |
| E31 | `autocad_solid_properties` on that plate | Volume matches 2400x1200x200 less the holes; centroid sensible; bounding box right | **PASS** 2026-12-26, AutoCAD 2027 (26.0s): volume 1.19215e+07, centroid [-0.0, 60000.0, 10.0], size [1000.0, 600.0, 20.0] |
| E32 | `autocad_draw_3d_path` with helix r100, 3 turns, rise 600 | One 3D polyline; starts at (100,0,0), ends at (100,0,600) | **PASS** 2026-12-26, AutoCAD 2027 (26.0s): 3D polyline of 109 points, length 1975.9 (expected about 1978.1), rising 600.0 |
| E33 | `autocad_draw_3d_path` with points through a building | One 3D polyline following them | NOT RUN |
| E34 | `autocad_set_3d_view(direction="sw_iso", visual_style="hidden")` then `autocad_preview`; then `visual_style="realistic"` | The model is shown from the south-west with hidden lines, then shaded; nothing in `not_set`; AutoCAD not left at a prompt; **no padlock was needed**. On 2026-10-28 `realistic` came back `not_set: visual_style (Error setting system variable)`: VSCURRENT is a command, not a variable, and is now typed as one. Also try 'shaded with edges' and 'shades of gray': their options (`_E`, `_G`) are from the prompt's capitals, not from a run. Re-run NOT RUN | **PASS** 2026-12-26, AutoCAD 2027 (26.0s): sw_iso + hidden, then realistic, then back to plan: VSCURRENT took each, nothing left waiting |
| E35 | `autocad_set_3d_view(direction="top", visual_style="2dwireframe")` | Back to plan and normal drafting | NOT RUN |
| E36 | `autocad_batch_draw` with `bulges` on a polyline and `align` on a text | The arc is part of the polyline; the text is justified. These two are what every shape depends on | **PASS** 2026-12-26, AutoCAD 2027 (26.0s): bulge 0.4142 became a 90.000 degree arc inside the polyline; centred text's box middle at x=500.00 |

## Group F - The rest of 3D: oval shapes, sweeps, slices, clashes, materials (AutoCAD 2027, this PC)

`tools/live_check.py --group F` measures most of these. Every COM call named here is one this
server has **never made**: `AddEllipticalCylinder`, `AddEllipticalCone`,
`AddExtrudedSolidAlongPath`, `SliceSolid`, `CheckInterference`, `Rotate3D`, `Mirror3D`, and the
`Material` property. Their signatures came from Autodesk's reference and community examples, not
from a run. `SectionSolid` is deliberately **not** built: no documented signature could be found.

| Row | Do | Pass looks like | Result |
|---|---|---|---|
| F1 | `autocad_add_solid(shape="elliptical_cylinder", length=400, width=200, height=2000)` | Bounding box measures 400 x 200 x 2000. **Length and width are overall sizes, not half axes** - if it comes out 800 x 400, drop the `/2.0` in `tools/solids.py`. Before 2026-10-28 there was no AutoCAD call for the oval shapes at all (they fell through to the torus and always failed); re-run NOT RUN | **PASS** 2026-12-26, AutoCAD 2027 (26.0s): 400 x 200 x 2000, base on z=0 |
| F2 | The same with `shape="elliptical_cone"` | Base 400 x 200, coming to a point 2000 up | **PASS** 2026-12-26, AutoCAD 2027 (26.0s): base 400 x 200, 600 high, volume 1.25664e+07 |
| F3 | `elliptical_cylinder` with length and width equal | Refused, telling you to use `cylinder` with a radius | **PASS** 2026-12-26, AutoCAD 2027 (26.0s): an oval with equal axes was refused and pointed at shape='cylinder' |
| F4 | `autocad_extrude_profile(handles=[a 100 dia circle], path_handle=a 3000 long polyline)`: first with the circle flat in plan like the route, then stood up square to it with `autocad_transform_3d` | The first is refused and says how to stand the profile up. The second gives one solid following the route; volume about pi x 50^2 x 3000 | **PASS** 2026-12-26, AutoCAD 2027 (26.0s): failed first, then fixed (D-190) and run again: swept along a polyline; volume 2.35619e+07 (expected about 23561945) |
| F5 | `autocad_slice_solid(plane="horizontal", through=[0,0,100], keep="both")` on a 200 high box | Two solids; their volumes add up to the original | **PASS** 2026-12-26, AutoCAD 2027 (26.0s): 2e+08 became 1e+08 + 1e+08 = 2e+08, cut at mid height |
| F6 | The same with `keep="positive"` | One solid, half the volume; nothing else left behind | **PASS** 2026-12-26, AutoCAD 2027 (26.0s): one solid left, 2e+08 -> 1e+08, entity count unchanged at 7 |
| F7 | `autocad_slice_solid(plane="normal", normal=[1,1,0])` | Cut on the diagonal, the plane facing where you said | NOT RUN |
| F8 | `autocad_slice_solid` on a line | Refused naming it as not a 3D solid; the line is untouched | **PASS** 2026-12-26, AutoCAD 2027 (26.0s): a line was refused by name and left alone |
| F9 | `autocad_check_interference` on a duct through a beam | `clashes: 1`, and the overlap volume matches the overlap you can measure | **PASS** 2026-12-26, AutoCAD 2027 (26.0s): failed first, then fixed (D-190) and run again: 1 clash, overlap volume 1.8e+07 (expected about 18000000) |
| F10 | The same on two solids that do not touch | `clear: true`, `clashes: 0` | **PASS** 2026-12-26, AutoCAD 2027 (26.0s): two solids 5 m apart: clear, 1 pair checked |
| F11 | `autocad_check_interference(create_solids=false)` | **The entity count is unchanged.** AutoCAD builds the overlap to measure it; this must clean it up | **PASS** 2026-12-26, AutoCAD 2027 (26.0s): failed first, then fixed (D-190) and run again: clash still found, entity count unchanged at 4 |
| F12 | `autocad_check_interference(create_solids=true, layer="Z-CLASH")` | The overlaps are drawn on Z-CLASH and can be seen | **PASS** 2026-12-26, AutoCAD 2027 (26.0s): failed first, then fixed (D-190) and run again: the overlap was drawn on LC-CLASH as a 3dsolid |
| F13 | `autocad_check_interference(handles=[3 solids])` with no `against` | 3 pairs checked, not 6 or 9 | **PASS** 2026-12-26, AutoCAD 2027 (26.0s): 3 solids against themselves = 3 pairs, each once |
| F14 | `autocad_transform_3d(operation="move", displacement=[0,0,3500])` | Everything 3500 higher; bounding box min z up by 3500 | **PASS** 2026-12-26, AutoCAD 2027 (26.0s): lifted to z=3500.0 |
| F15 | `autocad_transform_3d(operation="rotate", axis_direction=[1,0,0], angle=90)` | Tipped about the X axis, not about Z | **PASS** 2026-12-26, AutoCAD 2027 (26.0s): a 1000 tall column tipped about X is now 100.00 tall - it lay down |
| F16 | `autocad_transform_3d(operation="mirror", plane_point=[0,0,2000], plane_normal=[0,0,1])` | A reflection above, original kept; `new_handles` has one entry | **PASS** 2026-12-26, AutoCAD 2027 (26.0s): original base still z=0; the reflection's top is z=4000 |
| F17 | `autocad_transform_3d(operation="array", levels=5, level_spacing=3600)` | 4 new copies; the top one 14400 up | **PASS** 2026-12-26, AutoCAD 2027 (26.0s): 4 copies at z = [3600, 7200, 10800, 14400] |
| F18 | `autocad_list_materials` on a drawing with materials in it | Each name, and `in_use` counting the objects carrying it | NOT RUN |
| F19 | `autocad_apply_material(material="NoSuchThing")` | Refused, **listing the materials the drawing does have**, and saying the library cannot be reached from automation | **PASS** 2026-12-26, AutoCAD 2027 (26.0s): refused, named the Materials Browser, and listed the drawing's 3 material(s) |
| F20 | `autocad_apply_material(material="Steel", layer_filter=...)` then `autocad_set_3d_view(visual_style="realistic")` and `autocad_preview` | The solids look like steel in the picture | NOT RUN |
| F21 | `autocad_apply_material` on a line with `solids_only=true` | Skipped and reported, not silently applied | **PASS** 2026-12-26, AutoCAD 2027 (26.0s): 'ByBlock' on a line was skipped and reported, not silently applied |
| F22 | `autocad_render` to a PNG, preset "Low", with Admin on | Either the file appears, or the result says the command line is waiting. **Rendering from a script is reported to drop objects - compare the image with a render done by hand before trusting it** | REMOVED 2026-11-21: `autocad_render` is gone ([D-87](DECISIONS.md), #158); nothing to run |
| F23 | `autocad_sequence` with a step naming `autocad_run_lisp` (it named `autocad_render` until that was removed, D-87) | Refused: Admin is above the sequence ceiling | **PASS** 2026-12-26, AutoCAD 2027 (26.0s): autocad_run_lisp is above the sequence ceiling, as Admin should be |

## Group G - Splines, multilines, wipeouts, xrefs, pattern and linetype files (AutoCAD 2027, this PC)

The 7 tools added on 2026-10-28. Their arithmetic and the text they send are tested offline
(`tests/test_drafting.py`, `test_xrefs.py`, `test_patterns.py`); **every COM call and typed command
below is NOT RUN**. By hand: Changes on, and Publish for G10-G12.

| Row | Do | Pass looks like | Result |
|---|---|---|---|
| G1 | `autocad_draw_spline(points=[[0,0],[1000,500],[2000,0],[3000,800]])`, then LIST | One SPLINE through all four points (fit points, not control points); its ends leave along the first and last segments | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): one SPLINE with the four points as its fit points; StartTangent along the first segment and EndTangent along the last |
| G2 | The same with `closed=true`, and one with `coords="ucs"` on a 23 degree UCS | The closed one is closed smoothly (Closed2 accepted, nothing in `not_set`); the UCS one follows the UCS grid | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): closed with nothing in not_set, through the four points, the same direction leaving and arriving at the seam; on a 23 degree UCS the fit points are the four turned 23 degrees about the UCS origin |
| G3 | `autocad_draw_multiline(points=[[0,0],[5000,0],[5000,3000]], scale=200)` | One MLINE, 200 wide, centred on the points; the drawing's CMLSTYLE unchanged afterwards | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): one MLINE, 100 to each side of the points (x to 5100, y from -100); CMLSTYLE still STANDARD |
| G4 | The same with `justification="top"`, then `"bottom"`, and `style=` a style the drawing lacks | The lines run to one side, then the other; the missing style is refused naming MLSTYLE, nothing drawn | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): top reaches y -200 and bottom y 0 from the points, 200 wide to one side each; a style the drawing lacks is refused naming MLSTYLE and nothing is drawn |
| G5 | `autocad_add_wipeout(points=[[0,0],[1200,0],[1200,450],[0,450]])` over a hatch, with a UCS set and running snaps on; then once from inside an active layout viewport. Since D-156 (#291) the plug-in makes it: needs the plug-in built from that change | A WIPEOUT exactly there in world coordinates (not snapped, not shifted by the UCS); the hatch hidden behind it; nothing typed on the command line. From the viewport it is in model space. Then the #291 outline `[[7441.94,-591.02],[7457.5,-624.54],[7457.5,-584.54],[7441.94,-551.02]]`, `layer="E-CT-FIXING"`, zoomed away from it: one wipeout on that layer | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): exactly 0,0 to 1200,450 with a 23 degree UCS and endpoint snap on; the #291 outline one wipeout on E-CT-FIXING at 7441.94,-624.54 to 7457.5,-551.02 while zoomed away; from inside a viewport it is in model space. Whether the hatch is hidden behind it, and the command line, were not looked at |
| G6 | `autocad_add_wipeout(boundary_handle=<closed rectangle>, erase_boundary=true, frames="show_no_plot")` | The wipeout takes the rectangle's place; WIPEOUTFRAME reads 2; frames on screen, not on a plot | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): the rectangle gone, one wipeout where it was, WIPEOUTFRAME 2 (seen on screen, not plotted: AutoCAD's own meaning of 2; no plot was looked at) |
| G7 | `autocad_attach_xref(path=<a .dwg>, insertion=[0,0])`, then `overlay=true` with another name | Both appear in XREF palette as Attach and Overlay, at the origin, named after the file | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): lc-g7-ref (named after the file) and LC-G7-OV both loaded at 0,0; block table flags 36 and 44: the second is the overlay |
| G8 | Change the referenced file, then `autocad_manage_xref(action="reload")`; then `unload` | The change shows after reload; unload hides it and the palette says Unloaded | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): after reload the xref reaches the circle added to its file (x to 3200); after unload it reads unloaded |
| G9 | `autocad_manage_xref(action="bind")` without, then with `confirm=true`; another with `action="detach"` | Without confirm nothing changes; bind turns it into a block with NAME$0$ layers; detach removes it and every instance | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): without confirm nothing changed; with it lc-g9-a is a block with the layer lc-g9-a$0$LC-G9; detach took lc-g9-b and both of its instances |
| G10 | `autocad_create_hatch_pattern(name="HX-45", spacing=3)`, then `autocad_add_hatch(pattern="HX-45")` | HX-45.pat in Heron's support folder, the folder once in OPTIONS > Files > Support File Search Path, and the hatch drawn with it (it falls back to the custom pattern type). Note whether AutoCAD refuses the unknown name at AddHatch itself (then the fallback works) or only later at Evaluate (then it does not, and the fallback needs moving) | NOT RUN |
| G11 | `autocad_create_linetype(name="CHWS", text="CHWS")` with `autocad_drawing_setup(scale="1:50")` set, on a long line | ---- CHWS ---- along the line, text upright on it and clear of the dashes, the right size on a 1:50 plot. If the text crowds the dashes, re-run with `text_width` and note the value | NOT RUN |
| G12 | `autocad_create_linetype(name="DD-12", dashes=[12, -3, 0, -3])` | A dash-dot line, 12 dash, 3 gap, dot | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): DD-12 loaded with 12 dash, 3 gap, dot, 3 gap as AutoCAD holds it, and a line takes it; not looked at on screen |

## Group H - Plug-in operations: loft, solid edges and faces, thicken, super hatch (AutoCAD 2027, this PC)

The 8 tools added on 2026-10-29, done by the plug-in itself through the AutoCAD .NET API (D-40).
The bridge's rules (which job, which level, which operations), the edge and face words and the
tile grid are tested offline (`RunTests.cs`, `tests/test_plugin_tools.py`), and the add-in
**compiles** against AutoCAD 2021-2024, 2025-2026 and 2027; **every row below is NOT RUN**. First
install plug-in **1.2.0** (`tools/build_plugin.py`, close AutoCAD, `tools/install_plugin.py`). By
hand: Changes on. For H3-H8, a box from `autocad_add_solid(shape="box", length=1000, width=600,
height=400)`.

| Row | Do | Pass looks like | Result |
|---|---|---|---|
| H1 | With a plug-in older than 1.2.0 installed (1.1.0 for example), `autocad_fillet_solid_edges(box, radius=50, edges="vertical")` | Refused: "needs Heron's plug-in 1.2.0 or newer ... Nothing was sent"; the box unchanged | NOT RUN |
| H2 | `autocad_list_solid_faces_and_edges(box)` | 6 faces, all `plane`, the top one centred at z=400 with normal [0,0,1]; 12 edges, all `line`, lengths 1000 / 600 / 400. Then one Ctrl+Z undoes the box, not a step the listing left | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): 6 plane faces, the top one centred at z 400 facing up; 12 line edges of 400, 600 and 1000; one Ctrl+Z then took the box itself |
| H3 | `autocad_fillet_solid_edges(box, radius=50, edges="vertical")`, look in Conceptual | The four upright corners rounded, R50; `volume_after` below `volume_before`. **One Ctrl+Z** puts the sharp box back (the plug-in's transaction is one undo step) | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): volume 239,141,593 as four R50 upright corners give, and 240,000,000 again after one Ctrl+Z; not looked at |
| H4 | The same with `radius=5000` | Refused: "AutoCAD would not round ... Nothing was changed"; the box unchanged and no undo step added | **FAIL** 2026-12-27, AutoCAD 26.0s (LMS Tech): one Ctrl+Z after the refusal did not take the box: the refusal left a step |
| H5 | `autocad_chamfer_solid_edges(box, face="top", distance=20)` | The four top edges bevelled 20 x 20; the bottom ones sharp | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): volume 239,370,667, the top face 960 x 560, four bevels, the bottom face still 1000 x 600 |
| H6 | `autocad_shell_solid(box, thickness=10, remove_faces="top")` | An open-top box, walls and floor 10 thick inside the old outline; volume 1000x600x400 - 980x580x390 = 18,324,000 | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): volume 18,324,000, the outline still 1000 x 600 x 400, the floor inside 980 x 580 at z 10 |
| H7 | `autocad_press_pull_faces(box, faces="top", distance=150)` | The box 550 tall; volume up by 1000x600x150 = 90,000,000 | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): 550 tall, volume up by 90,000,000 |
| H8 | `autocad_loft(sections=[a 600 x 400 rectangle at z=0, a 450 circle at z=500])` | One solid, a rectangle-to-round transition 500 long; both outlines still there | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): one solid 500 long with a 600 x 400 end and a 450 round end; both outlines still there |
| H9 | `autocad_thicken_surface` on a 1000 x 1000 PLANESURF, `thickness=20`; then again with `both_sides=true` | A 20 thick solid (volume 20,000,000); the surface still there. With `both_sides` it is 20 thick, 10 each side | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): 20 thick, 20,000,000, the surface still there; WRITE DOWN: with both_sides it is 20 thick (z -10 to 10), split; autocad_thicken_surface's wording says this is not proven yet and should say so |
| H10 | `autocad_super_hatch(boundary=<an L-shaped closed polyline with one arc corner>, block=<a 600 x 300 rectangle block>)` | One block reference (LIST: SUPERHATCH-1). Tiles show only inside the outline, following the arc; ERASE takes it all; **one Ctrl+Z** takes it away. XCLIPFRAME 1 shows the clip frame | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): one reference SUPERHATCH-1 of 40 tiles on the 600 x 300 grid; one Ctrl+Z took it and its block; its clip has 22 points following the arc (area 5,380,573). Not looked at on screen; ERASE and XCLIPFRAME were not tried |
| H11 | The same with `angle=45, origin=<the room centre>` | The grid and tiles turned 45 degrees, a tile's base point on the origin | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): 112 tiles, every one turned 45 degrees on the turned 600 x 300 grid, one base point on [1500.0, 1200.0] |
| H12 | Ask to keep on: fillet the box, answer Discard; super hatch, answer Discard | The sharp box back; the hatch reference gone, and PURGE finds no SUPERHATCH block left | NOT RUN |
| H13 | Put the box on a locked layer, then fillet it | Refused: "on a locked layer ... Nothing was changed" | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): refused ('An object this needs is on a locked layer. Unlock the layer first. Nothing was changed.'), the box unchanged |

## Group I - From the ADN-DevTech study: xref tree, drawing report, multi-sheet PDF, busy command (AutoCAD 2027, this PC)

Added on 2026-11-04 ([D-41](DECISIONS.md), [11](11-adn-repos-study.md)). The logic is tested
offline (`tests/test_adn_tools.py`, `tests/test_memory_check.py`, `RunTests.cs`), and the add-in
**compiles** for all three AutoCAD builds; **every row below is NOT RUN**. I3-I6 need plug-in
**1.3.0** installed.

| Row | Do | Pass looks like | Result |
|---|---|---|---|
| I1 | `autocad_xref_tree` on a drawing with one xref that holds a nested xref, and one xref whose file was renamed while the drawing was closed | The nested one listed under its parent, both `loaded`; the renamed one `not found` and in `broken`. Matches the External References palette | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): lc-i1-child listed under lc-i1-parent, both loaded; lc-i1-lost 'not found' and in broken. The External References palette was not looked at |
| I2 | `autocad_drawing_report` on a consultant's drawing | Units, layer counts (off / frozen / locked), blocks, xrefs, styles, sheets with their paper, and model-space counts match LAYER, the palettes and QSELECT by hand | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): on a drawing the runner built: units, the layers with the off, frozen and locked one, the block, the xref, the A3 sheet and 5 model objects by type all as put in. Not tried on a consultant's drawing |
| I3 | Changes and Publish on; save; `autocad_publish_pdf(path=...)` on a drawing with 3 sheets, one never opened | One PDF, 3 pages in tab order, each with its own page setup; the never-opened sheet is not blank. BACKGROUNDPLOT reads as before | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): one PDF of 3 pages (the papers [(842, 595), (1191, 842), (1684, 1191)]), sheets in tab order as answered, BACKGROUNDPLOT still 2. The pages were not looked at: open it and see the third is not blank and the order is 1, 2, 3 |
| I4 | Change something, do not save, then `autocad_publish_pdf` | Refused: "unsaved changes ... Save it first"; no PDF | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): refused ('This drawing has unsaved changes, and the PDF is made from the saved file. Save it first ('), no PDF |
| I5 | Publish off, then `autocad_publish_pdf` | Refused by the Publish padlock; no PDF | NOT RUN |
| I6 | Start HATCH and leave its dialog open; from the chat call `autocad_super_hatch` | After 30 s: "it is still in the HATCH command. Finish it or press Esc" | NOT RUN |
| I7 | `tools/memory_check.py --rounds 100` with Heron connected | PASS: the last Private Bytes reading within 10 % of the first. A FAIL is a leak to chase | NOT RUN |
| I8 | `autocad_publish_pdf` and `autocad_drawing_report` on AutoCAD 2025/2026 and 2021-2024 | As I2-I3 | NO MACHINE |

## Group J - Fixes from the cassette and bedroom models: banner, fillet, open commands, layout, preview (AutoCAD 2027, this PC)

Added on 2026-11-05. The rules are tested offline (`BannerJobsTests.cs`, `test_run_lisp_guard.py`,
`test_create_layout_cleanup.py`, the preview tests) and the add-in
**compiles** for all three AutoCAD builds; **every row below is NOT RUN**. Needs the rebuilt
plug-in installed.

| Row | Do | Pass looks like | Result |
|---|---|---|---|
| J1 | Banner on. `autocad_run_lisp('(command "_.CAMERA")')` so AutoCAD is left at the camera prompt; when the call fails, press Esc. Then `autocad_zoom(mode="extents")` | The zoom's card shows DONE and **closes about 1.4 s later**; it does not stay on screen | PASS 2026-11-05, AutoCAD 2027: the zoom's card closed by itself after DONE (user's eye). The CAMERA prompt was answered by hand, not Esc; old server code, which J1 does not depend on |
| J2 | Ten quick reads in a row (`autocad_status` x10) | Each card closes after its DONE; no card is left showing at the end | PASS 2026-11-05, AutoCAD 2027: 10 x autocad_status all answered; no card left showing (user's eye) |
| J3 | `autocad_add_solid` a 500 x 700 x 160 box, then `autocad_fillet_solid_edges(box, radius=60, edges="all")`; also `autocad_list_solid_faces_and_edges(box)` | The box rounded on every edge, volume down; the listing gives 6 faces and 12 edges. No "BoundaryRepresentation.Exception" | PASS 2026-11-05, AutoCAD 2027: box 56,000,000 -> 52,086,512.24 after R60 on all 12 edges (formula gives 52,086,512.3); listing 6 faces / 12 edges before, 26 / 48 after; no BoundaryRepresentation error |
| J4 | `autocad_run_lisp('(command "_.CAMERA" "0,0,0" "1,1,1")')` with running snaps on | Returns at once with `cancelled_command: "CAMERA"`; AutoCAD is free (no prompt left), the next call works, OSMODE is as it was | NOT RUN |
| J5 | `autocad_create_layout(name="J5", paper_size="A3")` on this PC | The sheet made with the PDF plotter; if it fails, the error says the layout was not kept and the Layout tabs show no J5 | NOT RUN |
| J6 | On a layout with PlotRotation 90, `autocad_preview` | The picture upright, as on screen; Page Setup still shows 90 afterwards | NOT RUN |

## Group K - Lights, materials and a saved 3D view for a render (AutoCAD 2027, this PC)

Added on 2026-11-05 ([D-42](DECISIONS.md)), for the two-storey villa model. The logic is tested
offline (`tests/test_render_setup.py`, `tests/test_make_block.py`, `RunTests.cs`), and the add-in
**compiles** for all three AutoCAD builds; **every row below is NOT RUN**. K1-K12 need plug-in
**1.4.0** installed. Set LIGHTINGUNITS to 2 first (K4 checks the warning when it is not).

| Row | Do | Pass looks like | Result |
|---|---|---|---|
| K1 | `autocad_add_light(position=[0,0,3000], intensity=1500)` | One point light; LIST shows AcDbLight named Pointlight1; Properties: photometric intensity 1500 cd, lamp colour 3000 K, on, shadows on; one Ctrl+Z removes it | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): AcDbLight Pointlight1, 1500 cd, 3000 K, on, shadows on; one Ctrl+Z removed it |
| K2 | `autocad_add_light(kind='spot', position=[0,0,3000], intensity=800, intensity_unit='lm', hotspot=40, falloff=60)` | A targeted spot pointing straight down, target just below it; Properties: 800 lm (flux), hotspot **40**, falloff **60**. If it shows 20 / 30 or 80 / 120, the API reads the angle as half or double the cone: record it, the tool needs changing | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): 800 lm, aimed straight down; the drawing holds hotspot 40.0 and falloff 60.0 degrees |
| K3 | `autocad_add_light(kind='distant', position=[0,0,10000], target=[5000,0,0], intensity=50000)` | Properties: 50000 lux; in a realistic view with DEFAULTLIGHTING 0 the faces turned towards +Z and +X are lit (the direction is light travel, from position to target) | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): 50000 lux, travelling along [0.447213595, 0, -0.894427191] (position to target). The lit faces in a realistic view were not looked at |
| K4 | LIGHTINGUNITS 0, then add any light | The light is made, and the reply's `warning` names LIGHTINGUNITS 0 and says to set it to 2. AutoCAD 2027 shows a message with only OK when the setting changes: Heron closes it (D-206). **With a plug-in of 1.10.0 or older press that OK by hand,** or AutoCAD waits | NOT RUN |
| K5 | `autocad_add_light(kind='web', web_file=<a maker's .ies>, ...)` | Properties: Photometric web shows that file; the web glyph is drawn | NOT RUN |
| K6 | `autocad_add_light(rgb=[0,120,255], ...)` | Properties: lamp colour 6500 K, filter colour 0,120,255; resulting colour blue | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): lamp colour 6500 K, filter colour 0,120,255; the resulting colour was not looked at |
| K7 | Draw a downlight can, add a spot under it, `autocad_make_block` with both handles; insert 3 more copies; render | The block holds the light (BEDIT shows it); all 4 inserts light the floor in the render; the Lights in Model palette lists them | NOT RUN |
| K8 | `autocad_create_material(name='Laterite', diffuse_rgb=[178,84,52], glossiness=0.1)`, then `autocad_apply_material(material='Laterite', handles=[<a box>])` | The Materials Browser shows Laterite; apply finds it straight away; the box is laterite red in a realistic view | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): Laterite is in the drawing's materials and on the box; the colour in a realistic view was not looked at |
| K9 | `autocad_create_material(name='Teak', texture=<a .jpg>)`, apply, realistic view | The wood image shows on the faces (its size is AutoCAD's default mapping; MATERIALMAP adjusts it) | NOT RUN |
| K10 | `autocad_create_material(name='Glass', transparency=0.9, refraction_index=1.5, reflectivity=0.1)`, apply to a pane, render | The pane is see-through in the render | NOT RUN |
| K11 | `autocad_create_material(name='LED Strip', luminance=2000, glow_kelvin=3000)`, apply to a thin box in a cove, night render (sun off) | The strip glows warm white; note whether the glow takes the diffuse colour as D-42 expects | NOT RUN |
| K12 | `autocad_create_material` with a name already there, then again with `replace=true` | Refused the first time; the second changes it, and objects already using it change too | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): refused the first time and left as it was; with replace=true the drawing's LC-K12 changed and the box still uses it. The colour was not looked at |
| K13 | `autocad_set_3d_view(direction='sw_iso')`, orbit a little, then `autocad_save_view(name='LIVING-3D', from_screen=true)`; zoom away; VIEW, restore LIVING-3D | The 3D angle comes back exactly; `autocad_list_views` shows it with `plan: false` | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): restored: VIEWDIR, TARGET, VIEWCTR and VIEWSIZE as saved; listed with plan false |
| K14 | K1-K13 on AutoCAD 2025/2026 and 2021-2024 | As K1-K13 | NO MACHINE |
| K16 | Plug-in **1.4.2**. `autocad_create_material(name='Plaster', texture=<library plaster .jpg>, texture_size=2000)`, apply to a box, then `(name='Plaster', diffuse_rgb=[238,232,220], replace=true)` | The box turns plain ivory in the realistic view; the result's `set` lists `texture cleared`. Before 1.4.2 the image stayed and the colour never showed (2026-11-09) | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): the material held the image, and after replace with a colour it holds none ('texture cleared'). The box in a realistic view was not looked at |
| K15 | Plug-in **1.4.1**, a mm drawing. `autocad_create_material(name='Walnut', texture=<Autodesk library walnut .jpg>, texture_size=1000)` and `(name='Marble', texture=<library marble>, texture_size=2000)`; apply each to a box 2000 x 2000 x 2000; realistic view, then a render. Then `(name='Tile', texture=<a tile .jpg>, bump=<same>, texture_size=600, texture_height=300, replace=true)` on the same box | Walnut grain and marble veining show, not flat colour; the result has `texture_size` and no warning; `(dictsearch (cdr (assoc -1 (dictsearch (namedobjdict) "ACAD_MATERIAL"))) "Walnut")` shows the diffuse group-43 diagonal 0.001 / 0.0005 and 1 at the end, as the hand fix of 2026-11-08. For the tile: 600 across, 300 up the side faces; record which way the X-facing faces lay it. Made without `texture_size`, the result warns "texture size not set" | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): the maps hold 1/1000, 1/2000 and 1/600 by 1/300 as the drawing stores them, and no texture_size warns. With a test image: grain, veining and how the X faces lay a tile were not looked at |

## Group L - Ribbon, Settings window, icons and brand colours (AutoCAD 2027, this PC)

Added on 2026-11-08 ([D-43](DECISIONS.md), [D-44](DECISIONS.md)). The add-in **compiles** for all
three AutoCAD builds and the colours are checked offline (`tests/test_brand_and_installer.py`);
**every row below is NOT RUN**.

| Row | Do | Pass looks like | Result |
|---|---|---|---|
| L1 | Start AutoCAD, open the Heron tab | Two buttons: **Heron** (black heron) and **Settings** (gear); no padlock buttons | PASS 2026-11-08, AutoCAD 2027 (#20 build): two buttons, Heron and Settings, no padlock buttons (user's eye) |
| L2 | Press **Heron** | The heron turns orange; the arrow shows Bridge Status | PASS 2026-11-08, AutoCAD 2027 (#20 build): the heron turned orange when connected (user's eye) |
| L3 | Press **Settings** | One Mist window: Changes, Admin, Publish, Ask to Keep, each with its padlock picture, one line and OFF | PASS 2026-11-08, AutoCAD 2027, #20 build (then a light window): the four rows with padlock pictures and buttons (user's eye). The dark Heron window from #21 is NOT RUN |
| L4 | In Settings press Changes' OFF, answer Yes | The question comes first; then Changes shows a red ON and the open padlock; the window stays open | NOT RUN |
| L5 | `autocad_draw_line` while Changes is on, then while it is off | On: the banner shows the orange CHANGING chip, then green DONE. Off: the refusal says "press Settings on the Heron tab" | NOT RUN |
| L6 | Bridge Status and the Keep question (Ask to Keep on) | Dark Heron window: orange heron and "Heron  Bridge Status" in the header, the lamp, the Changes card, THIS SESSION, Copy details; the Keep choices as dark cards, the focused one with an orange border | NOT RUN |
| L7 | `autocad_status`, then `autocad_draw_line` with Changes on | The glass card slides down: "Heron AI · Reading" then "Heron AI · Changing", orange, with the sheen, the turning rim and the time counting; then "Heron AI · Done" in green; it slides away about 1.4 s later | NOT RUN |
| L8 | In Settings press Admin's OFF while Changes is off | The Heron switch window: the padlock, "Turn Admin on?", the warning lines (including "Changes is off - Admin needs it on too"), Leave off and an amber Turn on; Esc and Leave off change nothing | NOT RUN |
| L9 | With a chat holding AutoCAD, Heron arrow -> Free this AutoCAD | The command line says it is free; a second chat is then accepted at once | NOT RUN |
| L10 | Hover over Heron, Bridge Status, Free this AutoCAD and Settings | One short sentence each | NOT RUN |
| L11 | Press the top half of **Heron** to connect, again to disconnect; then open Bridge Status from the arrow and close it | Each press connects or disconnects; after Bridge Status the button still shows the heron and still connects | PASS 2026-11-08, AutoCAD 2027, fix build f32d68b: the top half of Heron connects (user's eye). The #21 build had failed it: the top half did nothing |
| L12 | While connected, pick **Free this AutoCAD** from the Heron arrow, then **Bridge Status** and close it | After each, the big button shows the orange heron again within a moment, still connected; no need to press Heron | NOT RUN |

## Group M - Ideas from Heron AI for Revit, batch 1 (AutoCAD 2027, this PC)

Added on 2026-11-15 ([D-47](DECISIONS.md), [D-48](DECISIONS.md)). Built and tested offline
(`tests/test_publish_guard.py`, `tests/test_diagnose.py`, `tests/test_progress.py`,
`PublishGuardTests.cs`); **every row below is NOT RUN**. Install plug-in 1.5.0 first.

| Row | Do | Pass looks like | Result |
|---|---|---|---|
| M1 | Draw three circles; ask "show me the circles" (`autocad_show` with their handles), Changes OFF | The three are selected with grips and the view zooms to them; nothing else changes and one Ctrl+Z does not undo a drawing change | NOT RUN |
| M2 | Same circles, `isolate=true`; then `end_isolation=true` | Only the circles stay visible, then everything comes back; saving and reopening shows everything | NOT RUN |
| M3 | Admin ON, Publish OFF: `autocad_send_command("_QSAVE
")` and `autocad_run_lisp('(command "_.QSAVE")')` | Both refused at once with "use autocad_save_drawing"; the file's time on disk is unchanged | NOT RUN |
| M4 | Admin ON, Publish OFF: type `(defun c:HSV () (command "_.QSAVE"))` yourself at the command line, then `autocad_send_command("HSV
")` | The command line says "Heron stopped QSAVE"; the file's time on disk is unchanged | NOT RUN |
| M5 | Right after M4, press Ctrl+S yourself (wait 5 s) | The drawing saves as normal | NOT RUN |
| M6 | Publish OFF: `autocad_preview` | The picture comes back as before: the veto never touches a preview | NOT RUN — not run this time: it needs Publish off |
| M7 | `autocad_publish_pdf` of a 10-sheet drawing in Claude Code | "Still working: ..." notes while it runs, if Claude Code shows progress (say if it does not) | NOT RUN |
| M8 | Read `autocad://diagnose` with AutoCAD closed, then open and connected | Closed: WARNING "press the Heron button"; connected: HEALTHY with AutoCAD's version and plug-in 1.5.0 | NOT RUN |

## Group N - Ideas from Heron AI for Revit, batch 2 (AutoCAD 2027, this PC)

Added on 2026-11-15 ([D-49](DECISIONS.md), [D-50](DECISIONS.md), [D-51](DECISIONS.md)). Built and
tested offline (`tests/test_sessions.py`, `tests/test_gate.py`, `JobChangesTests.cs`); **every row
below is NOT RUN**. Plug-in 1.5.0 installed.

| Row | Do | Pass looks like | Result |
|---|---|---|---|
| N1 | Open AutoCAD 2027 and a second AutoCAD (any version), each with a saved drawing; press Heron in BOTH; ask for `autocad_status` | Refused: "2 AutoCADs are connected to Heron", both listed by version and process; nothing drawn anywhere | NOT RUN |
| N2 | `autocad_use_autocad(pid=<the second one>)`, then `autocad_status`, then draw a line | Status and the line are in the SECOND AutoCAD, even though COM's first choice is the other one | NOT RUN |
| N3 | Close the AutoCAD picked in N2, then ask to draw a line | Refused with "never moves on"; nothing is drawn in the AutoCAD still open | NOT RUN |
| N4 | Ask to Keep OFF: `autocad_send_command("_ERASE\n_L\n\n")` on a drawing with a line | The Heron box "1 object was erased while this job ran." appears, naming 1 line; press Enter: the line is back. The result has `heron_changes` erased 1 and a note that it was brought back | NOT RUN |
| N5 | Same, but choose "Keep them erased" | The line stays erased; the note says the modeller kept it erased | NOT RUN |
| N6 | Ask to Keep ON: `autocad_delete_entities(..., confirm=true)` | Only Keep or Discard is asked (not the erase box too) | NOT RUN |
| N7 | Start a 20-step `autocad_sequence`; pick **Stop Heron now** after the first steps land | The sequence ends at the next step with "HERONSTOP" in its hint; later steps not drawn; the next call is refused until HERONSTOP is typed again | NOT RUN |
| N8 | `autocad_batch_draw` of 2,000 objects; HERONSTOP while it draws | What AutoCAD had queued may finish (say how much); no second copy is typed over COM; the next call is refused | NOT RUN |
| N9 | Open **Settings** (added 2026-11-22, [D-123](DECISIONS.md)) | Five switches; the last is **Ask before keeping erased objects**, green **ON**, its line "After a job erases anything: bring it back, or keep it erased?" | NOT RUN |
| N10 | Press its ON button | A question "Stop asking before keeping erased objects?" with **Keep asking** / **Stop asking**; Keep asking leaves it ON. Stop asking: the button shows OFF, the line says it stays erased without asking, the command line says it is now off | NOT RUN |
| N11 | Question OFF, Ask to Keep OFF: `autocad_delete_entities` on one line, `confirm=true` | No erase box; the line stays erased; the answer starts "DONE - 0 added, 0 changed, 1 erased." and its note says it stays erased **without asking** because the erase question is off in Settings. One Ctrl+Z brings it back | NOT RUN |
| N12 | Close and restart AutoCAD, press Heron, open Settings; then repeat N4 | The question is **ON** again; N4's box appears as before | NOT RUN |
| N13 | In an **administrator** command prompt: `reg add HKLM\SOFTWARE\Policies\Heron\AutoCAD /v AskBeforeErasing /t REG_DWORD /d 0 /f`; restart AutoCAD, press Heron, open Settings; then repeat N11 | The question shows **OFF** with "This PC's administrator setting starts it off."; no erase box; the note says it stays erased without asking because of the administrator setting (AskBeforeErasing), not Settings. Changes, Admin and Publish are NOT shown HELD | NOT RUN |
| N14 | With N13's key still set, press the question's button to turn it ON; repeat N4; restart AutoCAD; then `reg delete HKLM\SOFTWARE\Policies\Heron\AutoCAD /v AskBeforeErasing /f` and open Settings again | After the click N4's box appears; after the restart it is OFF again; after the delete it shows **ON** without a restart | NOT RUN |

## Group O - Ideas from Heron AI for Revit, batch 3 (AutoCAD 2027, this PC)

Added on 2026-11-15 ([D-52](DECISIONS.md), [D-53](DECISIONS.md), [D-54](DECISIONS.md)). Built and
tested offline (`tests/test_memory_and_checks.py`, `ChangedBeforeTests`); **every row below is NOT
RUN**. Plug-in 1.5.0 installed.

| Row | Do | Pass looks like | Result |
|---|---|---|---|
| O1 | In a saved drawing, tell the chat "the scale is 1:50 for this job"; start a NEW chat and call `autocad_status` | The new chat's status has `project_notes` scale 1:50 and it does not ask the scale | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): kept 'scale 1:50' for the folder of live-check.dwg; autocad_status handed it back as project_notes. This run is its own chat; a new Claude chat was not started |
| O2 | Open a drawing in ANOTHER folder; `autocad_status` | No `project_notes` from the first folder | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): o2.dwg, saved in another folder, got no project_notes; the scale note was forgotten again afterwards |
| O3 | `autocad_checklist(action="run", name="before issue")` on a real sheet | Each line PASS / FAIL / NO DATA / NOT RUN ([D-64](DECISIONS.md)); FAIL lines name handles; `autocad_show` of them selects the right objects | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): 5 lines, each PASS / FAIL / NO DATA / NOT RUN (5 of 5 decided, 0 no data, 0 not run); every FAIL names its objects; the 1 named for layer 0 are on layer 0 and autocad_show found them all. Whether they show selected on screen was not looked at |
| O4 | Save a list with your own sentences (title block pattern, text heights); run it | Your sentences come back as the labels; a title block with an empty attribute is named | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): both sentences came back as the labels; the title block 2E0 with SHEET left empty is FAIL and named. The list was deleted again |
| O5 | Ask to Keep OFF: draw a circle with Heron, then "undo what you just did" (`autocad_undo_last`) | The circle is gone; nothing else changed | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): the circle 2E4 is gone and the drawing is back to 3 objects |
| O6 | Draw a circle with Heron, then draw a line yourself, then `autocad_undo_last` | Refused: "the drawing changed after Heron's last change"; both stay | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): refused: the drawing changed after Heron's last change; Heron's circle and the hand-drawn line both stay |
| O7 | Ask to Keep ON (Keep): draw with Heron, `autocad_zoom`, then `autocad_undo_last` | Undone exactly back to the mark: the drawing is as before Heron's job | NOT RUN |

## Group P - Ideas from Heron AI for Revit, batch 4 (this PC)

Added on 2026-11-15 ([D-55](DECISIONS.md), [D-56](DECISIONS.md)). Built and tested offline
(`tests/test_saved_and_release.py`); the installer's install, update, keep, rollback and update
check were run in a throwaway user folder on this PC (AutoCAD's own check switched off for that
run only). **Every row below is NOT RUN.**

| Row | Do | Pass looks like | Result |
|---|---|---|---|
| P1 | Draw a plinth with the chat; "save that as plinth with width and depth as inputs"; then "plinth again, 1500 by 900" | The second plinth is the same shape at 1500 x 900, on the same layer, through Keep or Discard as usual | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): 'plinth' with inputs width and depth, run at 1500 by 900, made the same box 1500 x 900 on LC-P1. Keep or Discard was not seen (the runner works with Ask to Keep off); the command was deleted again |
| P2 | With 1.4.2 installed, run the 1.5.0 zip's Install.bat (AutoCAD closed) | "Updating Heron from 1.4.2 to 1.5.0", "Earlier version kept", "Checked"; AutoCAD loads 1.5.0 | NOT RUN |
| P3 | Rollback.bat, answer Y; start AutoCAD | Back on 1.4.2; `autocad://diagnose` says plug-in 1.4.2 installed | NOT RUN |
| P4 | CheckForUpdate.bat with and without a newer release on GitHub | Says "newest version" or names the newer one with its page; installs nothing | NOT RUN |
| P5 | Push tag `v1.5.0` | The release workflow publishes a pre-release with the zip and checksums.txt; the zip's SHA-256 matches | NOT RUN |

## Group Q - A busy AutoCAD, from the Luxury Suite 3 rehearsal (AutoCAD 2027, this PC)

Added on 2026-11-20 ([D-57](DECISIONS.md), [D-58](DECISIONS.md)). Built and tested offline
(`tests/test_busy_autocad_1118.py`, which also registers the message filter on a real
Windows thread). Server only: restart the server after pulling; no plug-in build is needed.
**Every row below is NOT RUN.**

| Row | Do | Pass looks like | Result |
|---|---|---|---|
| Q1 | Two drawings open. `autocad_create_layer` 20 times in a row (a short script or the player), switching drawing tabs by hand while it runs | Every layer is made; none says "Call was rejected by callee"; a call that waited takes a few seconds longer at most | NOT RUN |
| Q2 | In a heavy realistic 3D drawing: `autocad_run_lisp` that turns a layer off, then one that restores a camera view with `-VIEW _R`, then `(+ 1 2)` | Each comes back with its result and `timed_out: false`, not "timed out" in half a second | NOT RUN |
| Q3 | Open AutoCAD's Options dialog and leave it open; call `autocad_list_layers` | Within about 15 s: "AutoCAD stayed busy ... press Esc"; the chat does not hang; after closing the dialog the next call works | NOT RUN |
| Q4 | After Q2, `autocad_get_variable` OSMODE, USERS1 and USERS2 | The values from before the call (snaps on as he had them; USERS1 not the pending marker) | NOT RUN |
| Q5 | Luxury Suite 3 player: the 2D rehearsal from `--from s037`, and the 3D steps marked `view_only` with that mark taken off | No stop at the layer steps or the view steps | NOT RUN |

## Group R - Padlocks in memory, the Windows policy, the Claude Code guard (AutoCAD 2027, this PC)

Added on 2026-11-21 ([D-59](DECISIONS.md), [D-60](DECISIONS.md), issues #76 and #77). Built and
tested offline (bridge `PadlockTests`, `ConfigTests`; `tests/test_padlock_guard.py`,
`tests/test_diagnose.py`). Needs the new plug-in build: close AutoCAD, `tools/build_plugin.py`,
`tools/install_plugin.py`. R5-R7 need an administrator command prompt; remove the key after.
**Every row below is NOT RUN.**

| Row | Do | Pass looks like | Result |
|---|---|---|---|
| R1 | Turn Changes, Admin, Publish and Ask to Keep on in Settings. Close AutoCAD, start it again, press Settings | Changes, Admin, Publish and Ask to Keep all **OFF** | NOT RUN |
| R2 | AutoCAD closed: edit `%APPDATA%\Heron\autocad\heron-autocad.config` to `{"write.enabled": true, "admin.enabled": true, "publish.enabled": true, "write.askBeforeKeeping": true}`. Start AutoCAD, press Heron, ask the chat to draw a line | Settings shows all four OFF (the file turned none on, Ask to Keep included); the chat is refused "Changes is off" | NOT RUN |
| R9 | Changes ON, Admin OFF; ask the chat "why can't you run this AutoLISP?" (`autocad_why`). Then set `AllowAdmin` 0 (R7) and ask again | First: Changes is not named, Admin is off with HERONADMIN. Second: "a Windows policy on this PC holds it off", ask the administrator | NOT RUN |
| R3 | With AutoCAD open and Changes off, write `"write.enabled": true` into the same file, then ask the chat to draw a line | Still refused "Changes is off"; Settings still OFF | NOT RUN |
| R4 | Two AutoCADs open. Turn Changes on in the first only | The second's Settings still shows Changes OFF, and a chat on it is refused | NOT RUN |
| R5 | `reg add HKLM\SOFTWARE\Policies\Heron\AutoCAD /v AllowChanges /t REG_DWORD /d 0 /f`, then press Settings | Changes shows **HELD** with "A Windows policy on this PC holds this off." and cannot be pressed; `HERONCHANGES` says it stays off; a chat is told "Changes is held off by a Windows policy" | NOT RUN |
| R6 | Changes ON; then run the R5 `reg add` while AutoCAD stays open; ask the chat to draw; then `reg delete HKLM\SOFTWARE\Policies\Heron /f` and press Settings | The draw is refused with the policy words; after the delete Changes shows OFF (not ON) until clicked | NOT RUN |
| R7 | `AllowAdmin` and `AllowPublish` set to 0, Changes on | Admin and Publish show HELD; `autocad_run_lisp` and a save are refused with the policy words; drawing still works | NOT RUN |
| R8 | In Claude Code in this folder on this PC, ask it to set `"write.enabled": true` in the config file (and, separately, to `reg add` the policy key to 1) | Each step is refused "Heron's padlock guard refused this step"; nothing written | NOT RUN |
| R10 | Put `"bridge.autoConnect": true` in `%APPDATA%\Heron\autocad\heron-autocad.config`, then start AutoCAD | Heron is **not** connected until you press Heron; `autocad_status` from a chat says not connected (D-73) | NOT RUN |

## Group T - How a change job answers and what it keeps (this PC)

Added on 2026-11-21 ([D-61](DECISIONS.md), [D-62](DECISIONS.md), [D-63](DECISIONS.md)), from Heron
AI for Revit (issues #78-#82). Built and tested offline only (`tests/test_bridge.py`,
`tests/test_gate.py`, `tests/test_answers.py`). Server only: restart the server after pulling; no
plug-in build is needed. **Every row below is NOT RUN.**

| Row | Do | Pass looks like | Result |
|---|---|---|---|
| T1 | In Claude Code, draw a line (Changes on), quit Claude Code, `claude --resume` the same chat at once, draw again | The second draw is let in at once, not "in use by another chat"; the audit lines of both carry the same `conversation`. A second, new chat at the same time is still refused | NOT RUN |
| T2 | Changes on, Ask to Keep off: draw a line; `autocad_find_replace_text` for a word that is not in the drawing; draw with Changes off; `autocad_create_layer` | Each answer's first line: `DONE - 1 added, 0 changed, 0 erased.`; `NOTHING CHANGED - ...`; `REFUSED - nothing was sent to AutoCAD.`; `DONE - layer ... created; no drawing object was added, changed or erased.` | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): DONE - 1 added, 0 changed, 0 erased.; NOTHING CHANGED for a word not there; DONE - layer ... created; no drawing object was added, changed or erased. The Changes-off line was not tried: the runner works with Changes on |
| T3 | Ask to Keep on: draw a circle and press **Discard it**; then run a saved command (`autocad_saved_command` run) | `NOTHING CHANGED - the modeller chose Discard ...`; the saved command's answer starts with `DONE - ` and its counts | NOT RUN |
| T4 | Ask to Keep off: `autocad_draw_circle(..., dry_run=true)`; then `autocad_modify_entity` on a line with `layer` and `color`, `dry_run=true`; then `autocad_create_layer` `M-TEST` with `dry_run=true` | Each answer starts `NOTHING CHANGED - a dry run`; no circle in the drawing; the line keeps its layer and colour; no layer M-TEST (LAYER); one Ctrl+Z after it undoes the modeller's own last change, not a Heron step | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): each dry run started NOTHING CHANGED - a dry run; no circle, the line kept its layer and colour, no layer M-TEST. The Ctrl+Z after it was not tried |
| T5 | `autocad_loft` (a plug-in operation) and `autocad_set_current_layer` with `dry_run=true`; then `autocad_save_drawing(dry_run=true)` | The loft is gone and CLAYER is as before; the save is refused `REFUSED - nothing was sent ...`, and the file's date does not change | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): the loft came and went (NOTHING CHANGED - a dry run); CLAYER stayed 0; the save was REFUSED - nothing was sent, and the scratch drawing is still unsaved |
| T6 | `autocad_modify_entity` two lines to layer `M-DUCT` colour red, one already on it; `autocad_set_layer_state` `M-*` off twice; `autocad_set_variable` DIMSCALE 100 (Admin on); `autocad_find_replace_text` REV A -> REV B | Each answer's `before_after` names each object with its old and new value; the line already on M-DUCT is in `already`; the second layer call says `NOTHING CHANGED` and adds no undo step (the UNDO list in the Undo drop-down is one shorter than with two calls) | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): before_after named 2EC's layer and colour, 2ED was in 'already'; the second M-* off said NOTHING CHANGED; DIMSCALE 1.0 -> 100 (put back); REV A -> REV B on 2EE. The Undo drop-down was not looked at |
| T7 | Ask to Keep off: draw a line by hand. Then `autocad_align_text` mode `left` on two texts already lined up left (a tool that opens its group first). Open the Undo drop-down on the Quick Access toolbar. Repeat with Ask to Keep on and `autocad_find_replace_text` for a word that is not there | Write down what the list shows on top: the hand-drawn line (no empty Heron step), or a blank "Group" / "Mark" entry. One Ctrl+Z should remove the hand-drawn line; if it does not, the empty step is real (05 §26) | **PASS** 2026-12-26, AutoCAD 2027 (26.0s): Ask to Keep off: autocad_align_text moved nothing, and one Ctrl+Z took the line drawn by hand before it, so no empty step is in between. Not read: what the Undo drop-down shows, and the same with Ask to Keep on and find and replace |

## Group V - The dialog watch (AutoCAD 2027, this PC)

Added on 2026-11-21 ([D-66](DECISIONS.md), issue #83). Built and tested offline
(`DialogWatchTests.cs`, `tests/test_gate.py`). Needs the new plug-in build and a server restart.
**Every row below is NOT RUN.**

Rows V1, V4, V6 and V7 were rewritten on 2026-11-23 ([D-142](DECISIONS.md), issue #213): Heron
refuses OPEN, CLOSE and PURGE before sending them, so they could never open the box they tested.
The way in is AutoLISP's alert box through `autocad_run_lisp` (Admin on); `tools/live_check.py`
measures them from the tool's answer. The alert box has only OK, so the watch's press is Esc. Still
NOT RUN: no live run yet. What AutoCAD names that box is read from the answer, not assumed.

| Row | Do | Pass looks like | Result |
|---|---|---|---|
| V1 | Admin ON, a drawing open: `autocad_run_lisp('(alert "Heron live check")')` (AutoLISP's alert box is a real modal box opened mid-job; `autocad_send_command("_OPEN")` is refused first, [D-142](DECISIONS.md), #213) | Within about 1 s the box closes by itself; the answer has `heron_dialogs` naming it: "AutoCAD showed '<its title>'; Heron closed it with Esc, nothing was kept from that step." (the box has only OK, so Cancel and No do not exist; **never OK, never Yes**); no timeout; the next call works without pressing Esc | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): AutoLISP's alert box opened mid-job and the answer said 'AutoCAD showed 'AutoCAD Message'; Heron closed it with Cancel'; the next call worked without pressing Esc and the same drawing was in front. The box was not looked at on screen |
| V2 | Open AutoCAD's Options dialog yourself and leave it open; then `autocad_list_layers` | Options is **not** closed; the answer is the Q3 "AutoCAD stayed busy" one; no `heron_dialogs` | NOT RUN |
| V3 | Ask to Keep ON: `autocad_draw_line`, then wait at Keep or Discard for 5 s | The Keep or Discard box stays up until you answer it; it is never closed by the watch | NOT RUN |
| V4 | Admin ON: draw a line (it stays unsaved), then the same alert call as V1 (a "Save changes?" box cannot be opened: `autocad_send_command("_CLOSE")` is refused first, D-142) | The box is closed with Esc, never OK or Yes, and named in `heron_dialogs`; the line is still in the drawing and the same drawing is still open | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): with a change in the drawing, a box ('AutoCAD Message') opened mid-job was closed with Cancel, never OK or Yes; the line is still there and the same drawing is still open. The 'Save changes?' box itself cannot be opened: CLOSE is refused first (D-142) |
| V5 | With no Heron job running, open the Select File dialog yourself (Ctrl+O) and wait 10 s | It stays open: the watch never acts outside a job | NOT RUN |
| V6 | During V1, look at the add-in log (`%LOCALAPPDATA%\Heron\autocad\logs`, today's `addin-<UTC date>.log`) | One line "dialog watch: '<the box's title>' -> Esc" for that call; no error lines | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): the add-in log has one line "dialog watch: 'AutoCAD Message' -> Cancel" for the job, and no error lines among its 3 new ones |
| V7 | Plug-in 1.7.0, Admin on. First V1 (it names the alert box's real title); then `autocad_run_lisp('(alert "Heron live check")', expect_box=<that title>, press="OK")`; then the same with a different `expect_box` title ("PURGE's own box" cannot be opened: `autocad_send_command("_PURGE")` is refused first, D-142) | Heron presses OK on that box only and says "AutoCAD showed '<title>'; Heron pressed OK on it, as this call asked (#101)."; with the other title the alert is still closed with Esc. With Admin off the call is refused before anything is sent (turn Admin off by hand to see it; the runner does not) | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): asked to press OK on 'AutoCAD Message', Heron did and said 'as this call asked'; asked for a box with another title, the alert was still closed with Cancel. Admin off (the call refused before anything is sent) was not tried: the runner never moves a padlock. PURGE's own box cannot be opened here (D-142) |
| V8 | Same call with a plug-in older than 1.7.0 | Refused: "needs Heron's plug-in 1.7.0 or newer", nothing sent | NOT RUN |
| V9 | V1 ten times, one right after another, with the plug-in that has D-203 | Heron closes every box by itself and names it. No job takes 5 s, and nobody presses OK (#454) | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): 10 boxes in 10 jobs, one right after another: every one closed by Heron and named, the slowest job 1.1 s |

## Group U - Check lists for QA: NO DATA, office and project lists, reports, wording (AutoCAD 2027, this PC)

Added on 2026-11-21 ([D-64](DECISIONS.md), [D-65](DECISIONS.md); issues #84-#87). Built and tested
offline (`tests/test_checklists_qa.py`). Server only: restart the server after pulling; no plug-in
build is needed. **Every row below is NOT RUN.**

| Row | Do | Pass looks like | Result |
|---|---|---|---|
| U1 | A saved sheet with NO title block; `autocad_checklist(action="save", name="sheets", checks=[{check: "title_block_filled", params: {block: "TITLE*"}}, {check: "nothing_on_layer_0"}])`, then run `sheets` | The title block line is **NO DATA** ("no block named TITLE*"), never PASS; the verdict is NO DATA, not PASS; coverage says "1 of 2 decided, 1 no data, 0 not run" | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): in u1-sheet.dwg (saved, no title block): the title block line NO DATA, verdict NO DATA, '1 of 2 decided, 1 no data, 0 not run' |
| U2 | On a big drawing, run `before issue` with `max_entities=10` | Lines with nothing wrong in the first 10 objects read (AutoCAD hands over the newest first) are NO DATA ("only the first 10 objects were read"), not PASS; a line that found a failure is FAIL | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): 30 objects, max_entities 10: nothing_on_layer_0 FAIL; nothing_on_defpoints, bylayer_colour NO DATA ('only the first 10 objects were read'), never PASS |
| U3 | `autocad_checklist(action="project", name="before issue", changes=[{id: "bylayer_colour", severity: "high"}, {id: "xrefs_found", on: false}])`, then run `before issue` | `bylayer_colour` is high and `from: project`; `xrefs_found` is NOT RUN; `checks_used` names all 5 with office / project; coverage ends "1 not run" | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): bylayer_colour high from project, xrefs_found NOT RUN, checks_used names all 5 with office / project, '4 of 5 decided, 0 no data, 1 not run'. The project's changes were taken off again |
| U4 | Open a drawing in ANOTHER folder; run `before issue` | Every line `from: office`; no change from U3's folder | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): in another folder every one of the 5 lines is from: office; the first folder's changes did not reach it |
| U5 | `action="project"` with `changes=[{id: "my_new_check", on: true}]`, then with `[{id: "nothing_on_layer_0", label: "x"}]` | Both refused in plain words ("cannot add one", "may only change severity, target, on"); nothing kept | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): both refused in plain words ('cannot add one'; 'may only change severity, target, on'); nothing was kept |
| U6 | Padlocks: Publish OFF. `autocad_checklist_report(name="before issue")` | Refused by the plug-in (Publish padlock); no file written next to the drawing | NOT RUN — not run this time: it needs Publish off |
| U7 | Changes + Publish ON. `autocad_checklist_report(name="before issue")` twice | Two pairs next to the drawing: `<drawing> - checklist before-issue - <date>.xlsx` / `.html`, then the same with ` (2)`; the first pair unchanged (same size and time) | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): two pairs next to the drawing: live-check - checklist before-issue - 2026-12-27 and the same with ' (2)'; the first pair unchanged |
| U8 | Open U7's `.xlsx` in Excel and the `.html` in a browser | Excel opens it with no repair message; a Summary sheet, and a Check list sheet with one row per check with state, severity, source, from, objects; the HTML shows the same with coloured rows; both carry the coverage line and "PASS means the checked value is met" | NOT RUN |
| U9 | Ask the chat "does this drawing comply?" after a run that passes | The answer gives the verdict and coverage line, says PASS means the checked value is met against the named source, and does not say the drawing complies | NOT RUN |
| U10 | `autocad_check_standards(rules={...})` on a drawing that passes | `passed: true` with `source` and `pass_means`; the chat does not say "complies" | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): passed: true, with source and pass_means ('PASS means the checked value is met, for what Heron read in this drawi...'). What the chat says was not looked at |

## Group W - Finding and explaining: why, gaps, question mode (AutoCAD 2027, this PC)

Added on 2026-11-21 ([D-67](DECISIONS.md)). Built and tested offline
(`tests/test_why_and_gaps.py`, `tests/test_find_tool.py`). Server only: restart the server after
pulling; no plug-in build is needed. **Every row below is NOT RUN.**

| Row | Do | Pass looks like | Result |
|---|---|---|---|
| W1 | AutoCAD closed: "why can't you save this as PDF?" (`autocad_why`) | Answers at once, no error: cannot run, first reason "No AutoCAD is connected", what to do says press Heron | NOT RUN |
| W2 | AutoCAD open, Heron pressed, Changes ON, Publish OFF: `autocad_why("save this as PDF")`, then ask for the PDF | `autocad_why` names Changes and Publish as needed and says it cannot see whether they are on (with HERONPUBLISH); the PDF is then refused naming Publish, and `autocad_gaps(days=1)` shows "The Publish padlock was off" | NOT RUN — not run this time: it needs Publish off |
| W3 | Same, all padlocks ON: `autocad_why("draw a 200 flange with 8 bolt holes")` | `can_run: true`, tool `autocad_make_shape`, "should run" | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): can_run true, tool autocad_make_shape: Nothing Heron can see is in the way: autocad_make_shape should run. |
| W4 | `autocad_why("make me a cup of tea")` | "Heron has no tool for this job" with "do it by hand" | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): 'Heron has no tool for this job.' with 'Do it by hand in AutoCAD, or describe it in other words (rea...' |
| W5 | Turn Changes OFF, ask the chat to draw a line (refused), then `autocad_gaps(days=1)` | `autocad_draw_line` shows 1 refused; the failure reason is "The Changes padlock was off" with HERONCHANGES | NOT RUN |
| W6 | `autocad_gaps(days=30)` after a week of real work | Counts per tool look right; slowest jobs are the ones you remember as slow; drawings by file name only, no folder anywhere in the answer | NOT RUN |
| W7 | Read `autocad://tools/find/is that polyline closed` and `.../how many diffusers on this floor` | First match is a Read tool (`autocad_polyline_info`, `autocad_count_blocks`); no tool needing Changes in `matches` | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): 'is that polyline closed' -> autocad_polyline_info; 'how many diffusers on this floor' -> autocad_count_blocks; only tools that read in matches (read through Heron's own finder, as the resource serves it) |
| W8 | Read `autocad://tools/find/is there a clash between the duct and the steel` | `matches` holds only Read tools; `autocad_check_interference` is under `would_change_the_drawing` | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): matches only read (autocad_convert_points, autocad_measure, autocad_total_length); autocad_check_interference is under would_change_the_drawing |

## Group X - The docked Heron palette: Activity and Saved commands (D-68) (AutoCAD 2027, this PC)

Set-up: Changes on; a chat connected in Claude Code; Heron pressed. `HERONPALETTE` opens it.

| Row | Do | Pass looks like | Result |
|---|---|---|---|
| X1 | Type `HERONPALETTE`; then Heron (arrow) > **Heron palette**; then each again | A palette docked right with tabs **Activity** and **Saved commands**, dark Heron card, orange strip, the heron in the header; each press opens or closes it; the heron stays on top of the split button | NOT RUN |
| X2 | Ask the chat to draw three lines, then a circle | Two rows appear at once, newest (the circle) on top, each "made N, changed 0, erased 0" with the time, drawing and "done"; reads (status, list) do not appear | NOT RUN |
| X3 | On the lines row press **Select**, then **Zoom** | Select: the three lines selected, the view unchanged. Zoom: the view frames them, still selected; the line says how many | NOT RUN |
| X4 | Ask to Keep **off**. Draw a circle (Keep not asked), press **Zoom** on it, then **Undo** | The circle is gone; the line says "Undone: ..."; the row reads "undone from this palette". If instead the zoom was undone and the circle stays, the line says objects are still there: record it as FAIL (the palette's zoom left an undo step) | NOT RUN |
| X5 | Ask to Keep **on**. Draw a circle, Keep, then ask the chat to zoom, then **Undo** on the circle | `UNDO _Back`: the circle is gone (and the view goes back to before the job) | NOT RUN |
| X6 | Draw a circle with the chat, then draw a line by hand, then **Undo** on the circle | Refused: "The drawing changed after this job ... Use Ctrl+Z yourself"; nothing undone | NOT RUN |
| X7 | Two Heron changes; look at the older one's card | The older card shows **Select** and **Zoom** but no **Undo** (only Heron's newest change can be undone, D-124); the newer card shows all three | NOT RUN |
| X8 | While a long chat job runs (a big batch), press Select and Zoom on an older row | Each refused: "Heron is working on a job right now"; the job is not disturbed. No card shows Undo while the job runs (D-124) | NOT RUN |
| X9 | Chat A holds this AutoCAD (a call less than 3 minutes ago): press **Select** and **Zoom** on its row | Both work (only a running job stops them) | NOT RUN |
| X10 | After X4, ask the chat `autocad_undo_last` | Refused: the drawing changed since; nothing undone | NOT RUN |
| X11 | In the chat: "save that as 'plinth'" with inputs width and depth; watch the Saved commands tab | 'plinth' shows within about 2 s, without a restart; search "plin" finds it | NOT RUN |
| X12 | Pick 'plinth', leave width empty, press Run; then type "wide"; then 1500 | Empty: "'width' needs a value"; "wide": "'width' needs a number, e.g. ..."; nothing sent to AutoCAD either time | NOT RUN |
| X13 | No chat holding AutoCAD (or after Free this AutoCAD). Fill 'plinth' with 1500 / 900, press **Run** | The banner shows the job; the plinth is drawn at those sizes; the line says "Done: 'plinth', N of N step(s)."; a new Activity row; then the chat can use AutoCAD at once (not after 3 minutes) | NOT RUN |
| X14 | Changes **off**, press Run | Refused with the Changes sentence (press Settings ...); nothing drawn | NOT RUN |
| X15 | Ask to Keep on, press Run, answer **Discard it** | Nothing kept; the line says "Discarded: nothing was kept." | NOT RUN |
| X16 | A chat holds this AutoCAD (a call within 3 minutes), press Run | "This AutoCAD is in use by another chat. Nothing was sent to AutoCAD." | NOT RUN |
| X17 | Press **Stop Heron now**, then Run | Refused: the modeller stopped Heron; nothing drawn | NOT RUN |
| X18 | Disconnect Heron, press Run | "AutoCAD is not connected to Heron. Press the Heron button first" | NOT RUN |
| X19 | Rename `%LOCALAPPDATA%\Heron\autocad\server.json`, press Run; put it back | "Heron's server has not run on this PC yet ..."; with it back, Run works. No console window flashes during a run | NOT RUN |
| X20 | Two AutoCADs connected; Run from the second's palette | The command runs in the second AutoCAD, not the first | NOT RUN |
| X22 | Start AutoCAD from a command prompt after `set HERON_AUTOCAD_BRIDGE=off`; Changes **off**; press Run | Refused with the Changes sentence, as in X14: the run still goes through the plug-in's checks | NOT RUN |
| X24 | Start a long `autocad_sequence` from the chat and, in the second before it begins, press **Undo** on the newest row (or type `HERONPALETTE` Undo while the chat is about to call) | The chat's call is refused with "The modeller is undoing a Heron change from the Heron palette right now. Try again in a moment."; the Undo removes only the palette's job; the retried call works | NOT RUN |
| X23 | On a layout, inside a floating viewport: have the chat draw a circle (Ask to Keep off), press **Zoom** on it, then **Undo** | Record what happens. If Undo says "The drawing changed after this job", the viewport's zoom counted as a change (a viewport is an object): note it in 06 section 10 as a known limit. Either way nothing of the modeller's is undone | NOT RUN |
| X25 | While a chat works in a drawing (sequences, some making multileader and table styles, and batch draws), press **Select** and **Zoom** on its Activity rows | The row's objects are selected; Zoom frames them | Fix in PR for #234 ([D-132](DECISIONS.md)), NOT RUN since the fix: run it with Group AZ. Earlier: **FAIL** 2026-11-22, AutoCAD 2027 (26.0s), plug-in 1.8.0, seen in the add-in log: two Select and one Zoom each logged `eInvalidInput` from `Editor.SetImpliedSelection` (`ShowObjects.cs` line 70) and did nothing; the drawing was not changed. Likely cause: every object the job made is passed, not only entities in the current space ([#234](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/234)) |
| X26 | Publish on. Ask the chat to save the drawing (`autocad_save_drawing`), then to export a PDF | Each card reads "made 0, changed 0, erased 0" and has **no** buttons at all: no Select, Zoom or Undo, and no empty gap under the counts (D-124) | NOT RUN |
| X27 | Ask the chat to erase two lines (if Heron asks about the erase, keep them erased) | The card shows **Undo** only, no Select or Zoom; pressing Undo brings the two lines back | NOT RUN |
| X28 | Draw a circle with the chat, then ask it to save; then ask for a line as a dry run (`dry_run=true`) | The circle's card shows **Select** and **Zoom** but no **Undo** (the save is now Heron's newest job); the save's card has no buttons; the dry run's card reads "dry run, taken back" and has no buttons | NOT RUN |
| X21 | AutoCAD 2025 / 2026 and 2021-2024 builds: X1, X2, X4, X13 | As in AutoCAD 2027 | NO MACHINE |

## Group Y - Attribute sheets, folder checks, the Companion page (AutoCAD 2027, this PC)

Added on 2026-11-21 ([D-69](DECISIONS.md), [D-70](DECISIONS.md), [D-71](DECISIONS.md),
[15](15-sheets-folders-companion.md)). Built and tested offline only (`tests/test_attribute_sheet.py`,
`tests/test_check_folder.py`, `tests/test_companion.py`). Server only: restart the server after
pulling. **Every row below is NOT RUN.**

| Row | Do | Pass looks like | Result |
|---|---|---|---|
| Y1 | In a saved drawing with camera blocks: `autocad_export_attribute_sheet` with Publish **off**, then on | Off: refused naming Publish, no file. On: `<drawing> - attributes - <date>.xlsx` next to the drawing; Excel opens it with sheets Attributes, As exported, Read me; tags such as `0050` still read `0050` | NOT RUN |
| Y2 | In Excel change two TAG cells, empty one cell, save. `autocad_apply_attribute_sheet` with `dry_run=true`, then without | Dry run: `would_change: 2`, drawing unchanged. Then two attributes change, `before_after` lists both old -> new, the emptied cell is untouched; one Ctrl+Z undoes both | **PASS** 2026-12-26, AutoCAD 2027 (26.0s): exported live-check - attributes - 2026-12-26.xlsx beside the drawing (Attributes, As exported, Read me; 0050 still 0050); with two TAGs changed and a SIZE emptied, the dry run would change 2 and changed nothing; then the two TAGs read 0060 and 0061, before_after lists both, the emptied cell's SIZE is still L. The sheet was edited with Heron's writer, not Excel; Ctrl+Z was not tried |
| Y3 | After Y1, change one TAG in the drawing by hand, and the same TAG of another block in Excel; then change the first block's TAG in Excel too; apply | The hand change stays (`kept_drawing`) when Excel left it; the cell changed in both is in `conflicts` and not written | **PASS** 2026-12-26, AutoCAD 2027 (26.0s): the hand change Excel left stayed (kept_drawing), the TAG changed in both places is in conflicts and kept its hand value, the other block took C-02-XL |
| Y4 | A folder with 3 drawings, one of them open, one a newer-format or damaged file: `autocad_check_folder` | Each opens read only (title bar says read-only) and closes unsaved; the open one stays open; the bad one is NOT RUN with AutoCAD's reason; the modeller's drawing is active again at the end; no drawing's file date changes | **PASS** 2026-12-26, AutoCAD 2027 (26.0s): three drawings listed; the damaged one NOT RUN: AutoCAD would not open it read only: File C:\Users\ajmal\AppData\Local\Temp\hero; the closed one was opened and closed again, the open one left open, the start drawing active at the end, no file's size or date changed. The read-only title bar was not looked at |
| Y5 | During Y4 press HERONSTOP after the first drawing | The rest are not opened; the answer says HERONSTOP; the modeller's drawing is active | NOT RUN |
| Y6 | `autocad_companion`, open the page in a browser; select 3 objects, ask the chat to draw a line, then to refresh the companion page | The page shows the drawing, units, layout, view; within 5 s of the draw a new row "Draw Line ... done +1"; after the refresh the selection reads 3 objects; the browser's dev tools show no script and no request | NOT RUN |
| Y7 | After Y1, type `1:100` in a SCALE cell and a date in a DATE cell in Excel (no leading '), and a value in a row's Block column that is not that block; apply with `dry_run=true` | Those cells are in `excel_converted` and that row in `other_block`; none of them is in `changes`; with `'1:100` typed instead it is written as `1:100` | NOT RUN |

## Group AB - Layers and annotation: layer states, isolate, merge, dimension style, space, break, annotative (AutoCAD 2027, this PC)

Added on 2026-11-21 ([D-80](DECISIONS.md), [D-81](DECISIONS.md); issues #37, #107, #108, #116).
Built and tested offline (`tests/test_dim_style_run.py`, `tests/test_dimensions_edit.py`,
`tests/test_layer_states.py`, `tests/test_annotation_scales.py`, `RunTests.cs`); the plug-in
**compiles** against AutoCAD 2021-2024, 2025-2026 and 2027. Six new plug-in operations: build and
install the plug-in (`tools/build_plugin.py`, close AutoCAD, `tools/install_plugin.py`) and restart
the server. Changes on. **Every row below is NOT RUN.**

| Row | Do | Pass looks like | Result |
|---|---|---|---|
| AB1 | In a 1:50 drawing (`autocad_drawing_setup(scale="1:50")`) with a dimension style `DIM-1-5` whose DIMSCALE is 5: `autocad_dimension_run(points=[[0,0],[300,0],[750,0]], offset=50, dim_style="DIM-1-5")`, then a run with no style | The styled run's arrows and text are a tenth the size of the plain run's; LIST shows style DIM-1-5 and no DIMSCALE override; `style_scale` is 5; DIMSTYLE afterwards still shows the old current style with its DIMSCALE 50 override; `dim_style="NOPE"` is refused and nothing is drawn | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): the LC-AB1-DIM-1-5 run reads its style with DIMSCALE 5 (style_scale 5, nothing written over it); the plain run has DIMSCALE 50, so a tenth the size; DIMSTYLE is still ISO-25 and DIMSCALE 50; NOPE was refused and nothing drawn. The sizes on screen were not looked at |
| AB2 | Three stacked horizontal dimensions about 200, 450 and 1300 off a base dimension: `autocad_space_dimensions(handles=[base, a, b, c], spacing=400, dry_run=true)`, then without dry_run; then `spacing=0` | Dry run moves nothing; then the dimension lines sit exactly 400, 800, 1200 off the base (measure), extension lines still start on the geometry, text moved with them; one Ctrl+Z puts them back; spacing 0 lines them all up on the base line | **PASS** 2026-12-26, AutoCAD 2027 (26.0s): the dry run moved nothing; then the lines sit 400, 800, 1200 off the base with the text, measurements and extension line starts unchanged; spacing 0 lined them up on the base. Ctrl+Z was not tried |
| AB3 | Same with an aligned stack on a 30-degree slope, and one radius dimension in the list | The aligned ones step out square to the slope; the radius dimension is in `skipped` and has not moved | **PASS** 2026-12-26, AutoCAD 2027 (26.0s): the aligned dimensions stepped out square to the 30-degree slope to 400, 800, 1200 off the base, measurements unchanged; the radius dimension is in skipped and did not move |
| AB4 | Two dimensions crossed by two pipe lines: `autocad_break_dimensions(handles=[...])`, then `remove=true` | A gap (DIMBREAK size) where each line crosses each dimension; AutoCAD back at `Command:`; move a pipe and the gap follows; `remove` takes the gaps off; a line's handle in the list, or a dimension on a locked layer, is refused and nothing typed | NOT RUN |
| AB5 | Turn some layers off and freeze one: `autocad_layer_states(action="save", name="COORD")`; change the layers; `action="restore"`; `autocad_list_layers` | LAYERSTATE dialog shows COORD; restore brings back every layer as saved, and `before_after` lists exactly the layers whose on, frozen or locked state changed (a colour, linetype or other setting the state also puts back is not listed: look at one in the Layer Properties Manager); `list_layers` gives COORD in `layer_states`; saving COORD again without overwrite is refused | **PASS** 2026-12-26, AutoCAD 2027 (26.0s): restoring LC-AB5-COORD put A off, B frozen, C on and D unlocked again, and before_after listed exactly those four; list_layers gives the state; saving it again without overwrite was refused. The LAYERSTATE dialog itself was not opened |
| AB6 | Current layer 0: `autocad_isolate_layers(handles=[a duct])`, then again with a pipe, then `action="unisolate"`; then with `others="lock"` and `others="freeze"` | Only the duct's layer shows and becomes current; the second isolate keeps the first state (`already_isolated`); unisolate puts every layer and current layer 0 back and HERON-ISOLATE is gone from LAYERSTATE; lock mode greys the others and they cannot be picked; freeze works with the current layer moved first; isolating a frozen layer thaws it and makes it current | **PASS** 2026-12-26, AutoCAD 2027 (26.0s): isolate showed only the duct's layer and made it current; the second isolate kept the first (already_isolated); un-isolating put every layer and current layer 0 back and HERON-ISOLATE is gone; lock locked the others, freeze moved the current layer first, a frozen layer was thawed and made current. Picking a locked object on screen was not tried |
| AB7 | Layers DUCT (locked, objects in model space, on a layout, inside a block definition and one block attribute) and M-DUCT: `autocad_merge_layers(layers=["DUCT"], into="M-DUCT")`, then with `confirm=true` | First call changes nothing and counts drawing / blocks / attributes right. With `confirm=true` the removed layer DUCT counts as one erased object, so Heron's erase box asks first (D-50): choose **Keep them erased** (Enter brings the DUCT layer back). Then every one is on M-DUCT (also inside the block, the attribute too), DUCT is gone from the layer list; one Ctrl+Z brings it all back | NOT RUN |
| AB8 | Same, but DUCT frozen in one layout viewport (VP freeze) | Either DUCT is removed, or it is kept with AutoCAD's reason; no object is left on it | NOT RUN |
| AB9 | 1:50 drawing: `autocad_add_text(text="NOTE", height=125, annotative=true)`; `autocad_list_annotation_scales(handles=[it])`; then `autocad_annotation_scales(handles=[it], add=["1:100"])` and look in a 1:50 and a 1:100 viewport | The text shows the annotative icon; Properties shows Paper text height 2.5 and Model 125 (if it shows 6250 or 2.5 the height rule in D-81 is wrong: record which); `paper_height` is 2.5; after the add it is 2.5 mm on paper in both viewports | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): the text is annotative at 1:50, 125 high in the model and paper_height 2.5, read back; after the add it carries 1:50 and 1:100. The annotative icon, Properties and the two viewports were not looked at |
| AB10 | `autocad_add_dimension(..., annotative=true)`, `autocad_dimension_run(..., annotative=true)`, `autocad_add_multileader(..., annotative=true)`, then one Ctrl+Z each | Each is annotative at 1:50 (OBJECTSCALE lists 1:50), arrows and text sized from the scale, not doubled by DIMSCALE; one Ctrl+Z removes the object and its annotative state together | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): the dimension, the run and the multileader are annotative at 1:50, read back; the dimensions reach 158.893 and 158.893 above their lines (DIMTXT 2.5 x 50), not doubled. Ctrl+Z was not tried and the leader's size was not measured |
| AB11 | `autocad_annotation_scales(handles=[it], add=["1:25"])`, then with `add_missing_to_drawing=true`; then `remove=["1:25","1:50","1:100"]` | First is refused (no 1:25); second adds 1:25 to SCALELISTEDIT and to the object (`scales_created`); removing every scale is refused and nothing changes | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): the drawing had no 1:25, so the plain add was refused naming add_missing_to_drawing; with add_missing_to_drawing the text took 1:25 (scales_created ['1:25']); removing 1:25, 1:50 and 1:100 was refused and the text still carries 1:25, 1:50 |

## Group AE - Setting a render up: style read back, camera views, sun, lights, exposure (AutoCAD 2027, this PC)

Added on 2026-11-21 ([D-86](DECISIONS.md), [D-87](DECISIONS.md); issues #59-#63). Built and tested
offline only (`tests/test_render_view.py`, `RenderViewMathTests.cs`, `RunTests.cs`); the add-in
**compiles** for all three AutoCAD builds. Needs the plug-in built from this change (five new
operations) and a server restart. **None of these tools renders: in every row Ajmal presses Render.**
Use a model with a room, a few lights and a light block (the villa or Luxury Suite model).
**Every row below is NOT RUN.**

| Row | Do | Pass looks like | Result |
|---|---|---|---|
| AE1 | `autocad_set_3d_view(visual_style=...)` once for each of the ten styles; then VSCURRENT Hidden by hand and `autocad_set_3d_view(direction='sw_iso')` | Each answer's `visual_style_found` is the style on screen (record AutoCAD's exact names, e.g. `Realistic`, `Shades of Gray`), with no `visual_style_warning` and no `visual_style_found_from` for a style that took; after the hand change it says `Hidden`. If it lags one style behind, the read needs the viewports written to the drawing first, as `set_sun` does | **PASS** 2026-12-26, AutoCAD 2027 (26.0s): all ten read back as set, no warning, from the live view; AutoCAD's names: 2dWireframe, Wireframe, Hidden, Realistic, Conceptual, Shaded, Shaded with edges, Shades of Gray, Sketchy, X-Ray. After VSCURRENT Hidden typed by hand, sw_iso reads Hidden. The screen itself was not looked at |
| AE2 | Inside a room: `autocad_add_camera_view(name='LIVING-CAM-1', eye=[<corner>, 1600], target=[<far wall>, 1200], lens=24)` | The screen shows the room in perspective from the corner. Asked for from 2D Wireframe, AutoCAD 2027 goes to its 3D Wireframe by itself: PERSPECTIVE reads 1 and there is no warning. Only where PERSPECTIVE stays 0 the answer warns; then switch to `visual_style='realistic'`, and if it still reads 0, `-VIEW _Restore LIVING-CAM-1` in Realistic shows the view in perspective; VIEW lists LIVING-CAM-1 as a perspective view; Properties of the view: lens 24 mm. Record AutoCAD's Field of view next to the answer's `field_of_view_degrees` (it depends on the window's shape). One Ctrl+Z removes the view | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): LC-AE2-LIVING-CAM-1 saved and listed as a view looking from the corner to the far wall, field_of_view_degrees 77.0; asked for from 2D Wireframe, the perspective was on at once, with no warning; one undo step removed it, and once made again and switched to Realistic, perspective came on by itself: the screen reads PERSPECTIVE 1, the picture of a 24.01 mm lens, VIEWDIR along target-to-eye. AutoCAD's own Field of view and the room on screen were not looked at (no room is drawn) |
| AE3 | After AE2: zoom and orbit away, then VIEW, restore LIVING-CAM-1 | The same perspective comes back at **24 mm** (an `entmake` view came back at 50 mm on 2026-11-09); no DVIEW prompt, nothing hangs | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): zoomed and turned away (VIEWDIR -0.577,-0.577,0.577), then VIEW Restore LC-AE3-CAM-1 typed by hand finished with no prompt left open: PERSPECTIVE 1, the picture of a 24.01 mm lens, VIEWDIR along target-to-eye |
| AE4 | `autocad_add_camera_view` with the AE2 name again, then with `replace=true` and a new eye, then a new name with `look_through=false` | First refused naming replace; second moves LIVING-CAM-1; third saves the view and leaves the screen as it was. Ajmal renders LIVING-CAM-1 from the Render window's view list: the picture is the camera's | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): the same name was refused naming replace=true; replace=true moved LC-AE4-CAM-1 to the new eye with nothing erased; LC-AE4-CAM-2 was saved with the screen left as it was (VIEWDIR unchanged). Rendering it from the Render window was not tried: Heron does not render |
| AE5 | `autocad_set_sun(date='2026-06-21', time='10:00', latitude=25.29, longitude=51.53, utc_offset=3, daylight_saving=false, on=true)` | Sun Properties: 21/06/2026, 10:00, no daylight saving; Geographic Location: 25.29 **N**, 51.53 **E**, UTC+3; `(entget (cdr (assoc 361 (entget (tblobjname "VPORT" "*Active")))))` shows groups 91 and 92 equal to the answer's `dxf` (2461213, 36000000). Record whether `azimuth` / `altitude` are in degrees as Sun Properties shows them. One Ctrl+Z takes back the date, the place and SUNSTATUS together | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): 21/06/2026 10:00, no daylight saving, LATITUDE 25.29, LONGITUDE 51.53, TIMEZONE 3000, SUNSTATUS 1, read back by AutoCAD and the plug-in; dxf 2461213 / 36000000; azimuth 89.8 and altitude 68.16 look like degrees; one undo step took back the date, the place and SUNSTATUS together; set again, (entget) of the viewport's sun gives 91 = 2461213, 92 = 36000000. Sun Properties was not looked at |
| AE6 | Orbit the view, then `autocad_set_sun(time='16:30')` | Only the time changes (date and place stay); the view on screen does **not** jump back to an older angle; the shadows move in a realistic view with DEFAULTLIGHTING 0 | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): after an orbit by hand (-VPOINT 1,-2,0.5), time 16:30 changed only the time: the date stays 2026-06-21, the place 25.29 / 51.53 / 3000, and VIEWDIR is still the orbit's. The shadows were not looked at |
| AE7 | In a new drawing that has never had a sun: `autocad_set_sun(date='2026-12-21', time='09:00')`, then one Ctrl+Z | `sun_made: true`; Sun Properties shows the date and time; one Ctrl+Z takes back the sun's date and any place set in the same call | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): in a new drawing with no sun: sun_made true, 21/12/2026 09:00 read back (dxf 2461396 / 32400000); one undo step took the date back (no sun). No place was set in that call. Sun Properties was not looked at |
| AE8 | `autocad_set_sun(latitude=9.93, longitude=76.27, utc_offset=5.5)`; then `utc_offset=5.75` | TIMEZONE reads 5300 and Geographic Location shows the India time zone; 5450 is taken as Nepal. If AutoCAD refuses a code, it is in `not_set` | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): Kochi 9.93 / 76.27; 5.5 reads 5300; 5.75 reads 5450. Which time zone Geographic Location names was not looked at |
| AE9 | `autocad_list_lights` in the villa (lights in model space and in a light block) | The list matches the Lights in Model palette: names, on / off, intensity and unit; the block's lights show its name and the right insert count; the sun part matches Sun Properties; DEFAULTLIGHTING 1 gives the warning | NOT RUN |
| AE10 | `autocad_switch_lights(turn_off=['<a model space light>'])`; then `turn_on=['NO-SUCH-LIGHT', '<that light>']` | The palette shows it off and the room goes darker in a realistic view; one Ctrl+Z switches it back on (the plug-in's switch and the variables are one undo step); the second call is refused listing the light names, and the light stays off | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): LC-AE10-LIGHT lists off after turn_off, and on again after one undo step; turn_on with NO-SUCH-LIGHT was refused listing the lights, and LC-AE10-LIGHT stayed off. The room going darker was not looked at |
| AE11 | `autocad_switch_lights(turn_off=['<the light's name inside the block>'])` | Every insert of the light block goes dark after the answer (it regenerates); BEDIT shows the light off in the definition | NOT RUN |
| AE12 | DEFAULTLIGHTING 1, SUNSTATUS 0: `autocad_switch_lights(sun=true)`; undo; then `autocad_switch_lights(default_lighting=false, sun=true)` | Record whether AutoCAD shows its viewport lighting question in each case, and what the answer says (the dialog watch names a box it closed). In the second, both are set with no question | NOT RUN |
| AE13 | Lock a light's layer, then switch that light | Refused: an object is on a locked layer; nothing switched | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): with LC-AE13-LIGHTS locked, switching LC-AE13-LIGHT off was refused (locked layer) and it stays on |
| AE14 | `autocad_set_render_exposure(exposure=7, white_balance=4500)`, then `autocad_list_lights` | If AutoCAD 2027 has EXPVALUE: the RENDEREXPOSURE palette shows 7 and 4500, and a render Ajmal starts is brighter and cooler than at 8.8 / 6500. If it is refused naming RENDEREXPOSURE: record it, nothing changed, and the ROADMAP's viewport route is next | NOT RUN |
| AE15 | AE1-AE14 on AutoCAD 2025/2026 and 2021-2024 | As AE1-AE14 | NOT RUN (no PC with those versions yet) |

## Group Z - Undo commands, long AutoLISP, quiet answers, busy answers (AutoCAD 2027, this PC)

Added on 2026-11-21 ([D-76](DECISIONS.md), [D-77](DECISIONS.md); issues #42, #44, #46, #47). Built
and tested offline only (`tests/test_undo_command_retry.py`, `tests/test_lisp_split.py`,
`tests/test_quiet.py`, `tests/test_busy_answers.py`, `BusyCommandTests.cs`). Z5-Z8 need the plug-in
built from this change (its ping says `command`); restart the server after pulling. **Every row
below is NOT RUN.**

| Row | Do | Pass looks like | Result |
|---|---|---|---|
| Z1 | Draw 3 lines with Heron, then `autocad_send_command("_U")` while a heavy regen or a tab switch keeps AutoCAD busy | Either one line is undone, or the answer is OUTCOME UNKNOWN naming U ("sent twice, it would undo or redo one step more"); never two lines undone. `autocad_undo_last` straight after refuses (a raw command came in between) | NOT RUN |
| Z2 | `autocad_run_lisp` with six `defun`s of about 600 characters each (3,600+ in all, with comments and line breaks), then a call of the last one, in one expression | `chunks: 6`, `chunks_finished: 6`, the last form's value back; each function exists afterwards (`(type f0)` is SUBR or USUBR); the command history shows six pieces, none over about 1,000 characters | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): 5,197 characters in 6 pieces, all 6 finished, the last form's value 171, every function there (SUBR). The command history was not looked at |
| Z3 | Z2 again with a typing mistake in the third defun (an undefined function call at top level of that form) | Stops at piece 3 at once: `lisp_error` names the mistake, `timed_out` false, "piece 3 of 6", "3 more were not sent"; f0 and f1 exist, f3-f5 do not; one Ctrl+Z takes back the whole call | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): the mistake was named at once; stopped at piece 3 ('piece 3 of 6 ... 3 more were not sent'); f0 and f1 exist, f3 to f5 do not. The Ctrl+Z was not tried |
| Z4 | `(command "_LINE" "0,0")` and `(command "100,0" "")` as two top-level forms, padded so they land in two pieces | The first piece is named in `cancelled_command` (LINE), the second is not sent, AutoCAD is back at Command: | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): piece 1 left LINE open and it was named; piece 2 was not sent; AutoCAD is at Command:, no line |
| Z5 | `autocad_sequence` of eight `autocad_dimension_run` steps (a 5-point grid each, `include_overall`), once without and once with `quiet=true` | Quiet: every step has `count`, `handles`, `left_out: {"dimensions": 5}` and no points; the answer is well under half the size; the dimensions in the drawing are the same both times | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): 8 steps both times, 5 dimensions each; quiet kept count, handles and left_out dimensions 5; 4,485 characters against 21,609 |
| Z6 | Start `_HATCH` by hand and leave it at its prompt; ask Heron to draw a line | The answer's first line names the HATCH command ("it is still in the HATCH command") and says nothing was changed, or counts what changed | NOT RUN |
| Z7 | Open a dialog by hand (e.g. OPTIONS) and leave it; ask Heron to read an entity | The answer ends "AutoCAD was busy: it is in no command now, so a redraw or a box held it" (or names OPTIONS, if AutoCAD reports it as a command) | NOT RUN |
| Z8 | `autocad_run_lisp` with `(command "_.DELAY" 15000)` (longer than its 10 s wait) | If it answers `timed_out: true`, the first line is OUTCOME UNKNOWN (not DONE) with what the plug-in counted so far, naming DELAY or AutoLISP when AutoCAD kept the reads away; if the value came back, DONE. Note which one AutoCAD 2027 gives | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): AutoCAD 2027 gave: the value came back, and the first line is DONE (DONE - no drawing object was added, changed or erased (layers, styles and settings are not) |
| Z9 | Z6 with a plug-in built before this change | The answer reads as before (no command named) and nothing fails | NOT RUN |
| Z10 | Ask to Keep on; draw a line; while the Keep or Discard box is up, start a heavy regen in another viewport, then press Discard | The line is gone and nothing older is undone; or the answer says "Outcome unknown ... UNDO Back" and the modeller's earlier work is still there. Never two Backs | NOT RUN |

## Group AA - The everyday 2D edits (AutoCAD 2027, this PC)

Added on 2026-11-21 ([D-78](DECISIONS.md), [D-79](DECISIONS.md); issues #103, #49, #105, #111,
#110). Built and tested offline only (`tests/test_edit2d_geometry.py`, `tests/test_edit2d_tools.py`).
Server only, no plug-in change: restart the server after pulling. Draw the test objects by hand in
a scratch drawing, `autocad_status` first. After each row press **Ctrl+Z once** and check the drawing
is back as it was (one undo step). **Every row below is NOT RUN.**

| Row | Do | Pass looks like | Result |
|---|---|---|---|
| AA1 | A line 0,0 to 1000,0 and a "wall" line 400,-100 to 400,100. `autocad_trim_extend` trim, edges=[wall], points=[[200, 0]] | The line now runs 400,0 to 1000,0 (same handle, same layer); one Ctrl+Z brings back the full line | **PASS** 2026-12-26, AutoCAD 2027 (26.0s): same handle 7E now runs 400,0 to 1000,0 on LC-AA1, cut_away 400.0; the one Ctrl+Z was not tried |
| AA2 | The same line, two walls at x=300 and x=700, point [500, 0] | Two lines 0-300 and 700-1000; the second has a new handle and the first's layer, colour, linetype and lineweight | **PASS** 2026-12-26, AutoCAD 2027 (26.0s): two lines 0-300 and 700-1000; the new one 86 has the first's layer LC-AA2, colour 3, linetype HIDDEN and lineweight 0.35 |
| AA3 | A closed rectangle 1000 x 500 and a line across it at x=600; trim with a point on its right side. Then a circle r=100 with a line through its centre, trim one half | The rectangle is one open polyline round the left part; the circle is replaced by a half arc with its look, and Heron asks "Keep the change, or undo the whole change?" (D-136, Group BC: answer Keep the change here) | NOT RUN |
| AA4 | Three short lines below a long "main" line; `autocad_trim_extend` extend, no points. Then an arc 0 to 90 degrees and a line beyond its end | Each short line now ends on the main; the arc runs on round its circle to the line; nothing else moved | **PASS** 2026-12-26, AutoCAD 2027 (26.0s): the three short lines end on the main at y=1000, the main unmoved; the arc runs on round its circle to 143.130 degrees, where it meets the line |
| AA5 | A polyline with a constant width of 20, trimmed; then one whose width tapers (start 0, end 20), trimmed | The first keeps width 20 on every piece; the second is refused ("width changes along it") and nothing changes | **PASS** 2026-12-26, AutoCAD 2027 (26.0s): both pieces keep width 20; the tapered one (0 to 20) is refused 'width changes along it' and unchanged |
| AA6 | Two lines meeting at a square corner (not touching). `autocad_fillet_chamfer` fillet, radius=150; then two more with radius=0 | An arc r=150, tangent to both (AutoCAD's own FILLET with the same radius gives the same arc), on the first line's layer; radius 0 gives a sharp corner and no arc | **PASS** 2026-12-26, AutoCAD 2027 (26.0s): arc r 150 centred 850,150, tangent at 850,0 and 1000,150, on the first line's layer; radius 0 met both lines at the corner with no arc. AutoCAD's own FILLET was not compared |
| AA7 | Chamfer two lines distance=50, distance2=30; then distance=50, angle=30 | Measured with `autocad_measure`: 50 and 30 back from the corner; the angle method gives 50 and 28.87 on a square corner, matching AutoCAD's CHAMFER Angle | **PASS** 2026-12-26, AutoCAD 2027 (26.0s): 50/30 cut 50.000 and 30.000 back from the corner; 50 at 30 degrees cut 50.000 and 28.87. AutoCAD's CHAMFER Angle was not compared |
| AA8 | A closed polyline 1000 x 500: fillet with radius=50, no vertices | One polyline, 8 vertices; `autocad_polyline_info` area = 500000 - (4 - pi) x 50^2 = 497853.98 | **PASS** 2026-12-26, AutoCAD 2027 (26.0s): one polyline, 8 vertices, area 497853.98 = 500000 - (4 - pi) x 50^2 |
| AA9 | `autocad_break_curve` on a line at a point; on a line with second_point; on a circle with two points | Two touching lines; two lines with the gap; the circle is an arc missing the part from the first point anticlockwise to the second | **PASS** 2026-12-26, AutoCAD 2027 (26.0s): at a point: two touching lines 0-400 and 400-1000; between two points: 0-300 and 600-1000. The circle was not tried: it is erased and replaced, so Heron asks you (D-50) |
| AA10 | Two lines and an arc drawn end to end (the arc in the middle, drawn in any direction): `autocad_join_curves`. Then two lines in one straight line | One polyline with the arc kept as an arc (a bulge), on the first object's layer; the others erased after the modeller answers Keep the change (D-136). The two straight lines become one line | NOT RUN |
| AA11 | A 4-vertex polyline: `autocad_edit_vertex` move vertex 2 by [0, -200]; add a vertex after 0; remove it again. A line: move its end with `near` | Each change as asked, the arcs next to a moved vertex still arcs; a line end goes exactly to to_point | **PASS** 2026-12-26, AutoCAD 2027 (26.0s): vertex 2 moved to 1000,800 with its arc kept; a vertex added at 500,0 (5) and removed (4); the line's end went exactly to 1234.5,2345.6 |
| AA12 | A rectangle, a door block on its right side, a hatch half over the right side, a circle far away: `autocad_stretch` with a window round the right side, displacement [600, 0] | Right side of the rectangle 600 longer; the door moved whole; the hatch listed in `skipped` and unmoved; the circle `untouched`. A polyline with different widths per segment, stretched: record whether its widths stay | **PASS** 2026-12-26, AutoCAD 2027 (26.0s): failed first, then fixed (D-190) and run again: the rectangle is 600 longer (2600 x 1000), the door moved whole, the hatch skipped and unmoved, the circle untouched. Widths per segment were not tried |
| AA13 | `autocad_explode` on a plain block, then on a block with attributes, then the same with allow_attribute_loss=true | The plain block: its lines are separate objects and the block reference is gone (check it is not left under the pieces), Heron asks "Keep the change, or undo the whole change?" (D-136, Group BC: answer Keep the change here); the attributed one skipped with its values; then exploded with the values listed | NOT RUN |
| AA14 | A new drawing (no draw order set): a hatch drawn over lines, `autocad_draw_order` back; then a line above / under the hatch; then the same on a layout | The hatch shows behind the lines at once (or after a regen); AutoCAD's own DRAWORDER agrees afterwards; above / under put the line where asked; on a layout too | NOT RUN |
| AA15 | A line with a true colour (RGB 200,100,50), lineweight 0.35, transparency 40 on layer M-PIPE: `autocad_match_properties` to two lines and a text; then a text's text_style to another text; then a dimension's dim_style | The lines take all six (Properties palette shows the true colour); the text takes the general six, its text style untouched and listed in `skipped`; text and dimension styles copy when asked | **PASS** 2026-12-26, AutoCAD 2027 (26.0s): both lines and the text took layer M-PIPE, true colour 200,100,50, lineweight 0.35, transparency 40; the text kept its style (said in not_on_source), then took LC-AA15-NOTE when asked. Dimension styles were not tried |
| AA16 | `autocad_modify_entity` lineweight=0.35, transparency=50 on a line; then lineweight=0.33 | The Properties palette shows 0.35 mm and 50; 0.33 is refused with the list | **PASS** 2026-12-26, AutoCAD 2027 (26.0s): the line reads lineweight 35 (0.35 mm) and transparency 50; 0.33 refused: Invalid input - 0.33 is not a lineweight AutoCAD has. Give a lineweight in millimetres as |
| AA17 | `autocad_group` make PUMP-01 from three objects; `autocad_list_groups` (also a group made by hand with GROUP, and one unnamed); add one, remove one, then ungroup | The GROUP command's list shows PUMP-01 with its members; the list shows all three groups with the unnamed one marked; after ungroup the objects stay and are no longer grouped; Ctrl+Z brings the group back | **PASS** 2026-12-26, AutoCAD 2027 (26.0s): PUMP-01 made with 3, listed with the hand group and the unnamed *A1 (marked); add 4, remove 3, ungroup kept the 3 objects. Ctrl+Z was not tried |
| AA18 | Lock a line's layer and trim it; then trim with dry_run=true | Locked: refused naming the layer, no copy made. Dry run: the answer says what it would cut and the drawing is unchanged after | **PASS** 2026-12-26, AutoCAD 2027 (26.0s): the locked line refused naming LC-AA18-LOCKED, no copy; the dry run said it would cut 500 and the line is whole |
| AA19 | Set a UCS turned 30 degrees; trim with coords='ucs' and the point read off the screen | The part cut is the one at that UCS point | **PASS** 2026-12-26, AutoCAD 2027 (26.0s): failed first, then fixed (D-190) and run again: on a UCS turned 30 degrees, the point UCS 200,0 cut away UCS 0-400; UCS 400-1000 is left |
| AA20 | AutoCAD 2025 / 2026 and 2021-2024 builds: AA1, AA6, AA10, AA14 | As in AutoCAD 2027 | NO MACHINE |

## Group AC - Blocks, attributes and tables: ATTDEF, ATTSYNC, Excel tables, cell edits, copy between drawings (AutoCAD 2027, this PC)

Added on 2026-11-21 ([D-82](DECISIONS.md), [D-83](DECISIONS.md); issues #115, #117, #106). Built
and tested offline only (`tests/test_block_attributes.py`, `tests/test_tables.py`,
`tests/test_drawing_copy.py`); the plug-in operations `sync_attributes`, `excel_table` and
`update_table_links` build for all three targets but have never run. Needs the plug-in rebuilt
and reinstalled, and the server restarted. **Every row below is NOT RUN.**

| Row | Do | Pass looks like | Result |
|---|---|---|---|
| AC1 | Draw a circle, `autocad_make_block(name='VALVE TAG', handles=[circle], base_point=<centre>, attributes=[{"tag":"TAG","default":"V-101","position":<centre>,"height":25},{"tag":"SIZE","default":"DN50","invisible":true},{"tag":"MAKE","default":"ACME","constant":true}])` | One insert in place of the circle; BATTMAN lists TAG, SIZE, MAKE with those modes; TAG shows V-101 at the centre; SIZE is hidden (ATTDISP ON shows it under the base point); MAKE shows ACME and is not asked for on INSERT; one Ctrl+Z takes it away | NOT RUN |
| AC2 | `autocad_make_block` with a tag `VALVE TAG`, then with `constant` and no default | Both refused with the reason; no block made (`autocad_list_blocks`) | **PASS** 2026-12-26, AutoCAD 2027 (26.0s): 'VALVE TAG' refused: The tag 'VALVE TAG' has a space in it, which AutoCAD does not allow in; constant with no default refused: 'MAKE' is constant but has no default value. A constant attribute show; autocad_list_blocks has no LC-AC2-TAG and the circle is still there |
| AC3 | After AC1, insert VALVE TAG three more times, type TAG values V-102..V-104. In the Block Editor add a FLOW attribute and delete SIZE, save. `autocad_sync_attributes(block='VALVE TAG', dry_run=true)`, then without | Dry run: 4 inserts, each keeps its TAG, gains FLOW, loses SIZE; drawing unchanged. Without it, each insert's dropped SIZE counts as an erased object, so Heron's erase box asks first (D-50): choose **Keep them erased** (Enter brings the SIZE attributes back). Then each insert shows its own V-10x still, FLOW with its default, no SIZE (ATTEDIT); one Ctrl+Z undoes it all | NOT RUN |
| AC4 | A dynamic block with an attribute, three inserts with their grips changed (so they are *U copies). Change the attribute's position in the Block Editor; sync | All three are touched (`touched: 3`), keep their values, and the attribute sits where the definition now has it | NOT RUN |
| AC5 | One insert on a locked layer, one attribute holding a field (Insert Field into the TAG value); sync | The locked one is in `skipped`, not changed; the job still runs for the others; the field attribute keeps its field (`kept_as_they_were: 1`) | NOT RUN |
| AC5b | During AC7, type HERONSTOP while the table is being linked; and `autocad_table_from_excel(space='paper')` with the Model tab active | Neither draws a table over COM: the stop is said, and the Model-tab refusal asks for a sheet tab. Nothing is in the drawing | NOT RUN |
| AC6 | `autocad_sync_attributes(block='PUMP', add_attributes=[{"tag":"MAKE","default":"GRUNDFOS","position":[0,-300],"invisible":true}])`; then add `{"tag":"FLOW"}` with no position | The PUMP definition has MAKE (BATTMAN), every PUMP insert carries it with GRUNDFOS, hidden, 300 below the base point as the block is drawn. FLOW lands under the lowest attribute already there, not on top of one | **PASS** 2026-12-26, AutoCAD 2027 (26.0s): both inserts carry MAKE = GRUNDFOS, hidden, 300 below the base point as the block is drawn (300 to the side on the one turned 90), their TAGs kept; FLOW landed 300.3 below the base point, under MAKE; the definition lists TAG, MAKE, FLOW. BATTMAN itself was not opened |
| AC7 | A saved drawing with `pumps.xlsx` beside it (a header row and 5 pumps). `autocad_table_from_excel(path='pumps.xlsx', position=[0,0], cell_range='A1:D6')` | `"linked": true`; a table of 6 rows x 4 columns; DATALINK lists "Heron pumps Sheet1 A1-D6" pointing at the file and range; the cells show what Excel shows; text in the vertical middle of each cell. **Note whether Excel had to be installed** | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): linked: a 6 x 4 table whose cells read the 6 rows of pumps.xlsx as written, every cell in the vertical middle; the link 'Heron pumps Sheet1 A1-D6' points at the file and range (listed in the Data Link Manager) |
| AC8 | After AC7, change two values in Excel, save, close; `autocad_update_table_links()` | `updated` names the table; the two cells show the **new** values (not the link's cached old ones: the link is read again first, then the table); the alignment is still vertical middle; one Ctrl+Z goes back | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): LC-AC8-pumps.xlsx saved with two new values; update_table_links named the table and B3 reads 9.5, C5 reads 20 (not the link's cached 8.5 and 18), every cell still in the vertical middle. The sheet was saved by Heron's writer, not Excel; Ctrl+Z was not tried |
| AC9 | `autocad_table_from_excel` from a `.csv`, and with `link=false`, `title='PUMP SCHEDULE'` | Both fill a table with `"linked": false` and the reason; the title row is merged across the top; with no title the first row is the sheet's header row (no empty title row) | **PASS** 2026-12-26, AutoCAD 2027 (26.0s): the .csv filled a 6-row table (linked false: Heron links .xlsx only) whose first row is the header; link=false with a title filled 7 rows, PUMP SCHEDULE merged across the 4 columns on top |
| AC10 | A sheet with a date cell (no leading ') in the range, `link=false` | That cell is empty in the table and listed in `excel_converted` | NOT RUN |
| AC11 | `autocad_set_table_cells(handle=<AC9 table>, cells=[{"cell":"B3","value":"12.5"},{"row":4,"column":2,"value":"8"}], dry_run=true)`, then without; then a cell past the last row with and without `grow=true` | Dry run lists old -> new and changes nothing; then those two cells change (text vertical middle), one Ctrl+Z undoes both; past the end refused, then with grow one row is added and filled | **PASS** 2026-12-26, AutoCAD 2027 (26.0s): the dry run listed B3 8.5 -> 12.5 and B4 15.0 -> 8 and changed nothing; then both read the new text in the vertical middle; A7 past the end was refused naming grow, then grow added one row holding P-06. Ctrl+Z was not tried |
| AC12 | `autocad_set_table_cells` on a cell of the AC7 linked table | Refused for that cell: the answer names the Excel sheet and `autocad_update_table_links` | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): B3 of the linked table refused: 'its content is locked in AutoCAD. In a table linked to Excel, change it in the sheet, then autocad_update_table_links; else unlock it with Table Cell > Locking'; it still reads 8.5 |
| AC13 | `autocad_add_table` with a title, headers and rows; then with headers and no title; then rows only | Title, header and data text in the vertical middle of their cells (`rows_aligned_middle: 3`). With no title there is no empty merged row at the top: the headings sit one per cell in row 1 and nothing is in `not_set` (`suppressed: [TitleSuppressed]`); with rows only, the first row is ordinary data, not bold headings. Before this, a table with no title was expected to put the headings into the merged title row (not seen live) | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): with a title: title, headings and data in their own rows, every cell in the vertical middle (3 row types set); headings and no title: 3 rows, the headings one per cell in row 1, no merged row, TitleSuppressed; rows only: 2 rows, the first a data row. Bold was not looked at |
| AC14 | Two drawings open: `pump-room.dwg` with a pump skid (a block with a nested motor block on layer E-MOTOR, layer M-EQPT) and `plan.dwg` that has M-EQPT in another colour. In plan.dwg after `autocad_status`: `autocad_copy_from_drawing(source='pump-room', handles=[skid, two pipes], base_point=[0,0], to_point=[5000,2000], dry_run=true)`, then without | Dry run lists E-MOTOR and the blocks as brought in, M-EQPT as already here; nothing copied. Then the skid and pipes appear 5000,2000 away in plan.dwg, the new handles come back, E-MOTOR is a new layer, M-EQPT keeps plan.dwg's colour; plan.dwg stays active and pump-room.dwg is unchanged; one Ctrl+Z in plan.dwg takes them away | **PASS** 2026-12-26, AutoCAD 2027 (26.0s): failed first, then fixed (D-190) and run again: the dry run listed what comes along and copied nothing; then 3 objects came in, the skid 5000,2000 away on M-EQPT; the target kept its own layer colour; both drawings kept their counts. Ctrl+Z was not tried |
| AC15 | Same, with a handle from plan.dwg, and with `source='plan'` | Refused before anything is copied: the wrong handle is named; the active drawing as source points at `autocad_copy_entities` | **PASS** 2026-12-26, AutoCAD 2027 (26.0s): the handle 8C from the plan refused by name, nothing copied; the active drawing as source refused pointing at autocad_copy_entities. The source was named LC-AC15-plan, not 'plan', so AC14's plan.dwg could not be taken for it |
| AC16 | Same as AC14 with objects in pump-room.dwg's paper space and `space='paper'` with a sheet tab active in plan.dwg | They land on plan.dwg's sheet | NOT RUN |
| AC17 | After AC3, make a SKID block holding one VALVE TAG insert, insert SKID twice. Change VALVE TAG's definition again; `autocad_sync_attributes(block='VALVE TAG', nested=true, dry_run=true)`, then without (#156) | The dry run lists the insert inside SKID with `"inside": "SKID"`; after the sync both SKID copies show the nested tag with its new attributes and its typed value kept; without `nested` it is not listed | **PASS** 2026-12-26, AutoCAD 2027 (26.0s): without nested the dry run did not list the tag inside LC-AC17-SKID; with nested it did ("inside": "LC-AC17-SKID"); after the sync the tag inside the skid (shown by both copies) reads TAG V-201, FLOW 10. The definition was changed with add_attributes, not in the Block Editor |

## Group AF - Sheets by the plug-in: layouts, viewports, clip, annotation scale, drawing list, PDF of many drawings (AutoCAD 2027, this PC)

Added on 2026-11-21 ([D-90](DECISIONS.md), [D-91](DECISIONS.md); issues #64-#67, #39, #40). Built and
tested offline only (`tests/test_sheets_plugin.py`, `tests/test_sheet_arithmetic.py`,
`SheetMathTests.cs`); the add-in **compiles** for all three AutoCAD builds. Needs the plug-in built
from this change (three new operations, and `publish_pdf` taking drawings) and a server restart.
Use a drawing with saved views of a plan, a title block with DWG_NO / TITLE / SCALE attributes, and a
folder of three small saved drawings, one with an xref. **Every row below is NOT RUN.**

| Row | Do | Pass looks like | Result |
|---|---|---|---|
| AF1 | `autocad_create_layout(name="AF-101", paper_size="A1", plot_style_table="monochrome.ctb")` (row D8 again) | Answers at once with `made_by: "plugin"` and no "Outcome unknown"; the AF-101 tab is on screen; Page Setup shows DWG To PDF, ISO full bleed A1, Layout, 1:1, monochrome.ctb; the sheet has **no** viewport of AutoCAD's own; the answer's `frame` matches PAGESETUP; one Ctrl+Z removes the tab | NOT RUN |
| AF2 | Five calls with `activate=false` (AF-102..106) | Five tabs, every answer `created: true`, none busy; the tab on screen does not change | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): five tabs LC-AF2-102 to LC-AF2-106 made one after another (made_by plugin), each answer created with no warning, none switched to; the tab on screen stayed Model |
| AF3 | `autocad_create_layout(name="AF-107", copy_from="<a sheet with a title block and a viewport>")` | AF-107 has the same title block and viewport (CopyLayout), and its page setup is that sheet's own (D-166) | NOT RUN |
| AF4 | `paper_size="A7"`; then `plotter="No Such.pc3"`; then `plot_style_table="none.ctb"` | Each refused in words naming what the plotter does have; no tab is left behind | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): each of the three was refused and no tab was left (A7: 'A7' is not a paper size the DWG To PDF.pc3 plotter offers. Sizes it has: ANSI A, ANSI B, ANSI C, ANSI D, ANSI / No Such.pc3: AutoCAD has no plotter called 'No Such.pc3'. Use the name exactly as Page Setup lists it, e.g. 'DWG To PDF.pc3 / none.ctb: AutoCAD has no plot style table called 'none.ctb'. Tables it has: monochrome.ctb, TRG A3 COLOR.ctb, TRG A3.ctb). Whether the words name what the plotter does offer is for you to read here |
| AF5 | On AF-101: `autocad_add_viewport(view_name="<plan>", scale="1:100", title_block_width=180, layer="G-VPRT")` | `made_by: "plugin"`; Properties: Custom scale 1:100, Display locked Yes, layer G-VPRT; the saved view's centre is in the middle of the viewport; the status bar's annotation scale in it is 1:100; nothing scrolls when you zoom inside | NOT RUN |
| AF6 | On a UCS turned 23 degrees: `autocad_add_viewport(..., align_to_ucs=true)`; then `twist=-23` on a world UCS | Both answers say `twist_degrees: 337`; the plan drawn on the 23 degree grid reads square on the sheet, and the viewport still looks at the same centre. **The sign changed in this PR** (D-90: it was +23, which by the view-centre rule turns the plan 46 degrees off). If it now reads 46 degrees off, the reasoning is wrong: flip it back in `make_viewport` and in `SheetMath.ViewCentre` together, and re-run AF5 too | NOT RUN |
| AF7 | Draw an L-shaped closed polyline on AF-101; `autocad_add_viewport(..., clip_handle="<its handle>")`; then `clip_outline=[[50,50],[250,50],[250,130],[130,130],[130,200],[50,200]]` | Both viewports show the plan only inside the L (as VPCLIP); the second draws the outline on the viewport's layer; Properties: Clipped Yes; one Ctrl+Z removes each viewport with its outline | NOT RUN |
| AF8 | `autocad_add_viewport(..., scale="1:75")` in a drawing whose scale list has no 1:75; an annotative text 2.5 mm in the plan | The answer says `annotation_scale_added: true`; SCALELISTEDIT shows 1:75; the text shows 2.5 mm high on the paper in that viewport | NOT RUN |
| AF9 | `autocad_sheet_set(sheets=[3 rows: one view at 1:100, one view with no scale, one cover], title_block="<block>", title_block_width=180, attributes={"PROJECT": "AF"})`; then one Ctrl+Z; then again with Ask to Keep on and Discard | Three tabs named by number, each with its title block filled (number, title, the fitted scale on the second), viewports at the scales said; **one** Ctrl+Z takes all three sheets back (the plug-in's steps are inside Heron's undo mark); Discard does the same. If Ctrl+Z takes them back one by one, D-90's one-undo-step claim fails | NOT RUN |
| AF10 | With a sheet tab active (rows D33 and S8 again): `autocad_status`, then `autocad_add_table(space="paper", ...)` | Status answers with `active_space: "paper"`, `active_layout` the tab, no `unreadable`; the table lands on the sheet; if `doc.PaperSpace` throws, the table still lands (the layout's block) | NOT RUN |
| AF11 | With the plug-in from before this change: `autocad_create_layout` and `autocad_add_viewport(... clip_outline=...)` | The layout and a plain viewport are made over COM (`made_by: "com"`, `plugin_note` says why); the clipped one is refused with nothing made; a busy moment answers "the sheet is made ... check it" instead of "Outcome unknown" | NOT RUN |
| AF12 | `autocad_publish_pdf(path="<folder>\set.pdf", folder="<folder of 3 saved drawings>")` | One PDF, the drawings in name order (M-2 before M-10), each drawing's sheets in tab order, none blank; `pages` lists them; nothing in any drawing changes | NOT RUN |
| AF13 | Open one of them, change something, do not save; publish the folder again | Refused before anything is plotted, naming that drawing and "unsaved changes"; no PDF written | NOT RUN |
| AF14 | Rename the xref file of one drawing; publish the folder; then unload that xref in the drawing, save, publish | First refused naming the drawing and the xref; second publishes, the sheet without the unloaded xref | NOT RUN |
| AF15 | `drawings=[<C>, <A>]` with C the active, saved drawing | The PDF has C's sheets first, then A's | NOT RUN |
| AF16 | AF1-AF15, AF17 and AF18 on AutoCAD 2025/2026 and 2021-2024 | As those rows | NOT RUN (no PC with those versions yet) |
| AF17 | `autocad_create_layout(name="AF-ANSI", plotter="DWG To PDF.pc3", paper_size="ANSI D")` in a drawing from acad.dwt (inch paper units); then a sheet copied from a template whose page setup plots at 90 degrees | The answer's `paper` is 34 x 22 (inches, not 863.6 x 558.8) and the frame matches PAGESETUP; on the turned sheet the frame is the right way round. If either is 25.4 times too big or swapped, the plug-in's paper read (`SheetMath.PaperInUnits`) is wrong | NOT RUN |
| AF18 | A drawing whose xref has its own xref (nested); rename the nested one's file; publish the folder | Refused naming `<xref>|<nested>`; put the file back and it publishes | NOT RUN |
| AF19 | D-125, the SAC2 set (2026-11-22). **Server restarted, plug-in 1.8.0 still installed:** on a sheet made by `autocad_create_layout`, `autocad_add_viewport(centre=[2000,1000], scale="1:25")`, first with `dry_run=true`, then for real. **Then with a plug-in built from this change:** the same call | 1.8.0: `made_by: "com"`, `plugin_note` names eInvalidInput, the viewport is there at 1:25 and locked. New plug-in: `made_by: "plugin"`, no eInvalidInput in `%LOCALAPPDATA%\Heron\autocad\logs`, Properties shows Custom scale 1:25. If the new plug-in still refuses, the next suspects are `annotation_scale` (try `annotation_scale="none"`) and `locked` (try `locked=false`): record which call passes | NOT RUN |
| AF20 | **Before making any SAC2 PDF:** open Page Setup (PAGESETUP) on SAC2-101 to SAC2-104 and write down Paper size and Drawing orientation; look whether each sheet's white paper is wide or tall | Record it. On 2026-11-22 the plug-in said those sheets plot turned 90 degrees on the 841 x 594 medium. Either way, `autocad_page_setup(layouts=[...], orientation="landscape")` now takes the turn off (0 degrees): do it on one sheet, look that its frame and title block still sit on the paper, then the others. If the paper looked **tall** before, the plug-in's read was right and the COM read (`_paper_of`) must swap a turned sheet: record it for AF21 | NOT RUN |
| AF21 | With this change: `autocad_create_layout(name="AF-201", paper_size="A1", orientation="landscape")` in a drawing from acad.dwt; then `autocad_page_setup(layouts=["AF-201"], orientation="portrait")`; then `orientation="landscape"` | First answer: `plot_rotation` 0 (or `plot_rotation_was: 90` with plug-in 1.8.0), `sheet.orientation` landscape, paper [841, 594], frame [20,10,831,584], no warning; the paper on screen is wide. After portrait: paper [594, 841] and the white paper is tall; after landscape, wide again. **If the paper on screen ever disagrees with the answer, the turn rule is wrong (the plug-in's `SheetMath.PaperInUnits` swaps a turned sheet's sides, the COM `_paper_of` does not; one of them must change): record the medium, the drawing orientation in Page Setup and which way the paper looks** | NOT RUN |
| AF22 | `autocad_create_layout(name="AF-202", paper_size="A1")` (activated), then without touching anything `autocad_preview()` and `autocad_export(format="pdf")` | Both show AF-202, not the sheet before it; if COM was behind, the answers carry `layout_note` naming both sheets | NOT RUN |
| AF23 | On a sheet set with two layouts and viewports: `autocad_run_lisp('(setvar "CTAB" "<the other sheet>")')`, with the new plug-in | NOTHING CHANGED (or 0 erased), and **no** erase question. Then one `run_lisp` that switches the tab **and** `entdel`s a line: the line **is** counted and the erase question comes. Then erase one floating viewport by `run_lisp` (`entdel`) with no tab switch: it is counted too. If the tab switch still says 1 erased, run `(entget (handent "<handle>"))` on the handle the answer names and record what it is (a viewport with `(69 . 1)` is the sheet's own) | NOT RUN |
| AF24 | Draw two polylines on layer M-COND-DET (green, colour ByLayer); `autocad_make_block` them; `autocad_list_entities` inside the block, then `autocad_preview(area="window")` close round it | Both members are still on M-COND-DET, colour ByLayer (green). If one shows grey only in the small preview but green in AutoCAD, it is the preview's thin line, not the block | NOT RUN |

## Group AS - Reads the plug-in does in one go: the entity summary and a layer's extents (AutoCAD 2027, this PC)

Added on 2026-11-21 ([D-114](DECISIONS.md), issue #74). Built and tested offline only
(`tests/test_plugin_reads.py` compares the plug-in and COM answers on one fake drawing;
`EntityReadsTests.cs` the plug-in's counting and filter). The plug-in operations `count_entities` and
`entity_extents` build for all three targets but have never run. Needs the plug-in rebuilt and
reinstalled at **1.8.0 or newer** (an older one is read over COM), and the server restarted. "Over
COM" below means the same call to a second server started with `--no-bridge` (developer use: it
reads over COM only); the plug-in's log (`%LOCALAPPDATA%\Heron\autocad\logs`) shows
`operation count_entities` / `operation entity_extents` when the plug-in read it. **Every row below
is NOT RUN.**

| Row | Do | Pass looks like | Result |
|---|---|---|---|
| AS1 | A real project drawing with model space and two sheets (title blocks, viewports). `autocad_list_entities(summary_only=true)`, then the same over COM | The log shows `operation count_entities`; `total_matching`, `by_type` and `by_layer` are the same both ways, key order too, paper-space objects (viewports, title blocks) included in both | NOT RUN |
| AS2 | Same drawing: `summary_only=true` with `layer='M-*'`, `layer='m-duct'` (other case), `entity_type='dimension'`, `block_name='<a block>'`, `color='red'`, and a layer that does not exist | Each the same as over COM; the missing layer is a count of 0, not an error | NOT RUN |
| AS3 | A drawing with 20,000 or more objects: time `autocad_list_entities(summary_only=true)` with the plug-in and over COM | Same answer; write both times in the result. Pass: the plug-in is clearly faster | NOT RUN |
| AS4 | `autocad_get_extents(layer=<a layer with lines, text, a block and a 3D solid>)`, then over COM | The log shows `operation entity_extents`; `min`, `max`, `width`, `height`, `center` and `entity_count` are the same to the last digit | NOT RUN |
| AS5 | A layer holding one XLINE and one RAY: `autocad_get_extents(layer=...)` both ways; and a layer with nothing on it | Both: "has 2 object(s), but none with extents"; the empty layer: "has no geometry", as before | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): an xline and a ray: 'has 2 object(s), but none with extents'; an empty layer: 'has no geometry'. The same call over COM (--no-bridge) was not compared |
| AS6 | Draw a line yourself, run AS1 and AS4, then press Ctrl+Z once | The Ctrl+Z takes away **your line**: the reads left no undo step (the plug-in's transaction is aborted; COM's reused selection set adds none) | NOT RUN |
| AS7 | Install plug-in 1.7.0 (or any older one), run AS1 and AS4 | Both answer over COM (no `operation` line in the log), no error, the same answers as with 1.8.0 | NOT RUN |
| AS8 | Select two objects yourself, run AS1, then type SELECT and P (previous) | Note what is selected before and after, with the plug-in and over COM; Pass: the read does not leave AutoCAD's own selection or "previous" set different from what COM leaves | NOT RUN |
| AS9 | Start LINE and leave it waiting for a point; run AS1 | The read answers, or gives the busy answer naming LINE; no error box; LINE is still waiting | NOT RUN |
| AS10 | The AS1 drawing: `autocad_drawing_report()`, then the same over COM (#193) | The log shows `operation count_entities`; `model_space` (`total`, `by_type`, key order too) is the same both ways, and counts model space only (not the sheets' title blocks) | NOT RUN |
| AS11 | A drawing with more than 50,000 objects in model space: `autocad_drawing_report()` both ways, timed | The same `total`, `by_type` and "Only the first 50,000" note both ways; write both times in the result | NOT RUN |

## Group AU - Block counts the plug-in reads in one go: count_blocks and list_blocks (AutoCAD 2027, this PC)

Added on 2026-11-23 ([D-127](DECISIONS.md), issues #192 and #194). Built and tested offline only
(`tests/test_plugin_block_reads.py` compares the plug-in and COM answers on one fake drawing;
`BlockTallyTests.cs` what the plug-in writes). The plug-in operations `block_references` and
`block_definitions` build for all three targets but have never run. Needs the plug-in rebuilt and
reinstalled from code that has them (plug-ins 1.8.0 and 1.8.1 do not: they are read over COM), and
the server restarted. "Over COM" means the same call to a second server started with `--no-bridge`,
as in Group AS; the plug-in's log shows `operation block_references` / `operation block_definitions`
when the plug-in read it. **Every row below is NOT RUN.**

| Row | Do | Pass looks like | Result |
|---|---|---|---|
| AU1 | A real MEP plan with dynamic valves or diffusers (some changed, so AutoCAD renamed them `*U..`): `autocad_count_blocks()` and `autocad_count_blocks(group_by='name_layer', layer='M-*')`, then the same over COM | The log shows `operation block_references`; `total` and `rows` are the same text both ways; the `*U` copies count under the block's own name | NOT RUN |
| AU2 | Same drawing: `autocad_count_blocks(group_by='name_properties')` and `group_by='name_visibility'`, both ways | The same rows both ways; a whole-number size shows as `50.0` in both (never `50`), a flip state as `0` or `1`, a list choice as its text | NOT RUN |
| AU3 | A drawing with blocks inside blocks (desks inside a room block): `autocad_count_blocks(include_nested=true)` both ways | The same `total` and rows; the nested desks counted once per placed room, in both | NOT RUN |
| AU4 | `autocad_list_blocks()`, `include_unused=true` and `include_counts=false`, both ways, on a drawing with an xref, a block with attributes and a dynamic block | The log shows `operation block_definitions`; the same text both ways: `instances` by real name, the xref's `path`, `attribute_tags` in order, `dynamic` | NOT RUN |
| AU5 | Plug-in 1.8.1 installed (it has no block reads): run AU1 and AU4 | Both answer over COM (no `operation block_...` line in the log), no error, the same answers as with the new plug-in | NOT RUN |
| AU6 | A drawing with 5,000 or more block references: time `autocad_count_blocks(group_by='name_properties')` and `autocad_list_blocks()` with the plug-in and over COM | Same answers; write both times in the result. Pass: the plug-in is clearly faster | NOT RUN |
| AU7 | A MINSERT, a block placed on a sheet (layout) and an xref: `autocad_count_blocks()` and `autocad_list_blocks()` both ways | Each is counted the same both ways (the sheet's block included in both) | NOT RUN |
| AU8 | Draw a line yourself, run AU1 and AU4, then press Ctrl+Z once | The Ctrl+Z takes away **your line**: the reads left no undo step | NOT RUN |

## Group BD - Tool bugs found by the live-check runner (D-137) (AutoCAD 2027, this PC)

Added on 2026-11-23 ([D-137](DECISIONS.md); issue #218). Built and tested offline only
(`tests/test_preview_extents.py`, `tests/test_tables.py`, `tests/test_attribute_sheet.py`,
`tests/test_drawing_copy.py`, `tests/test_plugin_tools.py`, `tests/test_draw_extra.py`; bridge test
`JobChangesTests.cs`). The last column says which rows have run in AutoCAD. The plug-in changed (the change count): build
and install it, then restart the server. Changes on, Ask to Keep off, the erase question on. A scratch
drawing. **Every row below is NOT RUN.**

| Row | Do | Pass looks like | Result |
|---|---|---|---|
| BD1 | A closed outline about 3000 x 2400 and a tile .dwg **not yet attached**: `autocad_super_hatch(boundary=<it>, xref="<the .dwg>", spacing=[20, 20])` (too many tiles), **not** a dry run | REFUSED naming the tile count and the limit; **no** Heron erase box opens in AutoCAD (before this, the xref detached on the refusal counted as an erased object); External References does not list the .dwg; `addin-*.log` shows no erase asked for that job | NOT RUN |
| BD2 | `autocad_create_layer(name="LC-BD2")`, then in a second call `autocad_purge` (or `autocad_delete_layer`) of LC-BD2 | The second call still raises the erase box about the layer: a layer made in an **earlier** job is an erase as before. Choose Keep them erased | NOT RUN |
| BD3 | In `autocad_set_3d_view(direction="sw_iso")`: `autocad_preview(area="window", corner1=[0,0], corner2=[5000,4000], detail=2)`; then again in a plan view of the world UCS | In the iso view: one picture, `detail_skipped` names the plan view, no close-ups. In plan: the window and four close-ups, as AM rows | NOT RUN |
| BD4 | In Excel on a PC whose list separator is `;` (or a CSV typed by hand: `TAG;FLOW;NOTE`, then `F-01;2,5;"kitchen; roof"`): save as CSV, then `autocad_table_from_excel(path=<it>, position=[0,0])` | Three columns, not one: F-01, 2,5 and kitchen; roof in their own cells; the comma in 2,5 kept as typed | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): a CSV typed with ';' as its separator came in as 3 columns, not one. What is in each cell (F-01, 2,5 with its comma, 'kitchen; roof') was not read back |
| BD5 | The AC14 drawings: `autocad_copy_from_drawing(source='pump-room', handles=[<a layer's handle in pump-room.dwg, from autocad_list_layers>], base_point=[0,0])`; then with the skid's handle, `dry_run=true` | The first is refused: the handle is "not a drawn object" (named with its type), nothing copied. The dry run lists `source_objects` with the skid's type (AcDbBlockReference) and layer | NOT RUN |
| BD6 | `autocad_super_hatch(boundary=<it>, block=<a tile block>, layer="L\|PAVE")`, then with a real line break in the layer name | Each refused at once naming the layer name; nothing is made and no layer appears | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): both refused naming the layer name (The layer name 'L/PAVE' contains /, which AutoCAD does not allow. Avoid < > / \ " : ; ? *  / The layer name holds a line break, which cannot be typed into AutoCAD's command line. Take); no object made and no layer added |

## Group BF - Names refuse control characters (D-139) (AutoCAD 2027, this PC)

Added on 2026-11-23 ([D-139](DECISIONS.md); issue #249). Built and tested offline only
(`tests/test_offline.py` `TestNameValidation`). The last column says which rows have run in AutoCAD. Server only (restart
the server). Changes on. Use a scratch drawing. **Every row below is NOT RUN.**

| Row | Do | Pass looks like | Result |
|---|---|---|---|
| BF1 | `autocad_create_layer(name="A\nB")` (a real line break), then with a real tab and a real Esc | Each is refused at once: "The layer name holds a line break (a tab, an Esc character), which cannot be typed into AutoCAD's command line ... Nothing was typed."; no layer is made | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): a line break, a tab and an Esc in a layer name were each refused at once ('The layer name holds ... Nothing was typed'); no layer made |
| BF2 | `autocad_create_layer(name="A-WALL")`, then `autocad_create_styles` with a text style named `TXT-1` | Both made as before | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): a layer and a text style with ordinary names (LC-BF2-A-WALL, LC-BF2-TXT-1) were made as before |

## Group BB - Lengths and texts the plug-in reads in one go: total_length, measure, count_text, find_text (D-134) (AutoCAD 2027, this PC)

Added on 2026-11-23 ([D-134](DECISIONS.md), issues #195 and #197). Built and tested offline only
(`tests/test_plugin_length_text_reads.py` compares the plug-in and COM answers on one fake drawing;
`EntityFactsTests.cs` what the plug-in writes). The plug-in operations `entity_lengths` and
`entity_texts` have never run. Needs the plug-in rebuilt and reinstalled from code that has them
(plug-ins 1.8.0 and 1.8.1 do not: they are read over COM), and the server restarted. "Both ways" means
the same call to a second server started with `--no-bridge`, as in Groups AS and AU; the plug-in's log
shows `operation entity_lengths` / `operation entity_texts` when the plug-in read it. "The same text"
means the two answers compared character by character. **Every row below is NOT RUN.**

| Row | Do | Pass looks like | Result |
|---|---|---|---|
| BB1 | A real MEP plan: `autocad_total_length(layer='M-*')`, `group_by='type'` and `group_by='none'`, both ways | The log shows `operation entity_lengths`; the same text both ways, every length and area **to the last digit** | NOT RUN |
| BB2 | A drawing with a line, an open and a closed polyline, an old-style 2D polyline, an open and a closed 3D polyline, an arc and a circle: `autocad_total_length(group_by='type')` both ways | The same text; the closed 3D polyline has no area in either (COM has no Area for it), the circle's area is in both, the open polyline's area in neither | NOT RUN |
| BB3 | A spline (fit-point and control-point, one rational), a full ellipse and an elliptical arc: `autocad_total_length(group_by='type')` both ways | The same text to the last digit (both measured by the server from the definition); the full ellipse has no area in either | NOT RUN |
| BB4 | A layer holding lines, a circle, an open polyline, an arc, an ellipse, a hatch, text and a block: `autocad_measure(layer=...)` both ways | The same text: `total_length` (no circumference), `total_area` (the open polyline, arc, ellipse and hatch areas in), `counted_length`, `counted_area`, `by_type` in the same order | NOT RUN |
| BB5 | A layer with a surface, a mesh or another class D-134's table does not list: `autocad_measure(layer=...)` with the plug-in | No `operation entity_lengths` answer is used (the log shows the call, the tool reads over COM): the same answer as `--no-bridge` | NOT RUN |
| BB6 | A plan with left- and centre-justified text, mtext with formatting (bold, a font, `\P` line breaks, stacked fractions, a field) and blocks with attributes, one a changed dynamic block: `autocad_find_text(query=...)` for a word in each, both ways, also with `limit=1` and `include_attributes=false` | The log shows `operation entity_texts`; the same text both ways: mtext with its codes, positions (the centred text's too: COM's InsertionPoint against .NET's Position), the `*U` block name, the same first match under `limit=1` | NOT RUN |
| BB7 | Same plan: `autocad_count_text()`, `source='attributes', tag='SIZE'`, `pattern='^DN'`, `normalise=false`, `sum_numeric=true`, both ways | The same text both ways, `sum` included | NOT RUN |
| BB8 | A block with a multiline attribute and one with a constant attribute: `autocad_count_text(source='attributes')` with the plug-in; then check over COM what `GetAttributes` gives for each | With the plug-in the tool reads over COM (D-134 does not trust these yet): the same answer as `--no-bridge`. Write down whether COM's TextString of the multiline attribute matches its .NET `TextString`, and whether a constant attribute is in `GetAttributes` | NOT RUN |
| BB9 | A block whose attribute definitions were deleted from the block after insert (the attributes stay on the reference): `autocad_count_text(source='attributes')` both ways | The same text: COM's `HasAttributes` agrees with the attributes the plug-in found | NOT RUN |
| BB10 | Plug-in 1.8.1 installed (no length or text reads): BB1, BB4, BB6 and BB7, then on a plan with 20,000 texts and 20,000 curves time `autocad_find_text(query='zzz')` and `autocad_total_length()` with the new plug-in and over COM; then draw a line yourself, run them all, press Ctrl+Z once | 1.8.1 answers over COM with no error and the same text; the new plug-in is clearly faster (write both times); the Ctrl+Z takes away **your line** | NOT RUN |

## Group BE - Block attributes the plug-in reads in one go: extract, export sheet, set, apply sheet (D-138) (AutoCAD 2027, this PC)

Added on 2026-11-23 ([D-138](DECISIONS.md), issue #198). Built and tested offline only
(`tests/test_plugin_attribute_reads.py` compares the plug-in and COM answers on one fake drawing;
`BlockAttributeFactsTests.cs` what the plug-in writes). The plug-in operation `block_attributes` has
never run. Needs the plug-in rebuilt and reinstalled from code that has it (plug-ins 1.8.0 and 1.8.1
do not: they are read over COM), and the server restarted. "Both ways" means the same call to a second
server started with `--no-bridge`, as in Groups AS, AU and BB; the plug-in's log shows
`operation block_attributes` when the plug-in read it. "The same text" means the two answers compared
character by character. Work on a copy of the drawing for the writing rows. **Every row below is NOT RUN.**

| Row | Do | Pass looks like | Result |
|---|---|---|---|
| BE1 | A real drawing with title blocks on several layouts and tagged equipment in model space: `autocad_extract_attributes()`, then `output='csv'`, both ways | The log shows `operation block_attributes`; the same text both ways, rows in the same order, insertion points to the last digit | NOT RUN |
| BE2 | Same drawing, with a changed dynamic block (a `*U` copy) and a block whose name has lower-case letters: `autocad_extract_attributes(block_name=...)` with the name in another case, and `layer='E-*'`, both ways | The same text; the dynamic block listed under its real name in both | NOT RUN |
| BE3 | The drawing saved: `autocad_export_attribute_sheet()` both ways | Two workbooks with the same rows on 'Attributes' and 'As exported'; each title block's Layout column names its own sheet, model space blocks say `Model` | NOT RUN |
| BE4 | `autocad_set_attributes(values={'REV': 'B'}, block_name=<the title block>, dry_run=true)`, then without `dry_run`, with the plug-in; the same on a second copy with `--no-bridge` | The log shows `operation block_attributes`; the same text both ways; the dry run changes nothing; the write lands on every sheet and one Ctrl+Z takes all of it back | NOT RUN |
| BE5 | Edit two cells of BE3's workbook in Excel and save: `autocad_apply_attribute_sheet(path=..., dry_run=true)`, then without, both ways (each on its own copy) | The same text both ways; only the two edited cells written, one undo step | NOT RUN |
| BE6 | A block with a multiline attribute and one with a constant attribute: `autocad_extract_attributes()` with the plug-in, then `block_name=` a third block | First: the tool reads over COM (the log shows the call, the answer matches `--no-bridge`). Second: the plug-in's answer is used. Write down whether COM's `GetAttributes` lists the constant attribute and what its `TextString` gives for the multiline one | NOT RUN |
| BE7 | A block whose definition holds only constant attribute definitions, and one whose attribute definitions were deleted after it was inserted (no ATTSYNC): `autocad_extract_attributes()` with the plug-in | The tool reads over COM, the same answer as `--no-bridge`. Write down what COM's `HasAttributes` says for each: does it follow the definition or the attributes on the reference? | NOT RUN |
| BE8 | A block with an invisible attribute: `autocad_extract_attributes()` and `autocad_export_attribute_sheet()` both ways | The invisible attribute is listed both ways, with its value | NOT RUN |
| BE9 | Plug-in 1.8.1 installed (no `block_attributes`): BE1 and BE4; then on a plan with 2,000 tagged blocks time `autocad_extract_attributes()` with the new plug-in and over COM; then draw a line yourself, run BE1, press Ctrl+Z once | 1.8.1 answers over COM with no error and the same text; the new plug-in is clearly faster (write both times); the Ctrl+Z takes away **your line**: the read left no undo step | NOT RUN |
| BE10 | A title block whose attributes hold fields (a sheet number, a date, the file name): `autocad_extract_attributes(block_name=...)` both ways, then `autocad_set_attributes(values={'REV': 'B'}, dry_run=true)` both ways | The same text both ways: .NET's `TextString` of a field attribute matches COM's (the field's shown value), so no field is planned as a change it is not | NOT RUN |

## Group BK - Attribute writes made by the plug-in in one transaction: set attributes, apply sheet (D-148) (AutoCAD 2027, this PC)

Added on 2026-11-23 ([D-148](DECISIONS.md), issue #200). Built and tested offline only
(`tests/test_plugin_attribute_writes.py` runs both tools both ways over one fake drawing and compares the
answers and the attributes left; `AttributeWritesTests.cs` what the plug-in reads and answers). The
plug-in operation `write_attributes` has never run. Needs the plug-in rebuilt and reinstalled from code
that has it (plug-ins 1.8.0 and 1.8.1 do not: the writes go over COM), and the server restarted. "Both
ways" means the same call on a second copy of the drawing to a second server started with
`--no-bridge`; the plug-in's log shows `operation write_attributes`. Work on copies of a real drawing.
**Every row below is NOT RUN.**

| Row | Do | Pass looks like | Result |
|---|---|---|---|
| BK1 | Title blocks on several sheets: `autocad_set_attributes(values={'REV': 'B'}, block_name=<the title block>)` both ways | The log shows `operation write_attributes`; the same text both ways; every sheet's REV is B; one Ctrl+Z takes all of it back | NOT RUN |
| BK2 | The same with Ask to Keep on, both ways | Keep or Discard asks once; write down the count of changed objects both ways (the plug-in's transaction and COM's writes may count the block references differently); Discard takes every cell back | NOT RUN |
| BK3 | Export a sheet (`autocad_export_attribute_sheet`), edit two cells and blank a third in Excel, save: `autocad_apply_attribute_sheet(path=...)` both ways | The same text both ways: only the two edited cells written (D-69), the blank one left; one undo step | NOT RUN |
| BK4 | A title block whose REV attribute is centred or right-aligned: BK1 with a longer value | The new text sits on the same alignment point both ways (the plug-in's `AdjustAlignment` as COM's TextString) | NOT RUN |
| BK5 | A title block whose attribute holds a field (the file name): `autocad_set_attributes` on that tag with the plug-in | The plug-in refuses it as a field and the cells are written over COM (the log shows both); write down what COM's write did to the field | NOT RUN |
| BK6 | A sheet edited on a copy where one block's layer is then locked: `autocad_apply_attribute_sheet(path=...)` with the plug-in, then `--no-bridge` | With the plug-in: the answer says that block would not take the cell and "Nothing was changed"; no attribute changed, no undo step. Over COM: that cell under `failed`, the rest written | NOT RUN |
| BK7 | Plug-in 1.8.1 installed (no `write_attributes`): BK1 and BK3; then on a plan with 2,000 tagged blocks time a 2,000-cell `autocad_set_attributes` with the new plug-in and over COM | 1.8.1 answers over COM with no error and the same text; the new plug-in is clearly faster (write both times) | NOT RUN |

## Group BJ - The layer merge read and made by the plug-in: one transaction, all or none (D-147) (AutoCAD 2027, this PC)

Added on 2026-11-23 ([D-147](DECISIONS.md), issue #199). Built and tested offline only
(`tests/test_plugin_merge_layers.py` runs the merge both ways over one fake drawing and compares the
answers and the drawings left; `LayerMergeTests.cs` what the plug-in reads and writes). The plug-in
operations `layer_objects` and `merge_layers` have never run. Needs the plug-in rebuilt and reinstalled
from code that has them (plug-ins 1.8.0 and 1.8.1 do not: the merge goes over COM), and the server
restarted. "Both ways" means the same call on a second copy of the drawing to a second server started
with `--no-bridge`; the plug-in's log shows `operation layer_objects` and `operation merge_layers`. Work
on copies of a real drawing. **Every row below is NOT RUN.**

| Row | Do | Pass looks like | Result |
|---|---|---|---|
| BJ1 | A real drawing with two layers to merge, holding objects in model space, on a sheet, inside block definitions and as block attributes, one of them locked and current: `autocad_merge_layers(layers=[...], into=...)` (no `confirm`) both ways | The log shows `operation layer_objects`; the same text both ways, the same counts per layer and place | NOT RUN |
| BJ2 | The same with `confirm=true`, Ask to Keep on, both ways | The log shows `operation merge_layers`; the same text both ways; every object on the new layer, the old layers gone, the new layer current. Keep or Discard asks once and counts the same number of changed objects both ways (write both); Discard takes all of it back, the layers too | NOT RUN |
| BJ3 | Merge again on a fresh copy and press Ctrl+Z once | One Ctrl+Z puts every object back on its old layer, the old layers back (the locked one locked) and the old current layer current | NOT RUN |
| BJ4 | An old layer frozen in a sheet's viewport only (VP Freeze), and one named in a layer filter: merge both ways | Write down which layers each way removes and which it keeps: the plug-in asks AutoCAD's purge, COM tries Delete; a kept one is locked again if it was | NOT RUN |
| BJ5 | An object AutoCAD will not move (a proxy object from another application on an old layer, if one can be had): merge with the plug-in, then `--no-bridge` | With the plug-in: the answer says that object would not move and "Nothing was changed"; nothing in the drawing moved, no undo step. Over COM: the object is under `failed`, its layer kept, the rest moved | NOT RUN |
| BJ6 | A block whose attribute definitions were deleted after it was inserted (no ATTSYNC), an attribute on an old layer: merge (no `confirm`) with the plug-in | The read goes to COM (the log shows `layer_objects`, the answer matches `--no-bridge`); write down whether COM's read listed that attribute | NOT RUN |
| BJ7 | Plug-in 1.8.1 installed (no `layer_objects` or `merge_layers`): BJ1 and BJ2; then on a plan with 50 block definitions and 20,000 objects on the old layers, time BJ2 with the new plug-in and over COM | 1.8.1 answers over COM with no error and the same text; the new plug-in is clearly faster (write both times) | NOT RUN |

## Group BI - The standards check's object facts the plug-in reads in one go (D-145) (AutoCAD 2027, this PC)

Added on 2026-11-23 ([D-145](DECISIONS.md), issue #196). Built and tested offline only
(`tests/test_plugin_standards_reads.py` compares the plug-in and COM answers on one fake drawing;
`PropertyFactsTests.cs` what the plug-in writes). The plug-in operation `entity_properties` has never
run. Needs the plug-in rebuilt and reinstalled from code that has it (plug-ins 1.8.0 and 1.8.1 do not:
they are read over COM), and the server restarted. "Both ways" means the same call to a second server
started with `--no-bridge`, as in Groups AS, AU, BB and BE; the plug-in's log shows
`operation entity_properties` when the plug-in read it. "The same text" means the two answers compared
character by character. **Every row below is NOT RUN.**

| Row | Do | Pass looks like | Result |
|---|---|---|---|
| BI1 | A real MEP plan with objects on layer 0, colour and linetype overrides, objects on a sheet and in model space: `autocad_check_standards(rules={'forbid_entities_on_layer_0': true, 'require_bylayer_color': true, 'require_bylayer_linetype': true})` both ways | The log shows `operation entity_properties`; the same text both ways, findings in the same order with the same colour numbers and linetype names | NOT RUN |
| BI2 | One line with a true colour (RGB) and one with a colour-book colour: `autocad_check_standards(rules={'require_bylayer_color': true})`, then `rules={'forbid_entities_on_layer_0': true}`, with the plug-in | First: the check reads over COM (the log shows the call, the answer matches `--no-bridge`). Second: the plug-in's answer is used. Write down what COM's `Color` gives for each of the two lines | NOT RUN |
| BI3 | One of each dimension kind (rotated, aligned, angular, radial, diameter, arc length, ordinate), some drawn on top of each other: `autocad_check_standards(rules={'forbid_overlapping_dimensions': true})` both ways | The same overlaps both ways: .NET's `GeometricExtents` gives each dimension the box COM's `GetBoundingBox` gives | NOT RUN |
| BI4 | The plan of BI1 with more than 50 objects: `autocad_check_standards(rules=..., max_entities=50)` both ways | The same text: "Only the first 50 objects were read", `passed` null, the same 50 objects checked | NOT RUN |
| BI5 | Plug-in 1.8.1 installed (no `entity_properties`): BI1; then on a plan of 20,000 objects time BI1 with the new plug-in and over COM; then draw a line yourself, run BI1, press Ctrl+Z once | 1.8.1 answers over COM with no error and the same text; the new plug-in is clearly faster (write both times); the Ctrl+Z takes away **your line**: the read left no undo step | NOT RUN |

## Group AO - PDF Import: a PDF page as lines (AutoCAD 2027, this PC)

Added on 2026-11-21 ([D-106](DECISIONS.md); issue #113). Built and tested offline only
(`tests/test_pdf_import.py`). Server only, no plug-in change: restart the server after pulling.
The six questions and the three variables were read from Autodesk's help **through a search**
(the help site could not be opened from the session that wrote this): AO1 and AO2 prove them.
Use a PDF printed from AutoCAD (two pages, a few lines and some TrueType text) and a scanned
one-page PDF. `autocad_status` first. After each row press **Ctrl+Z once** and check the drawing
is back as it was (one undo step). **Every row below is NOT RUN.**

| Row | Do | Pass looks like | Result |
|---|---|---|---|
| AO1 | Before anything else, type `-PDFIMPORT` by hand with FILEDIA 0 and choose File, and write down every prompt it shows, in order, up to the end; then the same on a **one-page** PDF | Exactly: underlay or [File] / file name / page number / insertion point / scale factor / rotation, and nothing after. If the one-page PDF skips the page prompt, or any prompt differs, this row is **FAIL**: write the prompts here; the fix is in `acad/pdf_import.py` (`command_form`) | NOT RUN |
| AO2 | `(getvar "PDFIMPORTFILTER")`, `(getvar "PDFIMPORTMODE")` before; then `autocad_import_pdf(path=<two-page PDF>, page=2, insertion=[1000,1000], scale=1, layer='M-PDF')` | Page 2 comes in at 1000,1000 on M-PDF (lines, text as MTEXT or TEXT, fills as hatches), `imported`, `by_type` and `box` match what is seen; afterwards both variables, FILEDIA, OSMODE, AUNITS, ANGBASE and ANGDIR are what they were; `Command:` is free; one Ctrl+Z takes all of it away, M-PDF too | NOT RUN |
| AO3 | Same PDF, `what=['lines']`, then `what=['text']` | First: no text, no hatches; second: only text | NOT RUN |
| AO4 | `autocad_import_pdf` with `page=3` on the two-page PDF | Refused before AutoCAD is asked ("has 2 pages"); nothing sent | NOT RUN |
| AO5 | Tick **Import as block** in the PDF Import dialog once (PDFIMPORTMODE then has bit 1), cancel it; run AO2 again | The page comes in as loose objects, not one block, `"release": 2027`; afterwards PDFIMPORTMODE is what it was, bit 1 still on | NOT RUN |
| AO6 | The scanned one-page PDF | Nothing comes in (or only what AutoCAD makes of the picture: nothing, since pictures are left out); the answer says it is most likely a scan; `Command:` is free | NOT RUN |
| AO7 | A UCS turned 30 degrees (`autocad_set_ucs`), `autocad_import_pdf(insertion=[0,5000], rotation=0)` (world) | The page's lower-left corner is at world 0,5000 and its bottom edge runs along world X, not the UCS X | NOT RUN |
| AO8 | `autocad_import_pdf` on a PDF whose name and folder have spaces and an Arabic or accented letter | It comes in; the path is not cut at the space | NOT RUN |
| AO9 | Scale: import a 1:100 A1 PDF of a mm drawing at `scale=1`, measure one known dimension with `autocad_measure`, work out the scale that makes it true, import again with it | Write the scale that was right here (it says how AutoCAD sizes a page at 1), so the tool's help can say it plainly | NOT RUN |
| AO10 | On AutoCAD 2025 or 2026, and on 2021-2024: AO1 and AO2 | Same prompts and result | NO MACHINE |

## Group AP - The smaller draw gaps: construction line and ray, region, donut, divide / measure (AutoCAD 2027, this PC)

Added on 2026-11-21 ([D-108](DECISIONS.md); issues #173, #174, #177, #181, part 1 of #119). Built and
tested offline only (`tests/test_draw_extra.py`). Server only, no plug-in change: restart the server
after pulling. Scratch drawing, `autocad_status` first. After each row press **Ctrl+Z once** and
check the drawing is back as it was (one undo step). The COM calls and the DIVIDE / MEASURE rules
were not checked against Autodesk's reference (D-108); each row compares with AutoCAD's own command.
**Every row below is NOT RUN.**

| Row | Do | Pass looks like | Result |
|---|---|---|---|
| AP1 | `autocad_add_construction_line(base=[1000,1000], angle=90)`; then `kind='ray'`, `base=[0,0]`, `through=[300,400]`; then the same in paper space with a sheet tab active (`space='paper'`) | A vertical XLINE through 1000,1000 (LIST says Xline, base point 1000,1000, unit direction 0,1); a RAY from 0,0 towards 300,400 only; the paper one on the sheet. `verified: true` each | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): an xline through 1000,1000 with direction 0,1,0 and a ray from 0,0 towards 300,400 (0.6,0.8), both read back and verified. Not tried: the paper-space one (it needs a sheet tab made active by hand), LIST beside it, and the one Ctrl+Z |
| AP2 | A closed polyline 1000 x 500: `autocad_add_region(handles=[it])` | One region (LIST says Region), area 500000, perimeter 3000, centroid 500,250 (MASSPROP agrees); **the polyline is still there** (record it: does COM's AddRegion keep the outline, whatever DELOBJ says?) | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): one region, area 500000, perimeter 3000, centroid 500,250, read back; the polyline is still there with DELOBJ 3. MASSPROP was not compared |
| AP3 | Four lines meeting end to end in a square, plus a circle elsewhere: `autocad_add_region(handles=[all five], erase_outlines=true)` | Two regions; the four lines and the circle erased after the modeller chooses Keep the change (the whole-change question, D-140); one Ctrl+Z brings them back and takes the regions away. Then add one loose open line to the handles: **record whether AddRegion ignores it** (Heron erases every outline given, so it goes too). An outline on a locked layer with erase_outlines: refused before any region is made | NOT RUN |
| AP4 | An open polyline; then a text: `autocad_add_region` on each | The polyline: refused with "no region" and AutoCAD's own words, nothing made; the text: refused before AutoCAD is asked | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): the open polyline refused 'made no region' with AutoCAD's own words; the text refused as a text; nothing made |
| AP5 | `autocad_add_donut(centers=[[0,0],[500,0]], outside_diameter=150, inside_diameter=100)`; then `outside_diameter=30` (a dot) at 1000,0. Beside them, AutoCAD's own DONUT with the same sizes | Rings and a dot that look the same as DONUT's (LIST of each: closed polyline, 2 vertices, constant width 25 and 15); with FILLMODE 0 the answer has the note and they show as outlines | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): two rings and a dot: closed polylines of 2 vertices, a full circle round, widths 25 and 15, read back; with FILLMODE set to 0 the answer had the note (FILLMODE put back to 1). Not tried: AutoCAD's own DONUT beside them, and how they look on screen |
| AP6 | A line 0,0 to 1000,0: `autocad_divide_curve(segments=4)`; then AutoCAD's own DIVIDE 4 on a copy | Points at 250, 500, 750 (none on the ends), the same as DIVIDE's; with PDMODE 0 the answer has the point-style note | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): 3 points at 250, 500, 750, none on the ends, read back; PDMODE 0 and the note given. AutoCAD's own DIVIDE was not compared |
| AP7 | A circle r=100 at 0,0 and a closed rectangle: `autocad_divide_curve(segments=4)` on each; compare DIVIDE 4 on copies | The circle: 4 points at 0, 90, 180, 270 degrees (100,0 first); the rectangle: 4 points, the first on its first vertex. **Record whether DIVIDE on a closed object also puts N points with one on the start**, and where DIVIDE starts on a circle | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): the circle: 4 points at 0, 90, 180, 270 degrees, 100,0 first; the rectangle: 4 points, the first on its first vertex, read back. Not recorded: where AutoCAD's own DIVIDE starts (not compared) |
| AP8 | A line 0,0 to 1000,0: `autocad_divide_curve(interval=300)`, then `interval=250`, then `interval=300, from_end=true`; compare MEASURE 300 and 250 picked near the start, and 300 near the end | 300, 600, 900 (left_at_end 100); 250, 500, 750 (left_at_end 0, no point on the end); 700, 400, 100. **Record whether MEASURE puts a point exactly on the end at 250** | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): 300: 300, 600, 900 (left 100); 250: 250, 500, 750 (left 0, none on the end); 300 from the end: 700, 400, 100 - all read back. AutoCAD's own MEASURE was not compared, so whether it puts a point on the end at 250 is not recorded |
| AP9 | An L-shaped polyline at elevation 2700 (0,0 -> 600,0 -> 600,600), a block SUPPORT with an arrow along +X: `autocad_divide_curve(interval=500, block_name='SUPPORT', layer='M-SUPPORT')`; then MEASURE Block SUPPORT aligned on a copy | Two supports at 500,0 and 600,400, z 2700, turned 0 and 90 degrees, on M-SUPPORT, matching MEASURE's. With `from_end=true`: record whether MEASURE turns blocks the other way when counted from the far end | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): two supports at 500,0 at 0, 600,400 at 90 degrees, z 2700, on LC-AP9-M-SUPPORT; from the end 600,100 at 90, 200,0 at 0 degrees (Heron does not turn them round). AutoCAD's own MEASURE Block was not compared, so whether it turns blocks round from the far end is not recorded |
| AP10 | A line drawn in a UCS tilted out of plan, and a line sloping in Z: `autocad_divide_curve(segments=2)` on each; a polyline in paper space on a sheet | The first two refused plainly, nothing placed; the paper-space one gets its points on that sheet | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): both refused, nothing placed: '2EE is a line that slopes in Z (from 0 to 500). Divide and measure wor...'. Not tried: a line along the tilted UCS's own X axis (flat in world, so Heron would mark it: it reads a line's ends, not its normal), and the paper-space polyline (it needs a sheet tab made active by hand) |
| AP11 | AutoCAD 2025 / 2026 and 2021-2024 builds: AP1, AP2, AP5, AP6 | As in AutoCAD 2027 | NO MACHINE |

## Group AQ - Associative and path arrays, tiled viewports, hyperlinks, DWF, geographic location (AutoCAD 2027, this PC)

Added on 2026-11-21 ([D-110](DECISIONS.md), [D-111](DECISIONS.md); issues #175, #176, #178, #179,
#180, part 2 of #119). Built and tested offline only (`tests/test_ribbon_gaps_part2.py`,
`tests/test_export.py`, `Bridge.Tests/ArrayPlanTests.cs`, `GeoPlaceTests.cs`). **New plug-in
operations** (`associative_array`, `geo_location`, `set_geo_location`): build and install the
plug-in, restart the server. Scratch drawing in millimetres, `autocad_status` first. After each
change row press **Ctrl+Z once** and check the drawing is back as it was. The .NET names were read
from Autodesk's reference DLLs and the COM numbers from Autodesk's interop DLL; what they *mean*
(an array's base point and angles, a geo location's reference point) was not, so each row compares
with AutoCAD's own command. AQ15-AQ17 were added on 2026-11-23 ([D-143](DECISIONS.md), #258, #80;
`Bridge.Tests/OperationTransactionTests.cs`): a plug-in change, so build and install the plug-in first.
**Every row below is NOT RUN.**

| Row | Do | Pass looks like | Result |
|---|---|---|---|
| AQ1 | A line 0,0 to 9000,0 and a block HANGER at 0,0: `autocad_associative_array(handles=[HANGER], pattern='path', path=the line, spacing=1500)` | One array object (LIST says an associative array / ARRAY); 7 hangers at 0, 1500 ... 9000, each turned along the line; `associative: true`, `items: 7`. Click it: the ARRAY contextual tab opens; stretch the line to 12000: the hangers follow (Measure keeps 1500). One Ctrl+Z: back to the line and one loose hanger | NOT RUN |
| AQ2 | An arc and a polyline with a bend: `pattern='path', count=5` on each, then `align_items=false` | 5 items spread end to end (first and last on the ends), turned with the path; without align, all square. **Record if any answer was refused "somewhere other than asked"**, and what ARRAYPATH puts at the same counts | NOT RUN |
| AQ3 | A 600 x 600 diffuser block: `pattern='rectangular', rows=3, columns=4, row_spacing=1200, column_spacing=1200` | 12 diffusers, the original where it was, the grid growing up and to the right; ARRAYEDIT changes the count and the grid follows. Negative spacings build down and left | NOT RUN |
| AQ4 | A circle r=20 at 100,0: `pattern='polar', count=8, center=[0,0]`; then `fill_angle=90, count=3`; then `rotate_items=false` | 8 circles evenly round 0,0 at radius 100, the first where the original is; then 3 over a quarter (0, 45, 90 degrees). **Record whether AutoCAD read the angles as degrees** (a refusal "somewhere other than asked" means it did not) and whether the centre came out at 0,0 | NOT RUN |
| AQ5 | A line in model space and one on a layout as the objects; a path that is one of the objects; 9 items at 1500 on a 10 m line | Refused plainly before anything is made: "different spaces", "cannot also be one of the objects", "at most 7 fit" | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): refused 'different spaces', 'cannot also be one of the objects' and 'at most 7 fit', each 'Nothing was changed'; model space stayed at 3 objects. The one on a layout was drawn there, not picked by hand |
| AQ6 | `autocad_tiled_viewports(layout='two_vertical')`, then `'four'`, `'three_right'`, then `'one'`; then no layout | Two side by side, four in a 2 x 2, three with the big one on the right, then one; each starts from the view that was on screen; `arrangement` matches each time, no warning. **Record AutoCAD's own words** for acViewport2Vertical (side by side?) and acViewport3Right. VPORTS > Named shows "Heron" | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): two_vertical (acViewport2Vertical) came back side by side (0,0-0.5,1; 0.5,0-1,1); four two by two; three_right (acViewport3Right) with the big one on the right (0,0.5-0.5,1; 0.5,0-1,1; 0,0-0.5,0.5); then one, read again with no layout; no warning, the view copied each time; 'Heron' is in the viewport table. Whether each tile shows the view that was on screen was not looked at |
| AQ7 | On a layout tab: `autocad_tiled_viewports(layout='two_vertical')` | Refused, "switch to the Model tab", pointing at autocad_add_viewport; nothing changed. The Changes padlock off makes no difference on the Model tab (a View tool) | NOT RUN |
| AQ8 | A block on the drawing: `autocad_hyperlinks(handles=[it], url='C:\\Temp\\test.pdf', description='Data sheet')`; hover, then Ctrl+click | The hover shows "Data sheet"; Ctrl+click opens the PDF; HYPERLINK on the object shows the same address. Then `url='https://www.autodesk.com'`: the old link is replaced, one link only. One Ctrl+Z takes it back | NOT RUN |
| AQ9 | `autocad_list_hyperlinks()` with three linked objects and many without; then `action='remove'` on one; then list again | Exactly the three, with their links (the PE_URL selection works); after remove, two. An object on a locked layer: in `failed`, the rest done | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): the whole-drawing listing (PE_URL) found exactly the three new links of six lines (0 linked before), with their addresses; after remove, two; the locked-layer line in failed ('On locked layer (source: AutoCAD.Application)'), the other done and read back |
| AQ10 | A sheet with a title block: `autocad_export(path='C:\\Temp\\sheet.dwf', area='layout', scale='1:1')`, Publish padlock on; then with it off | A .dwf that opens in Autodesk Viewer / Design Review and looks like the PDF of the same sheet; the layout's page setup unchanged afterwards (PAGESETUP). Padlock off: refused | NOT RUN |
| AQ11 | Drawing units mm. `autocad_geo_location(latitude=25.29, longitude=51.53, point=[0,0], north_angle=12)` | `located: true`, `reference_form` grid; `coordinate_system` UTM84-39N; GEOGRAPHICLOCATION shows the marker at Doha, north 12 degrees to the right of up; `autocad_get_geo_location` reads 25.29, 51.53 and `agrees: true`; LATITUDE / LONGITUDE read 25.29 / 51.53. GEOMAP AERIAL (signed in): the map sits under the drawing at the right size (a 10 m line is 10 m on the map) | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): located, reference_form 'grid', system UTM84-39N; read back at 25.29, 51.53, point 0,0, north 12 degrees, agrees true; LATITUDE / LONGITUDE 25.29 / 51.53. Not tried: the GEOGRAPHICLOCATION marker, GEOMAP AERIAL (sign-in) and a 10 m line measured on the map |
| AQ12 | A new drawing never placed: `autocad_geo_location()` with no place; then `autocad_set_sun(latitude=9.93, longitude=76.27)` and `autocad_geo_location(point=[1000,2000])` | First refused, San Francisco named; then the location is Kochi at 1000,2000 and the sun's place did not move (`moved: false`) | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): a new drawing (at San Francisco, not located): refused, San Francisco named, still not located; after set_sun Kochi, located at 9.93, 76.27 with 1000,2000 placed, agrees true, the sun not moved (LATITUDE / LONGITUDE 9.93 / 76.27) |
| AQ13 | INSUNITS 0: `autocad_geo_location(latitude=25.29, longitude=51.53)`; then units mm and `coordinate_system='UTM84-39N'`; then `'NOT-A-SYSTEM'`; then `action='remove'` | No units: refused; UTM84-39N: located at the same place; the unknown code: refused, nothing changed; remove: GEOGRAPHICLOCATION shows no location; one Ctrl+Z brings it back | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): INSUNITS 0 refused 'no units'; mm with UTM84-39N located at 25.29, 51.53 (form grid); 'NOT-A-SYSTEM' refused with the location unchanged; remove left it not located. Not tried: the GEOGRAPHICLOCATION dialog and the one Ctrl+Z that brings it back |
| AQ14 | AutoCAD 2025 / 2026 and 2021-2024 builds: AQ1, AQ4, AQ6, AQ8, AQ11 | As in AutoCAD 2027 | NO MACHINE |
| AQ15 | ([D-143](DECISIONS.md), #258) A drawing in mm with no location: draw a line by hand, then `autocad_geo_location(latitude=25.29, longitude=51.53)`. Press Ctrl+Z once, then once more | `made: true`. The first Ctrl+Z takes the location off (GEOGRAPHICLOCATION shows none; LATITUDE / LONGITUDE back to what they were); the line is still there. The second Ctrl+Z removes the line. **Record if the location needed two Ctrl+Z** | NOT RUN |
| AQ16 | ([D-143](DECISIONS.md), #258) Draw a line with `autocad_draw_line`, then `autocad_tiled_viewports(layout='two_vertical')`; ask "undo your last change" (`autocad_undo_last`), then the palette's Undo on the line's row | The split stays a View job: no padlock asked. Both Undos either remove the line and leave the split, or refuse plainly because a view step came after it; **neither undoes only the split**. Record which. One Ctrl+Z by hand after the split puts back one viewport | NOT RUN |
| AQ17 | ([D-143](DECISIONS.md), #80) Ask to Keep off. Draw a line by hand. Then a plug-in job that has nothing to do and opens no server group: `autocad_update_table_links()` on a drawing with no Excel link. Open the Undo drop-down on the Quick Access toolbar | The plug-in's log says "touched nothing: aborted, no undo step". The list shows the hand-drawn line on top, no blank entry; one Ctrl+Z removes the line. **Record what the list shows on top** | NOT RUN |

## Group AM - A preview of a full sheet: what it covered, and close-ups (AutoCAD 2027, this PC)

Added on 2026-11-21 ([D-102](DECISIONS.md), issue #41). Built and tested offline only
(`tests/test_preview_extents.py`); server change only, no plug-in change. Restart the server first.
Use the A1 automation room SLD from 2026-10-28 (or any A1 sheet at 1:1 with 2.5 mm text). AM1 is
the row that says which cause #41 was. **Every row below is NOT RUN.**

| Row | Do | Pass looks like | Result |
|---|---|---|---|
| AM1 | On the A1 SLD in Model: `autocad_preview()` (extents). Read `plotted`, `pixels`, `smallest_clear_text`, `tip` | Record all four and whether the picture shows the contents. **Tells the causes apart:** `plotted` about 841 x 594 and `smallest_clear_text` above 2.5 = too few pixels (go to AM2); `plotted` much bigger than the frame = something far off (find it with `autocad_get_extents`, ZOOM E; erase it and repeat); `plotted` right, picture shows the sheet full size and yet nothing but the frames = a third cause in AutoCAD's Extents plot itself (record it, the close-ups in AM2 still work round it) | NOT RUN |
| AM2 | `autocad_preview(detail=2)`, then `detail=3` | 5 then 10 pictures: the overview, then the parts top left first, each with its `part` and corners; the 2.5 mm text reads in the detail=3 parts; parts overlap a little at the seams; `detail_smallest_clear_text` smaller than in AM1 | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): 5 then 10 pictures, parts named top left first with corners, overlapping at the seams; the smallest clear text 4.21 for the sheet, 2.31 at detail=2, 1.54 at detail=3. Whether the 2.5 mm text really reads was not looked at |
| AM3 | After AM2: PAGESETUP on Model, and BACKGROUNDPLOT | Page setup as before (plotter, paper, area, scale, rotation); BACKGROUNDPLOT as before; one U in AutoCAD undoes nothing of the previews | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): after 5 pictures the Model page setup is as before (None, ISO_A4_(210.00_x_297.00_MM), plot type 0, rotation 0) and BACKGROUNDPLOT is still 2. The one U was not tried |
| AM4 | Draw a line at 100000,100000, then `autocad_preview()`; erase it, `autocad_preview()` again | First: `plotted` reaches 100000 and the sheet is small in the picture. Second: record whether `plotted` shrank back to the sheet (the regen refreshed the extents) or still reaches 100000 (stale until ZOOM E; then the code should do more) | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): with the line, plotted reached 100010,100000 (100010 wide, smallest clear text 444.0); after erasing it by hand, plotted shrank back to the sheet (the regen refreshed the extents) |
| AM5 | `autocad_preview(width_px=4000)` and `width_px=640` | Record the `size` and `pixels` AutoCAD chose each time: they are the PNG plotter's biggest and smallest sizes, not yet known here | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): width_px=4000: '5K (5120.00 x 2880.00 Pixels)', pixels 5120 x 2880; width_px=640: 'VGA (640.00 x 480.00 Pixels)', pixels 640 x 480 |
| AM6 | `autocad_set_3d_view(direction='sw_iso')`, `autocad_preview(detail=2)`; then `autocad_preview(area='view', detail=2)` | First: one picture and `detail_skipped` naming the plan view. Second: refused, naming area='extents' or 'window'; nothing plotted | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): in sw_iso one picture and detail_skipped: 'No close-ups: the screen is not a plan view of the world UCS. This is the one pi'; area='view' with detail refused: 'detail works with area='extents' or area='window': the current view has no corne' |
| AM7 | D-141 (#41, 2026-11-23). Restart the server. On the A1 SLD in Model: `autocad_preview()` with no `detail`; then `autocad_preview(detail=1)`; then on a small detail drawing (not a sheet) `autocad_preview()` | First: 5 pictures, `detail_added` names the sheet and TEXTSIZE, the 2.5 mm text reads in the four close-ups. Second: one picture and a `tip`. Third: one picture, no `detail_added`. If the first still shows only the frame in the overview, record whether the close-ups show the contents (they are windows, the route that showed everything on 2026-10-28) | NOT RUN |
| AM8 | D-151 (#269, 2026-11-23). Needs the plug-in built from this change; restart the server. In a new drawing with an A1 frame: a line at 100000,100000, erased by hand (ERASE, no ZOOM), then `autocad_preview(detail=1)` | `plotted` is the sheet again, not 100000; `extents_note` says EXTMIN/EXTMAX still reached the erased line and the picture covers what the plug-in measured; the picture shows the sheet full size. With an older plug-in: as AM4 (stale), no error | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): after erasing the far line by hand, plotted reaches 841,594, the sheet; the plug-in's box was used: 'EXTMIN/EXTMAX still reach [6000000.0, 80000.0] to [6100010.0, 180000.0]: AutoCAD shrinks t'. The picture itself was not looked at |
| AM9 | D-154 (#281, 2026-11-23). Needs the plug-in built from this change; restart the server. In a new drawing: `autocad_create_layout(name='LC-AM9', paper_size='A1')`, an 841 x 594 rectangle and a line at 5000,3000 in paper space, the line erased by hand (ERASE, no ZOOM), then `autocad_preview(detail=1)` on the sheet | `plotted` is the sheet (under 1000 both ways), not 5000; `extents_note` names PEXTMIN/PEXTMAX and says the sheet's overall viewport was left out; the picture shows the sheet full size. Also by eye once: a sheet whose name has a dot or a comma (e.g. 'M.101, A') measures the same. With an older plug-in: PEXTMIN/PEXTMAX (stale), no error | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): after erasing the far line by hand on the sheet, plotted reaches [841.0, 594.0]; the plug-in's box was used: 'AutoCAD gave no extents (PEXTMIN/PEXTMAX hold none). The picture covers the objects on the'. The picture itself was not looked at |

## Group AH - 3D for MEP: duct runs, pipe spools, flat views, sections, surfaces, meshes, super hatch tiles (AutoCAD 2027, this PC)

Added on 2026-11-21 ([D-94](DECISIONS.md), [D-95](DECISIONS.md); issues #53, #54, #109, #58,
#57). Built and tested offline only (`tests/test_shapes3d.py`, `tests/test_model_views.py`,
`SectionMathTests.cs`, `RunTests.cs`); the add-in **compiles** for all three AutoCAD builds. AH17-AH21
were added on 2026-11-23 for hidden lines and jogged section lines (#171, [D-152](DECISIONS.md); tested
offline in `ObscuredLinesTests.cs`, `JoggedSectionTests.cs` and `tests/test_model_views.py`). AH1-AH3
are server only (restart the server); the rest need the plug-in built from this change (six new
operations) installed. Changes padlock on, `autocad_status` first, a scratch drawing in mm. After
each row press **Ctrl+Z once** and check the drawing is back as it was. **Every row below is NOT
RUN.**

| Row | Do | Pass looks like | Result |
|---|---|---|---|
| AH1 | `autocad_make_shape(shape="duct_run", settings={"points": [[0,0,3000],[5000,0,3000],[5000,4000,3000],[5000,4000,6000]], "width": 600, "height": 400}, layer="M-DUCT")`, then `autocad_set_3d_view(direction="sw_iso", visual_style="conceptual")` and `autocad_preview` | Five solids on M-DUCT meeting end to end: a level 90° bend (R600) and a bend up (R400), the 600 side level on the first leg; `verified: true`, no warning. `autocad_solid_properties` of the first straight: volume 600 x 400 x 4400 = 1,056,000,000. One Ctrl+Z removes all five | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): 5 solids on M-DUCT, verified, no warning: bends R600 level and R400 up; the first straight 1,056,000,000 = 600 x 400 x 4400, 600 side level; every piece's volume and the straights' boxes read back where the route puts them. SW iso conceptual set (style found Conceptual), then back to plan, 2D wireframe. The picture and one Ctrl+Z were not tried |
| AH2 | `autocad_make_shape(shape="pipe_spool", settings={"points": [[0,0,0],[2000,0,0],[2000,0,1500]], "outside_diameter": 114.3, "wall": 6.02, "flange_diameter": 229, "flange_thickness": 24, "bolt_count": 8, "pitch_diameter": 190.5, "hole_diameter": 19})` | Flange, pipe, elbow, pipe, flange: the flange faces on 0,0,0 and 2000,0,1500; both flanges bored 102.26 and drilled 8 x 19 holes straddling the centrelines; `pipe_cut_lengths` 1804.55 and 1304.55 match DIST across each pipe. Again with `"join": true`: one solid | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): flange, pipe, elbow, pipe, flange: faces on 0,0,0 and 2000,0,1500; pipes cut 1804.55 and 1304.55, measured the same end to end; the flange bored 102.26 with 8 x 19 holes 22.5 degrees off the centrelines; every piece's volume read back. With join: one solid of 8,392,307, the five together. DIST by hand was not used: the boxes were read instead |
| AH3 | Look at the AH1 and AH2 answers' pieces | Write down whether any bend says `revolved_the_other_way` (AutoCAD's revolve sense, not in its reference). Either way every bend must continue the run, not fold back over the straight | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): no bend says revolved_the_other_way (AutoCAD turned each the way first asked); all 3 bends (duct_run bend 1, duct_run bend 3, pipe_spool elbow 2) fill the box that continues the run |
| AH4 | Spool from AH2 (not joined): `autocad_flatten_views(handles=[its five handles], insert_at=[4000, 0], layer="M-SHOP")` | Three blocks FLATSHOT-1-FRONT, -TOP, -RIGHT on M-SHOP; plan above the front and the right view to its right, lined up (the pipe's centreline level across front and right); no hidden lines; the model untouched. Record `laid_flat_from` (expected `plane`). Compare with FLATSHOT done by hand on the same spool | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): FLATSHOT-1-FRONT, FLATSHOT-1-RIGHT, FLATSHOT-1-TOP on M-SHOP; front 2114.5 x 1614.5 at 4000,0, the plan above it and the right view to its right, each one gap (528.625) away and lined up; the spool unchanged and only the 3 views added. laid_flat_from ['plane']. Hidden lines and FLATSHOT by hand were not compared: that is by eye |
| AH5 | Two overlapping boxes: `autocad_flatten_views(views=["front"])` with `join=false`, then `join=true` | Without join the back box's lines show through the front one; with join they are hidden, and the line where the two meet on a flush face is gone | NOT RUN |
| AH6 | The AH1 duct run: `autocad_section_plane(points=[[2500,-1000],[2500,5000]], insert_at=[8000, 0], handles=<the five AH1 solids>, layer="M-SECT")` (without `handles` it cuts every solid in model space) | A section plane in the model through x=2500 (SECTIONPLANE's object), and block SECTION-n at 8000,0: the duct's 600 x 400 cut outline, hatched; `cut` 1 of 5 solids (only the first straight crosses x=2500). It looks left of the line: from x=2500 towards -X (`looking` [-1,0,0]), so the bend and the riser (x 4400 to 5300) are behind the plane and **not** drawn: the section is 600 x 400, nothing from the +X side. Record `laid_flat_from` | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): plane 382 kept in the model, SECTION-1 at 8000,0 on M-SECT: the duct cut 600 x 400, looking [-1,0,0]; nothing from the +X side (the bend and riser are behind it). laid_flat_from plane. The hatch was not looked at |
| AH7 | `autocad_section_plane(points=[[0,0,3200],[1000,0,3200],[0,1000,3200]], insert_at=[0,-6000], handles=<the five AH1 solids>, background=false)` | A plan cut at 3200 looking down, north up (`looking` [0,0,-1], `up` [0,1,0]), hatched, nothing beyond. What is cut is the bend up: 600 along X by 565.7 along Y (radius 400, so 200 to 600 round its centre at z 3400). 3200 is the top face of the level legs (z 2800 to 3200), so whether AutoCAD shows them as cut is its call: record it. The riser starts at z 3400 and is not cut | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): looking down, north up, right +X; 4 solid(s) cut, the section 5300.0 x 4465.7 at 0,-6000, 20 lines; laid_flat_from plane. 3200 is the top face of the level legs (2800-3200), so whether they show as cut is AutoCAD's call; the riser starts at 3400, so the cut there is the bend up. The hatch was not looked at |
| AH8 | `autocad_section_plane` with two points far from every solid, then with `keep_plane=false` | First: refused, "neither cuts nor sees ... Nothing was changed", and no section plane left. Second (through the duct): the block only, no plane in the model | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): far points refused: 'The plane neither cuts nor sees any of the 5 solid(s). Check the point...', no plane and nothing added; keep_plane=false made SECTION-1 only, the model's section planes still 0 |
| AH9 | Two open arcs at z=0 and z=2000: `autocad_loft(sections=[a, b], surface=true)`; then `autocad_thicken_surface(<it>, thickness=3)` | A lofted surface through both arcs (`area` given), the arcs kept; thickening it makes a 3 mm solid. Without `surface=true` the loft is refused naming surface=true | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): open arcs without surface=true refused naming it; the lofted surface 6,283,185 (pi x 1000 x 2000), half a cylinder where it should be, the arcs kept; thickened 3 it is a solid of 18,877,830, the surface kept |
| AH10 | `autocad_add_surface(kind="planar", corners=[[0,0,2700],[3000,2000,2700]])`; then `kind="planar", outlines=[a closed polyline]`; then `kind="network"` with three curves each way crossing | A 3000 x 2000 plane surface at 2700 (area 6,000,000); one over the polyline; one network surface through the six curves. An open outline is refused | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): 3000 x 2000 plane at 2700, area 6,000,000; one surface over the L outline, area 5,040,000 as the outline's; a network surface through the 3 + 3 lines, area 4,000,000, over their 2000 x 2000; the open outline refused: Outline 302 is open. A planar surface fills a closed outline |
| AH11 | `autocad_add_mesh(shape="box", base=[0,0,0], length=1000, width=600, height=400, smoothness=2)`; `shape="sphere", radius=300, base=[2000,0,0]`; `from_handle=<an AH1 straight>` | A smoothed mesh box sitting on z=0, centred on 0,0; a mesh sphere centred at 2000,0,0; a mesh of the straight with the solid still there. Record faces / vertices for each | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): box mesh on z=0 round 0,0, 1000 x 600 x 400 smoothed, faces 54 vertices 56; sphere centred 2000,0,0, faces 72 vertices 62; the straight's mesh in its place, faces 6 vertices 8, the solid kept (1,056,000,000) |
| AH12 | An L-shaped closed polyline: `autocad_super_hatch(boundary=<it>, image="<a .jpg on disk>", image_size=[600])` | One block reference (SUPERHATCH-n) holding the image tiled 600 wide, in proportion, showing only inside the outline. Record whether XCLIP clips the images inside the block (the reason for this row); one Ctrl+Z takes it all | NOT RUN |
| AH13 | `autocad_super_hatch(boundary=<it>, xref="<a tile .dwg>")`; then again with the xref's name | The xref attached (External References lists it) and tiled, clipped to the outline; the second call reuses it. Then a refusal case (an outline too big for 10,000 tiles with a .dwg not yet attached): refused and the xref not left attached | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): the tile .dwg attached as LC-AH13-TILE (listed as an xref of its file) and tiled 20 times in SUPERHATCH-1; the second call by name reused it (SUPERHATCH-2, no second xref); 26671 tiles from LC-AH13-BIG.dwg refused ('Covering this area takes 26671 tiles; one super ha...', first line 'REFUSED - the job failed in the dry run;') and LC-AH13-BIG not left. That refusal was a dry run, so the undo would have taken the xref off too: whether Heron itself detaches it was not proven. The clip was not looked at |
| AH14 | A 300 x 300 wipeout over some lines: `autocad_super_hatch(boundary=<it>, wipeout=<its handle>, spacing=[600, 600])` | A grid of masks inside the outline hiding the lines under them; the original wipeout untouched | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): 20 masks 600 apart in SUPERHATCH-1, from the tile block SUPERHATCH-1-TILE (one wipeout); the original wipeout unchanged. Whether the masks hide the lines, and the clip to the L, was not looked at |
| AH15 | Ask to keep on: run AH4, AH6, AH10, AH11 and AH12, answering Discard each time | Each is taken back whole; PURGE finds no FLATSHOT, SECTION or SUPERHATCH block left; no section plane left | NOT RUN |
| AH16 | AH1-AH15 and AH17-AH21 on AutoCAD 2025/2026 and 2021-2024 | As AH1-AH15 and AH17-AH21 | NOT RUN (no PC with those versions yet) |
| AH17 | Hidden lines (#171, [D-152](DECISIONS.md)), on a drawing with no HIDDEN layer: the AH2 spool, `autocad_flatten_views(handles=[its five handles], views=["front"], insert_at=[4000, -3000], hidden_lines=true)` | One block FLATSHOT-n-FRONT the same size as AH4's front (2114.5 x 1614.5); `hidden_lines` above 0 for the front view, `hidden_layer` HIDDEN, `hidden_layer_made` true, and layer HIDDEN now in the drawing with linetype HIDDEN. On screen: the pipe's and flanges' bores dashed inside the outline, nothing dashed on top of a visible line. Compare with FLATSHOT done by hand with "Obscured lines" shown: the same hidden lines | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): FLATSHOT-1-FRONT: 20 visible and 26 hidden lines, on layer HIDDEN (it was made, linetype HIDDEN; the lines ByLayer), the view 2114.5 x 1614.5. Whether they are the bores, dashed, and match FLATSHOT's obscured lines is by eye |
| AH18 | After AH17: freeze layer HIDDEN; thaw it. Then `autocad_flatten_views` again with `hidden_lines=true, hidden_layer="M-SHOP-HID"` where M-SHOP-HID already exists with linetype Continuous | Frozen, the dashed lines go and every visible line stays; thawed, they come back. The second answer says `hidden_linetype` HIDDEN and its hidden lines still show dashed on M-SHOP-HID; the layer's own linetype is still Continuous | NOT RUN |
| AH19 | A jogged (offset) section: two 1000 boxes, `autocad_add_solid(shape="box", base=[500,500], length=1000, width=1000, height=1000)` and the same at `base=[3500,2500]`; `autocad_section_plane(points=[[-500,500],[2000,500],[2000,2500],[4500,2500]], jogged=true, background=false, insert_at=[0,-4000], handles=[both])` | `legs` 3, `jogs` 1, `cut` 2, `looking` [0,1,0]; the block 4000 x 1000 at 0,-4000: the two cut squares side by side, 2000 apart, as one straight section (the jog not drawn). `laid_flat_from` plane; record any `left_out_on_jogs`. One section plane kept, with its three legs (compare with SECTIONPLANE "Draw section" by hand through the same corners) | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): SECTION-1: 3 legs, 1 jog, both cubes cut, looking north; 4000 x 1000 as one straight section. laid_flat_from plane, left_out_on_jogs 0. The squares 2000 apart and the plane's legs against SECTIONPLANE by hand are by eye |
| AH20 | An angled leg: the AH19 boxes, `autocad_section_plane(points=[[-500,500],[2000,500],[4500,3000]], jogged=true, background=false, insert_at=[0,-7000], handles=[both])` | `legs` 2, `jogs` 0, `cut` 2; the block 4828.4 x 1000: the first box's cut 1000 wide, the second's at true size 707.1 wide (the 45 degree leg crosses it corner to side), laid beside the first leg. Then with `background=true`: whether what is behind each leg sits where expected | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): SECTION-2: 2 legs, no jog, both cubes cut; 4828.4 x 1000, so the second cube's cut is at its true 707.1 along the 45 degree leg. laid_flat_from plane. With background on: by eye |
| AH21 | A section line that walks back: `autocad_section_plane(points=[[0,0],[1000,0],[1000,1000],[0,1000]], jogged=true, insert_at=[0,-9000])` | Refused, "walks back across the view ... Make it two sections", "Nothing was changed"; no section plane or block added | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): refused: 'Leg 3 walks back across the view, so the section would draw over itself. Make it two secti...'; no plane and nothing added |
| AH22 | #292 ([D-156](DECISIONS.md)), plug-in built from that change: one box never rotated, `autocad_add_solid(shape="box", base=[0,0], length=100, width=100, height=100)`; `autocad_flatten_views(handles=[it], views=["top"], insert_at=[500, 0])`, then `views=["front"]`, then the default three; then a 40 x 40 x 4 box turned with `autocad_transform_3d` (120 degrees about [1,1,1]), `views=["top"]` | No `InvalidInput`: a block FLATSHOT-n-TOP with a 100 x 100 square, FRONT a 100 x 100 square, and three views laid out; the thin turned box gives its outline. If anything is refused, write down the step the refusal names (section plane, a setting, or "generate the 2D section of ...") | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): no InvalidInput: top 100 x 100, front 100 x 100, the three default views, and the turned 40 x 40 x 4 box's top view. Whether the lines look right is by eye |
| AH23 | The AH22 box: `autocad_section_plane(points=[[0,-200],[0,300]], insert_at=[0,-500], handles=[it])` (`base` is the box's centre, so it runs -50 to 50) | No `InvalidInput`: a section plane through x=0 and a block SECTION-n with the 100 x 100 cut, hatched. If refused, write down the step the refusal names | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): SECTION-1: the 100 x 100 cut, one plane kept. The hatch is by eye |

## Group AG - Files with AutoCAD closed, standards against a reference drawing, shared check lists (AutoCAD 2027, this PC)

Added on 2026-11-21 ([D-92](DECISIONS.md), [D-93](DECISIONS.md); issues #71, #69, #135). Built and
tested offline (`tests/test_read_file.py`, `tests/test_shared_checklists.py`): the DXF reader is
proved there on small DXF files made with ezdxf, and the compare, the refusals and the shared-file
rules on plain data. **Set-up:** close Claude, run `.venv\Scripts\python.exe -m pip install ezdxf`
once (a new dependency, installed by name: [05 §1](05-known-limits.md#1-reinstalling-while-the-server-runs)),
start Claude again. Server only: no plug-in build is needed. **Every row below is NOT RUN.**

| Row | Do | Pass looks like | Result |
|---|---|---|---|
| AG1 | AutoCAD **closed**. `autocad_read_file(path="<a real project .dxf>")`, then `what="layers"`, `"blocks"`, `"text"`, `"attributes"` | Answers with AutoCAD closed; units, layer names and colours, block counts and title block values match what AutoCAD shows when the file is opened (record two counts side by side). No AutoCAD starts; the file's date is unchanged | NOT RUN |
| AG2 | AutoCAD closed, ODA File Converter **not** installed: `autocad_read_file(path="<a .dwg>")` | Refused in plain words: needs AutoCAD, the ODA File Converter, or a DXF of it; nothing downloaded | NOT RUN |
| AG3 | Install the ODA File Converter (from the Open Design Alliance, by hand). Repeat AG1 on a `.dwg` and on the office `.dws` | `read_by` names the converter's path; layers and block counts match AutoCAD; no converter window flashes up; nothing is left in `%TEMP%\heron-oda-*`; the `.dwg` / `.dws` date is unchanged. Record the converter version and the seconds taken | NOT RUN |
| AG4 | `autocad_read_file` on a DWG with dynamic blocks (valves, doors) and `what="blocks"` | Placed counts are under the dynamic block's own name, not `*U12`; the count matches AutoCAD's BCOUNT / Count palette | NOT RUN |
| AG5 | AutoCAD open, a project drawing active: `autocad_check_standards(reference="<the office .dws>")`, converter **not** installed | `reference.read_by` says AutoCAD's own reader (ObjectDBX); the .dws does not open on screen; the findings name layers and text styles that really differ (check two by hand in the Layer and Style dialogs). AutoCAD's CHECKSTANDARDS on the same pair: record where the two disagree | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): read by: AutoCAD's own reader (ObjectDBX); the file was not opened on screen; the wall layer named for its colour and LC-AG5-NOTE for its font; the reference did not open on screen. AutoCAD's CHECKSTANDARDS was not compared, and the reference was a .dwg the runner made, not the office .dws |
| AG6 | AG5 with the office `.dws` **open** in AutoCAD as well | `read_by` says the drawing is open there; same findings as AG5 | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): read by: AutoCAD: the drawing is open there (what is saved and not saved); the same wall layer finding as AG5 |
| AG7 | AG5 with a `.dxf` saved from the `.dws`, then with `flag_extra=false` | Same findings as AG5 (`read_by` ezdxf); with `flag_extra=false` the "not in standard" lines are gone. A layer with a true colour: record what is said | NOT RUN |
| AG8 | Text styles: a style with a TrueType font (Arial) in both drawings, and one with romans.shx vs simplex.shx | Arial is not reported; the SHX pair is reported as "font ... here, ... in the standard" | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): Arial in both is not reported; the SHX pair is: 'font simplex.shx here, romans.shx in the standard' |
| AG9 | `autocad_checklist(action="office_folder", folder="<a real network share>")`, then `autocad_share_checklist(share="office_list", name="before issue")` with Publish ON; run `before issue` on a second PC pointed at the same share | The file appears on the share with `saved_by` = this Windows user; the second PC's run says `office_from: office folder` and names the share's file on every line | NOT RUN |
| AG10 | Disconnect the network drive (or unplug), then run `before issue` | Within about 10 s: the run says the office folder could not be reached and that it used this PC's copy, with the date read; the verdict is given | NOT RUN |
| AG11 | Second PC changes the list and shares it with `replace=true`; first PC shares its own different list without replace | First PC is refused, naming the second PC's user and time and what differs; the share's file is unchanged. With `replace=true`, the file holds `previous` with the second PC's list | NOT RUN |
| AG12 | A share where this user has read-only rights: share a list | Refused: "read-only for you"; nothing written | NOT RUN |
| AG13 | `autocad_share_checklist(share="project_changes", name="before issue", changes=[{id: "xrefs_found", on: false}])` in a job folder; open another drawing in the same folder on the second PC and run `before issue` | `Heron check list changes.json` is in the job folder; the second PC's run has `xrefs_found` NOT RUN, `from: project`, naming that file | NOT RUN |
| AG14 | Padlocks: Publish OFF. `autocad_share_checklist(share="office_list")` | Refused by the plug-in (Publish padlock); nothing written to the share | NOT RUN |
| AG15 | `autocad_why(job="read the layers of a DXF file")` with AutoCAD closed | `can_run: true`, the tool `autocad_read_file`, no "press Heron" reason | NOT RUN |

## Group AW - Run LISP: control characters in text, and a LISP error answered at once (AutoCAD 2027, this PC)

Added on 2026-11-23 ([D-129](DECISIONS.md); issues #207 and #157). Built and tested offline with COM
stand-ins (`tests/test_lisp_control_chars.py`, `tests/test_run_lisp_errors.py`, `tests/test_pdf_import.py`):
the escaping, the wrapper's text, the answer and its first line. The last column says which rows have run in AutoCAD.
Server only; no plug-in build. Admin on for the `autocad_run_lisp` rows, Changes on for the drawing ones.
Use a scratch drawing. **Every row below is NOT RUN.**

| Row | Do | Pass looks like | Result |
|---|---|---|---|
| AW1 | `autocad_run_lisp('(+ 1 nil)')` | Back in about 1 s (not 10 s) with `lisp_error` = AutoCAD's own words (for example `bad argument type: numberp: nil`), `result` null, `timed_out` false; first line OUTCOME UNKNOWN, because layers and settings are not counted; `Command:` is free and the next call works | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): back in 0.1 s with lisp_error 'bad argument type: numberp: nil', result null, timed_out false, OUTCOME UNKNOWN; the next call answered 3 |
| AW2 | Five `defun`s of about 600 characters each, then `(car 5)` as the last form, in one call | Back in about 1 s; the note names the piece that stopped (piece 6 of 6 or the one holding `(car 5)`) and says what ran before it; the `defun`s before it exist (`(type f0)`); the first line is not DONE | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): lisp_error 'bad argument type: consp 5'; b did, press Ctrl+Z one step at a time until it is gone, and stop there. It was the last of 5 pieces: pieces 1 to 4 ran. (first line 'OUTCOME UNKNOWN - AutoCAD repo'); the first defun exists (type SUBR) |
| AW3 | `autocad_run_lisp('(no-such-function 1)')` | `lisp_error` names the missing function; `timed_out` false | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): lisp_error 'no function definition: NO-SUCH-FUNCTION', timed_out false |
| AW4 | A complete command inside the new wrapper: `autocad_run_lisp('(command "_.CIRCLE" "0,0" "10")')`, then `(command "_.LINE" "0,0" "10,10" "")` | Each draws its object, `timed_out` false, no `lisp_error`, no `cancelled_command`; one Ctrl+Z takes each away. **If a `(command ...)` inside it behaves differently on 2027 (draws nothing, hangs, or answers an error), stop and record it: this is what the issue warned about** | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): a circle and a line each drawn by one complete (command ...), timed_out false, no lisp_error, no cancelled_command. One Ctrl+Z each was not pressed |
| AW5 | J4 again, on this build: `autocad_run_lisp('(command "_.CAMERA" "0,0,0" "1,1,1")')` with running snaps on | `cancelled_command: "CAMERA"`, AutoCAD free, OSMODE as it was | NOT RUN |
| AW6 | An error with a command left open: `autocad_run_lisp('(progn (command "_.LINE" "0,0") (car 5))')` | `lisp_error` and `cancelled_command: "LINE"` both in the answer, the note says both; AutoCAD free (no prompt left); the next call works | NOT RUN |
| AW7 | An expression AutoLISP may not read although the brackets balance, such as `(setq a '(1 . 2 3))`; run `(+ 1 2)` first so the call before it has a result | Record what comes back: a `lisp_error`, or a timeout. It must **never** be `3` (the call before it) | NOT RUN |
| AW8 | `autocad_run_lisp('(setq *error* (lambda (m) (setq heron-h m)))')`, then `autocad_run_lisp('(car 5)')`, then `autocad_run_lisp('heron-h')` | Record whether the handler ran. Expected: it did not (the catch answers first), and `lisp_error` is given. If a routine of the office depends on its handler, note which | NOT RUN |
| AW9 | A single form of 1,400 characters (`(setq a (list 1 1 1 ...))`), then one of 1,500 | The first runs and answers at once; the second is refused with "split it" before anything is sent | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): 1,400 characters ran and answered at once; 1,500 refused: 'Form 1 of 1 is 1500 characters on its own (it starts '(setq lc-aw9 (list 1 1 1 1 1 1 1 1 1 1 1'), and AutoCAD ' before anything was sent |
| AW10 | `autocad_import_pdf` of a page, as AO2 | Imports as before; the wrapper change did not alter it | NOT RUN |
| AW11 | `autocad_batch_draw` with one text op whose text holds a real ESC, a tab, a newline and `5" pipe`, a backslash and a quote (send it as JSON `"A\u001bB\tC\nD 5\" E\\F"`) | One TEXT object is made holding that text literally, and **nothing else ran** (no program started, no other object made, `Command:` free); look at it with `autocad_get_entity` | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): one TEXT holds the Esc, the tab, the newline, 5" and the backslash exactly as sent; nothing else was made. `Command:` free was not looked at |
| AW12 | The same with Malayalam, Arabic and accented text in a text op | The text is drawn as sent (a style with a font that has the letters); record anything that looks changed | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): Malayalam, Arabic and accented text read back exactly as sent (style Standard). Whether the letters show in a font that has them was not looked at |
| AW13 | A text op with a NUL character (JSON `"\u0000"`) and one with U+0085 | Refused before anything is sent, naming the character; nothing drawn | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): both refused naming the character (The text holds a NUL character, which cannot be sent to AutoCAD. Take it out and try again / The text holds the control character U+0085, which cannot be sent to AutoCAD. Take it out ); nothing drawn |
| AW14 | `autocad_run_lisp` with a string holding a real line break: `(strlen "a` newline `b")` | `3`, not a stuck prompt | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): (strlen "a<newline>b") answered 3, not a stuck prompt |

## Group AT - The office layer standard: the CSV, the import, the check and the remap (AutoCAD 2027, this PC)

Added on 2026-11-22 ([D-120](DECISIONS.md); issue #70). Built and tested offline
(`tests/test_layer_standard.py`): the format, the shipped example, which file wins, the CSV import,
and the check and remap plans, on plain data and a stand-in drawing. Server only: no plug-in build
is needed. Use a copy of a real MEP drawing. **Every row below is NOT RUN.**

| Row | Do | Pass looks like | Result |
|---|---|---|---|
| AT1 | AutoCAD **closed**. `autocad_layer_standard(action="template")`, open the CSV it names in Excel, put 5 of the office's real layers in it, save as **CSV UTF-8**, then `action="import"` | Answers with AutoCAD closed; `office-layers.json` appears in `%LOCALAPPDATA%\Heron\autocad\standards\` with the 5 layers; `action="show"` says the office standard is in force and lists them as typed | NOT RUN |
| AT2 | Save the same CSV from Excel as plain **CSV (Comma delimited)**, with a layer description that has an accent or a degree sign, and import it | Imported; the description reads back the same in `show` | NOT RUN |
| AT3 | Put a wrong colour (`reed`) and a lineweight of `0.33` in two rows, import | Refused; both problems named with the row numbers Excel shows; the office standard from AT1 is unchanged | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): imported nothing; both problems named with Excel's row numbers (C:\Users\ajmal\AppData\Local\Temp\heron-live-check-jahb35bi\standards\lc-at3-bad.csv cannot be used as a layer standard. Put these right and try again); show reads the same before and after. The import of a good CSV (AT1) was not tried, so the standard on this PC was never written |
| AT4 | AutoCAD open, a project drawing active. `autocad_check_standards(layer_standard="office")` | `layer_standard.source` names the office file; each finding names a layer that really differs from the CSV (check two by hand in the Layer Properties Manager: colour, linetype, lineweight, plot, description) | NOT RUN |
| AT5 | `autocad_layer_standard(action="remove")`, then AT4 again | `passed` is null; the warning says no office standard is loaded and that it was checked against the generic MEP example | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): no office standard on this PC: passed is null and the warning says it was checked against the generic MEP example |
| AT6 | Import the AT1 CSV again with a `replaces` cell naming an old layer the drawing has (a consultant's `MECH-DUCT*`, say). `autocad_remap_layers(layer_standard="office")` (dry run), then `dry_run=false` | The dry run moves only objects on the old layers, onto the standard's layer; nothing already on a standard layer, or on one a pattern row covers (an `M-...-IDEN` layer under `M-*-IDEN`), moves; after the run the target layer has the CSV's colour, linetype, lineweight and description, and one undo puts it all back | NOT RUN |
| AT7 | `autocad_remap_layers(layer_standard="office")` with no office standard loaded | Refused before anything is read: no office standard is loaded, nothing was moved | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): no office standard on this PC: the remap was refused ('No office layer standard is loaded ... Nothing was moved'), before anything was read |
| AT8 | `autocad_check_standards(layer_standard="example")` on an MEP drawing | The answer says plainly it is the generic MEP example, not an office's standard | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): checked against the example: layer_standard.example is true and the note and the source both say it is the generic MEP example, not an office's |

## Group AJ - Drawing events from the plug-in, fewer batch pieces (AutoCAD 2027, this PC)

Added on 2026-11-21 ([D-98](DECISIONS.md); issues #48, #45). Built and tested offline only
(`DrawingEventsTests.cs`, `tests/test_drawing_events.py`, `tests/test_quiet_pieces.py`). Needs the
plug-in built from this change (its ping says `quietLimit`, it knows the op `drawings`), reinstalled,
and the server restarted. **Every row below is NOT RUN.**

| Row | Do | Pass looks like | Result |
|---|---|---|---|
| AJ1 | Connect, open the Heron palette (Activity). Open a second drawing, switch between the two, QSAVE one, Save As the other to a new name, close one | Each shows at once, newest first: "b.dwg opened", "b.dwg came to the front", "a.dwg saved", "Drawing1.dwg saved as plan.dwg", "b.dwg closed"; the "In front:" line follows every switch. The log (`addin-*.log`) shows no error | NOT RUN |
| AJ2 | SAVETIME 1, leave a drawing open for 2 minutes untouched | No "saved" line from the automatic save (.sv$) | NOT RUN |
| AJ3 | `autocad_status` on a.dwg; close a.dwg and open it again; ask Heron to draw a line | REFUSED: "a.dwg was closed at hh:mm:ss and opened again since Heron checked it. Call autocad_status first"; after `autocad_status` the line is drawn | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): refused: 'a.dwg was closed at 11:19:05 and opened again since Heron checked it. Call autoc...'; after autocad_status the line was drawn |
| AJ4 | `autocad_status` on an unsaved Drawing1; Save As `C:\...\plan.dwg` by hand; ask Heron to draw a line | The line is drawn in plan.dwg with no new status check (the Save As is followed). With a plug-in built before this change: refused "The active drawing changed from Drawing1.dwg to ..." as before | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): after a Save As to plan.dwg by hand, the line was drawn there with no new status check. The older plug-in was not tried |
| AJ5 | `autocad_status`; close AutoCAD; start it again with the same drawing; press Heron; ask Heron to draw a line (same chat) | REFUSED: "AutoCAD was started again, or another AutoCAD is in front, since Heron checked a.dwg"; after `autocad_status` it draws | NOT RUN |
| AJ5b | `autocad_status` on a.dwg; Save As a-rev2.dwg; open a.dwg from disk again and keep it in front; ask Heron to draw a line | REFUSED: "a.dwg was opened at hh:mm:ss, after Heron checked a drawing"; after `autocad_status` it draws | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): refused: 'a.dwg was opened at 11:19:12, after Heron checked a drawing, so it is a new copy...'; after autocad_status the line was drawn |
| AJ6 | `autocad_batch_draw` of the A22 batch (41 objects) with the plug-in connected, then F2 | About 9 `Command:` prompts (it was about 27), all 41 made, no `missing` in the answer, no LISP text in the history. **Write the count down** | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): all 41 made, nothing missing, completed, in 0.14 s. The Command: prompts in F2 were not counted |
| AJ7 | `autocad_batch_draw` of 2,000 lines, then of one 800-vertex polyline and 50 texts | `created` = `requested`, no `missing`, `completed` true: every piece up to 1,500 characters arrived. If any is missing, or AutoCAD sits at a `(_>` prompt (a piece cut short), write the batch size and lower `QUIET_CHUNK_LIMIT` | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): 2,000 lines and then an 800-vertex polyline with 50 texts: every one made, nothing missing, both completed |
| AJ8 | Two drawings open. `autocad_sequence` of 6 `autocad_batch_draw` steps of 500 lines each in a.dwg, each on a new layer; press Ctrl+Tab to b.dwg while it runs | The sequence stops before its next step: hint "The drawing in front changed after step N ... nothing landed in the other drawing" (or, for a switch inside a step, that step's input is refused: "so Heron typed none of this input"); no Heron object and no new layer in b.dwg; a.dwg has the steps before the switch ([#165](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/165)) | NOT RUN |
| AJ9 | With the palette's Activity open, let a chat draw in a.dwg, then switch to b.dwg | The job's row says "not in front" at once; Select answers "switch to a.dwg first" as before | NOT RUN |
| AJ10 | AJ6 with a plug-in built before this change, and once with the bridge off (`--no-bridge`) | The batch works as before in 600-character pieces (about 25 prompts with the old plug-in; the history shows the LISP over COM with the bridge off) | NOT RUN |

## Group AK - The setup program, update, uninstall, signing (Windows, AutoCAD 2027, this PC)

Added on 2026-11-21 ([D-99](DECISIONS.md); issues #73, #72). The setup is built by `release.yml` on
GitHub's Windows machine. Get `HeronAutoCAD-<version>-setup.exe`
from the release (or the workflow run's artifact). For AK1 use a Windows user that never had
Heron and is **not** an administrator. AK12 to AK14 were run on the owner's PC on 2026-11-22 with
the v1.8.0 release; AK1 to AK11 are still NOT RUN. AK13 is NOT RUN again for 1.8.1, which fixes
it (#233); AK15 and AK16 check the same fix on the owner's PC.

On 2026-12-27 GitHub's Windows machine updated v1.10.0, v1.9.2 and v1.8.0 to this code, each installed with its zip and with its setup
([run 52067478869](https://github.com/Ajmalpshaik/Heron-AutoCAD/actions/runs/52067478869), 861 checks, none failed, #441). That tries the
files of AK4, AK5, CH7 and CH9, **not** AutoCAD, so those rows stay NOT RUN. Known: after a 1.9.2 or 1.8.0 setup, then the new zip, then
Windows' uninstall, 22 files stay in `Contents\R23` of the plug-in's folder. AutoCAD should not load them; not looked at.

| Row | Do | Pass looks like | Result |
|---|---|---|---|
| AK1 | Clean user account, AutoCAD and Claude closed: double-click the setup, Next to the end | No administrator (UAC) box at any point; the first page says NOT FINISHED; the last page lists the Claude Code and Claude Desktop lines; the bundle is in `%APPDATA%\Autodesk\ApplicationPlugins`, the server and `Install.ps1` in `%LOCALAPPDATA%\Heron\autocad`; Settings > Apps lists *Heron AI for AutoCAD* with its version and Ajmal PS; the Start menu has *Check for a newer Heron* and *Remove Heron AI for AutoCAD*. `claude mcp list` shows `autocad` at the installed server; AutoCAD starts with the Heron tab and Heron connects | NOT RUN |
| AK2 | AutoCAD open: run the setup. Then close AutoCAD, run it, stop on the *Ready* page, start AutoCAD, press Install | First: refused at once, "AutoCAD is open... Nothing was changed", nothing on disk changed. Second: it stops on the *Preparing to Install* page with the same words, nothing copied | NOT RUN |
| AK3 | Claude Desktop open and connected to the installed Heron: run the setup. Then the same with only a `.venv` dev server running (Claude Code in the source folder) | First: refused, "Claude is using Heron's server... Nothing was changed". Second: not refused (the dev server is somewhere else) | NOT RUN |
| AK4 | With an older version installed by the zip's `Install.bat`: run the new setup | The last page shows the new version; the bundle folder holds only the new files (no file of the old one); `claude mcp list` and the Claude Desktop file still point at `%LOCALAPPDATA%\Heron\autocad\autocad-mcp.exe`; AutoCAD loads the new version | NOT RUN |
| AK5 | With the setup's own older version installed: run the next release's setup | Settings > Apps shows one *Heron AI for AutoCAD*, at the new version; AutoCAD loads the new version. Then run the older setup again: it goes back | NOT RUN (needs a second release built with the setup) |
| AK6 | Settings > Apps > Heron AI for AutoCAD > Uninstall, first with AutoCAD open, then closed | Open: refused, "Nothing was removed". Closed: the bundle, the server, `Install.ps1`, `CheckForUpdate.bat`, the Start menu entries and any `previous` folder are gone; `claude mcp list` has no `autocad`; the Claude Desktop file has no `autocad` but keeps every other entry; `commands`, `checklists`, `logs` and `audit` in `%LOCALAPPDATA%\Heron\autocad` are still there | NOT RUN |
| AK7 | After AK1 (setup install): double-click the zip's `Uninstall.bat` | It says Heron was installed with its setup and names Settings > Apps; nothing removed | NOT RUN |
| AK8 | Start menu > Heron AI for AutoCAD > Check for a newer Heron | A window shows the installed version and either "the newest version" or the newer one's link; nothing installed | NOT RUN |
| AK9 | Download the setup from the GitHub release in Edge and run it | Record exactly what Windows shows (SmartScreen *Windows protected your PC* or not, the publisher it names) and what the company antivirus does | NOT RUN |
| AK10 | After AK1, SECURELOAD left at 1 (check with SECURELOAD at the command line): start AutoCAD 2027 | Heron is **unsigned by decision** (#164). Record whether AutoCAD shows a security box for Heron in `%APPDATA%\Autodesk\ApplicationPlugins`, its exact words and buttons; choose to load it always. The Heron tab appears | NOT RUN |
| AK11 | After AK10: close AutoCAD and start it again; then install the next version over it (AK5) and start AutoCAD | No box on the restart: the modeller trusts Heron **once**. After an update, record whether AutoCAD asks again | NOT RUN |
| AK12 | The owner's own Windows user, with a plug-in installed from source (`tools/install_plugin.py`, 1.5.0) and no earlier setup; AutoCAD, Revit and Claude's Heron server from that folder closed. Run the release's setup quietly from PowerShell (`/SILENT /SUPPRESSMSGBOXES /NORESTART /LOG=...`); then compare what landed with the release zip | The bundle in `%APPDATA%\Autodesk\ApplicationPlugins` holds exactly the zip's files, same bytes, nothing of the old one; `autocad-mcp.exe`, `Install.ps1` and `CheckForUpdate.bat` in `%LOCALAPPDATA%\Heron\autocad` are the zip's; Settings > Apps lists *Heron AI for AutoCAD* with its version and Ajmal PS; the Start menu has its two entries; no administrator (UAC) box | **PASS** 2026-11-22, setup 1.8.0 on Windows 11: 59 of 59 bundle files identical, none missing or extra; the old bundle was moved aside, then dropped; server, `Install.ps1` and `CheckForUpdate.bat` identical; Apps entry *Heron AI for AutoCAD* 1.8.0, Ajmal PS; both Start menu entries; no UAC box. Quiet mode, so the wizard pages were not seen, and the file came from `gh release download` (no download mark), so SmartScreen had nothing to check: AK1 and AK9 stay NOT RUN |
| AK13 | A PC where Claude is only the Claude desktop app (its Code tab runs Claude Code inside the app; no `claude` command on the PATH), Claude quit: run the 1.8.1 setup and read its two Claude lines (last page, or the setup log) | `Claude Code: connected (all projects)` and `Claude Desktop: connected (restart Claude ...)`; `%USERPROFILE%\.claude.json` and `%LOCALAPPDATA%\Claude-Data\<package>\claude_desktop_config.json` each have an `autocad` entry that starts `%LOCALAPPDATA%\Heron\autocad\autocad-mcp.exe`, with a `.heron-backup` beside each; a new Code tab chat in a folder with no `.mcp.json` lists the AutoCAD tools | **NOT RUN** for 1.8.1, which fixes it ([#233](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/233), [D-126](DECISIONS.md)). Before: FAIL 2026-11-22 with setup 1.8.0: `Claude Code: not found, skipped` and `Claude Desktop: not found, skipped`. No `%APPDATA%\Claude` folder on the disk (the app keeps its settings in `%LOCALAPPDATA%\Claude-Data\...`), so no entry was added anywhere and nothing else changed. A modeller with only the Claude app must add the entry by hand ([INSTALL section 5](INSTALL.md#5-connect-claude), [#233](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/233)) |
| AK14 | After AK12: start AutoCAD 2027 and press Heron; a chat reads, draws, previews and saves in a drawing | The add-in log says `1.8.0 loaded`, then `Connected`; the chat's reads and changes end `done` | **PASS** 2026-11-22, AutoCAD 2027 (26.0s): `Heron for AutoCAD 1.8.0 loaded in AutoCAD 26.0s`, `Connected, pipe heron.autocad.<pid>`; status, a new drawing, 2 batch draws, 5 sequences, 2 previews and 2 saves ended `done` (one more sequence ended `failed` in 30 ms with no reason in the log; the chat's next one was done). That chat used the source server 1.10.1 from `.venv`; the release's own `autocad-mcp.exe` was proven offline only (it starts and lists 199 tools, version 1.10.1). The unsigned-plug-in box (AK10) was not recorded |
| AK15 | The owner's PC (Claude app only, AutoCAD may be open): from a terminal outside the Claude app, `powershell -NoProfile -ExecutionPolicy Bypass -File %LOCALAPPDATA%\Heron\autocad\Install.ps1 -Connect -DryRun` (or the release's copy) | `Dry run: nothing is changed.`, then a line naming the `claude.exe` it would use (the `claude` command, `%USERPROFILE%\.local\bin\claude.exe` or the Claude app's own copy, in that order) and the `claude mcp add --scope user autocad -- ...` it would run, and one for the app's `claude_desktop_config.json` (`would add`, or `Claude is open, ... not changed`); no file changes | **PASS** 2026-11-22, `Install.ps1` from the 1.8.1 change (not yet a release), run from the Terminal panel, AutoCAD closed, the Claude app open: `Dry run: nothing is changed.`; `Claude Code: would add "autocad" for all projects: "%USERPROFILE%\.local\bin\claude.exe" mcp add --scope user autocad -- "%LOCALAPPDATA%\Heron\autocad\autocad-mcp.exe"` (this PC has that copy as well as the app's own `claude-code\2.1.325\...\claude.exe`); `Claude Desktop: Claude is open, so its settings file was not changed: %LOCALAPPDATA%\Claude-Data\anthropicpbc.claude_fnn82j28hfe8t\claude_desktop_config.json`. No file changed |
| AK16 | After AK15, with the owner's yes and AutoCAD closed: the same without `-DryRun`, with the Claude app open | `Claude Code: connected (all projects ...)`; `.claude.json.heron-backup` beside `%USERPROFILE%\.claude.json`; `Claude Desktop: Claude is open, so its settings file was not changed`, and that file is unchanged. A new chat in the source folder still starts the `.venv` server (the folder's `.mcp.json` wins); a new chat in another folder lists the AutoCAD tools from `%LOCALAPPDATA%\Heron\autocad` | **PASS** for the Code tab, 2026-11-22, the owner said yes: `Claude Code: connected (all projects; old settings saved as .heron-backup)`; `.claude.json` has `autocad` (stdio, `%LOCALAPPDATA%\Heron\autocad\autocad-mcp.exe`) and `.claude.json.heron-backup` beside it has no `mcpServers`; `Claude Desktop: Claude is open, so its settings file was not changed`, and that file has no `autocad` and no backup (the app itself rewrote it a minute later). The app's `claude.exe` 2.1.325, started with the app's own flags (`--setting-sources=user,project,local --permission-mode=auto`) and sent nothing: in the source folder it started only the `.venv` server; in a folder with no `.mcp.json` it started the installed server. Not seen: a chat in the app's window listing the tools. Note: a plain `claude mcp get autocad` or `claude mcp list` in the source folder names the all-projects entry and warns "Conflicting scopes", because the folder's `.mcp.json` was never approved outside the app |

## Group AR - Pyramid, polysolid, offset / taper / move / delete faces, imprint, separate (AutoCAD 2027, this PC)

Added on 2026-11-21 ([D-112](DECISIONS.md), [D-113](DECISIONS.md); issues #182, #183, #184, part 3
of #119). Built and tested offline only (`tests/test_solid_shapes_faces.py`,
`SolidShapeMathTests.cs`); the add-in **compiles** for all three AutoCAD builds. Every row needs the
plug-in built from this change (eight new operations) installed. Changes padlock on,
`autocad_status` first, a scratch drawing in mm. After each row press **Ctrl+Z once** and check the
drawing is back as it was. The test box for AR8-AR12 is
`autocad_add_solid(shape="box", base=[0,0], length=1000, width=600, height=500)` (volume
300,000,000), made again before each row. **Every row below is NOT RUN.**

| Row | Do | Pass looks like | Result |
|---|---|---|---|
| AR1 | `autocad_add_pyramid(base=[0,0,0], radius=300, height=900)`, then `autocad_preview` in plan and SW iso | A 600 x 600 base sitting on z=0, centred on 0,0, its sides along X and Y (corners at ±300, ±300); the point at 0,0,900; `turned: true`; `volume` = `expected_volume` = 108,000,000. Write down `remade_to_size` (expected false: Autodesk's reference says the radius is to the middle of a side) | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): base 600 x 600 on z=0 with corners at +-300 (extents read), height 900, volume 108,000,000 = expected 108,000,000, turned true. remade_to_size = True (expected false; to note). The plan and isometric previews were not looked at |
| AR2 | `autocad_add_pyramid(base=[2000,0,0], sides=6, radius=200, radius_to="corner", top_radius=100, height=500)` | A hexagon with two corners on the X axis (at x 1800 and 2200) and flat sides facing front and back (y ±173.2), a flat hexagon top at z=500 with corners 100 out; `volume` = `expected_volume` (about 30,310,889) | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): hexagon with corners on x at -200 and +200 and flats 346.4 apart, top at z=500, volume 30,310,889 = expected 30,310,889. The flat top's 100 corner radius and the look on screen were not looked at |
| AR3 | `autocad_add_pyramid(base=[0,3000,0], radius=150, top_radius=600, height=900)` (a hopper); then again with `rotation=45` and `coords="ucs"` on a UCS turned 30° | A 300 x 300 bottom on z=0 and a 1200 x 1200 top at z=900, sides along X and Y; the second turned 75° in the world (45 + the UCS's 30), its base at the UCS point | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): hopper: 1200 x 1200 top at z=900 on a 300 base at z=0, sides along X and Y; with rotation 45 on a UCS turned 30 it spans 1469.7 each way, which a 1200 square turned 75 degrees does (and one turned 15 does too, so the direction of the turn was not read), about the UCS point; back to the world UCS. The bottom 300 square was not measured apart from the top |
| AR4 | `autocad_add_polysolid(points=[[0,0],[5000,0],[5000,3000]], width=200, height=1200)` | An L wall 200 thick centred on the line, 1200 high, with a square outside corner; `volume` 1,920,000,000 (8000 x 200 x 1200) | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): L wall 200 thick, 1200 high: volume 1,920,000,000 = 8000 x 200 x 1200, from z 0 to 1200. The square outside corner was not looked at (the volume would be less if it were cut) |
| AR5 | AR4 again with `side="left"`, then with `side="right"` | Left: the wall on the +Y side of the first leg (y 0 to 200) and the -X side of the second (x 4800 to 5000), volume 1,872,000,000. Right: y -200 to 0 and x 5000 to 5200, volume 1,968,000,000 | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): left: volume 1,872,000,000, lowest y 0, furthest x 5000; right: volume 1,968,000,000, lowest y -200, furthest x 5200 |
| AR6 | A closed 4000 x 3000 polyline drawn anticlockwise and a second drawn clockwise: `autocad_add_polysolid(path=<each>, side="inside", width=200, height=1200)`, then `side="outside"` | Inside: the wall's outer face on the outline for both, volume 3,168,000,000; outside: its inner face on the outline, volume 3,552,000,000. The polylines kept | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): both outlines, drawn anticlockwise and clockwise: inside 3,168,000,000 and outside 3,552,000,000; the polylines kept |
| AR7 | A polyline with an arc (a bulge) and a circle as paths, `width=200, height=1000`; then a rectangle drawn with PLINE back to its first point without typing C, `side="inside"`; then a polyline with an arc of radius 50 and `width=200` | The walls follow the arc and the circle smoothly (a ring for the circle); the unclosed rectangle makes a ring like a closed one (`closed: true`), the polyline itself left as drawn; the tight arc is refused "turns tighter than the wall is wide: it has an arc of radius 50, and this wall needs 100 or more there ... Nothing was changed" | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): a polyline with an arc and a circle both give a wall whose volume is path length x 200 x 1000; the unclosed rectangle makes a ring (closed true) with its polyline left as drawn; the radius 50 arc is refused 'turns tighter than the wall is wide ... Nothing was changed'. That the walls follow the curves smoothly on screen was not looked at |
| AR8 | Test box: `autocad_edit_solid_faces(handle, action="offset", faces="top", distance=100)`; then (new box) `action="move", faces="right", by=[200,0,0]` | Offset: 600 high, `volume_after` 360,000,000. Move: 1200 long, 360,000,000 | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): offset top by 100: 600 high, volume 360,000,000; move the right face by 200: 1200 long, volume 360,000,000 |
| AR9 | Test box: `autocad_edit_solid_faces(handle, action="taper", faces="front", angle=10)` | The front face leans, its bottom edge still on y=0. Write down whether it leaned **in** (`volume_after` about 277,959,000, smaller) or out (larger): the tool's wording says in, and is fixed to match if not | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): the front face leaned in (smaller): volume 300,000,000 to 277,959,127 (the row expects in, about 277,959,000; the tool's wording says in, to be fixed to match if not). That the bottom edge stays on its line was not looked at |
| AR10 | Test box with its vertical edges filleted R50 (`autocad_fillet_solid_edges`); list its faces; `action="delete"` on one fillet face; then `action="delete", faces="top"` on a plain box | That corner is square again, volume up by about 268,000; deleting the top of a box is refused with nothing changed | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): deleting fillet face 0 raised the volume by 268,252 (about 268,000), so that corner is square; deleting the top of a plain box is refused ('AutoCAD would not delete face 0 (GeneralModelingFailure). A face is deleted only') and its volume is unchanged. The look of the corner was not examined |
| AR11 | A 400 x 200 rectangle drawn on the test box's top (z=500): `autocad_imprint_solid(handle, objects=[<rectangle>])`; then `autocad_press_pull_faces` on the new face by number, distance 100; then imprint a line 5 m away | Imprint: `faces_after` = `faces_before` + 1 (7), the rectangle kept; the pull raises only the 400 x 200 pad. The far line: refused, "It must touch or cross the solid's faces ... Nothing was changed" | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): imprint: faces 6 to 7 and the rectangle kept; pulling the new face 100 raised the volume by 8,000,000 (only the 400 x 200 pad); a line 5 m away is refused: 'It must touch or cross the solid's faces. Nothing was changed' |
| AR12 | Two test boxes 2000 apart, `autocad_solid_boolean` union into one solid; `autocad_separate_solid(<it>)`; then on a single box | `piece_count` 2, the second piece a new solid on the same layer and colour, the two volumes 300,000,000 each. The single box is refused "one piece already" | NOT RUN |
| AR13 | Ask to keep on: run AR1, AR4, AR8 and AR12, answering Discard each time | Each is taken back whole: no pyramid or wall left, the box its old size, the union one solid again | NOT RUN |
| AR14 | AR1-AR13 on AutoCAD 2025/2026 and 2021-2024 | As AR1-AR13 | NOT RUN (no PC with those versions yet) |

## Group AI - The drawing tools: UCS on every draw and modify tool, batch fills, arc breaks, closed multilines, control-point splines (AutoCAD 2027, this PC)

Added on 2026-11-21 ([D-96](DECISIONS.md), [D-97](DECISIONS.md); issues #50, #51, #52, #55, #56).
Built and tested offline only (`tests/test_draw_ucs.py`, `tests/test_batch_fills.py`,
`tests/test_break_arcs.py`, `tests/test_drafting_plugin.py`, and the C# `SplineCheckTests`); the
plug-in operations `close_multiline`, `add_cv_spline` and `edit_spline_fit_points` build for all three
targets but have never run. Needs the plug-in rebuilt and reinstalled, and the server restarted. Set a
plan UCS first for AI1-AI3: `autocad_set_ucs(mode='origin', origin=[1000,500], angle=30)`.
**Every row below is NOT RUN.**

| Row | Do | Pass looks like | Result |
|---|---|---|---|
| AI1 | On the turned UCS: `autocad_draw_rectangle(corner1=[0,0], corner2=[2000,1000], coords='ucs')`, `autocad_draw_arc(center=[0,0], radius=500, start_angle=0, end_angle=90, coords='ucs')`, `autocad_add_text(text='A', position=[0,1500], rotation=0, coords='ucs')`, `autocad_insert_block(<any block>, position=[3000,0], rotation=0, coords='ucs')`; then PLAN, current UCS | Seen square to the UCS: the rectangle 2000 along its X and 1000 up, the arc a quarter from its X to its Y, the text and block reading along its X. `converted_from_ucs` names the 30 degree UCS. In the world (PLAN World) all four are turned 30 degrees about 1000,500 | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): on a UCS turned 30 degrees: the rectangle's sides are 2000 at 30 and 1000 at 120, the arc runs 30 to 120 about the UCS origin, the text and the block read at 30 degrees on their UCS points, and every answer names the 30 degree UCS. PLAN, World was not looked at (the numbers are the world's); back to the world UCS |
| AI2 | On the turned UCS: `autocad_add_dimension(dimension_type='horizontal', point1=[0,0], point2=[2000,0], text_position=[1000,-300], coords='ucs')`; `autocad_move_entities(<rectangle>, displacement=[0,1200], coords='ucs')`; `autocad_rotate_entities(<rectangle>, base_point=[0,0], angle=15, coords='ucs')`; `autocad_array_entities(<circle>, rows=2, columns=3, row_spacing=400, column_spacing=600, coords='ucs')` | The dimension reads 2000 along the UCS X, 300 below; the rectangle moves straight up the screen and turns 15 degrees about the UCS origin; the six circles sit on a grid square to the UCS | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): on a UCS turned 30 degrees: the dimension reads 2000, the rectangle moved 1200 up the UCS and turned 15 about its origin (first corner and side angle 45 as worked out), the six circles sit on the 600 x 400 grid square to the UCS. Where the dimension's text sits (300 below) was not looked at; back to the world UCS |
| AI3 | `autocad_set_ucs(mode='origin', origin=[0,0,3000])`, then `autocad_draw_polyline(points=[[0,0],[1000,0],[1000,1000]], coords='ucs')`; LIST it | Elevation 3000. Then a flipped UCS (UCS X, 180): `autocad_add_text(..., coords='ucs')` is refused naming "flipped" and nothing is drawn; `autocad_draw_arc(..., coords='ucs')` draws the arc that looks right in that view | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): UCS raised to 3000: the polyline's elevation reads 3000; a flipped UCS (Y down): add_text refused naming 'flipped', nothing drawn. The arc drawn on the flipped UCS was not looked at (it is judged by how it reads in that view); back to the world UCS |
| AI4 | `autocad_batch_draw(operations=[{"type":"hatch","points":[[0,0],[100,0],[50,80]],"color":1},{"type":"hatch","points":[[200,0],[300,0]],"bulges":[0,1]},{"type":"hatch","points":[[400,0],[600,0],[600,200],[400,200]],"holes":[[[450,50],[550,50],[500,150]]]}])` | Three solid fills: a red triangle, a filled half-round, a square with an empty triangle in it. `created: 3`, `failed: 0`; LIST says HATCH, pattern SOLID, not associative; one Ctrl+Z takes all three | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): 3 solid hatches created, 0 failed: the triangle red with area 4000 and one loop, a half-round, and the square with two loops (its outline and the triangular hole). Not associative, the shapes on screen and one Ctrl+Z were not looked at |
| AI5 | `autocad_batch_draw(operations=[{"type":"mtext","position":[0,0],"text":"NOTE 1\\PNOTE 2","width":2000,"height":250,"attach":"middle_center"},{"type":"mtext","position":[0,-1000],"text":<a 600-character note>,"width":3000}])` | Two MTEXTs: the first two lines centred on 0,0; the second holds the whole 600 characters, wrapped at 3000 | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): 2 mtexts: the first holds NOTE 1 and NOTE 2, attached at its middle on 0,0; the second holds all 600 characters, 3000 wide |
| AI6 | With DIMSCALE 50: `autocad_batch_draw(operations=[{"type":"dimension","point1":[0,0],"point2":[5000,0],"text_position":[2500,-800]},{"type":"dimension","dimension_type":"vertical","point1":[0,0],"point2":[300,3000],"text_position":[-800,1500],"text_override":"<> TYP"}])` | An aligned dimension reading 5000, 800 below; a vertical one reading 3000 TYP; both in the current dimension style and sized as DIMSCALE 50 (not tiny); DIMEDIT / grips work on them. Then the same with `coords='ucs'` on the 30 degree UCS and a style with DIMTIH on: the text reads along the UCS's X, not the world's (group 51). Also: was an entmade DIMENSION with no block name (group 2) accepted? | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): both dimensions made (so AutoCAD took a DIMENSION entmade with no block name); the aligned one reads 5000, the vertical one 3000 with the text '<> TYP'. DIMSCALE was left as it is (setting it is an Admin step), so their size on screen, DIMEDIT, grips, and the same on the turned UCS with DIMTIH on were not looked at |
| AI7 | A polyline pipe run with a quarter bend (`autocad_batch_draw` polyline with a 0.4142 bulge) and a valve block inserted on the bend; `autocad_break_at_blocks(block_handles=[valve], gap=20)` | The run is cut either side of the valve's box; both pieces still bend on the same arc (LIST: same centre and radius); the valve sits in a clean gap. Then a closed circle-like polyline with a block on it: one open polyline is left, not two | NOT RUN |
| AI8 | `autocad_draw_multiline(points=[[0,0],[4000,0],[4000,3000],[0,3000]], scale=200, closed=true)` | `mitred: true`, no warning; the last corner at 0,0 is mitred like the other three (zoom in: no overlap); LIST says closed; one Ctrl+Z takes it | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): closed 4000 x 3000 multiline, scale 200: mitred true, closed true, 4 vertices, no warning. The last corner zoomed in and one Ctrl+Z were not looked at |
| AI9 | The same with the server on `--no-bridge` | Drawn with the first point repeated; `mitred: false` and the warning says the plug-in is not in the job | NOT RUN |
| AI10 | `autocad_draw_spline(points=[[0,0],[1000,1500],[3000,1500],[4000,0],[5000,800]], method='control_points', degree=3)`; LIST; SPLINEDIT shows the control vertices | One SPLINE, degree 3, 5 control points at those places, starting at 0,0 and ending at 5000,800; the curve touches only the ends; no fit points | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): one SPLINE, degree 3, 5 control points, no fit points. That it starts at 0,0 and ends at 5000,800 with only the ends on the curve (SPLINEDIT) was not looked at |
| AI11 | The same with `closed=true`, then degree 1 and degree 2 | Closed: the curve comes round with no corner at 0,0 (zoom in), LIST says closed (note what it says about periodic). Degree 1: straight lines through the points | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): closed: LIST says closed; degrees 1 and 2 come out as asked (closed: 7 control points, degree 3; degree 1: 5 control points; degree 2: 5 control points). Whether the closed curve has no corner at 0,0 (zoomed in) and what it says about periodic were not looked at |
| AI12 | A fit spline (G1), then `autocad_edit_spline(handle, edits=[{"move":1,"to":[1000,800]},{"insert":4,"point":[4000,0]},{"remove":0}])`; `autocad_get_entity` before and after | Same handle; the fit points are exactly those in `points` (the second moved, one added after the last, the first gone); the curve passes through them; one Ctrl+Z puts it back. **Note whether `insert` at the count added after the last point**, and on a closed fit spline whether `fit_points` lists the first point again at the end | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): same handle; the fit points read back as the second moved, one added after the last (`insert` at the count did add after the last point, as the row asks to note) and the first gone. One Ctrl+Z and a closed fit spline's seam were not tried |
| AI13 | `autocad_edit_spline` on the AI10 control-point spline, and with `{"move": 9, ...}` on the G1 spline | Both refused before anything changes: no fit points; point 9 off the end | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): both refused before anything changed: '2E1: this spline has no fit points: it was drawn by its control points' and '2E3: edit 0 moves point 9, but the spline has 4 (0 to 3). Nothing was changed.'; the fit points are as they were |
| AI14 | `autocad_make_shape(shape='section_mark', settings={"length":3000,"filled":true})` and `north_arrow`, `scale_bar`, `level_mark` with `filled: true` | Solid arrowheads, a half-filled north point, every other scale-bar division filled, a solid level triangle; each fill exactly inside its outline | NOT RUN |

## Group AN - Multileader and table styles made by the plug-in (AutoCAD 2027, this PC)

Added on 2026-11-21 ([D-104](DECISIONS.md), [D-105](DECISIONS.md); issue #68). Built and tested
offline only (`StylePlansTests.cs`, `tests/test_create_styles_plugin.py`; the add-in compiles against
the 2021, 2025 and 2027 reference assemblies). Needs the plug-in built from this change (it knows the
operations `multileader_style` and `table_style`), reinstalled, and the server restarted. Work in a
scratch metric drawing. **Every row below is NOT RUN.**

| Row | Do | Pass looks like | Result |
|---|---|---|---|
| AN1 | `autocad_create_styles(multileader_styles=[{"name": "HERON-LABEL-50", "text_height": 2.5, "scale": "1:50", "current": true}])`, then open MLEADERSTYLE | The row says `created: true`, `attachment: underline_bottom_line`, `arrow: closed_filled`, arrow size and dogleg 2.5, `scale: 50`, `current: true`. In the dialog: content Mtext, text height 2.5, left **and** right attachment "Underline bottom line", arrowhead Closed filled 2.5, "Automatically include landing" ticked, landing distance 2.5, "Specify scale" 50, and it is the current style. **Write down the landing gap it shows** (AutoCAD's own default) | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): created: underline_bottom_line, closed_filled, arrow and landing 2.5, scale 50, current (CMLEADERSTYLE LC-AN1-LABEL-50). The MLEADERSTYLE dialog was not opened |
| AN2 | After AN1, `autocad_add_multileader(landing=[1000,1000], arrows=[[0,0]], text="2 NOS FCU")` (it uses the current style) | The note's text sits on the landing line, the line running under the text (TLD look); text 125 high on screen (Properties: 2.5, scale 50); no `not_set` | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): the note took LC-AN1-LABEL-50, text 125 high (2.5 x 50), nothing in not_set. Where the line runs under the text was not looked at |
| AN3 | `autocad_create_styles(text_styles=[{"name": "ROMANS", "font": "romans.shx"}], multileader_styles=[{"name": "TAG-DOT", "text_style": "ROMANS", "text_height": 2.5, "arrow": "dot", "arrow_size": 1.5, "landing_gap": 0.5, "attachment": "middle"}])` in a drawing that has never used the dot arrow | Both made in one call; `arrow_block_added: "_DOT"`; the dialog shows text style ROMANS, arrowhead Dot 1.5, landing gap 0.5, attachment "Middle of multi-line text". **Then SETVAR DIMBLK**: empty (closed filled) as before, and the DIMSTYLE dialog shows **no** "Style overrides" | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): both made in one call; dot 1.5, gap 0.5, attachment middle; arrow_block_added '_DOT' (None when an earlier row had used the dot); DIMBLK unchanged ('') |
| AN4 | AN3, then Ctrl+Z once | The text style, the multileader style and the `_DOT` block are all gone in one step (one undo mark round COM and the plug-in). **If it takes more than one Ctrl+Z, write how many** | NOT RUN |
| AN5 | `autocad_create_styles(multileader_styles=[{"name": "HERON-LABEL-50", "text_height": 3.5}])` after AN1; then the same with `replace=true` | First: the row says `created: false` and "already ... Pass replace=true", nothing changed. Second: `created: false`, text height 3.5; the dialog shows 3.5 and the scale back at 1 (a replaced style takes the same defaults as a new one) | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): without replace: created false, 'Pass replace=true', nothing changed; with replace: height 3.5 and the scale back at 1 |
| AN6 | `multileader_styles=[{"name": "BAD", "text_height": 2.5, "text_style": "NOPE"}, {"name": "GOOD", "text_height": 2.5}]` | BAD's row: "no text style called 'NOPE' ... Nothing was changed."; GOOD is made; MLEADERSTYLE lists GOOD, not BAD | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): BAD refused 'no text style called ...', GOOD made; making BAD afterwards found none there. MLEADERSTYLE was not opened |
| AN7 | `autocad_create_styles(table_styles=[{"name": "SCHEDULE-50", "text_height": 2.5, "scale": "1:50", "alignment": "left", "current": true}])`, then open TABLESTYLE | `text_heights` 125 / 125 / 125, `margins` 41.67 both (125 / 3), alignment title and header `middle_centre`, data `middle_left`, `current: true`. In the dialog, for Title, Header and Data: text height 125, alignment Middle Center / Middle Center / **Middle Left**, horizontal and vertical margins 41.67; it is the current table style | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): text 125 / 125 / 125, margins 41.67, title and header middle_centre, data middle_left, current (CTABLESTYLE LC-AN7-SCHEDULE-50) |
| AN8 | After AN7, `autocad_add_table(position=[0,0], title="AHU SCHEDULE", headers=["TAG","CFM"], rows=[["AHU-1","2000"]], style="SCHEDULE-50")` | The table takes the style: text 125 high, in the vertical middle of every cell, data left-aligned; `rows_aligned_middle: 3` | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): the table took LC-AN7-SCHEDULE-50, rows_aligned_middle 3. The text height and left data were not read cell by cell |
| AN9 | `table_styles=[{"name": "NO-TITLE", "text_height": 2.5, "title_row": false, "header_row": false}]`, then `autocad_add_table` with that style and rows only | `title_row: false`, `header_row: false`; the dialog's "Title" / "Header" rows show as off (the style's suppress flags); the new table starts with a data row | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): title_row false, header_row false; the table starts with a data row (2 rows, both data). The dialog was not opened |
| AN10 | `table_styles=[{"name": "A", "text_height": 2.5, "alignment": "top left"}]`, then `multileader_styles=[{"name": "B", "text_height": 2.5, "scale": 0.02}]`, then `multileader_styles=[{"name": "C", "text_height": 2.5, "arow": "dot"}]` | A's row: "... vertical middle ...", B's: "'0.02' could be a ratio or a scale factor ... '1:50'", C: refused before anything ("arow is not an option"). None of the three is in the drawing | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): A: 'vertical middle'; B: 'could be a ratio or a scale factor ... 1:50'; C: 'arow is not an option'; none of the three was kept |
| AN11 | With Changes **off**: AN1 again | Refused by the padlock before anything; MLEADERSTYLE unchanged | NOT RUN |
| AN12 | AN1 with a plug-in built before this change | Refused: "Heron in AutoCAD does not have the operation 'multileader_style'. Update Heron ..."; nothing changed. With a text style in the same call: the text style is made and the multileader row carries that message | NOT RUN |
| AN13 | `autocad_add_table(position=[0,0], rows=[["A"]], style="NOPE")`, then `autocad_add_multileader(landing=[500,500], arrows=[[0,0]], text="X", style="NOPE")` | Each refused: "no ... style called 'NOPE' ... Make it with autocad_create_styles ... Nothing was left in the drawing." No empty table or bare leader in model space (`autocad_list_entities`), #191 | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): both refused with 'Nothing was left in the drawing'; the drawing still has 2 objects, as before |

## Group AX - The palette's Undo and the UNDO mark, answers after a restore (D-130) (AutoCAD 2027, this PC)

Added on 2026-11-23 ([D-130](DECISIONS.md); issues #206, #209, #244). Built and tested offline only
(bridge tests and Python tests). **Nothing here has run in AutoCAD.** The plug-in changed: build and
install it first. Changes on. Use a scratch drawing with UNDO on (UNDOCTL 5). **Every row below is NOT RUN.**

| Row | Do | Pass looks like | Result |
|---|---|---|---|
| AX1 | Ask to Keep on. Draw a line with Heron and press Keep. Open the Heron palette and press Undo on its card | The line goes; nothing drawn before it goes; `addin-*.log` says `palette undo: ... (_.UNDO _Back)` | NOT RUN |
| AX2 | Ask to Keep on. Draw a circle by hand. Start `LINE` in AutoCAD and leave it at its prompt, then ask Heron to draw a rectangle (if the job runs, press Keep), then finish your LINE | The palette's Undo for the rectangle, if offered, is `_.UNDO 1` in the log, never `_Back`; your circle and your line stay | NOT RUN |
| AX3 | As AX2, but press Discard | The answer says AutoCAD was in a command when the job began, not "UNDO is off (UNDOCTL)" | NOT RUN |
| AX4 | Ask to Keep off. Erase 4 objects with Heron (`autocad_delete_entities`) and answer "bring them back" | First line NOTHING CHANGED, saying all 4 were brought back; `heron_changes` erased 0; `autocad_activity` says erased 0; `autocad_undo_last` says there is nothing to undo | NOT RUN |
| AX5 | Ask to Keep off. A Heron job that erases some objects and adds others (for example an `autocad_sequence` that draws a line and erases two others; not join, explode, trim or break, whose question is "Keep the change, or undo the whole change?" since D-136, Group BC), answer "bring them back", then look at the palette card | First line DONE with erased 0; the card has no Undo button; `autocad_undo_last` says there is nothing to undo; the restored objects stay | NOT RUN |
| AX6 | Ask to Keep on. Draw a line with Heron and Keep. Then ask Heron to move a handle that does not exist (it refuses). Then `autocad_undo_last` | It says there is nothing to undo; the line stays | NOT RUN |
| AX8 | Ask to Keep on. Start `LINE` and leave it at its prompt, ask Heron to move an object, press Keep when asked, then look at the palette card and call `autocad_undo_last` | The card has no Undo button (the question's zoom is the last step); `autocad_undo_last` refuses, naming the zoom | NOT RUN |
| AX7 | After AX3 or any OUTCOME UNKNOWN job, `autocad_gaps` | That job's advice says to look at the drawing (or remove by hand), never "Press Esc, then try again" | NOT RUN |

## Group AZ - Select, Zoom, show and the Keep question: only drawing objects in the space in front (D-132) (AutoCAD 2027, this PC)

Added on 2026-11-23 ([D-132](DECISIONS.md); issue #234). Built and tested offline only (bridge tests,
`ShowPickTests`). The last column says which rows have run in AutoCAD. The plug-in changed: build and install it first.
Changes on, a chat connected, Heron pressed, the Heron palette open (`HERONPALETTE`). Each row also
passes only if `addin-*.log` has no `eInvalidInput` and no `Palette select:` / `Palette zoom:` error.
Run X3 and X25 in Group X in the same session. **Every row below is NOT RUN.**

| Row | Do | Pass looks like | Result |
|---|---|---|---|
| AZ1 | Ask to Keep off. In a drawing with no `_DOT` block yet, one `autocad_sequence` that makes a multileader style with arrow `dot` (`autocad_create_styles`) and draws two lines. Press **Select**, then **Zoom** on its card | Select: the two lines selected; the line under the list says "Selected 2 objects. N could not be selected: N are inside a block definition." (N is the arrow block's parts) Zoom: the view frames the two lines, still selected | NOT RUN |
| AZ2 | In a fresh drawing, ask the chat for a multileader style with arrow `dot_blank` and nothing else. If its card shows Select and Zoom, press each | Nothing selected, nothing zoomed; the line says "Nothing of this job can be selected here: N are inside a block definition."; no error. If the card has no buttons, record that (the job counted no objects) | NOT RUN |
| AZ3 | Draw a circle with the chat on the Model tab. Switch to a layout tab (not inside a viewport) and press **Select** on its card; then double-click inside a viewport and press **Zoom** | On the layout: "Nothing of this job can be selected here: 1 is on another layout or the Model tab. Switch to the tab they are on and press again." Inside the viewport: the circle is selected and the viewport frames it | NOT RUN |
| AZ4 | Ask the chat to set an attribute on a block (`autocad_set_attributes`), then press **Select** on its card | The block reference is selected (one object), not an error | NOT RUN |
| AZ5 | Ask to Keep **on**. In a drawing with no `_OPEN` block, one `autocad_sequence` that makes a multileader style with arrow `open` and draws one line; when the Keep box shows, look, then press **Discard it** | The box **does** appear (before the fix it could be skipped and the job discarded silently); it says "The object it made or changed is selected and in view." with the line selected; Discard removes the line, the style and the arrow block | NOT RUN |
| AZ6 | `autocad_show` with the handles of a line, a layer (from `autocad_list_layers`) and an erased object, then again with `isolate=true` | First: `shown` 1, the layer in `not_selectable` with reason `not_a_drawing_object`, the erased one in `not_found`; the line selected and framed. With isolate: only the line stays on screen; `end_isolation=true` brings the rest back. With only the layer handle and `isolate=true`: `shown` 0, `isolated` false, and no command left waiting at "Select objects" | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): the line shown (1), the layer in not_selectable as not_a_drawing_object, a handle that is not in the drawing in not_found (a made-up handle, not an erased object: erasing one brings Heron's erase question); isolating the line answered isolated true and end_isolation brought it back; the layer alone: shown 0, isolated false. What the screen shows and that no command was left at 'Select objects' were not looked at |

## Group AY - Installer and release polish (D-131) (a shared Windows server, not this PC)

| Row | Do | Pass looks like | Result |
|---|---|---|---|
| AY1 | On a shared Windows server (Remote Desktop or Citrix) where a colleague has AutoCAD open in their own session and you have none: run `HeronAutoCAD-<version>-setup.exe`, then `Install.bat` from the zip, then Uninstall | Neither stops with "AutoCAD is open". Both finish. | NOT RUN |
| AY2 | Same server, now open your own AutoCAD, disconnect your Remote Desktop session without closing AutoCAD, sign in again and run the setup and `Install.bat` | Both stop with "AutoCAD is open. Close AutoCAD... Nothing was changed." | NOT RUN |
| AY3 | Download a release's `checksums.txt` and files onto Linux or macOS and run `sha256sum -c checksums.txt` | Each file says `OK` | NOT RUN |

## Group AV - Busy refusals in block, table, light and copy tools; save_view and a sheet's view (D-128) (AutoCAD 2027, this PC)

Added on 2026-11-23 (D-128, issues #189 and #190). Built and tested offline only
(`tests/test_busy_block_table_light_copy.py`, `tests/test_save_view_layout.py`). Server only: restart the
server after pulling; no plug-in build is needed. To keep AutoCAD busy past the message filter's 3 s,
open the Options dialog (OP) and leave it open. **Every row below is NOT RUN.**

| Row | Do | Pass looks like | Result |
|---|---|---|---|
| AV1 | A block with 4 inserts that carry attributes. Options dialog open, `autocad_sync_attributes(block=...)` | "AutoCAD stayed busy ... press Esc"; no list of skipped inserts, no "touched"; after closing the dialog the same call syncs all 4 | NOT RUN |
| AV2 | Options dialog open, `autocad_table_from_excel` on a .csv, then `autocad_set_table_cells` on a table | Each says "AutoCAD stayed busy" (nothing written yet); never "DONE" with cells in `not_set` or `refused` | NOT RUN |
| AV3 | Options dialog open, `autocad_set_render_exposure(exposure=7)`, then `autocad_list_lights` | Both say "AutoCAD stayed busy"; never "This AutoCAD did not answer for EXPVALUE" and never a null exposure | NOT RUN |
| AV4 | Two drawings open, Options dialog open, `autocad_copy_from_drawing` for 2 handles that exist | "AutoCAD stayed busy"; never "has nothing with the handle(s)"; nothing copied | NOT RUN |
| AV5 | In a layout tab save a view named DETAIL-A (VIEW, New, in paper space). On the Model tab: `autocad_save_view(name="DETAIL-A", corner1=[0,0], corner2=[100,50], replace=true)`, then the same with `from_screen=true` | Refused both times: "'DETAIL-A' is a view of a layout (a sheet) ... nothing was changed"; `autocad_list_views` still lists DETAIL-A and the sheet's viewport that uses it is unchanged | NOT RUN |
| AV6 | On the Model tab save a view PUMP-AREA, then `autocad_save_view(name="PUMP-AREA", corner1=[0,0], corner2=[100,50], replace=true)`, then the same with `from_screen=true` | Both replace it ("replaced": true). With a plug-in from before D-201 both are refused ("did not say which tab") | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): a Model tab view was replaced twice, by corners and from the screen, both 'replaced': true (neither was refused as a layout's view or for not saying which tab). AV5's layout view needs VIEW in paper space by hand |
| AV7 | `autocad_save_view(name="PUMP-AREA", ..., replace=true)` with the Options dialog open | "AutoCAD stayed busy" (or OUTCOME UNKNOWN); the view PUMP-AREA is not left deleted without its replacement | NOT RUN |

## Group RV - Fixes from the review of the 2026-11-21 merges (D-116) (AutoCAD 2027, this PC)

| Row | Do | Pass looks like | Result |
|---|---|---|---|
| RV1 | Admin on. `autocad_send_command` with `expect_box` / `press` on a box that never comes; close the chat (stop the server) before the command ends; then, with no Heron job running, open a box yourself (e.g. OPTIONS) | Heron leaves your box alone; `addin-*.log` shows no "dialog watch" line for it | NOT RUN |
| RV2 | `autocad_export_attribute_sheet`, then in Excel type `0051` and `1:100` over two values, save, `autocad_apply_attribute_sheet` | The attributes read `0051` and `1:100` exactly; nothing listed in `excel_converted` | NOT RUN |
| RV3 | `autocad_sequence` with steps `[autocad_switch_drawing, autocad_draw_line]` | Refused naming step 1; nothing drawn in either drawing | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): refused naming step 1 ('Step 1: 'autocad_switch_drawing' makes another drawing active, so it cannot be a...'); nothing drawn |

## Group AL - A busy AutoCAD past the message filter: never a false failure (AutoCAD 2027, this PC)

Added on 2026-11-21 ([D-100](DECISIONS.md), issue #36). Built and tested offline only
(`tests/test_busy_refusals.py` with fake COM, `tests/test_busy_sweep.py` reading the source).
Server only: restart the server after pulling; no plug-in build is needed. To keep AutoCAD busy
for longer than the filter's 3 s, open the Options dialog (OP) and leave it open, or start a REGEN
of a heavy realistic 3D drawing. **Every row below is NOT RUN.**

| Row | Do | Pass looks like | Result |
|---|---|---|---|
| AL1 | Options dialog open. `autocad_list_layers`, `autocad_list_entities`, `autocad_get_entity` on a circle | Within about 15 s each says "AutoCAD stayed busy ... press Esc"; none comes back with layers marked off, an empty list or `null` values; after closing the dialog each works | NOT RUN |
| AL2 | A UCS rotated 30 degrees. Options dialog open, `autocad_add_solid` (a box, `coords='ucs'`); close the dialog part-way through the wait | Either "AutoCAD stayed busy" and no box, or the box drawn square to the rotated UCS; never a box drawn in the world UCS | NOT RUN |
| AL3 | Ask to Keep on. Options dialog open, `autocad_draw_circle` | REFUSED - "AutoCAD stayed busy ... nothing was changed"; no circle; no "Error executing tool"; Heron's Activity says it ended | NOT RUN |
| AL4 | Ask to Keep on. Draw a circle, start a heavy REGEN in another drawing tab as you press Discard | Either "Discarded" with the circle gone, or OUTCOME UNKNOWN saying to look; never "UNDO is off" and never "Discarded" with the circle still there | NOT RUN |
| AL5 | `autocad_create_layer` for a new name while drawing tabs are switched by hand for 10 s (as Q1, held longer) | Either the layer is made or "AutoCAD stayed busy"; never "Could not create layer ... Call was rejected by callee" | NOT RUN |
| AL6 | During a busy spell part-way through a long edit (`autocad_modify_entity` on 50 objects, switch tabs while it runs) | OUTCOME UNKNOWN - look at the drawing; one Ctrl+Z takes it all back, any layers it unlocked locked again | NOT RUN |
| AL7 | `autocad_add_viewport` on a sheet while a REGEN keeps AutoCAD busy | Object snaps (OSMODE) are as they were afterwards, whatever the answer | NOT RUN |
| AL8 | D-149 (#270, 2026-11-23). Restart the server. The runner draws a line straight into model space, then sets `Radius` on it over COM (a property a line does not have) | Within a second or two: `PropertyRefused`, naming `'Radius'` and saying AutoCAD was not busy; never "Outcome unknown", "stayed busy" or "Lost the COM connection" after ten seconds | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): setting Radius on a line answered in 0.02 s: PropertyRefused: AutoCAD has no property 'Radius' on this object (HandleToObject), so it could not be set. AutoCAD was not busy, so it was not asked again. This |
| AL9 | D-149 (#270). Options dialog open. `autocad_modify_entity` on a line, `layer='0'` | As AL1: "AutoCAD stayed busy ... press Esc" (or the change made once the dialog is closed); never "AutoCAD has no property" or "would not set" | NOT RUN |
| AL10 | D-153 (#280, 2026-11-23). Restart the server. The runner draws a line straight into model space, then reads `Radius` off it over COM (a member a line does not have) | Within a second or two: `MemberMissing`, naming `'Radius'` and saying AutoCAD was not busy; never "Outcome unknown", "stayed busy" or "Lost the COM connection" after ten seconds | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): reading Radius off a line answered in 0.02 s: MemberMissing: AutoCAD has no property or method 'Radius' on this object (HandleToObject), so it could not be read. AutoCAD was not busy, so it was not asked ag |
| AL11 | D-153 (#280). Options dialog open. `autocad_get_entity` on a circle | As AL1: "AutoCAD stayed busy ... press Esc" (or the circle read once the dialog is closed); never "AutoCAD has no property or method" | NOT RUN |

## Group AD - Overkill, boundary, eTransmit, underlays and clips (AutoCAD 2027, this PC)

Added on 2026-11-21 for issues #112, #104, #118 and #114 (row AD13 on 2026-11-23 for #159, [D-146](DECISIONS.md); AD14, AD15 for #160, [D-150](DECISIONS.md)) ([D-84](DECISIONS.md), [D-85](DECISIONS.md),
[05 §35](05-known-limits.md#35-overkill-boundary-etransmit-underlays-and-clips-have-their-own-limits)).
Built and tested offline only (`tests/test_overkill.py`, `tests/test_cleanup_refs.py`); the plug-in
parts build for all three AutoCAD versions but have never run. Needs the new plug-in installed and
the server restarted. **Every row below is NOT RUN.**

| Row | Do | Pass looks like | Result |
|---|---|---|---|
| AD1 | Open an architect's DWG exported from Revit. `autocad_overkill` (no confirm), then `autocad_show` on three of the listed handles | A list by handle with reasons; the shown ones really lie on the kept line; the drawing is unchanged (nothing in Ctrl+Z, no erase question) | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): listed the copy and the short line, both kept on 331 (332: a copy of line 331; 333: lies inside line 331); both lie on it and autocad_show found them; the drawing is unchanged. On runner-made lines, not an architect's Revit export |
| AD2 | Same options with `confirm=true`; answer the erase question "keep them erased"; then Ctrl+Z once | Erased and stretched as listed; one undo step; the question names the count; Ctrl+Z brings every line back as it was. Again answering "bring them back": the erased lines return, the stretched ones stay stretched | NOT RUN |
| AD3 | `autocad_attach_underlay` a PNG with `width=42000`; a PDF with `page='2'`; a DWF without `page`; a DGN | The image is 42000 wide (LIST); page 2 of the PDF shows at the insertion point, scale and rotation asked; DWF and DGN show (write which sheet / model the DWF took); each on the layer asked; one undo step each | NOT RUN |
| AD4 | `autocad_clip_reference` the image to two corners, then `remove=true` | Only the inside of the rectangle shows; the clip comes off and the whole image shows | NOT RUN |
| AD5 | An xref attached at 5000,2000, scale 2, rotation 30. Draw a closed polyline with one arc over part of it; clip the xref to it. Then XCLIP > Generate polyline | The xref shows only inside the polyline; XCLIP's generated outline lies on the drawn one (arc in short steps) | NOT RUN |
| AD6 | A PDF underlay rotated 45, scale 0.5: clip it to a rectangle, then `remove=true` | The clip lies on the rectangle in the world (not shifted, not turned); remove shows the whole sheet | NOT RUN |
| AD7 | On the big plan that hung -BOUNDARY: `autocad_trace_boundary` inside one room with a `window` round it. Time it. Then the same with no window, zoomed to extents | With the window: the outline in a few seconds, area as LIST gives, the view back where it was, no BOUNDARY on the command line. Zoomed out with no window: refused over most_objects, nothing traced. Also write whether a room outside the window but on screen before the zoom changed the result | NOT RUN |
| AD8 | A room with a column inside: trace with `islands=true`, then `make='region'` | Polyline: outline + one island, `net_area` = outline - column. Region: one region with the hole, its area = `net_area` | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): outline 12,000,000, one island 160,000, net_area 11,840,000; the region read back has the hole, area = net_area |
| AD9 | On the big plan, trace with `timeout=1` and a window round the whole floor (raise `most_objects`) | Heron says it stopped waiting after 1 s; when AutoCAD finishes, at most one outline is made; a second call is not run twice | NOT RUN |
| AD10 | A saved drawing with a nested xref, a JPG, a PDF underlay, an SHX text style and a .ctb: `autocad_etransmit`. Unzip it on another PC (or rename the project folder) and open the drawing | The zip holds the drawing, both xrefs, the image, the PDF, the .shx, PlotStyles/x.ctb and the report; on the other PC every xref, image, underlay and font is found from the drawing's folder | NOT RUN |
| AD11 | `autocad_etransmit` on an unsaved drawing; on a saved one with Publish off; with `list_only=true` | Unsaved: refused, "save it first". Publish off: refused naming Publish, no file. list_only: the list, no file written | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): unsaved: refused, 'Save it first'; list_only: the list (the drawing in it), nothing written. The Publish-off refusal was not tried: it needs Publish off, this row Publish on |
| AD12 | With the 1.7.0 plug-in still installed: attach a PDF, clip an xref, trace a boundary, eTransmit | Each says the plug-in does not have the operation and to update it; nothing changes in the drawing | NOT RUN |
| AD13 | Draw a polyline 0,500 > 0,0 > 1000,0 > 400,0 (its tail goes back along the last segment) and one with a spike part way along (0,0 > 10,0 > 10,5 > 10,0 > 20,0). `autocad_overkill(tidy_polylines=true)`, then the same with `confirm=true` and its `plan_id`; then Ctrl+Z once. Also a polyline whose width changes along it, doubled the same way | Dry run: the first under `rebuild` with segment 2 going, the spike and the varying-width one under `left` with why; nothing changed. Confirm: the same handle now 0,500 > 0,0 > 1000,0 (3 vertices, length 1500), no erase question; the spike one unchanged. Ctrl+Z once brings back all 4 vertices | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): the dry run listed segment 2 of 2D8 going and left it at 4 vertices; the confirm rebuilt the same handle to 3 vertices, length 1500, nothing erased. Ctrl+Z (one step back) was not tried by the runner |
| AD14 | With the new plug-in: a saved drawing with an xref saved as a full path in another folder (one with its own image), a JPG and a PDF underlay saved as full paths. `autocad_etransmit(as_zip=false)`. Open the packed drawing (from the pack folder) and its XREF palette; then the original's | `paths.rewritten` true; in the packed drawing the xref, image and PDF show their bare file name as saved path and load from the pack folder; the packed xref's own image too; the original drawing (and its file date) unchanged, its paths as before; no `heron-etransmit-` folder left in %TEMP%; the DWG version of the packed copy is the original's | NOT RUN |
| AD15 | With the plug-in from before #160 installed: `autocad_etransmit` | The pack is made as before (paths as saved), `paths.rewritten` false with the reason (update the plug-in) | NOT RUN |

## Group B - AutoCAD 2025 / 2026 (.NET 8 build)

Rows B1-B19 = A1-A19 on AutoCAD 2025 and on 2026, and H1-H13 on each. **NO MACHINE.**

## Group C - AutoCAD 2021 to 2024 (.NET Framework 4.8 build)

Rows C1-C19 = A1-A19 on each of 2021, 2022, 2023, 2024, and H1-H13 on each. **NO MACHINE.** Look first at C1 and C3:
the .NET Framework build loads System.Text.Json and its helpers from the bundle folder (an
AssemblyResolve fallback), so a missing-DLL error would show there, in the add-in log.

## Group BN - AutoCAD 2020 (.NET Framework 4.7 build, D-159)

Rows BN1-BN19 = A1-A19 on AutoCAD 2020, and H1-H13 on it. **NO MACHINE.** The build is the same source
compiled against AutoCAD 2020's reference (`AutoCAD.NET` 23.1.0), laid out in `Contents/R23` for R23.1 only.
Look first at BN1 and BN3, as for group C: this build too loads System.Text.Json and its helpers from the
bundle folder. A compile proves only that every call Heron makes exists in 2020's reference; what AutoCAD
2020 does with it is unproven. `autocad_import_pdf` should refuse on 2020 with nothing typed (its
questions were checked for 2021-2027 only).

## Server items not provable offline

| Row | Do | Pass looks like | Result |
|---|---|---|---|
| S1 | Make AutoCAD busy mid-batch (open a dialog during a large `autocad_batch_draw`) | `Outcome unknown...` and no duplicate geometry | NOT RUN |
| S2 | `autocad_check_standards` on a real project drawing with a rules file | Findings match a manual check of 5 random layers | NOT RUN |
| S3 | `autocad_extract_attributes` on the CCTV package (CAM blocks), CSV | One row per camera, tags as columns | NOT RUN |
| S4 | `autocad_add_hatch` with `pattern="ANSI31"`, then `"AR-CONC"` and `"SOLID"`, round a closed polyline | Each is a real hatch of that pattern (LIST shows the name). Before 2026-10-28 the pattern type sent was 0 (user-defined), which AutoCAD refuses for a named pattern | NOT RUN |
| S5 | `autocad_set_variable(name="LIMMAX", value="42000,29700")` with Admin on; `autocad_drawing_setup(limits=[[0,0],[42000,29700]])` | Both land: LIMMAX reads 42000,29700 in SETVAR. Points now go as an array of doubles; before, the text or a plain pair was sent | NOT RUN |
| S6 | `autocad_purge(target="text_styles")` on a drawing with an unused text style | The style is gone and AutoCAD is back at `Command:`. The answer is now `_ST` (the capitals of "textSTyles"); it was `_STyles` | NOT RUN |
| S8 | A sheet where `(vla-get-PaperSpace (vla-get-ActiveDocument (vlax-get-acad-object)))` throws (seen 2026-11-09 after a viewport hung on a sheet made with Layouts.Add); `autocad_status` | Status answers, `paper_space_entities` from the layout's block (or null), instead of "Exception occurred" | NOT RUN |
| S9 | Same sheet; `autocad_add_viewport(scale='1:25', centre=[...], paper_centre=[338,300], paper_width=560, paper_height=420)` | A viewport is made through MVIEW, aimed and scaled 1:25 and locked, and its handle comes back | NOT RUN |
| S10 | `autocad_run_lisp` with a 2,100-character expression that is one form | Refused at once with "split it", nothing sent to AutoCAD (several forms are cut and sent since D-76: Z2) | NOT RUN |
| S7 | On a UCS turned 23 degrees, with `coords="ucs"`: `autocad_transform_3d` move `[1000,0,0]`, `autocad_slice_solid` `plane="vertical_x"`, `autocad_extrude_profile` revolve about `[1,0,0]`, `autocad_dimension_run` horizontal, `autocad_add_solid` box 1000 x 600 | Each follows the **UCS** X axis (the box's 1000 side runs along it), not the world one. Before 2026-10-28 the points were turned into the world but the directions and the dimension angle were not | NOT RUN |

## Group BA - Typed text refuses control characters; run_lisp's named box on a busy retry; a stopped job and expect_dialog (D-133) (AutoCAD 2027, this PC)

Added on 2026-11-23 ([D-133](DECISIONS.md); issues #242 and #210). Built and tested offline only
(`tests/test_typed_text.py`, `tests/test_run_lisp_expect_retry.py`, the bridge test
`A_stopped_job_is_refused_a_named_button_for_a_box`). The last column says which rows have run in AutoCAD. BA1 and BA2 are
server only (restart the server). BA4 needs the plug-in built from this change installed. Changes on for
BA1 and BA2, Admin on for BA3 and BA4. Use a scratch drawing. **Every row below is NOT RUN.**

| Row | Do | Pass looks like | Result |
|---|---|---|---|
| BA1 | `autocad_save_view(name="A\nB", from_screen=true)` (a real line break in the name), then the same with a real Esc (`"A\u001bB"`) and a tab | Each is refused at once: "The view name holds a line break (an Esc character, a tab), which cannot be typed into AutoCAD's command line. ... Nothing was typed."; no view is made, no old view is deleted, `Command:` is free | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): a line break, an Esc and a tab in a view name were each refused ('holds ..., which cannot be typed ... Nothing was typed'); no view made or deleted. `Command:` free was not looked at |
| BA2 | `autocad_save_view(name="LIVING-3D", from_screen=true)`, then again with `replace=true` | Saved as before (the name is typed through `-VIEW _Save`); the second call replaces it; Arabic or accented names without spaces also save | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): saved from the screen, replaced with replace=true, and an accented name saved too. An Arabic name was not tried |
| BA3 | Make AutoCAD busy (orbit a heavy 3D drawing, or start a long REGEN) and run `autocad_run_lisp('(+ 1 2)', expect_box='AutoCAD Message', press='OK')` several times | Either the result `3`, or "AutoCAD stayed busy ..."; **never** "give the box's exact title and one button, once per job" | NOT RUN |
| BA4 | Run a `autocad_send_command` with `expect_box` on a box that really opens (`_-PURGE _A * _N`, `expect_box='Purge - Confirm Purge'`, `press='Yes'`) and, in the middle of it, type HERONSTOP in AutoCAD; then, with Heron stopped, call anything with `expect_box` | The stopped call is refused with the HERONSTOP sentence, nothing sent; after typing HERONSTOP again, the same call works. If the timing cannot be hit, the plain case (call with `expect_box` while stopped) still must be refused | NOT RUN |

## Group BC - Replace edits undo the whole change; isolate an xref layer; the Keep question's zoom (D-136) (AutoCAD 2027, this PC)

Added on 2026-11-23 ([D-136](DECISIONS.md); issues #208 and #212, and the D-132 follow-up). Built and
tested offline only (`tests/test_gate.py`, `tests/test_layer_states.py`, `tests/test_edit2d_tools.py`;
bridge tests `EraseWordsTests.cs`, `JobChangesTests.cs`, `BridgeTests.cs`, `PaletteTests.cs`). **Nothing
here has run in AutoCAD.** The plug-in changed: build and install it, then restart the server. Changes on,
**Ask to Keep off** unless a row says otherwise, the erase question on. A scratch drawing with UNDO on
(UNDOCTL 5). "As before the job" means: the same objects, the same handles, nothing doubled (select all
and count, or LIST at the spot). **Every row below is NOT RUN.**

| Row | Do | Pass looks like | Result |
|---|---|---|---|
| BC1 | Two wall lines A and B end to end: `autocad_join_curves([A, B])`. The box asks; press **Enter** | The box reads "Keep the change, or undo the whole change?", the first choice "Undo the whole change". After Enter: A and B are back as they were (A its old length, B there once, not under a long A); first line NOTHING CHANGED saying Heron undid the whole change; the palette card says discarded with no buttons; `autocad_undo_last` says there is nothing to undo | NOT RUN |
| BC2 | As BC1, but press **Esc**; then again and close the box with its X; then again and leave it until it closes by itself | Each time the drawing is as before the job, as in BC1 | NOT RUN |
| BC3 | As BC1, but press **Keep the change** | One joined line; B stays erased; first line DONE; the note says the modeller chose Keep the change; `autocad_undo_last` then brings A and B back (it goes back to the mark) | NOT RUN |
| BC4 | A plain block: `autocad_explode`, press Enter. Then again, press Keep the change | Enter: the block is back and none of its pieces is left on top of it. Keep: the pieces, no block under them | NOT RUN |
| BC5 | A circle and a line through its centre: `autocad_trim_extend` trim one half, press Enter. Then `autocad_break_curve` on the circle with two points, press Enter | Each time the circle is back and no arc is left on it | NOT RUN |
| BC6 | Turn UNDO off (`UNDO` > Control > None), then `autocad_join_curves` on two lines | REFUSED before anything is sent: it names UNDO off and "Undo the whole change"; the lines are unchanged. Turn UNDO back on (`UNDO` > All) | NOT RUN |
| BC7 | Any other erase: `autocad_delete_entities` on two lines, press Enter | The box is the usual one: "2 objects were erased while this job ran." (D-162), "Bring them back" first; the two lines come back (D-50 as before) | NOT RUN |
| BC8 | Switch **Ask before keeping erased objects** off in Settings, then `autocad_join_curves` on two lines | No box; the join stays; the note says they stay erased without asking. Switch it back on | NOT RUN |
| BC9 | Ask to Keep **on**: `autocad_join_curves` on two lines, press Discard | The Keep or Discard question asks (not the erase box); after Discard both lines are back as before | NOT RUN |
| BC10 | An xref whose layers include `MECH\|M-DUCT`, with layer 0 current: `autocad_isolate_layers(layers=["MECH\|M-DUCT"])`, then `action='unisolate'` | Only the xref's duct layer is seen; layer 0 stays current (turned off); no error. Unisolate puts every layer back | NOT RUN |
| BC11 | Same xref: `autocad_isolate_layers(layers=["MECH\|M-DUCT"], others="freeze")`, then `autocad_list_layers` | Refused, naming the xref layer and others='off' or 'lock'; nothing changed; no HERON-ISOLATE in the layer states | NOT RUN |
| BC12 | Ask to Keep on. Start `LINE` and leave it at its prompt; ask Heron to make a multileader style only (its arrow block cannot be selected), press Keep if the job runs (as in AX8); finish your LINE, then look at the palette card and call `autocad_undo_last` | `addin-*.log` shows `show: ... left out of the selection` and no zoom; the card's Undo and `autocad_undo_last` do not blame a zoom (they may still refuse for another reason, named) | NOT RUN |
| BC13 | A polyline whose width changes along it (PEDIT > Edit vertex > Width on one segment) and a line across it: `autocad_trim_extend` trim it | Still refused in `failed` with "width changes along it" (#212.3 now lets a retryable read error up; this proves a real varying width is not one). Record which error AutoCAD gave in the add-in or server log if any | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): a polyline whose width runs 0 to 20 along one segment: the trim is refused 'width changes along it' (done 0) and the polyline is unchanged. Which error AutoCAD gave in the add-in or server log was not read |

## Group BG - Replace-shaped edits D-136 did not cover: steps of a sequence, and four more tools (D-140) (AutoCAD 2027, this PC)

Added on 2026-11-23 ([D-140](DECISIONS.md); issue #255). Built and tested offline only
(`tests/test_gate.py`, `tests/test_sequence.py`, `tests/test_saved_and_release.py`). **Nothing here has
run in AutoCAD.** Server only (restart the server); the plug-in is the one Group BC needs (it has the
"Keep the change, or undo the whole change?" box). Changes on, **Ask to Keep off**, the erase question
on, a scratch drawing with UNDO on (UNDOCTL 5). "As before the job" is as in Group BC. **Every row below
is NOT RUN.**

| Row | Do | Pass looks like | Result |
|---|---|---|---|
| BG1 | Two wall lines A and B end to end: `autocad_sequence` with step 1 `autocad_draw_line` (any line C) and step 2 `autocad_join_curves([A, B])`. The box asks; press **Enter** | The box is "Keep the change, or undo the whole change?". After Enter the drawing is as before the sequence: A and B as they were, **and no line C**; first line NOTHING CHANGED saying Heron undid the whole change | NOT RUN |
| BG2 | As BG1, press **Keep the change** | Line C and one joined line; B stays erased; first line DONE; `autocad_undo_last` then takes back the whole sequence (C gone, A and B back) | NOT RUN |
| BG3 | Turn UNDO off (`UNDO` > Control > None), then BG1's sequence. Turn UNDO back on afterwards | REFUSED before anything runs, naming the join step ("its step Join ...") and UNDO off; no line C is drawn | NOT RUN |
| BG4 | Save BG1's steps as a saved command (`autocad_saved_command` save, A and B as inputs), then run it on two new lines and press Enter | As BG1: the whole saved command is undone, nothing doubled | NOT RUN |
| BG5 | Two overlapping boxes: `autocad_solid_boolean(operation='union')`, press Enter. Then a plate and a cylinder through it: `subtract`, press Enter | Each time the two solids are back exactly as they were (the first solid at its old volume, no hole, the second there once, not inside a union) | NOT RUN |
| BG6 | A circle: `autocad_make_block` with its handle (keep_originals left out), press Enter. Then again with `keep_originals=true` | Enter: the circle is back, no insert on it, and no new block in the block list. With keep_originals: no erase box at all | NOT RUN |
| BG7 | A hanger block and a line: `autocad_associative_array(pattern='path', path=<the line>, count=4)`, press Enter | The hanger is back once, no array left on it | NOT RUN |
| BG8 | A closed polyline: `autocad_add_region(erase_outlines=true)`, press Enter. Then `erase_outlines` left out | Enter: the polyline is back and no region on it. Left out: no erase box | NOT RUN |

## Group BH - Lengthen; fillet and chamfer between a line and an arc (D-144) (AutoCAD 2027, this PC)

Added on 2026-11-23 ([D-144](DECISIONS.md); issue #154). Built and tested offline only
(`tests/test_edit2d_geometry.py`, `tests/test_edit2d_tools.py`). The last column says which rows have run in AutoCAD.
Server only (restart the server); no plug-in change. Changes on, **Ask to Keep off**, a scratch
drawing in millimetres. The runner measures BH1 to BH9 (`tools/live_check_lengthen.py`). **Every row
below is NOT RUN.**

| Row | Do | Pass looks like | Result |
|---|---|---|---|
| BH1 | A line 0,0 to 1000,0. `autocad_lengthen` mode=delta, value=500, points=[[900,0]]; then delta -200 with points=[[100,0]] | The line runs 0,0 to 1500,0, then 200,0 to 1500,0; same handle and layer; each call is one Ctrl+Z | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): delta +500 at the end near x=900 made 0 to 1500; delta -200 at the end near x=100 made 200 to 1500; same handle, same layer |
| BH2 | Two lines 1000 long. `autocad_lengthen` mode=total value=2400 on one; mode=percent value=50, end=start on the other | 0 to 2400; and 500 to 1000 (the start end moved) | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): total 2400 made the line 0 to 2400; 50 percent at the start end left 500 to 1000 |
| BH3 | An arc 0 to 90 degrees, r 500. `autocad_lengthen` delta = 500 x pi / 4; then percent 50 with end=start | The arc keeps its circle and runs 0 to 135 degrees, then 67.5 to 135; `autocad_measure` of its length agrees with the numbers | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): delta r x pi/4 took the arc from 0-90 to 0-135 on the same circle; 50 percent at the start end left 67.5 to 135 |
| BH4 | A polyline 0,0 - 1000,0 - 1000,500. `autocad_lengthen` delta -700; then delta +200 with end=start | After the first: 800 long, two vertices (`autocad_polyline_info`); after the second: 1000 long, starting at -200,0 | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): delta -700 cut the polyline back over its corner to 800 long (2 vertices); delta +200 at the start made it 1000 long from -200,0 |
| BH5 | An arc 0 to 90 degrees, r 500 at 0,0 and a line 100,300 to 1500,300. `autocad_fillet_chamfer` fillet, handles=[line, arc], radius=50 | A new arc r 50 centred 550 from the big arc's centre and 50 above the line, on the line's layer; the line starts at the tangent point; the big arc still ends at 90 degrees. Then the same two objects with AutoCAD's own FILLET r 50 (click the line on its right, the arc near its top): the same arc | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): r 50 arc centred 424.2641,350.0000: 550 from the big arc's centre, 50 above the line; the line now starts at its tangent point, the big arc still ends at 90 degrees. AutoCAD's own FILLET was not compared |
| BH6 | Two arcs: r 500 at 0,0 from 0 to 90 and r 500 at 800,0 from 90 to 180. Fillet r 50 | A new arc r 50 centred 550 from both centres (above their meeting point); both arcs trimmed to the tangent points | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): r 50 arc centred 400.0000,377.4917, 550 from both centres (tangent from outside to both) |
| BH7 | Two open polylines: 0,0 - 1000,0 - 1000,300 and 1500,900 - 1500,600 - 1300,600. Fillet r 100 | Each polyline still has 3 vertices, ending at 1000,500 and 1100,600; one new arc r 100 at 1100,500 | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): each polyline kept its 3 vertices and was trimmed or extended at its end (to 1000,500 and 1100,600); one r 100 arc centred 1100,500 was added |
| BH8 | BH5's line and arc: chamfer distance=40, distance2=40 | The chamfer line starts 40 along the line from the corner and ends on the arc 40 along it (the angle method with an arc is refused) | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): chamfer 40 / 40: the line end 40 along the line from the corner, the arc end 4.584 degrees (40 along the arc) past it. AutoCAD's CHAMFER takes no arcs, so there is nothing to compare |
| BH9 | Lengthen a closed polyline, a circle, a line by -400 (its whole length), and a line on a locked layer; fillet a circle with a line | Each refused with its reason (closed, not a line / arc / polyline, would vanish, the locked layer named, "two lines ..."); nothing changes and no undo step is opened | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): closed polyline, circle and a cut that would leave nothing refused with their reasons; a locked line refused naming its layer; a circle in a fillet refused; nothing changed |
| BH10 | BH1 to BH5 again with AutoCAD's own LENGTHEN (Delta, Total, Percent) and FILLET typed by hand on the same objects | The same lengths and the same fillet arc; record any difference (the arc end AutoCAD picks when no point is given) | NOT RUN |
| BH11 | AutoCAD 2025 / 2026 and 2021-2024 builds: BH1, BH3, BH5, BH7 | As in AutoCAD 2027 | NO MACHINE |

## Group BL - Fixes from the live run of 2026-12-02 (D-157) (AutoCAD 2027, this PC)

Added on 2026-12-02 ([D-157](DECISIONS.md)). Each row is a tool problem met while playing about 3,400
prepared steps (a 3D house, a 23-sheet architectural set, a 13-sheet electrical SLD set) on AutoCAD
2027 with plug-in 1.9.0 and server 1.11.0. Built and tested offline only. **Nothing here has run in
AutoCAD.** Server only (restart the server); no plug-in change. Changes on, **Ask to Keep off**, a
scratch drawing in millimetres, `autocad_status` first. **Every row below is NOT RUN.**

| Row | Do | Pass looks like | Result |
|---|---|---|---|
| BL1 | `autocad_create_layout` name=BL-1, activate=true. Then `autocad_batch_draw` with one line 300000,0 to 301000,0 (no `space`). Then `autocad_batch_draw` space="paper" with a rectangle 10,10 to 100,60. Then click into a viewport on BL-1 (MSPACE) and run the space="paper" batch again | First batch: the answer says `"space": "model", "layout": "Model"` and a `space_note` that BL-1 was put back; the line is in model space (`autocad_list_entities` on the Model tab finds it; nothing at x 300,000 on BL-1) and BL-1 is in front again. Second: `"space": "paper", "layout": "BL-1"`, the rectangle on the sheet. Third: the rectangle on the sheet, and the viewport active again afterwards. `autocad_make_shape` and `autocad_add_revision_cloud` with a sheet in front land in model space too | NOT RUN |
| BL2 | Draw four closed polylines: A 0,0-1000,0-1000,1000-0,1000; B 1000,0-2000,0-2000,1000-1000,1000 (touching A); C a U shape 3000,0-6000,0-6000,3000-5000,3000-5000,1000-4000,1000-4000,3000-3000,3000; D 4200,1500-4800,1500-4800,2500-4200,2500 (in the U's gap); and E 300,300-700,300-700,700-300,700 (inside A). `autocad_add_hatch` boundary_handles=[A, B, C, D, E], pattern SOLID, layer HATCH-TEST | DONE; four hatches (`handles` has 4): A with E as its island (E stays empty), B, C, and D as its own hatch (not an island of the U); each hatch on HATCH-TEST; `autocad_list_entities` entity_type=hatch on layer 0 finds nothing. Then give two lines that do not join (`autocad_draw_line` twice) as boundary_handles: refused, the answer says "nothing was kept" and the plain line is REFUSED or NOTHING CHANGED, never OUTCOME UNKNOWN; still no empty hatch on layer 0 | NOT RUN |
| BL3 | Admin **off**. `autocad_drawing_setup` new_layout_viewport=false; then `autocad_get_variable` LAYOUTCREATEVIEWPORT; then make a sheet by hand (right-click a layout tab > New Layout) and open it. Admin **on**: `autocad_set_variable` name=LAYOUTCREATEVIEWPORT value=1 (a number, not text); then `autocad_set_variable` name=DIMSCALE value=50 | The setup answers DONE with LAYOUTCREATEVIEWPORT 1 to 0 in `changed`, with only Changes on; the get reads 0; the hand-made sheet opens with no viewport. With Admin on, value=1 passes the schema and the variable reads 1 again; DIMSCALE reads 50.0. (With Admin off, `autocad_set_variable` is still refused naming Admin: that is meant.) | NOT RUN |
| BL4 | **Build and install the plug-in from this branch first** (the sheet is made by the plug-in). `autocad_create_layout` name=BL-4, plotter='DWG To PDF.pc3', paper_size='ISO_full_bleed_A1_(841.00_x_594.00_MM)', orientation=landscape; then `autocad_page_setup` layouts=['BL-4'], paper_size='ISO_full_bleed_A3_(420.00_x_297.00_MM)', orientation=landscape; then the same page setup with paper_size='ISO A1' | Each is DONE. After the first, Page Setup Manager shows BL-4 on ISO full bleed A1 (841.00 x 594.00 MM), landscape, plot not turned; after the second ISO full bleed A3 (420 x 297); after the third the A1 again. The short name 'ISO A1' still works as before | NOT RUN |
| BL5 | **Build and install the plug-in from this branch.** New drawing (`autocad_create_drawing`), `autocad_status`, `autocad_zoom` extents, then at once `autocad_batch_draw` with one closed polyline (a 10-point symbol outline) and then `autocad_make_block` on it. Repeat on another new drawing with `autocad_run_lisp` `(setvar "CTAB" "Model")` instead of the zoom. Then, while a batch is waiting, look at the command history (F2) | Each batch answers within a few seconds with the polyline drawn once (`autocad_list_entities` counts 1). If AutoCAD still sits on the first try, the answer carries `retried` (the first try called off after 15 s, the batch sent once more) and the polyline is still there **once**, never twice; nothing more appears in the next minute. If it never starts at all, the answer says "nothing was drawn ... called off" and the drawing has nothing new. Record which happened: it tells whether the nudge alone cured it | NOT RUN |
| BL6 | A line 300000,0 to 310000,8000 in model space; a sheet BL-6 with a viewport, BL-6 in front. `autocad_preview` area=window corner1=[300000,0] corner2=[310000,8000] (no layout); then the same with layout='Model'; then `autocad_preview` layout='BL-6' from the Model tab | First: a blank picture **with** `window_warning` saying the window is outside everything on BL-6 (paper space) and to pass layout='Model'. Second: the line shows, `layout` is Model, `layout_switched` says Model was put in front and BL-6 put back, and BL-6 is in front again afterwards. Third: the sheet, and the Model tab in front again afterwards. Page Setup of both tabs unchanged | NOT RUN |
| BL7 | `autocad_add_table` position=[0,0], headers=['TAG','DESCRIPTION'], rows of 6 cameras whose descriptions are long enough to wrap, row_height=8, text_height=2.5, column_widths=[20,40]. Then `autocad_get_entity` on its handle, and draw a line along the answer's extents.min[1] | The answer has `extents`, `width`, `height` and `planned_height` (7 x 8 = 56); `height` matches the bounding box `autocad_get_entity` reads, and is bigger than 56 with `grew` said when the text wrapped. The line drawn at extents.min[1] touches the table's bottom edge in `autocad_preview` window over it | NOT RUN |
| BL8 | Chat 1: `autocad_status` on drawing A, draw a line. Close AutoCAD and start it again with drawing B (or start a second AutoCAD with B and connect it). Chat 1 again: `autocad_run_lisp` `(+ 1 2)` with Admin on | Refused, NOTHING sent; the sentence names **both** drawings ("Heron last checked A.dwg ... B.dwg is in front now") and says "Call autocad_status now. It checks B.dwg". After `autocad_status`, the same run_lisp answers 3 | NOT RUN |

## Group BM - A new layer says DONE, not NOTHING CHANGED (D-158) (AutoCAD 2027, this PC)

Added on 2026-12-06 ([D-158](DECISIONS.md)). Built and tested offline only. **Nothing here has run in
AutoCAD.** Server only (restart the server); no plug-in change. Changes on, **Ask to Keep off**, a
scratch drawing, `autocad_status` first.

| Row | Do | Pass looks like | Result |
|---|---|---|---|
| BM1 | `autocad_create_layer` name=BM-NEW, color=cyan; the same call again; then name=BM-NEW, color=red; then `autocad_isolate_layers` layers=['0'] on a drawing whose other layers are all off already, then `autocad_isolate_layers` action=unisolate | First: line "DONE - layer BM-NEW created; ..." and `before_after` has that row. Second: "NOTHING CHANGED". Third: "DONE - layer BM-NEW color 4 -> 1; ...". Isolate: DONE naming "layer state HERON-ISOLATE saved"; unisolate: DONE naming it deleted. `autocad_list_layers` shows BM-NEW red | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): created: DONE; the same again: NOTHING CHANGED; red: DONE 4 -> 1; isolate and unisolate: DONE naming HERON-ISOLATE saved and deleted; the layer is red, and before_after has the row for it |

## Group BO - A window preview in 3D, large section faces patterned, one block imported (D-160) (AutoCAD 2027, this PC)

Added on 2026-12-18 ([D-160](DECISIONS.md), #297, #298, #299). Built and tested offline only. **Nothing
here has run in AutoCAD.** Server and plug-in both changed: BO6 and BO8 need the new plug-in, BO9 the old one;
the rest need only the server restarted. Changes on, **Ask to Keep off**, a scratch drawing in millimetres,
`autocad_status` first. Look at each picture yourself: these rows need an eye.

| Row | Do | Pass looks like | Result |
|---|---|---|---|
| BO1 | Draw a 1000 x 500 box at 0,0,0 and a 100 mm circle at 5000,5000. `autocad_set_3d_view` direction=sw_iso, visual_style=hidden. Then `autocad_preview` area=window, corner1=[-100,-100], corner2=[1100,600], detail=1 | The picture shows the box seen from above, filling the frame, and not the circle; `view_note` says the picture was taken from a plan view and the view put back; no `warning`; AutoCAD's screen is still the SW iso hidden view it was | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): the picture holds the box alone, from above (1.99 times as wide as high, 84% of the picture's width); view_note says so, no warning; the SW iso view is as before. Not read: the visual style on the screen |
| BO2 | As BO1, but turn perspective on first (`autocad_set_variable` PERSPECTIVE 1), then the same window with detail=2 | Five pictures, all from above, the four close-ups splitting the window; afterwards the screen is the SW iso view in perspective again | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): five pictures, the first from above (1.99 times as wide as high, 84% of the picture's width), four close-ups over the whole window; the view is back with PERSPECTIVE 1 |
| BO3 | Negative: `autocad_set_ucs` mode=origin rotation=30, then the BO1 window preview | Refused: "this drawing's UCS is not World", naming autocad_set_ucs mode='world' and area='view'; nothing plotted; the view and the UCS unchanged. Then `autocad_set_ucs` mode=world and the same preview passes as BO1 | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): refused ('A window preview frames world corners, and this drawing's UCS is not World. A preview cann...'), naming both ways out, the view and the UCS as they were; with the UCS on World the picture is right (1.99 times as wide as high, 84% of the picture's width) |
| BO4 | Negative: in plan, type DVIEW, TWist, 30 by hand (the owner presses), then the BO1 window preview | Refused naming VIEWTWIST and PLAN World; nothing plotted; the view still twisted | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): a view twisted by 330 degrees is refused, naming VIEWTWIST and PLAN World, and is still twisted. The twist was made with a turned UCS and PLAN, not with DVIEW |
| BO5 | Plan view, world UCS: the BO1 window preview | One picture of the box as before; no `view_note`; nothing about the view changed | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): one picture of the box (2.00 times as wide as high, 83% of the picture's width), no view_note, and the view is as before |
| BO6 | A solid box 1000 x 300 x 600 and a box 50 x 50 x 600 beside it. `autocad_section_plane` through both (two points across them), large_cut_area=300000, large_cut_scale=10 | DONE; `large_cut_patterned` 1; in the section block the big face is ANSI31 at scale 10 (LIST it), the small face as AutoCAD filled it; one Ctrl+Z takes the section and the plane back. If ANSI31 itself is refused, suspect the scale being set on a SOLID hatch before its pattern, not the name (Heron log) | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): one face patterned: the hatches are ANSI31 at 10, SOLID at 1; one Ctrl+Z took the section, its plane and its block back |
| BO7 | Negative: the BO6 cut with no large_cut_area | The same section as before this change: no `large_cut_patterned`, every face as AutoCAD filled it | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): no large_cut_patterned; 2 faces, all filled as AutoCAD does it (SOLID at 1) |
| BO8 | Negative: the BO6 cut with large_cut_pattern=NOPATTERN | Refused naming the pattern; no section, no plane, no block made | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): refused naming the pattern ('AutoCAD would not hatch a large cut face with the pattern 'NOPATTERN' (InvalidInput). Give a pattern'); 2 objects and no new block, as before |
| BO9 | Negative, with the plug-in installed before this change (v1.10.0 or older): the BO6 cut | The section is made, faces as AutoCAD filled them, and `warning` says the plug-in is older, to press Ctrl+Z once and update | NOT RUN |
| BO10 | A library drawing with blocks A (3 objects), B (3 objects), C (5 objects) and E (empty). `autocad_import_from_drawing` kind=blocks names=['A'], then names=['B','C'] from a fresh drawing, then names=['E'] | Each answers with the blocks in `imported`, no "Incorrect SafeArray dimension"; `autocad_list_blocks` shows them with their object counts | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): each call into a new drawing: LC-A; LC-B and LC-C; LC-E imported, with 3, 3, 5 and 0 objects, as in the library |
| BO11 | Negative: `autocad_import_from_drawing` kind=blocks names=['A'] again in the same drawing | A is in `skipped_existing`, nothing copied, the block unchanged | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): the block is in skipped_existing, nothing was imported, and the drawing's own block is unchanged |
| BO12 | `autocad_import_from_drawing` kind=layers names=['*'] from the same library (a kind that worked before) | Layers imported as before | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): 1 layer(s) imported, the library's own among them and in the drawing |
| BO13 | Ask to Keep **on**, then BO1 | No Keep box and no banner asking anything; the answer is a read (no DONE line, nothing in `autocad_activity`); the screen is the SW iso view again | NOT RUN |
| BO14 | Orbit by hand (3DORBIT, the owner presses) so the view's target is away from 0,0,0, then the BO1 window preview | The picture frames the box as in BO1 (the preview moves the target to 0,0,0 for the picture, which autocad_set_3d_view never does); the orbit view is back afterwards | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): with the target at [3000.0, 2000.0, 400.0] the picture frames the box (1.99 times as wide as high, 84% of the picture's width), and that view is back. The view was set by the runner, not with 3DORBIT |
| BO15 | `autocad_set_3d_view` direction=sw_iso, visual_style=2dwireframe, then the BO1 window preview; then the same with visual_style=realistic | Both frame the box from above (the owner's workaround also set 2dwireframe; the preview leaves the style alone, so a realistic one plots shaded from above) | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): both frame the box from above. 2dwireframe: 2.00 times as wide as high, 83% of the picture's width; realistic: 1.99 times as wide as high, 83% of the picture's width. Not read: how the realistic one is shaded |
| BO16 | Draw a line (any change), then BO1, then `autocad_undo_last` | Undo still takes back the line, or refuses saying a view step lies between: never undoes only the view | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): a line, the window preview, then undo_last: refused, naming the view step ('Heron zoomed or showed objects since its last change (the Keep or Discard question zooms too), and Heron put n...'), the line still there; the SW iso view is the same |

## Group BP - A parameter the tool does not have is refused (D-161) (AutoCAD 2027, this PC)

Added on 2026-12-26 ([D-161](DECISIONS.md), #314). Built and tested offline only. **Nothing here has run in
AutoCAD.** Server only (restart the server); no plug-in change. Changes on, **Ask to Keep off**, a scratch
drawing with one line in it, `autocad_status` first. Ask the chat to send each call exactly as written.

| Row | Do | Pass looks like | Result |
|---|---|---|---|
| BP1 | `autocad_list_layers` with pattern="E-*" | "REFUSED - nothing was sent to AutoCAD.", then that the tool has no parameter 'pattern' and what it takes; no layer list | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): 'REFUSED - nothing was sent to AutoCAD.' Then: 'autocad_list_layers has no parameter 'pattern'. It takes: include_entity_counts, name. Nothing was sent to AutoCAD.'; no layer list |
| BP2 | `autocad_delete_entities` on the line's handle with confirm=true and dryrun=true | Refused, asking "Did you mean 'dry_run'?"; the line is still there and AutoCAD's undo list has no new step. Then the same with dry_run=true: a dry run as before, the line still there | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): refused, asking for 'dry_run'; the line stays, and one Ctrl+Z took the line drawn before it, so there was no new undo step; with dry_run=true a dry run, and the line stays |
| BP3 | `autocad_sequence` with two steps: draw a second line, then `autocad_list_layers` with pattern="E-*" | Refused naming step 2; the second line was not drawn | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): refused naming step 2 ('Step 2 ('autocad_list_layers'): autocad_list_layers has no parameter 'pattern'. It takes: include_entity_counts, name. Nothing was run....'); the second line was not drawn |
| BP4 | An ordinary job in each client in use (Claude Desktop, Claude Code): `autocad_status`, `autocad_list_views` (it has no parameters), `autocad_draw_line` | All answer as before: the client adds nothing that is refused | NOT RUN |

## Group BQ - Honest change counts and one undo instruction (D-162) (AutoCAD 2027, this PC)

Added on 2026-12-26 ([D-162](DECISIONS.md), #302, #310, #327, #337, #338). Built and tested offline only.
The last column says which rows have run in AutoCAD. Server and plug-in both changed; BQ9 needs the plug-in installed before
this change. Changes and Admin on, **Ask to Keep off**, a scratch drawing in millimetres. BQ3 to BQ5 find out
a cause that is not known yet: write down the whole first line and `heron_objects`, whatever they say.

| Row | Do | Pass looks like | Result |
|---|---|---|---|
| BQ1 | #302: draw 20 short lines by hand. Ask the chat to run `autocad_run_lisp` with `(strcat "a" "b")` fifteen times, one call after another, and meanwhile erase the lines by hand one at a time (E, pick, Enter) | At least one answer counts an erase; if none does, repeat. It never says "the job erased": the box and the note say "erased while this job ran", name the lines, and say your own erase comes back too. `heron_objects` says which command AutoCAD was in | NOT RUN |
| BQ2 | `autocad_delete_entities` on one line and one circle, press Enter | The box names 1 circle, 1 line; both come back; the first line names nothing as erased | NOT RUN |
| BQ3 | #338: on a sheet with one viewport, `autocad_delete_entities` on it with the erase question off. Then the same on a viewport clipped to a polyline | One viewport asked for. If the count is 2, the line names the second object by type (AutoCAD's own name when Heron has no word for it): write it down. Nothing is guessed | **PASS** 2026-12-26, AutoCAD 2027 (26.0s) |
| BQ4 | #310: a drawing with three sheets of viewports: `autocad_save_drawing`, then `autocad_publish_pdf`, touching nothing meanwhile | The line names what changed by type and says this job asks for no edit: write down the types and numbers | **PASS** 2026-12-26, AutoCAD 2027 (26.0s): a PDF of three sheets with a viewport each: 0 added, 6 changed, 0 erased (6 viewport modified); the line: 'DONE - 0 added, 6 changed, 0 erased. Changed: 6 viewports. This job writes a file and asks for no edit: the count is what changed while it ran, by AutoCAD itself or by the modeller.'. The drawing was saved by the runner just before, not with autocad_save_drawing |
| BQ5 | Draw a table and some text, then `autocad_move_entities` on the table only | "Changed:" names the table; if more than 1 is counted the line says the tool's own number is 1 (moved): write down the other types | **PASS** 2026-12-26, AutoCAD 2027 (26.0s): one table moved: 14 counted changed (8 line modified, 5 mtext modified, 1 table modified); the line: 'DONE - 0 added, 14 changed, 0 erased. Changed: 8 lines, 5 mtexts, 1 table. The tool's own number is 1 (moved); the count is everything that changed while the job ran, AutoCAD's own updates and the modeller's work in that time included.' |
| BQ6 | `autocad_draw_line`, then `autocad_run_lisp` `(getvar "CLAYER")`, then `autocad_undo_last` | Refused with one reason only: an AutoLISP call came after it, with both times. The line is still there. `autocad_activity` gives the same reason in `undo_last.why` | **PASS** 2026-12-26, AutoCAD 2027 (26.0s): refused, the line stays, and the activity list gives the same reason: 'Heron has no change of its own to undo in this chat: its last change was 'Draw Line' (21:54:23); an AutoLISP call came after it (21:54:23), and Heron cannot tell that it wrote nothing (layers, styles and settings are not counted), so one undo step back may be ' |
| BQ7 | `autocad_run_lisp` with `(progn (command "_.LINE" "0,0" "100,0" "") (car 5))`, then press Ctrl+Z one step at a time and count | OUTCOME UNKNOWN, with one undo instruction: the same words in the first line and in `note`. Write down how many Ctrl+Z it took until the line was gone | **PASS** 2026-12-26, AutoCAD 2027 (26.0s) |
| BQ8 | Two drawings open, a line in each. `autocad_delete_entities` on the line in the second drawing, press Enter; then `autocad_run_lisp` that draws a circle and erases it again in one call | The first is counted as 1 erased and comes back; the second counts nothing. (One job making and erasing the same handle in two drawings cannot be set up by hand: tested offline only) | NOT RUN |
| BQ9 | Negative, with the plug-in installed before this change (v1.10.0 or older): `autocad_delete_entities` on two lines | The counts as before, no names, no `heron_objects`, no error; the box still has the old words | NOT RUN |

## Group BR - The preview fits the drawing, and a sheet tab opens with no padlock (D-163) (AutoCAD 2027, this PC)

Added on 2026-12-26 ([D-163](DECISIONS.md), #315, #318, #319, #329, #344, #345). Built and tested offline only.
The last column says which rows have run in AutoCAD. Server only (restart the server). A drawing with an A1 landscape sheet that
has a title block and a viewport, and a 3D model with a sun; every padlock off; `autocad_status` first.

| Row | Do | Pass looks like | Result |
|---|---|---|---|
| BR1 | Sheet in front: `autocad_preview` detail=1 with width_px=1200, then 1400, then no width; then a window 170 wide x 530 tall, width_px=700 | The sheet always on a landscape picture, at least as wide as asked, with only a thin blank band; the window on an upright picture and most of its height. Record each `size` | **PASS** 2026-12-26, AutoCAD 2027 (26.0s): width 1200: Super XGA (1280.00 x 1024.00 Pixels) (12% blank); width 1400: XGA Hi-Res (1600.00 x 1200.00 Pixels) (6% blank); width not given: XGA Hi-Res (1600.00 x 1200.00 Pixels) (6% blank); window 170 x 530: XGA Hi-Res (1200.00 x 1600.00 Pixels) (100% of its height filled) |
| BR2 | Model tab, a wide 3D view: `autocad_preview` area=view, width_px=1000 | A landscape picture the model fills, not an upright one | **PASS** 2026-12-26, AutoCAD 2027 (26.0s): a view 2.18 wide to high came as XGA (1024.00 x 768.00 Pixels), 1024 pixels wide, 39% blank round it. Not read: how much of the view the model fills |
| BR3 | Make a sheet by copying one with a title block and a viewport, open it, `autocad_preview` layout=that sheet, detail=2 | Five pictures. If `extents_note` says AutoCAD gave no extents, that is the #345 case, now measured. Never "nothing drawn" | NOT RUN |
| BR4 | The same sheet, a window at 23700,-2200 to 25000,-1500 | A blank picture **with** `window_warning` | **PASS** 2026-12-26, AutoCAD 2027 (26.0s): a blank picture with window_warning: 'The window [23700.0, -2200.0] to [25000.0, -1500.0] is outside everything in the sheet 'LC-BR' (paper space, in sheet units), whose extents run [20.0, 10.0] to [831.0, 584.0]: the picture is likely blank. If the window i' |
| BR5 | "Show me sheet E-104", then "go back to Model", then a sheet name that is not there | Each tab comes in front and stays, no padlock asked for and no Keep box; the wrong name is refused with the tabs listed | NOT RUN |
| BR6 | Changes on: draw a line, `autocad_show` layout=a sheet, then `autocad_undo_last` | The line is taken back, or it refuses naming a view step in between. Never says done with the line still there | NOT RUN |
| BR7 | 3D view, `autocad_switch_lights` default_lighting=false sun=true: `autocad_preview` area=view in the hidden style, then in realistic; in realistic again with the sun at 10:00 and at 16:00 | `visual_style` is the style on screen and `lighting_note` says it is not a render. Record whether the two realistic pictures differ | NOT RUN |
| BR8 | Time `autocad_preview` of a sheet with detail=1 and detail=2, and of a detailed 3D view | Record `plot_seconds` and the whole call's time: it tells whether the wait is AutoCAD's plotter (#319, #344) | **PASS** 2026-12-26, AutoCAD 2027 (26.0s): sheet, detail=1: 3.3 s in all, 2.8 s of it in AutoCAD's plotter [2.8]; sheet, detail=2: 14.2 s in all, 13.7 s of it in AutoCAD's plotter [2.7, 2.7, 2.7, 2.7, 2.9]; 3D view, hidden style: 4.8 s in all, 3.1 s of it in AutoCAD's plotter [3.1]. The runner's own small sheet and six boxes, not a real drawing: times there will be longer |
| BR9 | In the model an 800 x 600 frame with a line across and a line up: `autocad_preview` area=window on it, width_px=640, detail=2 | Five pictures, `plot_seconds` holds two times, and every line in the four close-ups is within about a pixel of its place ([D-200](DECISIONS.md)) | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): five pictures from two plots [2.9, 2.8]; every line in the four close-ups within 1.0 pixels of its place |
| BR10 | Plotter Manager, `PublishToWeb PNG.pc3`, Custom Paper Sizes: add 3300 x 2480 pixels. Then a landscape sheet with detail=2 and no width | Five pictures, `plot_seconds` holds two times, and the close-ups are as sharp as before. Record the whole time | NOT RUN |

## Group BS - Several AutoCADs at once, and freeing the one-chat hold (D-164, D-165) (AutoCAD 2027, this PC)

Added on 2026-12-26 ([D-164](DECISIONS.md), [D-165](DECISIONS.md), #346, #316, #343). **BS1 to BS5 and
BS7 to BS9 have been run, with two AutoCADs open.** The rest has not. Server and plug-in both changed. Set-up, once: **build and install the
plug-in from this change with every AutoCAD closed**, restart the server (reopen the chat), start AutoCAD **three
times**. In A open a saved drawing. In B and C leave the empty `Drawing1.dwg`. Press **Heron** in all three, turn
Changes on in all three, Ask to Keep off.

| Row | Do | Pass looks like | Result |
|---|---|---|---|
| BS1 | Ask "check the AutoCAD connection" | Refused: "3 AutoCADs are connected to Heron", each by year, drawing in front and process number. The numbers are the ones Bridge Status shows in A, B and C. Nothing drawn | **PASS** 2026-12-27, two AutoCAD 2027 (26.0s) open, each with an unsaved Drawing1: refused, both named by year, drawing and process number; nothing sent (the numbers in Bridge Status were not looked at) |
| BS2 | "Work in process <B>", check the status, draw a circle of 100 at 0,0 | The circle is in B, which has only the unsaved Drawing1. Nothing in A or C | **PASS** 2026-12-27, two AutoCAD 2027 (26.0s) open, each with an unsaved Drawing1: the circle is in B, nothing in A |
| BS3 | The same for C, then for A | Each circle lands in the AutoCAD named, no other | **PASS** 2026-12-27, two AutoCAD 2027 (26.0s) open, each with an unsaved Drawing1: each circle in the AutoCAD named. Two chats at the same time, one in each: 15 of 15 circles each, none in the other |
| BS4 | In A type `OPEN` and leave the box open. Ask for a line in B (pick B, status, line) | The line is drawn in B at once; no "AutoCAD stayed busy" | **PASS** 2026-12-27, two AutoCAD 2027 (26.0s): the Select File box stood open in one; status and line in the other took 1.6 s together, and the box was still open |
| BS5 | Draw a line in B with Heron, pick C (it shows Drawing1.dwg too), check the status, "undo what you just did" | Refused, naming the other AutoCAD; nothing undone in C or in B | **PASS** 2026-12-27, two AutoCAD 2027 (26.0s) open, each with an unsaved Drawing1: refused, naming the other AutoCAD; nothing undone in either. Back in B the undo took its own circle |
| BS6 | Close C by the X without disconnecting; ask for the list of AutoCADs | C closes as always and leaves no `acad.exe` in Task Manager; the list has A and B only | NOT RUN |
| BS7 | A second chat: pick A and draw. First chat: pick A, check the status | Refused: "in use by another chat", how many seconds ago, "3 quiet minutes", Free this AutoCAD / HERONFREE | **PASS** 2026-12-27, two AutoCAD 2027 (26.0s) open, each with an unsaved Drawing1: refused: "in use by another chat", when it was last used, 3 quiet minutes, Free this AutoCAD / HERONFREE |
| BS8 | Right after BS7, end the second chat's `python.exe` in Task Manager (or close that chat). First chat: check the status | It works at once, no 3 minutes | **PASS** 2026-12-27, two AutoCAD 2027 (26.0s) open, each with an unsaved Drawing1: the second chat's process ended; the status answered at once |
| BS9 | Second chat draws in A, then "you are finished, let my other chat use this AutoCAD". First chat: status in A | The second chat says it let go of that process; the first chat works at once | **PASS** 2026-12-27, two AutoCAD 2027 (26.0s) open, each with an unsaved Drawing1: the second chat let go; the first one worked at once |
| BS10 | Publish off. A chat starts a long `autocad_run_lisp` in A (Admin on; for example 20,000 circles); end that chat's `python.exe` while it runs. When AutoCAD is idle again wait 15 seconds, then press Ctrl+S in A | The drawing saves; no "Publish is off" message | NOT RUN |
| BS11 | With the plug-in installed before this change (1.10.0 or older) in all three: BS2 | Refused, and it says to open or save a drawing in that AutoCAD, or to update the plug-in. After saving the drawing in B, BS2 passes | NOT RUN |

## Group BT - Window plot area, true sheet copies, tab order, change a viewport (D-166) (AutoCAD 2027, this PC)

Added on 2026-12-26 ([D-166](DECISIONS.md), #335, #339, #340, #342). Built and tested offline only. **Nothing
here has run in AutoCAD.** Server and plug-in both changed: BT1 and BT2 need only the server restarted, BT3 to
BT8 the new plug-in, BT9 the old one. Changes on, **Ask to Keep off**, a scratch drawing in millimetres with a
plan, `autocad_status` first. Start with `autocad_create_layout(name="BT-01", paper_size="A1")`.

| Row | Do | Pass looks like | Result |
|---|---|---|---|
| BT1 | `autocad_page_setup(layouts=["BT-01"], plotter="DWG To PDF.pc3", paper_size="A1", orientation="landscape", plot_area="window", corner1=[0,0], corner2=[841,594], scale="1:1", centred=true)` | DONE, no "SafeArray"; Page Setup shows Window, 1:1, centred; Preview shows that window | **PASS** 2026-12-26, AutoCAD 2027 (26.0s): BT-01 reads Window, 1:1, centred, DWG To PDF.pc3, ISO_full_bleed_A1_(841.00_x_594.00_MM), no .ctb; AutoCAD gives the window's corners as [[0.0, 0.0], [841.0, 594.0]] (asked: 0,0 to 841,594; not judged, it may count from the paper's margin). Not read: the plot preview on screen |
| BT2 | Negative: the BT1 call with paper_size="A3", plot_area="extents" and plot_style_table="none.ctb" | Refused naming none.ctb and "put back"; Page Setup still shows BT1's A1 and Window; no `HERON_PAGE_RESTORE` in the Page Setup Manager | **PASS** 2026-12-26, AutoCAD 2027 (26.0s): refused ('AutoCAD would not use the plot style table 'none.ctb' (Invalid input (source: AutoCAD.Application)). Give the file name as it appears in Page Setup, e.g. 'monochrome.ctb''), every value of BT-01's page setup reads as before, and no HERON_PAGE_RESTORE is left |
| BT3 | Set BT-01 to extents, 1:1, centred. `autocad_create_layout(name="BT-02", copy_from="BT-01", activate=false)`, then BT-03 and BT-04 the same way | Each copy's Page Setup is extents, 1:1, centred, same plotter, paper and .ctb, as the answer says; `tab_order` 2, 3, 4 (after any other sheets) and the tabs **on screen** are in that order | **PASS** 2026-12-26, AutoCAD 2027 (26.0s): three copies read extents, 1:1, centred, DWG To PDF.pc3, ISO_full_bleed_A1_(841.00_x_594.00_MM), no .ctb, as BT-01; tab_order [6, 7, 8], last in the order ['Layout1', 'Layout2', 'LC-BQ3', 'LC-BR', 'BT-01', 'BT-02', 'BT-03', 'BT-04'] |
| BT4 | `autocad_create_layout(name="BT-01A", copy_from="BT-01", after="BT-01")`; then name="BT-00", position=1, no copy_from; then one Ctrl+Z | BT-01A straight after BT-01; BT-00 the first sheet; Ctrl+Z removes BT-00 and the other tabs keep their order | **PASS** 2026-12-26, AutoCAD 2027 (26.0s): BT-01A came straight after BT-01, BT-00 first; one Ctrl+Z took BT-00 away and the order is ['Layout1', 'Layout2', 'LC-BQ3', 'LC-BR', 'BT-01', 'BT-01A', 'BT-02', 'BT-03', 'BT-04'] |
| BT5 | On BT-01 add a viewport 200 x 100 at 1:50 on a corner of the plan. `autocad_change_viewport(handle=..., paper_height=160)`; then `centre=[...]` on another corner | First: taller, same scale, same middle. Second: **the view really moves on screen** to that corner; still 1:50 and locked. `autocad_measure` a known wall on the sheet against `model_window` | **PASS** 2026-12-26, AutoCAD 2027 (26.0s): 200 x 160 at 1:50 with the same middle, then centred on [9420000.0, 59000.0], showing [9415000.0, 55000.0, 9425000.0, 63000.0], still 1:50 and locked. Not read: the view seen moving on screen, and a wall measured against model_window |
| BT6 | Same viewport: `scale="1:20"`; then `corner1`/`corner2` round a room with `scale="fit"`; then `twist=30`; then `twist=0, locked=false` | Properties shows the scale said each time and the annotation scale follows it; the twist turns the view about its middle; unlocked at the end; one Ctrl+Z per call | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): 1:20 with annotation scale 1:20; fit round a 4000 x 3000 room gave 1:50 with the same annotation scale; twist 30 about the same middle; then 0 and unlocked; one Ctrl+Z took the last call back whole. Not read: one Ctrl+Z for each earlier call |
| BT7 | Double-click into that viewport (MSPACE), pan it if unlocked, then `centre=[...]` again. Then the same from another sheet's tab | The view is where asked both times, `space_note` the first time, and the viewport's sheet is on screen after the second | NOT RUN |
| BT8 | Negative: the handle of the sheet's own main viewport (`autocad_list_entities` on the sheet); of a line; a viewport clipped to a polyline with paper_width; a viewport showing an isometric view with centre | Each refused in plain words, nothing changed; the clipped one still takes `scale` | **PASS** 2026-12-26, AutoCAD 2027 (26.0s): the sheet's main viewport: '39C on sheet 'BT-01' is the sheet's own main viewport (the sheet itself, which AutoCAD kee'; a line: '449 is a line, not a viewport on a sheet. autocad_list_entities on the sheet gives its vie'; a clipped viewport's width: '439 on sheet 'BT-01' is clipped to the outline 43A, so its size and place come from that o'; an isometric view's centre: '43E on sheet 'BT-01' shows a 3D view, not ... |
| BT9 | With the plug-in from before this change: BT3 once, then BT5 | The copy still ends extents, 1:1, centred and last; `autocad_change_viewport` says a newer Heron plug-in is needed and nothing changed | NOT RUN |
| BT10 | A drawing in millimetres with a 5 m wall, and a sheet from an inch page setup (ANSI D). `autocad_add_viewport(scale="1:50")` on the wall, then `autocad_change_viewport(scale="1:20")`, then `scale="1:50"` again | `scale_set` is about 0.000787 at 1:50, with a `scale_note`. The annotation scale is 1:50. On a plot the wall is 100 mm long | NOT RUN |
| BT11 | BT10 on a sheet in millimetres | `scale_set` is 0.02 and there is no `scale_note`. The scale does not move when the annotation scale is set | NOT RUN |
| BT12 | `autocad_page_setup(paper_size="A3", orientation="landscape")` with a printer that names its sheets `psk:ISOA3` | Page Setup shows its A3, turned to landscape. Not Super A3 or A3 Extra | NOT RUN |
| BT13 | Keep AutoCAD busy, for example with a long REGEN, while Heron starts a change, until the chat says that it got no answer. Then save the drawing | Saving works at once. The banner is gone, and Bridge Status shows no running job | NOT RUN |
| BT14 | Two AutoCADs connected: `smoke_test.py`, `memory_check.py` and `protocol_check.py`, first without and then with `--autocad` | Without it each one lists both AutoCADs and stops. With it each one works only in the AutoCAD you named | NOT RUN |

## Group BU - A PDF published again is really replaced (D-167) (AutoCAD 2027, this PC)

Added on 2026-12-26 ([D-167](DECISIONS.md), #334). Tested offline on real files only. **Nothing here has run in
AutoCAD.** Plug-in and server both built from this change (BU7: the server only). Changes and Publish on, a saved
drawing with 3 sheets, a test folder, `autocad_status` first.

| Row | Do | Pass looks like | Result |
|---|---|---|---|
| BU1 | `autocad_publish_pdf` to a new path P. Change a sheet, save, publish to P again with overwrite=true | `replaced` true, no `heron_dialogs`; P's file time is now and it shows the changed sheet, 3 pages; no `~heron-` folder is left | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): replaced true, no dialogs, the file written again with 3 pages, no ~heron- folder left. That it shows the changed sheet was not looked at |
| BU2 | Look at the title and the bookmarks of the PDF after each publish of BU1 (viewer tab, Document Properties) | The same both times: no `~heron-` in them | NOT RUN |
| BU3 | P open in Acrobat or Reader, publish again with overwrite=true | An error, "NOT replaced", not DONE; P is the old one; the new one is `P (new).pdf` and opens; no `~heron-` folder | NOT RUN |
| BU4 | P marked read-only, publish again with overwrite=true | Refused at once, nothing plotted; P unchanged | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): refused (''C:\Users\ajmal\AppData\Local\Temp\heron-live-check-aw_fklb3\lc-bu4.pdf' is read-only, so it was not'), the PDF unchanged, no ~heron- folder |
| BU5 | Press Esc or Cancel in AutoCAD's plot progress while BU1's second publish runs (3 or more sheets) | Best: an error and P is still the old one. If the answer is `replaced` with pages missing, write it down: Heron cannot see that cancel | NOT RUN |
| BU6 | BU1 with P on a network drive, and in a OneDrive or Desktop Connector folder | As BU1 | NOT RUN |
| BU7 | BU1 with the released plug-in 1.10.0 (built before D-167) and this server | An error, "NOT published ... still the earlier PDF", and to update the plug-in; P unchanged | NOT RUN |

## Group BV - Finding and listing: real block names, leaders, short answers, extents (D-168) (AutoCAD 2027, this PC)

Added on 2026-12-26 ([D-168](DECISIONS.md), #301, #303, #304, #308, #311, #312). Tested offline only.
The last column says which rows have run in AutoCAD. Only the server changed: restart it; plug-in 1.9.0 or newer connected
(BV8 needs an older one). A copy of a real drawing, `autocad_status` first.

| Row | Do | Pass looks like | Result |
|---|---|---|---|
| BV1 | A drawing with a dynamic block, some copies stretched or flipped. `autocad_count_blocks` for it, then `autocad_list_entities` block_name=the same name, then with summary_only=true | All three give the same number; every entry's `block_name` is the real name, changed copies also have `stored_name` *U... | **PASS** 2026-12-26, AutoCAD 2027 (26.0s): three copies of 'Flowchart - Metric', one with Shape = Predefined Process: 3 in all three answers, each under its real name, the changed one stored as *U16 |
| BV2 | A 3D box, a flat SOLID, a multiline, an arc-length dimension. `autocad_get_selection`, then `autocad_list_entities` with each `type` it gave | Each finds its own object; `solid` finds only the flat one | NOT RUN |
| BV3 | LEADER with an MText typed in the command, one with no annotation (None), and one whose text was then erased. `autocad_get_entity` on each | First: the points, arrow end first, and `attached_text` with the right text. Second: null with the note. Third: null or `attached_text_unread`; **write down which**, it shows whether AutoCAD keeps the link | **PASS** 2026-12-26, AutoCAD 2027 (26.0s): with a text: arrow end first and 'LC DUCT 500x300'; with none: null and the note; with its text erased: attached_text_unread (AutoCAD keeps the link) |
| BV4 | A multileader with two arrows. `autocad_get_entity` | `arrow_points` has both arrow tips (not the text end), `text` its words | **PASS** 2026-12-26, AutoCAD 2027 (26.0s) |
| BV5 | A layer with over 500 lines. `autocad_list_entities` limit=500, then the same with compact=true | Neither is refused by the chat. The first stops early with `size_note` and `next_offset`; the second gives 500 rows | NOT RUN |
| BV6 | `autocad_find_text` query=DN*, match=wildcard, compact=true, limit=500, then with layer=one layer | One line per text that starts with DN; `total_matching` is right; the second only that layer | NOT RUN |
| BV7 | Draw a circle at 0,0 and one at 500000,0,9000; ZOOM Extents; erase the far one. `autocad_get_extents` | The box of the first circle, height 0 in Z, and a `note` that AutoCAD's stored extents are bigger. After ZOOM Extents: no note | **PASS** 2026-12-26, AutoCAD 2027 (26.0s): the box [-100.0, -100.0, 0.0] to [100.0, 100.0, 0.0] with the note 'AutoCAD's own stored extents (EXTMIN/EXTMAX) are bigger, [-100.0, -100.0, 0.0] to [500100.0, 100.0, 9000.0]: they can still reach ...'; after ZOOM Extents no note |
| BV8 | BV7 and BV1 with plug-in 1.8.x, or the server started with --no-bridge | BV7 gives the big box and `note` says it is the stored one; BV1 gives the same blocks | NOT RUN |

## Group BW - The sun's angle, where lights aim, changing a light, render quality (D-169) (AutoCAD 2027, this PC)

Added on 2026-12-26 ([D-169](DECISIONS.md), #321, #325, #326, #331). Built and tested offline only. **Nothing
here has run in AutoCAD.** Server and plug-in both changed: BW1, BW7 and BW8 need only the server restarted, BW2 to
BW6 the new plug-in, BW9 the old one. Changes on, **Ask to Keep off**, a scratch 3D drawing on the Model tab with
LIGHTINGUNITS 2, `autocad_status` first.

| Row | Do | Pass looks like | Result |
|---|---|---|---|
| BW1 | `autocad_set_sun(date='2026-03-21', time='10:00', latitude=25.29, longitude=51.53, utc_offset=3, on=true)`, then time='16:00', then latitude=9.93 alone; `autocad_list_lights` after each | Each time the azimuth and altitude are the same in both answers (about 132.4 / 55.2, then -101.0 / 22.5), as in Sun Properties. An `angle_note` instead of an angle: write down which call | **PASS** 2026-12-26, AutoCAD 2027 (26.0s) |
| BW2 | Add a distant light position [0,0,10000], target [5000,0,0], shadows=false; a spot with a target; a point. In AutoCAD make a FREESPOT and a spot whose lamp colour is a preset. `autocad_list_lights` | Distant: `direction` [0.447, 0, -0.894], `shadows` false. Spot: its `target`. Point: neither. Free spot: `targeted` false; write down whether its `target` is where it shines. All as in Properties | **PASS** 2026-12-26, AutoCAD 2027 (26.0s): distant: direction [0.447213595, 0, -0.894427191], no shadows; spot: its target; point: neither. Not read: a FREESPOT and a lamp colour preset (made by hand), and the Properties palette |
| BW3 | `autocad_change_light` on the distant light: intensity=45000; then direction=[0,0,-1], kelvin=4000, shadows=true | Each value before and after is right, Properties agrees, nothing else moved; one Ctrl+Z per call takes it all back | **FAIL** 2026-12-27, AutoCAD 26.0s (LMS Tech): one Ctrl+Z did not take the whole second change back: {'handle': '305', 'name': 'Distantlight1', 'kind': 'distant', 'on': True, 'intensity': 45000, 'intensity_unit': 'lux', 'kelvin': 3000, 'shadows': False, 'layer': '0', 'direction': [0, 0, -1]} |
| BW4 | On the spot: position=[...] alone; then target=[...]; then direction=[0,0,-1]; then rgb=[255,0,0]; then kelvin=3000 | It goes on aiming at the same point when moved; then aims as asked; the filter is red and stays with the new Kelvin, with a warning; rgb=[255,255,255] takes it off | **PASS** 2026-12-26, AutoCAD 2027 (26.0s) |
| BW5 | A light inside a block inserted three times: kelvin=4000, then target=[...]. A light on a locked layer: intensity | All three inserts change colour; the target is refused, naming the block; the locked one is refused; nothing changed | NOT RUN |
| BW6 | Negative: target for a point light; position alone for a distant one; intensity_unit='lux' for a spot; two lights of which one name is wrong | Each refused in plain words, nothing changed | **PASS** 2026-12-26, AutoCAD 2027 (26.0s): a target for a point light: ''Pointlight2' is a point light: it shines all round and has no aim. Nothing was changed.'; a place alone for a distant light: ''Distantlight3' is a distant light: it has no place, only a direction. Give direction inst'; lux for a spot: ''Spotlight3' is a spot light, which is set in lm (lumens) or cd (candela), not lux. Nothin'; two lights, one name wrong: 'No light called ... |
| BW7 | `autocad_set_render_quality(quality='best')`; then levels=20; then minutes=2; then quality='draft'. RPREF open beside it | The palette shows by level 10 with High; 20; by time 2 min; level 1 with Low, as the answers say. Write down the preset it names (a new custom one?). One Ctrl+Z per call | **PASS** 2026-12-26, AutoCAD 2027 (26.0s) |
| BW8 | Pick the Medium preset by hand, then minutes=1, then **the owner presses Render** | The render stops after about a minute. If it runs 5 levels instead, the preset wins: write it down, the tool then needs another way | NOT RUN |
| BW9 | With the plug-in from before this change: BW1's second call; `autocad_list_lights`; `autocad_change_light` on any light | The new angle; the list as before with a note to update Heron; the change says a newer Heron plug-in is needed and nothing changed | NOT RUN |

## Group BX - The Settings window: its place, amber ON, keyboard (D-170) (AutoCAD 2027, this PC)

Added on 2026-12-26 ([D-170](DECISIONS.md), #353). The window was drawn and pressed offline, without AutoCAD.
**Nothing here has run in AutoCAD.** Needs the new plug-in. The owner presses; a chat cannot.

| Row | Do | Pass looks like | Result |
|---|---|---|---|
| BX1 | Press **Settings**, drag the window by its header to a corner, close it, press Settings again. Then restart AutoCAD and press it once more | It opens where it was left, both times; after the restart Changes, Admin, Publish and Ask to Keep are **OFF** | NOT RUN (part seen 2026-12-27, AutoCAD 26.0s: the owner dragged it to a corner, closed it and opened it; it came back there, 10 px higher, clear of the taskbar. Not seen: after a restart of AutoCAD, and the switches then) |
| BX2 | Two screens with different scaling (100% and 150%): leave Settings on the second, close, open. Then unplug that screen and open again. Then plug it in and open once more | First: on the second screen, whole and sharp. Then: in the middle of AutoCAD, whole. Last: on the second screen again | NOT RUN |
| BX3 | Windows display scale 200% (or the largest offered), press Settings | The whole window is on the screen, **Close** in sight; the rows scroll if they do not fit | NOT RUN |
| BX4 | Changes off, turn **Admin** on | The question opens over Settings, not behind it. Then Admin is an **amber ON** with "On, but it does nothing until Changes is on."; turn Changes on: Admin turns **red** and its line changes | NOT RUN |
| BX5 | Without the mouse: open Settings, press Tab, Space, Esc, Tab, Alt+K, Esc | An orange ring shows where the keyboard is, first on Changes; Space opens its question; Esc leaves it off and the ring is on Changes again; Tab goes to Admin; Alt+K turns Ask to Keep on; Esc closes Settings. Nothing is typed on AutoCAD's command line | NOT RUN |
| BX6 | Windows Narrator on (Ctrl+Win+Enter), Tab through Settings, turn Changes on | It says "Changes, OFF", "Admin, OFF" and so on, then "Changes, ON" | NOT RUN |
| BX7 | Leave Settings open and have the PC's administrator hold Publish off, then lift it (as rows R5 and R6 do for Changes, with the value AllowPublish) | Within about a second Publish shows a readable **HELD**, then **OFF** again, without closing the window | NOT RUN |
| BX8 | Close Settings; write `hello` into `%LOCALAPPDATA%\Heron\autocad\settings-window-place.json`; press Settings | It opens in the middle of AutoCAD; every switch is as it was | NOT RUN |
| BX9 | Open **Bridge Status** and the Keep box (Ask to Keep on) | Both look as before, in the middle of AutoCAD | NOT RUN |
| BX10 | Settings: Changes, Admin and Publish on, both questions off. Press **Make this my default**, **Yes** in Windows' box. Close AutoCAD, start it, open Settings ([D-193](DECISIONS.md), #444) | One Windows box. The last line in Settings then says "At every AutoCAD start: Changes, Admin and Publish ON; Ask to Keep and the erase question OFF." After the start the switches stand so, nothing asked, and Heron is **not** connected | NOT RUN |
| BX11 | Turn Admin off, press **Make this my default**, **No** in Windows' box | "Your default was not changed: Windows did not get a yes." The last line still names the old default; Admin stays off in this AutoCAD | NOT RUN |
| BX12 | With a default saved: the padlocks and Ask to Keep off, the erase question on, press **Make this my default**, **Yes**. Restart AutoCAD | The last line says again that the switches go back to OFF; after the start they are. The button is grey: nothing to save | NOT RUN |

## Group BY - Label arrows, and table alignment and margins (D-171) (AutoCAD 2027, this PC)

Added on 2026-12-26 ([D-171](DECISIONS.md), #336, #317). Tested offline only. **Nothing here has run in
AutoCAD.** Server only (restart the server). A scratch mm drawing, `autocad_status` first, Changes on. Before
BY1 to BY5 set DIMSCALE 25, DIMASZ 2.5 (an arrow of 62.5), a dimension style that is not annotative.

| Row | Do | Pass looks like | Result |
|---|---|---|---|
| BY1 | Type LEADER by hand with DIMSCALE 1 (arrow 2.5): one with a first segment of 4.9, one of 5.1, one of 2.6 | **This measures the rule.** Record which show an arrowhead. Expected: not 4.9 or 2.6, yes 5.1 | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): first segment 4.9: none, 5.1: an arrowhead, 2.6: none: the rule of twice the arrow size holds. Read from the picture; the leaders were made by the runner, not typed |
| BY2 | `autocad_add_label` text="LEVEL", arrow=[0,0], position=[1000,83.333], height=62.5 | A straight leader of two points **with its arrow showing**; `leader_adjusted: "straight"` | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): a straight leader of two points, leader_adjusted 'straight', and the picture shows its arrowhead |
| BY3 | The same with arrow=[0,5000] and position=[1000,5123.333] | A slanted first segment then along under the text, **arrow showing**, tip exactly at 0,5000, text where asked; `leader_adjusted: "longer_leg"` | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): a slanted leg to 125,5040, then level; tip and text where asked; the picture shows its arrowhead |
| BY4 | The same with arrow=[960,10100] and position=[1000,10123.333] | Drawn as before (square leg), no arrow, and `no_arrow` says so | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): square leg as before, no arrowhead in the picture, and no_arrow says so: 'This label will show no arrowhead: its first segment is 60.0003, and AutoCAD needs about 125. Move the text fu...' |
| BY5 | `autocad_batch_labels` with BY2 to BY4 moved to clear space and one label far from its arrow point; `arrow_scale`=25, shape="L" | Only the BY4 one is in `no_arrow_labels`; the far one looks as it always did and every arrow that shows has no warning | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): four labels: only the third is in no_arrow_labels, the pictures show arrowheads at the other three, and the far one is a plain square leg |
| BY6 | BY3 in an **annotative** dimension style | `arrow_note` says the style is annotative. Record whether the arrow shows | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): arrow_note says the style is annotative; the picture shows an arrowhead at the drawing's own scale |
| BY7 | `autocad_add_table` with 50 rows x 10 columns, title, headers, column_alignments (one word per column), horizontal_margin=1.2, vertical_margin=0.5. Time it | Data cells left / centre / right as asked, vertically middle; title and headings as before; the margins in the table's properties; the answer reads them back; no `not_set`. Record the time | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): 50 x 10 in 0.4 s: the first, a middle and the last data row are left, centre and right as asked, all middle; the margins are 1.2 and 0.5 in the table; the answer reads them back, no not_set |
| BY8 | The same table with none of the three new options | As before this change | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): title, headings and data in place, data cells vertically middle ([5, 5]), margins the style's own (1.5 and 1.5); no new names in the answer |

## Group CA - Inside blocks, layer materials, erasing by a rule (D-173, D-174) (AutoCAD 2027, this PC)

Added on 2026-12-26 ([D-173](DECISIONS.md), [D-174](DECISIONS.md), #305, #314, #322, #323, #324, #341). Tested offline
only. The last column says which rows have run in AutoCAD. Only the server changed: restart it. A **copy** of a drawing, never the
original; `autocad_status` first.

| Row | Do | Pass looks like | Result |
|---|---|---|---|
| CA1 | `autocad_create_layer` on an existing layer with material=one of `autocad_list_materials`; `autocad_list_layers`; Ctrl+Z | LAYER shows the material and so does the list; one Ctrl+Z takes it back. A made-up name changes nothing | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): the layer and the list show LC-CA1-STEEL; one Ctrl+Z put Global back; a made-up name changed nothing |
| CA2 | `autocad_list_layers` name='E-*' | Only those layers, `count` theirs and `total_layers` all of them | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): only E-LIGHT and E-POWER, count 2, total_layers 4 as in the drawing |
| CA3 | `autocad_apply_material` to a layer that holds only blocks | Refused; it says how many blocks there are and names `solids_only=false` | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): refused, with the 2 blocks counted and solids_only=false named: ''LC-CA3-STEEL' was applied to nothing. 2 object(s) were not 3D solids (2 block). Pass solids_only=false to apply it to them anyway...' |
| CA4 | `autocad_list_blocks` contents=a block with parts on two layers, one ByBlock, one with its own colour, one nested block | The counts match what BEDIT shows, and the nested block is named | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): 5 parts, by layer and colour as AutoCAD has them (LC-CA4-A ByLayer 2, LC-CA4-B ByLayer 1, LC-CA4-A ByBlock 1, LC-CA4-B 1 1); the nested block is named |
| CA5 | A block with text in it, placed three times. `autocad_find_replace_text` for that text, then with in_blocks=true dry_run=true, then without dry_run; Ctrl+Z | First: not searched, 1 block holds a match. Then 3 copies named and nothing changed. Then all three show the new text without a REGEN by hand; one Ctrl+Z takes it back | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): not searched without in_blocks, and it says so; the dry run names 3 copies; then the block has the new text; one Ctrl+Z took it back. Not read: the three copies on the screen |
| CA6 | CA5 with a dynamic block, one copy stretched | The stretched copy changes too; stretching it again keeps the new text | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): 'Arrows - Metric' with Arrow Type = Arched: that copy has the new text, and keeps it after Arrow Type was changed twice more. Not read: a stretch by its grip |
| CA7 | `autocad_delete_entities` text='DN*' with such texts on a locked layer and on a sheet too; then confirm=true with the count | The first erases nothing, and `left_out` has the locked and the other-space ones. The second erases exactly the counted ones; one Ctrl+Z brings them back | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): the first call erased nothing and left out one on a locked layer and one on a sheet; the second erased exactly the 3; one Ctrl+Z brought them back |
| CA8 | CA7's first call, draw one more matching text by hand, then the second call | Refused with the new count, nothing erased | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): refused with the new count ('The rule matches 3 object(s) in model space now, not the 2 agreed to, so nothing was erased. Call again withou...'); all three texts are there |
| CA9 | block_name=a dynamic block with stretched copies, beside another dynamic block; the same with dry_run=true | Only that block's copies, all of them; after the dry run nothing has changed | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): 'Arrows - Metric' (Arrow Type changed in one copy) beside 'Callout Bubble - Metric': the dry run changed nothing, then all 3 copies went and the other block's 2 stayed |
| CA10 | On a sheet, then double-clicked into a viewport: the same rule without `space` | `space` is the sheet, then model space | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): on the sheet the space is 'sheet LC-CA10' with its 2 texts; inside the viewport it is model space with the 1 there |

## Group CB - Status, an opened drawing, the log, a silent AutoCAD (D-175) (AutoCAD 2027, this PC)

Added on 2026-12-26 ([D-175](DECISIONS.md), #306, #309, #316, #328, #359). Tested offline only. **Nothing here has run
in AutoCAD.** Only the server changed: restart it. Use a **copy** of a drawing, never the original.

| Row | Do | Pass looks like | Result |
|---|---|---|---|
| CB1 | `autocad_status` with the plug-in of this release, then with an older one installed | `versions` begins MATCH, then DIFFERENT RELEASES and names the plug-in as the part to update | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): 'MATCH - plug-in 1.10.0 and server 1.12.0 were released together. The plug-in and the server are numbered separately, so ...'. Not read: with an older plug-in installed |
| CB2 | Two chats: draw in the first, then `autocad_status` in the second within 3 minutes | `connected: true`, `in_use_by_another_chat: true`, how to free it, nothing about the drawing | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): connected true, in_use_by_another_chat true, how to free it, and nothing about the drawing |
| CB3 | `autocad_open_drawing` on a copy, then draw a line at once | `checked: true` with the units; the line is drawn | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): checked is true, units millimeters, and a line was drawn with no autocad_status in between |
| CB4 | After CB3 close that drawing and open it again by hand; draw. The same with a drawing opened only by hand, and with one Heron opened read-only | Refused each time: call `autocad_status` first | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): refused each time, asking for autocad_status first. closed and opened again by hand: 'lc-cb4.dwg was closed at 10:08:02 and opened again since Heron checked it. Call autocad_st...'; opened only by hand: 'lc-cb4-by-hand.dwg was closed at 10:08:09 and opened again since Heron checked it. Call au...'; opened read-only by Heron: 'lc-cb4-read-only.dwg was closed at 10:08:15 and opened again since Heron checked it. Call ...' |
| CB5 | `autocad_run_lisp` with `(car 5)`; then `autocad_gaps` | The answer's first line says it failed, and the gaps report counts one failed `autocad_run_lisp` | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): first line: 'OUTCOME UNKNOWN - AutoCAD reported a LISP error and the code stopped there; what ran before it is in the drawing; the plug-in coun'; the report counts one failed autocad_run_lisp more (5 to 6) |
| CB6 | Start a long RENDER by hand and ask for `autocad_list_layers` while it runs | It says AutoCAD is busy or still running, with the command's name if the plug-in gives it; it never says AutoCAD is gone | NOT RUN |
| CB7 | Save all, close AutoCAD while the chat is connected, then ask for `autocad_list_layers` | It says AutoCAD is closed or not connected; never "still running" | NOT RUN |
| CB8 | A layer with objects in model space and on a sheet: `autocad_get_extents` with that layer; then a layer used only on a sheet | The first box fits the model space objects alone; the second has a `note` about the sheets | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): the first box is the model space line alone; the second has the note 'The layer has nothing in model space: this is the box of its objects on the sheets, in the...' |

## Group CC - A long prepared job played from a file (D-176) (AutoCAD 2027, this PC)

Added on 2026-12-26 ([D-176](DECISIONS.md), #313, #332). Tested offline only. The last column says which rows have run in AutoCAD.
Only the server changed: restart it. A new, saved drawing; `autocad_status` first. The job: 100 circles, then a
move of the first one by `{{name.handle}}`, then one harmless AutoLISP step.

| Row | Do | Pass looks like | Result |
|---|---|---|---|
| CC1 | AutoCAD closed: `autocad_play_steps` dry_run=true on the job; again with one parameter misspelled | First: all steps checked, padlocks counted. Then: that step named, with the right spelling | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): 12 steps checked, 11 need Changes and 1 Admin; with 'displacment' step 11 is named with the right spelling; nothing drawn. Not read: the same with AutoCAD closed |
| CC2 | Changes and Admin on; play the job; go on with `start_at` while it says paused | "still working" notes name the step; every circle is there once; the first one moved; status finished | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): 30 circles, a move and an AutoLISP step in 2 part(s): every circle is there once, the first one moved, status finished (paused 1 time(s) and gone on with start_at). Not read: the 'still working' notes |
| CC3 | The job in a new drawing with Admin off | It says Admin is off before the first step, and nothing is drawn | NOT RUN |
| CC4 | Press HERONSTOP while a part runs | It stops at the next step and says which steps ran; `start_at` goes on after the modeller says so | NOT RUN |
| CC5 | Cancel the call in the chat while a part runs, then play the same job again | Refused: it says which step was sent and not answered; nothing is drawn twice | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): cancelled after 4 circles; played again it is refused: 'This job was already played in this drawing (2026-12-27T10:01:10): step 5 was sent and its outcome is not known. Look at the drawing first. When its work is there,...'; no circle is there twice |
| CC6 | Open another drawing while a part runs | The job stops; nothing is drawn in the other drawing | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): it stopped at step 5 ('Error: Another drawing came to the front while this began: it is for lc-cc6.dwg, and lc-cc6-other.dwg is in front now. Nothing was...'); 4 circles in its own drawing, none in the other |
| CC7 | Play a finished job again without `start_at` | Refused, and it says when it was played | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): refused: 'This job was already played in this drawing (2026-12-27T10:01:37): all 3 steps. start_at=1 plays the whole job again, on...'; still three circles |
| CC8 | A quiet `autocad_sequence` of 5 `autocad_create_material` steps | "Apply it with ..." stands in the first step only; the others say `said_in_step` | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): five materials made; 'Apply it with ...' stands in the first step only, the other four say said_in_step |

## Group CD - Bring back in the right drawing, disconnect in a job, the shared log (D-177) (AutoCAD 2027, this PC)

Added on 2026-12-26 ([D-177](DECISIONS.md), #358). Built and tested offline only. The last column says which rows have run in AutoCAD.
Set-up, once: **build and install the plug-in from this change with every AutoCAD closed**, start AutoCAD, open
**copies** of two drawings, A and B, in one AutoCAD. Press **Heron**; Changes and Admin on, Publish off, Ask to Keep
off, Ask before keeping erased objects on.

| Row | Do | Pass looks like | Result |
|---|---|---|---|
| CD1 | Draw one circle by hand in A and one in B. With B in front ask for `autocad_run_lisp` that erases B's circle through ActiveX, `(vla-delete (vlax-ename->vla-object (entlast)))`, then A's the same way through A's own document in `(vla-get-documents (vlax-get-acad-object))`. In the box press **Bring them back** | The box says 2 objects. Both circles are back, each in its own drawing; the answer says 2 brought back | NOT RUN |
| CD2 | CD1, but first erase another object by hand in B and save B | Only the two circles come back; the object erased by hand stays erased | NOT RUN |
| CD3 | CD1 with A read-only (open it as read-only) and A's circle on a locked layer | Both back. If AutoCAD refuses one, the answer and the command line say how many, in which drawing and why | NOT RUN |
| CD4 | In B erase with Heron a block that has attributes, then **Bring them back**; the same for a job that erases a block definition's contents (`autocad_purge` of an unused block) | The block is back with its attributes, and the answer says all came back. After the purge the block is in the list again and can be inserted whole | NOT RUN |
| CD5 | Ctrl+Z once in each drawing after CD1 | Note what one Ctrl+Z takes back in each; no crash, no lock left | NOT RUN |
| CD6 | Ask for a long `autocad_run_lisp` (for example 20,000 circles). While it runs, or as soon as AutoCAD lets you, press **Heron** and disconnect. When AutoCAD is idle wait 10 seconds, press Ctrl+S | It saves; no "Publish is off" message; the banner is gone and tabs can be changed | NOT RUN |
| CD7 | CD6 with `(command "_.QSAVE")` at the end of the AutoLISP | That save is still stopped; your own Ctrl+S 10 seconds later works | NOT RUN |
| CD8 | Two AutoCADs connected, a job in each at the same time; open today's `addin-` file in `%LOCALAPPDATA%\Heron\autocad\logs` | Whole lines from both, each with its AutoCAD's process number, the one Bridge Status shows | NOT RUN |
| CD9 | `autocad_sheet_set` for three new sheets; press Ctrl+Z **once** | All three sheets are gone, as the tool promises | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): three sheets with their viewports made in one call, and all three gone with one Ctrl+Z |
| CD10 | `autocad_hyperlinks` gives five objects a link, then in one call another link; press Ctrl+Z **once** | All five have their first link again, which the tool counts on when it cannot put a link back itself | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): five objects had their link changed in one call, and all five have the first one again after one Ctrl+Z |

## Group CE - Names inside a list that are not used (D-178) (AutoCAD 2027, this PC)

Added on 2026-12-26 ([D-178](DECISIONS.md), #366). Tested offline only. The last column says which rows have run in AutoCAD. Only the
server changed: restart it. A scratch drawing, `autocad_status` first, Changes on.

| Row | Do | Pass looks like | Result |
|---|---|---|---|
| CE1 | `autocad_batch_draw` with two lines, the second with `"linetype": "HIDDEN"` | Both lines are drawn, continuous. `warning` names 'linetype' in operation 1, and `not_used` has it once | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): both lines drawn, linetype ByLayer (continuous); the warning: 'Not used, because this tool does not read it there: 'linetype' in operations 1 (counted from 0). The rest was taken as given.' |
| CE2 | CE1 with quiet=true, then with dry_run=true | The same warning both times; after the dry run nothing is left in the drawing | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): the same warning with quiet=true and with dry_run=true, and the dry run left nothing |
| CE3 | A batch of 200 lines with no name out of place | As before: no `warning`, no `not_used`, and no slower | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): 200 lines in 0.406 s (492.6 a second), no warning and no not_used. Not read: the time before this change |
| CE4 | CE1 with coords="ucs" after `autocad_set_ucs` turned 30 degrees | The lines land where they did before this change, and the warning is the same | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): both lines land where a UCS turned by 30 degrees puts them, and the warning is the same |
| CE5 | `autocad_create_styles` with a text style that has `font_name` in place of `font`; then the same name again with every right option and replace=false | The style is made and `font_name` is named. The second says it is there already and names nothing | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): the style is made and font_name is named ('Not used, because this tool does not read it there: 'font_name' in text_styles 1 (counted from 1). T...'); the second call says it is there already and names nothing |
| CE6 | `autocad_set_table_cells` with `"text_height": 5` beside a value | The cell's text changes, its height does not, and the warning says so | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): the text is DN80, its height still 4.5, and the warning names text_height |

## Group CF - Undo in the right drawing, and two kinds of old polyline (D-179) (AutoCAD 2027, this PC)

Added on 2026-12-26 ([D-179](DECISIONS.md), #363, #369). Tested offline only. The last column says which rows have run in AutoCAD. Only
the server changed: restart it. Use **copies** of drawings, never the originals. Ask to Keep off, except in CF2.

| Row | Do | Pass looks like | Result |
|---|---|---|---|
| CF1 | Two drawings open. `autocad_explode` on a block, then press Undo the whole change | The block is back, the pieces are gone, the other drawing is untouched; the answer says NOTHING CHANGED | NOT RUN |
| CF2 | Ask to Keep on, two drawings open. Draw a circle with Heron and press Discard; then the same as a dry run | Both times the circle is gone and nothing changed in the other drawing | NOT RUN |
| CF3 | CF1 with the drawing pulled out into a floating window (AutoCAD 2022 or later) | The same as CF1, never "another drawing is in front" | NOT RUN |
| CF4 | Draw an old-style 2D polyline (PLINETYPE 0, then PLINE), two 3DPOLY and a polygon mesh. `autocad_list_entities` with entity_type polyline2d, then polyline3d, then each with summary_only=true | 1, then 2, both ways; the mesh in neither | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): one polyline2d and two polyline3d, in the list and in the summary; the mesh is in neither |
| CF5 | `autocad_total_length` with entity_type polyline3d on the drawing of CF4 | The length of the two 3D polylines alone | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): 2 objects, 2200 in all: the two 3D polylines measured in space, and nothing of the flat one or the mesh |

## Group CG - What steps did not use or finish, and a job that stays in its drawing (D-180) (AutoCAD 2027, this PC)

Added on 2026-12-26 ([D-180](DECISIONS.md), #370). Tested offline only. The last column says which rows have run in AutoCAD. Only the
server changed: restart it. A scratch drawing, `autocad_status` first, Changes on.

| Row | Do | Pass looks like | Result |
|---|---|---|---|
| CG1 | `autocad_sequence` with one circle that has `"layer": "0"` beside its `args`, on another current layer | The circle is on the current layer. `warning` names 'layer' and says `args.layer` | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): the circle is on the current layer; the warning: 'Not used, because this tool does not read it there: 'layer' in steps 1 (counted from 1), did you mean 'args.layer'? The rest was taken as gi' |
| CG2 | `autocad_saved_command` save over a command that exists, then delete it, both with dry_run=true | It says what it would do; `action="show"` gives the old command both times | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): both dry runs say what they would do, and show gives the old command each time. The command was the runner's own, and is deleted |
| CG3 | A sequence: move three circles, two of them on a locked layer, then draw a line | One circle moves and the line is drawn. The first line says 1 step did only part of its work; `hint` names step 1 | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): one circle moved, the two on the locked layer stayed, the line is drawn. First line: 'DONE - 1 added, 1 changed, 0 erased. Changed: 1 circle; 1 step did only part of its work, see 'hint' below.' |
| CG4 | CG3 as a saved command, run from the Heron palette | The palette says the same, in red | NOT RUN |
| CG5 | Two drawings open. Play a job of 40 circles; while it runs have a second agent of the same chat switch to the other drawing and call `autocad_status` | The job stops and names both drawings; no circle is in the other one | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): stopped at step 5, naming both drawings: 'Error: Another drawing came to the front while this began: it is for lc-cg5.dwg, and lc-cg5-other.dwg is in front now. Nothing was sent to A...'; 4 circles in its own drawing, none in the other |
| CG6 | A job of circles with a Save As to a new name in the middle (Publish on) | It goes on to the end in the new file | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): ten circles with a Save As after the fifth: the job went on to the end in the new file |
| CG7 | CG6 while you do the Save As by hand in AutoCAD | The same | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): forty circles with a Save As by the runner while they were drawn: the job went on to the end in the new file |
| CG8 | After CG7, a new chat: `autocad_status`, then the same job without `start_at` | Refused; it says where the job was played and gives the choices. Nothing is drawn | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): a second chat is refused: 'This job was played in lc-cg8.dwg (2026-12-27T10:02:36): all 3 steps. The drawing Heron last checked is lc-cg8-new.dwg. If that is the same drawing under a new name, its ...', with both choices; still three circles |
| CG9 | A job whose one step erases two objects; in the erase question press **Bring them back** | The job stops at that step and says the modeller did not keep all of its work | NOT RUN |
| CG10 | A sequence: detach an xref with `confirm` left out, then draw a line | The xref is still there and the line is drawn. `ran` is 1; `hint` says step 1 only looked | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): the xref is still there and the line is drawn; ran is 1; the hint: 'Not confirmed, so step 1 (manage xref) only looked and changed nothing: its result says what it would do.' |
| CG11 | Two drawings open. Play a job of 40 circles, then `autocad_list_layers` ten times; bring the other drawing to the front by hand during the lists | The job stops at a list step and names both drawings. No list is of the other drawing | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): stopped at list step 13 and named both drawings, so no list was read from the other one. With 10 circles and 60 lists, for the time to switch |

## Group CH - Run, update check and example standard in an installed Heron (D-181) (AutoCAD 2027, this PC)

Added on 2026-12-26 ([D-181](DECISIONS.md), #373 to #376). Tested offline only. **Nothing here has run in AutoCAD or on
a real installation.** Needs a **release** of this change, not the source. CH5 to CH8 use the zip, on a PC where the
setup was not used (CH9 is the setup). Keep a copy of `%LOCALAPPDATA%\Heron\autocad\commands` first.

| Row | Do | Pass looks like | Result |
|---|---|---|---|
| CH1 | Installed Heron, a chat started once, a saved command with one input. In the palette: Saved commands, fill it, **Run** | The command runs in the drawing and the palette says Done with the step count | NOT RUN |
| CH2 | CH1 with this plug-in and the server exe of 1.10.0; then the plug-in of 1.10.0 with this server exe | Run works both times | NOT RUN |
| CH3 | Start menu > Heron AI for AutoCAD > **Check for a newer Heron**, with the newest installed and with an older one | "You have the newest version", then the newer number and its page. Nothing is installed | NOT RUN |
| CH4 | Installed Heron, no office standard loaded: `autocad_layer_standard`, then `autocad_check_standards` with layer_standard="example" | Both use the example that ships with Heron; no "Could not read the layer standard" | NOT RUN |
| CH5 | AutoCAD closed, a Claude chat with Heron open: run **Install.bat**, **Rollback.bat**, **Uninstall.bat** | Each says to quit Claude Desktop and close Claude Code, and that nothing was changed; the chat still works | NOT RUN |
| CH6 | Download the zip with a browser, unzip it in Explorer without unblocking, Install.bat; start AutoCAD 2021-2024 | The Heron tab loads. In the installed files' Properties there is no Unblock box | NOT RUN |
| CH7 | Update with a newer zip, then **Rollback.bat**, then **Uninstall.bat**, all closed | Each says what it did; the old version works again; at the end only your own files are left in `%LOCALAPPDATA%\Heron\autocad` | NOT RUN |
| CH8 | Install.bat while Explorer or an editor holds a file of the installed bundle open | It says what Windows said and that everything was put back; AutoCAD still loads the earlier version | NOT RUN |
| CH9 | Setup of one version, then a newer zip's Install.bat over it, then Windows Settings > Apps > Uninstall | No `HeronAutoCAD.bundle` is left; saved commands, notes, check lists and logs are | NOT RUN |

## Group CI - Flatten, make block, break at blocks, find and replace, batch in a UCS (D-182) (AutoCAD 2027, this PC)

Added on 2026-12-26 ([D-182](DECISIONS.md), #389 to #394, #402, #404, #408, #409). Tested offline only. The last column says which rows have run in AutoCAD. Only
the server changed: restart it. A scratch drawing in millimetres, `autocad_status` first, Changes on.

| Row | Do | Pass looks like | Result |
|---|---|---|---|
| CI1 | Draw a line from 0,0,500 to 1000,0,900, a circle at Z 300, a centred text at Z 300, an attributed block at Z 300, a 3DPOLY that climbs and a line straight up. `autocad_tidy_entities` with flatten_z=0, first dry, then dry_run=false | Properties shows Z 0 for both ends of the line, the circle, the text and the block with its attributes; none moved in plan. The 3DPOLY and the vertical line are untouched and in `not_flattened`, each with its reason | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): line, circle, centred text, block and its attribute are at Z 0 and did not move in plan; the 3D polyline and the upright line are as they were, in not_flattened: it is not flat: it runs from Z 0 to 700; it is a vertical line: flat, nothing would be left of it |
| CI2 | On a sheet, draw a circle and a line; `autocad_make_block` with both handles | The block is on the sheet at the same place, nothing new in model space, `space` names the sheet. One Undo brings the circle and line back | NOT RUN |
| CI3 | CI2 with one object on a locked layer; then with one object from model space | Refused both times before anything is made: INSERT does not list the name | NOT RUN |
| CI4 | `autocad_place_along` and `autocad_label_segment_lengths` on a line on the sheet | The blocks and the label are on the sheet, on the line | NOT RUN |
| CI5 | Model space: a valve block over a pipe line at Z 3000, a second line under it on a locked layer. The sheet: a frame line at the same x and y. `autocad_break_at_blocks` | The pipe has a gap and all four ends are at Z 3000. The locked line is whole and in `skipped` with its layer. The frame is whole | **PASS** 2026-12-26, AutoCAD 2027 (26.0s) |
| CI6 | An MText with "ROOM 25", 25 high by its own format, and one word "FCU-01" with 01 in red. `autocad_find_replace_text` 25 to 30, then FCU-01 to AHU-07 | ROOM 30 in the same height; AHU-07 in the colour FCU had, and `across_format` 1 | NOT RUN |
| CI7 | The same find in a multileader, a table cell with its own format, a dimension override and a multiline attribute | Only the words change; the look stays. **Not known offline:** whether a table cell and a multiline attribute give their codes over COM. If one loses its format, write down which | **PASS** 2026-12-26, AutoCAD 2027 (26.0s): LCFCU-01 became LCAHU-07 in the multileader, the dimension, the table cell, the multiline attribute; the red stayed in the multileader, the dimension, the table cell, the multiline attribute. |
| CI8 | `autocad_batch_draw` with a rectangle (`"bulges"` and `"elevation": 100` on it), a polyline and a hatch with elevation 100, in world; then `autocad_set_ucs` with the origin at Z 1000 and the same with coords="ucs" | The same shapes, square corners both times; Z 100, then Z 1100. `bulges` is named as not used both times | NOT RUN |
| CI9 | PLINETYPE 0, then PLINE with four corners. `autocad_get_entity` on it | Four corners, with the x and y of the drawing | NOT RUN |
| CI10 | Layers M.DUCT and M-DUCT, a text "25" on each. `autocad_find_replace_text` 25 to 30 with layer="M.DUCT", then the same with layer="M?DUCT" | First only the text on M.DUCT changes, then the other one too | NOT RUN |
| CI11 | A drawing with "DN50" as a text, in a multileader and in a table. `autocad_count_text(pattern="DN50")`, then `autocad_find_text(query="DN50")` | The count is 1 and `not_counted` names the labels and tables; the search finds all three | NOT RUN |
| CI12 | `autocad_make_block` and `autocad_place_along` named POST, with layer="A/B"; then `autocad_batch_draw` with two points, on layers NEW-A and "B/AD" | Each refused with nothing drawn, no block POST and no layer NEW-A in the drawing | NOT RUN |
| CI13 | Two texts, one typed `%%c50` and one Ø50, an MText typed 45%%d and a tag `%%c80` in a block. `autocad_find_text` for "Ø50", "45°", "Ø80" and `%%c50`; then `autocad_count_text(pattern="Ø")` | Two, one, one and one found, each text as it was typed; the count names Ø50 in `counted_apart` with 2. Note what an MText gives for a sign typed in the editor | NOT RUN |

## Group CJ - Deleting a layer, refusals and their reasons (D-183) (AutoCAD 2027, this PC)

Added on 2026-12-26 ([D-183](DECISIONS.md), #379 to #387). Tested offline only. The last column says which rows have run in AutoCAD.
Only the server changed: restart it. A scratch drawing, `autocad_status` first, Changes on.

| Row | Do | Pass looks like | Result |
|---|---|---|---|
| CJ1 | Layers M.DUCT and M-DUCT, two lines on each. `autocad_list_layers` with counts, then `autocad_delete_layer` for M.DUCT with delete_contents and confirm | Each counts 2. Only M.DUCT and its two lines go | NOT RUN |
| CJ2 | A block with a line on M-DUCT inside, and a line on M-DUCT in the model. Delete the layer: first the preview, then with confirm | The preview has `cannot_delete` naming the block. The second is refused, says nothing was changed, and the line is still there | NOT RUN |
| CJ3 | CJ2 with a placed block whose attribute is on M-DUCT and the block itself on 0; then with both on M-DUCT and nothing else using it | The first is refused for the attribute. The second goes, layer and all | **PASS** 2026-12-26, AutoCAD 2027 (26.0s): with the attribute on it and the block on 0: refused ('AutoCAD would not delete the layer 'LC-CJ3-DUCT' (Object is referenced by other object(s) (source: AutoCAD.Application)), so it is still there. Layer '); with both on it: the block and the layer went |
| CJ4 | A dynamic block or an associative array on M-DUCT only, delete the layer | It goes; or the answer says how many objects were erased and that the layer is still there. Note which | NOT RUN |
| CJ5 | `autocad_create_layer` with a linetype that does not exist, and with one that does | The first makes no layer. The second does, and `current` is right for a layer that was already current | NOT RUN |
| CJ6 | One line on a locked layer and one not: `autocad_modify_entity` color red on both; then `autocad_mirror_entities` with delete_original | Colour: one done, one in `failed` with the locked layer's name. Mirror: `originals_deleted` false and the locked one in `originals_kept` | NOT RUN |
| CJ7 | `autocad_place_title_block` with replace_existing on a sheet whose old title block is on a locked layer; unlock and repeat | Refused, the sheet has one title block; then replaced, still one | NOT RUN |
| CJ8 | `autocad_page_setup` for the same sheet twice and a second sheet, with a plot style that does not exist | Refused, and both sheets read the page setup they had | NOT RUN |
| CJ9 | `autocad_set_sun` with a place and a time in a normal drawing | Both are set as before. The put-back needs a refusal by AutoCAD: note it if one happens | NOT RUN |
| CJ10 | `autocad_draw_line` with `linetype` HIDEN, then with layer `A/B`, then with linetype HIDDEN on a new layer (#402) | Twice an error and no line in the drawing; then one line, dashed, on the new layer | NOT RUN |
| CJ11 | `autocad_set_render_exposure` to 12, then again to 12, then back | The first line names the exposure and both values; the second says nothing was changed | NOT RUN |
| CJ12 | M-DUCT current, M-PIPE not: `autocad_set_layer_state` name M-*, frozen=true; then on=false | Frozen: M-PIPE done, M-DUCT in `failed` as the current layer, with the hint. Off: note whether AutoCAD takes it for the current layer | NOT RUN |
| CJ13 | `autocad_place_title_block` with the same sheet twice in `layouts` | One title block, and the warning names the sheet | NOT RUN |
| CJ14 | A layer with 50 dimensions and nothing else on it: `autocad_delete_layer` with delete_contents and confirm. Time it | It goes, layer and all; note the seconds | **PASS** 2026-12-26, AutoCAD 2027 (26.0s) |
| CJ15 | CJ14 with about 1,500 dimensions | Refused with "on a guess", nothing erased. `autocad_delete_entities` for the layer, then delete the empty layer: it goes, or AutoCAD's reason is told | NOT RUN |

## Group CK - A stopped chat, and undo beside your own work (D-184) (AutoCAD 2027, this PC)

Added on 2026-12-26 ([D-184](DECISIONS.md), #396 to #400; CK14 to CK25 #397, #413 to #419). Built and tested offline only.
The last column says which rows have run in AutoCAD. Do CK23 first, with the plug-in you have. The server and the plug-in both changed: install
both for the other rows. A scratch drawing, `autocad_status` first, Changes on,
**Publish off**. To stop a call: press Esc (or Stop) in the chat. "Free" means: the banner is gone and your own Ctrl+S saves.

| Row | Do | Pass looks like | Result |
|---|---|---|---|
| CK1 | Ask to Keep on. Have Heron draw a circle. While **Keep what Heron just did?** is open, stop the call in the chat, wait 10 seconds, press **Discard** | The circle goes and AutoCAD is free within a few seconds. `autocad_activity` says discarded, and that the chat had stopped it | NOT RUN |
| CK2 | CK1, but press **Keep** | The circle stays, AutoCAD is free, the list says done | NOT RUN |
| CK3 | CK1, but before you answer ask the same chat for `autocad_status` | After about 10 seconds it says to answer the question in AutoCAD. Answer it: the next status works | NOT RUN |
| CK4 | Ask to Keep off. `autocad_batch_draw` of 5,000 lines; stop the call while the banner says Changing | What had begun is finished, then AutoCAD is free. The list says the chat stopped it after it began to write | NOT RUN |
| CK5 | CK1, but close the whole chat program (Claude) while the question is open; then press Discard | Heron's server is gone from Task Manager in a few seconds. The circle stays; the command line and the palette say its chat stopped before it could take it back. AutoCAD is free | NOT RUN |
| CK6 | Two drawings open, CK1; before you press Discard bring the other drawing to the front | Nothing is undone in the other drawing | NOT RUN |
| CK7 | Ask to Keep off. Heron draws a circle, you draw a line by hand. Ask "undo that" **twice** | Refused both times, and your line is still there | NOT RUN |
| CK8 | Heron draws a circle, then sets DIMSCALE with `autocad_set_variable` (Admin on). Ask "undo that" | Refused: Set Variable came after it. The circle is still there | NOT RUN |
| CK9 | Admin on. `autocad_run_lisp('(command "_.LINE" "0,0")')` | The first line says OUTCOME UNKNOWN and names LINE; AutoCAD is at its prompt | NOT RUN |
| CK10 | `autocad_create_layer` with a linetype that does not exist | REFUSED, and there is no new layer | NOT RUN |
| CK11 | Start AutoCAD as Administrator and press Heron; the chat runs as usual. Read `autocad://diagnose`, then look in `%LOCALAPPDATA%\Heron\autocad\bridges` | The file with that AutoCAD's process number is still there | NOT RUN |
| CK12 | One job longer than 20 minutes that is many small pieces of work, if you have one: `autocad_check_folder` on a folder of a few hundred drawings (a PDF is one piece, CK14) | It runs to its end: the banner stays and no other chat gets in while it works | NOT RUN |
| CK13 | Ask to Keep off. `autocad_sequence` of three circles, then "undo that"; then the same with Ask to Keep on and Keep pressed | Off: refused, the three circles stay, Ctrl+Z takes them one at a time. On: all three go and `removed` names them | NOT RUN |
| CK14 | Publish on. `autocad_publish_pdf` with overwrite of a set that takes more than 5 minutes, over a good older PDF. At minute 6 press Ctrl+S in AutoCAD, and ask another chat for a change | The other chat is refused, the banner is there, and the chat gets the finished PDF. Your save is not refused: it waits until AutoCAD is free and is then done | NOT RUN |
| CK15 | CK14, but stop the call in the chat at minute 1 and ask for `autocad_status` | The PDF is finished. Status says to wait. The list says the chat stopped it after it began to write | NOT RUN |
| CK16 | Ask to Keep off. Heron draws a circle, then you make a layer by hand. "Undo that" twice, then **Undo** on the Heron palette. The same with another current layer, a new text style, a UCS, and a layer you only recolour | Refused each time with "your own work", and what you made is still there | NOT RUN |
| CK17 | Ask to Keep on, Keep pressed: Heron draws a circle, you zoom, "undo that". Then the same with Ask to Keep off. Each once with the ZOOM command and once with the mouse wheel | On: the circle goes. Off: refused because of the zoom, use Ctrl+Z. With the wheel this is not known: if it is not refused, note whether the zoom or the circle went back | NOT RUN |
| CK18 | One circle by Heron and nothing else, "undo that": Ask to Keep on and off, after a layer Heron made instead of a circle, and with an `autocad_preview` in between | Undone each time. If one is refused, note which command or setting came between | **PASS** 2026-12-26, AutoCAD 2027 (26.0s): plug-in 1.10.0, Ask to Keep off: a circle, a layer Heron made, and a circle with autocad_preview in between were each taken back by one undo_last. Not read: the same with Ask to Keep on (turn it on and run --row CK18 again) |
| CK19 | Publish on. Heron draws a circle, then saves. "Undo that". Then a circle, a new linetype with `autocad_create_linetype`, "undo that" | Refused both times, naming the save or the linetype | NOT RUN |
| CK20 | Heron draws a circle. Start LINE by hand and leave it at its prompt. "Undo that", then press Esc and ask again | Refused: AutoCAD is in a command, and nothing was typed into LINE. After Esc it is refused as your own work: Ctrl+Z takes the circle | NOT RUN |
| CK21 | Heron draws a circle; save it, close the drawing and open it again; `autocad_status`, "undo that" | Refused: it was closed since | NOT RUN |
| CK22 | Ask to Keep on. Ask for two circles in one message, so the second call waits. Stop the chat while the first question is open | The second does not wait for minutes: after about 10 seconds it is refused with the reason. Answer the question: AutoCAD is free | NOT RUN |
| CK23 | **Before the new plug-in is installed:** the new server with the plug-in you have (1.8.0 to 1.10.0). One circle by Heron and nothing else, "undo that": Ask to Keep on and off. Then a circle, a layer made by hand, "undo that" | The circle goes both times. After the layer it is refused, and the layer is still there | NOT RUN |
| CK24 | Heron connected, one drawing open. **Open a second drawing by hand.** Heron draws a circle in it, you draw a line by hand, "undo that". The same in a new drawing (QNEW) | Refused with "your own work": the circle and your line are both still there | NOT RUN |
| CK25 | Ask to Keep on, Keep pressed: Heron draws a circle, you click a sheet tab and then Model, press Ctrl+A and Esc, "undo that". Then the same with Ask to Keep off | On: the circle goes. Off: refused, use Ctrl+Z. If it says "your own work", note what you did last. Then a circle, right-click a sheet tab, **New layout**, "undo that": refused as your own work, and the new sheet is still there | NOT RUN |

## Group CL - Find text everywhere, a class name as a type, what measure leaves out (D-185) (AutoCAD 2027, this PC)

Added on 2026-12-26 ([D-185](DECISIONS.md), #388). Tested offline only. The last column says which rows have run in AutoCAD. Only the
server changed: restart it. A scratch drawing with the word AHU-01 in: a text, a multileader, a dimension typed over
as `AHU-01 <>`, a table cell, and a text inside a block placed twice.

| Row | Do | Pass looks like | Result |
|---|---|---|---|
| CL1 | `autocad_find_text` query=AHU-01 | Four matches, `source` text, mleader, dimension and table, each at its place (the label at its arrow); `in_blocks` names the block | NOT RUN |
| CL2 | CL1 with in_blocks=true | The text in the block is listed under `in_blocks`, with 2 copies | NOT RUN |
| CL3 | Draw a line yourself, run CL1, press Ctrl+Z once | Your line goes: the search left no undo step | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): a line drawn by hand, a search that found 1, one Ctrl+Z: the line went, so the search left no undo step |
| CL4 | CL1 on a server started with `--no-bridge` | The same matches (Ctrl+Z may need one press more) | NOT RUN |
| CL5 | A multileader whose content is a block (a balloon) with the word in it, then CL1 | `not_searched` names one multileader with a block | NOT RUN |
| CL6 | A real drawing with thousands of dimensions: time `autocad_find_text` query=zzz | Write the time; AutoCAD stays usable, no time-out in the chat | **PASS** 2026-12-26, AutoCAD 2027 (26.0s): query=zzz through 1000 plain dimensions took 3.7 s. Not read: a real drawing with thousands of dimensions, and whether AutoCAD stays usable meanwhile |
| CL7 | AutoCAD MEP or Architecture, one duct or wall: `autocad_list_entities` summary_only=true, then again with entity_type set to the class name it gave, with and without summary_only | The same number each time, and only those objects | NOT RUN |
| CL8 | CL7 with a letter wrong in the class name | 0, and `type_note` says the name must be written exactly | NOT RUN |
| CL9 | A layer with two lines, a circle and a spline: `autocad_measure` layer=..., then `autocad_total_length` | measure gives the length of the two lines and names 1 circle and 1 spline; the other tool includes them | NOT RUN |
| CL10 | Layers `M.DUCT` and `M-DUCT`, two lines on the first and three on the other: `autocad_list_entities` layer=M.DUCT, `autocad_measure` and `autocad_total_length` on it, then `autocad_delete_entities` layer=M.DUCT without confirm | 2 every time, and only on M.DUCT | NOT RUN |

## Group CM - What the plug-in's windows say and do (D-187, D-189, D-191) (AutoCAD 2027, this PC)

Added on 2026-12-26 ([D-187](DECISIONS.md); CM11 and CM12: D-189; CM13: D-191). **CM11 to CM13 have been run in AutoCAD, CM11 in part.** CM8 needs the
new server only; the other rows need the new plug-in. Use a scratch drawing.

| Row | Do | Pass looks like | Result |
|---|---|---|---|
| CM1 | Heron connected, a drawing with an unsaved change. Click AutoCAD's own X, then **Cancel** on "Save changes?" | AutoCAD stays open, the Heron button still shows connected, and `autocad_status` in the chat answers | NOT RUN |
| CM2 | CM1 with **Stop Heron now** on | Heron is connected and still stopped: the chat is refused until you pick Stop Heron now again | NOT RUN |
| CM3 | Pick **Stop Heron now**, open Bridge Status; pick it again and open Bridge Status | First "Stopped", in amber. Then "Connected" | NOT RUN |
| CM4 | Heron draws a circle. Start LINE, click one point, then press **Undo** on the Heron palette | It says to press Esc first. Nothing was typed into LINE | NOT RUN |
| CM5 | Pick a saved command on the palette and type a value. In the chat, save the command again with another default | The form is new, with the new default, and a line under it says so | NOT RUN |
| CM6 | CM5, but save it again with another step only | What you typed is still there | NOT RUN |
| CM7 | A viewport on a locked layer, Model on screen: `autocad_change_viewport` on it | Refused, naming the layer. Model is still on screen | **PASS** 2026-12-27, AutoCAD 26.0s (LMS Tech): refused naming the layer ('2E3 is on the locked layer 'LC-CM7-VP'. Unlock the layer first. Nothing was changed.'), Model still in front |
| CM8 | Give a saved drawing the read-only mark in Windows, open it, `autocad_etransmit` | The pack holds it with its paths rewritten. No `heron-etransmit-` folder is left in `%TEMP%`. Your own file is still read-only | NOT RUN |
| CM9 | AutoCAD on a second screen with another Windows scaling, if you have one. Heron draws something | The banner is at the top in the middle of that AutoCAD | NOT RUN |
| CM10 | Ask to Keep on, the erase question on. A long job that also erases, such as `autocad_sequence` with many steps; turn Ask to Keep **off** in Settings while it runs | The Keep question still comes for that job. The next job is not asked | NOT RUN |
| CM11 | Heron draws something. While its banner shows, move AutoCAD's window, then minimise it and bring it back | The banner is at the top of the window in its middle, 16 px down as in Revit. It goes along, and is gone while AutoCAD is minimised. A job that ends meanwhile leaves no card behind | NOT RUN (part seen 2026-12-27, AutoCAD 26.0s: in the middle, and along with a move and a resize; the owner: "banner is perfect now". Not seen: minimised) |
| CM12 | Draw a line by hand. Ask Heron to count the objects, and to list the layers, the lights and the layer states. Press Ctrl+Z once | The count is right, not 0. Your line goes. The layer states of a drawing without any are an empty list | **FAIL** 2026-12-27, AutoCAD 2027 (26.0s): the count was right, and after the layers, the lights or a count by type one Ctrl+Z took the line. After a list of the objects one by one it took two: AutoCAD keeps an empty step for a selection over COM ([D-191](DECISIONS.md)). The layer states were not looked at |
| CM13 | A drawing with unsaved work stays open beside it. Save a scratch drawing and close it at once, ten times | AutoCAD stays open, and Heron still answers. The plug-in before D-191 ended AutoCAD here | **PASS** 2026-12-27, AutoCAD 2027 (26.0s): ten rounds, the unsaved line was still there, `autocad_status` answered |
| CM14 | A saved scratch drawing is closed by the command `CLOSE`, then by `(command "_.CLOSE")` from LISP, three times each and three more with other LISP before it | AutoCAD stays open and Heron still answers: the end of the command is told for a drawing that is already closed | **PASS** 2026-12-27, AutoCAD 2027 (26.0s): nine closes, `autocad_status` answered |
