# 03 - Tools reference

All 204 tools in one page, with the **AutoCAD command** each one stands for, its level, what the plug-in does in
it, and the options and rules that its one-line description leaves out. It is for the modeller who knows a command
and wants its tool, and for anyone who works on Heron or drives it from an AI agent.

**Another page may suit you better:**

| You want | Go to |
|---|---|
| What a tool does, in plain words, step by step, and whether it was seen working in AutoCAD | [Tool catalogue](TOOL-CATALOGUE.md), one page for each group |
| What to say to Claude, and the first job | [First use](guides/first-use.md) |
| What Heron cannot do | [What Heron cannot do](guides/what-heron-cannot-do.md), and in full [05](05-known-limits.md) |
| The list your own copy has, always right | `autocad-mcp.exe --list-tools` (see [Start options](#start-options)) |

**On this page**

| Group | Tools | Also explained there |
|---|---|---|
| [How to read the tables](#how-to-read-the-tables) | | Levels, the plug-in column, and the [rules for every tool](#rules-for-every-tool) |
| [Drawing and coordinates](#drawing-and-coordinates) | 26 | [Many objects in one call](#many-objects-in-one-call), [shapes](#shapes-from-a-few-numbers), [pattern files](#pattern-and-linetype-files) |
| [Editing and reading objects](#editing-and-reading-objects) | 34 | [Erasing and merging](#erasing-and-merging-take-two-calls) |
| [Text, labels and tables](#text-labels-and-tables) | 21 | [Labels](#labels) |
| [Dimensions](#dimensions) | 5 | |
| [Blocks, attributes and references](#blocks-attributes-and-references) | 21 | [Blocks from parts](#blocks-from-parts) |
| [Layers and linetypes](#layers-and-linetypes) | 11 | [Import into a shop drawing](#an-import-into-a-shop-drawing), [office layer standard](#the-office-layer-standard) |
| [Sheets and printing](#sheets-and-printing) | 11 | [A PDF of several sheets](#a-pdf-of-several-sheets) |
| [3D, lights and rendering set-up](#3d-lights-and-rendering-set-up) | 38 | [Edges and faces](#edges-and-faces-by-a-word-or-a-number), [materials](#materials-change-listing-is-read), [renders](#setting-a-render-up) |
| [Checks and reports](#checks-and-reports) | 8 | [Check lists](#check-lists), [standards checks](#standards-checks) |
| [Files and drawings](#files-and-drawings) | 8 | |
| [Heron itself, looking, commands and settings](#heron-itself-looking-commands-and-settings) | 21 | [The preview](#the-preview), [several tools in one call](#several-tools-in-one-call), [long jobs](#a-long-job-from-a-file), [commands and AutoLISP](#commands-and-autolisp) |
| [Resources and prompts](#resources-and-prompts) | | Lists and whole jobs an AI client can read |
| [Start options](#start-options) | | What you can add to the server's command line |

To find a tool by its AutoCAD command, search this page for the command, for example `DIMSPACE`.

## How to read the tables

This page describes v1.11.0, the newest release. The four tools that came with it say so in their rows, and the
[CHANGELOG](../CHANGELOG.md#1110---2026-12-28---several-autocads-long-jobs-and-an-undo-that-leaves-your-work-alone) lists
the rest. The number of a decision tells it too: v1.11.0 holds everything up to D-212, and **what names D-160 or higher is
not in v1.10.0 or older**. Heron was run in AutoCAD 2027 only: the last column of the
[catalogue](TOOL-CATALOGUE.md#every-tool-at-a-glance) says for each tool what was seen working.

**Level** decides which padlock a tool needs ([`core/risk.py`](../src/autocad_mcp/core/risk.py),
[06](06-heron-plugin.md)). Heron must be pressed for every tool that goes to
AutoCAD, whatever its level.

| Level | Tools | Padlocks that must be on |
|---|---|---|
| Read | 44 | none |
| View | 9 | none: it changes only what is on screen, or opens a drawing |
| Change | 137 | **Changes** |
| Publish | 9 | **Changes** and **Publish**: it writes a file |
| Admin | 5 | **Changes** and **Admin** |

**AutoCAD command** is the command you would use yourself. In brackets: there is no such command, or the words say
how it is done. It does not mean that Heron types it: most tools work through COM, AutoCAD's Automation interface,
and leave nothing waiting for a pick.

**Plug-in** says what Heron's plug-in inside AutoCAD does, beside the connection and the padlocks that every tool
goes through:

| In the column | It means |
|---|---|
| (empty) | Nothing more: the server does the work |
| does it | The plug-in does the work, because COM has no call for it. A change to the drawing is one transaction: all of it or nothing |
| part | Only the option the row names needs it |
| or COM | The plug-in does it; with an older one, COM does |
| faster | The plug-in reads or writes everything in one go. It needs plug-in 1.9.0, or the version in the row; with an older one COM does the same work, slower |

Without a version in the row, the plug-in has done it since v1.8.0, the first release; one of its options may be newer
([CHANGELOG](../CHANGELOG.md)). An older plug-in answers that it does not have the operation, and nothing is changed.

### Rules for every tool

- **Units.** Coordinates are in the drawing's own units. Call `autocad_status` first to learn them.
- **Angles are degrees.**
- **Handles.** An object is named by its **handle**, AutoCAD's own name for it. A tool that draws or lists gives
  it; a tool that changes takes it.
- **Shared options.** The drawing tools take `layer`, `color`, `linetype` and `space`. A layer that is not there is
  made, and the answer says so. `space` is `model` unless you say `paper`, the sheet in front; the tool writes
  there whatever tab is on screen.
- **World coordinates.** Numbers are world numbers. `autocad_status` gives the drawing's UCS (AutoCAD's own word for a
  moved or turned coordinate system) and warns when one is set.
  - Most tools that take a point also take `coords="ucs"`: points, vertex lists, angles and displacements are then
    read in the current UCS ([D-96](DECISIONS.md)).
  - Labels, construction lines, donuts, wipeouts, field labels, blocks from a CSV, and copies from another drawing take world
    points only. Convert first with `autocad_convert_points` ([09](09-sheets-and-coordinates.md)).
  - In a flipped UCS (its Z points down), text, blocks, dimensions, multileaders, tables, xrefs and super hatches are
    refused, since they would read mirrored.
- **Try it first.** Every Change tool takes `dry_run=true`: it runs, says what it did, and goes back to Heron's UNDO
  mark, or only checks and reports, as its page says. Saving, exporting, commands and AutoLISP refuse a dry run.
- **A wrong option is refused**, with nothing sent. In v1.10.0 or older it was ignored ([D-161](DECISIONS.md)).
- **Annotative.** `annotative=true` on text, mtext, dimensions and multileaders uses the drawing's current annotation
  scale and needs the plug-in ([D-81](DECISIONS.md)). Sizes stay in drawing units at that scale (125 for 2.5 mm at
  1:50), and the answer gives the paper height.

## Drawing and coordinates

| Tool | Level | AutoCAD command | Plug-in | Worth knowing |
|---|---|---|---|---|
| [`autocad_draw_line`](tools/drawing-and-coordinates.md#autocad_draw_line) | Change | LINE | | |
| [`autocad_draw_circle`](tools/drawing-and-coordinates.md#autocad_draw_circle) | Change | CIRCLE | | Takes a radius or a diameter |
| [`autocad_draw_arc`](tools/drawing-and-coordinates.md#autocad_draw_arc) | Change | ARC | | Angles run anticlockwise from East |
| [`autocad_draw_ellipse`](tools/drawing-and-coordinates.md#autocad_draw_ellipse) | Change | ELLIPSE | | Takes the two **half** axes |
| [`autocad_draw_point`](tools/drawing-and-coordinates.md#autocad_draw_point) | Change | POINT | | Nearly invisible until PDMODE is set, for example to 3 or 34 (`autocad_drawing_setup` sets the point style) |
| [`autocad_draw_polyline`](tools/drawing-and-coordinates.md#autocad_draw_polyline) | Change | PLINE | | `closed` closes it with one more segment |
| [`autocad_draw_rectangle`](tools/drawing-and-coordinates.md#autocad_draw_rectangle) | Change | RECTANG | | One closed polyline, square to the UCS with `coords="ucs"` |
| [`autocad_draw_spline`](tools/drawing-and-coordinates.md#autocad_draw_spline) | Change | SPLINE | part | Fit points: the ends follow the first and last segments unless you give tangents. `method="control_points"` with `degree` (1 to 10, normally 3) is SPLINE's CV method and needs the plug-in ([D-97](DECISIONS.md)) |
| [`autocad_draw_multiline`](tools/drawing-and-coordinates.md#autocad_draw_multiline) | Change | MLINE | part | `scale` is the thickness with the STANDARD style; `justification` is zero, top or bottom. `closed` mitres the last corner and needs the plug-in; without it the answer says `mitred: false` ([D-97](DECISIONS.md)) |
| [`autocad_batch_draw`](tools/drawing-and-coordinates.md#autocad_batch_draw) | Change | (AutoLISP) | | For more than about ten objects. See [Many objects in one call](#many-objects-in-one-call) |
| [`autocad_make_shape`](tools/drawing-and-coordinates.md#autocad_make_shape) | Change | (AutoLISP; solids over COM) | | 26 named shapes. See [Shapes from a few numbers](#shapes-from-a-few-numbers) |
| [`autocad_add_hatch`](tools/drawing-and-coordinates.md#autocad_add_hatch) | Change | HATCH | | Looks in acad.pat first, then for `NAME.pat` on the support path. An outline inside another is its island; outlines side by side get a hatch each. A loop AutoCAD refuses leaves no empty hatch behind ([D-157](DECISIONS.md)). It takes outlines by handle, not points |
| [`autocad_add_construction_line`](tools/drawing-and-coordinates.md#autocad_add_construction_line) | Change | XLINE, RAY | | Through `base`, towards `through` or at `angle` degrees ([D-108](DECISIONS.md)) |
| [`autocad_add_donut`](tools/drawing-and-coordinates.md#autocad_add_donut) | Change | DONUT | | One or many `centers`. `inside_diameter=0` is a filled dot. Says so when FILLMODE is 0, which hides the fill ([D-108](DECISIONS.md)) |
| [`autocad_add_region`](tools/drawing-and-coordinates.md#autocad_add_region) | Change | REGION | | Closed polylines, circles, ellipses and splines, or lines and arcs that meet end to end. The outlines stay unless `erase_outlines` ([D-108](DECISIONS.md)) |
| [`autocad_add_revision_cloud`](tools/drawing-and-coordinates.md#autocad_add_revision_cloud) | Change | REVCLOUD | | Round a boundary, a rectangle, or an object's own extents |
| [`autocad_add_wipeout`](tools/drawing-and-coordinates.md#autocad_add_wipeout) | Change | WIPEOUT | does it, 1.9.2 | Corners, or a closed polyline of straight sides (`erase_boundary` removes it). `frames` sets WIPEOUTFRAME ([D-156](DECISIONS.md), [#291](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/291)) |
| [`autocad_divide_curve`](tools/drawing-and-coordinates.md#autocad_divide_curve) | Change | DIVIDE, MEASURE | | `segments` for equal parts, or `interval` from the start (`from_end`: from the end). Points, or `block_name` turned to the run with `align`. Lines, polylines, arcs and circles, flat in plan ([D-108](DECISIONS.md)) |
| [`autocad_super_hatch`](tools/drawing-and-coordinates.md#autocad_super_hatch) | Change | SUPERHATCH (Express Tools) | does it | The tile is a block, an image (give `image_size`), an xref or a wipeout; spacing, origin, angle and scale are yours. The outline must lie flat in plan. At most 10,000 tiles, 2,000 for images ([D-95](DECISIONS.md)) |
| [`autocad_trace_boundary`](tools/drawing-and-coordinates.md#autocad_trace_boundary) | Change | BOUNDARY, BPOLY | does it | A polyline for each loop, or one region with its islands cut out. Zooms to `window` first, refuses over `most_objects`, waits at most `timeout` seconds. Never typed: `-BOUNDARY` can hang on a big plan |
| [`autocad_import_pdf`](tools/drawing-and-coordinates.md#autocad_import_pdf) | Change | PDFIMPORT | | Typed as `-PDFIMPORT`, because no API can do it, and only in AutoCAD 2021 to 2027. `what` picks lines, text and hatches; pictures are left out. The answer gives `by_type`, `box` and `layers_added` ([D-106](DECISIONS.md), [05 §36](05-known-limits.md#36-pdf-import-has-its-own-limits)) |
| [`autocad_create_hatch_pattern`](tools/drawing-and-coordinates.md#autocad_create_hatch_pattern) | Publish | (writes `NAME.pat`) | | `lines` or `cross` at an angle and spacing, or your own `custom` families. See [Pattern and linetype files](#pattern-and-linetype-files) |
| [`autocad_get_ucs`](tools/drawing-and-coordinates.md#autocad_get_ucs) | Read | UCS | | Origin, axes and turn; whether it is moved, rotated, tilted or flipped; the saved ones; and what to do about it |
| [`autocad_set_ucs`](tools/drawing-and-coordinates.md#autocad_set_ucs) | Change | UCS | | `world`, `named`, `origin` with an angle, `3point`, `entity` or `view`. `save_as` keeps it under a name |
| [`autocad_convert_points`](tools/drawing-and-coordinates.md#autocad_convert_points) | Read | (AutoLISP's `trans`) | | Points and angles, both ways between the UCS and the world. Changes nothing |
| [`autocad_drawing_setup`](tools/drawing-and-coordinates.md#autocad_drawing_setup) | Change | UNITS, DDPTYPE, LIMITS and variables | | One `scale` sets DIMSCALE, the annotation scale and LTSCALE. Also `paper_text_height`, object snaps, the point style and `new_layout_viewport` (LAYOUTCREATEVIEWPORT, [D-157](DECISIONS.md)). Writes only from a fixed list of variables ([D-28](DECISIONS.md)) |

A turned or moved UCS is why a line lands somewhere nobody meant: [09 §1](09-sheets-and-coordinates.md#1-the-ucs-why-a-line-lands-in-the-wrong-place).

### Many objects in one call

`autocad_batch_draw` sends one AutoLISP script that makes all the objects inside AutoCAD, in one undo step. Use it
above about ten objects; [02](02-architecture.md#why-python-and-autolisp) has the speeds.

| It draws | With |
|---|---|
| Lines, circles, arcs, points, rectangles | |
| Polylines | **`bulges`**, one for each vertex (`tan(sweep/4)`, positive anticlockwise), so arcs stay part of the object |
| Text | `align` and `style` |
| MText | An attachment point; long text goes in pieces |
| Hatches | A SOLID fill of its own outline, with arcs and holes: arrowheads, north points, filled symbols |
| Linear dimensions | Aligned, horizontal, vertical or rotated, with the drawing's DIMSCALE |

Patterns, and radial, diameter and angular dimensions, stay with `autocad_add_hatch` and `autocad_add_dimension`
([D-96](DECISIONS.md)).

- **Checked first.** A bad operation is named by its number, and nothing is drawn.
- **A field its type does not read** (a `linetype` or a `radius` on a line) is left out and named in `warning` and
  `not_used`. Other tools that take a list of objects do the same, or refuse it ([D-178](DECISIONS.md)).
- **Height.** For a polyline, a rectangle or a hatch use `elevation`; a z in its corners is not used, and is named.
- **Where it lands.** `space="model"`, the default, puts the Model tab in front for the batch and the sheet back after
  it. The answer names `space` and `layout`.
- **A batch AutoCAD has not begun 3 seconds after it was typed** (15 up to v1.10.0) is called off, so it can never draw,
  and sent once more. The answer says so in `retried` ([D-157](DECISIONS.md), [D-188](DECISIONS.md)).

`autocad_make_shape` and `autocad_add_revision_cloud` draw the same way and take the same `space`.

### Shapes from a few numbers

`autocad_make_shape` draws a named shape from its dimensions. More in
[10 §1](10-geometry-annotation-3d.md#1-simple-words-complex-geometry).

| Kind | Shapes |
|---|---|
| Plain | polygon, hexagon (across flats or corners), star, slot, rounded_rectangle, spiral, zigzag |
| Fabrication | flange, bolt_circle, steel_section (i, h, c, l, t, shs, rhs, chs), gear, cone_development (the flat pattern of a reducer) |
| MEP | elbow with its centreline, duct_transition, grating |
| Building | stair (section or plan), ladder, truss |
| Drafting | detail_bubble, section_mark, north_arrow, scale_bar, level_mark, revision_tag |
| 3D, as solids | duct_run (rectangular or round, a bend at every corner of the route) and pipe_spool (pipes, elbows and flanges, with each pipe's cut length) ([D-94](DECISIONS.md)) |

An arc comes out as a bulge in the polyline, so a slot or an elbow stays **one object**. `dry_run=true` gives the
geometry back and draws nothing. A 3D shape is one solid for each straight, bend and flange, each checked against the
box it should fill; `join=true` makes one solid of them.

### Pattern and linetype files

`autocad_create_hatch_pattern` and `autocad_create_linetype` write a file, so they are Publish tools.

- **The folder** for a pattern is Heron's own support folder unless you name one. It is put on AutoCAD's support path
  once, so HATCH and `autocad_add_hatch` find the pattern ([D-39](DECISIONS.md)).
- **The text is checked first** against AutoCAD's limits: six dashes and 80 characters for a line of a hatch; 12
  dashes, 280 characters and a 47-character description for a linetype. `dry_run` shows the file and writes nothing.
- **A service line** (`---- CHWS ---- CHWS ----`) comes out at the size you give when LTSCALE is the drawing's scale factor.

## Editing and reading objects

| Tool | Level | AutoCAD command | Plug-in | Worth knowing |
|---|---|---|---|---|
| [`autocad_move_entities`](tools/editing-and-reading-objects.md#autocad_move_entities) | Change | MOVE | | With `coords="ucs"` the displacement turns with the UCS |
| [`autocad_copy_entities`](tools/editing-and-reading-objects.md#autocad_copy_entities) | Change | COPY | | `count` makes an evenly spaced row |
| [`autocad_rotate_entities`](tools/editing-and-reading-objects.md#autocad_rotate_entities) | Change | ROTATE | | About Z only; `autocad_transform_3d` turns about any axis |
| [`autocad_scale_entities`](tools/editing-and-reading-objects.md#autocad_scale_entities) | Change | SCALE | | With `coords="ucs"` the base point is read in the UCS |
| [`autocad_mirror_entities`](tools/editing-and-reading-objects.md#autocad_mirror_entities) | Change | MIRROR | | A mirrored block stays a block. The answer names an original that would not go |
| [`autocad_offset_entities`](tools/editing-and-reading-objects.md#autocad_offset_entities) | Change | OFFSET | | A plus distance makes a closed shape, a circle or an arc bigger, and goes to the left of the way a line was drawn; a minus one the other way ([D-212](DECISIONS.md)). `both_sides=true` for a duct's or a pipe's two edges |
| [`autocad_array_entities`](tools/editing-and-reading-objects.md#autocad_array_entities) | Change | (ARRAY's loose copies) | | Rows, columns or a ring of separate copies. With `coords="ucs"` rows follow the UCS axes. For one editable array use the next tool |
| [`autocad_associative_array`](tools/editing-and-reading-objects.md#autocad_associative_array) | Change | ARRAY | does it | Along a path (`count` end to end, or `spacing`), a grid or a ring. Refused, with nothing changed, if AutoCAD puts the items anywhere but where asked ([D-110](DECISIONS.md)) |
| [`autocad_stretch`](tools/editing-and-reading-objects.md#autocad_stretch) | Change | STRETCH | | The points inside the window move. Circles, text, blocks and points move whole when their base point is inside; anything else only when it is wholly inside |
| [`autocad_lengthen`](tools/editing-and-reading-objects.md#autocad_lengthen) | Change | LENGTHEN | | Delta (negative shortens), total or percent. An arc's end runs on round its own circle |
| [`autocad_trim_extend`](tools/editing-and-reading-objects.md#autocad_trim_extend) | Change | TRIM, EXTEND | | Trim: give a point on the part to cut away. Extend: both ends when you give no point. Edges count as they are drawn. A cut circle becomes an arc |
| [`autocad_fillet_chamfer`](tools/editing-and-reading-objects.md#autocad_fillet_chamfer) | Change | FILLET, CHAMFER | | Two lines, a line and an arc, two arcs, the ends of open polylines, or the corners of one polyline. Radius 0 is a sharp corner. A chamfer to an arc is measured along the arc ([D-144](DECISIONS.md)) |
| [`autocad_break_curve`](tools/editing-and-reading-objects.md#autocad_break_curve) | Change | BREAK | | At one point, or takes out the part between two |
| [`autocad_join_curves`](tools/editing-and-reading-objects.md#autocad_join_curves) | Change | JOIN | | `gap` closes small gaps; the first object gives its layer and look |
| [`autocad_explode`](tools/editing-and-reading-objects.md#autocad_explode) | Change | EXPLODE | | A block with attributes needs `allow_attribute_loss=true` |
| [`autocad_delete_entities`](tools/editing-and-reading-objects.md#autocad_delete_entities) | Change | ERASE | | Two calls with `confirm=true`. See [Erasing and merging](#erasing-and-merging-take-two-calls) |
| [`autocad_modify_entity`](tools/editing-and-reading-objects.md#autocad_modify_entity) | Change | PROPERTIES | | Also sets lineweight (0.25, 0.35 ... mm, or ByLayer, ByBlock, Default) and transparency (0 to 90) ([D-79](DECISIONS.md)). `failed` is what AutoCAD refused, with the reason; `skipped` is only a property that kind of object does not have ([D-183](DECISIONS.md)) |
| [`autocad_match_properties`](tools/editing-and-reading-objects.md#autocad_match_properties) | Change | MATCHPROP | | Text and dimension style only when you name them. Before and after for each object |
| [`autocad_edit_vertex`](tools/editing-and-reading-objects.md#autocad_edit_vertex) | Change | (a polyline's grips) | | Moves, adds or removes a vertex; bulges are kept |
| [`autocad_edit_spline`](tools/editing-and-reading-objects.md#autocad_edit_spline) | Change | SPLINEDIT, Fit data | does it | Fit points are numbered from 0, as `autocad_get_entity` lists them. The points are read back; if they do not match, nothing is changed ([D-97](DECISIONS.md)) |
| [`autocad_group`](tools/editing-and-reading-objects.md#autocad_group) | Change | GROUP, UNGROUP | | Makes a named group, adds or removes objects, or ungroups (the objects stay) |
| [`autocad_list_groups`](tools/editing-and-reading-objects.md#autocad_list_groups) | Read | GROUP | | Unnamed groups are listed too |
| [`autocad_draw_order`](tools/editing-and-reading-objects.md#autocad_draw_order) | Change | DRAWORDER | | Front, back, or above or under one object |
| [`autocad_overkill`](tools/editing-and-reading-objects.md#autocad_overkill) | Change | OVERKILL | | Two calls with a `plan_id`. Polylines are never broken. See [Erasing and merging](#erasing-and-merging-take-two-calls) ([D-84](DECISIONS.md)) |
| [`autocad_tidy_entities`](tools/editing-and-reading-objects.md#autocad_tidy_entities) | Change | SETBYLAYER, FLATTEN and more | | `dry_run` is **on** unless you turn it off. Also `flatten_z` (both ends of a line; the rest is in `not_flattened`), `zero_thickness`, `off_layer_0`, `delete_empty`. More in [09 §5](09-sheets-and-coordinates.md#5-an-ifc-or-revit-export-into-a-shop-drawing) |
| [`autocad_hyperlinks`](tools/editing-and-reading-objects.md#autocad_hyperlinks) | Change | HYPERLINK | | One link for each object: a file, a data sheet, a web page or a named view ([D-111](DECISIONS.md)) |
| [`autocad_list_hyperlinks`](tools/editing-and-reading-objects.md#autocad_list_hyperlinks) | Read | HYPERLINK | | Finds links by the extended data AutoCAD keeps them in (PE_URL) |
| [`autocad_list_entities`](tools/editing-and-reading-objects.md#autocad_list_entities) | Read | QSELECT | faster, 1.8.0 | `polyline2d` and `polyline3d` are two types ([D-179](DECISIONS.md)); a class name from an answer works too ([D-185](DECISIONS.md)). `summary_only` counts, `compact` gives one line each, and an answer is never longer than the chat can read ([D-114](DECISIONS.md), [D-168](DECISIONS.md)). The plug-in does the counting |
| [`autocad_get_entity`](tools/editing-and-reading-objects.md#autocad_get_entity) | Read | LIST | | A leader's points, and the text attached to it ([D-168](DECISIONS.md)) |
| [`autocad_polyline_info`](tools/editing-and-reading-objects.md#autocad_polyline_info) | Read | LIST | | An arc's centre, radius and sweep, and the centroid of a closed shape |
| [`autocad_select_connected`](tools/editing-and-reading-objects.md#autocad_select_connected) | Read | (Express Tools' fast select) | | A whole run joined end to end: handles, total length and open ends |
| [`autocad_get_extents`](tools/editing-and-reading-objects.md#autocad_get_extents) | Read | (EXTMIN, EXTMAX) | faster, 1.8.0 | Measured from the objects in model space. With an older plug-in the whole drawing's box is the one AutoCAD has stored, and a note says so ([D-114](DECISIONS.md), [D-168](DECISIONS.md)) |
| [`autocad_measure`](tools/editing-and-reading-objects.md#autocad_measure) | Read | DIST, AREA | faster | A circle, an ellipse and a spline add no length, and the answer says how many there were ([D-134](DECISIONS.md), [D-185](DECISIONS.md)) |
| [`autocad_total_length`](tools/editing-and-reading-objects.md#autocad_total_length) | Read | (a take-off) | faster | Measures splines and ellipses too, for each layer or type, and the area of closed shapes ([D-134](DECISIONS.md)) |

**The everyday 2D edits** (trim, fillet, lengthen, break, join, stretch and so on) are worked out in Python and
written back over COM by setting the object's own points, so nothing is typed ([D-78](DECISIONS.md),
[D-79](DECISIONS.md)). They work in plan, on flat lines, arcs, circles and polylines. Each call is one undo step, and
an object on a locked layer is refused before anything is written. Their limits:
[05 §29](05-known-limits.md#29-the-everyday-2d-edits-have-their-own-limits). Seen working in AutoCAD 2027
([NEEDS-CHECKING](NEEDS-CHECKING.md), group AA).

### Erasing and merging take two calls

| Tool | First call | Second call |
|---|---|---|
| `autocad_delete_entities` by handle | Says what would go | `confirm=true` |
| `autocad_delete_entities` by a rule (`layer`, `entity_type`, `text`, `block_name`; in the space on screen unless `space` says another) | Counts what fits | `confirm=true` and that number as `expected_count`. Nothing is erased when the count has changed ([D-174](DECISIONS.md)) |
| `autocad_overkill` | Lists by handle what would go and why, with a `plan_id` | `confirm=true` and that `plan_id`. Nothing is erased when the drawing has changed ([D-84](DECISIONS.md)) |
| `autocad_delete_layer`, `autocad_merge_layers`, `autocad_manage_xref` (detach, bind, insert) | Says what would happen | `confirm=true` |

OVERKILL looks at doubled and overlapping lines, arcs and circles, lines of no length, copies of polylines, and loose
lines lying on a polyline. Overlaps on a polyline are listed under `left` and stay.

## Text, labels and tables

| Tool | Level | AutoCAD command | Plug-in | Worth knowing |
|---|---|---|---|---|
| [`autocad_add_text`](tools/text-labels-and-tables.md#autocad_add_text) | Change | TEXT | part | `annotative` needs the plug-in. Other alignments than left are in `autocad_batch_draw` (`align`) |
| [`autocad_add_mtext`](tools/text-labels-and-tables.md#autocad_add_mtext) | Change | MTEXT | part | `annotative` needs the plug-in |
| [`autocad_add_label`](tools/text-labels-and-tables.md#autocad_add_label) | Change | (MTEXT and LEADER, or MLEADER) | | The tool for every label. See [Labels](#labels) |
| [`autocad_batch_labels`](tools/text-labels-and-tables.md#autocad_batch_labels) | Change | (the same, many at once) | | One call and one undo step for a whole column. See [Labels](#labels) |
| [`autocad_add_multileader`](tools/text-labels-and-tables.md#autocad_add_multileader) | Change | MLEADER | part | One note with as many arrows as it needs; text or a block. `annotative` needs the plug-in |
| [`autocad_add_field_label`](tools/text-labels-and-tables.md#autocad_add_field_label) | Change | FIELD | | A live length or area; several objects give their sum. `factor` turns mm into m |
| [`autocad_find_text`](tools/text-labels-and-tables.md#autocad_find_text) | Read | FIND | faster | Any part, a wildcard or a regular expression, on one layer or all. `in_blocks` also reads text drawn inside blocks. The answer says what was not searched ([D-134](DECISIONS.md), [D-168](DECISIONS.md), [D-185](DECISIONS.md)) |
| [`autocad_find_replace_text`](tools/text-labels-and-tables.md#autocad_find_replace_text) | Change | FIND | | Matches the words you see and keeps every format code; what it had to leave is in `not_replaced` ([D-182](DECISIONS.md)). Text inside block definitions only with `in_blocks=true`; the answer says whether it was searched ([D-173](DECISIONS.md)) |
| [`autocad_text_clean`](tools/text-labels-and-tables.md#autocad_text_clean) | Change | (removes MText formatting) | | On the handles you give, or all MText on one layer |
| [`autocad_align_text`](tools/text-labels-and-tables.md#autocad_align_text) | Change | TEXTALIGN | | The first object stays put; or spaces them evenly |
| [`autocad_count_text`](tools/text-labels-and-tables.md#autocad_count_text) | Read | (a take-off) | faster | `source`, `tag` and `pattern` choose what is counted; `sum_numeric` adds the numbers up; `not_counted` says what was left out ([D-134](DECISIONS.md)) |
| [`autocad_label_segment_lengths`](tools/text-labels-and-tables.md#autocad_label_segment_lengths) | Change | (TEXT) | | `split_at_layer` splits a run where another layer crosses it. Written in the space the line is in |
| [`autocad_number_tags`](tools/text-labels-and-tables.md#autocad_number_tags) | Change | TCOUNT (Express Tools) | | A block's attribute (`tag`), a text, or new text; in rows, columns or along a path |
| [`autocad_add_table`](tools/text-labels-and-tables.md#autocad_add_table) | Change | TABLE | | Text in the vertical middle of each cell. `column_alignments`, `horizontal_margin`, `vertical_margin`, `text_height` and `text_style` in the same call ([D-171](DECISIONS.md)). Gives the real `extents`, `width` and `height`, and `grew` when rows grew for wrapped text ([D-157](DECISIONS.md)) |
| [`autocad_set_table_cells`](tools/text-labels-and-tables.md#autocad_set_table_cells) | Change | TABLEDIT | | By address (`B3`) or row and column, counted from 1 with the title and heading rows. `grow` adds rows or columns. Linked and locked cells are left alone and listed |
| [`autocad_table_from_excel`](tools/text-labels-and-tables.md#autocad_table_from_excel) | Change | DATALINK | part | A real Data Link needs the plug-in; without one the table is filled and the answer says `linked: false` and why. A cell Excel only shows as a date or a percent is listed, not written ([D-83](DECISIONS.md)) |
| [`autocad_update_table_links`](tools/text-labels-and-tables.md#autocad_update_table_links) | Change | DATALINKUPDATE | does it | Every linked table, or the ones you name. Keeps the table's own formatting, not Excel's |
| [`autocad_create_styles`](tools/text-labels-and-tables.md#autocad_create_styles) | Change | STYLE, DIMSTYLE, MLEADERSTYLE, TABLESTYLE | part | Text and dimension styles over COM, with raw `DIM...` variables if you need them. Multileader styles (the TLD label unless you say otherwise) and table styles by the plug-in ([D-104](DECISIONS.md)). No plot style tables ([D-105](DECISIONS.md)) |
| [`autocad_list_styles`](tools/text-labels-and-tables.md#autocad_list_styles) | Read | STYLE, DIMSTYLE, LINETYPE | | Text styles, dimension styles and loaded linetypes |
| [`autocad_annotation_scales`](tools/text-labels-and-tables.md#autocad_annotation_scales) | Change | OBJECTSCALE | does it | A 1:N scale the drawing lacks can be added to its list with `add_missing_to_drawing` ([D-81](DECISIONS.md)) |
| [`autocad_list_annotation_scales`](tools/text-labels-and-tables.md#autocad_list_annotation_scales) | Read | OBJECTSCALE | does it | Each object's paper height too. Without the plug-in only the current scale (CANNOSCALE) comes back |

### Labels

`autocad_add_label` puts a label on something: MText and a leader with an arrow. Use it for every label.

| Option | What you get |
|---|---|
| `kind="leader"` (default) | The TLD label style (from the owner's own routine, `TextLeader_V4.lsp`): MText and a LEADER on the text's layer. The leader ends under the text between its first and second line, as wide as the text plus `extension` x text height on each side |
| `shape="L"` or `"angled"` | A square leg from the arrow, or straight to the near end of the text. Use `angled` for a column of labels |
| `kind="mleader"` | One MULTILEADER with the text in it |
| `text_align="right"` | Hangs the text from its top right corner, for a tidy column left of a detail |

**The arrow size** comes from DIMSCALE, because a leader made over COM ignores an override. The dimensions of
`autocad_add_dimension` get DIMSCALE in the same way.

**A leader too short for its arrow.** AutoCAD draws no arrowhead when the first segment is under about twice the arrow
size. Heron then makes the leader straight, or gives it a longer slanted first segment, and leaves the text where it is
(`leader_adjusted`). `no_arrow` says when neither fits. With an annotative dimension style the check does not use the
annotation scale, and `arrow_note` says so ([D-171](DECISIONS.md)).

**A whole column in one call.** `autocad_batch_labels` takes shared settings (`height`, `shape`, here `angled` by
default, `text_align`, `kind`, `layer` and more) that each label can override. A bad label stops the batch with its
number, and nothing is drawn. `arrow_scale` sets the arrow for this view (25 for 1:25) without touching DIMSCALE, so
one sheet can hold a 1:10 and a 1:25 view. Leaders that cross each other are listed in `crossing`, and labels that will
show no arrow in `no_arrow_labels`.

## Dimensions

| Tool | Level | AutoCAD command | Plug-in | Worth knowing |
|---|---|---|---|---|
| [`autocad_add_dimension`](tools/dimensions.md#autocad_add_dimension) | Change | DIMLINEAR, DIMALIGNED, DIMRADIUS, DIMDIAMETER, DIMANGULAR | part | Takes the drawing's DIMSCALE. An annotative one takes the annotation scale instead, and needs the plug-in ([D-81](DECISIONS.md)) |
| [`autocad_dimension_run`](tools/dimensions.md#autocad_dimension_run) | Change | QDIM, DIMCONTINUE, DIMBASELINE, DIMORDINATE | part | `chain`, `baseline`, `overall` or `ordinate`; horizontal, vertical or aligned. The points are sorted first. Gives its own arithmetic beside AutoCAD's measurement. `dim_style` draws the run at that style's scale ([D-80](DECISIONS.md)) |
| [`autocad_space_dimensions`](tools/dimensions.md#autocad_space_dimensions) | Change | DIMSPACE | does it | Only the dimension lines move. 0 lines them up |
| [`autocad_break_dimensions`](tools/dimensions.md#autocad_break_dimensions) | Change | DIMBREAK | | Typed, since no API has a call for it. `remove` takes the breaks off |
| [`autocad_add_centre_marks`](tools/dimensions.md#autocad_add_centre_marks) | Change | CENTERMARK | | Drawn as lines on the layer you ask for; `extend` makes full centre lines |

## Blocks, attributes and references

| Tool | Level | AutoCAD command | Plug-in | Worth knowing |
|---|---|---|---|---|
| [`autocad_make_block`](tools/blocks-attributes-and-references.md#autocad_make_block) | Change | BLOCK | | One insert goes where the objects were; `keep_originals=true` only defines the block. See [Blocks from parts](#blocks-from-parts) |
| [`autocad_insert_block`](tools/blocks-attributes-and-references.md#autocad_insert_block) | Change | INSERT | | A block in the drawing, or the full path of a .dwg |
| [`autocad_list_blocks`](tools/blocks-attributes-and-references.md#autocad_list_blocks) | Read | INSERT, BCOUNT | faster | Lists xrefs with their paths too. `contents` says what a block is made of: its parts by type, layer, colour and material, and the blocks inside it ([D-127](DECISIONS.md), [D-173](DECISIONS.md)) |
| [`autocad_count_blocks`](tools/blocks-attributes-and-references.md#autocad_count_blocks) | Read | BCOUNT (Express Tools) | faster | By real name, dynamic blocks too; by layer, visibility state or property; `include_nested` ([D-127](DECISIONS.md)) |
| [`autocad_place_along`](tools/blocks-attributes-and-references.md#autocad_place_along) | Change | (DIVIDE with a block, centred) | | `spacing` with equal ends, or `count`; `align` turns each block. In the space the run is in |
| [`autocad_place_from_csv`](tools/blocks-attributes-and-references.md#autocad_place_from_csv) | Change | (a set-out list) | | Columns x and y, and rotation and block if you have them; every other column fills an attribute |
| [`autocad_set_attributes`](tools/blocks-attributes-and-references.md#autocad_set_attributes) | Change | ATTEDIT | faster | The same values for all, or `rows` or `csv_path` matched by `key` (a tag, or `layout`). With the plug-in it is all or none ([D-138](DECISIONS.md), [D-148](DECISIONS.md)) |
| [`autocad_extract_attributes`](tools/blocks-attributes-and-references.md#autocad_extract_attributes) | Read | DATAEXTRACTION | faster | JSON or CSV rows, for a schedule ([D-138](DECISIONS.md)) |
| [`autocad_sync_attributes`](tools/blocks-attributes-and-references.md#autocad_sync_attributes) | Change | ATTSYNC | does it | `add_attributes` adds definitions to the block first; `nested=true` also syncs inserts inside other blocks. Values are kept by tag, new tags get their default, lost ones go |
| [`autocad_export_attribute_sheet`](tools/blocks-attributes-and-references.md#autocad_export_attribute_sheet) | Publish | ATTOUT (Express Tools), as `.xlsx` | faster | One row for each block, one column for each tag, the handle first, with an "As exported" copy. Never over an earlier file ([D-69](DECISIONS.md), [D-138](DECISIONS.md)) |
| [`autocad_apply_attribute_sheet`](tools/blocks-attributes-and-references.md#autocad_apply_attribute_sheet) | Change | ATTIN (Express Tools), from `.xlsx` or `.csv` | faster | Writes only the cells you changed. A blank changes nothing; a cell changed in both places is a conflict, and is listed. With the plug-in it is all or none, so one cell AutoCAD will not take refuses the sheet ([D-69](DECISIONS.md), [D-148](DECISIONS.md)) |
| [`autocad_get_dynamic_properties`](tools/blocks-attributes-and-references.md#autocad_get_dynamic_properties) | Read | PROPERTIES | | Value, allowed choices, read only or not |
| [`autocad_set_dynamic_properties`](tools/blocks-attributes-and-references.md#autocad_set_dynamic_properties) | Change | PROPERTIES | | Visibility, size, distance and flip, each checked for its type; what failed is listed |
| [`autocad_attach_xref`](tools/blocks-attributes-and-references.md#autocad_attach_xref) | Change | XATTACH | | `overlay` for a background you only trace over. A name already in the drawing is refused |
| [`autocad_manage_xref`](tools/blocks-attributes-and-references.md#autocad_manage_xref) | Change | XREF, XBIND | | `reload`, `unload`, `detach`, `bind` (names kept apart, `NAME$0$...`) or `insert` (names merged). Detach and both binds need `confirm=true` |
| [`autocad_xref_tree`](tools/blocks-attributes-and-references.md#autocad_xref_tree) | Read | XREF | | Nested xrefs too, 8 levels deep, with the saved path and `loaded`, `unloaded` or `not found`; `broken` lists the ones that lead nowhere |
| [`autocad_attach_underlay`](tools/blocks-attributes-and-references.md#autocad_attach_underlay) | Change | IMAGEATTACH, PDFATTACH, DWFATTACH, DGNATTACH | part | Images over COM; PDF, DWF and DGN need the plug-in. `page` is the PDF page, the DWF sheet or the DGN model; `width` sizes an image in drawing units ([D-84](DECISIONS.md)) |
| [`autocad_clip_reference`](tools/blocks-attributes-and-references.md#autocad_clip_reference) | Change | XCLIP, IMAGECLIP, PDFCLIP | part | Images over COM; an xref, a block or an underlay needs the plug-in. Two corners or a closed polyline; `remove=true` takes the clip off |
| [`autocad_import_from_drawing`](tools/blocks-attributes-and-references.md#autocad_import_from_drawing) | Change | DesignCenter (ADCENTER) | | From a closed drawing: blocks, layers, linetypes, text and dimension styles. A name you already have is skipped |
| [`autocad_copy_from_drawing`](tools/blocks-attributes-and-references.md#autocad_copy_from_drawing) | Change | COPYBASE, PASTECLIP | | Between two **open** drawings, by handle, from `base_point` to `to_point`. What came along is in `brought_in`; a name you already have stays yours (`already_here`). Neither drawing is switched ([D-83](DECISIONS.md)) |
| [`autocad_break_at_blocks`](tools/blocks-attributes-and-references.md#autocad_break_at_blocks) | Change | (BREAK at every symbol) | | Arcs are cut too and keep their centre and radius; a closed polyline cut once becomes one open run ([D-97](DECISIONS.md)). Only in the block's own space; what cannot be cut stays whole and is in `skipped` ([D-182](DECISIONS.md)) |

### Blocks from parts

`autocad_make_block` turns drawn objects into a named block and puts one insert in their place. Use it for every
separate part: a fitting, an elbow, a clamp, a plate, an anchor. Pipes and long runs can stay lines.

- The insert goes where the objects are, in model space or on their sheet. Objects from two spaces, or on a locked
  layer, are refused before anything is made ([D-182](DECISIONS.md)).
- More copies: `autocad_insert_block`. A mirrored copy: `autocad_mirror_entities` on the insert.
- `attributes` adds attribute definitions (ATTDEF): tag, prompt, default, position, height, and the flags `invisible`,
  `constant` (needs a default) and `preset` ([D-82](DECISIONS.md)).

## Layers and linetypes

| Tool | Level | AutoCAD command | Plug-in | Worth knowing |
|---|---|---|---|---|
| [`autocad_create_layer`](tools/layers-and-linetypes.md#autocad_create_layer) | Change | LAYER | | Updates a layer that is there already. `material` sets its render material ([D-173](DECISIONS.md)) |
| [`autocad_delete_layer`](tools/layers-and-linetypes.md#autocad_delete_layer) | Change | LAYDEL | faster | Needs `confirm=true`. The name is never read as a wildcard. A layer that is locked, or used inside a block, is refused before anything is erased, and the preview says so ([D-183](DECISIONS.md)) |
| [`autocad_list_layers`](tools/layers-and-linetypes.md#autocad_list_layers) | Read | LAYER | part | A `name` filter, and each layer's material ([D-173](DECISIONS.md)). The saved layer states need the plug-in |
| [`autocad_set_current_layer`](tools/layers-and-linetypes.md#autocad_set_current_layer) | Change | CLAYER | | Makes the layer when it is not there |
| [`autocad_set_layer_state`](tools/layers-and-linetypes.md#autocad_set_layer_state) | Change | LAYON, LAYFRZ, LAYLCK | | One name or a wildcard. What AutoCAD refused is listed for each layer and state, with the reason |
| [`autocad_layer_states`](tools/layers-and-linetypes.md#autocad_layer_states) | Change | LAYERSTATE | does it | You choose what it remembers. A restore gives every layer it changed in `before_after` ([D-81](DECISIONS.md)) |
| [`autocad_isolate_layers`](tools/layers-and-linetypes.md#autocad_isolate_layers) | Change | LAYISO, LAYUNISO | does it | Every other layer `off`, `freeze` or `lock`. The layers before the first isolate are kept as the state HERON-ISOLATE; `unisolate` puts them back, the current layer too |
| [`autocad_merge_layers`](tools/layers-and-linetypes.md#autocad_merge_layers) | Change | LAYMRG | faster | Model space, sheets, block definitions and attributes. Needs `confirm=true`. An old layer goes only when nothing is left on it. With the plug-in every object moves or nothing changes ([D-147](DECISIONS.md)) |
| [`autocad_remap_layers`](tools/layers-and-linetypes.md#autocad_remap_layers) | Change | LAYTRANS | | `dry_run` is **on** unless you turn it off. See [An import into a shop drawing](#an-import-into-a-shop-drawing) |
| [`autocad_layer_standard`](tools/layers-and-linetypes.md#autocad_layer_standard) | Read | (Heron's own) | | The office layer standard: `template`, `import`, `show` or `remove`. Needs no AutoCAD. See [The office layer standard](#the-office-layer-standard) |
| [`autocad_create_linetype`](tools/layers-and-linetypes.md#autocad_create_linetype) | Publish | LINETYPE (writes `NAME.lin`) | | A dash pattern, or a service line with its name in it (`---- CHWS ----`), and loads it. See [Pattern and linetype files](#pattern-and-linetype-files) |

### An import into a shop drawing

`autocad_remap_layers` puts an import's objects on proper layers; `autocad_tidy_entities` clears their overrides. Both
have `dry_run=true` as their default: read the counts, then run them. The whole job is in
[09 §5](09-sheets-and-coordinates.md#5-an-ifc-or-revit-export-into-a-shop-drawing).

- **A rule** matches on `name_like` (the layer **or** the block name), `source_layer`, `block_name`, `entity_type`,
  `source_color` or `text_contains`. Its target layer is made with its colour, linetype, lineweight, description and
  plot setting. `keep: true` instead of a target `layer` leaves what it matches where it is.
- **Where the rules come from:** typed in, `rules_path` (an office standard written as rules), `preset="ifc"` (a
  starting point), or `layer_standard`.
- **`layer_standard`** (`office`, `example`, or a `.csv` or `.json`) keeps objects on its own layers, and on those its
  pattern rows cover, gives those layers their settings, and moves the old names each row `replaces`. `office` with
  none loaded is refused ([D-120](DECISIONS.md)).

### The office layer standard

`autocad_layer_standard` needs no AutoCAD and never touches a drawing ([D-120](DECISIONS.md)):

1. `template` puts an empty CSV in `%LOCALAPPDATA%\Heron\autocad\standards\`, with the columns layer, color, linetype,
   lineweight, plot, description, replaces and required.
2. Fill it, one row for each layer.
3. `import` loads it as the office standard. With any problem nothing is imported, and each one is named with its row.

`show` says which standard `office` means and what it holds, or reads a CSV you name without importing it. `remove`
unloads it. Until one is loaded, `office` is the generic MEP example that comes with Heron.

## Sheets and printing

| Tool | Level | AutoCAD command | Plug-in | Worth knowing |
|---|---|---|---|---|
| [`autocad_create_layout`](tools/sheets-and-printing.md#autocad_create_layout) | Change | LAYOUT | or COM | Returns the frame, the space to draw in and the corner for the title block. `copy_from` brings everything on the sheet with its page setup; the copy goes last, or `after` a sheet or at a `position` ([D-90](DECISIONS.md), [D-166](DECISIONS.md)). `made_by` says which way it was made |
| [`autocad_add_viewport`](tools/sheets-and-printing.md#autocad_add_viewport) | Change | MVIEW | or COM | Leave the scale out to get the largest standard one that fits. `twist` or `align_to_ucs` for a turned plan. `clip_outline` and `clip_handle` need the plug-in. `annotation_scale` is `match` unless you say otherwise ([D-90](DECISIONS.md)) |
| [`autocad_change_viewport`](tools/sheets-and-printing.md#autocad_change_viewport) | Change | MVIEW, ZOOM XP, VPCLIP's frame | does it, 1.11.0 | By handle. A new size keeps the scale. Read back after the change ([D-166](DECISIONS.md)) |
| [`autocad_manage_layouts`](tools/sheets-and-printing.md#autocad_manage_layouts) | Change | LAYOUT | | Order, renumber and rename; or copy objects of one sheet to the others |
| [`autocad_list_layouts`](tools/sheets-and-printing.md#autocad_list_layouts) | Read | LAYOUT | | To open a sheet on screen use `autocad_show(layout=...)` |
| [`autocad_page_setup`](tools/sheets-and-printing.md#autocad_page_setup) | Change | PAGESETUP | | One sheet or `all_layouts`: plotter, paper, `plot_area`, scale, plot style table (`monochrome.ctb`), lineweights. Only what you give is written. If AutoCAD refuses a step, every sheet is put back ([D-166](DECISIONS.md)) |
| [`autocad_place_title_block`](tools/sheets-and-printing.md#autocad_place_title_block) | Change | INSERT | | ISO 5457 bottom right unless you say otherwise. `per_layout_attributes` fills each sheet's own values. `replace_existing` is refused before anything changes when the old one is on a locked layer |
| [`autocad_sheet_set`](tools/sheets-and-printing.md#autocad_sheet_set) | Change | (a drawing list into sheets) | or COM | For each row (number, title, scale, view) a layout, a viewport and a filled title block. The whole list is checked first and is one undo step; `template_layout` copies a sheet for each ([D-90](DECISIONS.md)) |
| [`autocad_publish_pdf`](tools/sheets-and-printing.md#autocad_publish_pdf) | Publish | PUBLISH | does it | One PDF in tab order, from the drawing **as last saved**. See [A PDF of several sheets](#a-pdf-of-several-sheets) |
| [`autocad_save_view`](tools/sheets-and-printing.md#autocad_save_view) | Change | VIEW | part | Two corners, or the objects' own extents with `pad`; `from_screen=true` keeps the view on screen, a 3D angle too. A camera view or a turned one needs plug-in 1.11.0 ([D-210](DECISIONS.md)) |
| [`autocad_list_views`](tools/sheets-and-printing.md#autocad_list_views) | Read | VIEW | | Centre, size and both corners |

A sheet from nothing is four calls, or one `autocad_sequence`: [09 §3](09-sheets-and-coordinates.md#3-laying-out-a-sheet).
One saved view can serve a plot, a viewport and a measurement:
[09 §2](09-sheets-and-coordinates.md#2-one-location-used-everywhere).

### A PDF of several sheets

`autocad_publish_pdf` makes one PDF, each sheet with its own page setup ([D-41](DECISIONS.md)).

- **Save first.** It publishes the drawing as last saved.
- **`layouts`** picks sheets; `include_model` adds the Model tab. That page can miss what was drawn last, and the answer then
  warns ([#486](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/486)).
- **`folder` or `drawings`** publishes several drawings. One with unsaved changes or a missing xref stops them all
  ([D-91](DECISIONS.md)).
- **`overwrite=true`** does not replace the PDF in v1.10.0 or older: use a new file name. Since 1.11.0 the
  new PDF is made and checked first, so a failure leaves the old one ([D-167](DECISIONS.md)).

More: [05 §20](05-known-limits.md#20-the-tools-from-the-adn-devtech-study-have-their-own-limits).

## 3D, lights and rendering set-up

| Tool | Level | AutoCAD command | Plug-in | Worth knowing |
|---|---|---|---|---|
| [`autocad_add_solid`](tools/3d-lights-and-rendering-set-up.md#autocad_add_solid) | Change | BOX, WEDGE, CYLINDER, CONE, SPHERE, TORUS | | Placed by the centre of its **base**, not of its box. Oval shapes take the **whole** sizes, not the half axes |
| [`autocad_add_pyramid`](tools/3d-lights-and-rendering-set-up.md#autocad_add_pyramid) | Change | PYRAMID | does it | 3 to 32 sides, a point or a flat top; one side faces the front ([D-112](DECISIONS.md)) |
| [`autocad_add_polysolid`](tools/3d-lights-and-rendering-set-up.md#autocad_add_polysolid) | Change | POLYSOLID | does it | Along a flat path, which is kept: centred, left, right, inside or outside ([D-112](DECISIONS.md)) |
| [`autocad_add_surface`](tools/3d-lights-and-rendering-set-up.md#autocad_add_surface) | Change | PLANESURF, SURFNETWORK | does it | From closed outlines, regions or two corners; or through u and v curves. The curves are kept |
| [`autocad_add_mesh`](tools/3d-lights-and-rendering-set-up.md#autocad_add_mesh) | Change | MESH, MESHSMOOTH | does it | Seven basic shapes placed by the centre of the base, smoothness 0 to 4; or a mesh made from a solid, surface or region, which is kept |
| [`autocad_extrude_profile`](tools/3d-lights-and-rendering-set-up.md#autocad_extrude_profile) | Change | EXTRUDE, REVOLVE, SWEEP | | The region made on the way is cleaned up |
| [`autocad_loft`](tools/3d-lights-and-rendering-set-up.md#autocad_loft) | Change | LOFT | does it | Closed outlines in order, with guides or a path, `ruled` or `closed`. `surface=true` makes a surface, and then the outlines may be open. The outlines are kept |
| [`autocad_solid_boolean`](tools/3d-lights-and-rendering-set-up.md#autocad_solid_boolean) | Change | UNION, SUBTRACT, INTERSECT | | The other solids are **used up**, as in AutoCAD. Every handle is checked first |
| [`autocad_shell_solid`](tools/3d-lights-and-rendering-set-up.md#autocad_shell_solid) | Change | SOLIDEDIT, Shell | does it | Inwards unless `outward`; `remove_faces="top"` makes a tank |
| [`autocad_slice_solid`](tools/3d-lights-and-rendering-set-up.md#autocad_slice_solid) | Change | SLICE | | "Horizontally at 1500": Heron works out the three points AutoCAD wants |
| [`autocad_section_plane`](tools/3d-lights-and-rendering-set-up.md#autocad_section_plane) | Change | SECTIONPLANE | does it | Two points for an upright cut, three for any plane; `look_towards` picks the side, `insert_at` the place of the 2D section. `jogged` follows a section line with corners. `large_cut_area` gives big cut faces a pattern ([D-95](DECISIONS.md), [D-152](DECISIONS.md), [D-160](DECISIONS.md)) |
| [`autocad_fillet_solid_edges`](tools/3d-lights-and-rendering-set-up.md#autocad_fillet_solid_edges) | Change | FILLETEDGE | does it | Edges by a word or a number, see [Edges and faces](#edges-and-faces-by-a-word-or-a-number) |
| [`autocad_chamfer_solid_edges`](tools/3d-lights-and-rendering-set-up.md#autocad_chamfer_solid_edges) | Change | CHAMFEREDGE | does it | The edges of one face, all or named, by one or two distances |
| [`autocad_edit_solid_faces`](tools/3d-lights-and-rendering-set-up.md#autocad_edit_solid_faces) | Change | SOLIDEDIT, Face | does it | Offset, taper, move or delete; the volume before and after ([D-113](DECISIONS.md)) |
| [`autocad_press_pull_faces`](tools/3d-lights-and-rendering-set-up.md#autocad_press_pull_faces) | Change | PRESSPULL | does it | Flat faces, with a taper if you want one |
| [`autocad_imprint_solid`](tools/3d-lights-and-rendering-set-up.md#autocad_imprint_solid) | Change | IMPRINT | does it | The objects are kept; the faces are counted again after it |
| [`autocad_separate_solid`](tools/3d-lights-and-rendering-set-up.md#autocad_separate_solid) | Change | SOLIDEDIT, Separate | does it | For a solid made of pieces that do not touch |
| [`autocad_thicken_surface`](tools/3d-lights-and-rendering-set-up.md#autocad_thicken_surface) | Change | THICKEN | does it | The surface is kept |
| [`autocad_transform_3d`](tools/3d-lights-and-rendering-set-up.md#autocad_transform_3d) | Change | 3DMOVE, 3DROTATE, MIRROR3D, 3DARRAY | | The flat editing tools only turn about Z |
| [`autocad_draw_3d_path`](tools/3d-lights-and-rendering-set-up.md#autocad_draw_3d_path) | Change | 3DPOLY, HELIX | | One 3D polyline, or a helix |
| [`autocad_list_solid_faces_and_edges`](tools/3d-lights-and-rendering-set-up.md#autocad_list_solid_faces_and_edges) | Read | (LIST for a solid) | does it | Numbers each face and edge. The numbers hold only until the solid changes |
| [`autocad_solid_properties`](tools/3d-lights-and-rendering-set-up.md#autocad_solid_properties) | Read | MASSPROP | | Give a density and it gives a weight |
| [`autocad_check_interference`](tools/3d-lights-and-rendering-set-up.md#autocad_check_interference) | Change | INTERFERE | | The clash check: the biggest overlap first; `create_solids` draws the overlaps. Needs Changes even to report, because AutoCAD measures an overlap as a real solid |
| [`autocad_flatten_views`](tools/3d-lights-and-rendering-set-up.md#autocad_flatten_views) | Change | FLATSHOT, SOLPROF | does it | Any of the six square views, one block for each, set out in third or first angle. `join` lets a part hide what is behind it; `hidden_lines` draws those dashed on the layer HIDDEN ([D-95](DECISIONS.md), [D-152](DECISIONS.md)). The model is not touched |
| [`autocad_set_3d_view`](tools/3d-lights-and-rendering-set-up.md#autocad_set_3d_view) | View | -VIEW, VSCURRENT | part | The plug-in reads the visual style back (`visual_style_found`), and a difference is a warning ([D-31](DECISIONS.md), [D-35](DECISIONS.md), [D-86](DECISIONS.md)) |
| [`autocad_add_camera_view`](tools/3d-lights-and-rendering-set-up.md#autocad_add_camera_view) | Change | CAMERA | does it | Eye, target and lens (24 mm inside a room). A saved perspective view, never DVIEW |
| [`autocad_add_light`](tools/3d-lights-and-rendering-set-up.md#autocad_add_light) | Change | LIGHT | does it | Photometric: lumens or candela, Kelvin, a spot's cones in degrees, or a maker's IES file ([D-42](DECISIONS.md)) |
| [`autocad_change_light`](tools/3d-lights-and-rendering-set-up.md#autocad_change_light) | Change | LIGHTLIST | does it, 1.11.0 | By name or handle: brightness, Kelvin, filter colour, aim, place, shadows. Before and after for each value ([D-169](DECISIONS.md)) |
| [`autocad_list_lights`](tools/3d-lights-and-rendering-set-up.md#autocad_list_lights) | Read | LIGHTLIST | does it | Lights inside blocks too, and where each one aims. Also the sun, default lighting, LIGHTINGUNITS and the exposure, and why a render may be dark |
| [`autocad_switch_lights`](tools/3d-lights-and-rendering-set-up.md#autocad_switch_lights) | Change | LIGHTLIST, SUNSTATUS, DEFAULTLIGHTING | part | Lights by name or handle need the plug-in. One unknown name switches nothing |
| [`autocad_set_sun`](tools/3d-lights-and-rendering-set-up.md#autocad_set_sun) | Change | SUNPROPERTIES | part | The place (LATITUDE, LONGITUDE, TIMEZONE) over COM; the date and time by the plug-in. Read back with the sun's azimuth and altitude ([D-169](DECISIONS.md)). A date AutoCAD refuses puts the place back ([D-183](DECISIONS.md)) |
| [`autocad_set_render_exposure`](tools/3d-lights-and-rendering-set-up.md#autocad_set_render_exposure) | Change | RENDEREXPOSURE | | EV from -6 to 21, lower is brighter, and the white balance in Kelvin (EXPVALUE, EXPWHITEBALANCE). An AutoCAD without them is told to use RENDEREXPOSURE |
| [`autocad_set_render_quality`](tools/3d-lights-and-rendering-set-up.md#autocad_set_render_quality) | Change | RENDERPRESETS | | Since 1.11.0. `draft`, `good` or `best`, or your own levels or minutes, and the light accuracy: RENDERTARGET, RENDERLEVEL, RENDERTIME and RENDERLIGHTCALC together. All are put back if one is refused ([D-169](DECISIONS.md)) |
| [`autocad_create_material`](tools/3d-lights-and-rendering-set-up.md#autocad_create_material) | Change | MATERIALS | does it | Colour, a texture with its real size, bump, gloss, transparency, glow ([D-42](DECISIONS.md), [D-46](DECISIONS.md)) |
| [`autocad_list_materials`](tools/3d-lights-and-rendering-set-up.md#autocad_list_materials) | Read | MATERIALS | | Run it first: only a material already in the drawing can be applied |
| [`autocad_apply_material`](tools/3d-lights-and-rendering-set-up.md#autocad_apply_material) | Change | MATERIALATTACH | | To objects or a whole layer. An unknown name is refused with the names the drawing has |
| [`autocad_geo_location`](tools/3d-lights-and-rendering-set-up.md#autocad_geo_location) | Change | GEOGRAPHICLOCATION | does it | A point at a latitude and longitude, north in degrees clockwise from up, proved with AutoCAD's own transform. The sun's place follows. `action='remove'` takes it off ([D-111](DECISIONS.md)) |
| [`autocad_get_geo_location`](tools/3d-lights-and-rendering-set-up.md#autocad_get_geo_location) | Read | GEOGRAPHICLOCATION | part | Says whether the sun's place agrees with it |

`SectionSolid`, AutoCAD's own COM call for a section, is left out on purpose: no documented signature for it was found,
and a guess would risk the model ([D-33](DECISIONS.md)). The plug-in makes the section plane and the 2D section instead
([D-95](DECISIONS.md)).

The solid edits, flat views, sections, surfaces and meshes go through AutoCAD's .NET API, which has calls that COM lacks
([D-40](DECISIONS.md)). Seen working in AutoCAD 2027 ([NEEDS-CHECKING](NEEDS-CHECKING.md), groups H, AH and AR); a Discard
after such a job was not run yet.

### Edges and faces, by a word or a number

| | Words |
|---|---|
| Edges | `all`, `vertical`, `horizontal`, `top`, `bottom` |
| Faces | `top`, `bottom`, `front` (towards -Y, what the Front view looks at), `back`, `left`, `right` |

The words go by the solid's box, and take flat faces only. Or use the numbers from
`autocad_list_solid_faces_and_edges`; they hold only until the solid changes.

### Materials (Change; listing is Read)

Three limits to know before you plan around materials ([D-33](DECISIONS.md)):

- **No library access.** Heron cannot reach Autodesk's material library. Bring a material into the drawing through the
  Materials Browser first, or make one with `autocad_create_material`.
- **No density.** A material is only a look. MASSPROP and `autocad_solid_properties` work as if the density were 1, so a
  weight is the volume times a density **you** give. "Steel" does not make anything weigh.
- **For a whole layer's blocks**, give the layer the material: `autocad_create_layer(material=...)`.

### Setting a render up

The tools set the view, the sun, the lights, the exposure and the quality. **None of them renders: you press Render**
([D-86](DECISIONS.md), [D-87](DECISIONS.md)). The only call for a render is the typed `-RENDER`: it waits on prompts
that differ between releases, can stall AutoCAD, and was reported to drop objects, so `autocad_render` was removed
([#158](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/158)). For a picture to look at use `autocad_preview`; for
one on a sheet use `autocad_export`. The set-up was seen working in AutoCAD 2027, but no render was
looked at yet ([NEEDS-CHECKING](NEEDS-CHECKING.md), groups K, AE and BW).

## Checks and reports

| Tool | Level | AutoCAD command | Plug-in | Worth knowing |
|---|---|---|---|---|
| [`autocad_checklist`](tools/checks-and-reports.md#autocad_checklist) | Read | (Heron's own) | | Your own list, run before an issue. See [Check lists](#check-lists) |
| [`autocad_checklist_report`](tools/checks-and-reports.md#autocad_checklist_report) | Publish | (writes `.xlsx` and `.html`) | | Beside the drawing; an earlier report is never overwritten ([D-65](DECISIONS.md)) |
| [`autocad_share_checklist`](tools/checks-and-reports.md#autocad_share_checklist) | Publish | (writes to a shared folder) | | A different file already there is replaced only with `replace=true`. See [Check lists](#check-lists) |
| [`autocad_check_standards`](tools/checks-and-reports.md#autocad_check_standards) | Read | STANDARDS, CHECKSTANDARDS | faster | Rules you type, a rules file, a reference drawing, or the office layer standard. See [Standards checks](#standards-checks) |
| [`autocad_check_folder`](tools/checks-and-reports.md#autocad_check_folder) | View | (opens each drawing read only) | | `subfolders` too. A drawing that is open is checked where it is; your own drawing is in front again at the end. One that will not open is NOT RUN with the reason ([D-70](DECISIONS.md)) |
| [`autocad_drawing_report`](tools/checks-and-reports.md#autocad_drawing_report) | Read | (a received drawing in one read) | faster, 1.8.0 | Counts up to 50,000 objects in model space |
| [`autocad_audit`](tools/checks-and-reports.md#autocad_audit) | Admin | AUDIT | | Checks and repairs the drawing database |
| [`autocad_purge`](tools/checks-and-reports.md#autocad_purge) | Admin | PURGE | | Unused blocks, layers, linetypes and styles |

### Check lists

A check list is your own list of checks, saved once and run before each issue. `before issue` comes with Heron.

- **The answer** gives PASS, FAIL, NO DATA or NOT RUN for each line, a coverage line ("2 of 4 decided, 1 no data, 1 not
  run"), the handles that failed, each line's source, and the file it came from ([D-52](DECISIONS.md)).
- **`project`** lays this project's changes over the office list: only severity, target and on or off
  ([D-64](DECISIONS.md)).
- **`office_folder`** names a shared folder, once on each PC, from which the office lists are read. When it cannot be
  reached, this PC's copy is used, and the run says so ([D-93](DECISIONS.md)).
- **To share one,** `autocad_share_checklist` puts a list in the office folder (`office_list`), or this project's changes
  beside the drawing as `Heron check list changes.json` (`project_changes`). A different file already there is replaced
  only with `replace=true`: the answer names who saved it and when, and keeps the old text as `previous`.

### Standards checks

`autocad_check_standards` checks against one of these:

| Against | What is compared |
|---|---|
| Rules, typed in or from a JSON file | `layer_name_pattern`, `layers` (`{name: {color, linetype}}`), `forbid_entities_on_layer_0`, `require_bylayer_color`, `require_bylayer_linetype`, `max_findings` |
| `reference`, a `.dws`, `.dwt`, `.dwg` or `.dxf` | Layers and text styles with their settings; dimension styles and linetypes by name only. Missing, different, or not in the standard (`flag_extra`). The answer says what read the reference ([D-92](DECISIONS.md)) |
| `layer_standard`: `office`, `example`, or a `.csv` or `.json` | Each layer it lists, or a pattern row covers, by colour, linetype, lineweight, plot and description; any other layer against its name pattern; its required layers. `office` with none loaded is checked against the example, and not decided ([D-120](DECISIONS.md)) |

`passed` means the rules were met against the `source` it names, never that the drawing complies with a code. It is
`null` when only part of the objects was read ([D-64](DECISIONS.md), [D-145](DECISIONS.md)).

## Files and drawings

| Tool | Level | AutoCAD command | Plug-in | Worth knowing |
|---|---|---|---|---|
| [`autocad_create_drawing`](tools/files-and-drawings.md#autocad_create_drawing) | View | NEW | | From a template if you name one |
| [`autocad_open_drawing`](tools/files-and-drawings.md#autocad_open_drawing) | View | OPEN | | `checked: true` when its units were read, so the next change needs no `autocad_status` first ([D-175](DECISIONS.md)) |
| [`autocad_save_drawing`](tools/files-and-drawings.md#autocad_save_drawing) | Publish | QSAVE, SAVEAS | | |
| [`autocad_switch_drawing`](tools/files-and-drawings.md#autocad_switch_drawing) | View | (the drawing tabs) | | Does not read the units: call `autocad_status` before you change anything |
| [`autocad_list_drawings`](tools/files-and-drawings.md#autocad_list_drawings) | Read | (the drawing tabs) | | |
| [`autocad_export`](tools/files-and-drawings.md#autocad_export) | Publish | EXPORT, PLOT | | PDF, DWF, DXF, WMF, SAT, BMP, EPS or STL, from the file's ending. PDF and DWF take `paper_size` (`A3`, `A1 portrait`), `area` (`extents` unless you say otherwise) and `scale`. DWF plots through `DWF6 ePlot.pc3` ([D-111](DECISIONS.md)) |
| [`autocad_etransmit`](tools/files-and-drawings.md#autocad_etransmit) | Publish | ETRANSMIT | does it | One .zip or folder beside the drawing, with `transmittal report.txt`; what was not found is under `missing`. `list_only=true` writes nothing. An unsaved drawing is refused. Plug-in 1.9.0 or newer also sets the paths in the packed copies ([D-85](DECISIONS.md)) |
| [`autocad_read_file`](tools/files-and-drawings.md#autocad_read_file) | Read | (reads the file itself) | | Needs no AutoCAD. A `.dxf`; a `.dwg`, `.dws` or `.dwt` only when the free ODA File Converter is installed (Heron finds it, never downloads it). `summary`, `layers`, `blocks`, `text`, `attributes` or `styles`, of what was last saved ([D-92](DECISIONS.md)) |

## Heron itself, looking, commands and settings

| Tool | Level | AutoCAD command | Plug-in | Worth knowing |
|---|---|---|---|---|
| [`autocad_status`](tools/heron-itself-looking-commands-and-settings.md#autocad_status) | Read | (the connection) | | `versions` says whether the plug-in and the server came in one release, and which to update; `in_use_by_another_chat` when another chat holds AutoCAD ([D-175](DECISIONS.md)) |
| [`autocad_why`](tools/heron-itself-looking-commands-and-settings.md#autocad_why) | Read | (Heron's own) | | Needs no AutoCAD. The worst reason first: no tool, nothing connected, an old plug-in, two releases. When this chat's AutoCAD is connected, it also says which padlocks are off or held by a Windows policy ([D-67](DECISIONS.md), [D-59](DECISIONS.md)) |
| [`autocad_gaps`](tools/heron-itself-looking-commands-and-settings.md#autocad_gaps) | Read | (Heron's own log) | | Needs no AutoCAD. The last 1 to 90 days: calls, failures by reason and the slowest jobs. File names only, no contents ([D-67](DECISIONS.md)) |
| [`autocad_activity`](tools/heron-itself-looking-commands-and-settings.md#autocad_activity) | Read | (Heron's own log) | | This chat's changes, newest first, and whether the last one can still be undone ([D-54](DECISIONS.md)) |
| [`autocad_undo_last`](tools/heron-itself-looking-commands-and-settings.md#autocad_undo_last) | Change | U | | Only Heron's own last change, one level, and only when Heron saw no change since. What it cannot see: [05 §46](05-known-limits.md#46-a-call-you-stop-in-the-chat-has-its-own-limits) ([D-54](DECISIONS.md), [D-184](DECISIONS.md)) |
| [`autocad_use_autocad`](tools/heron-itself-looking-commands-and-settings.md#autocad_use_autocad) | Read | (Heron's own) | | With two or more AutoCADs connected, nothing is sent until you pick one ([D-49](DECISIONS.md)); each is named by its year and drawing ([D-164](DECISIONS.md)). `release=true` lets go of this chat's hold ([D-165](DECISIONS.md)) |
| [`autocad_companion`](tools/heron-itself-looking-commands-and-settings.md#autocad_companion) | Read | (a page in the browser) | | One HTML file for each chat on this PC, written again after every job. No server, no port, no script; `stop` ends it ([D-71](DECISIONS.md)) |
| [`autocad_project_notes`](tools/heron-itself-looking-commands-and-settings.md#autocad_project_notes) | Read | (Heron's own) | | Your answers (scale, standard, text heights), kept for the drawing's folder. `autocad_status` gives them to every chat ([D-53](DECISIONS.md)) |
| [`autocad_sequence`](tools/heron-itself-looking-commands-and-settings.md#autocad_sequence) | Change | (AutoLISP's `progn`) | | Up to 60 steps in one call. See [Several tools in one call](#several-tools-in-one-call) |
| [`autocad_saved_command`](tools/heron-itself-looking-commands-and-settings.md#autocad_saved_command) | Change | (Heron's own) | | A job that worked, kept under a name with `{{inputs}}` and run again the same way. See [Several tools in one call](#several-tools-in-one-call) ([D-55](DECISIONS.md)) |
| [`autocad_play_steps`](tools/heron-itself-looking-commands-and-settings.md#autocad_play_steps) | Change | (like a script file) | | Since 1.11.0. Up to 5,000 steps from a file, each with its own padlock. See [A long job from a file](#a-long-job-from-a-file) |
| [`autocad_preview`](tools/heron-itself-looking-commands-and-settings.md#autocad_preview) | Read | PLOT, to a picture | faster | Use it after drawing, before you say it is done. See [The preview](#the-preview) |
| [`autocad_show`](tools/heron-itself-looking-commands-and-settings.md#autocad_show) | View | SELECT, ISOLATEOBJECTS | does it | Selects the objects and zooms to them, 500 at most. `isolate` hides the rest for now and `end_isolation` brings it back. `layout` opens a tab and leaves it in front; that part needs no plug-in ([D-163](DECISIONS.md)) |
| [`autocad_zoom`](tools/heron-itself-looking-commands-and-settings.md#autocad_zoom) | View | ZOOM | | Extents, all or a window. `mode="view"` goes back to a saved view, its 3D angle and camera too ([D-210](DECISIONS.md)) |
| [`autocad_regen`](tools/heron-itself-looking-commands-and-settings.md#autocad_regen) | View | REGEN, REGENALL | | |
| [`autocad_tiled_viewports`](tools/heron-itself-looking-commands-and-settings.md#autocad_tiled_viewports) | View | VPORTS | | The Model tab in 1, 2, 3 or 4 tiles, or reads the tiles back. A sheet is refused: that is `autocad_add_viewport` ([D-111](DECISIONS.md)) |
| [`autocad_get_selection`](tools/heron-itself-looking-commands-and-settings.md#autocad_get_selection) | Read | (what you picked) | | Select before you ask; a command clears the selection |
| [`autocad_get_variable`](tools/heron-itself-looking-commands-and-settings.md#autocad_get_variable) | Read | SETVAR | | |
| [`autocad_set_variable`](tools/heron-itself-looking-commands-and-settings.md#autocad_set_variable) | Admin | SETVAR | | A number, a text, or a point as `x,y` |
| [`autocad_run_lisp`](tools/heron-itself-looking-commands-and-settings.md#autocad_run_lisp) | Admin | (AutoLISP) | | Gives the value of the last form back. See [Commands and AutoLISP](#commands-and-autolisp) |
| [`autocad_send_command`](tools/heron-itself-looking-commands-and-settings.md#autocad_send_command) | Admin | (the command line) | | Any command, an add-in's too. See [Commands and AutoLISP](#commands-and-autolisp) |

### The preview

`autocad_preview` plots the extents, the view or a window to a PNG and gives the **picture** to the AI. The page setup is
put back.

- It says the area it plotted and the smallest text that reads. `detail=2` or `3` adds close-ups of the same area, for a
  full sheet whose small text one picture cannot show ([D-102](DECISIONS.md)).
- `layout` pictures another tab, `Model` or a sheet, and puts yours back.
- `window_warning` comes when a window misses everything in the space plotted ([D-157](DECISIONS.md)), or when the picture
  came out in one colour.
- The picture takes the size that fits the area's shape best, near `width_px`. With the sun or lights in use,
  `lighting_note` says that a plot is not a render ([D-163](DECISIONS.md)).

### Several tools in one call

`autocad_sequence` runs a list of steps in order.

- **Checked first.** Every step's options are checked against its tool **before the first one runs**, so a mistake in
  step four changes nothing.
- **Changes only.** Steps at the Publish or Admin level, and a sequence in a sequence, are refused
  ([D-29](DECISIONS.md)).
- **When a step goes wrong.** `stop_on_error` is on by default. A step that did not finish counts as failed. One with
  some failed parts goes on, and is named in `hint`.
- **A step that only looked does not stop it.** Some tools only say what they would do until `confirm=true` is given. Such
  a step is named in `hint` and left out of `ran`; the steps after it still run ([D-186](DECISIONS.md),
  [05 §43](05-known-limits.md#43-what-a-sequence-or-a-saved-command-does-not-tell)).
- **A name beside `args`** is not used, and is told ([D-180](DECISIONS.md)).
- **`quiet=true`** gives counts and handles only. Errors, warnings and what was skipped stay; a tip that repeats is said
  once, and `said_in_step` names where ([D-77](DECISIONS.md), [D-176](DECISIONS.md)). `autocad_batch_draw`,
  `autocad_dimension_run` and `autocad_add_centre_marks` take `quiet` too.

`autocad_saved_command` keeps such a list under a name, with `{{inputs}}` for what changes each time, and runs it through
the same gate. Nothing is planned again, so it comes out the same.

### A long job from a file

`autocad_play_steps` plays a job of up to 5,000 steps from a `.json` file, or from a folder's own `.json` files in number
order ([D-176](DECISIONS.md)). It needs no Python and no script.

```json
{"name": "Plant room", "drawing": "M-101.dwg", "steps": [
  {"name": "post", "tool": "autocad_draw_circle", "args": {"center": [0, 0], "radius": 50}},
  {"tool": "autocad_move_entities", "args": {"handles": ["{{post.handle}}"], "displacement": [100, 0]},
   "expect": {"moved": 1}},
  {"tool": "autocad_run_lisp", "args": {"expression": "(getvar \"CLAYER\")"}, "note": "needs Admin"}]}
```

- **Checked first.** Every step is checked against its tool with nothing sent, and everything wrong is said together.
  `dry_run=true` does only that, with AutoCAD closed.
- **Each step is a call of its own** through Heron's gate, with its own padlock, its own line in the log and its own undo
  steps. A step can do nothing the chat could not do itself.
- **It stops** at the first error, refusal or unknown outcome; at an answer that is not what `expect` says; when the
  answer says `failed`, `lisp_error` or `confirmed: false` (name such a field in `expect` when the job wants it); when you
  do not keep a step's work; and when AutoCAD opens a box the step did not ask for.
- **`expect`** takes `{"field": value}`, `{"rows.0.name": value}`, or a text the answer must hold.
- **Played in parts.** A part ends after `max_seconds` (45). While the answer says `paused`, call again with the
  `start_at` it gives, a step's number or name. How far a job got is kept on this PC, so a cancelled call can go on too,
  and a job is not played twice in a drawing by mistake.
- **It stays in the drawing it began in**, and follows a Save As. Under another drawing name it asks: use `start_at=1`, or
  write `drawing` in the job ([D-180](DECISIONS.md)).
- **Handed on** from step to step: `{{post.handle}}`, `{{post.handles}}`, `{{post.handles.0}}`. Handles and numbers only.
- **No single undo.** Save the drawing before you play a job.
- **Not as a step:** `autocad_status`, switching or opening drawings, undo, a sequence, a saved command or another job.

What to watch for: [05 §40](05-known-limits.md#40-a-long-job-played-from-a-file-has-its-own-limits).

### Commands and AutoLISP

Use these two only for what no other tool does, such as an add-in's own command.

- **A command that opens a box is refused**, with the command-line form to use instead, because an open box blocks COM
  until someone closes it. For one box you expect, give its title in `expect_box` and the button in `press`; every other
  box is still cancelled ([D-74](DECISIONS.md)). `autocad_run_lisp` takes the same two.
- **A command left waiting** for a click or an answer is ended by Heron after a few seconds, and the answer names it in
  `cancelled_command`. To click or type the rest yourself, say so: Claude then passes `wait_for_modeller=true`
  ([D-210](DECISIONS.md)).
- **UNDO, U, REDO, MREDO and OOPS are never sent twice** by a retry while AutoCAD is busy ([D-76](DECISIONS.md)).
- **Long AutoLISP is cut for you** between its top-level forms, into pieces under 700 characters, run in order as one undo
  step. One form over 1,450 characters is refused ([D-76](DECISIONS.md), [D-202](DECISIONS.md),
  [05 §3](05-known-limits.md#3-long-autolisp-fails-silently)).
- **A LISP error is answered at once,** with AutoCAD's own message in `lisp_error` and the piece that stopped
  ([D-129](DECISIONS.md)).

## Resources and prompts

An MCP client can also read these. The last three need no AutoCAD.

| Resource | What it gives |
|---|---|
| `autocad://drawing/status` | The same as `autocad_status` |
| `autocad://drawing/layers` | The same as `autocad_list_layers` |
| `autocad://drawing/blocks` | The same as `autocad_list_blocks` |
| `autocad://drawing/styles` | The same as `autocad_list_styles` |
| `autocad://tools` | Every tool by the padlock it needs, with its one-line summary and its **Use when** lines |
| `autocad://tools/find/{phrase}` | The right tool for a job said in plain words |
| `autocad://diagnose` | Whether Heron is set up right on this PC, and what to fix |

The four drawing resources go through the gate, so they are refused in the same way while AutoCAD is not connected.
Each tool's own **Use when** and **Don't use when** lines name the better tool when there is one.
`autocad://tools` is built from the live tool list, so it cannot drift from the code. A tool with no **Use when** line
fails `tests/test_tool_index.py`.

A prompt is a whole job written out in the right order. Pick one in your client and fill in its options.

| Prompt | Options | What it does |
|---|---|---|
| `check_standards` | `rules_path`, `layer_standard` | Checks the drawing against a layer standard and reports. Changes nothing |
| `draw_from_spec` | `spec` | Draws from a written spec on named layers, then previews it |
| `draw_detail` | `subject`, `scale` | The full drafting checklist: sheet plan, layers, parts as blocks, hatching, labels, dimensions, titles, notes, then a look at it |
| `make_sheet` | `sheet_name`, `paper_size`, `scale` | Layout, page setup, title block, viewport at a scale, and a saved view |
| `import_to_shop_drawing` | `discipline`, `scale` | An IFC or CAD import into a shop drawing: layers, remap and tidy (dry run first), styles, details, dimensions, annotation, sheet, PDF |
| `model_part` | `part`, `material` | Profile, extrude or revolve, cut the holes, volume and weight from the solid, and the flat pattern if it is rolled |
| `shape_from_words` | `description`, `scale` | Picks the shape, tries it dry, draws it, then measures it back |

`tests/test_drafting_rules.py` checks every tool a prompt names against the live list.

## Start options

For `autocad-mcp.exe`, or `python -m autocad_mcp.server` from source.

| Option | What it does |
|---|---|
| `--read-only` | Offers only the Read and View tools: nothing can change a drawing |
| `--list-tools` | Prints the tools and stops. Needs no AutoCAD |
| `--version` | Prints the server's version and stops |
| `--transport http` with `--host` and `--port` | Serves over HTTP instead of stdio, on 127.0.0.1 port 8000 unless you say otherwise. There is no sign-in: trusted networks only |
| `--no-bridge` | Developers only: skips the plug-in, so no padlocks, no banner, and no Keep or Discard |
| `--run-saved`, `--acad-pid` | Used by the Heron palette to run a saved command ([D-68](DECISIONS.md)) |
| `--check-files` | Used by the release build: says whether every file the server reads came with it |

For a program that lists tools rather than calls them, `tools/export_capabilities.py` writes every tool with its level,
its inputs, what it needs of the plug-in and its live-check state into `dist/capabilities.json`
([14](14-heron-ai-adapter.md)).

**See also:** [Tool catalogue](TOOL-CATALOGUE.md) · [Buttons and padlocks](guides/buttons-and-padlocks.md) ·
[Sheets and coordinates](09-sheets-and-coordinates.md) · [Geometry, annotation and 3D](10-geometry-annotation-3d.md) ·
[Where the take-off, tag and placement tools come from](08-lee-mac-study.md) (our own code) ·
[Known limits](05-known-limits.md)
