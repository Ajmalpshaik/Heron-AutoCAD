# What Heron cannot do

The limits you meet as a modeller, in short. For the reason behind each one, and the traps for developers, read
[05 - Known limits](../05-known-limits.md).

---

## Not possible

| Heron cannot | Do this instead |
|---|---|
| work with **AutoCAD LT**, or on a Mac | Use the full AutoCAD on Windows |
| work in an AutoCAD where you did not press **Heron** | Press **Heron** |
| turn a padlock on by itself | Click it in **Settings** |
| **render** | Heron sets it up. You press **Render** |
| say that a drawing complies with a code or a standard | A competent person checks and signs it. See the [Disclaimer](../../DISCLAIMER.md) |
| undo a saved file or a PDF | Keep a copy, or use a new file name |
| change Revit | That is [Heron AI for Revit](https://github.com/Ajmalpshaik/Heron-AI), a separate program |

## Possible, with care

| Job | What to know |
|---|---|
| **A picture of a whole big sheet** | Small text does not show on an A1 sheet. Ask for a picture of one part |
| **A preview of a scene with a sun** | It shows no sun and no shadows. Only a render does |
| **A very big drawing** | Lists take longer. Ask for one layer, or for a count first |
| **Two AutoCADs open** | Heron asks which one. See [Several AutoCADs](several-autocads.md) |
| **AutoCAD run as Administrator** | Heron cannot reach it. Start AutoCAD the normal way |
| **Flatten** | It moves work to one level. 3D polylines, solids and dimensions stay as they are, and Heron names them. Use AutoCAD's own FLATTEN for those |
| **Text and tables on a mirrored UCS** | Refused, because they would read mirrored |

## With Heron 1.10.0 or older

1.11.0 corrects these. Until you have it:

| Job | Be careful |
|---|---|
| **"Undo that"** | Use **Ctrl+Z** once you have done anything yourself |
| **A PDF that takes more than 5 minutes** | Publish to a new file name and check every sheet |
| **Stopping a chat in the middle of a job** | Answer an open question first. [If your own save is refused](../TROUBLESHOOTING.md#after-you-stop-a-chat-your-own-save-or-plot-is-refused) |
| **Flatten** | It moves only one end of a line. Use AutoCAD's own FLATTEN |
| **Deleting a layer** | A dot in a layer name can match another layer: M.DUCT also touches M-DUCT. Check the name first |
| **Break lines at blocks** | A line can be left half cut. Check the result |
| **Find and replace** | The text can lose its height, font or colour. Check the result |
| **Run** in the Heron palette | It does not work. Ask Claude to run the saved command |

## Not tried yet

Heron has been checked live **only in AutoCAD 2027**: of the 1069 checks 768 passed, and 291 were never run. For 2020 to 2026 it is built but was
never run. Each tool shows its own state in the [tool catalogue](../TOOL-CATALOGUE.md#every-tool-at-a-glance).

---

**Next:** [Help: every message and its fix](../TROUBLESHOOTING.md) · [All guides](../README.md)
