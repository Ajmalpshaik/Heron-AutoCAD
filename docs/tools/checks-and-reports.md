# Checks and reports

<!-- Made by tools/make_tool_catalogue.py from the live tool list. Do not edit by hand: run `python tools/make_tool_catalogue.py` instead. tests/test_tool_catalogue.py fails when this file is stale. -->

Check lists, standards checks, drawing reports, audit and purge.

[All tools](../TOOL-CATALOGUE.md) · [How Heron's tools work](../TOOL-CATALOGUE.md#how-herons-tools-work-the-same-for-every-tool) · [Buttons and padlocks](../guides/buttons-and-padlocks.md)

**On this page:** [`autocad_audit`](#autocad_audit) · [`autocad_check_folder`](#autocad_check_folder) · [`autocad_check_standards`](#autocad_check_standards) · [`autocad_checklist`](#autocad_checklist) · [`autocad_checklist_report`](#autocad_checklist_report) · [`autocad_drawing_report`](#autocad_drawing_report) · [`autocad_purge`](#autocad_purge) · [`autocad_share_checklist`](#autocad_share_checklist)

### `autocad_audit`

**What it does.** Check the drawing database for errors and optionally repair them.
Run this when a drawing behaves oddly — entities that will not select, commands that fail without explanation, a file that crashes on open.

**The problem it solves.**
- A drawing came in from outside and behaves oddly, or AutoCAD has reported an error in it.
- Before handing a cleaned-up import on. It needs Admin, because repairing changes the database itself.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. Needs the **Changes** and **Admin** padlocks ON (Heron tab > Settings).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. In **Settings**, turn **Changes** and **Admin** ON (each asks first). They are all OFF when AutoCAD starts.
3. Ask Claude, for example: *"Check the drawing database for errors and optionally repair them."*
4. Read the first line of the answer, then ask for a preview to look at the result.

**What it needs from you.**
- Optional: `fix_errors`.

**The result to expect.**
- One line first (DONE, NOTHING CHANGED, REFUSED or OUTCOME UNKNOWN), then what was made or changed.
- A save, an export, a command or AutoLISP cannot be tried with `dry_run`: a file written or a command run cannot be taken back.
- Technical shape of the answer: `JSON: {"audited": true, "fixed": bool, "note": str}`

**Limits and versions.**
- AUDIT writes its findings to AutoCAD's text window rather than returning them over COM, so the counts are not available here. Check the .adt log file beside the drawing for the detail.
- The plug-in only guards it (padlocks, Keep or Discard); the work itself is done over COM.

**Live proof.** **NO ROW**: no row of the register names this tool, so nothing about it was checked in AutoCAD.

### `autocad_check_folder`

**What it does.** Run a check list over every drawing in a folder: each opened read only, checked, closed unsaved.
The same check list as autocad_checklist, with each drawing's own project changes, one drawing at a time. Each is opened read only and closed without saving; one that was already open is checked where it is and left open. The drawing the modeller was in is active again at the end. Each drawing gets its verdict and coverage line, worst first; one that cannot be opened is NOT RUN with the reason. PASS means the checked value is met for what Heron read, never that a drawing complies.

**The problem it solves.**
- "check every drawing in the issue folder before we send it".
- "which sheets in this folder still have things on layer 0?"
- *Not for:* only the open drawing - autocad_checklist is faster.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. No padlock needed: it changes only what is on your screen, never the drawing. Heron must be pressed (connected).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. Ask Claude, for example: *"check every drawing in the issue folder before we send it"*
3. Read the answer Claude gives back.

**What it needs from you.**
- Needs `folder`: The folder of drawings, e.g. 'D:\Projects\Tower\MEP\Issue 03'.
- Optional: `name`, `subfolders`, `max_drawings`, `max_entities`.

**The result to expect.**
- Claude reads the answer back to you in words; nothing in the drawing changes.
- Technical shape of the answer: `JSON: {"folder", "checklist", "list" {"file", "from"}, "verdicts" {state: n}, "worst", "drawings": [{drawing, verdict, coverage, failed, no_data, reason, warning, project_changes}], "left_out", "pass_means", "warning"}`

**Limits and versions.**
- A folder that is not there, or holds no .dwg: said, nothing opened.
- A drawing that will not open (newer version, damaged, a box AutoCAD showed): NOT RUN with AutoCAD's reason; the rest go on.
- The modeller's emergency stop (HERONSTOP): the rest are left out.
- The plug-in only guards it (padlocks, Keep or Discard); the work itself is done over COM.

**Live proof.** **PARTLY**: rows Y4 passed in AutoCAD 2027; the rest are NOT RUN (rows Y4, CK12).

### `autocad_check_standards`

**What it does.** Check the drawing's layers and objects against layer standards, or against a reference drawing.
Rules: a layer name pattern, required layers with colour and linetype, nothing on layer 0, ByLayer colours and linetypes, overlapping dimensions. A reference drawing (the office .dws, a template, any .dwg or .dxf): every layer, text style, dimension style and linetype it has must be in this drawing with the same values - layers by colour, linetype, lineweight and plot; text styles by font, big font, height, width and oblique angle; dimension styles and linetypes by name only.

**The problem it solves.**
- "does this drawing follow our layer standard" - before issuing it, with the findings worst first.
- "check this drawing against our office DWS" or "against the template S:\CAD\MEP.dwt" -> reference; the layers and styles that are missing or differ.
- "check the layers against our office layer standard" -> layer_standard='office'; "against this CSV" -> its path.
- After a batch of drawing, to catch objects left on the wrong layer.
- *Not for:* you want it put right rather than reported - autocad_remap_layers and autocad_tidy_entities do that, and autocad_import_from_drawing brings missing layers and styles in from the standard.
- *Not for:* the modeller's own check list is wanted - autocad_checklist.
- *Not for:* loading or showing the office layer standard - autocad_layer_standard.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. No padlock needed: it only reads the drawing. Heron must be pressed (connected).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. Ask Claude, for example: *"does this drawing follow our layer standard"*
3. Read the answer Claude gives back.

**What it needs from you.**
- Optional: `rules`, `rules_path`, `reference`, `layer_standard`, `flag_extra`, `max_entities`.

**The result to expect.**
- Claude reads the answer back to you in words; nothing in the drawing changes.
- Technical shape of the answer: `JSON: {"checked", "passed", "source", "pass_means", "summary" {rule: count}, "findings" [...], "truncated", "unknown_rules" [names], "dimensions_not_checked" {"count", "why"} (ordinate dimensions, for the overlap rule), "warning" and ...`

**Limits and versions.**
- Uses the plug-in for speed when it can (from plug-in 1.9.0); otherwise it does the same job over COM.

**Live proof.** **PARTLY**: rows U10, BI1, BI2, BI3, BI4, AG5, AT4, AT8 passed in AutoCAD 2027; the rest are NOT RUN (rows D31, U10, BI1, BI2, BI3, BI4, AG5, AT4, AT8, S2, CH4).

### `autocad_checklist`

**What it does.** Run the modeller's own check list on the drawing: PASS, FAIL, NO DATA or NOT RUN for each line.
The modeller says the checks in their own words ("nothing on layer 0", "every A1 title block filled in", "text 2.5, 3.5 or 5 only"); save them once as a named office list with each sentence mapped to a catalogue check, then run the list before every issue. 'before issue' ships ready to run. Each failed check names its objects, so autocad_show can put them on screen. Running changes nothing in the drawing.

**The problem it solves.**
- "check this drawing before I issue it" -> run 'before issue'.
- "save these as our sheet checks: nothing on 0, title blocks filled, text 2.5 or 3.5" -> save, then run.
- "on this job colours ByLayer is only low, and we don't check xrefs" -> project with changes [{id: bylayer_colour, severity: low}, {id: xrefs_found, on: false}].
- "which of my checks failed?" then autocad_show the handles.
- *Not for:* the run should be saved as Excel and HTML to send with the drawings - autocad_checklist_report.
- *Not for:* the layers should be put right, not reported - autocad_remap_layers / autocad_tidy_entities.
- *Not for:* a layer table standard with colours and linetypes per layer is wanted - autocad_check_standards takes that.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. No padlock needed: it only reads the drawing. Heron must be pressed (connected).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. Ask Claude, for example: *"check this drawing before I issue it"*
3. Read the answer Claude gives back.

**What it needs from you.**
- Optional: `action`, `name`, `checks`, `changes`, `folder`, `max_entities`.

**The result to expect.**
- Claude reads the answer back to you in words; nothing in the drawing changes.
- Technical shape of the answer: `JSON. save: {"saved", "checks", "ids", "where", ...}, with "warning" and "not_used" when a check had a name that is not read.`

**Limits and versions.**
- A check that is not in the catalogue, or is missing a parameter, is refused when saving, naming the line; nothing is saved.
- A project change that adds a check, or changes anything but severity, target or on, is refused naming the line; nothing is kept.
- A check that cannot be decided (no such title block, xrefs unreadable, only part of the objects read) is NO DATA with the reason, never a silent PASS.
- The plug-in only guards it (padlocks, Keep or Discard); the work itself is done over COM.

**Live proof.** **PARTLY**: rows O3, U1, U3 passed in AutoCAD 2027; the rest are NOT RUN (rows O3, U1, U3, AG9).

### `autocad_checklist_report`

**What it does.** Save a check list result as a new Excel workbook and HTML page next to the drawing.
The same run as autocad_checklist (office list plus this project's changes), saved as '<drawing> - checklist <list> - <date>.xlsx' and '.html' in the drawing's own folder, to send with the drawings or keep with an issue. An earlier report is never overwritten: the next one gets a number, ' (2)', ' (3)'. Writing files needs the Publish padlock; the drawing itself is not changed. The files say what PASS means: the checked value is met against the source named on the line.

**The problem it solves.**
- "save the check list results so I can send them with the drawings" -> report 'before issue'.
- "make an Excel of the checks for this issue".
- *Not for:* the modeller only wants to see the results in the chat - autocad_checklist(action='run') changes and writes nothing.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. Needs the **Changes** and **Publish** padlocks ON (Heron tab > Settings).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. In **Settings**, turn **Changes** and **Publish** ON (each asks first). They are all OFF when AutoCAD starts.
3. Ask Claude, for example: *"save the check list results so I can send them with the drawings"*
4. Read the first line of the answer, then ask for a preview to look at the result.

**What it needs from you.**
- Optional: `name`, `max_entities`.

**The result to expect.**
- One line first (DONE, NOTHING CHANGED, REFUSED or OUTCOME UNKNOWN), then what was made or changed.
- A save, an export, a command or AutoLISP cannot be tried with `dry_run`: a file written or a command run cannot be taken back.
- Technical shape of the answer: `JSON: {"saved" {"xlsx", "html"}, "verdict", "coverage", "pass_means", "checklist"}`

**Limits and versions.**
- An unsaved drawing has no folder: it says to save it first, and writes nothing.
- A file that appeared between choosing the name and writing it is never replaced: the call stops and says so.
- The plug-in only guards it (padlocks, Keep or Discard); the work itself is done over COM.

**Live proof.** **PARTLY**: rows U7 passed in AutoCAD 2027; the rest are NOT RUN (rows U6, U7).

### `autocad_drawing_report`

**What it does.** Everything a received drawing holds, in one read: units, layers, blocks, xrefs, styles, sheets and what is drawn.
The check before working on a consultant's or client's DWG: which units it is in, which layers are off, frozen or locked, which blocks and xrefs it carries, its text and dimension styles and linetypes, its sheets (layouts) with their paper, and how many of each kind of object are in model space (counted up to 50,000). Changes nothing.

**The problem it solves.**
- "what is in this drawing the consultant sent?"
- "audit this DWG before I start: units, layers, xrefs".
- "how many sheets does this drawing have and on what paper?"
- *Not for:* you need one list in detail - autocad_list_layers, autocad_list_blocks, autocad_list_styles or autocad_list_layouts.
- *Not for:* you are checking against a rules file - autocad_check_standards.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. No padlock needed: it only reads the drawing. Heron must be pressed (connected).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. Ask Claude, for example: *"what is in this drawing the consultant sent?"*
3. Read the answer Claude gives back.

**What it needs from you.**
- Optional: `count_objects`.

**The result to expect.**
- Claude reads the answer back to you in words; nothing in the drawing changes.
- Technical shape of the answer: `JSON: {"drawing": str, "path": str, "units": str, "layers": {"count": int, "names": [str], "off": [str], "frozen": [str], "locked": [str]}, "blocks": {"count": int, "names": [str]}, "xrefs": [{"name": str, "saved_path": str}] ...`

**Limits and versions.**
- Model space is counted up to 50,000 objects; past that the answer says so and gives the total.
- Uses the plug-in for speed when it can (from plug-in 1.8.0); otherwise it does the same job over COM.

**Live proof.** **PARTLY**: rows I2, AS10 passed in AutoCAD 2027; the rest are NOT RUN (rows I2, I8, AS10, AS11).

### `autocad_purge`

**What it does.** Remove unused blocks, layers, linetypes and styles from the drawing.
Purging only removes definitions nothing references, so it cannot delete visible geometry. It is the standard cleanup before issuing a drawing, and often shrinks the file substantially.

**The problem it solves.**
- "clean this drawing up before I send it".

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. Needs the **Changes** and **Admin** padlocks ON (Heron tab > Settings).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. In **Settings**, turn **Changes** and **Admin** ON (each asks first). They are all OFF when AutoCAD starts.
3. Ask Claude, for example: *"clean this drawing up before I send it"*
4. Read the first line of the answer, then ask for a preview to look at the result.

**What it needs from you.**
- Optional: `target`.

**The result to expect.**
- One line first (DONE, NOTHING CHANGED, REFUSED or OUTCOME UNKNOWN), then what was made or changed.
- A save, an export, a command or AutoLISP cannot be tried with `dry_run`: a file written or a command run cannot be taken back.
- Technical shape of the answer: `JSON: {"purged": str, "layers_before": int, "layers_after": int, "blocks_before": int, "blocks_after": int}`

**Limits and versions.**
- The plug-in only guards it (padlocks, Keep or Discard); the work itself is done over COM.

**Live proof.** **PARTLY**: rows BD2, S6 passed in AutoCAD 2027; the rest are NOT RUN (rows BD2, S6, CD4).

### `autocad_share_checklist`

**What it does.** Share a check list with the team: the office list into the office folder, or a project's changes into its folder.
office_list writes '<office folder>\<list>.json' (the office folder is set once per PC with autocad_checklist(action='office_folder')); every PC that points at that folder runs it from then on. project_changes writes '<the drawing's folder>\Heron check list changes.json', so everyone who opens a drawing from that folder runs the list with the same changes (severity, target, on/off only, as always); it wins over each PC's own.

**The problem it solves.**
- "put our 'before issue' list on the shared drive for everyone" -> office_list (set the office folder first).
- "everyone on this job skips the xref check" -> project_changes with changes [{id: xrefs_found, on: false}].
- After autocad_checklist(action='project') on this PC: "share these changes with the team" -> project_changes with no changes.
- *Not for:* the list is only for this PC - autocad_checklist(action='save').
- *Not for:* the run's results should be sent with the drawings - autocad_checklist_report.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. Needs the **Changes** and **Publish** padlocks ON (Heron tab > Settings).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. In **Settings**, turn **Changes** and **Publish** ON (each asks first). They are all OFF when AutoCAD starts.
3. Ask Claude, for example: *"put our 'before issue' list on the shared drive for everyone"*
4. Read the first line of the answer, then ask for a preview to look at the result.

**What it needs from you.**
- Needs `share`: 'office_list': put the check list 'name' in the office folder, for every PC. 'project_changes': put this project's changes to the list in the ...
- Optional: `name`, `checks`, `changes`, `replace`.

**The result to expect.**
- One line first (DONE, NOTHING CHANGED, REFUSED or OUTCOME UNKNOWN), then what was made or changed.
- A save, an export, a command or AutoLISP cannot be tried with `dry_run`: a file written or a command run cannot be taken back.
- Technical shape of the answer: `JSON: {"written", "file", "list", "checks" | "changes", "from", "replaced", "saved_by"}, or {"written": false, "said"} when the file already holds exactly this; with "warning" and "not_used" when a check had a name that is not read.`

**Limits and versions.**
- No office folder set, or it cannot be reached: refused; nothing written.
- A different file already there: refused naming who and when, unless replace=true.
- A wrong check or change is refused naming the line; nothing written.
- The plug-in only guards it (padlocks, Keep or Discard); the work itself is done over COM.

**Live proof.** **PARTLY**: rows AG13 passed in AutoCAD 2027; the rest are NOT RUN (rows AG9, AG13, AG14).
