# Dimensions

<!-- Made by tools/make_tool_catalogue.py from the live tool list. Do not edit by hand: run `python tools/make_tool_catalogue.py` instead. tests/test_tool_catalogue.py fails when this file is stale. -->

Dimensions, dimension runs, centre marks.

[All tools](../TOOL-CATALOGUE.md) · [How Heron's tools work](../TOOL-CATALOGUE.md#how-herons-tools-work-the-same-for-every-tool) · [Buttons and padlocks](../guides/buttons-and-padlocks.md)

**On this page:** [`autocad_add_centre_marks`](#autocad_add_centre_marks) · [`autocad_add_dimension`](#autocad_add_dimension) · [`autocad_break_dimensions`](#autocad_break_dimensions) · [`autocad_dimension_run`](#autocad_dimension_run) · [`autocad_space_dimensions`](#autocad_space_dimensions)

### `autocad_add_centre_marks`

**What it does.** Put a centre mark on every circle and arc: the cross a drawing office expects.
Give the handles, or a layer and every circle and arc on it is marked. ``extend`` turns the cross into full centre lines running past the circle. AutoCAD has no Automation call for a centre mark, so these are drawn as lines — which means they go on the layer you ask for and plot the way that layer does. One undo step.

**The problem it solves.**
- "put centre lines on all the holes" — layer_filter the hole layer, extend about 2 mm of paper.
- A fabricator asks for hole centres to be marked.
- *Not for:* you want a radius or diameter dimension (autocad_add_dimension).

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. Needs the **Changes** padlock ON (Heron tab > Settings > Changes).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. In **Settings**, turn **Changes** ON (each asks first). They are all OFF when AutoCAD starts, unless you saved your own default.
3. Ask Claude, for example: *"put centre lines on all the holes"*
4. Read the first line of the answer, then ask for a preview to look at the result.

**What it needs from you.**
- Optional: `handles`, `layer_filter`, `size`, `extend`, `layer`, `color`, `min_radius`, `quiet`.

**The result to expect.**
- One line first (DONE, NOTHING CHANGED, REFUSED or OUTCOME UNKNOWN), then what was made or changed.
- It is one undo step. Add `dry_run=true` to try it first: it runs, reports, and Heron goes back to its UNDO mark.
- Technical shape of the answer: `JSON: {"marked": int, "skipped": int, "created", "handles", "circles": [{"handle", "centre", "radius"}]}`

**Limits and versions.**
- A handle that is not a circle or an arc is counted in "skipped" and named, rather than failing the call.
- Uses the plug-in for speed when it can; otherwise it does the same job over COM.

**Live proof.** **PASS** in AutoCAD 2027 (rows E15).

### `autocad_add_dimension`

**What it does.** Add a dimension annotating a distance, radius, diameter or angle.
The dimension takes the drawing's current dimension style, so it follows the sheet's standards for arrowheads, text size and units.

**The problem it solves.**
- "dimension the wall from 0,0 to 5000,0" -> dimension_type="horizontal", point1=[0,0], point2=[5000,0], text_position=[2500,-500].
- "show that circle's diameter" -> dimension_type="diametric" with two opposite points on it.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. Needs the **Changes** padlock ON (Heron tab > Settings > Changes).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. In **Settings**, turn **Changes** ON (each asks first). They are all OFF when AutoCAD starts, unless you saved your own default.
3. Ask Claude, for example: *"dimension the wall from 0,0 to 5000,0"*
4. Read the first line of the answer, then ask for a preview to look at the result.

**What it needs from you.**
- Optional: `dimension_type`, `point1`, `point2`, `point3`, `text_position`, `text_override`, `layer`, `space`, `coords`, `annotative`.

**The result to expect.**
- One line first (DONE, NOTHING CHANGED, REFUSED or OUTCOME UNKNOWN), then what was made or changed.
- It is one undo step. Add `dry_run=true` to try it first: it runs, reports, and Heron goes back to its UNDO mark.
- Technical shape of the answer: `JSON: {"created": true, "handle": str, "type": "dimension", "layer": str, "measurement": float, "dimension_type": str} With annotative: also "annotative" and "annotation_scales".`

**Limits and versions.**
- Names the specific missing argument when a dimension type needs a point that was not supplied.
- The plug-in does part of the work (`set_annotation_scales`), in the plug-in since **1.8.0**. A plug-in that does not have it refuses it, and nothing is sent.

**Live proof.** **PASS** in AutoCAD 2027 (rows AB10, AI2).

### `autocad_break_dimensions`

**What it does.** Break dimensions where other objects cross them: AutoCAD's DIMBREAK, automatic.
Each dimension gets a gap in its dimension and extension lines wherever another object crosses it, the size the dimension style says (DIMBREAK). remove=true takes the breaks off again. The breaks follow the objects: move a duct and the gap moves with it. Neither COM nor the plug-in has a call for a dimension break, so this types DIMBREAK (Multiple, then Break or Remove) with each dimension picked by its handle. The dimensions must be in the space you are working in. One undo step.

**The problem it solves.**
- "break the dimensions where the pipes cross them".
- "take the dimension breaks off" — remove=true.
- *Not for:* you want the dimension text clear of hatch — use a background mask, or autocad_add_wipeout behind it.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. Needs the **Changes** padlock ON (Heron tab > Settings > Changes).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. In **Settings**, turn **Changes** ON (each asks first). They are all OFF when AutoCAD starts, unless you saved your own default.
3. Ask Claude, for example: *"break the dimensions where the pipes cross them"*
4. Read the first line of the answer, then ask for a preview to look at the result.

**What it needs from you.**
- Needs `handles`: The dimensions to break, by handle. Each is broken wherever another object crosses its dimension or extension lines.
- Optional: `remove`.

**The result to expect.**
- One line first (DONE, NOTHING CHANGED, REFUSED or OUTCOME UNKNOWN), then what was made or changed.
- It is one undo step. Add `dry_run=true` to try it first: it runs, reports, and Heron goes back to its UNDO mark.
- Technical shape of the answer: `JSON: {"broken": [str] | "unbroken": [str], "space": str, "command": str}`

**Limits and versions.**
- Anything that is not a dimension, a dimension in another space, or one on a locked or frozen layer is refused before anything is typed.
- If AutoCAD is still asking when DIMBREAK should be done, it is cancelled and the tool says so.
- The plug-in only guards it (padlocks, Keep or Discard); the work itself is done over COM.

**Live proof.** **PASS** in AutoCAD 2027 (rows AB4).

### `autocad_dimension_run`

**What it does.** Dimension a whole run of features in one call: a chain, a baseline set, or ordinates.
This is the dimensioning a drawing actually needs. Give the feature points along a wall, a grid or a row of holes and say how you want them read; the points are sorted, every dimension line is placed at the same offset, a baseline set steps clear of itself, and an overall can go above the lot. The measurements are worked out here as well as by AutoCAD, and both are reported — so a run that does not add up shows itself.

**The problem it solves.**
- "dimension the grid lines along this wall" — the grid X values as points, mode='chain', include_overall=true.
- "dimension every hole back to the left edge" — mode='baseline'.
- "ordinate dimensions from the setting-out point" — mode='ordinate', datum the corner.
- "dimension the 1:5 detail with the DIM-1-5 style" — dim_style='DIM-1-5'; no need to change DIMSCALE part-way through.
- *Not for:* it is one dimension (autocad_add_dimension), or a radius, diameter or angle (same tool).

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. Needs the **Changes** padlock ON (Heron tab > Settings > Changes).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. In **Settings**, turn **Changes** ON (each asks first). They are all OFF when AutoCAD starts, unless you saved your own default.
3. Ask Claude, for example: *"dimension the grid lines along this wall"*
4. Read the first line of the answer, then ask for a preview to look at the result.

**What it needs from you.**
- Needs `points`: The feature points to dimension between, each [x, y] — grid lines, wall faces, hole centres, duct branches.
- Optional: `mode`, `axis`, `offset`, `spacing`, `include_overall`, `datum`, `sort`, `text_override`, `layer`, `space`, and 4 more.

**The result to expect.**
- One line first (DONE, NOTHING CHANGED, REFUSED or OUTCOME UNKNOWN), then what was made or changed.
- It is one undo step. Add `dry_run=true` to try it first: it runs, reports, and Heron goes back to its UNDO mark.
- Technical shape of the answer: `JSON: { "mode", "axis", "count", "handles": [str], "dimensions": [{"kind", "point1", "point2", "text_position", "expected", "measured", "handle", "row"}], "total": float, # the run end to end "failed": [{"index", "reason"}], "dim_style" ...`

**Limits and versions.**
- A dim_style the drawing does not have is refused before anything is drawn, naming the styles it has.
- Points that land on top of each other along the axis are skipped rather than making a zero dimension; if none are left, that is said.
- A dimension AutoCAD rejects is reported in "failed" with its index; the rest of the run still lands.
- The plug-in does part of the work (`set_annotation_scales`), in the plug-in since **1.8.0**. A plug-in that does not have it refuses it, and nothing is sent.

**Live proof.** **PASS** in AutoCAD 2027 (rows E11, AB1, AB10, Z5, S7, CO8).

### `autocad_space_dimensions`

**What it does.** Space a stack of parallel dimensions evenly off a base dimension: AutoCAD's DIMSPACE.
The base dimension stays put. Every other one keeps the side of it that it is on and its order out from it, and its dimension line is moved to 1, 2, 3 ... times the spacing from the base line. Only the dimension lines move: the extension line origins stay on the geometry. spacing=0 lines them all up on the base line. The plug-in reads where each dimension line is and moves it; the spacing is worked out here. One undo step.

**The problem it solves.**
- "space these baseline dimensions 400 apart" — the handles, the innermost first, spacing=400.
- "the overall and the chain are on top of each other" — the chain as base, the overall with it, spacing about 8 mm of paper.
- "line these dimensions up" — spacing=0.
- *Not for:* you are dimensioning a run from scratch — autocad_dimension_run spaces a baseline set as it draws it.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. Needs the **Changes** padlock ON (Heron tab > Settings > Changes).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. In **Settings**, turn **Changes** ON (each asks first). They are all OFF when AutoCAD starts, unless you saved your own default.
3. Ask Claude, for example: *"space these baseline dimensions 400 apart"*
4. Read the first line of the answer, then ask for a preview to look at the result.

**What it needs from you.**
- Needs `handles`: The stacked, parallel dimensions to space, by handle — the base first unless you name it in 'base'.
- Needs `spacing`: Distance between one dimension line and the next, in drawing units: about 7 to 10 mm of paper, so 350 to 500 at 1:50.
- Optional: `base`.

**The result to expect.**
- One line first (DONE, NOTHING CHANGED, REFUSED or OUTCOME UNKNOWN), then what was made or changed.
- It is one undo step. Add `dry_run=true` to try it first: it runs, reports, and Heron goes back to its UNDO mark.
- Technical shape of the answer: `JSON: {"base": str, "spacing": float, "moved": int, "moves": [{"handle", "from", "to", "offset_was", "offset_now"}], "already": [str], "skipped": [{"handle", "why"}], "before_after": [{handle, property, from, to}]}`

**Limits and versions.**
- A dimension that is not parallel to the base is left where it is and listed in "skipped"; one that is not linear or aligned is skipped too.
- Fewer than two dimensions, a base that is not in the list, or a negative spacing is refused before anything moves.
- The plug-in does part of the work (`dimension_lines`, `move_dimension_lines`), in the plug-in since **1.8.0**. A plug-in that does not have it refuses it, and nothing is sent.

**Live proof.** **PASS** in AutoCAD 2027 (rows AB2, CO8).
