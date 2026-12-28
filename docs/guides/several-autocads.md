# Several AutoCADs and several chats

> [!NOTE]
> **Use 1.11.0 or newer for this.** It was seen working with **two** AutoCAD 2027 open. Three at once, two different years, and closing
> one of them while Heron is connected were not tried. With 1.10.0 or older it is safest to work with **one AutoCAD at a time**.

---

## The rules

1. **One chat at a time works in an AutoCAD.**
2. **Heron never guesses.** With two AutoCADs connected, it does nothing until you say which one.
3. **It never moves on by itself.** If the chosen AutoCAD closes, Heron stops and asks.
4. **Each AutoCAD has its own Heron button and its own padlocks.**

## Work with two AutoCADs

1. Press **Heron** in each AutoCAD a chat may use. Leave the others black.
2. Ask: *"Which AutoCADs are connected?"* Claude names each one by its year, its drawing and its process number.
3. Say which one: *"Work in the AutoCAD 2027 with plan.dwg."*
4. Let Claude check that drawing first. It may have other units.

> [!NOTE]
> With 1.10.0 or older, Heron finds the second AutoCAD only when it has a **saved** drawing open. 1.11.0 does not need that.

Two AutoCADs of the same year? **Bridge Status**, under the arrow of the Heron button, shows the process number of that one.

## "This AutoCAD is in use by another chat"

Another chat holds it. Any one of these frees it:

- Press **Free this AutoCAD** under the arrow of the Heron button, or type `HERONFREE`.
- Wait 3 quiet minutes.
- Since 1.11.0: tell the other chat *"let go of this AutoCAD"*, or close that chat.

It cannot be freed while Heron works in it, or while a question to you is open. Answer the question first.

## Several drawings in one AutoCAD

Heron works in the drawing it looked at last. If you click another drawing in the middle of the work, the next change is refused.
Go back to the right drawing, or ask Claude to check the status again.

---

**Next:** [Sheets and PDF](sheets-and-pdf.md) · [All guides](../README.md)
