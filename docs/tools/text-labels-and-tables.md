# Text, labels and tables

<!-- Made by tools/make_tool_catalogue.py from the live tool list. Do not edit by hand: run `python tools/make_tool_catalogue.py` instead. tests/test_tool_catalogue.py fails when this file is stale. -->

Text, leaders, labels, tags, schedules as tables, text styles and annotation scales.

[All tools](../TOOL-CATALOGUE.md) · [How Heron's tools work](../TOOL-CATALOGUE.md#how-herons-tools-work-the-same-for-every-tool) · [Buttons and padlocks](../guides/buttons-and-padlocks.md)

**On this page:** [`autocad_add_field_label`](#autocad_add_field_label) · [`autocad_add_label`](#autocad_add_label) · [`autocad_add_mtext`](#autocad_add_mtext) · [`autocad_add_multileader`](#autocad_add_multileader) · [`autocad_add_table`](#autocad_add_table) · [`autocad_add_text`](#autocad_add_text) · [`autocad_align_text`](#autocad_align_text) · [`autocad_annotation_scales`](#autocad_annotation_scales) · [`autocad_batch_labels`](#autocad_batch_labels) · [`autocad_count_text`](#autocad_count_text) · [`autocad_create_styles`](#autocad_create_styles) · [`autocad_find_replace_text`](#autocad_find_replace_text) · [`autocad_find_text`](#autocad_find_text) · [`autocad_label_segment_lengths`](#autocad_label_segment_lengths) · [`autocad_list_annotation_scales`](#autocad_list_annotation_scales) · [`autocad_list_styles`](#autocad_list_styles) · [`autocad_number_tags`](#autocad_number_tags) · [`autocad_set_table_cells`](#autocad_set_table_cells) · [`autocad_table_from_excel`](#autocad_table_from_excel) · [`autocad_text_clean`](#autocad_text_clean) · [`autocad_update_table_links`](#autocad_update_table_links)

### `autocad_add_field_label`

**What it does.** A length or area label that stays right: an AutoCAD field linked to the object(s).
Edit the run and the label updates on the next regen. Several objects give their sum.

**The problem it solves.**
- "label that duct with its length, and keep it right if I stretch it" -> handles=[the duct], kind="length".
- *Not for:* a fixed number is fine - autocad_label_segment_lengths does a whole run in one call.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. Needs the **Changes** padlock ON (Heron tab > Settings > Changes).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. In **Settings**, turn **Changes** ON (each asks first). They are all OFF when AutoCAD starts.
3. Ask Claude, for example: *"label that duct with its length, and keep it right if I stretch it"*
4. Read the first line of the answer, then ask for a preview to look at the result.

**What it needs from you.**
- Needs `handles`: The object(s) to measure; several are added up.
- Optional: `prop`, `position`, `block_handle`, `tag`, `prefix`, `suffix`, `precision`, `factor`, `height`, `layer`.

**The result to expect.**
- One line first (DONE, NOTHING CHANGED, REFUSED or OUTCOME UNKNOWN), then what was made or changed.
- It is one undo step. Add `dry_run=true` to try it first: it runs, reports, and Heron goes back to its UNDO mark.
- Technical shape of the answer: `JSON: {"handle", "value" (as shown now), "field_code"}`

**Limits and versions.**
- The plug-in only guards it (padlocks, Keep or Discard); the work itself is done over COM.

**Live proof.** **NO ROW**: no row of the register names this tool, so nothing about it was checked in AutoCAD.

### `autocad_add_label`

**What it does.** Place a label that points at something: text plus a leader with an arrow.
Use for every label on a drawing. Default is the TLD style: MTEXT, and a LEADER that ends under the text. 'L' gives a square leg, 'angled' a straight one; pick 'angled' when several labels sit in a column. kind='mleader' gives one MULTILEADER instead. Put the text where it is easy to read, clear of the drawing; the arrow goes on the object. AutoCAD draws no arrowhead on a leader whose first segment is under about twice the arrow size.

**The problem it solves.**
- "point a label at that bracket saying 100x100x10 ANGLE".
- *Not for:* one note serves several parts - one autocad_add_multileader with three arrows reads better than three labels.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. Needs the **Changes** padlock ON (Heron tab > Settings > Changes).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. In **Settings**, turn **Changes** ON (each asks first). They are all OFF when AutoCAD starts.
3. Ask Claude, for example: *"point a label at that bracket saying 100x100x10 ANGLE"*
4. Read the first line of the answer, then ask for a preview to look at the result.

**What it needs from you.**
- Needs `text`: Label text. Use \P for a new line (MTEXT).
- Needs `arrow`: Arrow point [x, y]: what the label points at.
- Needs `position`: Top-left corner of the text [x, y].
- Needs `height`: Text height in drawing units.
- Optional: `kind`, `shape`, `extension`, `width`, `text_align`, `mask`, `layer`, `color`.

**The result to expect.**
- One line first (DONE, NOTHING CHANGED, REFUSED or OUTCOME UNKNOWN), then what was made or changed.
- It is one undo step. Add `dry_run=true` to try it first: it runs, reports, and Heron goes back to its UNDO mark.
- Technical shape of the answer: `JSON: {"created": true, "kind", "handle" (text or mleader), "handles", "points"}, with "leader_adjusted", "no_arrow" or "arrow_note" only when there is something to say`

**Limits and versions.**
- The plug-in only guards it (padlocks, Keep or Discard); the work itself is done over COM.

**Live proof.** **PARTLY**: rows A24 passed in AutoCAD 2027; the rest are NOT RUN (rows A24, BY2).

### `autocad_add_mtext`

**What it does.** Place a wrapping block of multiline text.
Use this for general notes, specification blocks and any text longer than a few words.

**The problem it solves.**
- "put these four notes in a 3000 wide block of text".
- *Not for:* it is one short line - autocad_add_text is lighter.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. Needs the **Changes** padlock ON (Heron tab > Settings > Changes).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. In **Settings**, turn **Changes** ON (each asks first). They are all OFF when AutoCAD starts.
3. Ask Claude, for example: *"put these four notes in a 3000 wide block of text"*
4. Read the first line of the answer, then ask for a preview to look at the result.

**What it needs from you.**
- Needs `text`: Text content. Use \P for a hard line break, e.g. 'NOTE 1\PNOTE 2'.
- Needs `position`: Top-left insertion point as [x, y].
- Needs `width`: Wrapping width of the text box in drawing units.
- Optional: `height`, `rotation`, `layer`, `color`, `space`, `coords`, `annotative`.

**The result to expect.**
- One line first (DONE, NOTHING CHANGED, REFUSED or OUTCOME UNKNOWN), then what was made or changed.
- It is one undo step. Add `dry_run=true` to try it first: it runs, reports, and Heron goes back to its UNDO mark.
- Technical shape of the answer: `JSON: {"created": true, "handle": str, "type": "mtext", "layer": str, "height": float, "width": float} With annotative: also "annotative", "annotation_scales" and "paper_height".`

**Limits and versions.**
- The plug-in does part of the work (`set_annotation_scales`), in the plug-in since **1.8.0**. A plug-in that does not have it refuses it, and nothing is sent.

**Live proof.** **NO ROW**: no row of the register names this tool, so nothing about it was checked in AutoCAD.

### `autocad_add_multileader`

**What it does.** One note with as many arrows as it needs: a real MULTILEADER.
Use it when a single note serves several things — "4 No. M16 BOLTS" with an arrow to each of four holes — or for one tidy leader that follows the office multileader style. The first arrow point and the landing make the first leader line; every extra arrow point adds another leader line to the same note.

**The problem it solves.**
- "label these four holes with one note".
- "tag this pipe with our tag block on a leader" — block=.
- *Not for:* one label in the TLD house style (autocad_add_label), or a dimension (autocad_add_dimension).

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. Needs the **Changes** padlock ON (Heron tab > Settings > Changes).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. In **Settings**, turn **Changes** ON (each asks first). They are all OFF when AutoCAD starts.
3. Ask Claude, for example: *"label these four holes with one note"*
4. Read the first line of the answer, then ask for a preview to look at the result.

**What it needs from you.**
- Needs `landing`: Where the note sits, as [x, y]: the end of the first leader line.
- Needs `arrows`: Every point the note points at, each [x, y]. Give one for a plain leader, or several for one note serving several things — which is what a ...
- Optional: `text`, `block`, `height`, `arrow_size`, `style`, `layer`, `color`, `coords`, `annotative`.

**The result to expect.**
- One line first (DONE, NOTHING CHANGED, REFUSED or OUTCOME UNKNOWN), then what was made or changed.
- It is one undo step. Add `dry_run=true` to try it first: it runs, reports, and Heron goes back to its UNDO mark.
- Technical shape of the answer: `JSON: {"created": true, "handle": str, "leader_lines": int, "arrows": [[x, y]], "landing": [x, y], "not_set": [str]} With annotative: also "annotative" and "annotation_scales".`

**Limits and versions.**
- Needs text or block, and says so if neither is given.
- A style or block the drawing does not have is named; the leader is not left half-made.
- Properties a locked style refuses come back in "not_set" rather than failing the call.
- The plug-in does part of the work (`set_annotation_scales`), in the plug-in since **1.8.0**. A plug-in that does not have it refuses it, and nothing is sent.

**Live proof.** **FAIL**: a live row failed and has not passed since (rows E16, E17, AB10, AN2, AN13). Do not rely on it.

### `autocad_add_table`

**What it does.** Put a schedule on the drawing as a real AutoCAD table, not a grid of loose text.
A table the modeller can edit, sort and restyle, with a title and headings. Text sits in the vertical middle of each cell, keeping the style's left / centre / right unless column_alignments says otherwise. Pair it with autocad_extract_attributes: read the blocks, then put the rows on the sheet. One undo step.

**The problem it solves.**
- "make a camera schedule from the CAM blocks" — autocad_extract_attributes, then this.
- "put this door schedule on the sheet".
- "numbers centred, descriptions to the left, small cell margins" - column_alignments and the margins here, in this one call.
- Stacking a legend or notes under a schedule: the answer's extents.min[1] is where the table really ends.
- *Not for:* you want the data back as text or CSV (autocad_extract_attributes already does that).

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. Needs the **Changes** padlock ON (Heron tab > Settings > Changes).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. In **Settings**, turn **Changes** ON (each asks first). They are all OFF when AutoCAD starts.
3. Ask Claude, for example: *"make a camera schedule from the CAM blocks"*
4. Read the first line of the answer, then ask for a preview to look at the result.

**What it needs from you.**
- Needs `position`: Top-left corner of the table, as [x, y]. A table grows downward from here.
- Needs `rows`: The data rows, e.g. [["CAM-01","Dome","Level 1"],["CAM-02","Bullet","Level 1"]].
- Optional: `headers`, `title`, `column_widths`, `row_height`, `text_height`, `text_style`, `style`, `layer`, `space`, `coords`, and 3 more.

**The result to expect.**
- One line first (DONE, NOTHING CHANGED, REFUSED or OUTCOME UNKNOWN), then what was made or changed.
- It is one undo step. Add `dry_run=true` to try it first: it runs, reports, and Heron goes back to its UNDO mark.
- Technical shape of the answer: `JSON: {"created": true, "handle": str, "rows": int, "columns": int, "data_rows": int, "cells_written": int, "not_set": [str], "extents": {"min": [x, y, z], "max": [x, y, z]}, "width": float, "height": float, "planned_height": float ...`

**Limits and versions.**
- A table style the drawing does not have is named.
- Cells AutoCAD refuses are counted and the row and column are reported; the table itself still lands.
- A text height or text style AutoCAD refuses is in "not_set" with its reason; the table keeps its style's own. So are a margin or a cell alignment it refuses.
- The plug-in only guards it (padlocks, Keep or Discard); the work itself is done over COM.

**Live proof.** **FAIL**: a live row failed and has not passed since (rows D33, E18, E19, AC13, AF10, AN8, AN9, AN13, BL7, BY7). Do not rely on it.

### `autocad_add_text`

**What it does.** Place a single line of text.
Use this for short labels, tags and callouts. For paragraphs, or text that must wrap to a width, use autocad_add_mtext.

**The problem it solves.**
- "write GROUND FLOOR at 0,5000, 200 high".
- *Not for:* the note has to wrap or carry formatting - use autocad_add_mtext.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. Needs the **Changes** padlock ON (Heron tab > Settings > Changes).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. In **Settings**, turn **Changes** ON (each asks first). They are all OFF when AutoCAD starts.
3. Ask Claude, for example: *"write GROUND FLOOR at 0,5000, 200 high"*
4. Read the first line of the answer, then ask for a preview to look at the result.

**What it needs from you.**
- Needs `text`: The text to place, e.g. 'GROUND FLOOR'.
- Needs `position`: Insertion point as [x, y].
- Optional: `height`, `rotation`, `layer`, `color`, `space`, `coords`, `annotative`.

**The result to expect.**
- One line first (DONE, NOTHING CHANGED, REFUSED or OUTCOME UNKNOWN), then what was made or changed.
- It is one undo step. Add `dry_run=true` to try it first: it runs, reports, and Heron goes back to its UNDO mark.
- Technical shape of the answer: `JSON: {"created": true, "handle": str, "type": "text", "layer": str, "text": str, "height": float} With annotative: also "annotative", "annotation_scales" and "paper_height" (the height on paper at the current scale).`

**Limits and versions.**
- The plug-in does part of the work (`set_annotation_scales`), in the plug-in since **1.8.0**. A plug-in that does not have it refuses it, and nothing is sent.

**Live proof.** **FAIL**: a live row failed and has not passed since (rows AB9, AI1, AI3). Do not rely on it.

### `autocad_align_text`

**What it does.** Line up labels and notes, or space them evenly (by their extents). One undo step.

**The problem it solves.**
- "tidy that column of labels so they line up left" and the leaders stop crossing.
- "space these notes evenly" -> the even-spacing mode.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. Needs the **Changes** padlock ON (Heron tab > Settings > Changes).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. In **Settings**, turn **Changes** ON (each asks first). They are all OFF when AutoCAD starts.
3. Ask Claude, for example: *"tidy that column of labels so they line up left"*
4. Read the first line of the answer, then ask for a preview to look at the result.

**What it needs from you.**
- Needs `handles`: Texts, mtexts or any objects to line up.
- Needs `mode`: left / right / centre: line up on X. top / bottom / middle: line up on Y. distribute_vertical / distribute_horizontal: equal spacing, first and last ...
- Optional: `reference`.

**The result to expect.**
- One line first (DONE, NOTHING CHANGED, REFUSED or OUTCOME UNKNOWN), then what was made or changed.
- It is one undo step. Add `dry_run=true` to try it first: it runs, reports, and Heron goes back to its UNDO mark.
- Technical shape of the answer: `JSON: {"moved": n, "moves": {handle: [dx, dy]}}`

**Limits and versions.**
- The plug-in only guards it (padlocks, Keep or Discard); the work itself is done over COM.

**Live proof.** **PASS** in AutoCAD 2027 (rows T7).

### `autocad_annotation_scales`

**What it does.** Make objects annotative, add or remove their annotation scales: AutoCAD's OBJECTSCALE.
An annotative note carries one size per scale: give it 1:50 and 1:100 and it reads the same on paper in both viewports. A scale is found by name, or else by its ratio, so '1:50' finds the drawing's 1:50 whatever it is called. Done by Heron's plug-in (COM has no call for object scales), all or nothing: one object it cannot change leaves every object as it was. Objects that cannot be annotative (a line, a circle) are skipped and named. One undo step.

**The problem it solves.**
- "make these notes annotative" — annotative=true.
- "these notes need to show at 1:20 and 1:100 too" — add=['1:20','1:100'].
- "take 1:5 off these dimensions" — remove=['1:5'].
- "this detail is 1:25 and the drawing has no 1:25" — add=['1:25'], add_missing_to_drawing=true.
- *Not for:* you are adding new text or dimensions — give annotative=true on autocad_add_text, autocad_add_mtext, autocad_add_dimension, autocad_dimension_run or autocad_add_multileader.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. Needs the **Changes** padlock ON (Heron tab > Settings > Changes).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. In **Settings**, turn **Changes** ON (each asks first). They are all OFF when AutoCAD starts.
3. Ask Claude, for example: *"make these notes annotative"*
4. Read the first line of the answer, then ask for a preview to look at the result.

**What it needs from you.**
- Needs `handles`: The text, mtext, dimensions, multileaders, hatches or blocks to change, by handle.
- Optional: `annotative`, `add`, `remove`, `add_missing_to_drawing`.

**The result to expect.**
- One line first (DONE, NOTHING CHANGED, REFUSED or OUTCOME UNKNOWN), then what was made or changed.
- It is one undo step. Add `dry_run=true` to try it first: it runs, reports, and Heron goes back to its UNDO mark.
- Technical shape of the answer: `JSON: {"objects": [{"handle", "type", "annotative", "scales", "annotative_was", "scales_were", "paper_height"}], "scales_created": [str], "skipped": [{"handle", "why"}], "before_after": [{handle, property, from, to}]}`

**Limits and versions.**
- A removal that would leave an annotative object with no scale is refused, and nothing is changed.
- A scale the drawing has not got is refused, unless add_missing_to_drawing is true and it is written like 1:25.
- The plug-in does part of the work (`set_annotation_scales`), in the plug-in since **1.8.0**. A plug-in that does not have it refuses it, and nothing is sent.

**Live proof.** **FAIL**: a live row failed and has not passed since (rows AB9, AB11). Do not rely on it.

### `autocad_batch_labels`

**What it does.** Place many labels in one go: one trip to AutoCAD and one undo step.
Use instead of calling autocad_add_label again and again — a column of 15 labels is one call. Same TLD geometry as autocad_add_label. Every label is checked first, so a bad one stops the batch with its index and nothing is drawn. Afterwards the leaders are checked against each other and any pair that crosses is listed in "crossing" (drafting rule 4: fix those). A leader too short to show its arrowhead is reshaped as autocad_add_label does it ("leader_adjusted" on that label).

**The problem it solves.**
- "label all the parts of this detail in a column on the right".
- "put the 15 labels on the pole elevation at 1:25".
- *Not for:* one or two labels - autocad_add_label is enough.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. Needs the **Changes** padlock ON (Heron tab > Settings > Changes).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. In **Settings**, turn **Changes** ON (each asks first). They are all OFF when AutoCAD starts.
3. Ask Claude, for example: *"label all the parts of this detail in a column on the right"*
4. Read the first line of the answer, then ask for a preview to look at the result.

**What it needs from you.**
- Needs `labels`: The labels, in column order. Each needs text, arrow [x, y] and position [x, y] (top-left, or top-right with text_align 'right').
- Optional: `height`, `kind`, `shape`, `text_align`, `extension`, `width`, `mask`, `arrow_scale`, `layer`, `color`.

**The result to expect.**
- One line first (DONE, NOTHING CHANGED, REFUSED or OUTCOME UNKNOWN), then what was made or changed.
- It is one undo step. Add `dry_run=true` to try it first: it runs, reports, and Heron goes back to its UNDO mark.
- Technical shape of the answer: `JSON: {"created": n, "labels": [per-label result, in order], "crossing": [[i, j], ...], "no_arrow_labels": [i, ...], "arrow_scale": float}`

**Limits and versions.**
- The plug-in only guards it (padlocks, Keep or Discard); the work itself is done over COM.

**Live proof.** **PARTLY**: rows A30 passed in AutoCAD 2027; the rest are NOT RUN (rows A30, A31, BY5).

### `autocad_count_text`

**What it does.** Count text and tag values: how many DN50, how many of each camera type.

**The problem it solves.**
- "how many DN50 on this drawing" -> the tag values counted and grouped.
- *Not for:* you are counting symbols - autocad_count_blocks.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. No padlock needed: it only reads the drawing. Heron must be pressed (connected).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. Ask Claude, for example: *"how many DN50 on this drawing"*
3. Read the answer Claude gives back.

**What it needs from you.**
- Optional: `source`, `tag`, `layer`, `pattern`, `normalise`, `sum_numeric`.

**The result to expect.**
- Claude reads the answer back to you in words; nothing in the drawing changes.
- Technical shape of the answer: `JSON: {"total", "distinct", "counts": {value: n}, "sum"?, "counted_apart"?: [{text, values, total}], one text whose sign is typed in two ways (Ø50 and %%c50), "not_counted": [the places left out, in words]}`

**Limits and versions.**
- Uses the plug-in for speed when it can (from plug-in 1.9.0); otherwise it does the same job over COM.

**Live proof.** **NOT RUN**: built and tested offline, never run in AutoCAD (rows BB7, BB8, BB9, CI11, CI13).

### `autocad_create_styles`

**What it does.** Create the text, dimension, multileader and table styles a drawing needs, with real values.
A dimension style is built the way AutoCAD's own API requires: the DIM variables are set, the style is added, the style copies them off the document, and the drawing's variables are then put back — so the style holds the settings and the drawing is left as it was. Multileader and table styles have no Automation call, so Heron's plug-in makes them through AutoCAD's .NET API (D-104), after the text styles of the same call, so a style can use a text style made with it. Each comes back as AutoCAD then holds it.

**The problem it solves.**
- "make our ROMANS text style and a 1:50 dim style".
- Dimension text is the wrong size on every sheet.
- "make a multileader style for 1:50 labels" — multileader_styles=[{"name": "MEP-LABEL-50", "text_height": 2.5, "scale": "1:50", "current": true}].
- "set up a table style for the equipment schedule" — table_styles=[{"name": "SCHEDULE-50", "text_height": 2.5, "scale": "1:50"}], then autocad_add_table with style='SCHEDULE-50'.
- *Not for:* your office standards drawing already has them — autocad_import_from_drawing copies them across as they are.
- *Not for:* you want a plot style table (.ctb / .stb); AutoCAD's .NET API cannot make one. Set an existing one with autocad_page_setup.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. Needs the **Changes** padlock ON (Heron tab > Settings > Changes).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. In **Settings**, turn **Changes** ON (each asks first). They are all OFF when AutoCAD starts.
3. Ask Claude, for example: *"make our ROMANS text style and a 1:50 dim style"*
4. Read the first line of the answer, then ask for a preview to look at the result.

**What it needs from you.**
- Optional: `text_styles`, `dim_styles`, `multileader_styles`, `table_styles`, `replace`.

**The result to expect.**
- One line first (DONE, NOTHING CHANGED, REFUSED or OUTCOME UNKNOWN), then what was made or changed.
- It is one undo step. Add `dry_run=true` to try it first: it runs, reports, and Heron goes back to its UNDO mark.
- Technical shape of the answer: `JSON: { "text_styles": [{"name", "created", "font", "height", "current", "notes": [str]}], "dim_styles": [{"name", "created", "variables": {...}, "current", "notes": [str]}], "multileader_styles": [{"name", "created", "current" ...`

**Limits and versions.**
- A style name already in the drawing is refused unless replace=true.
- A font AutoCAD cannot find is reported against that style; the other styles are still made.
- The drawing's own DIM variables are put back even if a style fails.
- The plug-in does part of the work (`multileader_style`, `table_style`), in the plug-in since **1.8.0**. A plug-in that does not have it refuses it, and nothing is sent.

**Live proof.** **PARTLY**: rows D23 passed in AutoCAD 2027; the rest are NOT RUN (rows D23, BF2, AN1, AN3, AN5, AN7, AN13, AZ1, CE5).

### `autocad_find_replace_text`

**What it does.** Find and replace across text, mtext, attributes, multileaders, dimension overrides and tables.
Use for revisions: a renamed room, a changed size, a new project name. Try dry_run first on a large drawing. One undo step. Only the words you see are matched, and all formatting stays: "25" never changes a text height, and a word whose colour changes half way is found. %%c is matched as the diameter sign, %%d as the degree sign. To change a code itself, put it in 'find' (%%c, \P). What cannot be replaced without breaking a stacked fraction or a code is left and named in "not_replaced".

**The problem it solves.**
- "change every REV A to REV B across the whole sheet set", including attributes and dimension overrides.
- A client renames a room or a system and it appears in thirty places.
- "change this wording everywhere, in the blocks too" (a bill of material or a legend made as a block) -> in_blocks=true.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. Needs the **Changes** padlock ON (Heron tab > Settings > Changes).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. In **Settings**, turn **Changes** ON (each asks first). They are all OFF when AutoCAD starts.
3. Ask Claude, for example: *"change every REV A to REV B across the whole sheet set"*
4. Read the first line of the answer, then ask for a preview to look at the result.

**What it needs from you.**
- Needs `find`: Text (or regular expression) to find.
- Needs `replace`: Replacement. With regex, \1 refers to a group.
- Optional: `regex`, `case_sensitive`, `kinds`, `layer`, `in_blocks`.

**The result to expect.**
- One line first (DONE, NOTHING CHANGED, REFUSED or OUTCOME UNKNOWN), then what was made or changed.
- It is one undo step. Add `dry_run=true` to try it first: it runs, reports, and Heron goes back to its UNDO mark.
- Technical shape of the answer: `JSON: {"replaced": n, "hits": [{handle, kind, where, before, after}], "hit_count", "truncated", "failed": [{handle, kind, reason}], "in_blocks": {"searched": false, "blocks_with_match": n | null, "names", "note"} or {"searched": true ...`

**Limits and versions.**
- The plug-in only guards it (padlocks, Keep or Discard); the work itself is done over COM.

**Live proof.** **PARTLY**: rows T7 passed in AutoCAD 2027; the rest are NOT RUN (rows T2, T6, T7, CA5, CI6, CI10).

### `autocad_find_text`

**What it does.** Search all text for a string: text, mtext, attributes, multileaders and tables.
This is the fastest way to locate something described by its label — a room name, a level marker, a drawing note, an equipment tag. Multileaders, table cells and the typed words of a dimension are searched too; the measured number of a dimension is not text. Text drawn inside a block belongs to the block, not to the drawing. It is searched with in_blocks=true; without it a quick look says whether blocks hold a match.

**The problem it solves.**
- "where does it say FFL on this drawing?"
- "find the block tagged D-101".
- "find every pipe size text" -> query="DN*", match="wildcard", compact=true, limit=500.
- 0 found, and "in_blocks" names blocks with a match -> in_blocks=true.
- *Not for:* only how many of each value there are is wanted (use autocad_count_text).

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. No padlock needed: it only reads the drawing. Heron must be pressed (connected).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. Ask Claude, for example: *"where does it say FFL on this drawing?"*
3. Read the answer Claude gives back.

**What it needs from you.**
- Needs `query`: Text to search for, e.g. 'FFL' or 'ROOM 12'. Matching is case-insensitive and matches any part of the string, unless 'match' says otherwise.
- Optional: `include_attributes`, `limit`, `layer`, `match`, `compact`, `offset`, `in_blocks`.

**The result to expect.**
- Claude reads the answer back to you in words; nothing in the drawing changes.
- Technical shape of the answer: `JSON: {"query": str, "count": int, "truncated": bool, "total_matching": int, "offset": int, "next_offset": int | null, "searched": [str], # the places looked in "not_searched": [str], # only when something was left out "in_blocks" ...`

**Limits and versions.**
- Uses the plug-in for speed when it can (from plug-in 1.9.0); otherwise it does the same job over COM.

**Live proof.** **PARTLY**: rows CL6 passed in AutoCAD 2027; the rest are NOT RUN (rows BB6, BB10, BV6, CI11, CI13, CL1, CL6).

### `autocad_label_segment_lengths`

**What it does.** Write each segment's length at its middle, above the line and readable.
Optionally between crossings with another layer (lengths between tees and branches). The text is plain: re-run after editing the run, or use autocad_add_field_label for a live total.

**The problem it solves.**
- "write the length on every leg of that run", above the line and the right way up.
- *Not for:* the numbers must update if the run is stretched - autocad_add_field_label.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. Needs the **Changes** padlock ON (Heron tab > Settings > Changes).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. In **Settings**, turn **Changes** ON (each asks first). They are all OFF when AutoCAD starts.
3. Ask Claude, for example: *"write the length on every leg of that run"*
4. Read the first line of the answer, then ask for a preview to look at the result.

**What it needs from you.**
- Needs `handles`: Lines, polylines or arcs to label.
- Needs `height`: Text height.
- Optional: `offset`, `precision`, `prefix`, `suffix`, `split_at_layer`, `factor`, `layer`.

**The result to expect.**
- One line first (DONE, NOTHING CHANGED, REFUSED or OUTCOME UNKNOWN), then what was made or changed.
- It is one undo step. Add `dry_run=true` to try it first: it runs, reports, and Heron goes back to its UNDO mark.
- Technical shape of the answer: `JSON: {"labels": n, "items": [{handle, text, position, rotation}]}`

**Limits and versions.**
- The plug-in only guards it (padlocks, Keep or Discard); the work itself is done over COM.

**Live proof.** **NOT RUN**: built and tested offline, never run in AutoCAD (rows CI4).

### `autocad_list_annotation_scales`

**What it does.** The drawing's annotation scales, the current one (CANNOSCALE), and which scales objects carry.
An annotative object shows only in a viewport whose scale it carries (with ANNOALLVISIBLE off). Read this before issuing a sheet, to see that every note and dimension carries the viewport's scale. Read by Heron's plug-in (COM has no call for object scales); without the plug-in only CANNOSCALE comes back.

**The problem it solves.**
- "is this note annotative, and at which scales?"
- "which annotation scales does the drawing have?"
- "what is the current annotation scale?" — "cannoscale".
- *Not for:* you want to change an object's scales — autocad_annotation_scales; or to set the drawing's scale, DIMSCALE or LTSCALE — autocad_drawing_setup(scale=...).

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. No padlock needed: it only reads the drawing. Heron must be pressed (connected).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. Ask Claude, for example: *"is this note annotative, and at which scales?"*
3. Read the answer Claude gives back.

**What it needs from you.**
- Optional: `handles`.

**The result to expect.**
- Claude reads the answer back to you in words; nothing in the drawing changes.
- Technical shape of the answer: `JSON: {"current": {"name", "paper", "drawing"}, "cannoscale": str, "scales": [{"name", "paper", "drawing"}], "anno_all_visible": bool, "objects": [{"handle", "type", "annotative": "yes"|"no"|"cannot", "scales": [str], "height" ...`

**Limits and versions.**
- The plug-in does part of the work (`annotation_scales`), in the plug-in since **1.8.0**. A plug-in that does not have it refuses it, and nothing is sent.

**Live proof.** **FAIL**: a live row failed and has not passed since (rows AB9). Do not rely on it.

### `autocad_list_styles`

**What it does.** List the drawing's text styles, dimension styles and loaded linetypes.
Read this before adding annotation so new text and dimensions match what the drawing already uses, rather than defaulting to Standard.

**The problem it solves.**
- A text or dimension style is named in a standard and you need to know whether this drawing has it.
- Before autocad_create_styles, so you do not replace one that is already right.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. No padlock needed: it only reads the drawing. Heron must be pressed (connected).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. Ask Claude, for example: *"List the drawing's text styles, dimension styles and loaded linetypes."*
3. Read the answer Claude gives back.

**What it needs from you.**
- Nothing: it takes no inputs.

**The result to expect.**
- Claude reads the answer back to you in words; nothing in the drawing changes.
- Technical shape of the answer: `JSON: {"current_text_style": str, "current_dimension_style": str, "text_styles": [{"name": str, "font": str, "height": float, "width_factor": float}], "dimension_styles": [str], "linetypes": [str]}`

**Limits and versions.**
- The plug-in only guards it (padlocks, Keep or Discard); the work itself is done over COM.

**Live proof.** **NO ROW**: no row of the register names this tool, so nothing about it was checked in AutoCAD.

### `autocad_number_tags`

**What it does.** Number tags in order: CAM-001, CAM-002 ... on blocks, texts, or as new text.
Sorted by rows, columns or along a run, so the numbering follows the drawing. One undo step.

**The problem it solves.**
- "number these cameras CAM-001 upwards, left to right".
- A schedule needs tags that match the drawing: number them here first, then autocad_extract_attributes for the table.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. Needs the **Changes** padlock ON (Heron tab > Settings > Changes).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. In **Settings**, turn **Changes** ON (each asks first). They are all OFF when AutoCAD starts.
3. Ask Claude, for example: *"number these cameras CAM-001 upwards, left to right"*
4. Read the first line of the answer, then ask for a preview to look at the result.

**What it needs from you.**
- Optional: `prefix`, `start`, `step`, `suffix`, `pad`, `handles`, `tag`, `positions`, `height`, `sort`, and 3 more.

**The result to expect.**
- One line first (DONE, NOTHING CHANGED, REFUSED or OUTCOME UNKNOWN), then what was made or changed.
- It is one undo step. Add `dry_run=true` to try it first: it runs, reports, and Heron goes back to its UNDO mark.
- Technical shape of the answer: `JSON: {"numbered": n, "assigned": [{handle, number}]}`

**Limits and versions.**
- The plug-in only guards it (padlocks, Keep or Discard); the work itself is done over COM.

**Live proof.** **NO ROW**: no row of the register names this tool, so nothing about it was checked in AutoCAD.

### `autocad_set_table_cells`

**What it does.** Change cells of a table already in the drawing, by row and column, old -> new.
For a schedule on the sheet that needs a few values corrected or a row added, without redrawing it. Only cells whose text really changes are written, in one undo step; each one's text goes in the vertical middle of its cell, keeping its left / centre / right. A cell linked to Excel or locked in AutoCAD is listed and left alone.

**The problem it solves.**
- "in the pump schedule change P-02's flow in C4 to 12.5".
- "add a row for P-05 at the bottom of the table" -> grow=true with the new row's cells.
- *Not for:* the table is linked to Excel - change the sheet, then autocad_update_table_links.
- *Not for:* making a new table - autocad_add_table or autocad_table_from_excel.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. Needs the **Changes** padlock ON (Heron tab > Settings > Changes).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. In **Settings**, turn **Changes** ON (each asks first). They are all OFF when AutoCAD starts.
3. Ask Claude, for example: *"in the pump schedule change P-02's flow in C4 to 12.5"*
4. Read the first line of the answer, then ask for a preview to look at the result.

**What it needs from you.**
- Needs `handle`: The table, e.g. from autocad_list_entities (type 'table') or the tool that made it.
- Needs `cells`: The cells to change, e.g. [{"cell": "B3", "value": "DN50"}, {"row": 4, "column": 2, "value": "DN65"}].
- Optional: `grow`.

**The result to expect.**
- One line first (DONE, NOTHING CHANGED, REFUSED or OUTCOME UNKNOWN), then what was made or changed.
- It is one undo step. Add `dry_run=true` to try it first: it runs, reports, and Heron goes back to its UNDO mark.
- Technical shape of the answer: `JSON: {"handle", "changed": int, "unchanged": [cell], "refused": [{cell, why}], "added_rows", "added_columns", "before_after": [{handle, property, from, to}]}, with "warning" and "not_used" when a cell had a name that is not read`

**Limits and versions.**
- A handle that is not a table, a cell given twice, or a cell outside the table without grow is refused before anything changes.
- The plug-in only guards it (padlocks, Keep or Discard); the work itself is done over COM.

**Live proof.** **PARTLY**: rows AC11 passed in AutoCAD 2027; the rest are NOT RUN (rows AC11, AC12, AV2, CE6).

### `autocad_table_from_excel`

**What it does.** Show an Excel range as an AutoCAD table, linked so it can be updated when the sheet changes (Data Link).
The Insert > Data Link job: a schedule kept in Excel (pumps, fans, a door schedule, a cable list) placed on the drawing as a real AutoCAD table. By default it is linked, as AutoCAD's own Data Link Manager links it, so autocad_update_table_links brings later edits in; the link is made by the Heron plug-in. When a link cannot be made, the table is filled with the sheet as it is now and the answer says "linked": false and why. Text sits in the vertical middle of each cell.

**The problem it solves.**
- "put the pump schedule from the Excel file on the sheet as a table" -> path='pumps.xlsx', space='paper'.
- "link the A1:F30 range of the fan sheet as a table, so it updates" -> cell_range='A1:F30'.
- *Not for:* the rows come from the drawing's own blocks - autocad_extract_attributes, then autocad_add_table.
- *Not for:* the table is already there and the sheet changed - autocad_update_table_links.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. Needs the **Changes** padlock ON (Heron tab > Settings > Changes).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. In **Settings**, turn **Changes** ON (each asks first). They are all OFF when AutoCAD starts.
3. Ask Claude, for example: *"put the pump schedule from the Excel file on the sheet as a table"*
4. Read the first line of the answer, then ask for a preview to look at the result.

**What it needs from you.**
- Needs `path`: The .xlsx (or .csv) file: a full path, or a file name in the drawing's folder.
- Needs `position`: Top-left corner of the table, as [x, y]. The table grows downward from here.
- Optional: `sheet`, `cell_range`, `link`, `title`, `header`, `text_height`, `column_widths`, `style`, `layer`, `space`, and 1 more.

**The result to expect.**
- One line first (DONE, NOTHING CHANGED, REFUSED or OUTCOME UNKNOWN), then what was made or changed.
- It is one undo step. Add `dry_run=true` to try it first: it runs, reports, and Heron goes back to its UNDO mark.
- Technical shape of the answer: `JSON: {"created": true, "handle", "linked": bool, "range", "sheet", "rows", "columns", "excel_converted": [{cell, shown_as, number}], "not_linked_because" when it fell back}`

**Limits and versions.**
- A file, sheet or range that is not there, or a range bigger than 500 rows, 40 columns or 5,000 cells, is refused before anything is made.
- The plug-in does part of the work (`excel_table`), in the plug-in since **1.8.0**. A plug-in that does not have it refuses it, and nothing is sent.

**Live proof.** **FAIL**: a live row failed and has not passed since (rows AC5b, AC7, AC9, BD4, AV2). Do not rely on it.

### `autocad_text_clean`

**What it does.** Remove pasted formatting from MText (fonts, colours, heights, underline) so it follows its style.

**The problem it solves.**
- Text pasted from Word or Excel keeps its own font, colour or height and ignores the drawing's style.
- An import's notes plot the wrong size for no clear reason.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. Needs the **Changes** padlock ON (Heron tab > Settings > Changes).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. In **Settings**, turn **Changes** ON (each asks first). They are all OFF when AutoCAD starts.
3. Ask Claude, for example: *"Remove pasted formatting from MText (fonts, colours, heights, underline) so it follows its style."*
4. Read the first line of the answer, then ask for a preview to look at the result.

**What it needs from you.**
- Optional: `handles`, `layer`, `keep_paragraphs`.

**The result to expect.**
- One line first (DONE, NOTHING CHANGED, REFUSED or OUTCOME UNKNOWN), then what was made or changed.
- It is one undo step. Add `dry_run=true` to try it first: it runs, reports, and Heron goes back to its UNDO mark.
- Technical shape of the answer: `JSON: {"cleaned": n, "items": [{handle, before, after}]}, with "failed": [{handle, reason}] when some could not be changed. A brace or backslash that is part of the words stays visible.`

**Limits and versions.**
- The plug-in only guards it (padlocks, Keep or Discard); the work itself is done over COM.

**Live proof.** **NO ROW**: no row of the register names this tool, so nothing about it was checked in AutoCAD.

### `autocad_update_table_links`

**What it does.** Update tables linked to Excel from their sheets (DATALINKUPDATE), keeping Heron's table formatting.
After the workbook behind a linked table was edited and saved, this reads it again and puts the new values in the table. Text stays in the vertical middle of each cell; the table's own formatting is kept, not Excel's. Done by the Heron plug-in in one transaction. A table that is not linked (one filled from a sheet, or drawn by hand) is listed, not changed.

**The problem it solves.**
- "the sheet changed in Excel, update the linked table".
- "refresh all the Excel tables before we issue".
- *Not for:* the table was filled, not linked - run autocad_table_from_excel again, or autocad_set_table_cells.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. Needs the **Changes** padlock ON (Heron tab > Settings > Changes).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. In **Settings**, turn **Changes** ON (each asks first). They are all OFF when AutoCAD starts.
3. Ask Claude, for example: *"the sheet changed in Excel, update the linked table"*
4. Read the first line of the answer, then ask for a preview to look at the result.

**What it needs from you.**
- Optional: `handles`.

**The result to expect.**
- One line first (DONE, NOTHING CHANGED, REFUSED or OUTCOME UNKNOWN), then what was made or changed.
- It is one undo step. Add `dry_run=true` to try it first: it runs, reports, and Heron goes back to its UNDO mark.
- Technical shape of the answer: `JSON: {"updated": [{handle, source}], "not_linked": [handle], "note": str (only when no table is linked)}. A workbook that cannot be read refuses the whole job and nothing is changed (D-83), so there is no per-table failure list.`

**Limits and versions.**
- The plug-in does part of the work (`update_table_links`), in the plug-in since **1.8.0**. A plug-in that does not have it refuses it, and nothing is sent.

**Live proof.** **NOT RUN**: built and tested offline, never run in AutoCAD (rows AC8, AQ17).
