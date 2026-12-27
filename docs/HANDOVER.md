# Session handover

Where the work stands today, what is left and in which order. For the owner, and for whoever (a person or an AI chat) goes on
with it. Where this page and the code, [NEEDS-CHECKING](NEEDS-CHECKING.md) or [DECISIONS](DECISIONS.md) disagree, those win.

## If you are the owner, starting work - say this

> **"Read docs/HANDOVER.md in Heron-AutoCAD and carry on."**

## Now - 2026-12-27

**In short:** the plug-in from `main` was installed on 2026-12-27 and run in AutoCAD 2027. 417 rows have passed so far, 23 fail. AutoCAD ended
by itself once: Heron's own fault, fixed and seen fixed ([#439](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/439)). Nothing of it is in
a release. The next step needs the owner at the PC.

| | |
|---|---|
| **Newest release** | [v1.10.0](https://github.com/Ajmalpshaik/Heron-AutoCAD/releases/tag/v1.10.0) of 2026-12-13 (plug-in 1.10.0, server 1.12.0) |
| **Only in `main`** | Everything under "Unreleased" in the [CHANGELOG](../CHANGELOG.md): 204 tools, and the fixes of the open issues. Why each thing is as it is: D-160 to D-204 in [DECISIONS](DECISIONS.md) |
| **Checked in AutoCAD** | 2027 only, and only the rows marked PASS: [the count](NEEDS-CHECKING.md#the-count) |
| **Trial of a release** | On 2026-12-26 GitHub's clean Windows built the package and passed all 61 checks of install, install again, refusals and uninstall. No AutoCAD there, nothing published. Not tried: the update from an older version |

## What is left, in this order

1. **At the PC:** save your own work and close AutoCAD.
2. **Build the plug-in from `main` and install it again** ([SETUP](SETUP.md)). The one that is in has
   D-191, but not the fixes for the rows that still fail.
3. **Run the rows** in [the order below](#the-live-rows-to-run-first).
4. **Close the issues** whose rows passed. Fix what failed, and look at the 8 in
   [#437](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/437).
5. **Make a release**, only when the owner says so ([how](../CONTRIBUTING.md#a-release)). Group CH can only be checked after it.
6. **Then the rest:** the small list in [#421](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/421), and the [ROADMAP](ROADMAP.md).

## What waits for the owner

| What | More |
|---|---|
| **The box in AutoCAD, then AutoCAD closed for the new plug-in**, then a look at the rows only an eye can judge | [The rows](#the-live-rows-to-run-first) |
| **Heron's Settings back as you like them.** For the checks Changes, Publish and Admin are on; Ask to Keep and the question before erasing are off | The Heron tab |
| **Should Heron refuse to save over another drawing**, unless you say "overwrite"? Today it replaces the file and says nothing. Recommended: yes | [#360](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/360) |
| **Should a saved command stop at a step that only looked** (a delete without `confirm=true`)? Today the next steps still run, and the answer names that step | [D-186](DECISIONS.md), point 1 |
| **The office's own layer list**, filled in on your PC. It never goes into this public repository | [#70](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/70) |
| **The yes for a release** | Step 5 above |

## The open issues

`gh issue list` gives today's list. This is why each one was open after the night of 2026-12-26 (#303, #310, #321 and #338 passed and are closed):

| Issue | What | Waits for |
|---|---|---|
| [#319](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/319), [#344](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/344) | A slow preview | A choice. Nearly all the time is AutoCAD's own plotter. Small previews now plot twice, not five times (D-200). At the usual width Heron would need its own plotter files in the user's AutoCAD folder: the owner's yes. A detailed 3D view (#319) is as slow as before |
| [#328](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/328) | "Lost the COM connection" while AutoCAD runs | Group CB |
| [#346](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/346) | Several AutoCADs at once | Rows BS2 to BS4 |
| [#358](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/358), [#369](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/369) | Bring back and undo in the right drawing | Rows CD1 to CD4, CF1 to CF3 |
| [#360](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/360) | Saving over another drawing | The owner |
| [#421](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/421) | Smaller things left for later. Done: unused values of a saved command, a step that only looked, public names of the gate, read steps of a played job ([#426](https://github.com/Ajmalpshaik/Heron-AutoCAD/pull/426)), the split catalogue ([#425](https://github.com/Ajmalpshaik/Heron-AutoCAD/pull/425)), and 35 new rows in the live script ([#427](https://github.com/Ajmalpshaik/Heron-AutoCAD/pull/427)) | Time |
| [#263](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/263) | An empty undo step | T7 passed with Ask to Keep off. The same with it on |
| [#437](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/437) | Old rows that failed on 2026-12-26 without a clear cause | Their cause, with AutoCAD open |
| [#216](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/216) | Turned array grids, DWFx, coordinate systems in feet | Group AQ |
| [#75](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/75) | Heron AI's AutoCAD side | Heron AI's own list of tools ([14](14-heron-ai-adapter.md)) |
| [#70](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/70) | The office layer standard | The owner |

## The live rows to run first

Each row is in [NEEDS-CHECKING](NEEDS-CHECKING.md): search the page for its number. `tools/live_check.py` measures some of them by itself.
Which it does not: [groups to run by hand](../tools/README.md#groups-to-run-by-hand) and
[left by hand after the open issues run](../tools/README.md#left-by-hand-after-the-open-issues-run).

**With the new plug-in.** Changes, Publish and Admin on; Ask to Keep and "Ask before keeping erased objects" off. By the script:

1. What failed and is fixed since, one line:

   ```powershell
   .venv\Scripts\python.exe tools/live_check.py --row CL3 --row BT6 --row BW3 --row AE5 --row AE7 --row D18 --row D21 --row D32 --row D8 --row D9 --row D10 --row AB1 --row AB9 --row AB10 --row AB11 --write
   ```

2. The groups that were not run yet: AE, AP, AM, AH, AN, AL, AQ, AD, AS, AF, AI, AR, AT, AV, AZ, BC, AW, BA, BF, BD, BH, M, O, P, T, U, V, W,
   Z, AG, AJ. A few at a time: `--group AE,AP,AM --write`.
3. **CK18** once more with Ask to Keep on, without `--write`.

**By hand, one at a time:**

1. **CM11 and CM12**: the banner goes along with AutoCAD's window; one Ctrl+Z after a look takes back your own last line. Then **CM1 to CM10**:
   what the plug-in's windows say and do.
2. **BP4**: an ordinary job from Claude Desktop and from Claude Code. If one of them adds an option of its own, every call would
   now be refused.
3. **CK1, CK7, CK24 and CK25**: stop the chat while the Keep box is open, then press Discard; ask "undo that" twice after a line of your own;
   undo in a drawing you opened by hand, and after a click on a sheet tab.
4. **BS2 to BS4** (several AutoCADs), then **CD1 to CD4** and **CF1 to CF3** (bring back and undo in the right drawing). Run
   **A8, A8b and A8c** again too: they passed in October, but the code behind Discard has changed since.
5. **BU1** (a PDF replaced), **BW8** (render minutes), **BT7**, **CA7 to CA9** (delete by rule), **BY1** (label arrows), then groups **CB and CC**.
6. **CG5 to CG8**, **CG10, CG11** (a job stays in its drawing, a step that only looked), then the rest of **CK**.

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
