<p align="center">
  <img src="autocad/Heron.AutoCAD.Addin/Resources/BridgeConnected.png" alt="The orange heron: Heron is connected" width="96">
</p>

<h1 align="center">Heron AI for AutoCAD</h1>

<p align="center">
  <b>Say what you want in plain words. Claude does it in the AutoCAD you have open.</b><br>
  Only when you connect it, and only as far as your padlocks allow.
</p>

<p align="center">
  <a href="docs/INSTALL.md">Install</a> ·
  <a href="docs/guides/first-use.md">First use</a> ·
  <a href="docs/README.md">Guides</a> ·
  <a href="docs/TOOL-CATALOGUE.md">All tools</a> ·
  <a href="docs/TROUBLESHOOTING.md">Help</a> ·
  <a href="CHANGELOG.md">What is new</a>
</p>

> [!WARNING]
> **This is an early release (v1.11.0), for testing. It is not a finished product.**
> It was checked in AutoCAD 2027 only, and not every part of it. The files are not code-signed. Use it on drawings
> you can afford to undo. [What has really been checked](#what-has-really-been-checked)

---

## What you can ask

| Job | Say this in the chat |
|---|---|
| **Look** | *"Check the connection and tell me what's open."* |
| **Draw** | *"Draw a 5000 x 3000 rectangle at the origin on layer A-WALL, in red."* |
| **Make a shape** | *"Draw a 200 flange, 8 holes on a 160 PCD."* |
| **Dimension** | *"Dimension these grid lines, with the overall above."* |
| **Schedule** | *"Make me a camera schedule from the CAM blocks."* |
| **Sheet** | *"Put sheet E-101 on A1 with our title block, ground floor at 1:100."* |
| **Clean an import** | *"This IFC came in on IfcWall, IfcDuct... make it a shop drawing."* |
| **Check** | *"Check this drawing against our layer standard."* |
| **3D** | *"Extrude this outline 200 up and cut the bolt holes out."* |
| **See the result** | *"Show me what you drew."* |

Heron has **204 tools** for this. You do not need to learn them: describe the job, and Claude picks the tool.

## How it works

```mermaid
flowchart LR
    A["You<br>plain words"] --> B["Claude<br>picks the tool"]
    B --> C["Heron<br>checks your padlocks"]
    C -->|allowed| D["AutoCAD<br>your open drawing"]
    C -->|not allowed| E["Refused<br>and it says why"]
```

You see the work appear in your drawing. **Ctrl+Z** takes it back.

## Start in four steps

You need Windows, the **full AutoCAD 2020 to 2027** (not AutoCAD LT), and Claude (Claude Code or the Claude Desktop app).

1. **Download** the setup from the [releases page](https://github.com/Ajmalpshaik/Heron-AutoCAD/releases): take **v1.11.0**, also when it is
   marked *Pre-release*.
2. **Close AutoCAD and Claude**, then double-click the setup. No administrator password is needed.
3. **Start AutoCAD** and press **Heron** on the new Heron tab. The heron turns orange.
4. **Ask Claude:** *"Check the AutoCAD connection and tell me what's open."*

Read the [disclaimer](DISCLAIMER.md) first. Every step, with the warnings you will see: **[Install](docs/INSTALL.md)**.
You already have Heron? See [Update](docs/INSTALL.md#8-update).

## The Heron tab

| | Button | What it does |
|---|---|---|
| <img src="autocad/Heron.AutoCAD.Addin/Resources/BridgeConnected.png" alt="orange heron" width="36"> | **Heron**, orange | Connected: a chat can reach this AutoCAD |
| <img src="autocad/Heron.AutoCAD.Addin/Resources/BridgeDisconnected.png" alt="black heron" width="36"> | **Heron**, black | Not connected: no chat can see your drawing |
| <img src="autocad/Heron.AutoCAD.Addin/Resources/Settings.png" alt="settings wheel" width="36"> | **Settings** | The padlocks: what Heron may do |

Three padlocks decide what is allowed. **All three are off every time AutoCAD starts**, unless you saved
[your own start](docs/guides/buttons-and-padlocks.md#keep-your-switches-for-every-start) (since 1.11.0).

| Padlock | Off | On |
|---|---|---|
| **Changes** | Heron can only look | Heron may draw, change and delete |
| **Publish** | No saving, no PDF | Heron may save, export and plot (needs Changes too) |
| **Admin** | No commands, no AutoLISP | Heron may run commands and AutoLISP (needs Changes too) |

More: [Buttons and padlocks](docs/guides/buttons-and-padlocks.md).

## What keeps your drawing safe

- **Heron is off until you press it.** AutoCAD starts disconnected every time.
- **Only your click opens a padlock.** No file and no chat can do it.
- **You can undo.** One change is one Ctrl+Z. A job of several steps takes one Ctrl+Z for each step.
- **You can ask to be asked.** With **Ask to Keep** on, Heron asks *Keep it* or *Discard it* after each change.
- **It does not work in the wrong drawing.** If you switch drawings in the middle, the next change is refused until Heron
  has looked again.
- **It does not draw twice.** If AutoCAD goes busy half-way, Heron stops and says so. It does not try again by itself.
- **Every call is written down** in `%LOCALAPPDATA%\Heron\autocad\audit\`.
- **A check is not a sign-off.** Heron never says a drawing complies with a code or a standard.

More: [Security](SECURITY.md) and the [Disclaimer](DISCLAIMER.md).

## What has really been checked

**Only AutoCAD 2027 has been checked live, on one PC.** Of the 1069 checks 768 passed, 1 failed (AutoCAD's own doing), and 291 have
never been run. For 2020 to 2026 the plug-in is built but was never run, because there is no PC with those versions here.
A piece counts as checked only when a row in
[NEEDS-CHECKING](docs/NEEDS-CHECKING.md) says PASS.

<details>
<summary><b>Piece by piece</b></summary>

<br>

| Piece | State | Where that comes from |
|---|---|---|
| Python server, run from this folder (`.venv`) | **Checked live, AutoCAD 2027 only** | The PASS rows, 2026-10-26 to 2026-12-28 |
| Plug-in for AutoCAD 2027 (.NET 10) | **Checked live** for the rows marked PASS; the others not yet | The PASS rows, 2026-10-26 to 2026-12-28. No PASS yet for the docked palette (X), the padlocks after a restart and the Windows policy (R), and the newer Settings window (BX) |
| Plug-in for AutoCAD 2025 / 2026 (.NET 8) | **Built, never run**: no PC with that AutoCAD | Group B: NO MACHINE |
| Plug-in for AutoCAD 2021 to 2024 (.NET Framework 4.8) | **Built, never run**: no PC with that AutoCAD | Group C: NO MACHINE |
| Plug-in for AutoCAD 2020 (.NET Framework 4.7) | **Built, never run**: no PC with that AutoCAD | Group BN: NO MACHINE |
| Server as one `autocad-mcp.exe` (what the setup installs) | **Built, not checked live** with a drawing; it starts and lists its tools | No PASS row |
| Installer (`Install.bat`, `Rollback.bat`, `CheckForUpdate.bat`) | **Not checked live**: tried in a test user folder and, without AutoCAD, on GitHub's Windows machine | P2 to P5 and group CH: NOT RUN |
| One-file setup (`HeronAutoCAD-<version>-setup.exe`) | **Checked once on a real PC** (v1.8.0, run quietly: the files landed and the plug-in loaded in AutoCAD 2027). Its pages, Windows' warnings, an update and an uninstall were seen only on GitHub's Windows machine or not at all | AK12, AK14 PASS; AK1 to AK11 NOT RUN |
| Claude Code connection through this folder's `.mcp.json` | **Checked live, AutoCAD 2027** | A2: Claude asked AutoCAD and got the answer |
| Claude Code and Claude Desktop entries written by the installer | **Claude Code: checked once** on a real PC. Claude Desktop: not yet | AK15, AK16 PASS; AK13 NOT RUN |
| Plug-in DLLs, `autocad-mcp.exe` and the setup | **Unsigned, by decision** ([#164](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/164)): no certificate is bought | Windows SmartScreen may warn once (More info, Run anyway); AutoCAD may ask once at the first load (load it always). Rows AK10-AK11 NOT RUN |
| Install size on disk | **Not measured** | The zip and the setup are built on Windows only |

</details>

## For developers

This page describes v1.11.0: plug-in 1.11.0 with server 1.13.0. What is new in it is in the [CHANGELOG](CHANGELOG.md).

| Part | What it does | Folder |
|---|---|---|
| **Heron for AutoCAD** (C#) | The plug-in: ribbon, padlocks, banner, Keep or Discard, the secure pipe | [`autocad/`](autocad/README.md) |
| **Heron MCP for AutoCAD** (Python) | The MCP server: the `autocad_*` tools, done over COM, gated by the plug-in | [`src/autocad_mcp/`](src/autocad_mcp/README.md) |
| **Tools and tests** | Build and install the plug-in, smoke test, structure check, test suites | [`tools/`](tools/README.md), [`tests/`](tests/README.md) |

| You want to | Read |
|---|---|
| build Heron from its source | [SETUP](docs/SETUP.md) |
| change the code | [PROJECT-MAP](docs/PROJECT-MAP.md), then [CONTRIBUTING](CONTRIBUTING.md) |
| see where the work stopped | [HANDOVER](docs/HANDOVER.md) |
| work here as an AI agent | [AGENTS.md](AGENTS.md) |

**Programmers and AI engineers:** your thoughts are welcome. Read the code and share suggestions or corrections in an
[Issue](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues). Stopped experiments are in [`archive/`](archive/README.md). No
drawing is kept in this repository.

## Family and licence

Heron AI for AutoCAD belongs to the [Heron AI](https://github.com/Ajmalpshaik/Heron-AI) family. If you know Heron in Revit,
you know the buttons here.

MIT licence: [LICENSE](LICENSE). AutoCAD is a trademark of Autodesk, Inc. This project is not affiliated with Autodesk.
