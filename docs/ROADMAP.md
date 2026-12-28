# Roadmap

What is **not built yet**, by what each thing waits for. For the owner, who picks what comes next, and for whoever builds it. What is
going on today is in [HANDOVER](HANDOVER.md); what was built is in the [CHANGELOG](../CHANGELOG.md).

> **First comes proving what is built.** In [NEEDS-CHECKING](NEEDS-CHECKING.md) 291 of the 1069 rows were never run, and running them
> is worth more than anything new.

Checked against the code and the issues on 2026-12-28, for release 1.11.0.

| It waits for | Go to |
|---|---|
| your answer | [The owner decides](#the-owner-decides) |
| something seen in AutoCAD | [AutoCAD shows it first](#autocad-shows-it-first) |
| time only, in the Python server | [Can be built now: the server](#can-be-built-now-the-server) |
| time only, in the C# plug-in | [Can be built now: the plug-in](#can-be-built-now-the-plug-in) |
| another project | [Waits for Heron AI for Revit](#waits-for-heron-ai-for-revit) |
| somebody to ask for it | [Nobody has asked yet](#nobody-has-asked-yet) |
| - | [Decided against](#decided-against) · [Done](#done) |

**When you use this page:** an item somebody works on moves to HANDOVER. A finished one leaves this page and gets its line in the CHANGELOG.

## The owner decides

| What | The question | Needs then |
|---|---|---|
| Saving over another drawing ([#360](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/360)) | Refuse to replace a file that is there unless you say "overwrite"? `autocad_save_drawing` and `autocad_export` replace it today and do not say so. Recommended: yes | Server |
| A sequence after a step that only looked ([D-186](DECISIONS.md)) | Stop there? Today the next steps run and the answer names that step. Stopping could break a saved command that works today | Server |
| The office layer standard ([#70](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/70)) | Nothing to build: `autocad_layer_standard` reads it from a CSV ([D-120](DECISIONS.md)). The owner fills the CSV on his own PC and imports it. It never goes into this public repository | Your list |

## AutoCAD shows it first

Each waits for a look in a real AutoCAD. Build it only when that says it is needed.

| What | Row | Needs then |
|---|---|---|
| **PDF import in AutoCAD 2020**: its questions were never checked there. Once a PC with 2020 shows the same six, add it to `RELEASES` in `acad/pdf_import.py` ([D-159](DECISIONS.md)) | A PC with 2020 | Server |
| **Two old rows of the Keep box**: the ribbon's words "Keep: rest of job", and the box coming up without moving the mouse | A9, A8e | Nothing, if seen |
| **Text that holds an AutoCAD field**: replacing it may turn the field into plain text ([#421](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/421)) | No row yet: try it | Server, if so |

## Can be built now: the server

| What | More |
|---|---|
| **DWFx** in `autocad_export` ([#216](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/216)) | It needs another plotter, whose name must be checked in AutoCAD. The DWF export under it works (row AQ10) |
| `autocad_export(area='window')` in a 3D view | It frames the window the way the preview did before [D-160](DECISIONS.md), so the PDF probably shows the wrong place. Give it the preview's handling, or refuse |
| Hatch **patterns** in `autocad_batch_draw` | It fills solid only; `autocad_add_hatch` does patterns. The batch would need each pattern's lines written out from acad.pat ([D-96](DECISIONS.md)) |
| Radial, diametric and angular dimensions in `autocad_batch_draw` | Linear only today; `autocad_add_dimension` does them all ([D-96](DECISIONS.md)) |
| More rows in `tools/live_check.py` | It measures 728 rows and leaves 278 to a person. L and CH are not in it at all: [what is run by hand](../tools/README.md#groups-to-run-by-hand) |
| Small things of [#421](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/421) | Erasing by a rule compares a text as it is typed (`%%c`), not as you see it (Ø); `.mcp.json` and `.codex/config.toml` hold one PC's path, and a launcher could find it by itself |

## Can be built now: the plug-in

| What | More |
|---|---|
| **Turned grids** in `autocad_associative_array` ([#216](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/216)) | A grid runs along the world X and Y only. The grid under it works (row AQ3) |
| **Coordinate systems in feet** in `autocad_geo_location` ([#216](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/216)) | Such a system is refused today, not placed wrong. The placing under it works in metres (row AQ11) |
| **A build for AutoCAD 2019** | Compile against `AutoCAD.NET` 23.0.0, and a PC with 2019 to prove it: a call that is new in 2020 would fail there only when it runs ([D-159](DECISIONS.md)). Not asked for |
| Small things of [#421](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/421) | The lost end of an AutoLISP call is not cleared when AutoCAD is idle: first read `Editor.IsQuiescent` in AutoCAD while a `(getpoint)` waits, because clearing it under a running routine would let Heron save in the middle of it; the drawing's name with each erased object |

## Waits for Heron AI for Revit

**Offer this repository to Heron AI as its AutoCAD side** ([#75](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/75), [D-12](DECISIONS.md)). This side's part is ready
([14](14-heron-ai-adapter.md)). Heron AI's own list of what each platform can do is not.

## Nobody has asked yet

- The gaps against AutoCAD's ribbon, all small: [12](12-autocad-ribbon-coverage.md#what-is-still-missing-for-an-mep-draftsman).
- Editable tables and a dashboard on the Companion page. They need a local server, and that is a decision of its own ([D-71](DECISIONS.md)).

## Decided against

| What | Why |
|---|---|
| Signing the plug-in and the setup with a bought certificate | The owner's decision ([#164](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/164), [#72](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/72)). `tools/signing.py` stays, for if that changes |
| Starting a render from the chat | A typed render can stall AutoCAD: Heron sets it up, you press Render ([D-87](DECISIONS.md)) |
| Making a plot style table (.ctb, .stb) | AutoCAD's API cannot write one ([D-105](DECISIONS.md)) |
| Taking away the empty undo step of a refused or empty job ([#263](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/263)) | AutoCAD makes it itself, for every lock to write ([D-209](DECISIONS.md), [05 §26](05-known-limits.md#26-a-job-that-changed-nothing-may-still-leave-an-undo-step)). Press Ctrl+Z once more |
| Parameters and actions of a dynamic block | AutoCAD has no API for them. It stays a Block Editor job |
| Heron for Revit's knowledge store, answers from standards, HVAC and fire calculators, and usage counter | Heron for AutoCAD has no knowledge store |
| Heron for Revit's rule that only a proven tool may change something | Here [NEEDS-CHECKING](NEEDS-CHECKING.md) is a record, not a gate |

## Done

Everything else that was on this page is built. What a user notices is in the [CHANGELOG](../CHANGELOG.md). The old page with each item, its
decision, issue and live rows: [the roadmap until 2026-12-26](history/handover-roadmap-2026.md).
