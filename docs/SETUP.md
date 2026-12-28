# Build Heron from its source

For somebody who wants to **change** Heron, or run it straight from this repository.

> [!IMPORTANT]
> **Only want to use Heron?** Go to **[INSTALL](INSTALL.md)**. You download one setup file and double-click it: no Python, no .NET, no
> administrator password.

| I want to | Go to |
|---|---|
| get from the source to a working Heron | [Steps 1 to 6](#1-check-you-can-run-this) |
| prove it in my own AutoCAD | [7. Run the smoke test](#7-run-the-smoke-test) |
| use Heron from another computer | [Running over the network](#running-over-the-network) |
| get newer code, or see my own changes | [Updating](#updating) |
| know what the modeller's setup installs, or build it | [The setup program](#installing-for-modellers-the-setup-program) |
| know why Heron is not signed | [Code signing](#code-signing) |

Run every command from the project folder, in PowerShell.

---

## 1. Check you can run this

| You need | Why | How to check |
|---|---|---|
| Windows, 64-bit | COM, the way into AutoCAD, exists only on Windows | |
| Full AutoCAD, 2020 to 2027 | The plug-in is built for those. LT does not work: see below | Help > About |
| Python 3.10 or newer | The server | `python --version` |
| .NET SDK 10 | The plug-in. This one builds it for every AutoCAD version | `dotnet --list-sdks` |
| Claude Code or the Claude Desktop app | The chat | |

Start AutoCAD once by itself before the first use. It registers its COM interface on that first run, and until then nothing can connect to it.

**About AutoCAD LT.** LT 2024 and newer on Windows runs AutoLISP, but only inside LT. This server is a program outside AutoCAD, and it comes in
through ActiveX / COM. Autodesk does not ship that with LT, so there is nothing to connect to, in any version, on Windows or Mac. It is a limit of LT,
not of this project.

---

## 2. Install the server

With [uv](https://docs.astral.sh/uv/):

```powershell
uv venv --python 3.11
```

```powershell
uv pip install -e .
```

Or with plain pip:

```powershell
python -m venv .venv
```

```powershell
.venv\Scripts\pip install -e .
```

`-e` means that the server runs from this folder, so your edits count. To run the checks in [CONTRIBUTING](../CONTRIBUTING.md#the-gates) too, install
`-e ".[dev]"` in place of `-e .`.

---

## 3. Check the server itself

```powershell
.venv\Scripts\autocad-mcp.exe --list-tools
```

You should see 204 tools. This does not touch AutoCAD, so if it fails, the install is the problem.

---

## 4. Install the Heron plug-in

The plug-in is the part inside AutoCAD. Without it, every tool answers that AutoCAD is not connected.

1. Build it:

   ```powershell
   .venv\Scripts\python.exe tools/build_plugin.py
   ```

2. **Close AutoCAD**, then install it:

   ```powershell
   .venv\Scripts\python.exe tools/install_plugin.py
   ```

3. Start AutoCAD. The **Heron** tab is on the ribbon.

What every button does: [06 - The plug-in](06-heron-plugin.md).

---

## 5. Connect Claude

### Claude Code

Opened in this folder, Claude Code reads [`.mcp.json`](../.mcp.json). The path in it is the one on the owner's PC: put your own in. To have
Heron in every folder, add it once:

```powershell
claude mcp add --scope user autocad -- "<this folder>\.venv\Scripts\autocad-mcp.exe"
```

Check it:

```powershell
claude mcp list
```

### Claude Desktop

1. Open `claude_desktop_config.json` in the Claude app's data folder ([INSTALL, section 5](INSTALL.md#5-connect-claude) says where it is). Make the
   file if it is not there.
2. Add the `autocad` entry from [`examples/claude_desktop_config.json`](../examples/claude_desktop_config.json), with your own path. Every backslash
   must be **doubled** in JSON.
3. **Quit Claude Desktop completely**: right-click its icon beside the clock and choose Quit. Closing the window is not enough, because the old
   process goes on without reading the file again.
4. Open it again. The AutoCAD tools are under the tools icon in the chat box.

---

## 6. First conversation

1. In AutoCAD, open a drawing and press **Heron**. The heron turns orange.
2. Ask Claude:

   > Check the AutoCAD connection and tell me what's open.

If it answers with your drawing's name, its units and the number of layers, everything works.

Let Claude run `autocad_status` first in every session. Coordinates are in the drawing's own units, and that is how Claude learns whether `5000`
means 5 metres or 5 kilometres.

Something else? [Help](TROUBLESHOOTING.md).

---

## 7. Run the smoke test

It tries the main tools in a new drawing that it makes itself. It does not draw in the drawing you had open.

1. In AutoCAD: press **Heron**. In **Settings**, turn **Changes** and **Admin** on, and leave **Ask to Keep** off.
2. Let no chat use this AutoCAD, and run:

   ```powershell
   .venv\Scripts\python.exe tools/smoke_test.py
   ```

   With two AutoCADs connected to Heron it stops and lists them. Run it again with `--autocad` and the process number of the one to use.
3. It deletes an object on purpose. If Heron asks about the erased object, choose **Keep them erased**.
4. At the end it says how many checks passed, for example `N/N checks passed`. Close its drawing without saving, and turn the padlocks off.

If step 3 of this page worked and this fails, the connection to AutoCAD is the problem: [Help](TROUBLESHOOTING.md).

---

## Running over the network

> [!WARNING]
> **There is no password on this.** Anyone who can reach the port can use every tool your padlocks allow, and can change and delete in your drawing.
> Do it only on a network you trust, and give the address of one network card rather than `0.0.0.0`, which means all of them.

To let Claude on another computer use the AutoCAD on this one:

```powershell
.venv\Scripts\autocad-mcp.exe --transport http --host 0.0.0.0 --port 8000
```

The other computer connects to `http://<this computer>:8000/mcp`. Without `--host`, only this computer can connect.

<details>
<summary><b>The server's other options</b></summary>

<br>

| Option | What it does |
|---|---|
| `--read-only` | Offers only the tools that read or view. Nothing can change a drawing |
| `--list-tools` | Prints the tools and stops |
| `--version` | Prints the version |
| `--no-bridge` | **For developers only.** Does not ask the plug-in: no padlocks, no banner, no Keep or Discard ([06 §9](06-heron-plugin.md#9-for-developers)) |

`--run-saved`, `--acad-pid` and `--check-files` are for the Heron palette and the release build.

</details>

---

## Updating

| You changed, or pulled | Do this |
|---|---|
| Python code under `src/` | Quit and reopen Claude Desktop, or start a new chat in Claude Code. The new code is read when the server starts |
| The plug-in (`autocad/`) | Close AutoCAD and do [step 4](#4-install-the-heron-plug-in) again |
| A version that needs a new package (the [CHANGELOG](../CHANGELOG.md) says so) | Install that package by name, with Claude closed so that no server runs ([why](05-known-limits.md#1-reinstalling-while-the-server-runs)) |

**DXF files with AutoCAD closed** need the package `ezdxf` ([D-92](DECISIONS.md)). An older `.venv` may not have it:

```powershell
.venv\Scripts\python.exe -m pip install ezdxf
```

**DWG files with AutoCAD closed** also need the free ODA File Converter from the Open Design Alliance. You install it by hand; Heron never
downloads it. Heron finds it under `Program Files\ODA`, or on the PATH. If it is somewhere else, set `HERON_ODA_CONVERTER` to its `.exe` in the MCP settings.

---

## Installing for modellers: the setup program

What `HeronAutoCAD-<version>-setup.exe` puts on a PC. How to use it is in [INSTALL](INSTALL.md). GitHub's Windows machine builds it with every
release ([D-99](DECISIONS.md)). The zip's `Install.bat` puts the same files in the same places.

| What | Where |
|---|---|
| The plug-in, for AutoCAD 2020 to 2027 | `%APPDATA%\Autodesk\ApplicationPlugins\HeronAutoCAD.bundle` |
| The server | `%LOCALAPPDATA%\Heron\autocad\autocad-mcp.exe` |
| Claude Code (all projects) and Claude Desktop | One `autocad` entry each, written by `Install.ps1 -Connect` ([where it looks](INSTALL.md#5-connect-claude)). Each file it changes is kept first as `.heron-backup`. An `autocad` entry that is already there stays |
| Start menu | **Heron AI for AutoCAD** > *Check for a newer Heron* ([works since 1.11.0](INSTALL.md#8-update)) and *Remove Heron AI for AutoCAD* |

- **It is for your Windows user only**, and needs no administrator password.
- **It stops and changes nothing while your AutoCAD is open**, or while Claude uses Heron's installed server. "Your AutoCAD" means one in any of your own
  Windows sessions; a colleague's on a shared server does not count. It looks again just before copying, in case AutoCAD was started meanwhile.
- **Update, and go back:** [INSTALL, section 8](INSTALL.md#8-update).
- **Remove:** Windows Settings > Apps > Heron AI for AutoCAD > Uninstall. It takes the `autocad` entry out of Claude first. Then it removes only what it installed, and
  the earlier version that `Install.bat` kept. Your saved commands, check lists, logs and audit in `%LOCALAPPDATA%\Heron\autocad` stay. The zip's
  `Uninstall.bat` sends you here when the setup was used.
- **A log of each run** is in `%TEMP%` (`Setup Log <date>.txt`).

> Only part of the setup was checked on a real PC: rows AK12 and AK14 to AK16 of [NEEDS-CHECKING](NEEDS-CHECKING.md), Group AK. The zip
> (P2 to P5, and group CH) is NOT RUN.

**To make a release:** [CONTRIBUTING, A release](../CONTRIBUTING.md#a-release). **To build the setup yourself**, install Inno Setup 6 and follow
[tools/README](../tools/README.md): first `tools/make_release.py`, then

```powershell
C:\hbuild\v\Scripts\python.exe tools/make_installer.py
```

---

## Code signing

**Heron is not code-signed, by decision.** On 2026-11-21 the owner decided not to buy a certificate
([#164](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/164); [#72](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/72) closed as not planned).
Every release says **Not signed**. A modeller sees this once:

- **Windows SmartScreen** may say *Windows protected your PC* for the setup or `autocad-mcp.exe`. Choose **More info**, then **Run anyway**. A company
  antivirus may ask IT to allow the files.
- **AutoCAD** may ask, the first time it loads Heron, whether to load this unsigned plug-in. Choose to load it **always**, so that it does not ask
  again. The exact box is not known yet (rows AK10 and AK11).

Before you allow anything, [check that the file is the real one](INSTALL.md#2-download).

<details>
<summary><b>If the decision changes: what is ready, what to buy, and how to try it for free</b></summary>

<br>

**What is ready.** With a certificate, the release signs Heron's own files with Windows' `signtool` (SHA-256, time-stamped, so the signature outlives
the certificate): the add-in DLLs (`Heron.AutoCAD.Addin.dll` and `Heron.AutoCAD.Bridge.dll`, for each AutoCAD build), `autocad-mcp.exe`,
`Install.ps1`, the setup and its uninstaller. Microsoft's own DLLs beside them are signed already. `tools/signing.py` does it. Without a certificate it
prints one line and the build goes on. With only half of the two settings, the build stops instead of shipping unsigned files.

**What to buy.** A code-signing certificate in the owner's own name (OV code signing, individual validation) from a public certificate authority. Since
June 2023 these come on a USB token or as cloud signing, not as a file. Cloud signing can sign on GitHub, but the seller's sign-in step must then be
added to `release.yml`. A USB token signs only on the PC it is plugged into. Microsoft's Azure Artifact Signing is open to individuals only in the US
and Canada (its quickstart, checked 2026-11-21).

**Where a certificate file (`.pfx`) goes.** GitHub > the repository > **Settings > Secrets and variables > Actions > New repository secret**, two
secrets:

| Secret | Holds |
|---|---|
| `HERON_SIGN_PFX_BASE64` | the `.pfx` file as base64 text: `[Convert]::ToBase64String([IO.File]::ReadAllBytes('heron.pfx'))` in PowerShell |
| `HERON_SIGN_PFX_PASSWORD` | the file's password |

**Trying it for free, on your own PC.** A test certificate you make yourself shows what AutoCAD does with a signed plug-in (rows AK10 and AK11) before
anything is bought. Only that PC trusts it, so never put it in the repository secrets.

1. Make it, in PowerShell:

   ```powershell
   $cert = New-SelfSignedCertificate -Type CodeSigningCert -Subject "CN=Heron test signing" -CertStoreLocation Cert:\CurrentUser\My
   ```

   ```powershell
   Export-PfxCertificate -Cert $cert -FilePath C:\hbuild\heron-test.pfx -Password (Read-Host -AsSecureString "Password")
   ```

2. Build with it, in the same PowerShell window:

   ```powershell
   $env:HERON_SIGN_PFX = 'C:\hbuild\heron-test.pfx'; $env:HERON_SIGN_PASSWORD = Read-Host 'Password'
   ```

   ```powershell
   C:\hbuild\v\Scripts\python.exe tools/make_release.py
   ```

3. To make this PC trust it, import the same `.pfx` into *Trusted Root Certification Authorities* and *Trusted Publishers* for your user
   (`certmgr.msc`). Remove it again after the test.

</details>

---

**Next:** [Project map](PROJECT-MAP.md) · [Contributing](../CONTRIBUTING.md) · [Help](TROUBLESHOOTING.md) · [All documents](README.md)
