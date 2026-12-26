# 12 - AutoCAD ribbon coverage: what Heron covers, what is missing

Every panel of AutoCAD's default ribbon beside Heron's tools: which tool does the job, what is still missing, and whether a program
could do it. For a modeller who asks "can Heron do this button?", and for whoever picks what to build next.

| | |
|---|---|
| **Is it current?** | Yes: each "missing" was checked against the code of `main` on **2026-12-26** (204 tools). Some tools are in no release yet |
| **Is it proof?** | No. "Yes" means a tool is built. Whether it was seen working in AutoCAD is in the [tool catalogue](TOOL-CATALOGUE.md), last column |
| **First written** | 2026-11-21 ([#94](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/94)). The order of work is the owner's, in the [ROADMAP](ROADMAP.md) |

| I want to | Go to |
|---|---|
| know how to read the tables | [How to read the columns](#how-to-read-the-columns) |
| look up a 2D button | [Home](#home-tab) · [Insert](#insert-tab) · [Annotate](#annotate-tab) · [Parametric](#parametric-tab) · [View](#view-tab) · [Manage](#manage-tab) · [Output](#output-tab) · [Layout](#layout-tab) |
| look up a 3D button | [Solid](#solid-tab) · [Surface](#surface-tab) · [Mesh](#mesh-tab) · [Visualize](#visualize-tab) |
| see what is worth building next | [What is still missing](#what-is-still-missing-for-an-mep-draftsman) |
| see tools that no button has | [Heron's own tools](#herons-own-tools-no-ribbon-button) |

Tool names are written without `autocad_` in front, so `draw_line` is `autocad_draw_line`.

## Source, and how sure this page is

- **The ribbon** is AutoCAD's out-of-the-box ribbon (Drafting & Annotation and 3D Modeling workspaces) **as written from knowledge, not read off
  a live ribbon**: when this page was first written the help site could not be opened and there was no AutoCAD. Names and places
  of buttons move a little between 2020 and 2027. **Before you build from a row, open that panel in AutoCAD and check.**
- **Heron's side** is the code: the tool list and each tool's own options.
- **Not covered here:** the Collaborate and Add-ins tabs, Express Tools (Heron has its own `super_hatch`), and the tabs that open while
  you edit text, a hatch or a block.

## How to read the columns

**Heron:** **Yes** = a tool does the job. **Part** = a tool does some of it. **No** = nothing yet. **Admin** = only with the Admin
padlock on.

**Could be done by** (how a program could do what is missing):

| Word | Means |
|---|---|
| **COM** | AutoCAD's COM / ActiveX API has a call for it. The Python server can do it |
| **.NET** | Only the plug-in's .NET API can do it (as with loft, [D-40](DECISIONS.md)) |
| **Typed** | No API found; only by typing the command. Fragile: the prompts change between releases |
| **Own maths** | No call does it, but Heron can work out the geometry itself and draw the result |
| **No** | Nothing a program can reach, or only something on the screen |

"(unsure)" means the API was not checked against Autodesk's reference. Check it before building, as
[D-33](DECISIONS.md) did: a wrong guess can damage a model.

**Priority** is for an MEP draftsman: **medium** = useful on every project, **low** = rare, or for other trades.

## Drafting & Annotation workspace

### Home tab

| Panel | Main commands | Heron | Missing | Could be done by | Priority |
|---|---|---|---|---|---|
| Draw | Line, Polyline, Circle, Arc, Rectangle, Ellipse, Spline, Polygon, Hatch, Point | **Yes**: `draw_line`, `draw_polyline`, `draw_circle`, `draw_arc`, `draw_rectangle`, `draw_ellipse`, `draw_spline`, `draw_point`, `add_hatch`, `make_shape` (polygon and more), `draw_multiline`, `batch_draw` (many at once) | - | - | - |
| Draw (more) | Construction line, Ray, Region, Donut, Helix, Boundary, Divide, Measure, Revision cloud, Wipeout | **Yes**: `add_construction_line`, `add_region`, `add_donut`, `draw_3d_path` (helix), `trace_boundary`, `divide_curve`, `place_along`, `add_revision_cloud`, `add_wipeout` | Divide and Measure along a spline or an ellipse | Own maths | low |
| Modify | Move, Copy, Rotate, Mirror, Scale, Offset, Array, Erase | **Yes**: `move_entities`, `copy_entities`, `rotate_entities`, `mirror_entities`, `scale_entities`, `offset_entities`, `array_entities`, `associative_array` (path, grid, ring), `delete_entities` | An associative grid that is turned ([#216](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/216)) | .NET | low |
| Modify (edit) | Trim, Extend, Fillet, Chamfer, Break, Join, Lengthen, Stretch, Blend curves | **Yes**: `trim_extend`, `fillet_chamfer`, `break_curve`, `break_at_blocks`, `join_curves`, `lengthen` (delta, total, percent), `stretch`, `edit_vertex` | Lengthen by dragging or by total angle; fillet of a circle; blend curves | Own maths ([D-78](DECISIONS.md), [D-144](DECISIONS.md)) | low |
| Modify (more) | Explode, Edit Polyline, Edit Spline, Edit Hatch, Draw Order, Reverse, Change Space, Overkill | **Part**: `explode`, `modify_entity`, `edit_vertex`, `edit_spline` (fit points), `draw_order`, `overkill` (with `tidy_polylines` also inside a polyline, [D-146](DECISIONS.md)), `tidy_entities` | A polyline's width; an existing hatch's pattern or scale; reverse; change space; a spline drawn by control points | Width, hatch: COM. Change space: .NET | **medium** |
| Annotation | Text, Mtext, Dimension, Multileader, Table | **Yes**: `add_text`, `add_mtext`, `add_dimension`, `dimension_run`, `add_label`, `batch_labels`, `add_multileader`, `add_table` | - | - | - |
| Layers | Layer Properties, Make current, On / Off, Freeze, Lock, Isolate, Match layer, Layer States, Merge, Delete, Copy to new layer | **Yes**: `list_layers`, `create_layer`, `set_layer_state`, `set_current_layer`, `isolate_layers`, `match_properties` (match layer), `layer_states`, `merge_layers`, `delete_layer`, `remap_layers`, `layer_standard` | Copy to a new layer in one step (today `copy_entities`, then `modify_entity`); rename a layer | COM | low |
| Block | Insert, Create, Edit, Edit Attributes | **Part**: `insert_block`, `make_block`, `list_blocks` (its parts too), `set_attributes`, `extract_attributes`, `sync_attributes`, `get_dynamic_properties`, `set_dynamic_properties`, `find_replace_text(in_blocks=true)` | Changing the shapes inside a block (Block Editor) | No | low |
| Properties | Match Properties, Colour, Linetype, Lineweight, Transparency, List | **Yes**: `match_properties`, `modify_entity`, `get_entity` (List) | - | - | - |
| Groups | Group, Ungroup, Group Edit, Group selection on / off | **Yes**: `group`, `list_groups` | Group selection on / off (PICKSTYLE, only with `set_variable`, Admin) | COM | low |
| Utilities | Measure, Quick Select, Select All, ID Point, QuickCalc | **Yes**: `measure`, `get_extents`, `total_length`, `polyline_info`, `solid_properties`, `list_entities` (filters), `get_selection`, `select_connected`, `show` (selects) | QuickCalc: the AI does the sum itself | - | - |
| Clipboard | Cut, Copy, Copy with Base Point, Paste, Paste as Block | **Part**: `copy_from_drawing` (from another **open** drawing), `import_from_drawing` (blocks, layers, styles from a **closed** one) | The Windows clipboard; Paste as Block (today: copy, then `make_block`) | No (clipboard) | low |
| View | Base view from model space | **No** | Drawing views from a 3D model. `flatten_views` gives flat views | .NET (unsure) | low |

### Insert tab

| Panel | Main commands | Heron | Missing | Could be done by | Priority |
|---|---|---|---|---|---|
| Block | Insert, Edit Attribute | **Yes**: `insert_block`, `set_attributes`, `place_from_csv`, `place_along`, `number_tags` | - | - | - |
| Block Definition | Create Block, Define Attributes, Manage Attributes, Block Editor | **Part**: `make_block` (with attribute definitions), `sync_attributes` (adds definitions, then ATTSYNC) | Reorder or change an attribute definition; make a dynamic block | Attributes: COM. Dynamic blocks: No | low |
| Reference | Attach (DWG, image, PDF, DWF, DGN), Clip, Adjust, Underlay Layers, Frames | **Part**: `attach_xref`, `manage_xref`, `xref_tree`, `attach_underlay` (image, PDF, DWF, DGN), `clip_reference` | Fade and contrast; the layers inside an underlay; frames on / off | Fade of an image: COM. Underlay layers: .NET | **medium** |
| Point Cloud | Attach, ReCap | **No** | All | .NET, partly (unsure) | low |
| Import | Import, PDF Import | **Part**: `import_pdf` (one page as lines, text and hatches; not in AutoCAD 2020) | Other formats (WMF, SAT, EPS ...); a PDF's pictures; SHX text back to text | Other formats: COM. SHX text: Typed | low |
| Data | Field, Update Fields, Hyperlink, OLE Object, Data Link | **Part**: `add_field_label` (length and area), `table_from_excel`, `update_table_links`, `hyperlinks`, `list_hyperlinks` | Other fields (sheet number, date ...); OLE objects | Fields: COM. OLE: No | low |
| Linking & Extraction | Extract Data | **Part**: `extract_attributes`, `export_attribute_sheet`, `apply_attribute_sheet`, `count_blocks`, `count_text`, `drawing_report` | AutoCAD's own extraction wizard and its table (Heron reads the same data) | No (the wizard) | low |
| Location | Set Location | **Yes**: `geo_location`, `get_geo_location` | Coordinate systems in feet ([#216](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/216)) | .NET | low |

### Annotate tab

| Panel | Main commands | Heron | Missing | Could be done by | Priority |
|---|---|---|---|---|---|
| Text | Multiline, Single line, Text Style, Find, Check Spelling | **Yes**: `add_text`, `add_mtext`, `create_styles`, `find_text`, `find_replace_text`, `text_clean`, `align_text` | Spell check (the AI can read the words with `find_text`; no tool does it as a job) | Own maths | low |
| Dimensions | Linear, Aligned, Angular, Arc Length, Radius, Diameter, Jogged, Ordinate, Quick Dim, Continue, Baseline, Dim Style | **Yes**: `add_dimension` (aligned, horizontal, vertical, radial, diametric, angular), `dimension_run` (chain, baseline, overall, ordinate), `create_styles` | Arc length and jogged radius dimensions | COM | low |
| Dimensions (edit) | Dim Space, Dim Break, Inspect, Jog line, Oblique, Text angle, Update, Override | **Part**: `space_dimensions`, `break_dimensions`, `match_properties` (dimension style), `find_replace_text` (typed dimension text) | Jog line, inspect; oblique, text angle | Oblique, text angle: COM. Jog line, inspect: Typed (unsure) | low |
| Centerlines | Center Mark, Centerline | **Part**: `add_centre_marks` (plain lines) | AutoCAD's own centre marks and centrelines, which follow the circle | Typed (unsure) | low |
| Leaders | Multileader, Add / Remove Leader, Align, Collect, Multileader Style | **Part**: `add_label`, `batch_labels` (lined up columns), `add_multileader` (many arrows), `create_styles` | Add or remove an arrow on a multileader that is there; align and collect such ones | Arrows: COM. Align: own maths. Collect: Typed | low |
| Tables | Table, Link Data, Extract Data, Table Style | **Yes**: `add_table`, `table_from_excel`, `update_table_links`, `set_table_cells`, `create_styles` | - | - | - |
| Markup | Revision Cloud, Wipeout | **Yes**: `add_revision_cloud`, `add_wipeout` | - | - | - |
| Annotation Scaling | Scale list, Add / Delete current scale, Sync scale positions, Annotative | **Part**: `drawing_setup` (the drawing's annotation scale), `annotation_scales`, `list_annotation_scales`, `annotative` on text, dimensions and multileaders | Sync scale positions | .NET | low |
| Markup Import / Assist | Import a marked-up PDF or picture | **No** | All | No (Autodesk's cloud) | low |

### Parametric tab

**No**, the whole tab: geometric and dimensional constraints, and the Parameters Manager. A program can only type them or reach a part over .NET (unsure).
Low: constraints matter more to a machine designer, and Heron draws from numbers already.

### View tab

| Panel | Main commands | Heron | Missing | Could be done by | Priority |
|---|---|---|---|---|---|
| Viewport Tools | UCS icon, ViewCube, Navigation bar | **Part**: `drawing_setup` (UCS icon); the others **Admin**, `set_variable` | A plain on / off for the ViewCube and the navigation bar | COM | low |
| Coordinates (UCS) | Set, name and restore a UCS | **Yes**: `set_ucs`, `get_ucs`, `convert_points` | - | - | - |
| Model Viewports | 1 to 4 tiles, Named, Join, Restore | **Yes**: `tiled_viewports` | Join; bring back another named set of tiles | COM | low |
| Named Views | View Manager, New View | **Yes**: `save_view`, `list_views`, `zoom`, `regen` | - | - | - |
| Visual Styles / 3D views | Visual style, view direction | **Yes**: `set_3d_view` (the style is read back) | - | - | - |
| Palettes | Tool Palettes, Properties, Sheet Set Manager, DesignCenter | **Part**: `get_entity` (Properties), `import_from_drawing` (DesignCenter's job), `sheet_set` (a drawing list made into sheets) | The palettes themselves; AutoCAD's own sheet set file (.dst) | Palettes: No. Sheet sets: COM library (unsure) | low |
| Interface | File tabs, Layout tabs, Tile, Toolbars | **Part**: `list_drawings`, `switch_drawing`, `list_layouts` | - (how the screen is laid out) | No | - |

### Manage tab

| Panel | Main commands | Heron | Missing | Could be done by | Priority |
|---|---|---|---|---|---|
| Action Recorder | Record, Play | **Yes** in spirit: `saved_command`, `sequence`, `play_steps` | - | - | - |
| Customization | User Interface, Tool Palettes, Aliases | **No**, on purpose: Heron does not change your AutoCAD set-up | - | - | - |
| Applications | Load Application, Run Script, Visual LISP, VBA | **Admin**: `run_lisp`, `send_command` | - (Admin on purpose) | - | - |
| CAD Standards | Configure, Check, Layer Translator | **Yes**: `check_standards` (a rules file, or a reference DWS / DWG), `layer_standard`, `remap_layers`, `checklist` | - | - | - |
| Cleanup | Purge, Overkill, Audit | **Yes**: `purge` and `audit` (both **Admin**), `overkill`, `tidy_entities` | - | - | - |

### Output tab

| Panel | Main commands | Heron | Missing | Could be done by | Priority |
|---|---|---|---|---|---|
| Plot | Plot, Page Setup Manager, Plotter Manager, Preview | **Yes**: `export` (PDF), `page_setup`, `preview` | Send to a paper printer; make or change a plotter file (PC3) or a plot style table ([D-105](DECISIONS.md)) | PC3, plot styles: No | low |
| Export to DWF / PDF | Export PDF, Export DWF | **Yes**: `export` (PDF, DWF, DXF, WMF, SAT, BMP, EPS, STL), `publish_pdf` | DWFx ([#216](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/216)) | COM | low |
| Publish | Publish, Batch Plot, 3D Print | **Yes**: `publish_pdf` (this drawing's sheets, a list of drawings or a folder) | 3D print | No | low |
| Application menu | New, Open, Save, eTransmit | **Yes**: `create_drawing`, `open_drawing`, `save_drawing`, `etransmit` | - | - | - |

### Layout tab

It opens in front when a sheet tab is active.

| Panel | Main commands | Heron | Missing | Could be done by | Priority |
|---|---|---|---|---|---|
| Layout | New, From template, Page Setup | **Yes**: `create_layout`, `page_setup`, `manage_layouts` (rename, order, copy notes to every sheet), `sheet_set`, `place_title_block` | - | - | - |
| Layout Viewports | Rectangular, Polygonal, Clip, Lock | **Yes**: `add_viewport` (clipped too), `change_viewport` (size, place, scale, aim, turn, lock) | Clip a viewport that is already there | .NET (unsure) | low |
| Create / Modify View | Base, Projected, Section, Detail | **No** | See Home > View | .NET (unsure) | low |

## 3D Modeling workspace

### Solid tab

| Panel | Main commands | Heron | Missing | Could be done by | Priority |
|---|---|---|---|---|---|
| Primitive | Box, Cylinder, Cone, Sphere, Wedge, Torus, Pyramid, Polysolid | **Yes**: `add_solid` (oval cylinder and cone too), `add_pyramid`, `add_polysolid`, `make_shape` (duct run, pipe spool) | - | - | - |
| Solid | Extrude, Revolve, Sweep, Loft, Presspull | **Yes**: `extrude_profile` (extrude, revolve, sweep), `loft`, `press_pull_faces` | - | - | - |
| Boolean | Union, Subtract, Intersect, Interfere | **Yes**: `solid_boolean`, `check_interference` | - | - | - |
| Solid Editing | Slice, Thicken, Shell, Fillet Edge, Chamfer Edge, Imprint, Separate, Check, Extract Edges, Faces | **Part**: `slice_solid`, `thicken_surface`, `shell_solid`, `fillet_solid_edges`, `chamfer_solid_edges`, `list_solid_faces_and_edges`, `edit_solid_faces` (offset, taper, move, delete), `imprint_solid`, `separate_solid` | Check; extract edges; rotate, copy and colour a face | .NET | low |
| Section | Section Plane, Live Section, Generate Section, Flatshot | **Yes**: `section_plane` (jogged too), `flatten_views` (with hidden lines if asked) | Live section | .NET | low |
| Modify in 3D | 3D Move, 3D Rotate, 3D Mirror | **Yes**: `transform_3d` | - | - | - |

### Surface tab

| Panel | Main commands | Heron | Missing | Could be done by | Priority |
|---|---|---|---|---|---|
| Create | Network, Loft, Sweep, Planar, Extrude, Revolve, Blend, Patch, Offset | **Part**: `add_surface` (planar, network), `loft(surface=true)` | Sweep, extrude and revolve to a surface; blend, patch, offset | .NET | low |
| Edit | Fillet, Trim, Untrim, Extend, Sculpt | **No** | All | .NET | low |
| Control Vertices | Show, Rebuild, Add / remove | **No** | All | .NET | low |
| Curves / Project Geometry | Spline by control points, Isolines, Project | **Part**: `draw_spline` (fit or control points) | Projection onto a surface; isolines | .NET | low |
| Analysis | Zebra, Curvature, Draft | **No** | All (only on the screen) | No | low |

### Mesh tab

| Panel | Main commands | Heron | Missing | Could be done by | Priority |
|---|---|---|---|---|---|
| Primitives | Mesh box, cylinder ...; Revolved, Edge, Ruled, Tabulated | **Part**: `add_mesh` (the shapes, or a mesh made from a solid) | Revolved, edge, ruled and tabulated meshes | COM (the old kind) | low |
| Mesh, Mesh Edit | Smooth, Refine, Crease, Split, Merge ... | **No** | All | .NET | low |
| Convert Mesh | To a solid or a surface | **No** | A mesh (an imported model) into a solid | .NET | low |

### Visualize tab

| Panel | Main commands | Heron | Missing | Could be done by | Priority |
|---|---|---|---|---|---|
| Views / Visual Styles | Views, visual style, X-ray, shadows | **Yes**: `save_view`, `set_3d_view` (x-ray is one of its styles) | Shadows on the screen | COM | low |
| Lights | Point, Spot, Distant, Web; Default lighting; Exposure | **Yes**: `add_light`, `list_lights`, `switch_lights`, `change_light`, `set_render_exposure` | Exposure, if 2027 no longer has its variable: row AE14 tells | .NET | low |
| Sun & Location | Sun status, date, time, place | **Yes**: `set_sun`, `list_lights` reads it | Sky and shadow settings | .NET | low |
| Materials | Browser, Editor, Mapping | **Part**: `list_materials`, `create_material` (with the texture's real size), `apply_material`, `create_layer(material=...)` | Autodesk's own library ([why](03-tools-reference.md#materials-change-listing-is-read)); mapping on one object | Library: No. Mapping: .NET (unsure) | low |
| Camera | Create Camera, Show Cameras | **Yes**: `add_camera_view` | The camera picture in the drawing | .NET | low |
| Render | Render, Presets, Environment | **No, on purpose**: Heron sets the render up (camera, sun, lights, exposure, `set_render_quality`) and **you press Render**. A typed render can stall AutoCAD ([D-87](DECISIONS.md)) | Named presets, picture size, environment | - | - |

## What is still missing, for an MEP draftsman

The ten biggest gaps of 2026-11-21 are all built. What is left is small. The most useful, in this page's view:

| Gap | Panel | Could be done by |
|---|---|---|
| Change the pattern or the scale of a hatch that is there | Home > Modify | COM |
| Change a polyline's width | Home > Modify | COM |
| Fade or contrast of an image or a PDF background, and the layers inside a PDF underlay | Insert > Reference | COM, .NET |
| Add or remove an arrow on a multileader that is there | Annotate > Leaders | COM |
| More fields: sheet number, sheet name, date | Insert > Data | COM |

Nobody has asked for these yet. One that is wanted becomes an issue and goes on the [ROADMAP](ROADMAP.md).

<details><summary><b>The ten gaps of 2026-11-21, all built, with their issues</b></summary>

| # | Gap then | Tool now | Issue |
|---|---|---|---|
| 1 | Trim, extend, fillet, chamfer, break, join | `trim_extend`, `fillet_chamfer`, `break_curve`, `join_curves` | [#103](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/103), [#52](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/52) |
| 2 | Change the shape of what is drawn | `stretch`, `edit_vertex`, `lengthen` | [#49](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/49), [#154](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/154) |
| 3 | Attach an image or a PDF, and clip | `attach_underlay`, `clip_reference` | [#104](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/104) |
| 4 | Explode and draw order | `explode`, `draw_order` | [#105](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/105) |
| 5 | Copy between open drawings | `copy_from_drawing` | [#106](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/106) |
| 6 | PDF of a folder, and a sheet list | `publish_pdf`, `sheet_set` | [#67](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/67), [#66](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/66) |
| 7 | Layer states, isolate, merge | `layer_states`, `isolate_layers`, `merge_layers` | [#107](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/107) |
| 8 | Annotative text, dimensions, multileaders | `annotation_scales` | [#108](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/108), [#65](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/65) |
| 9 | A 2D section from a 3D model; Flatshot | `section_plane`, `flatten_views` | [#109](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/109), [#54](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/54) |
| 10 | Groups and match properties | `group`, `match_properties` | [#110](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/110), [#111](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/111) |

Just below them, built too: Overkill ([#112](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/112), [#159](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/159)), PDF Import ([#113](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/113)), eTransmit ([#114](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/114)),
attribute definitions ([#115](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/115)), dimension space and break ([#116](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/116)), Data Link to Excel ([#117](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/117)), Boundary
([#118](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/118)), multileader and table styles ([#68](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/68)), and the small ones of [#119](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/119) except those in [#216](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/216).

</details>

## Heron's own tools, no ribbon button

The other tools have no button of their own in AutoCAD. With the tables above, all 204 are on this page.

| For | Tools |
|---|---|
| The connection and this chat | `status`, `use_autocad`, `activity`, `undo_last`, `companion` |
| "Why not?" and "what went wrong?" | `why`, `gaps` |
| Your answers and check lists | `project_notes`, `checklist_report`, `check_folder`, `share_checklist` |
| Files, with AutoCAD closed | `read_file` |
| Settings and styles | `get_variable`, `list_styles`, `create_linetype`, `create_hatch_pattern` |
| Drafting helpers | `super_hatch`, `label_segment_lengths` |

## See also

[The tool catalogue](TOOL-CATALOGUE.md) · [03 - Tools reference](03-tools-reference.md) · [05 - Known limits](05-known-limits.md) · [ROADMAP](ROADMAP.md)
