# AGENTS.md: for an AI agent working on Heron AI for AutoCAD

**Read this first. It is short on purpose.** It points at the file that owns each detail instead of repeating it.

> **Asked to draw something in AutoCAD, rather than change this project? Stop reading here.** Use
> the `autocad_*` MCP tools. Call `autocad_status` first: it gives the drawing units and says
> whether AutoCAD is connected to Heron. If a tool is refused, pass the refusal on in plain words
> (press Heron, turn on the Changes padlock); **never try to get round it**. If no `autocad_` tool is
> listed at all, the server is not running: point at [docs/TROUBLESHOOTING.md](docs/TROUBLESHOOTING.md)
> and stop.

---

## What this project is

**Heron AI for AutoCAD** is two parts:

- a **C# plug-in** inside AutoCAD: connect button, padlocks, banner ([`autocad/`](autocad/README.md));
- a **Python MCP server** that does the work over COM, but only after asking the plug-in ([`src/autocad_mcp/`](src/autocad_mcp/README.md)).

The owner is a BIM / MEP modeller, not a developer. Explain in plain words, and confirm before anything that changes GitHub.

**Heron AI for Revit** is a separate repository in the same family. Never edit it from here. Copy its ideas, not its files (the
icon PNGs were copied once, read only).

## Reading order

1. This file.
2. [README.md](README.md).
3. [docs/PROJECT-MAP.md](docs/PROJECT-MAP.md): folders, entry points, which source wins.
4. The **README of the folder you are changing**.
5. [docs/05-known-limits.md](docs/05-known-limits.md): the traps already found.
6. [docs/HANDOVER.md](docs/HANDOVER.md), only if you are continuing unfinished work.

## Never

**Truth**

- **Never claim the plug-in works in a version without a PASS row in [NEEDS-CHECKING](docs/NEEDS-CHECKING.md).** A build is not a
  proof; a passing offline test is not a proof. Live in that AutoCAD, or it is NOT RUN.
- **Never claim a drawing is right without `autocad_preview`.**
- **Never edit a test until it passes.**

**Safety**

- **Never bypass the gate.** Every tool goes through `tool_errors` -> `core/gate.py`. Never call COM from a tool without it, never
  default a padlock to on (only the modeller's own press saves a default, [D-193](docs/DECISIONS.md)), never add a tool without a level in `core/risk.py` (a test and `tools/check_structure.py` both fail).
- **Never drive AutoCAD from two sessions at once.**
- **Never draw before `autocad_status` on that drawing.** It gives the units; the gate refuses changes until it has run
  ([D-19](docs/DECISIONS.md)).
- **Never run `pip install -e .` while an `autocad-mcp` server is running**
  ([05 §1](docs/05-known-limits.md#1-reinstalling-while-the-server-runs)).

**Code**

- **Never put `Autodesk.AutoCAD` / `Autodesk.Windows` outside `autocad/Heron.AutoCAD.Addin/`.** `tools/check_structure.py` fails
  the build.
- **Never send one AutoLISP form as a line over 2,000 characters**: AutoCAD freezes ([D-202](docs/DECISIONS.md)); keep chunks under about 700 over COM. Only the batch through the
  plug-in's quiet input may send pieces up to the `quietLimit` its ping says, at most 1,500 ([D-98](docs/DECISIONS.md)).
  `autocad_run_lisp` cuts longer code between its top-level forms itself, and refuses one form over 1,450
  ([05 §3](docs/05-known-limits.md#3-long-autolisp-fails-silently), D-76).
- **Never add a tool without a `Use when:` line.** Every tool carries an `Examples:` section whose bullets say, in the words a
  draftsman would use, when to reach for it, and a `Don't use when:` naming the better tool where there is one.
  `tests/test_tool_index.py` fails without it. With about two hundred tools, one that cannot be found does not exist.
- **Never copy Lee Mac's code into this public repository**: ideas only, re-implemented and credited ([D-26](docs/DECISIONS.md),
  [08](docs/08-lee-mac-study.md)).

**Drafting**

- **Never draw parts as loose lines or fake a leader**: [07 drafting rules](docs/07-drafting-rules.md).

**Public repository**

- **Never put a personal path, a client or project name, a job number or a secret in any file.** `tools/check_secrets.py` finds keys
  and passwords, not names.

## How to work

Inspect before you edit. Make the smallest safe change; record anything else in [docs/ROADMAP.md](docs/ROADMAP.md). Run the five
gates before claiming anything:

```bash
.venv\Scripts\python.exe -m ruff check .
```

```bash
.venv\Scripts\python.exe -m pytest -m "not live"
```

```bash
dotnet test autocad/Heron.AutoCAD.Bridge.Tests
```

```bash
.venv\Scripts\python.exe tools/check_structure.py
```

```bash
.venv\Scripts\python.exe tools/check_secrets.py
```

On Linux (a cloud session) run the same five with `python` and `PYTHONPATH=src`. pywin32 installs only on Windows, so stand-ins in
`tests/winstubs` are picked up by themselves, and the tests that need Windows itself (named pipes, the COM message filter, Windows
paths) are reported skipped with the reason ([D-72](docs/DECISIONS.md)). Windows CI still runs every test.

| You did | Then also |
|---|---|
| Added a tool | The steps in [CONTRIBUTING, Adding a tool](CONTRIBUTING.md#adding-a-tool) |
| Changed a tool's docstring, or a row of [NEEDS-CHECKING](docs/NEEDS-CHECKING.md) | Run `python tools/make_tool_catalogue.py`: [docs/TOOL-CATALOGUE.md](docs/TOOL-CATALOGUE.md) and `docs/tools/` are made from them, and a test fails when they are stale |
| Changed something the modeller notices | A line under "Unreleased" in [CHANGELOG.md](CHANGELOG.md) |
| Made a real choice | Record it in [docs/DECISIONS.md](docs/DECISIONS.md) |
| Raise a version, or make a release | Only on the owner's word: [CONTRIBUTING, A release](CONTRIBUTING.md#a-release) |

Update [docs/HANDOVER.md](docs/HANDOVER.md) before you stop.
