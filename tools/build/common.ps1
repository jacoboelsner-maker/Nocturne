# Shared helpers for Nocturne's build and test scripts (package.ps1, editor_tests.ps1,
# packaged_check.ps1, nightly.ps1). Dot-source it:  . "$PSScriptRoot\common.ps1"
#
# Written for the Windows PowerShell 5.1 that ships with Windows, so nothing has to be installed.
# Keep this file plain ASCII: PowerShell 5.1 misreads other characters in a file with no byte-order mark.

$script:NocturneRepo = (Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path

function Get-NocturneConfig {
    # Defaults, then tools\build\build.config.json (optional, not in Git), then environment variables.
    $cfg = [ordered]@{
        EngineVersion = '5.9'
        EngineRoot    = ''
        UProject      = ''
        ArchiveDir    = (Join-Path $script:NocturneRepo 'builds')
        ReportsDir    = (Join-Path $script:NocturneRepo 'reports\nightly')
        McpUrl        = 'http://127.0.0.1:8000/mcp'
        ExtraUatArgs  = ''
        PerfWidth     = 2560
        PerfHeight    = 1440
        TargetFps     = 60
        SmokeSeconds  = 45
    }
    $file = Join-Path $PSScriptRoot 'build.config.json'
    if (Test-Path $file) {
        $json = Get-Content $file -Raw | ConvertFrom-Json
        foreach ($p in $json.PSObject.Properties) {
            if ($cfg.Contains($p.Name) -and $null -ne $p.Value -and "$($p.Value)" -ne '') { $cfg[$p.Name] = $p.Value }
        }
    }
    if ($env:NOCTURNE_ENGINE)   { $cfg.EngineRoot = $env:NOCTURNE_ENGINE }
    if ($env:NOCTURNE_UPROJECT) { $cfg.UProject   = $env:NOCTURNE_UPROJECT }
    if ($env:NOCTURNE_MCP_URL)  { $cfg.McpUrl     = $env:NOCTURNE_MCP_URL }
    if ($env:NOCTURNE_ARCHIVE_DIR)   { $cfg.ArchiveDir   = $env:NOCTURNE_ARCHIVE_DIR }
    if ($env:NOCTURNE_REPORTS_DIR)   { $cfg.ReportsDir   = $env:NOCTURNE_REPORTS_DIR }
    if ($env:NOCTURNE_SMOKE_SECONDS) { $cfg.SmokeSeconds = [int]$env:NOCTURNE_SMOKE_SECONDS }
    return $cfg
}

function Test-EngineRoot([string]$Path) {
    if (-not $Path) { return $false }
    return (Test-Path (Join-Path $Path 'Engine\Build\BatchFiles\RunUAT.bat'))
}

function Find-UnrealEngine($Config) {
    # Returns the engine folder (the one that holds Engine\), or throws with the places it looked.
    $ver = $Config.EngineVersion
    $tried = @()
    $candidates = @()
    if ($Config.EngineRoot) { $candidates += $Config.EngineRoot }
    try {
        $reg = Get-ItemProperty -Path "HKLM:\SOFTWARE\EpicGames\Unreal Engine\$ver" -ErrorAction Stop
        if ($reg.InstalledDirectory) { $candidates += $reg.InstalledDirectory }
    } catch { }
    $dat = Join-Path $env:ProgramData 'Epic\UnrealEngineLauncher\LauncherInstalled.dat'
    if ($env:ProgramData -and (Test-Path $dat)) {
        try {
            $list = (Get-Content $dat -Raw | ConvertFrom-Json).InstallationList
            foreach ($i in $list) { if ($i.AppName -eq "UE_$ver") { $candidates += $i.InstallLocation } }
        } catch { }
    }
    if ($env:USERPROFILE)  { $candidates += (Join-Path $env:USERPROFILE "Epic Games\UE_$ver") }
    if ($env:ProgramFiles) { $candidates += (Join-Path $env:ProgramFiles "Epic Games\UE_$ver") }
    foreach ($c in $candidates) {
        if (Test-EngineRoot $c) { return (Resolve-Path $c).Path }
        $tried += $c
    }
    throw ("Unreal Engine $ver not found. Looked in: " + ($tried -join '; ') +
           ". Set EngineRoot in tools\build\build.config.json (copy build.config.sample.json).")
}

function Find-NocturneProject($Config) {
    $candidates = @()
    if ($Config.UProject) { $candidates += $Config.UProject }
    $docs = [Environment]::GetFolderPath('MyDocuments')
    if ($docs) { $candidates += (Join-Path $docs 'Unreal Projects\Nocturne\Nocturne.uproject') }
    foreach ($c in $candidates) { if (Test-Path $c) { return (Resolve-Path $c).Path } }
    throw ("Nocturne.uproject not found. Looked in: " + ($candidates -join '; ') +
           ". Set UProject in tools\build\build.config.json (copy build.config.sample.json).")
}

function Find-Python($EngineRoot) {
    # A Python 3.10+ to run the engine-free tests. Takes the one NOCTURNE_PYTHON names, else one
    # on the PATH, then the launcher, then the Python that ships inside Unreal Engine, so nothing
    # has to be installed.
    $found = @()
    # NOCTURNE_PYTHON names one outright (build.config.json has no entry for it; it is for a
    # PC whose Python is in an unusual place, and for the dry run).
    if ($env:NOCTURNE_PYTHON) {
        if (Test-Path $env:NOCTURNE_PYTHON) { $found += ,@($env:NOCTURNE_PYTHON) }
        else { Write-Host "Note: NOCTURNE_PYTHON names '$($env:NOCTURNE_PYTHON)', which does not exist; looking for another Python." }
    }
    $cmd = Get-Command python -ErrorAction SilentlyContinue
    if ($cmd -and $cmd.Source -notmatch 'WindowsApps') { $found += ,@($cmd.Source) }
    $py = Get-Command py -ErrorAction SilentlyContinue
    if ($py) { $found += ,@($py.Source, '-3') }
    if ($EngineRoot) {
        $ue = Join-Path $EngineRoot 'Engine\Binaries\ThirdParty\Python3\Win64\python.exe'
        if (Test-Path $ue) { $found += ,@($ue) }
        # UE 5.9 keeps it one folder down, under its version (Python3\3.13\Win64).
        Get-ChildItem (Join-Path $EngineRoot 'Engine\Binaries\ThirdParty\Python3') -Directory -ErrorAction SilentlyContinue | ForEach-Object {
            $v = Join-Path $_.FullName 'Win64\python.exe'
            if (Test-Path $v) { $found += ,@($v) }
        }
    }
    foreach ($f in $found) {
        try {
            $rest = @(); if ($f.Count -gt 1) { $rest = $f[1..($f.Count - 1)] }
            $v = & $f[0] @rest -c "import sys; print('%d.%d' % sys.version_info[:2])" 2>$null
            if ($LASTEXITCODE -eq 0 -and $v) {
                $parts = "$v".Trim().Split('.')
                if ([int]$parts[0] -eq 3 -and [int]$parts[1] -ge 10) { return ,$f }
                if ($f[0] -eq $env:NOCTURNE_PYTHON) { Write-Host "Note: NOCTURNE_PYTHON is Python $v, older than 3.10; looking for another Python." }
            }
        } catch { }
    }
    return $null
}

function Join-Arguments([string[]]$List) {
    # One command-line string; quotes anything with a space that is not already quoted.
    $out = @()
    foreach ($a in $List) {
        if ($null -eq $a -or $a -eq '') { continue }
        if ($a -match '\s' -and $a -notmatch '"') { $out += ('"' + $a + '"') } else { $out += $a }
    }
    return ($out -join ' ')
}

function Invoke-Logged {
    # Runs a program, sends everything it prints to a log file, and returns its exit code.
    # On timeout it stops the program it started (and that program's children) and returns -1.
    param([string]$Exe, [string]$ArgumentLine, [string]$LogFile, [int]$TimeoutMinutes = 120, [string]$WorkDir = $script:NocturneRepo)
    $psi = New-Object System.Diagnostics.ProcessStartInfo
    # Through cmd.exe so that .bat files work and the redirection to the log is done by Windows itself.
    $psi.FileName = $env:ComSpec
    $psi.Arguments = '/d /s /c ""' + $Exe + '" ' + $ArgumentLine + ' > "' + $LogFile + '" 2>&1"'
    $psi.WorkingDirectory = $WorkDir
    $psi.UseShellExecute = $false
    $psi.CreateNoWindow = $true
    $p = [System.Diagnostics.Process]::Start($psi)
    if (-not $p.WaitForExit($TimeoutMinutes * 60 * 1000)) {
        try { & taskkill.exe /PID $p.Id /T /F 2>&1 | Out-Null } catch { }
        Add-Content -Path $LogFile -Value "`r`nTIMED OUT after $TimeoutMinutes minutes; stopped by the build script."
        return -1
    }
    return $p.ExitCode
}

function Get-EditorLock {
    # docs\TASKS.md carries one line "**Editor lock:** <who>". Only one agent drives the editor at a time.
    # If the line cannot be found the answer is "unknown", which is treated as held.
    $tasks = Join-Path $script:NocturneRepo 'docs\TASKS.md'
    if (Test-Path $tasks) {
        foreach ($line in (Get-Content $tasks)) {
            if ($line -match '^\*\*Editor lock:\*\*\s*(.+)$') { return $Matches[1].Trim() }
        }
    }
    return 'unknown (no Editor lock line found in docs\TASKS.md)'
}

function Get-GitInfo {
    $info = [ordered]@{ commit = ''; branch = ''; dirty = $false; subject = '' }
    $git = Get-Command git -ErrorAction SilentlyContinue
    if (-not $git) { return $info }
    try {
        $info.commit  = "$(& git -C $script:NocturneRepo rev-parse --short HEAD 2>$null)".Trim()
        $info.branch  = "$(& git -C $script:NocturneRepo rev-parse --abbrev-ref HEAD 2>$null)".Trim()
        $info.subject = "$(& git -C $script:NocturneRepo log -1 --format=%s 2>$null)".Trim()
        $info.dirty   = [bool]("$(& git -C $script:NocturneRepo status --porcelain 2>$null)".Trim())
    } catch { }
    return $info
}

function Get-FolderSizeMB([string]$Path) {
    if (-not (Test-Path $Path)) { return 0 }
    $sum = (Get-ChildItem -Path $Path -Recurse -File -ErrorAction SilentlyContinue | Measure-Object -Property Length -Sum).Sum
    if (-not $sum) { return 0 }
    return [math]::Round($sum / 1MB, 0)
}

function Write-JsonFile($Object, [string]$Path) {
    $text = $Object | ConvertTo-Json -Depth 12
    [System.IO.File]::WriteAllText($Path, $text, (New-Object System.Text.UTF8Encoding($false)))
}

function Read-JsonFile([string]$Path) {
    if (-not (Test-Path $Path)) { return $null }
    try { return ([System.IO.File]::ReadAllText($Path) | ConvertFrom-Json) } catch { return $null }
}

function ConvertFrom-EditorResult([string]$Text) {
    # A test's result, out of what the editor's Python tool said. Every in-editor test ends with its result as its last
    # value, and the real editor answers {"returnValue": "<that value, as text>"}: JSON inside JSON. So the answer is
    # opened layer by layer until something with "checks" is found. A bare result is accepted too. Returns $null if none.
    if (-not $Text -or $Text -match '^(ERROR|TOOL ERROR)') { return $null }
    $v = $null
    try { $v = $Text | ConvertFrom-Json } catch { $v = $null }
    for ($i = 0; $i -lt 4 -and $null -ne $v; $i++) {
        if ($v -is [string]) {
            try { $v = $v | ConvertFrom-Json } catch { $v = $null }
        } elseif ($v -is [System.Management.Automation.PSCustomObject] -and $v.PSObject.Properties['checks']) {
            return $v
        } elseif ($v -is [System.Management.Automation.PSCustomObject] -and $v.PSObject.Properties['returnValue']) {
            $v = $v.returnValue
        } else {
            $v = $null
        }
    }
    if ($v -is [System.Management.Automation.PSCustomObject] -and $v.PSObject.Properties['checks']) { return $v }
    return $null
}

function Get-FrameStats([double[]]$FrameMs, [double]$TargetFps = 60) {
    # Frame-time statistics from a list of frame times in milliseconds.
    if (-not $FrameMs -or $FrameMs.Count -lt 2) { return $null }
    $sorted = $FrameMs | Sort-Object
    $n = $sorted.Count
    $total = ($FrameMs | Measure-Object -Sum).Sum
    $budget = 1000.0 / $TargetFps
    $slow = @($FrameMs | Where-Object { $_ -gt $budget }).Count
    $p99 = $sorted[[math]::Min($n - 1, [int][math]::Floor($n * 0.99))]
    return [ordered]@{
        frames           = $n
        seconds          = [math]::Round($total / 1000.0, 2)
        average_fps      = [math]::Round(1000.0 * $n / $total, 1)
        one_percent_low  = [math]::Round(1000.0 / $p99, 1)
        worst_frame_ms   = [math]::Round($sorted[$n - 1], 1)
        median_frame_ms  = [math]::Round($sorted[[int][math]::Floor($n / 2)], 2)
        percent_under_target = [math]::Round(100.0 * $slow / $n, 2)
        target_fps       = $TargetFps
    }
}

function Read-CsvProfile([string]$Path, [double]$SkipSeconds = 0) {
    # Reads an Unreal CSV-profiler file and returns the FrameTime column in milliseconds,
    # leaving out the first SkipSeconds (loading and settling). Unreal may write the header row
    # first, last, or both (columns can be added while it records), so the last header row found
    # is the one used, and header and [metadata] rows are never read as frames.
    $rows = New-Object System.Collections.Generic.List[object]
    $header = $null
    foreach ($line in [System.IO.File]::ReadLines($Path)) {
        if (-not $line -or $line.StartsWith('[')) { continue }
        $cells = $line.Split(',')
        $isHeader = $false
        foreach ($c in $cells) { if ($c.Trim() -eq 'FrameTime') { $isHeader = $true; break } }
        if ($isHeader) { $header = $cells } else { $rows.Add($cells) }
    }
    $frames = New-Object System.Collections.Generic.List[double]
    if ($null -eq $header) { return ,$frames.ToArray() }
    $col = -1
    for ($i = 0; $i -lt $header.Length; $i++) { if ($header[$i].Trim() -eq 'FrameTime') { $col = $i; break } }
    $elapsed = 0.0
    $inv = [System.Globalization.CultureInfo]::InvariantCulture
    foreach ($cells in $rows) {
        if ($cells.Length -le $col) { continue }
        $v = 0.0
        if (-not [double]::TryParse($cells[$col], [System.Globalization.NumberStyles]::Float, $inv, [ref]$v)) { continue }
        if ($v -le 0) { continue }
        $elapsed += $v / 1000.0
        if ($elapsed -ge $SkipSeconds) { $frames.Add($v) }
    }
    return ,$frames.ToArray()
}

# ---- C++ build tools (never installed by these scripts; only looked for)
$script:WantedWindowsSdk = '10.0.22621.0'
# Lines in Unreal's packaging log that mean the compiler or the Windows SDK is missing.
# ...and the words that make such a line a failure, not the usual "Using Visual Studio ..." line.
$script:BuildToolsFailure = '(?i)\berror\b|must be installed|not installed|is missing|missing the|unable to find|could not find|not found|no compiler|no available'
$script:BuildToolsPattern = 'Windows SDK|Visual Studio|Visual C\+\+|MSVC|toolchain|Unable to find a valid compiler|No compiler was found'

function Get-BuildToolsState {
    # Returns @{ ok; missing; found }: is there a C++ compiler and the Windows SDK Unreal asks for?
    $pf86 = ${env:ProgramFiles(x86)}; if (-not $pf86) { $pf86 = $env:ProgramFiles }
    $sdks = @()
    $inc = Join-Path $pf86 'Windows Kits\10\Include'
    if (Test-Path $inc) { $sdks = @(Get-ChildItem -Path $inc -Directory -ErrorAction SilentlyContinue | ForEach-Object { $_.Name } | Where-Object { $_ -match '^10\.' }) }
    $compiler = ''
    $vswhere = Join-Path $pf86 'Microsoft Visual Studio\Installer\vswhere.exe'
    if (Test-Path $vswhere) {
        try { $compiler = (& $vswhere -latest -products * -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property displayName | Select-Object -First 1) } catch { }
    }
    $missing = @()
    if (-not $compiler) { $missing += "no Visual Studio Build Tools with the C++ workload" }
    if ($sdks -notcontains $script:WantedWindowsSdk) { $missing += "no Windows SDK $($script:WantedWindowsSdk)" }
    $found = @()
    if ($compiler) { $found += "$compiler" } else { $found += 'no C++ compiler' }
    if ($sdks.Count -gt 0) { $found += ('Windows SDK ' + ($sdks -join ', ')) } else { $found += 'no Windows SDK' }
    return @{ ok = ($missing.Count -eq 0); missing = ($missing -join ' and '); found = ($found -join '; ') }
}
