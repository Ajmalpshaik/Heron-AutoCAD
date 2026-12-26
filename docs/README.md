# Heron AI for AutoCAD: documentation

New here? Read the **Start** column from top to bottom. Looking for one thing? Use the second table.

| Start | Guides | Help |
|---|---|---|
| **[Install](INSTALL.md)**<br>Download, install, connect Claude | **[Buttons and padlocks](guides/buttons-and-padlocks.md)**<br>What each switch allows | **[Help](TROUBLESHOOTING.md)**<br>Every message and its fix |
| **[First use](guides/first-use.md)**<br>Your first ten minutes | **[Keep, undo and erased objects](guides/keep-and-undo.md)**<br>Take back what Heron did | **[What Heron cannot do](guides/what-heron-cannot-do.md)**<br>The limits, in short |
| **[Update](INSTALL.md#8-update)**<br>From any older version | **[Sheets and PDF](guides/sheets-and-pdf.md)**<br>From model space to an issued PDF | **[What was checked](NEEDS-CHECKING.md)**<br>Row by row |
| **[Uninstall](INSTALL.md#9-uninstall)** | **[3D and render](guides/3d-and-render.md)**<br>Solids, views, ready to render | **[What is new](../CHANGELOG.md)** |
| | **[Several AutoCADs](guides/several-autocads.md)**<br>And several chats | |

## What do you want to do?

| I want to | Read |
|---|---|
| put Heron on my PC | [Install](INSTALL.md) |
| try it for the first time | [First use](guides/first-use.md) |
| know which padlock a job needs | [The three padlocks](guides/buttons-and-padlocks.md#the-three-padlocks) |
| take something back | [Keep, undo and erased objects](guides/keep-and-undo.md) |
| make sheets, or a PDF | [Sheets and PDF](guides/sheets-and-pdf.md) |
| clean up an IFC or Revit export | [An import into a shop drawing](guides/sheets-and-pdf.md#an-import-into-a-shop-drawing) |
| model in 3D, or get ready to render | [3D and render](guides/3d-and-render.md) |
| see everything Heron can do | [All tools, in plain words](TOOL-CATALOGUE.md) |
| understand a message | [Help](TROUBLESHOOTING.md) |

> [!NOTE]
> The newest release is **v1.10.0**. The code is ahead of it: what is new is under "Unreleased" in the
> [CHANGELOG](../CHANGELOG.md). **Only AutoCAD 2027 has been checked live**, and only for the rows marked PASS in
> [NEEDS-CHECKING](NEEDS-CHECKING.md). [Piece by piece](../README.md#what-has-really-been-checked)

---

# For developers and the owner

| You are | Start with | Then |
|---|---|---|
| **The owner** | [HANDOVER](HANDOVER.md) | [NEEDS-CHECKING](NEEDS-CHECKING.md), [ROADMAP](ROADMAP.md) |
| **Changing the code** | [PROJECT-MAP](PROJECT-MAP.md) | [02 - Architecture](02-architecture.md), [CONTRIBUTING](../CONTRIBUTING.md) |
| **An AI agent** | [AGENTS.md](../AGENTS.md) | [PROJECT-MAP](PROJECT-MAP.md) |

## The numbered pages: the full detail

A guide tells the short way. These pages tell all of it. There is no 04.

**How Heron works**

| No. | Page | What is in it |
|---|---|---|
| 01 | [Overview and principles](01-overview.md) | What Heron is for, and what it will never do |
| 02 | [Architecture](02-architecture.md) | How a request reaches AutoCAD, and why it is built this way |
| 06 | [The Heron plug-in](06-heron-plugin.md) | Every button and window, a job from start to end, and how the server and the plug-in talk |

**Working with it**

| No. | Page | What is in it |
|---|---|---|
| 03 | [Tools reference](03-tools-reference.md) | Every tool by its AutoCAD command, with its padlock and options |
| 05 | [Known limits and traps](05-known-limits.md) | What you see, why, and what to do. Find it by what you see, or by subject |
| 07 | [Drafting rules](07-drafting-rules.md) | The 24 rules behind every drawing, and your office's layer standard |
| 09 | [Sheets, coordinates and shop drawings](09-sheets-and-coordinates.md) | The UCS, sheets, viewports, PDF, and an IFC or Revit export |
| 10 | [Complex geometry, annotation and 3D](10-geometry-annotation-3d.md) | Shapes, dimension runs, labels, solids, sections, ready to render |
| 15 | [Attribute sheets, folder checks, the Companion page](15-sheets-folders-companion.md) | Attributes to Excel and back, one check over a whole folder, a page beside AutoCAD |

**Studies: what others have, and what Heron could take next**

| No. | Page | What is in it |
|---|---|---|
| 08 | [Lee Mac study](08-lee-mac-study.md) | His licence, and which ideas became Heron tools |
| 11 | [ADN-DevTech repositories study](11-adn-repos-study.md) | Autodesk's own samples: what was built from them, what was left out |
| 12 | [AutoCAD ribbon coverage](12-autocad-ribbon-coverage.md) | Every ribbon panel: what Heron covers, and what is missing |
| 13 | [Moving tools into the plug-in](13-moving-tools-into-the-plug-in.md) | Which tools the plug-in took over from COM, and why |
| 14 | [Heron AI's AutoCAD side](14-heron-ai-adapter.md) | How Heron AI for Revit could call this server |

## Lists that are kept up to date

| Page | What it is |
|---|---|
| [NEEDS-CHECKING](NEEDS-CHECKING.md) | Every check in a real AutoCAD: PASS, FAIL, NOT RUN or NO MACHINE |
| [DECISIONS](DECISIONS.md) | Every real choice with its reason, by subject. Old ones are never changed |
| [HANDOVER](HANDOVER.md) | Where the work stands today, and what is next |
| [ROADMAP](ROADMAP.md) | What is still open, by what it waits for |
| [TOOL-CATALOGUE](TOOL-CATALOGUE.md) | Every tool in one line, with a page for each group in `docs/tools/`. A script makes it: do not edit it by hand |
| [CHANGELOG](../CHANGELOG.md) | What changed, newest first |

## To build, change or release Heron

| Page | What it is |
|---|---|
| [SETUP](SETUP.md) | From the source to a working Heron |
| [PROJECT-MAP](PROJECT-MAP.md) | Which folder owns what, and which page wins when two disagree |
| [CONTRIBUTING](../CONTRIBUTING.md) | How to change the code, add a tool, and make a release |
| [tools/README](../tools/README.md) | The scripts: build, install, check, release |

Counts typed on a page go stale. Ask for them: `.venv\Scripts\autocad-mcp.exe --list-tools` for the tools,
`pytest --collect-only -q` and `dotnet test --list-tests` for the tests.

## Old texts

Kept as a record, word for word. They are **not kept up to date**, so do not work from them.

| Text | What it is |
|---|---|
| Changelog in full | [1.9 and 1.10](history/changelog-1.9-and-1.10.md) · [1.8](history/changelog-1.8.md) · [1.0 to 1.6](history/changelog-1.0-to-1.6.md) |
| Handover notes | [December](history/handover-2026-12.md) · [November](history/handover-2026-11.md) · [October 2026](history/handover-2026-10.md) · [the old roadmap](history/handover-roadmap-2026.md) |
| The first design | [Design spec](superpowers/specs/2026-10-26-heron-autocad-design.md) and [plan](superpowers/plans/2026-10-26-heron-autocad.md), October 2026 |
