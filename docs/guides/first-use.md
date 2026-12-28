# First use, step by step

Your first ten minutes with Heron. You need Heron [installed](../INSTALL.md) and a **test drawing**, not a real job.

---

## 1. Connect

1. Start AutoCAD and open the test drawing.
2. Open the **Heron** tab and press **Heron** (or type `HERON`).

| <img src="../../autocad/Heron.AutoCAD.Addin/Resources/BridgeDisconnected.png" alt="black heron" width="48"> | <img src="../../autocad/Heron.AutoCAD.Addin/Resources/BridgeConnected.png" alt="orange heron" width="48"> |
|:---:|:---:|
| **Black:** no chat can see your drawing | **Orange:** a chat can reach this AutoCAD |

There is no pop-up when it works: the colour is the answer. Press **Heron** again to disconnect.

## 2. Say hello

Ask Claude in a **new chat**:

> Check the AutoCAD connection and tell me what's open.

Claude answers with your drawing's name, its units and how many layers it has. **Check that the units are right.** Heron draws in
the drawing's own units: in a millimetre drawing, 5000 means 5 metres.

## 3. Look first

You need no padlock to look:

> List the layers.

> What is the total length of the lines on layer M-PIPE?

> Show me a picture of this drawing.

## 4. Let Heron draw

1. Press **Settings** on the Heron tab.
2. Press **OFF** beside **Changes** and answer **Turn on**.
3. Ask:

> Draw a 5000 x 3000 rectangle at 0,0 on layer TEST, in red.

A card slides down at the top of AutoCAD while Heron works:

| The card says | Meaning |
|---|---|
| **Reading** (orange) | Heron only looks |
| **Changing** (orange) | Heron is changing your drawing |
| **Done** (green) | Finished |
| **Needs attention** (red) | It stopped. The chat says why |

> [!TIP]
> Let Heron finish before you click in AutoCAD. While the card shows a job, Heron closes every new box, also one you open yourself.

## 5. Read the first line of the answer

Every change starts with one of these:

| First line | Meaning | What you do |
|---|---|---|
| **DONE** | The work is in the drawing | Look at it |
| **NOTHING CHANGED** | The drawing is as it was | Nothing |
| **REFUSED** | Heron said no before it did anything | Read the reason. It is often a padlock |
| **OUTCOME UNKNOWN** | It broke off half-way | Look at the drawing before you ask again |

## 6. Take it back

Press **Ctrl+Z** in AutoCAD. One Heron change is one step. A job of several steps takes one Ctrl+Z for each step.

## 7. Finish

Press **Heron** again: the heron turns black, and no chat can reach your drawing. The next time you start AutoCAD, Heron and the
padlocks are off again. (Since 1.11.0 the padlocks can have [your own start](buttons-and-padlocks.md#keep-your-switches-for-every-start).)

---

## How to ask well

| Say | Example |
|---|---|
| **what**, with sizes | *"a 600 x 400 duct, 3 m long"* |
| **where** | *"from 0,0 to the right"*, *"square to my UCS"* |
| **on which layer** | *"on M-DUCT-SUPP"* |
| **try it first** | *"do a dry run and tell me what would change"* |
| **show it** | *"show me what you drew"* |

Heron does not know your office rules by itself. Tell Claude once: *"Remember for this project: scale 1:50, text 2.5 mm."* It
keeps that for the project.

---

**Next:** [Buttons and padlocks](buttons-and-padlocks.md) · [All guides](../README.md)
