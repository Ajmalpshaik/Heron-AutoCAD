# Security

What Heron can do to your files, what stops it, what does not, and how to report a security problem. The first three sections
are for every modeller. The [table for those who want proof](#proof-in-the-code) names the code.

---

## What Heron can do to your files

Nothing, until you press **Heron** in AutoCAD. After that, your padlocks decide:

| Padlocks you turned on | What a chat can then do in any drawing open in that AutoCAD |
|---|---|
| None | Look, list, measure, take a picture, open a drawing or start a new one |
| **Changes** | Draw, change and delete objects, layers and sheets |
| **Changes** and **Publish** | Also save, over an existing file too, and export or plot |
| **Changes** and **Admin** | Also run AutoCAD commands and any AutoLISP, set system variables, purge and audit |

> [!WARNING]
> **A chat with all three padlocks on is like a person sitting at your AutoCAD.** Turn on what the job needs, and turn it off
> after. Ctrl+Z cannot take back a saved file.

What Heron reads, such as names, texts and pictures of the drawing, goes to the Claude chat that asked for it, so it
leaves your PC like everything else you give to Claude. Heron has no online service of its own. Only **Check for a newer Heron** goes online: it asks GitHub for the list of releases.

## What keeps you safe

- **AutoCAD starts disconnected.** No chat finds it until you press Heron. Stop at any moment: press Heron again, or type
  `HERONSTOP`.
- **All padlocks are off at every AutoCAD start**, unless you saved another start yourself. Only your click turns one on. No file and no
  chat can do it.
- **Since 1.11.0: your own default.** "Make this my default" in Settings keeps your switches for every start. Windows asks for an
  administrator's yes first, so no chat can save one for you. With Admin and Publish in it, a connected chat may do everything from the
  first minute. Do not run AutoCAD as administrator: Windows then no longer asks.
- **Your office can hold a padlock off** with a Windows policy. No chat can lift that.
- **Only your own Windows user can reach Heron's connection**, and only one chat at a time.
- **Heron refuses to change a drawing it has not looked at.** Switch drawings, and it must look again first.
- **You can take a change back.** One change is one Ctrl+Z. A job of several steps takes one for each step. With **Ask to Keep** on,
  Heron asks after each change.
- **Erasing is not silent.** Before it deletes objects or a layer, Heron says what would go. After a job that erased something,
  AutoCAD asks you whether to bring it back. That question is on at every start,
  unless your office's IT or your own default set it off. You can switch it off yourself in Settings, until AutoCAD closes.
- **A change that AutoCAD broke off is never run again by itself.** Heron says "Outcome unknown", and you look first.
- **Every call is written down** in `%LOCALAPPDATA%\Heron\autocad\audit\`, and Heron never deletes those files.

## What does not keep you safe

- **The padlocks bind Heron, and nothing else.** Another program running on your PC can still reach AutoCAD through its own
  Automation interface (COM), with or without Heron.
- **A saved file stays saved.** The padlocks and Ctrl+Z do not help after that. Keep a copy of drawings that matter.
- **Admin can do nearly anything AutoCAD can do.** `autocad_send_command` and `autocad_run_lisp` run what the chat gives them. They
  refuse to save, plot or export, and the plug-in stops the usual save and plot commands inside a job while Publish is off.
- **The files are not code-signed**, so Windows cannot tell who made them. Download only from the
  [releases page](https://github.com/Ajmalpshaik/Heron-AutoCAD/releases) and
  [check the download](docs/INSTALL.md#2-download).
- **Two start options are for developers, and they lower the guard:**
  - `--no-bridge` turns the plug-in's checks off: no padlocks, no banner, no questions.
  - `--transport http` has **no password**. With `--host 0.0.0.0`, anyone on the network can reach the server. Use the normal
    start (stdio), or keep `--host 127.0.0.1`.

## Report a security problem

**Do not open a public issue for it.** On GitHub, open this repository's **Security** tab and press
[**Report a vulnerability**](https://github.com/Ajmalpshaik/Heron-AutoCAD/security/advisories/new). That report is private. Or
contact the owner directly. Say what you did, what happened, and your versions of Heron and AutoCAD.

Every other problem: [open an issue](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues).

---

## Proof in the code

Folders: **B** = `autocad/Heron.AutoCAD.Bridge/`, **A** = `autocad/Heron.AutoCAD.Addin/`, **S** = `src/autocad_mcp/`.
"D-59" is the entry in [DECISIONS](docs/DECISIONS.md) with the reason. *Since 1.11.0* = 1.10.0 and older do not have it.

| Guard | Where |
|---|---|
| AutoCAD starts disconnected, and no file can change that (D-73) | A `HeronApplication.cs`, B `HeronConfig.cs` |
| The connection is open to the current Windows user only. A new random session token at every connect, compared in constant time | B `BridgeServer.cs`, `BridgeIdentity.cs` |
| Padlocks are off at every start and live in that AutoCAD's memory only (D-59) | B `HeronPadlocks.cs`, `Permissions.cs` |
| The modeller's own default for the switches, which only an administrator's yes can save (D-193). *Since 1.11.0* | B `StartSwitches.cs`, A `HeronActions.cs` |
| A Windows policy can hold a padlock off (D-60) | B `HeronPolicy.cs` |
| Each tool's level is written in the code, never taken from the request | S `core/risk.py` |
| One chat at a time for each AutoCAD | B `HeronHold.cs` |
| Stop Heron now, for every chat (D-51) | B `BridgeProtocol.cs` |
| A change to another drawing than the one Heron last looked at is refused | S `core/gate.py` |
| A change that AutoCAD interrupted is never run again: "Outcome unknown" (D-15) | S `core/connection.py` |
| One undo group for each call (a sequence or a played job: one for each step), and Keep or Discard | S `core/registry.py`, A `HeronKeepQuestion.cs` |
| `autocad_delete_entities`, `autocad_delete_layer`, `autocad_merge_layers` and `autocad_overkill` need `confirm=true` | S `tools/modify.py`, `tools/layers.py`, `tools/layer_states.py`, `tools/cleanup.py` |
| Erasing by a rule also needs the count the modeller agreed to (D-174). *Since 1.11.0* | S `tools/_erase_rule.py` |
| The question after anything was erased, on at every start (D-50) | A `HeronEraseQuestion.cs` |
| No saving, plotting or exporting through a command or AutoLISP (D-47) | S `tools/advanced.py`, B `PublishGuard.cs`, A `PublishVeto.cs` |
| Commands that open a dialog box are refused; a box that opens in a job is cancelled, never answered with Yes unless the call named that box and button. OK or Close is pressed only on a message that has no other button and that Esc did not close (D-66, D-74, D-206) | S `tools/advanced.py`, B `DialogWatch.cs` |
| Text from a chat cannot break out of an AutoLISP string (D-129) | S `acad/lisp.py` |
| A prepared job played from a file has no special rights: each step asks for its own padlock (D-176). *Since 1.11.0* | S `tools/play_steps.py` |
| An option a tool does not have is refused, so a misspelt `dryrun=true` can never run for real (D-161). *Since 1.11.0* | S `core/inputs.py` |
| Every call is written to the audit log, which is never pruned | S `core/audit.py` |

### Secrets

This repository holds no keys or passwords and needs none; CI looks for them in every pull request (`tools/check_secrets.py`). The session
token is only in a small file in your own `%LOCALAPPDATA%\Heron\autocad\bridges\`, and it changes at every connect.
