# Editing and reading objects

<!-- Made by tools/make_tool_catalogue.py from the live tool list. Do not edit by hand: run `python tools/make_tool_catalogue.py` instead. tests/test_tool_catalogue.py fails when this file is stale. -->

Move, copy, trim, fillet, change properties, and the tools that find and measure what is drawn.

[All tools](../TOOL-CATALOGUE.md) · [How Heron's tools work](../TOOL-CATALOGUE.md#how-herons-tools-work-the-same-for-every-tool) · [Buttons and padlocks](../guides/buttons-and-padlocks.md)

**On this page:** [`autocad_array_entities`](#autocad_array_entities) · [`autocad_associative_array`](#autocad_associative_array) · [`autocad_break_curve`](#autocad_break_curve) · [`autocad_copy_entities`](#autocad_copy_entities) · [`autocad_delete_entities`](#autocad_delete_entities) · [`autocad_draw_order`](#autocad_draw_order) · [`autocad_edit_spline`](#autocad_edit_spline) · [`autocad_edit_vertex`](#autocad_edit_vertex) · [`autocad_explode`](#autocad_explode) · [`autocad_fillet_chamfer`](#autocad_fillet_chamfer) · [`autocad_get_entity`](#autocad_get_entity) · [`autocad_get_extents`](#autocad_get_extents) · [`autocad_group`](#autocad_group) · [`autocad_hyperlinks`](#autocad_hyperlinks) · [`autocad_join_curves`](#autocad_join_curves) · [`autocad_lengthen`](#autocad_lengthen) · [`autocad_list_entities`](#autocad_list_entities) · [`autocad_list_groups`](#autocad_list_groups) · [`autocad_list_hyperlinks`](#autocad_list_hyperlinks) · [`autocad_match_properties`](#autocad_match_properties) · [`autocad_measure`](#autocad_measure) · [`autocad_mirror_entities`](#autocad_mirror_entities) · [`autocad_modify_entity`](#autocad_modify_entity) · [`autocad_move_entities`](#autocad_move_entities) · [`autocad_offset_entities`](#autocad_offset_entities) · [`autocad_overkill`](#autocad_overkill) · [`autocad_polyline_info`](#autocad_polyline_info) · [`autocad_rotate_entities`](#autocad_rotate_entities) · [`autocad_scale_entities`](#autocad_scale_entities) · [`autocad_select_connected`](#autocad_select_connected) · [`autocad_stretch`](#autocad_stretch) · [`autocad_tidy_entities`](#autocad_tidy_entities) · [`autocad_total_length`](#autocad_total_length) · [`autocad_trim_extend`](#autocad_trim_extend)

### `autocad_array_entities`

**What it does.** Repeat entities in a rectangular grid or a polar ring.

**The problem it solves.**
- "5 columns of holes 200 apart, 3 rows 150 apart" -> rectangular, rows=3, columns=5, row_spacing=150, column_spacing=200.
- "8 bolts evenly round that circle" -> polar, count=8, center=the circle centre.
- "a grid of lights square to the turned wing" -> rectangular with coords="ucs", so the rows follow the wing.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. Needs the **Changes** padlock ON (Heron tab > Settings > Changes).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. In **Settings**, turn **Changes** ON (each asks first). They are all OFF when AutoCAD starts.
3. Ask Claude, for example: *"5 columns of holes 200 apart, 3 rows 150 apart"*
4. Read the first line of the answer, then ask for a preview to look at the result.

**What it needs from you.**
- Needs `handles`: Handles of the entities to act on, e.g. ['1A4', '1A5']. Get them from autocad_list_entities, autocad_get_selection, or from the tool that created the ...
- Optional: `pattern`, `rows`, `columns`, `row_spacing`, `column_spacing`, `count`, `center`, `fill_angle`, `coords`.

**The result to expect.**
- One line first (DONE, NOTHING CHANGED, REFUSED or OUTCOME UNKNOWN), then what was made or changed.
- It is one undo step. Add `dry_run=true` to try it first: it runs, reports, and Heron goes back to its UNDO mark.
- Technical shape of the answer: `JSON: {"arrayed": int, "pattern": str, "new_handles": [str], "items_per_source": int} With coords="ucs" on a UCS that is not the world one: also "converted_from_ucs".`

**Limits and versions.**
- Rejects a rectangular array of 1x1, and a polar array with no centre, before AutoCAD is asked to build it.
- The plug-in only guards it (padlocks, Keep or Discard); the work itself is done over COM.

**Live proof.** **NOT RUN**: built and tested offline, never run in AutoCAD (rows AI2).

### `autocad_associative_array`

**What it does.** Array objects as ONE editable array object (AutoCAD's ARRAY): along a path, in a grid or in a ring.
The array stays associative: in AutoCAD the modeller clicks it and edits the count, the spacing or the path with its grips or ARRAYEDIT, and the items follow. A path array that follows a duct or pipe line moves with the line when the line is stretched. AutoCAD takes the original objects into the array, as ARRAY does; ARRAYCLASSIC / EXPLODE give loose copies. Before it is kept, the plug-in checks where AutoCAD put the items against the asked spacing and centre;

**The problem it solves.**
- "put a hanger every 1500 along this duct line" — pattern='path', handles=[the hanger block], path=the line, spacing=1500.
- "6 sprinklers evenly along that branch pipe, end to end" — pattern='path', count=6.
- "a 4 x 6 grid of ceiling diffusers 1200 apart that I can change later" — pattern='rectangular', rows=4, columns=6, row_spacing=1200, column_spacing=1200.
- "8 bolt holes round the flange, as an array I can edit" — pattern='polar', count=8, center=the flange centre.
- *Not for:* plain loose copies are wanted (each one moved or edited on its own) — autocad_array_entities.
- *Not for:* each copy along a run must stay separate, with its own tag — autocad_place_along.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. Needs the **Changes** padlock ON (Heron tab > Settings > Changes).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. In **Settings**, turn **Changes** ON (each asks first). They are all OFF when AutoCAD starts.
3. Ask Claude, for example: *"put a hanger every 1500 along this duct line"*
4. Read the first line of the answer, then ask for a preview to look at the result.

**What it needs from you.**
- Needs `handles`: Handles of the entities to act on, e.g. ['1A4', '1A5']. Get them from autocad_list_entities, autocad_get_selection, or from the tool that created the ...
- Needs `pattern`: 'path' runs copies along a line, polyline, arc or spline; 'rectangular' makes a grid of rows and columns; 'polar' makes a ring about a centre.
- Optional: `path`, `count`, `spacing`, `align_items`, `rows`, `columns`, `row_spacing`, `column_spacing`, `center`, `fill_angle`, and 5 more.

**The result to expect.**
- One line first (DONE, NOTHING CHANGED, REFUSED or OUTCOME UNKNOWN), then what was made or changed.
- It is one undo step. Add `dry_run=true` to try it first: it runs, reports, and Heron goes back to its UNDO mark.
- Technical shape of the answer: `JSON: {"created": true, "handle": str, "associative": bool, "pattern": str, "items": int, "base_point": [x, y, z], "sources": [str], "sources_still_loose": [str], "extents": {"min", "max"}, "verified": bool, ...the pattern's own numbers ...`

**Limits and versions.**
- A pattern given without its numbers (a path with neither count nor spacing, a ring with no centre, a 1 x 1 grid) is refused before AutoCAD is asked.
- More items than fit on the path names how many do fit.
- An array AutoCAD builds somewhere other than asked is refused, and nothing is changed.
- The plug-in does part of the work (`associative_array`), in the plug-in since **1.8.0**. A plug-in that does not have it refuses it, and nothing is sent.

**Live proof.** **NOT RUN**: built and tested offline, never run in AutoCAD (rows AQ1, BG7).

### `autocad_break_curve`

**What it does.** Break a line, arc, circle or polyline at a point (two pieces, no gap), or take out the part between two points.
A closed polyline broken at one point opens there; a circle needs two points and becomes an arc (the circle is erased, so Heron asks the modeller "Keep the change, or undo the whole change?": anything but Keep puts the drawing back as it was, D-136). Pieces are the object itself plus copies of it, so layer, colour and data stay. One undo step.

**The problem it solves.**
- "split that pipe at the tee so I can put it on another layer" -> point at the tee.
- "break this line at a point" / "cut the polyline in two here".
- "take 300 out of that line either side of the door" -> point and second_point.
- *Not for:* the gap is round blocks sitting on the line - use autocad_break_at_blocks; a dimension crosses it - use autocad_break_dimensions; or you want it shorter at an end - use autocad_trim_extend.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. Needs the **Changes** padlock ON (Heron tab > Settings > Changes).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. In **Settings**, turn **Changes** ON (each asks first). They are all OFF when AutoCAD starts.
3. Ask Claude, for example: *"split that pipe at the tee so I can put it on another layer"*
4. Read the first line of the answer, then ask for a preview to look at the result.

**What it needs from you.**
- Needs `handle`: The line, arc, circle or polyline to break.
- Needs `point`: Where to break it, as [x, y]; the nearest place on the object is used.
- Optional: `second_point`, `coords`.

**The result to expect.**
- One line first (DONE, NOTHING CHANGED, REFUSED or OUTCOME UNKNOWN), then what was made or changed.
- It is one undo step. Add `dry_run=true` to try it first: it runs, reports, and Heron goes back to its UNDO mark.
- Technical shape of the answer: `JSON: {"handle", "new_handles"?, "replaced_by"?, "pieces": n, "at": [[x, y], ...]}`

**Limits and versions.**
- The plug-in only guards it (padlocks, Keep or Discard); the work itself is done over COM.

**Live proof.** **NOT RUN**: built and tested offline, never run in AutoCAD (rows AA9, BC5).

### `autocad_copy_entities`

**What it does.** Copy entities to a new position, optionally repeating in a row.

**The problem it solves.**
- "put a copy 600 below" -> displacement=[0, -600].
- "space 5 of them 1200 apart along X" -> displacement=[1200, 0], count=5.
- *Not for:* you want a grid or a ring — use autocad_array_entities.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. Needs the **Changes** padlock ON (Heron tab > Settings > Changes).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. In **Settings**, turn **Changes** ON (each asks first). They are all OFF when AutoCAD starts.
3. Ask Claude, for example: *"put a copy 600 below"*
4. Read the first line of the answer, then ask for a preview to look at the result.

**What it needs from you.**
- Needs `handles`: Handles of the entities to act on, e.g. ['1A4', '1A5']. Get them from autocad_list_entities, autocad_get_selection, or from the tool that created the ...
- Needs `displacement`: Offset of the copy from the original, as [dx, dy], e.g. [0, -600] to place it 600 units below.
- Optional: `count`, `coords`.

**The result to expect.**
- One line first (DONE, NOTHING CHANGED, REFUSED or OUTCOME UNKNOWN), then what was made or changed.
- It is one undo step. Add `dry_run=true` to try it first: it runs, reports, and Heron goes back to its UNDO mark.
- Technical shape of the answer: `JSON: {"copied": int, "source_count": int, "count": int, "new_handles": [str]} With coords="ucs" on a UCS that is not the world one: also "converted_from_ucs".`

**Limits and versions.**
- The plug-in only guards it (padlocks, Keep or Discard); the work itself is done over COM.

**Live proof.** **NOT RUN**: built and tested offline, never run in AutoCAD (rows AC15).

### `autocad_delete_entities`

**What it does.** Delete entities from the drawing, by handle or by a rule.
This removes geometry. The whole call lands as one undo step, so the user can restore it with a single Ctrl+Z in AutoCAD — but nothing else brings it back once the drawing is saved and closed. Confirm what will be deleted with the user before setting confirm=true. If you are unsure which entities the handles refer to, inspect them first with autocad_get_entity.

**The problem it solves.**
- The user has explicitly asked to delete specific objects.
- "delete all the pipe size texts" -> text='DN*', then the same with confirm=true and expected_count.
- "remove every copy of this arrow block" -> block_name='ARROW'; "erase the leaders on that layer" -> entity_type='leader', layer='M-TEXT'.
- *Not for:* you only want to hide things — freeze the layer with autocad_set_layer_state instead.
- *Not for:* the layer itself should go too - autocad_delete_layer.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. Needs the **Changes** padlock ON (Heron tab > Settings > Changes).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. In **Settings**, turn **Changes** ON (each asks first). They are all OFF when AutoCAD starts.
3. Ask Claude, for example: *"delete all the pipe size texts"*
4. Read the first line of the answer, then ask for a preview to look at the result.

**What it needs from you.**
- Optional: `handles`, `confirm`, `layer`, `entity_type`, `text`, `block_name`, `space`, `expected_count`.

**The result to expect.**
- One line first (DONE, NOTHING CHANGED, REFUSED or OUTCOME UNKNOWN), then what was made or changed.
- It is one undo step. Add `dry_run=true` to try it first: it runs, reports, and Heron goes back to its UNDO mark.
- Technical shape of the answer: `JSON: {"deleted": int, "handles": [str]} With confirm=false: a preview of what would be deleted, and no change to the drawing.`

**Limits and versions.**
- The plug-in only guards it (padlocks, Keep or Discard); the work itself is done over COM.

**Live proof.** **NOT RUN**: built and tested offline, never run in AutoCAD (rows N6, N11, AX4, BC7, BP2, BQ2, BQ3, BQ8, BQ9, CA7, CJ15, CL10).

### `autocad_draw_order`

**What it does.** Put objects in front of or behind the rest (send a hatch or wipeout to the back): AutoCAD's DRAWORDER.
Written to the space's draw order table (ACAD_SORTENTS), as DRAWORDER does. The objects keep their order among themselves. All must be in one space (model space or one layout). One undo step.

**The problem it solves.**
- "send the hatch behind the pipes" -> the hatch, order='back'.
- "the wipeout should hide the lines but not the text" -> the wipeout order='above' a line, or the text order='front'.
- "bring the duct above the grid" -> order='above', reference=the grid line.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. Needs the **Changes** padlock ON (Heron tab > Settings > Changes).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. In **Settings**, turn **Changes** ON (each asks first). They are all OFF when AutoCAD starts.
3. Ask Claude, for example: *"send the hatch behind the pipes"*
4. Read the first line of the answer, then ask for a preview to look at the result.

**What it needs from you.**
- Needs `handles`: Handles of the entities to act on, e.g. ['1A4', '1A5']. Get them from autocad_list_entities, autocad_get_selection, or from the tool that created the ...
- Needs `order`: 'front' (on top of everything), 'back' (behind everything), 'above' or 'under' the 'reference' object.
- Optional: `reference`.

**The result to expect.**
- One line first (DONE, NOTHING CHANGED, REFUSED or OUTCOME UNKNOWN), then what was made or changed.
- It is one undo step. Add `dry_run=true` to try it first: it runs, reports, and Heron goes back to its UNDO mark.
- Technical shape of the answer: `JSON: {"moved": n, "order", "reference"?, "handles"}`

**Limits and versions.**
- The plug-in only guards it (padlocks, Keep or Discard); the work itself is done over COM.

**Live proof.** **NOT RUN**: built and tested offline, never run in AutoCAD (rows AA14).

### `autocad_edit_spline`

**What it does.** Move, add or take away the fit points of a spline that is already drawn.
SPLINEDIT's Fit data: the spline keeps its handle, layer and end tangents and is refitted through the new points. Done by Heron's plug-in, which checks the points it ends with against the ones asked for; anything else and nothing is changed. One undo step.

**The problem it solves.**
- "move the third point of that duct spline to 4200,1800" -> edits=[{"move": 2, "to": [4200, 1800]}].
- "add a point between points 1 and 2 so the curve clears the column" -> {"insert": 2, "point": [...]}.
- "take out the kink at point 4" -> {"remove": 4}.
- *Not for:* the spline was drawn by control points - it has no fit points; redraw it with autocad_draw_spline.
- *Not for:* the whole curve moves - autocad_move_entities.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. Needs the **Changes** padlock ON (Heron tab > Settings > Changes).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. In **Settings**, turn **Changes** ON (each asks first). They are all OFF when AutoCAD starts.
3. Ask Claude, for example: *"move the third point of that duct spline to 4200,1800"*
4. Read the first line of the answer, then ask for a preview to look at the result.

**What it needs from you.**
- Needs `handle`: The spline to change.
- Needs `edits`: The changes, in order. Each is one of: {"move": 2, "to": [x, y]} - fit point 2 goes to that place;
- Optional: `coords`.

**The result to expect.**
- One line first (DONE, NOTHING CHANGED, REFUSED or OUTCOME UNKNOWN), then what was made or changed.
- It is one undo step. Add `dry_run=true` to try it first: it runs, reports, and Heron goes back to its UNDO mark.
- Technical shape of the answer: `JSON: {"edited": true, "handle": str, "fit_points_before": int, "fit_points": int, "closed": bool, "points": [[x, y, z]], "before_after": [{"handle", "property", "from", "to"}]}, with "warning" and "not_used" when an edit had a name that ...`

**Limits and versions.**
- A point number off the end, two points in a row at one place, or too few points left are refused before anything is changed, naming the edit.
- A spline with no fit points (drawn by control points) is refused.
- Without the plug-in it is refused before anything is read.
- The plug-in does part of the work (`edit_spline_fit_points`), in the plug-in since **1.8.0**. A plug-in that does not have it refuses it, and nothing is sent.

**Live proof.** **NOT RUN**: built and tested offline, never run in AutoCAD (rows AI12, AI13).

### `autocad_edit_vertex`

**What it does.** Move one vertex of a polyline or one end of a line; add or remove a polyline vertex.
An arc next to a moved vertex stays an arc (its bulge is kept, as when you drag a grip). Removing a vertex between two arcs makes them one straight segment, and says so. One undo step.

**The problem it solves.**
- "that box is drawn 200 too tall, pull its top corners down" -> operation='move' on each top vertex, displacement=[0, -200] (or autocad_stretch for both at once).
- "move the end of that line to the column centre" -> vertex=1, to_point=the centre.
- "put a kink in the cable tray at x=4500" -> operation='add'.
- *Not for:* the whole object should move - use autocad_move_entities; or several vertices move together - use autocad_stretch.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. Needs the **Changes** padlock ON (Heron tab > Settings > Changes).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. In **Settings**, turn **Changes** ON (each asks first). They are all OFF when AutoCAD starts.
3. Ask Claude, for example: *"that box is drawn 200 too tall, pull its top corners down"*
4. Read the first line of the answer, then ask for a preview to look at the result.

**What it needs from you.**
- Needs `handle`: The polyline or line to change.
- Optional: `operation`, `vertex`, `near`, `to_point`, `displacement`, `coords`.

**The result to expect.**
- One line first (DONE, NOTHING CHANGED, REFUSED or OUTCOME UNKNOWN), then what was made or changed.
- It is one undo step. Add `dry_run=true` to try it first: it runs, reports, and Heron goes back to its UNDO mark.
- Technical shape of the answer: `JSON: {"handle", "operation", "vertex", "from"?, "to"?, "vertex_count", "arc_straightened"?}`

**Limits and versions.**
- The plug-in only guards it (padlocks, Keep or Discard); the work itself is done over COM.

**Live proof.** **NOT RUN**: built and tested offline, never run in AutoCAD (rows AA11).

### `autocad_explode`

**What it does.** Explode blocks, polylines and other compound objects into the pieces they are made of.
The pieces are new objects; the original is erased, so Heron asks the modeller "Keep the change, or undo the whole change?": anything but Keep puts the drawing back as it was (D-136). A block with attributes is skipped unless allow_attribute_loss is true (exploded, AutoCAD shows each attribute's tag, not its value). One undo step.

**The problem it solves.**
- "explode that imported block so I can fix one line in it".
- "break that polyline into separate lines and arcs".
- *Not for:* you want to change one segment's shape - use autocad_edit_vertex or autocad_break_curve, which keep it one object. Parts should stay blocks (drafting rule 2).

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. Needs the **Changes** padlock ON (Heron tab > Settings > Changes).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. In **Settings**, turn **Changes** ON (each asks first). They are all OFF when AutoCAD starts.
3. Ask Claude, for example: *"explode that imported block so I can fix one line in it"*
4. Read the first line of the answer, then ask for a preview to look at the result.

**What it needs from you.**
- Needs `handles`: Handles of the entities to act on, e.g. ['1A4', '1A5']. Get them from autocad_list_entities, autocad_get_selection, or from the tool that created the ...
- Optional: `allow_attribute_loss`.

**The result to expect.**
- One line first (DONE, NOTHING CHANGED, REFUSED or OUTCOME UNKNOWN), then what was made or changed.
- It is one undo step. Add `dry_run=true` to try it first: it runs, reports, and Heron goes back to its UNDO mark.
- Technical shape of the answer: `JSON: {"exploded": n, "objects": [{"handle", "type", "new_handles", "attributes"?}], "skipped": [{"handle", "reason"}], "failed": [...]}`

**Limits and versions.**
- The plug-in only guards it (padlocks, Keep or Discard); the work itself is done over COM.

**Live proof.** **NOT RUN**: built and tested offline, never run in AutoCAD (rows AA13, BC4, CF1).

### `autocad_fillet_chamfer`

**What it does.** Round a corner with an arc (fillet) or cut it straight (chamfer): two objects, or a polyline's corners.
Two lines: each is trimmed or extended to the arc's tangent point (or the chamfer's end), and the new arc or line takes the first line's layer, colour and linetype. A line and an arc, two arcs, or the ends of open polylines are met the same way (the arc is run on round its circle where it has to be; a polyline keeps all but its end segment and stays one polyline). AutoCAD's own CHAMFER takes straight objects only, so a chamfer to an arc is measured along the arc, from the corner (D-144).

**The problem it solves.**
- "put a 150 radius on that duct corner" -> operation='fillet', the two lines, radius=150.
- "make those two lines meet in a clean corner" -> operation='fillet', radius=0.
- "round all the corners of the plinth outline at 25" -> one polyline, radius=25.
- "chamfer that corner 50 by 30" -> operation='chamfer', distance=50, distance2=30.
- *Not for:* the corner is a 3D solid's edge - use autocad_fillet_solid_edges or autocad_chamfer_solid_edges.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. Needs the **Changes** padlock ON (Heron tab > Settings > Changes).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. In **Settings**, turn **Changes** ON (each asks first). They are all OFF when AutoCAD starts.
3. Ask Claude, for example: *"put a 150 radius on that duct corner"*
4. Read the first line of the answer, then ask for a preview to look at the result.

**What it needs from you.**
- Needs `operation`: 'fillet' rounds the corner with an arc; 'chamfer' cuts it with a straight line.
- Needs `handles`: Two objects that make a corner (they need not touch): lines, arcs, or open polylines (a polyline gives its end), in any mix.
- Optional: `radius`, `distance`, `distance2`, `angle`, `vertices`, `keep_points`, `coords`.

**The result to expect.**
- One line first (DONE, NOTHING CHANGED, REFUSED or OUTCOME UNKNOWN), then what was made or changed.
- It is one undo step. Add `dry_run=true` to try it first: it runs, reports, and Heron goes back to its UNDO mark.
- Technical shape of the answer: `JSON: two lines: {"operation", "lines": [h1, h2], "arc" | "chamfer_line": handle | null, "corner", "tangent_points"?, "distances"?};`

**Limits and versions.**
- The plug-in only guards it (padlocks, Keep or Discard); the work itself is done over COM.

**Live proof.** **NOT RUN**: built and tested offline, never run in AutoCAD (rows AA6, BH5).

### `autocad_get_entity`

**What it does.** Read every available property of one entity, including its extents.

**The problem it solves.**
- You have a handle and need its exact coordinates.
- "which text does this leader point from?"
- *Not for:* you want many entities (use autocad_list_entities).

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. No padlock needed: it only reads the drawing. Heron must be pressed (connected).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. Ask Claude, for example: *"which text does this leader point from?"*
3. Read the answer Claude gives back.

**What it needs from you.**
- Needs `handle`: The entity's handle, e.g. '1A4'. Handles come from autocad_list_entities, autocad_get_selection, or the tool that created the entity.

**The result to expect.**
- Claude reads the answer back to you in words; nothing in the drawing changes.
- Technical shape of the answer: `JSON with the common properties (handle, type, layer, color, linetype), the type-specific geometry (for a circle: center, radius, area; for text: text, height, rotation_degrees; for a block: block_name, insertion_point, scale, attributes;`

**Limits and versions.**
- The plug-in only guards it (padlocks, Keep or Discard); the work itself is done over COM.

**Live proof.** **NOT RUN**: built and tested offline, never run in AutoCAD (rows AW11, AI12, AL1, AL11, BL7, BV3, BV4, CI9).

### `autocad_get_extents`

**What it does.** Find the bounding box of the drawing's geometry.
Use this to size a sheet, place a title block clear of the drawing, or work out where to put new geometry relative to what already exists. The objects are measured by Heron's plug-in inside AutoCAD in one go, those on frozen and switched-off layers too. With an older plug-in one layer's objects are measured over COM, slower, with the same answer, but the whole drawing's box is then the one AutoCAD keeps (EXTMIN/EXTMAX), which can stay too big after something far away was erased: "note" says so.

**The problem it solves.**
- "how big is this drawing" before choosing a sheet size or a viewport scale.
- Something plots tiny: a stray object far from the rest shows up here.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. No padlock needed: it only reads the drawing. Heron must be pressed (connected).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. Ask Claude, for example: *"how big is this drawing"*
3. Read the answer Claude gives back.

**What it needs from you.**
- Optional: `layer`.

**The result to expect.**
- Claude reads the answer back to you in words; nothing in the drawing changes.
- Technical shape of the answer: `JSON: {"min": [x, y, z], "max": [x, y, z], "width": float, "height": float, "center": [x, y], "units": str, "entity_count": int, "scope": str, "note": str} # only when AutoCAD's own box differs, or is all there is`

**Limits and versions.**
- Returns an empty-drawing error when there is no geometry to measure, rather than the meaningless extents AutoCAD reports for a blank file.
- A layer holding only rays or construction lines has no extents either, and says so.
- Uses the plug-in for speed when it can (from plug-in 1.9.0); otherwise it does the same job over COM.

**Live proof.** **NOT RUN**: built and tested offline, never run in AutoCAD (rows AS4, AS5, AM1, BV7, CB8).

### `autocad_group`

**What it does.** Make a named group, add or remove objects, or ungroup (the objects stay). AutoCAD's GROUP and UNGROUP.
A group is a set of objects picked together; unlike a block, each stays its own object on its own layer. One undo step.

**The problem it solves.**
- "group the pump, its valves and its base so I can move them together" -> operation='make', name='PUMP-01'.
- "ungroup that" -> operation='ungroup', handles=[one of its objects].
- "add the strainer to the pump group" -> operation='add'.
- *Not for:* the set is a repeated part - make it a block with autocad_make_block (drafting rule 2).

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. Needs the **Changes** padlock ON (Heron tab > Settings > Changes).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. In **Settings**, turn **Changes** ON (each asks first). They are all OFF when AutoCAD starts.
3. Ask Claude, for example: *"group the pump, its valves and its base so I can move them together"*
4. Read the first line of the answer, then ask for a preview to look at the result.

**What it needs from you.**
- Needs `operation`: 'make' a named group from the objects; 'ungroup' (the group goes, its objects stay); 'add' objects to a group; 'remove' objects from it.
- Optional: `name`, `handles`.

**The result to expect.**
- One line first (DONE, NOTHING CHANGED, REFUSED or OUTCOME UNKNOWN), then what was made or changed.
- It is one undo step. Add `dry_run=true` to try it first: it runs, reports, and Heron goes back to its UNDO mark.
- Technical shape of the answer: `JSON: make: {"made", "members"}; add / remove: {"group", "added" | "removed", "members", "not_in_group"?}; ungroup: {"ungrouped": [names], "objects_kept": n}`

**Limits and versions.**
- The plug-in only guards it (padlocks, Keep or Discard); the work itself is done over COM.

**Live proof.** **NOT RUN**: built and tested offline, never run in AutoCAD (rows AA17).

### `autocad_hyperlinks`

**What it does.** Link objects to a file, a data sheet or a web page with a hyperlink, or take the link off (HYPERLINK).
In AutoCAD, Ctrl+click on the object opens the link: a supplier's data sheet on a piece of equipment, the O&M manual, a detail drawing, a web page. One link per object, as AutoCAD's own HYPERLINK command keeps: 'set' replaces the link an object had. The answer gives each object's link before and after. One undo step.

**The problem it solves.**
- "link the AHU block to its data sheet" — handles=[the block], url='C:\\Project\\Submittals\\AHU-01.pdf', description='AHU-01 data sheet'.
- "put the manufacturer's web page on all the fan coil units" — the FCU handles, url='https://...'.
- "take the old links off these" — action='remove'.
- *Not for:* you only want to see the links — autocad_list_hyperlinks.
- *Not for:* the text should show on the drawing — autocad_add_label.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. Needs the **Changes** padlock ON (Heron tab > Settings > Changes).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. In **Settings**, turn **Changes** ON (each asks first). They are all OFF when AutoCAD starts.
3. Ask Claude, for example: *"link the AHU block to its data sheet"*
4. Read the first line of the answer, then ask for a preview to look at the result.

**What it needs from you.**
- Needs `handles`: Handles of the entities to act on, e.g. ['1A4', '1A5']. Get them from autocad_list_entities, autocad_get_selection, or from the tool that created the ...
- Optional: `action`, `url`, `description`, `location`.

**The result to expect.**
- One line first (DONE, NOTHING CHANGED, REFUSED or OUTCOME UNKNOWN), then what was made or changed.
- It is one undo step. Add `dry_run=true` to try it first: it runs, reports, and Heron goes back to its UNDO mark.
- Technical shape of the answer: `JSON: {"action": str, "changed": int, "handles": [str], "objects": [{"handle", "type", "before": [link], "after": [link]}], "failed"?: [{"handle", "reason", "lost"?: [link]}]}`

**Limits and versions.**
- 'set' with neither a url nor a location is refused before anything changes.
- An object that refuses (a locked layer) is listed under "failed"; the rest are still done.
- The plug-in only guards it (padlocks, Keep or Discard); the work itself is done over COM.

**Live proof.** **NOT RUN**: built and tested offline, never run in AutoCAD (rows AQ8, CD10).

### `autocad_join_curves`

**What it does.** Join lines, arcs and polylines that meet end to end into one object: AutoCAD's JOIN.
Lines in one straight line become one line; arcs of one circle one arc; anything else one polyline, closed when the run comes back to its start. Vertices inside a polyline are kept. The others are erased, so Heron asks the modeller "Keep the change, or undo the whole change?": anything but Keep puts the drawing back as it was (D-136). A branch, a gap or a closed piece is refused, saying where. One undo step.

**The problem it solves.**
- "make that pipe run one polyline so I can measure it" -> all its lines and arcs.
- "those two lines are one wall, join them" -> both lines.
- "close up the room outline" -> its four lines (comes back closed).
- *Not for:* you only need the total length - use autocad_total_length; or the pieces branch - join each branch.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. Needs the **Changes** padlock ON (Heron tab > Settings > Changes).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. In **Settings**, turn **Changes** ON (each asks first). They are all OFF when AutoCAD starts.
3. Ask Claude, for example: *"make that pipe run one polyline so I can measure it"*
4. Read the first line of the answer, then ask for a preview to look at the result.

**What it needs from you.**
- Needs `handles`: The lines, arcs and open polylines to join end to end, in any order and direction. The first one gives the result its layer, colour and linetype.
- Optional: `gap`.

**The result to expect.**
- One line first (DONE, NOTHING CHANGED, REFUSED or OUTCOME UNKNOWN), then what was made or changed.
- It is one undo step. Add `dry_run=true` to try it first: it runs, reports, and Heron goes back to its UNDO mark.
- Technical shape of the answer: `JSON: {"joined": n, "handle", "kind": "line" | "arc" | "polyline", "closed", "order": [handles], "removed": [handles], "vertex_count"}`

**Limits and versions.**
- The plug-in only guards it (padlocks, Keep or Discard); the work itself is done over COM.

**Live proof.** **NOT RUN**: built and tested offline, never run in AutoCAD (rows AA10, BC1, BC6, BC8, BC9, BG1).

### `autocad_lengthen`

**What it does.** Make a line, an arc or an open polyline longer or shorter at one end: AutoCAD's LENGTHEN Delta, Total and Percent.
The end runs on along its own line (a straight end) or round its own circle (an arc end, never to a full circle); a shorter object is cut back along its own shape, over as many segments as it takes, arcs kept as arcs. The object keeps its handle, layer and look. Works in plan on flat objects. An object on a locked layer, a closed polyline, a circle and a change that would leave nothing are refused. One undo step.

**The problem it solves.**
- "make that pipe 500 longer at the north end" -> mode='delta', value=500, points=[a point near the north end].
- "cut that duct back by 150" -> mode='delta', value=-150.
- "make those branch lines exactly 2400 long" -> mode='total', value=2400, the branch handles.
- "lengthen the arc by 25 percent" -> mode='percent', value=125.
- *Not for:* the end has to reach a wall or another line - use autocad_trim_extend; or to a point - use autocad_edit_vertex.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. Needs the **Changes** padlock ON (Heron tab > Settings > Changes).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. In **Settings**, turn **Changes** ON (each asks first). They are all OFF when AutoCAD starts.
3. Ask Claude, for example: *"make that pipe 500 longer at the north end"*
4. Read the first line of the answer, then ask for a preview to look at the result.

**What it needs from you.**
- Needs `handles`: The lines, arcs or open polylines to make longer or shorter.
- Needs `mode`: 'delta' adds 'value' to the length (a negative value shortens it); 'total' makes the whole object 'value' long;
- Needs `value`: The distance, the total length or the percent, as 'mode' says.
- Optional: `end`, `points`, `coords`.

**The result to expect.**
- One line first (DONE, NOTHING CHANGED, REFUSED or OUTCOME UNKNOWN), then what was made or changed.
- It is one undo step. Add `dry_run=true` to try it first: it runs, reports, and Heron goes back to its UNDO mark.
- Technical shape of the answer: `JSON: {"mode", "done": n, "objects": [{"handle", "end", "was", "now", "changed_by"}], "failed": [{"handle", "reason"}]}`

**Limits and versions.**
- The plug-in only guards it (padlocks, Keep or Discard); the work itself is done over COM.

**Live proof.** **NOT RUN**: built and tested offline, never run in AutoCAD (rows BH1, BH2, BH3, BH4).

### `autocad_list_entities`

**What it does.** List entities in the active drawing, filtered by type, layer or colour.
Filtering happens inside AutoCAD rather than in Python, so this stays fast on drawings with tens of thousands of entities. On an unfamiliar drawing, call it once with summary_only=true to learn what is there, then again with filters to get the entities you actually need. The summary is counted by Heron's plug-in inside AutoCAD in one go; with an older plug-in it is counted over COM, slower, with the same answer.

**The problem it solves.**
- "what's in this drawing?" -> summary_only=true.
- "list every circle on layer HOLES" -> entity_type="circle", layer="HOLES".
- "give me the handles of all 400 pipes on this layer" -> layer=..., compact=true, limit=500.
- "which leaders have lost their text?" -> entity_type="leader", compact=true: rows ending "no text attached". That is not proof the text was erased; check with the modeller before deleting any.
- *Not for:* you already have a handle (use autocad_get_entity).

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. No padlock needed: it only reads the drawing. Heron must be pressed (connected).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. Ask Claude, for example: *"what's in this drawing?"*
3. Read the answer Claude gives back.

**What it needs from you.**
- Optional: `entity_type`, `layer`, `block_name`, `color`, `summary_only`, `include_geometry`, `limit`, `offset`, `compact`.

**The result to expect.**
- Claude reads the answer back to you in words; nothing in the drawing changes.
- Technical shape of the answer: `JSON. With summary_only=false: { "total_matching": int, # matches before paging "count": int, # entities in this response "offset": int, "has_more": bool, "next_offset": int | null, "filters": {...}, # what was actually applied "entities" ...`

**Limits and versions.**
- Uses the plug-in for speed when it can (from plug-in 1.9.0); otherwise it does the same job over COM.

**Live proof.** **NOT RUN**: built and tested offline, never run in AutoCAD (rows A31, AF24, AS1, AS3, AN13, AL1, BL1, BL2, BL5, BT8, BV1, BV2, BV5, CF4, CL7, CL10).

### `autocad_list_groups`

**What it does.** List the drawing's groups with their members.
Unnamed groups (AutoCAD names them *A1, *A2 ...) are listed too, marked.

**The problem it solves.**
- "what groups are in this drawing?"
- "is that pump in a group?" -> handle=the pump.
- *Not for:* you want blocks - use autocad_list_blocks.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. No padlock needed: it only reads the drawing. Heron must be pressed (connected).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. Ask Claude, for example: *"what groups are in this drawing?"*
3. Read the answer Claude gives back.

**What it needs from you.**
- Optional: `name`, `handle`, `most`.

**The result to expect.**
- Claude reads the answer back to you in words; nothing in the drawing changes.
- Technical shape of the answer: `JSON: {"count", "groups": [{"name", "unnamed", "member_count", "members": [{"handle", "type", "layer"}], "members_more"?}]}`

**Limits and versions.**
- The plug-in only guards it (padlocks, Keep or Discard); the work itself is done over COM.

**Live proof.** **NOT RUN**: built and tested offline, never run in AutoCAD (rows AA17).

### `autocad_list_hyperlinks`

**What it does.** List the hyperlinks on objects: on the ones given, or on every linked object in the drawing.
Each object's handle, type and layer, with its link: the address or file it opens, the hover text and the named view. Use it to check the links before an issue, or to find which equipment still has no data sheet. Reads only.

**The problem it solves.**
- "which objects have hyperlinks in this drawing?" — no handles.
- "what does this fan link to?" — handles=[the fan].
- *Not for:* you want to add or remove one — autocad_hyperlinks.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. No padlock needed: it only reads the drawing. Heron must be pressed (connected).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. Ask Claude, for example: *"which objects have hyperlinks in this drawing?"*
3. Read the answer Claude gives back.

**What it needs from you.**
- Optional: `handles`, `limit`.

**The result to expect.**
- Claude reads the answer back to you in words; nothing in the drawing changes.
- Technical shape of the answer: `JSON: {"count": int, "objects": [{"handle", "type", "layer", "links": [{"url", "description", "location"}]}], "truncated"?: bool}`

**Limits and versions.**
- A handle that is not in the drawing points at autocad_list_entities.
- The whole-drawing search covers model space and every layout, not objects nested inside other objects.
- The plug-in only guards it (padlocks, Keep or Discard); the work itself is done over COM.

**Live proof.** **NOT RUN**: built and tested offline, never run in AutoCAD (rows AQ9).

### `autocad_match_properties`

**What it does.** Copy layer, colour, linetype, lineweight, transparency (and text or dimension style) from one object to others.
AutoCAD's MATCHPROP, with the properties named. Only values that differ are written; a property a target does not have (a text style on a line) is skipped and said. An object that already matches opens no undo step. One undo step.

**The problem it solves.**
- "make these pipes look like that one" -> source=that pipe, the pipes as handles.
- "put the new text in the same style as the old notes" -> properties=['layer', 'text_style'].
- "these dimensions should match that one" -> properties=['all'].
- *Not for:* you know the values - use autocad_modify_entity.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. Needs the **Changes** padlock ON (Heron tab > Settings > Changes).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. In **Settings**, turn **Changes** ON (each asks first). They are all OFF when AutoCAD starts.
3. Ask Claude, for example: *"make these pipes look like that one"*
4. Read the first line of the answer, then ask for a preview to look at the result.

**What it needs from you.**
- Needs `source`: The handle of the object to copy the properties from.
- Needs `handles`: The objects to give those properties to.
- Optional: `properties`.

**The result to expect.**
- One line first (DONE, NOTHING CHANGED, REFUSED or OUTCOME UNKNOWN), then what was made or changed.
- It is one undo step. Add `dry_run=true` to try it first: it runs, reports, and Heron goes back to its UNDO mark.
- Technical shape of the answer: `JSON: {"matched": n, "handles", "properties", "before_after": [{"handle", "property", "from", "to"}], "already": [handles], "skipped": [{"handle", "property"}], "failed": [...]}`

**Limits and versions.**
- The plug-in only guards it (padlocks, Keep or Discard); the work itself is done over COM.

**Live proof.** **NOT RUN**: built and tested offline, never run in AutoCAD (rows AA15).

### `autocad_measure`

**What it does.** Measure a distance between points, or total lengths and areas.
Three modes, picked by which arguments you pass: - point1 + point2: straight-line distance and bearing between them. - handles: summed length and area of those specific entities. - layer: summed length and area of everything on that layer.

**The problem it solves.**
- "how far is it from 0,0 to 3000,4000?" -> point1/point2.
- "total length of everything on layer PIPE-CWS" -> layer.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. No padlock needed: it only reads the drawing. Heron must be pressed (connected).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. Ask Claude, for example: *"how far is it from 0,0 to 3000,4000?"*
3. Read the answer Claude gives back.

**What it needs from you.**
- Optional: `point1`, `point2`, `handles`, `layer`.

**The result to expect.**
- Claude reads the answer back to you in words; nothing in the drawing changes.
- Technical shape of the answer: `JSON. Point-to-point mode: {"mode": "distance", "distance": float, "dx": float, "dy": float, "angle_degrees": float, "units": str} Totalling mode: {"mode": "totals", "entity_count": int, "total_length": float, "total_area": float, "units" ...`

**Limits and versions.**
- Returns an error naming the three modes if no usable combination of arguments is given.
- Uses the plug-in for speed when it can (from plug-in 1.9.0); otherwise it does the same job over COM.

**Live proof.** **NOT RUN**: built and tested offline, never run in AutoCAD (rows AA7, BB4, BB5, AO9, BH3, BT5, CL9, CL10).

### `autocad_mirror_entities`

**What it does.** Mirror entities across a line defined by two points.

**The problem it solves.**
- "mirror this about the vertical centreline at x=5000" -> axis_point1=[5000,0], axis_point2=[5000,1000].

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. Needs the **Changes** padlock ON (Heron tab > Settings > Changes).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. In **Settings**, turn **Changes** ON (each asks first). They are all OFF when AutoCAD starts.
3. Ask Claude, for example: *"mirror this about the vertical centreline at x=5000"*
4. Read the first line of the answer, then ask for a preview to look at the result.

**What it needs from you.**
- Needs `handles`: Handles of the entities to act on, e.g. ['1A4', '1A5']. Get them from autocad_list_entities, autocad_get_selection, or from the tool that created the ...
- Needs `axis_point1`: First point on the mirror line, as [x, y].
- Needs `axis_point2`: Second point on the mirror line, as [x, y].
- Optional: `delete_original`, `coords`.

**The result to expect.**
- One line first (DONE, NOTHING CHANGED, REFUSED or OUTCOME UNKNOWN), then what was made or changed.
- It is one undo step. Add `dry_run=true` to try it first: it runs, reports, and Heron goes back to its UNDO mark.
- Technical shape of the answer: `JSON: {"mirrored": int, "new_handles": [str], "originals_deleted": bool} With delete_original, "originals_deleted" is true only when every original is gone; "originals_kept" lists those that would not go.`

**Limits and versions.**
- The plug-in only guards it (padlocks, Keep or Discard); the work itself is done over COM.

**Live proof.** **NOT RUN**: built and tested offline, never run in AutoCAD (rows CJ6).

### `autocad_modify_entity`

**What it does.** Change properties of existing entities: layer, colour, linetype, lineweight, transparency, text.
Only the arguments you pass are changed; everything else is left alone. Properties that do not apply to an entity's type are skipped for that entity and reported, so a mixed selection does not fail as a whole.

**The problem it solves.**
- "put those on layer A-WALL and make them red" -> layer="A-WALL", color="red".
- "fix that label to say ROOM 12" -> text="ROOM 12".
- "make the existing services 0.18 lineweight and 50% see-through" -> lineweight=0.18, transparency=50.
- *Not for:* the values should come from another object - use autocad_match_properties.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. Needs the **Changes** padlock ON (Heron tab > Settings > Changes).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. In **Settings**, turn **Changes** ON (each asks first). They are all OFF when AutoCAD starts.
3. Ask Claude, for example: *"put those on layer A-WALL and make them red"*
4. Read the first line of the answer, then ask for a preview to look at the result.

**What it needs from you.**
- Needs `handles`: Handles of the entities to act on, e.g. ['1A4', '1A5']. Get them from autocad_list_entities, autocad_get_selection, or from the tool that created the ...
- Optional: `layer`, `color`, `linetype`, `text`, `height`, `radius`, `closed`, `lineweight`, `transparency`, `layer_lock_override`.

**The result to expect.**
- One line first (DONE, NOTHING CHANGED, REFUSED or OUTCOME UNKNOWN), then what was made or changed.
- It is one undo step. Add `dry_run=true` to try it first: it runs, reports, and Heron goes back to its UNDO mark.
- Technical shape of the answer: `JSON: {"modified": int, "handles": [str], "applied": [str], "before_after": [{"handle", "property", "from", "to"}] (first 50), "already": [str], "skipped": [{"handle": str, "type": str, "property": str}], "failed": [{"handle": str ...`

**Limits and versions.**
- Reports a locked layer explicitly, and can work around it when layer_lock_override is true.
- The plug-in only guards it (padlocks, Keep or Discard); the work itself is done over COM.

**Live proof.** **NOT RUN**: built and tested offline, never run in AutoCAD (rows T4, T6, AA16, AL6, AL9, CJ6).

### `autocad_move_entities`

**What it does.** Move entities by a displacement, or from one point to another.

**The problem it solves.**
- "shift those 3 m to the right" -> displacement=[3000, 0] in a millimetre drawing.
- "move it from the corner to the centre" -> from_point and to_point.
- "slide it 600 along the grid" on a turned UCS -> displacement=[600, 0], coords="ucs".

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. Needs the **Changes** padlock ON (Heron tab > Settings > Changes).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. In **Settings**, turn **Changes** ON (each asks first). They are all OFF when AutoCAD starts.
3. Ask Claude, for example: *"shift those 3 m to the right"*
4. Read the first line of the answer, then ask for a preview to look at the result.

**What it needs from you.**
- Needs `handles`: Handles of the entities to act on, e.g. ['1A4', '1A5']. Get them from autocad_list_entities, autocad_get_selection, or from the tool that created the ...
- Optional: `displacement`, `from_point`, `to_point`, `coords`.

**The result to expect.**
- One line first (DONE, NOTHING CHANGED, REFUSED or OUTCOME UNKNOWN), then what was made or changed.
- It is one undo step. Add `dry_run=true` to try it first: it runs, reports, and Heron goes back to its UNDO mark.
- Technical shape of the answer: `JSON: {"moved": int, "handles": [str], "displacement": [dx, dy, dz]} Plus "failed" listing any entity that refused, with the reason. The displacement reported is the world one; with coords="ucs" also "converted_from_ucs".`

**Limits and versions.**
- The plug-in only guards it (padlocks, Keep or Discard); the work itself is done over COM.

**Live proof.** **NOT RUN**: built and tested offline, never run in AutoCAD (rows AI2, BQ5).

### `autocad_offset_entities`

**What it does.** Create parallel copies of lines, polylines, arcs and circles.
This is how wall thicknesses, kerbs, setbacks and pipe runs get drawn from a single centreline.

**The problem it solves.**
- "give me the inside face of that wall, 200 in" -> distance=200, side towards the point you name.
- "a kerb line 150 either side" -> both_sides=true.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. Needs the **Changes** padlock ON (Heron tab > Settings > Changes).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. In **Settings**, turn **Changes** ON (each asks first). They are all OFF when AutoCAD starts.
3. Ask Claude, for example: *"give me the inside face of that wall, 200 in"*
4. Read the first line of the answer, then ask for a preview to look at the result.

**What it needs from you.**
- Needs `handles`: Handles of the entities to act on, e.g. ['1A4', '1A5']. Get them from autocad_list_entities, autocad_get_selection, or from the tool that created the ...
- Needs `distance`: Offset distance. Positive offsets outward or to the left of the direction of travel; negative offsets the other way.
- Optional: `both_sides`.

**The result to expect.**
- One line first (DONE, NOTHING CHANGED, REFUSED or OUTCOME UNKNOWN), then what was made or changed.
- It is one undo step. Add `dry_run=true` to try it first: it runs, reports, and Heron goes back to its UNDO mark.
- Technical shape of the answer: `JSON: {"offset": int, "new_handles": [str], "distance": float}`

**Limits and versions.**
- Text, blocks, hatches and dimensions cannot be offset; each is reported in "failed" with its type rather than aborting the call.
- The plug-in only guards it (padlocks, Keep or Discard); the work itself is done over COM.

**Live proof.** **NO ROW**: no row of the register names this tool, so nothing about it was checked in AutoCAD.

### `autocad_overkill`

**What it does.** Find and delete doubled and overlapping lines, arcs and circles - AutoCAD's OVERKILL.
An import from Revit or IFC often draws every wall line twice, or in pieces lying over each other. This finds them and says, by handle, what would go and why: an exact copy, a line lying inside a longer one, lines overlapping on one straight line (merged into the oldest one, which is stretched to cover them), arcs on one circle, zero-length lines, a copy of a polyline, a loose line lying on a polyline. The oldest object (lowest handle) is always the one kept.

**The problem it solves.**
- "the architect's import has doubled lines, clean them up" — first call lists them, then confirm=true with its plan_id.
- "run overkill on the A-WALL layer" — layers=['A-WALL'].
- "delete duplicate lines after the Revit export".
- "merge the overlapping duct lines into one".
- *Not for:* you want to delete objects you already picked - autocad_delete_entities.
- *Not for:* you want overlapping objects listed for a check - autocad_checklist's overlap check reports without changing.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. Needs the **Changes** padlock ON (Heron tab > Settings > Changes).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. In **Settings**, turn **Changes** ON (each asks first). They are all OFF when AutoCAD starts.
3. Ask Claude, for example: *"the architect's import has doubled lines, clean them up"*
4. Read the first line of the answer, then ask for a preview to look at the result.

**What it needs from you.**
- Optional: `layers`, `handles`, `tolerance`, `ignore_layer`, `join_end_to_end`, `tidy_polylines`, `space`, `confirm`, `plan_id`.

**The result to expect.**
- One line first (DONE, NOTHING CHANGED, REFUSED or OUTCOME UNKNOWN), then what was made or changed.
- It is one undo step. Add `dry_run=true` to try it first: it runs, reports, and Heron goes back to its UNDO mark.
- Technical shape of the answer: `JSON: {"confirmed": bool, "plan_id": str, "looked_at": int, "erase_count": int, "stretch_count": int, "erase": [{"handle", "type", "reason", "kept"}], "change": [{"handle", "type", "start", "end" | "start_angle", "end_angle", "was" ...`

**Limits and versions.**
- Over 20,000 curves (or 200,000 objects in the space) is refused: give layers or handles, or type OVERKILL in AutoCAD.
- A locked layer among the objects to change is named, and nothing is changed.
- confirm=true without the listing's plan_id, or after the drawing changed, does nothing and says to list again.
- The plug-in only guards it (padlocks, Keep or Discard); the work itself is done over COM.

**Live proof.** **NOT RUN**: built and tested offline, never run in AutoCAD (rows AD1, AD13).

### `autocad_polyline_info`

**What it does.** Every vertex and segment of a run: lengths, arcs (centre, radius, sweep), total, area, centroid.
The centroid (closed shapes) is the place for a room or zone tag.

**The problem it solves.**
- "is that slot one object, and what is its perimeter" -> segment count, which are arcs, radii, total length.
- Checking a flat pattern: each arc must be as long as the girth it rolls onto (pi x diameter).

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. No padlock needed: it only reads the drawing. Heron must be pressed (connected).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. Ask Claude, for example: *"is that slot one object, and what is its perimeter"*
3. Read the answer Claude gives back.

**What it needs from you.**
- Needs `handle`: A line, polyline, arc or circle.

**The result to expect.**
- Claude reads the answer back to you in words; nothing in the drawing changes.
- Technical shape of the answer: `JSON: {"total_length", "area", "centroid", "segments": [...], "vertices": [...]}`

**Limits and versions.**
- The plug-in only guards it (padlocks, Keep or Discard); the work itself is done over COM.

**Live proof.** **NOT RUN**: built and tested offline, never run in AutoCAD (rows W7, AA8, BH4).

### `autocad_rotate_entities`

**What it does.** Rotate entities about a base point.

**The problem it solves.**
- "turn that 90 degrees about the origin" -> base_point=[0,0], angle=90.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. Needs the **Changes** padlock ON (Heron tab > Settings > Changes).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. In **Settings**, turn **Changes** ON (each asks first). They are all OFF when AutoCAD starts.
3. Ask Claude, for example: *"turn that 90 degrees about the origin"*
4. Read the first line of the answer, then ask for a preview to look at the result.

**What it needs from you.**
- Needs `handles`: Handles of the entities to act on, e.g. ['1A4', '1A5']. Get them from autocad_list_entities, autocad_get_selection, or from the tool that created the ...
- Needs `base_point`: Point to rotate about, as [x, y].
- Needs `angle`: Rotation in DEGREES. Positive is counter-clockwise, negative is clockwise.
- Optional: `coords`.

**The result to expect.**
- One line first (DONE, NOTHING CHANGED, REFUSED or OUTCOME UNKNOWN), then what was made or changed.
- It is one undo step. Add `dry_run=true` to try it first: it runs, reports, and Heron goes back to its UNDO mark.
- Technical shape of the answer: `JSON: {"rotated": int, "handles": [str], "angle_degrees": float, "base_point": [x, y]} base_point and angle_degrees are as given; with coords="ucs" also "converted_from_ucs".`

**Limits and versions.**
- The plug-in only guards it (padlocks, Keep or Discard); the work itself is done over COM.

**Live proof.** **NOT RUN**: built and tested offline, never run in AutoCAD (rows AI2).

### `autocad_scale_entities`

**What it does.** Scale entities uniformly about a base point.

**The problem it solves.**
- "this detail came in at 1:10, make it full size" -> scale_factor=10 about a base point you can check afterwards.
- *Not for:* you only want the plot bigger - that is the viewport scale, autocad_change_viewport.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. Needs the **Changes** padlock ON (Heron tab > Settings > Changes).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. In **Settings**, turn **Changes** ON (each asks first). They are all OFF when AutoCAD starts.
3. Ask Claude, for example: *"this detail came in at 1:10, make it full size"*
4. Read the first line of the answer, then ask for a preview to look at the result.

**What it needs from you.**
- Needs `handles`: Handles of the entities to act on, e.g. ['1A4', '1A5']. Get them from autocad_list_entities, autocad_get_selection, or from the tool that created the ...
- Needs `base_point`: The point that stays fixed while everything scales around it, as [x, y].
- Needs `factor`: Scale factor: 2 doubles the size, 0.5 halves it. Must be greater than zero.
- Optional: `coords`.

**The result to expect.**
- One line first (DONE, NOTHING CHANGED, REFUSED or OUTCOME UNKNOWN), then what was made or changed.
- It is one undo step. Add `dry_run=true` to try it first: it runs, reports, and Heron goes back to its UNDO mark.
- Technical shape of the answer: `JSON: {"scaled": int, "handles": [str], "factor": float, "base_point": [x, y]}`

**Limits and versions.**
- The plug-in only guards it (padlocks, Keep or Discard); the work itself is done over COM.

**Live proof.** **NO ROW**: no row of the register names this tool, so nothing about it was checked in AutoCAD.

### `autocad_select_connected`

**What it does.** Find a whole run: every line, polyline and arc joined end to end with the seed.
Returns its handles, total length and open ends (where the run stops), e.g. one pipe or cable route for a take-off or a check.

**The problem it solves.**
- "select that whole pipe run" from one line you can point at, then total it or move it as one.
- *Not for:* the run is all on its own layer - a layer filter is simpler.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. No padlock needed: it only reads the drawing. Heron must be pressed (connected).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. Ask Claude, for example: *"select that whole pipe run"*
3. Read the answer Claude gives back.

**What it needs from you.**
- Needs `handle`: Any line, polyline or arc of the run.
- Optional: `tolerance`, `same_layer`.

**The result to expect.**
- Claude reads the answer back to you in words; nothing in the drawing changes.
- Technical shape of the answer: `JSON: {"handles", "count", "total_length", "open_ends"}`

**Limits and versions.**
- The plug-in only guards it (padlocks, Keep or Discard); the work itself is done over COM.

**Live proof.** **NO ROW**: no row of the register names this tool, so nothing about it was checked in AutoCAD.

### `autocad_stretch`

**What it does.** Stretch objects: the vertices and line ends inside a window move, the rest stay. AutoCAD's STRETCH.
Lines and polylines are reshaped (arcs in a polyline keep their bulge). A circle, text, block or point moves whole when its centre or insertion point is inside; an arc, hatch, dimension or anything else moves only when it lies wholly inside, and is otherwise left and listed. One undo step.

**The problem it solves.**
- "that box is drawn 200 too tall" -> a window round its top edge, displacement=[0, -200].
- "stretch the plant room 600 east, walls, door and all" -> the walls and the door, a window round the east side.
- *Not for:* one vertex moves alone - use autocad_edit_vertex; or everything moves - use autocad_move_entities.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. Needs the **Changes** padlock ON (Heron tab > Settings > Changes).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. In **Settings**, turn **Changes** ON (each asks first). They are all OFF when AutoCAD starts.
3. Ask Claude, for example: *"that box is drawn 200 too tall"*
4. Read the first line of the answer, then ask for a preview to look at the result.

**What it needs from you.**
- Needs `handles`: The objects to stretch; only their points inside the window move.
- Needs `corner1`: One corner of the stretch window, as [x, y].
- Needs `corner2`: The opposite corner of the window, as [x, y].
- Optional: `displacement`, `from_point`, `to_point`, `coords`.

**The result to expect.**
- One line first (DONE, NOTHING CHANGED, REFUSED or OUTCOME UNKNOWN), then what was made or changed.
- It is one undo step. Add `dry_run=true` to try it first: it runs, reports, and Heron goes back to its UNDO mark.
- Technical shape of the answer: `JSON: {"reshaped": [{"handle", "vertices_moved"}], "moved_whole": [handles], "untouched": [handles], "skipped": [{"handle", "reason"}], "displacement"}`

**Limits and versions.**
- The plug-in only guards it (padlocks, Keep or Discard); the work itself is done over COM.

**Live proof.** **NOT RUN**: built and tested offline, never run in AutoCAD (rows AA12).

### `autocad_tidy_entities`

**What it does.** Clean up imported geometry: ByLayer overrides, one flat level, no leftovers.
The second half of turning an export into a shop drawing. An IFC or Revit drawing comes in with colour, linetype and lineweight set on every single object, so changing a layer appears to do nothing; with a real Z on work that should be flat, so trim and hatch misbehave; and with zero-length rubbish nobody can select. **dry_run is on by default.** Read the counts, then run again with dry_run=false. One undo step.

**The problem it solves.**
- "I changed the layer colour and nothing happened" — color_bylayer on its own.
- "the plan will not hatch" — flatten_z=0.
- After autocad_remap_layers, to finish the job.
- *Not for:* the overrides are deliberate; this clears them all within the scope you give, so narrow it with layer or entity_type.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. Needs the **Changes** padlock ON (Heron tab > Settings > Changes).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. In **Settings**, turn **Changes** ON (each asks first). They are all OFF when AutoCAD starts.
3. Ask Claude, for example: *"I changed the layer colour and nothing happened"*
4. Read the first line of the answer, then ask for a preview to look at the result.

**What it needs from you.**
- Optional: `color_bylayer`, `linetype_bylayer`, `lineweight_bylayer`, `flatten_z`, `zero_thickness`, `off_layer_0`, `delete_empty`, `layer`, `entity_type`, `handles`, and 1 more.

**The result to expect.**
- One line first (DONE, NOTHING CHANGED, REFUSED or OUTCOME UNKNOWN), then what was made or changed.
- It is one undo step. Add `dry_run=true` to try it first: it runs, reports, and Heron goes back to its UNDO mark.
- Technical shape of the answer: `JSON: { "dry_run": bool, "read": int, "counts": {"color_bylayer": 1240, "flatten_z": 980, ...}, "done": {...}, "failed": [{"handle", "do", "reason"}], "deleted": int, "sample": [{...}], "not_flattened": {"count", "by_reason", "first" ...`

**Limits and versions.**
- A locked or frozen layer is reported per object in "failed"; the rest still lands. A flattened object is read back: "done" counts only what is on the level.
- Nothing is deleted unless delete_empty is passed, and never on a dry run.
- The plug-in only guards it (padlocks, Keep or Discard); the work itself is done over COM.

**Live proof.** **NOT RUN**: built and tested offline, never run in AutoCAD (rows D26, CI1).

### `autocad_total_length`

**What it does.** Total length (and area of closed shapes) for a run take-off: pipe, duct, cable.
Lengths are in drawing units (check autocad_status). Splines and ellipses are measured from their definition.

**The problem it solves.**
- "how many metres of DN50 pipe on this layer" -> layer="M-PIPE-DN50".
- Cable, duct, kerb, skirting - anything bought by the metre.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. No padlock needed: it only reads the drawing. Heron must be pressed (connected).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. Ask Claude, for example: *"how many metres of DN50 pipe on this layer"*
3. Read the answer Claude gives back.

**What it needs from you.**
- Optional: `entity_type`, `layer`, `group_by`.

**The result to expect.**
- Claude reads the answer back to you in words; nothing in the drawing changes.
- Technical shape of the answer: `JSON: {"total_length", "total_area", "rows": [{layer|type, count, length, area, unmeasured}]}`

**Limits and versions.**
- Uses the plug-in for speed when it can (from plug-in 1.9.0); otherwise it does the same job over COM.

**Live proof.** **PARTLY**: rows A26 passed in AutoCAD 2027; the rest are NOT RUN (rows A26, BB1, BB2, BB3, BB10, CF5, CL9, CL10).

### `autocad_trim_extend`

**What it does.** Trim objects back to cutting edges, or extend them to boundaries: AutoCAD's TRIM and EXTEND.
Works in plan on lines, arcs and polylines (a polyline arc is cut on its arc; a closed polyline cut twice opens there; a circle becomes an arc, and the circle is erased, so Heron asks the modeller "Keep the change, or undo the whole change?": anything but Keep puts the drawing back as it was, D-136). Edges count as drawn, not as if they ran on (EDGEMODE 0). Pieces left after a trim are the object itself plus copies of it, so layer, colour and data stay.

**The problem it solves.**
- "trim the pipe back to the wall" -> operation='trim', edges=[the wall line], handles=[the pipe], points=[a point on the bit past the wall].
- "cut the duct between those two grid lines" -> trim with both grid lines as edges and a point between them.
- "extend those branch lines to the main" -> operation='extend', edges=[the main], handles=[the branches], no points.
- *Not for:* you want a gap round a valve or symbol on the line - use autocad_break_at_blocks; or a gap between two points - use autocad_break_curve.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. Needs the **Changes** padlock ON (Heron tab > Settings > Changes).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. In **Settings**, turn **Changes** ON (each asks first). They are all OFF when AutoCAD starts.
3. Ask Claude, for example: *"trim the pipe back to the wall"*
4. Read the first line of the answer, then ask for a preview to look at the result.

**What it needs from you.**
- Needs `operation`: 'trim' cuts an object back to the cutting edges, removing the part you point at; 'extend' runs an object's end on until it meets a boundary.
- Needs `handles`: The lines, arcs, circles or polylines to trim or extend (a circle can be trimmed only).
- Needs `edges`: The cutting edges (trim) or boundaries (extend): lines, arcs, circles or polylines, e.g. the wall line.
- Optional: `points`, `coords`.

**The result to expect.**
- One line first (DONE, NOTHING CHANGED, REFUSED or OUTCOME UNKNOWN), then what was made or changed.
- It is one undo step. Add `dry_run=true` to try it first: it runs, reports, and Heron goes back to its UNDO mark.
- Technical shape of the answer: `JSON: {"operation", "done": n, "objects": [{"handle", "new_handles"?, "cut_away" | "added", "ends"?}], "failed": [{"handle", "reason"}]}`

**Limits and versions.**
- The plug-in only guards it (padlocks, Keep or Discard); the work itself is done over COM.

**Live proof.** **NOT RUN**: built and tested offline, never run in AutoCAD (rows AA1, AA4, BC5, BC13).
