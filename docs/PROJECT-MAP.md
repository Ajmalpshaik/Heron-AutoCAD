# Project map

Which folder owns what, where a change starts, and which source wins when two disagree. For a developer or an AI agent, before the first change.

| I want to know | Go to |
|---|---|
| how a request travels through the code | [A](#a-how-a-request-travels) |
| which folder to open | [B](#b-folders) |
| which command to run | [C](#c-entry-points) |
| which file holds a setting | [D](#d-configuration-files) |
| what to believe when two pages disagree | [E](#e-which-source-wins) |

Which *document* covers what is in [README.md](README.md). This page describes the code of 1.11.0.

---

## A. How a request travels

```mermaid
flowchart TD
    U(["<b>The modeller</b><br/><i>draw a 5000 x 3000 rectangle</i>"])
    C["<b>Claude</b> (Code or Desktop)<br/>picks the tool"]
    T["<b>src/autocad_mcp/tools/</b><br/>the autocad_* tools"]
    G["<b>core/gate.py</b><br/>level, wrong-drawing guard, audit"]
    B["<b>core/bridge.py</b><br/>finds this AutoCAD's pipe"]
    P["<b>autocad/Heron.AutoCAD.Bridge</b><br/>token, one chat, padlocks"]
    H["<b>autocad/Heron.AutoCAD.Addin</b><br/>banner, Keep or Discard,<br/>the plug-in's own operations"]
    K["<b>core/connection.py</b><br/>one COM worker thread"]
    D(["<b>The open drawing</b><br/>one call = one undo step<br/>(a sequence: one for each step)"])

    U --> C -->|"MCP"| T --> G
    G -->|"begin, ask_keep, end"| B
    G -->|"allowed"| K -->|"pywin32 COM"| D
    K -->|"run, send_quiet"| B
    B -->|"named pipe, this user only"| P --> H
    H -->|"AutoCAD .NET,<br/>typed batches"| D
```

The same in words, and why it is so: [02 - Architecture](02-architecture.md).

## B. Folders

| Folder | Owns | Start a change at |
|---|---|---|
| [`src/autocad_mcp/`](../src/autocad_mcp/README.md) | The MCP server | `tools/<subject>.py` for a tool; `core/gate.py` for the gate |
| [`autocad/`](../autocad/README.md) | The plug-in (C#) | `Heron.AutoCAD.Bridge` for rules and words; `Heron.AutoCAD.Addin` for what is seen |
| [`tools/`](../tools/README.md) | Scripts: build, install, release, live checks, repository checks | The table in its README |
| [`tests/`](../tests/README.md) | Python tests | `test_gate.py`, `test_bridge.py` |
| [`docs/`](README.md) | All documentation. `guides/` is for modellers; `tools/` is made by a script, never edited by hand | [README.md](README.md) |
| `docs/history/` | Old full texts, for example [the changelog of 1.9 and 1.10](history/changelog-1.9-and-1.10.md). A record, not kept up to date | Do not edit |
| [`examples/`](../examples/README.md) | The Claude Desktop entry, and things to ask | |
| [`archive/`](../archive/README.md) | Stopped experiments | Do not build on it |
| [`.github/`](../.github/workflows/ci.yml) | CI, the release, issue and pull request templates | `workflows/ci.yml`, `workflows/release.yml` |
| `dist/` | What the build scripts make: the bundle, the release files, `capabilities.json`. **Not in git** | `tools/build_plugin.py`, `tools/make_release.py` |
| `drawings/` | Drawing packages, **on one PC only, not in git** | |

To add a tool or change the plug-in, follow the steps in [CONTRIBUTING](../CONTRIBUTING.md#adding-a-tool).

## C. Entry points

`python` below is `.venv\Scripts\python.exe`. How to make that folder: [SETUP](SETUP.md).

**The server**

| What | Command |
|---|---|
| Run it, as Claude does | `.venv\Scripts\autocad-mcp.exe` |
| List the tools, without AutoCAD | `.venv\Scripts\autocad-mcp.exe --list-tools` |
| Offer only the tools that read or view | `.venv\Scripts\autocad-mcp.exe --read-only` |

**Checks**

| What | Command |
|---|---|
| Python tests | `python -m pytest -m "not live"` |
| Plug-in tests | `dotnet test autocad/Heron.AutoCAD.Bridge.Tests` |
| Python style | `python -m ruff check .` |
| Repository rules | `python tools/check_structure.py` |
| No password or key in a tracked file | `python tools/check_secrets.py` |
| The main tools, in a real AutoCAD | `python tools/smoke_test.py` ([what it needs](SETUP.md#7-run-the-smoke-test)) |
| The live rows of [NEEDS-CHECKING](NEEDS-CHECKING.md) | `python tools/live_check.py --list` shows them. The rest is in [tools/README](../tools/README.md) |

**Build**

| What | Command |
|---|---|
| Build the plug-in | `python tools/build_plugin.py` |
| Install or remove it (AutoCAD closed) | `python tools/install_plugin.py`, with `--uninstall` to remove |
| [The tool catalogue](TOOL-CATALOGUE.md) and its pages in `docs/tools/` | `python tools/make_tool_catalogue.py` |
| The list of tools for a registry such as Heron AI's ([14](14-heron-ai-adapter.md)) | `python tools/export_capabilities.py` |
| The release zip, then the setup | `tools/make_release.py`, then `tools/make_installer.py`, from a venv of their own ([tools/README](../tools/README.md)) |

## D. Configuration files

| File | For |
|---|---|
| [`.mcp.json`](../.mcp.json) | Claude Code: starts the `autocad` server when it is opened in this folder |
| [`.codex/config.toml`](../.codex/config.toml) | Codex: the same server |
| [`examples/claude_desktop_config.json`](../examples/claude_desktop_config.json) | Claude Desktop: an entry to copy |
| [`pyproject.toml`](../pyproject.toml) | The server's version, its packages, pytest and ruff |
| [`autocad/Directory.Build.props`](../autocad/Directory.Build.props) | The plug-in's version, and the C# settings its projects share |
| [`src/autocad_mcp/core/releases.py`](../src/autocad_mcp/core/releases.py) | Which plug-in and server were released together: one line for each release ([how](../CONTRIBUTING.md#a-release)) |
| [`src/autocad_mcp/core/shipped.py`](../src/autocad_mcp/core/shipped.py) | The files besides Python that a release must carry ([D-181](DECISIONS.md)) |
| `%APPDATA%\Heron\autocad\heron-autocad.config` | The banner on or off, nothing else. The padlocks live in AutoCAD's memory ([D-59](DECISIONS.md)); a start the modeller saved is in the registry ([D-193](DECISIONS.md)). AutoCAD never connects at start ([D-73](DECISIONS.md)) |
| [`.claude/settings.json`](../.claude/settings.json), [`.claude/hooks/guard_padlocks.py`](../.claude/hooks/guard_padlocks.py) | The guard for Claude Code: it refuses to write the file above, or the Windows policy key |

`.mcp.json` and `.codex/config.toml` hold the full path of `.venv\Scripts\autocad-mcp.exe` on the owner's PC. Put your own path in when you clone. The one
in `examples/` is only an example.

## E. Which source wins

1. **The code and what the tools print.** `--list-tools` beats any table in these pages.
2. **The tests.** For anything live, a PASS row in [NEEDS-CHECKING](NEEDS-CHECKING.md).
3. [DECISIONS](DECISIONS.md), for *why*.
4. The numbered documents.
5. [HANDOVER](HANDOVER.md) last: it is a work note.

---

**Next:** [02 - Architecture](02-architecture.md) · [Contributing](../CONTRIBUTING.md) · [Known limits](05-known-limits.md) ·
[All documents](README.md)
