# Blocks, attributes and references

<!-- Made by tools/make_tool_catalogue.py from the live tool list. Do not edit by hand: run `python tools/make_tool_catalogue.py` instead. tests/test_tool_catalogue.py fails when this file is stale. -->

Blocks and their attributes, dynamic blocks, xrefs, underlays, taking objects from another drawing.

[All tools](../TOOL-CATALOGUE.md) · [How Heron's tools work](../TOOL-CATALOGUE.md#how-herons-tools-work-the-same-for-every-tool) · [Buttons and padlocks](../guides/buttons-and-padlocks.md)

**On this page:** [`autocad_apply_attribute_sheet`](#autocad_apply_attribute_sheet) · [`autocad_attach_underlay`](#autocad_attach_underlay) · [`autocad_attach_xref`](#autocad_attach_xref) · [`autocad_break_at_blocks`](#autocad_break_at_blocks) · [`autocad_clip_reference`](#autocad_clip_reference) · [`autocad_copy_from_drawing`](#autocad_copy_from_drawing) · [`autocad_count_blocks`](#autocad_count_blocks) · [`autocad_export_attribute_sheet`](#autocad_export_attribute_sheet) · [`autocad_extract_attributes`](#autocad_extract_attributes) · [`autocad_get_dynamic_properties`](#autocad_get_dynamic_properties) · [`autocad_import_from_drawing`](#autocad_import_from_drawing) · [`autocad_insert_block`](#autocad_insert_block) · [`autocad_list_blocks`](#autocad_list_blocks) · [`autocad_make_block`](#autocad_make_block) · [`autocad_manage_xref`](#autocad_manage_xref) · [`autocad_place_along`](#autocad_place_along) · [`autocad_place_from_csv`](#autocad_place_from_csv) · [`autocad_set_attributes`](#autocad_set_attributes) · [`autocad_set_dynamic_properties`](#autocad_set_dynamic_properties) · [`autocad_sync_attributes`](#autocad_sync_attributes) · [`autocad_xref_tree`](#autocad_xref_tree)

### `autocad_apply_attribute_sheet`

**What it does.** Bring back an edited attribute sheet: compare it with the drawing and write only the cells that changed.
Each row is matched to its block by the Handle column. A cell is written only when the modeller changed it: a blank cell changes nothing, a cell equal to the drawing changes nothing. With the 'As exported' sheet (autocad_export_attribute_sheet makes it) a value the drawing changed since the export is kept, and a value changed in both places is a conflict, listed and not written. All the writes are one undo step, and the answer lists each one old -> new ('before_after').

**The problem it solves.**
- "I filled in the tags in the Excel, put them back in the drawing" -> path of that workbook, dry_run=true first.
- "bring the edited spreadsheet back in, only what I changed".
- The modeller edited the revision columns of the title block sheet and wants only those written.
- *Not for:* the values are in the chat, not a file - autocad_set_attributes takes them as rows.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. Needs the **Changes** padlock ON (Heron tab > Settings > Changes).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. In **Settings**, turn **Changes** ON (each asks first). They are all OFF when AutoCAD starts, unless you saved your own default.
3. Ask Claude, for example: *"I filled in the tags in the Excel, put them back in the drawing"*
4. Read the first line of the answer, then ask for a preview to look at the result.

**What it needs from you.**
- Needs `path`: The edited workbook (.xlsx, or a .csv with a Handle column). A bare file name is looked for next to the drawing.

**The result to expect.**
- One line first (DONE, NOTHING CHANGED, REFUSED or OUTCOME UNKNOWN), then what was made or changed.
- It is one undo step. Add `dry_run=true` to try it first: it runs, reports, and Heron goes back to its UNDO mark.
- Technical shape of the answer: `JSON: {"changed": n, "changes": [{handle, block, layout, tag, old, new}], "conflicts", "kept_drawing", "missing_handles", "unknown_tags", "failed", "blank_cells", "unchanged_cells", "before_after"}`

**Limits and versions.**
- A file with no Handle column, a handle twice, or more than 10000 changes: refused, nothing written.
- A row whose block is gone, or a value under a tag the block does not have: listed, the rest still applied.
- A cell AutoCAD would not take (a locked layer): listed in 'failed'. Through Heron's plug-in the writes are one transaction: such a cell refuses the whole sheet, and nothing is written.
- Uses the plug-in for speed when it can (from plug-in 1.9.0); otherwise it does the same job over COM.

**Live proof.** **PARTLY**: rows Y2, BE5, BK3, BK6 passed in AutoCAD 2027; not run yet: RV2.

### `autocad_attach_underlay`

**What it does.** Attach a raster image or a PDF / DWF / DGN underlay (IMAGEATTACH, PDFATTACH, DWFATTACH, DGNATTACH).
The consultant's background as a PDF, a scanned survey, a site photo: it shows in the drawing and is not copied in. Placed at a point, scale and rotation, on the layer asked for. Clip it afterwards with autocad_clip_reference. An image is attached over COM; an underlay by the Heron plug-in, which COM has no call for.

**The problem it solves.**
- "attach the architect's PDF as a background at 0,0" — path to the .pdf.
- "bring in page 3 of the consultant's PDF" — page='3'.
- "put the site photo in, 42 m wide" — width=42000.
- "attach the DGN from the civil engineer".
- *Not for:* the file is a .dwg - autocad_attach_xref.
- *Not for:* you want the PDF's lines as real objects - autocad_import_pdf.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. Needs the **Changes** padlock ON (Heron tab > Settings > Changes).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. In **Settings**, turn **Changes** ON (each asks first). They are all OFF when AutoCAD starts, unless you saved your own default.
3. Ask Claude, for example: *"attach the architect's PDF as a background at 0,0"*
4. Read the first line of the answer, then ask for a preview to look at the result.

**What it needs from you.**
- Needs `path`: The file: a PDF, DWF, DWFx or DGN, or a raster image (PNG, JPG, TIF, BMP, GIF...).
- Optional: `insertion`, `scale`, `width`, `rotation`, `page`, `layer`, `space`, `coords`.

**The result to expect.**
- One line first (DONE, NOTHING CHANGED, REFUSED or OUTCOME UNKNOWN), then what was made or changed.
- It is one undo step. Add `dry_run=true` to try it first: it runs, reports, and Heron goes back to its UNDO mark.
- Technical shape of the answer: `JSON: {"created": true, "handle": str, "kind": str, "path": str, "layer": str, ...}`

**Limits and versions.**
- A file that is not there, or not an image or underlay type, is refused before AutoCAD is asked.
- A PDF page or DWF sheet that is not in the file is refused by the plug-in, and nothing is changed.
- The plug-in does part of the work (`attach_underlay`), in the plug-in since **1.8.0**. A plug-in that does not have it refuses it, and nothing is sent.

**Live proof.** **PASS** in AutoCAD 2027 (rows AD3).

### `autocad_attach_xref`

**What it does.** Reference another drawing into this one as an xref (XATTACH).
The architect's plan under the services, a survey under the site plan: the other drawing shows here and updates when it changes, without being copied in. One undo step.

**The problem it solves.**
- "xref the architect's plan in at 0,0" — path, insertion [0, 0].
- "overlay the survey as a background" — overlay=true.
- *Not for:* you want the other drawing's objects copied in for good - that is autocad_insert_block with the .dwg (or bind the xref afterwards with autocad_manage_xref).

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. Needs the **Changes** padlock ON (Heron tab > Settings > Changes).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. In **Settings**, turn **Changes** ON (each asks first). They are all OFF when AutoCAD starts, unless you saved your own default.
3. Ask Claude, for example: *"xref the architect's plan in at 0,0"*
4. Read the first line of the answer, then ask for a preview to look at the result.

**What it needs from you.**
- Needs `path`: The .dwg to reference, e.g. 'D:\\Project\\Arch\\A-101.dwg'. Forward slashes are fine.
- Optional: `name`, `insertion`, `scale`, `rotation`, `overlay`, `layer`, `space`, `coords`.

**The result to expect.**
- One line first (DONE, NOTHING CHANGED, REFUSED or OUTCOME UNKNOWN), then what was made or changed.
- It is one undo step. Add `dry_run=true` to try it first: it runs, reports, and Heron goes back to its UNDO mark.
- Technical shape of the answer: `JSON: {"created": true, "handle": str, "name": str, "path": str, "overlay": bool, "layer": str}`

**Limits and versions.**
- A file that is not there is named before AutoCAD is asked.
- A name already used by a block or xref in this drawing is refused, pointing at autocad_manage_xref to reload the one that is there.
- The plug-in only guards it (padlocks, Keep or Discard); the work itself is done over COM.

**Live proof.** **PASS** in AutoCAD 2027 (rows G7).

### `autocad_break_at_blocks`

**What it does.** Cut the lines and polylines that run through blocks, so a symbol sits in a clean gap.
Uses each block's extents (square to the drawing), plus 'gap'. A polyline with arcs is cut too: each arc is cut where it crosses the box and keeps its centre and radius, so a bend stays a bend either side of the gap. A closed polyline cut once comes out as one open run. One undo step. Only lines in the block's own space (model space, or its sheet) are cut, and a cut line keeps its height all along.

**The problem it solves.**
- A symbol sits on top of the line it belongs to and the drawing reads badly: cut a clean gap round every block.
- An import has wiring or pipework running straight through its devices.
- The run bends through the fitting on an arc - the arc is cut too, and stays an arc.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. Needs the **Changes** padlock ON (Heron tab > Settings > Changes).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. In **Settings**, turn **Changes** ON (each asks first). They are all OFF when AutoCAD starts, unless you saved your own default.
3. Ask Claude, for example: *"Cut the lines and polylines that run through blocks, so a symbol sits in a clean gap."*
4. Read the first line of the answer, then ask for a preview to look at the result.

**What it needs from you.**
- Needs `block_handles`: The blocks sitting on the lines: valves, fittings, symbols.
- Optional: `layer`, `gap`.

**The result to expect.**
- One line first (DONE, NOTHING CHANGED, REFUSED or OUTCOME UNKNOWN), then what was made or changed.
- It is one undo step. Add `dry_run=true` to try it first: it runs, reports, and Heron goes back to its UNDO mark.
- Technical shape of the answer: `JSON: {"broken": n, "new_handles", "removed", "skipped": [{handle, reason}]}`

**Limits and versions.**
- The plug-in only guards it (padlocks, Keep or Discard); the work itself is done over COM.

**Live proof.** **PASS** in AutoCAD 2027 (rows AI7, CI5).

### `autocad_clip_reference`

**What it does.** Clip an xref, a raster image or a PDF / DWF / DGN underlay to a rectangle or a closed polyline (XCLIP, IMAGECLIP, PDFCLIP).
Show only the part of the architect's plan, the survey or the PDF that the sheet needs. Only what is inside the outline shows; nothing is erased, and remove=true brings the whole reference back. An image is clipped over COM; an xref, a block or an underlay by the Heron plug-in, which COM has no call for. A new clip replaces the old one.

**The problem it solves.**
- "clip the architect's xref to the plant room area" — corners or a boundary polyline.
- "crop the PDF background to the north wing" — handle of the underlay, boundary polyline.
- "unclip the survey image" — remove=true.
- *Not for:* you want objects cut and erased at a line - that is autocad_trim_extend, not a clip.
- *Not for:* the reference is not attached yet - autocad_attach_xref or autocad_attach_underlay first.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. Needs the **Changes** padlock ON (Heron tab > Settings > Changes).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. In **Settings**, turn **Changes** ON (each asks first). They are all OFF when AutoCAD starts, unless you saved your own default.
3. Ask Claude, for example: *"clip the architect's xref to the plant room area"*
4. Read the first line of the answer, then ask for a preview to look at the result.

**What it needs from you.**
- Needs `handle`: The xref, block, raster image or PDF / DWF / DGN underlay to clip.
- Optional: `corners`, `boundary`, `remove`, `coords`.

**The result to expect.**
- One line first (DONE, NOTHING CHANGED, REFUSED or OUTCOME UNKNOWN), then what was made or changed.
- It is one undo step. Add `dry_run=true` to try it first: it runs, reports, and Heron goes back to its UNDO mark.
- Technical shape of the answer: `JSON: {"handle": str, "kind": str, "clipped": bool, "points": int}`

**Limits and versions.**
- An object that is not an xref, block, image or underlay is refused.
- An outline that is open, crosses itself or encloses no area is refused before anything changes.
- Both or neither of corners and boundary (without remove) is refused.
- The plug-in does part of the work (`clip_reference`), in the plug-in since **1.8.0**. A plug-in that does not have it refuses it, and nothing is sent.

**Live proof.** **PASS** in AutoCAD 2027 (rows AD4).

### `autocad_copy_from_drawing`

**What it does.** Copy objects from another open drawing into this one, at a base point (Copy with Base Point, then Paste).
The copies land in the active drawing, the one Heron checked with autocad_status; the source drawing is only read and stays open as it was, and neither drawing is switched. Layers, linetypes, text and dimension styles and blocks the copies need that this drawing lacks come with them; a name this drawing already has is used as it is here, so a block called VALVE in both shows this drawing's VALVE (listed in "already_here"). One undo step.

**The problem it solves.**
- "copy the pump skid from pump-room.dwg into this plan at 5000,2000" -> source, handles from that drawing, base_point, to_point=[5000, 2000].
- "bring the AHU and its ducts over from the old layout drawing" (switch to it, autocad_get_selection, switch back, autocad_status, then this).
- *Not for:* only blocks, layers or styles are wanted from a file that is not open - autocad_import_from_drawing.
- *Not for:* copying inside the same drawing - autocad_copy_entities.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. Needs the **Changes** padlock ON (Heron tab > Settings > Changes).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. In **Settings**, turn **Changes** ON (each asks first). They are all OFF when AutoCAD starts, unless you saved your own default.
3. Ask Claude, for example: *"copy the pump skid from pump-room.dwg into this plan at 5000,2000"*
4. Read the first line of the answer, then ask for a preview to look at the result.

**What it needs from you.**
- Needs `source`: The open drawing to copy from, e.g. 'pump-room.dwg' (or its full path when two open files share a name). autocad_list_drawings names them.
- Needs `handles`: Handles of the objects to copy, in the source drawing. Find them there with autocad_list_entities or autocad_get_selection while it is active.
- Needs `base_point`: The base point in the source drawing, [x, y] (world coordinates there), as Copy with Base Point picks it.
- Optional: `to_point`, `space`.

**The result to expect.**
- One line first (DONE, NOTHING CHANGED, REFUSED or OUTCOME UNKNOWN), then what was made or changed.
- It is one undo step. Add `dry_run=true` to try it first: it runs, reports, and Heron goes back to its UNDO mark.
- Technical shape of the answer: `JSON: {"copied": int, "handles": [new handles], "from", "into", "moved_by": [dx, dy, dz], "source_objects": [{handle, type, layer}] (the first 50.`

**Limits and versions.**
- A source that is not open, is this drawing, or a handle that is not in it is refused before anything is copied; so is a handle that names a layer, a style or anything else that is not a drawn object there.
- The plug-in only guards it (padlocks, Keep or Discard); the work itself is done over COM.

**Live proof.** **PARTLY**: rows AC14, BD5 passed in AutoCAD 2027; not run yet: AV4.

### `autocad_count_blocks`

**What it does.** Count block references for a quantity take-off: fittings, valves, devices.
Dynamic blocks are counted by their real name, not the *U names AutoCAD gives their copies. Group by visibility state or property values to count each size or type separately.

**The problem it solves.**
- "how many diffusers on this floor" -> grouped by block name, optionally per layer.
- Pricing or ordering: this is the take-off count.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. No padlock needed: it only reads the drawing. Heron must be pressed (connected).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. Ask Claude, for example: *"how many diffusers on this floor"*
3. Read the answer Claude gives back.

**What it needs from you.**
- Optional: `block_name`, `layer`, `group_by`, `include_nested`.

**The result to expect.**
- Claude reads the answer back to you in words; nothing in the drawing changes.
- Technical shape of the answer: `JSON: {"total": n, "rows": [{"block", ..., "count"}]}`

**Limits and versions.**
- Uses the plug-in for speed when it can (from plug-in 1.9.0); otherwise it does the same job over COM.

**Live proof.** **PASS** in AutoCAD 2027 (rows A26, W7, AU1, AU2, AU3, AU6, AU7, BV1).

### `autocad_export_attribute_sheet`

**What it does.** Write every block's attributes to a new Excel workbook next to the drawing, to edit and bring back.
One row per block reference, one column per tag, with the block's handle, name and layout first. The workbook is new: '<drawing> - attributes - <date>.xlsx' in the drawing's folder, never over an earlier one (the next gets ' (2)'). It also holds an 'As exported' copy, so when the modeller brings it back autocad_apply_attribute_sheet can tell their edits from changes made in the drawing since. Writing a file needs the Publish padlock; the drawing is not changed.

**The problem it solves.**
- "give me the equipment tags in Excel so I can fill them in".
- "export the title block attributes of every sheet, I will update the revisions in Excel" -> block_name='TITLEBLOCK'.
- *Not for:* the modeller only wants to read the values in the chat - autocad_extract_attributes needs no padlock.
- *Not for:* one value goes to every block (REV B everywhere) - autocad_set_attributes does it in one call.
- *Not for:* the sheet is already filled in and must go back into the drawing - autocad_apply_attribute_sheet puts the edited values back.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. Needs the **Changes** and **Publish** padlocks ON (Heron tab > Settings).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. In **Settings**, turn **Changes** and **Publish** ON (each asks first). They are all OFF when AutoCAD starts, unless you saved your own default.
3. Ask Claude, for example: *"give me the equipment tags in Excel so I can fill them in"*
4. Read the first line of the answer, then ask for a preview to look at the result.

**What it needs from you.**
- Optional: `block_name`, `layer`.

**The result to expect.**
- One line first (DONE, NOTHING CHANGED, REFUSED or OUTCOME UNKNOWN), then what was made or changed.
- A save, an export, a command or AutoLISP cannot be tried with `dry_run`: a file written or a command run cannot be taken back.
- Technical shape of the answer: `JSON: {"saved": path, "blocks": n, "tags": [...], "next": what to do}`

**Limits and versions.**
- An unsaved drawing has no folder: it says to save it first.
- No block with attributes: it says so and writes nothing.
- Uses the plug-in for speed when it can (from plug-in 1.9.0); otherwise it does the same job over COM.

**Live proof.** **PARTLY**: rows Y1, BE3, BE8, BK3 passed in AutoCAD 2027; not run yet: RV2.

### `autocad_extract_attributes`

**What it does.** List every block reference's attributes as rows, for schedules.
Use for "make a camera schedule", "list all equipment tags", or to check tag values. Rows: block, handle, layer, insertion point, attributes.

**The problem it solves.**
- "give me the camera schedule from the drawing" -> rows of tag values you can hand to autocad_add_table.
- Checking an import: it shows which tags are empty.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. No padlock needed: it only reads the drawing. Heron must be pressed (connected).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. Ask Claude, for example: *"give me the camera schedule from the drawing"*
3. Read the answer Claude gives back.

**What it needs from you.**
- Optional: `block_name`, `layer`, `output`.

**The result to expect.**
- Claude reads the answer back to you in words; nothing in the drawing changes.

**Limits and versions.**
- Uses the plug-in for speed when it can (from plug-in 1.9.0); otherwise it does the same job over COM.

**Live proof.** **PARTLY**: rows E19, BE1, BE2, BE6, BE7, BE8, BE10 passed in AutoCAD 2027; not run yet: BE9, S3.

### `autocad_get_dynamic_properties`

**What it does.** List a dynamic block's properties: value, allowed choices, read-only.
Use before autocad_set_dynamic_properties to see the names and choices (visibility states, lookup sizes, stretch distances).

**The problem it solves.**
- A dynamic block is not showing what you expect and you need its real property names and allowed values first.
- Before autocad_set_dynamic_properties, so you pass a value the block will accept.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. No padlock needed: it only reads the drawing. Heron must be pressed (connected).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. Ask Claude, for example: *"List a dynamic block's properties: value, allowed choices, read-only."*
3. Read the answer Claude gives back.

**What it needs from you.**
- Needs `handle`: Handle of a dynamic block reference.

**The result to expect.**
- Claude reads the answer back to you in words; nothing in the drawing changes.
- Technical shape of the answer: `JSON: {"handle", "block", "properties": [{name, value, allowed, read_only, description}]}`

**Limits and versions.**
- The plug-in only guards it (padlocks, Keep or Discard); the work itself is done over COM.

**Live proof.** **PASS** in AutoCAD 2027 (rows A27).

### `autocad_import_from_drawing`

**What it does.** Copy blocks, layers, linetypes, text or dimension styles from another drawing into this one.
Use to load company standard symbols and layers in one call. The source file is read without opening it on screen. Names that already exist here are skipped, never overwritten.

**The problem it solves.**
- "bring the title block and the layer standard in from our template" -> the blocks, layers and styles, not the geometry.
- Starting a drawing that must match an existing set.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. Needs the **Changes** padlock ON (Heron tab > Settings > Changes).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. In **Settings**, turn **Changes** ON (each asks first). They are all OFF when AutoCAD starts, unless you saved your own default.
3. Ask Claude, for example: *"bring the title block and the layer standard in from our template"*
4. Read the first line of the answer, then ask for a preview to look at the result.

**What it needs from you.**
- Needs `path`: The standards or library .dwg to copy from.
- Needs `kind`: What to bring in: blocks, layers, linetypes, text_styles or dim_styles.
- Optional: `names`.

**The result to expect.**
- One line first (DONE, NOTHING CHANGED, REFUSED or OUTCOME UNKNOWN), then what was made or changed.
- It is one undo step. Add `dry_run=true` to try it first: it runs, reports, and Heron goes back to its UNDO mark.
- Technical shape of the answer: `JSON: {"imported": [...], "skipped_existing": [...], "not_found": [...]}`

**Limits and versions.**
- The plug-in only guards it (padlocks, Keep or Discard); the work itself is done over COM.

**Live proof.** **PASS** in AutoCAD 2027 (rows BO10, BO11, BO12).

### `autocad_insert_block`

**What it does.** Insert a block reference, optionally filling in its attributes.

**The problem it solves.**
- "put a CAM-DOME at 4500,2300 turned 90" -> block_name="CAM-DOME", position=[4500,2300], rotation=90.
- The block is not in the drawing yet: pass the .dwg path as block_name and it is brought in.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. Needs the **Changes** padlock ON (Heron tab > Settings > Changes).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. In **Settings**, turn **Changes** ON (each asks first). They are all OFF when AutoCAD starts, unless you saved your own default.
3. Ask Claude, for example: *"put a CAM-DOME at 4500,2300 turned 90"*
4. Read the first line of the answer, then ask for a preview to look at the result.

**What it needs from you.**
- Needs `block_name`: Name of a block already defined in the drawing, or a full path to an external .dwg to insert as a new block.
- Needs `position`: Insertion point as [x, y].
- Optional: `scale`, `rotation`, `attributes`, `layer`, `space`, `coords`.

**The result to expect.**
- One line first (DONE, NOTHING CHANGED, REFUSED or OUTCOME UNKNOWN), then what was made or changed.
- It is one undo step. Add `dry_run=true` to try it first: it runs, reports, and Heron goes back to its UNDO mark.
- Technical shape of the answer: `JSON: {"created": true, "handle": str, "type": "block", "layer": str, "block_name": str, "attributes_set": [str], "attributes_not_found": [str]}`

**Limits and versions.**
- Lists the drawing's available block names when the requested one is not defined, so the next call can use a valid name.
- Reports requested attribute tags the block does not have in "attributes_not_found" rather than failing the whole insertion.
- The plug-in only guards it (padlocks, Keep or Discard); the work itself is done over COM.

**Live proof.** **PASS** in AutoCAD 2027 (rows A28, AI1, CO28).

### `autocad_list_blocks`

**What it does.** List the block definitions available in the drawing.
Use this before autocad_insert_block to get exact names, and to see what attributes each block expects. Anonymous blocks (names starting with *) and layout blocks are always excluded — they are AutoCAD internals, not blocks a user would insert.

**The problem it solves.**
- "what blocks can I insert?"
- "how many door blocks are in this drawing?"
- "what is this block made of?" or "will a layer colour or material reach the parts inside?" -> contents='PUMP'.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. No padlock needed: it only reads the drawing. Heron must be pressed (connected).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. Ask Claude, for example: *"what blocks can I insert?"*
3. Read the answer Claude gives back.

**What it needs from you.**
- Optional: `include_counts`, `include_unused`, `contents`.

**The result to expect.**
- Claude reads the answer back to you in words; nothing in the drawing changes.
- Technical shape of the answer: `JSON: {"count": int, "blocks": [{"name": str, "entity_count": int, # entities in the definition "instances": int, # times placed in the drawing "is_xref": bool, "dynamic": bool, # a dynamic block "attribute_tags": [str], "path": str}]} # ...`

**Limits and versions.**
- Uses the plug-in for speed when it can (from plug-in 1.9.0); otherwise it does the same job over COM.

**Live proof.** **PASS** in AutoCAD 2027 (rows A28, AC2, AU4, AU6, AU7, BO10, CA4).

### `autocad_make_block`

**What it does.** Turn drawn objects into a named block (a tag block with its attributes too), and put it where they were.
Use for every separate part (fitting, elbow, clamp, plate, anchor, support piece) so it can be moved, copied, swapped and counted as one. Draw the part, then call this with its handles. Insert more copies with autocad_insert_block. Pipes and runs can stay as lines or polylines. With ``attributes`` the block gets attribute definitions (ATTDEF): a tag block whose value (tag, size, room number) is typed per insert. The insert put in place of the objects starts with each attribute's default.

**The problem it solves.**
- "make these lines into a block called BASE PLATE 250x250x12" -> handles=[...], base_point=the insertion corner.
- A part repeats. Drafting rule 2: parts are blocks, not loose lines.
- "make a tag block with a TAG attribute": a new block with attribute definitions (ATTDEF), e.g. a valve tag block with a TAG attribute and an invisible SIZE attribute -> attributes=[{"tag": "TAG", ...}, {"tag": "SIZE", "invisible": true}].
- *Not for:* the block is already in the drawing - autocad_insert_block places more of it.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. Needs the **Changes** padlock ON (Heron tab > Settings > Changes).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. In **Settings**, turn **Changes** ON (each asks first). They are all OFF when AutoCAD starts, unless you saved your own default.
3. Ask Claude, for example: *"make these lines into a block called BASE PLATE 250x250x12"*
4. Read the first line of the answer, then ask for a preview to look at the result.

**What it needs from you.**
- Needs `name`: New block name, e.g. 'SHS 100x100x5 POST'.
- Needs `handles`: Handles of the objects that make up the part.
- Needs `base_point`: Block base point [x, y]: the point you insert it by.
- Optional: `layer`, `keep_originals`, `attributes`.

**The result to expect.**
- One line first (DONE, NOTHING CHANGED, REFUSED or OUTCOME UNKNOWN), then what was made or changed.
- It is one undo step. Add `dry_run=true` to try it first: it runs, reports, and Heron goes back to its UNDO mark.
- Technical shape of the answer: `JSON: {"created": true, "block": name, "handle": insert handle (null when keep_originals), "space": "model" or the sheet the objects are on, where the insert went too, "attributes": [{tag, default, invisible, constant, preset}] when given}`

**Limits and versions.**
- A tag with a space, a tag given twice, a constant attribute with no default, or constant and preset together are refused before anything is made.
- The plug-in only guards it (padlocks, Keep or Discard); the work itself is done over COM.

**Live proof.** **PARTLY**: rows A25, AC1, AC2, AF24, BG6, BL5, CI2, CI12 passed in AutoCAD 2027; not run yet: K7.

### `autocad_manage_xref`

**What it does.** Reload, unload, detach or bind an xref - the External References palette's actions.
Reload after the other consultant issues a new revision; unload to hide one without losing it; detach to remove it; bind (or insert) to make it a permanent part of this drawing before issuing it. One undo step.

**The problem it solves.**
- "the architect issued a new plan, update the xref" — action='reload'.
- "bind the xrefs before we send the drawing out" — action='bind', confirm=true.
- "remove the old survey xref" — action='detach', confirm=true.
- *Not for:* you want to see which xrefs there are - autocad_xref_tree lists them with their paths.
- *Not for:* the drawing is not referenced in yet - attach it with autocad_attach_xref.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. Needs the **Changes** padlock ON (Heron tab > Settings > Changes).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. In **Settings**, turn **Changes** ON (each asks first). They are all OFF when AutoCAD starts, unless you saved your own default.
3. Ask Claude, for example: *"the architect issued a new plan, update the xref"*
4. Read the first line of the answer, then ask for a preview to look at the result.

**What it needs from you.**
- Needs `name`: The xref's name, as autocad_list_blocks shows it.
- Needs `action`: 'reload' brings it up to date; 'unload' hides it but keeps it; 'detach' removes it and every instance.
- Optional: `confirm`.

**The result to expect.**
- One line first (DONE, NOTHING CHANGED, REFUSED or OUTCOME UNKNOWN), then what was made or changed.
- It is one undo step. Add `dry_run=true` to try it first: it runs, reports, and Heron goes back to its UNDO mark.
- Technical shape of the answer: `JSON: {"name": str, "action": str, "confirmed": bool, "path": str, "note": str}`

**Limits and versions.**
- A name that is not in the drawing, or a block that is not an xref, is refused before anything changes.
- Without confirm, detach, bind and insert change nothing and say so.
- The plug-in only guards it (padlocks, Keep or Discard); the work itself is done over COM.

**Live proof.** **PASS** in AutoCAD 2027 (rows G8, G9).

### `autocad_place_along`

**What it does.** Insert a block at equal spacing along a run, centred so both ends match.
For sprinklers, lights, diffusers, supports and cameras along a corridor. Number them afterwards with autocad_number_tags (sort='path').

**The problem it solves.**
- "hangers every 2 m along that duct, ends matching" -> spacing=2000; it centres the run so both ends are equal.
- *Not for:* the positions come from a schedule - autocad_place_from_csv.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. Needs the **Changes** padlock ON (Heron tab > Settings > Changes).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. In **Settings**, turn **Changes** ON (each asks first). They are all OFF when AutoCAD starts, unless you saved your own default.
3. Ask Claude, for example: *"hangers every 2 m along that duct, ends matching"*
4. Read the first line of the answer, then ask for a preview to look at the result.

**What it needs from you.**
- Needs `path_handle`: The line, polyline, arc or circle to place along.
- Needs `block_name`: Block to insert (defined in the drawing).
- Optional: `spacing`, `count`, `align`, `rotation`, `scale`, `attributes`, `layer`.

**The result to expect.**
- One line first (DONE, NOTHING CHANGED, REFUSED or OUTCOME UNKNOWN), then what was made or changed.
- It is one undo step. Add `dry_run=true` to try it first: it runs, reports, and Heron goes back to its UNDO mark.
- Technical shape of the answer: `JSON: {"placed": n, "handles", "space", "spacing", "run_length"}; the blocks go into the space the run is in: "model", or its sheet`

**Limits and versions.**
- The plug-in only guards it (padlocks, Keep or Discard); the work itself is done over COM.

**Live proof.** **PASS** in AutoCAD 2027 (rows CI4, CI12, CO3).

### `autocad_place_from_csv`

**What it does.** Insert blocks at coordinates from a schedule and fill their attributes from the same rows.
For device, pole and camera schedules, or setting-out points from a survey.

**The problem it solves.**
- "place all 42 cameras from this schedule, with their tags filled in" -> the csv carries x, y and the attribute columns.
- A surveyor hands you coordinates.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. Needs the **Changes** padlock ON (Heron tab > Settings > Changes).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. In **Settings**, turn **Changes** ON (each asks first). They are all OFF when AutoCAD starts, unless you saved your own default.
3. Ask Claude, for example: *"place all 42 cameras from this schedule, with their tags filled in"*
4. Read the first line of the answer, then ask for a preview to look at the result.

**What it needs from you.**
- Optional: `csv_path`, `rows`, `block_name`, `scale`, `layer`.

**The result to expect.**
- One line first (DONE, NOTHING CHANGED, REFUSED or OUTCOME UNKNOWN), then what was made or changed.
- It is one undo step. Add `dry_run=true` to try it first: it runs, reports, and Heron goes back to its UNDO mark.
- Technical shape of the answer: `JSON: {"placed": n, "handles", "attributes_not_found"}, with "warning" and "not_used" when rows have a z other than 0: blocks go in at z 0`

**Limits and versions.**
- The plug-in only guards it (padlocks, Keep or Discard); the work itself is done over COM.

**Live proof.** **PASS** in AutoCAD 2027 (rows CN11).

### `autocad_set_attributes`

**What it does.** Fill block attributes: title blocks on every layout, equipment tags, schedules.
Same values for all, or one row per block from a list or CSV, matched by a tag or the layout name. Pairs with autocad_extract_attributes (read, edit, write back). Through Heron's plug-in every change is written in one transaction: all of it, or nothing if one block will not take it.

**The problem it solves.**
- "fill the title block on every sheet with this drawing number and date".
- *Not for:* you are placing the title block for the first time - autocad_place_title_block fills it as it goes.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. Needs the **Changes** padlock ON (Heron tab > Settings > Changes).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. In **Settings**, turn **Changes** ON (each asks first). They are all OFF when AutoCAD starts, unless you saved your own default.
3. Ask Claude, for example: *"fill the title block on every sheet with this drawing number and date"*
4. Read the first line of the answer, then ask for a preview to look at the result.

**What it needs from you.**
- Optional: `block_name`, `values`, `rows`, `csv_path`, `key`, `layer`.

**The result to expect.**
- One line first (DONE, NOTHING CHANGED, REFUSED or OUTCOME UNKNOWN), then what was made or changed.
- It is one undo step. Add `dry_run=true` to try it first: it runs, reports, and Heron goes back to its UNDO mark.
- Technical shape of the answer: `JSON: {"changed": n, "changes": [{handle, block, layout, tag, old, new}], "unknown_tags", "unmatched_rows", "before_after": the first 50 changes as {handle, property, from, to}}`

**Limits and versions.**
- Uses the plug-in for speed when it can (from plug-in 1.9.0); otherwise it does the same job over COM.

**Live proof.** **PARTLY**: rows BE4, BE10, BK1, BK5, CO33 passed in AutoCAD 2027; not run yet: BK7, AZ4.

### `autocad_set_dynamic_properties`

**What it does.** Change a dynamic block's properties: visibility state, size, distance, flip.
Names are matched without regard to case. Each value is converted to the property's own type and checked against its allowed values; the ones that cannot be set are listed in 'failed' with the reason. One undo step.

**The problem it solves.**
- "switch those doors to the 900 leaf" -> the width property, or the visibility state.
- *Not for:* you do not know the property names - read them with autocad_get_dynamic_properties first.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. Needs the **Changes** padlock ON (Heron tab > Settings > Changes).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. In **Settings**, turn **Changes** ON (each asks first). They are all OFF when AutoCAD starts, unless you saved your own default.
3. Ask Claude, for example: *"switch those doors to the 900 leaf"*
4. Read the first line of the answer, then ask for a preview to look at the result.

**What it needs from you.**
- Needs `handle`: Handle of a dynamic block reference.
- Needs `values`: {property name: new value}, e.g. {'Visibility1': 'GATE', 'Size': 80}.

**The result to expect.**
- One line first (DONE, NOTHING CHANGED, REFUSED or OUTCOME UNKNOWN), then what was made or changed.
- It is one undo step. Add `dry_run=true` to try it first: it runs, reports, and Heron goes back to its UNDO mark.
- Technical shape of the answer: `JSON: {"handle", "changed": {name: value}, "failed": {name: reason}, "before_after": [{handle, property, from, to}], "already": [names already so]}`

**Limits and versions.**
- The plug-in only guards it (padlocks, Keep or Discard); the work itself is done over COM.

**Live proof.** **PASS** in AutoCAD 2027 (rows A27).

### `autocad_sync_attributes`

**What it does.** ATTSYNC: give every insert of a block the attributes its definition has now, keeping the values already typed.
After a block's definition changed (an attribute added, removed, moved or resized), the inserts already placed still carry the old attributes. This brings them in step: a value already typed is kept, matched by tag; a tag the definition gained comes in with its default; a tag it lost, or made constant, goes. Each attribute goes back to where the definition puts it (position, height, style). An attribute holding a field, and a multi-line one, keeps its own text and place.

**The problem it solves.**
- "I added a SIZE attribute to the valve tag block, update all the valves" -> block='VALVE TAG'.
- "add an invisible MAKE attribute to the PUMP block and put it on every pump" -> add_attributes=[{"tag": "MAKE", "invisible": true}].
- "ATTSYNC the title block" after it was redefined.
- "the valve tags inside the skid blocks too" -> nested=true.
- *Not for:* only the values change - autocad_set_attributes, or autocad_apply_attribute_sheet from Excel.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. Needs the **Changes** padlock ON (Heron tab > Settings > Changes).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. In **Settings**, turn **Changes** ON (each asks first). They are all OFF when AutoCAD starts, unless you saved your own default.
3. Ask Claude, for example: *"I added a SIZE attribute to the valve tag block, update all the valves"*
4. Read the first line of the answer, then ask for a preview to look at the result.

**What it needs from you.**
- Needs `block`: The block whose inserts to bring in step, e.g. 'VALVE TAG'. autocad_list_blocks names them.
- Optional: `handles`, `add_attributes`, `nested`.

**The result to expect.**
- One line first (DONE, NOTHING CHANGED, REFUSED or OUTCOME UNKNOWN), then what was made or changed.
- It is one undo step. Add `dry_run=true` to try it first: it runs, reports, and Heron goes back to its UNDO mark.
- Technical shape of the answer: `JSON: {"block", "touched", "changing_tags", "values_kept", "attributes_added", "attributes_dropped", "inserts": [{handle, keep, add, drop}], "skipped": [{handle, why}], "definitions_added": [tag], "synced": what the plug-in did ...`

**Limits and versions.**
- A block that is not in the drawing points at autocad_list_blocks.
- A new tag that the block already has is refused before anything changes.
- The plug-in does part of the work (`sync_attributes`), in the plug-in since **1.8.0**. A plug-in that does not have it refuses it, and nothing is sent.

**Live proof.** **PARTLY**: rows AC3, AC6, AC17, CO28 passed in AutoCAD 2027; not run yet: AV1.

### `autocad_xref_tree`

**What it does.** The whole xref tree of this drawing: each xref, the xrefs inside it, and which ones are broken.
For each xref: its name, the path saved in the drawing, the file it points to on this PC (empty when there is none), and its status - 'loaded', 'unloaded' (the file is there but not loaded) or 'not found' (the path leads nowhere: a broken xref). Nested xrefs are listed under the one that carries them, up to 8 levels. AutoCAD keeps a nested xref in the drawing's own list too: that row has 'also_inside', the xrefs that carry it, and it is counted once. Changes nothing.

**The problem it solves.**
- "which xrefs are broken before I issue this?"
- "show me the xref tree, nested ones too".
- "where is the architect's xref pointing?"
- *Not for:* you only want the names and instance counts - autocad_list_blocks lists every xref with its saved path.
- *Not for:* you want to fix one - autocad_manage_xref reloads, unloads, detaches or binds it.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. No padlock needed: it only reads the drawing. Heron must be pressed (connected).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. Ask Claude, for example: *"which xrefs are broken before I issue this?"*
3. Read the answer Claude gives back.

**What it needs from you.**
- Nothing: it takes no inputs.

**The result to expect.**
- Claude reads the answer back to you in words; nothing in the drawing changes.
- Technical shape of the answer: `JSON: {"drawing": str, "count": int, "broken": [str], "xrefs": [{"name": str, "saved_path": str, "found_path": str, "status": str, "also_inside": [str], "children": [...]}]}`

**Limits and versions.**
- A drawing with no xrefs answers count 0, not an error.
- A nested xref that refers back up the tree is marked, not followed.
- The plug-in only guards it (padlocks, Keep or Discard); the work itself is done over COM.

**Live proof.** **PASS** in AutoCAD 2027 (rows I1).
