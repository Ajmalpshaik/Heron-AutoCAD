# Roadmap

What is **not built yet**, by what each thing waits for. For the owner, who picks what comes next, and for whoever builds it. What is
going on today is in [HANDOVER](HANDOVER.md); what was built is in the [CHANGELOG](../CHANGELOG.md).

> **First comes proving what is built.** Most of [NEEDS-CHECKING](NEEDS-CHECKING.md) is not run yet, and that is worth more than anything new.

Checked against the code and the issues on 2026-12-26.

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

Each waits for a live row. Build it only when the row says it is needed, or that the base under it works.

| What | Row | Needs then |
|---|---|---|
| **An empty undo step** left by the server ([#263](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/263), [05 §26](05-known-limits.md)) | T7 | Server |
| **Exposure through the viewport's own settings** (`PhotographicExposureParameters`), if 2027 has no EXPVALUE any more ([D-87](DECISIONS.md)). Check first that the renderer reads it | AE14 | Plug-in |
| **Turned grids** in `autocad_associative_array` ([#216](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/216)) | AQ3 | Plug-in |
| **DWFx** in `autocad_export` ([#216](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/216)) | Group AQ | Server |
| **Coordinate systems in feet** in `autocad_geo_location` ([#216](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/216)) | Group AQ | Plug-in |
| **PDF import in AutoCAD 2020**: its questions were never checked there. Once a PC with 2020 shows the same six, add it to `RELEASES` in `acad/pdf_import.py` ([D-159](DECISIONS.md)) | A PC with 2020 | Server |
| **The preview's shape**: it came out upright with the drawing at the left edge. Fixed in the code ([D-163](DECISIONS.md)); look at one before calling it done | BR1, BR2, J6 | Nothing, if it looks right |
| **Two old rows of the Keep box**: the ribbon's words "Keep: rest of job", and the box coming up without moving the mouse | A9, A8e | Nothing, if seen |
| **Text that holds an AutoCAD field**: replacing it may turn the field into plain text ([#421](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/421)) | No row yet: try it | Server, if so |

## Can be built now: the server

| What | More |
|---|---|
| `autocad_export(area='window')` in a 3D view | It frames the window the way the preview did before [D-160](DECISIONS.md), so the PDF probably shows the wrong place. Give it the preview's handling, or refuse |
| Hatch **patterns** in `autocad_batch_draw` | It fills solid only; `autocad_add_hatch` does patterns. The batch would need each pattern's lines written out from acad.pat ([D-96](DECISIONS.md)) |
| Radial, diametric and angular dimensions in `autocad_batch_draw` | Linear only today; `autocad_add_dimension` does them all ([D-96](DECISIONS.md)) |
| More rows in `tools/live_check.py` | Of the groups made after v1.10.0 it measures 35 rows (in BQ, BR, BT, BV, BW, CI, CJ, CK and CL), and T7. It has none for BM, BO, BP, BS, BU, BX, BY and CA to CH: [what is run by hand](../tools/README.md#groups-to-run-by-hand). In all it measures 305 rows and leaves 446 to a person |
| Small things of [#421](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/421) | The words when a read step of a played job is refused; two files that still read private names of the gate; one PC's path in the repository's own chat settings |

## Can be built now: the plug-in

| What | More |
|---|---|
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
| Parameters and actions of a dynamic block | AutoCAD has no API for them. It stays a Block Editor job |
| Heron for Revit's knowledge store, answers from standards, HVAC and fire calculators, and usage counter | Heron for AutoCAD has no knowledge store |
| Heron for Revit's rule that only a proven tool may change something | Here [NEEDS-CHECKING](NEEDS-CHECKING.md) is a record, not a gate |

## Done

Everything else that was on this page is built. What a user notices is in the [CHANGELOG](../CHANGELOG.md). The old page with each item, its
decision, issue and live rows: [the roadmap until 2026-12-26](history/handover-roadmap-2026.md).
