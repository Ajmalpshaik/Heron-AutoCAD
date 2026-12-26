# src/autocad_mcp - the server

The MCP server. Installed as the `autocad-mcp` command (`pyproject.toml` -> `server:main`).

| Folder / file | Owns | Knows about |
|---|---|---|
| `server.py` | Command line: `--transport stdio/http`, `--host`, `--port`, `--list-tools`, `--read-only`, `--no-bridge`, `--run-saved`, `--check-files` | everything below |
| `palette.py` | The Heron palette's Run (D-68): one saved command through the gate, and `server.json` so the palette finds the server | `tools`, `core` |
| `tools/` | The MCP tools, resources and prompts, one file per subject (`--list-tools` counts them) | MCP, `acad`, `core` |
| `acad/` | AutoCAD domain: entities, selections, tables, AutoLISP (and cutting long code between its forms, `lisp_forms.py`), units, the UCS transform, sheet arithmetic, the shape library, the 2D edit geometry | `core` only |
| `core/` | COM worker thread and its busy-call message filter, VARIANTs, errors, the FastMCP instance, undo groups, the Heron gate (`gate.py`, `bridge.py`, `risk.py`, `audit.py`), the refusal of a parameter a tool does not have (`inputs.py`, D-161), what was not used inside a list named in the answer (`unused.py`, D-178), the plain first line (`answers.py`) and quiet answers (`quiet.py`), a question that never holds up the server's exit (`own_thread.py`, D-184), where Heron keeps its files (`folders.py`), which plug-in and server belong together (`releases.py`, D-175), and the files a release must carry (`shipped.py`, D-181) | pywin32 only |

**The one rule:** imports point down only, `tools` -> `acad` -> `core`.

| Tool file | Tools |
|---|---|
| `tools/document.py` | status, drawings, open, save, switch, export, zoom, variables |
| `tools/draw.py` | the 12 single-entity drawing tools |
| `tools/batch.py` | `autocad_batch_draw` |
| `tools/query.py` | list, get, selection, find text, extents, measure; answers are kept short enough for the chat by `acad/answer_size.py` (D-168) |
| `tools/_placed_blocks.py` | Placed blocks by their real name, a dynamic block's changed copies included, read by the plug-in in one go; over COM `select_filtered(block_name=...)` does it (D-168) |
| `tools/_block_insides.py` | What is inside a block definition: its parts counted, and which definitions are the drawing's own (D-173) |
| `tools/_text_places.py` | Where `autocad_find_text` looks beside texts and attributes: labels, dimensions, tables, inside blocks; and what it says it left out (D-185) |
| `tools/_erase_rule.py` | Erasing by a rule: what it picks, what it leaves alone, the count agreed to (D-174) |
| `tools/modify.py` | move, copy, rotate, scale, mirror, offset, array, modify, delete |
| `tools/arrays.py` | `autocad_associative_array`: ARRAY's editable path, grid and ring array, by the plug-in (D-110) |
| `tools/model_viewports.py` | `autocad_tiled_viewports`: the Model tab in 1-4 tiled viewports (COM; the words for each split are `acad/tiles.py`) |
| `tools/hyperlinks.py` | hyperlinks on objects: set, remove, list (COM) |
| `tools/geo_location.py` | the drawing's geographic location, by the plug-in, sharing the sun's place (D-111) |
| `tools/edit2d.py` | trim / extend, fillet / chamfer, break, join, vertices, stretch, explode, draw order, match properties, groups; the geometry is `acad/edit2d.py` (D-78, D-79) |
| `tools/layers.py` | layers, blocks, styles |
| `tools/layer_states.py` | layer states (by the plug-in), isolate and un-isolate, merge layers |
| `tools/advanced.py` | send command, run LISP, purge, regen, audit |
| `tools/explain.py` | `autocad_why` (why one job cannot run) and `autocad_gaps` (what failed and was slow, from the audit log): both need no AutoCAD (D-67) |
| `tools/standards.py` | standards check (rules, a reference `.dws` / `.dwg` / `.dxf`, D-92, or a layer standard, D-120), attribute extraction |
| `tools/layer_standard.py` | `autocad_layer_standard`: which layer standard `office` means, and the office's own CSV loaded into `%LOCALAPPDATA%\Heron\autocad\standards\`; needs no AutoCAD (D-120). The format, check and remap rules are `acad/layer_standard.py`; the generic MEP example is `data/layer-standard-example-mep.csv` |
| `tools/files.py` | `autocad_read_file`: a DXF / DWG on disk with AutoCAD closed, read only; needs no AutoCAD (D-92). The reading is `acad/dxf_file.py`, the reference compare `acad/standard_compare.py` |
| `tools/checklist_share.py` | `autocad_share_checklist` (Publish): the office list into the office folder, a project's changes into its folder, never over a teammate's file silently (D-93) |
| `tools/coordinates.py` | the UCS: read it, set it, convert points through it |
| `tools/sheets.py` | layouts, page setup, title blocks, viewports |
| `tools/views.py` | saved views: one named location, plotted and viewported, or the 3D view on screen |
| `tools/settings.py` | drawing settings, text and dimension styles |
| `tools/convert.py` | an import into a shop drawing: remap layers (also from a layer standard, D-120), tidy overrides |
| `tools/sequence.py` | `autocad_sequence`: several tools in one call |
| `tools/play_steps.py` | `autocad_play_steps`: a long prepared job from a file, each step a call of its own through the gate; it never touches AutoCAD itself (D-176). Reading the file is `acad/steps_file.py`, how far a job got `acad/play_record.py` |
| `tools/shapes.py` | `autocad_make_shape`: 24 named shapes from their dimensions, and two 3D ones (duct run, pipe spool) |
| `acad/shapes3d.py` | The 3D shapes as pieces in their own frames with the matrix that places each: pure, tested offline (D-94) |
| `tools/_solid_pieces.py` | Makes those pieces as solids over COM and checks each landed where it should |
| `tools/dimensions.py` | dimension runs (chain, baseline, ordinate, a named style), centre marks |
| `tools/dimensions_edit.py` | dimensions already drawn: even spacing (DIMSPACE), breaks (DIMBREAK) |
| `tools/annotation_scales.py` | annotative objects and their annotation scales, done by the plug-in |
| `tools/drafting.py` | splines (through fit points, or by control points through the plug-in), editing a spline's fit points, multilines (MLINE, closed by the plug-in), wipeouts |
| `tools/draw_extra.py` | construction lines and rays, regions, donuts, divide / measure with points or a block (D-108) |
| `tools/xrefs.py` | attach an xref; reload, unload, detach, bind; the xref tree with broken paths; attach an image or a PDF / DWF / DGN underlay; clip an xref, image or underlay (D-84) |
| `tools/pdf_import.py` | `autocad_import_pdf`: one page of a PDF as lines, text and hatches (-PDFIMPORT in one form, D-106); the LISP and checks are `acad/pdf_import.py` |
| `tools/cleanup.py` | Overkill (the geometry is `acad/overkill.py`), the boundary trace done by the plug-in, eTransmit (the file list and packing are `acad/transmittal.py`) (D-84, D-85) |
| `tools/patterns.py` | write custom hatch pattern (.pat) and linetype (.lin) files; the text is `acad/patterns.py` |
| `tools/annotate.py` | multileaders, tables, revision clouds |
| `tools/blocks.py` | `autocad_make_block` (with attribute definitions) and `autocad_sync_attributes` (ATTSYNC, by the plug-in) |
| `tools/tables.py` | an Excel range as a linked table, updating linked tables, changing cells of a table |
| `tools/between_drawings.py` | `autocad_copy_from_drawing`: objects from another open drawing into this one |
| `tools/solids.py` | 3D solids, extrude and revolve, booleans, mass properties, 3D views |
| `tools/solid_edits.py` | loft, fillet and chamfer solid edges, shell, press-pull, thicken, and the face and edge list: done by the plug-in (`run`, D-40) |
| `tools/solid_faces.py` | offset, taper, move and delete a solid's faces, imprint, separate: done by the plug-in (D-113) |
| `tools/primitives.py` | a pyramid and a polysolid (a wall along a path): done by the plug-in (D-112) |
| `tools/superhatch.py` | super hatch with a block, an image, an xref or a wipeout, done by the plug-in |
| `tools/sections.py` | flat views of solids (FLATSHOT) and a section plane with its 2D section: done by the plug-in (D-95) |
| `tools/surfaces.py` | planar and network surfaces, meshes: done by the plug-in (D-95) |
| `tools/materials.py` | list, make (done by the plug-in) and apply materials; never renders (D-87) |
| `tools/lighting.py` | photometric lights, the sun, exposure: done by the plug-in |
| `tools/publish.py` | several sheets in one PDF, done by the plug-in's publisher |
| `tools/drawing_report.py` | one read of a whole received drawing: units, layers, blocks, xrefs, styles, sheets, counts |
| `tools/sheet_set.py` | `autocad_sheet_set`: a drawing list made into sheets in one call (D-90) |
| `tools/drawing_tools.py` | bring styles, layers and blocks in from another drawing; preview; manage layouts |
| `tools/geometry_tools.py` | polyline info, live field labels, connected runs, segment lengths, blocks along a run or from a CSV, breaks at blocks |
| `tools/labels.py` | labels: MTEXT with a leader (TLD), one or many |
| `tools/text_tools.py` | attributes and text: fill, number, count, clean, find and replace, align |
| `tools/takeoff.py` | count blocks, total lengths and areas, dynamic block properties |
| `tools/attribute_sheet.py` | attributes out to Excel and back, only the changed cells (D-69) |
| `tools/checklists.py`, `tools/check_folder.py` | check lists run before an issue (D-52, D-64), and over a folder of drawings, read only (D-70) |
| `tools/activity.py` | what Heron did in this chat, and undoing its last change (D-54) |
| `tools/saved_commands.py` | a job kept with named inputs and run again (D-55) |
| `tools/project_notes.py`, `tools/companion.py` | the modeller's answers for this project (D-53); the Companion page (D-71) |
| `tools/resources.py` | MCP resources and prompts |
| `tools/_shared.py` | option types and helpers shared by the tool files, including the UCS funnel and `in_plugin` (the way to the plug-in's own operations) |

After changing anything here: run the gates ([CONTRIBUTING](../../CONTRIBUTING.md)), then **restart the
server** - a running one keeps the old code. Never reinstall while it runs
([05 §1](../../docs/05-known-limits.md#1-reinstalling-while-the-server-runs)).

Design detail: [docs/02-architecture.md](../../docs/02-architecture.md).
