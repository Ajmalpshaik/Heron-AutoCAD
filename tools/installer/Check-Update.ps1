# Updates an OLDER released Heron to the build from this code, on GitHub's Windows machine with no
# AutoCAD. release.yml runs it in a run started by hand (job update-trial), once for each older
# release and each way of installing it; it publishes nothing. It installs and removes Heron and
# DELETES Heron's folders of the Windows profile it runs in, saved things too, so it refuses to
# run anywhere but GitHub's machine.
#
#   -Dist       the new build: the zip, the setup and checksums.txt
#   -Old        the older release's downloads: its zip, its setup and its checksums.txt
#   -OldSource  the older release's src folder: its own code writes the made-up saved things
#   -Route      how the older one is installed: zip (Install.bat) or setup
#
# Checked: the installed files are the new build's, byte for byte (two releases can carry the same
# version number), Claude still points at a server that runs, every saved file is unchanged and
# read by the new code, AutoCAD or the old server running leaves the old one whole, the way back
# gives the old one, and uninstalling keeps the modeller's files. Nothing here sets an option of
# the plug-in or anything about its padlocks.
# Claude Code is the same stand-in claude.cmd as in Check-Setup.ps1.
param(
    [Parameter(Mandatory = $true)] [string]$Dist,
    [Parameter(Mandatory = $true)] [string]$Old,
    [Parameter(Mandatory = $true)] [string]$OldSource,
    [Parameter(Mandatory = $true)] [ValidateSet('zip', 'setup')] [string]$Route
)
$ErrorActionPreference = 'Stop'
if (-not $env:GITHUB_ACTIONS) {
    throw 'This installs, removes and wipes Heron in the Windows profile it runs in. It runs on GitHub''s machine only.'
}

$plugins = Join-Path $env:APPDATA 'Autodesk\ApplicationPlugins'
$bundle = Join-Path $plugins 'HeronAutoCAD.bundle'
$app = Join-Path $env:LOCALAPPDATA 'Heron\autocad'
$roaming = Join-Path $env:APPDATA 'Heron'
$server = Join-Path $app 'autocad-mcp.exe'
$desktopCfg = Join-Path $env:APPDATA 'Claude\claude_desktop_config.json'
$storeCfg = Join-Path $env:LOCALAPPDATA 'Claude-Data\anthropicpbc.claude_heroncheck\claude_desktop_config.json'
$claudeJson = Join-Path $env:USERPROFILE '.claude.json'
$appKey = 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\{9B2C4D6E-8F10-4A3B-8C5D-7E9F1A2B3C40}_is1'
$work = Join-Path $env:RUNNER_TEMP 'heron-check-update'
$logs = Join-Path $work 'logs'
$office = Join-Path $work 'office-lists'
$userData = Join-Path $PSScriptRoot 'update_user_data.py'
$newSource = Join-Path (Split-Path (Split-Path $PSScriptRoot)) 'src'
New-Item -ItemType Directory -Force $logs | Out-Null

$script:passes = 0
$script:failures = @()
function Check([bool]$ok, [string]$what) {
    if ($ok) { $script:passes++; Write-Output "PASS  $what" } else { $script:failures += $what; Write-Output "FAIL  $what" }
}

# --- files -------------------------------------------------------------------------------------

# Every file under a folder: its path inside the folder and its SHA-256.
function Get-Tree([string]$root) {
    $map = @{}
    if (Test-Path -LiteralPath $root) {
        $from = (Get-Item -LiteralPath $root -Force).FullName.TrimEnd('\').Length + 1
        foreach ($f in Get-ChildItem -LiteralPath $root -Recurse -File -Force) {
            $map[$f.FullName.Substring($from)] = (Get-FileHash -LiteralPath $f.FullName -Algorithm SHA256).Hash
        }
    }
    return $map
}

# What differs between two of those, in words; nothing when they are the same.
function Compare-Tree($want, $have) {
    foreach ($k in $want.Keys) {
        if (-not $have.ContainsKey($k)) { "missing $k" } elseif ($have[$k] -ne $want[$k]) { "other content: $k" }
    }
    foreach ($k in $have.Keys) { if (-not $want.ContainsKey($k)) { "extra $k" } }
}

function Get-Hash([string]$file) {
    if (-not (Test-Path -LiteralPath $file)) { return '' }
    return (Get-FileHash -LiteralPath $file -Algorithm SHA256).Hash
}

# The downloads against their own checksums.txt, as the release notes ask a modeller to do.
function Test-Checksums([string]$folder, [string]$whose) {
    $lines = @(Get-Content (Join-Path $folder 'checksums.txt') | Where-Object { $_.Trim() })
    Check ($lines.Count -eq 2) "$whose checksums.txt lists two downloads"
    foreach ($line in $lines) {
        $sum, $name = $line.Trim() -split '\s+', 2
        Check ((Get-Hash (Join-Path $folder $name)) -eq $sum) "$whose $name matches its checksum"
    }
}

# A release as a modeller has it: unzipped, every file marked as from the internet.
function Open-Release([string]$folder, [string]$as) {
    $zip = @(Get-ChildItem $folder -Filter 'HeronAutoCAD-*-win64.zip')
    $setup = @(Get-ChildItem $folder -Filter 'HeronAutoCAD-*-setup.exe')
    if ($zip.Count -ne 1 -or $setup.Count -ne 1) { throw "Not one zip and one setup in $folder" }
    $into = Join-Path $work $as
    Expand-Archive $zip[0].FullName $into -Force
    Get-ChildItem $into -Recurse -File | ForEach-Object { Set-Content -LiteralPath $_.FullName -Stream Zone.Identifier -Value '[ZoneTransfer]', 'ZoneId=3' }
    $dir = (Get-ChildItem $into -Directory -Filter 'HeronAutoCAD-*-win64' | Select-Object -First 1).FullName
    $exe = Join-Path $dir 'autocad-mcp.exe'
    return @{
        Dir       = $dir
        Setup     = $setup[0].FullName
        Version   = $zip[0].Name -replace '^HeronAutoCAD-(.+)-win64\.zip$', '$1'
        Bundle    = Get-Tree (Join-Path $dir 'HeronAutoCAD.bundle')
        Exe       = Get-Hash $exe
        Server    = (& $exe --version | Out-String).Trim()
        Script    = Get-Hash (Join-Path $dir 'Install.ps1')
        UpdateBat = Get-Hash (Join-Path $dir 'CheckForUpdate.bat')
    }
}

# --- Claude --------------------------------------------------------------------------------------

function Get-Json([string]$file) {
    if (-not (Test-Path -LiteralPath $file)) { return $null }
    return (Get-Content -LiteralPath $file -Raw | ConvertFrom-Json)
}

function Get-Entry([string]$file, [string]$name) {
    $cfg = Get-Json $file
    if ($cfg -and $cfg.mcpServers -and $cfg.mcpServers.PSObject.Properties[$name]) { return [string]$cfg.mcpServers.$name.command }
    return $null
}

# Every "autocad" entry there is points at the server, which is there; the other settings are kept.
# $store: the Microsoft Store app's file must have the entry too (1.8 did not know that file).
function Test-Claude([string]$label, [bool]$store) {
    Check ((Get-Entry $claudeJson 'autocad') -eq $server -and (Test-Path $server)) "${label}: Claude Code points at the server, which is there"
    Check ((Get-Entry $desktopCfg 'autocad') -eq $server) "${label}: Claude Desktop points at the server"
    $inStore = Get-Entry $storeCfg 'autocad'
    if ($store) { Check ($inStore -eq $server) "${label}: the Store Claude app points at the server" }
    else { Check ($null -eq $inStore -or $inStore -eq $server) "${label}: the Store Claude app points at nothing else" }
    Test-ClaudeOthers $label
}

function Test-ClaudeOthers([string]$label) {
    Check ((Get-Entry $desktopCfg 'other') -eq 'x' -and (Get-Json $desktopCfg).preferences.trial -eq $true -and
        (Get-Entry $storeCfg 'other') -eq 'y') "${label}: the other Claude settings are kept"
}

# --- the modeller's own files --------------------------------------------------------------------

# Everything in Heron's folders that is not one of Heron's program files.
function Get-UserData {
    $map = @{}
    $local = Get-Tree $app
    foreach ($k in $local.Keys) {
        if ($k -notmatch '^(autocad-mcp\.exe|Install\.ps1|CheckForUpdate\.bat|unins\d+\.\w+|previous\\)') { $map["local\$k"] = $local[$k] }
    }
    $other = Get-Tree $roaming
    foreach ($k in $other.Keys) { $map["roaming\$k"] = $other[$k] }
    return $map
}

# Every seeded file is there as it was.
function Test-Data([string]$label) {
    $now = Get-UserData
    $lost = @($script:data.Keys | Where-Object { $now[$_] -ne $script:data[$_] })
    Check ($lost.Count -eq 0) "${label}: all $($script:data.Count) saved files are unchanged $($lost -join ', ')"
}

# The new code reads the saved things, from a copy: reading may refresh the copy of an office list.
function Test-Readable([string]$label) {
    $copy = Join-Path $work 'read-copy'
    Remove-Item $copy -Recurse -Force -ErrorAction SilentlyContinue
    New-Item -ItemType Directory -Force (Join-Path $copy 'Heron') | Out-Null
    Copy-Item $app (Join-Path $copy 'Heron\autocad') -Recurse
    $keep = $env:LOCALAPPDATA, $env:PYTHONPATH
    $env:LOCALAPPDATA = $copy
    $env:PYTHONPATH = $newSource
    try {
        $said = @(& python $userData read $newSource $office)
        $code = $LASTEXITCODE
    } finally { $env:LOCALAPPDATA, $env:PYTHONPATH = $keep }
    $said | ForEach-Object {
        if ($_ -match '^(PASS|FAIL)  (.*)$') { Check ($Matches[1] -eq 'PASS') "${label}: $($Matches[2])" } else { Write-Output $_ }
    }
    Check ($code -eq 0 -and @($said -match '^(PASS|FAIL)  ').Count -eq 7) "${label}: the new code looked at all 7 saved things"
}

# --- installing --------------------------------------------------------------------------------

# A .bat of a release, double-clicked: $answer is what is typed when it asks.
function Invoke-Bat([string]$bat, [string]$answer, [string]$name) {
    $in = Join-Path $logs "$name.in"
    Set-Content $in $answer -Encoding ascii
    $out = Join-Path $logs "$name.txt"
    $err = Join-Path $logs "$name.err.txt"
    $p = Start-Process cmd.exe -ArgumentList '/d', '/c', "`"$bat`"" -RedirectStandardInput $in -RedirectStandardOutput $out -RedirectStandardError $err -PassThru -NoNewWindow
    if (-not $p.WaitForExit(180000)) {
        & taskkill /T /F /PID $p.Id | Out-Null
        return 'TIMED OUT'
    }
    return "$(Get-Content $out -Raw)$(Get-Content $err -Raw)"
}

function Invoke-Setup([string]$exe, [string]$name) {
    $log = Join-Path $logs "$name.log"
    $p = Start-Process $exe -ArgumentList '/VERYSILENT', '/SUPPRESSMSGBOXES', '/NORESTART', "/LOG=`"$log`"" -PassThru
    $null = $p.Handle # without it, ExitCode is empty after a WaitForExit with a limit
    if (-not $p.WaitForExit(300000)) {
        & taskkill /T /F /PID $p.Id | Out-Null
        return -99
    }
    return $p.ExitCode
}

# Removed the Windows way, as Settings > Apps does it.
function Invoke-Uninstall([string]$name) {
    $unins = Get-ChildItem $app -Filter 'unins*.exe' | Select-Object -First 1
    if (-not $unins) { return -1 }
    $log = Join-Path $logs "$name.log"
    $p = Start-Process $unins.FullName -ArgumentList '/VERYSILENT', '/SUPPRESSMSGBOXES', '/NORESTART', "/LOG=`"$log`"" -PassThru
    $null = $p.Handle
    if (-not $p.WaitForExit(300000)) { return -99 }
    # The uninstaller hands the work to a copy of itself in TEMP: give that copy time to finish.
    for ($i = 0; $i -lt 60 -and (Test-Path $appKey); $i++) { Start-Sleep -Seconds 1 }
    Start-Sleep -Seconds 3
    return $p.ExitCode
}

# --- what is installed ---------------------------------------------------------------------------

# The installed files are exactly this release's, so nothing of another version is left to load.
function Test-Installed($release, [string]$label) {
    $diff = @(Compare-Tree $release.Bundle (Get-Tree $bundle))
    Check ($diff.Count -eq 0) "${label}: the plug-in is file for file that of this package $(($diff | Select-Object -First 5) -join '; ')"
    Check ((Get-Hash $server) -eq $release.Exe) "${label}: the server is that of this package"
    $folders = @(Get-ChildItem $plugins -Force | Where-Object { $_.Name -like 'Heron*' } | ForEach-Object { $_.Name })
    $half = @(Get-ChildItem $app -Force | Where-Object { $_.Name -like '*.heron-old' -or $_.Name -like '*.heron-new' })
    Check (($folders -join ',') -eq 'HeronAutoCAD.bundle' -and $half.Count -eq 0) "${label}: one Heron plug-in folder, nothing moved aside is left ($($folders -join ', '))"
    $listed = Join-Path $bundle 'PackageContents.xml'
    $modules = @(if (Test-Path $listed) { Select-String -Path $listed -Pattern 'ModuleName="\./([^"]+)"' -AllMatches | ForEach-Object { $_.Matches } | ForEach-Object { $_.Groups[1].Value } })
    $gone = @($modules | Where-Object { -not (Test-Path (Join-Path $bundle $_)) })
    Check ($modules.Count -gt 0 -and $gone.Count -eq 0) "${label}: every DLL AutoCAD is told to load is there ($($modules.Count))"
    $version = (& $server --version | Out-String).Trim()
    $tools = & $server --list-tools 2>&1 | Out-String
    Check ($version -eq $release.Server -and $LASTEXITCODE -eq 0 -and $tools -match 'autocad_status') "${label}: the installed server starts, says '$version' and lists its tools"
}

function Test-Windows([string]$version, [string]$label) {
    $entry = Get-ItemProperty $appKey -ErrorAction SilentlyContinue
    Check ($entry -and $entry.DisplayVersion -eq $version) "${label}: Windows Apps lists Heron $version"
}

# Everything of the old version is as it was.
function Test-Untouched([string]$label) {
    $diff = @(Compare-Tree $script:installed (Get-Tree $bundle))
    Check ($diff.Count -eq 0 -and (Get-Hash $server) -eq $before.Exe -and -not (Test-Path "$bundle.heron-old") -and -not (Test-Path "$server.heron-old")) "${label}: the old version is still whole"
    Test-Claude $label $false
    Test-Data $label
}

# Heron is gone (without PackageContents.xml AutoCAD loads nothing of a bundle), the modeller's files stay.
function Test-Removed([string]$label, [bool]$oldUninstaller) {
    Check (-not (Test-Path $server)) "${label}: the server is gone"
    $left = @((Get-Tree $bundle).Keys)
    if ($oldUninstaller) {
        # The older release's own uninstaller: a file only the newer zip brought may stay (#376).
        Check (-not (Test-Path (Join-Path $bundle 'PackageContents.xml'))) "${label}: AutoCAD has no Heron plug-in to load"
        if ($left.Count) { Write-Output "NOTE  ${label}: the old uninstaller left $($left.Count) file(s) AutoCAD does not load: $($left -join ', ')" }
    } else {
        Check ($left.Count -eq 0) "${label}: the plug-in is gone"
    }
    Check (-not (Test-Path $appKey)) "${label}: Windows Apps does not list Heron"
    Check ($null -eq (Get-Entry $claudeJson 'autocad') -and $null -eq (Get-Entry $desktopCfg 'autocad') -and $null -eq (Get-Entry $storeCfg 'autocad')) "${label}: no Claude entry is left"
    Test-ClaudeOthers $label
    Test-Data $label
}

function Install-Old([string]$name) {
    if ($Route -eq 'setup') {
        $code = Invoke-Setup $before.Setup $name
        Check ($code -eq 0) "${name}: the $($before.Version) setup installed (exit $code)"
    } else {
        $said = Invoke-Bat (Join-Path $before.Dir 'Install.bat') '' $name
        Check ($said -match 'Done\. Start AutoCAD') "${name}: the $($before.Version) Install.bat installed"
    }
}

# A stand-in program: ping.exe under another name in a folder, waiting.
function Start-StandIn([string]$dir, [string]$name) {
    New-Item -ItemType Directory -Force (Join-Path $dir 'en-US') | Out-Null
    $fake = Join-Path $dir $name
    Copy-Item (Join-Path $env:windir 'System32\ping.exe') $fake -Force
    $mui = Join-Path $env:windir 'System32\en-US\ping.exe.mui'
    if (Test-Path $mui) { Copy-Item $mui (Join-Path $dir "en-US\$name.mui") -Force }
    $p = Start-Process $fake -ArgumentList '-n', '900', '127.0.0.1' -WindowStyle Hidden -PassThru
    Start-Sleep -Seconds 2
    Check (-not $p.HasExited) "the stand-in $name is running" | Out-Host
    return $p
}

# The installed server itself, waiting for Claude on its input, as it runs while Claude is open.
function Start-Server {
    $info = New-Object Diagnostics.ProcessStartInfo $server
    $info.UseShellExecute = $false
    $info.RedirectStandardInput = $true
    $info.RedirectStandardOutput = $true
    $info.RedirectStandardError = $true
    $p = [Diagnostics.Process]::Start($info)
    Start-Sleep -Seconds 8
    Check (-not $p.HasExited) 'the installed old server is running' | Out-Host
    return $p
}

# The two installers of the new build, tried while something is in the way.
function Test-Refused([string]$while, [string]$words) {
    $name = $while -replace '\W+', '-'
    $said = Invoke-Bat (Join-Path $after.Dir 'Install.bat') '' "zip-while-$name"
    Check ($said -match $words) "the new Install.bat refuses while $while runs"
    Test-Untouched "new Install.bat while $while runs"
    $code = Invoke-Setup $after.Setup "setup-while-$name"
    Check ($code -eq 1) "the new setup refuses while $while runs (exit $code, want 1)"
    Test-Untouched "new setup while $while runs"
    if ($Route -eq 'setup') { Test-Windows $before.Version "new setup while $while runs" }
}

function Update-WithZip([string]$label) {
    $said = Invoke-Bat (Join-Path $after.Dir 'Install.bat') '' ($label -replace '\W+', '-')
    Check ($said -match 'Done\. Start AutoCAD' -and $said -match "Updating Heron from $([regex]::Escape($before.Version))") "${label}: it says it updated from $($before.Version)"
    Test-Installed $after $label
    $marked = @(@(Get-ChildItem $bundle -Recurse -File) + (Get-Item $server) | Where-Object { Get-Item -LiteralPath $_.FullName -Stream Zone.Identifier -ErrorAction SilentlyContinue })
    Check ($marked.Count -eq 0) "${label}: no installed file is marked as from the internet"
    Test-Claude $label $true
    Test-Data $label
}

function Update-WithSetup([string]$label) {
    # A file the old version "had" and the new one does not: it must not stay for AutoCAD to load.
    Set-Content (Join-Path $bundle 'Contents\R24\stale-from-old-version.dll') 'old' -Encoding ascii
    $code = Invoke-Setup $after.Setup ($label -replace '\W+', '-')
    Check ($code -eq 0) "${label}: finished (exit $code)"
    Test-Installed $after $label
    Check ((Get-Hash (Join-Path $app 'Install.ps1')) -eq $after.Script -and (Get-Hash (Join-Path $app 'CheckForUpdate.bat')) -eq $after.UpdateBat) "${label}: Install.ps1 and CheckForUpdate.bat are the new ones"
    Test-Windows $after.Version $label
    Test-Claude $label $true
    Test-Data $label
}

function Restore-WithRollback([string]$label) {
    $said = Invoke-Bat (Join-Path $after.Dir 'Rollback.bat') 'Y' ($label -replace '\W+', '-')
    Check ($said -match 'Back on ') "${label}: it says it went back"
    Test-Installed $before $label
    Test-Claude $label $false
    Test-Data $label
}

# --- the run -------------------------------------------------------------------------------------

try {
    Write-Output "Updating an older Heron, installed with its $Route, on $([Environment]::OSVersion.VersionString)"
    Test-Checksums $Dist 'new'
    Test-Checksums $Old 'old'
    $after = Open-Release $Dist 'new'
    $before = Open-Release $Old 'old'
    Write-Output "Old: plug-in $($before.Version), $($before.Server). New: plug-in $($after.Version), $($after.Server)."
    Check (@(Compare-Tree $before.Bundle $after.Bundle).Count -gt 0 -and $before.Exe -ne $after.Exe) 'the old and the new package differ, so which one is installed can be told'

    # Claude Code: a stand-in that keeps .claude.json as claude does. Claude Desktop, both kinds:
    # settings with another entry and a preference.
    $bin = Join-Path $work 'bin'
    New-Item -ItemType Directory -Force $bin | Out-Null
    $escaped = $server -replace '\\', '\\'
    Set-Content (Join-Path $bin 'claude.cmd') @(
        '@echo off',
        "if `"%2`"==`"add`" echo {`"mcpServers`":{`"autocad`":{`"type`":`"stdio`",`"command`":`"$escaped`",`"args`":[]}}}>`"$claudeJson`"",
        "if `"%2`"==`"remove`" echo {`"mcpServers`":{}}>`"$claudeJson`""
    ) -Encoding ascii
    $env:PATH = "$bin;$env:PATH"
    Remove-Item $claudeJson -Force -ErrorAction SilentlyContinue
    New-Item -ItemType Directory -Force (Split-Path $desktopCfg), (Split-Path $storeCfg) | Out-Null
    Set-Content $desktopCfg '{"preferences":{"trial":true},"mcpServers":{"other":{"command":"x"}}}' -Encoding ascii
    Set-Content $storeCfg '{"mcpServers":{"other":{"command":"y"}}}' -Encoding ascii
    Check (-not (Test-Path $app) -and -not (Test-Path $bundle) -and -not (Test-Path $roaming)) 'the machine starts with no Heron'

    # The old version, and the saved things its own code writes.
    Install-Old 'install-old'
    Test-Installed $before 'old install'
    $keep = $env:PYTHONPATH
    $env:PYTHONPATH = $OldSource
    & python $userData write $OldSource $office
    $code = $LASTEXITCODE
    $env:PYTHONPATH = $keep
    Check ($code -eq 0) "the $($before.Version) code wrote the made-up saved things"
    $script:data = Get-UserData
    Check ($script:data.Count -ge 14) "there are $($script:data.Count) saved files to keep"
    $script:installed = Get-Tree $bundle
    Test-Claude 'old install' $false

    # Refusals: AutoCAD open, then Claude using the old server.
    $acad = Start-StandIn (Join-Path $work 'fakeacad') 'acad.exe'
    Test-Refused 'AutoCAD' 'AutoCAD is open'
    Stop-Process -Id $acad.Id -Force
    $running = Start-Server
    Test-Refused 'the old server' "Claude is using Heron's server"
    & taskkill /T /F /PID $running.Id | Out-Null
    Start-Sleep -Seconds 3

    if ($Route -eq 'setup') {
        # Setup over setup, and back the documented way: the older setup over the newer.
        Update-WithSetup 'new setup over old setup'
        Test-Readable 'new setup over old setup'
        $code = Invoke-Setup $before.Setup 'back-with-old-setup'
        Check ($code -eq 0) "the old setup ran over the new one (exit $code)"
        Test-Installed $before 'back with the old setup'
        Test-Windows $before.Version 'back with the old setup'
        Test-Claude 'back with the old setup' $false
        Test-Data 'back with the old setup'

        # The new zip over a setup install, then Rollback.bat.
        Update-WithZip 'new zip over old setup'
        Check ((Get-Hash (Join-Path $app 'Install.ps1')) -eq $after.Script -and (Get-Hash (Join-Path $app 'CheckForUpdate.bat')) -eq $after.UpdateBat) 'new zip over old setup: the Start menu''s check and the uninstaller run the new scripts'
        Test-Readable 'new zip over old setup'
        Restore-WithRollback 'Rollback after zip over setup'
        Update-WithSetup 'new setup after rollback'
        $code = Invoke-Uninstall 'uninstall-new-setup'
        Check ($code -eq 0) "uninstall finished (exit $code)"
        Test-Removed 'uninstall after the new setup' $false

        # Old setup, new zip, removed the Windows way: the older release's own uninstaller.
        Install-Old 'install-old-again'
        Update-WithZip 'new zip over old setup, to remove'
        $code = Invoke-Uninstall 'uninstall-old-setup-new-zip'
        Check ($code -eq 0) "uninstall after zip over setup finished (exit $code)"
        Test-Removed 'uninstall after zip over setup' $true
    } else {
        # Zip over zip, Rollback.bat, again, then Uninstall.bat.
        Update-WithZip 'new zip over old zip'
        Test-Readable 'new zip over old zip'
        Restore-WithRollback 'Rollback after zip over zip'
        Update-WithZip 'new zip after rollback'
        $said = Invoke-Bat (Join-Path $after.Dir 'Uninstall.bat') 'Y' 'uninstall-bat'
        Check ($said -match 'Heron AI for AutoCAD removed') 'Uninstall.bat says Heron was removed'
        Test-Removed 'Uninstall.bat' $false

        # The new setup over the old zip install.
        Install-Old 'install-old-again'
        Test-Data 'old zip installed again'
        Update-WithSetup 'new setup over old zip'
        Test-Readable 'new setup over old zip'
        $code = Invoke-Uninstall 'uninstall-setup-over-zip'
        Check ($code -eq 0) "uninstall finished (exit $code)"
        Test-Removed 'uninstall after setup over zip' $false
    }
} catch {
    Check $false "the run stopped: $($_.Exception.Message) ($($_.InvocationInfo.PositionMessage))"
}

$total = $script:passes + $script:failures.Count
$line = "Update from $($before.Version), installed with the $Route`: $total checks, $($script:failures.Count) failed"
Write-Output ''
Write-Output "::notice title=Update trial::$line"
if ($env:GITHUB_STEP_SUMMARY) {
    Add-Content $env:GITHUB_STEP_SUMMARY (@("### $line", '') + @($script:failures | ForEach-Object { "- FAIL $_" }))
}
if ($script:failures.Count) {
    Write-Output 'The checks that failed:'
    $script:failures | ForEach-Object { Write-Output "  $_" }
    Write-Output 'The logs:'
    Get-ChildItem $logs -File | Where-Object Extension -ne '.in' | ForEach-Object { Write-Output "----- $($_.Name)"; Get-Content $_.FullName -Tail 25 }
    exit 1
}
# The last program run may be one that was rightly refused: say success ourselves.
exit 0
