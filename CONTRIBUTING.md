# Contributing

You do not have to be a programmer to help. The most useful thing you can send is a clear report from real work.

| I want to | Go to |
|---|---|
| say that something went wrong | [Report a problem](#report-a-problem) |
| ask for a new tool, or for a better one | [Ask for something](#ask-for-something) |
| report a security problem | [SECURITY](SECURITY.md#report-a-security-problem), not an issue |
| change the code or a document | [Change something](#change-something), then [The gates](#the-gates) |
| add a tool | [Adding a tool](#adding-a-tool) |
| change what happens inside AutoCAD | [Changing the plug-in](#changing-the-plug-in) |
| make a release (owner only) | [A release](#a-release) |

This is a public repository with one owner. The owner reads every issue and decides on every change.

---

## Report a problem

1. Look for the message in [Help](docs/TROUBLESHOOTING.md) first. Many have a quick fix.
2. Open a [bug report](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/new?template=bug_report.yml).
3. Say what you asked for, what happened, and what you expected. Copy the exact message. Name your AutoCAD version. For the versions
   of Heron, ask Claude: *"Check the AutoCAD connection."*

The page is public. **Do not put in a client's name, a project name, a job number or a real drawing.** A small example drawing that
you made for the report is best.

## Ask for something

Open a [feature request](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/new?template=feature_request.yml). Write the sentence you
want to say to Claude, and how you do the job by hand today. What is planned already is in the [ROADMAP](docs/ROADMAP.md).

---

## For those who change the code

These are the house rules for any change, by a person or an AI agent.

## Change something

**Before you begin:**

1. Read [AGENTS.md](AGENTS.md) and [docs/PROJECT-MAP.md](docs/PROJECT-MAP.md).
2. Read the README of the folder you are changing.
3. Look in [docs/05-known-limits.md](docs/05-known-limits.md) for the traps already found.
4. Build Heron from its source once: [docs/SETUP.md](docs/SETUP.md). For the tests and `ruff`, also install the developer packages.
   Close every chat that uses Heron first ([why](docs/05-known-limits.md#1-reinstalling-while-the-server-runs)):

   ```bash
   .venv\Scripts\python.exe -m pip install -e ".[dev]"
   ```

**While you work:**

- `main` always works. Do larger work on a branch: `feature/<name>`, `fix/<name>` or `docs/<name>`.
- One subject for each commit. Write the message as what the change does: *"Fit PDF export to A1 paper"*.
- Never commit `.venv/`, drawings, AutoCAD's `.bak` and `.dwl` files, or anything with a password, a key or a real client detail in
  it. [.gitignore](.gitignore) covers the usual ones.

**When it is ready:** run [the gates](#the-gates), then open a pull request. Its template asks what you checked. Say plainly what
was **not** run in AutoCAD.

## The gates

Five checks. Run all of them before every push:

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

GitHub runs the same five for every pull request and every push to `main`, and builds the plug-in too
([.github/workflows/ci.yml](.github/workflows/ci.yml)). GitHub has no AutoCAD, so **live tests run only on your PC**, with
AutoCAD and a drawing open. For the smoke test, also press **Heron** and turn on **Changes** and **Admin** first. Both work in new drawings of
their own, not in yours:

```bash
.venv\Scripts\python.exe -m pytest -m live
```

```bash
.venv\Scripts\python.exe tools/smoke_test.py
```

## Adding a tool

1. Put it in the matching file in [`src/autocad_mcp/tools/`](src/autocad_mcp/tools/), with `@tool_errors` on it. That is what puts
   it behind the Heron gate.
2. Give it a level in [`src/autocad_mcp/core/risk.py`](src/autocad_mcp/core/risk.py). Without one, a test and
   `tools/check_structure.py` fail.
3. Write `Examples:` in its docstring with at least one `Use when:` line, in the words a draftsman would use, and a
   `Don't use when:` line where another tool is better. `tests/test_tool_index.py` checks it.
4. Keep the layer rule: `tools` -> `acad` -> `core`, never upward.
5. Add offline tests in `tests/` (a file of its own is fine; name it in [tests/README.md](tests/README.md)), and rows in
   [docs/NEEDS-CHECKING.md](docs/NEEDS-CHECKING.md) for what only AutoCAD can prove.
6. Add it to [docs/03-tools-reference.md](docs/03-tools-reference.md) and to the
   [server's folder page](src/autocad_mcp/README.md). Change the tool count in the README, in
   [docs/SETUP.md](docs/SETUP.md) (`tools/check_structure.py` checks that one) and in `tests/test_offline.py`.
7. Name its group in `_G` in [`tools/make_tool_catalogue.py`](tools/make_tool_catalogue.py), then run it:

   ```bash
   .venv\Scripts\python.exe tools/make_tool_catalogue.py
   ```

   [docs/TOOL-CATALOGUE.md](docs/TOOL-CATALOGUE.md) and the group pages in `docs/tools/` are made from the tools. Run it again after
   you change a docstring or a NEEDS-CHECKING row: `tests/test_tool_catalogue.py` fails when the pages are stale or miss a tool.
8. Add a line under "Unreleased" in [CHANGELOG.md](CHANGELOG.md): what the modeller gets, in plain words.

## Changing the plug-in

1. Rules and texts go in `autocad/Heron.AutoCAD.Bridge`, which can be tested without AutoCAD. Only what is seen, or what touches
   AutoCAD, goes in the add-in.
2. Never touch the AutoCAD API from a pipe thread: use `IdleQueue`, and lock the document to change it.
3. Build all four targets (AutoCAD 2020, 2021 to 2024, 2025 and 2026, 2027). It needs the .NET SDK 10:

   ```bash
   dotnet build autocad/Heron.AutoCAD.sln -c Release
   ```

4. A change to what the modeller sees adds or updates a row in [docs/NEEDS-CHECKING.md](docs/NEEDS-CHECKING.md).
5. Add the CHANGELOG line with **[plug-in]** in it when the change needs the new plug-in, not only the new server.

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
3. In [CHANGELOG.md](CHANGELOG.md), turn "Unreleased" into the version and its date, and give it a line in the table on top. Name the new version in
   the README, [docs/README.md](docs/README.md) and [docs/INSTALL.md](docs/INSTALL.md). Then search all pages for "next release"
   and "or older", and correct what the release makes untrue (the guides, Help and SECURITY have such lines).
   In `tools/make_tool_catalogue.py`, move the names under `None` in `OPERATIONS_SINCE` to the new number, and run it.
4. Run `tools/make_tool_catalogue.py` and the gates, and merge.
5. Tag the merged commit `v<plug-in version>`. [release.yml](.github/workflows/release.yml) refuses a tag that is
   not the plug-in's version, runs all of CI, builds the setup and the zip, and publishes them with `checksums.txt` as a
   **pre-release**. The owner decides when it becomes the full one (*Latest*).

## Looking up the AutoCAD API

Look an API call up before you use it. The [.NET Developer's Guide](https://help.autodesk.com/view/OARX/2027/ENU/) and the ActiveX
reference have working examples.

An AI agent can search Autodesk's help itself, through Autodesk's public **Help MCP server**:
`https://developer.api.autodesk.com/knowledge/public/v1/mcp` (from the [ADN study](docs/11-adn-repos-study.md), item 6). Add it to
your own agent's settings, for development only. It is not part of Heron, and Heron's shipped configs do not include it.

---

**See also:** [PROJECT-MAP](docs/PROJECT-MAP.md) · [DECISIONS](docs/DECISIONS.md) · [tests](tests/README.md)
