# tools - scripts you run by hand

| Script | Needs AutoCAD | Does |
|---|---|---|
| `build_plugin.py` | No (needs the .NET SDK) | Builds the plug-in four times, one for each .NET (AutoCAD 2020, 2021-2024, 2025-2026, 2027), into `dist/HeronAutoCAD.bundle` |
| `install_plugin.py` | **Closed** | Copies the bundle into `%APPDATA%\Autodesk\ApplicationPlugins`; `--uninstall` removes it |
| `make_release.py` | No (needs the .NET SDK and PyInstaller) | Builds `dist/HeronAutoCAD-<version>-win64.zip` and `dist/checksums.txt` (its SHA-256): the bundle, the server as one `autocad-mcp.exe`, and `Install.bat` / `Uninstall.bat` (asks before removing) / `Rollback.bat` (asks before going back) / `CheckForUpdate.bat` (never installs) from `release_files/`, and `capabilities.json` (`export_capabilities.py`). It starts the new exe once and stops when a file it reads is not in it (`src/autocad_mcp/core/shipped.py`). On GitHub, a `v` tag builds and publishes it with the setup, after all of `ci.yml` passed (`release.yml`). The target PC needs no Python, .NET SDK or admin password. Stops when the two versions have no line in `src/autocad_mcp/core/releases.py`, or only one of them was raised ([D-175](../docs/DECISIONS.md), [D-181](../docs/DECISIONS.md)) |
| `make_installer.py` | No (Windows, after `make_release.py`; needs Inno Setup 6) | Builds `dist/HeronAutoCAD-<version>-setup.exe`, the one-file setup a modeller double-clicks, from `installer/HeronAutoCAD.iss` and `make_release.py`'s release folder; adds it to `dist/checksums.txt`. Per user, no admin; refuses while AutoCAD runs; sets Claude up with `Install.ps1 -Connect`; removed from Windows Settings > Apps ([D-99](../docs/DECISIONS.md)). `release.yml` builds it with a pinned Inno Setup 6.7.3 |
| `installer/Check-Setup.ps1` | No | Installs and removes Heron on GitHub's Windows machine to check the setup (`release.yml` runs it). **Changes the Windows profile it runs in**: it refuses to run anywhere else |
| `signing.py` | No | Signs Heron's DLLs, `autocad-mcp.exe`, `Install.ps1` and the setup when `HERON_SIGN_PFX` and `HERON_SIGN_PASSWORD` name a certificate; otherwise one "Not signed" line. Releases are unsigned by Ajmal's decision ([SETUP, Code signing](../docs/SETUP.md#code-signing), #164); the step stays for if that changes |
| `export_capabilities.py` | No | Writes `dist/capabilities.json`: every tool with its padlock, `Use when` lines, inputs, what it needs of the plug-in and its NEEDS-CHECKING proof (PASS / PARTLY / NOT RUN / FAIL / NO ROW), for a registry such as Heron AI's. Same file every time for the same code; every release zip carries it ([14](../docs/14-heron-ai-adapter.md), D-122) |
| `make_tool_catalogue.py` | No | Writes `docs/TOOL-CATALOGUE.md` and one page for each group in `docs/tools/`: every tool in plain words (what it does, the problem it solves, what to ask in the chat, the padlock, the inputs, the result, limits, live-proof state), made from the live registry, `core/risk.py` and `export_capabilities.py`. Run it again after adding a tool, changing a tool's docstring or a NEEDS-CHECKING row; `--check` says whether the file is stale, and `tests/test_tool_catalogue.py` fails when it is |
| `check_secrets.py` | No | No credential in any tracked file (key shapes, private keys, passwords in config lines) or file named like one (.env, *.pem). Runs in CI; exit 2 = could not look, never a pass |
| `check_structure.py` | No | Repository rules (AutoCAD API only in the add-in, every tool has a level, doc links, the two versions have their line in `core/releases.py` and were raised together). Runs in CI |
| `smoke_test.py` | Yes, with a drawing open | Live checks against a scratch drawing, then cleans up |
| `live_check.py` | Yes, with Changes on and Ask to Keep off | Measures the live rows of `docs/NEEDS-CHECKING.md` it knows (305) in its own scratch drawings and, with `--write`, records the results there; 446 more rows of its groups get their NOT RUN reason. [Which groups you must run by hand](#groups-to-run-by-hand) |
| `live_check_*.py`, `live_common.py`, `live_results.py` | Yes (through `live_check.py`) | The row groups `live_check.py` runs (`live_check_blocks.py`, `live_check_bugfixes.py`, `live_check_cleanup.py`, `live_check_drawing.py`, `live_check_drawtools.py`, `live_check_edits.py`, `live_check_heron.py`, `live_check_keepbox.py`, `live_check_layers.py`, `live_check_lengthen.py`, `live_check_mep3d.py`, `live_check_open_issues.py`, `live_check_plugin_reads.py`, `live_check_reads.py`, `live_check_render.py`, `live_check_ribbon2.py`, `live_check_setup.py`, `live_check_sheets.py`, `live_check_solids.py`, `live_check_standards.py`, `live_check_styles.py`, `live_check_textsafety.py`), their shared helpers and the result writer. Not run by hand |
| `protocol_check.py` | Yes | Starts the server as Claude does and does the MCP handshake over stdio |
| `memory_check.py` | Yes, Heron connected | Reads acad.exe's Private Bytes over 100 rounds of Heron reads; PASS when the last reading is within 10 % of the first (NEEDS-CHECKING I7) |

```bash
.venv\Scripts\python.exe tools/build_plugin.py
```

```bash
.venv\Scripts\python.exe tools/install_plugin.py
```

```bash
.venv\Scripts\python.exe tools/check_structure.py
```

`make_release.py` must run from a venv with the project and PyInstaller installed, not the
working `.venv` while its server is running ([05 §1](../docs/05-known-limits.md#1-reinstalling-while-the-server-runs)).
Keep the venv on a short path such as `C:\hbuild\v`; a long path breaks `venv`.

```bash
python -m venv C:\hbuild\v
```

```bash
C:\hbuild\v\Scripts\python.exe -m pip install . pyinstaller
```

```bash
C:\hbuild\v\Scripts\python.exe tools/make_release.py
```

Then, for the one-file setup (Inno Setup 6 installed, or `HERON_ISCC` naming its `ISCC.exe`):

```bash
C:\hbuild\v\Scripts\python.exe tools/make_installer.py
```

`live_check.py` turns the hand-kept register into one command. `--list` shows the rows and
needs nothing running; `--group AA` runs one group, `--group M,O,T` several; `--row E4 --row AA6`
runs named rows; `--write` puts the results, with their evidence, into `docs/NEEDS-CHECKING.md`.

- **The padlocks first.** It reads them from the plug-in before anything else. Changes off: it says
  "Turn Changes on in Settings" and stops; Ask to Keep on: it says "Turn Ask to Keep off" and stops,
  unless only CK18 and CK23 are asked for (`--row CK23 --row CK18`): those two are also checked with it on,
  you press **Keep** at each question, and nothing is written to the register.
  It never switches a padlock itself (D-59, D-118).
- **Admin and Publish.** A row marked `[needs Admin on]` (or Publish on, or off) in `--list` runs
  only when that padlock already is so; otherwise it is said, and the register is left as it was.
  `--list` says what each row needs; run again with the padlocks set that way for those rows.
- **The plug-in.** It says which plug-in answered. A row marked `[needs the newer plug-in]` is "not run:
  needs the newer plug-in" with an older one, never a FAIL. A plug-in built from `main` still calls itself
  1.10.0, as the released one does: the script tells them apart by what the plug-in answers, not by the number.
- **Its own drawings.** It works in new drawings it makes, saved (when a row needs a file) into its
  own folder in `%TEMP%`, and closes them unsaved at the end. Check lists, saved commands and notes a
  row makes are named `lc-...` and deleted by that row.
- **Never PASS by default.** A row the padlocks refuse is NOT RUN with that reason; a NOT RUN reason
  never overwrites a PASS, FAIL or NO MACHINE already in the register.
- **Your drawings are safe open.** The rows of the open issues (BQ to CL) stop when another drawing comes to
  the front, so do not click in AutoCAD during a run. No row starts a render.
- **One session.** Run it when no chat has used this AutoCAD for 3 minutes (or press **Free this AutoCAD**).
- **Time.** It prints the seconds of each row and of the whole run.

```bash
.venv\Scripts\python.exe tools/live_check.py --group all --write
```

**The open issues, in two rounds** (not run in AutoCAD yet). Round 1, with the plug-in from before the newer one
still installed: Changes on, Ask to Keep off. Then turn Ask to Keep on and run the same line again, without `--write`:

```bash
.venv\Scripts\python.exe tools/live_check.py --row CK23 --row CK18 --write
```

Round 2, with the newer plug-in: Changes, Publish and Admin on; Ask to Keep and "Ask before keeping erased objects" off:

```bash
.venv\Scripts\python.exe tools/live_check.py --group BQ,BR,BT,BV,BW,CI,CJ,CK,CL --write
```

```bash
.venv\Scripts\python.exe tools/live_check.py --row T7 --write
```

### Groups to run by hand

`live_check.py` does not cover every group of [NEEDS-CHECKING](../docs/NEEDS-CHECKING.md) (counted 2026-12-26):

| Groups | What `live_check.py` does |
|---|---|
| A, G, H, I, J, K, L, S, **BM, BO, BP, BS, BU, BX, BY, CA, CB, CC, CD, CE, CF, CG, CH** | Nothing: it has no rows for them. Run them by hand and write the result in the row. CH needs a real release, not the source |
| **BQ, BR, BT, BV, BW, CI, CJ, CK, CL** (the work made after 1.10.0) | It measures 35 rows of them. The rest are left to you: [the list below](#left-by-hand-after-the-open-issues-run) |
| N, Q, R, X, AK, AO, AU, AX, AY, BB, BE, BG, BI, BJ, BK, BL | It only writes why a row was not run (it needs an eye, a click, a restart, two AutoCADs). Run them by hand |
| The other groups | It measures what it can; `--list` names the rows it leaves to you |
| B, C, BN | They need a PC with AutoCAD 2021 to 2024, 2025 or 2026, or 2020 |

### Left by hand after the open issues run

What the script cannot do, in the order to do it. Write what you saw in the row.

1. **Before the newer plug-in is installed:** BQ9, BT9, BW9, BU7, BO9, BS11 and CH2's second half. They need the older one.
2. **BP4:** one ordinary job from Claude Desktop, and one from Claude Code.
3. **"Undo that" in a chat:** CK7, CK16, CK17, CK24 and CK25. You draw, zoom and click between the steps.
4. **The Keep box** (Ask to Keep on): CK1, CK2, CK3, CK22, then CF1 to CF3.
5. **The erase question** (its switch on): BQ1, BQ2 and BQ8, then CD1 to CD5.
6. **Look at the picture or the sheet:** BR3, BR5, BR6 and BR7; BT7; CI2 and CI4; BY1 to BY4.
7. **You draw it or pick it first:** BV2 and CL5; CJ4 and CJ7; CI9 and CI13; CL1, then CL2.
8. **You press Render:** BW8. The script never renders.
9. **PDF files:** BU1 to BU6.
10. **Settings window:** BX1 to BX9.
11. **Three AutoCADs open:** BS1 to BS10, then CD8.
12. **Only with AutoCAD MEP or Architecture:** CL7 and CL8.

The other rows of these groups can be done from a chat at any time: `--list` gives each one's reason, and
"no script row yet" there means a script could measure it but does not.

The live scripts expect the server at `.venv\Scripts\autocad-mcp.exe`. With the plug-in installed,
press **Heron** in AutoCAD first (and turn on Changes for the smoke test), or run them against a
server started with `--no-bridge`.
