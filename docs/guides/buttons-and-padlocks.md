# Buttons and padlocks

What is on the Heron tab, and what each switch allows.

---

## The Heron tab

There are two buttons: **Heron** and **Settings**. The small arrow under Heron opens the rest.

| | Button | What it does | Command |
|---|---|---|---|
| <img src="../../autocad/Heron.AutoCAD.Addin/Resources/BridgeConnected.png" alt="orange heron" width="32"> | **Heron** | Connects this AutoCAD, or disconnects it | `HERON` |
| | **Bridge Status** | Says whether a chat can reach this AutoCAD | `HERONSTATUS` |
| | **Heron palette** | Heron's last changes, and your saved commands | `HERONPALETTE` |
| | **Free this AutoCAD** | Lets another chat use this AutoCAD now | `HERONFREE` |
| | **Stop Heron now** | The emergency stop, for every chat. Pick it again to go on | `HERONSTOP` |
| <img src="../../autocad/Heron.AutoCAD.Addin/Resources/Settings.png" alt="settings wheel" width="32"> | **Settings** | The five switches below | `HERONSETTINGS` |

## The three padlocks

**All three are off every time AutoCAD starts.** Turn on only what the job needs, and turn it off after. **Since 1.11.0** you can save
[your own start](#keep-your-switches-for-every-start).

| | Padlock | When it is on, Heron may | Command |
|---|---|---|---|
| <img src="../../autocad/Heron.AutoCAD.Addin/Resources/WriteUnlocked.png" alt="open padlock" width="32"> | **Changes** | draw, change, delete, work on layers and sheets | `HERONCHANGES` |
| <img src="../../autocad/Heron.AutoCAD.Addin/Resources/PublishUnlocked.png" alt="open padlock" width="32"> | **Publish** | save, Save As, export, make a PDF | `HERONPUBLISH` |
| <img src="../../autocad/Heron.AutoCAD.Addin/Resources/AdminUnlocked.png" alt="open padlock" width="32"> | **Admin** | run any command, AutoLISP, system variables, purge and audit | `HERONADMIN` |

**Publish and Admin work only while Changes is on too.** To look, list, measure or take a picture you need no padlock at all.

| I want to | Changes | Publish | Admin |
|---|:---:|:---:|:---:|
| Look at a drawing, count, measure | – | – | – |
| Draw or edit | ✔ | – | – |
| Make sheets and viewports | ✔ | – | – |
| Make a PDF, or save the drawing | ✔ | ✔ | – |
| Purge, or run a command or AutoLISP | ✔ | – | ✔ |

> [!CAUTION]
> **Ctrl+Z cannot take back a saved file.** Turn **Publish** on only when you want Heron to write files.

## The two questions

| | Switch | When it is on | At every start |
|---|---|---|---|
| <img src="../../autocad/Heron.AutoCAD.Addin/Resources/KeepAsking.png" alt="keep question" width="32"> | **Ask to Keep** | After each change, Heron asks **Keep it** or **Discard it** | Off |
| | **Ask before keeping erased objects** | After Heron erases something, it asks **Bring them back** or **Keep them erased** | **On** |

Their commands are `HERONASKTOKEEP` and `HERONASKERASE`. What each answer does: [Keep, undo and erased objects](keep-and-undo.md).

## Keep your switches for every start

**Since 1.11.0.** Tested offline only: not tried in AutoCAD yet (rows BX10 to BX12).

1. In **Settings**, set the five switches as you want them.
2. Press **Make this my default**.
3. Windows asks for permission. Press **Yes**. (Without administrator rights, your IT types their password.)

From then on, every AutoCAD you start has these switches, without asking. The last line in Settings says which.

- **To change it:** set the switches again and press the button again.
- **To go back to the normal start:** turn the three padlocks and Ask to Keep off, turn the erase question on, and press the button.
- It counts for your Windows user on this PC only. A padlock that your office holds off stays off.

> [!CAUTION]
> With **Admin** and **Publish** in your default, a connected chat may run commands and save files from the start.

## Good to know

- **Turning a padlock on asks you first.** Turning it off never asks. The two questions are the other way round.
- **Each open AutoCAD has its own padlocks.** On in one is not on in the other.
- **A chat can never turn a padlock on.** Only your click does.
- **HELD** beside a padlock means your office's IT holds it off with a Windows policy. Only they can change that.
- **Stop Heron now** refuses new work at once. What AutoCAD has already begun still finishes.

<details>
<summary><b>For the office's IT: hold a padlock off, or start the erase question off</b></summary>

<br>

An administrator sets these DWORD values under `HKLM\SOFTWARE\Policies\Heron\AutoCAD`:

| Value | 0 means |
|---|---|
| `AllowChanges`, `AllowAdmin`, `AllowPublish` | That padlock stays off and shows **HELD** |
| `AskBeforeErasing` | The erase question starts **off**. The modeller can still turn it on until AutoCAD restarts |

For example, in a command prompt **as administrator**:

```
reg add HKLM\SOFTWARE\Policies\Heron\AutoCAD /v AskBeforeErasing /t REG_DWORD /d 0 /f
```

This undoes it:

```
reg delete HKLM\SOFTWARE\Policies\Heron\AutoCAD /v AskBeforeErasing /f
```

Any other value, or no value, leaves the padlock to the modeller. The details are in
[06 - The plug-in](../06-heron-plugin.md#a-windows-policy-can-hold-a-padlock-off).

</details>

---

**Next:** [Keep, undo and erased objects](keep-and-undo.md) · [All guides](../README.md)
