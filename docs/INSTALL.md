# Install Heron AI for AutoCAD

This page is for a modeller who wants to **use** Heron. You need no Python, no .NET and no administrator password.
To build Heron from its source, read [SETUP](SETUP.md).

> [!WARNING]
> **This is an early release (v1.11.0), not a finished product.** It was checked live in AutoCAD 2027 only, and not every part of it.
> The plug-in was never run in AutoCAD 2020 to 2026. Use it for testing, on drawings you can afford to undo.
> [What was checked, row by row](NEEDS-CHECKING.md)

**The short way**

1. Download the setup of **v1.11.0** from the [releases page](https://github.com/Ajmalpshaik/Heron-AutoCAD/releases).
2. Close AutoCAD and quit Claude.
3. Double-click the setup and press **Next**, **Install**, **Finish**.
4. Start AutoCAD and Claude, and press **Heron** on the Heron tab.

**On this page:** [What you need](#1-what-you-need) · [Download](#2-download) · [Install](#3-install) ·
[Warnings](#4-the-warnings-you-will-see-the-files-are-unsigned) · [Connect Claude](#5-connect-claude) ·
[First use](#6-first-use) · [Problems](#7-if-something-goes-wrong) · [Update](#8-update) · [Uninstall](#9-uninstall)

---

## 1. What you need

| You need | Good to know |
|---|---|
| **Windows, 64-bit** | There is no Mac version. |
| **Full AutoCAD 2020 to 2027** | **AutoCAD LT does not work.** Open AutoCAD once before the first install. |
| **Claude Code or the Claude Desktop app**, signed in | The setup connects Heron to each one it finds. |

<details>
<summary><b>Which AutoCAD was really tried?</b></summary>

<br>

One download holds the plug-in for every version. AutoCAD picks its own.

| AutoCAD | Build | Ever run for real? |
|---|---|---|
| 2020 | .NET Framework 4.7 | **No** (no PC with it: NEEDS-CHECKING group BN) |
| 2021 to 2024 | .NET Framework 4.8 | **No** (no PC with it: group C) |
| 2025 and 2026 | .NET 8 | **No** (group B) |
| 2027 | .NET 10 | **Partly**: 768 of the 1069 checks passed, 291 were never run |

The size on disk is not measured yet.

</details>

---

## 2. Download

1. Open the **[releases page](https://github.com/Ajmalpshaik/Heron-AutoCAD/releases)**. Pick **v1.11.0**. It comes out as a
   **Pre-release** first, so the mark **Latest** may still be on v1.10.0.
2. Under **Assets**, download **`HeronAutoCAD-1.11.0-setup.exe`**.

| File | What it is |
|---|---|
| `HeronAutoCAD-<version>-setup.exe` | The setup. **Take this one.** |
| `HeronAutoCAD-<version>-win64.zip` | The same files, to install by hand. Use the setup **or** the zip, not both. |
| `checksums.txt` | To check that your download is complete and not changed. |
| `Source code` | For programmers. You do not need it. |

<details>
<summary><b>Check the download (recommended)</b></summary>

<br>

Every file has a long fingerprint, called SHA-256. If yours is the same as the one in `checksums.txt`, your file is the one that
was built.

1. Download `checksums.txt` to the same folder.
2. Open PowerShell in that folder and run this (put your version in place of `<version>`):

   ```powershell
   Get-FileHash .\HeronAutoCAD-<version>-setup.exe -Algorithm SHA256
   ```

   For the zip:

   ```powershell
   Get-FileHash .\HeronAutoCAD-<version>-win64.zip -Algorithm SHA256
   ```

3. Open `checksums.txt` in Notepad. The letters and digits next to your file's name must be the same as the `Hash` in
   PowerShell. Capital or small letters make no difference.

**Not the same?** Delete the file and download it again. Still not the same: do not install it, and open an
[Issue](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues).

The fingerprint proves the file is intact. It does not prove who made it, because the files are unsigned.

</details>

---

## 3. Install

> [!IMPORTANT]
> **First close AutoCAD and quit Claude.** For the Claude Desktop app, right-click its icon by the clock and choose **Quit**:
> closing the window is not enough. Close Claude Code too. If AutoCAD is still open, or Claude still uses Heron, the setup stops and
> changes nothing.

### A. With the setup (recommended)

1. Double-click `HeronAutoCAD-<version>-setup.exe`. Windows may warn you first:
   [what to press](#4-the-warnings-you-will-see-the-files-are-unsigned).
2. Read the first page. Press **Next**, then **Install**.
3. The last page says what it did, for example `Claude Code: connected (all projects)`. Press **Finish**.
   Another line? [What each line means](#5-connect-claude).
4. Start the Claude Desktop app again, if you use it.

Now go to [First use](#6-first-use).

### B. With the zip

1. Right-click the zip and choose **Extract All**. Do not run it from inside the zip.
2. Double-click **`Install.bat`** in the folder. A black window shows the steps and ends with `Done`.
3. Start the Claude Desktop app again, if you use it.
4. **Keep the folder.** `Uninstall.bat`, `Rollback.bat` and `CheckForUpdate.bat` are in it.

<details>
<summary><b>What the installer puts on your PC</b></summary>

<br>

Only for your Windows user:

```
%APPDATA%\Autodesk\ApplicationPlugins\HeronAutoCAD.bundle    the plug-in AutoCAD loads
%LOCALAPPDATA%\Heron\autocad\autocad-mcp.exe                 the server Claude starts
Claude Code (all projects) and Claude Desktop                one "autocad" entry each
Start menu > Heron AI for AutoCAD                            "Check for a newer Heron", "Remove ..."  (setup only)
```

- Before it changes a Claude settings file, it saves a copy next to it as `<name>.heron-backup`. An `autocad` entry that is already
  there stays as it is.
- The setup adds Heron to Windows' list of installed apps. There is no service, no firewall rule and no network port.
- `Install.bat` of 1.10.0 and older stops only for an open AutoCAD, not for an open Claude. From 1.11.0 on it stops for
  both, and puts everything back if an install fails half-way.
- Do not unpack the zip under `AppData\Local\Packages`. The installer refuses that place, because AutoCAD would never see the files.
- The zip also holds `READ-ME-FIRST.txt` (this page in short) and `capabilities.json` (a list of the tools for other programs;
  nothing reads it today).

</details>

---

## 4. The warnings you will see (the files are unsigned)

A warning is normal. Heron is **not code-signed**: the owner decided not to buy a certificate
([#164](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/164)). So Windows and AutoCAD cannot tell who made the files.

| Where | What it may say | What you press |
|---|---|---|
| **Windows**, when you open the setup | *Windows protected your PC* | **More info**, then **Run anyway** |
| **AutoCAD**, at the first start | It asks whether to load an unsigned plug-in | Load it **always**. It may ask once more after an update. |
| **Your company's antivirus** | It may block the setup or `autocad-mcp.exe` | Ask your IT team to allow the file. Heron needs no internet to run. |

The exact words may differ a little: nobody has watched these boxes on a real PC yet (rows AK9 to AK11 are NOT RUN).

> [!CAUTION]
> Do **not** change `SECURELOAD`, and do not add folders to AutoCAD's Trusted Locations, to make a box go away.

---

## 5. Connect Claude

**The installer already did this.** Its last page (or the end of `Install.bat`) has one line for each Claude:

| It says | What you do |
|---|---|
| `Claude Code: connected (all projects)` | Nothing. Start a new chat. This is also for the **Code** tab of the Claude app. |
| `Claude Desktop: connected (restart Claude ...)` | Quit Claude completely and open it again. The AutoCAD tools are then under the tools icon in the chat box. |
| `already connected` | Nothing. It was set up before. |
| `Claude is open, so its settings file was not changed` | Quit Claude completely, then run the setup again. That is safe. |
| `not found, so nothing was added` | Install Claude, then run the setup again. |
| `already has an "autocad" entry, left as it is: it starts ...` | Another program uses that name. Heron never replaces it. Remove the entry yourself if you want Heron's, then run the setup again. |

<details>
<summary><b>Where the setup looks for Claude</b></summary>

<br>

- **Claude Code:** the `claude` command, then `%USERPROFILE%\.local\bin\claude.exe`, then the copy the Claude app runs in its
  Code tab (`%LOCALAPPDATA%\Claude-Data\...\claude-code\...\claude.exe`). It adds the entry with that program's own
  `claude mcp add --scope user`, because running Claude chats write the same settings file (`%USERPROFILE%\.claude.json`). To check
  it, run `claude mcp list` if you have that command: you should see `autocad`.
- **Claude Desktop (the app's chat):** `claude_desktop_config.json` in the app's data folder. That is
  `%LOCALAPPDATA%\Claude-Data\<package>` for the Microsoft Store app and `%APPDATA%\Claude` for the older installer.
- Removing Heron takes out only an `autocad` entry that starts Heron's installed server.
- Version 1.8.0 said `not found, skipped` on a PC with only the Claude app
  ([#233](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/233)). That was fixed in 1.8.1.

</details>

<details>
<summary><b>Add the entry by hand</b></summary>

<br>

This is the entry. `<you>` is the name of your Windows user folder:

```json
"autocad": {"command": "C:\\Users\\<you>\\AppData\\Local\\Heron\\autocad\\autocad-mcp.exe"}
```

- **Claude Code, one folder only:** make a file named `.mcp.json` in that folder, with `{"mcpServers": { <the entry> }}`. Start a
  new chat there. If Claude asks whether to use the project's MCP server, allow it. A folder's `.mcp.json` wins over the
  all-projects entry.
- **The Claude app's chat:** quit Claude and keep a copy of `claude_desktop_config.json`. Then add the entry inside `"mcpServers"`.

</details>

---

## 6. First use

1. Start AutoCAD and open a drawing.
2. Press **Heron** on the Heron tab. The heron turns **orange**.
3. Ask Claude: *"Check the AutoCAD connection and tell me what's open."*

Claude answers with your drawing's name, its units and how many layers it has? Then it works. Go on with
**[First use, step by step](guides/first-use.md)**.

---

## 7. If something goes wrong

| What you see | What to do |
|---|---|
| **"AutoCAD is not connected to Heron"** | Press **Heron** on the Heron tab. |
| **There is no Heron tab** | Close AutoCAD and run the setup again. Still no tab: read the newest file in `%LOCALAPPDATA%\Heron\autocad\logs\`. |
| **"Changes is off"** | The padlock is doing its job. Turn it on in **Settings**. |
| **Claude has no AutoCAD tools** | Quit Claude completely and open it again. |

You can also ask Claude: *"Why can't you do this?"* It gives the real reason, even with AutoCAD closed.

Every other message is in **[Help](TROUBLESHOOTING.md)**. If you report a problem, send the setup's log with it: `Setup Log <date>.txt` in
`%TEMP%`.

---

## 8. Update

**The steps are the same from any older version.** Do not remove the old one first, and do not install the versions in between.

1. Download the newest setup ([Download](#2-download)).
2. Close AutoCAD. Quit Claude completely, and close Claude Code.
3. Run the setup. It replaces the plug-in **and** the server together. Never update only one of them.
4. Start AutoCAD and Claude. Press **Heron**, then turn on the padlocks you need.
5. Start a **new chat** and ask: *"Check the AutoCAD connection."* It gives both version numbers: plug-in 1.11.0 and
   server 1.13.0. Since 1.11.0 it also says `versions`: **MATCH** means both parts came together.

| At an update | What happens |
|---|---|
| Your drawings | Never touched |
| Saved commands, check lists, layer standards, logs | Kept |
| The old plug-in | Replaced. If the setup stops half-way, it puts the old one back |
| The `autocad` entry in Claude | Kept as it is. If it starts another program, Claude goes on using that one: see [Connect Claude](#5-connect-claude) |
| A chat that was already open | Goes on with the old tools. Start a new one |

The setup works over a zip install, and the zip works over a setup install.

### Is a newer one out?

Look at the [releases page](https://github.com/Ajmalpshaik/Heron-AutoCAD/releases): the newest is on top. Your own version is in
Windows **Settings > Apps**. After a zip install, ask Claude to check the AutoCAD connection. The [CHANGELOG](../CHANGELOG.md) says what is
new; its "Unreleased" part is not in any download yet.

> [!NOTE]
> **You have 1.8.0 to 1.10.0?** Then look at the releases page yourself, this one time. In those versions, **Check for a newer
> Heron** always says that no release is out. From 1.11.0 on it works: Start menu > **Heron AI for AutoCAD**, or
> `CheckForUpdate.bat` from the zip. It never installs anything.
>
> **Run** in the Heron palette does not work in those versions either. Ask Claude to run the saved command, or update.

### Go back to the version before

Close AutoCAD and quit Claude first.

- **You used the setup:** run the older setup from the releases page.
- **You used the zip:** double-click `Rollback.bat`. It shows both versions and asks first.

---

## 9. Uninstall

Close AutoCAD and quit Claude completely first.

| You installed with | How to remove it |
|---|---|
| **the setup** | Windows **Settings > Apps > Heron AI for AutoCAD > Uninstall** |
| **the zip** | Double-click `Uninstall.bat` in the folder and type `Y` |
| **a zip over a setup** | The Windows way. Windows shows the setup's version there, not the zip's |

Heron removes only what it installed, and takes its `autocad` entry out of Claude. **Your drawings are never touched.**
It does not change the Claude app's settings while Claude is open.

Your saved commands, check lists and logs stay in `%LOCALAPPDATA%\Heron\autocad`. Delete that folder by hand if you do not want
them.

---

**Next:** [First use, step by step](guides/first-use.md) · [All guides](README.md)
