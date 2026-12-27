# Session handover

Where the work stands today, what is left and in which order. For the owner, and for whoever (a person or an AI chat) goes on
with it. Where this page and the code, [NEEDS-CHECKING](NEEDS-CHECKING.md) or [DECISIONS](DECISIONS.md) disagree, those win.

## If you are the owner, starting work - say this

> **"Read docs/HANDOVER.md in Heron-AutoCAD and carry on."**

## Now - 2026-12-28

**In short:** an earlier plug-in from `main` was run in AutoCAD 2027 on 2026-12-27. 753 rows have passed so far, 9 fail. Nothing of it is in
a release. The newest fixes in the plug-in (D-206, a distant light's direction, #472, #477 and #478 of [D-211](DECISIONS.md), and the hatch's unused block) are in `main`
and installed on the owner's PC on 2026-12-28, but **not run in AutoCAD yet**. Eight of the nine failing rows wait for that; the ninth, CM12, is AutoCAD's own.
AutoCAD ended once during a check, inside its own publisher ([#487](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/487)): the cause is not known.

| | |
|---|---|
| **Newest release** | [v1.10.0](https://github.com/Ajmalpshaik/Heron-AutoCAD/releases/tag/v1.10.0) of 2026-12-13 (plug-in 1.10.0, server 1.12.0) |
| **Only in `main`** | Everything under "Unreleased" in the [CHANGELOG](../CHANGELOG.md): 204 tools, and the fixes of the open issues. Why each thing is as it is: D-160 to D-212 in [DECISIONS](DECISIONS.md) |
| **Checked in AutoCAD** | 2027 only, and only the rows marked PASS: [the count](NEEDS-CHECKING.md#the-count) |
| **Trial of a release** | On 2026-12-26 GitHub's clean Windows built the package and passed all 61 checks of install, install again, refusals and uninstall. No AutoCAD there, nothing published. The update from v1.8.0, v1.9.2 and v1.10.0 was tried there too on 2026-12-27, and worked ([#441](https://github.com/Ajmalpshaik/Heron-AutoCAD/pull/441)) |

## What is left, in this order

1. **At the PC:** open AutoCAD, let it start, and press Heron.
2. The newest plug-in is installed already. After a later change in `autocad/`: build and install it again, with AutoCAD closed ([SETUP](SETUP.md)).
3. **Run the rows** in [the order below](#the-live-rows-to-run-first).
4. **Close the issues** whose rows passed, and fix what failed.
5. **Make a release**, only when the owner says so ([how](../CONTRIBUTING.md#a-release)). Both version numbers go up. The release notes say
   plainly how many rows were never run, and that all of it was AutoCAD 2027. Group CH can only be checked after it.
6. **Then the rest:** the small list in [#421](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/421), and the [ROADMAP](ROADMAP.md).

## What waits for the owner

| What | More |
|---|---|
| **AutoCAD opened and Heron pressed**, then a look at the rows only an eye can judge | [The rows](#the-live-rows-to-run-first) |
| **Heron's Settings back as you like them.** For the checks Changes, Publish and Admin are on; Ask to Keep and the question before erasing are off | The Heron tab |
| **Should Heron refuse to save over another drawing**, unless you say "overwrite"? Today it replaces the file and says nothing. Recommended: yes | [#360](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/360) |
| **Should a saved command stop at a step that only looked** (a delete without `confirm=true`)? Today the next steps still run, and the answer names that step | [D-186](DECISIONS.md), point 1 |
| **The office's own layer list**, filled in on your PC. It never goes into this public repository | [#70](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/70) |
| **The yes for a release** | Step 5 above |

## The open issues

`gh issue list` gives today's list. This is why each one is still open. #437, #346, #457 and #459 were closed on 2026-12-27:

| Issue | What | Waits for |
|---|---|---|
| [#319](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/319), [#344](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/344) | A slow preview | A choice. Nearly all the time is AutoCAD's own plotter. Small previews now plot twice, not five times: seen working (D-200, row BR9). At the usual width Heron would need its own plotter files in the user's AutoCAD folder: the owner's yes. A detailed 3D view (#319) is as slow as before |
| [#328](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/328) | "Lost the COM connection" while AutoCAD runs | Rows CB6 and CB7, by hand. The rest of group CB passed |
| [#358](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/358), [#369](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/369) | Bring back and undo in the right drawing | Rows CD1 to CD4, CF1 to CF3 |
| [#360](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/360) | Saving over another drawing | The owner |
| [#472](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/472), [#477](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/477), [#478](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/478) | A zoom in a locked viewport, a picture hatch in an L-shaped room, the paths in a pack with pictures | Fixed in `main`. The new plug-in, then rows D17, AH12, AD10 and AD14 |
| [#486](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/486) | A PDF of the extents without what was drawn last | Fixed for the export and for sheets. Row CO40. Open: model space with `include_model` |
| [#487](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/487) | AutoCAD ended once inside its own publisher | NEEDS_REVIEW: the same steps again, nothing else open |
| [#421](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/421) | Smaller things left for later. Done: unused values of a saved command, a step that only looked, public names of the gate, read steps of a played job ([#426](https://github.com/Ajmalpshaik/Heron-AutoCAD/pull/426)), the split catalogue ([#425](https://github.com/Ajmalpshaik/Heron-AutoCAD/pull/425)), and 35 new rows in the live script ([#427](https://github.com/Ajmalpshaik/Heron-AutoCAD/pull/427)) | Time |
| [#263](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/263) | An empty undo step | Measured: AutoCAD adds one for every lock for writing, and there is no way round it (D-209). Known limit 26 |
| [#216](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/216) | Turned array grids, DWFx, coordinate systems in feet | Group AQ |
| [#75](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/75) | Heron AI's AutoCAD side | Heron AI's own list of tools ([14](14-heron-ai-adapter.md)) |
| [#70](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/70) | The office layer standard | The owner |

## The live rows to run first

Each row is in [NEEDS-CHECKING](NEEDS-CHECKING.md): search the page for its number. `tools/live_check.py` measures some of them by itself.
Which it does not: [groups to run by hand](../tools/README.md#groups-to-run-by-hand) and
[left by hand after the open issues run](../tools/README.md#left-by-hand-after-the-open-issues-run).

**With the new plug-in.** Changes, Publish and Admin on; Ask to Keep and "Ask before keeping erased objects" off. By the script:

1. What needs that plug-in, in one line:

   ```powershell
   .venv\Scripts\python.exe tools/live_check.py --row K1 --row K2 --row K3 --row K4 --row BW3 --row BG7 --row AD10 --row AD14 --row AH12 --row AQ1 --row AQ2 --row AQ3 --row AQ4 --row CO35 --row CO36 --row CO37 --row CO38 --row CO39 --row CO40 --write
   ```

   CO35 to CO40 are not in the recording yet: record them, and take them out of `NOT_RECORDED` in `tests/test_live_check_everyday.py`.

   **Not K4 with the plug-in of 1.10.0 or older:** AutoCAD then waits until somebody presses OK.
2. **D17 and D18** once more: a zoom in a locked viewport, and a view saved from the screen.
   Every other row with a full script has been run, except those that need a switch off (**CC3, I5, M6, U6, W2**). The rest that say NOT RUN need a hand,
   an eye, an older plug-in or a second PC: `tools/live_check.py --list` says which.
3. **CK18** once more with Ask to Keep on, without `--write`.

**By hand, one at a time:**

1. **CM11**: the banner goes along with AutoCAD's window. Then **CM1 to CM6, CM9 and CM10**: what the plug-in's windows say and do.
2. **BP4**: an ordinary job from Claude Desktop and from Claude Code. If one of them adds an option of its own, every call would
   now be refused.
3. **CK1**: stop the chat while the Keep box is open, then press Discard. Then the rest of **CK**.
4. **BS6, BS10** (several AutoCADs), then **CD1 to CD4** and **CF1 to CF3** (bring back and undo in the right drawing).
5. **BW8** (render minutes), **CB6 and CB7** (a long render, AutoCAD closed), **CC4** (Stop Heron in a job), **CG4 and CG9**.
6. **BX1 to BX12**: the Settings window, its place on another screen, and the default for the switches.

**With the old plug-in** (1.10.0 as released) and the new server: **CK23**, **BQ9, BT9, BW9, BU7, BO9, BS11** and the second half of **CH2**. This
needs a PC that still has the release, such as the office PC before its update.

## How to start

1. Read [AGENTS.md](../AGENTS.md), then this page.
2. See what is new since: `git log --oneline -20`, `gh pr list`, `gh issue list`.
3. Ask the owner whether AutoCAD may be used now. Only one session at a time may drive it.
4. Take the next open step above. Confirm before anything that changes GitHub or the installed Heron.

## Before you stop

1. Bring this page up to date: change it, do not add to it. It stays **one short page**.
2. A note worth keeping goes to the top of the month's page in [docs/history](history/handover-2026-12.md), with its date.
3. A real choice goes to [DECISIONS](DECISIONS.md), what a user notices to the [CHANGELOG](../CHANGELOG.md), an open idea to the
   [ROADMAP](ROADMAP.md).
4. Run the gates ([AGENTS.md](../AGENTS.md)), commit and push.

## Older notes

Every note written here before, word for word: [December 2026](history/handover-2026-12.md) ·
[November 2026](history/handover-2026-11.md) · [October 2026](history/handover-2026-10.md).
