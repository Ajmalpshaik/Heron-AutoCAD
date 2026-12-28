# 13 - Moving tools into the plug-in

Which tools read or write through Heron's plug-in inside AutoCAD instead of over COM, why that is faster, and what is left. For whoever
works on the speed of Heron. A modeller needs none of it: a tool answers the same either way.

| | |
|---|---|
| **Is it current?** | Yes, checked against the code on **2026-12-28** |
| **In short** | The nine tools of the ranked list are all moved, in plug-in 1.8.0 and 1.9.0. Nothing is planned after them |
| **Proven?** | Yes, in AutoCAD 2027: groups AS, AU, BB, BE, BI, BJ, BK, BV and CJ of [NEEDS-CHECKING](NEEDS-CHECKING.md) pass, but for 15 rows not run yet: AS7 to AS9, AS11, AU5, BB10, BE9, BI5, BJ4, BJ5, BJ7, BK2, BK7, BV8 and CJ15. Most of those are about an older plug-in, or the time a big plan takes |
| **The rule** | [D-114](DECISIONS.md). The issue it all began with, [#74](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/74), is closed |

## Why move a tool at all

Over COM, every property read is a round trip between two programs: the server asks, AutoCAD
answers. Reading one object's layer and type is two trips. A tool that looks at every object in a
big drawing makes tens of thousands of them. Inside AutoCAD the plug-in reads the same objects in
one go, then sends one answer back.

There are three kinds of gain:

| Gain | What it means for the modeller |
|---|---|
| **Fewer round trips** | A read over the whole drawing (counts, take-offs, checks) answers in a moment instead of a long wait |
| **Big drawings** | The COM wait grows with the drawing; the plug-in's grows far less |
| **One transaction** | A change to many objects either all lands or none of it does, so a failure half way never leaves a half-done drawing |

## The rules (D-114, in short)

1. **COM stays.** The tool keeps its COM path, used when the plug-in is older, not in the job, or
   cannot do it. Nothing that worked stops working.
2. **Same answer either way.** The plug-in sends raw facts (class names, layers, unrounded
   numbers); the server builds the answer from either path with the same code. Offline tests run
   the tool both ways over one fake drawing and compare the answers as text.
3. **One tool at a time**, each with its own issue and PR, and never a tool another session is
   changing.
4. **No general "read anything" request.** Each operation is on the plug-in's fixed list
   (`PluginOperations.cs`), at a level the padlocks check.

## Moved

| Tool | Plug-in operation | Before (COM) | Since |
|---|---|---|---|
| `autocad_list_entities(summary_only=true)` | `count_entities` | about three round trips per object in the drawing | plug-in 1.8.0, D-114 |
| `autocad_get_extents(layer=...)` | `entity_extents` | about two round trips per object on the layer | plug-in 1.8.0, D-114 |
| `autocad_get_extents` for the whole drawing | `entity_extents` with the space filter | not speed: EXTMIN/EXTMAX stay too big after an erase (#308) | plug-in 1.9.0, asked since 1.11.0, D-168 |
| `autocad_list_entities(block_name=...)` | `block_attributes` (the handle, both names and the layer of every block) | two to three round trips per block | plug-in 1.9.0, asked since 1.11.0, D-168 |
| `autocad_drawing_report` (the model space count) | `count_entities` with `space: model` and the same 50,000 cut-off | two round trips per model space object | plug-in 1.8.0, [#193](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/193) |
| `autocad_count_blocks` | `block_references` (with `nested` for `include_nested`); each dynamic property value sent with its type | about 5 per block reference + 3 per dynamic property; with `include_nested`, 2-4 per item of every definition | plug-in 1.9.0, [#192](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/192), [D-127](DECISIONS.md) |
| `autocad_list_blocks` | `block_definitions` (with `counts` for `include_counts`) | 2-3 per block reference, about 7 per definition, 2-3 per item inside every definition | plug-in 1.9.0, [#194](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/194), [D-127](DECISIONS.md) |
| `autocad_total_length`, `autocad_measure(layer=...)` | `entity_lengths` (with `classes` for the curves `total_length` measures); a spline or an ellipse sent as its definition, measured by the server | about 7-10 per curve; splines and ellipses 4-5 more; `measure` 3-4 per object on the layer | plug-in 1.9.0, [#195](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/195), [D-134](DECISIONS.md) |
| `autocad_count_text`, `autocad_find_text` | `entity_texts` (one filter per kind: text, mtext, block references); mtext with its formatting codes; for `find_text` also the handles of multileaders, dimensions and tables, whose words are read over COM ([D-185](DECISIONS.md)) | 2 per text; 3 + 2 per attribute per block reference | plug-in 1.9.0, [#197](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/197), [D-134](DECISIONS.md) |
| `autocad_extract_attributes`, `autocad_export_attribute_sheet`, the reads of `autocad_set_attributes` and `autocad_apply_attribute_sheet` | `block_attributes` (every block reference on the layer, the server skips and matches); the writes: see the next row | about 7-9 + 2 per attribute, per block reference | plug-in 1.9.0, [#198](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/198), [D-138](DECISIONS.md) |
| `autocad_set_attributes`, `autocad_apply_attribute_sheet` (the writes) | `write_attributes`: only the planned cells (D-69), every one in **one transaction**, all or none; offered only after a plug-in read | 3 + one per attribute per changed cell, up to 10,000 cells; a failure half way left a half-written sheet | plug-in 1.9.0, [#200](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/200), [D-148](DECISIONS.md) |
| `autocad_check_standards` (the entity rules) | `entity_properties` (one past `max_entities`; a box only for dimensions, only for the overlap rule); the rules stay in Python, the layers and the reference COM's | 5 per object up to 20,000 (3 now over COM for a layer-0 check), +1 per dimension for the overlap rule | plug-in 1.9.0, [#196](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/196), [D-145](DECISIONS.md) |
| `autocad_merge_layers` | `layer_objects` (the objects on the old layers, in the COM read's order), then `merge_layers`: the planned objects moved and the empty old layers purged in **one transaction**, all or none | 2-3 per item of every block definition, 2-3 per attribute, then one write per moved object; a failure half way left part moved | plug-in 1.9.0, [#199](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/199), [D-147](DECISIONS.md) |
| `autocad_delete_layer` (what is on the layer) | `layer_objects`, the same read as the merge | as the merge's read | plug-in 1.9.0, asked since 1.11.0 ([#395](https://github.com/Ajmalpshaik/Heron-AutoCAD/pull/395)) |
| `autocad_preview(area='extents')` | `entity_extents`, for model space and for a sheet | not speed: EXTMIN/EXTMAX can be old | plug-in 1.9.0, [D-151](DECISIONS.md), [D-154](DECISIONS.md) |

The round trips were counted from the code. Two moves were timed in AutoCAD 2027: counting 2,000 lines took 0.11 s with the plug-in and 8.84 s over
COM (row AS3), and counting 2,000 blocks 0.06 s and 12.25 s (row AU6).

## The ranked list, all done

Nine moves were ranked by gain, then by how safe they were, each with its own issue:
[#192](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/192) block counts, [#193](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/193) the drawing report,
[#194](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/194) the block list, [#195](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/195) lengths,
[#196](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/196) the standards check, [#197](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/197) texts,
[#198](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/198) reading attributes, [#199](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/199) the layer merge,
[#200](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/200) writing attributes. All nine are in the table above; the last ones were made on 2026-11-23.

## What is left, and not ranked

The gain is small: `autocad_list_layers` (9 per layer; drawings rarely have
more than a few hundred), `autocad_list_styles`, `autocad_xref_tree`, and the single-object draw
and modify tools.

Already in the plug-in for another reason ([D-40](DECISIONS.md)): solid edges and faces, super
hatch, layer states, annotation scales, dimension line spacing, ATTSYNC, Excel tables, lights,
camera views, saving the view on screen.
Multileader and table styles are made by the plug-in ([D-104](DECISIONS.md)); a plot style table cannot be ([D-105](DECISIONS.md),
[#68](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/68)).

## Not worth moving

| Tool | Why not |
|---|---|
| `autocad_list_entities` per-object listing | Paged at 500; the per-type detail (`describe`) is large and would have to match field for field |
| `autocad_batch_draw` | Already one AutoLISP round trip for the whole batch ([02](02-architecture.md)) |
| Single-object draw and modify tools | One object, a few trips: nothing to save |

A further move starts with its own issue that says what is slow, in which drawing.

## See also

[02 - Architecture](02-architecture.md) · [06 - The Heron plug-in](06-heron-plugin.md) · [DECISIONS](DECISIONS.md): D-14, D-40, D-114
