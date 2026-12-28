# Drawing and coordinates

<!-- Made by tools/make_tool_catalogue.py from the live tool list. Do not edit by hand: run `python tools/make_tool_catalogue.py` instead. tests/test_tool_catalogue.py fails when this file is stale. -->

Lines, circles, polylines, hatches, standard shapes, and the coordinate system they are drawn in.

[All tools](../TOOL-CATALOGUE.md) · [How Heron's tools work](../TOOL-CATALOGUE.md#how-herons-tools-work-the-same-for-every-tool) · [Buttons and padlocks](../guides/buttons-and-padlocks.md)

**On this page:** [`autocad_add_construction_line`](#autocad_add_construction_line) · [`autocad_add_donut`](#autocad_add_donut) · [`autocad_add_hatch`](#autocad_add_hatch) · [`autocad_add_region`](#autocad_add_region) · [`autocad_add_revision_cloud`](#autocad_add_revision_cloud) · [`autocad_add_wipeout`](#autocad_add_wipeout) · [`autocad_batch_draw`](#autocad_batch_draw) · [`autocad_convert_points`](#autocad_convert_points) · [`autocad_create_hatch_pattern`](#autocad_create_hatch_pattern) · [`autocad_divide_curve`](#autocad_divide_curve) · [`autocad_draw_arc`](#autocad_draw_arc) · [`autocad_draw_circle`](#autocad_draw_circle) · [`autocad_draw_ellipse`](#autocad_draw_ellipse) · [`autocad_draw_line`](#autocad_draw_line) · [`autocad_draw_multiline`](#autocad_draw_multiline) · [`autocad_draw_point`](#autocad_draw_point) · [`autocad_draw_polyline`](#autocad_draw_polyline) · [`autocad_draw_rectangle`](#autocad_draw_rectangle) · [`autocad_draw_spline`](#autocad_draw_spline) · [`autocad_drawing_setup`](#autocad_drawing_setup) · [`autocad_get_ucs`](#autocad_get_ucs) · [`autocad_import_pdf`](#autocad_import_pdf) · [`autocad_make_shape`](#autocad_make_shape) · [`autocad_set_ucs`](#autocad_set_ucs) · [`autocad_super_hatch`](#autocad_super_hatch) · [`autocad_trace_boundary`](#autocad_trace_boundary)

### `autocad_add_construction_line`

**What it does.** Draw a construction line (XLINE, endless both ways) or a ray (RAY, endless one way).
For setting-out: grid and centre references, a line at an angle to work from. They plot like lines, so put them on a no-plot layer. Points are world coordinates.

**The problem it solves.**
- "a vertical setting-out line through the riser at 4500,2200" -> base=[4500, 2200], angle=90.
- "a ray from the pump outlet towards the tank" -> kind='ray', base at the outlet, through at the tank.
- *Not for:* the line should stop somewhere - autocad_draw_line.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. Needs the **Changes** padlock ON (Heron tab > Settings > Changes).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. In **Settings**, turn **Changes** ON (each asks first). They are all OFF when AutoCAD starts, unless you saved your own default.
3. Ask Claude, for example: *"a vertical setting-out line through the riser at 4500,2200"*
4. Read the first line of the answer, then ask for a preview to look at the result.

**What it needs from you.**
- Needs `base`: A point the line runs through, as [x, y] or [x, y, z]. A ray starts here.
- Optional: `through`, `angle`, `kind`, `layer`, `color`, `linetype`, `space`.

**The result to expect.**
- One line first (DONE, NOTHING CHANGED, REFUSED or OUTCOME UNKNOWN), then what was made or changed.
- It is one undo step. Add `dry_run=true` to try it first: it runs, reports, and Heron goes back to its UNDO mark.
- Technical shape of the answer: `JSON: {"created": true, "handle", "type": "xline" | "ray", "layer", "base_point", "direction", "angle_degrees"}`

**Limits and versions.**
- The plug-in only guards it (padlocks, Keep or Discard); the work itself is done over COM.

**Live proof.** **PASS** in AutoCAD 2027 (rows AP1).

### `autocad_add_donut`

**What it does.** Draw donuts, or filled dots (inside 0), the same object AutoCAD's DONUT makes.
Each is a closed polyline of two half circles with one width: the line runs midway between the two diameters and is as wide as the gap. All of them in one undo step.

**The problem it solves.**
- "a filled 3 mm dot at every pipe junction on the schematic" -> centers=[...], outside_diameter=3.
- "a ring 150 outside, 100 inside at each sleeve" -> outside_diameter=150, inside_diameter=100.
- *Not for:* you want a plain unfilled circle - autocad_draw_circle; a hatched circle - autocad_add_hatch.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. Needs the **Changes** padlock ON (Heron tab > Settings > Changes).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. In **Settings**, turn **Changes** ON (each asks first). They are all OFF when AutoCAD starts, unless you saved your own default.
3. Ask Claude, for example: *"a filled 3 mm dot at every pipe junction on the schematic"*
4. Read the first line of the answer, then ask for a preview to look at the result.

**What it needs from you.**
- Needs `centers`: One or more centres, each [x, y] or [x, y, z]. DONUT asks for centres again and again; give them all here.
- Needs `outside_diameter`: Outside diameter, in drawing units.
- Optional: `inside_diameter`, `layer`, `color`, `space`.

**The result to expect.**
- One line first (DONE, NOTHING CHANGED, REFUSED or OUTCOME UNKNOWN), then what was made or changed.
- It is one undo step. Add `dry_run=true` to try it first: it runs, reports, and Heron goes back to its UNDO mark.
- Technical shape of the answer: `JSON: {"created": n, "handles", "type": "polyline", "width", "centreline_radius", "verified"}`

**Limits and versions.**
- The plug-in only guards it (padlocks, Keep or Discard); the work itself is done over COM.

**Live proof.** **PASS** in AutoCAD 2027 (rows AP5).

### `autocad_add_hatch`

**What it does.** Fill a closed boundary with a solid fill or a hatch pattern.
The boundary must already exist and be closed — draw it first with autocad_draw_polyline (closed=true), autocad_draw_rectangle or autocad_draw_circle, then pass the handle that tool returned. Several outlines, each closed on its own, are sorted by what lies inside what (point in polygon, not bounding boxes): each outline inside no other is a hatch of its own, and an outline inside it is left empty as its island. Pieces side by side, touching or overlapping each get their own hatch.

**The problem it solves.**
- "hatch that slab as concrete" -> pattern="AR-CONC" round the slab's boundary.
- You want a solid fill - pattern="SOLID".
- "fill these four wall pieces" - pass all their outlines; each piece gets its own hatch in one call.
- "hatch the slab but not the shaft openings" - the slab outline and the openings' outlines together; the openings stay empty.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. Needs the **Changes** padlock ON (Heron tab > Settings > Changes).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. In **Settings**, turn **Changes** ON (each asks first). They are all OFF when AutoCAD starts, unless you saved your own default.
3. Ask Claude, for example: *"hatch that slab as concrete"*
4. Read the first line of the answer, then ask for a preview to look at the result.

**What it needs from you.**
- Needs `boundary_handles`: Handles of the CLOSED entities forming the hatch boundary — closed polylines, circles or ellipses. Several separate pieces each get their own hatch.
- Optional: `pattern`, `scale`, `angle`, `associative`, `layer`, `color`, `space`.

**The result to expect.**
- One line first (DONE, NOTHING CHANGED, REFUSED or OUTCOME UNKNOWN), then what was made or changed.
- It is one undo step. Add `dry_run=true` to try it first: it runs, reports, and Heron goes back to its UNDO mark.
- Technical shape of the answer: `JSON: {"created": true, "handle": str, "type": "hatch", "layer": str, "pattern": str, "area": float, "islands": int}. Several pieces add "handles" (one hatch each), "hatches" ([{"handle", "area", "outer", "islands"}]) and a "note".`

**Limits and versions.**
- Names the offending handle when a boundary entity is an open shape, which is the usual cause of a failed hatch.
- When AutoCAD refuses a loop, the hatch it had begun is erased and the refusal says nothing was kept: no empty hatch is left on layer 0.
- The plug-in only guards it (padlocks, Keep or Discard); the work itself is done over COM.

**Live proof.** **PARTLY**: rows S4, BL2 passed in AutoCAD 2027; not run yet: G10.

### `autocad_add_region`

**What it does.** Turn closed outlines into regions (REGION), each with its area, perimeter and centre.
A region is a flat face: its area and centre can be read, it can be extruded, and holes can be cut out of it. AutoCAD makes one region per closed loop. The regions go in the outlines' own space. One undo step.

**The problem it solves.**
- "make that slab outline a region so I can take its area and centre" -> handles=[the outline].
- "turn the plant room walls (lines meeting end to end) into one face" -> handles=all the lines.
- *Not for:* you only want an area - autocad_polyline_info or autocad_measure. To cut shafts out of a region afterwards: autocad_solid_boolean subtract (it takes regions). For a hatch: autocad_add_hatch.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. Needs the **Changes** padlock ON (Heron tab > Settings > Changes).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. In **Settings**, turn **Changes** ON (each asks first). They are all OFF when AutoCAD starts, unless you saved your own default.
3. Ask Claude, for example: *"make that slab outline a region so I can take its area and centre"*
4. Read the first line of the answer, then ask for a preview to look at the result.

**What it needs from you.**
- Needs `handles`: The closed outlines: closed polylines, circles, ellipses, closed splines, or lines and arcs that meet end to end in a closed loop.
- Optional: `erase_outlines`, `layer`, `color`.

**The result to expect.**
- One line first (DONE, NOTHING CHANGED, REFUSED or OUTCOME UNKNOWN), then what was made or changed.
- It is one undo step. Add `dry_run=true` to try it first: it runs, reports, and Heron goes back to its UNDO mark.
- Technical shape of the answer: `JSON: {"created": n, "regions": [{"handle", "area", "perimeter", "centroid"}], "erased_outlines": [...]}`

**Limits and versions.**
- The plug-in only guards it (padlocks, Keep or Discard); the work itself is done over COM.

**Live proof.** **PASS** in AutoCAD 2027 (rows AP2, AP3, AP4, BG8).

### `autocad_add_revision_cloud`

**What it does.** Draw a revision cloud, as one polyline with its arcs bulging outward.
Say what to cloud: a boundary, a rectangle, or an object — clouding round an object's own extents is what a revision usually means. The arcs come out an even size because the spacing is adjusted to divide the boundary exactly, so the last arc is never a stub. Same object AutoCAD's own REVCLOUD makes: a polyline with bulges, so it selects, moves and plots as one thing. One undo step.

**The problem it solves.**
- "cloud this detail, revision B" — handle=, margin about 5 mm of paper, colour red.
- "cloud the area I just changed" — corner1/corner2.
- *Not for:* you want the revision note too — add that with autocad_add_multileader or the 'revision_tag' shape.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. Needs the **Changes** padlock ON (Heron tab > Settings > Changes).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. In **Settings**, turn **Changes** ON (each asks first). They are all OFF when AutoCAD starts, unless you saved your own default.
3. Ask Claude, for example: *"cloud this detail, revision B"*
4. Read the first line of the answer, then ask for a preview to look at the result.

**What it needs from you.**
- Optional: `points`, `corner1`, `corner2`, `handle`, `handles`, `arc_length`, `margin`, `closed`, `layer`, `color`, and 2 more.

**The result to expect.**
- One line first (DONE, NOTHING CHANGED, REFUSED or OUTCOME UNKNOWN), then what was made or changed.
- It is one undo step. Add `dry_run=true` to try it first: it runs, reports, and Heron goes back to its UNDO mark.
- Technical shape of the answer: `JSON: {"created": int, "handles": [str], "arcs": int, "space", "layout", "boundary": [[x, y]], "arc_length": float, "from": str}`

**Limits and versions.**
- Says so when the thing named reports no extents to cloud round.
- An arc length that would need thousands of arcs is refused with the count, rather than filling the drawing.
- Uses the plug-in for speed when it can; otherwise it does the same job over COM.

**Live proof.** **PASS** in AutoCAD 2027 (rows E20, BL1, CO30).

### `autocad_add_wipeout`

**What it does.** Mask an area with a wipeout, so what is behind it does not show or plot.
A WIPEOUT, in the space that is current (model or the active layout). Typical: clear the hatch or grid behind a tag, a note or a block. Automation has no call that makes a wipeout, so Heron's plug-in makes it (Wipeout.SetFrom, D-156) with every corner in world coordinates. Typing the WIPEOUT command made no wipeout (#291), so nothing is typed. One undo step.

**The problem it solves.**
- "mask the hatch behind this tag" — the tag's box as points.
- "turn this closed outline into a wipeout" — boundary_handle, erase_boundary=true.
- "hide the wipeout frames" — frames='hide' (or 'show_no_plot' to see them on screen only).
- *Not for:* it is only a text background — autocad_add_label and MText have a background mask of their own.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. Needs the **Changes** padlock ON (Heron tab > Settings > Changes).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. In **Settings**, turn **Changes** ON (each asks first). They are all OFF when AutoCAD starts, unless you saved your own default.
3. Ask Claude, for example: *"mask the hatch behind this tag"*
4. Read the first line of the answer, then ask for a preview to look at the result.

**What it needs from you.**
- Optional: `points`, `boundary_handle`, `erase_boundary`, `frames`, `layer`, `color`.

**The result to expect.**
- One line first (DONE, NOTHING CHANGED, REFUSED or OUTCOME UNKNOWN), then what was made or changed.
- It is one undo step. Add `dry_run=true` to try it first: it runs, reports, and Heron goes back to its UNDO mark.
- Technical shape of the answer: `JSON: {"created": true, "handle": str, "type": "wipeout", "layer": str, "corners": int, "boundary_erased": bool, "not_set": [str]}`

**Limits and versions.**
- Fewer than three corners, corners in a line, an open polyline or one with arcs are refused before AutoCAD is touched.
- Needs Heron's plug-in; with the server on --no-bridge it is refused.
- If the plug-in refuses the outline, nothing is made.
- The plug-in does part of the work (`add_wipeout`, `show`), in the plug-in since **1.9.2**. A plug-in that does not have it refuses it, and nothing is sent.

**Live proof.** **PASS** in AutoCAD 2027 (rows G5, G6).

### `autocad_batch_draw`

**What it does.** Create many entities at once, far faster than one call per entity.
Use this whenever you are drawing more than about ten things — a floor plan, a grid, a hatch pattern of lines, a set of labels. It sends a single AutoLISP script that runs inside AutoCAD, instead of one COM round trip per entity, and the whole batch lands as one undo step. Measured on AutoCAD 2020, 200 lines: 20.3s one at a time through the autocad_draw_* tools, 2.2s through this one — about 9x, or 17x with return_handles=false.

**The problem it solves.**
- "draw this 20 x 15 m grid at 1 m spacing" — 36 lines in one call rather than 36.
- Placing a room's worth of walls, doors and labels together.
- A symbol needs a solid head or a filled half - a hatch operation with the outline's points beside its polyline.
- A border, a key plan or a stamp goes on the sheet itself - space="paper" with that sheet's tab in front.
- *Not for:* creating one or two entities, or when you need the richer validation and per-entity feedback of autocad_draw_* tools.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. Needs the **Changes** padlock ON (Heron tab > Settings > Changes).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. In **Settings**, turn **Changes** ON (each asks first). They are all OFF when AutoCAD starts, unless you saved your own default.
3. Ask Claude, for example: *"draw this 20 x 15 m grid at 1 m spacing"*
4. Read the first line of the answer, then ask for a preview to look at the result.

**What it needs from you.**
- Needs `operations`: Entities to create, in order. Each is an object with a 'type' and that type's fields, plus optional 'layer' and 'color'. Angles are DEGREES.
- Optional: `return_handles`, `coords`, `space`, `quiet`.

**The result to expect.**
- One line first (DONE, NOTHING CHANGED, REFUSED or OUTCOME UNKNOWN), then what was made or changed.
- It is one undo step. Add `dry_run=true` to try it first: it runs, reports, and Heron goes back to its UNDO mark.
- Technical shape of the answer: `JSON: { "created": int, # entities actually made "failed": int, # operations AutoCAD rejected "requested": int, "handles": [str], # in order.`

**Limits and versions.**
- An unknown operation type, or a missing required field, is reported with its index before the batch runs.
- If AutoCAD rejects individual operations (locked layer, degenerate geometry), "failed" counts them and "created" reflects what did land.
- Uses the plug-in for speed when it can; otherwise it does the same job over COM.

**Live proof.** **PARTLY**: rows A8c, A22, A21, D4, D7, E36, AW11, AJ6, AJ7, AJ8, AI4, AI5, AI6, AI7, BL1, BL5, CE1, CI8, CI12 passed in AutoCAD 2027; not run yet: N8, S1, CK4.

### `autocad_convert_points`

**What it does.** Move points between the modeller's UCS and the world coordinates every tool takes.
This is AutoLISP's ``trans``. Use it whenever the modeller gives you coordinates off a drawing with a UCS set: convert first, then draw with the world numbers. Nothing in the drawing changes.

**The problem it solves.**
- "the pump is at 2400,1800 on my rotated plan" — convert, then insert the block at the world point that comes back.
- Reporting a picked world point back in the modeller's own numbers.
- *Not for:* the UCS is the world one; "unchanged" tells you it was.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. No padlock needed: it only reads the drawing. Heron must be pressed (connected).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. Ask Claude, for example: *"the pump is at 2400,1800 on my rotated plan"*
3. Read the answer Claude gives back.

**What it needs from you.**
- Needs `points`: The points to convert, each [x, y] or [x, y, z].
- Optional: `into`, `ucs_name`, `angles`.

**The result to expect.**
- Claude reads the answer back to you in words; nothing in the drawing changes.
- Technical shape of the answer: `JSON: { "into": str, "points": [[x, y, z]], "angles": [float] | null, "ucs": {...}, "unchanged": bool # true when the UCS is the world one }`

**Limits and versions.**
- The plug-in only guards it (padlocks, Keep or Discard); the work itself is done over COM.

**Live proof.** **PASS** in AutoCAD 2027 (rows D3, D7, CO13).

### `autocad_create_hatch_pattern`

**What it does.** Make a custom hatch pattern - a .pat file AutoCAD can hatch with.
For a hatch acad.pat does not have: an insulation or sleeve pattern, an office-standard grid, a dashed fill. One NAME.pat per pattern, which is what AutoCAD needs for a custom pattern; then hatch with autocad_add_hatch(pattern='NAME'). Writes a file, so it needs the Publish padlock as well as Changes.

**The problem it solves.**
- "make a hatch of 45 degree lines 3 apart for the insulation" — preset='lines', angle=45, spacing=3.
- "a 5 mm square grid hatch" — preset='cross', angle=0, spacing=5.
- *Not for:* the pattern is a standard one (ANSI31, AR-CONC, EARTH...) — autocad_add_hatch uses those straight away.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. Needs the **Changes** and **Publish** padlocks ON (Heron tab > Settings).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. In **Settings**, turn **Changes** and **Publish** ON (each asks first). They are all OFF when AutoCAD starts, unless you saved your own default.
3. Ask Claude, for example: *"make a hatch of 45 degree lines 3 apart for the insulation"*
4. Read the first line of the answer, then ask for a preview to look at the result.

**What it needs from you.**
- Needs `name`: Pattern name, also the file name: letters, digits, '-' or '_', up to 31, e.g. 'CHW-INS'.
- Optional: `preset`, `angle`, `spacing`, `dashes`, `families`, `description`, `folder`, `add_to_support_path`, `replace`.

**The result to expect.**
- One line first (DONE, NOTHING CHANGED, REFUSED or OUTCOME UNKNOWN), then what was made or changed.
- A save, an export, a command or AutoLISP cannot be tried with `dry_run`: a file written or a command run cannot be taken back.
- Technical shape of the answer: `JSON: {"file": str, "file_text": str, "support_path_added": bool, "hint": str}, with "warning" and "not_used" when a family had a name that is not read`

**Limits and versions.**
- Spacing 0, more than six dashes, a line over 80 characters or a name that cannot be a file name are refused before anything is written.
- An existing file is not written over without replace=true.
- The plug-in only guards it (padlocks, Keep or Discard); the work itself is done over COM.

**Live proof.** **NOT RUN**: built and tested offline, never run in AutoCAD (rows G10).

### `autocad_divide_curve`

**What it does.** Mark a run like AutoCAD's DIVIDE (N equal parts) or MEASURE (every X), with points or a block.
DIVIDE leaves the ends of an open run free (N parts give N - 1 marks); on a closed run the first mark is on its start point. MEASURE starts at the start (or the end, with from_end) and leaves the short rest at the far end; it puts no mark exactly on the end. Circles start at 0 degrees and go anticlockwise. The marks go in the run's own space. One undo step.

**The problem it solves.**
- "divide that duct run into 6 equal parts with points so I can snap the diffusers" -> segments=6.
- "a support block every 1500 from the start of that pipe" -> interval=1500, block_name='SUPPORT'.
- *Not for:* the blocks should be centred with equal ends - autocad_place_along; positions from a schedule - autocad_place_from_csv.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. Needs the **Changes** padlock ON (Heron tab > Settings > Changes).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. In **Settings**, turn **Changes** ON (each asks first). They are all OFF when AutoCAD starts, unless you saved your own default.
3. Ask Claude, for example: *"divide that duct run into 6 equal parts with points so I can snap the diffusers"*
4. Read the first line of the answer, then ask for a preview to look at the result.

**What it needs from you.**
- Needs `path_handle`: The line, polyline, arc or circle to mark along.
- Optional: `segments`, `interval`, `from_end`, `block_name`, `align`, `rotation`, `scale`, `layer`.

**The result to expect.**
- One line first (DONE, NOTHING CHANGED, REFUSED or OUTCOME UNKNOWN), then what was made or changed.
- It is one undo step. Add `dry_run=true` to try it first: it runs, reports, and Heron goes back to its UNDO mark.
- Technical shape of the answer: `JSON: {"placed": n, "kind": "points" | "block", "handles", "run_length", "step", "left_at_end", "positions"}`

**Limits and versions.**
- The plug-in only guards it (padlocks, Keep or Discard); the work itself is done over COM.

**Live proof.** **PASS** in AutoCAD 2027 (rows AP6, AP7, AP8, AP9, AP10, CO4).

### `autocad_draw_arc`

**What it does.** Draw an arc from a centre, radius and angle range.
Angles are degrees counter-clockwise from East, matching how AutoCAD displays them by default.

**The problem it solves.**
- "the top half of a circle" -> start_angle=0, end_angle=180.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. Needs the **Changes** padlock ON (Heron tab > Settings > Changes).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. In **Settings**, turn **Changes** ON (each asks first). They are all OFF when AutoCAD starts, unless you saved your own default.
3. Ask Claude, for example: *"the top half of a circle"*
4. Read the first line of the answer, then ask for a preview to look at the result.

**What it needs from you.**
- Needs `center`: Centre point as [x, y].
- Needs `radius`: Radius in drawing units.
- Needs `start_angle`: Start angle in DEGREES, counter-clockwise from the positive X axis. 0 is East, 90 is North.
- Needs `end_angle`: End angle in DEGREES. The arc always sweeps counter-clockwise from start_angle to end_angle.
- Optional: `layer`, `color`, `linetype`, `space`, `coords`.

**The result to expect.**
- One line first (DONE, NOTHING CHANGED, REFUSED or OUTCOME UNKNOWN), then what was made or changed.
- It is one undo step. Add `dry_run=true` to try it first: it runs, reports, and Heron goes back to its UNDO mark.
- Technical shape of the answer: `JSON: {"created": true, "handle": str, "type": "arc", "layer": str, "radius": float, "start_angle_degrees": float, "end_angle_degrees": float, "arc_length": float}`

**Limits and versions.**
- The plug-in only guards it (padlocks, Keep or Discard); the work itself is done over COM.

**Live proof.** **PASS** in AutoCAD 2027 (rows AI1, AI3).

### `autocad_draw_circle`

**What it does.** Draw a circle from a centre point and a radius or diameter.
Taking diameter directly avoids the halving mistakes that arise when a drawing calls out pipe, duct or bolt sizes by diameter.

**The problem it solves.**
- "a 300 dia hole at 2000,1500" -> center=[2000,1500], diameter=300.
- *Not for:* you want the hole and its centre lines - draw it, then autocad_add_centre_marks.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. Needs the **Changes** padlock ON (Heron tab > Settings > Changes).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. In **Settings**, turn **Changes** ON (each asks first). They are all OFF when AutoCAD starts, unless you saved your own default.
3. Ask Claude, for example: *"a 300 dia hole at 2000,1500"*
4. Read the first line of the answer, then ask for a preview to look at the result.

**What it needs from you.**
- Needs `center`: Centre point as [x, y].
- Optional: `radius`, `diameter`, `layer`, `color`, `linetype`, `space`, `coords`.

**The result to expect.**
- One line first (DONE, NOTHING CHANGED, REFUSED or OUTCOME UNKNOWN), then what was made or changed.
- It is one undo step. Add `dry_run=true` to try it first: it runs, reports, and Heron goes back to its UNDO mark.
- Technical shape of the answer: `JSON: {"created": true, "handle": str, "type": "circle", "layer": str, "radius": float, "diameter": float, "area": float}`

**Limits and versions.**
- Returns an error if neither radius nor diameter is given, or if both are, rather than silently picking one.
- The plug-in only guards it (padlocks, Keep or Discard); the work itself is done over COM.

**Live proof.** **PARTLY**: rows T4 passed in AutoCAD 2027; not run yet: AL3.

### `autocad_draw_ellipse`

**What it does.** Draw an ellipse from its centre and its two half-axis lengths.

**The problem it solves.**
- "an oval access panel 600 by 400" -> major_radius=300, minor_radius=200 (they are half-axes).

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. Needs the **Changes** padlock ON (Heron tab > Settings > Changes).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. In **Settings**, turn **Changes** ON (each asks first). They are all OFF when AutoCAD starts, unless you saved your own default.
3. Ask Claude, for example: *"an oval access panel 600 by 400"*
4. Read the first line of the answer, then ask for a preview to look at the result.

**What it needs from you.**
- Needs `center`: Centre point as [x, y].
- Needs `major_radius`: Half the ellipse's longest width, in drawing units.
- Needs `minor_radius`: Half the ellipse's shortest width, in drawing units.
- Optional: `rotation`, `layer`, `color`, `space`, `coords`.

**The result to expect.**
- One line first (DONE, NOTHING CHANGED, REFUSED or OUTCOME UNKNOWN), then what was made or changed.
- It is one undo step. Add `dry_run=true` to try it first: it runs, reports, and Heron goes back to its UNDO mark.
- Technical shape of the answer: `JSON: {"created": true, "handle": str, "type": "ellipse", "layer": str, "major_radius": float, "minor_radius": float, "area": float}`

**Limits and versions.**
- Returns an error if minor_radius exceeds major_radius, since AutoCAD would otherwise reject the axis ratio with an opaque COM failure.
- The plug-in only guards it (padlocks, Keep or Discard); the work itself is done over COM.

**Live proof.** **PASS** in AutoCAD 2027 (rows CN1).

### `autocad_draw_line`

**What it does.** Draw a single straight line between two points.
Coordinates are in the drawing's own units — call autocad_status first if you do not know whether the drawing is in millimetres, metres or inches.

**The problem it solves.**
- "draw a 5 m line along X from the origin" -> start=[0,0], end=[5000,0] in a millimetre drawing.
- "a line along the grid" on a turned UCS -> the points as read off the screen, coords="ucs".
- *Not for:* you need several connected segments — use autocad_draw_polyline so they stay one object.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. Needs the **Changes** padlock ON (Heron tab > Settings > Changes).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. In **Settings**, turn **Changes** ON (each asks first). They are all OFF when AutoCAD starts, unless you saved your own default.
3. Ask Claude, for example: *"draw a 5 m line along X from the origin"*
4. Read the first line of the answer, then ask for a preview to look at the result.

**What it needs from you.**
- Needs `start`: Start point as [x, y] or [x, y, z], e.g. [0, 0].
- Needs `end`: End point as [x, y] or [x, y, z], e.g. [1000, 0].
- Optional: `layer`, `color`, `linetype`, `space`, `coords`.

**The result to expect.**
- One line first (DONE, NOTHING CHANGED, REFUSED or OUTCOME UNKNOWN), then what was made or changed.
- It is one undo step. Add `dry_run=true` to try it first: it runs, reports, and Heron goes back to its UNDO mark.
- Technical shape of the answer: `JSON: {"created": true, "handle": str, "type": "line", "layer": str, "length": float, "angle_degrees": float} With coords="ucs" on a UCS that is not the world one: also "converted_from_ucs" (the UCS the points were read in).`

**Limits and versions.**
- The plug-in only guards it (padlocks, Keep or Discard); the work itself is done over COM.

**Live proof.** **PARTLY**: rows AQ16, RV3, BL2, BQ6, CJ10 passed in AutoCAD 2027; not run yet: L5, L7, V3, W5, BG1, BP4.

### `autocad_draw_multiline`

**What it does.** Draw a multiline (MLINE): parallel lines that turn corners together, like a wall.
One object for a run of wall, a double-line duct or a road in plan, with its style, width and justification - the way MLINE draws it. One undo step.

**The problem it solves.**
- "draw a 200 mm wall along these points" — scale=200.
- "MLINE a double line along the grid" — the grid points.
- "draw a double-line duct 400 wide" — scale=400.
- *Not for:* you need a solid wall to cut, hatch or quantify — a closed polyline (autocad_draw_polyline) or autocad_make_shape.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. Needs the **Changes** padlock ON (Heron tab > Settings > Changes).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. In **Settings**, turn **Changes** ON (each asks first). They are all OFF when AutoCAD starts, unless you saved your own default.
3. Ask Claude, for example: *"draw a 200 mm wall along these points"*
4. Read the first line of the answer, then ask for a preview to look at the result.

**What it needs from you.**
- Needs `points`: The vertices, in order, as [[x, y], ...]: a wall's centre line, or its face line with justification 'top' or 'bottom'.
- Optional: `scale`, `justification`, `style`, `closed`, `layer`, `color`, `space`, `coords`.

**The result to expect.**
- One line first (DONE, NOTHING CHANGED, REFUSED or OUTCOME UNKNOWN), then what was made or changed.
- It is one undo step. Add `dry_run=true` to try it first: it runs, reports, and Heron goes back to its UNDO mark.
- Technical shape of the answer: `JSON: {"created": true, "handle": str, "type": "multiline", "layer": str, "style": str, "scale": float, "justification": str, "vertices": int, "not_set": [str]}`

**Limits and versions.**
- A style the drawing does not have is refused before anything is drawn, naming MLSTYLE and autocad_import_from_drawing.
- Automation has no "close" for a multiline, so a closed one is drawn open and Heron's plug-in closes it the way MLINE's Close does, mitring the last corner ("mitred": true).
- The drawing's current multiline style is put back afterwards.
- The plug-in does part of the work (`close_multiline`), in the plug-in since **1.8.0**. A plug-in that does not have it refuses it, and nothing is sent.

**Live proof.** **PASS** in AutoCAD 2027 (rows G3, AI8).

### `autocad_draw_point`

**What it does.** Place a single point object, useful as a survey or setting-out marker.
Points render as a bare dot by default and can be effectively invisible. If the user needs to see them, call autocad_drawing_setup with point_style='x' or 'circle_x'.

**The problem it solves.**
- "mark the survey points from this list" -> one call each, after autocad_drawing_setup sets a point style you can see.
- *Not for:* you want a visible symbol - insert a block instead.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. Needs the **Changes** padlock ON (Heron tab > Settings > Changes).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. In **Settings**, turn **Changes** ON (each asks first). They are all OFF when AutoCAD starts, unless you saved your own default.
3. Ask Claude, for example: *"mark the survey points from this list"*
4. Read the first line of the answer, then ask for a preview to look at the result.

**What it needs from you.**
- Needs `position`: Location as [x, y] or [x, y, z].
- Optional: `layer`, `color`, `space`, `coords`.

**The result to expect.**
- One line first (DONE, NOTHING CHANGED, REFUSED or OUTCOME UNKNOWN), then what was made or changed.
- It is one undo step. Add `dry_run=true` to try it first: it runs, reports, and Heron goes back to its UNDO mark.
- Technical shape of the answer: `JSON: {"created": true, "handle": str, "type": "point", "layer": str, "position": [float, float, float]}`

**Limits and versions.**
- The plug-in only guards it (padlocks, Keep or Discard); the work itself is done over COM.

**Live proof.** **PASS** in AutoCAD 2027 (rows CN2).

### `autocad_draw_polyline`

**What it does.** Draw a connected multi-segment polyline, optionally closed.
A polyline is one object, so it can be offset, filleted and area-measured as a unit. Prefer it over separate lines for outlines, walls, boundaries and site edges.

**The problem it solves.**
- "outline a 10 x 5 m room" -> the four corners, closed=true.
- The room is square to a turned grid UCS -> its corners as read on screen, coords="ucs".
- *Not for:* the shape is a plain rectangle — autocad_draw_rectangle takes just two corners.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. Needs the **Changes** padlock ON (Heron tab > Settings > Changes).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. In **Settings**, turn **Changes** ON (each asks first). They are all OFF when AutoCAD starts, unless you saved your own default.
3. Ask Claude, for example: *"outline a 10 x 5 m room"*
4. Read the first line of the answer, then ask for a preview to look at the result.

**What it needs from you.**
- Needs `points`: Vertices in order, each [x, y], e.g. [[0,0],[1000,0],[1000,500]]. At least two are required.
- Optional: `closed`, `width`, `layer`, `color`, `linetype`, `space`, `coords`.

**The result to expect.**
- One line first (DONE, NOTHING CHANGED, REFUSED or OUTCOME UNKNOWN), then what was made or changed.
- It is one undo step. Add `dry_run=true` to try it first: it runs, reports, and Heron goes back to its UNDO mark.
- Technical shape of the answer: `JSON: {"created": true, "handle": str, "type": "polyline", "layer": str, "vertex_count": int, "closed": bool, "length": float, "area": float} "area" appears only when closed is true.`

**Limits and versions.**
- The plug-in only guards it (padlocks, Keep or Discard); the work itself is done over COM.

**Live proof.** **PASS** in AutoCAD 2027 (rows AI3, CO6).

### `autocad_draw_rectangle`

**What it does.** Draw an axis-aligned rectangle as a single closed polyline.

**The problem it solves.**
- "draw a 2400 x 1200 panel at the origin" -> corner1=[0,0], corner2=[2400,1200].
- The panel sits square to a turned grid UCS -> coords="ucs", and it comes out turned with the grid.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. Needs the **Changes** padlock ON (Heron tab > Settings > Changes).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. In **Settings**, turn **Changes** ON (each asks first). They are all OFF when AutoCAD starts, unless you saved your own default.
3. Ask Claude, for example: *"draw a 2400 x 1200 panel at the origin"*
4. Read the first line of the answer, then ask for a preview to look at the result.

**What it needs from you.**
- Needs `corner1`: One corner as [x, y].
- Needs `corner2`: The diagonally opposite corner as [x, y].
- Optional: `layer`, `color`, `linetype`, `space`, `coords`.

**The result to expect.**
- One line first (DONE, NOTHING CHANGED, REFUSED or OUTCOME UNKNOWN), then what was made or changed.
- It is one undo step. Add `dry_run=true` to try it first: it runs, reports, and Heron goes back to its UNDO mark.
- Technical shape of the answer: `JSON: {"created": true, "handle": str, "type": "polyline", "layer": str, "width": float, "height": float, "area": float, "perimeter": float} With coords="ucs" on a UCS that is not the world one: also "converted_from_ucs".`

**Limits and versions.**
- The plug-in only guards it (padlocks, Keep or Discard); the work itself is done over COM.

**Live proof.** **PASS** in AutoCAD 2027 (rows AI1).

### `autocad_draw_spline`

**What it does.** Draw a smooth spline through the points given, or pulled by them as control points.
By fit points (the SPLINE command's default): the curve goes through every point, not near them. The ends leave and arrive along the first and last segments unless tangents are given. By control points (SPLINE's CV method): the points are the frame the curve follows; it starts on the first and ends on the last, and leaves along the first and last legs. Closed, it comes round smoothly with no corner where it started. Made by Heron's plug-in, as COM has no call for it.

**The problem it solves.**
- "draw a flexible duct from the grille to the diffuser" — the route as points.
- "draw a curved boundary / contour / landscape edge through these points".
- "a smooth fair curve using these as control vertices" — method='control_points', degree=3.
- *Not for:* the curve is made of arcs and straights — that is a polyline (autocad_draw_polyline or autocad_batch_draw with bulges).
- *Not for:* the spline is drawn and only its points move — autocad_edit_spline.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. Needs the **Changes** padlock ON (Heron tab > Settings > Changes).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. In **Settings**, turn **Changes** ON (each asks first). They are all OFF when AutoCAD starts, unless you saved your own default.
3. Ask Claude, for example: *"draw a flexible duct from the grille to the diffuser"*
4. Read the first line of the answer, then ask for a preview to look at the result.

**What it needs from you.**
- Needs `points`: In order, as [[x, y], ...] or [[x, y, z], ...]. With method 'fit_points' (the default) the curve passes through every one.
- Optional: `closed`, `start_tangent`, `end_tangent`, `layer`, `color`, `linetype`, `space`, `coords`, `method`, `degree`.

**The result to expect.**
- One line first (DONE, NOTHING CHANGED, REFUSED or OUTCOME UNKNOWN), then what was made or changed.
- It is one undo step. Add `dry_run=true` to try it first: it runs, reports, and Heron goes back to its UNDO mark.
- Technical shape of the answer: `JSON: {"created": true, "handle": str, "type": "spline", "layer": str, "fit_points": int, "closed": bool, "length": float, "not_set": [str]} By control points: "control_points" and "degree" in place of "fit_points".`

**Limits and versions.**
- Fewer than two points, points all at one place, or a zero tangent are refused before anything is drawn.
- By control points: too few points for the degree, two in a row at one place, or tangents given are refused before anything is drawn; so is running without the plug-in.
- A closed spline AutoCAD will not close is drawn open and says so in "not_set".
- The plug-in does part of the work (`add_cv_spline`), in the plug-in since **1.8.0**. A plug-in that does not have it refuses it, and nothing is sent.

**Live proof.** **PASS** in AutoCAD 2027 (rows G1, AI10, CO6).

### `autocad_drawing_setup`

**What it does.** Set the drawing up the way a draftsman does before starting: units, scale, snaps, precision.
Give the drawing scale once and the settings that hang off it follow — DIMSCALE, the annotation scale, LTSCALE, and the model text height for a paper height. Only the options you pass are touched. This writes from a fixed list of drafting system variables and nothing else. Every one comes back with its old value beside its new one; dry_run shows the whole plan and writes nothing.

**The problem it solves.**
- Starting a drawing — units='millimeters', scale='1:50', paper_text_height=2.5, osnaps=['endpoint','midpoint','intersection'].
- Dimensions come out tiny — the drawing scale was never set. One scale sets DIMSCALE, LTSCALE, CANNOSCALE and the text height together, so they cannot disagree.
- "set DIMSCALE and LTSCALE for 1:50" — scale='1:50' does both, and needs only the Changes padlock.
- Dashed lines look solid — scale sets LTSCALE too.
- *Not for:* you need a variable outside the drafting list; that is autocad_set_variable, which needs the Admin padlock.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. Needs the **Changes** padlock ON (Heron tab > Settings > Changes).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. In **Settings**, turn **Changes** ON (each asks first). They are all OFF when AutoCAD starts, unless you saved your own default.
3. Ask Claude, for example: *"set DIMSCALE and LTSCALE for 1:50"*
4. Read the first line of the answer, then ask for a preview to look at the result.

**What it needs from you.**
- Optional: `units`, `scale`, `ltscale_from_scale`, `paper_text_height`, `linear_format`, `linear_precision`, `angle_format`, `angle_precision`, `osnaps`, `point_style`, and 14 more.

**The result to expect.**
- One line first (DONE, NOTHING CHANGED, REFUSED or OUTCOME UNKNOWN), then what was made or changed.
- It is one undo step. Add `dry_run=true` to try it first: it runs, reports, and Heron goes back to its UNDO mark.
- Technical shape of the answer: `JSON: { "dry_run": bool, "changed": [{"variable", "from", "to"}], "unchanged": [str], "failed": [{"variable", "to", "reason"}], "osnaps_now": [str], "scale": "1:50" | null }`

**Limits and versions.**
- An unknown unit, snap, format or point style is named, with the values that are accepted, before anything is written.
- A variable this AutoCAD will not accept is reported in "failed"; the rest of the plan still lands.
- The plug-in only guards it (padlocks, Keep or Discard); the work itself is done over COM.

**Live proof.** **PASS** in AutoCAD 2027 (rows D21, D22, D32, G11, AB1, S5, BL3, CO35).

### `autocad_get_ucs`

**What it does.** Report the drawing's current UCS: is it moved, turned or tilted?
Call this before giving coordinates read off the modeller's screen. Every coordinate in this server is a world coordinate; if the UCS is turned 23 degrees, "0,0 to 5000,0" draws a different line in each system.

**The problem it solves.**
- The modeller says "my UCS is rotated" or a drawn line comes out at the wrong angle.
- Picking up a drawing someone else set up.
- *Not for:* you only need the units (autocad_status gives both).

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. No padlock needed: it only reads the drawing. Heron must be pressed (connected).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. Ask Claude, for example: *"Report the drawing's current UCS: is it moved, turned or tilted?"*
3. Read the answer Claude gives back.

**What it needs from you.**
- Nothing: it takes no inputs.

**The result to expect.**
- Claude reads the answer back to you in words; nothing in the drawing changes.
- Technical shape of the answer: `JSON: { "current": { "name", "is_world", "origin", "x_axis", "y_axis", "z_axis", "rotation_degrees", "moved", "rotated", "tilted", "flipped" }, "space": "model" | "paper", "elevation": float, # current ELEVATION in this space "advice": str ...`

**Limits and versions.**
- The plug-in only guards it (padlocks, Keep or Discard); the work itself is done over COM.

**Live proof.** **PASS** in AutoCAD 2027 (rows D2).

### `autocad_import_pdf`

**What it does.** Turn one page of a PDF into real lines, text and hatches in the drawing (PDF Import, -PDFIMPORT).
For the vendor's general arrangement, the consultant's layout or an old drawing only kept as PDF: the page comes in as objects you can snap to, trim and dimension, at a point, scale and rotation, on one layer. A PDF made by a CAD program comes in as clean lines; a scanned PDF is a picture with no lines in it, and nothing comes in. No API can do this, so the tool types AutoCAD's own -PDFIMPORT with every answer at once, after checking this AutoCAD's release.

**The problem it solves.**
- "bring the AHU vendor drawing in as lines at 0,0" — path to the PDF.
- "import page 3 of the consultant's PDF onto layer M-XREF-PDF" — page=3, layer='M-XREF-PDF'.
- "convert this PDF to CAD, just the lines, no text" — what=['lines'].
- "the PDF is at 1:50, bring it in true size" — scale=50, then check one length with autocad_measure.
- *Not for:* you only need to see the PDF behind your drawing — attach it as a PDF underlay (autocad_attach_underlay, or PDFATTACH): nothing is copied in and it stays light.
- *Not for:* the file is a .dwg — autocad_attach_xref or autocad_copy_from_drawing.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. Needs the **Changes** padlock ON (Heron tab > Settings > Changes).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. In **Settings**, turn **Changes** ON (each asks first). They are all OFF when AutoCAD starts, unless you saved your own default.
3. Ask Claude, for example: *"bring the AHU vendor drawing in as lines at 0,0"*
4. Read the first line of the answer, then ask for a preview to look at the result.

**What it needs from you.**
- Needs `path`: The PDF file, the whole path, e.g. 'D:\Project\Vendor\AHU-01 GA.pdf'.
- Optional: `page`, `insertion`, `scale`, `rotation`, `layer`, `what`, `coords`.

**The result to expect.**
- One line first (DONE, NOTHING CHANGED, REFUSED or OUTCOME UNKNOWN), then what was made or changed.
- It is one undo step. Add `dry_run=true` to try it first: it runs, reports, and Heron goes back to its UNDO mark.
- Technical shape of the answer: `JSON: {"imported": int, "by_type": {type: count}, "box": {"min", "max"} | null (world), "layer": str | null, "layer_created": bool, "moved_to_layer": int, "layers_added": [str], "page": int, "path": str, "release": int, "space": str ...`

**Limits and versions.**
- A missing file, a file that is not a PDF, or a page past the PDF's last page is refused before AutoCAD is asked.
- An AutoCAD release whose PDFIMPORT questions are not known (not 2021-2027), or a tilted or flipped UCS, is refused, nothing sent.
- If AutoCAD is still asking when every answer is given, the command is cancelled and the answer says so.
- The plug-in only guards it (padlocks, Keep or Discard); the work itself is done over COM.

**Live proof.** **PASS** in AutoCAD 2027 (rows AO2, AO4, AO7, AO8, AW10).

### `autocad_make_shape`

**What it does.** Draw a shape from its name and its dimensions: flange, slot, stair, flat pattern, a 3D duct run or pipe spool.
This is the "simple words to complex geometry" path. Give the shape's name and the few numbers that define it, and the whole thing is generated and drawn as one undo step — arcs stay arcs, a slot stays one object, a flat pattern comes out at the right girth. Lengths are in the drawing's own units. ``coords='ucs'`` draws the shape square to the modeller's own grid.

**The problem it solves.**
- "draw a 200 flange with 8 x M16 holes on a 160 PCD" — shape="flange".
- "I need the flat pattern for a 200 to 100 reducer, 150 long" — shape="cone_development".
- "a 1200 wide stair, 14 risers at 175, 280 going, in section".
- "a 120 x 40 slot at 30 degrees" — one object, round ends.
- *Not for:* the thing is a one-off outline you can give as points (autocad_batch_draw), or it is already a block in the drawing (autocad_insert_block).
- *Not for:* one profile runs along a curve you already drew — autocad_extrude_profile with path_handle sweeps it.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. Needs the **Changes** padlock ON (Heron tab > Settings > Changes).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. In **Settings**, turn **Changes** ON (each asks first). They are all OFF when AutoCAD starts, unless you saved your own default.
3. Ask Claude, for example: *"draw a 200 flange with 8 x M16 holes on a 160 PCD"*
4. Read the first line of the answer, then ask for a preview to look at the result.

**What it needs from you.**
- Needs `shape`: Which shape to draw. Each line below is the name and the settings it must be given.
- Needs `settings`: The shape's settings, e.g. {"outer_diameter": 200, "bolt_count": 8, "pitch_diameter": 160, "hole_diameter": 18, "bore": 100}.
- Optional: `layer`, `color`, `centreline_layer`, `coords`, `space`.

**The result to expect.**
- One line first (DONE, NOTHING CHANGED, REFUSED or OUTCOME UNKNOWN), then what was made or changed.
- It is one undo step. Add `dry_run=true` to try it first: it runs, reports, and Heron goes back to its UNDO mark.
- Technical shape of the answer: `JSON. Drawing: {"shape", "created", "failed", "handles", "layers_created", "space", "layout", "elapsed_seconds", ...} as autocad_batch_draw reports. With dry_run: {"shape", "operations": [...], "entity_count"}.`

**Limits and versions.**
- An unknown shape name lists every shape there is.
- A missing setting is named; so is a setting the shape does not take, with the full list of what it does take.
- Dimensions that cannot make the shape are refused with the reason and the limit — a fillet bigger than half the side, a slot no longer than it is wide, a cone that opens past a full circle.
- Uses the plug-in for speed when it can; otherwise it does the same job over COM.

**Live proof.** **PASS** in AutoCAD 2027 (rows E1, E9, E10, W3, AH1, AH2, AI14, BL1).

### `autocad_set_ucs`

**What it does.** Set the drawing's UCS: back to world, onto a saved one, or onto a wall or grid.
What the modeller sees: the UCS icon moves and turns, and from then on they type coordinates in the new system. This server still takes world coordinates everywhere — pass coords='ucs' on a tool that offers it, or convert with autocad_convert_points. One undo step. The UCS is saved with the drawing, so it stays set after the call; go back with mode='world'.

**The problem it solves.**
- "put the origin on grid A1 and turn it to the wall" — mode='3point' with three picked points.
- A drawing arrives with a rotated UCS and you want world coordinates back: mode='world'.
- *Not for:* you only need to convert a few points (autocad_convert_points leaves the drawing alone).

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. Needs the **Changes** padlock ON (Heron tab > Settings > Changes).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. In **Settings**, turn **Changes** ON (each asks first). They are all OFF when AutoCAD starts, unless you saved your own default.
3. Ask Claude, for example: *"put the origin on grid A1 and turn it to the wall"*
4. Read the first line of the answer, then ask for a preview to look at the result.

**What it needs from you.**
- Needs `mode`: 'world' goes back to the World Coordinate System. 'named' makes a saved UCS current. 'origin' moves to a point and optionally turns by an angle.
- Optional: `name`, `origin`, `rotation`, `point_on_x`, `point_on_y`, `handle`, `save_as`.

**The result to expect.**
- One line first (DONE, NOTHING CHANGED, REFUSED or OUTCOME UNKNOWN), then what was made or changed.
- It is one undo step. Add `dry_run=true` to try it first: it runs, reports, and Heron goes back to its UNDO mark.
- Technical shape of the answer: `JSON: {"set": str, "saved_as": str | null, "ucs": {...as autocad_get_ucs...}}`

**Limits and versions.**
- mode='named' with a name the drawing does not have lists what it has.
- mode='3point' with three points in a line is refused: they define no plane.
- The plug-in only guards it (padlocks, Keep or Discard); the work itself is done over COM.

**Live proof.** **PASS** in AutoCAD 2027 (rows D5, D6, E13, AO7, AI3, BO3, CE4, CI8).

### `autocad_super_hatch`

**What it does.** Fill a closed outline with a block, an image, an xref or a wipeout repeated like a hatch (SUPERHATCH).
Paving, cladding panels, a tiled ceiling, a grating: any block, laid in a grid from an origin, turned to an angle, and clipped to the outline the way XCLIP clips. As Express Tools offers, the tile can instead be an image file, an xref (attached from its .dwg if need be) or a wipeout. The result is one block reference: move, copy or erase it as one, and one Ctrl+Z takes it away. The tiles sit on layer 0, ByBlock, so the reference's layer and colour are what shows. One undo step.

**The problem it solves.**
- "fill the terrace outline with the 600 x 300 paver block" — boundary, block='PAVER'.
- "super hatch the ceiling with the 600 tile set out from the room centre" — origin at the centre.
- "lay the grating panels at 45 degrees in this pit".
- "fill the plaza with this stone photo, 600 wide" — image='C:/Textures/stone.jpg', image_size=[600].
- *Not for:* a normal hatch pattern does it - autocad_add_hatch, or make the pattern with autocad_create_hatch_pattern.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. Needs the **Changes** padlock ON (Heron tab > Settings > Changes).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. In **Settings**, turn **Changes** ON (each asks first). They are all OFF when AutoCAD starts, unless you saved your own default.
3. Ask Claude, for example: *"fill the terrace outline with the 600 x 300 paver block"*
4. Read the first line of the answer, then ask for a preview to look at the result.

**What it needs from you.**
- Needs `boundary`: The closed outline to fill (polyline, circle, ellipse or spline), drawn flat in plan.
- Optional: `block`, `spacing`, `origin`, `angle`, `scale`, `image`, `image_size`, `xref`, `wipeout`, `name`, and 3 more.

**The result to expect.**
- One line first (DONE, NOTHING CHANGED, REFUSED or OUTCOME UNKNOWN), then what was made or changed.
- It is one undo step. Add `dry_run=true` to try it first: it runs, reports, and Heron goes back to its UNDO mark.
- Technical shape of the answer: `JSON: {"created": true, "handle": str, "block": str, "tile": str, "tile_kind": "block" | "image" | "xref" | "wipeout", "pictures_clipped": bool, "tiles": int, "spacing": [float, float], "boundary": str, "tile_block_made": bool ...`

**Limits and versions.**
- An open, tilted or non-curve outline is refused before anything is made.
- A block that is not in the drawing points at autocad_list_blocks.
- More than 10,000 tiles (2,000 image tiles) is refused: make the spacing or scale bigger.
- The plug-in does part of the work (`super_hatch`), in the plug-in since **1.8.0**. A plug-in that does not have it refuses it, and nothing is sent.

**Live proof.** **PARTLY**: rows H10, BD1, BD6, AH12, AH13, AH14 passed in AutoCAD 2027; not run yet: I6.

### `autocad_trace_boundary`

**What it does.** Make a closed polyline (or region) from what is drawn round a point - BOUNDARY / BPOLY.
For a room or zone outline to measure its area, hatch it or label it. Done by the Heron plug-in with AutoCAD's own boundary tracer (Editor.TraceBoundary). It never types -BOUNDARY or BPOLY: on a big plan those hung AutoCAD for over 100 seconds. The trace is kept small: with a window AutoCAD zooms to it first and the objects in it are counted, and over most_objects nothing is traced. Heron waits at most timeout seconds. One undo step. Returns the outline's handle and area.

**The problem it solves.**
- "make a boundary round the plant room so I can get its area" — point inside, window round the room.
- "draw a closed outline of this office for the hatch".
- "BPOLY round the point 12500,8000".
- *Not for:* you have the corners - autocad_draw_polyline or autocad_draw_rectangle draw it straight.
- *Not for:* you only want the area of a closed polyline that is already there - autocad_polyline_info gives it.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. Needs the **Changes** padlock ON (Heron tab > Settings > Changes).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. In **Settings**, turn **Changes** ON (each asks first). They are all OFF when AutoCAD starts, unless you saved your own default.
3. Ask Claude, for example: *"make a boundary round the plant room so I can get its area"*
4. Read the first line of the answer, then ask for a preview to look at the result.

**What it needs from you.**
- Needs `point_inside`: A point inside the room or zone, [x, y] (or [x, y, z]). Like picking inside it at BOUNDARY's prompt.
- Optional: `window`, `islands`, `make`, `most_objects`, `timeout`, `layer`, `color`, `coords`.

**The result to expect.**
- One line first (DONE, NOTHING CHANGED, REFUSED or OUTCOME UNKNOWN), then what was made or changed.
- It is one undo step. Add `dry_run=true` to try it first: it runs, reports, and Heron goes back to its UNDO mark.
- Technical shape of the answer: `JSON: {"created": true, "handle": str, "type": str, "area": float, "net_area": float, "islands": [{"handle", "area"}], "objects_in_view": int, "window": bool}`

**Limits and versions.**
- A point outside its window, or a window with no size, is refused before AutoCAD is asked.
- More objects in view than most_objects: nothing is traced; give a smaller window or freeze layers.
- No closed outline round the point: nothing is made, and it says so.
- The plug-in does part of the work (`trace_boundary`), in the plug-in since **1.8.0**. A plug-in that does not have it refuses it, and nothing is sent.

**Live proof.** **NOT RUN**: built and tested offline, never run in AutoCAD (rows AD7).
