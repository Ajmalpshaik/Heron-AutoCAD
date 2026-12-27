# 3D, lights and rendering set-up

<!-- Made by tools/make_tool_catalogue.py from the live tool list. Do not edit by hand: run `python tools/make_tool_catalogue.py` instead. tests/test_tool_catalogue.py fails when this file is stale. -->

Solids, surfaces, meshes, 3D edits, sections, lights, materials, the sun, cameras. Never the render itself.

[All tools](../TOOL-CATALOGUE.md) · [How Heron's tools work](../TOOL-CATALOGUE.md#how-herons-tools-work-the-same-for-every-tool) · [Buttons and padlocks](../guides/buttons-and-padlocks.md)

**On this page:** [`autocad_add_camera_view`](#autocad_add_camera_view) · [`autocad_add_light`](#autocad_add_light) · [`autocad_add_mesh`](#autocad_add_mesh) · [`autocad_add_polysolid`](#autocad_add_polysolid) · [`autocad_add_pyramid`](#autocad_add_pyramid) · [`autocad_add_solid`](#autocad_add_solid) · [`autocad_add_surface`](#autocad_add_surface) · [`autocad_apply_material`](#autocad_apply_material) · [`autocad_chamfer_solid_edges`](#autocad_chamfer_solid_edges) · [`autocad_change_light`](#autocad_change_light) · [`autocad_check_interference`](#autocad_check_interference) · [`autocad_create_material`](#autocad_create_material) · [`autocad_draw_3d_path`](#autocad_draw_3d_path) · [`autocad_edit_solid_faces`](#autocad_edit_solid_faces) · [`autocad_extrude_profile`](#autocad_extrude_profile) · [`autocad_fillet_solid_edges`](#autocad_fillet_solid_edges) · [`autocad_flatten_views`](#autocad_flatten_views) · [`autocad_geo_location`](#autocad_geo_location) · [`autocad_get_geo_location`](#autocad_get_geo_location) · [`autocad_imprint_solid`](#autocad_imprint_solid) · [`autocad_list_lights`](#autocad_list_lights) · [`autocad_list_materials`](#autocad_list_materials) · [`autocad_list_solid_faces_and_edges`](#autocad_list_solid_faces_and_edges) · [`autocad_loft`](#autocad_loft) · [`autocad_press_pull_faces`](#autocad_press_pull_faces) · [`autocad_section_plane`](#autocad_section_plane) · [`autocad_separate_solid`](#autocad_separate_solid) · [`autocad_set_3d_view`](#autocad_set_3d_view) · [`autocad_set_render_exposure`](#autocad_set_render_exposure) · [`autocad_set_render_quality`](#autocad_set_render_quality) · [`autocad_set_sun`](#autocad_set_sun) · [`autocad_shell_solid`](#autocad_shell_solid) · [`autocad_slice_solid`](#autocad_slice_solid) · [`autocad_solid_boolean`](#autocad_solid_boolean) · [`autocad_solid_properties`](#autocad_solid_properties) · [`autocad_switch_lights`](#autocad_switch_lights) · [`autocad_thicken_surface`](#autocad_thicken_surface) · [`autocad_transform_3d`](#autocad_transform_3d)

### `autocad_add_camera_view`

**What it does.** Make a named perspective camera view at an eye point, looking at a target, through a lens.
The view for a render, as AutoCAD's CAMERA command makes one: perspective on, the lens set (24 mm inside a room), saved under a name so it can be rendered and gone back to (VIEW, or the render window's view list). By default it is also put on screen. Made by Heron's plug-in as one saved view with perspective and the lens set, never by DVIEW (which waits for picks and hangs). The view is sized to the lens's field at the target, so the two agree. No camera glyph is drawn.

**The problem it solves.**
- "a camera in the living room corner looking at the kitchen, wide angle" — eye at 1600 high, lens=24.
- "save three camera views of the villa for the client renders" — one call each, then the modeller renders each.
- "move LIVING-CAM-1 a bit to the left" — the new eye with replace=true.
- *Not for:* you want to save this 3D angle just as it is on screen — autocad_save_view(from_screen=true) keeps exactly that.
- *Not for:* you only want an isometric look — autocad_set_3d_view(direction='sw_iso').
- *Not for:* it is a CCTV camera symbol or camera block to place at a point — autocad_insert_block; this is a view, not a block.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. Needs the **Changes** padlock ON (Heron tab > Settings > Changes).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. In **Settings**, turn **Changes** ON (each asks first). They are all OFF when AutoCAD starts.
3. Ask Claude, for example: *"a camera in the living room corner looking at the kitchen, wide angle"*
4. Read the first line of the answer, then ask for a preview to look at the result.

**What it needs from you.**
- Needs `name`: What to call the camera view, e.g. 'LIVING-CAM-1'. Spaces are fine.
- Needs `eye`: Where the camera stands, [x, y, z]. Give z: eye height inside a room is about 1600.
- Needs `target`: The point it looks at, [x, y, z], e.g. the far wall at 1200 high.
- Optional: `lens`, `look_through`, `replace`, `coords`.

**The result to expect.**
- One line first (DONE, NOTHING CHANGED, REFUSED or OUTCOME UNKNOWN), then what was made or changed.
- It is one undo step. Add `dry_run=true` to try it first: it runs, reports, and Heron goes back to its UNDO mark.
- Technical shape of the answer: `JSON: {"created" | "replaced": true, "name", "handle", "eye", "target", "lens_mm", "perspective": true, "field_of_view_degrees", "distance", "view_width", "view_height", "on_screen": bool (Heron asked AutoCAD to show it), "in_drawing" ...`

**Limits and versions.**
- The same eye and target, or a lens outside 10-600 mm, is refused.
- A name already saved is refused unless replace=true; a layout's (paper space) view of that name is refused even then.
- It works on the Model tab only: a layout is refused.
- The plug-in does part of the work (`add_camera_view`, `current_view`), in the plug-in since **1.8.0**. A plug-in that does not have it refuses it, and nothing is sent.

**Live proof.** **FAIL**: a live row failed and has not passed since (rows AE2, AE4). Do not rely on it.

### `autocad_add_light`

**What it does.** Add a real photometric light (point, spot, web or distant) for a render.
The lamp is set as a lighting designer would: brightness in lumens or candela, colour in Kelvin, the cone of a spot in degrees, or a maker's IES file. Put it inside a block with the fitting's geometry (autocad_make_block) and every insert of the fitting lights up. Lights only show in a render or a realistic visual style with default lighting off, and only as asked when LIGHTINGUNITS is 2: the tool reads LIGHTINGUNITS and warns when it is not.

**The problem it solves.**
- "put a 10 W warm white LED downlight over the dining table" — kind='spot', intensity=800, intensity_unit='lm', kelvin=3000, aimed straight down.
- "add the up and down wall light on the gate pillar" — two spots, direction [0, 0, 1] and [0, 0, -1].
- "use the Philips IES file for the bedroom downlights" — kind='web', web_file='C:/IES/philips-dl.ies'.
- "add a light in the cove for a night render" — a point light every metre or so, or a glowing strip material (autocad_create_material with luminance).
- *Not for:* the strip itself must glow in the picture — make a self-illuminated material with autocad_create_material and apply it.
- *Not for:* the light is there and must be brighter, warmer or aimed elsewhere — autocad_change_light.
- *Not for:* the light is already drawn and only needs copying — autocad_copy_entities, or make the fitting a block and autocad_insert_block.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. Needs the **Changes** padlock ON (Heron tab > Settings > Changes).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. In **Settings**, turn **Changes** ON (each asks first). They are all OFF when AutoCAD starts.
3. Ask Claude, for example: *"put a 10 W warm white LED downlight over the dining table"*
4. Read the first line of the answer, then ask for a preview to look at the result.

**What it needs from you.**
- Needs `position`: Where the lamp is, [x, y, z]. Give z: a downlight sits at ceiling height, e.g. [2400, 1800, 2950].
- Needs `intensity`: How bright: a number in intensity_unit. A 10 W LED downlight is about 800 lm; a 1 m cove strip about 400 lm.
- Optional: `kind`, `intensity_unit`, `target`, `direction`, `kelvin`, `rgb`, `hotspot`, `falloff`, `web_file`, `on`, and 4 more.

**The result to expect.**
- One line first (DONE, NOTHING CHANGED, REFUSED or OUTCOME UNKNOWN), then what was made or changed.
- It is one undo step. Add `dry_run=true` to try it first: it runs, reports, and Heron goes back to its UNDO mark.
- Technical shape of the answer: `JSON: {"created": true, "handle": str, "name": str, "kind": str, "intensity": float, "intensity_unit": str, "lighting_units": int, "verified": bool, "warning"?: str}`

**Limits and versions.**
- A web light without a .ies file that exists is refused.
- A falloff smaller than the hotspot is refused.
- lux for a point, spot or web light, or cd / lm for a distant one, is refused: say which unit the number is in.
- The plug-in does part of the work (`add_light`), in the plug-in since **1.8.0**. A plug-in that does not have it refuses it, and nothing is sent.

**Live proof.** **NOT RUN**: built and tested offline, never run in AutoCAD (rows K1, K2, K3, K5, K6).

### `autocad_add_mesh`

**What it does.** Make a mesh: a MESH primitive (box, cylinder, sphere...) or a mesh made from a solid (MESHSMOOTH).
A mesh is faces and vertices that can be smoothed, which a render, an export to another program, or free-form editing wants. A primitive is placed by the centre of its base, like autocad_add_solid. A mesh made from a solid, a surface or a region leaves the original where it is. One undo step.

**The problem it solves.**
- "a mesh box 1000 x 600 x 400 at the origin, smoothness 2" — shape='box'.
- "make a mesh of this solid for the render" — from_handle=the solid.
- "a 12-sided mesh cylinder" — shape='cylinder', divisions=12.
- *Not for:* you want a solid to model with (booleans, volume, fillets) - autocad_add_solid.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. Needs the **Changes** padlock ON (Heron tab > Settings > Changes).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. In **Settings**, turn **Changes** ON (each asks first). They are all OFF when AutoCAD starts.
3. Ask Claude, for example: *"a mesh box 1000 x 600 x 400 at the origin, smoothness 2"*
4. Read the first line of the answer, then ask for a preview to look at the result.

**What it needs from you.**
- Optional: `shape`, `base`, `length`, `width`, `height`, `radius`, `top_radius`, `tube_radius`, `sides`, `divisions`, and 5 more.

**The result to expect.**
- One line first (DONE, NOTHING CHANGED, REFUSED or OUTCOME UNKNOWN), then what was made or changed.
- It is one undo step. Add `dry_run=true` to try it first: it runs, reports, and Heron goes back to its UNDO mark.
- Technical shape of the answer: `JSON: {"created": true, "handle": str, "type": str, "mesh": str, "smoothness": int, "faces": int, "vertices": int, "watertight": bool, "volume": float, "verified": bool}`

**Limits and versions.**
- A shape missing a size names exactly what it needs.
- A primitive and from_handle together are refused.
- from_handle that is not a solid, surface or region is named.
- The plug-in does part of the work (`add_mesh`), in the plug-in since **1.8.0**. A plug-in that does not have it refuses it, and nothing is sent.

**Live proof.** **NOT RUN**: built and tested offline, never run in AutoCAD (rows AH11).

### `autocad_add_polysolid`

**What it does.** Make a wall-like solid of a width and height along a path (POLYSOLID).
Follows a line, arc, circle, polyline or spline drawn flat in plan, or a list of points; the wall goes straight up from the path's level. The path is kept. AutoCAD's .NET API has no polysolid call, so Heron builds the same shape: the path offset to each face of the wall, closed into one outline and raised by the height. One undo step.

**The problem it solves.**
- "a 200 thick, 1200 high bund wall round the tank area" — path=the outline, side='inside', width=200, height=1200.
- "a 150 x 100 kerb along this polyline" — width=150, height=100.
- "a parapet 250 wide 1100 high along the roof edge" — the edge as points.
- *Not for:* the section is not a plain rectangle, or the route climbs — autocad_extrude_profile sweeps any section along any route.
- *Not for:* it is one straight block — autocad_add_solid box.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. Needs the **Changes** padlock ON (Heron tab > Settings > Changes).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. In **Settings**, turn **Changes** ON (each asks first). They are all OFF when AutoCAD starts.
3. Ask Claude, for example: *"a 200 thick, 1200 high bund wall round the tank area"*
4. Read the first line of the answer, then ask for a preview to look at the result.

**What it needs from you.**
- Needs `width`: The wall's thickness.
- Needs `height`: The wall's height, straight up from the path.
- Optional: `path`, `points`, `closed`, `side`, `layer`, `color`, `coords`.

**The result to expect.**
- One line first (DONE, NOTHING CHANGED, REFUSED or OUTCOME UNKNOWN), then what was made or changed.
- It is one undo step. Add `dry_run=true` to try it first: it runs, reports, and Heron goes back to its UNDO mark.
- Technical shape of the answer: `JSON: {"created": true, "handle": str, "type": "3dsolid", "path": str, "width": float, "height": float, "side": str, "closed": bool, "elevation": float, "path_length": float, "volume": float, "verified": bool}`

**Limits and versions.**
- Both path and points, or neither, are refused.
- A path not flat in plan is refused: the wall goes straight up.
- A path that turns tighter than the wall is wide, or crosses itself, is refused with nothing changed.
- The plug-in does part of the work (`add_polysolid`), in the plug-in since **1.8.0**. A plug-in that does not have it refuses it, and nothing is sent.

**Live proof.** **NOT RUN**: built and tested offline, never run in AutoCAD (rows AR4, AR6).

### `autocad_add_pyramid`

**What it does.** Make a solid pyramid or frustum (PYRAMID), standing on the centre of its base.
3 to 32 sides; a point at the top, or a flat top with top_radius. A top wider than the base makes a hopper. One side faces the front unless rotation turns it. The result gives both radii (to a side and to a corner), the volume AutoCAD measured and the volume the sizes should give. One undo step.

**The problem it solves.**
- "a 600 x 600 pyramid 900 high on the roof" — radius=300, height=900.
- "a hopper 1200 square at the top with a 300 square outlet, 900 deep" — radius=150, top_radius=600, height=900.
- "a hexagonal cap, 400 across the corners, 250 high" — sides=6, radius=200, radius_to='corner'.
- *Not for:* the shape is a box, cylinder, cone or wedge — autocad_add_solid.
- *Not for:* the shape changes from one outline to another (square to round) — autocad_loft.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. Needs the **Changes** padlock ON (Heron tab > Settings > Changes).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. In **Settings**, turn **Changes** ON (each asks first). They are all OFF when AutoCAD starts.
3. Ask Claude, for example: *"a 600 x 600 pyramid 900 high on the roof"*
4. Read the first line of the answer, then ask for a preview to look at the result.

**What it needs from you.**
- Needs `base`: The centre of the pyramid's base (where it stands), as [x, y] or [x, y, z].
- Needs `radius`: The base's size from its centre: to the middle of a side by default (300 makes a 600 x 600 square base).
- Needs `height`: Height, straight up.
- Optional: `sides`, `top_radius`, `radius_to`, `rotation`, `layer`, `color`, `coords`.

**The result to expect.**
- One line first (DONE, NOTHING CHANGED, REFUSED or OUTCOME UNKNOWN), then what was made or changed.
- It is one undo step. Add `dry_run=true` to try it first: it runs, reports, and Heron goes back to its UNDO mark.
- Technical shape of the answer: `JSON: {"created": true, "handle": str, "type": "3dsolid", "sides": int, "base": [x, y, z], "height": float, "radius": float, "corner_radius": float, "top_radius": float, "top_corner_radius": float, "rotation": float, "turned": bool ...`

**Limits and versions.**
- Sides outside 3 to 32, or sizes not above zero, are refused before AutoCAD is asked.
- Needs the Heron plug-in with this operation; an older one says to update.
- The plug-in does part of the work (`add_pyramid`), in the plug-in since **1.8.0**. A plug-in that does not have it refuses it, and nothing is sent.

**Live proof.** **NOT RUN**: built and tested offline, never run in AutoCAD (rows AR1, AR2, AR3).

### `autocad_add_solid`

**What it does.** Make a 3D solid primitive, placed by the centre of its base.
AutoCAD's own calls place a solid by the centre of its bounding box, which is halfway up it. That is never where you mean, so these take the **base centre** and work the rest out — a 300 high cylinder at z=0 sits on z=0. Both points come back in the result. One undo step.

**The problem it solves.**
- "a 2400 x 1200 x 200 concrete pad at the origin" — shape='box'.
- "a 300 diameter column 3000 high" — shape='cylinder', diameter=300, height=3000.
- "a 400 x 200 oval duct, 2 m long, standing up" — shape='elliptical_cylinder', length=400, width=200, height=2000. Length and width are the overall sizes, not the half axes.
- *Not for:* the part is really a 2D section to be extruded — draw the profile and use autocad_extrude_profile, which gets the real shape rather than a box that is nearly it.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. Needs the **Changes** padlock ON (Heron tab > Settings > Changes).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. In **Settings**, turn **Changes** ON (each asks first). They are all OFF when AutoCAD starts.
3. Ask Claude, for example: *"a 2400 x 1200 x 200 concrete pad at the origin"*
4. Read the first line of the answer, then ask for a preview to look at the result.

**What it needs from you.**
- Needs `shape`: 'box' and 'wedge' need length, width and height. 'cylinder' and 'cone' need radius (or diameter) and height. 'sphere' needs radius.
- Needs `base`: The centre of the solid's **base**, as [x, y] or [x, y, z] — where a drafter would put it.
- Optional: `length`, `width`, `height`, `radius`, `diameter`, `tube_radius`, `layer`, `color`, `coords`.

**The result to expect.**
- One line first (DONE, NOTHING CHANGED, REFUSED or OUTCOME UNKNOWN), then what was made or changed.
- It is one undo step. Add `dry_run=true` to try it first: it runs, reports, and Heron goes back to its UNDO mark.
- Technical shape of the answer: `JSON: {"created": true, "handle": str, "type": str, "shape": str, "base": [x, y, z], "centre": [x, y, z], "volume": float, "bounding_box": {"min", "max"}}`

**Limits and versions.**
- Each shape names exactly the sizes it needs and which were missing.
- radius and diameter together are refused rather than one quietly winning.
- The plug-in only guards it (padlocks, Keep or Discard); the work itself is done over COM.

**Live proof.** **PARTLY**: rows E22, E23, F1, J3, AH22 passed in AutoCAD 2027; the rest are NOT RUN (rows E22, E23, F1, J3, AH19, AH22, AL2, S7).

### `autocad_add_surface`

**What it does.** Make a flat surface (PLANESURF) or a surface through a net of curves (SURFNETWORK).
Planar: a flat surface filling each closed outline or region, or a rectangle from two corners - a ceiling plane, a slab face, a panel to thicken. Network: one surface through two sets of curves crossing each other, like a fishing net - a curved roof, a car-body-like duct fairing. The curves are kept. Give a surface a thickness with autocad_thicken_surface. One undo step.

**The problem it solves.**
- "a flat surface over this closed ceiling outline" — kind='planar', outlines=[the polyline].
- "a 3000 x 2000 planar surface at 2700" — kind='planar', corners=[[0,0,2700],[3000,2000,2700]].
- "a roof surface through these three ridge curves and the two eaves curves across them" — kind='network'.
- *Not for:* the outlines are in order along a run (a transition, a canopy edge to edge) - autocad_loft(surface=true).
- *Not for:* you want a solid - autocad_extrude_profile, or autocad_thicken_surface on the surface.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. Needs the **Changes** padlock ON (Heron tab > Settings > Changes).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. In **Settings**, turn **Changes** ON (each asks first). They are all OFF when AutoCAD starts.
3. Ask Claude, for example: *"a flat surface over this closed ceiling outline"*
4. Read the first line of the answer, then ask for a preview to look at the result.

**What it needs from you.**
- Needs `kind`: 'planar' (PLANESURF): flat, from closed outlines or two corners. 'network' (SURFNETWORK): through a net of curves.
- Optional: `outlines`, `corners`, `u_curves`, `v_curves`, `layer`, `color`, `coords`.

**The result to expect.**
- One line first (DONE, NOTHING CHANGED, REFUSED or OUTCOME UNKNOWN), then what was made or changed.
- It is one undo step. Add `dry_run=true` to try it first: it runs, reports, and Heron goes back to its UNDO mark.
- Technical shape of the answer: `JSON: {"created": true, "handle": str, "type": str, "handles": [str] (planar), "surfaces": int (planar), "area": float, "verified": bool}`

**Limits and versions.**
- An open outline is refused: a planar surface fills a closed one.
- Fewer than two curves either way is refused for a network.
- Curves AutoCAD cannot make a surface of are refused with nothing changed.
- The plug-in does part of the work (`network_surface`, `planar_surface`), in the plug-in since **1.8.0**. A plug-in that does not have it refuses it, and nothing is sent.

**Live proof.** **NOT RUN**: built and tested offline, never run in AutoCAD (rows AH10).

### `autocad_apply_material`

**What it does.** Apply a material to objects, for rendering and shaded views.
Materials change how a model *looks* — in a shaded or realistic visual style, and in a render. They do not change its geometry and they do not give it a weight. The material must already be in the drawing (autocad_create_material makes one). If it is not, this says so and lists what is, rather than silently doing nothing.

**The problem it solves.**
- "make those beams look like steel" — material='Steel', layer_filter='S-BEAM'.
- "put the concrete material on the slab" before a render or a shaded view.
- *Not for:* the material is not in the drawing yet — make it with autocad_create_material first; autocad_list_materials shows what is available.
- *Not for:* the parts inside blocks should follow their layer - give the layer the material with autocad_create_layer(material=...).

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. Needs the **Changes** padlock ON (Heron tab > Settings > Changes).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. In **Settings**, turn **Changes** ON (each asks first). They are all OFF when AutoCAD starts.
3. Ask Claude, for example: *"make those beams look like steel"*
4. Read the first line of the answer, then ask for a preview to look at the result.

**What it needs from you.**
- Needs `material`: The material's name, exactly as it is in the drawing — autocad_list_materials gives the spellings.
- Optional: `handles`, `layer_filter`, `solids_only`.

**The result to expect.**
- One line first (DONE, NOTHING CHANGED, REFUSED or OUTCOME UNKNOWN), then what was made or changed.
- It is one undo step. Add `dry_run=true` to try it first: it runs, reports, and Heron goes back to its UNDO mark.
- Technical shape of the answer: `JSON: {"material", "applied": int, "skipped": int, "skipped_types": {type: int}, # what was left out, by type "handles": [str], "failed": [{"handle", "reason"}]}`

**Limits and versions.**
- The plug-in only guards it (padlocks, Keep or Discard); the work itself is done over COM.

**Live proof.** **PARTLY**: rows F19, F21, CA3 passed in AutoCAD 2027; the rest are NOT RUN (rows F19, F20, F21, K8, CA3).

### `autocad_chamfer_solid_edges`

**What it does.** Bevel edges of a 3D solid (CHAMFEREDGE), measured from one face.
AutoCAD chamfers the edges of one face: name the face, and by default every edge round it is bevelled. One undo step.

**The problem it solves.**
- "chamfer the top edges of the base plate 3 mm" — face='top', distance=3.
- "bevel the front edge only" — face='front' and the edge's number.
- *Not for:* the corner is on a flat 2D outline - draw the bevel into the polyline instead.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. Needs the **Changes** padlock ON (Heron tab > Settings > Changes).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. In **Settings**, turn **Changes** ON (each asks first). They are all OFF when AutoCAD starts.
3. Ask Claude, for example: *"chamfer the top edges of the base plate 3 mm"*
4. Read the first line of the answer, then ask for a preview to look at the result.

**What it needs from you.**
- Needs `handle`: The 3D solid, by handle.
- Needs `face`: The one face the chamfer is measured from: a word ('top') or its number.
- Needs `distance`: Chamfer distance across that face.
- Optional: `other_distance`, `edges`.

**The result to expect.**
- One line first (DONE, NOTHING CHANGED, REFUSED or OUTCOME UNKNOWN), then what was made or changed.
- It is one undo step. Add `dry_run=true` to try it first: it runs, reports, and Heron goes back to its UNDO mark.
- Technical shape of the answer: `JSON: {"handle": str, "face": int, "edges": [int], "distance": float, "other_distance": float, "volume_before": float, "volume_after": float}`

**Limits and versions.**
- A face word that picks more than one face is refused: give its number.
- An edge that is not on that face is refused, with the face's edges.
- The plug-in does part of the work (`chamfer_edges`), in the plug-in since **1.8.0**. A plug-in that does not have it refuses it, and nothing is sent.

**Live proof.** **NOT RUN**: built and tested offline, never run in AutoCAD (rows H5).

### `autocad_change_light`

**What it does.** Change a light that is already there: brightness, colour, aim, place or shadows.
Only what you pass changes. The lights are named as in autocad_switch_lights, and if one is not found nothing changes. The answer gives every value before and after, read again from AutoCAD once the change is in. To make a light "twice as strong", read its intensity with autocad_list_lights first. A light inside a block changes in every insert of that block; its place and aim are the block's own, so those are refused here.

**The problem it solves.**
- "make the south-west light stronger" — intensity=45000.
- "the downlights are too yellow, make them 4000 K" — kelvin=4000.
- "aim the spot at the painting" — target.
- "no shadows from the fill light" — shadows=false.
- *Not for:* it only needs switching on or off — autocad_switch_lights.
- *Not for:* there is no such light yet — autocad_add_light.
- *Not for:* the whole picture is too dark — autocad_set_render_exposure.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. Needs the **Changes** padlock ON (Heron tab > Settings > Changes).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. In **Settings**, turn **Changes** ON (each asks first). They are all OFF when AutoCAD starts.
3. Ask Claude, for example: *"make the south-west light stronger"*
4. Read the first line of the answer, then ask for a preview to look at the result.

**What it needs from you.**
- Needs `lights`: The lights to change, by name or handle from autocad_list_lights. A name that is in several blocks changes all of them.
- Optional: `intensity`, `intensity_unit`, `kelvin`, `rgb`, `target`, `direction`, `position`, `shadows`, `coords`.

**The result to expect.**
- One line first (DONE, NOTHING CHANGED, REFUSED or OUTCOME UNKNOWN), then what was made or changed.
- It is one undo step. Add `dry_run=true` to try it first: it runs, reports, and Heron goes back to its UNDO mark.
- Technical shape of the answer: `JSON: {"changed": int, "lights": [as in autocad_list_lights], "before_after": [{"handle", "property", "from", "to"}], "warning"?: str, "note": str}`

**Limits and versions.**
- lux for a point, spot or web light, or cd / lm for a distant one, is refused; so is an aim for a point light, and a place for a distant one on its own. All of the lights change, or none.
- If a value reads back different from what was set, the answer is "Outcome unknown" and says both.
- A light on a locked layer refuses the change: unlock the layer.
- The plug-in does part of the work (`change_light`, `list_lights`), **in no release yet**: it comes with the next one. A plug-in that does not have it refuses it, and nothing is sent.

**Live proof.** **FAIL**: a live row failed and has not passed since (rows BW3, BW9). Do not rely on it.

### `autocad_check_interference`

**What it does.** Find where solids run through each other — a clash check.
The question every coordination meeting asks: does the duct hit the beam? This pairs up the two sets and reports every overlap, with the volume of the overlap so the worst ones can be dealt with first. With ``create_solids`` it also draws each overlap, which is the quickest way to see what is actually fouling. Solids only — AutoCAD's own check does not handle surfaces or meshes, and anything else in the lists is reported rather than quietly skipped.

**The problem it solves.**
- "does this ductwork hit the steel" — handles=the ducts, against=the beams.
- "show me the clashes" — create_solids=true, layer='Z-CLASH', then autocad_set_3d_view and autocad_preview.
- Before issuing a model: an empty 'found' with "clear": true is the answer you want.
- *Not for:* the parts are 2D lines, not solids — this reads nothing from them. Clash checking needs a model.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. Needs the **Changes** padlock ON (Heron tab > Settings > Changes).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. In **Settings**, turn **Changes** ON (each asks first). They are all OFF when AutoCAD starts.
3. Ask Claude, for example: *"does this ductwork hit the steel"*
4. Read the first line of the answer, then ask for a preview to look at the result.

**What it needs from you.**
- Needs `handles`: The first set of solids — say, the ductwork.
- Optional: `against`, `create_solids`, `layer`, `color`, `limit`.

**The result to expect.**
- One line first (DONE, NOTHING CHANGED, REFUSED or OUTCOME UNKNOWN), then what was made or changed.
- It is one undo step. Add `dry_run=true` to try it first: it runs, reports, and Heron goes back to its UNDO mark.
- Technical shape of the answer: `JSON: {"checked_pairs": int, "clashes": int, "clear": bool, "worst": {...} | null, "found": [{"a", "b", "volume", "handle", "bounding_box"}], "skipped": [{"handle", "reason"}], "stopped_early": bool}`

**Limits and versions.**
- The plug-in only guards it (padlocks, Keep or Discard); the work itself is done over COM.

**Live proof.** **PARTLY**: rows F9, F11, F12, F13 passed in AutoCAD 2027; the rest are NOT RUN (rows F9, F11, F12, F13, W8).

### `autocad_create_material`

**What it does.** Make a material in this drawing from its look: colour, texture, gloss, glass, glow.
For renders and realistic views: laterite walls, teak doors, granite floors, glass, and glowing LED strips. Once made, autocad_apply_material puts it on objects straight away. Only the settings given are written; everything else keeps AutoCAD's default. Give a texture its real size with texture_size (the width of one image tile in drawing units;

**The problem it solves.**
- "make a laterite stone material for the boundary wall" — diffuse_rgb=[178, 84, 52], glossiness=0.1, and a texture if there is a photo of the stone.
- "make the window glass" — transparency=0.9, refraction_index=1.5, reflectivity=0.1.
- "the cove LED strip must glow warm white in the night render" — luminance=2000, glow_kelvin=3000.
- "make a teak wood material from this image" — texture='D:/Textures/teak.jpg', texture_size=1000.
- *Not for:* the material is already in the drawing — apply it with autocad_apply_material (autocad_list_materials lists them).
- *Not for:* the room must actually be lit — a glowing material lights little around it; add lights with autocad_add_light.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. Needs the **Changes** padlock ON (Heron tab > Settings > Changes).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. In **Settings**, turn **Changes** ON (each asks first). They are all OFF when AutoCAD starts.
3. Ask Claude, for example: *"make a laterite stone material for the boundary wall"*
4. Read the first line of the answer, then ask for a preview to look at the result.

**What it needs from you.**
- Needs `name`: The material's name, e.g. 'Laterite Stone', 'Teak Veneer', 'LED Strip 3000K'.
- Optional: `diffuse_rgb`, `texture`, `texture_size`, `texture_height`, `glossiness`, `reflectivity`, `transparency`, `refraction_index`, `luminance`, `glow_kelvin`, and 5 more.

**The result to expect.**
- One line first (DONE, NOTHING CHANGED, REFUSED or OUTCOME UNKNOWN), then what was made or changed.
- It is one undo step. Add `dry_run=true` to try it first: it runs, reports, and Heron goes back to its UNDO mark.
- Technical shape of the answer: `JSON: {"created" | "replaced": true, "name": str, "handle": str, "set": [str], "in_drawing": bool, "next": str, "texture_size"?: [width, height], "warning"?: str}`

**Limits and versions.**
- A name already in the drawing is refused unless replace=true.
- An image path that is not there, or not an image, is refused.
- texture_size without a texture or bump image, or texture_height without texture_size, is refused.
- The plug-in does part of the work (`create_material`), in the plug-in since **1.8.0**. A plug-in that does not have it refuses it, and nothing is sent.

**Live proof.** **PARTLY**: rows CC8 passed in AutoCAD 2027; the rest are NOT RUN (rows K8, K9, K10, K11, K12, K16, K15, CC8).

### `autocad_draw_3d_path`

**What it does.** Draw a 3D polyline: a pipe or cable route through a building, or a helix.
One object, so it moves and selects as one thing, and it can be used as a path later. A helix is generated from its radius, turns and rise — a spiral stair's handrail, a coil, a spiral duct, a thread line. One undo step.

**The problem it solves.**
- "route this drain from the gully up to the stack" — the points it passes through.
- "a handrail up the spiral stair" — helix_radius, helix_turns, helix_height.
- *Not for:* the route is flat (autocad_draw_polyline, which can carry arcs for the bends).

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. Needs the **Changes** padlock ON (Heron tab > Settings > Changes).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. In **Settings**, turn **Changes** ON (each asks first). They are all OFF when AutoCAD starts.
3. Ask Claude, for example: *"route this drain from the gully up to the stack"*
4. Read the first line of the answer, then ask for a preview to look at the result.

**What it needs from you.**
- Optional: `points`, `helix_radius`, `helix_turns`, `helix_height`, `helix_top_radius`, `helix_centre`, `per_turn`, `closed`, `layer`, `color`, and 1 more.

**The result to expect.**
- One line first (DONE, NOTHING CHANGED, REFUSED or OUTCOME UNKNOWN), then what was made or changed.
- It is one undo step. Add `dry_run=true` to try it first: it runs, reports, and Heron goes back to its UNDO mark.
- Technical shape of the answer: `JSON: {"created": true, "handle": str, "type": "polyline3d", "vertex_count": int, "length": float, "shape": "path" | "helix"}`

**Limits and versions.**
- Needs either points or the three helix settings, and says which are missing.
- A path of fewer than two points is refused.
- The plug-in only guards it (padlocks, Keep or Discard); the work itself is done over COM.

**Live proof.** **PARTLY**: rows E32 passed in AutoCAD 2027; the rest are NOT RUN (rows E32, E33).

### `autocad_edit_solid_faces`

**What it does.** Offset, taper, move or delete faces of a 3D solid (SOLIDEDIT Face).
Faces are picked by a word ('top', 'front'...) or by the numbers autocad_list_solid_faces_and_edges gives. Reports the volume before and after, so the change can be checked. One undo step.

**The problem it solves.**
- "make the 100 hole in the plate 10 bigger all round" — action='offset', the hole's face number, distance=-10 (cutting into the solid makes the hole bigger).
- "taper the sides of the plinth 5 degrees" — action='taper', faces=[side face numbers], angle=5.
- "move the end face of the beam 200 along X" — action='move', faces='right', by=[200, 0, 0].
- "take the fillet off that edge" — action='delete', the fillet's face number.
- *Not for:* pulling a flat face straight out or in — autocad_press_pull_faces.
- *Not for:* hollowing the solid — autocad_shell_solid.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. Needs the **Changes** padlock ON (Heron tab > Settings > Changes).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. In **Settings**, turn **Changes** ON (each asks first). They are all OFF when AutoCAD starts.
3. Ask Claude, for example: *"make the 100 hole in the plate 10 bigger all round"*
4. Read the first line of the answer, then ask for a preview to look at the result.

**What it needs from you.**
- Needs `handle`: The 3D solid, by handle.
- Needs `action`: 'offset': move faces square to themselves by distance (a hole bigger or smaller, a side thicker). 'taper': lean faces by angle.
- Needs `faces`: Which faces: 'top', 'bottom', 'front' (the side the Front view looks at, towards -Y), 'back', 'left', 'right', or face numbers from ...
- Optional: `distance`, `angle`, `direction`, `base_point`, `by`, `coords`.

**The result to expect.**
- One line first (DONE, NOTHING CHANGED, REFUSED or OUTCOME UNKNOWN), then what was made or changed.
- It is one undo step. Add `dry_run=true` to try it first: it runs, reports, and Heron goes back to its UNDO mark.
- Technical shape of the answer: `JSON: {"handle": str, "action": str, "faces": [int], "volume_before": float, "volume_after": float, ...}`

**Limits and versions.**
- An option the action does not take, or a missing one, is refused before AutoCAD is asked.
- Deleting every face is refused; so is a face AutoCAD cannot close over (a box's side).
- A face word that picks nothing, or a number not there, is refused with the range.
- The plug-in does part of the work (`delete_faces`, `move_faces`, `offset_faces`, `taper_faces`), in the plug-in since **1.8.0**. A plug-in that does not have it refuses it, and nothing is sent.

**Live proof.** **NOT RUN**: built and tested offline, never run in AutoCAD (rows AR8, AR9).

### `autocad_extrude_profile`

**What it does.** Turn a closed 2D profile into a solid: extrude it, revolve it, or sweep it along a path.
This is how every real part gets modelled — draw the section flat, then give it depth. A flange is a profile revolved 360 degrees; a bracket is a profile extruded; a footing is a profile extruded with a taper; a duct or a cable tray following a route is a profile **swept along** that route. The curves are joined into a region first (AutoCAD's own step), the solid is made from it, and that intermediate region is then removed — it is scaffolding, not something you asked for.

**The problem it solves.**
- "extrude this outline 200 up" — handles the polyline, height=200.
- "revolve this section round the Y axis to make the flange" — revolve_angle=360, axis_point and axis_direction.
- "a tapered footing" — height plus taper.
- "run that duct section along the route I drew" — path_handle=the route polyline. That is a sweep, and it is how a duct, a pipe, a cable tray or a handrail follows a path.
- *Not for:* a plain box or cylinder will do (autocad_add_solid).

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. Needs the **Changes** padlock ON (Heron tab > Settings > Changes).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. In **Settings**, turn **Changes** ON (each asks first). They are all OFF when AutoCAD starts.
3. Ask Claude, for example: *"extrude this outline 200 up"*
4. Read the first line of the answer, then ask for a preview to look at the result.

**What it needs from you.**
- Needs `handles`: The curves making the closed profile: lines, arcs, circles, polylines, ellipses or splines, all on one plane and joined end to end.
- Optional: `height`, `taper`, `revolve_angle`, `axis_point`, `axis_direction`, `path_handle`, `keep_profile`, `layer`, `color`, `coords`.

**The result to expect.**
- One line first (DONE, NOTHING CHANGED, REFUSED or OUTCOME UNKNOWN), then what was made or changed.
- It is one undo step. Add `dry_run=true` to try it first: it runs, reports, and Heron goes back to its UNDO mark.
- Technical shape of the answer: `JSON: {"created": true, "handle": str, "operation": "extrude" | "revolve" | "sweep", "regions_found": int, "volume": float, "bounding_box": {...}, "profile_kept": bool, "swept_along": str | null}`

**Limits and versions.**
- Curves that do not close, or are not all on one plane, come back as AutoCAD's own refusal with what to check.
- A revolve without an axis, or with an angle of zero, is refused before anything is made.
- More than one region from the curves is reported, with the count: that means the profile closed more than one loop, which is rarely meant.
- The plug-in only guards it (padlocks, Keep or Discard); the work itself is done over COM.

**Live proof.** **PARTLY**: rows E24, E26, F4 passed in AutoCAD 2027; the rest are NOT RUN (rows E24, E26, E27, F4, S7).

### `autocad_fillet_solid_edges`

**What it does.** Round edges of a 3D solid (FILLETEDGE).
One undo step.

**The problem it solves.**
- "round the upright corners of this plinth by 25" — edges='vertical'.
- "fillet all edges of the block 5 mm" — edges='all'.
- "round just these two edges" — numbers from autocad_list_solid_faces_and_edges.
- *Not for:* the corner is on a flat 2D outline - draw it rounded (autocad_make_shape's rounded_rectangle, or a polyline with bulges).

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. Needs the **Changes** padlock ON (Heron tab > Settings > Changes).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. In **Settings**, turn **Changes** ON (each asks first). They are all OFF when AutoCAD starts.
3. Ask Claude, for example: *"round the upright corners of this plinth by 25"*
4. Read the first line of the answer, then ask for a preview to look at the result.

**What it needs from you.**
- Needs `handle`: The 3D solid, by handle.
- Needs `radius`: The fillet radius, in drawing units.
- Needs `edges`: Which edges: 'all', 'vertical', 'horizontal', 'top' (the flat edges round the top), 'bottom', or edge numbers from ...

**The result to expect.**
- One line first (DONE, NOTHING CHANGED, REFUSED or OUTCOME UNKNOWN), then what was made or changed.
- It is one undo step. Add `dry_run=true` to try it first: it runs, reports, and Heron goes back to its UNDO mark.
- Technical shape of the answer: `JSON: {"handle": str, "radius": float, "edges": [int], "volume_before": float, "volume_after": float}`

**Limits and versions.**
- A word that picks no edge, or a number that is not there, is refused with the range.
- A radius too big for the faces beside an edge is refused with nothing changed.
- The plug-in does part of the work (`fillet_edges`), in the plug-in since **1.8.0**. A plug-in that does not have it refuses it, and nothing is sent.

**Live proof.** **PARTLY**: rows J3 passed in AutoCAD 2027; the rest are NOT RUN (rows H1, H3, J3, AR10).

### `autocad_flatten_views`

**What it does.** Draw plan, front and side views of 3D solids as 2D linework for a shop drawing (FLATSHOT, SOLPROF).
Each view is the solids seen square on, hidden lines removed, made as a block of lines (front, top, right...) and set out beside each other so they line up: third angle by default (plan above the front, right view on the right). The model is not touched. Dimension the views with autocad_dimension_run; the answer gives each view's box on the sheet. With hidden_lines=true the hidden edges are drawn too, inside each view's block on their own layer (HIDDEN, dashed), so they can be turned off or plotted lighter.

**The problem it solves.**
- "flatten this bracket to plan, front and side for the shop drawing" — handles=[the solid], insert_at beside the model.
- "give me a FLATSHOT of the pipe spool, front and top only" — views=['front', 'top'].
- "SOLPROF the pump skid, first angle" — projection='first'.
- "flatshot the flange with the hidden lines dashed" or "show the bore as hidden lines" — hidden_lines=true.
- *Not for:* the drawing should show a cut through the model - autocad_section_plane.
- *Not for:* you only want to look at the model in 3D - autocad_set_3d_view.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. Needs the **Changes** padlock ON (Heron tab > Settings > Changes).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. In **Settings**, turn **Changes** ON (each asks first). They are all OFF when AutoCAD starts.
3. Ask Claude, for example: *"flatten this bracket to plan, front and side for the shop drawing"*
4. Read the first line of the answer, then ask for a preview to look at the result.

**What it needs from you.**
- Needs `handles`: The 3D solids to draw, by handle: one part, or a whole spool or assembly.
- Needs `insert_at`: [x, y] where the front view's lower-left corner goes, in clear space beside the model (autocad_get_extents).
- Optional: `views`, `projection`, `gap`, `join`, `tangent_edges`, `hidden_lines`, `hidden_layer`, `name`, `layer`, `color`, and 1 more.

**The result to expect.**
- One line first (DONE, NOTHING CHANGED, REFUSED or OUTCOME UNKNOWN), then what was made or changed.
- It is one undo step. Add `dry_run=true` to try it first: it runs, reports, and Heron goes back to its UNDO mark.
- Technical shape of the answer: `JSON: {"created": true, "handle": str (the first view), "views": [{"view", "block", "handle", "insert", "box": [minx, miny, maxx, maxy], "lines", "hidden_lines"}], "no_lines": [view...], "projection", "gap", "laid_flat_from" ...`

**Limits and versions.**
- A handle that is not a 3D solid is named, with what it is.
- A view name that is not one of the six is refused, with the list.
- No lines for any view is refused with nothing changed.
- The plug-in does part of the work (`flat_views`), in the plug-in since **1.8.0**. A plug-in that does not have it refuses it, and nothing is sent.

**Live proof.** **PARTLY**: rows AH22 passed in AutoCAD 2027; the rest are NOT RUN (rows AH4, AH5, AH17, AH18, AH22).

### `autocad_geo_location`

**What it does.** Place the drawing on the Earth (GEOGRAPHICLOCATION): a drawing point at a latitude and longitude, with north.
AutoCAD's online map (GEOMAP) then shows under the drawing, and the sun follows the site. Before it is kept, the plug-in asks AutoCAD's own transform where the drawing point is, and where a point 100 m along the north given is; if either reads wrong, nothing is changed. The place is the same one the sun uses (LATITUDE, LONGITUDE, set by autocad_set_sun): leave latitude and longitude out to use it, or give them and the sun's place moves to the site too. The sun's date, time and time zone are left alone.

**The problem it solves.**
- "the site is in Doha, grid A/1 is at 0,0, north is 12 degrees to the right" — latitude=25.29, longitude=51.53, north_angle=12.
- "geo-locate the drawing where the sun is already set" — no latitude or longitude.
- "take the geographic location off this drawing" — action='remove'.
- *Not for:* you only want to know where it is — autocad_get_geo_location.
- *Not for:* only the sun's date and time are wanted — autocad_set_sun.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. Needs the **Changes** padlock ON (Heron tab > Settings > Changes).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. In **Settings**, turn **Changes** ON (each asks first). They are all OFF when AutoCAD starts.
3. Ask Claude, for example: *"the site is in Doha, grid A/1 is at 0,0, north is 12 degrees to the right"*
4. Read the first line of the answer, then ask for a preview to look at the result.

**What it needs from you.**
- Optional: `action`, `latitude`, `longitude`, `point`, `north_angle`, `elevation`, `coordinate_system`, `coords`.

**The result to expect.**
- One line first (DONE, NOTHING CHANGED, REFUSED or OUTCOME UNKNOWN), then what was made or changed.
- It is one undo step. Add `dry_run=true` to try it first: it runs, reports, and Heron goes back to its UNDO mark.
- Technical shape of the answer: `JSON: {"located": bool, "made": bool, "latitude", "longitude", "elevation", "point": [x, y, z], "north_angle": degrees, "coordinate_system": str, "units": str, "reference_form": str, "sun_place": {"latitude", "longitude", "moved": bool} ...`

**Limits and versions.**
- Without a latitude and longitude, and with the sun's place still AutoCAD's default (San Francisco), it asks for the place instead of locating the drawing in California.
- A drawing with no units, an unknown coordinate system, or a place AutoCAD reads back wrong is refused, and nothing is changed.
- The plug-in does part of the work (`set_geo_location`), in the plug-in since **1.8.0**. A plug-in that does not have it refuses it, and nothing is sent.

**Live proof.** **NOT RUN**: built and tested offline, never run in AutoCAD (rows AQ11, AQ12, AQ13, AQ15).

### `autocad_get_geo_location`

**What it does.** Where the drawing is on the Earth: its geographic location, and the place the sun uses.
The drawing point that is placed, its latitude, longitude and height, the north angle (degrees clockwise from up the screen), the coordinate system and units; and LATITUDE / LONGITUDE, the sun's place, with whether the two agree. Reads only.

**The problem it solves.**
- "is this drawing geo-located?" or "where is north set?"
- Before a daylight render, to check the sun's place is the site.
- *Not for:* you want to set or change it — autocad_geo_location.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. No padlock needed: it only reads the drawing. Heron must be pressed (connected).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. Ask Claude, for example: *"is this drawing geo-located?"*
3. Read the answer Claude gives back.

**What it needs from you.**
- Nothing: it takes no inputs.

**The result to expect.**
- Claude reads the answer back to you in words; nothing in the drawing changes.
- Technical shape of the answer: `JSON: {"located": bool, "latitude"?, "longitude"?, "point"?, "north_angle"?, "coordinate_system"?, "units"?, "sun_place": {"latitude", "longitude", "autocad_default": bool}, "agrees"?: bool}`

**Limits and versions.**
- A drawing with no location answers located=false, not an error.
- Without the plug-in it still gives the sun's place, and says why the location could not be read.
- Uses the plug-in for speed when it can; otherwise it does the same job over COM.

**Live proof.** **NOT RUN**: built and tested offline, never run in AutoCAD (rows AQ11).

### `autocad_imprint_solid`

**What it does.** Imprint lines or shapes onto a solid's faces (SOLIDEDIT Imprint), splitting the faces along them.
A face split this way can then be pulled, offset or coloured on its own: a plinth's top split for a raised pad, a wall face split for an opening. The objects are kept, as SOLIDEDIT keeps them unless told otherwise. The result counts the faces before and after, so a miss shows. One undo step.

**The problem it solves.**
- "imprint this rectangle on the top of the plinth so I can pull a pad up" — then autocad_press_pull_faces on the new face.
- "split the wall face along this line".
- *Not for:* you want the lines cut right through the solid — autocad_slice_solid or autocad_solid_boolean.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. Needs the **Changes** padlock ON (Heron tab > Settings > Changes).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. In **Settings**, turn **Changes** ON (each asks first). They are all OFF when AutoCAD starts.
3. Ask Claude, for example: *"imprint this rectangle on the top of the plinth so I can pull a pad up"*
4. Read the first line of the answer, then ask for a preview to look at the result.

**What it needs from you.**
- Needs `handle`: The 3D solid, by handle.
- Needs `objects`: What to imprint, by handle: lines, arcs, circles, polylines, splines, regions or solids that touch or cross the solid's faces. They are kept.

**The result to expect.**
- One line first (DONE, NOTHING CHANGED, REFUSED or OUTCOME UNKNOWN), then what was made or changed.
- It is one undo step. Add `dry_run=true` to try it first: it runs, reports, and Heron goes back to its UNDO mark.
- Technical shape of the answer: `JSON: {"handle": str, "objects": [str], "faces_before": int, "faces_after": int, "edges_before": int, "edges_after": int, "volume": float}`

**Limits and versions.**
- Anything that cannot be imprinted (text, a block) is named, with what it is.
- An object that does not touch the solid changes nothing: the face count says so.
- The plug-in does part of the work (`imprint_solid`, `solid_topology`), in the plug-in since **1.8.0**. A plug-in that does not have it refuses it, and nothing is sent.

**Live proof.** **NOT RUN**: built and tested offline, never run in AutoCAD (rows AR11).

### `autocad_list_lights`

**What it does.** Every light in the drawing with on / off and brightness, plus the sun, default lighting and exposure.
Like AutoCAD's Lights in Model palette, from the chat: each light's handle, name, kind (point, spot, web, distant), on or off, intensity and its unit (cd, lm, lux), colour in Kelvin, shadows, layer and position. A spot or web light shows the target it aims at; a distant light has no place, only the direction it shines. A value AutoCAD does not give is left out.

**The problem it solves.**
- "which lights are on in the villa?" — before a night render.
- "why is my render black?" — it names default lighting, lights off or the sun.
- "what is the sun set to?" — date, time and place.
- "where do the distant lights aim?" — each one's direction.
- *Not for:* you want to switch them — autocad_switch_lights.
- *Not for:* you want a new light — autocad_add_light.
- *Not for:* you want one brighter or aimed elsewhere — autocad_change_light.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. No padlock needed: it only reads the drawing. Heron must be pressed (connected).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. Ask Claude, for example: *"which lights are on in the villa?"*
3. Read the answer Claude gives back.

**What it needs from you.**
- Nothing: it takes no inputs.

**The result to expect.**
- Claude reads the answer back to you in words; nothing in the drawing changes.
- Technical shape of the answer: `JSON: {"count", "on", "off", "in_model_space", "in_blocks", "lights": [{"handle", "name", "kind", "on", "intensity", "intensity_unit", "kelvin"?, "lamp_preset"?, "filter_rgb"?, "shadows"?, "layer", "position"?, "target"?, "targeted"? ...`

**Limits and versions.**
- Needs the Heron plug-in with the list_lights operation; an older one says it does not have it.
- A variable this AutoCAD does not have reads as null.
- The plug-in does part of the work (`list_lights`), in the plug-in since **1.8.0**. A plug-in that does not have it refuses it, and nothing is sent.

**Live proof.** **PARTLY**: rows BW1, BW2 passed in AutoCAD 2027; the rest are NOT RUN (rows AE9, AE14, AV3, BW1, BW2, BW9).

### `autocad_list_materials`

**What it does.** List the materials in this drawing, and which objects are using them.
Worth running before you try to apply one: only a material already in the drawing can be applied, and this is the list of those. If what you want is not here, make it with autocad_create_material, or bring it in through AutoCAD's own Materials Browser — there is no automation route into Autodesk's library. Reads only.

**The problem it solves.**
- "what materials does this drawing have" before applying one.
- A material name was refused and you need the real spelling.
- *Not for:* you want the weight of something — a material carries no density. Use autocad_solid_properties for the volume and multiply by a density you state.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. No padlock needed: it only reads the drawing. Heron must be pressed (connected).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. Ask Claude, for example: *"what materials does this drawing have"*
3. Read the answer Claude gives back.

**What it needs from you.**
- Nothing: it takes no inputs.

**The result to expect.**
- Claude reads the answer back to you in words; nothing in the drawing changes.
- Technical shape of the answer: `JSON: {"count": int, "materials": [{"name", "description", "in_use": int}], "note": str}`

**Limits and versions.**
- The plug-in only guards it (padlocks, Keep or Discard); the work itself is done over COM.

**Live proof.** **PARTLY**: rows CA1 passed in AutoCAD 2027; the rest are NOT RUN (rows F18, CA1).

### `autocad_list_solid_faces_and_edges`

**What it does.** Number a solid's faces and edges, so a fillet, chamfer, shell or press-pull can pick them.
Each face: its kind (plane, cylinder...), area, centre, which way a flat one faces, and its edges. Each edge: its kind (line, arc, circle...), ends and length. Changes nothing.

**The problem it solves.**
- "which edges of this plinth are along the top" — then pick them by number in autocad_fillet_solid_edges.
- "number the faces of this solid".
- *Not for:* a word says it already ('top', 'vertical'): the edit tools take the word straight.
- *Not for:* you want the volume or centroid - autocad_solid_properties.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. No padlock needed: it only reads the drawing. Heron must be pressed (connected).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. Ask Claude, for example: *"which edges of this plinth are along the top"*
3. Read the answer Claude gives back.

**What it needs from you.**
- Needs `handle`: The 3D solid, by handle.
- Optional: `limit`.

**The result to expect.**
- Claude reads the answer back to you in words; nothing in the drawing changes.
- Technical shape of the answer: `JSON: {"handle": str, "volume": float, "face_count": int, "edge_count": int, "faces": [...], "edges": [...], "how_to_pick": str}`

**Limits and versions.**
- A handle that is not a 3D solid is named, with what it is.
- Needs the Heron plug-in 1.2.0 or newer; an older one says to update.
- The plug-in does part of the work (`solid_topology`), in the plug-in since **1.8.0**. A plug-in that does not have it refuses it, and nothing is sent.

**Live proof.** **PARTLY**: rows J3 passed in AutoCAD 2027; the rest are NOT RUN (rows H2, J3).

### `autocad_loft`

**What it does.** Make a solid through closed outlines in order (LOFT), or a surface through open ones.
A rectangular-to-round duct transition, a tapered column, a hopper: draw each outline at its own height or position, then loft through them. With ``surface=true`` the loft is a surface instead, and the outlines may be open: a canopy through curved edges, a roof sheet between two arcs. The outlines are kept, as with DELOBJ off. One undo step.

**The problem it solves.**
- "make a transition from the rectangular duct to the round duct" (600 x 400 to 450 round) — the rectangle and the circle at their heights, in order.
- "loft these three sections into a tapered column".
- "a canopy surface through these two curved edges" — surface=true; the arcs are open, so it is a surface.
- *Not for:* one outline goes straight up or along a route - autocad_extrude_profile (extrude, revolve or sweep).
- *Not for:* the surface is flat, or spans a net of curves - autocad_add_surface (planar or network).

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. Needs the **Changes** padlock ON (Heron tab > Settings > Changes).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. In **Settings**, turn **Changes** ON (each asks first). They are all OFF when AutoCAD starts.
3. Ask Claude, for example: *"make a transition from the rectangular duct to the round duct"*
4. Read the first line of the answer, then ask for a preview to look at the result.

**What it needs from you.**
- Needs `sections`: The closed outlines, by handle, IN ORDER along the loft (bottom to top, start to end).
- Optional: `guides`, `path`, `ruled`, `closed`, `surface`, `layer`, `color`.

**The result to expect.**
- One line first (DONE, NOTHING CHANGED, REFUSED or OUTCOME UNKNOWN), then what was made or changed.
- It is one undo step. Add `dry_run=true` to try it first: it runs, reports, and Heron goes back to its UNDO mark.
- Technical shape of the answer: `JSON: {"created": true, "handle": str, "type": "3dsolid" (or a surface type), "sections": int, "volume": float (a solid) or "area": float (a surface), "verified": bool}`

**Limits and versions.**
- An open outline is refused for a solid: a loft of open shapes is a surface; give surface=true.
- Guides and a path together are refused: a loft follows one or the other.
- Outlines AutoCAD cannot loft (crossing, out of order) are refused with nothing changed.
- The plug-in does part of the work (`loft`, `loft_surface`), in the plug-in since **1.8.0**. A plug-in that does not have it refuses it, and nothing is sent.

**Live proof.** **NOT RUN**: built and tested offline, never run in AutoCAD (rows H8, T5, AH9).

### `autocad_press_pull_faces`

**What it does.** Push or pull flat faces of a 3D solid (PRESSPULL on a face, SOLIDEDIT Extrude).
Raise a plinth, deepen a recess, stretch a box to a new length. One undo step.

**The problem it solves.**
- "pull the top of the plinth up another 150" — faces='top', distance=150.
- "push that face in 20".
- *Not for:* the shape is still a flat outline - autocad_extrude_profile turns it into a solid.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. Needs the **Changes** padlock ON (Heron tab > Settings > Changes).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. In **Settings**, turn **Changes** ON (each asks first). They are all OFF when AutoCAD starts.
3. Ask Claude, for example: *"pull the top of the plinth up another 150"*
4. Read the first line of the answer, then ask for a preview to look at the result.

**What it needs from you.**
- Needs `handle`: The 3D solid, by handle.
- Needs `faces`: Which faces: 'top', 'bottom', 'front' (the side the Front view looks at, towards -Y), 'back', 'left', 'right', or face numbers from ...
- Needs `distance`: How far: positive pulls the face out of the solid, negative pushes it in.
- Optional: `taper`.

**The result to expect.**
- One line first (DONE, NOTHING CHANGED, REFUSED or OUTCOME UNKNOWN), then what was made or changed.
- It is one undo step. Add `dry_run=true` to try it first: it runs, reports, and Heron goes back to its UNDO mark.
- Technical shape of the answer: `JSON: {"handle": str, "faces": [int], "distance": float, "volume_before": float, "volume_after": float}`

**Limits and versions.**
- A curved face is refused: this moves flat faces.
- A distance of 0 is refused before AutoCAD is asked.
- The plug-in does part of the work (`press_pull`), in the plug-in since **1.8.0**. A plug-in that does not have it refuses it, and nothing is sent.

**Live proof.** **NOT RUN**: built and tested offline, never run in AutoCAD (rows H7, AR11).

### `autocad_section_plane`

**What it does.** Cut a section through a 3D model and draw the 2D section as a block (SECTIONPLANE, Generate Section).
A section plane is put through the points and kept in the model; the 2D section of the solids it cuts (their cut outlines, hatched, and what is seen beyond, hidden lines removed) is made as one block, laid flat on the sheet at insert_at, the way AutoCAD's Generate Section / Elevation makes a 2D section. Right on the section is along the line from the first point to the second; up is up. With jogged=true the points are the corners of a section line in plan (an offset section stepping round a riser or a plant item).

**The problem it solves.**
- "cut a section A-A through the plant room along this line and put it on the right" — two points, insert_at.
- "section through the riser looking north" — two points on an east-west line, look_towards a point to the north.
- "a plan cut of the services at 2.7 m" — three points at z=2700.
- "section B-B with a jog round the riser" or "offset section through the AHU and the pump" — jogged=true, the section line's corners in plan.
- *Not for:* you want views of a part from outside, not a cut - autocad_flatten_views.
- *Not for:* the solid itself should be cut in two - autocad_slice_solid.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. Needs the **Changes** padlock ON (Heron tab > Settings > Changes).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. In **Settings**, turn **Changes** ON (each asks first). They are all OFF when AutoCAD starts.
3. Ask Claude, for example: *"cut a section A-A through the plant room along this line and put it on the right"*
4. Read the first line of the answer, then ask for a preview to look at the result.

**What it needs from you.**
- Needs `points`: Two points: a vertical cut along the line between them, as a section line on a plan.
- Needs `insert_at`: [x, y] where the 2D section's lower-left corner goes, in clear space (autocad_get_extents).
- Optional: `look_towards`, `handles`, `jogged`, `hatch`, `large_cut_area`, `large_cut_scale`, `large_cut_pattern`, `background`, `keep_plane`, `name`, and 4 more.

**The result to expect.**
- One line first (DONE, NOTHING CHANGED, REFUSED or OUTCOME UNKNOWN), then what was made or changed.
- It is one undo step. Add `dry_run=true` to try it first: it runs, reports, and Heron goes back to its UNDO mark.
- Technical shape of the answer: `JSON: {"created": true, "handle": str, "block": str, "section_plane": str, "solids": int, "cut": int, "lines": int, "size": [w, h], "looking": [x, y, z], "right", "up", "laid_flat_from", "legs", "jogs", "left_out_on_jogs" ...`

**Limits and versions.**
- Points that make no line or no plane are refused, with why.
- More than three points without jogged=true, or fewer than three with it, are refused before AutoCAD is asked. A jogged line that walks back across the view (it would draw over itself) is refused: make it two sections.
- A plane that cuts and sees none of the solids is refused with nothing changed.
- The plug-in does part of the work (`section_plane`), in the plug-in since **1.8.0**. A plug-in that does not have it refuses it, and nothing is sent.

**Live proof.** **PARTLY**: rows AH23, BO6 passed in AutoCAD 2027; the rest are NOT RUN (rows AH6, AH7, AH8, AH19, AH20, AH21, AH23, BO6).

### `autocad_separate_solid`

**What it does.** Separate a solid made of pieces that do not touch into one solid per piece (SOLIDEDIT Separate).
The solid keeps one piece; each other piece becomes a new solid on the same layer, with the same colour. Pieces that touch, even along an edge, stay one solid. One undo step.

**The problem it solves.**
- "the union made one solid of the two pump skids, split them apart again".
- "after the slice this is two lumps in one solid, separate them".
- *Not for:* you want to cut a solid in two — autocad_slice_solid.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. Needs the **Changes** padlock ON (Heron tab > Settings > Changes).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. In **Settings**, turn **Changes** ON (each asks first). They are all OFF when AutoCAD starts.
3. Ask Claude, for example: *"the union made one solid of the two pump skids, split them apart again"*
4. Read the first line of the answer, then ask for a preview to look at the result.

**What it needs from you.**
- Needs `handle`: The 3D solid, by handle.

**The result to expect.**
- One line first (DONE, NOTHING CHANGED, REFUSED or OUTCOME UNKNOWN), then what was made or changed.
- It is one undo step. Add `dry_run=true` to try it first: it runs, reports, and Heron goes back to its UNDO mark.
- Technical shape of the answer: `JSON: {"handle": str, "volume_before": float, "piece_count": int, "pieces": [{"handle": str, "volume": float}]}`

**Limits and versions.**
- A solid that is one piece already is refused: there is nothing to separate.
- The plug-in does part of the work (`separate_solid`), in the plug-in since **1.8.0**. A plug-in that does not have it refuses it, and nothing is sent.

**Live proof.** **NOT RUN**: built and tested offline, never run in AutoCAD (rows AR12).

### `autocad_set_3d_view`

**What it does.** Look at the model from a named direction, in a chosen visual style.
What you need before ``autocad_preview`` can show a 3D model usefully: a south-west isometric in the hidden style reads like a shop drawing, while plan plus 2D wireframe is back to normal drafting. This only changes what is on screen, so it needs no padlock — the same level as autocad_zoom. It does not move or change a single object.

**The problem it solves.**
- "show me the model in 3D" — direction='sw_iso', visual_style='hidden', then autocad_preview.
- "back to plan" — direction='top', visual_style='2dwireframe'.
- *Not for:* you want a viewport on a sheet (autocad_add_viewport).
- *Not for:* the view is for a render for the client — autocad_add_camera_view sets the camera up; Heron does not render, the modeller presses Render.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. No padlock needed: it changes only what is on your screen, never the drawing. Heron must be pressed (connected).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. Ask Claude, for example: *"show me the model in 3D"*
3. Read the answer Claude gives back.

**What it needs from you.**
- Optional: `direction`, `vector`, `visual_style`, `zoom_extents`.

**The result to expect.**
- Claude reads the answer back to you in words; nothing in the drawing changes.
- Technical shape of the answer: `JSON: {"direction": [x, y, z], "named": str | null, "visual_style": str | null, "visual_style_found": str | null, "visual_style_warning"?: str, "zoomed": bool, "not_set": [str]}`

**Limits and versions.**
- An unknown direction or visual style is named, with the list of real ones, before anything changes.
- The visual style is set by typing the VSCURRENT command (it is a command, not a system variable). If AutoCAD does not take the option, the command is cancelled and the style is in "not_set".
- Uses the plug-in for speed when it can; otherwise it does the same job over COM.

**Live proof.** **PARTLY**: rows E34, AE1, BO1, BO14, BO15 passed in AutoCAD 2027; the rest are NOT RUN (rows E34, E35, F20, K13, AE1, BD3, AM6, AH1, BO1, BO14, BO15).

### `autocad_set_render_exposure`

**What it does.** Set the render's Exposure and White balance, as in the Render Environment & Exposure palette.
Written to AutoCAD's EXPVALUE and EXPWHITEBALANCE variables, then read back. The old LOGEXP... variables are not used: they are gone in 2027. If this AutoCAD has no EXPVALUE, nothing changes and the answer says to use the palette (RENDEREXPOSURE). One undo step. It does not render: press Render in AutoCAD.

**The problem it solves.**
- "the render is too dark" — exposure one or two lower than it is (autocad_list_lights shows the current one).
- "the night render looks too yellow" — white_balance a little lower than the lamps' Kelvin.
- *Not for:* the lights themselves are wrong — autocad_change_light or autocad_switch_lights.
- *Not for:* the picture is grainy — autocad_set_render_quality.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. Needs the **Changes** padlock ON (Heron tab > Settings > Changes).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. In **Settings**, turn **Changes** ON (each asks first). They are all OFF when AutoCAD starts.
3. Ask Claude, for example: *"the render is too dark"*
4. Read the first line of the answer, then ask for a preview to look at the result.

**What it needs from you.**
- Optional: `exposure`, `white_balance`.

**The result to expect.**
- One line first (DONE, NOTHING CHANGED, REFUSED or OUTCOME UNKNOWN), then what was made or changed.
- It is one undo step. Add `dry_run=true` to try it first: it runs, reports, and Heron goes back to its UNDO mark.
- Technical shape of the answer: `JSON: {"exposure": {"from", "to"}?, "white_balance": {"from", "to"}?, "before_after": [{"variable", "property", "from", "to"}], "not_set"?: [str], "note": str}`

**Limits and versions.**
- Values outside the ranges are refused before anything changes.
- A variable this AutoCAD does not have refuses the call, naming the palette instead; nothing is changed.
- When AutoCAD takes not one of the values, the answer is an error.
- The plug-in only guards it (padlocks, Keep or Discard); the work itself is done over COM.

**Live proof.** **NOT RUN**: built and tested offline, never run in AutoCAD (rows AE14, AV3, CJ11).

### `autocad_set_render_quality`

**What it does.** Set the render quality: draft, good or best, or a number of levels or minutes, and the light accuracy.
Written to the variables behind AutoCAD's Render Presets Manager (RENDERTARGET, RENDERLEVEL, RENDERTIME, RENDERLIGHTCALC) and read back. Levels and minutes each switch AutoCAD to stop by that number, so the number given is the one used. They are set together: if AutoCAD refuses one, all are put back. Only what is given changes: light_accuracy alone keeps the levels or minutes. The picture's size in pixels has no variable: the modeller picks it in the Render Presets Manager. One undo step.

**The problem it solves.**
- "set up the best render quality" — quality='best'.
- "a quick draft render to check the lights" — quality='draft'.
- "render 20 levels" — levels=20.
- "let it render for half an hour, best quality" — quality='best', minutes=30.
- *Not for:* the picture is too dark or too bright — autocad_set_render_exposure.
- *Not for:* a glass or metal look is wrong — its material may be; autocad_create_material.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. Needs the **Changes** padlock ON (Heron tab > Settings > Changes).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. In **Settings**, turn **Changes** ON (each asks first). They are all OFF when AutoCAD starts.
3. Ask Claude, for example: *"set up the best render quality"*
4. Read the first line of the answer, then ask for a preview to look at the result.

**What it needs from you.**
- Optional: `quality`, `levels`, `minutes`, `light_accuracy`.

**The result to expect.**
- One line first (DONE, NOTHING CHANGED, REFUSED or OUTCOME UNKNOWN), then what was made or changed.
- It is one undo step. Add `dry_run=true` to try it first: it runs, reports, and Heron goes back to its UNDO mark.
- Technical shape of the answer: `JSON: {"render_by": "levels" | "time" | "until stopped", "levels"?: int, "minutes"?: int, "light_accuracy": str, "variables": {name: int}, "before_after": [{"variable", "property", "from", "to"}], "note": str}`

**Limits and versions.**
- levels with minutes, or a number out of range, is refused before anything changes.
- A variable this AutoCAD does not have refuses the call, naming the Render Presets Manager instead; nothing is changed.
- If AutoCAD refuses one, or it reads back different, every one is put back; one that cannot be put back is named under "Outcome unknown".
- The plug-in only guards it (padlocks, Keep or Discard); the work itself is done over COM.

**Live proof.** **PASS** in AutoCAD 2027 (rows BW7).

### `autocad_set_sun`

**What it does.** Set the sun for a daylight render: the date, the clock time and the place, then read them back.
The place is the drawing's LATITUDE, LONGITUDE and TIMEZONE; the date and time live on the current model viewport's sun, which Heron's plug-in sets (AutoCAD has no variable for them). Only what is given changes: a time on its own keeps the sun's date. The answer is read back from AutoCAD once the change is in, with the sun's azimuth and altitude as AutoCAD works them out; if they cannot be read again they are left out, never given from before. One undo step. It does not render: press Render in AutoCAD.

**The problem it solves.**
- "set the sun for Doha, 21 June at 10 in the morning" — date='2026-06-21', time='10:00', latitude=25.29, longitude=51.53, utc_offset=3.
- "make it late afternoon" — time='16:30' only; the date and place stay.
- "turn the sun on for the daylight render" — on=true (and autocad_switch_lights(default_lighting=false)).
- *Not for:* you only want to know what it is set to — autocad_list_lights reads the sun too.
- *Not for:* it is a night render — autocad_switch_lights(sun=false).

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. Needs the **Changes** padlock ON (Heron tab > Settings > Changes).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. In **Settings**, turn **Changes** ON (each asks first). They are all OFF when AutoCAD starts.
3. Ask Claude, for example: *"set the sun for Doha, 21 June at 10 in the morning"*
4. Read the first line of the answer, then ask for a preview to look at the result.

**What it needs from you.**
- Optional: `date`, `time`, `latitude`, `longitude`, `utc_offset`, `daylight_saving`, `on`.

**The result to expect.**
- One line first (DONE, NOTHING CHANGED, REFUSED or OUTCOME UNKNOWN), then what was made or changed.
- It is one undo step. Add `dry_run=true` to try it first: it runs, reports, and Heron goes back to its UNDO mark.
- Technical shape of the answer: `JSON: {"set": [str], "sun_made": bool, "sun": {"on", "date", "time", "daylight_saving", "latitude", "longitude", "timezone", "utc_offset", "azimuth"?, "altitude"?, "angle_from"?, "angle_note"?, "dxf"}, "not_set"?: [str], "warning"?: str}`

**Limits and versions.**
- A date or time that does not exist, or a UTC offset that is not a time zone, is refused before anything changes.
- It works on the Model tab only: a layout is refused.
- If the sun's date is refused after the place was set, the place is put back as it was, so nothing is changed; if it will not go back, the answer is "Outcome unknown" and names what stayed.
- The plug-in does part of the work (`list_lights`, `set_sun`), in the plug-in since **1.8.0**. A plug-in that does not have it refuses it, and nothing is sent.

**Live proof.** **PARTLY**: rows AE5, AE7, BW1 passed in AutoCAD 2027; the rest are NOT RUN (rows AE5, AE6, AE7, AE8, AQ12, BW1, CJ9).

### `autocad_shell_solid`

**What it does.** Hollow a 3D solid to a wall thickness, leaving chosen faces open (SOLIDEDIT Shell).
A tank, a tray, a sump, a box section: model the outside, then shell it. One undo step.

**The problem it solves.**
- "make this box an open-top tank with 10 mm walls" — thickness=10, remove_faces='top'.
- "hollow the column, 5 mm wall".
- *Not for:* you want a pipe or duct from a route - autocad_extrude_profile sweeps a ring along it.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. Needs the **Changes** padlock ON (Heron tab > Settings > Changes).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. In **Settings**, turn **Changes** ON (each asks first). They are all OFF when AutoCAD starts.
3. Ask Claude, for example: *"make this box an open-top tank with 10 mm walls"*
4. Read the first line of the answer, then ask for a preview to look at the result.

**What it needs from you.**
- Needs `handle`: The 3D solid, by handle.
- Needs `thickness`: Wall thickness, in drawing units.
- Optional: `remove_faces`, `outward`.

**The result to expect.**
- One line first (DONE, NOTHING CHANGED, REFUSED or OUTCOME UNKNOWN), then what was made or changed.
- It is one undo step. Add `dry_run=true` to try it first: it runs, reports, and Heron goes back to its UNDO mark.
- Technical shape of the answer: `JSON: {"handle": str, "thickness": float, "outward": bool, "removed_faces": [int], "volume_before": float, "volume_after": float}`

**Limits and versions.**
- A wall thicker than the solid allows is refused with nothing changed.
- The plug-in does part of the work (`shell`), in the plug-in since **1.8.0**. A plug-in that does not have it refuses it, and nothing is sent.

**Live proof.** **NOT RUN**: built and tested offline, never run in AutoCAD (rows H6).

### `autocad_slice_solid`

**What it does.** Cut a solid with a plane — a real section through a model.
This is how a 3D model becomes a section drawing: slice it at the level or on the line the section mark shows, then look at the cut face. Keeping both halves lets you move one aside and see inside. The plane is given the way a drafter says it — "horizontally at this level" — and the three points AutoCAD actually wants are worked out here.

**The problem it solves.**
- "section that model at 1500 above floor level" — plane='horizontal', through=[0, 0, 1500].
- "cut this fitting in half so I can see the bore" — plane='vertical_y', keep='both'.
- *Not for:* you want a 2D section to dimension — slice it, then look at the cut face with autocad_set_3d_view, or take the outline off it.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. Needs the **Changes** padlock ON (Heron tab > Settings > Changes).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. In **Settings**, turn **Changes** ON (each asks first). They are all OFF when AutoCAD starts.
3. Ask Claude, for example: *"section that model at 1500 above floor level"*
4. Read the first line of the answer, then ask for a preview to look at the result.

**What it needs from you.**
- Needs `handles`: The solids to cut. Each is cut by the same plane.
- Needs `through`: A point the cutting plane passes through, as [x, y] or [x, y, z]. For a horizontal cut this is the level.
- Optional: `plane`, `normal`, `keep`, `layer`, `coords`.

**The result to expect.**
- One line first (DONE, NOTHING CHANGED, REFUSED or OUTCOME UNKNOWN), then what was made or changed.
- It is one undo step. Add `dry_run=true` to try it first: it runs, reports, and Heron goes back to its UNDO mark.
- Technical shape of the answer: `JSON: {"sliced": int, "plane": {"kind", "points"}, "results": [{"handle", "kept_handle", "new_handle", "volume_before", "volume_after", "new_volume"}], "failed": [{"handle", "reason"}]}`

**Limits and versions.**
- The plug-in only guards it (padlocks, Keep or Discard); the work itself is done over COM.

**Live proof.** **PARTLY**: rows F5, F8 passed in AutoCAD 2027; the rest are NOT RUN (rows F5, F7, F8, S7).

### `autocad_solid_boolean`

**What it does.** Join, cut or intersect 3D solids — the real modelling step.
The first solid is the one that remains and is modified; the others are **consumed by AutoCAD**, which is how its own UNION, SUBTRACT and INTERSECT behave. The result's handle is the first solid's, unchanged. One undo step, so one Ctrl+Z puts them all back.

**The problem it solves.**
- "cut these four bolt holes out of the plate" — operation='subtract', handle the plate, others the cylinders.
- "join the base and the upstand".
- *Not for:* the objects are 2D (regions boolean the same way, but a 2D outline is usually better edited directly).

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. Needs the **Changes** padlock ON (Heron tab > Settings > Changes).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. In **Settings**, turn **Changes** ON (each asks first). They are all OFF when AutoCAD starts.
3. Ask Claude, for example: *"cut these four bolt holes out of the plate"*
4. Read the first line of the answer, then ask for a preview to look at the result.

**What it needs from you.**
- Needs `operation`: 'union' joins them into one. 'subtract' cuts the others out of the first — a plate with holes is a box minus some cylinders.
- Needs `handle`: The solid that stays and is changed. For 'subtract' this is the one being cut.
- Needs `others`: The other solids. **These are consumed** — AutoCAD removes them as it applies the operation.

**The result to expect.**
- One line first (DONE, NOTHING CHANGED, REFUSED or OUTCOME UNKNOWN), then what was made or changed.
- It is one undo step. Add `dry_run=true` to try it first: it runs, reports, and Heron goes back to its UNDO mark.
- Technical shape of the answer: `JSON: {"operation", "handle", "consumed": [str], "failed": [...], "volume_before": float, "volume_after": float, "bounding_box": {...}}`

**Limits and versions.**
- A handle that is not a 3D solid or a region is named before anything is changed, so nothing is consumed by mistake.
- The volume before and after is reported: a subtract that removed nothing shows up as an unchanged volume.
- The plug-in only guards it (padlocks, Keep or Discard); the work itself is done over COM.

**Live proof.** **PARTLY**: rows E28, E29 passed in AutoCAD 2027; the rest are NOT RUN (rows E28, E29, E30, AR12, BG5).

### `autocad_solid_properties`

**What it does.** Volume, centroid, bounding box and moments for 3D solids — what a take-off needs.
It gives no weight: multiply the volume by the density of the material yourself, and say which density you used. Regions report their area and perimeter instead of a volume.

**The problem it solves.**
- "how much concrete is in these pads" — total_volume, then multiply by the density yourself.
- "where is the centre of gravity of this frame" — centroid.
- *Not for:* you want a length or an area of 2D linework (autocad_measure, autocad_total_length).

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. No padlock needed: it only reads the drawing. Heron must be pressed (connected).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. Ask Claude, for example: *"how much concrete is in these pads"*
3. Read the answer Claude gives back.

**What it needs from you.**
- Needs `handles`: The solids or regions to measure, by handle.

**The result to expect.**
- Claude reads the answer back to you in words; nothing in the drawing changes.
- Technical shape of the answer: `JSON: { "count": int, "total_volume": float, "total_area": float, "items": [{"handle", "type", "volume", "area", "perimeter", "centroid", "bounding_box", "size", "moment_of_inertia", "radii_of_gyration"}], "unreadable": [{"handle" ...`

**Limits and versions.**
- Anything that reports no volume or area is listed in "unreadable" with its type, rather than failing the call.
- The plug-in only guards it (padlocks, Keep or Discard); the work itself is done over COM.

**Live proof.** **PARTLY**: rows E31 passed in AutoCAD 2027; the rest are NOT RUN (rows E31, AH1).

### `autocad_switch_lights`

**What it does.** Switch lights on or off, and the sun and AutoCAD's default lighting, like the Lights in Model palette.
Name the lights or give their handles (autocad_list_lights lists them), or switch all of them at once. A light inside a block definition switches in every insert of that block. If one name is not found nothing is switched, and the answer lists the lights there are. The sun (SUNSTATUS) and default lighting (DEFAULTLIGHTING) are plain variables of the current viewport; default lighting is switched first, so turning the sun on with default lighting off asks AutoCAD nothing.

**The problem it solves.**
- "night render: sun off, default lighting off, all the downlights on" — sun=false, default_lighting=false, all_lights='on'.
- "turn off the pendant over the dining table" — turn_off=['DINING-PENDANT'].
- "daylight render only" — all_lights='off', sun=true, default_lighting=false.
- *Not for:* the light is too bright, the wrong colour or badly aimed — autocad_change_light changes it; this only switches.
- *Not for:* you want the sun's date and time — autocad_set_sun.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. Needs the **Changes** padlock ON (Heron tab > Settings > Changes).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. In **Settings**, turn **Changes** ON (each asks first). They are all OFF when AutoCAD starts.
3. Ask Claude, for example: *"night render: sun off, default lighting off, all the downlights on"*
4. Read the first line of the answer, then ask for a preview to look at the result.

**What it needs from you.**
- Optional: `turn_on`, `turn_off`, `all_lights`, `sun`, `default_lighting`.

**The result to expect.**
- One line first (DONE, NOTHING CHANGED, REFUSED or OUTCOME UNKNOWN), then what was made or changed.
- It is one undo step. Add `dry_run=true` to try it first: it runs, reports, and Heron goes back to its UNDO mark.
- Technical shape of the answer: `JSON: {"changed": int, "lights": [{"handle", "name", "on", ...}], "set": [str], "sun": bool, "default_lighting": bool, "not_set"?: [str], "warning"?: str}`

**Limits and versions.**
- A light name that is not in the drawing refuses the whole switch and lists the names there are; nothing is changed.
- A light on a locked layer refuses the switch: unlock the layer.
- A variable AutoCAD refuses is in "not_set"; the rest are set. When nothing at all was taken, the answer is an error.
- The plug-in does part of the work (`switch_lights`), in the plug-in since **1.8.0**. A plug-in that does not have it refuses it, and nothing is sent.

**Live proof.** **NOT RUN**: built and tested offline, never run in AutoCAD (rows AE10, AE11, AE12, BR7).

### `autocad_thicken_surface`

**What it does.** Make a solid from a surface by giving it a thickness (THICKEN). The surface is kept.
One undo step.

**The problem it solves.**
- "thicken this roof surface 200".
- "give the lofted canopy surface a 3 mm skin".
- *Not for:* the shape is a flat closed outline or a region - autocad_extrude_profile makes it a solid directly.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. Needs the **Changes** padlock ON (Heron tab > Settings > Changes).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. In **Settings**, turn **Changes** ON (each asks first). They are all OFF when AutoCAD starts.
3. Ask Claude, for example: *"thicken this roof surface 200"*
4. Read the first line of the answer, then ask for a preview to look at the result.

**What it needs from you.**
- Needs `handle`: The surface, by handle.
- Needs `thickness`: Thickness, in drawing units.
- Optional: `both_sides`, `layer`, `color`.

**The result to expect.**
- One line first (DONE, NOTHING CHANGED, REFUSED or OUTCOME UNKNOWN), then what was made or changed.
- It is one undo step. Add `dry_run=true` to try it first: it runs, reports, and Heron goes back to its UNDO mark.
- Technical shape of the answer: `JSON: {"created": true, "handle": str, "type": "3dsolid", "surface": str, "thickness": float, "both_sides": bool, "verified": bool}`

**Limits and versions.**
- Anything that is not a surface is named, with what it is.
- A thickness bigger than the surface's tightest curve is refused with nothing changed.
- The plug-in does part of the work (`thicken`), in the plug-in since **1.8.0**. A plug-in that does not have it refuses it, and nothing is sent.

**Live proof.** **NOT RUN**: built and tested offline, never run in AutoCAD (rows H9, AH9).

### `autocad_transform_3d`

**What it does.** Move, rotate, mirror or array in three dimensions.
The ordinary modify tools work on the flat: they move in XY and rotate about Z. A model needs more — tip a brace about the X axis, mirror a handed assembly in a vertical plane, stack a floor layout up through a building. That is this. One undo step, however many objects.

**The problem it solves.**
- "lift that whole frame 3500 up" — move, displacement=[0, 0, 3500].
- "tip that brace 30 degrees about the X axis" — rotate, axis_point, axis_direction=[1,0,0], angle=30.
- "mirror this handed bracket about the horizontal plane at 2000" — mirror, plane_point=[0,0,2000], plane_normal=[0,0,1].
- "copy this floor up 12 times at 3600" — array, levels=13, level_spacing=3600.
- *Not for:* everything stays flat — autocad_move_entities, autocad_rotate_entities and autocad_mirror_entities are simpler and read better for 2D work.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. Needs the **Changes** padlock ON (Heron tab > Settings > Changes).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. In **Settings**, turn **Changes** ON (each asks first). They are all OFF when AutoCAD starts.
3. Ask Claude, for example: *"lift that whole frame 3500 up"*
4. Read the first line of the answer, then ask for a preview to look at the result.

**What it needs from you.**
- Needs `handles`: What to move. Any entities, not only solids.
- Needs `operation`: 'move' shifts by a displacement that can include Z. 'rotate' turns about any axis in space, not just the Z axis. 'mirror' reflects in a plane.
- Optional: `displacement`, `axis_point`, `axis_direction`, `angle`, `plane_point`, `plane_normal`, `keep_original`, `levels`, `level_spacing`, `coords`.

**The result to expect.**
- One line first (DONE, NOTHING CHANGED, REFUSED or OUTCOME UNKNOWN), then what was made or changed.
- It is one undo step. Add `dry_run=true` to try it first: it runs, reports, and Heron goes back to its UNDO mark.
- Technical shape of the answer: `JSON: {"operation", "count": int, "handles": [str], "new_handles": [str], "failed": [{"handle", "reason"}]}`

**Limits and versions.**
- The plug-in only guards it (padlocks, Keep or Discard); the work itself is done over COM.

**Live proof.** **PARTLY**: rows F4, F14, F15, F16, F17, AH22 passed in AutoCAD 2027; the rest are NOT RUN (rows F4, F14, F15, F16, F17, AH22, S7).
