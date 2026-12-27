# Layers and linetypes

<!-- Made by tools/make_tool_catalogue.py from the live tool list. Do not edit by hand: run `python tools/make_tool_catalogue.py` instead. tests/test_tool_catalogue.py fails when this file is stale. -->

Layers, layer states, the office layer standard, linetypes.

[All tools](../TOOL-CATALOGUE.md) · [How Heron's tools work](../TOOL-CATALOGUE.md#how-herons-tools-work-the-same-for-every-tool) · [Buttons and padlocks](../guides/buttons-and-padlocks.md)

**On this page:** [`autocad_create_layer`](#autocad_create_layer) · [`autocad_create_linetype`](#autocad_create_linetype) · [`autocad_delete_layer`](#autocad_delete_layer) · [`autocad_isolate_layers`](#autocad_isolate_layers) · [`autocad_layer_standard`](#autocad_layer_standard) · [`autocad_layer_states`](#autocad_layer_states) · [`autocad_list_layers`](#autocad_list_layers) · [`autocad_merge_layers`](#autocad_merge_layers) · [`autocad_remap_layers`](#autocad_remap_layers) · [`autocad_set_current_layer`](#autocad_set_current_layer) · [`autocad_set_layer_state`](#autocad_set_layer_state)

### `autocad_create_layer`

**What it does.** Create a layer, or update one that already exists.
Safe to call repeatedly: an existing layer is updated with whatever properties you pass rather than raising an error.

**The problem it solves.**
- "make a layer M-HVAC-DUCT, cyan, dashed".
- "give everything on this layer the painted metal material, the equipment blocks too" -> name=<the layer>, material=<its name>. Parts with a material of their own keep it (autocad_list_blocks contents=<block> shows which); autocad_apply_material sets objects.
- *Not for:* you are sorting out a whole import - the layers come out of autocad_remap_layers already.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. Needs the **Changes** padlock ON (Heron tab > Settings > Changes).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. In **Settings**, turn **Changes** ON (each asks first). They are all OFF when AutoCAD starts.
3. Ask Claude, for example: *"make a layer M-HVAC-DUCT, cyan, dashed"*
4. Read the first line of the answer, then ask for a preview to look at the result.

**What it needs from you.**
- Needs `name`: Layer name, e.g. 'A-WALL' or 'M-DUCT-SUPPLY'. Cannot contain < > / \ " : ; ? * | , = `
- Optional: `color`, `linetype`, `lineweight`, `make_current`, `material`.

**The result to expect.**
- One line first (DONE, NOTHING CHANGED, REFUSED or OUTCOME UNKNOWN), then what was made or changed.
- It is one undo step. Add `dry_run=true` to try it first: it runs, reports, and Heron goes back to its UNDO mark.
- Technical shape of the answer: `JSON: {"name": str, "created": bool, "current": bool, "color": int, "linetype": str, "lineweight": int, ..., "material": str, # only when a material was asked for "before_after": [{layer, property, from, to}]} "created" is false when the ...`

**Limits and versions.**
- A linetype, lineweight or material AutoCAD does not have is refused before the layer is made. A later refusal takes back what was written, or says what it could not take back.
- The plug-in only guards it (padlocks, Keep or Discard); the work itself is done over COM.

**Live proof.** **PARTLY**: rows T2, T4, BF1, BF2, CA1 passed in AutoCAD 2027; the rest are NOT RUN (rows Q1, T2, T4, BD2, BF1, BF2, AL5, BM1, CA1, CJ5, CK10).

### `autocad_create_linetype`

**What it does.** Make a linetype - a plain dashed one, or a service line with its name in it.
---- CHWS ---- CHWS ---- for chilled water, HWS, CW, GAS, FIRE: the MEP convention, as a real linetype the modeller can put on a layer. Writes NAME.lin and loads it into the drawing. Sizes are as they plot when LTSCALE is the drawing scale factor, which autocad_drawing_setup(scale=...) sets.

**The problem it solves.**
- "make a CHWS linetype with the text in the line" — text='CHWS'.
- "a dash-dot line, 12 dash, 3 gap" — dashes=[12, -3, 0, -3].
- *Not for:* the linetype exists in acad.lin / acadiso.lin (HIDDEN, CENTER, DASHED...) — the draw tools load those themselves.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. Needs the **Changes** and **Publish** padlocks ON (Heron tab > Settings).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. In **Settings**, turn **Changes** and **Publish** ON (each asks first). They are all OFF when AutoCAD starts.
3. Ask Claude, for example: *"make a CHWS linetype with the text in the line"*
4. Read the first line of the answer, then ask for a preview to look at the result.

**What it needs from you.**
- Needs `name`: Linetype name, also the file name, e.g. 'CHWS'.
- Optional: `text`, `dashes`, `dash`, `gap`, `height`, `text_style`, `text_width`, `description`, `folder`, `load`, and 1 more.

**The result to expect.**
- One line first (DONE, NOTHING CHANGED, REFUSED or OUTCOME UNKNOWN), then what was made or changed.
- A save, an export, a command or AutoLISP cannot be tried with `dry_run`: a file written or a command run cannot be taken back.
- Technical shape of the answer: `JSON: {"file": str, "file_text": str, "loaded": bool, "hint": str}`

**Limits and versions.**
- Text and dashes together, a quote in the text, a pattern that starts with a gap, more than 12 dashes, or a description over 47 characters are refused before anything is written.
- A linetype already in the drawing, or a text style it lacks, is refused before the file is written.
- The plug-in only guards it (padlocks, Keep or Discard); the work itself is done over COM.

**Live proof.** **NOT RUN**: built and tested offline, never run in AutoCAD (rows G11, G12, CK19).

### `autocad_delete_layer`

**What it does.** Delete a layer, optionally deleting the geometry on it.
AutoCAD will not delete layer 0, the current layer, an xref's layer, or a layer that still holds entities. Set delete_contents=true to clear it first — that destroys the geometry. Only what is on this one layer goes: the name is never read as a wildcard. When the layer could not go anyway (it is locked, or used inside a block), nothing is erased.

**The problem it solves.**
- An import left empty layers behind and you are tidying up.
- *Not for:* you only want it out of the way - freeze or turn it off with autocad_set_layer_state. Deleting takes the geometry too if you ask it to.
- *Not for:* the objects should stay - autocad_merge_layers moves them to another layer, inside blocks too, and removes the empty one.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. Needs the **Changes** padlock ON (Heron tab > Settings > Changes).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. In **Settings**, turn **Changes** ON (each asks first). They are all OFF when AutoCAD starts.
3. Ask Claude, for example: *"Delete a layer, optionally deleting the geometry on it."*
4. Read the first line of the answer, then ask for a preview to look at the result.

**What it needs from you.**
- Needs `name`: Layer to delete.
- Optional: `delete_contents`, `confirm`.

**The result to expect.**
- One line first (DONE, NOTHING CHANGED, REFUSED or OUTCOME UNKNOWN), then what was made or changed.
- It is one undo step. Add `dry_run=true` to try it first: it runs, reports, and Heron goes back to its UNDO mark.
- Technical shape of the answer: `JSON: {"deleted": bool, "layer": str, "entities_deleted": int} With confirm=false: a preview of what the call would remove, with "cannot_delete": str when AutoCAD would refuse, and why.`

**Limits and versions.**
- If AutoCAD refuses after the contents were erased, the error says how many are erased, which would not go, and that the layer is still there.
- Uses the plug-in for speed when it can (from plug-in 1.9.0); otherwise it does the same job over COM.

**Live proof.** **PARTLY**: rows CJ14 passed in AutoCAD 2027; the rest are NOT RUN (rows BD2, CJ1, CJ14).

### `autocad_isolate_layers`

**What it does.** Isolate the layers of some objects (or named layers): every other layer off, frozen or locked.
AutoCAD's LAYISO and LAYUNISO. Before the first isolate, Heron saves the layers as they are in a layer state called HERON-ISOLATE; 'unisolate' puts that back, current layer included, and removes it. Isolating again before un-isolating keeps the first one, so un-isolating always returns to where you started. The kept layers are turned on and thawed (and unlocked with others='lock').

**The problem it solves.**
- "show me only the duct layers" — handles of a duct, or layers=['M-DUCT-SUPPLY','M-DUCT-RETURN'].
- "lock everything except the pipework so I can edit it" — others='lock'.
- "bring all the layers back" — action='unisolate'.
- *Not for:* you want a named set-up to come back to later — save it with autocad_layer_states.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. Needs the **Changes** padlock ON (Heron tab > Settings > Changes).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. In **Settings**, turn **Changes** ON (each asks first). They are all OFF when AutoCAD starts.
3. Ask Claude, for example: *"show me only the duct layers"*
4. Read the first line of the answer, then ask for a preview to look at the result.

**What it needs from you.**
- Optional: `action`, `handles`, `layers`, `others`.

**The result to expect.**
- One line first (DONE, NOTHING CHANGED, REFUSED or OUTCOME UNKNOWN), then what was made or changed.
- It is one undo step. Add `dry_run=true` to try it first: it runs, reports, and Heron goes back to its UNDO mark.
- Technical shape of the answer: `JSON: {"action", "kept": [str], "others": str, "current_layer": str, "already_isolated": bool, "before_after": [{layer, property, from, to}], "failed": [{"layer", "reason"}]}`

**Limits and versions.**
- 'unisolate' with nothing isolated by Heron says so and changes nothing.
- A layer name the drawing has not got is refused before anything changes.
- others='freeze' with only xref layers kept, and the current layer among the ones to hide, is refused before anything is saved or changed: AutoCAD can neither make an xref layer current nor freeze the current layer.
- The plug-in does part of the work (`layer_state`, `layer_state_names`), in the plug-in since **1.8.0**. A plug-in that does not have it refuses it, and nothing is sent.

**Live proof.** **PARTLY**: rows AB6 passed in AutoCAD 2027; the rest are NOT RUN (rows AB6, BC10, BC11, BM1).

### `autocad_layer_standard`

**What it does.** Load the office's own layer standard from a CSV, or say which standard is in force.
A layer standard is one row per layer: name (or a pattern with * and ?), colour, linetype, lineweight, plot, description, the old names it replaces, and whether every drawing must have it. The office's own list stays on this PC, in %LOCALAPPDATA%\Heron\autocad\standards\, never in Heron's files. Until one is imported, 'office' means the generic MEP example that ships with Heron, and a check against it is not decided. A CSV with any problem imports nothing; the answer lists each problem with its row number.

**The problem it solves.**
- "set up our office layer standard" or "where do I put our layer list" -> action='template', then the modeller fills the CSV.
- "I've filled the layer CSV, load it" -> action='import'.
- "which layer standard are you using" -> action='show'.
- "is my layer CSV right" -> action='show' with path; reads it and lists every problem, importing nothing.
- *Not for:* checking a drawing against the standard - autocad_check_standards(layer_standard='office'); putting objects on its layers - autocad_remap_layers(layer_standard='office').
- *Not for:* the standard is an office .dws or template drawing - autocad_check_standards(reference=...).

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. No padlock needed: it only reads the drawing. Heron must be pressed (connected).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. Ask Claude, for example: *"set up our office layer standard"*
3. Read the answer Claude gives back.

**What it needs from you.**
- Optional: `action`, `path`, `replace`.

**The result to expect.**
- Claude reads the answer back to you in words; nothing in the drawing changes.
- Technical shape of the answer: `JSON: show {"in_force", "file", "folder", "office_standard", "standard" {"name", "example", "counts", "layers"}, "next"}; template {"template", "next"}; import {"imported", "imported_from", "standard", "previous"};`

**Limits and versions.**
- The plug-in only guards it (padlocks, Keep or Discard); the work itself is done over COM.

**Live proof.** **PARTLY**: rows AT5 passed in AutoCAD 2027; the rest are NOT RUN (rows AT1, AT5, CH4).

### `autocad_layer_states`

**What it does.** Save the drawing's layers as a named layer state, bring one back, or delete one.
A layer state remembers which layers are on, frozen and locked (and, unless you say otherwise, their colour, linetype, lineweight and plotting), so a set-up such as "coordination: only the duct and pipe layers" can be put back in one call. autocad_list_layers lists the saved states. Done by Heron's plug-in (AutoCAD's LayerStateManager). One undo step.

**The problem it solves.**
- "save the layers as they are now as COORDINATION".
- "put the layers back to the ISSUE-PLOT state".
- *Not for:* "which layer states does this drawing have?" — that is autocad_list_layers, which lists them.
- *Not for:* you only want to hide a few layers for a moment — autocad_isolate_layers, or autocad_set_layer_state for one layer.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. Needs the **Changes** padlock ON (Heron tab > Settings > Changes).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. In **Settings**, turn **Changes** ON (each asks first). They are all OFF when AutoCAD starts.
3. Ask Claude, for example: *"save the layers as they are now as COORDINATION"*
4. Read the first line of the answer, then ask for a preview to look at the result.

**What it needs from you.**
- Needs `action`: 'save' the layers as they are now under a name, 'restore' a saved one, or 'delete' one.
- Needs `name`: The layer state's name, e.g. 'M-COORDINATION' or 'ISSUE-PLOT'.
- Optional: `remembers`, `description`, `overwrite`.

**The result to expect.**
- One line first (DONE, NOTHING CHANGED, REFUSED or OUTCOME UNKNOWN), then what was made or changed.
- It is one undo step. Add `dry_run=true` to try it first: it runs, reports, and Heron goes back to its UNDO mark.
- Technical shape of the answer: `JSON: {"action", "name", "remembers": [str], "layers": int, "before_after": [{layer, property, from, to}]} A restore lists every layer whose on, frozen or locked state it changed.`

**Limits and versions.**
- Saving over a state that is there already needs overwrite=true.
- Restoring or deleting a state the drawing has not got is refused, naming autocad_list_layers.
- The plug-in does part of the work (`layer_state`), in the plug-in since **1.8.0**. A plug-in that does not have it refuses it, and nothing is sent.

**Live proof.** **PASS** in AutoCAD 2027 (rows AB5).

### `autocad_list_layers`

**What it does.** List every layer with its colour, linetype, material and visibility state.
Reading the layer list first is the reliable way to use the drawing's own naming convention instead of inventing new layers alongside it.

**The problem it solves.**
- "what layers does this drawing use?"
- Before drawing, to match the existing naming convention.
- "which layer states are saved in this drawing?" — they come back in "layer_states"; autocad_layer_states saves and restores them.
- "show me only the electrical layers" -> name="E-*".

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. No padlock needed: it only reads the drawing. Heron must be pressed (connected).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. Ask Claude, for example: *"what layers does this drawing use?"*
3. Read the answer Claude gives back.

**What it needs from you.**
- Optional: `include_entity_counts`, `name`.

**The result to expect.**
- Claude reads the answer back to you in words; nothing in the drawing changes.
- Technical shape of the answer: `JSON: {"count": int, "total_layers": int, "current_layer": str, "layers": [ {"name": str, "color": int, "linetype": str, "lineweight": int, "on": bool, "frozen": bool, "locked": bool, "plottable": bool, "material": str | null ...`

**Limits and versions.**
- The plug-in does part of the work (`layer_state_names`), in the plug-in since **1.8.0**. A plug-in that does not have it refuses it, and nothing is sent.

**Live proof.** **PARTLY**: rows AB5, AZ6, BP1, BP3, CA1, CA2, CG11 passed in AutoCAD 2027; the rest are NOT RUN (rows Q3, V2, AB5, BD5, AZ6, AL1, BC11, BM1, BP1, BP3, CA1, CA2, CB6, CB7, CG11, CJ1).

### `autocad_merge_layers`

**What it does.** Merge layers into one: every object moves to the new layer, then the old layer is removed.
AutoCAD's LAYMERGE. Objects move from the old layers in model space, on every layout, inside block definitions and in block attributes. An old layer is removed only when nothing is left on it; one still in use somewhere (an object that would not move) is kept and named. Call it first without confirm to see what would move. If an old layer is the current layer, the new one becomes current. A locked old layer is unlocked for the move. One undo step.

**The problem it solves.**
- "merge DUCT and M-DUCT-OLD into M-DUCT-SUPPLY".
- An import came with three names for the same layer.
- *Not for:* you are sorting out a whole import by rules — autocad_remap_layers moves objects layer by layer from a table.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. Needs the **Changes** padlock ON (Heron tab > Settings > Changes).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. In **Settings**, turn **Changes** ON (each asks first). They are all OFF when AutoCAD starts.
3. Ask Claude, for example: *"merge DUCT and M-DUCT-OLD into M-DUCT-SUPPLY"*
4. Read the first line of the answer, then ask for a preview to look at the result.

**What it needs from you.**
- Needs `layers`: The layers to merge away, by exact name, e.g. ['M-DUCT-OLD', 'DUCT'].
- Needs `into`: The layer everything moves to. It must already be in the drawing.
- Optional: `confirm`.

**The result to expect.**
- One line first (DONE, NOTHING CHANGED, REFUSED or OUTCOME UNKNOWN), then what was made or changed.
- It is one undo step. Add `dry_run=true` to try it first: it runs, reports, and Heron goes back to its UNDO mark.
- Technical shape of the answer: `JSON: {"into", "moved": int, "counts": {layer: {"drawing", "blocks", "attributes"}}, "removed": [str], "kept": [{"layer", "why"}], "failed": [{"handle", "reason"}], "before_after": [...]} With confirm=false: the counts and a next step;`

**Limits and versions.**
- Layer 0, an xref's layer, a layer that is not there, or merging a layer into itself is refused before anything changes.
- Uses the plug-in for speed when it can (from plug-in 1.9.0); otherwise it does the same job over COM.

**Live proof.** **NOT RUN**: built and tested offline, never run in AutoCAD (rows AB7, BJ1).

### `autocad_remap_layers`

**What it does.** Put an imported drawing's objects on proper layers, and make those layers properly.
This is the first half of turning an IFC or Revit export into a shop drawing. Rules match on the old layer name, the block name, the object type, the colour or the text, and say which layer the object belongs on and what that layer should look like. Missing layers are created with the colour, linetype, lineweight, description and plot setting given. **dry_run is on by default.** Read "by_rule" and "counts", check nothing unexpected is being swept up, then run again with dry_run=false. One undo step.

**The problem it solves.**
- "this IFC came in on IfcWall, IfcDoor... make it a shop drawing" — preset='ifc', read the plan, then dry_run=false.
- "everything is on layer 0" — rules matching block_name.
- "put this drawing on our office layers" — layer_standard='office': the old names each row replaces move to its layer, and the standard's layers get its colours and linetypes.
- An office standard written as rules must be applied — rules_path.
- *Not for:* you only want to know what is wrong (autocad_check_standards reports without changing anything).

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. Needs the **Changes** padlock ON (Heron tab > Settings > Changes).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. In **Settings**, turn **Changes** ON (each asks first). They are all OFF when AutoCAD starts.
3. Ask Claude, for example: *"this IFC came in on IfcWall, IfcDoor... make it a shop drawing"*
4. Read the first line of the answer, then ask for a preview to look at the result.

**What it needs from you.**
- Optional: `rules`, `rules_path`, `layer_standard`, `preset`, `layer`, `entity_type`, `handles`, `unmatched_layer`, `set_bylayer`, `max_entities`.

**The result to expect.**
- One line first (DONE, NOTHING CHANGED, REFUSED or OUTCOME UNKNOWN), then what was made or changed.
- It is one undo step. Add `dry_run=true` to try it first: it runs, reports, and Heron goes back to its UNDO mark.
- Technical shape of the answer: `JSON: { "dry_run": bool, "counts": {"read", "to_move", "already_right", "unmatched", "layers_wanted"}, "by_rule": {"*duct* -> M-HVAC-DUCT": 412, ...}, "layers": [{name, color, linetype, lineweight, plottable, created}], "moved": int ...`

**Limits and versions.**
- A rule with no target layer, or with nothing to match on, is refused before any object is touched: a rule that matches everything would sweep the drawing onto one layer.
- A locked or frozen target layer is reported per object in "failed"; the rest of the move still lands.
- The plug-in only guards it (padlocks, Keep or Discard); the work itself is done over COM.

**Live proof.** **PARTLY**: rows D24, AT7 passed in AutoCAD 2027; the rest are NOT RUN (rows D24, AT6, AT7).

### `autocad_set_current_layer`

**What it does.** Set the layer that new geometry goes on by default.
Only needed when drawing several things onto one layer — the drawing tools all take a 'layer' argument that overrides this per call.

**The problem it solves.**
- You are about to draw several things by hand and want them on the right layer without saying so each time.
- *Not for:* you are drawing through these tools - every draw tool takes its own layer, which is safer.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. Needs the **Changes** padlock ON (Heron tab > Settings > Changes).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. In **Settings**, turn **Changes** ON (each asks first). They are all OFF when AutoCAD starts.
3. Ask Claude, for example: *"Set the layer that new geometry goes on by default."*
4. Read the first line of the answer, then ask for a preview to look at the result.

**What it needs from you.**
- Needs `name`: Layer to make current. Created if it does not exist.

**The result to expect.**
- One line first (DONE, NOTHING CHANGED, REFUSED or OUTCOME UNKNOWN), then what was made or changed.
- It is one undo step. Add `dry_run=true` to try it first: it runs, reports, and Heron goes back to its UNDO mark.
- Technical shape of the answer: `JSON: {"current_layer": str, "created": bool, "previous": str}`

**Limits and versions.**
- The plug-in only guards it (padlocks, Keep or Discard); the work itself is done over COM.

**Live proof.** **PASS** in AutoCAD (version not recorded) (rows T5).

### `autocad_set_layer_state`

**What it does.** Turn layers on or off, freeze, lock or exclude them from plotting.
Only the states you pass are changed. Wildcards let one call cover a whole discipline prefix.

**The problem it solves.**
- "hide all the MEP layers" -> name="M-*", on=false.
- "unlock A-WALL so I can edit it" -> name="A-WALL", locked=false.

**Where to find it.** Ask Claude in the chat, in plain words; there is no ribbon button. Needs the **Changes** padlock ON (Heron tab > Settings > Changes).

**How to use it.**
1. Open the drawing and press **Heron** on the Heron tab (or type `HERON`): the heron turns orange.
2. In **Settings**, turn **Changes** ON (each asks first). They are all OFF when AutoCAD starts.
3. Ask Claude, for example: *"hide all the MEP layers"*
4. Read the first line of the answer, then ask for a preview to look at the result.

**What it needs from you.**
- Needs `name`: Layer name, or a wildcard such as 'A-*' to act on every layer starting with A-.
- Optional: `on`, `frozen`, `locked`, `plottable`.

**The result to expect.**
- One line first (DONE, NOTHING CHANGED, REFUSED or OUTCOME UNKNOWN), then what was made or changed.
- It is one undo step. Add `dry_run=true` to try it first: it runs, reports, and Heron goes back to its UNDO mark.
- Technical shape of the answer: `JSON: {"matched": int, "changed": [str], "state": {...}, "before_after": [{layer, property, from, to}], "already": int, "failed": [{"name": str, "property": str, "reason": str}]} A layer AutoCAD changed in part is in "changed" and in ...`

**Limits and versions.**
- A state AutoCAD refuses is in "failed" with its reason, one row per layer and state, and the rest are done. It will not freeze the current layer; the hint says so only when that was the one refused.
- The plug-in only guards it (padlocks, Keep or Discard); the work itself is done over COM.

**Live proof.** **PARTLY**: rows T6 passed in AutoCAD ?; the rest are NOT RUN (rows T6, CJ12).
