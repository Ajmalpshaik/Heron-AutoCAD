# Tool catalogue

<!-- Made by tools/make_tool_catalogue.py from the live tool list. Do not edit by hand: run `python tools/make_tool_catalogue.py` instead. tests/test_tool_catalogue.py fails when this file is stale. -->

Every one of Heron's **204** tools, in plain words, grouped by the job it does. Pick a group, then click a tool: its page says what it does, the problem it solves, how to use it step by step, what it needs from you, the result to expect, its limits, and whether anyone has seen it work in a real AutoCAD.

> **Read this first.** Nothing here claims a tool works in AutoCAD. The *Live proof* line of each tool is copied from [NEEDS-CHECKING](NEEDS-CHECKING.md), the one register of what was run for real. Today: **2** tools PASS, **21** PARTLY, **164** NOT RUN, **0** FAIL, **17** have no row at all. A PASS means a real AutoCAD, in the version named, gave the result the row expects; a build or an offline test is not a proof.

## How Heron's tools work (the same for every tool)

- **You do not click a tool.** There is no ribbon button per tool. You describe the job to Claude in the chat; Claude picks the tool. The Heron tab only holds the connection and the padlocks ([06 - the plug-in](06-heron-plugin.md)).
- **Heron must be pressed first.** AutoCAD starts disconnected. Press **Heron** on the Heron tab (or type `HERON`): the heron turns orange. Until then every tool is refused with the sentence that says so.
- **Padlocks decide what is allowed, and all start OFF** (in **Settings**; each asks before it turns on):

| Level | Padlocks that must be ON | What it covers |
|---|---|---|
| Read (44 tools) | none: reads the drawing | looking, listing, measuring, checking |
| View (9 tools) | none: changes only the screen | zoom, switch or open a drawing, 3D view direction |
| Change (137 tools) | Changes | drawing, editing, text, blocks, layers, sheets, 3D |
| Publish (9 tools) | Changes + Publish | saving, exporting, plotting, reports written to files |
| Admin (5 tools) | Changes + Admin | commands, AutoLISP, system variables, purge, audit |

- **Every change answers with one line first**: DONE, NOTHING CHANGED, REFUSED or OUTCOME UNKNOWN. A change is one undo step; a sequence, a saved command and a played job have one for each step.
- **Coordinates are in the drawing's own units**, and angles are degrees. Claude checks the units first with `autocad_status`.
- **AutoCAD versions.** The plug-in is built for AutoCAD **2020 to 2027** (full AutoCAD, not LT): 2020 on .NET Framework 4.7, 2021-2024 on .NET Framework 4.8, 2025-2026 on .NET 8, 2027 on .NET 10. It has only ever been run in **2027**, and only the rows marked PASS in [NEEDS-CHECKING](NEEDS-CHECKING.md). For 2020-2026 nothing was run: groups B, C and BN there are NO MACHINE.
- **A tool Claude cannot find or is refused**: ask Claude `why can't you do this?` (the tool `autocad_why`), which names the real reason and what you do about it. The longer fixes are in [TROUBLESHOOTING](TROUBLESHOOTING.md).

## The groups

| Group | Tools | What is in it |
|---|---|---|
| [Drawing and coordinates](tools/drawing-and-coordinates.md) | 26 | Lines, circles, polylines, hatches, standard shapes, and the coordinate system they are drawn in. |
| [Editing and reading objects](tools/editing-and-reading-objects.md) | 34 | Move, copy, trim, fillet, change properties, and the tools that find and measure what is drawn. |
| [Text, labels and tables](tools/text-labels-and-tables.md) | 21 | Text, leaders, labels, tags, schedules as tables, text styles and annotation scales. |
| [Dimensions](tools/dimensions.md) | 5 | Dimensions, dimension runs, centre marks. |
| [Blocks, attributes and references](tools/blocks-attributes-and-references.md) | 21 | Blocks and their attributes, dynamic blocks, xrefs, underlays, taking objects from another drawing. |
| [Layers and linetypes](tools/layers-and-linetypes.md) | 11 | Layers, layer states, the office layer standard, linetypes. |
| [Sheets and printing](tools/sheets-and-printing.md) | 11 | Layouts, viewports, title blocks, drawing lists, page set-up, PDF. |
| [3D, lights and rendering set-up](tools/3d-lights-and-rendering-set-up.md) | 38 | Solids, surfaces, meshes, 3D edits, sections, lights, materials, the sun, cameras. Never the render itself. |
| [Checks and reports](tools/checks-and-reports.md) | 8 | Check lists, standards checks, drawing reports, audit and purge. |
| [Files and drawings](tools/files-and-drawings.md) | 8 | Open, create, save, export, switch drawing, read a file without AutoCAD. |
| [Heron itself, looking, commands and settings](tools/heron-itself-looking-commands-and-settings.md) | 21 | The connection, what Heron did, undo, saved commands, looking at the drawing, and the Admin tools (commands, AutoLISP, system variables). |

## Every tool at a glance

Click a tool for its full text. The last column says whether it was seen working in AutoCAD.

## Drawing and coordinates

Lines, circles, polylines, hatches, standard shapes, and the coordinate system they are drawn in.

| Tool | What it does | Padlocks | Live proof |
|---|---|---|---|
| [`autocad_add_construction_line`](tools/drawing-and-coordinates.md#autocad_add_construction_line) | Draw a construction line (XLINE, endless both ways) or a ray (RAY, endless one way). | Changes | NOT RUN |
| [`autocad_add_donut`](tools/drawing-and-coordinates.md#autocad_add_donut) | Draw donuts, or filled dots (inside 0), the same object AutoCAD's DONUT makes. | Changes | NOT RUN |
| [`autocad_add_hatch`](tools/drawing-and-coordinates.md#autocad_add_hatch) | Fill a closed boundary with a solid fill or a hatch pattern. | Changes | NOT RUN |
| [`autocad_add_region`](tools/drawing-and-coordinates.md#autocad_add_region) | Turn closed outlines into regions (REGION), each with its area, perimeter and centre. | Changes | NOT RUN |
| [`autocad_add_revision_cloud`](tools/drawing-and-coordinates.md#autocad_add_revision_cloud) | Draw a revision cloud, as one polyline with its arcs bulging outward. | Changes | NOT RUN |
| [`autocad_add_wipeout`](tools/drawing-and-coordinates.md#autocad_add_wipeout) | Mask an area with a wipeout, so what is behind it does not show or plot. | Changes | NOT RUN |
| [`autocad_batch_draw`](tools/drawing-and-coordinates.md#autocad_batch_draw) | Create many entities at once, far faster than one call per entity. | Changes | PARTLY |
| [`autocad_convert_points`](tools/drawing-and-coordinates.md#autocad_convert_points) | Move points between the modeller's UCS and the world coordinates every tool takes. | none | NOT RUN |
| [`autocad_create_hatch_pattern`](tools/drawing-and-coordinates.md#autocad_create_hatch_pattern) | Make a custom hatch pattern - a .pat file AutoCAD can hatch with. | Changes + Publish | NOT RUN |
| [`autocad_divide_curve`](tools/drawing-and-coordinates.md#autocad_divide_curve) | Mark a run like AutoCAD's DIVIDE (N equal parts) or MEASURE (every X), with points or a block. | Changes | NOT RUN |
| [`autocad_draw_arc`](tools/drawing-and-coordinates.md#autocad_draw_arc) | Draw an arc from a centre, radius and angle range. | Changes | NOT RUN |
| [`autocad_draw_circle`](tools/drawing-and-coordinates.md#autocad_draw_circle) | Draw a circle from a centre point and a radius or diameter. | Changes | NOT RUN |
| [`autocad_draw_ellipse`](tools/drawing-and-coordinates.md#autocad_draw_ellipse) | Draw an ellipse from its centre and its two half-axis lengths. | Changes | NO ROW |
| [`autocad_draw_line`](tools/drawing-and-coordinates.md#autocad_draw_line) | Draw a single straight line between two points. | Changes | NOT RUN |
| [`autocad_draw_multiline`](tools/drawing-and-coordinates.md#autocad_draw_multiline) | Draw a multiline (MLINE): parallel lines that turn corners together, like a wall. | Changes | NOT RUN |
| [`autocad_draw_point`](tools/drawing-and-coordinates.md#autocad_draw_point) | Place a single point object, useful as a survey or setting-out marker. | Changes | NO ROW |
| [`autocad_draw_polyline`](tools/drawing-and-coordinates.md#autocad_draw_polyline) | Draw a connected multi-segment polyline, optionally closed. | Changes | NOT RUN |
| [`autocad_draw_rectangle`](tools/drawing-and-coordinates.md#autocad_draw_rectangle) | Draw an axis-aligned rectangle as a single closed polyline. | Changes | NOT RUN |
| [`autocad_draw_spline`](tools/drawing-and-coordinates.md#autocad_draw_spline) | Draw a smooth spline through the points given, or pulled by them as control points. | Changes | NOT RUN |
| [`autocad_drawing_setup`](tools/drawing-and-coordinates.md#autocad_drawing_setup) | Set the drawing up the way a draftsman does before starting: units, scale, snaps, precision. | Changes | NOT RUN |
| [`autocad_get_ucs`](tools/drawing-and-coordinates.md#autocad_get_ucs) | Report the drawing's current UCS: is it moved, turned or tilted? | none | NOT RUN |
| [`autocad_import_pdf`](tools/drawing-and-coordinates.md#autocad_import_pdf) | Turn one page of a PDF into real lines, text and hatches in the drawing (PDF Import, -PDFIMPORT). | Changes | NOT RUN |
| [`autocad_make_shape`](tools/drawing-and-coordinates.md#autocad_make_shape) | Draw a shape from its name and its dimensions: flange, slot, stair, flat pattern, a 3D duct run or pipe spool. | Changes | NOT RUN |
| [`autocad_set_ucs`](tools/drawing-and-coordinates.md#autocad_set_ucs) | Set the drawing's UCS: back to world, onto a saved one, or onto a wall or grid. | Changes | NOT RUN |
| [`autocad_super_hatch`](tools/drawing-and-coordinates.md#autocad_super_hatch) | Fill a closed outline with a block, an image, an xref or a wipeout repeated like a hatch (SUPERHATCH). | Changes | PARTLY |
| [`autocad_trace_boundary`](tools/drawing-and-coordinates.md#autocad_trace_boundary) | Make a closed polyline (or region) from what is drawn round a point - BOUNDARY / BPOLY. | Changes | NOT RUN |

## Editing and reading objects

Move, copy, trim, fillet, change properties, and the tools that find and measure what is drawn.

| Tool | What it does | Padlocks | Live proof |
|---|---|---|---|
| [`autocad_array_entities`](tools/editing-and-reading-objects.md#autocad_array_entities) | Repeat entities in a rectangular grid or a polar ring. | Changes | NOT RUN |
| [`autocad_associative_array`](tools/editing-and-reading-objects.md#autocad_associative_array) | Array objects as ONE editable array object (AutoCAD's ARRAY): along a path, in a grid or in a ring. | Changes | NOT RUN |
| [`autocad_break_curve`](tools/editing-and-reading-objects.md#autocad_break_curve) | Break a line, arc, circle or polyline at a point (two pieces, no gap), or take out the part between two points. | Changes | NOT RUN |
| [`autocad_copy_entities`](tools/editing-and-reading-objects.md#autocad_copy_entities) | Copy entities to a new position, optionally repeating in a row. | Changes | NOT RUN |
| [`autocad_delete_entities`](tools/editing-and-reading-objects.md#autocad_delete_entities) | Delete entities from the drawing, by handle or by a rule. | Changes | NOT RUN |
| [`autocad_draw_order`](tools/editing-and-reading-objects.md#autocad_draw_order) | Put objects in front of or behind the rest (send a hatch or wipeout to the back): AutoCAD's DRAWORDER. | Changes | NOT RUN |
| [`autocad_edit_spline`](tools/editing-and-reading-objects.md#autocad_edit_spline) | Move, add or take away the fit points of a spline that is already drawn. | Changes | NOT RUN |
| [`autocad_edit_vertex`](tools/editing-and-reading-objects.md#autocad_edit_vertex) | Move one vertex of a polyline or one end of a line; add or remove a polyline vertex. | Changes | NOT RUN |
| [`autocad_explode`](tools/editing-and-reading-objects.md#autocad_explode) | Explode blocks, polylines and other compound objects into the pieces they are made of. | Changes | NOT RUN |
| [`autocad_fillet_chamfer`](tools/editing-and-reading-objects.md#autocad_fillet_chamfer) | Round a corner with an arc (fillet) or cut it straight (chamfer): two objects, or a polyline's corners. | Changes | NOT RUN |
| [`autocad_get_entity`](tools/editing-and-reading-objects.md#autocad_get_entity) | Read every available property of one entity, including its extents. | none | NOT RUN |
| [`autocad_get_extents`](tools/editing-and-reading-objects.md#autocad_get_extents) | Find the bounding box of the drawing's geometry. | none | NOT RUN |
| [`autocad_group`](tools/editing-and-reading-objects.md#autocad_group) | Make a named group, add or remove objects, or ungroup (the objects stay). AutoCAD's GROUP and UNGROUP. | Changes | NOT RUN |
| [`autocad_hyperlinks`](tools/editing-and-reading-objects.md#autocad_hyperlinks) | Link objects to a file, a data sheet or a web page with a hyperlink, or take the link off (HYPERLINK). | Changes | NOT RUN |
| [`autocad_join_curves`](tools/editing-and-reading-objects.md#autocad_join_curves) | Join lines, arcs and polylines that meet end to end into one object: AutoCAD's JOIN. | Changes | NOT RUN |
| [`autocad_lengthen`](tools/editing-and-reading-objects.md#autocad_lengthen) | Make a line, an arc or an open polyline longer or shorter at one end: AutoCAD's LENGTHEN Delta, Total and Percent. | Changes | NOT RUN |
| [`autocad_list_entities`](tools/editing-and-reading-objects.md#autocad_list_entities) | List entities in the active drawing, filtered by type, layer or colour. | none | NOT RUN |
| [`autocad_list_groups`](tools/editing-and-reading-objects.md#autocad_list_groups) | List the drawing's groups with their members. | none | NOT RUN |
| [`autocad_list_hyperlinks`](tools/editing-and-reading-objects.md#autocad_list_hyperlinks) | List the hyperlinks on objects: on the ones given, or on every linked object in the drawing. | none | NOT RUN |
| [`autocad_match_properties`](tools/editing-and-reading-objects.md#autocad_match_properties) | Copy layer, colour, linetype, lineweight, transparency (and text or dimension style) from one object to others. | Changes | NOT RUN |
| [`autocad_measure`](tools/editing-and-reading-objects.md#autocad_measure) | Measure a distance between points, or total lengths and areas. | none | NOT RUN |
| [`autocad_mirror_entities`](tools/editing-and-reading-objects.md#autocad_mirror_entities) | Mirror entities across a line defined by two points. | Changes | NOT RUN |
| [`autocad_modify_entity`](tools/editing-and-reading-objects.md#autocad_modify_entity) | Change properties of existing entities: layer, colour, linetype, lineweight, transparency, text. | Changes | NOT RUN |
| [`autocad_move_entities`](tools/editing-and-reading-objects.md#autocad_move_entities) | Move entities by a displacement, or from one point to another. | Changes | NOT RUN |
| [`autocad_offset_entities`](tools/editing-and-reading-objects.md#autocad_offset_entities) | Create parallel copies of lines, polylines, arcs and circles. | Changes | NO ROW |
| [`autocad_overkill`](tools/editing-and-reading-objects.md#autocad_overkill) | Find and delete doubled and overlapping lines, arcs and circles - AutoCAD's OVERKILL. | Changes | NOT RUN |
| [`autocad_polyline_info`](tools/editing-and-reading-objects.md#autocad_polyline_info) | Every vertex and segment of a run: lengths, arcs (centre, radius, sweep), total, area, centroid. | none | NOT RUN |
| [`autocad_rotate_entities`](tools/editing-and-reading-objects.md#autocad_rotate_entities) | Rotate entities about a base point. | Changes | NOT RUN |
| [`autocad_scale_entities`](tools/editing-and-reading-objects.md#autocad_scale_entities) | Scale entities uniformly about a base point. | Changes | NO ROW |
| [`autocad_select_connected`](tools/editing-and-reading-objects.md#autocad_select_connected) | Find a whole run: every line, polyline and arc joined end to end with the seed. | none | NO ROW |
| [`autocad_stretch`](tools/editing-and-reading-objects.md#autocad_stretch) | Stretch objects: the vertices and line ends inside a window move, the rest stay. AutoCAD's STRETCH. | Changes | NOT RUN |
| [`autocad_tidy_entities`](tools/editing-and-reading-objects.md#autocad_tidy_entities) | Clean up imported geometry: ByLayer overrides, one flat level, no leftovers. | Changes | NOT RUN |
| [`autocad_total_length`](tools/editing-and-reading-objects.md#autocad_total_length) | Total length (and area of closed shapes) for a run take-off: pipe, duct, cable. | none | PARTLY |
| [`autocad_trim_extend`](tools/editing-and-reading-objects.md#autocad_trim_extend) | Trim objects back to cutting edges, or extend them to boundaries: AutoCAD's TRIM and EXTEND. | Changes | NOT RUN |

## Text, labels and tables

Text, leaders, labels, tags, schedules as tables, text styles and annotation scales.

| Tool | What it does | Padlocks | Live proof |
|---|---|---|---|
| [`autocad_add_field_label`](tools/text-labels-and-tables.md#autocad_add_field_label) | A length or area label that stays right: an AutoCAD field linked to the object(s). | Changes | NO ROW |
| [`autocad_add_label`](tools/text-labels-and-tables.md#autocad_add_label) | Place a label that points at something: text plus a leader with an arrow. | Changes | PARTLY |
| [`autocad_add_mtext`](tools/text-labels-and-tables.md#autocad_add_mtext) | Place a wrapping block of multiline text. | Changes | NO ROW |
| [`autocad_add_multileader`](tools/text-labels-and-tables.md#autocad_add_multileader) | One note with as many arrows as it needs: a real MULTILEADER. | Changes | NOT RUN |
| [`autocad_add_table`](tools/text-labels-and-tables.md#autocad_add_table) | Put a schedule on the drawing as a real AutoCAD table, not a grid of loose text. | Changes | NOT RUN |
| [`autocad_add_text`](tools/text-labels-and-tables.md#autocad_add_text) | Place a single line of text. | Changes | NOT RUN |
| [`autocad_align_text`](tools/text-labels-and-tables.md#autocad_align_text) | Line up labels and notes, or space them evenly (by their extents). One undo step. | Changes | NOT RUN |
| [`autocad_annotation_scales`](tools/text-labels-and-tables.md#autocad_annotation_scales) | Make objects annotative, add or remove their annotation scales: AutoCAD's OBJECTSCALE. | Changes | NOT RUN |
| [`autocad_batch_labels`](tools/text-labels-and-tables.md#autocad_batch_labels) | Place many labels in one go: one trip to AutoCAD and one undo step. | Changes | PARTLY |
| [`autocad_count_text`](tools/text-labels-and-tables.md#autocad_count_text) | Count text and tag values: how many DN50, how many of each camera type. | none | NOT RUN |
| [`autocad_create_styles`](tools/text-labels-and-tables.md#autocad_create_styles) | Create the text, dimension, multileader and table styles a drawing needs, with real values. | Changes | NOT RUN |
| [`autocad_find_replace_text`](tools/text-labels-and-tables.md#autocad_find_replace_text) | Find and replace across text, mtext, attributes, multileaders, dimension overrides and tables. | Changes | NOT RUN |
| [`autocad_find_text`](tools/text-labels-and-tables.md#autocad_find_text) | Search all text for a string: text, mtext, attributes, multileaders and tables. | none | NOT RUN |
| [`autocad_label_segment_lengths`](tools/text-labels-and-tables.md#autocad_label_segment_lengths) | Write each segment's length at its middle, above the line and readable. | Changes | NOT RUN |
| [`autocad_list_annotation_scales`](tools/text-labels-and-tables.md#autocad_list_annotation_scales) | The drawing's annotation scales, the current one (CANNOSCALE), and which scales objects carry. | none | NOT RUN |
| [`autocad_list_styles`](tools/text-labels-and-tables.md#autocad_list_styles) | List the drawing's text styles, dimension styles and loaded linetypes. | none | NO ROW |
| [`autocad_number_tags`](tools/text-labels-and-tables.md#autocad_number_tags) | Number tags in order: CAM-001, CAM-002 ... on blocks, texts, or as new text. | Changes | NO ROW |
| [`autocad_set_table_cells`](tools/text-labels-and-tables.md#autocad_set_table_cells) | Change cells of a table already in the drawing, by row and column, old -> new. | Changes | NOT RUN |
| [`autocad_table_from_excel`](tools/text-labels-and-tables.md#autocad_table_from_excel) | Show an Excel range as an AutoCAD table, linked so it can be updated when the sheet changes (Data Link). | Changes | NOT RUN |
| [`autocad_text_clean`](tools/text-labels-and-tables.md#autocad_text_clean) | Remove pasted formatting from MText (fonts, colours, heights, underline) so it follows its style. | Changes | NO ROW |
| [`autocad_update_table_links`](tools/text-labels-and-tables.md#autocad_update_table_links) | Update tables linked to Excel from their sheets (DATALINKUPDATE), keeping Heron's table formatting. | Changes | NOT RUN |

## Dimensions

Dimensions, dimension runs, centre marks.

| Tool | What it does | Padlocks | Live proof |
|---|---|---|---|
| [`autocad_add_centre_marks`](tools/dimensions.md#autocad_add_centre_marks) | Put a centre mark on every circle and arc: the cross a drawing office expects. | Changes | NOT RUN |
| [`autocad_add_dimension`](tools/dimensions.md#autocad_add_dimension) | Add a dimension annotating a distance, radius, diameter or angle. | Changes | NOT RUN |
| [`autocad_break_dimensions`](tools/dimensions.md#autocad_break_dimensions) | Break dimensions where other objects cross them: AutoCAD's DIMBREAK, automatic. | Changes | NOT RUN |
| [`autocad_dimension_run`](tools/dimensions.md#autocad_dimension_run) | Dimension a whole run of features in one call: a chain, a baseline set, or ordinates. | Changes | NOT RUN |
| [`autocad_space_dimensions`](tools/dimensions.md#autocad_space_dimensions) | Space a stack of parallel dimensions evenly off a base dimension: AutoCAD's DIMSPACE. | Changes | NOT RUN |

## Blocks, attributes and references

Blocks and their attributes, dynamic blocks, xrefs, underlays, taking objects from another drawing.

| Tool | What it does | Padlocks | Live proof |
|---|---|---|---|
| [`autocad_apply_attribute_sheet`](tools/blocks-attributes-and-references.md#autocad_apply_attribute_sheet) | Bring back an edited attribute sheet: compare it with the drawing and write only the cells that changed. | Changes | NOT RUN |
| [`autocad_attach_underlay`](tools/blocks-attributes-and-references.md#autocad_attach_underlay) | Attach a raster image or a PDF / DWF / DGN underlay (IMAGEATTACH, PDFATTACH, DWFATTACH, DGNATTACH). | Changes | NOT RUN |
| [`autocad_attach_xref`](tools/blocks-attributes-and-references.md#autocad_attach_xref) | Reference another drawing into this one as an xref (XATTACH). | Changes | NOT RUN |
| [`autocad_break_at_blocks`](tools/blocks-attributes-and-references.md#autocad_break_at_blocks) | Cut the lines and polylines that run through blocks, so a symbol sits in a clean gap. | Changes | NOT RUN |
| [`autocad_clip_reference`](tools/blocks-attributes-and-references.md#autocad_clip_reference) | Clip an xref, a raster image or a PDF / DWF / DGN underlay to a rectangle or a closed polyline (XCLIP, IMAGECLIP, PDFCLIP). | Changes | NOT RUN |
| [`autocad_copy_from_drawing`](tools/blocks-attributes-and-references.md#autocad_copy_from_drawing) | Copy objects from another open drawing into this one, at a base point (Copy with Base Point, then Paste). | Changes | NOT RUN |
| [`autocad_count_blocks`](tools/blocks-attributes-and-references.md#autocad_count_blocks) | Count block references for a quantity take-off: fittings, valves, devices. | none | PARTLY |
| [`autocad_export_attribute_sheet`](tools/blocks-attributes-and-references.md#autocad_export_attribute_sheet) | Write every block's attributes to a new Excel workbook next to the drawing, to edit and bring back. | Changes + Publish | NOT RUN |
| [`autocad_extract_attributes`](tools/blocks-attributes-and-references.md#autocad_extract_attributes) | List every block reference's attributes as rows, for schedules. | none | NOT RUN |
| [`autocad_get_dynamic_properties`](tools/blocks-attributes-and-references.md#autocad_get_dynamic_properties) | List a dynamic block's properties: value, allowed choices, read-only. | none | PASS |
| [`autocad_import_from_drawing`](tools/blocks-attributes-and-references.md#autocad_import_from_drawing) | Copy blocks, layers, linetypes, text or dimension styles from another drawing into this one. | Changes | NOT RUN |
| [`autocad_insert_block`](tools/blocks-attributes-and-references.md#autocad_insert_block) | Insert a block reference, optionally filling in its attributes. | Changes | PARTLY |
| [`autocad_list_blocks`](tools/blocks-attributes-and-references.md#autocad_list_blocks) | List the block definitions available in the drawing. | none | PARTLY |
| [`autocad_make_block`](tools/blocks-attributes-and-references.md#autocad_make_block) | Turn drawn objects into a named block (a tag block with its attributes too), and put it where they were. | Changes | PARTLY |
| [`autocad_manage_xref`](tools/blocks-attributes-and-references.md#autocad_manage_xref) | Reload, unload, detach or bind an xref - the External References palette's actions. | Changes | NOT RUN |
| [`autocad_place_along`](tools/blocks-attributes-and-references.md#autocad_place_along) | Insert a block at equal spacing along a run, centred so both ends match. | Changes | NOT RUN |
| [`autocad_place_from_csv`](tools/blocks-attributes-and-references.md#autocad_place_from_csv) | Insert blocks at coordinates from a schedule and fill their attributes from the same rows. | Changes | NO ROW |
| [`autocad_set_attributes`](tools/blocks-attributes-and-references.md#autocad_set_attributes) | Fill block attributes: title blocks on every layout, equipment tags, schedules. | Changes | NOT RUN |
| [`autocad_set_dynamic_properties`](tools/blocks-attributes-and-references.md#autocad_set_dynamic_properties) | Change a dynamic block's properties: visibility state, size, distance, flip. | Changes | PASS |
| [`autocad_sync_attributes`](tools/blocks-attributes-and-references.md#autocad_sync_attributes) | ATTSYNC: give every insert of a block the attributes its definition has now, keeping the values already typed. | Changes | NOT RUN |
| [`autocad_xref_tree`](tools/blocks-attributes-and-references.md#autocad_xref_tree) | The whole xref tree of this drawing: each xref, the xrefs inside it, and which ones are broken. | none | NOT RUN |

## Layers and linetypes

Layers, layer states, the office layer standard, linetypes.

| Tool | What it does | Padlocks | Live proof |
|---|---|---|---|
| [`autocad_create_layer`](tools/layers-and-linetypes.md#autocad_create_layer) | Create a layer, or update one that already exists. | Changes | NOT RUN |
| [`autocad_create_linetype`](tools/layers-and-linetypes.md#autocad_create_linetype) | Make a linetype - a plain dashed one, or a service line with its name in it. | Changes + Publish | NOT RUN |
| [`autocad_delete_layer`](tools/layers-and-linetypes.md#autocad_delete_layer) | Delete a layer, optionally deleting the geometry on it. | Changes | NOT RUN |
| [`autocad_isolate_layers`](tools/layers-and-linetypes.md#autocad_isolate_layers) | Isolate the layers of some objects (or named layers): every other layer off, frozen or locked. | Changes | NOT RUN |
| [`autocad_layer_standard`](tools/layers-and-linetypes.md#autocad_layer_standard) | Load the office's own layer standard from a CSV, or say which standard is in force. | none | NOT RUN |
| [`autocad_layer_states`](tools/layers-and-linetypes.md#autocad_layer_states) | Save the drawing's layers as a named layer state, bring one back, or delete one. | Changes | NOT RUN |
| [`autocad_list_layers`](tools/layers-and-linetypes.md#autocad_list_layers) | List every layer with its colour, linetype, material and visibility state. | none | NOT RUN |
| [`autocad_merge_layers`](tools/layers-and-linetypes.md#autocad_merge_layers) | Merge layers into one: every object moves to the new layer, then the old layer is removed. | Changes | NOT RUN |
| [`autocad_remap_layers`](tools/layers-and-linetypes.md#autocad_remap_layers) | Put an imported drawing's objects on proper layers, and make those layers properly. | Changes | NOT RUN |
| [`autocad_set_current_layer`](tools/layers-and-linetypes.md#autocad_set_current_layer) | Set the layer that new geometry goes on by default. | Changes | NOT RUN |
| [`autocad_set_layer_state`](tools/layers-and-linetypes.md#autocad_set_layer_state) | Turn layers on or off, freeze, lock or exclude them from plotting. | Changes | NOT RUN |

## Sheets and printing

Layouts, viewports, title blocks, drawing lists, page set-up, PDF.

| Tool | What it does | Padlocks | Live proof |
|---|---|---|---|
| [`autocad_add_viewport`](tools/sheets-and-printing.md#autocad_add_viewport) | Cut a viewport in a sheet at a real scale, looking where you tell it. | Changes | PARTLY |
| [`autocad_change_viewport`](tools/sheets-and-printing.md#autocad_change_viewport) | Resize, move, rescale, re-aim, turn or lock a viewport that is already on a sheet. | Changes | NOT RUN |
| [`autocad_create_layout`](tools/sheets-and-printing.md#autocad_create_layout) | Make a new sheet: the layout, its paper and plotter, and the space left to draw in. | Changes | NOT RUN |
| [`autocad_list_layouts`](tools/sheets-and-printing.md#autocad_list_layouts) | The drawing's layouts (sheets) in tab order, with paper size, plotter and object count. | none | NO ROW |
| [`autocad_list_views`](tools/sheets-and-printing.md#autocad_list_views) | The drawing's saved views, each with its middle, size and two corners. | none | NOT RUN |
| [`autocad_manage_layouts`](tools/sheets-and-printing.md#autocad_manage_layouts) | Sheet housekeeping: rename layouts, put tabs in order, renumber them, or copy objects onto every sheet. | Changes | NO ROW |
| [`autocad_page_setup`](tools/sheets-and-printing.md#autocad_page_setup) | Set a sheet's plotter, paper size, plot area, scale and plot style table. | Changes | NOT RUN |
| [`autocad_place_title_block`](tools/sheets-and-printing.md#autocad_place_title_block) | Drop a title block in the corner of one sheet, or of every sheet, and fill it in. | Changes | PARTLY |
| [`autocad_publish_pdf`](tools/sheets-and-printing.md#autocad_publish_pdf) | Publish sheets to ONE multi-page PDF, in tab order (AutoCAD's PUBLISH): of the open drawing, or of a folder or a list of drawings. | Changes + Publish | NOT RUN |
| [`autocad_save_view`](tools/sheets-and-printing.md#autocad_save_view) | Name an area of the drawing so the same location can be plotted, viewported and found again. | Changes | NOT RUN |
| [`autocad_sheet_set`](tools/sheets-and-printing.md#autocad_sheet_set) | Make a whole drawing list into sheets in one call: layouts, filled title blocks and viewports at scale. | Changes | NOT RUN |

## 3D, lights and rendering set-up

Solids, surfaces, meshes, 3D edits, sections, lights, materials, the sun, cameras. Never the render itself.

| Tool | What it does | Padlocks | Live proof |
|---|---|---|---|
| [`autocad_add_camera_view`](tools/3d-lights-and-rendering-set-up.md#autocad_add_camera_view) | Make a named perspective camera view at an eye point, looking at a target, through a lens. | Changes | NOT RUN |
| [`autocad_add_light`](tools/3d-lights-and-rendering-set-up.md#autocad_add_light) | Add a real photometric light (point, spot, web or distant) for a render. | Changes | NOT RUN |
| [`autocad_add_mesh`](tools/3d-lights-and-rendering-set-up.md#autocad_add_mesh) | Make a mesh: a MESH primitive (box, cylinder, sphere...) or a mesh made from a solid (MESHSMOOTH). | Changes | NOT RUN |
| [`autocad_add_polysolid`](tools/3d-lights-and-rendering-set-up.md#autocad_add_polysolid) | Make a wall-like solid of a width and height along a path (POLYSOLID). | Changes | NOT RUN |
| [`autocad_add_pyramid`](tools/3d-lights-and-rendering-set-up.md#autocad_add_pyramid) | Make a solid pyramid or frustum (PYRAMID), standing on the centre of its base. | Changes | NOT RUN |
| [`autocad_add_solid`](tools/3d-lights-and-rendering-set-up.md#autocad_add_solid) | Make a 3D solid primitive, placed by the centre of its base. | Changes | PARTLY |
| [`autocad_add_surface`](tools/3d-lights-and-rendering-set-up.md#autocad_add_surface) | Make a flat surface (PLANESURF) or a surface through a net of curves (SURFNETWORK). | Changes | NOT RUN |
| [`autocad_apply_material`](tools/3d-lights-and-rendering-set-up.md#autocad_apply_material) | Apply a material to objects, for rendering and shaded views. | Changes | NOT RUN |
| [`autocad_chamfer_solid_edges`](tools/3d-lights-and-rendering-set-up.md#autocad_chamfer_solid_edges) | Bevel edges of a 3D solid (CHAMFEREDGE), measured from one face. | Changes | NOT RUN |
| [`autocad_change_light`](tools/3d-lights-and-rendering-set-up.md#autocad_change_light) | Change a light that is already there: brightness, colour, aim, place or shadows. | Changes | NOT RUN |
| [`autocad_check_interference`](tools/3d-lights-and-rendering-set-up.md#autocad_check_interference) | Find where solids run through each other — a clash check. | Changes | NOT RUN |
| [`autocad_create_material`](tools/3d-lights-and-rendering-set-up.md#autocad_create_material) | Make a material in this drawing from its look: colour, texture, gloss, glass, glow. | Changes | NOT RUN |
| [`autocad_draw_3d_path`](tools/3d-lights-and-rendering-set-up.md#autocad_draw_3d_path) | Draw a 3D polyline: a pipe or cable route through a building, or a helix. | Changes | NOT RUN |
| [`autocad_edit_solid_faces`](tools/3d-lights-and-rendering-set-up.md#autocad_edit_solid_faces) | Offset, taper, move or delete faces of a 3D solid (SOLIDEDIT Face). | Changes | NOT RUN |
| [`autocad_extrude_profile`](tools/3d-lights-and-rendering-set-up.md#autocad_extrude_profile) | Turn a closed 2D profile into a solid: extrude it, revolve it, or sweep it along a path. | Changes | NOT RUN |
| [`autocad_fillet_solid_edges`](tools/3d-lights-and-rendering-set-up.md#autocad_fillet_solid_edges) | Round edges of a 3D solid (FILLETEDGE). | Changes | PARTLY |
| [`autocad_flatten_views`](tools/3d-lights-and-rendering-set-up.md#autocad_flatten_views) | Draw plan, front and side views of 3D solids as 2D linework for a shop drawing (FLATSHOT, SOLPROF). | Changes | PARTLY |
| [`autocad_geo_location`](tools/3d-lights-and-rendering-set-up.md#autocad_geo_location) | Place the drawing on the Earth (GEOGRAPHICLOCATION): a drawing point at a latitude and longitude, with north. | Changes | NOT RUN |
| [`autocad_get_geo_location`](tools/3d-lights-and-rendering-set-up.md#autocad_get_geo_location) | Where the drawing is on the Earth: its geographic location, and the place the sun uses. | none | NOT RUN |
| [`autocad_imprint_solid`](tools/3d-lights-and-rendering-set-up.md#autocad_imprint_solid) | Imprint lines or shapes onto a solid's faces (SOLIDEDIT Imprint), splitting the faces along them. | Changes | NOT RUN |
| [`autocad_list_lights`](tools/3d-lights-and-rendering-set-up.md#autocad_list_lights) | Every light in the drawing with on / off and brightness, plus the sun, default lighting and exposure. | none | NOT RUN |
| [`autocad_list_materials`](tools/3d-lights-and-rendering-set-up.md#autocad_list_materials) | List the materials in this drawing, and which objects are using them. | none | NOT RUN |
| [`autocad_list_solid_faces_and_edges`](tools/3d-lights-and-rendering-set-up.md#autocad_list_solid_faces_and_edges) | Number a solid's faces and edges, so a fillet, chamfer, shell or press-pull can pick them. | none | PARTLY |
| [`autocad_loft`](tools/3d-lights-and-rendering-set-up.md#autocad_loft) | Make a solid through closed outlines in order (LOFT), or a surface through open ones. | Changes | NOT RUN |
| [`autocad_press_pull_faces`](tools/3d-lights-and-rendering-set-up.md#autocad_press_pull_faces) | Push or pull flat faces of a 3D solid (PRESSPULL on a face, SOLIDEDIT Extrude). | Changes | NOT RUN |
| [`autocad_section_plane`](tools/3d-lights-and-rendering-set-up.md#autocad_section_plane) | Cut a section through a 3D model and draw the 2D section as a block (SECTIONPLANE, Generate Section). | Changes | PARTLY |
| [`autocad_separate_solid`](tools/3d-lights-and-rendering-set-up.md#autocad_separate_solid) | Separate a solid made of pieces that do not touch into one solid per piece (SOLIDEDIT Separate). | Changes | NOT RUN |
| [`autocad_set_3d_view`](tools/3d-lights-and-rendering-set-up.md#autocad_set_3d_view) | Look at the model from a named direction, in a chosen visual style. | none | NOT RUN |
| [`autocad_set_render_exposure`](tools/3d-lights-and-rendering-set-up.md#autocad_set_render_exposure) | Set the render's Exposure and White balance, as in the Render Environment & Exposure palette. | Changes | NOT RUN |
| [`autocad_set_render_quality`](tools/3d-lights-and-rendering-set-up.md#autocad_set_render_quality) | Set the render quality: draft, good or best, or a number of levels or minutes, and the light accuracy. | Changes | NOT RUN |
| [`autocad_set_sun`](tools/3d-lights-and-rendering-set-up.md#autocad_set_sun) | Set the sun for a daylight render: the date, the clock time and the place, then read them back. | Changes | NOT RUN |
| [`autocad_shell_solid`](tools/3d-lights-and-rendering-set-up.md#autocad_shell_solid) | Hollow a 3D solid to a wall thickness, leaving chosen faces open (SOLIDEDIT Shell). | Changes | NOT RUN |
| [`autocad_slice_solid`](tools/3d-lights-and-rendering-set-up.md#autocad_slice_solid) | Cut a solid with a plane — a real section through a model. | Changes | NOT RUN |
| [`autocad_solid_boolean`](tools/3d-lights-and-rendering-set-up.md#autocad_solid_boolean) | Join, cut or intersect 3D solids — the real modelling step. | Changes | NOT RUN |
| [`autocad_solid_properties`](tools/3d-lights-and-rendering-set-up.md#autocad_solid_properties) | Volume, centroid, bounding box and moments for 3D solids — what a take-off needs. | none | NOT RUN |
| [`autocad_switch_lights`](tools/3d-lights-and-rendering-set-up.md#autocad_switch_lights) | Switch lights on or off, and the sun and AutoCAD's default lighting, like the Lights in Model palette. | Changes | NOT RUN |
| [`autocad_thicken_surface`](tools/3d-lights-and-rendering-set-up.md#autocad_thicken_surface) | Make a solid from a surface by giving it a thickness (THICKEN). The surface is kept. | Changes | NOT RUN |
| [`autocad_transform_3d`](tools/3d-lights-and-rendering-set-up.md#autocad_transform_3d) | Move, rotate, mirror or array in three dimensions. | Changes | PARTLY |

## Checks and reports

Check lists, standards checks, drawing reports, audit and purge.

| Tool | What it does | Padlocks | Live proof |
|---|---|---|---|
| [`autocad_audit`](tools/checks-and-reports.md#autocad_audit) | Check the drawing database for errors and optionally repair them. | Changes + Admin | NO ROW |
| [`autocad_check_folder`](tools/checks-and-reports.md#autocad_check_folder) | Run a check list over every drawing in a folder: each opened read only, checked, closed unsaved. | none | NOT RUN |
| [`autocad_check_standards`](tools/checks-and-reports.md#autocad_check_standards) | Check the drawing's layers and objects against layer standards, or against a reference drawing. | none | NOT RUN |
| [`autocad_checklist`](tools/checks-and-reports.md#autocad_checklist) | Run the modeller's own check list on the drawing: PASS, FAIL, NO DATA or NOT RUN for each line. | none | NOT RUN |
| [`autocad_checklist_report`](tools/checks-and-reports.md#autocad_checklist_report) | Save a check list result as a new Excel workbook and HTML page next to the drawing. | Changes + Publish | NOT RUN |
| [`autocad_drawing_report`](tools/checks-and-reports.md#autocad_drawing_report) | Everything a received drawing holds, in one read: units, layers, blocks, xrefs, styles, sheets and what is drawn. | none | NOT RUN |
| [`autocad_purge`](tools/checks-and-reports.md#autocad_purge) | Remove unused blocks, layers, linetypes and styles from the drawing. | Changes + Admin | NOT RUN |
| [`autocad_share_checklist`](tools/checks-and-reports.md#autocad_share_checklist) | Share a check list with the team: the office list into the office folder, or a project's changes into its folder. | Changes + Publish | NOT RUN |

## Files and drawings

Open, create, save, export, switch drawing, read a file without AutoCAD.

| Tool | What it does | Padlocks | Live proof |
|---|---|---|---|
| [`autocad_create_drawing`](tools/files-and-drawings.md#autocad_create_drawing) | Create a new drawing and make it active. | none | NOT RUN |
| [`autocad_etransmit`](tools/files-and-drawings.md#autocad_etransmit) | Pack this drawing with everything it needs - AutoCAD's eTransmit. | Changes + Publish | NOT RUN |
| [`autocad_export`](tools/files-and-drawings.md#autocad_export) | Export the active drawing to DXF, PDF, DWF or another supported format. | Changes + Publish | NOT RUN |
| [`autocad_list_drawings`](tools/files-and-drawings.md#autocad_list_drawings) | List every drawing currently open in AutoCAD. | none | NO ROW |
| [`autocad_open_drawing`](tools/files-and-drawings.md#autocad_open_drawing) | Open an existing drawing file and make it active. | none | NOT RUN |
| [`autocad_read_file`](tools/files-and-drawings.md#autocad_read_file) | Read a DXF or DWG file on disk without AutoCAD: layers, blocks and counts, text, attributes, extents. | none | NOT RUN |
| [`autocad_save_drawing`](tools/files-and-drawings.md#autocad_save_drawing) | Save the active drawing, optionally to a new path. | Changes + Publish | NOT RUN |
| [`autocad_switch_drawing`](tools/files-and-drawings.md#autocad_switch_drawing) | Make a different open drawing the active one. | none | NOT RUN |

## Heron itself, looking, commands and settings

The connection, what Heron did, undo, saved commands, looking at the drawing, and the Admin tools (commands, AutoLISP, system variables).

| Tool | What it does | Padlocks | Live proof |
|---|---|---|---|
| [`autocad_activity`](tools/heron-itself-looking-commands-and-settings.md#autocad_activity) | List what Heron did in this chat, newest first: each change, its drawing and what it made. | none | NOT RUN |
| [`autocad_companion`](tools/heron-itself-looking-commands-and-settings.md#autocad_companion) | Open the Heron Companion page: this chat's drawing, view, selection and activity in a browser beside AutoCAD. | none | NOT RUN |
| [`autocad_gaps`](tools/heron-itself-looking-commands-and-settings.md#autocad_gaps) | Sum up Heron's own log of recent days: what ran, what failed and why, what was slow. | none | NOT RUN |
| [`autocad_get_selection`](tools/heron-itself-looking-commands-and-settings.md#autocad_get_selection) | Read whatever the user currently has selected in AutoCAD. | none | NOT RUN |
| [`autocad_get_variable`](tools/heron-itself-looking-commands-and-settings.md#autocad_get_variable) | Read one AutoCAD system variable. | none | NOT RUN |
| [`autocad_play_steps`](tools/heron-itself-looking-commands-and-settings.md#autocad_play_steps) | Play a prepared job from a file: hundreds of steps, each a real Heron call, checked before the first. | Changes | NOT RUN |
| [`autocad_preview`](tools/heron-itself-looking-commands-and-settings.md#autocad_preview) | See the drawing: plot it to a PNG and return the picture. | none | PARTLY |
| [`autocad_project_notes`](tools/heron-itself-looking-commands-and-settings.md#autocad_project_notes) | Keep the modeller's answers for this project, so the next chat does not ask again. | none | NO ROW |
| [`autocad_regen`](tools/heron-itself-looking-commands-and-settings.md#autocad_regen) | Regenerate the drawing display. | none | NO ROW |
| [`autocad_run_lisp`](tools/heron-itself-looking-commands-and-settings.md#autocad_run_lisp) | Evaluate AutoLISP and return the value of its last form. | Changes + Admin | PARTLY |
| [`autocad_saved_command`](tools/heron-itself-looking-commands-and-settings.md#autocad_saved_command) | Save a job that worked as a named command with inputs, and run it again the same way. | Changes | NOT RUN |
| [`autocad_send_command`](tools/heron-itself-looking-commands-and-settings.md#autocad_send_command) | Run any AutoCAD command by sending it to the command line. | Changes + Admin | NOT RUN |
| [`autocad_sequence`](tools/heron-itself-looking-commands-and-settings.md#autocad_sequence) | Run several AutoCAD tools in one call, in order, checked before any of them starts. | Changes | NOT RUN |
| [`autocad_set_variable`](tools/heron-itself-looking-commands-and-settings.md#autocad_set_variable) | Set one AutoCAD system variable on the active drawing. | Changes + Admin | NOT RUN |
| [`autocad_show`](tools/heron-itself-looking-commands-and-settings.md#autocad_show) | Put objects, or a sheet tab, in front of the modeller. | none | NOT RUN |
| [`autocad_status`](tools/heron-itself-looking-commands-and-settings.md#autocad_status) | Check the AutoCAD connection and report what is currently open. | none | PARTLY |
| [`autocad_tiled_viewports`](tools/heron-itself-looking-commands-and-settings.md#autocad_tiled_viewports) | Tile the screen into 2, 3 or 4 viewports (VPORTS), back to one, or read the tiles as they are. | none | NOT RUN |
| [`autocad_undo_last`](tools/heron-itself-looking-commands-and-settings.md#autocad_undo_last) | Undo Heron's own last change in this chat, only if nothing else changed the drawing since. | Changes | NOT RUN |
| [`autocad_use_autocad`](tools/heron-itself-looking-commands-and-settings.md#autocad_use_autocad) | List the AutoCADs connected to Heron, pick the one to work in, or let go of one. | none | NOT RUN |
| [`autocad_why`](tools/heron-itself-looking-commands-and-settings.md#autocad_why) | Say why Heron cannot do a job, in plain words, and what the modeller does about it. | none | NOT RUN |
| [`autocad_zoom`](tools/heron-itself-looking-commands-and-settings.md#autocad_zoom) | Change what the AutoCAD window is showing. | none | PARTLY |
