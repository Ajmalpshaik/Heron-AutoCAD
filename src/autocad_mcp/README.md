# src/autocad_mcp: the server

For developers and AI agents who change the Python part of Heron. This is the MCP server: Claude calls its tools, and it does the work
in AutoCAD, after asking the [plug-in](../../autocad/README.md). It is installed as the command `autocad-mcp` (`pyproject.toml` ->
`server:main`).

| I want to | Go to |
|---|---|
| know which folder a change belongs in | [Three layers](#three-layers) |
| start it by hand | [Options](#options) |
| find the file of a tool | [Tool files](#tool-files) |
| find a rule or a sum | [`core/`](#core-the-gate-and-the-link), [`acad/`](#acad-what-knows-autocad) |
| add a tool | [CONTRIBUTING, Adding a tool](../../CONTRIBUTING.md#adding-a-tool) |

---

## Three layers

| Folder or file | Owns | May import |
|---|---|---|
| `tools/` | The MCP tools, resources and prompts, one file for each subject | MCP, `acad`, `core` |
| `acad/` | What knows AutoCAD: entities, selections, tables, AutoLISP, units, the UCS, sheet arithmetic, shapes, 2D edit geometry | `core` only |
| `core/` | The link to AutoCAD and the Heron gate every call goes through | pywin32 and MCP, nothing of Heron above it |
| `server.py`, `__main__.py` | The command line; `python -m autocad_mcp` | everything |
| `palette.py` | Run in the Heron palette (D-68): one saved command through the gate, and `server.json` so the palette finds the server | `tools`, `core` |
| `data/` | `layer-standard-example-mep.csv`, the generic MEP layer standard | |

**The one rule: imports point down only**, `tools` -> `acad` -> `core`.

**After a change here:** run [the gates](../../CONTRIBUTING.md#the-gates), then **restart the server**. A running one keeps the old
code. Never reinstall while it runs ([05 §1](../../docs/05-known-limits.md#1-reinstalling-while-the-server-runs)).

## Options

Claude starts the server without any. The others are for a check or for a developer.

| Option | What it does |
|---|---|
| `--list-tools` | Lists the tools and stops. Needs no AutoCAD |
| `--check-files` | Checks that every file the server needs is there, and stops |
| `--version` | Says the server's version |
| `--read-only` | Offers only the tools that read or view. Nothing can change a drawing |
| `--transport stdio` or `http`, `--host`, `--port` | How the chat reaches it. `stdio` is the normal way; `http` has [no password](../../SECURITY.md#what-does-not-keep-you-safe) |
| `--no-bridge` | **For developers only:** turns the plug-in's checks off |
| `--run-saved`, `--acad-pid` | Used by the palette: runs one saved command in one AutoCAD |

---

## Tool files

All in `tools/`. A tool's name begins with `autocad_`; that is left out here. "D-40" is an entry in
[DECISIONS](../../docs/DECISIONS.md). **Plug-in** means that the plug-in does the work, because COM has no call for it (D-40). What a
tool does for the modeller is in the [tool catalogue](../../docs/TOOL-CATALOGUE.md).

**Drawing and session**

| File | Tools |
|---|---|
| `document.py` | status, use_autocad, list_drawings, create_drawing, open_drawing, save_drawing, switch_drawing, export, zoom, show, preview, get_variable, set_variable |
| `drawing_report.py` | drawing_report: one read of a whole received drawing |
| `drawing_tools.py` | import_from_drawing, list_layouts, manage_layouts |
| `between_drawings.py` | copy_from_drawing: objects from another open drawing (D-83) |
| `files.py` | read_file: a DXF or DWG on disk with AutoCAD closed, read only (D-92). Reading: `acad/dxf_file.py` |
| `settings.py` | drawing_setup, create_styles |
| `coordinates.py` | get_ucs, set_ucs, convert_points |
| `geo_location.py` | geo_location, get_geo_location (plug-in, D-111); shares the sun's place |
| `views.py` | list_views, save_view, add_camera_view (a camera view: plug-in) |
| `model_viewports.py` | tiled_viewports: the Model tab in 1 to 4 (D-111). Words: `acad/tiles.py` |

**Draw**

| File | Tools |
|---|---|
| `draw.py` | draw_line, draw_polyline, draw_rectangle, draw_circle, draw_arc, draw_ellipse, draw_point, add_text, add_mtext, add_dimension, insert_block, add_hatch |
| `batch.py` | batch_draw: many objects in one call |
| `shapes.py` | make_shape: 24 shapes by name from their dimensions, and two in 3D (duct run, pipe spool). Geometry: `acad/shapes.py`, `acad/shapes3d.py` |
| `drafting.py` | draw_spline, edit_spline, draw_multiline, add_wipeout (partly plug-in, D-97, D-156) |
| `draw_extra.py` | add_construction_line, add_region, add_donut, divide_curve (D-108) |
| `superhatch.py` | super_hatch: a block, an image, an xref or a wipeout repeated in an outline (plug-in) |
| `patterns.py` | create_hatch_pattern, create_linetype: writes `.pat` and `.lin` files. Text: `acad/patterns.py` |
| `arrays.py` | associative_array: ARRAY's editable grid, ring and path (plug-in, D-110) |
| `pdf_import.py` | import_pdf: one page of a PDF as lines, text and hatches (D-106). LISP and checks: `acad/pdf_import.py` |

**Read, measure, change**

| File | Tools |
|---|---|
| `query.py` | list_entities, get_entity, get_selection, find_text, get_extents, measure. Answers are kept short enough for the chat by `acad/answer_size.py` (D-168) |
| `takeoff.py` | count_blocks, total_length, get_dynamic_properties, set_dynamic_properties |
| `geometry_tools.py` | polyline_info, add_field_label, select_connected, label_segment_lengths, place_along, place_from_csv, break_at_blocks |
| `modify.py` | move_entities, copy_entities, rotate_entities, scale_entities, mirror_entities, offset_entities, array_entities, modify_entity, delete_entities |
| `edit2d.py` | trim_extend, lengthen, fillet_chamfer, break_curve, join_curves, edit_vertex, stretch, explode, draw_order, match_properties, list_groups, group. Geometry: `acad/edit2d.py` (D-78, D-79) |
| `cleanup.py` | overkill, trace_boundary (plug-in), etransmit (D-84, D-85). Geometry and packing: `acad/overkill.py`, `acad/transmittal.py` |
| `convert.py` | remap_layers (also from a layer standard, D-120), tidy_entities |
| `hyperlinks.py` | hyperlinks, list_hyperlinks (D-111) |

**Text, labels, dimensions, tables**

| File | Tools |
|---|---|
| `labels.py` | add_label, batch_labels: MTEXT with a leader (TLD) |
| `annotate.py` | add_multileader, add_table, add_revision_cloud |
| `text_tools.py` | set_attributes, number_tags, count_text, text_clean, find_replace_text, align_text |
| `annotation_scales.py` | annotation_scales, list_annotation_scales (plug-in, D-81) |
| `dimensions.py` | dimension_run (chain, baseline, ordinate, a named style), add_centre_marks |
| `dimensions_edit.py` | space_dimensions (DIMSPACE), break_dimensions (DIMBREAK) (D-80) |
| `tables.py` | table_from_excel, update_table_links, set_table_cells (D-83) |

**Layers, blocks, references**

| File | Tools |
|---|---|
| `layers.py` | list_layers, create_layer, set_layer_state, set_current_layer, delete_layer, list_blocks, list_styles |
| `layer_states.py` | layer_states (plug-in), isolate_layers, merge_layers (D-81, D-147) |
| `layer_standard.py` | layer_standard: which one `office` means, and the office's own CSV loaded into `%LOCALAPPDATA%\Heron\autocad\standards\`. Needs no AutoCAD (D-120). Rules: `acad/layer_standard.py` |
| `blocks.py` | make_block (with attribute definitions), sync_attributes (ATTSYNC, plug-in) |
| `attribute_sheet.py` | export_attribute_sheet, apply_attribute_sheet: attributes to Excel and back, only the changed cells (D-69) |
| `xrefs.py` | attach_xref, manage_xref (reload, unload, detach, bind), xref_tree, attach_underlay (image, PDF, DWF, DGN), clip_reference (D-84) |

**Sheets and printing**

| File | Tools |
|---|---|
| `sheets.py` | page_setup, create_layout, place_title_block, add_viewport, change_viewport |
| `sheet_set.py` | sheet_set: a drawing list made into sheets in one call (D-90) |
| `publish.py` | publish_pdf: several sheets or drawings in one PDF (plug-in, D-91) |

**3D and render set-up**

| File | Tools |
|---|---|
| `solids.py` | add_solid, extrude_profile, solid_boolean, solid_properties, draw_3d_path, set_3d_view, slice_solid, check_interference, transform_3d |
| `solid_edits.py` | loft, fillet_solid_edges, chamfer_solid_edges, shell_solid, press_pull_faces, thicken_surface, list_solid_faces_and_edges (plug-in) |
| `solid_faces.py` | edit_solid_faces, imprint_solid, separate_solid (plug-in, D-113) |
| `primitives.py` | add_pyramid, add_polysolid (plug-in, D-112) |
| `surfaces.py` | add_surface, add_mesh (plug-in, D-95) |
| `sections.py` | flatten_views, section_plane (plug-in, D-95) |
| `materials.py` | list_materials, create_material (plug-in), apply_material. It never renders (D-87) |
| `lighting.py` | add_light, list_lights, switch_lights, change_light, set_sun, set_render_exposure, set_render_quality (mostly plug-in) |

**Checks**

| File | Tools |
|---|---|
| `checklists.py` | checklist, checklist_report (D-52, D-64, D-65) |
| `check_folder.py` | check_folder: a check list over a folder of drawings, read only (D-70) |
| `checklist_share.py` | share_checklist: the office and the project folder, never over a teammate's file silently (D-93) |
| `standards.py` | check_standards (rules, a reference `.dws`, `.dwg` or `.dxf`, D-92, or a layer standard, D-120), extract_attributes |

**Heron itself**

| File | Tools |
|---|---|
| `advanced.py` | send_command, run_lisp, purge, regen, audit |
| `sequence.py` | sequence: several tools in one call |
| `play_steps.py` | play_steps: a long prepared job from a file, each step a call of its own through the gate (D-176). `acad/steps_file.py`, `acad/play_record.py` |
| `saved_commands.py` | saved_command: a job kept with named inputs and run again (D-55) |
| `activity.py` | activity, undo_last (D-54) |
| `explain.py` | why (why a job cannot run), gaps (what failed and was slow, from the audit log). Neither needs AutoCAD (D-67) |
| `project_notes.py`, `companion.py` | project_notes: the modeller's answers for this project (D-53); companion: the Companion page (D-71). Both use the file of the same name in `core/` |
| `resources.py` | The MCP resources and prompts |

**Helpers, with no tool of their own**

| File | For |
|---|---|
| `_shared.py` | Option types and helpers the tool files share, with the UCS funnel and `in_plugin`, the way to the plug-in's own operations |
| `_placed_blocks.py` | Placed blocks by their real name, a dynamic block's changed copies included, read by the plug-in in one go; over COM `select_filtered(block_name=...)` does it (D-168) |
| `_block_insides.py` | What is inside a block definition: its parts counted, and which definitions are the drawing's own (D-173) |
| `_text_places.py` | Where find_text looks beside texts and attributes: labels, dimensions, tables, inside blocks; and what it says it left out (D-185) |
| `_erase_rule.py` | Erasing by a rule: what it picks, what it leaves alone, the count agreed to (D-174) |
| `_solid_pieces.py` | Makes the pieces of a 3D shape as solids over COM, and checks each landed where it should (D-94) |

---

## `core/`: the gate and the link

| File | Owns |
|---|---|
| `gate.py` | The Heron gate every tool call goes through |
| `registry.py` | The shared MCP server object, `@tool_errors`, and the undo group of a call |
| `risk.py` | What each tool may do to a drawing: its level |
| `bridge.py` | The Python end of the pipe to the plug-in |
| `connection.py` | The COM link and its one worker thread |
| `message_filter.py` | A call AutoCAD turned away because it was busy is asked again |
| `variants.py` | Values made into the types COM wants |
| `errors.py` | Error types, and what a COM error means |
| `inputs.py`, `unused.py` | A parameter a tool does not have is refused (D-161); what was not used inside a list is named in the answer (D-178) |
| `answers.py`, `quiet.py`, `progress.py` | The plain first line (D-62), quiet answers, and the "still working" notes |
| `audit.py` | One line for each call, kept for good |
| `sessions.py`, `processes.py` | Which AutoCAD Heron works in (D-49), and what Windows says about a process (D-164) |
| `drawing_events.py`, `undo_trace.py` | What happened to the drawing Heron checked (D-98); signs of work that is not Heron's, before an undo (D-184) |
| `left_open.py` | A command left waiting for a click or an answer is ended by Heron itself (D-210) |
| `own_thread.py` | A question that never holds up the server's exit (D-184) |
| `project_notes.py`, `companion.py` | The answers kept for each project (D-53); the Companion page (D-71) |
| `diagnose.py` | "Is Heron set up right on this PC?", without AutoCAD |
| `folders.py` | Where Heron keeps its files |
| `releases.py`, `shipped.py` | Which plug-in and server belong together (D-175); the files a release must carry (D-181) |

## `acad/`: what knows AutoCAD

| File | Owns |
|---|---|
| `entities.py`, `props.py` | Reading and describing objects; their own properties as a draftsman names them (D-79) |
| `selection.py` | Selection sets and filters |
| `tables.py` | Layers, linetypes, and setting an object's properties |
| `units.py`, `coords.py` | Units and angles; points between the UCS and the world |
| `lisp.py`, `lisp_forms.py` | Making AutoLISP and reading its result; cutting long code between its forms (D-76, D-98) |
| `curves.py`, `geometry.py` | Curves read as plain paths; the plane geometry for lengths, placing and labels |
| `edit2d.py`, `overkill.py` | The geometry of the 2D edits (D-78); doubled and overlapping lines (D-84) |
| `shapes.py`, `shapes3d.py` | The shapes by name; the 3D shapes as pieces in their own frames, with the matrix that places each (D-94) |
| `hatch_loops.py`, `patterns.py` | Which outlines are separate hatches and which are islands; `.pat` and `.lin` text |
| `text.py` | Plain text from MText (after Lee Mac's idea, Heron's own code) |
| `block_attributes.py`, `attribute_sheet.py` | Attribute definitions and ATTSYNC (D-82); the Excel round trip (D-69) |
| `table_cells.py`, `xlsx.py` | Tables from Excel ranges (D-83); plain `.xlsx` files read and written (D-69) |
| `drawing_copy.py`, `clip.py`, `pdf_import.py` | What comes with objects copied between drawings (D-83); clip outlines; PDF Import (D-106) |
| `sheets.py`, `tiles.py`, `publish_files.py` | Paper, scales, frames and viewports; tiled viewports; which drawings go into one PDF (D-91) |
| `pictures.py`, `plotter_files.py` | A preview's close-ups cut from one PNG; a plotter of Heron's own with one bigger size, not in use yet (#344) |
| `transmittal.py` | eTransmit: the files a drawing needs, packed (D-85) |
| `dxf_file.py`, `standard_compare.py`, `layer_standard.py` | A file read with AutoCAD closed; a drawing against a reference drawing (D-92); a layer standard as a rule file (D-120) |
| `checklist.py`, `checklist_report.py`, `folder_check.py` | Check lists (D-52), their saved report (D-65), and a folder of drawings (D-70) |
| `render.py` | Plain arithmetic for lights and materials |
| `steps_file.py`, `play_record.py` | A prepared job read from its file; how far it got (D-176) |
| `answer_size.py` | How long an answer may be (D-168) |
| `findtool.py`, `why.py` | Finding a tool in plain words; why Heron cannot do a job (D-67) |

---

**See also:** [How it is built](../../docs/02-architecture.md) · [the plug-in](../../autocad/README.md) · [tests](../../tests/README.md)
