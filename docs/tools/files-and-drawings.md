# Files and drawings

<!-- Made by tools/make_tool_catalogue.py from the live tool list. Do not edit by hand: run `python tools/make_tool_catalogue.py` instead. tests/test_tool_catalogue.py fails when this file is stale. -->

Open, create, save, export, switch drawing, read a file without AutoCAD.

[All tools](../TOOL-CATALOGUE.md) · [How Heron's tools work](../TOOL-CATALOGUE.md#how-herons-tools-work-the-same-for-every-tool) · [Buttons and padlocks](../guides/buttons-and-padlocks.md)

**On this page:** [`autocad_create_drawing`](#autocad_create_drawing) · [`autocad_etransmit`](#autocad_etransmit) · [`autocad_export`](#autocad_export) · [`autocad_list_drawings`](#autocad_list_drawings) · [`autocad_open_drawing`](#autocad_open_drawing) · [`autocad_read_file`](#autocad_read_file) · [`autocad_save_drawing`](#autocad_save_drawing) · [`autocad_switch_drawing`](#autocad_switch_drawing)

### `autocad_create_drawing`

**What it does.** Create a new drawing and make it active.
The new drawing becomes active immediately, so later drawing tools target it without an extra step.

**The problem it solves.**
- "start a new metric drawing" -> template="acadiso.dwt".
- *Not for:* a drawing is already open and you only want to draw in it; the drawing tools already target the active drawing.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. No padlock needed: it changes only what is on your screen, never the drawing. Heron must be pressed (connected).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. Ask Claude, for example: *"start a new metric drawing"*
3. Read the answer Claude gives back.

**What it needs from you.**
- Optional: `template`.

**The result to expect.**
- Claude reads the answer back to you in words; nothing in the drawing changes.
- Technical shape of the answer: `JSON: {"created": true, "name": str, "units": str, "template": str}`

**Limits and versions.**
- The plug-in only guards it (padlocks, Keep or Discard); the work itself is done over COM.

**Live proof.** **NOT RUN**: built and tested offline, never run in AutoCAD (rows BL5).

### `autocad_etransmit`

**What it does.** Pack this drawing with everything it needs - AutoCAD's eTransmit.
For issuing a drawing to a consultant: the saved drawing, its xrefs (nested ones too), raster images, PDF / DWF / DGN underlays, the font files its text styles use and the plot style tables its layouts use, all in one folder (or one .zip) beside the drawing, with a 'transmittal report.txt' listing what was packed and what was missing. Nothing is ever written over: an earlier pack of the same name gets ' (2)'. The drawing is packed as last saved, so an unsaved drawing is refused.

**The problem it solves.**
- "eTransmit this drawing to send to the consultant".
- "zip the drawing with its xrefs and fonts".
- "what files does this drawing need? Is anything missing?" — list_only=true.
- *Not for:* you want a PDF of the sheets - autocad_publish_pdf.
- *Not for:* you only want the xref tree and broken paths - autocad_xref_tree.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. Needs the **Changes** and **Publish** padlocks ON (Heron tab > Settings).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. In **Settings**, turn **Changes** and **Publish** ON (each asks first). They are all OFF when AutoCAD starts.
3. Ask Claude, for example: *"eTransmit this drawing to send to the consultant"*
4. Read the first line of the answer, then ask for a preview to look at the result.

**What it needs from you.**
- Optional: `as_zip`, `folder`, `name`, `list_only`.

**The result to expect.**
- One line first (DONE, NOTHING CHANGED, REFUSED or OUTCOME UNKNOWN), then what was made or changed.
- A save, an export, a command or AutoLISP cannot be tried with `dry_run`: a file written or a command run cannot be taken back.
- Technical shape of the answer: `JSON: {"pack": str, "packed": [{"kind", "name", "from", "to", "used_by"}], "missing": [{"kind", "name", "used_by"}], "clashes": [...], "system_fonts": [str], "written": [str], "paths": {"rewritten": bool, "drawings": [{"file", "changed" ...`

**Limits and versions.**
- An unsaved drawing, or one with unsaved changes, is refused: save it first.
- A folder that does not exist is refused before anything is written.
- Files not found are listed under 'missing', never guessed.
- The plug-in does part of the work (`list_dependencies`, `retarget_pack_paths`), in the plug-in since **1.9.0**. A plug-in that does not have it refuses it, and nothing is sent.

**Live proof.** **NOT RUN**: built and tested offline, never run in AutoCAD (rows AD10, AD11, AD14, AD15, CM8).

### `autocad_export`

**What it does.** Export the active drawing to DXF, PDF, DWF or another supported format.
The format comes from the file extension. DXF, WMF, SAT, BMP, EPS and STL are written by AutoCAD's exporter. PDF plots the active layout's extents, centred and scaled to fit the sheet, through the "DWG To PDF" plotter; DWF plots the same way through the "DWF6 ePlot" plotter (Output > Export DWF). The layout's own page setup is put back afterwards.

**The problem it solves.**
- "give me this drawing as a DXF" -> path ending in .dxf.
- "export a PDF of the current layout" -> path ending in .pdf.
- "PDF it on A1" -> path ending in .pdf, paper_size="A1".
- "the consultant wants a DWF of this sheet" -> path ending in .dwf, area="layout", scale="1:1".
- *Not for:* you want to save the .dwg itself (use autocad_save_drawing).

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. Needs the **Changes** and **Publish** padlocks ON (Heron tab > Settings).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. In **Settings**, turn **Changes** and **Publish** ON (each asks first). They are all OFF when AutoCAD starts.
3. Ask Claude, for example: *"give me this drawing as a DXF"*
4. Read the first line of the answer, then ask for a preview to look at the result.

**What it needs from you.**
- Needs `path`: Output file path including extension, e.g. 'D:\out\plan.dxf', 'D:\out\plan.pdf' or 'D:\out\plan.dwf'. The extension selects the format.
- Optional: `paper_size`, `area`, `corner1`, `corner2`, `view_name`, `scale`.

**The result to expect.**
- One line first (DONE, NOTHING CHANGED, REFUSED or OUTCOME UNKNOWN), then what was made or changed.
- A save, an export, a command or AutoLISP cannot be tried with `dry_run`: a file written or a command run cannot be taken back.
- Technical shape of the answer: `JSON: {"exported": true, "path": str, "format": str, "size_bytes": int} PDF adds "layout" (e.g. "Model"), "paper", the sheet used (e.g. "ISO full bleed A3 (420.00 x 297.00 MM)"), "area", and "view" / "scale" when those were given.`

**Limits and versions.**
- Verifies a new file actually appeared on disk afterwards, since AutoCAD's plotter can report success without writing anything — for example when the old PDF is open, and locked, in a viewer.
- An unknown paper_size lists the sizes the plotter does offer.
- The plug-in only guards it (padlocks, Keep or Discard); the work itself is done over COM.

**Live proof.** **NOT RUN**: built and tested offline, never run in AutoCAD (rows D19, D20, AF22, AQ10).

### `autocad_list_drawings`

**What it does.** List every drawing currently open in AutoCAD.
Use before autocad_switch_drawing when more than one file is open, so the target can be named exactly.

**The problem it solves.**
- "which drawings are open" before switching between them.
- A change was refused because the active drawing is not the one you meant.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. No padlock needed: it only reads the drawing. Heron must be pressed (connected).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. Ask Claude, for example: *"which drawings are open"*
3. Read the answer Claude gives back.

**What it needs from you.**
- Nothing: it takes no inputs.

**The result to expect.**
- Claude reads the answer back to you in words; nothing in the drawing changes.
- Technical shape of the answer: `JSON: {"count": int, "drawings": [{"index": int, "name": str, "path": str, "saved": bool, "active": bool}]}`

**Limits and versions.**
- The plug-in only guards it (padlocks, Keep or Discard); the work itself is done over COM.

**Live proof.** **NO ROW**: no row of the register names this tool, so nothing about it was checked in AutoCAD.

### `autocad_open_drawing`

**What it does.** Open an existing drawing file and make it active.

**The problem it solves.**
- "open the architectural background" so you can reference or copy from it.
- *Not for:* you only want its blocks or layers - autocad_import_from_drawing leaves the file closed.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. No padlock needed: it changes only what is on your screen, never the drawing. Heron must be pressed (connected).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. Ask Claude, for example: *"open the architectural background"*
3. Read the answer Claude gives back.

**What it needs from you.**
- Needs `path`: Full path to a .dwg or .dxf file, e.g. 'D:\Projects\Site\ground-floor.dwg'.
- Optional: `read_only`.

**The result to expect.**
- Claude reads the answer back to you in words; nothing in the drawing changes.
- Technical shape of the answer: `JSON: {"opened": true, "name": str, "path": str, "units": str, "read_only": bool, "model_space_entities": int, "ucs_advice": str (only when its UCS is not the world one), "checked": bool} # true: its units count as checked, draw at once;`

**Limits and versions.**
- Returns a path error naming the resolved path if the file does not exist, before AutoCAD is contacted at all.
- The plug-in only guards it (padlocks, Keep or Discard); the work itself is done over COM.

**Live proof.** **NOT RUN**: built and tested offline, never run in AutoCAD (rows CB3).

### `autocad_read_file`

**What it does.** Read a DXF or DWG file on disk without AutoCAD: layers, blocks and counts, text, attributes, extents.
Works with AutoCAD closed, and never changes the file. A DXF is read directly. A DWG (or a .dws standards file, or a .dwt template) is converted first, from a temporary copy, by the free ODA File Converter, when it is installed on this PC: Heron finds it, it never downloads it. Without it a DWG is refused, saying plainly that it needs AutoCAD (open it there) or the ODA converter, or a DXF of it. The answer is what was last saved: changes not yet saved in AutoCAD are not in the file.

**The problem it solves.**
- "what's in this DXF the contractor sent?" with AutoCAD closed -> the summary.
- "which layers does M-101.dwg use?" or "how many valves are in that file?" without opening it -> layers / blocks.
- "list the title block values of every drawing in this folder" -> attributes, one file at a time, block_name='TITLE*'.
- "find the text 'FCU-03' in the old DXF".
- *Not for:* the drawing is open in AutoCAD - autocad_list_layers, autocad_list_blocks, autocad_find_text and autocad_extract_attributes read it there, with the changes not yet saved.
- *Not for:* a whole folder should be checked against a check list - autocad_check_folder.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. No padlock needed, and it answers even with AutoCAD closed.

**How to use it.**
1. Nothing to prepare: AutoCAD may be closed. (With AutoCAD open, the drawing it names is the one Heron reads.)
2. Ask Claude, for example: *"what's in this DXF the contractor sent?"*
3. Read the answer Claude gives back.

**What it needs from you.**
- Needs `path`: The file's full path: a .dxf, or a .dwg / .dws / .dwt (those need the ODA File Converter).
- Optional: `what`, `layer`, `block_name`, `contains`, `max_items`, `output`.

**The result to expect.**
- Claude reads the answer back to you in words; nothing in the drawing changes.
- Technical shape of the answer: `JSON: {"file", "read_by", "note", ...}. summary: {"format", "units", "extents" {"min", "max", "from"}, "layers", "objects", "model_by_type", "text", "blocks", "most_placed_blocks", "layouts", "xrefs"};`

**Limits and versions.**
- A DWG with no ODA File Converter on this PC is refused with the three ways round it; nothing is downloaded.
- A damaged DXF is read in recover mode and the answer says so; the file is never changed.
- A file over 250 MB, a locked file or a missing one is refused, saying why.
- The plug-in only guards it (padlocks, Keep or Discard); the work itself is done over COM.

**Live proof.** **NOT RUN**: built and tested offline, never run in AutoCAD (rows AG1, AG2, AG4, AG15).

### `autocad_save_drawing`

**What it does.** Save the active drawing, optionally to a new path.

**The problem it solves.**
- The work is finished and checked. It needs the Publish padlock, because it writes a file.
- *Not for:* you are mid-job - leave it unsaved so one Ctrl+Z still gets you out.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. Needs the **Changes** and **Publish** padlocks ON (Heron tab > Settings).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. In **Settings**, turn **Changes** and **Publish** ON (each asks first). They are all OFF when AutoCAD starts.
3. Ask Claude, for example: *"Save the active drawing, optionally to a new path."*
4. Read the first line of the answer, then ask for a preview to look at the result.

**What it needs from you.**
- Optional: `path`.

**The result to expect.**
- One line first (DONE, NOTHING CHANGED, REFUSED or OUTCOME UNKNOWN), then what was made or changed.
- A save, an export, a command or AutoLISP cannot be tried with `dry_run`: a file written or a command run cannot be taken back.
- Technical shape of the answer: `JSON: {"saved": true, "path": str}`

**Limits and versions.**
- A never-saved drawing with no path given returns an error asking for one, rather than triggering AutoCAD's blocking Save As dialog.
- The plug-in only guards it (padlocks, Keep or Discard); the work itself is done over COM.

**Live proof.** **PARTLY**: rows D30, BQ4 passed in AutoCAD 2027; the rest are NOT RUN (rows D30, T5, X26, BQ4).

### `autocad_switch_drawing`

**What it does.** Make a different open drawing the active one.
All other tools act on the active drawing, so switch before working on a second file. It does not read the drawing's units: call autocad_status after it, before the first change.

**The problem it solves.**
- You have the wrong drawing active. Call autocad_status afterwards: the gate checks the units of the drawing it is about to change.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. No padlock needed: it changes only what is on your screen, never the drawing. Heron must be pressed (connected).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. Ask Claude, for example: *"Make a different open drawing the active one."*
3. Read the answer Claude gives back.

**What it needs from you.**
- Needs `name`: File name of an already-open drawing, e.g. 'site-plan.dwg'. Matching is case-insensitive and the .dwg suffix is optional.

**The result to expect.**
- Claude reads the answer back to you in words; nothing in the drawing changes.
- Technical shape of the answer: `JSON: {"active_drawing": str, "path": str}`

**Limits and versions.**
- Lists the drawings that are actually open if the name does not match.
- The plug-in only guards it (padlocks, Keep or Discard); the work itself is done over COM.

**Live proof.** **NOT RUN**: built and tested offline, never run in AutoCAD (rows RV3).
