# Session handover

Where the work stands today, what is left and in which order. For the owner, and for whoever (a person or an AI chat) goes on
with it. Where this page and the code, [NEEDS-CHECKING](NEEDS-CHECKING.md) or [DECISIONS](DECISIONS.md) disagree, those win.

## If you are the owner, starting work - say this

> **"Read docs/HANDOVER.md in Heron-AutoCAD and carry on."**

## Now - 2026-12-26

**In short:** most open issues are fixed in the code. Nothing of it is in a release yet, and nothing of it was run in AutoCAD.
The next step needs AutoCAD open.

| | |
|---|---|
| **Newest release** | [v1.10.0](https://github.com/Ajmalpshaik/Heron-AutoCAD/releases/tag/v1.10.0) of 2026-12-13 (plug-in 1.10.0, server 1.12.0) |
| **Only in `main`** | Everything under "Unreleased" in the [CHANGELOG](../CHANGELOG.md): 204 tools, and the fixes of the open issues. Why each thing is as it is: D-160 to D-187 in [DECISIONS](DECISIONS.md) |
| **Checked in AutoCAD** | 2027 only, and only the rows marked PASS: [the count](NEEDS-CHECKING.md#the-count) |
| **Trial of a release** | On 2026-12-26 GitHub's clean Windows built the package and passed all 61 checks of install, install again, refusals and uninstall. No AutoCAD there, nothing published. Not tried: the update from an older version |

## What is left, in this order

1. **Run round 1, with the plug-in that is installed now** (1.10.0 or older) and the new server: [its rows](#round-1-with-the-old-plug-in).
   Once the new plug-in is in, they cannot be done without going back.
2. **Build the plug-in from `main` and install it**, with AutoCAD closed ([SETUP](SETUP.md)). Most of the other rows need it.
3. **Run round 2**, the other live rows, in [the order below](#round-2-with-the-new-plug-in).
4. **Close the issues** whose rows passed. Fix what failed.
5. **Make a release**, only when the owner says so ([how](../CONTRIBUTING.md#a-release)). Group CH can only be checked after it.
6. **Then the rest:** the small list in [#421](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/421), and the [ROADMAP](ROADMAP.md).

## What waits for the owner

| What | More |
|---|---|
| **AutoCAD open for the live rows**, and a yes before the new plug-in is installed | [The rows](#the-live-rows-to-run-first) |
| **Should Heron refuse to save over another drawing**, unless you say "overwrite"? Today it replaces the file and says nothing. Recommended: yes | [#360](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/360) |
| **Should a saved command stop at a step that only looked** (a delete without `confirm=true`)? Today the next steps still run, and the answer names that step | [D-186](DECISIONS.md), point 1 |
| **The office's own layer list**, filled in on your PC. It never goes into this public repository | [#70](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/70) |
| **The yes for a release** | Step 5 above |

## The open issues

`gh issue list` gives today's list. This is why each one was open on 2026-12-26:

| Issue | What | Waits for |
|---|---|---|
| [#303](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/303) | Leaders: points and attached text | Rows BV3, BV4 |
| [#310](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/310), [#338](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/338) | Change counts that are too high | Rows BQ3 to BQ5 |
| [#319](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/319), [#344](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/344) | A slow preview | Row BR8: it tells where the time goes |
| [#321](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/321) | The sun's angle in the answer | Row BW1 |
| [#328](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/328) | "Lost the COM connection" while AutoCAD runs | Group CB |
| [#346](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/346) | Several AutoCADs at once | Rows BS2 to BS4 |
| [#358](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/358), [#369](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/369) | Bring back and undo in the right drawing | Rows CD1 to CD4, CF1 to CF3 |
| [#360](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/360) | Saving over another drawing | The owner |
| [#421](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/421) | Smaller things left for later. Done: unused values of a saved command, a step that only looked, public names of the gate, read steps of a played job ([#426](https://github.com/Ajmalpshaik/Heron-AutoCAD/pull/426)), the split catalogue ([#425](https://github.com/Ajmalpshaik/Heron-AutoCAD/pull/425)), and 35 new rows in the live script ([#427](https://github.com/Ajmalpshaik/Heron-AutoCAD/pull/427)) | Time |
| [#263](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/263) | An empty undo step | Row T7 |
| [#216](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/216) | Turned array grids, DWFx, coordinate systems in feet | Group AQ |
| [#75](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/75) | Heron AI's AutoCAD side | Heron AI's own list of tools ([14](14-heron-ai-adapter.md)) |
| [#70](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/70) | The office layer standard | The owner |

## The live rows to run first

Each row is in [NEEDS-CHECKING](NEEDS-CHECKING.md): search the page for its number. `tools/live_check.py` measures some of them by itself.
Which it does not: [groups to run by hand](../tools/README.md#groups-to-run-by-hand) and
[left by hand after the open issues run](../tools/README.md#left-by-hand-after-the-open-issues-run). None of it was run in AutoCAD yet.

### Round 1, with the old plug-in

1. By the script: **CK23** and **CK18**, with Changes on and Ask to Keep off. Then turn Ask to Keep on and run the same line again
   without `--write`.

   ```powershell
   .venv\Scripts\python.exe tools/live_check.py --row CK23 --row CK18 --write
   ```

2. By hand: **BQ9, BT9, BW9, BU7, BO9, BS11** and the second half of **CH2**. BU7 needs plug-in 1.10.0 itself; CH2 needs the server built as an `.exe`.

Then install the new plug-in.

### Round 2, with the new plug-in

1. The script first, for the rows it can measure. Changes, Publish and Admin on; Ask to Keep and "Ask before keeping erased objects" off:

   ```powershell
   .venv\Scripts\python.exe tools/live_check.py --group BQ,BR,BT,BV,BW,CI,CJ,CK,CL --write
   .venv\Scripts\python.exe tools/live_check.py --row T7 --write
   ```

   Then the rows below that it left to you.
2. **BP4**: an ordinary job from Claude Desktop and from Claude Code. If one of them adds an option of its own, every call would
   now be refused.
3. **CK1 and CK7**: stop the chat while the Keep box is open, then press Discard; ask "undo that" twice after a line of your own.
   Then **CK24, CK25 and CK18**: undo in a drawing you opened by hand, after a click on a sheet tab, and the ordinary undo, which
   must still work.
4. **BS2 to BS4** (several AutoCADs), then **CD1 to CD4** and **CF1 to CF3** (bring back and undo in the right drawing). Run
   **A8, A8b and A8c** again too: they passed in October, but the code behind Discard has changed since.
5. **CJ3 and CJ14**: they decide whether a layer with dimensions or attributes can be deleted at all. If AutoCAD does not tell what an
   object inside a block belongs to, Heron refuses every time (nothing is lost, and the answer gives two other ways).
6. **BU1** (a PDF replaced), **BW1 and BW8** (sun, render minutes), **BQ3 to BQ5** (change counts), **BR8** (preview speed).
7. **BV3 and BV4** (leaders), **BT5 and BT7** (viewports), **CA7 to CA9** (delete by rule), **BY1** (label arrows), then groups
   **CB and CC**.
8. **CG5 to CG8** and **CG10, CG11** (a job stays in its drawing, a step that only looked), **CL3, CL6 and CL7** (find text: undo,
   speed, class names), **CI1, CI5 and CI7** (flatten, break, formats), then the rest of **CK**.
9. **CM1 to CM10** by hand: what the plug-in's windows say and do (a cancelled close, stopped, Undo in an open command).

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
