# Sheets and PDF

From a finished model space to an issued PDF. Making sheets needs **Changes**. A PDF needs **Changes and Publish**.

| I want to | Go to |
|---|---|
| make one sheet | [One sheet](#one-sheet) |
| make a whole set from my drawing list | [A whole drawing list](#a-whole-drawing-list) |
| change a viewport | [Change a viewport](#change-a-viewport) |
| make a PDF | [Make the PDF](#make-the-pdf) |
| clean up an IFC or Revit export | [An import into a shop drawing](#an-import-into-a-shop-drawing) |

---

## One sheet

Do it in this order. Each line is what you say in the chat.

1. **Name the area once.** *"Save the area round the ground floor plan as GROUND-FLOOR."*
   From then on that name always means the same area, for a viewport and for a plot.
2. **Make the sheet.** *"Make sheet A-101 on A1, landscape, with monochrome.ctb."*
3. **Put the title block in.** *"Put our title block TTLB-A1 on it, drawing number A-101."*
4. **Add the viewport.** *"Add a viewport of GROUND-FLOOR at 1:100."*
   No scale given? Heron takes the largest standard scale that fits, and tells you which.
5. **Look.** *"Show me a picture of sheet A-101."*

The viewport is **locked**, so nobody changes the scale by zooming inside it.

## A whole drawing list

Give Claude your list, with a number, a title, a scale and a view for each sheet:

| Number | Title | Scale | View |
|---|---|---|---|
| M-101 | GROUND FLOOR HVAC | 1:100 | GF-HVAC |
| M-102 | FIRST FLOOR HVAC | 1:100 | FF-HVAC |
| M-001 | COVER SHEET | | |

> Make these sheets on A1 with our title block TTLB-A1. Do a dry run first.

- **The views must be there before.** Save each area under its name first.
- **The list is checked first.** A number used twice, or a view that is missing: Heron says so and makes nothing.
- **One Ctrl+Z** takes the whole set back.
- You can also say: *"Copy sheet M-100 for each new one."*

## Change a viewport

> Set the viewport on M-101 to 1:50.

> Make it 160 mm high and centre it on the pump.

This needs the **next release**. With 1.10.0 or older, change the viewport by hand.

## Make the PDF

1. **Save the drawing first.** Heron makes the PDF from the saved file, and refuses a drawing with changes that are not saved.
2. Turn **Publish** on in Settings.
3. Ask:

   > Publish all the sheets to one PDF: D:\Job\Issue\M-100 set.pdf

4. **Open the PDF and look at every sheet** before you send it.

Also possible:

- *"Only sheets M-101 to M-104."*
- *"One PDF of every drawing in the folder D:\Job\Issue."* Drawings go in name order, M-2 before M-10.

> [!IMPORTANT]
> **With 1.10.0 or older:**
> - Use a **new file name** each time. Heron does not replace a PDF that is already there.
> - Heron waits only 5 minutes for a big set. [What to do then](../TROUBLESHOOTING.md#a-pdf-that-takes-more-than-5-minutes)

## An import into a shop drawing

An IFC or Revit export has strange layer names, and colours set on every single object. Ask in this order:

1. *"Do a dry run: put this IFC import on our layers."* Read the counts and agree them.
2. *"Now do it, and set everything to ByLayer."*
3. *"Flatten it to level 0 and take everything off layer 0."*
4. *"Check it against our layer standard."*

Heron has a ready-made layer list for IFC names. It is a **starting point, not a standard**: give it your office's own rules for real work.

## A turned UCS

You may work in a UCS that is turned to a grid or a wall. Heron tells Claude when the drawing has one. Say *"draw it square to my UCS"* and
the work comes out turned like your grid. A UCS tilted in 3D is refused, because a flat point has no clear place there.

<details>
<summary><b>For power users: the tools behind this</b></summary>

<br>

Every option, with examples you can copy: [09 - Sheets, coordinates and shop drawings](../09-sheets-and-coordinates.md). Each tool in plain
words: [Sheets and printing](../TOOL-CATALOGUE.md#sheets-and-printing) in the tool catalogue.

</details>

---

**Next:** [3D and render](3d-and-render.md) · [All guides](../README.md)
