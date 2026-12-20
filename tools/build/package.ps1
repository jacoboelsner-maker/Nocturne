# Packages a Windows build of Nocturne with Unreal's own packaging tool (RunUAT BuildCookRun).
#
#   powershell -ExecutionPolicy Bypass -File tools\build\package.ps1                     Shipping build
#   powershell -ExecutionPolicy Bypass -File tools\build\package.ps1 -Configuration Development
#   powershell -ExecutionPolicy Bypass -File tools\build\package.ps1 -DryRun            print the command only
#
# The game is written in Blueprints only (decision D8). Even so, Unreal compiles the game
# program itself when the project switches on plugins the engine's ready-made program lacks
# (GeometryScripting, HttpBlueprint). That needs Visual Studio Build Tools and a Windows SDK
# on this PC. This script installs nothing: if they are missing it says so in plain words.
# The build lands in builds\Windows-<Configuration>\ (not in Git). Nothing is uploaded or published.
# Writes package-result.json next to the log. Exit code 0 only if the build finished and the game program exists.
param(
    [ValidateSet('Shipping', 'Development')] [string]$Configuration = 'Shipping',
    [string]$OutDir = '',          # where the log and package-result.json go (default: the build folder)
    [string]$ArchiveDir = '',      # where the build goes (default: builds\Windows-<Configuration>)
    [int]$TimeoutMinutes = 180,
    [switch]$DryRun
)
$ErrorActionPreference = 'Stop'
. "$PSScriptRoot\common.ps1"

$cfg = Get-NocturneConfig
$result = [ordered]@{ ok = $false; configuration = $Configuration; exe = ''; size_mb = 0; minutes = 0
                      engine = ''; project = ''; archive = ''; log = ''; command = ''; errors = @(); warnings = @() }
try {
    $engine  = Find-UnrealEngine $cfg
    $project = Find-NocturneProject $cfg
    if (-not $ArchiveDir) { $ArchiveDir = Join-Path $cfg.ArchiveDir "Windows-$Configuration" }
    if (-not $OutDir) { $OutDir = $ArchiveDir }
    New-Item -ItemType Directory -Force -Path $ArchiveDir, $OutDir | Out-Null
    $log = Join-Path $OutDir "package-$Configuration.log"
    $result.engine = $engine; $result.project = $project; $result.archive = $ArchiveDir; $result.log = $log

    $projectDir = Split-Path $project -Parent
    if (Test-Path (Join-Path $projectDir 'Source')) {
        $result.warnings += 'The project has a Source folder, so it is no longer Blueprints only. Packaging will need C++ build tools (Visual Studio), which this script does not install.'
    }
    $pluginSource = @(Get-ChildItem -Path (Join-Path $projectDir 'Plugins') -Directory -Recurse -Filter 'Source' -ErrorAction SilentlyContinue)
    if ($pluginSource.Count -gt 0) {
        $result.warnings += ("Project plugins with source code: " + (($pluginSource | ForEach-Object { Split-Path (Split-Path $_.FullName -Parent) -Leaf }) -join ', ') + '. They package only if they come with ready-built binaries.')
    }
    $tools = Get-BuildToolsState
    if (-not $tools.ok) {
        $result.warnings += ("If Unreal has to compile the game program, this will fail: " + $tools.missing + '.')
    }
    $drive = (Get-Item $ArchiveDir).PSDrive
    if ($drive -and $drive.Free -lt 30GB) {
        $result.warnings += ('Only {0:N0} GB free on drive {1}. A first cook can need 30 GB or more.' -f ($drive.Free / 1GB), $drive.Name)
    }

    $uat = Join-Path $engine 'Engine\Build\BatchFiles\RunUAT.bat'
    $editorCmd = Join-Path $engine 'Engine\Binaries\Win64\UnrealEditor-Cmd.exe'
    # The same switches the editor's own "Package Project" passes for a content-only project on an
    # installed engine: cook, stage, pak, archive. They ask Unreal not to compile the editor or its
    # tools; Unreal still compiles the game program when the project's plugins require it (see the top).
    $uatArgs = @(
        'BuildCookRun', "-project=`"$project`"", '-noP4', '-utf8output', '-unattended',
        '-platform=Win64', "-clientconfig=$Configuration",
        '-nocompile', '-nocompileuat', '-nocompileeditor', '-skipbuildeditor', '-installed',
        "-unrealexe=`"$editorCmd`"",
        '-build', '-cook', '-stage', '-pak', '-iostore', '-compressed', '-prereqs', '-package',
        '-archive', "-archivedirectory=`"$ArchiveDir`""
    )
    if ($Configuration -eq 'Shipping') { $uatArgs += '-nodebuginfo' }
    if ($cfg.ExtraUatArgs) { $uatArgs += $cfg.ExtraUatArgs }
    $line = $uatArgs -join ' '
    $result.command = "`"$uat`" $line"

    if ($DryRun) {
        Write-Host $result.command
        $result.ok = $true
        $result.warnings += 'Dry run: the command was printed, nothing was built.'
    } else {
        Write-Host "Packaging Nocturne ($Configuration). This can take from ten minutes to over an hour. Log: $log"
        # Clear this script's own previous output first, so a failed build can never leave last
        # night's game behind to be tested as tonight's. Only builds\Windows-<Configuration>\Windows,
        # and only if it is a packaged Nocturne.
        $previous = Join-Path $ArchiveDir 'Windows'
        if (Test-Path (Join-Path $previous 'Nocturne.exe')) { Remove-Item -Path $previous -Recurse -Force }
        # A failed run leaves the target files Unreal generated behind, and the next run then
        # fails on them with another message that hides the real reason. Only these files, and
        # only in the project's own Intermediate\Source folder.
        $stale = @(Get-ChildItem -Path (Join-Path $projectDir 'Intermediate\Source') -Filter '*.Target.cs' -File -ErrorAction SilentlyContinue)
        foreach ($s in $stale) { Remove-Item -LiteralPath $s.FullName -Force }
        if ($stale.Count -gt 0) { $result.warnings += ("Removed {0} generated target file(s) left by an earlier run: {1}." -f $stale.Count, (($stale | ForEach-Object { $_.Name }) -join ', ')) }
        $started = Get-Date
        $code = Invoke-Logged -Exe $uat -ArgumentLine $line -LogFile $log -TimeoutMinutes $TimeoutMinutes -WorkDir $projectDir
        $result.minutes = [math]::Round(((Get-Date) - $started).TotalMinutes, 1)

        $exe = Get-ChildItem -Path $ArchiveDir -Filter 'Nocturne.exe' -Recurse -ErrorAction SilentlyContinue | Select-Object -First 1
        if ($exe) { $result.exe = $exe.FullName; $result.size_mb = Get-FolderSizeMB (Split-Path $exe.FullName -Parent) }
        if (Test-Path $log) {
            $errs = @(Select-String -Path $log -Pattern '(^|\s)(ERROR|Error):|LogCook: Error|AutomationTool exiting with ExitCode=[1-9]|TIMED OUT' -ErrorAction SilentlyContinue |
                      Select-Object -First 15 | ForEach-Object { $_.Line.Trim() })
            if ($code -ne 0) {
                # The compiler or the Windows SDK is missing: say what to install, first, in plain words.
                # Only a line that both names the tools and reports a failure counts: a healthy
                # PC's log names Visual Studio and the SDK on every run. Never after a timeout.
                $toolLine = $null
                if ($code -ne -1) {
                    $toolLine = Select-String -Path $log -Pattern $script:BuildToolsPattern -ErrorAction SilentlyContinue |
                                Where-Object { $_.Line -match $script:BuildToolsFailure } | Select-Object -First 1
                }
                if ($toolLine) {
                    $lack = $tools.missing; if (-not $lack) { $lack = 'nothing this script can see, so check the versions' }
                    $result.errors += ("Unreal had to compile the game program and could not. It needs Visual Studio Build Tools 2022 (workload 'Desktop development with C++') and Windows SDK $($script:WantedWindowsSdk). Missing on this PC: $lack. Found: $($tools.found). The studio does not install software; this is for Jacob. Unreal's line: " + $toolLine.Line.Trim())
                }
                $result.errors += $errs
            }
        }
        if ($code -eq -1) { $result.errors += "Stopped after $TimeoutMinutes minutes." }
        elseif ($code -ne 0) { $result.errors += "RunUAT ended with exit code $code." }
        if (-not $exe) { $result.errors += "No Nocturne.exe under $ArchiveDir." }
        $result.ok = ($code -eq 0 -and $null -ne $exe)
    }
} catch {
    $result.errors += $_.Exception.Message
}
if ($OutDir) { Write-JsonFile $result (Join-Path $OutDir "package-result-$Configuration.json") }
foreach ($w in $result.warnings) { Write-Host "Note: $w" }
if ($result.ok) { Write-Host "Packaged: $($result.exe) ($($result.size_mb) MB, $($result.minutes) min)"; exit 0 }
foreach ($e in $result.errors) { Write-Host "FAILED: $e" }
exit 1
