# 10 - Complex geometry, annotation and 3D

How to get a whole shape from a few numbers, dimensions and notes a drawing office would accept, and 3D models, with views, sections and a render
set-up from them. Each section starts with what to say to Claude. The tool names and options after it are for power users and AI agents.

New here? Read the short guide first: [3D and render](guides/3d-and-render.md).

| I want to | Go to |
|---|---|
| draw a flange, a slot, a stair, a flat pattern | [1. Simple words, complex geometry](#1-simple-words-complex-geometry) |
| model a duct run or a pipe spool in 3D | [Duct runs and pipe spools](#duct-runs-and-pipe-spools-in-3d) |
| dimension a whole row of things | [2. Dimensions](#2-dimensioning-a-run-not-a-dimension) |
| add labels, a schedule, a revision cloud | [3. Annotation](#3-annotation-that-needs-more-than-one-object) |
| make and cut solids, find clashes, get a weight | [4. 3D](#4-3d) |
| get plan, front and side views, or a section, from the model | [From the model back to the drawing](#from-the-model-back-to-the-drawing) |
| set up materials, a camera and lights | [Get ready to render](#get-ready-to-render) |
| copy a whole example | [5. A bracket](#5-a-worked-example-a-bracket-dimensioned-and-modelled) |

**The levels in the tables:** *Read* and *View* work with every padlock off. *Change* needs **Changes** on.

**Since 1.11.0** marks what 1.10.0 and older do not have. Most of this page was seen working in AutoCAD 2027. Not run yet: glass and glowing
materials in a render (K10, K11), a light inside a block (K7), a time limit for a render (BW8), and a few more. Row by row:
[NEEDS-CHECKING](NEEDS-CHECKING.md) (groups E, F, H and AH for shapes and 3D, AB for dimensions, K, AE and BW for the render set-up).

---

## 1. Simple words, complex geometry

> A 200 flange, 8 holes on a 160 PCD.

> A slot 120 long, 40 wide.

> The flat pattern for that 200 to 100 reducer, 150 high.

> A 1200 wide stair, 14 risers at 175, going 280.

Each of those is a page of construction geometry by hand, and one call here:

```python
autocad_make_shape(shape="flange",
                   settings={"outer_diameter": 200, "bolt_count": 8,
                             "pitch_diameter": 160, "hole_diameter": 18, "bore": 100},
                   layer="M-PIPE", centreline_layer="M-PIPE-CNTR")
```

| Group | Shapes |
|---|---|
| **Plain** | polygon, hexagon (sized across the flats, as a spanner is), star, slot, rounded_rectangle, spiral, zigzag |
| **Fabrication** | flange, bolt_circle, steel_section (i, h, c, l, t, shs, rhs, chs), gear, **cone_development**: the flat pattern for a reducer |
| **MEP** | elbow (with its centreline), duct_transition, grating |
| **Building** | stair (section or plan), ladder, truss |
| **Drawing marks** | detail_bubble, section_mark, north_arrow, scale_bar, level_mark, revision_tag |
| **3D, as solids** | duct_run (rectangular or round, with a bend at each corner), pipe_spool (pipe, elbows, flanges) |

The settings of each shape are in the tool's own help: [`autocad_make_shape`](tools/drawing-and-coordinates.md#autocad_make_shape).

- **An arc stays part of its shape.** A slot, a rounded corner, an elbow and a flat pattern are **one polyline with bulges**, not a pile of loose
  arcs. So they select, offset and plot as one object.
- **Look first.** `dry_run=true` gives the geometry back and draws nothing.
- **Your office block is better.** The drawing marks are for a drawing with no block library at hand. When you have one, use
  `autocad_insert_block`: it carries your own lineweights and attributes.

### Duct runs and pipe spools, in 3D

> The 600 x 400 supply duct from the shaft, along the corridor, up through the slab.

> A 4 inch spool, flange to flange, two elbows, and the cut lengths.

```python
autocad_make_shape(shape="pipe_spool",
                   settings={"points": [[0, 0, 0], [2000, 0, 0], [2000, 0, 1500]],
                             "outside_diameter": 114.3, "wall": 6.02,
                             "flange_diameter": 229, "flange_thickness": 24,
                             "bolt_count": 8, "pitch_diameter": 190.5, "hole_diameter": 19},
                   layer="P-SPOOL", centreline_layer="P-SPOOL-CNTR")
autocad_make_shape(shape="duct_run",
                   settings={"points": [[0, 0, 3000], [5000, 0, 3000], [5000, 4000, 3000]],
                             "width": 600, "height": 400},
                   layer="M-DUCT")
```

- **The points are the centreline through the corners**, as a services drawing gives it.
- **Each corner gets a bend.** Its radius, on the centreline, is 1.5 x the outside diameter for a pipe, 1.5 x the diameter for a round duct, and 1 x
  the duct's size for a rectangular one. `bend_radius` changes it.
- **The answer lists each pipe's cut length**: the leg, less what the bends and the flanges take. A bend takes radius x tan(angle / 2) at each end.
- **Every straight, bend and flange is its own solid**, as it is fabricated. `join=true` makes one solid. `wall` makes it hollow.
- A rectangular duct keeps its width level on the first leg, and goes round every bend without twisting.
- A spool has flanges at both ends. `flanges` can be `start`, `end` or `none`.

Heron checks each piece in AutoCAD against the box it should fill. A piece that landed anywhere else is reported ([D-94](DECISIONS.md)).

<details>
<summary><b>For developers: how a shape is made, and the flat pattern's arithmetic</b></summary>

<br>

Every shape is a function in [`acad/shapes.py`](../src/autocad_mcp/acad/shapes.py) that returns a list of operations for `autocad_batch_draw`. So
the geometry is checked without AutoCAD, and it is drawn by the one way that is already fast, already one undo step, and already knows the UCS
([D-30](DECISIONS.md)). The 3D runs work each piece out in its own frame and place it with one matrix, all in Python. Their tests check that every
piece ends where the next begins, and that every bend leaves the way the next straight runs.

**The flat pattern.** A cone with its top cut off rolls out as part of a ring. With a slant length L and radii R1 (bottom) and R2 (top), the part
runs from `L*R2/(R1-R2)` out to `L*R1/(R1-R2)`, and opens to an angle of `2*pi*(R1-R2)/L`. The test that matters: **the arcs are exactly as long as
the circles they wrap round**. `tests/test_shapes.py` checks that on four reducers.

A piece so shallow that it opens to 350 degrees or more is refused. One bulge of a polyline is `tan(sweep/4)`, which runs away close to a full
circle. Such a piece is nearer a flat ring than a cone.

</details>

---

## 2. Dimensioning a run, not a dimension

> Dimension this row of columns, 500 below, with the overall.

> Space these dimensions 8 mm apart on paper.

```python
autocad_dimension_run(points=[[0, 0], [3000, 0], [7500, 0], [12000, 0]],
                      mode="chain", axis="horizontal", offset=-500, include_overall=true)
```

| Tool | Level | What it does |
|---|---|---|
| `autocad_dimension_run` | Change | A whole run at once. `mode`: `chain` (AutoCAD's Continue), `baseline` (each back to the first, each on its own line), `overall`, or `ordinate` from a datum |
| `autocad_add_dimension` | Change | One dimension: aligned, horizontal, vertical, radial, diametric or angular |
| `autocad_add_centre_marks` | Change | The cross on every circle and arc, by handle or by layer. `extend` makes full centre lines |
| `autocad_space_dimensions` | Change | AutoCAD's DIMSPACE, for dimensions already there: moves a stack to even spacing, or lines it up (spacing 0) |
| `autocad_break_dimensions` | Change | AutoCAD's DIMBREAK: a gap where another object crosses a dimension. `remove` takes it off |

- **The points can be in any order.** Heron puts them in order along the run first.
- **The sum is checked.** Heron works out every distance itself and asks AutoCAD too. If the two do not agree, the answer says so.
- **An ordinate run needs the UCS origin at its datum**, because AutoCAD measures ordinates from there. Move it with `autocad_set_ucs`.
- **A detail at another scale takes its own style.** `dim_style="DIM-1-5"` draws the run in that style, at that style's scale. The drawing's own
  style and DIMSCALE stay as they are ([D-80](DECISIONS.md), [#37](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/37)).
- **Centre marks are lines**, because AutoCAD's programming interface cannot make a real centre mark. They go on the layer you ask for.

<details>
<summary><b>For developers: why DIMSPACE and DIMBREAK go another way</b></summary>

<br>

COM cannot move the line of a rotated dimension without its extension line origins too. So the plug-in reads where each dimension line is and moves
it, and Python works the spacing out. The base dimension stays. Every other one keeps its side of it, and its order out from it. A dimension break has
no call in AutoCAD's interface at all, so Heron types DIMBREAK, with each dimension picked by its handle ([D-80](DECISIONS.md)). To make a style
current and then put the old one back wipes the DIMSCALE that `autocad_drawing_setup` set, so a run sets the style on each dimension instead.

</details>

---

## 3. Annotation that needs more than one object

> Label these five valves in a column on the right.

> One note, "4 No. M16 BOLTS", with an arrow to each hole.

> Make a valve schedule from the block attributes.

> Put a revision cloud round this duct.

| Tool | Level | What it does |
|---|---|---|
| `autocad_add_label` | Change | One label: text with a leader that ends under it |
| `autocad_batch_labels` | Change | A whole column of labels in one call. It says when leaders cross |
| `autocad_add_multileader` | Change | One note with **as many arrows as it needs**. It carries text or a block |
| `autocad_add_table` | Change | A schedule as a real AutoCAD table, with a title and headings. `autocad_extract_attributes` gives the rows |
| `autocad_table_from_excel` | Change | A table from an Excel sheet. `autocad_update_table_links` reads the sheet again |
| `autocad_add_revision_cloud` | Change | A cloud round an outline, a rectangle, or **round an object** |

**The cloud** is one polyline with arcs of an even size that always bulge outward, whichever way round the outline was drawn. It looks like
AutoCAD's own REVCLOUD.

**Annotative.** `annotative=true` on `autocad_add_text`, `autocad_add_mtext`, `autocad_add_dimension`, `autocad_dimension_run` and
`autocad_add_multileader` makes the new object annotative at the drawing's current annotation scale. Give its size in drawing units: 125 for 2.5 mm
at 1:50. The answer gives the paper height to check. `autocad_annotation_scales` adds scales to objects already there and takes them off, and
`autocad_list_annotation_scales` reads them. The plug-in does this, because COM cannot reach an object's scales ([D-81](DECISIONS.md)).

**Styles.** `autocad_create_styles` makes a multileader style or a table style ([D-104](DECISIONS.md)). Or bring your office's own in with
`autocad_import_from_drawing`. If a style is not in the drawing, the tool says so by name.

---

## 4. 3D

> Extrude this outline 200 up.

> Cut the four bolt holes out of the plate.

> Does the ductwork clash with the steel?

> What is the volume of this solid?

> Show it from the south-west with hidden lines, and give me a picture.

### Make a solid

| Tool | Level | What it does |
|---|---|---|
| `autocad_add_solid` | Change | Box, wedge, cylinder, cone, sphere, torus, elliptical cylinder or cone, **placed by the centre of its base** (a sphere and a torus by their own centre) |
| `autocad_extrude_profile` | Change | A closed outline into a solid: `height` with an optional `taper`, `revolve_angle` about an axis, or `path_handle` to sweep it along a curve |
| `autocad_loft` | Change | A solid through closed outlines in order, for example from a rectangle to a circle. Open outlines, or `surface=true`, give a surface |
| `autocad_add_pyramid` | Change | 3 to 32 sides, with a point or a flat top, or wider at the top as a hopper |
| `autocad_add_polysolid` | Change | A wall of a width and a height along a flat path: centred on it, to its left or right, or `inside` or `outside` a closed outline |
| `autocad_draw_3d_path` | Change | A pipe or cable route as one 3D polyline, or a helix from its radius, turns and rise |
| `autocad_add_surface`, `autocad_add_mesh` | Change | A flat surface, or one through two sets of crossing curves; a mesh shape, or a mesh from a solid |

**A solid stands on its base.** A cylinder 300 high at level 0 goes from 0 to 300. AutoCAD's own calls place it by its middle; Heron works that out,
and the answer gives both points.

**Your outline stays** after an extrude, because it is often the 2D section you still want. `keep_profile=false` removes it.

**A bund wall is a polysolid.** Draw the bund's outline as a closed polyline. `side="inside"` keeps the outside face of the wall on your line,
whichever way round you drew it. A kerb or an upstand is the same, only lower.

### Change a solid

| Tool | Level | What it does |
|---|---|---|
| `autocad_solid_boolean` | Change | `union`, `subtract`, `intersect`. A plate with holes is a box minus some cylinders |
| `autocad_slice_solid` | Change | Cuts solids with a plane, for example at a level. Keeps one side or both |
| `autocad_fillet_solid_edges`, `autocad_chamfer_solid_edges` | Change | Rounds or bevels edges: all, the vertical ones, round the top |
| `autocad_shell_solid` | Change | Hollows a solid to a wall thickness, with some faces open: a tank, a tray |
| `autocad_press_pull_faces` | Change | Pulls a face out or pushes it in |
| `autocad_edit_solid_faces` | Change | Offsets, tapers, moves or deletes faces |
| `autocad_imprint_solid` | Change | Splits a face along lines that touch it, so one part can be pulled on its own |
| `autocad_separate_solid` | Change | One solid of pieces that do not touch becomes one solid for each piece |
| `autocad_thicken_surface` | Change | A surface into a solid |
| `autocad_transform_3d` | Change | Moves, rotates, mirrors or arrays in 3D |

**`union`, `subtract` and `intersect` use the other solids up.** The first solid stays and is changed; the others go, as with AutoCAD's own
commands. Every handle is checked before anything is touched, so a wrong one leaves the drawing as it was. The answer gives the volume before and
after, so a cut that removed nothing shows.

**Imprint, then pull.** For a plinth with a raised pad: imprint the pad's rectangle on the top, list the faces, then pull the new face by its number.
The answer says how many faces there were before and after, so a rectangle that missed the top shows at once ([D-113](DECISIONS.md)).

```python
autocad_add_polysolid(path="<the bund outline>", side="inside", width=200, height=1200)
autocad_imprint_solid(handle="<plinth>", objects=["<pad rectangle>"])
autocad_list_solid_faces_and_edges(handle="<plinth>")   # find the new face's number
autocad_press_pull_faces(handle="<plinth>", faces=[6], distance=100)
```

### Measure and check

| Tool | Level | What it does |
|---|---|---|
| `autocad_solid_properties` | Read | Volume, centroid, bounding box, moments. Volume times density is the weight |
| `autocad_check_interference` | Change | Every place where solids run through each other, with the volume of the overlap. It needs **Changes** even for the list only |
| `autocad_list_solid_faces_and_edges` | Read | The numbers of a solid's faces and edges |

### Look at it

| Tool | Level | What it does |
|---|---|---|
| `autocad_set_3d_view` | View | Looks from `top`, `front`, `sw_iso` and so on, in a visual style. No object moves ([D-31](DECISIONS.md)) |

```python
autocad_set_3d_view(direction="sw_iso", visual_style="hidden")
autocad_preview()                                                # now the picture is worth having
autocad_set_3d_view(direction="top", visual_style="2dwireframe") # back to normal drafting
```

### From the model back to the drawing

> Make flat views of this spool beside it.

> Cut a section through these two points and put it on the right.

```python
autocad_flatten_views(handles=["<the spool's pieces>"], insert_at=[4000, 0], layer="M-SHOP")   # front, plan above, side
autocad_section_plane(points=[[2500, -1000], [2500, 5000]], insert_at=[8000, 0])
```

| Tool | Level | What it does |
|---|---|---|
| `autocad_flatten_views` | Change | Front, top and side views of solids as 2D lines, hidden lines removed, one block for each view, lined up. AutoCAD calls this FLATSHOT or SOLPROF |
| `autocad_section_plane` | Change | A section through the model, as a block: the cut outlines, the hatch, and what is beyond. The section plane stays in the model. AutoCAD calls this SECTIONPLANE |

- **Flat views** are in **third angle** (plan above, right view on the right), or `projection="first"`. `hidden_lines=true` adds the hidden lines,
  dashed, on layer HIDDEN ([D-152](DECISIONS.md)).
- **Two points** give a vertical cut that **looks to the left** when you walk from the first point to the second. `look_towards` names the other side.
- **Three points at one level** give a plan cut that looks down, with north up.
- **A section line with jogs:** `jogged=true`, and the points are its corners in plan. On the sheet each leg stands beside the last at true size, and
  the jogs are not drawn.
- **A big cut face prints as a black block?** `large_cut_area` and `large_cut_scale` give it a line pattern. **Since 1.11.0.**

<details>
<summary><b>For developers: a flat view is a section that cuts nothing</b></summary>

<br>

AutoCAD's section object can give back the 2D view of what is beyond its plane, hidden lines removed. Put the plane outside the model, on the
viewer's side, and that view is FLATSHOT's. So one way serves both a section and an elevation. Which way each looks is worked out in Python and
checked offline ([D-95](DECISIONS.md)). A flat view with hidden lines is made twice, without and with them, and what the second adds is drawn
dashed.

</details>

### Get ready to render

> Make a concrete material and put it on the floor.

> A camera in the corner of the room, 1600 high, looking at the window, 24 mm lens.

> Sun for Doha, 21 June, 10 in the morning.

**Heron sets the render up. You press Render.** Heron never starts a render itself, because its boxes would stop AutoCAD
([D-87](DECISIONS.md)). A picture from Heron (a preview) is **not** a render: it shows no sun and no shadows.

| Step | Tool | Level | Good to know |
|---|---|---|---|
| Materials | `autocad_create_material`, `autocad_apply_material`, `autocad_list_materials` | Change, Change, Read | A picture on a material needs its real size (`texture_size`), or it looks flat. Apply by handle or by layer. **Since 1.11.0** `autocad_create_layer` can give a layer its `material` |
| Camera | `autocad_add_camera_view` | Change | `eye` and `target`, each with its height. `lens`: 24 for a whole room, 50 is normal |
| Save the angle on screen | `autocad_save_view(from_screen=true)` | Change | For a view you turned by hand |
| Lights | `autocad_add_light` | Change | A point, a spot, a web (from the maker's `.ies` file) or a distant light, in lumens, candela or lux. The drawing must use photometric lights (`LIGHTINGUNITS` 2) |
| | `autocad_change_light` | Change | A light that is there: brightness, colour, aim, place, shadows. **Since 1.11.0** |
| | `autocad_switch_lights` | Change | On and off: lights by name, all lights, the sun, AutoCAD's default lighting |
| | `autocad_list_lights` | Read | Every light, and why a render may come out dark |
| Sun | `autocad_set_sun` | Change | Date, clock time, `latitude`, `longitude`, `utc_offset`, summer time |
| Brightness | `autocad_set_render_exposure` | Change | `exposure` -6 to 21: **lower is brighter**. `white_balance` 1000 to 20000 |
| Quality | `autocad_set_render_quality` | Change | `draft`, `good`, `best`, or a number of levels or minutes. **Since 1.11.0** |

Then save the drawing and press **Render** in AutoCAD. You choose the picture's size in pixels there. For the place on the map, `autocad_geo_location`
puts a location marker in the drawing.

---

## 5. A worked example: a bracket, dimensioned and modelled

A plate of 200 x 120 x 12 with four holes of 14, in plan first and then in 3D.

```python
autocad_status()                                      # units, and the UCS
autocad_make_shape(shape="rounded_rectangle",
                   settings={"width": 200, "height": 120, "radius": 15},
                   layer="S-FRAM")                    # the outline, one object, lower left corner at 0,0
autocad_batch_draw(operations=[
  {"type": "circle", "center": [30, 30],  "radius": 7, "layer": "S-FRAM"},
  {"type": "circle", "center": [170, 30], "radius": 7, "layer": "S-FRAM"},
  {"type": "circle", "center": [170, 90], "radius": 7, "layer": "S-FRAM"},
  {"type": "circle", "center": [30, 90],  "radius": 7, "layer": "S-FRAM"},
])
autocad_add_centre_marks(layer_filter="S-FRAM", extend=5, layer="G-ANNO-CNTR")
autocad_dimension_run(points=[[0, 0], [30, 0], [170, 0], [200, 0]],
                      mode="chain", axis="horizontal", offset=-40, include_overall=true, layer="G-ANNO-DIMS")
autocad_dimension_run(points=[[0, 0], [0, 30], [0, 90], [0, 120]],
                      mode="chain", axis="vertical", offset=-40, include_overall=true, layer="G-ANNO-DIMS")
autocad_add_multileader(landing=[260, 60], arrows=[[177, 30], [177, 90]],
                        text="4 No. 14 DIA HOLES", layer="G-ANNO-TEXT")

autocad_extrude_profile(handles=["<the outline>"], height=12)    # the plate, now in 3D
autocad_extrude_profile(handles=["<a hole>"], height=12)         # once for each of the four holes
autocad_solid_boolean(operation="subtract", handle="<the plate>",
                      others=["<hole 1>", "<hole 2>", "<hole 3>", "<hole 4>"])
autocad_solid_properties(handles=["<the plate>"])                # the volume, for the weight
autocad_set_3d_view(direction="sw_iso", visual_style="hidden")
autocad_preview()
```

The prompt `model_part` gives an AI agent the same steps for the 3D part.

---

**Next:** [Every shape and drawing tool](tools/drawing-and-coordinates.md) · [Dimensions](tools/dimensions.md) ·
[3D, lights and rendering set-up](tools/3d-lights-and-rendering-set-up.md) · [All documents](README.md)
