# Disclaimer: what Heron's checks mean

**Heron AI for AutoCAD checks drawings. It does not approve them.** Read this before you use a check list or a standards check on
real work.

---

## PASS means the checked value is met

When a line of a check list (`autocad_checklist`) or a rule of the standards check (`autocad_check_standards`) says **PASS**, it means
one thing only: **the checked value is met**, for what Heron could read in this drawing, against the source named on that line.

The source is the clause the modeller gave to the check (for example "Office CAD standard 3.1"), or the check list or rules file
itself.

PASS does **not** mean:

- that the drawing meets a code, a client standard or an authority's rules;
- that the design is right, safe or buildable;
- that anything Heron did not check is fine.

**Heron never says a drawing complies.** It has no way to know, and it does not sign anything off. A competent person checks the
drawing and signs it, as before.

## The four results

| Result | What it means |
|---|---|
| **PASS** | The checked value is met, against the named source. |
| **FAIL** | The checked value is not met. The objects are named, so you can zoom to them. |
| **NO DATA** | Heron could not decide. What the check needs is not in the drawing, or could not be read: no such title block, unreadable xrefs, or only a part of the objects read. **It never counts as a PASS.** |
| **NOT RUN** | The check was switched off for this project. In a check of a whole folder: also a drawing that could not be opened, with the reason. |

Every run ends with a coverage line, for example **"3 of 5 decided, 1 no data, 1 not run"**. Read it together with the result: a PASS
that decided 1 of 5 checks says very little.

## Reports

A saved report (`autocad_checklist_report` writes an Excel workbook and an HTML page next to the drawing) uses the same words. It
is a record of what was checked and when. It is not a certificate.

## Your responsibility

- Heron is a tool for the modeller. **The modeller and the engineer remain responsible** for the drawing, for choosing the checks,
  and for what is issued.
- Heron is an early release. Most of its tools have not been checked in a real AutoCAD yet:
  [what has really been checked](README.md#what-has-really-been-checked).
- The software is provided "as is", without warranty of any kind. See [LICENSE](LICENSE).

---

**See also:** [What Heron cannot do](docs/guides/what-heron-cannot-do.md) · [Security](SECURITY.md)
