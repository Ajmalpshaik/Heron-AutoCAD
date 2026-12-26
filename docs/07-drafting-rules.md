# 07 - Drafting rules

How Heron draws: 24 rules that make its work look like a senior draftsman's. Read it to know what to expect from Heron,
or to change a rule. You do not have to repeat the rules in the chat: **every AI that connects to Heron gets them**.

| I want to | Go to |
|---|---|
| see how a detail is set out | [Every drawing: rules 1 to 8](#the-rules) |
| see how a sheet is made | [Sheets and imports: rules 9 to 15](#the-sheet-rules) |
| see how shapes, dimensions, notes and 3D are done | [Rules 16 to 24](#the-geometry-and-annotation-rules) |
| make Heron use my office's layers | [The office layer standard](#the-office-layer-standard) |
| know where the rules live in the code | [How Heron gets the rules](#how-heron-gets-the-rules) |

You can ask for something else at any time. What you say in the chat comes before these rules.

---

## The rules

These hold for every drawing.

| # | Rule | Tool |
|---|---|---|
| 1 | **Units first.** Check the drawing before drawing in it. Draw in the open drawing, unless asked for a new one | `autocad_status`. Heron refuses a change until it has run ([D-19](DECISIONS.md)) |
| 2 | **Parts are blocks.** Every fitting, elbow, valve, clamp, plate, anchor, support piece and item of equipment is a named block, used again by inserting it. Pipes, ducts and runs may stay lines | `autocad_make_block`, `autocad_insert_block`, `autocad_mirror_entities` |
| 3 | **Labels are real leaders.** The TLD style: MTEXT with a leader that ends under the text, L-shaped or angled. Or a multileader. Never a line plus a text | `autocad_add_label` |
| 4 | **Labels stand in a tidy column** beside the detail: evenly spaced, in the same order as the parts, with short leaders and none crossing. A column on the left has its text aligned right | `autocad_batch_labels` for more than two labels: one call, and it reports crossings. `arrow_scale` is the view's scale |
| 5 | **Dimensions are grouped** on one side, in whole numbers. DIMSCALE is set to the drawing scale first | `autocad_dimension_run`, or `autocad_add_dimension` for one. `text_override` where the number needs words |
| 6 | **Views line up.** The plan sits under the elevation on the same centre line. Each view has an underlined title with a smaller `SCALE 1:n` line below. Notes line up with the top | `autocad_add_mtext` |
| 7 | **A layer for each discipline.** Text height is the paper height times the scale: 2.5 mm at 1:10 is 25 | `autocad_create_layer` |
| 8 | **Look before saying it is done.** Take a picture, fix every overlap and crossing, take it again. For a full sheet (A1, A0) use `detail=2`, so that small text can be read | `autocad_preview` |

A detail also gets: hatching on concrete, grout and insulation; numbered notes under an underlined heading; hidden and centre lines on their own
layers.

## The sheet rules

The same standard, carried on to the issued drawing. How each tool works: [09 - Sheets and coordinates](09-sheets-and-coordinates.md). Decision:
[D-27](DECISIONS.md).

| # | Rule | Tool |
|---|---|---|
| 9 | **Know the coordinate system before drawing.** When the UCS is moved or turned, the modeller's numbers are not world numbers | `autocad_status` says so. Then `coords="ucs"` on the drawing tool, or `autocad_convert_points` |
| 10 | **A real scale on every viewport**, never "near enough", and **locked**, so the next zoom cannot change it | `autocad_add_viewport` (locked by default) |
| 11 | **A turned plan reads upright on the sheet** | `autocad_add_viewport(align_to_ucs=true)`, or `twist` |
| 12 | **The layout, then the title block, then the viewport**, in one sequence where they belong together. The title block goes in the corner of every sheet, inside an ISO 5457 frame (20 mm on the binding edge, 10 mm elsewhere), with its attributes filled | `autocad_create_layout`, `autocad_place_title_block` (`all_layouts`, `per_layout_attributes`), `autocad_add_viewport`, in one `autocad_sequence` |
| 13 | **One area, named once**, then used for the viewport and the plot | `autocad_save_view`, then `view_name` on `autocad_add_viewport`, and `area="view"` on `autocad_export` |
| 14 | **Set the drawing up before drawing in it**: units and scale. The scale sets DIMSCALE, LTSCALE and the annotation scale together, and `paper_text_height` gives the text height in the model | `autocad_drawing_setup` |
| 15 | **An import is not a drawing.** Layers first, then clear the colours set on single objects and flatten, then check the standard. The first two show a dry run first | `autocad_remap_layers`, `autocad_tidy_entities`, `autocad_check_standards` |

## The geometry and annotation rules

How each tool works: [10 - Complex geometry, annotation and 3D](10-geometry-annotation-3d.md). Decision: [D-30](DECISIONS.md).

| # | Rule | Tool |
|---|---|---|
| 16 | **A named shape is never built from lines.** A slot, a flange, a stair, a reducer's flat pattern: ask for the shape | `autocad_make_shape` (24 flat shapes, and duct runs and pipe spools in 3D; `dry_run` shows the geometry first) |
| 17 | **An arc stays part of its object.** A slot, a rounded corner or an elbow is one polyline with bulges, never loose arcs | `bulges` on `autocad_batch_draw`. Every shape already does it |
| 18 | **Dimension the run, not the single dimension.** A chain, a baseline set or ordinates, in order, at one offset, with the overall above | `autocad_dimension_run` |
| 19 | **Centre marks on every circle.** A fabricator needs the hole centres | `autocad_add_centre_marks` |
| 20 | **One note, one multileader**, however many things it points at | `autocad_add_multileader` |
| 21 | **A schedule is a table**, not a grid of loose text | `autocad_extract_attributes`, then `autocad_add_table` |
| 22 | **Model the part, then read the numbers off it.** Draw the section, extrude or revolve it, cut the holes out, read the volume. A simple solid is placed by the centre of its base | `autocad_extrude_profile`, `autocad_solid_boolean`, `autocad_solid_properties`, `autocad_add_solid` |
| 23 | **Look at a 3D model before saying it is done**: from the south-west in the hidden style, then a picture | `autocad_set_3d_view`, `autocad_preview` |
| 24 | **A revision is a cloud round the object** | `autocad_add_revision_cloud` |

---

## The office layer standard

Rule 7 says a layer for each discipline. **Which** layers is your office's own list. Heron keeps that list on your PC, never in this public
repository ([D-120](DECISIONS.md), [#70](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/70)).

1. Ask: *"Give me the template for our layer standard."* Heron puts an empty CSV in
   `%LOCALAPPDATA%\Heron\autocad\standards\office-layers.csv`.
2. Fill it in Excel, one row for each layer:

   | Column | What to write |
   |---|---|
   | `layer` | A name, or a pattern such as `M-*-IDEN` |
   | `color` | 1 to 255, or a colour name |
   | `linetype` | The linetype's name |
   | `lineweight` | In mm, or `Default` |
   | `plot` | `yes` or `no` |
   | `description` | The layer's description |
   | `replaces` | Old layer names this layer takes over, with `;` between them. Wildcards work |
   | `required` | `yes` when every drawing must have it |

   A blank cell is not checked.
3. Ask: *"I have filled the layer CSV, load it."* With any problem in it nothing is loaded, and Heron names each problem with its row.
4. Ask: *"Check this drawing against our layer standard"*, or *"Put this import on our layers"*.

| Step | Tool |
|---|---|
| 1 | `autocad_layer_standard(action="template")` |
| 3 | `autocad_layer_standard(action="import")` |
| 4, check | `autocad_check_standards(layer_standard="office")` |
| 4, import | `autocad_remap_layers(layer_standard="office")` |

Until a list is loaded, `office` means the generic MEP example that comes with Heron, and a check against it gives no verdict. The example
([`layer-standard-example-mep.csv`](../src/autocad_mcp/data/layer-standard-example-mep.csv)) has mechanical, plumbing, fire and electrical layers
in the discipline-major-minor style. It is nobody's standard.

---

## How Heron gets the rules

For whoever changes a rule. The rules are in two places in the code, and this page is the copy for people to read ([D-25](DECISIONS.md)):

- **The server's instructions** ([`core/registry.py`](../src/autocad_mcp/core/registry.py)): the short form, given to every AI that connects.
- **Four prompts** ([`tools/resources.py`](../src/autocad_mcp/tools/resources.py)) with the full steps: `draw_detail`, `make_sheet`,
  `import_to_shop_drawing` and `model_part`.

Change all three together. The instructions put some rules together, so their numbers differ from rule 9 on:

| This page | Server's instructions |
|---|---|
| 1 to 8 | 1 to 8, the same |
| 9 | the paragraph "Coordinates are world coordinates" on top, no number |
| 10, 11 | 11 |
| 12 | 10 |
| 13 | 12 |
| 14 | 9 |
| 15 | 13 |
| 16 | 14 |
| 17 | 15 |
| 18, 19 | 16 |
| 20, 21, 24 | 17 |
| 22, 23 | 18 |

## Where the rules came from

They are the owner's own drafting standard ([D-24](DECISIONS.md)). In a live session on 2026-10-26 a roof pipe-support detail was first drawn as loose
lines with long, sloping labels, and then drawn again to these rules: 18 named blocks, one label column, the plan under the elevation. The owner's
words that day: *"think like a senior draftsman ... the text arrangement should be very neat and clean"*, *"elbows and everything should be
blocks"*, and labels *"L shaped, and angled if needed ... multileader also"*.

---

**See also:** [09 - Sheets and coordinates](09-sheets-and-coordinates.md) · [10 - Geometry, annotation and 3D](10-geometry-annotation-3d.md) ·
[All documents](README.md)
