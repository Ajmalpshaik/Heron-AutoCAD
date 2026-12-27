# Sheets and printing

<!-- Made by tools/make_tool_catalogue.py from the live tool list. Do not edit by hand: run `python tools/make_tool_catalogue.py` instead. tests/test_tool_catalogue.py fails when this file is stale. -->

Layouts, viewports, title blocks, drawing lists, page set-up, PDF.

[All tools](../TOOL-CATALOGUE.md) · [How Heron's tools work](../TOOL-CATALOGUE.md#how-herons-tools-work-the-same-for-every-tool) · [Buttons and padlocks](../guides/buttons-and-padlocks.md)

**On this page:** [`autocad_add_viewport`](#autocad_add_viewport) · [`autocad_change_viewport`](#autocad_change_viewport) · [`autocad_create_layout`](#autocad_create_layout) · [`autocad_list_layouts`](#autocad_list_layouts) · [`autocad_list_views`](#autocad_list_views) · [`autocad_manage_layouts`](#autocad_manage_layouts) · [`autocad_page_setup`](#autocad_page_setup) · [`autocad_place_title_block`](#autocad_place_title_block) · [`autocad_publish_pdf`](#autocad_publish_pdf) · [`autocad_save_view`](#autocad_save_view) · [`autocad_sheet_set`](#autocad_sheet_set)

### `autocad_add_viewport`

**What it does.** Cut a viewport in a sheet at a real scale, looking where you tell it.
Say where to look — a point, a window, a saved view, or a set of objects — and at what scale, and the viewport is made, aimed, scaled exactly, twisted if the plan is on a slant, and locked. Omit the scale and the largest standard scale that fits is used and reported, which is what a drafter does when the sheet size is fixed.

**The problem it solves.**
- "put the ground floor on this A1 at 1:100".
- "same area I just plotted" — autocad_save_view first, then view_name here.
- The plan is on a 23 degree grid — align_to_ucs=true.
- "clip the viewport to this L-shaped polyline" — clip_handle, or clip_outline with the corners.
- *Not for:* you want the whole sheet plotted (autocad_export).
- *Not for:* making a whole drawing list of sheets — autocad_sheet_set.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. Needs the **Changes** padlock ON (Heron tab > Settings > Changes).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. In **Settings**, turn **Changes** ON (each asks first). They are all OFF when AutoCAD starts.
3. Ask Claude, for example: *"put the ground floor on this A1 at 1:100"*
4. Read the first line of the answer, then ask for a preview to look at the result.

**What it needs from you.**
- Optional: `layout`, `scale`, `centre`, `corner1`, `corner2`, `view_name`, `handles`, `paper_centre`, `paper_width`, `paper_height`, and 12 more.

**The result to expect.**
- One line first (DONE, NOTHING CHANGED, REFUSED or OUTCOME UNKNOWN), then what was made or changed.
- It is one undo step. Add `dry_run=true` to try it first: it runs, reports, and Heron goes back to its UNDO mark.
- Technical shape of the answer: `JSON: { "created": true, "handle": str, "layout": str, "scale": "1:50", "scale_ratio": float, "fitted": bool, "paper_rect": [x1, y1, x2, y2], "model_window": [x1, y1, x2, y2], "looking_at": [x, y], "twist_degrees": float, "locked": bool ...`

**Limits and versions.**
- An area that will not fit the viewport at any standard scale says so and names the smallest one tried.
- A saved view the drawing does not have is reported with the ones it has.
- The plug-in does part of the work (`add_viewport`), in the plug-in since **1.8.0**. A plug-in that does not have it refuses it, and nothing is sent.

**Live proof.** **PARTLY**: rows D13, D14, D15, D16, AF5, AF6, AF7 passed in AutoCAD 2027; the rest are NOT RUN (rows D13, D14, D15, D16, D19, AF5, AF6, AF7, AF8, AF11, AF19, AQ7, AL7, S9, BT10).

### `autocad_change_viewport`

**What it does.** Resize, move, rescale, re-aim, turn or lock a viewport that is already on a sheet.
Only what you pass changes. A new size or place keeps the scale and what the viewport looks at; a new centre keeps the scale. A locked viewport is unlocked for the change and locked again. The answer is read back from the drawing afterwards. Its sheet is put on screen. One undo step.

**The problem it solves.**
- "the detail grew: make its viewport taller and centre it on the detail again, still at 1:20" — paper_height and handles.
- "change this viewport to 1:50" or "unlock that viewport".
- *Not for:* the sheet has no such viewport yet — autocad_add_viewport.
- *Not for:* the shape of a clipped viewport is wrong — change its clip outline with the ordinary edit tools.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. Needs the **Changes** padlock ON (Heron tab > Settings > Changes).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. In **Settings**, turn **Changes** ON (each asks first). They are all OFF when AutoCAD starts.
3. Ask Claude, for example: *"the detail grew: make its viewport taller and centre it on the detail again, still at 1:20"*
4. Read the first line of the answer, then ask for a preview to look at the result.

**What it needs from you.**
- Needs `handle`: The viewport's handle, as autocad_add_viewport or autocad_list_entities gives it.
- Optional: `paper_centre`, `paper_width`, `paper_height`, `scale`, `centre`, `corner1`, `corner2`, `view_name`, `handles`, `twist`, and 3 more.

**The result to expect.**
- One line first (DONE, NOTHING CHANGED, REFUSED or OUTCOME UNKNOWN), then what was made or changed.
- It is one undo step. Add `dry_run=true` to try it first: it runs, reports, and Heron goes back to its UNDO mark.
- Technical shape of the answer: `JSON: { "changed": true, "handle": str, "layout": str, "layer": str, "scale": "1:20", "scale_ratio": float (0.05), "scale_set": float (AutoCAD's CustomScale;`

**Limits and versions.**
- The sheet's own main viewport, and a handle that is not a viewport, are refused, and so are a new size or place for a clipped viewport and a new centre or twist for one that shows a 3D view.
- If the view reads back different from what was asked, the answer is "Outcome unknown" and says both.
- Done by Heron's plug-in in AutoCAD; an older one is told to update.
- The plug-in does part of the work (`change_viewport`, `read_viewport`), **in no release yet**: it comes with the next one. A plug-in that does not have it refuses it, and nothing is sent.

**Live proof.** **PARTLY**: rows BT5, CM7 passed in AutoCAD 2027; the rest are NOT RUN (rows BT5, BT9, BT10, CM7).

### `autocad_create_layout`

**What it does.** Make a new sheet: the layout, its paper and plotter, and the space left to draw in.
Returns the sheet's arithmetic worked out — paper size, frame, the corner a title block goes in, and the rectangle left for viewports — so the next call can place things without measuring. Follow it with autocad_place_title_block and autocad_add_viewport, or put all three in one autocad_sequence. One undo step.

**The problem it solves.**
- "add sheet E-102, A1 landscape, mono".
- "copy sheet E-101 for the next level" — copy_from='E-101'.
- "put the copy straight after E-101" — after='E-101'.
- *Not for:* renaming or reordering existing sheets (autocad_manage_layouts).

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. Needs the **Changes** padlock ON (Heron tab > Settings > Changes).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. In **Settings**, turn **Changes** ON (each asks first). They are all OFF when AutoCAD starts.
3. Ask Claude, for example: *"add sheet E-102, A1 landscape, mono"*
4. Read the first line of the answer, then ask for a preview to look at the result.

**What it needs from you.**
- Needs `name`: The new sheet's name, e.g. 'E-101'.
- Optional: `paper_size`, `orientation`, `plotter`, `plot_style_table`, `copy_from`, `margins`, `title_block_width`, `activate`, `after`, `position`.

**The result to expect.**
- One line first (DONE, NOTHING CHANGED, REFUSED or OUTCOME UNKNOWN), then what was made or changed.
- It is one undo step. Add `dry_run=true` to try it first: it runs, reports, and Heron goes back to its UNDO mark.
- Technical shape of the answer: `JSON: { "created": true, "layout": str, "tab_order": int, "page_setup": {...}, "paper": {...}, "sheet": {"paper", "orientation", "frame", "drawing_space", "title_block_at", "drawing_space_size"} }`

**Limits and versions.**
- A name already in the drawing is refused before anything is made.
- copy_from naming a layout that is not there lists the ones that are.
- The plug-in does part of the work (`create_layout`), in the plug-in since **1.8.0**. A plug-in that does not have it refuses it, and nothing is sent.

**Live proof.** **PARTLY**: rows D8, D9, AF1, AF3, AM9, BL4, BT3, BT4 passed in AutoCAD 2027; the rest are NOT RUN (rows D8, D9, J5, AF1, AF3, AF11, AF17, AF19, AF21, AF22, AM9, BL1, BL4, BT3, BT4).

### `autocad_list_layouts`

**What it does.** The drawing's layouts (sheets) in tab order, with paper size, plotter and object count.

**The problem it solves.**
- "what sheets are in this drawing" -> tab order, paper size, plotter, how much is on each.
- Before a sheet-set job, to see which sheets are set up wrong.
- *Not for:* a sheet should come to the front on screen - give its name to autocad_show(layout=...).

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. No padlock needed: it only reads the drawing. Heron must be pressed (connected).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. Ask Claude, for example: *"what sheets are in this drawing"*
3. Read the answer Claude gives back.

**What it needs from you.**
- Nothing: it takes no inputs.

**The result to expect.**
- Claude reads the answer back to you in words; nothing in the drawing changes.
- Technical shape of the answer: `JSON: {"count", "layouts": [{name, tab_order, objects, plotter, paper}]}`

**Limits and versions.**
- The plug-in only guards it (padlocks, Keep or Discard); the work itself is done over COM.

**Live proof.** **NO ROW**: no row of the register names this tool, so nothing about it was checked in AutoCAD.

### `autocad_list_views`

**What it does.** The drawing's saved views, each with its middle, size and two corners.
Use this to find a location someone already named — a detail area, a plotted region, a zone — instead of picking corners again.

**The problem it solves.**
- "plot the same area as last time" — find the view, then autocad_export(area='view', view_name=...).
- *Not for:* you want the sheets (autocad_list_layouts).

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. No padlock needed: it only reads the drawing. Heron must be pressed (connected).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. Ask Claude, for example: *"plot the same area as last time"*
3. Read the answer Claude gives back.

**What it needs from you.**
- Nothing: it takes no inputs.

**The result to expect.**
- Claude reads the answer back to you in words; nothing in the drawing changes.
- Technical shape of the answer: `JSON: {"count": int, "views": [{"name", "centre", "width", "height", "corner1", "corner2", "direction", "plan"}]}`

**Limits and versions.**
- The plug-in only guards it (padlocks, Keep or Discard); the work itself is done over COM.

**Live proof.** **PARTLY**: rows D18, K13 passed in AutoCAD 2027; the rest are NOT RUN (rows D18, K13, AV5, BP4).

### `autocad_manage_layouts`

**What it does.** Sheet housekeeping: rename layouts, put tabs in order, renumber them, or copy objects onto every sheet.
Order runs first, then renumbering (in the new tab order), then renames, then copies. One undo step.

**The problem it solves.**
- "put the sheets in order and renumber them" across a package.
- "copy this north arrow onto every sheet".

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. Needs the **Changes** padlock ON (Heron tab > Settings > Changes).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. In **Settings**, turn **Changes** ON (each asks first). They are all OFF when AutoCAD starts.
3. Ask Claude, for example: *"put the sheets in order and renumber them"*
4. Read the first line of the answer, then ask for a preview to look at the result.

**What it needs from you.**
- Optional: `rename`, `order`, `renumber_prefix`, `renumber_start`, `renumber_pad`, `renumber_suffix`, `copy_handles`, `copy_to`.

**The result to expect.**
- One line first (DONE, NOTHING CHANGED, REFUSED or OUTCOME UNKNOWN), then what was made or changed.
- It is one undo step. Add `dry_run=true` to try it first: it runs, reports, and Heron goes back to its UNDO mark.
- Technical shape of the answer: `JSON: {"renamed": {old: new}, "order": [...], "copied": {layout: [handles]}}`

**Limits and versions.**
- The plug-in only guards it (padlocks, Keep or Discard); the work itself is done over COM.

**Live proof.** **NO ROW**: no row of the register names this tool, so nothing about it was checked in AutoCAD.

### `autocad_page_setup`

**What it does.** Set a sheet's plotter, paper size, plot area, scale and plot style table.
This is AutoCAD's Page Setup, done to one sheet or to every sheet at once — the job nobody enjoys doing 42 times by hand. A title-block sheet is normally plot_area='layout', scale='1:1', centred, with the office monochrome.ctb; the viewports inside carry the drawing scales. Only the options you pass are written; everything else on the sheet is left as it was. One undo step.

**The problem it solves.**
- "set all 42 sheets to A1, DWG To PDF, monochrome, 1:1".
- A sheet plots the wrong size because its paper is still A4.
- *Not for:* you want the PDF itself — that is autocad_export.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. Needs the **Changes** padlock ON (Heron tab > Settings > Changes).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. In **Settings**, turn **Changes** ON (each asks first). They are all OFF when AutoCAD starts.
3. Ask Claude, for example: *"set all 42 sheets to A1, DWG To PDF, monochrome, 1:1"*
4. Read the first line of the answer, then ask for a preview to look at the result.

**What it needs from you.**
- Optional: `layouts`, `all_layouts`, `plotter`, `paper_size`, `orientation`, `plot_area`, `corner1`, `corner2`, `view_name`, `scale`, and 5 more.

**The result to expect.**
- One line first (DONE, NOTHING CHANGED, REFUSED or OUTCOME UNKNOWN), then what was made or changed.
- It is one undo step. Add `dry_run=true` to try it first: it runs, reports, and Heron goes back to its UNDO mark.
- Technical shape of the answer: `JSON: {"layouts": [{"name", "written": {...}, "paper": {...}}], "count": int}`

**Limits and versions.**
- A plotter or sheet size AutoCAD does not have is named in the error, with the sizes that plotter does offer.
- The plotter is set before the sheet size, because a device only offers its own sizes.
- If AutoCAD refuses a step part-way, every sheet gets its page setup back; a sheet that could not be put back is named.
- The plug-in only guards it (padlocks, Keep or Discard); the work itself is done over COM.

**Live proof.** **PARTLY**: rows D10, D11, BL4, BT1, CJ8 passed in AutoCAD 2027; the rest are NOT RUN (rows D10, D11, AF20, AF21, BL4, BT1, BT12, CJ8).

### `autocad_place_title_block`

**What it does.** Drop a title block in the corner of one sheet, or of every sheet, and fill it in.
The corner is worked out from the sheet's own paper size and the frame margins, so the block lands in the same place on an A3 and on an A0. ISO 5457 puts it bottom-right inside a frame of 20 mm on the binding edge and 10 mm elsewhere, which is the default here. One undo step for the whole run.

**The problem it solves.**
- "put our A1 title block on all 42 sheets and number them".
- A sheet came in without a title block.
- *Not for:* only the text needs changing — autocad_set_attributes fills title blocks already on the sheets.
- *Not for:* the title block should only be brought in from the template, not placed yet — autocad_import_from_drawing.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. Needs the **Changes** padlock ON (Heron tab > Settings > Changes).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. In **Settings**, turn **Changes** ON (each asks first). They are all OFF when AutoCAD starts.
3. Ask Claude, for example: *"put our A1 title block on all 42 sheets and number them"*
4. Read the first line of the answer, then ask for a preview to look at the result.

**What it needs from you.**
- Needs `block`: A block already in the drawing, or the full path to a title-block .dwg.
- Optional: `layouts`, `all_layouts`, `corner`, `anchor`, `margins`, `offset`, `scale`, `rotation`, `attributes`, `per_layout_attributes`, and 2 more.

**The result to expect.**
- One line first (DONE, NOTHING CHANGED, REFUSED or OUTCOME UNKNOWN), then what was made or changed.
- It is one undo step. Add `dry_run=true` to try it first: it runs, reports, and Heron goes back to its UNDO mark.
- Technical shape of the answer: `JSON: {"count": int, "placed": [{"layout", "handle", "at", "attributes_set": [str], "attributes_not_found": [str], "replaced": int, "not_replaced"?: [{"handle", "reason"}]}], "block": str}, with "warning" and "not_used" when ...`

**Limits and versions.**
- A block that is neither in the drawing nor a .dwg on disk is reported with the blocks the drawing does have.
- Attribute tags the block does not carry come back in "attributes_not_found" rather than failing the sheet.
- With replace_existing, an old title block on a locked layer refuses the call before anything changes, naming the sheets and the layer.
- The plug-in only guards it (padlocks, Keep or Discard); the work itself is done over COM.

**Live proof.** **PARTLY**: rows D12 passed in AutoCAD 2027; the rest are NOT RUN (rows D12, CJ7, CJ13).

### `autocad_publish_pdf`

**What it does.** Publish sheets to ONE multi-page PDF, in tab order (AutoCAD's PUBLISH): of the open drawing, or of a folder or a list of drawings.
Each layout is plotted with its own page setup - paper, scale, plot style - as PUBLISH does, and sheets never opened are set up first so they do not come out blank. The PDF is made from the drawings as last saved, so save first: a drawing with unsaved changes is refused rather than published out of date. With overwrite=true the new PDF is made beside the old one first and takes its place only when it is there and is a PDF; if anything fails, the old PDF stays as it was and the answer is an error, never published.

**The problem it solves.**
- "publish all the sheets to one PDF for issue".
- "make a PDF set of M-101 to M-104" — layouts=['M-101', 'M-102', 'M-103', 'M-104'].
- "batch plot the layouts into a single PDF".
- "one PDF of every drawing in the Issue folder" — folder='D:\Job\Issue'.
- *Not for:* you want one area or one layout fitted to a sheet - autocad_export with a .pdf path.
- *Not for:* you only need a picture to check the drawing - autocad_preview.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. Needs the **Changes** and **Publish** padlocks ON (Heron tab > Settings).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. In **Settings**, turn **Changes** and **Publish** ON (each asks first). They are all OFF when AutoCAD starts.
3. Ask Claude, for example: *"publish all the sheets to one PDF for issue"*
4. Read the first line of the answer, then ask for a preview to look at the result.

**What it needs from you.**
- Needs `path`: Full path of the PDF to write, e.g. 'D:\\Issue\\M-100 set.pdf'.
- Optional: `layouts`, `include_model`, `overwrite`, `folder`, `drawings`, `recursive`.

**The result to expect.**
- One line first (DONE, NOTHING CHANGED, REFUSED or OUTCOME UNKNOWN), then what was made or changed.
- A save, an export, a command or AutoLISP cannot be tried with `dry_run`: a file written or a command run cannot be taken back.
- Technical shape of the answer: `JSON: {"published": true, "path": str, "count": int, "sheets": [str], "drawings": int, "pages": [{"drawing": str, "layout": str}]} # pages and drawings with folder / drawings A plug-in built from D-167 adds "replaced" (an earlier PDF was ...`

**Limits and versions.**
- A drawing never saved, or with unsaved changes, is refused: save it with autocad_save_drawing first.
- With folder / drawings: a file that is not there, not a .dwg, open with unsaved changes, or with an xref that cannot be found, is named, and nothing is published.
- A layout name that is not in the drawing(s) is named.
- The plug-in does part of the work (`active_sheet`, `publish_pdf`), in the plug-in since **1.8.0**. A plug-in that does not have it refuses it, and nothing is sent.

**Live proof.** **PARTLY**: rows I3, I4, AF12, BQ4, BU1 passed in AutoCAD 2027; the rest are NOT RUN (rows I3, I4, I5, I8, M7, AF12, BQ4, BU1, CK14).

### `autocad_save_view`

**What it does.** Name an area of the drawing so the same location can be plotted, viewported and found again.
Give two corners, or the objects the area should cover, and it is saved as an AutoCAD named view. From then on the one name means that exact rectangle — no re-picking, no drift. One undo step. Windows given with coords='ucs' are converted to world coordinates first, so a rotated plan saves the area that was meant.

**The problem it solves.**
- "remember this area, I'll plot it and also want a viewport on it" — then autocad_export(area='view') and autocad_add_viewport(view_name=...).
- "save the area round the pump skid" — handles + pad.
- "save this 3D angle of the villa as a camera view for the render" — from_screen=true.
- *Not for:* you only need the numbers once (autocad_get_extents gives them without saving anything).

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. Needs the **Changes** padlock ON (Heron tab > Settings > Changes).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. In **Settings**, turn **Changes** ON (each asks first). They are all OFF when AutoCAD starts.
3. Ask Claude, for example: *"remember this area, I'll plot it and also want a viewport on it"*
4. Read the first line of the answer, then ask for a preview to look at the result.

**What it needs from you.**
- Needs `name`: What to call the location, e.g. 'DETAIL-A', 'ZONE-3', 'PLOT-AREA-1'.
- Optional: `corner1`, `corner2`, `handles`, `pad`, `replace`, `zoom_to`, `coords`, `from_screen`.

**The result to expect.**
- One line first (DONE, NOTHING CHANGED, REFUSED or OUTCOME UNKNOWN), then what was made or changed.
- It is one undo step. Add `dry_run=true` to try it first: it runs, reports, and Heron goes back to its UNDO mark.
- Technical shape of the answer: `JSON: {"saved": str, "replaced": bool, "view": {"name", "centre", "width", "height", "corner1", "corner2"}, "from": str}`

**Limits and versions.**
- A name already saved is refused unless replace=true; a layout's (paper space) view of that name is refused even then, in plain words, and is never deleted (also when AutoCAD does not say which layout the view belongs to).
- A name holding a line break, Esc, tab or other control character is refused before anything is typed or any view is deleted (#242).
- Objects that report no extents are named rather than silently skipped.
- Uses the plug-in for speed when it can; otherwise it does the same job over COM.

**Live proof.** **PARTLY**: rows D18, K13, AV6, BA1, BA2 passed in AutoCAD 2027; the rest are NOT RUN (rows D18, K13, AV5, AV6, AV7, BA1, BA2).

### `autocad_sheet_set`

**What it does.** Make a whole drawing list into sheets in one call: layouts, filled title blocks and viewports at scale.
Each row of the list - sheet number, title, scale, view - becomes a layout named by its number, set up for plotting (paper, plotter, 1:1), a viewport at the row's scale looking at its view and locked, and the title block in the corner with the number, title and scale written in. A row without a scale gets the largest standard scale that fits, and that is the scale written in its title block. The whole list is checked before anything is made, and every problem is said at once.

**The problem it solves.**
- "make sheets M-101 to M-112 from this drawing list, A1, our title block, each viewport on its saved view at 1:100".
- "set up the whole issue package" after the views are saved with autocad_save_view.
- "check this sheet list first" — dry_run=true.
- *Not for:* one sheet — autocad_create_layout, then autocad_add_viewport and autocad_place_title_block.
- *Not for:* the sheets exist and only the title block text needs changing — autocad_set_attributes.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. Needs the **Changes** padlock ON (Heron tab > Settings > Changes).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. In **Settings**, turn **Changes** ON (each asks first). They are all OFF when AutoCAD starts.
3. Ask Claude, for example: *"make sheets M-101 to M-112 from this drawing list, A1, our title block, each viewport on its saved view at 1:100"*
4. Read the first line of the answer, then ask for a preview to look at the result.

**What it needs from you.**
- Needs `sheets`: The drawing list, one row per sheet: {"number": "M-101" (the layout name), "title": "GROUND FLOOR HVAC", "scale": "1:100" (omit to fit), and where ...
- Optional: `paper_size`, `orientation`, `plotter`, `plot_style_table`, `template_layout`, `title_block`, `title_block_width`, `title_block_layer`, `number_tag`, `title_tag`, and 9 more.

**The result to expect.**
- One line first (DONE, NOTHING CHANGED, REFUSED or OUTCOME UNKNOWN), then what was made or changed.
- It is one undo step. Add `dry_run=true` to try it first: it runs, reports, and Heron goes back to its UNDO mark.
- Technical shape of the answer: `JSON: {"count": int, "complete": bool, "sheets": [{"number", "layout", "title", "scale", "fitted", "viewport": str | null, "model_window", "title_block": str | null, "attributes_set", "attributes_not_found", "made_by"}], "undo": str ...`

**Limits and versions.**
- A number used twice or already a layout, a scale it cannot read, a view the drawing does not have, a title block it cannot find: all said at once, and nothing is made.
- A sheet AutoCAD refuses part-way stops the run: the answer lists the sheets made and why it stopped; one Ctrl+Z takes them all back.
- The plug-in does part of the work (`add_viewport`, `create_layout`), in the plug-in since **1.8.0**. A plug-in that does not have it refuses it, and nothing is sent.

**Live proof.** **PARTLY**: rows CD9 passed in AutoCAD 2027; the rest are NOT RUN (rows AF9, CD9).
