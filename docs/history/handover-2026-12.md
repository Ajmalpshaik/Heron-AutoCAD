# Handover notes, December 2026

> **History.** The work notes of December 2026, newest first, word for word. Counts, versions, "Next" lines and "NOT RUN" are of
> their day. Where the work stands now: [HANDOVER](../HANDOVER.md). Other months: [November 2026](handover-2026-11.md) · [October 2026](handover-2026-10.md).

<details><summary><b>All 11 notes of the month</b></summary>

- [2026-12-26 (most open issues fixed in code, in no release yet, nothing run in AutoCAD)](#earlier---2026-12-26-most-open-issues-fixed-in-code-in-no-release-yet-nothing-run-in-autocad)
- [2026-12-26 (eleven issues from setting up a render; nothing was fixed)](#earlier---2026-12-26-eleven-issues-from-setting-up-a-render-nothing-was-fixed)
- [2026-12-26 (six issues from long drawing runs; nothing was fixed)](#earlier---2026-12-26-six-issues-from-long-drawing-runs-nothing-was-fixed)
- [2026-12-18 (three defects from the fan-coil CAD blocks, D-160)](#earlier---2026-12-18-three-defects-from-the-fan-coil-cad-blocks-d-160)
- [2026-12-13 (release v1.10.0 prepared: the AutoCAD 2020 build and the D-157 / D-158 fixes)](#earlier---2026-12-13-release-v1100-prepared-the-autocad-2020-build-and-the-d-157--d-158-fixes)
- [2026-12-13 (an AutoCAD 2020 build, D-159)](#earlier---2026-12-13-an-autocad-2020-build-d-159)
- [2026-12-06 (a new layer said NOTHING CHANGED, D-158)](#earlier---2026-12-06-a-new-layer-said-nothing-changed-d-158)
- [2026-12-03 (fixes from the live run of 2026-12-02, D-157; PR #290 merged)](#earlier---2026-12-03-fixes-from-the-live-run-of-2026-12-02-d-157-pr-290-merged)
- [2026-12-03 (release v1.9.2 prepared: the wipeout and flat views / section fixes)](#earlier---2026-12-03-release-v192-prepared-the-wipeout-and-flat-views--section-fixes)
- [2026-12-03 (#291 wipeout and #292 flat views fixed in code, D-156)](#earlier---2026-12-03-291-wipeout-and-292-flat-views-fixed-in-code-d-156)
- [2026-12-01 (release v1.9.1 prepared: the same tools as 1.9.0)](#earlier---2026-12-01-release-v191-prepared-the-same-tools-as-190)

</details>

---

## Earlier - 2026-12-26 (most open issues fixed in code, in no release yet, nothing run in AutoCAD)

**Not finished yet.** What is left, in this order: (1) the open issues that need no AutoCAD, (2) the live checks below, (3) building and
installing the new plug-in, (4) a release, only on the owner's yes. The owner asked on 2026-12-26 to go on with the open issues, and
offered to open AutoCAD for the checks.

**In short:** the newest release is still v1.10.0 (plug-in 1.10.0, server 1.12.0). Since then most of the open
issues were fixed on `main`, tested offline only. What a user notices, line by line: "Unreleased" in the
[CHANGELOG](../../CHANGELOG.md). Why each thing is as it is: D-161 to D-185 in [DECISIONS](../DECISIONS.md).

| Merged | What |
|---|---|
| #348, #368 | An option a tool does not have is refused; a name not used inside a list is told (D-161, D-178) |
| #351, #364, #371 | Several AutoCADs at once, a chat can let go of one, "Bring them back" and undo in the right drawing (D-164, D-165, D-177, D-179) |
| #352, #354, #365 | Honest change counts and undo advice, failure reasons, a clearer status (D-162, D-175) |
| #347, #357, #362 | Finding and listing, inside blocks, layer materials, delete by rule, labels and tables (D-168, D-171, D-173, D-174) |
| #349, #350, #356, #361 | Preview, sheets and viewports, publish over an old PDF, lights, sun and render quality (D-163, D-166, D-167, D-169) |
| #355, #367, #401 | The Settings window; a long prepared job played from a file, and steps that say what they left out (D-170, D-176, D-180) |
| #395, #407 | Deleting a layer touches only that layer; no half-made object; answers give the true reason (D-183) |
| #405, #406, #410 | Flatten, break at blocks, make block, find and replace; find text looks everywhere (D-182, D-185) |
| #412, #420 | A stopped chat ends its job; a long PDF is watched to its end; "undo that" is refused when Heron sees work of yours since; REFUSED only when it is so (D-184) |
| #403 | The palette's **Run**, the update check and the zip's installer work in an installed Heron, from the next release (D-181) |
| #422 | The release workflow's own setup check no longer stops a release whose checks all passed |
| #424 | The pages a modeller reads are written new: front page, install, seven short guides (`docs/guides/`), help |

**Open issues, and why they are open:**

| Issues | Why |
|---|---|
| #303, #310, #319, #321, #328, #338, #344, #346, #358, #369 | Done or explained in code; each waits for a live check in AutoCAD |
| #360 | **The owner decides:** should saving over another drawing be refused unless you say overwrite? Recommended: yes |
| #263, #216, #75, #70 | Later. #263 waits for live row T7, #216 for group AQ, #75 for Heron AI, #70 for the owner's layer list |
| #421 | The list of smaller things found in these rounds and left for later |

**Live rows that matter most** ([NEEDS-CHECKING](../NEEDS-CHECKING.md); all by hand,
[no script runs them](../../tools/README.md#groups-to-run-by-hand)):

1. **CK23 first, before the new plug-in is installed:** the new server with the plug-in you have now. It cannot be done
   afterwards without going back.
2. **BP4**: an ordinary job from Claude Desktop and from Claude Code. If a client adds an option of
   its own, every call would now be refused.
3. **CK1 and CK7**: stop the chat while the Keep box is open and then press Discard; ask "undo that" twice after a line of
   your own. Then **CK24, CK25 and CK18**: undo in a drawing you opened by hand, after a click on a sheet tab, and the
   ordinary undo, which must still work.
4. BS2 to BS4 (several AutoCADs), then CD1 to CD4 and CF1 to CF3 (bring back and undo in the right drawing). Run A8, A8b
   and A8c again too: they passed in October, but the code behind Discard has changed (#371, #412, #420).
5. **CJ3 and CJ14** early: they decide whether a layer with dimensions or attributes can be deleted at all. If AutoCAD does
   not tell what an object inside a block belongs to, it is refused every time (nothing is lost, and the answer gives
   two other ways).
6. BU1 (a PDF replaced), BW1 and BW8 (sun, render minutes), BQ3 to BQ5 (change counts), BR8 (preview speed).
7. BV3 and BV4 (leaders), BT5 and BT7 (viewports), CA7 to CA9 (delete by rule), BY1 (label arrows), then CB and CC.
8. CG5 to CG8 (a job stays in its drawing), CL3, CL6 and CL7 (find text: undo, speed, class names), CI1, CI5 and CI7
   (flatten, break, formats), then the rest of CK. Group CH needs a real release.

**Trial release run** (2026-12-26, GitHub's clean Windows, no AutoCAD, nothing published): the package builds, and all 61
checks of install, install again, refusals and uninstall passed. Not tried: the update from an older version.

**Next:** run CK23; then build the plug-in, install it with AutoCAD closed, and run the other rows; then the owner
decides on a release ([how](../../CONTRIBUTING.md#a-release)). Most rows need the new plug-in: v1.10.0 does not have these
changes.

## Earlier - 2026-12-26 (eleven issues from setting up a render; nothing was fixed)

A session of 2026-12-15 set up the camera, sun, lights, exposure and materials for a render on AutoCAD 2027
(plug-in 1.9.2, server 1.11.1). It was closed on the owner's word. What went wrong was read from the session
record, compared with the code on `main` at cd415a6, checked for duplicates, and filed. **No code was changed and
nothing was run in AutoCAD for this entry.**

| Issue | What | Kind |
|---|---|---|
| #321 | `autocad_set_sun` answers with the sun's angle from before the change (4 times out of 4) | bug |
| #322 | `autocad_apply_material` on blocks: the refusal leaves out `solids_only=false` | bug |
| #323 | No tool sets or reads a layer's material | feature |
| #324 | No tool shows what is inside a block definition | feature |
| #325 | No tool changes an existing light | feature |
| #326 | `autocad_list_lights` leaves out a distant light's aim, and shadows | bug |
| #327 | `autocad_undo_last` is refused after a LISP that only read | bug, or a wording fix |
| #328 | "Lost the COM connection" once while AutoCAD was running | bug, cause unknown |
| #329 | `autocad_preview` is the same picture with the sun at 10:00 and at 16:00 | bug, visual style not checked |
| #331 | No tool for render quality | feature |
| #332 | `autocad_sequence(quiet=true)` repeats the same help text in every step | feature |

The refused type name `3dsolid` was already #312, and the preview's picture shape already #315 (#330 was closed for
it). Of group AE in [NEEDS-CHECKING](../NEEDS-CHECKING.md), this session used the sun, light, camera and exposure tools
live, but the rows were not played one by one, so none is marked.
**Next (on the owner's word):** after #314 in the entry below, #321 (small, and a wrong answer), then #322 and #326.

## Earlier - 2026-12-26 (six issues from long drawing runs; nothing was fixed)

A session that played about 3,100 prepared steps on AutoCAD 2027 was closed on the owner's word. Its Heron
faults were read from the session records and Heron's own log, checked for duplicates, and filed. **No code
was changed and nothing was run in AutoCAD for this entry.**

| Issue | What | Kind |
|---|---|---|
| #314 | An unknown parameter is ignored without a word; a misspelt `dry_run` would run for real | bug |
| #315 | `autocad_preview` picks its picture size by width only; landscape sheets come out half blank | bug |
| #316 | A killed chat keeps its hold for 3 minutes; the refusal does not say how to free it | bug |
| #317 | `autocad_add_table`: alignment per column and cell margins (the AutoLISP way took up to 27 s) | feature |
| #318 | No tool to show a sheet tab without the Admin padlock | feature |
| #319 | `autocad_preview` of a 3D view takes about 9 s | slow, low priority |

Evidence was also added to #306, #309, #310 and #313. Faults of the 2026-12-02 run that D-157 already fixed were
not filed again; they are still not checked live (group BL in [NEEDS-CHECKING](../NEEDS-CHECKING.md)), and the
owner's PC still has plug-in 1.9.2 with server 1.11.1.
**Next (on the owner's word):** fix #314 first, since it can turn a trial run into a real change; then #315 and
#316. Install v1.10.0 or later before group BL.

## Earlier - 2026-12-18 (three defects from the fan-coil CAD blocks, D-160)

Found while drawing the fan-coil CAD blocks on 2026-12-06 (and the import on 2026-11-08), one change
on the owner's standing rule: **#299** a model-space window preview in a 3D view is now taken from a plan
view of the world and the view put back (a turned UCS or a twisted view is refused, naming the fix);
**#298** `autocad_section_plane` takes `large_cut_area` / `large_cut_scale` / `large_cut_pattern` to give big
cut faces a pattern instead of a black SOLID fill (default unchanged; plug-in change); **#297**
`autocad_import_from_drawing(kind='blocks')` no longer fails with "Incorrect SafeArray dimension" for one
block or blocks of one size (`object_array` passes raw IDispatch). Offline gates green; the add-in's C#
compiles in CI only. **Nothing was run in AutoCAD.**
**Next (on the owner's word):** merge the draft PR; the installed v1.10.0 gets these only with the next
release and its install. Then group **BO** in [NEEDS-CHECKING](../NEEDS-CHECKING.md). Follow-up on the
[ROADMAP](../ROADMAP.md): the same window-in-3D handling for `autocad_export(area='window')`.

## Earlier - 2026-12-13 (release v1.10.0 prepared: the AutoCAD 2020 build and the D-157 / D-158 fixes)

The owner asked on 2026-12-13 to release once 2020 was added. Same PR as the 2020 build (entry below), its own
commit: **plug-in 1.10.0, server 1.12.0** (both moved: `src/` and the plug-in changed since 1.9.2); the
CHANGELOG's Unreleased became `## 1.10.0`; README, docs/README and INSTALL name v1.10.0; TOOL-CATALOGUE
regenerated. **Tag `v1.10.0` and the GitHub release (marked Latest, as v1.9.2) follow the merge. Unsigned
(#164). Nothing in it was run in AutoCAD.**
**Next (on this PC, on the owner's word):** install v1.10.0 (plug-in and server together; stop the chats that
run the server first), then rows BL1-BL8 and BM1 on AutoCAD 2027; group BN needs a PC with AutoCAD 2020.

## Earlier - 2026-12-13 (an AutoCAD 2020 build, D-159)

The owner asked whether Heron works on AutoCAD 2020; it did not (the plug-in started at 2021), and he said
"Yes, add 2020". The add-in and bridge now also build `net47` against `AutoCAD.NET` 23.1.0, laid out in
`Contents/R23` for R23.1 only. The source needed no change; the bridge tests pass on `net472` (given the
`net47` bridge), `net48` and `net10.0-windows`. **Nothing was run in AutoCAD 2020: no machine** (group BN).
**Next (on the owner's word):** a PC with AutoCAD 2020 for group BN; 2019 and PDF import on 2020 are on the
[ROADMAP](../ROADMAP.md).

## Earlier - 2026-12-06 (a new layer said NOTHING CHANGED, D-158)

Seen live on plug-in 1.9.2 / server 1.11.1: `autocad_create_layer` made three layers but answered NOTHING
CHANGED. A layer is not a drawing object, so the plug-in counted 0 and the tool's empty `before_after`
read as "changed nothing". A new layer, and the layer state an isolate saves or deletes, are now rows in
`before_after`, and the plain line names them. One PR, server only. Offline gates green. **Nothing was
run in AutoCAD.**
**Next (on the owner's PC):** the bug was seen on the installed server (1.11.1), which gets the fix only
with the next release and its install; a chat that runs the server from this repo gets it after merge and a
server restart. Then play row **BM1** in [NEEDS-CHECKING](../NEEDS-CHECKING.md).

## Earlier - 2026-12-03 (fixes from the live run of 2026-12-02, D-157; PR #290 merged)

A local session played about 3,400 prepared steps on AutoCAD 2027 (plug-in 1.9.0, server 1.11.0) and
worked round eight tool problems in its step files. One cloud session fixed them in the tools, one commit
each, in PR #290 against `main`, merged on 2026-12-03 on the owner's word: batch `space`, separate hatch pieces and islands,
LAYOUTCREATEVIEWPORT through `autocad_drawing_setup` plus numbers for `autocad_set_variable`, full media
names (server and plug-in), a first batch that never starts (called off and sent once more, plus a nudge
in the plug-in), `autocad_preview layout=`, a table's real size, and the other-session refusal's words.
They are **not in v1.9.2** (prepared just before this merge): they sit under Unreleased in the CHANGELOG for the next release. Offline gates green (ruff, pytest, `dotnet test` of the bridge, the add-in builds). **Nothing was run in
AutoCAD.**
**Next (on the owner's PC):** pull `main`, build and install the plug-in from it (BL4, BL5 need it),
restart the server, then play group **BL** in [NEEDS-CHECKING](../NEEDS-CHECKING.md) by hand. The step files
in the drawings folder can then drop their workarounds; BL5 says whether the nudge alone cured the first
batch.

## Earlier - 2026-12-03 (release v1.9.2 prepared: the wipeout and flat views / section fixes)

The owner asked on 2026-12-03 for this release after PR #293 (entry below) was merged. One PR prepared
it: **plug-in 1.9.2, server 1.11.1** (both moved: `src/` and the plug-in changed); the CHANGELOG's
Unreleased became `## 1.9.2`; README, docs/README and INSTALL name v1.9.2; TOOL-CATALOGUE regenerated.
The owner's AutoCAD 2027 still has the PR #293 test plug-in, on his word. **Tag `v1.9.2` and the GitHub
release (marked Latest) follow a build-only check. Unsigned (#164).**
**Next (on this PC, on the owner's word):** install v1.9.2 (plug-in and server together; stop the chats
that run the server first), restart the server, then AH14 / AH22 / AH23 again from the installed release.

## Earlier - 2026-12-03 (#291 wipeout and #292 flat views fixed in code, D-156)

The owner hit both on AutoCAD 2027 with 1.9.0 and said "we need to fix that". **#291:** the typed
WIPEOUT never made a wipeout (audit log: failed 2026-11-24 and 2026-12-03, never passed); the plug-in now
makes it (`add_wipeout`, `Wipeout.SetFrom`), nothing typed, no fallback. **#292:** the plug-in log showed
`SectionSettings.SetVisibility` refusing in `NewSection`: AutoCAD has no on/off switch for a section's
cut outline and Heron switched it off. Fixed in the shared `NewSection`, so `autocad_section_plane` too;
every setting and the generate step now name themselves when refused. Built for all three AutoCAD
generations, offline tests green. **Live, 2026-12-03, AutoCAD 2027, on the owner's yes** (test build installed
with `tools/install_plugin.py`, runner `--row AH14 --row AH22 --row AH23`): all three PASS; the #291 outline
made its wipeout on E-CT-FIXING at the exact corners (G5 in part). G5 as a whole, G6 and AH16 (older
AutoCAD) NOT RUN. The owner's installed 1.9.0 bundle was copied aside before the test build replaced it.
**Next:** release it (bump the plug-in: `add_wipeout` is new); until then his chats' server still types
WIPEOUT.

## Earlier - 2026-12-01 (release v1.9.1 prepared: the same tools as 1.9.0)

The owner asked on 2026-12-01 for a new release, marked Latest, although v1.9.0 was already the
newest. One PR prepared it: **plug-in 1.9.1, server 1.11.0** (unchanged: nothing under `src/` changed
since 1.9.0, so the server keeps its version, as the 1.8.1 entry in the CHANGELOG explains); the
CHANGELOG has a `## 1.9.1` section in plain words; README, docs/README and INSTALL name v1.9.1. No
tool, test or plug-in code changed; the "from plug-in 1.9.0" markers (`READS_1_9_SINCE`, the manifest,
the catalogue) stay, since those reads did arrive in 1.9.0. **Tag `v1.9.1` and the GitHub release
(marked Latest) are the parent session's job**, after a build-only check. **Nothing in 1.9.x has been
run in AutoCAD; unsigned (#164).**
**Next (on this PC, on the owner's word):** install v1.9.1 (plug-in and server together), restart the
server, then the live rows in the order the 2026-11-23 entry below gives.
