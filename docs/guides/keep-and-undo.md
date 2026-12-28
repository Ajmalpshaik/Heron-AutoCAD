# Keep, undo and erased objects

Three ways to take back what Heron did:

| You want to | Do this |
|---|---|
| take back the last thing, now | Press **Ctrl+Z** in AutoCAD |
| decide after each change | Turn on **Ask to Keep** in Settings |
| get back what Heron erased | Answer **Bring them back** when it asks |

> [!IMPORTANT]
> **With Heron 1.10.0 or older:** once you have done anything in the drawing yourself, use **Ctrl+Z**, not "undo that" in the chat.
> Asked a second time, "undo that" can take your own work. 1.11.0 refuses when it sees work of yours.

---

## Ask to Keep

Turn it on in **Settings**. After each change, Heron selects what it made, zooms to it and asks: **Keep what Heron just did?**

| Answer | What happens |
|---|---|
| **Keep it** | The change stays, as one undo step |
| **Discard it** | The drawing goes back to how it was |
| **Keep, and keep the rest of this job without asking** | No more questions, until 10 quiet minutes have passed |
| Esc, ✕, or no answer for 9 minutes | The same as **Discard it** |

Without it, a change is kept at once, and you take it back with Ctrl+Z. Answer the question **before** you stop a chat.

## When Heron erases something

This question is on every time AutoCAD starts, unless you saved [your own start](buttons-and-padlocks.md#keep-your-switches-for-every-start).

| After | It asks |
|---|---|
| deleting objects | **Bring them back** or **Keep them erased** |
| join, explode, trim or break, which replace objects | **Undo the whole change** or **Keep the change** |

Answer it before you close the drawing: after that, nothing can come back. If the drawing was not saved after the erase, the file
still has the objects.

## Ctrl+Z

- One change is one step, even when it draws 500 objects.
- A job of several steps (a sequence, a saved command, a prepared job) takes one Ctrl+Z for each step.
- **It does not undo a file.** A saved drawing or a PDF stays as it is.

## "Undo that" in the chat, and Undo in the palette

Both take back only Heron's **own last change**, and only when nothing else happened after it. If Heron is not sure, it refuses. That
is on purpose: use Ctrl+Z then.

To see what Heron did, open **Heron palette** under the arrow of the Heron button. **Activity** lists its last changes, with
**Select**, **Zoom** and **Undo**. A button is there only when it can do something.

## Try it without changing anything

Ask for a **dry run**: *"Do a dry run and tell me what would change."* Heron does the job, tells you the result and puts the
drawing back. A save, a PDF, a command and AutoLISP cannot do a dry run.

---

**Next:** [Several AutoCADs and several chats](several-autocads.md) · [Help: "Undo that" is refused](../TROUBLESHOOTING.md#undo-that-is-refused) · [All guides](../README.md)
