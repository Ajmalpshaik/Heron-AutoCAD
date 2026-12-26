# Contributing

This is a public, single-owner repository. Ideas and corrections are welcome through an Issue. These
are the house rules for any change, by a person or an AI agent.

## Before you change anything

1. Read [AGENTS.md](AGENTS.md) and [docs/PROJECT-MAP.md](docs/PROJECT-MAP.md).
2. Read the README of the folder you are changing.
3. Check [docs/05-known-limits.md](docs/05-known-limits.md) for the trap you are about to step in.

## Branches and commits

- `main` is always working. Do larger work on a branch: `feature/<name>`, `fix/<name>`, `docs/<name>`.
- One subject per commit. Write the message as what the change does: *"Fit PDF export to A1 paper"*.
- Never commit `.venv/`, drawings, AutoCAD `.bak` / `.dwl` files, or anything
  with a password, key or real client detail in it.
  [.gitignore](.gitignore) covers the usual ones.

## The gates

Run all of these before every push:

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

The same run on GitHub for every push ([.github/workflows/ci.yml](.github/workflows/ci.yml)).
GitHub has no AutoCAD, so **live tests run only on your PC**, with AutoCAD open:

```bash
.venv\Scripts\python.exe -m pytest -m live
```

```bash
.venv\Scripts\python.exe tools/smoke_test.py
```

## Adding a tool

1. Put it in the matching file in [`src/autocad_mcp/tools/`](src/autocad_mcp/tools/), wearing `@tool_errors` (that is what puts it behind the Heron gate).
2. Give it a level in [`src/autocad_mcp/core/risk.py`](src/autocad_mcp/core/risk.py). Without one, a test and `tools/check_structure.py` fail.
3. Keep the layer rule: `tools` -> `acad` -> `core`, never upward.
4. Add offline tests in `tests/` (a file of its own is fine), and rows in
   [docs/NEEDS-CHECKING.md](docs/NEEDS-CHECKING.md) for what only AutoCAD can prove.
5. Add it to [docs/03-tools-reference.md](docs/03-tools-reference.md), and change the tool count in the
   README and in [docs/SETUP.md](docs/SETUP.md) (`tools/check_structure.py` checks SETUP's).
6. Name its group in `_G` in [`tools/make_tool_catalogue.py`](tools/make_tool_catalogue.py), then run
   `.venv\Scripts\python.exe tools/make_tool_catalogue.py`: [docs/TOOL-CATALOGUE.md](docs/TOOL-CATALOGUE.md)
   and the group pages in `docs/tools/` are made from the tools, and `tests/test_tool_catalogue.py` fails when a tool is missing from it or
   the file is stale (it is also stale after you change a docstring or a NEEDS-CHECKING row).
7. Add a line under "Unreleased" in [CHANGELOG.md](CHANGELOG.md).

## Changing the plug-in

1. Rules and texts go in `autocad/Heron.AutoCAD.Bridge` (testable); only what is seen goes in the add-in.
2. Never touch the AutoCAD API from a pipe thread: use `IdleQueue`, and lock the document to change it.
3. Build all four targets (AutoCAD 2020, 2021-2024, 2025-2026, 2027): `dotnet build autocad/Heron.AutoCAD.sln -c Release`.
4. A change to what the modeller sees adds or updates a row in [docs/NEEDS-CHECKING.md](docs/NEEDS-CHECKING.md).

## A release

**Only on the owner's word.** The plug-in and the server have their own version numbers, and **both go up in every
release**, also when only one of them changed ([D-181](docs/DECISIONS.md)).

1. Raise the plug-in's version in `autocad/Directory.Build.props`, and
   the server's in both `pyproject.toml` and `src/autocad_mcp/__init__.py`.
2. In the same change, add the new pair as the **last line** of `RELEASES` in
   [`src/autocad_mcp/core/releases.py`](src/autocad_mcp/core/releases.py), one line for each release. `autocad_status` uses that
   list to say whether a plug-in and a server belong together ([D-175](docs/DECISIONS.md)).
   `tools/check_structure.py` (so also CI) and `tools/make_release.py` stop until the line is there and both numbers are up.
   A new file the server reads that is not Python goes into `core/shipped.py`, or the release does not have it.
3. In [CHANGELOG.md](CHANGELOG.md), turn "Unreleased" into the version and its date. Name the new version in
   the README, [docs/README.md](docs/README.md) and [docs/INSTALL.md](docs/INSTALL.md).
4. Run `tools/make_tool_catalogue.py` and the gates, and merge.
5. Tag the merged commit `v<plug-in version>`. [release.yml](.github/workflows/release.yml) refuses a tag that is
   not the plug-in's version, runs all of CI, builds the setup and the zip, and publishes them with `checksums.txt` as a
   **pre-release**. The owner decides when it becomes the full one (*Latest*).

## Looking up the AutoCAD API

Before inventing an API call, look it up: the [.NET Developer's Guide](https://help.autodesk.com/view/OARX/2027/ENU/)
and the ActiveX reference have working examples. An AI agent can search Autodesk's help itself
through Autodesk's public **Help MCP server**, `https://developer.api.autodesk.com/knowledge/public/v1/mcp`
(from the [ADN study](docs/11-adn-repos-study.md), item 6). Add it to your own agent's settings
for development only; it is not part of Heron and Heron's shipped configs do not include it.
