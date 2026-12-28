# 06 - The Heron plug-in in AutoCAD

The full reference of the plug-in: every button and window, what happens during a job, and how the plug-in and the server work together inside.

**Only want to use Heron?** The short pages are [Buttons and padlocks](guides/buttons-and-padlocks.md), [Keep, undo and erased
objects](guides/keep-and-undo.md) and [Several AutoCADs and several chats](guides/several-autocads.md).

| Part | Sections |
|---|---|
| **[What you see](#what-you-see)** | [1. The ribbon](#1-the-ribbon) · [2. Bridge Status](#2-bridge-status) · [3. The activity banner](#3-the-activity-banner) · [3a. A box AutoCAD opens](#3a-a-box-autocad-opens-during-a-job) · [10. The Heron palette](#10-the-heron-palette-plug-in-160-d-68) |
| **[What happens during a job](#what-happens-during-a-job)** | [4. Keep or Discard](#4-keep-or-discard) · [Counted and erased objects](#what-a-job-really-did-and-erasures-d-50) · [The first line of an answer](#the-plain-line-a-change-job-answers-with-d-62) · [Dry runs](#a-dry-run-of-any-change-d-63) · [5. One chat at a time](#5-one-chat-at-a-time) |
| **[How it works inside](#how-it-works-inside)** | [6. Server and plug-in](#6-how-the-server-and-the-plug-in-talk-protocol-1) · [6a. What the plug-in does itself](#6a-what-the-plug-in-does-itself-plug-in-120) · [6b. Drawing events](#6b-drawing-events-plug-in-d-98-48) · [7. Files on disk](#7-files-on-disk) · [8. Versions](#8-versions) · [9. For developers](#9-for-developers) |

For the office's IT: [a Windows policy can hold a padlock off](#a-windows-policy-can-hold-a-padlock-off).

- Other pages point at the section numbers, so section 10 keeps its number though it stands with the first part.
- **Since 1.11.0** marks what 1.10.0 and older do not have. So does a decision numbered **D-160 or higher**.
- What was checked in a live AutoCAD, and with what result, is only in [NEEDS-CHECKING](NEEDS-CHECKING.md). Not run yet: the palette (group X), the
  padlocks after a restart and the Windows policy (R), the Settings window as it is now (BX), and a call stopped in the chat (most of CK).
- The code is in [`autocad/`](../autocad/README.md). The first decisions: [D-12 to D-14](DECISIONS.md).

---

## What you see

### 1. The ribbon

Tab **Heron**, panel **AI Bridge**: two buttons, with the same layout and icons as Heron for Revit ([D-44](DECISIONS.md)). The arrow under **Heron**
opens the rest.

| Button | What it does | Command |
|---|---|---|
| **Heron** (top half) | Connects, or disconnects. No box when it works: the icon is the answer (orange heron = connected, black = not) | `HERON` |
| **Bridge Status** (arrow) | The state, the Changes card, and Connect or Disconnect: [section 2](#2-bridge-status) | `HERONSTATUS` |
| **Heron palette** (arrow) | Opens or closes the docked palette: [section 10](#10-the-heron-palette-plug-in-160-d-68) | `HERONPALETTE` |
| **Free this AutoCAD** (arrow) | Lets another chat use this AutoCAD now, whichever chat holds it: [section 5](#5-one-chat-at-a-time). Changes nothing in a drawing | `HERONFREE` |
| **Stop Heron now** (arrow) | The emergency stop, for every chat: [below](#stop-heron-now) | `HERONSTOP` |
| **Settings** | The five switches in one window | `HERONSETTINGS` |

#### The five switches

| Switch in Settings | What it does | When AutoCAD starts | Command |
|---|---|---|---|
| **Changes** | Allows drawing, modifying, layers, deleting | Off | `HERONCHANGES` |
| **Admin** | Allows any command, AutoLISP, system variables, purge, audit. Works only while Changes is on | Off | `HERONADMIN` |
| **Publish** | Allows save, Save As, export and plot. Works only while Changes is on | Off | `HERONPUBLISH` |
| **Ask to Keep** | After each change, asks Keep or Discard: [section 4](#4-keep-or-discard) | Off | `HERONASKTOKEEP` |
| **Ask before keeping erased objects** | After a job erases anything, asks what to do with it: [below](#what-a-job-really-did-and-erasures-d-50). Off, what is erased stays erased with no box, and the chat's answer says it was kept without asking | **On** ([D-123](DECISIONS.md)) | `HERONASKERASE` |

- **AutoCAD starts disconnected, every time.** Only your press of **Heron** connects it ([D-73](DECISIONS.md)). Until then a chat can learn only that
  AutoCAD is running and not connected: `autocad_status` gives no drawing name, path or contents, and every other tool is refused.
- **Looking needs no padlock**, only the connection: status, lists, measuring, previews, zoom, switching drawings.
- **Turning a padlock on asks first. Turning it off never asks.** The two questions are the other way round: turning one **off** asks.
- **The padlocks live only in this AutoCAD's memory** ([D-59](DECISIONS.md)). Only your click turns one on: in Settings, or in the same question that
  `HERONCHANGES`, `HERONADMIN` and `HERONPUBLISH` open. No file can turn one on, so a chat that can write files cannot unlock itself.
- **Each open AutoCAD has its own padlocks.** Changes on in one is not on in another.
- **Since 1.11.0: your own default** ([D-193](DECISIONS.md)). **Make this my default** in Settings keeps the five switches as they are now, for your
  Windows user on this PC. Windows asks for an administrator's yes, because only an administrator can write that part of the registry. Every
  AutoCAD started after that has them, without asking. A policy still holds a padlock off. How to:
  [Keep your switches for every start](guides/buttons-and-padlocks.md#keep-your-switches-for-every-start).

#### The Settings window

Each switch has its padlock picture, its name, one line, and a button:

| Button | Means |
|---|---|
| **ON**, red | A padlock is on |
| **ON**, green | One of the two questions is on |
| **ON**, amber | Admin or Publish is on while Changes is off, so it does nothing. **Since 1.11.0** |
| **OFF** | Off |
| **HELD** | A [Windows policy](#a-windows-policy-can-hold-a-padlock-off) holds it off |

The line under Ask to Keep says **Keeping the rest of this job without asking.** while that answer holds. **Since 1.11.0** ([D-170](DECISIONS.md)) the
window opens where you left it, always whole on a screen. That place is the only thing it keeps in a file, never a switch. Tab moves an orange ring, Alt with
an underlined letter presses that switch, and Esc closes.

**The question when you turn a padlock on** (or a question off) names it, for example "Turn Changes on?". A tick says what still protects you, and a
warning sign says what Ctrl+Z cannot take back. Then you choose **Leave off** or the amber **Turn on**. For the two questions the buttons are **Keep asking** and
**Stop asking**.

Every Heron window is in one style, Heron for Revit's ([D-45](DECISIONS.md)): a dark card with a coloured strip on top, an orange heron and the
window's name, an ✕, and buttons at the bottom. Esc or the ✕ closes it, which is always the safe answer. Drag its header to move it.

#### Stop Heron now

Every chat is refused at once. A running job stops at its next request to the plug-in, and Heron presses Esc for the command that is running
([D-51](DECISIONS.md)). What AutoCAD already has in its queue (one batch) still finishes. A question that is open can still be answered. The stop stays until you
pick **Stop Heron now** again, or disconnect and connect.

#### A Windows policy can hold a padlock off

For an office that installs Heron for many modellers ([D-60](DECISIONS.md)). The PC's administrator sets DWORD values under
`HKLM\SOFTWARE\Policies\Heron\AutoCAD`:

| Value | 0 means |
|---|---|
| `AllowChanges` | Changes stays off |
| `AllowAdmin` | Admin stays off |
| `AllowPublish` | Publish stays off |
| `AskBeforeErasing` | The erase question starts **off** at every AutoCAD start ([D-123](DECISIONS.md)). This is not a hold: a click in Settings turns it on until AutoCAD restarts |

- Any other value, or no value, leaves that padlock to the modeller, and starts the erase question on. Ask to Keep has no policy.
- A held padlock shows **HELD** and the line "A Windows policy on this PC holds this off.", and cannot be pressed. A chat that asks for it is told
  that the policy holds it.
- A policy that arrives while AutoCAD runs counts from the next call, and turns that padlock off. When the policy is lifted, the padlock stays off
  until you turn it on.
- Only an administrator can write there, so no chat can lift a hold.

An example to copy, and how to undo it: [Buttons and padlocks](guides/buttons-and-padlocks.md#good-to-know).

### 2. Bridge Status

| State | Lamp and headline | Says | Buttons |
|---|---|---|---|
| Connected | orange, **Connected** | A chat can reach this AutoCAD session. Nothing in your drawings changes unless Changes is on. | Disconnect, **Close** (default) |
| Stopped, by Stop Heron now (**since 1.11.0**) | amber, **Stopped** | You stopped Heron, so no chat can work in this AutoCAD. Pick Stop Heron now again to let it go on. | Disconnect, **Close** (default) |
| Not connected | grey, **Not connected** | This AutoCAD is private. No chat can read your drawings or change them until you connect. | Close, **Connect this session** (default) |
| Did not start | red, **Heron did not start** | the error | Open log folder, **Close** (default) |

Below: the Changes card (amber ON, grey OFF; not shown when Heron did not start), then THIS SESSION with the versions, and the place of the address file
or of the logs. **Copy details** copies it all, for a report. Enter presses the default button, so it never disconnects.

### 3. The activity banner

A dark card slides down at the top of the AutoCAD window the moment a job is accepted ([D-45](DECISIONS.md)).

| Top line | Colour | Second line |
|---|---|---|
| Heron AI  ·  Reading | orange | the drawing  ·  the job, and the time so far |
| Heron AI  ·  Changing | orange | the same. The word says whether the drawing is being touched |
| Heron AI  ·  Done | green | the drawing  ·  what was done, and the time it took |
| Heron AI  ·  Needs attention | red | the drawing  ·  why it stopped |

- The outcome stays for 1.4 seconds, then the card slides away. Clicks pass through it, and it never takes the keyboard.
- It keeps moving while AutoCAD is busy, because it runs on its own thread.
- The command line keeps a line: `Heron: Draw Line. Done in 0.4 s`.
- To switch the banner off, write `"ui.activityBanner": false` in [the config file](#7-files-on-disk). A file Heron cannot read means the banner is on.

### 3a. A box AutoCAD opens during a job

While a Heron job runs, the plug-in watches for a box AutoCAD opens: a file dialog, "Save changes?", an error message. It closes the box the safe
way: **Cancel**, else **No**, else **Esc**. Never Yes, and OK or Close only on a message that has no other button and that
Esc did not close ([D-66](DECISIONS.md), [D-206](DECISIONS.md)). The chat is told: "AutoCAD showed 'Select File'; Heron closed it
with Cancel, nothing was kept from that step."

- **It never touches** a window that was open before the job began, a Heron window, or anything outside a job.
- **A box you open yourself while the banner shows a job is closed too.** Wait for the banner to go
  ([05 §25](05-known-limits.md#25-the-dialog-watch-closes-every-new-box-in-a-job)).
- After five boxes in one job it stops, and leaves the next one to you.

**One named answer (plug-in 1.7.0, [D-74](DECISIONS.md)).** You may have said the answer to a box a command will ask, for example "yes, purge them".
Then `autocad_send_command` or `autocad_run_lisp` can name it: `expect_box="Purge - Confirm Purge", press="Yes"`. The plug-in presses that button only
on a box with exactly that title, only once, and only in that call. Every other box is still cancelled. The chat is told "Heron pressed Yes on it, as
this call asked". Only an Admin job may do this, because the button may be Yes or OK.

### 10. The Heron palette (plug-in 1.6.0, [D-68](DECISIONS.md))

`HERONPALETTE`, or the arrow under Heron > **Heron palette**, opens a palette docked on the right, with two tabs. Press it again to close it.

#### Activity

Heron's recent changes in this AutoCAD, newest first, from every chat (30 kept; reads and zooms are left out). Each row says what the job was, the time,
the drawing, what became of it (done, discarded, stopped, undone), and what the plug-in counted: *made 3, changed 1, erased 0*.

It follows the drawings too ([D-98](DECISIONS.md), [section 6b](#6b-drawing-events-plug-in-d-98-48)). The top line says **In front: plan.dwg**. Between
the jobs stands one quiet line for each drawing event, the 15 newest: *b.dwg came to the front*, *Drawing1.dwg saved as plan.dwg*, *b.dwg closed*. A
job whose drawing is not the one in front says **not in front**.

**A card shows only the buttons that can act** ([D-124](DECISIONS.md)). A save, an export, a dry run, a refused job, or a job that made and changed nothing
has no buttons.

| Button | What it does | Shown when |
|---|---|---|
| **Select** | Selects what the job made or changed (up to 500) | the job left objects to show, and was not discarded or undone |
| **Zoom** | The same, and zooms to it. Leaves no undo step of its own | the same |
| **Undo** | Undoes the job, then checks that what it made is gone | it is Heron's newest job, a drawing change that ended well and changed something |

**Select and Zoom** work whichever chat holds this AutoCAD. They are refused while a job is running, or when another drawing is in front. They select only
drawing objects in the space in front ([D-132](DECISIONS.md)). A style, a layer, an object on another layout, or one inside a block definition is left out, and the
line under the list says how many and why.

**Undo is yours**, like Ctrl+Z: it needs no padlock and works on any chat's job. But it never takes your own work with it ([D-54](DECISIONS.md)).

> [!IMPORTANT]
> A plug-in of 1.10.0 or older sees only drawn objects of yours. With it, use **Ctrl+Z** after you changed a layer, a style or a setting yourself.
> 1.11.0 sees those too ([what stays unseen](05-known-limits.md#46-a-call-you-stop-in-the-chat-has-its-own-limits)).

<details>
<summary><b>When Undo is not shown, and when the press is refused</b></summary>

<br>

**The button is not shown** when:

- it is not Heron's newest change here, or the job is still running;
- the job ran an AutoCAD command, AutoLISP or a save (Admin or Publish), was discarded, did not finish well, changed nothing, or was itself an undo;
- Heron put no UNDO mark down before it and zoomed or showed objects since (one step back would undo the zoom);
- Heron put no UNDO mark down before it, and the erase question brought erased objects back after it (one step back would erase them again,
  [#244](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/244)).

**The press is refused, and says why,** when:

- a job is running, or another palette Undo is waiting;
- another drawing is in front;
- anything changed in a drawing outside Heron's jobs since it ended (your own work, or another program), or Heron cannot tell;
- Heron put no UNDO mark down before it, and there was a zoom, a save or another command since (**since 1.11.0**);
- UNDO is off, or keeps one step only (`UNDOCTL`).

**How it undoes.** With a mark: `UNDO Back` to it. Without: one `UNDO 1`. There is a mark only when the server says so at `end`
([D-130](DECISIONS.md)). With Ask to Keep on, the server still puts no mark down when AutoCAD is in a command. An older server that says nothing counts as no
mark.

**Waiting.** While a palette Undo waits for AutoCAD, no chat's job may begin: the chat is told "The modeller is undoing a Heron change from the Heron
palette right now. Try again in a moment." (one minute at most), so the undo can never land inside another job
([#138](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/138)). An Undo that AutoCAD has not started within 30 seconds is given up, and the line says so.
A job whose end never reached the plug-in stops blocking Select, Zoom and Undo after 20 minutes without a sign of life from it.

After a palette Undo, a chat's `autocad_undo_last` is refused: the drawing changed since.

</details>

#### Saved commands

> [!WARNING]
> **Run does not work in an installed Heron up to 1.10.0.** There, ask Claude in the chat to run the saved command. 1.11.0 mends it
> ([D-181](DECISIONS.md)); that was tested without AutoCAD only.

The commands saved in a chat (`autocad_saved_command`, [D-55](DECISIONS.md)). A new one shows here within about 2 seconds.

1. Type in **Search** to make the list shorter, and pick a command.
2. Fill its inputs. One with a star has no default and must be filled. The grey hint is the example.
3. Press **Run**, or Enter in a box.

A value is read as its example is. A number box takes a number ("1200", always with a dot for decimals), a list box takes a list (`[0, 0]`), a yes/no
box takes yes or no. A wrong value is named, and nothing is sent.

**Run obeys the same rules as a chat**: the check with `autocad_status`, the Changes padlock, Ask to Keep, the erase question and Stop Heron now. So:

- Heron must be connected, and any chat must have used Heron once on this PC.
- While a chat holds this AutoCAD, Run is refused with "in use by another chat". Press **Free this AutoCAD**, or wait 3 quiet minutes.
- The answer is one line under the header: *Done: 'plinth', 2 of 2 step(s).*, or why it was refused. **Since 1.11.0** Run stops at a step that did not
  finish, and says in red when a step did only part of its work ([D-180](DECISIONS.md)) or only said what it would do
  ([D-186](DECISIONS.md)).

<details>
<summary><b>For developers: how Run works</b></summary>

<br>

The palette starts a copy of Heron's server for that one run. It comes to the plug-in as a chat of its own, and frees this AutoCAD when it is done.
`server.json`, written by any chat's server, says where the server runs from. The run always has the plug-in's checks on and is never another chat: the
palette sets `HERON_AUTOCAD_BRIDGE=on` and drops `HERON_CONVERSATION_ID` and `CLAUDE_CODE_SESSION_ID` from what AutoCAD would pass on, and the server
refuses a palette run with the checks off.

</details>

---

## What happens during a job

### 4. Keep or Discard

With **Ask to Keep** on, the server puts an **UNDO mark** down before the work. After a call that really changed something, Heron selects and zooms to
what it made (up to 500 objects) and asks **"Keep what Heron just did?"** A delete that only shows what would go is not asked about.

| Answer | What happens |
|---|---|
| **Keep it** (Enter) | It stays, as one undo step |
| **Discard it** (Esc, the ✕, or no answer in 9 minutes) | The drawing and the view go back to the mark. Heron then checks that the new objects are really gone before it tells the chat `Discarded: nothing was kept.` If they are not, or UNDO is off in the drawing (`UNDOCTL`), it says so |
| **Keep, and keep the rest of this job without asking** | No more questions from this chat until 10 quiet minutes have passed, or you turn Ask to Keep off |

If the plug-in cannot be asked at all, because the connection broke, the change is **kept** and the chat is told so. Nothing is ever undone on a guess.

### What a job really did, and erasures ([D-50](DECISIONS.md))

While a Change, Admin or Publish job runs, the plug-in counts every object that is added, changed or erased, whoever did it: a tool, a command,
AutoLISP or a purge. **Whoever did it includes you.** An object you move by hand while a job runs is in the count, and so is what AutoCAD updates by
itself. AutoCAD does not say whose a change is. So the box speaks of what was erased **while this job ran** ([D-162](DECISIONS.md), **since 1.11.0**). In 1.10.0 it
says "Heron erased 3 objects", also when one of them was yours.

**Anything erased is asked about**, whether Ask to Keep is on or off:

| After | The box asks | Enter, Esc, ✕ or no answer in 9 minutes means |
|---|---|---|
| an erase, a purge | **Bring them back** or **Keep them erased** | Bring them back |
| a tool that replaces objects | **Undo the whole change** or **Keep the change** | Undo the whole change |

- **With Ask to Keep on**, its Keep or Discard already covers the erase, so you are not asked twice.
- **A chat cannot answer this box.** It can set `confirm=true` by itself, but the box is yours.
- **Bring them back** puts each object back in the drawing it was erased from. What cannot come back (that drawing is closed, or AutoCAD refuses) is
  said, with its count and the reason. A plug-in of 1.10.0 or older looks only in the drawing in front ([D-177](DECISIONS.md)).

**The tools that replace objects** are join, explode, trim and break (a circle becomes an arc), a solid union, subtract or
intersect, an associative array, a block made in place of its objects, and regions made with `erase_outlines`. A sequence or a saved command with one of these in it counts too, as a whole ([D-136](DECISIONS.md),
[D-140](DECISIONS.md)). They write the new shape and erase the old one, so bringing back only the old one would leave both on top of each other. That is why the
answer goes back to an UNDO mark. These tools always get the mark, and are refused before anything is sent when AutoCAD cannot take one (UNDO off).

The count comes back to the chat as `heron_changes`. **Since 1.11.0** `heron_objects` beside it names the changed and erased ones by type, up to ten handles each,
and the command AutoCAD was in.

### The plain line a change job answers with ([D-62](DECISIONS.md))

Every Change, Admin or Publish answer starts with one line:

| Line | Means |
|---|---|
| `DONE - 2 added, 1 changed, 0 erased. Changed: 1 table.` | The job ran and was kept. The numbers are the plug-in's own count. When they are above the tool's own number, the line says why: the rest is AutoCAD's own updates, or your work in that time |
| `NOTHING CHANGED - ...` | The job changed nothing, was a dry run, or you chose Discard. The drawing is as it was |
| `REFUSED - ...` | Nothing was done. Heron said no before anything was sent, or the tool turned the job down |
| `OUTCOME UNKNOWN - ...` | It went wrong after a write began, so part of it may be in the drawing. The line says whether Heron's UNDO mark is there to go back to |

The count is of drawing objects only. A job that made a layer or set a variable wrote something the count cannot see. It says `DONE - no drawing object was
added, changed or erased (...)`, never NOTHING CHANGED. With `--no-bridge` there is no count and no line.

### A dry run of any change ([D-63](DECISIONS.md))

`dry_run=true` on any change tool runs the job for real inside Heron's UNDO mark, reports what it did, goes back to the mark, and checks that the new objects
are gone. Nothing is asked and nothing is kept. The answer starts `NOTHING CHANGED - a dry run: it would have made ...`.

- Tools that had a dry run of their own keep it: a preview that writes nothing.
- A save, an export, a publish, a command or AutoLISP refuses a dry run, because an UNDO mark cannot take back a file or a command.
- UNDO must be on in the drawing.

### 5. One chat at a time

One chat holds an AutoCAD at a time. Another one is refused with *"This AutoCAD is in use by another chat."* **Since 1.11.0** the refusal also says
how long ago that chat used it, and how to free it. `autocad_status` still answers, with `in_use_by_another_chat: true`.

"Chat" here means one server. In Claude Code each chat starts its own server. Claude Desktop, and a server over the network, serve several chats from one
server, and those count as one.

| The hold ends | |
|---|---|
| when that chat lets go | `autocad_use_autocad` with `release`, or it picks another AutoCAD |
| after 3 quiet minutes | Not counted while its job runs or a question to you is open |
| when you say so | **Free this AutoCAD** (`HERONFREE`), or disconnect. Free is refused while Heron is working for that chat |
| at once when that chat is closed | **Since 1.11.0** ([D-165](DECISIONS.md)). With an older Heron, after the 3 minutes |

**You disconnect in the middle of a job.** Heron ends the job by itself, once AutoCAD has been in no command for 3 seconds. The banner goes, and your own
Ctrl+S saves again ([D-177](DECISIONS.md)).

**You stop a call in the chat** (Esc or Stop). Its job ends too, once what AutoCAD had begun is finished. A question that is open stays yours to answer
([D-184](DECISIONS.md)).

**Both came with 1.11.0.** With 1.10.0 or older:

- your own save or plot can stay refused: [what helps](TROUBLESHOOTING.md#after-you-stop-a-chat-your-own-save-or-plot-is-refused);
- a PDF of more than 5 minutes is not watched to its end: publish it to a new file name and
  [look at every sheet](TROUBLESHOOTING.md#a-pdf-that-takes-more-than-5-minutes);
- use Ctrl+Z, not "undo that", once you have [done anything yourself](TROUBLESHOOTING.md#undo-that-is-refused).

**With several AutoCADs open**, press Heron in each one a chat may work in. Each chat works in the one picked for it. Heron never guesses, and never
moves on by itself ([D-49](DECISIONS.md), [D-164](DECISIONS.md)).

---

## How it works inside

For developers and AI agents. The server is a Python program outside AutoCAD; the plug-in is a C# add-in inside it. The whole picture:
[02 - Architecture](02-architecture.md).

### 6. How the server and the plug-in talk (protocol 1)

| Piece | Where |
|---|---|
| Pipe | `\\.\pipe\heron.autocad.<AutoCAD pid>`, current Windows user only |
| Address file | `%LOCALAPPDATA%\Heron\autocad\bridges\<pid>.json`: pid, pipe, versions, token, start time, when the process was created, whether it runs as Administrator, its name in Windows' list. Written on connect, deleted on disconnect. The server deletes a file whose AutoCAD is gone, or whose number now belongs to another program |
| Windows' list | `Heron.AutoCAD.<AutoCAD pid>` in the running objects, on connect only: how the server reaches exactly this AutoCAD ([D-164](DECISIONS.md)). **Since 1.11.0** |
| Token | 24 random bytes, new on every connect, compared in constant time |
| Message | One JSON line each way: `{op, token, client, conversation, ...}` |

**Units first ([D-19](DECISIONS.md)).** Nothing is changed in a drawing until Heron has run `autocad_status` on it, which reports its units. A switch to another
drawing needs a new status check before the next change. So does the same drawing closed and opened again, or a restarted AutoCAD. A Save As of it does
not ([section 6b](#6b-drawing-events-plug-in-d-98-48)). A drawing Heron itself made or opened is ready when the answer says so: `autocad_open_drawing`
reads its units and gives `checked: true` ([D-175](DECISIONS.md), **since 1.11.0**).

For each tool call the server ([`core/gate.py`](../src/autocad_mcp/core/gate.py)):

1. finds the AutoCAD process behind COM, from its main window, and reads that AutoCAD's address file;
2. refuses a change when `autocad_status` has not checked this drawing's units yet, when the active drawing changed since, or when the plug-in's drawing
   events say it was closed or AutoCAD was restarted;
3. sends `begin {tool, risk, summary, drawing}`. The plug-in checks the token, the hold and the padlock. It shows the banner and answers whether it will
   ask Keep or Discard (`askToKeep`), or it refuses and names the padlock;
4. runs the tool over COM, as one undo group (`autocad_sequence`: one for each step). For what COM has no call for, it asks the plug-in with `run`;
5. sends `ask_keep`, if `begin` said it will ask and the call wrote something. On Discard it goes back to the mark put down before step 4, only when
   the drawing with that mark is in front ([D-179](DECISIONS.md));
6. sends `end`, and writes the audit line. `marked` in it says whether the UNDO mark is really there ([D-130](DECISIONS.md)), and `wrote` whether the job wrote
   anything ([D-184](DECISIONS.md)).

Every refusal ends with **"Nothing was sent to AutoCAD."**: it comes before anything in the drawing is read or changed. The one thing Heron does first
is look up which AutoCAD and which drawing is active, for the guard and the audit line.

<details>
<summary><b>Every message the plug-in answers</b></summary>

<br>

| Op | What it is |
|---|---|
| `ping` | Is it there? Also: which padlocks are on and which a Windows policy holds, read only ([D-59](DECISIONS.md)); whether Heron is stopped; the command AutoCAD is in; `quietLimit`, the longest line `send_quiet` types ([D-98](DECISIONS.md)); `hold`: free, yours or another chat's, and how long quiet ([D-165](DECISIONS.md)) |
| `info` | The versions of the protocol, AutoCAD and the add-in |
| `begin`, `end` | A job starts and ends. Only one runs at a time |
| `unheard` | The chat never got the answer to its `begin`, so it does not start that job. It is ended here once AutoCAD is in no command |
| `ask_keep` | Asks Keep or Discard |
| `ask_erase` | Asks about erased objects ([D-50](DECISIONS.md)) |
| `changes` | What was added, changed and erased in this job so far ([D-50](DECISIONS.md)) |
| `since_last` | Did anything change since Heron's last job? For `autocad_undo_last` ([D-54](DECISIONS.md)) |
| `send_quiet` | Types a batch's input with the echo off, only inside a running change job ([D-22](DECISIONS.md)). Refused once another drawing came to the front during the job, or for a line over `quietLimit` |
| `run` | One of the plug-in's own operations: [section 6a](#6a-what-the-plug-in-does-itself-plug-in-120) ([D-40](DECISIONS.md)) |
| `dialogs` | The boxes the dialog watch closed in this job ([D-66](DECISIONS.md)) |
| `expect_dialog` | An Admin job names one button for one box it expects ([D-74](DECISIONS.md)) |
| `drawings` | The drawing events after a number, read only: [section 6b](#6b-drawing-events-plug-in-d-98-48) ([D-98](DECISIONS.md)) |
| `release` | Lets go of the asking chat's own hold. `released` says whether it did ([D-165](DECISIONS.md)) |

</details>

### 6a. What the plug-in does itself (plug-in 1.2.0)

Some jobs have no COM call (loft, solid edges and faces, lights, linked Excel tables), and some reads are much slower over COM. The plug-in does those through
AutoCAD's .NET API ([D-40](DECISIONS.md)). The server sends `run {job, operation, args}`, and the plug-in:

1. refuses unless `job` is this chat's running job and its level covers the operation, and checks the padlock again: one turned off since `begin` holds. The
   one-chat hold stays with this chat while the operation runs;
2. refuses any operation that is not on its list (`Heron.AutoCAD.Bridge/PluginOperations.cs`);
3. waits up to 30 seconds for AutoCAD to be free, then checks on the main thread that the active drawing is the one the job began on;
4. does the operation under a document lock in one transaction, and answers what it did. A refusal or an AutoCAD error drops the whole transaction: **"Nothing was
   changed."**

**No answer in 300 seconds** (30 minutes for `publish_pdf`; 5 minutes in 1.10.0) gives "Outcome unknown": the operation may still have run. The plug-in keeps the job's
`end` until the operation is back, so its guard holds that long, and refuses every `begin` until then (`refusedBy: Busy`, [D-184](DECISIONS.md), **since
1.11.0**). A plug-in too old for `run` says so, and the tool then says to update the plug-in.

<details>
<summary><b>Every operation, with its tool and its AutoCAD call</b></summary>

<br>

| Operation | Tool | AutoCAD .NET call |
|---|---|---|
| `solid_topology` (Read) | `autocad_list_solid_faces_and_edges` | Brep faces and edges |
| `loft` | `autocad_loft` | `Solid3d.CreateLoftedSolid` |
| `fillet_edges` | `autocad_fillet_solid_edges` | `Solid3d.FilletEdges` |
| `chamfer_edges` | `autocad_chamfer_solid_edges` | `Solid3d.ChamferEdges` |
| `shell` | `autocad_shell_solid` | `Solid3d.ShellBody` |
| `press_pull` | `autocad_press_pull_faces` | `Solid3d.ExtrudeFaces` |
| `thicken` | `autocad_thicken_surface` | `Surface.Thicken` |
| `add_pyramid` | `autocad_add_pyramid` | `Solid3d.CreatePyramid`, read back by its corners, turned and moved ([D-112](DECISIONS.md)) |
| `add_polysolid` | `autocad_add_polysolid` | `Curve.GetOffsetCurvesGivenPlaneNormal`, `Region.CreateFromCurves`, `Solid3d.CreateExtrudedSolid` (the API has no polysolid call) |
| `offset_faces` | `autocad_edit_solid_faces` (offset) | `Solid3d.OffsetFaces` ([D-113](DECISIONS.md)) |
| `taper_faces` | `autocad_edit_solid_faces` (taper) | `Solid3d.TaperFaces` |
| `move_faces` | `autocad_edit_solid_faces` (move) | `Solid3d.TransformFaces` |
| `delete_faces` | `autocad_edit_solid_faces` (delete) | `Solid3d.RemoveFaces` |
| `imprint_solid` | `autocad_imprint_solid` | `Solid3d.ImprintEntity` |
| `separate_solid` | `autocad_separate_solid` | `Solid3d.SeparateBody` |
| `super_hatch` | `autocad_super_hatch` | a block of tiles, one reference, a spatial filter (XCLIP) |
| `add_light`, `change_light`, `switch_lights`, `list_lights` (Read) | `autocad_add_light`, `autocad_change_light`, `autocad_switch_lights`, `autocad_list_lights` | `Light` ([D-42](DECISIONS.md), [D-87](DECISIONS.md), [D-169](DECISIONS.md)) |
| `create_material` | `autocad_create_material` | `Material` ([D-42](DECISIONS.md)) |
| `set_sun`, `add_camera_view` | `autocad_set_sun`, `autocad_add_camera_view` | `Sun`; a named `ViewTableRecord` ([D-86](DECISIONS.md), [D-87](DECISIONS.md)) |
| `current_view` (Read) | `autocad_set_3d_view`, `autocad_preview` | the view on screen and its visual style ([D-86](DECISIONS.md)) |
| `create_layout`, `active_sheet` (Read) | `autocad_create_layout`, `autocad_sheet_set`; `autocad_status`, `autocad_publish_pdf` | `LayoutManager` ([D-90](DECISIONS.md), [D-166](DECISIONS.md)) |
| `add_viewport`, `change_viewport`, `read_viewport` (Read) | `autocad_add_viewport`, `autocad_sheet_set`, `autocad_change_viewport` | `Viewport` ([D-90](DECISIONS.md), [D-166](DECISIONS.md)) |
| `flat_views`, `section_plane` | `autocad_flatten_views`, `autocad_section_plane` | `Section` ([D-95](DECISIONS.md)) |
| `loft_surface`, `planar_surface`, `network_surface`, `add_mesh` | `autocad_loft`, `autocad_add_surface`, `autocad_add_mesh` | `Surface`, `PlaneSurface`, `SubDMesh` ([D-95](DECISIONS.md)) |
| `associative_array` | `autocad_associative_array` | `AssocArray.CreateArray` ([D-110](DECISIONS.md)) |
| `geo_location` (Read), `set_geo_location` | `autocad_get_geo_location`, `autocad_geo_location` | `GeoLocationData` ([D-111](DECISIONS.md), [D-201](DECISIONS.md)) |
| `view_space` (Read) | `autocad_save_view(replace=true)` | A saved view's own paper space mark ([D-201](DECISIONS.md)) |
| `save_screen_view` | `autocad_save_view(from_screen=true)` | the view on screen as a named `ViewTableRecord` ([D-210](DECISIONS.md)) |
| `publish_pdf` (Publish) | `autocad_publish_pdf` | `Publisher.PublishExecute`; an old PDF is swapped by `Bridge/PdfSwap.cs` ([D-41](DECISIONS.md), [D-91](DECISIONS.md), [D-167](DECISIONS.md)) |
| `show` (View) | the palette's Select and Zoom, `autocad_show` | `Editor.SetImpliedSelection`, the current view |
| `layer_state_names` (Read) | `autocad_list_layers`, `autocad_isolate_layers` | `LayerStateManager.GetLayerStateNames`, its mask and description ([D-81](DECISIONS.md)) |
| `layer_state` | `autocad_layer_states`, `autocad_isolate_layers` | `LayerStateManager.SaveLayerState` / `RestoreLayerState` / `DeleteLayerState` |
| `layer_objects` (Read) | `autocad_merge_layers` (#199) | `Editor.SelectAll` with each old layer's filter, every `BlockTableRecord` but layouts and xrefs, every block reference's `AttributeCollection`: each object on an old layer as handle, layer and place; `unsure` for an attribute whose definition defines none ([D-147](DECISIONS.md)) |
| `merge_layers` | `autocad_merge_layers` (#199) | One transaction: `Database.Clayer` to the new layer if an old one was current, old layers unlocked, each planned object's `LayerId`, then `Database.Purge` and `Erase` for each old layer nothing uses, the rest locked again. One object that will not move aborts all of it ([D-147](DECISIONS.md)) |
| `write_attributes` | `autocad_set_attributes`, `autocad_apply_attribute_sheet` (#200) | One transaction: each planned [handle, tag, text] sets every attribute with that tag on that block reference (`AttributeReference.TextString`, then `AdjustAlignment` for text that is not left-aligned). A block gone, a tag gone or an attribute AutoCAD will not take aborts all of it; a multiline, constant or field attribute hands every cell back to COM ([D-148](DECISIONS.md)) |
| `dimension_lines` (Read) | `autocad_space_dimensions` | `RotatedDimension` / `AlignedDimension`: direction and `DimLinePoint` ([D-80](DECISIONS.md)) |
| `move_dimension_lines` | `autocad_space_dimensions` | `DimLinePoint`, then `RecomputeDimensionBlock` |
| `annotation_scales` (Read) | `autocad_list_annotation_scales` | the `ACDB_ANNOTATIONSCALES` collection, `Database.Cannoscale`, `DBObject.HasContext` |
| `set_annotation_scales` | `autocad_annotation_scales` and `annotative=true` on the text, dimension and multileader tools | `DBObject.Annotative`, `AddContext`, `RemoveContext` |
| `sync_attributes` | `autocad_sync_attributes` | `AttributeReference.SetAttributeFromBlock`, `AttributeCollection.AppendAttribute` (ATTSYNC, [D-82](DECISIONS.md)) |
| `excel_table` | `autocad_table_from_excel` | `DataLinkManager.AddDataLink`, `Cell.SetDataLink` ([D-83](DECISIONS.md)) |
| `update_table_links` | `autocad_update_table_links` | `Table.UpdateDataLink(SourceToData, SkipFormat)` |
| `close_multiline` | `autocad_draw_multiline(closed=true)` | `Mline.IsClosed` (MLINE's Close: the last corner mitred, [D-97](DECISIONS.md)) |
| `add_cv_spline` | `autocad_draw_spline(method="control_points")` | `new Spline(degree, control points, knots)`; the knots are worked out by the server ([D-97](DECISIONS.md)) |
| `add_wipeout` | `autocad_add_wipeout` | `new Wipeout()`, `SetFrom(corners, Vector3d.ZAxis)` with the first corner again at the end, in the space the server names; the outline checked by `WipeoutCheck` ([D-156](DECISIONS.md), #291) |
| `edit_spline_fit_points` | `autocad_edit_spline` | `Spline.SetFitPointAt`, `InsertFitPointAt`, `RemoveFitPointAt`, then the fit points read back against the plan ([D-97](DECISIONS.md)) |
| `count_entities` (Read) | `autocad_list_entities(summary_only=true)`; with `space: model`, `autocad_drawing_report`'s count (#193) | `Editor.SelectAll` with the same DXF filter COM uses; each object's class and layer ([D-114](DECISIONS.md)) |
| `entity_extents` (Read) | `autocad_get_extents`, one layer or all of model space ([D-168](DECISIONS.md)); the extents preview | `Editor.SelectAll`, `Entity.GeometricExtents` ([D-114](DECISIONS.md)) |
| `block_references` (Read) | `autocad_count_blocks` (#192) | `Editor.SelectAll` with COM's INSERT filter; each reference's real name (`DynamicBlockTableRecord`), layer and `DynamicBlockReferencePropertyCollection`, each value with its type; with `nested`, the block references in every definition that is not a layout or an xref ([D-127](DECISIONS.md)) |
| `block_definitions` (Read) | `autocad_list_blocks` (#194) | Each named `BlockTableRecord`: items, `IsFromExternalReference` and `PathName`, `IsDynamicBlock`, attribute tags; with `counts`, the references per real name ([D-127](DECISIONS.md)) |
| `entity_lengths` (Read) | `autocad_total_length`, `autocad_measure(layer=...)` (#195) | `Editor.SelectAll` with COM's filter (and only the `classes` asked for); each object's class, layer, `Line` / `Polyline` / `Polyline2d` / `Polyline3d` / `Arc.Length`, `Circle.Circumference`, `Curve` / `Hatch` / `Region.Area`, the closed flag, a spline's `NurbsData` and an ellipse's radii and parameters. The server keeps only what COM gives for each class ([D-134](DECISIONS.md)) |
| `entity_texts` (Read) | `autocad_count_text`, `autocad_find_text` (#197) | `Editor.SelectAll` once per filter in `filters`; each `DBText.TextString` / `MText.Contents` (formatting codes left in), `Position` / `Location`, a block reference's `Name` and its `AttributeCollection` in order, each attribute's tag, text and multiline / constant flags ([D-134](DECISIONS.md)) |
| `block_attributes` (Read) | `autocad_list_entities(block_name=...)` ([D-168](DECISIONS.md)), `autocad_extract_attributes`, `autocad_export_attribute_sheet`, the reads of `autocad_set_attributes` and `autocad_apply_attribute_sheet` (#198) | `Editor.SelectAll` with COM's INSERT filter; every block reference's handle, `Name`, real name (`DynamicBlockTableRecord`, as COM's EffectiveName), layer, `Position`, the `Layout.LayoutName` of its owner, its definition's `HasAttributeDefinitions` and its `AttributeCollection` in order, each attribute's tag, text and invisible / constant / multiline flags. Asked inside a Change or Publish job too; the writes are `write_attributes`, or COM for an older plug-in ([D-138](DECISIONS.md), [D-148](DECISIONS.md)) |
| `entity_properties` (Read) | `autocad_check_standards`' entity rules (#196) | `Editor.SelectAll` of all of the drawing, up to `limit` objects (the rest counted, not opened, as `total`); each object's handle, class, layer, colour as COM's Color number (null for a true colour or a colour book), `Linetype`, and for a class whose name holds `box_classes`, the x and y of its `GeometricExtents`. The rules stay in the server ([D-145](DECISIONS.md)) |
| `multileader_style` | `autocad_create_styles(multileader_styles=...)` | `MLeaderStyle`, `PostMLeaderStyleToDb`; the rules in `Bridge/StylePlans.cs` ([D-104](DECISIONS.md)) |
| `table_style` | `autocad_create_styles(table_styles=...)` | `TableStyle.SetTextHeight` / `SetAlignment` per row type, `PostTableStyleToDatabase` |
| `attach_underlay` | `autocad_attach_underlay` (PDF, DWF, DGN) | `PdfDefinition` / `DwfDefinition` / `DgnDefinition` in the drawing's dictionary, loaded, and a `PdfReference` / `DwfReference` / `DgnReference` ([D-84](DECISIONS.md)) |
| `clip_reference` | `autocad_clip_reference` (xref, block, underlay) | an XCLIP spatial filter in the block's own coordinates, or `UnderlayReference.SetClipBoundary` in the underlay's own |
| `trace_boundary` | `autocad_trace_boundary` | `Editor.TraceBoundary` after a zoom to the window and a count of the objects in it; never -BOUNDARY or BPOLY typed ([D-84](DECISIONS.md)) |
| `list_dependencies` (Read) | `autocad_etransmit` | images, underlays and fonts of the drawing and each loaded xref, each layout's plot style, found with `HostApplicationServices.FindFile` ([D-85](DECISIONS.md)) |
| `retarget_pack_paths` (Publish) | `autocad_etransmit` | a packed copy (only a .dwg in a `heron-etransmit-` folder, never a drawing open in AutoCAD) read as a side `Database` (`ReadDwgFile`, `CloseInput`); each xref `PathName`, `RasterImageDef` and `UnderlayDefinition.SourceFileName` set to the bare name of a file in the pack, saved in its own version; the rule in `Bridge/PackPaths.cs` ([D-150](DECISIONS.md)) |

</details>

#### Reads the plug-in does faster than COM ([D-114](DECISIONS.md))

COM can do these too, but with one round trip for each object. With an older plug-in, or one that cannot do the read, the tool reads over COM and gives the
same answer. A stop or "Outcome unknown" is said, not read again.

| Plug-in | Reads it has |
|---|---|
| 1.8.0 | `count_entities`, `entity_extents` |
| 1.9.0 ([D-155](DECISIONS.md)) | `block_references` and `block_definitions` ([D-127](DECISIONS.md)), `entity_lengths` and `entity_texts` ([D-134](DECISIONS.md)), `block_attributes` ([D-138](DECISIONS.md)), `entity_properties` ([D-145](DECISIONS.md)), `layer_objects` ([D-147](DECISIONS.md)), and the space filter (DXF 410) on `entity_extents` that the preview uses ([D-151](DECISIONS.md), [D-154](DECISIONS.md)) |

**With plug-in 1.8.x:** the extents preview frames `EXTMIN` / `EXTMAX` (`PEXTMIN` / `PEXTMAX` on a sheet), which can still reach an object that was erased, and
`autocad_get_extents` gives that stored box with a note ([D-168](DECISIONS.md)). The server still asks a 1.8.x plug-in for the 1.9.0 reads, because one built from
source between the two says 1.8.1 and may have them.

Which tools come next: [13 - Moving tools into the plug-in](13-moving-tools-into-the-plug-in.md).

### 6b. Drawing events (plug-in, [D-98](DECISIONS.md), #48)

The plug-in writes down what happens to the drawings the moment AutoCAD says it: a drawing **opened**, **came to the front**, was **saved** (a Save As says
the old name too) or **closed**. AutoCAD's automatic save (`.sv$`) and backups are left out. Each event has a number. The 200 newest are kept, in this
AutoCAD's memory only.

| Who reads them | What for |
|---|---|
| The server, op `drawings {since}` | `autocad_status` notes where the list stands, and a later change asks for what came after. The checked drawing **closed**, the drawing in front **opened** since, or **another AutoCAD session** means "call autocad_status first". The opening `autocad_open_drawing` did itself does not ([D-175](DECISIONS.md)). A **Save As** is followed with no new check |
| `send_quiet` | Once another drawing came to the front during the job, or its drawing closed, the batch input is refused and not typed: "The drawing in front changed while this job ran ... so Heron typed none of this input." The server never types it over COM instead. The plug-in waits up to 10 seconds for AutoCAD to get to the input, checks the drawing in front once more, and only then answers: typed, refused, or not started in time (never typed later). A batch that was typed but does not start within 3 seconds is called off and sent once more over COM ([D-188](DECISIONS.md)) |
| The palette's Activity tab | Drawn again at every event |

A plug-in built before this has no `drawings` op. The guard then compares names only.

### 7. Files on disk

| What | Where |
|---|---|
| The plug-in | `%APPDATA%\Autodesk\ApplicationPlugins\HeronAutoCAD.bundle` |
| Padlocks | Nowhere on disk: this AutoCAD's memory only ([D-59](DECISIONS.md)). Your own default, if you saved one: the part of the registry that only an administrator can write ([D-193](DECISIONS.md), **since 1.11.0**) |
| The banner on or off | `%APPDATA%\Heron\autocad\heron-autocad.config`: only `ui.activityBanner` counts. Lines an older plug-in wrote there (`write.enabled`, `publish.enabled`, `admin.enabled`, `write.askBeforeKeeping`, `bridge.autoConnect`) are **ignored**, and you may delete them ([D-59](DECISIONS.md), [D-73](DECISIONS.md)) |
| Padlock policy (administrator) | `HKLM\SOFTWARE\Policies\Heron\AutoCAD` ([D-60](DECISIONS.md)) |
| Address files | `%LOCALAPPDATA%\Heron\autocad\bridges\` |
| Add-in log | `%LOCALAPPDATA%\Heron\autocad\logs\addin-YYYYMMDD.log`, one a day for every AutoCAD on this PC. A line is the time (UTC), `[process:thread]`, the message. Up to 1.10.0 only `[thread]` ([D-177](DECISIONS.md)) |
| Audit (server) | `%LOCALAPPDATA%\Heron\autocad\audit\audit-YYYYMM.jsonl` |
| Saved commands (server) | `%LOCALAPPDATA%\Heron\autocad\commands\*.json` |
| Where the server runs from (for the palette) | `%LOCALAPPDATA%\Heron\autocad\server.json` |
| Where the Settings window was left (two numbers, no switch; delete it to open over AutoCAD again). **Since 1.11.0** | `%LOCALAPPDATA%\Heron\autocad\settings-window-place.json` |
| A palette Run's request, deleted after | `%LOCALAPPDATA%\Heron\autocad\palette\` |

### 8. Versions

| AutoCAD | Build | Bundle folder | Checked live? |
|---|---|---|---|
| 2020 | .NET Framework 4.7 ([D-159](DECISIONS.md)) | `Contents/R23` | see [NEEDS-CHECKING](NEEDS-CHECKING.md) |
| 2021-2024 | .NET Framework 4.8 | `Contents/R24` | see [NEEDS-CHECKING](NEEDS-CHECKING.md) |
| 2025-2026 | .NET 8 | `Contents/R25` | see [NEEDS-CHECKING](NEEDS-CHECKING.md) |
| 2027 | .NET 10 | `Contents/R26` | see [NEEDS-CHECKING](NEEDS-CHECKING.md) |

### 9. For developers

**Without the plug-in's checks.** `--no-bridge` (or `HERON_AUTOCAD_BRIDGE=off`) runs the server without asking the plug-in: no padlocks, no banner, no Keep or
Discard. The wrong-drawing guard and the audit still run. `autocad_status` then says Heron is off. Never use it for real work.

**The guard for Claude Code in this repository.** `.claude/settings.json` runs `.claude/hooks/guard_padlocks.py` before every edit and shell command Claude Code
makes here. It refuses one that would write `heron-autocad.config` or the registry keys of the policy and of your own default. It is a
second guard: the first is that no file can turn a padlock on.

---

**See also:** [02 - Architecture](02-architecture.md) · [05 - Known limits](05-known-limits.md) · [Help](TROUBLESHOOTING.md) ·
[All documents](README.md)
