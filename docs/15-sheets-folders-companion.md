# 15 - Attribute sheets, folder checks and the Companion page

Three jobs that go beyond the drawing on the screen, for modellers and coordinators.

| I want to | Go to |
|---|---|
| edit my blocks' attributes in Excel and bring them back | [1. Attributes out to Excel and back](#1-attributes-out-to-excel-and-back-d-69-96) |
| check every drawing in a folder before an issue | [2. Check a folder](#2-check-a-folder-of-drawings-d-70-97) |
| see what Heron does, in a browser beside AutoCAD | [3. The Companion page](#3-the-heron-companion-page-d-71-91) |

All three were seen working in AutoCAD 2027 ([NEEDS-CHECKING](NEEDS-CHECKING.md), groups Y, BE and BK). Not run yet: Stop Heron now in the middle of
a folder check (Y5), writing attributes with Ask to Keep on (BK2), and an older plug-in or 2,000 blocks at once (BE9, BK7).

---

## 1. Attributes out to Excel and back ([D-69](DECISIONS.md), #96)

1. Say: *"Give me the equipment tags in Excel."*
   Heron writes a new workbook next to the drawing: `<drawing> - attributes - <date>.xlsx`. It needs **Changes** and **Publish** on, because it writes
   a file.
2. Edit the tag columns on the **Attributes** sheet, and save. Leave the Handle column as it is.
3. Say: *"Do a dry run: put the edited tags back."*
   Heron lists each change, old -> new, and writes nothing.
4. Say: *"Now put them back."* It needs **Changes** on. All the changes are one undo step.

The workbook has one row for each block and one column for each tag, with Handle, Block and Layout first. It is never written over an earlier one: the
next gets ` (2)`. You can ask for one block or one layer only.

### Which cells are written

The workbook also holds a sheet **As exported**: the same table, untouched. With it Heron knows what you changed and what the drawing changed.

| Your cell | The drawing now | What happens |
|---|---|---|
| blank | any | Nothing. A blank never empties an attribute; for that, ask for it in the chat (`autocad_set_attributes`) |
| the same as the drawing | any | Nothing |
| changed | as exported | **Written** |
| as exported | changed since | The drawing's newer value stays |
| changed | changed since, to something else | **Conflict**: listed, not written. You decide |

The answer lists all of these. It also lists:

- a row whose block is gone from the drawing;
- a value under a tag the block does not have (Heron never adds a tag);
- a cell Excel turned into something else, for example a scale 1:100 that became a time. It is not written. Type it with a `'` in front (`'1:100`).

**Refused, with nothing written:** a handle that is there twice, a file with no Handle column, or more than 10,000 changes.

You can also bring back your own CSV with a Handle column. It has no As exported sheet, so it is compared with the drawing alone.

<details>
<summary><b>For power users and developers: the tools, and how it works</b></summary>

<br>

| Step | Tool | Level |
|---|---|---|
| Out | `autocad_export_attribute_sheet` (`block_name`, `layer`) | Publish |
| Back | `autocad_apply_attribute_sheet` (`path`, `dry_run`) | Change |

The names in the answer: `before_after`, `kept_drawing`, `conflicts`, `missing_handles`, `unknown_tags`, `excel_converted`, `other_block`.

- The compare is done outside AutoCAD, in [`acad/attribute_sheet.py`](../src/autocad_mcp/acad/attribute_sheet.py).
- The plug-in reads the attributes in one go ([D-138](DECISIONS.md)) and writes the changes in one transaction, all or none
  ([D-148](DECISIONS.md)). With an older plug-in, or for a multiline, constant or field attribute, Heron does it over COM.
- There is no extra package. An `.xlsx` is a zip of XML files, and `acad/xlsx.py` writes and reads it with Python's own library, as the check-list
  report does ([D-65](DECISIONS.md)). Every cell Heron writes is text, so "0050" and "1.50" stay as they are unless you type over them.

</details>

---

## 2. Check a folder of drawings ([D-70](DECISIONS.md), #97)

> Check every drawing in D:\Job\Issue 03 with the "before issue" list.

Heron runs one check list on every `.dwg` in the folder, in name order. No padlock is needed, because nothing in any drawing changes.

1. It opens each drawing **read only**. One that is already open is checked where it is, and stays open.
2. It runs the list, with that drawing's own project changes to the list, the same as for the drawing in front.
3. It closes the drawing **without saving**.
4. At the end, the drawing you were in is in front again.

Each drawing gets its verdict and a line that says what was read, the worst first.

- **50 drawings** at most, in name order, unless you ask for more (up to 200). Folders inside it count only when you ask.
- **A drawing that will not open** (a newer format, a damaged file, a box Heron closed, [D-66](DECISIONS.md)) is NOT RUN, with AutoCAD's reason. The rest go on.
- **Stop Heron now** leaves the rest out.
- It is slower than one drawing: AutoCAD has to open each one.
- **PASS** means that the checked value is met, for what Heron read. It never means that a drawing complies with a standard ([D-64](DECISIONS.md)).

**What it cannot do yet:** save the folder's results as one report (`autocad_checklist_report` makes the report of one drawing), or run a check that needs
two drawings at a time.

For power users: `autocad_check_folder` (`folder`, `name`, `subfolders`, `max_drawings`, `max_entities`). It is a **View** tool, as
`autocad_open_drawing` is: it changes which drawing is open, never what is in one. So it works with the server in `--read-only` mode too. The check lists
themselves: `autocad_checklist` ([D-52](DECISIONS.md)).

---

## 3. The Heron Companion page ([D-71](DECISIONS.md), #91)

> Open the companion page.

Heron gives you the path of a page on this PC. Open it in a browser beside AutoCAD. It shows:

| On the page | Read when |
|---|---|
| the drawing's units, layout, view and selection | when you ask for the page. The page says when ("read at 10:42:07"). Ask again to read them again |
| what Heron did in this chat, and the change it could take back | after every Heron job. The page reloads itself every 5 seconds |

Say *"Stop the companion page"* to end the updates. The file stays. A page of a chat that ended more than 7 days ago is removed.

**It is safe to leave open.** It is a file, one for each chat, in `%LOCALAPPDATA%\Heron\autocad\companion`. It opens no port, runs no script and
fetches nothing, and nothing on it can reach AutoCAD.

<details>
<summary><b>For developers: how it works, and what is left out</b></summary>

<br>

The tool is `autocad_companion` (Read; `stop=true` ends the updates), the code [`core/companion.py`](../src/autocad_mcp/core/companion.py).

- The gate writes the page again after every job in that chat, from what it already holds. It never asks AutoCAD for it outside a job.
- A Content-Security-Policy on the page forbids scripts and fetching, and every value on it is escaped.
- A page that cannot be written is skipped. It never fails a job.

**Left out:** the editable tables and the dashboard of Heron for Revit's companion. For those the page must send something back, and that needs a local
server with a token. That is a decision of its own.

</details>

---

**See also:** [What else to know about these three](05-known-limits.md#27-attribute-sheets-folder-checks-and-the-companion-page-have-their-own-limits) ·
[Blocks, attributes and references](tools/blocks-attributes-and-references.md) · [Checks and reports](tools/checks-and-reports.md) ·
[All documents](README.md)
