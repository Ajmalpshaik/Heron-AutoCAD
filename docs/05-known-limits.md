# 05 - Known limits and traps

Everything known that Heron AI for AutoCAD cannot do, does differently from what you expect, or that went wrong
before: what you see, why, and what to do. It is for a modeller who wants the full story and for anyone who works on
the code.

**Only want the short version?** [What Heron cannot do](guides/what-heron-cannot-do.md). **Heron shows a message?**
[Help](TROUBLESHOOTING.md) lists every message with its fix.

## Find your problem

The sections stand in the order the limits were found, and their numbers never change, because the code and other
pages name them. Look here first.

### By what you see

| What you see | Section |
|---|---|
| A chat is refused: another chat uses this AutoCAD | [4](#4-two-sessions-on-one-autocad) |
| Heron cannot reach an AutoCAD that is open | [7](#7-autocad-lt) (LT), [8](#8-run-as-the-same-user-level) (Administrator) |
| "AutoCAD stayed busy", or "Outcome unknown" | [24](#24-a-busy-autocad-turns-calls-away) |
| A command waited for a click or an answer | [21](#21-a-command-left-waiting-does-not-finish) |
| AutoLISP is refused, or does nothing | [3](#3-long-autolisp-fails-silently) |
| A box you opened yourself closes at once | [25](#25-the-dialog-watch-closes-every-new-box-in-a-job) |
| "The active drawing changed", or a change is refused after a switch, a save or a close | [31](#31-drawing-events-and-the-wrong-drawing-guard) |
| Ctrl+Z does nothing, or takes back only a look | [14](#14-a-look-can-leave-an-empty-undo-step), [26](#26-a-job-that-changed-nothing-may-still-leave-an-undo-step) |
| "Undo that" is refused, or takes back too much | [46](#46-a-call-you-stop-in-the-chat-has-its-own-limits) |
| You stopped a job half-way | [46](#46-a-call-you-stop-in-the-chat-has-its-own-limits), [39](#39-bringing-objects-back-disconnecting-in-a-job-and-the-shared-log-have-their-own-limits) |
| Objects you wanted back did not come back | [39](#39-bringing-objects-back-disconnecting-in-a-job-and-the-shared-log-have-their-own-limits), [41](#41-undo-the-whole-change-and-old-style-polylines-have-their-own-limits) |
| A PDF is wrong, old, or was not made | [20](#20-the-tools-from-the-adn-devtech-study-have-their-own-limits), [5](#5-pdf-on-autocad-2027), [6](#6-plot-styles-on-this-pc) |
| The picture of a sheet does not show small text | [33](#33-one-preview-picture-cannot-show-a-whole-big-sheets-small-text) |
| The preview shows no sun and no shadows | [33](#33-one-preview-picture-cannot-show-a-whole-big-sheets-small-text), [22](#22-lights-materials-the-saved-3d-view-and-the-render-set-up-have-their-own-limits) |
| Making a sheet or a viewport hangs | [23](#23-sheets-with-a-heavy-3d-xref-and-a-paper-space-that-will-not-answer) |
| The screen flicks between Model and the sheet | [37](#37-the-fixes-of-2026-12-02-have-their-own-limits) |
| A scale is refused | [16](#16-a-scale-is-written-as-on-the-sheet) |
| A text is not found, or the count looks too low | [44](#44-finding-text-and-listing-by-a-class-name-have-their-own-limits), [38](#38-text-inside-blocks-and-erasing-by-a-rule-have-their-own-limits) |
| A layer is not deleted | [42](#42-what-stops-a-layer-from-being-deleted-is-not-all-seen-beforehand) |
| Trim, fillet, join or stretch refuses an object | [29](#29-the-everyday-2d-edits-have-their-own-limits) |
| An imported PDF has no lines, or the wrong size | [36](#36-pdf-import-has-its-own-limits) |
| Excel changed a number to a date or a time | [27](#27-attribute-sheets-folder-checks-and-the-companion-page-have-their-own-limits) |
| Some steps ran, and one only looked | [43](#43-what-a-sequence-or-a-saved-command-does-not-tell), [40](#40-a-long-job-played-from-a-file-has-its-own-limits) |

### By subject

| Subject | Section |
|---|---|
| **AutoCAD releases and connection** | [7 AutoCAD LT](#7-autocad-lt), [8 Administrator](#8-run-as-the-same-user-level), [11 Other programs](#11-com-is-still-open-to-other-programs), [13 Only 2027 was run](#13-proven-live-on-autocad-2027-only) |
| **Several chats, several drawings** | [4 Two chats](#4-two-sessions-on-one-autocad), [31 The wrong-drawing guard](#31-drawing-events-and-the-wrong-drawing-guard), [28 Copy between drawings](#28-attributes-excel-tables-and-the-copy-between-drawings-have-their-own-limits) |
| **Busy, boxes and commands** | [24 Busy](#24-a-busy-autocad-turns-calls-away), [25 Boxes](#25-the-dialog-watch-closes-every-new-box-in-a-job), [21 A command left waiting](#21-a-command-left-waiting-does-not-finish), [3 Long AutoLISP](#3-long-autolisp-fails-silently), [12 Never sent twice](#12-escape-hatches-can-still-be-re-run-when-busy) |
| **Undo, Keep and stopping** | [14 After a look](#14-a-look-can-leave-an-empty-undo-step), [26 Empty undo steps](#26-a-job-that-changed-nothing-may-still-leave-an-undo-step), [39 Bringing back](#39-bringing-objects-back-disconnecting-in-a-job-and-the-shared-log-have-their-own-limits), [41 Undo the whole change](#41-undo-the-whole-change-and-old-style-polylines-have-their-own-limits), [46 Stopping a call](#46-a-call-you-stop-in-the-chat-has-its-own-limits) |
| **Long jobs** | [40 A job from a file](#40-a-long-job-played-from-a-file-has-its-own-limits), [43 Sequences and saved commands](#43-what-a-sequence-or-a-saved-command-does-not-tell) |
| **2D drawing and editing** | [18 Splines, multilines, wipeouts, batches](#18-the-2026-10-28-drafting-tools-have-their-own-limits), [29 Trim, fillet, join, stretch](#29-the-everyday-2d-edits-have-their-own-limits), [35 Overkill and boundary](#35-overkill-boundary-etransmit-underlays-and-clips-have-their-own-limits), [37 Hatch islands](#37-the-fixes-of-2026-12-02-have-their-own-limits), [45 Flatten and break at blocks](#45-flatten-break-at-blocks-and-find-and-replace-have-their-own-limits), [41 Old-style polylines](#41-undo-the-whole-change-and-old-style-polylines-have-their-own-limits) |
| **Text, tables and styles** | [44 Finding text](#44-finding-text-and-listing-by-a-class-name-have-their-own-limits), [45 Find and replace](#45-flatten-break-at-blocks-and-find-and-replace-have-their-own-limits), [38 Text in blocks](#38-text-inside-blocks-and-erasing-by-a-rule-have-their-own-limits), [34 Multileader and table styles](#34-multileader-and-table-styles-and-plot-style-tables), [28 Excel tables](#28-attributes-excel-tables-and-the-copy-between-drawings-have-their-own-limits) |
| **Dimensions** | [17 Ordinates](#17-ordinates-measure-from-the-ucs-origin), [18 Dimensions in a batch](#18-the-2026-10-28-drafting-tools-have-their-own-limits) |
| **Layers, and erasing** | [42 Deleting a layer](#42-what-stops-a-layer-from-being-deleted-is-not-all-seen-beforehand), [38 Erasing by a rule](#38-text-inside-blocks-and-erasing-by-a-rule-have-their-own-limits) |
| **Blocks and attributes** | [28 ATTSYNC](#28-attributes-excel-tables-and-the-copy-between-drawings-have-their-own-limits), [27 Attribute sheets](#27-attribute-sheets-folder-checks-and-the-companion-page-have-their-own-limits), [38 Text inside blocks](#38-text-inside-blocks-and-erasing-by-a-rule-have-their-own-limits) |
| **Xrefs, underlays, images, eTransmit** | [35 Clips, underlays, eTransmit](#35-overkill-boundary-etransmit-underlays-and-clips-have-their-own-limits), [20 The xref tree](#20-the-tools-from-the-adn-devtech-study-have-their-own-limits), [23 A heavy xref](#23-sheets-with-a-heavy-3d-xref-and-a-paper-space-that-will-not-answer) |
| **Sheets, scale, PDF and preview** | [5](#5-pdf-on-autocad-2027) and [20 PDF](#20-the-tools-from-the-adn-devtech-study-have-their-own-limits), [6 Plot styles](#6-plot-styles-on-this-pc), [16 Scale](#16-a-scale-is-written-as-on-the-sheet), [23 Sheets](#23-sheets-with-a-heavy-3d-xref-and-a-paper-space-that-will-not-answer), [33 Preview](#33-one-preview-picture-cannot-show-a-whole-big-sheets-small-text), [36 PDF import](#36-pdf-import-has-its-own-limits) |
| **3D** | [19 Solid edits and super hatch](#19-the-plug-in-operations-3d-edits-super-hatch-have-their-own-limits), [32 Ducts, spools, flat views, sections](#32-3d-for-mep-duct-runs-spools-flat-views-sections-surfaces-meshes-have-their-own-limits), [15 Visual styles](#15-a-visual-style-is-read-back-only-through-the-plug-in), [22 Lights, materials, render set-up](#22-lights-materials-the-saved-3d-view-and-the-render-set-up-have-their-own-limits) |
| **Checks, folders and files** | [30 Files read with AutoCAD closed](#30-files-read-with-autocad-closed-the-reference-standard-and-shared-check-lists), [27 Folder checks](#27-attribute-sheets-folder-checks-and-the-companion-page-have-their-own-limits), [20 Drawing report](#20-the-tools-from-the-adn-devtech-study-have-their-own-limits) |
| **Developers only** | [1 Reinstalling](#1-reinstalling-while-the-server-runs), [2 Restart after an edit](#2-a-code-change-is-not-live-until-restart), [9 A broken `.venv`](#9-a-broken-venv-after-moving-pcs-or-users), [10 Live scripts](#10-live-scripts-need-heron-connected) |

### Words used on this page

| Word | Meaning |
|---|---|
| **NOT RUN** | Written and tested offline, never tried in AutoCAD. The row, for example AE1, is in [NEEDS-CHECKING](NEEDS-CHECKING.md) |
| **D-numbers** | The [decision](DECISIONS.md) that says why. v1.11.0, the newest release, holds everything up to D-212. D-160 and higher are **not in v1.10.0 or older** |
| **The plug-in, the server** | The two parts of Heron: the one inside AutoCAD, and the one Claude starts. Each has its own version |
| **COM** | The way other programs drive AutoCAD. Heron's server uses it for most of its work |
| **`--no-bridge`** | A developer's start of the server without the plug-in |

---

## 1. Reinstalling while the server runs

*For developers.*

- **What you see:** pip stops half-way, and the next start fails on `import autocad_mcp`.
- **Why:** a running server keeps `.venv\Scripts\autocad-mcp.exe` locked. pip has by then deleted
  `_editable_impl_autocad_mcp.pth` and left a folder whose name lost its first letter, such as
  `~utocad_mcp-1.0.0.dist-info`.
- **What to do:** never run `pip install -e .` (or `.[dev]`) while any `autocad-mcp` server runs. To add another
  package, install it by its own name.

**To repair it:**

1. Make the `.pth` file again in `.venv\Lib\site-packages\`. It holds the full path of the `src` folder, with
   backslashes and no line end.
2. Give the dist-info folder its first letter back: `autocad_mcp-1.0.0.dist-info`.

## 2. A code change is not live until restart

*For developers.* A server that was started before an edit keeps running the old code. Restart the Claude session, or
connect the MCP server again, after any change in `src/`.

## 3. Long AutoLISP fails silently

- **What you see:** `autocad_run_lisp` refuses a long expression. Before the limits below, AutoCAD did nothing and
  gave no error.
- **Why:** AutoCAD 2027 never comes back from a line of more than 2,046 characters, so `autocad_send_command` refuses a
  line of more than 2,000. Longer text was dropped near 3,600 characters without a word, and in AutoCAD 2027 already
  near 3,000.
- **What to do:** write helpers with `defun` as separate top-level forms. The server cuts long code between those
  forms into pieces under 700 characters and runs them in order as one undo step ([D-76](DECISIONS.md)).

| Limit | What happens |
|---|---|
| One form over 1,450 characters | Refused, never cut. It was 1,750 up to v1.10.0, and AutoCAD 2027 **freezes** on a form of more than about 1,540 there ([D-202](DECISIONS.md)) |
| Over 12,000 characters, or 20 pieces, in one call | Refused |
| A piece fails | The pieces after it are not sent; those before it have run. AutoCAD's own message and the piece number come at once in `lisp_error` |
| A piece waits for input, or runs very long | The answer comes after 10 seconds and says so. Count what landed before you send it again |
| A `(command ...)` split over two forms | The first piece is cancelled and the rest is not sent. Keep a command and all its answers in one form ([21](#21-a-command-left-waiting-does-not-finish)) |

Seen working in AutoCAD 2027 (Z2 to Z4, AW1, AW2).

<details><summary>A batch of objects: how long its pieces are</summary>

`autocad_batch_draw` types its own AutoLISP. Through the plug-in the pieces are up to 1,500 characters, because the
plug-in says it types that much (`quietLimit`); over COM, and with an older plug-in, they stay under 600
([D-98](DECISIONS.md), #45). In AutoCAD 2027 every piece of that length arrived (AJ6, AJ7).

A piece that never arrived shows as `missing` in the answer, with a hint. A piece cut short on the way leaves its
brackets open: AutoCAD waits at a `(_>` prompt, and the batch ends after its 60 seconds. Press Esc, then read the
drawing back.

</details>

## 4. Two sessions on one AutoCAD

- **What you see:** the second chat is refused with "This AutoCAD is in use by another chat."
- **Why:** two chats in one AutoCAD would disturb each other. One switches the drawing and breaks the other's work.
  Since the first release the plug-in lets one chat in at a time ([06](06-heron-plugin.md#5-one-chat-at-a-time)).
- **What to do:** press **Free this AutoCAD**, or see [Several AutoCADs](guides/several-autocads.md).

**What is left:**

- **Claude Desktop and the HTTP transport** serve several chats from one server, so those chats count as one and are
  not kept apart. Agree which one works.
- **With `--no-bridge`** nothing keeps two chats apart.
- **The other chat gets in after 3 quiet minutes.** When you come back, check the active drawing first.

## 5. PDF on AutoCAD 2027

**Fixed before the first release.** `Plot.PlotToFile(path, "DWG To PDF.pc3")` gives a bare "Exception occurred" in
AutoCAD 2027. `autocad_export` sets the plotter on the layout first and then plots with the path only;
`PublishToWeb PNG.pc3` goes the same way. `tests/test_export.py` keeps it so. Working on the export code? Keep that
order.

For the limits of a PDF of several sheets, see [20](#20-the-tools-from-the-adn-devtech-study-have-their-own-limits).

## 6. Plot styles on this PC

A plot style table belongs to the PC, not to the drawing. **`monochrome.ctb` is not on every PC**: the PC Heron is
made on has only an office's own `.ctb` tables. Give `autocad_page_setup` a name that stands in AutoCAD's own Page
Setup list. Heron cannot make a table ([34](#34-multileader-and-table-styles-and-plot-style-tables)).

## 7. AutoCAD LT

Not supported, in any version: LT has no COM Automation server, so nothing outside can drive it ([SETUP](SETUP.md)).

## 8. Run as the same user level

- **What you see:** Heron does not find an AutoCAD that is open.
- **Why:** Windows does not let a normal program connect to one that runs as Administrator.
- **What to do:** start AutoCAD and Claude in the same way, both normal.

## 9. A broken `.venv` after moving PCs or users

*For developers.* A `.venv` made under another Windows user or folder does not start.

1. Build it again: `python -m venv .venv`, then `.venv\Scripts\python.exe -m pip install -e ".[dev]"`.
2. Check the path in `.mcp.json`, in `.codex/config.toml` and in the Claude Desktop config.

## 10. Live scripts need Heron connected

*For developers.* The two do not go the same way:

| Script | Before you start it |
|---|---|
| `tools/smoke_test.py` | It goes through the padlocks as Claude does. Press **Heron**, and turn on **Changes** and **Admin** (it sets a variable, sends commands and runs AutoLISP). Without the plug-in, set `HERON_AUTOCAD_BRIDGE=off` for that run |
| `tests/test_live.py` | Heron is not needed, only AutoCAD with a drawing open. `tests/conftest.py` switches the plug-in's checks off for every test, so **no padlock stops these tests** |

## 11. COM is still open to other programs

The padlocks stop Heron. They do not stop another program that drives AutoCAD over COM.

## 12. Escape hatches can still be re-run when busy

**Closed in v1.8.0, but not run in AutoCAD yet** (Z1, Z10). A typed UNDO could be sent a second time when AutoCAD said it
was busy ([D-15](DECISIONS.md)). Now an UNDO, U, REDO, MREDO or OOPS counts as written just before it is sent, and so
does the UNDO that Discard uses. A busy signal after it gives "Outcome unknown", never a second send
([D-76](DECISIONS.md)). Read the drawing back when you see that.

## 13. Proven live on AutoCAD 2027 only

Heron has run only in AutoCAD 2027, and only the rows marked PASS in [NEEDS-CHECKING](NEEDS-CHECKING.md) were seen
working there: 768 of 1069. 291 rows were never run. The builds for 2020, for 2021 to 2024 and for 2025 to 2026 compile and pass
their offline tests, but were never run in those AutoCADs (groups B, C and BN).

## 14. A look can leave an empty undo step

- **What you see:** one Ctrl+Z after Claude only looked seems to do nothing.
- **Why:** a look can leave an undo step. The plug-in turns undo recording off while Heron reads
  ([D-34](DECISIONS.md)), but when AutoCAD is in the middle of a command it waits 2 seconds and then reads without
  that.
- **What to do:** press Ctrl+Z again, or check the number of objects.

Since 1.11.0 a look made by the plug-in leaves no step. What still leaves one is a list of the objects one by one, and a
picture leaves two ([D-191](DECISIONS.md)). Seen in AutoCAD 2027: the third Ctrl+Z after three looks took the change
(A31). More in [26](#26-a-job-that-changed-nothing-may-still-leave-an-undo-step).

## 15. A visual style is read back only through the plug-in

- **What you see:** `autocad_set_3d_view` answers with a `visual_style_warning`, or with `visual_style_found` empty.
- **Why:** the tool types the VSCURRENT command ([D-35](DECISIONS.md)). AutoCAD has no variable that says which style
  is on, so the plug-in reads it ([D-86](DECISIONS.md)). What it reads can come from the viewport's saved record and
  be behind the screen; `visual_style_found_from` says when.
- **What to do:** look with `autocad_preview`: the screen is the proof. With `--no-bridge` that is the only way.

A style that AutoCAD would not take is in `not_set`. AutoCAD 2027 took all ten and read each back as set (E34, AE1); the
screen itself was not looked at.

## 16. A scale is written as on the sheet

`scale=10` is refused, since it could mean 1:10 or 10:1 ([D-36](DECISIONS.md)). Write `'1:10'`, or `'10:1'` for an
enlargement. A plain ratio of 1 or less, such as 0.02 for 1:50, still works.

## 17. Ordinates measure from the UCS origin

- **What you see:** `autocad_dimension_run(mode="ordinate")` refuses your datum.
- **Why:** AutoCAD measures ordinates from the origin of the UCS ([D-37](DECISIONS.md)), so the datum must be there.
- **What to do:** use the `autocad_set_ucs(mode="origin", ...)` call that the refusal gives. It moves the origin.
- **Not checked for overlaps:** AutoCAD's size for an ordinate dimension reaches back to the origin, so the overlap check
  leaves it out, says how many it left out, and never calls that a pass ([D-208](DECISIONS.md)). Look at those yourself.

## 18. The 2026-10-28 drafting tools have their own limits

Splines, multilines, wipeouts, pattern and linetype files, and drawing in a batch. Seen working in AutoCAD 2027 (group G);
only `autocad_create_hatch_pattern` is NOT RUN (G10).

| Tool | What to know |
|---|---|
| `autocad_add_wipeout` | Draws where the work is, as WIPEOUT does: in model space on the Model tab or inside an active viewport, else on the sheet. Edges are straight only. A boundary polyline from the other space, or on a flipped or tilted plane, is refused: give the corners as points. Only the plug-in can make one (since v1.9.2, [D-156](DECISIONS.md), #291) |
| `autocad_draw_multiline` | With `closed=true` the plug-in closes it as MLINE does, with a mitred last corner. Without the plug-in the first point is repeated and that corner overlaps: the answer says `"mitred": false` and why ([D-97](DECISIONS.md)) |
| `autocad_draw_spline`, `autocad_edit_spline` | `method="control_points"` and every edit need the plug-in. A spline drawn by control points has no fit points, so `autocad_edit_spline` refuses it |
| `autocad_batch_draw` | A `hatch` is a SOLID fill of its own outline, tied to no object. Patterns: `autocad_add_hatch`. A `dimension` is linear only; radial, diameter and angular: `autocad_add_dimension` ([D-96](DECISIONS.md)) |
| `autocad_create_linetype` | The gap for the text is an estimate from the letters' widths in Arial. A wider font can crowd the dashes: give `text_width`. Up to v1.10.0 it was 0.9 x the height for each letter, too little for CHWS (#462). With a text style of fixed height the text is scaled from that height when the linetype is loaded; with `load=false` a style of height 0 is assumed |
| `autocad_create_hatch_pattern` | Puts its folder on AutoCAD's support path, and it stays there, in your profile ([D-39](DECISIONS.md)) |

**On a turned or flipped UCS:**

- A **flipped** UCS (its Z points down) refuses text, mtext, dimensions, dimension runs, multileaders, tables, blocks,
  xrefs and super hatches with `coords="ucs"`: they would read mirrored ([D-96](DECISIONS.md)).
- A batch `dimension` drawn with `coords="ucs"` on a turned UCS takes that UCS as its text direction, as DIMLINEAR
  does (DXF group 51). One drawn with world coordinates does not. How the turned text looks was not looked at yet (AI6).

## 19. The plug-in operations (3D edits, super hatch) have their own limits

The plug-in does these through AutoCAD's .NET API, so they need it ([D-40](DECISIONS.md)). An older plug-in says that
it does not have the operation and nothing is sent; with `--no-bridge` they cannot run. Seen working in AutoCAD 2027
(groups H and AR). NOT RUN: a Discard after such a job (H12, AR13), and an older plug-in (H1).

| Job | What to know |
|---|---|
| Edge and face **numbers** | They hold only while the solid is unchanged. After a fillet, a shell or a press-pull, list them again |
| Edge and face **words** (`top`, `vertical`, `front` ...) | They go by the solid's box, and take flat faces only. A step half-way up is not `top`; a cone's side or the inside of a bowl has no word. Pick those by number |
| Chamfer | Measured from one face, as AutoCAD's own: its edges must be on that face |
| Press-pull | Moves flat faces only |
| Loft | Makes a solid from closed outlines. Open ones are refused unless `surface=true`, which makes a surface ([32](#32-3d-for-mep-duct-runs-spools-flat-views-sections-surfaces-meshes-have-their-own-limits)) |
| Loft and thicken | Keep their outlines and surfaces, as with DELOBJ off |
| `autocad_thicken_surface(both_sides=true)` | The thickness is shared between the two sides: 20 gives 10 each side (measured in AutoCAD 2027, H9) |
| Pyramid | Stands straight up from its base. Turn or move it afterwards |
| Polysolid | The path must be flat in plan, and the wall a plain rectangle going straight up. A path that turns tighter than the wall is wide, or crosses itself, is refused. It has no POLYSOLID grips: edit its faces, or draw it again |
| `autocad_edit_solid_faces(action="taper")` | A positive angle leans in, as in SOLIDEDIT (seen in AutoCAD 2027, AR9). Read `volume_after`: smaller is in |
| Rotating, copying and colouring a face | Not built |
| Imprint | Keeps the objects it presses on. Takes lines, arcs, circles, polylines, splines, regions and solids, not text or blocks |
| Separate | Keeps the solid as one of the pieces. Pieces that touch, even at an edge, stay one |

Pyramid, polysolid and the face edits: [D-112](DECISIONS.md), [D-113](DECISIONS.md).

**Super hatch.** The outline must lie flat in plan (world XY). At most 10,000 tiles. They are placed over the
outline's whole box and clipped, so a thin L shape carries hidden tiles too. Arcs in the outline become short straight
steps, as XCLIP stores any boundary: within 1/10,000 of the outline's size (2 mm in a 20 m room) for a circle and a
polyline's arcs, 16 steps for each segment of an old-style 2D polyline, 128 round a spline. AutoCAD clips
a **picture** inside a block to the rectangle round the outline only, so Heron gives each picture the outline crosses a
clip of its own (since 1.11.0). Up to 1.10.0 the pictures show in the missing corner of an L-shaped room too. The pictures
of an xref used as the tile still do, in every version ([#477](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/477)).

**Undo and disconnect.** One Ctrl+Z takes back a whole plug-in operation (seen with a fillet, H3). An operation
keeps the AutoCAD for its chat as long as it runs, and checks the padlock again when it starts. It may wait up to 30
seconds for AutoCAD to be free, and a disconnect in those seconds does not stop it.

## 20. The tools from the ADN-DevTech study have their own limits

PDF of several sheets, the xref tree, the drawing report, the name of a busy command, and Plant 3D. Seen working in
AutoCAD 2027: the first three (I1 to I4). NOT RUN: the padlock before a PDF, the busy message, and memory over a long run
(I5 to I7). Plant 3D was never tried.

**`autocad_publish_pdf`** ([D-41](DECISIONS.md)):

- **It publishes the drawing as last saved.** Save first, or it is refused.
- **Each sheet uses its own page setup.** One whose page setup has no paper for PDF comes out on the publisher's
  default.
- **Replacing a PDF** (`overwrite=true`) does not work with v1.10.0 or older: the old PDF stays, and the server says
  "NOT published". Publish to a new file name. Since 1.11.0 it works ([D-167](DECISIONS.md), BU1 to BU4).
- **A PDF that is open in a viewer stays,** and the new one is kept beside it as `<name> (new).pdf` (since 1.11.0).
  Heron checks that the new file is a PDF, not how many pages it has. If AutoCAD itself stops part-way, a folder that
  begins with `~heron-` can stay beside the PDF: look in it before you delete it. NOT RUN: a publish cancelled part-way
  (BU5), and one to a network drive or a OneDrive folder (BU6).
- **With `include_model=true` the Model page can miss what was drawn last.** It happens when that page's setup plots the
  extents: AutoCAD's stored ones can be behind, and the publisher goes by them. The answer says when that can be. For a
  Model page that must be whole, use `autocad_export`
  ([#486](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/486)).
- **AutoCAD ended by itself once, inside its own publisher.** The cause is not known. Save your other drawings before you
  publish ([#487](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/487)).

**The others:**

- **`autocad_xref_tree`** looks for the file at its full path, then from the drawing's folder, then by its bare name
  beside the drawing. It does not look along AutoCAD's support path; an xref found only there still reads `loaded`,
  because AutoCAD says so. Overlay or attach is not shown, since COM does not say.
- **`autocad_drawing_report`** counts model space by type up to 50,000 objects, then gives the total only.
- **The busy message** names the command only when the plug-in saw it start. One that ran before Heron loaded, or a
  box, is told as "a command or a dialog box may be open" (more in [24](#24-a-busy-autocad-turns-calls-away)).
- **Plant 3D:** treat pipes, valves and equipment as read-only. They are .NET objects that AutoLISP `entmod` and
  `entmake` cannot change, so `autocad_run_lisp` has no effect on them, and Heron's other tools were not tried on
  them.

## 21. A command left waiting does not finish

- **What you see:** the answer says that Heron ended a command that waited for a click or an answer (`cancelled_command`).
  Up to Heron 1.10.0 AutoCAD sat in the command until someone pressed Esc (#468, [D-210](DECISIONS.md)).
  Or the command says "Too many objects selected for INTERSECT".
- **Why:** `autocad_run_lisp` gets its value by typing a second expression. If the first one leaves a command waiting
  (DVIEW, CAMERA, any `(command ...)` that lacks its last answer), the second one is typed into that prompt. Running
  object snaps also catch typed points.
- **What to do:** ask for it again with every answer in it. If you want to click yourself, say so: Claude then passes
  `wait_for_modeller=true`, and Heron waits for you. With Heron 1.10.0 or older, press Esc.

**To write AutoLISP that is safe,** in one expression:

1. Save OSMODE and set it to 0, or put `"_non"` before each point.
2. Answer every prompt, the exit too.
3. End with `(while (> (getvar "CMDACTIVE") 0) (command))`, and put OSMODE back.
4. Never split a command over two calls, or over two top-level forms ([3](#3-long-autolisp-fails-silently)).

**The server helps.** It cancels a command left open and turns the snaps off (seen, J4). But a cancelled command
did not finish: `cancelled_command` in the answer means that the expression must be written again, complete. The
pieces after it are not sent.

**Errors** are caught since v1.9.0 (`vl-catch-all-apply`, [D-129](DECISIONS.md), #157), so they are answered at once.
Two things to know, both seen in AutoCAD 2027 (AW4, AW8): a `(command ...)` inside works as before, and a routine's own
`*error*` handler is not called, because the error is caught first.

## 22. Lights, materials, the saved 3D view and the render set-up have their own limits

Seen working in AutoCAD 2027 (groups K, AE and BW), by what the drawing holds: no render was looked at. NOT RUN: a light
in a block, glass and glow in a render (K7, K10, K11), AE12, BW8 and BW9.

**Heron never renders.** This is the owner's rule: it sets up the camera, the sun, the lights and the exposure, and you
press Render. `autocad_render`, which typed `-render`, was removed, because that command waits on prompts and can stall
AutoCAD ([D-87](DECISIONS.md), [#158](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/158)).

The lights, the camera view, the sun's date and time, and making a material need the plug-in
([D-42](DECISIONS.md), [D-86](DECISIONS.md), [D-87](DECISIONS.md)).

**Lights**

- They are photometric, and light as asked only with **LIGHTINGUNITS 2**. The tool warns; it does not change it.
- They show in a render, or in the realistic visual style with **DEFAULTLIGHTING 0**.
- A light's name is unique in model space only. The same light in a block repeats with every insert, which is what a
  light block is for: switched by its name, it changes in every insert.
- A light **inside a block** can change its brightness, colour and shadows, not its place or aim: those are the
  block's own.
- Lights in xrefs are not listed or switched.
- `autocad_change_light`, and the aim and shadows in the list, need plug-in 1.11.0 or newer ([D-169](DECISIONS.md)).

**Materials**

- An image takes its real size from `texture_size` ([D-46](DECISIONS.md)). Without it the image repeats every 1
  drawing unit, 1 mm in a metric drawing, and renders as a flat colour; the answer warns.
- A picture that is not square runs its height along Y and up the walls. The sizes are stored right; how a box mapping lays
  it along X was not looked at yet (K15).
- `glow_kelvin` sets the colour of a glowing material, so it cannot go with `diffuse_rgb`. A glowing strip lights
  little around it: add lights for that.
- Changing only the colour of a material with an image, by `replace=true`, clears the image too, since it would cover
  the colour (K16).

**Views and cameras**

- `autocad_save_view(from_screen=true)` needs plug-in 1.11.0 or newer for a camera view or a turned one. The UCS is not
  kept with a view.
- The camera view and the sun work on the **Model tab only**. No camera glyph is drawn, and `replace=true` moves the
  view only: a glyph that AutoCAD's own CAMERA made stays where it was. A sheet's own view is never replaced.
- A lens is measured over the picture's diagonal (42 mm), as AutoCAD's own cameras are. `field_of_view_degrees` is what
  the picture shows from left to right, so it depends on the shape of your window. A camera view saved by Heron 1.10.0 or
  older keeps its size: make it again with `replace=true` for the right one.
- `LENSLENGTH` does not tell the lens of the view on screen. Only AutoCAD's CAMERA command writes it.
- Perspective does not show in 2D Wireframe. The answer warns, and `autocad_set_3d_view(visual_style='realistic')`
  fixes it.

**The sun**

- Its date and time belong to the current model viewport. Another viewport, or one on a sheet, has its own sun.
  LATITUDE, LONGITUDE and TIMEZONE belong to the drawing.
- A UTC offset becomes the first TIMEZONE code for it (3 is 3000). The other codes for the same offset (3001 ...) name
  other places at the same time.
- `azimuth` and `altitude` are in degrees (AE5). AutoCAD can answer 30 and 60 for any date until it has worked them out.
  Since 1.11.0 Heron then works them out itself, and `angle_from` says so ([D-188](DECISIONS.md)).
- Turning the sun on while default lighting is on may open AutoCAD's viewport lighting box, which Heron closes with
  Cancel and names (AE12). Switch default lighting off in the same call: `default_lighting=false`.

**Quality and exposure**

- Render quality is four variables kept with the drawing. Whether Render obeys them while a standard preset is current
  is not proven (BW8), and picking another preset afterwards may bring its own values back.
- The picture's size has no variable: pick it in the Render Presets Manager.
- Exposure is written to EXPVALUE and EXPWHITEBALANCE, documented for AutoCAD 2016 to 2023. AutoCAD 2027 takes both
  (AE14); no render was looked at. If an AutoCAD does not answer for one, nothing is changed and the tool names the palette to use,
  RENDEREXPOSURE.
- **Close the Render Environment & Exposure palette when you are done with it.** Seen once, on 2026-12-27 in AutoCAD 2027:
  with that palette open, AutoCAD ended itself ("FATAL ERROR: Unhandled e0434352h") while drawings were opened and closed
  one after another. The crash file names the palette's own code (`RenderEnvironment.ViewportChanged`,
  `ePermanentlyErased`), not Heron's. Heron cannot catch it and never opens that palette.

## 23. Sheets with a heavy 3D xref, and a paper space that will not answer

- **What you see:** making a sheet or a viewport goes busy, or hangs AutoCAD.
- **Why:** each new viewport makes AutoCAD redraw the whole xref. It happened with a 5 MB 3D drawing.
- **What to do:** unload the xref first with `autocad_manage_xref action='unload'`. Reload it for the 3D sheet.

The plug-in now makes sheets and viewports itself and does not use the call that failed ([D-90](DECISIONS.md)). Seen
working in AutoCAD 2027 (AF1 to AF10).

<details><summary>What else changed, for people who work on the sheet code</summary>

- After that hang `doc.PaperSpace` gave a bare Automation error on a sheet made with `Layouts.Add`, while
  `ActiveLayout.Block` still answered. The plug-in works in the layout's own block; title blocks go into
  `layout.Block`; `space="paper"` falls back to the active layout's block, in `tools/drafting.py` and
  `tools/dimensions_edit.py` too (#169).
- `autocad_status` gives `paper_space_entities` from that block, and names a fact it cannot read in `unreadable`,
  instead of failing.
- COM is left for an older plug-in. `autocad_add_viewport` then falls back to MVIEW, typed with the two corners (S8,
  S9, NOT RUN).
- Since v1.9.0 the space and the tab come from TILEMODE and CTAB, not from COM's ActiveSpace and ActiveLayout, which
  can lag behind the tab (D-125, [D-141](DECISIONS.md), #39, #40). `active_space` is `"paper"` on a sheet, also inside
  its viewport (`viewport_active: true`), and `space="paper"` draws on the sheet that CTAB names.
- Over COM a sheet's scale is set with `SetCustomScale`, since a layout has no `CustomScale` (the "went busy" of D8).
  A layout plot is not centred. Seen working in AutoCAD 2027 (D8, D20, D33).

</details>

## 24. A busy AutoCAD turns calls away

AutoCAD turns a call away while it switches tabs, redraws or shows a box. Heron asks again for up to 3 seconds, and
runs a tool that has written nothing yet again for up to 10 seconds ([D-57](DECISIONS.md)). What you may still see:

| What you see | Why | What to do |
|---|---|---|
| "Outcome unknown" | AutoCAD was busy for longer, part-way through a change ([D-15](DECISIONS.md)) | Read the drawing back before you try again |
| "AutoCAD stayed busy" | A command or a box is open. A box that opens **during** a job is closed by Heron ([25](#25-the-dialog-watch-closes-every-new-box-in-a-job)); one that was open before is yours | Close it, press Esc, and try again |
| "it is still in the HATCH command" | Heron names the command and what was counted so far ([D-77](DECISIONS.md), #47) | Finish it, or press Esc |
| "in no command now" while a box is open | The plug-in follows commands and AutoLISP only, so it does not see a box opened outside a command | Look at AutoCAD |
| `autocad_run_lisp` timed out | The expression was sent and probably ran ([D-58](DECISIONS.md)). Its first line is OUTCOME UNKNOWN | Look at the drawing first |

Most of this is NOT RUN, because it needs a hand on AutoCAD (groups Q and AL, Z6, Z7 and Z9). Seen: Q4, Z8, AL8 and AL10.

<details><summary>How Heron tells "busy" from a real refusal, for people who work on the code</summary>

- **A refusal that outlasts the 3 seconds goes up as it is** from every tool ([D-100](DECISIONS.md), #36). It never
  turns into a made-up failure ("Could not ..."), or into a wrong value: a layer read as off, the world UCS in place
  of yours, "UNDO is off" after Discard. A few places carry on through a refusal on purpose: putting your variables
  back, pressing Esc on the way to the real error, a redraw after the work, and the AutoLISP waits.
  `tests/test_busy_sweep.py` names each with its reason.
- **A property that cannot be set.** pywin32 says "can not be set" both for a busy AutoCAD and for a real refusal.
  Since v1.9.0 the server asks the object itself: no such property, or a value turned down, is an error at once that
  names the property; busy is asked again. If AutoCAD is free for the second ask, the value is simply set
  ([D-149](DECISIONS.md), #270; AL8, AL9).
- **A property that is not there, read.** pywin32 says "AutoCAD.AcDbLine.Radius" both for a busy AutoCAD and for a
  line, which has no Radius. Since v1.9.0 the server asks the object for the name once, after a read has failed. Not
  there is an error at once (`MemberMissing`, still "not there" to `hasattr` and to `getattr` defaults). A kind of
  object that lacks a name is remembered, so a loop over many lines asks only once ([D-153](DECISIONS.md), #280; AL10,
  AL11).

</details>

## 25. The dialog watch closes every new box in a job

While a Heron job runs, the plug-in closes a box that AutoCAD opens: with Cancel, else No, else Esc, never Yes. OK or
Close is pressed only on a message that has no other button and that Esc did not close ([D-206](DECISIONS.md)).
The answer names it in `heron_dialogs` ([D-66](DECISIONS.md)).

- **Up to plug-in 1.10.0 it sometimes misses a box** (#454), and the job waits until you press the button. Fixed in 1.11.0,
  and seen working in AutoCAD 2027 (V9).
- **Up to plug-in 1.10.0 it cannot close the newer Windows boxes.** Their buttons carry no number, so Cancel and No do
  nothing, and a message with only OK stays open: press it by hand. Fixed in 1.11.0, but not tested on such a box in
  AutoCAD ([D-206](DECISIONS.md)).
- **A box you open yourself while the banner shows a job is closed too.** Heron cannot tell who opened it. Wait until
  the banner is gone.
- **The step that opened the box did not finish.** What the box asked for, a file to open or a save, did not happen.
  Read the drawing back before you try again.
- **A Yes / No box without Cancel gets No.** In a rare "Save changes?" box without Cancel that loses work. AutoCAD's
  own question when a drawing closes has Cancel.
- **A box that ignores Cancel and Esc stays open.** The answer says so. Close it by hand.
- **Naming an answer beforehand** (`expect_box` and `press`, [D-74](DECISIONS.md)) needs the box's exact title, word
  for word with the same capitals. With another title, or without the named button, the box is closed as above. One
  answer for a call, used once. A box drawn without Windows buttons, such as some WPF boxes, cannot be answered this
  way.

## 26. A job that changed nothing may still leave an undo step

- **What you see:** one Ctrl+Z after a Heron job, or after Heron only looked, does nothing.
- **Why:** AutoCAD keeps an empty step for a selection (a list of the objects one by one), for a setting, and each time the
  plug-in locks the drawing to change it, also when the job is then refused ([D-209](DECISIONS.md)). Up to plug-in 1.10.0
  it keeps one for every look of the plug-in too ([D-191](DECISIONS.md)). All seen in AutoCAD 2027.
- **What to do:** press Ctrl+Z again, one step at a time. Or ask Heron to undo its last change: it goes past its own
  empty steps, and says OUTCOME UNKNOWN when it cannot tell ([D-188](DECISIONS.md)).

The tools that most often have nothing to do look first and write only what differs: `autocad_modify_entity`,
`autocad_set_attributes`, `autocad_find_replace_text`, `autocad_set_dynamic_properties`, the layer tools,
`autocad_set_variable` and `autocad_drawing_setup`. They then say `NOTHING CHANGED` and leave no step. `autocad_align_text`
leaves none either when nothing moved (T7).

**Not fixed:** other change tools open their undo group before they know that there is nothing to do, and with **Ask
to Keep** on, Heron's own mark stays in the list. AutoCAD keeps one step for each empty group. A mark with nothing after
it costs one Ctrl+Z too: AutoCAD says "Mark encountered" ([D-209](DECISIONS.md)).

<details><summary>Why Heron does not take such a step back itself</summary>

Heron for Revit does (its D-160). In AutoCAD it would mean one more `UNDO` ([D-62](DECISIONS.md)). And the plug-in counts
drawing objects only, so "counted nothing" is no proof: a layer or a variable may have changed, and that `UNDO` would take
it back. So Heron does not guess.

The groups come from the server: each change tool opens one (`StartUndoMark` and `EndUndoMark`) round its writes. With
Ask to Keep on, or for a dry run, an `UNDO _Mark` goes down first ([D-18](DECISIONS.md)). The plug-in opens no group
of its own.

</details>

## 27. Attribute sheets, folder checks and the Companion page have their own limits

The whole job is in [15](15-sheets-folders-companion.md). Seen working in AutoCAD 2027 (group Y); HERONSTOP in the middle of a
folder check is NOT RUN (Y5).

**Attribute sheets, to Excel and back** ([D-75](DECISIONS.md))

| What you meet | What to do |
|---|---|
| A number typed in Excel comes back as Excel shows it: `1.50` reads `1.5`. Cells that Heron wrote stay text | Type a `'` first to keep `1.50` |
| Excel turns `1:100` into a time, `05.01` or `1/50` into a date, `50%` into 0.5. Such cells are listed in `excel_converted` and not written | Type a `'` first: `'1:100` |
| A row is used only when its Block matches the block with that handle, which mostly catches a sheet from another drawing. A workbook also names its drawing, and the answer warns when it is not this one. A CSV names none | Check that it is the right sheet |
| A blank cell never empties an attribute, on purpose | Empty it with `autocad_set_attributes` |
| A CSV has no "As exported" copy, so an old value in it overwrites a newer one in the drawing | Use the `.xlsx` |
| A tag that stands twice in one block is written to both | Give each its own tag |

**Folder checks**

- **Each drawing is opened in AutoCAD**, so your office start-up (`acaddoc.lsp`, a box for a missing font) runs for
  each. Heron closes such a box, and that drawing may then be NOT RUN. Xrefs load as usual. It takes about as long as
  AutoCAD needs to open them all.
- **A drawing that was open before is never closed**, also when it is open under another name for the same file, such
  as a mapped drive and its network path.

**The Companion page** shows the view and the selection as they were at the last `autocad_companion` call, not live.
It says when that was. Its activity list is renewed after every job.

## 28. Attributes, Excel tables and the copy between drawings have their own limits

From [D-82](DECISIONS.md) and [D-83](DECISIONS.md). Seen working in AutoCAD 2027 (group AC).

**ATTSYNC** (`autocad_sync_attributes`)

- The plug-in does it; without that, it stops with nothing changed ([update](INSTALL.md#8-update)).
- It reaches the inserts in model space and on the sheets. Inserts inside other blocks need `nested=true`
  ([#156](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/156)). Unnamed `*U` copies are left out: AutoCAD makes
  them again from their dynamic block. An insert on a locked layer is skipped and listed.
- An attribute that holds a field, or several lines, keeps its own text, place and size (`kept_as_they_were`).
- A tag that stands twice in one block is matched in order: the first definition takes the first value.
- The order of an insert's attributes stays. New ones follow in the definition's order.

**A table from Excel** (`autocad_table_from_excel`)

- **Linked:** shows the Excel range exactly. No title row is added: put the title in the sheet. Its cells cannot be
  changed with `autocad_set_table_cells`: change the sheet, then run `autocad_update_table_links`.
- **The link may need Microsoft Excel on the PC.** It worked on the one PC it was tried on (AC7); without Excel it was not
  tried. When it reads nothing, or the plug-in
  is older, the table is filled from the sheet instead, with the reason in `not_linked_because`.
- **Filled:** does not update by itself. What Excel only shows as a date, a time, a fraction or a percent is left out
  and listed in `excel_converted`
  ([27](#27-attribute-sheets-folder-checks-and-the-companion-page-have-their-own-limits)). Merged cells give their
  top-left value only.
- **Size:** at most 500 rows, 40 columns and 5,000 cells in one call. Give a smaller range.

**Copying from another open drawing** (`autocad_copy_from_drawing`)

- It lands in the **active** drawing, the one checked with `autocad_status`. For the other way, switch first.
- A block, layer or style that both drawings have keeps the target's version, so a copy can look different.
- Coordinates are world coordinates in each drawing. The copies are moved, not turned or scaled.

## 29. The everyday 2D edits have their own limits

Trim, extend, fillet, chamfer, lengthen, break, join, explode, stretch, vertex edits, draw order and groups
([D-78](DECISIONS.md), [D-79](DECISIONS.md), [D-144](DECISIONS.md)). Seen working in AutoCAD 2027 (groups AA and BH); the same
edits typed by hand beside them, to compare, are NOT RUN (BH10).

**For all of them**

- **Flat objects in plan only:** lines, arcs, circles and polylines in world XY. A sloping line, an arc or polyline on
  a tilted or flipped plane, a spline, an ellipse or a 3D polyline is refused, never flattened. An old-style 2D
  polyline can be a cutting edge or a boundary, but is not changed itself.
- **A polyline whose width changes along it is refused** by trim, extend, break, join, fillet and vertex edits,
  because the widths would be lost. One constant width is kept. Stretch keeps the widths (seen, AA12).

| Edit | What to know |
|---|---|
| Trim, extend | Edges count as drawn, as with EDGEMODE 0: a boundary that would have to be longer is not reached. All edges are read once, before anything changes |
| Trim or break a circle | It becomes a new arc with a new handle; the circle is erased |
| Fillet | Takes lines, arcs, open polylines at their ends, and the corners of one polyline; not a circle. Two parallel lines are refused, where AutoCAD draws a half circle. Two lines that cross keep their longer side, unless `keep_points` says otherwise. Between two polylines the arc is a separate object: they are not joined. A corner of one polyline next to an arc is skipped |
| Chamfer | To an arc it is measured along the arc, and the angle method is refused. AutoCAD's CHAMFER takes no arc |
| Lengthen | LENGTHEN's Dynamic and Total-angle options are not built |
| Join | The look comes from the first object you give. Pieces joined across a `gap` meet at the earlier piece's end. A branch is refused |
| Explode | A block with attributes would show the tags, not the values: refused unless you ask, and then the values are listed. If COM's Explode leaves the original behind, Heron erases it (seen, AA13) |
| Stretch | Moves a dimension, a hatch, an arc or anything else only when it lies wholly inside the window, and lists the rest. AutoCAD's STRETCH would move a dimension's points |
| Draw order | One space at a time. The screen may need a regen to show it |
| Groups | An unnamed group (`*A1`) is listed, never made |

**Join, explode and a cut circle erase objects,** so you are asked even with **Ask to Keep** off
([D-50](DECISIONS.md)). Since v1.9.0 the question is whether to keep the change or undo the whole change
([D-136](DECISIONS.md), and [41](#41-undo-the-whole-change-and-old-style-polylines-have-their-own-limits)).

## 30. Files read with AutoCAD closed, the reference standard, and shared check lists

From [D-92](DECISIONS.md) and [D-93](DECISIONS.md). Seen working in AutoCAD 2027: AG1, AG4 to AG8 and AG13. NOT RUN: a DWG through
the ODA File Converter (AG2, AG3), a list shared between PCs (AG9 to AG12, AG14), and AG15.

- **A DWG needs the ODA File Converter** to be read with AutoCAD closed. Heron never downloads it. Without it, open
  the drawing in AutoCAD, or save it as DXF. Heron looks under `Program Files\ODA` and on PATH; for another place set
  `HERON_ODA_CONVERTER` to the `.exe` in the MCP settings.
- **Only what was last saved is read.**
- **A file over 250 MB is refused,** since the whole file is held in memory. A DWG becomes a larger DXF on the way,
  and that has the same limit.
- **Against a reference, dimension styles and linetypes are compared by name only:** COM cannot read a dimension style
  without making it current. True colours are compared by their colour number.
- **The office folder gets 10 seconds.** After that it counts as unreachable for a minute, and this PC's copy is used;
  the run says so. A PC that never read a list from the office folder has no copy.
- **Who may change the office list is up to Windows.** Give the team read-only rights on the folder and the keeper of
  the lists write rights. Heron has no roles of its own; a read-only folder is refused with the reason.

## 31. Drawing events and the wrong-drawing guard

Heron remembers which drawing was checked, and refuses a change when another one is in front ([D-98](DECISIONS.md),
#48). Seen working in AutoCAD 2027: AJ3, AJ4 and AJ6 to AJ8. NOT RUN: the live Activity list (AJ1, AJ2, AJ9), AutoCAD
started again (AJ5), and an older plug-in (AJ10).

| What you see | Why | What to do |
|---|---|---|
| A change is refused after you closed and opened the drawing | It is a new copy in memory, also with the same name. So is one after AutoCAD restarted | Ask Claude to check the status |
| A drawing you opened after the check is refused | Heron did not check it: also when you did a Save As and then opened the old file, or a second, read-only copy of it. Only one that `autocad_open_drawing` opened itself, and not read-only, is ready at once (since 1.11.0, [D-175](DECISIONS.md)) | Ask Claude to check the status |
| A batch stops when you do a Save As | The name in front is not the job's | Check the status, then run the batch again |
| Part of a job lands in another drawing | You switched drawings in the middle of a step | Do not switch while the banner shows a job |

- **A Save As between two jobs is no problem:** the drawing is followed under its new name.
- **A switch stops a job at its next check, not at once.** The plug-in's own typing stops straight away, and
  `autocad_sequence` stops before its next step ([#165](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/165)).
  Work over COM inside one step goes on in the drawing in front.
- **The guard asks at the next change,** not before. The palette's Activity list is the live view.

<details><summary>When events are missing</summary>

The plug-in keeps 200 events. Only a chat that was idle through more than 200 opens, switches, saves and closes misses
some. What is left is still judged; a Save As is then not followed, and the names are compared. The same goes for a
plug-in that records no events: a Save As needs a new `autocad_status`, a batch goes in 600-character pieces, and a
drawing that Heron opened is not ready at once, because Heron cannot tell who opened it.

</details>

## 32. 3D for MEP: duct runs, spools, flat views, sections, surfaces, meshes have their own limits

From [D-94](DECISIONS.md), [D-95](DECISIONS.md) and [D-152](DECISIONS.md). Seen working in AutoCAD 2027 (group AH); a
Discard after such a job is NOT RUN (AH15).

**Duct runs and spools**

- You give the centreline through corner points, and get one bend at each corner. A leg too short for the bends at its
  ends (radius x tan(angle / 2) each) or for a flange is refused with the numbers. So is a corner that turns more than
  179 degrees.
- **The bend radii are conventions, not your catalogue's:** R/W = 1 for a rectangular duct, 1.5 x D for a round one,
  1.5 x OD for an elbow (a real long-radius elbow is 1.5 x the nominal size). Give `bend_radius` when it matters.
- Fittings are plain: no vanes, no reducers, no socket or weld-neck shapes. A flange is a disc with its bore and bolt
  holes.
- A duct that starts vertical has its height facing north, unless `up` says otherwise.
- AutoCAD's reference does not say which way it turns a bend. Heron checks, makes it again the other way when needed,
  and says so (`revolved_the_other_way`). In AutoCAD 2027 no bend needed it (AH3).

**Flat views**

- They are square on: front, top, right, left, back, bottom. Not isometric.
- **Hidden lines come only with `hidden_lines=true`** (v1.9.0). Each view is then made twice, and what the second adds
  is drawn dashed on its own layer, HIDDEN by default. It takes about twice as long. The dashes follow LTSCALE, and
  PSLTSCALE in a viewport.
- A line counts as hidden when most of it lies off every visible line. So a hidden edge exactly behind a visible one
  is not drawn, and one that is partly hidden goes by its larger part, unless AutoCAD split it.
- Several solids are flattened each on its own, so one does not hide another. `join=true` changes that, but also loses
  the line between flush faces.

**Sections**

- **Two points give a vertical cut, three any plane.** With `jogged=true` (v1.9.0) the legs are all vertical cuts at
  the first corner's level. Each is laid beside the last at true size. A jog, a leg within 1 degree of the viewing
  direction, is not drawn.
- A line that walks back across the view is refused: make two sections. Each leg is cut on its own, between its corners,
  and shows what is seen behind it there ([D-201](DECISIONS.md)). Where one solid runs on round a corner, no line is
  drawn at the corner; `left_out_on_jogs` counts those.
- It cuts every solid in model space, at most 1,000, unless you name some. Never surfaces, meshes or blocks.
- **A large cut face gets a pattern only when you ask**, with `large_cut_area` (in square drawing units) and
  `large_cut_scale`, which is never guessed. A face whose area AutoCAD will not give is left and counted
  (`large_cut_unmeasured`). Since 1.11.0; an older plug-in ignores it and the answer warns
  ([D-160](DECISIONS.md), #298, BO6 to BO8).
- AutoCAD does not document where it puts a section's lines. Heron lays them flat by what it finds (`laid_flat_from`).
  A curve that cannot be projected, or a hatch in that case, is dropped and counted (`dropped`; AH4, AH6).

**Surfaces, meshes and super hatch**

- A planar surface fills closed, flat outlines. A network surface needs each curve one way to cross every curve the
  other way.
- Mesh smoothness goes from 0 to 4. A mesh from a solid uses the drawing's FACETER settings and keeps the solid.
- A super hatch of images needs `image_size`, the width of one. At most 2,000 image tiles. Since 1.11.0 nothing of them
  shows outside the outline (AH12). An xref given as a `.dwg` is attached under its file
  name; one already attached under that name is used as it is. More in
  [19](#19-the-plug-in-operations-3d-edits-super-hatch-have-their-own-limits).

## 33. One preview picture cannot show a whole big sheet's small text

- **What you see:** on a picture of a whole A1 sheet, 2.5 mm text and thin lines are missing.
- **Why:** AutoCAD's PNG plotter has fixed picture sizes. A whole A1 is about 0.5 mm for each pixel
  ([D-102](DECISIONS.md), #41).
- **What to do:** ask for a picture of one part, or use `detail=2` or `3`. For one part a window with `detail=1` is
  the quickest. `smallest_clear_text` in the answer says what reads.

Seen working in AutoCAD 2027 (groups AM and BO). NOT RUN: an older plug-in (BO9), and a picture with Ask to Keep on (BO13).

- **A preview is a plot, not a render.** The sun and the lights do not change it (#329). `lighting_note` says so.
- **Each close-up is a plot of its own,** unless the PNG plotter has a size big enough to cut them all from one plot.
  Five plots took 16 to 17 seconds where one picture took 3.7 (#344), and a detailed 3D view about 9 (#319).
  `plot_seconds` gives the time of each plot. For a landscape sheet add the size 3300 x 2480 pixels, for an upright
  one 2480 x 3300, to `PublishToWeb PNG.pc3` (Plotter Manager, Custom Paper Sizes): `detail=2` at the usual width then
  plots twice. Small previews (`width_px=640`) were seen doing this in AutoCAD 2027; with an added size it was not tried yet
  (BR10).
- **Close-ups need a plan view** in the world UCS, or a window you give. In a 3D view they are skipped with the
  reason.
- **A long thin area leaves blank bands,** although the size nearest its shape is taken (since 1.11.0,
  [D-163](DECISIONS.md), #315). A bigger picture needs a custom size added by hand to `PublishToWeb PNG.pc3`; COM
  cannot add one.
- **A window while the screen is out of plan** is taken from a plan view of the world, and your view is put back (since
  1.11.0). With another UCS or a twisted view it is refused, naming the fix. A 3D visual style plots as displayed, from
  above. `autocad_export(area='window')` does not do this ([D-160](DECISIONS.md), #299, BO1 to BO5 and BO14 to BO16).

<details><summary>How the plotted area is found</summary>

`plotted` comes from EXTMIN and EXTMAX, or PEXTMIN and PEXTMAX on a sheet, read after a regen. AutoCAD makes those
smaller only on ZOOM Extents, so they can be far too big. The plug-in therefore measures the objects themselves. When
its box is well inside the stored one, that box is plotted as a window, and `extents_note` says so.

- Model space since v1.9.0 ([D-151](DECISIONS.md), #269). Sheets since v1.9.0 too, by the sheet's own name, without
  its overall viewport, the paper-space view whose box is the screen; the floating viewports count
  ([D-154](DECISIONS.md), #281).
- Without the plug-in, or with one older than that, the stored box is used (AM4, AM8, AM9).
- When the variables hold no box, the plug-in's measurement is the box. With neither, the answer says that it could
  not be measured ([D-163](DECISIONS.md), #345).
- `autocad_get_extents` measures model space in the same way ([D-168](DECISIONS.md), #308, since 1.11.0). With an
  older plug-in it gives the stored box with a note.

For a window out of plan, COM puts back the direction, the target, the centre, the height, the width and the
perspective. A UCS other than World and a twisted view it can neither set nor put back without a command.

</details>

## 34. Multileader and table styles, and plot style tables

From [D-104](DECISIONS.md) and [D-105](DECISIONS.md) (#68). Seen working in AutoCAD 2027 (group AN). NOT RUN: with Changes off
(AN11), and an older plug-in (AN12).

- **Heron cannot make a plot style table** (`.ctb`, `.stb`). It is a file in AutoCAD's Plot Styles folder, and neither
  COM nor the .NET API can write one (checked in the 2021 and 2027 references). Make or copy it in the Plot Style
  Manager, then set it on a sheet with `autocad_page_setup(plot_style_table=...)`.
- **A multileader style is text with straight leaders.** No tag bubble, no spline leaders, no frame, no angle
  constraints; colours and lineweights stay what AutoCAD gives a new style. Make such a style with AutoCAD's
  MLEADERSTYLE. `autocad_import_from_drawing` does not take multileader or table styles.
- **Annotative styles are not made here.** A new style carries its own scale (`'scale': '1:50'`). An annotative style
  that is there keeps following the annotation scale; a `scale` asked for it is noted, not set.
- **`replace=true` sets the whole style again.** An option you leave out goes to Heron's default (the TLD label
  attachment, a closed filled arrow, scale 1), not to what the style had.
- **A table style sets whole row types:** one text style for every row, the same margins for title, header and data.
  Text is always in the vertical middle. Grid lines, colours, number and date formats and the table's direction stay
  AutoCAD's own.
- **Margins** are a third of the text height by default, as in AutoCAD's Standard. A margin of 0 is allowed, and text
  then touches the grid.
- **A special arrow leaves its block in the drawing.** AutoCAD makes the block when DIMBLK names it. DIMBLK is put
  back straight after; the block stays, also when a later step of the style fails.

## 35. Overkill, boundary, eTransmit, underlays and clips have their own limits

From [D-84](DECISIONS.md), [D-85](DECISIONS.md), [D-146](DECISIONS.md) and [D-150](DECISIONS.md) (issues #104,
#112, #114, #118, #159 and #160). Underlays, clips of xrefs and underlays, boundaries and eTransmit's file list need
the plug-in (since v1.8.0). Seen working in AutoCAD 2027 (group AD). NOT RUN: a boundary on a big plan and one that is
stopped (AD7, AD9), and an older plug-in (AD12, AD15).

**Overkill** (`autocad_overkill`)

- **It never breaks a polyline.** A polyline goes only when it is an exact copy of another, in either direction and
  from any start corner. Overlaps between polylines, and a loose line lying only partly on one, are listed under
  `left`. Widths are not compared.
- **A polyline that doubles back on itself** is listed too, unless you give `tidy_polylines=true` (v1.9.0). What then
  goes and what stays is in the fold below.
- **It looks at** lines, arcs, circles and polylines lying flat in plan. A line with its ends at two heights, a
  curve-fit or spline-fit polyline, an arc whose start and end angles are the same, and anything else are counted as
  skipped. Arcs that together go all the way round are left, since one arc cannot be a circle.
- **At most 20,000 curves, in a space of at most 200,000 objects.** Give `layers`, or `handles` from that one space,
  or type OVERKILL in AutoCAD for more.
- **The second call** (`confirm=true`) must carry the first one's `plan_id`. It looks again and does nothing if the
  drawing has changed. The chat lists the first 200 of each kind; the counts are whole.
- **When you say no to Heron's erase question** and take the erased objects back, the stretched lines stay stretched.
  The lines overlap again and nothing is lost. Ctrl+Z takes the whole step back ([D-50](DECISIONS.md)).

<details><summary>Overkill: the tolerance, and tidying one polyline</summary>

**The tolerance** is in drawing units, 0.000001 by default as in OVERKILL. It never adds up. A line is erased or
merged only when both its ends lie within it of the line that is kept, the oldest, and that line is only ever
stretched along itself. Arcs go by the kept arc's circle in the same way. So a curve drawn as many short lines is
never straightened. A very short piece a little more askew than the drawing's typical line may be missed, and stays as
it was.

**`tidy_polylines=true`** ([D-146](DECISIONS.md), AD13) takes out a doubled stretch at the end of a polyline, a
zig-zag along one line or circle between two of its corners, and segments of no length. It only drops vertices: none
is moved or added. These stay: a spike or a doubled stretch part way along (one polyline cannot draw it in any other
way), an old-style 2D polyline, one whose width changes along it, and one segment lying over another far away in the
same polyline.

</details>

**Boundary** (`autocad_trace_boundary`)

- **Give a `window` round the room.** The trace looks at what is on screen, so AutoCAD zooms there, traces, and zooms
  back. With more than `most_objects` in the window, 5,000 by default, nothing is traced.
- **Unload or freeze a heavy xref first:** it counts as one object, however big it is
  ([23](#23-sheets-with-a-heavy-3d-xref-and-a-paper-space-that-will-not-answer)).
- **A trace that has started cannot be stopped.** Heron stops waiting after `timeout` seconds, 60 by default, and
  AutoCAD may still make the outline later.
- It uses `Editor.TraceBoundary`, never a typed -BOUNDARY or BPOLY, which hung AutoCAD for over 100 seconds on a big
  plan. Whether the trace looks only at what is in view is not known yet (AD7).

**eTransmit** (`autocad_etransmit`)

- **It packs the drawing as last saved,** and refuses one with unsaved changes. Everything goes in one folder or zip
  beside the drawing.
- **Paths:** since v1.9.0 the plug-in sets the saved path of each xref, image and underlay to the bare file name, in a
  copy, never in the drawing on screen (AD14). An older one leaves them (`paths.rewritten` is false). Seen in AutoCAD
  2027: with the project folder moved away, everything loaded from the pack (AD10). On another PC it was not tried. Paths
  of fonts and plot styles are never rewritten.
- **Two different files with one name** cannot both go in. The second is under `clashes`, and a path to that name
  stays as saved.
- **Plot styles** go in a `PlotStyles` folder. The receiver copies them to their own plot styles folder.
- **An unloaded xref** is packed but not looked inside, and is named in `not_looked_inside`: reload it and pack again.
  Images and underlays in a loaded xref are packed.
- **Fonts in Windows' own Fonts folder** are listed in `system_fonts`, not packed.
- AutoCAD's own transmittal library is not used. A pack that fails half-way:
  [46](#46-a-call-you-stop-in-the-chat-has-its-own-limits).

**Images, underlays and clips**

- **An image at scale 1** has the size its own resolution gives, or 1 drawing unit in width when it has none. Give
  `width`.
- **Corners with `coords='ucs'`** make a rectangle square to the UCS. A clip polyline must be drawn flat, facing up.
- **A DWF without a `page`** uses whatever AutoCAD picks: its first sheet in AutoCAD 2027 (AD3). A DGN was not tried.
- A clip is worked out from the outline you give in world coordinates. It was right on a turned and scaled xref and PDF
  (AD5, AD6).

## 36. PDF Import has its own limits

From [D-106](DECISIONS.md). Up to 1.10.0 AutoCAD 2027 took no PDF at all (#471). Since 1.11.0 it is seen working there (group AO),
but for AO1.

| What you see | Why | What to do |
|---|---|---|
| Nothing comes in | The PDF is a scan, so a picture without lines. Pictures are left out, because AutoCAD would write each one as a file | Attach the PDF as an underlay |
| Text comes in as lines | A PDF plotted from AutoCAD draws SHX text as strokes. Only TrueType text comes in as text | Use AutoCAD's PDFSHXTEXT; Heron does not do it |
| The size is wrong | The size at scale 1 is AutoCAD's own (AO9) | Check one known length with `autocad_measure`, and import again with the right scale |
| OUTCOME UNKNOWN on a big page | AutoCAD was still importing after about 10 seconds. What came in was not counted or moved | Let it finish, and look |
| Empty new layers | With `layer`, everything goes on that one layer. The layers AutoCAD made stay empty and are named in `layers_added` | Use `autocad_purge`. Without `layer`, PDFIMPORTLAYERS decides |
| It is refused | Your AutoCAD is not 2021 to 2027. AutoCAD 2020 is refused too, although Heron has a build for it: its questions were never checked (D-159) | Import by hand |

`autocad_import_pdf` answers the six questions of the typed `-PDFIMPORT` at once. If AutoCAD asks one more or one
fewer, as it might for a PDF of one page (AO1, NOT RUN), the command is cancelled and the answer says so. It is never left
open.

## 37. The fixes of 2026-12-02 have their own limits

From [D-157](DECISIONS.md), in v1.10.0. Seen working in AutoCAD 2027 (group BL), but for BL8.

- **A model batch with a sheet in front flicks the screen.** The Model tab comes in front for the batch and the sheet
  goes back after it. If the batch times out, the Model tab stays, because a tab moved while AutoLISP may still run
  would send the rest elsewhere. The answer says so.
- **Hatch islands only for outlines closed on their own:** closed polylines, circles and whole ellipses. Lines or arcs
  that join, or a spline, go in as one loop with the rest. Several separate loops of that kind are refused.
- **LAYOUTCREATEVIEWPORT is a setting of AutoCAD, not of the drawing.** Undo and Discard do not put it back, and it
  stays for later drawings.
- **A batch may be sent twice, and is drawn once** (BL5). After a command that Heron sent another way, AutoCAD leaves typed
  text unread until you use the mouse or keyboard ([D-188](DECISIONS.md)). A batch that has not started after 3 seconds
  (15 up to 1.10.0) is called off, so it never draws, and sent once more.
- **The preview's `window_warning`** reads EXTMIN and EXTMAX (PEXTMIN and PEXTMAX on a sheet). Those can only be too
  big, so a warning is never wrong. A window just beside the objects may get none, unless the picture came out in one
  colour ([D-163](DECISIONS.md), since 1.11.0).

## 38. Text inside blocks and erasing by a rule have their own limits

From [D-173](DECISIONS.md) and [D-174](DECISIONS.md), since 1.11.0. Seen working in AutoCAD 2027 (group CA).

- **`in_blocks=true` changes every copy of the block.** For text in one copy only, use an attribute.
- **Not searched:** xrefs, attribute definitions, the attributes of a block nested in a block, and arrays.
- **It reads every part of every block,** so a drawing with many thousands of parts takes minutes. HERONSTOP is looked
  at every 500 parts.
- **`contents` reads 5,000 parts in one answer,** and says when it stopped.
- **A material on a layer reaches a part inside a block only if that part is ByLayer.** `contents` shows which are.
- **Erasing by `text`** is for text and mtext. Attributes, multileaders and table text go by handle.
- **A rule is counted twice,** once to count and once to erase, so thousands of objects take a while.

## 39. Bringing objects back, disconnecting in a job, and the shared log have their own limits

From [D-177](DECISIONS.md), since 1.11.0. NOT RUN (CD1 to CD8), so none of the points below was seen in AutoCAD.

- **A drawing you closed before you answered gets nothing back.** One closed and opened again counts as another
  drawing. The answer says so. If the drawing was not saved after the erase, the file still has the objects.
- **A disconnect does not stop the chat.** Commands and AutoLISP it had already sent run on. Heron ends the job once
  AutoCAD was in no command for 3 seconds; what the chat still sends after that is not counted, asked about, or kept
  from saving.
- **A chat that Windows did not name** has its job ended by time only, after 20 minutes, or by its own next job.
- **With a plug-in of 1.10.0 or older,** a line of the log can be lost when two AutoCADs write at once. 1.11.0 keeps them
  all.

## 40. A long job played from a file has its own limits

For `autocad_play_steps` ([D-176](DECISIONS.md)), since 1.11.0. Seen working in AutoCAD 2027 (group CC). NOT RUN: with Admin
off (CC3), and HERONSTOP in a job (CC4). How to write a job: [03](03-tools-reference.md#a-long-job-from-a-file).

- **There is no single undo.** Each step stays once it has run. Between two steps the chat's other calls, and you, can
  still change the drawing. Save the drawing first.
- **One step can still be too long.** A part ends between two steps, never inside one. A step that takes longer than
  the chat waits ends without an answer, and the job then says that it is not known.
- **Handles kept from an earlier part are not looked at again.** If the drawing was closed without saving, or undone,
  since then, they are gone or belong to something else. Play the job from step 1.
- **There is one record for a job.** Playing it in a second drawing forgets how far it was in the first, and the
  answer says so. Under another drawing name it asks first, because in a new chat Heron cannot tell a Save As from
  another drawing ([D-180](DECISIONS.md)).
- **Another drawing in front stops the job at its next step,** also at one that only reads ([D-186](DECISIONS.md)).
  Switch drawings while a step runs, and that step may still read from the wrong one.
- **"AutoCAD opened a box" may be about a harmless box.** The job stops all the same, since Heron closed it with
  nothing kept.
- **Only handles and numbers are handed on.** A step that needs another one's name or `plan_id` cannot be prepared.

## 41. Undo the whole change, and old-style polylines, have their own limits

From [D-179](DECISIONS.md), since 1.11.0. The old-style polylines were seen working in AutoCAD 2027 (CF4, CF5); undo with
two drawings is NOT RUN (CF1 to CF3). The question itself, after a join or an explode, is in
[29](#29-the-everyday-2d-edits-have-their-own-limits).

- **It works in one drawing,** the one with Heron's UNDO mark. What the job erased in another open drawing stays
  erased. The answer says that Heron could not check it: the plug-in counts such an erase, but does not say in which
  drawing it was.
- **At most 200 erased objects are looked for after the undo,** the ones the plug-in names. The answer says how many.
- **Heron sends no UNDO when another drawing is in front.** Bring the right one to the front, then use UNDO > Back.
- **`polyline2d` and `polyline3d` are slower than other types** in a drawing with thousands of old-style polylines,
  because each one is asked for its class: in a list, and in a count where both kinds are there.

## 42. What stops a layer from being deleted is not all seen beforehand

For `autocad_delete_layer`. Since 1.11.0 it looks first ([D-183](DECISIONS.md)). Seen working in AutoCAD 2027 (group CJ), but
for 1,500 dimensions on one layer (CJ15).

- **Seen before anything is erased:** a locked layer, the current one, layer 0, an xref's layer, and any use inside a
  block definition or by an attribute of a block on another layer.
- **Dimensions go to layer 0 just before they are erased,** or their hidden `*D` blocks would keep the layer
  ([D-188](DECISIONS.md)). When layer 0 is locked that is left out, and AutoCAD may keep the layer.
- **Not seen:** the hidden `*U` definitions AutoCAD makes itself (arrays, dynamic blocks), and a setting or a viewport that
  holds on to the layer. AutoCAD then refuses **after the objects are gone**. The answer says how many were erased and
  that the layer is still there. After an erased array, purge the blocks and delete the layer again (CJ4).
- **More than 5,000 objects inside blocks on the layer,** where a dimension counts several of its own: Heron stops
  looking and refuses, with nothing erased. Erase the objects first, or merge the layer into another one.
- **A name with `.`, `#`, `@`, `[` or a leading `~`:** these are wildcards too, but a layer of exactly that name wins.
  This holds in the material, centre mark, attribute, query, take-off, text, tidy and geometry tools.

## 43. What a sequence or a saved command does not tell

From [D-180](DECISIONS.md) and [D-186](DECISIONS.md), since 1.11.0. Seen working in AutoCAD 2027 (CG1 to CG11), but for CG4 and
CG9.

- **A misspelt name beside a step's `args` is taken as a note,** so it is not told. Inside `args` it is refused.
- **A step that only looked does not stop a sequence or a saved command.** With `confirm` left out, some tools say
  what they would do and change nothing. The answer names such a step in `hint` and leaves it out of `ran`, but the
  steps after it run, also when they needed its work. A played job stops there.

## 44. Finding text and listing by a class name have their own limits

From [D-185](DECISIONS.md). The wider search is there since 1.11.0. Seen working in AutoCAD 2027 (group CL). NOT RUN: without the
plug-in (CL4), and a class name in AutoCAD MEP (CL7).

- **`autocad_find_text` never searches** xrefs, attribute definitions, the attributes of a block nested in a block,
  the block inside a balloon multileader, tolerances, and the measured number of a dimension.
- **Labels, dimensions and table cells are read one by one,** at most 20,000 in one answer. The answer says what is
  left: then search layer by layer.
- **`in_blocks=true`** reads every part of every block, which takes minutes in a drawing with many thousands of parts
  ([38](#38-text-inside-blocks-and-erasing-by-a-rule-have-their-own-limits)).
- **`autocad_count_text` counts text, mtext and attributes only,** and says so in `not_counted` (#408).
  `autocad_find_text` looks in the other places and says how many it found.
- **A class name as `entity_type`,** such as `AecDbDuct`, must be written exactly. Every object is asked for its
  class, and one that will not say it is counted in `type_note`, not listed. Erasing by a rule does not take a class
  name: give the handles.

## 45. Flatten, break at blocks, and find and replace have their own limits

From [D-182](DECISIONS.md). These corrections are in 1.11.0, and were seen working in AutoCAD 2027 (group CI). With v1.10.0
or older the three tools can do harm: see
[What Heron cannot do](guides/what-heron-cannot-do.md#with-heron-1100-or-older).

- **`flatten_z` moves, it does not redraw.** A 3D polyline, a solid, a dimension, a leader or work on a tilted plane
  is named in `not_flattened`: use AutoCAD's own FLATTEN. A block goes by its insertion point, so what is drawn inside
  it at other heights stays there.
- **`autocad_break_at_blocks` leaves whole** a polyline whose width changes along it, one on a flipped or tilted
  plane, and a vertical line, each named in `skipped`. It works in plan, so a line far above the block is cut too.
- **Find and replace across a change of format** gives the new text the format where the match began. A match that
  takes in part of a stacked fraction is left.
- **Table cells and attributes of several lines** kept their colour when their text was changed in AutoCAD 2027 (CI7).
- **A sign typed as a code:** `%%c50` is found as Ø50, but the answer gives it as it is typed (#409). A count keeps
  `%%C50` and Ø50 as two values and says so in `counted_apart`. Erasing by a rule goes by the text as typed, so with
  Ø50 it can erase fewer texts than the search found, never more.

## 46. A call you stop in the chat has its own limits

From [D-184](DECISIONS.md), since 1.11.0. In AutoCAD 2027 most of "undo that" was seen working (CK7, CK8, CK13, CK16, CK18,
CK19, CK21, CK24 and CK25). Stopping a call in the chat is NOT RUN.

**Stopping a job**

- **What AutoCAD has begun is finished.** The piece it works on, and a command or AutoLISP already sent, run on.
  Nothing more is written after it.
- **The job may be half done, and Heron does not ask Keep or Discard about it.** What it wrote stays, and
  `autocad_activity` says so. With **Ask to Keep** on, UNDO > Back goes to before the job.
- **A half pack may stay.** When eTransmit to a folder fails half-way (no room, a file held open), Heron says how many
  files are in it and where, and deletes nothing. Do not send it: delete it and pack again. A half zip goes by itself.
- **An operation that never comes back keeps AutoCAD for itself.** Heron begins no other job until it does. If AutoCAD
  hangs, close it.

**"Undo that"** (`autocad_undo_last`). When it is refused, use Ctrl+Z.

- **It is refused more often.** After a setting, an audit, or an undo that was refused once, it stays refused until
  Heron's next change. Drawing by hand and undoing it again counts as a change too, and so does a command you left
  with Esc. It is refused as well after a save, a PDF or another file job, and after a change that ended while AutoCAD
  was busy.
- **With Ask to Keep off, look at what went back.** Heron then takes one step back, and a zoom of yours can be that
  step. It refuses when it sees one: the ZOOM command, or a view that is not the one it left. Whether that finds every
  zoom, by the mouse wheel too, is not known yet (CK17). A sequence of several steps is not undone by Heron then:
  Ctrl+Z takes its steps back one at a time. With Ask to Keep on, a zoom does not matter.
- **A page setup applied inside the Plot box is not seen,** with any plug-in. Heron takes Plot for a command that
  changes nothing, so "undo that" can take the page setup with it. Use Ctrl+Z after it, or change the page setup with
  PAGESETUP, which plug-in 1.11.0 or newer sees.

**With a plug-in of 1.10.0 or older**

- **"Undo that" can still take work of yours that is no drawn object.** Heron sees a new or deleted layer, style,
  layout or UCS, and another current layer or setting. It does not see a layer you renamed, froze or recoloured, a
  page setup or a draw order. Use Ctrl+Z after such work, and update the plug-in.
- **A chat cannot see that another chat's job came between** its own change and its undo.
- **Heron's watch over a job can end too early:** at once, not when AutoCAD is done, when the chat's program closes,
  or when a PDF takes longer than the 30 minutes the server waits. That watch is the boxes, the count, the banner, and
  your own save while Publish is off.

**Behind the scenes**

- **The address file of a crashed AutoCAD may stay** while its process number belongs to a Windows service. It is not
  counted as an AutoCAD, and it goes once the number is free.

---

**See also:** [What Heron cannot do](guides/what-heron-cannot-do.md), the short version · [Help](TROUBLESHOOTING.md) ·
[Tools reference](03-tools-reference.md) · [Needs checking](NEEDS-CHECKING.md), what was seen working ·
[Decisions](DECISIONS.md), the reasons
