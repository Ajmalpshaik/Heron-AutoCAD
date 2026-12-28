# Help

Find your message in the table, click it, and do what it says. Nothing fits? Ask Claude: *"Why can't you do this?"* It gives the
real reason, even with AutoCAD closed.

> [!TIP]
> **Three things solve most problems.** Is the heron **orange**? Is the right **padlock** on? Is AutoCAD waiting for something?
> Then press **Esc** in AutoCAD.

## Find your problem

| Heron cannot start or connect | What to do |
|---|---|
| "AutoCAD is not connected to Heron" | [Press Heron](#autocad-is-not-connected-to-heron) |
| "No running AutoCAD instance was found" | [Open AutoCAD](#no-running-autocad-instance-was-found) |
| Claude does not show the AutoCAD tools | [Restart Claude](#claude-does-not-show-the-autocad-tools) |
| "2 AutoCADs are connected to Heron" | [Say which one](#2-autocads-are-connected-to-heron) |
| "Heron could not reach the AutoCAD it works in" | [Open a saved drawing](#heron-could-not-reach-the-autocad-it-works-in) |
| "This AutoCAD is in use by another chat" | [Free it](#this-autocad-is-in-use-by-another-chat) |
| "Lost the COM connection", "did not answer Heron" | [Look at AutoCAD](#lost-the-com-connection-or-autocad-did-not-answer) |
| `versions` says "DIFFERENT RELEASES" | [Update both parts](#versions-says-different-releases) |

| Heron says no | What to do |
|---|---|
| "Changes is off", "Publish is off", "Admin is off" | [Turn it on](#a-padlock-is-off) |
| "Changes is held off by a Windows policy" | [Ask your IT](#changes-is-held-off-by-a-windows-policy) |
| "The active drawing changed from ... to ..." | [Go back to your drawing](#the-active-drawing-changed) |
| "AutoCAD stayed busy", "in the middle of a command" | [Press Esc](#autocad-is-busy-or-in-the-middle-of-a-command) |
| "Undo that" is refused | [Use Ctrl+Z](#undo-that-is-refused) |
| "REFUSED ... has no parameter ..." | [Use the right name](#refused-has-no-parameter) |
| A change to an object is refused | [Unlock the layer](#entity-changes-are-refused) |

| Something went wrong | What to do |
|---|---|
| "Outcome unknown" | [Look at the drawing first](#outcome-unknown) |
| Your own save or plot is refused | [After you stop a chat](#after-you-stop-a-chat-your-own-save-or-plot-is-refused) |
| A PDF takes very long | [More than 5 minutes](#a-pdf-that-takes-more-than-5-minutes) |
| "NOT published: ... is still the earlier PDF", "NOT replaced" | [Close the PDF](#not-published-is-still-the-earlier-pdf) |
| "DONE", but you see nothing | [Zoom, and check the layer](#a-drawing-tool-succeeded-but-nothing-appeared) |
| A hatch fails or fills the wrong area | [Close the shape](#hatch-fails-or-fills-the-wrong-area) |
| "Unsigned Executable File" | [Do not load it](#autocad-shows-unsigned-executable-file) |
| Heron is slow | [Ask for less](#performance-is-poor-on-a-large-drawing) |

Do you build Heron from its source, or write your own steps? See [For developers](#for-developers).

Some messages come only with **1.11.0 or newer**.

---

# Start and connect

## "AutoCAD is not connected to Heron"

Press **Heron** on the Heron tab, or type `HERON`. The heron turns orange.

**There is no Heron tab?** The plug-in is not installed, or it did not load. Close AutoCAD and run the setup again (or
`Install.bat`). Still no tab: read the newest file in `%LOCALAPPDATA%\Heron\autocad\logs\`.

## "No running AutoCAD instance was found"

Check these, the most likely first:

1. **AutoCAD is not open.** Open it, with a drawing.
2. **AutoCAD is still loading.** Wait until you see the drawing area.
3. **One of the two runs as Administrator.** Windows keeps such programs apart. Close both and start both the normal way.
4. **You have AutoCAD LT.** Nothing can connect to LT. You need the full AutoCAD.
5. **AutoCAD was never opened on this PC.** Start it once.

<details>
<summary><b>How to see whether a program runs as Administrator</b></summary>

<br>

Open Task Manager > **Details**, right-click the column titles, and add **Elevated**. `acad.exe` and `autocad-mcp.exe` must show the
same.

</details>

## Claude does not show the AutoCAD tools

1. **Restart Claude completely.** Closing the window is not enough: right-click its icon by the clock and choose **Quit**. Then open
   it again.
2. **Start a new chat.**
3. **Run the setup again**, with Claude closed. Its last page says whether Claude is connected:
   [what each line means](INSTALL.md#5-connect-claude).

Still nothing: see [The server does not start](#the-server-shows-failed--server-disconnected).

## "2 AutoCADs are connected to Heron"

Heron never guesses. The message names each AutoCAD by its year, its drawing and its process number. **Tell the chat which one.**
Or press **Heron** in the one you do not want, to disconnect it.

More: [Several AutoCADs](guides/several-autocads.md).

## "Heron could not reach the AutoCAD it works in"

- **Heron 1.10.0 or older:** open or save a drawing in that AutoCAD. Windows shows a second AutoCAD only by its saved drawings.
  1.11.0 does not need this.
- **The message says "Administrator":** close that AutoCAD and start it the normal way.

## "This AutoCAD is in use by another chat"

Another chat holds it. The message says how long ago it used it. Do one of these:

- Press **Free this AutoCAD** under the arrow of the Heron button, or type `HERONFREE`.
- Wait 3 quiet minutes.
- Since 1.11.0: tell that chat to let go of it, or close that chat.

## Lost the COM connection, or AutoCAD did not answer

The message says which one it is:

| It says | What to do |
|---|---|
| **it is no longer running** | AutoCAD closed or crashed. Start it, open the drawing, press **Heron**. Was the Render Environment & Exposure palette open? Close it: it can end AutoCAD ([known limit 22](05-known-limits.md#22-lights-materials-the-saved-3d-view-and-the-render-set-up-have-their-own-limits)) |
| **still running ... but did not answer Heron** | Nothing is lost. Let the command finish, or close the box that is open. Then ask again |
| **cannot tell whether AutoCAD is still running** | Look at AutoCAD, then do one of the two above |

Heron connects again by itself at your next question.

## `versions` says "DIFFERENT RELEASES"

The plug-in in AutoCAD and the server in Claude come from two releases. Close AutoCAD and Claude, and run the newest setup. It brings
both: [Update](INSTALL.md#8-update).

| It says | Meaning |
|---|---|
| **MATCH** | Right, also when the two numbers are not the same: each part has its own number |
| **NOT KNOWN** | Not a fault. This server does not know your pair of versions |
| **DIFFERENT RELEASES**, also after the update | Claude starts another copy of the server. The setup never replaces that entry: [Connect Claude](INSTALL.md#5-connect-claude) |

---

# Heron says no

## A padlock is off

*"Changes is off"*, *"Publish is off"* or *"Admin is off"*. This is the guard doing its work, not a fault. Press **Settings** on the
Heron tab, press **OFF** beside that padlock, and answer **Turn on**.

- **It was on yesterday?** Every padlock is off each time AutoCAD starts, unless you saved
  [your own start](guides/buttons-and-padlocks.md#keep-your-switches-for-every-start). Each open AutoCAD has its own.
- **You wrote it in `heron-autocad.config`?** That file no longer turns a padlock on. Only a click in Settings does.

Which padlock for which job: [Buttons and padlocks](guides/buttons-and-padlocks.md#the-three-padlocks).

## Changes is held off by a Windows policy

Your office's IT holds this padlock off. Settings shows it as **HELD**, and you cannot press it. Ask the person who looks after the
PC. When they lift it, turn the padlock on in Settings: it does not come back on by itself.

For the IT person: [the policy values](06-heron-plugin.md#a-windows-policy-can-hold-a-padlock-off).

## The active drawing changed

*"The active drawing changed from ... to ..."* You clicked another drawing after Heron last looked. Go back to the drawing you mean,
or ask Claude to check the status. Then the change goes through.

## AutoCAD is busy, or in the middle of a command

*"AutoCAD stayed busy and never accepted the request"* or *"AutoCAD is in the middle of a command"*. AutoCAD is waiting for
something. Look at it:

- **A box is open:** close it.
- **The command line asks for something** (`Specify first point:`): press **Esc**.
- **You are editing with grips:** press **Esc** twice.

Then ask again.

## "Undo that" is refused

Heron is not sure that only its own last change would go. Press **Ctrl+Z** in AutoCAD, one step at a time, and look.

> [!IMPORTANT]
> **With Heron 1.10.0 or older, use Ctrl+Z, not "undo that", once you have done anything in the drawing yourself.** Asked a second
> time, it can take what you drew. And it does not see a layer, a style, a setting or a page setup of yours at all.
> 1.11.0 refuses when it sees work of yours.

More: [Keep, undo and erased objects](guides/keep-and-undo.md).

## REFUSED: has no parameter

*"REFUSED ... has no parameter ..."* Claude used an option that this tool does not have. Nothing was done. The message often gives
the right name: "Did you mean ...". Tell Claude to use it.

An old **saved command** with a wrong option stops the same way. Ask Claude to save it again without that option.

## Entity changes are refused

The layer is locked or frozen. Ask Claude to unlock it. Or say: *"Change it anyway, and lock the layer again after."*

## "That property does not exist on that entity type"

You asked for something that one kind of object does not have, for example a radius on a line. The other objects are changed. The
answer names what was skipped.

---

# Something went wrong

## "Outcome unknown"

AutoCAD went busy half-way, or did not answer. **Part of the work may be in the drawing.**

1. Look at the drawing.
2. To take the job back, press **Ctrl+Z** one step at a time, until Heron's work is gone. Stop there.
3. Ask again.

> [!CAUTION]
> **Was it a save, a PDF or another file?** Then look at the file, and do **not** press Ctrl+Z. It would take your own work, not the
> file.

## After you stop a chat, your own save or plot is refused

**With Heron 1.10.0 or older**, a chat that you stop in the middle of a job (Esc or Stop) can leave that job open in AutoCAD.

| What you see | What helps |
|---|---|
| **Your own Ctrl+S or Plot is refused** ("Heron stopped QSAVE: ... while Publish is off") | Turn **Publish** on in Settings, save, and turn it off again. While it is on, a chat may save and plot too. The refusal comes back until you close AutoCAD and start it again. A new job, or Disconnect, does not clear it |
| **Boxes you open yourself close at once** | Ask the chat for a small job, for example *"check the AutoCAD status"* |
| **Another chat is kept out** | Press **Free this AutoCAD**, or disconnect and connect again |

**From 1.11.0 on**, Heron ends such a job by itself (tested offline only, group CK). If the chat says a question is still open,
answer it in AutoCAD.
[The limits of this](05-known-limits.md#46-a-call-you-stop-in-the-chat-has-its-own-limits)

## A PDF that takes more than 5 minutes

**With Heron 1.10.0 or older**, the chat waits 5 minutes. Then it says "Outcome unknown", while AutoCAD may still be working on the
PDF. From then on Heron watches nothing: a box may wait for you in AutoCAD, and a sheet may be missing.

1. Publish a big set to a **new file name**. Your old good PDF is then safe.
2. Wait until AutoCAD is done.
3. **Look at every sheet** before you send it.

1.11.0 waits up to 30 minutes and watches to the end. A PDF that takes that long was not tried in AutoCAD yet (row CK14).

## NOT published: is still the earlier PDF

*"NOT published: ... is still the earlier PDF"*. The old PDF was not replaced. Close it in your PDF viewer, or give another name.

Since 1.11.0 it says *"NOT replaced"* when the old PDF is open in a viewer. The new one is then beside it, as `<name> (new).pdf`.

With 1.10.0 or older, Heron never replaces a PDF that is already there. Give a new name, or delete the old one first.

## A drawing tool succeeded but nothing appeared

- **It is off the screen.** Say *"zoom to everything"*.
- **You cannot see its layer.** It is off, or frozen, or it has the colour of the background. Ask Claude to check the layer it drew
  on.
- **It is in the other space.** Heron draws in model space, unless you ask for the sheet.
- **It is a point.** A point is one dot on the screen. Set `PDMODE` to 3 or 34 to see it.

## Hatch fails or fills the wrong area

The shape must be **closed**. Say *"close that polyline, then hatch it"*.

**The hatch is one dark patch?** The pattern is too small for your units. In a millimetre drawing, ask for scale 20 or more.

## AutoCAD shows "Unsigned Executable File"

**At the first start after an install**, AutoCAD may ask about Heron's own plug-in. That is
[normal](INSTALL.md#4-the-warnings-you-will-see-the-files-are-unsigned).

**For a `.lsp` file, it is not a Heron tool.** Heron never loads a `.lsp` file. An office routine does, or an AI that wrote its own
file. Press **Do Not Load**, unless you know the file. Tell the AI to send its LISP as expressions.

> [!CAUTION]
> Do not set `SECURELOAD` to 0, and do not add the temp folder to Trusted Locations. Then any file there could run without asking.

## Ctrl+Z does nothing the first time after Claude reads the drawing

Press **Ctrl+Z** again, one step at a time, and look. Nothing is lost.

The reason: AutoCAD may keep an empty undo step when Heron reads the drawing, for example for a list of objects. The first Ctrl+Z takes
only that step. This is AutoCAD's own doing, and Heron cannot prevent all of it
([known limit 26](05-known-limits.md#26-a-job-that-changed-nothing-may-still-leave-an-undo-step)).

## Performance is poor on a large drawing

Reading thousands of objects takes time. Ask for less:

- *"Only count them first."*
- *"Only the lines on layer M-PIPE."*
- Select the objects yourself, and say *"only the selected ones"*.

---

# For developers

For people who run Heron from its source, or write steps, batches and AutoLISP.

## The server shows "failed" / "Server disconnected"

The server stopped before Claude could talk to it. Start it yourself to see the real error.

Installed with the setup:

```powershell
& "$env:LOCALAPPDATA\Heron\autocad\autocad-mcp.exe" --list-tools
```

From the source:

```powershell
.venv\Scripts\autocad-mcp.exe --list-tools
```

It should print the tools. Anything else is the fault. Without `--list-tools`, a good server prints nothing and seems to hang: it
waits for Claude. Press Ctrl+C.

After the repair, restart the server in Claude. A server that failed does not try again by itself.

<details>
<summary><b>The path or the JSON in Claude's settings is wrong</b></summary>

<br>

- From the source, the entry must point at `.venv\Scripts\autocad-mcp.exe`, with every backslash doubled:
  `"C:\\path\\to\\Heron-AutoCAD\\.venv\\Scripts\\autocad-mcp.exe"`. Installed with the setup: the path is in
  [INSTALL, section 5](INSTALL.md#5-connect-claude).
- One comma too many, or a missing brace, and Claude Desktop skips the whole file without a word. Check it with a JSON validator.

</details>

<details>
<summary><b>ModuleNotFoundError: a half-installed package in the virtual environment</b></summary>

<br>

An install that was broken off leaves a package with files missing. It has happened to `cryptography`, which the MCP library needs.
The sign is a `.dist-info` folder without a `RECORD` file. Find them (Git Bash):

```bash
for d in .venv/Lib/site-packages/*.dist-info; do [ -f "$d/RECORD" ] || echo "CORRUPT: $d"; done
```

Install what it names again:

```bash
uv pip install --python .venv/Scripts/python.exe --force-reinstall cryptography
```

If uv warns that it could not uninstall the old version because `RECORD` is missing, delete that old `.dist-info` folder by hand
afterwards. Two of them for one package confuse later installs. Then check the whole way:

```bash
.venv/Scripts/python.exe tools/protocol_check.py
```

</details>

## "Heron's padlock guard refused this step"

Claude Code, working in this repository, tried to write `heron-autocad.config` or the Heron policy key. The guard
(`.claude/hooks/guard_padlocks.py`) stopped it, and nothing was written. A chat must never switch a padlock. If Claude only meant to
read or name the file, ask it to do that without the writing part.

## `autocad_batch_draw` produces no output

The batch goes to AutoCAD as short AutoLISP expressions, as if you typed them ([D-21](DECISIONS.md)). No file is written or loaded,
so `SECURELOAD` has no part in it. Look at these:

- **AutoCAD is in a command.** A prompt swallows the expressions. Press Esc and run it again.
- **Heron is not connected, or Changes is off.** The refusal says so.
- **The layer is locked or frozen.** See the next section.

To check that AutoLISP works at all, run `autocad_run_lisp` with `(getvar "INSUNITS")`. A number back means it works.

## Batch reports `failed` for some operations

AutoCAD's `entmake` refused them. The usual causes, in order:

- **The layer is locked or frozen.** Unlock it with `autocad_set_layer_state`.
- **The shape is nothing:** a zero radius, or a rectangle whose corners share an X or a Y. Most are caught before, not all.
- **The drawing does not have that text style or linetype.**

`created` counts what is really in the drawing.

## `autocad_run_lisp` returns `timed_out`

- It waits for input: press Esc in AutoCAD. Since 1.11.0 Heron does this by itself after a few seconds.
- It still works: look at AutoCAD and wait. Next time send the job in smaller parts.

A mistake in the AutoLISP comes back at once as `lisp_error`, with AutoCAD's own words ([D-129](DECISIONS.md)). A result of `"nil"`
is not a failure: it is LISP's empty value.

An `autocad_send_command` whose text was not complete leaves its command waiting. Since 1.11.0 Heron ends it by itself and names it in
`cancelled_command` ([D-210](DECISIONS.md)). In 1.10.0 and older, press Esc.

## Options that help

| You want | Use |
|---|---|
| a count before a list | `summary_only=true` on `autocad_list_entities` |
| fewer objects | `layer` and `entity_type`: AutoCAD does the filtering |
| only the handles | `include_geometry=false` |
| a faster layer list | leave out `include_entity_counts=true` |
| to change work on a locked layer | `layer_lock_override=true` on `autocad_modify_entity` |
| a closed boundary for a hatch | `closed=true` on `autocad_modify_entity` |
| to draw on the sheet | `space="paper"` |

---

# Still stuck?

1. Ask Claude: *"What went wrong with Heron in the last days?"*
2. Open an [Issue](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues). Write your AutoCAD version, what you asked, and the message
   word for word. **Do not attach a client's drawing:** the page is public.
3. From the source, the smoke test shows which part is broken:

   ```powershell
   .venv\Scripts\python.exe tools\smoke_test.py
   ```

**Back to:** [All guides](README.md) · [Install](INSTALL.md)
