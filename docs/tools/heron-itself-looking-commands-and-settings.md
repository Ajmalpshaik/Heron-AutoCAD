# Heron itself, looking, commands and settings

<!-- Made by tools/make_tool_catalogue.py from the live tool list. Do not edit by hand: run `python tools/make_tool_catalogue.py` instead. tests/test_tool_catalogue.py fails when this file is stale. -->

The connection, what Heron did, undo, saved commands, looking at the drawing, and the Admin tools (commands, AutoLISP, system variables).

[All tools](../TOOL-CATALOGUE.md) · [How Heron's tools work](../TOOL-CATALOGUE.md#how-herons-tools-work-the-same-for-every-tool) · [Buttons and padlocks](../guides/buttons-and-padlocks.md)

**On this page:** [`autocad_activity`](#autocad_activity) · [`autocad_companion`](#autocad_companion) · [`autocad_gaps`](#autocad_gaps) · [`autocad_get_selection`](#autocad_get_selection) · [`autocad_get_variable`](#autocad_get_variable) · [`autocad_play_steps`](#autocad_play_steps) · [`autocad_preview`](#autocad_preview) · [`autocad_project_notes`](#autocad_project_notes) · [`autocad_regen`](#autocad_regen) · [`autocad_run_lisp`](#autocad_run_lisp) · [`autocad_saved_command`](#autocad_saved_command) · [`autocad_send_command`](#autocad_send_command) · [`autocad_sequence`](#autocad_sequence) · [`autocad_set_variable`](#autocad_set_variable) · [`autocad_show`](#autocad_show) · [`autocad_status`](#autocad_status) · [`autocad_tiled_viewports`](#autocad_tiled_viewports) · [`autocad_undo_last`](#autocad_undo_last) · [`autocad_use_autocad`](#autocad_use_autocad) · [`autocad_why`](#autocad_why) · [`autocad_zoom`](#autocad_zoom)

### `autocad_activity`

**What it does.** List what Heron did in this chat, newest first: each change, its drawing and what it made.
Each entry: when, the tool, what it was, the drawing, the outcome (done, discarded, failed, refused), the handles it created (at most 200 of a job; "created_count" says how many, and older jobs of a long list say only that) and what the plug-in counted (added, modified, erased). Reads are left out. Pass handles to autocad_show to put a job's objects on screen. Says also whether Heron's last change can still be undone with autocad_undo_last, and if not, why.

**The problem it solves.**
- "what have you done so far?" or "what did that last step make?"
- "show me what you drew ten minutes ago" -> then autocad_show its created handles.
- *Not for:* the modeller wants AutoCAD's own undo history - that is AutoCAD's UNDO list, which includes their own work.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. No padlock needed: it only reads the drawing. Heron must be pressed (connected).
On the Heron tab: **Heron tab > Heron > Heron palette > Activity** lists the same changes, newest first, with Select, Zoom and Undo where they can act.

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. Ask Claude, for example: *"what have you done so far?"*
3. Read the answer Claude gives back.

**What it needs from you.**
- Optional: `limit`.

**The result to expect.**
- Claude reads the answer back to you in words; nothing in the drawing changes.
- Technical shape of the answer: `JSON: {"jobs": [...], "undo_last": {"possible": bool, "what": str, "why": str (only when it is not possible)}}`

**Limits and versions.**
- The plug-in only guards it (padlocks, Keep or Discard); the work itself is done over COM.

**Live proof.** **PARTLY**: rows BQ6 passed in AutoCAD 2027; the rest are NOT RUN (rows AX4, BO13, BQ6, CK1).

### `autocad_companion`

**What it does.** Open the Heron Companion page: this chat's drawing, view, selection and activity in a browser beside AutoCAD.
The page is one HTML file on this PC (one per chat). This call reads the drawing, its units, the layout, the view and the selection, and puts them on it; after that the page's activity list is rewritten after every Heron job in this chat, and the page reloads itself every few seconds. It runs no script, opens no port and sends nothing to AutoCAD. Call again to read the view and selection afresh.

**The problem it solves.**
- "show me what you are doing in a window beside AutoCAD".
- "open the companion page" or "refresh the companion page".
- *Not for:* the modeller wants the list in the chat - autocad_activity answers there.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. No padlock needed: it only reads the drawing. Heron must be pressed (connected).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. Ask Claude, for example: *"show me what you are doing in a window beside AutoCAD"*
3. Read the answer Claude gives back.

**What it needs from you.**
- Optional: `stop`.

**The result to expect.**
- Claude reads the answer back to you in words; nothing in the drawing changes.
- Technical shape of the answer: `JSON: {"page": path, "open": file URL, "updates": ..., "snapshot": {...}}`

**Limits and versions.**
- The plug-in only guards it (padlocks, Keep or Discard); the work itself is done over COM.

**Live proof.** **PASS** in AutoCAD 2027 (rows Y6).

### `autocad_gaps`

**What it does.** Sum up Heron's own log of recent days: what ran, what failed and why, what was slow.
Works with AutoCAD closed. Reads Heron's audit log on this PC (one line per call, every chat): calls per tool, how many failed or were refused, the failures grouped by their plain reason with what to do (a padlock off, Heron not pressed, AutoCAD busy, an old plug-in, something not found, broken AutoLISP, a wrong value, no ODA File Converter), and the slowest jobs. Drawings appear by file name only; the log holds no drawing contents, so neither does this.

**The problem it solves.**
- "what went wrong this week?" / "what keeps failing?" / "which jobs were slow?"
- "how many times was Heron refused today?" - pass days=1.
- Before reporting a problem, to see how often it happens.
- *Not for:* the modeller wants what Heron did in this chat - that is autocad_activity. For one job that cannot run now, use autocad_why.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. No padlock needed, and it answers even with AutoCAD closed.

**How to use it.**
1. Nothing to prepare: AutoCAD may be closed. (With AutoCAD open, the drawing it names is the one Heron reads.)
2. Ask Claude, for example: *"what went wrong this week?"*
3. Read the answer Claude gives back.

**What it needs from you.**
- Optional: `days`.

**The result to expect.**
- Claude reads the answer back to you in words; nothing in the drawing changes.
- Technical shape of the answer: `JSON: {"days", "calls", "chats", "outcomes", "by_tool": [...], "failures": [{"reason", "says", "what_to_do", "count", "tools"}], "slowest": [{"tool", "seconds", "outcome", "drawing", "at"}], "log"}`

**Limits and versions.**
- The plug-in only guards it (padlocks, Keep or Discard); the work itself is done over COM.

**Live proof.** **PARTLY**: rows AX7, CB5 passed in AutoCAD 2027; the rest are NOT RUN (rows W2, W5, W6, AX7, CB5).

### `autocad_get_selection`

**What it does.** Read whatever the user currently has selected in AutoCAD.
This is how a request like "move what I've selected" or "what did I just pick?" gets grounded: the user selects in AutoCAD, then this returns the handles to act on. The selection must be made BEFORE any command runs — AutoCAD clears it once a command starts. If it comes back empty, ask the user to select the objects and try again.

**The problem it solves.**
- "change the colour of what I've selected".
- *Not for:* you can identify the entities by filter instead (use autocad_list_entities).

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. No padlock needed: it only reads the drawing. Heron must be pressed (connected).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. Ask Claude, for example: *"change the colour of what I've selected"*
3. Read the answer Claude gives back.

**What it needs from you.**
- Optional: `include_geometry`, `limit`.

**The result to expect.**
- Claude reads the answer back to you in words; nothing in the drawing changes.
- Technical shape of the answer: `JSON: {"count": int, "truncated": bool, "handles": [str], "entities": [{...}]} A count of 0 means nothing is selected. When the entities do not all fit in one answer, "entities" stops early and "size_note" says so;`

**Limits and versions.**
- The plug-in only guards it (padlocks, Keep or Discard); the work itself is done over COM.

**Live proof.** **PASS** in AutoCAD 2027 (rows BV2).

### `autocad_get_variable`

**What it does.** Read one AutoCAD system variable.
System variables carry drawing settings no other tool exposes — dimension scale, text size, point display mode, linetype scale and so on.

**The problem it solves.**
- "what is DIMSCALE set to" - or checking that a setting really landed.
- *Not for:* you want the usual drawing settings - autocad_status and autocad_drawing_setup report them together.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. No padlock needed: it only reads the drawing. Heron must be pressed (connected).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. Ask Claude, for example: *"what is DIMSCALE set to"*
3. Read the answer Claude gives back.

**What it needs from you.**
- Needs `name`: System variable name, e.g. 'INSUNITS', 'CLAYER', 'DIMSCALE', 'LTSCALE', 'EXTMIN', 'TEXTSIZE', 'OSMODE', 'PDMODE'.

**The result to expect.**
- Claude reads the answer back to you in words; nothing in the drawing changes.
- Technical shape of the answer: `JSON: {"name": str, "value": str | float | int | list[float]}`

**Limits and versions.**
- The plug-in only guards it (padlocks, Keep or Discard); the work itself is done over COM.

**Live proof.** **PASS** in AutoCAD 2027 (rows A31, Q4, BL3).

### `autocad_play_steps`

**What it does.** Play a prepared job from a file: hundreds of steps, each a real Heron call, checked before the first.
Every step is checked first with nothing sent: unknown tools, unknown, missing or wrong parameters, AutoLISP that does not close its brackets. Then each step runs as a call of its own, with the padlock its own tool needs (Changes, Publish, Admin), as if the chat had called it. It stops at the first error, refusal, unknown outcome, or answer that is not what the step's 'expect' says, and tells which steps ran.

**The problem it solves.**
- "play the prepared job in this folder" / "run my 146 steps from the file".
- "check this steps file before we draw it" - dry_run=true, AutoCAD may be closed.
- A job stopped half-way and must go on from step 58 - start_at=58.
- *Not for:* the steps are few and only draw or change (autocad_sequence: one call, no file), or it is one big batch of geometry (autocad_batch_draw).

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. Needs the **Changes** padlock ON (Heron tab > Settings > Changes).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. In **Settings**, turn **Changes** ON (each asks first). They are all OFF when AutoCAD starts.
3. Ask Claude, for example: *"play the prepared job in this folder"*
4. Read the first line of the answer, then ask for a preview to look at the result.

**What it needs from you.**
- Needs `path`: Full path of the job: a .json file, or a folder whose own .json files are played in number order (2-doors before 10-walls).
- Optional: `start_at`, `max_seconds`, `full_answers`.

**The result to expect.**
- One line first (DONE, NOTHING CHANGED, REFUSED or OUTCOME UNKNOWN), then what was made or changed.
- There is no single undo: each step is a call of its own, with its own padlock. `dry_run=true` checks the file and sends nothing to AutoCAD.
- Technical shape of the answer: `JSON: { "status": "finished" | "paused" | "stopped" | "checked", "steps_in_job": int, "ran": {"first", "last", "count"} | null, "next_step": int, "go_on": "what to call next", "stopped_at": {"step", "name", "tool", "why", "did_its_work" ...`

**Limits and versions.**
- Steps that cannot run as written: all named together, none sent.
- A job already played in this drawing, or in one of another name, is not played again unless start_at says so.
- A step whose outcome is not known is never sent again by itself: look at the drawing first.
- The plug-in only guards it (padlocks, Keep or Discard); the work itself is done over COM.

**Live proof.** **PASS** in AutoCAD 2027 (rows CC1).

### `autocad_preview`

**What it does.** See the drawing: plot it to a PNG and return the picture.
Use after drawing something, to check it looks right before reporting it done. Plots through AutoCAD's own PNG plotter, so it shows what a plot would show; the page setup is put back afterwards and nothing is drawn. One picture has a fixed number of pixels (about 1600 across), so a whole A1 sheet at 1:1 gets about half a millimetre a pixel: 2.5 mm text and thin lines do not show, though the heavy frame does (issue #41). The answer says the area plotted and the smallest text that reads (`smallest_clear_text`);

**The problem it solves.**
- You have drawn something and want to see it before saying it is done. Drafting rule: look at the picture, then fix it.
- Checking crossings, overlaps, text on lines, crowding.
- "check the whole sheet": `detail=2` for an A1 or A0, so the text can be read.
- A sheet is on screen but the model is to be checked: layout='Model' (or a sheet's name to see that sheet).
- *Not for:* a PDF to keep or send is wanted: autocad_export.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. No padlock needed: it only reads the drawing. Heron must be pressed (connected).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. Ask Claude, for example: *"check the whole sheet"*
3. Read the answer Claude gives back.

**What it needs from you.**
- Optional: `area`, `corner1`, `corner2`, `width_px`, `detail`, `layout`.

**The result to expect.**
- Claude reads the answer back to you in words; nothing in the drawing changes.
- Technical shape of the answer: `The PNG image (then one per close-up, top left first), then JSON: {"area", "layout", "layout_switched", "view_note", "window_warning", "size", "pixels", "plotted": {"min", "max", "width", "height"}, "smallest_clear_text", "detail" ...`

**Limits and versions.**
- A model-space window while the UCS is not World, or the view is twisted, is refused before anything changes, naming the fix (autocad_set_ucs mode='world', PLAN World, or area='view'): a preview cannot put either back without a command.
- A view AutoCAD will not turn to plan for the picture is put back and the window refused; a picture of an unknown place is never given.
- Anything of the view that would not go back is in "warning".
- Uses the plug-in for speed when it can (from plug-in 1.9.0); otherwise it does the same job over COM.

**Live proof.** **PARTLY**: rows A13, A31, E34, J6, AF22, AF24, BD3, AM1, AM2, AM4, AM5, AM6, AM7, AM8, AM9, AH1, AR1, BL6, BL7, BO1, BR1, BR2, BR3, BR7, BR8, BR9, CK18 passed in AutoCAD 2027; the rest are NOT RUN (rows A13, A31, D31, E34, F20, J6, M6, AF22, AF24, BD3, AM1, AM2, AM4, AM5, AM6, AM7, AM8, AM9, AH1, AR1, BL6, BL7, BO1, BR1, BR2, BR3, BR7, BR8, BR9, CK18).

### `autocad_project_notes`

**What it does.** Keep the modeller's answers for this project, so the next chat does not ask again.
A project is the folder the drawing is saved in: every drawing in that folder shares the notes, and another folder never sees them. autocad_status hands the notes to every chat. Keep ONLY what the modeller said: never a value you guessed or worked out. The notes are Heron's own file on this PC; nothing is written into the drawing.

**The problem it solves.**
- The modeller answers "the scale is 1:50 for this job" -> keep scale = 1:50.
- "we use the client's layer standard here" -> keep layer_standard.
- "what do you remember about this project?" -> list.
- *Not for:* the value is your own estimate - ask the modeller first.
- *Not for:* the answer belongs in the drawing (title block text) - autocad_set_attributes writes that.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. No padlock needed: it only reads the drawing. Heron must be pressed (connected).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. Ask Claude, for example: *"the scale is 1:50 for this job"*
3. Read the answer Claude gives back.

**What it needs from you.**
- Optional: `action`, `name`, `value`, `said`.

**The result to expect.**
- Claude reads the answer back to you in words; nothing in the drawing changes.
- Technical shape of the answer: `JSON: {"project": str, "notes": {name: {"value", "said", "at"}}}`

**Limits and versions.**
- An unsaved drawing has no project yet: it says to save it first, and keeps nothing.
- The plug-in only guards it (padlocks, Keep or Discard); the work itself is done over COM.

**Live proof.** **NO ROW**: no row of the register names this tool, so nothing about it was checked in AutoCAD.

### `autocad_regen`

**What it does.** Regenerate the drawing display.
Worth calling after bulk edits, or when the screen no longer matches the data — new hatches, changed linetype scales and edited text sometimes need a regen to redraw correctly.

**The problem it solves.**
- The screen looks wrong after a settings change - linetypes not showing their pattern, text the wrong size.
- After autocad_drawing_setup changes LTSCALE.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. No padlock needed: it changes only what is on your screen, never the drawing. Heron must be pressed (connected).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. Ask Claude, for example: *"Regenerate the drawing display."*
3. Read the answer Claude gives back.

**What it needs from you.**
- Optional: `scope`.

**The result to expect.**
- Claude reads the answer back to you in words; nothing in the drawing changes.
- Technical shape of the answer: `JSON: {"regenerated": str}`

**Limits and versions.**
- The plug-in only guards it (padlocks, Keep or Discard); the work itself is done over COM.

**Live proof.** **NO ROW**: no row of the register names this tool, so nothing about it was checked in AutoCAD.

### `autocad_run_lisp`

**What it does.** Evaluate AutoLISP and return the value of its last form.
Unlike autocad_send_command, this gets a value back. AutoCAD's COM interface has no LISP eval, so the expression's result is stashed in the USERS1 system variable and read from there — which means the result comes back as text, and is capped at what that variable holds (a few hundred characters). Return an aggregate rather than a full list when the data is large.

**The problem it solves.**
- "what's the current dimension scale?" -> '(getvar "DIMSCALE")'.
- "how many entities are on layer X?" -> '(sslength (ssget "_X" (list (cons 8 "X"))))'.
- Loading a routine of several defuns and calling it — send them together; they are cut between the defuns.
- *Not for:* a typed tool covers it — those return structured data instead of a string.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. Needs the **Changes** and **Admin** padlocks ON (Heron tab > Settings).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. In **Settings**, turn **Changes** and **Admin** ON (each asks first). They are all OFF when AutoCAD starts.
3. Ask Claude, for example: *"what's the current dimension scale?"*
4. Read the first line of the answer, then ask for a preview to look at the result.

**What it needs from you.**
- Needs `expression`: AutoLISP to evaluate, e.g. '(getvar "DIMSCALE")' or '(length (vlax-safearray->list (vla-get-coordinates obj)))'.
- Optional: `expect_box`, `press`, `wait_for_modeller`.

**The result to expect.**
- One line first (DONE, NOTHING CHANGED, REFUSED or OUTCOME UNKNOWN), then what was made or changed.
- A save, an export, a command or AutoLISP cannot be tried with `dry_run`: a file written or a command run cannot be taken back.
- Technical shape of the answer: `JSON: {"expression": str, "result": str, "timed_out": bool, "lisp_error": str (only when the code raised a LISP error), "cancelled_command": str (only when one was left open), "note": str, "chunks": int and "chunks_finished": int (only ...`

**Limits and versions.**
- A LISP error is answered at once: "lisp_error" holds AutoCAD's own message, "result" is null and the note names the piece that stopped (#157). The pieces after it are not sent.
- Reports timed_out=true if AutoCAD never wrote a result, which usually means the expression is waiting for input or still running.
- Unbalanced parentheses or quotes, or text outside a ( ... ) form, are rejected before anything is sent, since AutoCAD would otherwise sit waiting for the closing bracket.
- Uses the plug-in for speed when it can; otherwise it does the same job over COM.

**Live proof.** **PARTLY**: rows D30, F23, J1, J4, J7, V1, V7, Z2, Z8, AF23, AW1, AW3, AW4, AW5, AW6, AW8, AW14, S10, BL5, BQ6, BQ7, BQ8, CB5 passed in AutoCAD 2027; the rest are NOT RUN (rows D30, F23, J1, J4, J7, Q2, R7, V1, V7, Z2, Z8, AF23, AW1, AW3, AW4, AW5, AW6, AW8, AW14, S10, BA3, BL5, BL8, BQ1, BQ6, BQ7, BQ8, BS10, CB5, CD1, CD6, CK9).

### `autocad_saved_command`

**What it does.** Save a job that worked as a named command with inputs, and run it again the same way.
Once a job is right ("a pipe support at this size"), save its steps with the values that change as {{inputs}}. Running it fills the inputs and runs the same steps through the gate, padlocks and Keep or Discard, exactly as autocad_sequence would: nothing is planned again, so it comes out the same each time. Saved on this PC, never in the drawing. Like a sequence, it holds the Changes padlock only.

**The problem it solves.**
- "save that as 'pipe support' so I can do it again with another size".
- "do the pipe support again, 150 diameter" -> run with inputs.
- "what commands have we saved?" -> list.
- *Not for:* the job is new - work it out with the tools first, then save it.
- *Not for:* a step saves, exports or runs a command - those are refused, call them on their own.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. Needs the **Changes** padlock ON (Heron tab > Settings > Changes).
On the Heron tab: **Heron tab > Heron > Heron palette > Saved commands** lists the commands saved with this tool.

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. In **Settings**, turn **Changes** ON (each asks first). They are all OFF when AutoCAD starts.
3. Ask Claude, for example: *"save that as 'pipe support' so I can do it again with another size"*
4. Read the first line of the answer, then ask for a preview to look at the result.

**What it needs from you.**
- Optional: `action`, `name`, `steps`, `inputs`, `description`.

**The result to expect.**
- One line first (DONE, NOTHING CHANGED, REFUSED or OUTCOME UNKNOWN), then what was made or changed.
- Each step that ran is an undo step of its own. `dry_run=true` checks every step and runs none; with *save* or *delete* it says what would change and changes nothing.
- Technical shape of the answer: `JSON. run: the sequence's own report, plus "command" and "inputs". "warning" and "not_used" name what the command was given and does not use.`

**Limits and versions.**
- A step a sequence would refuse, an input used but not declared (or declared but not used), or an input without an example is refused when saving; nothing is saved.
- Running with an unknown or missing input names it; nothing is run.
- The plug-in only guards it (padlocks, Keep or Discard); the work itself is done over COM.

**Live proof.** **PARTLY**: rows BG4, CG2 passed in AutoCAD 2027; the rest are NOT RUN (rows T3, BG4, CG2).

### `autocad_send_command`

**What it does.** Run any AutoCAD command by sending it to the command line.
This is the escape hatch for anything the typed tools do not cover — BOUNDARY, MEASUREGEOM, custom LISP commands, third-party add-in commands. TRIM, EXTEND, FILLET, CHAMFER, BREAK, JOIN and STRETCH have their own tools. The command runs as if the user typed it, so it needs every argument the interactive command would ask for, separated by \n. A command left waiting for input is ended with Esc after a few seconds, and the answer names it (D-210). One that is still working is left to finish.

**The problem it solves.**
- Running a custom LISP command the office has loaded.
- A command asks a question in a box and the modeller has said the answer - expect_box='Purge - Confirm Purge', press='Yes'.
- *Not for:* a view is to be saved or shown again — never type -VIEW: autocad_save_view and autocad_zoom(mode='view') do it.
- *Not for:* a typed tool exists — autocad_draw_circle beats sending '_CIRCLE', and autocad_fillet_chamfer, autocad_trim_extend and autocad_join_curves beat typing FILLET, TRIM or JOIN.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. Needs the **Changes** and **Admin** padlocks ON (Heron tab > Settings).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. In **Settings**, turn **Changes** and **Admin** ON (each asks first). They are all OFF when AutoCAD starts.
3. Ask Claude, for example: *"Run any AutoCAD command by sending it to the command line."*
4. Read the first line of the answer, then ask for a preview to look at the result.

**What it needs from you.**
- Needs `command`: The command string, exactly as typed at AutoCAD's command line. Use \n for Enter between arguments, e.g. '_CIRCLE\n0,0\n50\n'.
- Optional: `suppress_dialogs`, `expect_box`, `press`, `wait_for_modeller`.

**The result to expect.**
- One line first (DONE, NOTHING CHANGED, REFUSED or OUTCOME UNKNOWN), then what was made or changed.
- A save, an export, a command or AutoLISP cannot be tried with `dry_run`: a file written or a command run cannot be taken back.
- Technical shape of the answer: `JSON: {"sent": str, "completed": bool, "command_active": bool, "cancelled_command": str (only when one was left waiting), "note": str} "completed" is false when the command string was incomplete: Heron ended the command, and ...`

**Limits and versions.**
- Refuses commands known to open a modal dialog and names the command-line alternative, since a dialog would hang the connection.
- expect_box without press (or the reverse), or a plug-in older than 1.7.0, is refused before anything is sent.
- Uses the plug-in for speed when it can; otherwise it does the same job over COM.

**Live proof.** **PARTLY**: rows J7, V1, V4, V7 passed in AutoCAD 2027; the rest are NOT RUN (rows J7, N4, V1, V4, V7, Z1, RV1, BA4).

### `autocad_sequence`

**What it does.** Run several AutoCAD tools in one call, in order, checked before any of them starts.
This is AutoLISP's ``progn``: the steps that only make sense together, sent together. A whole sheet in one call — layout, page setup, title block, viewport — or a whole import clean-up — remap the layers, tidy the overrides, flatten, check the standard. Every step's arguments are validated against that tool's own schema first, so a sequence with a mistake in step four changes nothing at all. Each step that runs keeps its own undo step; with the Ask to Keep padlock on, Discard backs out the whole call.

**The problem it solves.**
- "set up sheet E-101 on A1 with our title block and the ground floor at 1:100" — four steps, one call.
- "make this IFC a shop drawing" — remap the layers, tidy the overrides, flatten to zero, then check the standard.
- The drawing must not be left half-changed if an argument is wrong.
- Eight dimension runs or a dozen batches in one go — quiet=true, so the answer is counts and handles, not every point.
- *Not for:* you are drawing hundreds of entities (autocad_batch_draw is far faster), or you need a save, an export, a command or AutoLISP — those are refused here by design.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. Needs the **Changes** padlock ON (Heron tab > Settings > Changes).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. In **Settings**, turn **Changes** ON (each asks first). They are all OFF when AutoCAD starts.
3. Ask Claude, for example: *"set up sheet E-101 on A1 with our title block and the ground floor at 1:100"*
4. Read the first line of the answer, then ask for a preview to look at the result.

**What it needs from you.**
- Needs `steps`: The steps, in order. Each is an object: {"tool": "autocad_create_layout", "args": {"name": "E-101", "paper_size": "A1"}, "label": "make the sheet"} ...
- Optional: `stop_on_error`, `quiet`.

**The result to expect.**
- One line first (DONE, NOTHING CHANGED, REFUSED or OUTCOME UNKNOWN), then what was made or changed.
- Each step that ran is an undo step of its own. `dry_run=true` checks every step and runs none.
- Technical shape of the answer: `JSON: { "ran": int, "failed": int, "skipped": int, "dry_run": bool, "steps": [{"index", "tool", "label", "level", "ok", "why" (a step that did not finish, or only looked), "result": {...} | str, "skipped": bool}] } Each step's "result" is ...`

**Limits and versions.**
- An unknown tool, a Publish or Admin step, a nested sequence, or arguments a tool would reject: all are reported with the step number before anything runs.
- A step that fails while running is reported with its own error text; the steps after it are marked skipped unless stop_on_error=false.
- The plug-in only guards it (padlocks, Keep or Discard); the work itself is done over COM.

**Live proof.** **PARTLY**: rows D27, D28, D29, D30, F23, Z5, AJ8, RV3, BP3, CC8, CG1, CK13 passed in AutoCAD 2027; the rest are NOT RUN (rows D27, D28, D29, D30, F23, N7, X24, Z5, AJ8, AX5, AZ1, AZ5, RV3, BG1, BP3, CC8, CG1, CK13, CM10).

### `autocad_set_variable`

**What it does.** Set one AutoCAD system variable on the active drawing.

**The problem it solves.**
- A variable is needed that autocad_drawing_setup does not cover. It needs the Admin padlock, because it can set anything.
- *Not for:* autocad_drawing_setup can do it - that needs only Changes, and it works from a fixed list. That includes LAYOUTCREATEVIEWPORT (new_layout_viewport), DIMSCALE, LTSCALE, OSMODE, PDMODE, ATTDIA and the units.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. Needs the **Changes** and **Admin** padlocks ON (Heron tab > Settings).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. In **Settings**, turn **Changes** and **Admin** ON (each asks first). They are all OFF when AutoCAD starts.
3. Ask Claude, for example: *"Set one AutoCAD system variable on the active drawing."*
4. Read the first line of the answer, then ask for a preview to look at the result.

**What it needs from you.**
- Needs `name`: System variable name, e.g. 'DIMSCALE'.
- Needs `value`: New value: a number (0, 50, 0.25) or text. Numeric variables also accept '50' or '0.25'; string variables take the text directly; a point takes 'x,y'.

**The result to expect.**
- One line first (DONE, NOTHING CHANGED, REFUSED or OUTCOME UNKNOWN), then what was made or changed.
- A save, an export, a command or AutoLISP cannot be tried with `dry_run`: a file written or a command run cannot be taken back.
- Technical shape of the answer: `JSON: {"name": str, "previous": Any, "value": Any, "before_after": [{variable, property, from, to}] (empty when it already had that value)}`

**Limits and versions.**
- Returns a type error rather than a COM failure when a numeric variable is given non-numeric text.
- A point variable (LIMMAX, UCSORG) takes "x,y" or "x,y,z"; the wrong count of numbers is refused before anything is written.
- The plug-in only guards it (padlocks, Keep or Discard); the work itself is done over COM.

**Live proof.** **PASS** in AutoCAD 2027 (rows T6, S5, BL3, BO2, CK8).

### `autocad_show`

**What it does.** Put objects, or a sheet tab, in front of the modeller.
The answer to "which ones?" given in the drawing, not as a list of handles. The objects are left selected (grips on), so the modeller can look at them, move them or press Delete themselves. `layout` opens a sheet's tab, or Model, by its name and leaves it on screen. Changes nothing drawn and needs no padlock, only the connection.

**The problem it solves.**
- "show me the blocks with no tag" - find them, then show their handles.
- "where are the duplicates?" or "which lines are on layer 0?" after a query tool found them.
- "show only the sprinkler pipes for now" -> isolate=true; "bring everything back" -> end_isolation=true.
- "show me sheet E-104", "switch to another sheet tab" or "go back to the Model tab" -> layout='E-104' or layout='Model'.
- *Not for:* the whole drawing or a window should fit the screen - autocad_zoom.
- *Not for:* the objects should be changed - use the editing tool; this only shows them.
- *Not for:* only a picture of another tab is wanted - autocad_preview(layout=...), which puts the first tab back.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. No padlock needed: it changes only what is on your screen, never the drawing. Heron must be pressed (connected).
On the Heron tab: **Heron tab > Heron > Heron palette > Activity**: Select and Zoom beside a change do the same for that change.

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. Ask Claude, for example: *"show me the blocks with no tag"*
3. Read the answer Claude gives back.

**What it needs from you.**
- Optional: `handles`, `isolate`, `end_isolation`, `layout`.

**The result to expect.**
- Claude reads the answer back to you in words; nothing in the drawing changes.
- Technical shape of the answer: `JSON: {"shown": int, "isolated": bool, "not_found": [str], "not_selectable": [{"handle": str, "reason": str}]} or {"isolation_ended": true}.`

**Limits and versions.**
- A tab name that is not there is refused with the tabs there are.
- Handles that are not in the drawing come back in not_found; the rest are still shown.
- Handles need Heron's plug-in in AutoCAD (it does the selecting).
- The plug-in does part of the work (`show`), in the plug-in since **1.8.0**. A plug-in that does not have it refuses it, and nothing is sent.

**Live proof.** **PASS** in AutoCAD 2027 (rows M1, O3, AZ6, AD1, BR6).

### `autocad_status`

**What it does.** Check the AutoCAD connection and report what is currently open.
Call this first in any AutoCAD session. It confirms the COM link works and returns the drawing's units, current layer and entity counts that later calls depend on — in particular, coordinates passed to the drawing tools are in the drawing's own units, which this reports.

**The problem it solves.**
- Starting work, to confirm Claude can reach AutoCAD.
- You need the drawing's units before placing geometry.
- You are about to draw — "ucs_advice" warns you when the modeller's coordinates are not world coordinates.
- *Not for:* you want the entity list (use autocad_list_entities).

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. No padlock needed: it only reads the drawing. Heron must be pressed (connected).
On the Heron tab: **Heron tab > Heron > Bridge Status** shows whether Heron is connected to this AutoCAD, and the padlocks. It is a window for you; this tool is the same check for Claude.

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. Ask Claude, for example: *"ucs_advice"*
3. Read the answer Claude gives back.

**What it needs from you.**
- Optional: `launch_if_needed`.

**The result to expect.**
- Claude reads the answer back to you in words; nothing in the drawing changes.
- Technical shape of the answer: `JSON with this schema: { "connected": bool, "application": str, # window caption, e.g. "Autodesk AutoCAD 2020" "version": str, # e.g. "23.1s (LMS Tech)" "open_drawings": int, "active_drawing": { "name": str, # e.g.`

**Limits and versions.**
- Uses the plug-in for speed when it can; otherwise it does the same job over COM.

**Live proof.** **PARTLY**: rows D1, D33, J2, O1, O2, AC14, AF10, AJ3, AJ4, AJ5b, BL5, CB1, CB2, CB4, CG5, CG8, CK21 passed in AutoCAD 2027; the rest are NOT RUN (rows D1, D33, J2, L7, N1, N2, O1, O2, R10, AC14, AF10, AJ3, AJ4, AJ5, AJ5b, S8, BL5, BL8, BP4, CB1, CB2, CB4, CG5, CG8, CK3, CK15, CK21, CM1).

### `autocad_tiled_viewports`

**What it does.** Tile the screen into 2, 3 or 4 viewports (VPORTS), back to one, or read the tiles as they are.
Each new viewport starts from the view on screen now; click in one to make it current, then zoom or turn it. The answer reads the tiles back from AutoCAD, with their corners as fractions of the drawing area, and says if AutoCAD split it another way than asked. Model tab only: on a layout, viewports are autocad_add_viewport. This changes the screen, not the drawing: it needs no Changes padlock. AutoCAD keeps the split as the named configuration 'Heron' (VPORTS > Named Viewports); Heron replaces it the next time.

**The problem it solves.**
- "split the screen in two viewports side by side" — layout='two_vertical'.
- "four tiled viewports" — layout='four'.
- "back to one viewport" — layout='one'.
- "how are the viewports tiled?" — no layout.
- *Not for:* the viewport is on a sheet — autocad_add_viewport.
- *Not for:* you only want to look somewhere else — autocad_zoom or autocad_set_3d_view.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. No padlock needed: it changes only what is on your screen, never the drawing. Heron must be pressed (connected).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. Ask Claude, for example: *"split the screen in two viewports side by side"*
3. Read the answer Claude gives back.

**What it needs from you.**
- Optional: `layout`.

**The result to expect.**
- Claude reads the answer back to you in words; nothing in the drawing changes.
- Technical shape of the answer: `JSON: {"layout": str|None, "tiles": int, "arrangement": str, "viewports": [{"lower_left": [x, y], "upper_right": [x, y], "current": bool}], "view_not_copied"?: [str], "warning"?: str}`

**Limits and versions.**
- On a layout it says to switch to the Model tab, and changes nothing.
- A split AutoCAD built another way than asked is a warning with what it did build.
- The plug-in only guards it (padlocks, Keep or Discard); the work itself is done over COM.

**Live proof.** **PASS** in AutoCAD 2027 (rows AQ6, AQ7, AQ16).

### `autocad_undo_last`

**What it does.** Undo Heron's own last change in this chat, only if nothing else changed the drawing since.
The guard is the point: Ctrl+Z undoes whatever came last, which may be the modeller's own work. This undoes Heron's last change only when nothing else happened in the drawing since it (the modeller's work, another program's) and Heron itself did nothing since but look. Otherwise it is refused and says why, and the modeller uses Ctrl+Z themselves. One level only: after it, there is nothing more to undo this way. A plug-in of 1.10.0 or older sees only drawn objects.

**The problem it solves.**
- "undo what you just did" / "take that back".
- "that was wrong, put it back as it was" right after a Heron change.
- *Not for:* the modeller wants their own last step undone - they press Ctrl+Z; Heron does not undo their work.
- *Not for:* one object should go - autocad_delete_entities.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. Needs the **Changes** padlock ON (Heron tab > Settings > Changes).
On the Heron tab: **Heron tab > Heron > Heron palette > Activity**, the Undo button beside a change, does the same for that change.

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. In **Settings**, turn **Changes** ON (each asks first). They are all OFF when AutoCAD starts.
3. Ask Claude, for example: *"undo what you just did"*
4. Read the first line of the answer, then ask for a preview to look at the result.

**What it needs from you.**
- Nothing: it takes no inputs.

**The result to expect.**
- One line first (DONE, NOTHING CHANGED, REFUSED or OUTCOME UNKNOWN), then what was made or changed.
- It is one undo step. Add `dry_run=true` to try it first: it runs, reports, and Heron goes back to its UNDO mark.
- Technical shape of the answer: `JSON: {"undone": str, "drawing": str, "removed": [handles]}`

**Limits and versions.**
- Refused when Heron made no change in this chat, when an AutoLISP call, a raw command or a save came after it (even one that changed nothing: Heron cannot tell), when the drawing or the AutoCAD is another one, when anything changed since or ...
- The plug-in only guards it (padlocks, Keep or Discard); the work itself is done over COM.

**Live proof.** **PARTLY**: rows O5, O6, AQ16, BC1, BC3, BG2, BO16, BQ6, BR6 passed in AutoCAD 2027; the rest are NOT RUN (rows O5, O6, O7, X10, Z1, AQ16, AX4, AX5, AX6, AX8, BC1, BC3, BC12, BG2, BO16, BQ6, BR6).

### `autocad_use_autocad`

**What it does.** List the AutoCADs connected to Heron, pick the one to work in, or let go of one.
With one AutoCAD connected, Heron works in it and this is not needed. With two or more, nothing is sent until one is picked here: Heron never guesses, because a change in the wrong AutoCAD is the worst mistake it can make. If the picked one closes, Heron stops and asks again; it never moves on to another by itself. After picking, call autocad_status before drawing: the other AutoCAD's drawing may be in other units. One chat works in an AutoCAD at a time.

**The problem it solves.**
- A tool says "2 AutoCADs are connected to Heron" - list them, ask the modeller which (by version and drawing), then pick it.
- "work in the AutoCAD 2025 one" or "use the other AutoCAD".
- "you are finished, let my other chat use this AutoCAD" -> release=True.
- *Not for:* only one AutoCAD is connected - Heron already works in it.
- *Not for:* switching drawings inside one AutoCAD - autocad_switch_drawing.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. No padlock needed: it only reads the drawing. Heron must be pressed (connected).
On the Heron tab: **Heron tab > Heron > Free this AutoCAD** lets another chat use this AutoCAD at once, whichever chat holds it. **Bridge Status** there shows this AutoCAD's process number.

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. Ask Claude, for example: *"2 AutoCADs are connected to Heron"*
3. Read the answer Claude gives back.

**What it needs from you.**
- Optional: `pid`, `release`.

**The result to expect.**
- Claude reads the answer back to you in words; nothing in the drawing changes.
- Technical shape of the answer: `JSON: {"connected": [{"pid", "acad_version", "plugin_version", "connected_since", "drawing", "in_use"}], "in_use": int | null, "released": [pid] (with release), "note": str}.`

**Limits and versions.**
- A process that is not an AutoCAD connected to Heron is refused, with the list of those that are.
- The plug-in only guards it (padlocks, Keep or Discard); the work itself is done over COM.

**Live proof.** **NOT RUN**: built and tested offline, never run in AutoCAD (rows N2).

### `autocad_why`

**What it does.** Say why Heron cannot do a job, in plain words, and what the modeller does about it.
Works with AutoCAD closed. Finds the tool for the job, then checks what is in the way, worst first: no tool for it, a server started read-only, the plug-in not installed, AutoCAD not connected (Heron not pressed), two AutoCADs and none picked, server and plug-in from different releases, a plug-in older than the tool needs, an update this chat has not loaded.

**The problem it solves.**
- "why can't you do this?" / "why won't it save the PDF?" / "why was that refused?" about one job.
- Before a job, to check nothing is in the way: "can you plot this sheet?" with the padlocks unknown.
- "is there a tool to draw a cable tray?" and the modeller wants to know what stops it, not only its name.
- *Not for:* Heron as a whole seems broken - read autocad://diagnose. To only find a tool's name, read autocad://tools/find/{phrase}.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. No padlock needed, and it answers even with AutoCAD closed.

**How to use it.**
1. Nothing to prepare: AutoCAD may be closed. (With AutoCAD open, the drawing it names is the one Heron reads.)
2. Ask Claude, for example: *"why can't you do this?"*
3. Read the answer Claude gives back.

**What it needs from you.**
- Needs `job`: The job in plain words, as the modeller said it, e.g. 'save this as PDF' or 'why can't you draw the duct'.

**The result to expect.**
- Claude reads the answer back to you in words; nothing in the drawing changes.
- Technical shape of the answer: `JSON: {"job", "can_run": bool, "verdict", "tool": {...}, "other_tools": [...], "reasons": [{"reason", "blocks", "says", "what_to_do"}], "cannot_see"}`

**Limits and versions.**
- The plug-in only guards it (padlocks, Keep or Discard); the work itself is done over COM.

**Live proof.** **PARTLY**: rows W3, W4 passed in AutoCAD 2027; the rest are NOT RUN (rows R9, W1, W2, W3, W4, AG15).

### `autocad_zoom`

**What it does.** Change what the AutoCAD window is showing.
Worth calling after drawing something so the user can see the result, and before asking for a screenshot of AutoCAD.

**The problem it solves.**
- "show me that corner" before a preview, so the picture is of the right thing.
- "go back to the view LIVING-CAM-1" — mode='view', view_name='LIVING-CAM-1'. Never type -VIEW for it: AutoCAD can stop at a question there.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. No padlock needed: it changes only what is on your screen, never the drawing. Heron must be pressed (connected).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. Ask Claude, for example: *"show me that corner"*
3. Read the answer Claude gives back.

**What it needs from you.**
- Optional: `mode`, `corner1`, `corner2`, `view_name`.

**The result to expect.**
- Claude reads the answer back to you in words; nothing in the drawing changes.
- Technical shape of the answer: `JSON: {"zoomed": str, "view"?: {"name", "centre", "width", "height", "corner1", "corner2", "direction", "plan"}}`

**Limits and versions.**
- A view the drawing does not have is refused, with the ones it has.
- mode='view' works on the Model tab.
- Inside a locked viewport of a sheet it is refused: a zoom there would change the viewport's scale.
- The plug-in only guards it (padlocks, Keep or Discard); the work itself is done over COM.

**Live proof.** **PARTLY**: rows J1, J8, BL5 passed in AutoCAD 2027; the rest are NOT RUN (rows J1, J8, O7, BL5).
