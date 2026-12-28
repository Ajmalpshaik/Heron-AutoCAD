# tools: the scripts you run by hand

For those who build, check or release Heron from its source. **To install Heron on a PC you need none of these:** use the setup,
as [INSTALL](../docs/INSTALL.md) says.

| I want to | Go to |
|---|---|
| build the plug-in and put it in my AutoCAD | [Build and install the plug-in](#build-and-install-the-plug-in) |
| check my change before I push it | [Check without AutoCAD](#check-without-autocad) |
| check Heron in a real AutoCAD | [Check in AutoCAD](#check-in-autocad), then [The live checks](#the-live-checks) |
| know which checks are left to a person | [Groups to run by hand](#groups-to-run-by-hand) |
| build the zip and the setup | [Make a release](#make-a-release) |

Run every command from the repository folder. It must first be set up once: [SETUP](../docs/SETUP.md).

---

## Build and install the plug-in

| Script | AutoCAD | What it does |
|---|---|---|
| `build_plugin.py` | Not needed. Needs the .NET SDK | Builds the plug-in four times, one for each .NET (AutoCAD 2020, 2021 to 2024, 2025 and 2026, 2027), into `dist/HeronAutoCAD.bundle` |
| `install_plugin.py` | **Must be closed** | Copies that bundle into `%APPDATA%\Autodesk\ApplicationPlugins`. `--uninstall` removes it |

```bash
.venv\Scripts\python.exe tools/build_plugin.py
```

```bash
.venv\Scripts\python.exe tools/install_plugin.py
```

## Check without AutoCAD

GitHub runs the first two for every pull request.

| Script | What it does |
|---|---|
| `check_structure.py` | The rules of the repository: the AutoCAD API only in the add-in, a level for every tool, links between documents that work, and a line for the two versions in `core/releases.py`, both raised together |
| `check_secrets.py` | Looks for keys and passwords in every tracked file, and for files named like one (`.env`, `*.pem`). Exit code 2 means it could not look. That is never a pass |
| `make_tool_catalogue.py` | Writes `docs/TOOL-CATALOGUE.md` and the group pages in `docs/tools/` from the tools themselves. Run it after you add a tool, or change a tool's docstring or a row of NEEDS-CHECKING. `--check` only says whether the pages are stale; `tests/test_tool_catalogue.py` fails when they are |
| `export_capabilities.py` | Writes `dist/capabilities.json`, a list of the tools for a program to read: the padlock, the `Use when` lines, the inputs, what each needs of the plug-in, and its proof (PASS, PARTLY, NOT RUN, FAIL or NO ROW). The same code always gives the same file. Every release zip has it ([14](../docs/14-heron-ai-adapter.md), D-122) |

```bash
.venv\Scripts\python.exe tools/check_structure.py
```

## Check in AutoCAD

| Script | Before you start it | What it does |
|---|---|---|
| `smoke_test.py` | A drawing open, Heron pressed, Changes and Admin on | A quick run through the main tools in a new drawing of its own. That drawing stays open: close it without saving |
| `live_check.py` | Heron pressed, Changes on, Ask to Keep off | Measures 728 rows of [NEEDS-CHECKING](../docs/NEEDS-CHECKING.md) in drawings of its own. For 278 more rows it says why a person must do them. See [The live checks](#the-live-checks) |
| `protocol_check.py` | AutoCAD open | Starts the server the way Claude does, and talks to it the same way |
| `memory_check.py` | A drawing open, Heron pressed | Reads how much memory AutoCAD uses over 100 rounds of Heron reads (`--rounds` for more). PASS when the last reading is within 10 % of the first (row I7) |

With two AutoCADs connected, give the one to work in: `--autocad <process number>`. Without it `smoke_test.py`, `memory_check.py` and
`protocol_check.py` list them and stop.

They expect the server in `.venv`. To run `smoke_test.py` without the plug-in, set `HERON_AUTOCAD_BRIDGE=off` for that run.

<details>
<summary><b>The files that <code>live_check.py</code> uses (you never start these yourself)</b></summary>

One file for each area of rows: `live_check_blocks.py`, `live_check_bugfixes.py`, `live_check_cleanup.py`, `live_check_compare.py`, `live_check_december.py`, `live_check_drawing.py`,
`live_check_drawings.py`, `live_check_drawtools.py`, `live_check_early.py`, `live_check_edits.py`, `live_check_erasing.py`, `live_check_everyday.py`, `live_check_heron.py`, `live_check_judged.py`, `live_check_keepbox.py`, `live_check_layers.py`,
`live_check_lengthen.py`, `live_check_mep3d.py`, `live_check_newer_tools.py`, `live_check_older_ad.py`, `live_check_older_am.py`, `live_check_older_pc.py`, `live_check_older_vb.py`, `live_check_open_issues.py`, `live_check_plugin_reads.py`,
`live_check_reads.py`, `live_check_render.py`, `live_check_ribbon2.py`, `live_check_sessions.py`, `live_check_setup.py`, `live_check_sheets.py`,
`live_check_solids.py`, `live_check_standards.py`, `live_check_styles.py`, `live_check_textsafety.py`.

`live_common.py` holds what they share, and `live_results.py` writes the results.
`live_second_chat.py` is the second chat of the rows about two chats: the runner starts it and ends it.

</details>

## The live checks

`live_check.py` does the rows of [NEEDS-CHECKING](../docs/NEEDS-CHECKING.md) that can be measured, and can write each result
there with its evidence.

| Add | What it does |
|---|---|
| `--list` | Shows every row and what it needs. Works without AutoCAD |
| `--group AA` or `--group M,O,T` | Runs one group, or several |
| `--row E4 --row AA6` | Runs only these rows |
| `--write` | Writes the results into NEEDS-CHECKING. Leave it out for a trial |
| `--keep` | Leaves its drawings open, so that you can look |
| `--autocad 4242` | With two AutoCADs connected: the process number of the one to work in. **Bridge Status** shows it |

All of it, with the results written down:

```bash
.venv\Scripts\python.exe tools/live_check.py --group all --write
```

**Before you start**

- **No other chat may use this AutoCAD.** Wait 3 minutes after the last one, or press **Free this AutoCAD**.
- **Do not click in AutoCAD during a run.** The rows of the open issues (BO to CL) stop when another drawing comes to the front.

**What it does and does not do**

- **Your drawings are safe open.** It works in new drawings that it makes. When a row needs a file, it saves that in its own folder
  in `%TEMP%`. At the end it closes its drawings without saving. Check lists, saved commands and notes that a row makes are named
  `lc-...`, and that row deletes them. No row starts a render.
- **It never switches a padlock** (D-59, D-118). It reads them first. With Changes off or Ask to Keep on, it says what to change, and
  stops. Only CK13, CK18 and CK23 also run with Ask to Keep on: you press **Keep** at each question, and nothing is written.
- **A row that needs another padlock is left out, and it says so.** `--list` shows `[needs Admin on]` or the like. Set it, and run those
  rows again.
- **A row that needs the newer plug-in is "not run" with an older one** (1.10.0 or before), never a FAIL. The script tells them apart by what
  the plug-in answers, not by the number. A plug-in built from `main` calls itself 1.11.0, like the released one.
- **Never PASS by default.** A row that was refused is NOT RUN, with the reason. That never overwrites a PASS, FAIL or NO MACHINE
  that is already in the register.
- It prints the seconds of each row and of the whole run.

### The open issues, in two rounds

Most of these rows passed in AutoCAD 2027 in December 2026. What is still open is in [the list below](#left-by-hand-after-the-open-issues-run).

**Round 1, with a plug-in of 1.8.0 to 1.10.0 and the new server.** Only CK23 is left, and it cannot be done once 1.11.0 is installed.
Changes on, Ask to Keep off:

```bash
.venv\Scripts\python.exe tools/live_check.py --row CK23 --write
```

Then turn Ask to Keep on, run the same line without `--write`, and write down yourself what you saw.

**Round 2, with plug-in 1.11.0 or newer.** Changes, Publish and Admin on. Ask to Keep and "Ask before keeping erased objects" off:

```bash
.venv\Scripts\python.exe tools/live_check.py --group BQ,BR,BT,BV,BW,CI,CJ,CK,CL --write
```

```bash
.venv\Scripts\python.exe tools/live_check.py --row T7 --write
```

### The newer groups

BO, BP, BS, BX, BY and CA to CG. Most of them passed in AutoCAD 2027 in December 2026. With two AutoCADs connected, add `--autocad`
and the process number of the one to work in. Changes, Publish and Admin on; Ask to Keep and
"Ask before keeping erased objects" off. CC3 is the one that needs Admin **off**: run it by itself. It was not run yet.

```bash
.venv\Scripts\python.exe tools/live_check.py --group BO,BP,BS,BX,BY,CA,CB,CC,CD,CE,CF,CG --write
```

**The rows for two AutoCADs** (BS1, BS2, BS3 and BS5 passed; CD8 was not run yet): open a second AutoCAD, press **Heron** in it, turn Changes on
there. The script works in the one you name and in the other, each time in a new drawing that it closes again. It never starts or closes an AutoCAD:

```bash
.venv\Scripts\python.exe tools/live_check.py --row BS1 --row BS2 --row BS3 --row BS5 --row CD8 --autocad 4242 --write
```

### Groups to run by hand

`live_check.py` does not cover every group of [NEEDS-CHECKING](../docs/NEEDS-CHECKING.md) (counted 2026-12-28):

| Groups | What `live_check.py` does |
|---|---|
| L, **CH** | Nothing: it has no rows for them. Run them by hand and write the result in the row. CH needs a real release, not the source |
| A, J, S | It measures A31, J5 to J8, S4 to S7 and S10. It does not list the other rows: they are done by hand |
| **BQ, BR, BT, BV, BW, CI, CJ, CK, CL** (made for 1.11.0) | It measures 85 rows of them. For the other 28 it says why a person must do them |
| **BO, BP, BS, BY, CA, CB, CC, CD, CE, CF, CG** | It measures 75 rows of them. For the other 22 it says why a person must do them |
| N, Q, R, X, AK, AX, AY, BX | It measures N11, Q4 and AX7. For the rest it only writes why a row was not run (it needs an eye, a click, a restart, two AutoCADs). Run them by hand |
| **G, H, I, K, BM, BU, CM** | It measures 47 rows of them. For the other 24 it says why a person must do them |
| **AS, AU, BB, BE, BI, BJ, BK** (the plug-in's answer against COM's) | It measures 45 rows of them, both ways in one process and in small drawings it makes itself, not on a real project. For the rest it says why a person must do them |
| The other groups | It measures what it can; `--list` names the rows it leaves to you |
| B, C, BN | They need a PC with AutoCAD 2021 to 2024, 2025 or 2026, or 2020 |

### Left by hand after the open issues run

The rows of groups BO to CM that were not run yet (2026-12-28), in the order to do them. Write what you saw in the row.

1. **Before plug-in 1.11.0 is installed:** BQ9, BT9, BW9, BU7, BO9, BS11, CK23 and CH2's second half. They need the older one.
2. **BP4:** one ordinary job from Claude Desktop, and one from Claude Code.
3. **"Undo that" in a chat:** CK17 and CK20. You draw, zoom and click between the steps.
4. **The Keep box** (Ask to Keep on): CK1, CK2, CK3, CK5, CK6 and CK22, then CF2 and BO13.
5. **The erase question** (its switch on): BQ1 and BQ2, CD1 to CD5, CF1, CF3 and CG9.
6. **You stop a call, or the job is long:** CK4, CK9, CK12, CK14 and CK15; CJ15 (1,500 dimensions).
7. **You press Render:** BW8. The script never renders.
8. **PDF files:** BU5 and BU6.
9. **A plotter or a printer of your own:** BR10 and BT12.
10. **You press a button while a job runs:** CC4, CD6, CD7 and CM10. CG4 is run from the palette.
11. **AutoCAD busy or closed:** CB6 (you start a render), then CB7; BT13.
12. **Settings window and the palette:** BX1 to BX12, then CM1 to CM6, CM9 and CM11.
13. **Two or three AutoCADs open:** BS6, BS10, BT14 and CD8.
14. **Another way to start:** CK11 (AutoCAD as Administrator), BV8 and CL4 (the server without the plug-in), CC3 (Admin off).
15. **Only with AutoCAD MEP or Architecture:** CL7.
16. **With the real release:** CH1 to CH9.

`--list` gives the reason of each row that the script leaves to you.

## Make a release

**Only on the owner's word.** The steps, with the version numbers and the tag, are in [CONTRIBUTING](../CONTRIBUTING.md#a-release). A `v` tag
makes GitHub build and publish the zip and the setup by itself, after all of its checks passed (`release.yml`). Build them on your own
PC only to try them.

| Script | Needs | What it does |
|---|---|---|
| `make_release.py` | The .NET SDK and PyInstaller | Builds `dist/HeronAutoCAD-<version>-win64.zip` and `dist/checksums.txt` (its SHA-256). [What is in the zip](#what-is-in-the-zip) |
| `make_installer.py` | Windows, Inno Setup 6, and `make_release.py` run before it | Builds `dist/HeronAutoCAD-<version>-setup.exe`, the one file a modeller double-clicks, and adds it to `dist/checksums.txt`. It installs for one Windows user without an administrator password, refuses while AutoCAD runs, connects Claude (`Install.ps1 -Connect`), and is removed in Windows Settings > Apps ([D-99](../docs/DECISIONS.md)). GitHub uses Inno Setup 6.7.3 |
| `signing.py` | A certificate, if there is one | Signs the DLLs, `autocad-mcp.exe`, `Install.ps1` and the setup when `HERON_SIGN_PFX` and `HERON_SIGN_PASSWORD` name a certificate. Otherwise it prints one "Not signed" line. Releases are not signed, by the owner's decision ([SETUP](../docs/SETUP.md#code-signing), #164) |

Use a Python environment of its own, not the `.venv` that a running server uses
([why](../docs/05-known-limits.md#1-reinstalling-while-the-server-runs)). Keep it on a short path, because a long one breaks `venv`:

```bash
python -m venv C:\hbuild\v
```

```bash
C:\hbuild\v\Scripts\python.exe -m pip install . pyinstaller
```

```bash
C:\hbuild\v\Scripts\python.exe tools/make_release.py
```

Then the setup. When Inno Setup is not in its usual place, `HERON_ISCC` names its `ISCC.exe`:

```bash
C:\hbuild\v\Scripts\python.exe tools/make_installer.py
```

### What is in the zip

- The plug-in, and the server as one `autocad-mcp.exe`. The PC needs no Python, no .NET SDK and no administrator password.
- From `release_files/`: `Install.bat`, `Uninstall.bat` and `Rollback.bat` (both ask first), and `CheckForUpdate.bat` (it never installs).
- `capabilities.json`.

`make_release.py` stops when something is not right: the two versions have no line in `src/autocad_mcp/core/releases.py`, only one of
them was raised ([D-175](../docs/DECISIONS.md), [D-181](../docs/DECISIONS.md)), or a file that the new exe reads is not in it
(`src/autocad_mcp/core/shipped.py`; it starts the exe once to see).

> [!WARNING]
> **Do not run `installer/Check-Setup.ps1` on your own PC.** It installs and removes Heron to check the setup, and changes the
> Windows profile it runs in. It is for GitHub's Windows machine, and refuses to run anywhere else.
>
> **The same for `installer/Check-Update.ps1`**, which updates older releases to the new build. It also deletes Heron's folders, saved
> things too.

---

**See also:** [CONTRIBUTING](../CONTRIBUTING.md) · [SETUP](../docs/SETUP.md) · [tests](../tests/README.md) · [NEEDS-CHECKING](../docs/NEEDS-CHECKING.md)
