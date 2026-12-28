# 09 - Sheets, coordinates and shop drawings

How Heron works in the coordinate system you set, lays out sheets, and turns somebody else's model into an issued drawing. Each section starts
with what to say to Claude. The tool names and options after it are for power users and AI agents. Decision: [D-27](DECISIONS.md).

New here? Read the short guide first: [Sheets and PDF](guides/sheets-and-pdf.md).

| I want to | Go to |
|---|---|
| draw square to my own UCS | [1. The UCS](#1-the-ucs-why-a-line-lands-in-the-wrong-place) |
| use the same area for a viewport, a plot and a detail | [2. One location](#2-one-location-used-everywhere) |
| make one sheet, with a title block and a viewport | [3. Laying out a sheet](#3-laying-out-a-sheet) |
| change a viewport that is already there | [Change a viewport](#change-a-viewport) |
| copy, rename, renumber or reorder sheets | [Sheets that are already there](#sheets-that-are-already-there) |
| set the scale, the units and the styles | [4. Drawing settings](#4-drawing-settings-and-styles) |
| clean up an IFC or Revit export | [5. An export into a shop drawing](#5-an-ifc-or-revit-export-into-a-shop-drawing) |
| send several steps in one call | [6. `autocad_sequence`](#6-autocad_sequence-autolisps-progn) |
| copy a whole example | [7. A whole sheet](#7-a-whole-sheet-start-to-finish) |
| make all the sheets of my drawing list | [8. A whole drawing list](#8-a-whole-drawing-list-in-one-call) |
| make the PDF | [9. One PDF](#9-one-pdf-of-many-drawings) |

**The levels in the tables:** *Read* works with every padlock off. *Change* needs **Changes** on. *Publish* needs **Changes** and **Publish** on.

**Since 1.11.0** marks what 1.10.0 and older do not have. Most of this page was seen working in AutoCAD 2027. What was not run yet is in
[NEEDS-CHECKING](NEEDS-CHECKING.md) (groups D, AF, BT and BU), for example a PDF replaced on a network drive or in OneDrive (BU6).

---

## 1. The UCS: why a line lands in the wrong place

> Is a UCS set in this drawing?

> Draw it square to my UCS.

> Set the UCS to that wall.

AutoCAD's programming interface takes and gives every point in **World** coordinates. You may work in a **UCS** (User Coordinate System): moved to
a grid intersection, turned to a wall, or tilted to a sloping roof. Then every number you read on the screen is in your UCS. So "a line from 0,0 to
5000,0" can mean two different lines, and nothing in the drawing says which one was used.

| Tool | Level | What it is for |
|---|---|---|
| `autocad_get_ucs` | Read | Is a UCS set? Moved, turned by how many degrees, tilted, flipped? Which ones are saved in the drawing? |
| `autocad_set_ucs` | Change | Set it. `mode`: back to `world`, a saved one (`named`), an `origin` and an angle, `3point`, on an `entity`, or flat on the `view`. `save_as` keeps it under a name |
| `autocad_convert_points` | Read | Turn points and angles from the UCS to the world, or back. Nothing changes. AutoLISP calls this `trans` |

**Heron tells Claude about the UCS.** `autocad_status` reports it on every drawing, with a `ucs_advice` line when it is not the world one. Heron
refuses every change until `autocad_status` has run ([D-19](DECISIONS.md)), so Claude knows before the first line.

**Drawing in the UCS.** With `coords="ucs"` a tool takes your numbers as they are on your screen. The drawing tools take it: single objects,
`autocad_batch_draw`, text, dimensions, multileaders, tables, blocks and 3D objects. Move, copy, rotate, scale, mirror, array, stretch and trim take
it too ([D-96](DECISIONS.md)). A tool without it, for example `autocad_add_label`, takes world points: use `autocad_convert_points` first.

- A rectangle comes out square to your UCS. A horizontal dimension measures along your X. An array lays its rows along your axes.
- The height (`elevation`) of a polyline, rectangle or hatch is measured from the UCS origin.
- A distance to move by is turned with the UCS. An amount to turn by stays the same.

| UCS | What Heron does |
|---|---|
| Moved, or turned in plan | Works |
| **Tilted** in 3D | **Refuses.** A flat `[x, y]` has no single place there. `autocad_convert_points` gives all three numbers |
| **Flipped** (Z pointing down, a mirror of the plan) | Turns angles the other way. **Refuses** text, mtext, dimensions, multileaders, tables, blocks, xrefs and super hatches, because they would read mirrored |

<details>
<summary><b>For developers: how a point is converted</b></summary>

<br>

The arithmetic is in [`acad/coords.py`](../src/autocad_mcp/acad/coords.py). It is built from the system variables `UCSORG`, `UCSXDIR` and
`UCSYDIR`, and its tests need no AutoCAD. On a flipped UCS an arc's ends swap and a bulge changes its sign. A rectangular array in a turned UCS is
made copy by copy, because AutoCAD's own array over the programming interface follows the world axes.

</details>

---

## 2. One location, used everywhere

> Save the area round the pump room as DETAIL-A.

> Plot DETAIL-A to a PDF at 1:20.

You window a region to plot it. Then you want a viewport on it, and then a detail bubble. Each time the two corners come out a little different. A
**named view** fixes that: it is AutoCAD's own way to give an area a name.

```python
autocad_save_view(name="DETAIL-A", handles=["1A0", "1A4"], pad=200)   # or corner1=[...], corner2=[...]
autocad_add_viewport(view_name="DETAIL-A", scale="1:20")               # a viewport on that exact area
autocad_export(path="D:/Job/DETAIL-A.pdf", area="view", view_name="DETAIL-A", scale="1:20")
autocad_list_views()                                                  # read the corners back
```

| Tool | Level | Notes |
|---|---|---|
| `autocad_save_view` | Change | From two corners, or round objects (`handles`) with a margin (`pad`). `from_screen=true` saves the view that is on the screen, a 3D angle too. `replace` saves over an old one, `zoom_to` shows it |
| `autocad_list_views` | Read | Every saved view, with its centre, its size and both corners |
| `autocad_export` | Publish | Writes PDF, DXF, DWF, WMF, SAT, BMP, EPS or STL. For a PDF, `area` is `extents` (the default), `layout`, `limits`, `display`, `window` or `view`, with a `scale` |

A 3D view with a lens, for a render, is a camera view: [10 §4](10-geometry-annotation-3d.md#get-ready-to-render).

---

## 3. Laying out a sheet

Ask in this order. Each line is what you say in the chat:

1. *"Save the area round the ground floor plan as GROUND-FLOOR."*
2. *"Make sheet A-101 on A1, landscape, with monochrome.ctb."*
3. *"Put our title block TTLB-A1 on it, drawing number A-101."*
4. *"Add a viewport of GROUND-FLOOR at 1:100."*
5. *"Show me a picture of sheet A-101."*

| Tool | Level | What it does |
|---|---|---|
| `autocad_create_layout` | Change | Makes the sheet: `paper_size`, `orientation`, `plotter`, `plot_style_table`. The answer gives the frame, the space for drawing, and where the title block goes |
| `autocad_page_setup` | Change | AutoCAD's Page Setup, on some sheets (`layouts`) or on all (`all_layouts`): plotter, paper, plot area, scale, plot style table, lineweights. Only what you give is changed |
| `autocad_place_title_block` | Change | The title block in the corner of one sheet or of every sheet, with its `attributes` filled. `per_layout_attributes` gives each sheet its own number |
| `autocad_add_viewport` | Change | A viewport at a real scale, on the area you name, locked. It can be turned, and clipped to a shape |
| `autocad_change_viewport` | Change | A viewport that is already there: its size, place, scale, area, turn or lock. **Since 1.11.0** |
| `autocad_list_layouts` | Read | Every sheet in tab order, with its paper size and plotter |
| `autocad_manage_layouts` | Change | Renames, renumbers and reorders sheets, and copies objects from one sheet to others |
| `autocad_sheet_set` | Change | All the sheets of a drawing list in one call: [section 8](#8-a-whole-drawing-list-in-one-call) |

### The scale is exact

Heron cuts the area to the viewport's own shape first: 180 x 120 mm of paper at 1:50 is exactly 9000 x 6000 drawing units. Then it sets the scale
itself, not with a zoom, because a zoom only comes close to a round number. So 1:50 is 1:50.

**No scale given?** Heron takes the largest standard scale that fits, and tells you which.

### A viewport is locked

`locked=true` is the default. In a viewport that is not locked, the next person who zooms inside it changes the scale, and the scale in the title
block is no longer true.

### Change a viewport

**Since 1.11.0.** With 1.10.0 or older, change the viewport by hand.

> Set that viewport to 1:20.

> Make it 160 mm high and centre it on the pump.

```python
autocad_change_viewport(handle="2F1", paper_height=160, handles=["1A0", "1A4"])   # taller, centred on the detail, same scale
autocad_change_viewport(handle="2F1", scale="1:20")                               # same place, same middle, new scale
autocad_change_viewport(handle="2F1", view_name="DETAIL-A", scale="fit")          # the largest standard scale that shows it all
```

- Only what you give is changed. A locked viewport is locked again afterwards.
- A new area with no scale keeps the old scale, and the answer says when the area does not all show.
- Heron reads the viewport back after the change. If the view is not where it was asked to be, it says "Outcome unknown" and not DONE.
- **Refused:** the sheet's own main viewport; a new size or place for a clipped one (change its outline instead); a new centre or turn for one that
  shows a 3D view. This tool needs Heron's plug-in ([D-166](DECISIONS.md)).

### Clip a viewport

> Clip the viewport to this L-shaped polyline.

Give `clip_handle`: a closed polyline, circle, ellipse, spline or region that is on the sheet. Or give `clip_outline`: the corners on the paper. The
viewport takes its place and size from the outline, so give no `paper_centre`, `paper_width` or `paper_height`. The outline needs at least three
corners and must not cross itself. Clipping needs the plug-in.

### Text at the right size in a viewport

`annotation_scale="match"` is the default: the viewport's annotation scale is the same as its scale, and is added to the drawing's list when it is
missing. So annotative text and dimensions show at their paper size. Give another scale name, or `"none"` to leave it as it is.

### A turned plan on an upright sheet

> The plan is on a 23 degree grid. Make it read upright on the sheet.

`align_to_ucs=true` takes the turn from the drawing's UCS. Or give it yourself: `twist` turns the picture anticlockwise, so a plan on a 23 degree
grid reads square at `twist=-23`. Both ways were measured right in AutoCAD 2027 ([NEEDS-CHECKING](NEEDS-CHECKING.md) AF6).

### The frame and the title block

The frame follows **ISO 5457**: 20 mm on the left edge, for binding, and 10 mm on the other three. The title block goes in the bottom right corner.
`margins` and `corner` change that. `title_block_width` keeps the viewport clear of the title block.

`(0, 0)` on a sheet is the lower left corner of the **printable area**. `anchor="paper"` measures from the edge of the paper instead. Every tool
tells the rectangle it used.

### Sheets that are already there

> Renumber the sheets M-101, M-102, M-103.

> Copy sheet M-100 and put the copy after M-103.

| To | Use |
|---|---|
| rename, reorder or renumber sheets | `autocad_manage_layouts` with `rename`, `order`, or `renumber_prefix`, `renumber_start` and `renumber_pad` |
| copy objects from one sheet to others, for example a note | `autocad_manage_layouts` with `copy_handles` and `copy_to` |
| copy a whole sheet with everything on it | `autocad_create_layout` with `copy_from`. **Since 1.11.0** the copy keeps the sheet's page setup, and its tab goes last, or where `after` or `position` says. In 1.10.0 check the copy's page setup |
| see a sheet on the screen | `autocad_show(layout="M-101")`. **Since 1.11.0** |

<details>
<summary><b>For developers: what the plug-in does and what Python does</b></summary>

<br>

The plug-in makes the sheet and the viewport in .NET ([D-90](DECISIONS.md)): the layout and its page setup in one transaction, the viewport in the
layout's own block. Before, both went over COM through `doc.PaperSpace`, which failed on a sheet made with `Layouts.Add`, and the page setup went
busy part-way ([05 §23](05-known-limits.md#23-sheets-with-a-heavy-3d-xref-and-a-paper-space-that-will-not-answer)). With an older plug-in the work
still goes over COM, and `copy_from` then copies only the page setup. `made_by` in the answer says `plugin` or `com`.

The arithmetic is in Python ([`acad/sheets.py`](../src/autocad_mcp/acad/sheets.py)), and the plug-in gets the numbers. The scale is set with the
viewport's `CustomScale`. The lock is set after the view is aimed, because AutoCAD refuses a zoom in a locked viewport. For a turned plan AutoCAD
fits the upright box round the turned area, so nothing falls outside the frame.

A new sheet gets no viewport of AutoCAD's own: `LAYOUTCREATEVIEWPORT` is off while it first opens. The paper size comes from the layout's own
`GetPaperSize`. When the plotter is not set up, it is read from the paper's full name, which holds the size
(`ISO_full_bleed_A3_(420.00_x_297.00_MM)`).

</details>

---

## 4. Drawing settings, and styles

> Set this drawing up in millimetres at 1:50, with 2.5 mm text.

| Tool | Level | What it does |
|---|---|---|
| `autocad_drawing_setup` | Change | Units, precision, the drawing scale and all that follows from it, object snaps, point style, linetype scale, limits. `dry_run` shows the plan |
| `autocad_create_styles` | Change | Text, dimension, multileader and table styles, with real values |

Give the scale once. With `scale="1:50"`, `DIMSCALE`, `LTSCALE` and the annotation scale follow. With `paper_text_height=2.5` too, the text height
(`TEXTSIZE`) is set for the model: 125 at 1:50. Every call tells the old value beside the new one.

- A new **dimension style** holds its own settings. The drawing's own dimension settings are put back afterwards.
- A new **multileader style** is the owner's TLD label, unless you ask for something else. A new **table style** keeps its text in the vertical
  middle of each cell. Both need the plug-in ([D-104](DECISIONS.md)).
- Heron cannot make a **plot style table** (a CTB file). `autocad_page_setup` sets one that is there ([D-105](DECISIONS.md)).

These two tools need only Changes, because they write only from a fixed list of drafting settings. They cannot save a file or run a command
([D-28](DECISIONS.md)). `autocad_set_variable` sets **any** AutoCAD setting, so it needs Admin. The list is in
[`tools/settings.py`](../src/autocad_mcp/tools/settings.py).

---

## 5. An IFC or Revit export into a shop drawing

An export lands as geometry, not as a drawing. Its layers are called `IfcWallStandardCase`, or everything is on layer 0. Colour, linetype and
lineweight are set on every object, so a change to a layer seems to do nothing. Flat work has odd heights, so trim and hatch go wrong.

Ask in this order:

1. *"Do a dry run: put this import on our layers."* Read the counts and agree them.
2. *"Now do it, and set everything to ByLayer."*
3. *"Flatten it to level 0 and take everything off layer 0."*
4. *"Check it against our layer standard."*

| Tool | Level | What it does |
|---|---|---|
| `autocad_remap_layers` | Change | Puts every object on the right layer, and makes those layers with their colour, linetype, lineweight, description and plot setting |
| `autocad_tidy_entities` | Change | Clears the colours set on single objects, flattens to one level, moves objects off layer 0, deletes leftovers with no length |
| `autocad_merge_layers` | Change | For three names of one layer: everything moves to the one, inside blocks too, and the empty old layers go. Needs `confirm=true` ([D-81](DECISIONS.md)) |
| `autocad_check_standards` | Read | Says what is still not to the standard |

**The first two show a dry run unless you say otherwise** (`dry_run=true` is their default). Read the counts and `by_rule`, then run again with
`dry_run=false`.

```python
autocad_remap_layers(preset="ifc", unmatched_layer="X-REVIEW")              # look
autocad_remap_layers(preset="ifc", unmatched_layer="X-REVIEW", dry_run=false, set_bylayer=true)
autocad_tidy_entities(flatten_z=0, off_layer_0="X-REVIEW", dry_run=false)
autocad_check_standards(rules={"require_bylayer_color": true, "forbid_entities_on_layer_0": true})
```

### Which layer things go to

| Give | What it is |
|---|---|
| `layer_standard="office"` | Your office's own layer list, once it is loaded: [07](07-drafting-rules.md#the-office-layer-standard) |
| `rules`, or `rules_path` to a JSON file | Your own rules for this job |
| `preset="ifc"` | A **starting point, not a standard**: the usual IFC and Revit names go to layers such as `A-WALL`, `M-HVAC-DUCT`, `E-CABL-TRAY` and `S-BEAM` |

A rule can look at these. A rule with none of them is refused, because it would move the whole drawing to one layer:

| Key | Looks at |
|---|---|
| `name_like` | The object's layer **or** its block name. An export puts the type in one or the other |
| `source_layer`, `block_name` | Only the layer, or only the block name |
| `entity_type` | The kind of object |
| `source_color` | The object's own colour |
| `text_contains` | The words in a text |

Wildcards work, and a regular expression between slashes (`/.../`). The **first** rule that fits wins, so the order matters. `color` in a rule is the
colour of the **new layer**, not of the object.

### What flatten leaves

3D polylines, solids, dimensions, vertical lines and tilted work are not flattened. The answer names them.

### After it

Save the layers as a layer state (`autocad_layer_states` with `action="save"`), so the issue set-up comes back in one call.
`autocad_isolate_layers` hides everything but one service while you work on it, and puts it all back.

---

## 6. `autocad_sequence`: AutoLISP's `progn`

For AI agents. A sheet is a few calls that only make sense together. `autocad_sequence` takes the list, **checks every step before the first one
runs**, and gives each step's own answer.

```python
autocad_sequence(steps=[
  {"tool": "autocad_create_layout",     "args": {"name": "E-101", "paper_size": "A1"}},
  {"tool": "autocad_place_title_block", "args": {"block": "TTLB-A1", "attributes": {"DWG_NO": "E-101"}}},
  {"tool": "autocad_add_viewport",      "args": {"view_name": "GROUND-FLOOR", "scale": "1:100"}},
])
```

- **It cannot do more than Changes allows.** A step that saves, plots, runs a command or AutoLISP is refused, and so is a sequence in a sequence
  ([D-29](DECISIONS.md)).
- **It stops at the first step that fails** (`stop_on_error=true`). `dry_run` checks everything and runs nothing. `quiet` gives counts and handles
  only.
- **Undo:** each step is its own undo step, so Ctrl+Z takes them back one at a time. With **Ask to Keep** on, Discard takes back the whole call. A
  step that replaces objects (join, explode, a solid cut) makes the whole call one undo question ([D-140](DECISIONS.md)).

| For | Use |
|---|---|
| a few steps that belong together | `autocad_sequence` |
| hundreds of objects | `autocad_batch_draw`. It is far faster |
| a prepared job in a file, with hundreds of steps | `autocad_play_steps`. **Since 1.11.0.** It has no single undo, so save the drawing first ([D-176](DECISIONS.md)) |

---

## 7. A whole sheet, start to finish

```python
autocad_status()                                              # units, and the UCS
autocad_drawing_setup(units="millimeters", scale="1:100", paper_text_height=2.5)
autocad_save_view(name="GROUND-FLOOR", handles=["1A0", "1A4"], pad=500)
autocad_sequence(steps=[
  {"tool": "autocad_create_layout",     "args": {"name": "A-101", "paper_size": "A1",
                                                 "plot_style_table": "monochrome.ctb",
                                                 "title_block_width": 180}},
  {"tool": "autocad_place_title_block", "args": {"block": "TTLB-A1", "layer": "G-TTLB",
                                                 "attributes": {"DWG_NO": "A-101", "SCALE": "1:100"}}},
  {"tool": "autocad_add_viewport",      "args": {"view_name": "GROUND-FLOOR", "scale": "1:100",
                                                 "title_block_width": 180, "gap": 2,
                                                 "layer": "G-VPRT"}},
])
autocad_preview()                                             # look before saying it is done
autocad_save_drawing()                                        # the PDF is made from the saved file
autocad_publish_pdf(path="D:/Job/Issue/A-101.pdf", layouts=["A-101"])
```

The last two need **Publish** on. The prompt `make_sheet` gives an AI agent the same steps.

---

## 8. A whole drawing list in one call

> Make these sheets on A1 with our title block TTLB-A1. Do a dry run first.

Give Claude the list, with a number, a title, a scale and a view for each sheet. Save the views first
([section 2](#2-one-location-used-everywhere)).

```python
autocad_sheet_set(
  sheets=[
    {"number": "M-101", "title": "GROUND FLOOR HVAC", "scale": "1:100", "view": "GF-HVAC"},
    {"number": "M-102", "title": "FIRST FLOOR HVAC",                    "view": "FF-HVAC"},
    {"number": "M-001", "title": "COVER SHEET"},
  ],
  paper_size="A1", title_block="TTLB-A1", title_block_width=180,
  attributes={"PROJECT": "VILLA 12", "DATE": "2026-11-21", "REV": "P01"},
  viewport_layer="G-VPRT", title_block_layer="G-TTLB",
)
```

| For each row | What Heron makes |
|---|---|
| always | A sheet with that number as its name, set up for plotting, with the title block in the corner |
| with a view | A locked viewport on that view, at the row's scale, with its annotation scale |
| with a view and no scale | The largest standard scale that fits. That scale goes in the title block |
| with no view | A sheet and a title block only, for a cover or a legend |

The title block's `DWG_NO`, `TITLE` and `SCALE` are filled. If your title block uses other names, give them in `number_tag`, `title_tag` and
`scale_tag`.

- **The list is checked first.** A number used twice or already a sheet, a scale it cannot read, a view or a title block that is not there: Heron
  says every problem and makes nothing. `dry_run=true` shows the plan.
- **One undo.** One Ctrl+Z, or Discard, takes the whole set back. If AutoCAD refuses a sheet part-way, Heron stops and tells which sheets are made
  and why.
- **From a sheet you already have.** `template_layout` copies it for each new sheet, title block and all, with its own paper and plotter unless you
  give others.

Then look at a sheet with `autocad_preview`, and make the PDF.

---

## 9. One PDF of many drawings

> Publish all the sheets to one PDF.

> One PDF of every drawing in the folder D:\Job\Issue.

Changes and Publish must be on. **Save the drawing first**: Heron makes the PDF from the saved file, and refuses a drawing with changes that are not
saved.

```python
autocad_publish_pdf(path="D:/Job/Issue/M-100 set.pdf")                                 # every sheet of the open drawing
autocad_publish_pdf(path="D:/Job/Issue/Set.pdf", layouts=["M-101", "M-102"])           # only these
autocad_publish_pdf(path="D:/Job/Issue/All.pdf", folder="D:/Job/Issue")                # every drawing in a folder
```

With `folder`, `recursive=true` takes its sub-folders too. `drawings=[...]` takes a list, in your order ([D-91](DECISIONS.md)). A folder's drawings
go in name order, M-2 before M-10, each with its sheets in tab order. `layouts` then takes the sheets with those names from every drawing.

**Every drawing is checked before anything is plotted.** One that is open with changes not saved, or that has an xref whose file is not there, is
named, and nothing is published. The xrefs of an xref are checked too. An unloaded xref is left as it is. Save the drawing, mend the path with
`autocad_manage_xref`, or unload the xref, then publish again. A plug-in too old to publish many drawings is refused before anything is published.

**Replacing a PDF** needs `overwrite=true`. **Since 1.11.0** the new PDF is made beside the old one, and takes its place only when it is whole. If
the old one is open in a viewer, the new one is kept as `<name> (new).pdf`, and the answer says so ([D-167](DECISIONS.md)). With 1.10.0 or older, use
a new file name each time.

**A long set.** 1.10.0 waits only 5 minutes: [what to do then](TROUBLESHOOTING.md#a-pdf-that-takes-more-than-5-minutes). 1.11.0 waits 30; a set that
long has not been run in AutoCAD yet (CK14).

---

**Next:** [10 - Geometry, annotation and 3D](10-geometry-annotation-3d.md) · [Every sheet tool](tools/sheets-and-printing.md) ·
[All documents](README.md)
