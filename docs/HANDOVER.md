# Session handover

Where the work stands today, what is left and in which order. For the owner, and for whoever (a person or an AI chat) goes on
with it. Where this page and the code, [NEEDS-CHECKING](NEEDS-CHECKING.md) or [DECISIONS](DECISIONS.md) disagree, those win.

## If you are the owner, starting work - say this

> **"Read docs/HANDOVER.md in Heron-AutoCAD and carry on."**

## Now - 2026-12-28

**In short:** v1.11.0 is the release of everything made since v1.10.0. Its code was run in AutoCAD 2027 on 2026-12-28, as a build from `main` that still called itself 1.10.0.
768 rows have passed so far, 1 fails: CM12, which is AutoCAD's own. 291 were never run. Every row with a full script has been run, except five that need a switch off.
AutoCAD ended once during a check, inside its own publisher ([#487](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/487)): the cause is not known, and it has not come back.

| | |
|---|---|
| **Newest release** | [v1.11.0](https://github.com/Ajmalpshaik/Heron-AutoCAD/releases/tag/v1.11.0) of 2026-12-28 (plug-in 1.11.0, server 1.13.0), on the owner's word. A tag publishes a *pre-release*: the owner decides when it becomes *Latest* |
| **What is in it** | [The CHANGELOG](../CHANGELOG.md): 204 tools, and the fixes of the open issues. Why each thing is as it is: D-160 to D-212 in [DECISIONS](DECISIONS.md) |
| **Only in `main`** | Nothing yet |
| **Checked in AutoCAD** | 2027 only, and only the rows marked PASS: [the count](NEEDS-CHECKING.md#the-count) |
| **Trial of a release** | On 2026-12-26 GitHub's clean Windows built the package and passed all 61 checks of install, install again, refusals and uninstall. No AutoCAD there, nothing published. The update from v1.8.0, v1.9.2 and v1.10.0 was tried there too on 2026-12-27, and worked ([#441](https://github.com/Ajmalpshaik/Heron-AutoCAD/pull/441)) |

## What is left, in this order

1. **Update the owner's PC to v1.11.0** with the setup, AutoCAD and Claude closed ([INSTALL](INSTALL.md#8-update)). Then **group CH** (Run, the update check, going back): it can
   only be checked in an installed release.
2. After a change in `autocad/`: build and install the plug-in again, with AutoCAD closed ([SETUP](SETUP.md)).
3. **Look at the rows that need a hand or an eye**, in [the order below](#the-live-rows-to-run-first).
4. **Close the issues** whose rows passed, and fix what failed.
5. **The next release**, only when the owner says so ([how](../CONTRIBUTING.md#a-release)). Both version numbers go up. The release notes say
   plainly how many rows were never run, and in which AutoCAD the others were.
6. **Then the rest:** the small list in [#421](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/421), and the [ROADMAP](ROADMAP.md).

## What waits for the owner

| What | More |
|---|---|
| **AutoCAD opened and Heron pressed**, then a look at the rows only an eye can judge | [The rows](#the-live-rows-to-run-first) |
| **Heron's Settings back as you like them.** For the checks Changes, Publish and Admin are on; Ask to Keep and the question before erasing are off | The Heron tab |
| **Should Heron refuse to save over another drawing**, unless you say "overwrite"? Today it replaces the file and says nothing. Recommended: yes | [#360](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/360) |
| **Should a saved command stop at a step that only looked** (a delete without `confirm=true`)? Today the next steps still run, and the answer names that step | [D-186](DECISIONS.md), point 1 |
| **The office's own layer list**, filled in on your PC. It never goes into this public repository | [#70](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/70) |
| **v1.11.0 as the full release** (*Latest*), or a pre-release for now | A PC with AutoCAD on it should run its setup first |

## The open issues

`gh issue list` gives today's list. This is why each one is still open. #437, #346, #457 and #459 were closed on 2026-12-27, #472, #477 and #478 on 2026-12-28:

| Issue | What | Waits for |
|---|---|---|
| [#319](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/319), [#344](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/344) | A slow preview | A choice. Nearly all the time is AutoCAD's own plotter. Small previews now plot twice, not five times: seen working (D-200, row BR9). At the usual width Heron would need its own plotter files in the user's AutoCAD folder: the owner's yes. A detailed 3D view (#319) is as slow as before |
| [#328](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/328) | "Lost the COM connection" while AutoCAD runs | Rows CB6 and CB7, by hand. The rest of group CB passed |
| [#358](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/358), [#369](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/369) | Bring back and undo in the right drawing | Rows CD1 to CD4, CF1 to CF3 |
| [#360](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/360) | Saving over another drawing | The owner |
| [#486](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/486) | A PDF of the extents without what was drawn last | Fixed for the export and for sheets (row CO40). Not solved: model space with `include_model`. The answer says so |
| [#487](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/487) | AutoCAD ended once inside its own publisher | NEEDS_REVIEW. About 40 more PDFs on 2026-12-28 did not bring it back, and AutoCAD's memory and handles stayed level |
| [#421](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/421) | Smaller things left for later. Done: unused values of a saved command, a step that only looked, public names of the gate, read steps of a played job ([#426](https://github.com/Ajmalpshaik/Heron-AutoCAD/pull/426)), the split catalogue ([#425](https://github.com/Ajmalpshaik/Heron-AutoCAD/pull/425)), and 35 new rows in the live script ([#427](https://github.com/Ajmalpshaik/Heron-AutoCAD/pull/427)) | Time |
| [#263](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/263) | An empty undo step | Measured: AutoCAD adds one for every lock for writing, and there is no way round it (D-209). Known limit 26 |
| [#216](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/216) | Turned array grids, DWFx, coordinate systems in feet | Group AQ |
| [#75](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/75) | Heron AI's AutoCAD side | Heron AI's own list of tools ([14](14-heron-ai-adapter.md)) |
| [#70](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/70) | The office layer standard | The owner |

## The live rows to run first

Each row is in [NEEDS-CHECKING](NEEDS-CHECKING.md): search the page for its number. `tools/live_check.py` measures some of them by itself.
Which it does not: [groups to run by hand](../tools/README.md#groups-to-run-by-hand) and
[left by hand after the open issues run](../tools/README.md#left-by-hand-after-the-open-issues-run).

**By the script:** nothing is left. Every row with a full script has been run with the newest plug-in's fixes in, except those that need a switch off
(**CC3, I5, M6, U6, W2**), and **CK18**, which wants Ask to Keep on and no `--write`. The rest that say NOT RUN need a hand, an eye, an older plug-in or a
second PC: `tools/live_check.py --list` says which.

**By hand, one at a time:**

1. **CM11**: the banner goes along with AutoCAD's window. Then **CM1 to CM6, CM9 and CM10**: what the plug-in's windows say and do.
2. **BP4**: an ordinary job from Claude Desktop and from Claude Code. If one of them adds an option of its own, every call would
   now be refused.
3. **CK1**: stop the chat while the Keep box is open, then press Discard. Then the rest of **CK**.
4. **BS6, BS10** (several AutoCADs), then **CD1 to CD4** and **CF1 to CF3** (bring back and undo in the right drawing).
5. **BW8** (render minutes), **CB6 and CB7** (a long render, AutoCAD closed), **CC4** (Stop Heron in a job), **CG4 and CG9**.
6. **BX1 to BX12**: the Settings window, its place on another screen, and the default for the switches.

**With the old plug-in** (1.10.0 as released) and the server of 1.11.0: **CK23**, **BQ9, BT9, BW9, BU7, BO9, BS11** and the second half of **CH2**. This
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
