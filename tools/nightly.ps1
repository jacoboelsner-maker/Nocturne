# Nocturne's nightly check: one command that tests everything testable and writes one report.
#
#   tools\nightly.cmd                 everything (about 30 to 90 minutes, mostly packaging)
#   tools\nightly.cmd -Quick          tests, frame rate and screenshots only; no packaging
#   tools\nightly.cmd -SkipEditor     leave the Unreal editor alone
#
# What it does, in order:
#   1. Python tests: the conversation engine, the case logic, the scripted interrogations,
#      the play-through bot and the prepared accusations (the same run GitHub does on every PR).
#   2. In-editor tests through the Nocturne editor: play test, walk test, evidence test,
#      the 60 fps fly-through, and screenshots of the rooms. Starts the editor if it is not
#      open and closes it again; leaves an open editor open. Skipped if an agent holds the editor.
#   3. Packages the Windows Shipping build and a Development build of the same content, and puts
#      the conversation helper with its own Python beside the Shipping game (Helper folder).
#   4. Starts the packaged game, checks it stays up, and measures its frame rate at 1440p.
#   5. Writes reports\nightly\<date-time>\report.md (and a copy at reports\nightly\latest.md).
#
# Nothing is uploaded, published, installed or bought. Reports and builds stay on this PC (not in Git).
# Exit code: 0 all passed, 1 something failed, 2 nothing failed but a part could not run.
param(
    [switch]$Quick,
    [switch]$SkipPython,
    [switch]$SkipEditor,
    [switch]$SkipPackage,
    [switch]$SkipPackagedCheck,
    [switch]$NoLaunchEditor,
    [switch]$Force,
    [int]$Keep = 14
)
$ErrorActionPreference = 'Stop'
. "$PSScriptRoot\build\common.ps1"
$build = Join-Path $PSScriptRoot 'build'
$cfg = Get-NocturneConfig
if ($Quick) { $SkipPackage = $true; $SkipPackagedCheck = $true }

$stamp = Get-Date -Format 'yyyyMMdd-HHmm'
$runDir = Join-Path $cfg.ReportsDir $stamp
New-Item -ItemType Directory -Force -Path $runDir | Out-Null
$startedAll = Get-Date
$steps = @()

function Add-Step([string]$Name, [string]$Result, [string]$Detail) {
    # Result is one of: pass, known, fail, skipped, not run
    $script:steps += [ordered]@{ name = $Name; result = $Result; detail = $Detail }
    Write-Host ("== {0}: {1}. {2}" -f $Name, $Result, $Detail)
}

function Invoke-Child([string]$Script, [string[]]$ScriptArgs) {
    # Each part runs as its own PowerShell, so one part failing never stops the others.
    $argList = @('-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', $Script) + $ScriptArgs
    $exe = (Get-Process -Id $PID).Path
    & $exe @argList | ForEach-Object { Write-Host "   $_" }
    return $LASTEXITCODE
}

$engine = ''; $engineError = ''
try { $engine = Find-UnrealEngine $cfg } catch { $engineError = $_.Exception.Message }
$git = Get-GitInfo

# ---- 1. Python tests
$pyDir = Join-Path $runDir 'python'
$python = $null
if ($SkipPython) { Add-Step 'Python tests' 'skipped' 'Switched off for this run.' }
else {
    $python = Find-Python $engine
    if (-not $python) { Add-Step 'Python tests' 'not run' 'No Python 3.10 or newer was found on this PC (the one inside Unreal Engine was not found either).' }
    else {
        $rest = @(); if ($python.Count -gt 1) { $rest = $python[1..($python.Count - 1)] }
        Push-Location $script:NocturneRepo
        try { & $python[0] @rest -m tools.ci.run_python_tests --out $pyDir | ForEach-Object { Write-Host "   $_" } } catch { }
        Pop-Location
        $py = Read-JsonFile (Join-Path $pyDir 'results.json')
        if (-not $py) { Add-Step 'Python tests' 'fail' 'The test runner did not finish.' }
        else {
            $bad = @($py.steps | Where-Object { -not $_.ok })
            $unit = @($py.steps | Where-Object { $_.id -eq 'unit' })[0]
            if ($bad.Count -eq 0) { Add-Step 'Python tests' 'pass' ("{0} steps; {1}" -f @($py.steps).Count, $unit.detail) }
            else { Add-Step 'Python tests' 'fail' ("{0} of {1} steps failed: {2}" -f $bad.Count, @($py.steps).Count, (($bad | ForEach-Object { $_.id }) -join ', ')) }
        }
    }
}

# ---- 2. In-editor tests, fly-through, screenshots
$edDir = Join-Path $runDir 'editor'
$ed = $null
if ($SkipEditor) { Add-Step 'In-editor tests' 'skipped' 'Switched off for this run.' }
else {
    $edArgs = @('-OutDir', $edDir)
    if (-not $NoLaunchEditor) { $edArgs += '-LaunchEditor' }
    if ($Force) { $edArgs += '-Force' }
    [void](Invoke-Child (Join-Path $build 'editor_tests.ps1') $edArgs)
    $ed = Read-JsonFile (Join-Path $edDir 'editor-results.json')
    if (-not $ed) { Add-Step 'In-editor tests' 'fail' 'The in-editor runner did not finish.' }
    elseif (-not $ed.ran) { Add-Step 'In-editor tests' 'not run' $ed.skipped }
    else {
        $tests = @($ed.tests | Where-Object { -not $_.perf })
        $bad   = @($tests | Where-Object { $_.status -eq 'fail' -or $_.status -eq 'error' })
        $known = @($tests | Where-Object { $_.status -eq 'known' })
        $sum = (($tests | ForEach-Object { "{0} {1}/{2}" -f $_.id, $_.passed, $_.total }) -join ', ')
        if ($bad.Count -gt 0) { Add-Step 'In-editor tests' 'fail' $sum }
        elseif ($known.Count -gt 0) { Add-Step 'In-editor tests' 'known' ($sum + '; only failures already listed in a checkpoint') }
        elseif ($tests.Count -eq 0) { Add-Step 'In-editor tests' 'not run' 'No tests are listed.' }
        else { Add-Step 'In-editor tests' 'pass' $sum }
        $perf = @($ed.tests | Where-Object { $_.perf })
        foreach ($t in $perf) {
            if ($t.fps) {
                $d = "average {0} fps, 1 percent low {1} fps, worst frame {2} ms, game view {3} x {4}" -f $t.fps.average, $t.fps.one_percent_low, $t.fps.worst_frame_ms, $t.view.width, $t.view.height
                $res = 'pass'; if ($t.status -ne 'pass') { $res = 'fail' }
                Add-Step "$($cfg.TargetFps) fps in the editor (fly-through)" $res $d
            } else { Add-Step "$($cfg.TargetFps) fps in the editor (fly-through)" 'fail' $t.error }
        }
        $shots = @($ed.screenshots).Count
        if ($shots -gt 0) { Add-Step 'Screenshots' 'pass' "$shots pictures" } else { Add-Step 'Screenshots' 'fail' 'No pictures were saved.' }
    }
}

# ---- 3. Package
$pkg = @{}
if ($SkipPackage) { Add-Step 'Windows Shipping build' 'skipped' 'Switched off for this run.' }
elseif ($engineError) { Add-Step 'Windows Shipping build' 'not run' $engineError }
else {
    foreach ($conf in @('Shipping', 'Development')) {
        [void](Invoke-Child (Join-Path $build 'package.ps1') @('-Configuration', $conf, '-OutDir', $runDir))
        $r = Read-JsonFile (Join-Path $runDir "package-result-$conf.json")
        $pkg[$conf] = $r
        $label = "Windows $conf build"; if ($conf -eq 'Development') { $label = 'Windows Development build (for the frame-rate check)' }
        if (-not $r) { Add-Step $label 'fail' 'The packaging script did not finish.' }
        elseif ($r.ok) { Add-Step $label 'pass' ("{0} MB in {1} minutes: {2}" -f $r.size_mb, $r.minutes, $r.exe) }
        else { Add-Step $label 'fail' ((@($r.errors) | Select-Object -First 3) -join ' | ') }
        if ($conf -eq 'Shipping' -and $r -and $r.ok) {
            # The suspects' conversation logic, with its own Python, goes beside the game (decision D20).
            $hName = 'Conversation helper in the Shipping build'
            if (-not $python) { $python = Find-Python $engine }
            if (-not $python) { Add-Step $hName 'not run' 'No Python 3.10 or newer was found on this PC to build it with.' }
            else {
                $rest = @(); if ($python.Count -gt 1) { $rest = $python[1..($python.Count - 1)] }
                $hDir = Split-Path -Parent $r.exe
                $hOut = @(); $hCode = 1
                Push-Location $script:NocturneRepo
                try {
                    $hOut = @(& $python[0] @rest -m tools.release.bundle_helper --out $hDir | ForEach-Object { Write-Host "   $_"; "$_" })
                    $hCode = $LASTEXITCODE
                } catch { $hOut = @("$($_.Exception.Message)") }
                Pop-Location
                $hText = (($hOut | Select-Object -First 2) -join ' ').Trim()
                if ($hCode -eq 0) { Add-Step $hName 'pass' $hText } else { Add-Step $hName 'fail' $hText }
            }
        }
    }
}

# ---- 4. The packaged game
$pc = $null
if ($SkipPackagedCheck) { Add-Step 'Packaged game' 'skipped' 'Switched off for this run.' }
else {
    # Never test last night's build as if it were tonight's: a part whose packaging failed is not run.
    $pcArgs = @('-OutDir', $runDir)
    if ($pkg['Shipping'] -and -not $pkg['Shipping'].ok) { $pcArgs += '-SkipSmoke' }
    if ($pkg['Development'] -and -not $pkg['Development'].ok) { $pcArgs += '-SkipPerf' }
    [void](Invoke-Child (Join-Path $build 'packaged_check.ps1') $pcArgs)
    $pc = Read-JsonFile (Join-Path $runDir 'packaged-results.json')
    if (-not $pc) { Add-Step 'Packaged game' 'fail' 'The packaged-game check did not finish.' }
    else {
        if (-not $pc.smoke.ran) { Add-Step 'Packaged game starts and stays up' 'not run' $pc.smoke.error }
        elseif ($pc.smoke.ok) { Add-Step 'Packaged game starts and stays up' 'pass' "Ran $($pc.smoke.seconds) s, answering, no crash report." }
        else { Add-Step 'Packaged game starts and stays up' 'fail' ("$($pc.smoke.error) Crash reports: $(@($pc.smoke.crash_reports).Count)").Trim() }
        $name = "$($cfg.TargetFps) fps in the packaged game"
        if (-not $pc.perf.ran) { Add-Step $name 'not run' $pc.perf.error }
        elseif ($pc.perf.stats) {
            $s = $pc.perf.stats
            $d = "average {0} fps, 1 percent low {1} fps, worst frame {2} ms, at {3} x {4} over {5} s" -f $s.average_fps, $s.one_percent_low, $s.worst_frame_ms, $pc.perf.width, $pc.perf.height, $s.seconds
            $res = 'fail'; if ($pc.perf.ok) { $res = 'pass' }
            Add-Step $name $res $d
        } else { Add-Step $name 'fail' $pc.perf.error }
    }
}

# ---- 5. The report
$failed  = @($steps | Where-Object { $_.result -eq 'fail' })
$notRun  = @($steps | Where-Object { $_.result -eq 'not run' })
$knownSt = @($steps | Where-Object { $_.result -eq 'known' })
$skipped = @($steps | Where-Object { $_.result -eq 'skipped' })
if ($failed.Count -gt 0) { $verdict = "FAIL: $($failed.Count) part(s) failed" }
elseif ($notRun.Count -gt 0) { $verdict = "INCOMPLETE: nothing failed, but $($notRun.Count) part(s) could not run" }
elseif ($knownSt.Count -gt 0) { $verdict = 'PASS, with problems already known' }
else { $verdict = 'PASS' }
if ($skipped.Count -gt 0) { $verdict += " ($($skipped.Count) part(s) switched off)" }
$minutes = [math]::Round(((Get-Date) - $startedAll).TotalMinutes, 0)

function Build-Report([string]$Prefix) {
    # Prefix is put in front of links, so the copy one folder up still finds the pictures and logs.
    $L = New-Object System.Collections.Generic.List[string]
    $L.Add("# Nocturne nightly report, $(Get-Date -Format 'd MMMM yyyy, HH:mm')")
    $L.Add('')
    $L.Add("**$verdict.** Took $minutes minutes.")
    $L.Add('')
    $dirty = ''; if ($git.dirty) { $dirty = ', with changes not yet committed' }
    if ($git.commit) { $L.Add("Design repo at ``$($git.commit)`` on ``$($git.branch)`` ($($git.subject))$dirty. The Unreal project is not under version control, so this report is the only record of its state tonight.") ; $L.Add('') }
    $L.Add('| Part | Result | Detail |'); $L.Add('|---|---|---|')
    foreach ($s in $steps) {
        $word = $s.result
        if ($word -eq 'fail') { $word = '**FAIL**' } elseif ($word -eq 'known') { $word = 'known problems only' } elseif ($word -eq 'not run') { $word = '**not run**' }
        $L.Add("| $($s.name) | $word | $(("$($s.detail)" -replace '\|', '/') -replace '[\r\n]+', ' ') |")
    }
    if ($ed -and $ed.ran) {
        $L.Add(''); $L.Add('## In-editor tests'); $L.Add('')
        $L.Add('| Test | Result | Checks | Time |'); $L.Add('|---|---|---|---|')
        foreach ($t in $ed.tests) { $L.Add("| $($t.name) | $($t.status) | $($t.passed) of $($t.total) | $($t.seconds) s |") }
        foreach ($t in $ed.tests) {
            foreach ($f in @($t.new_failures))   { $L.Add(''); $L.Add("- **New failure** in *$($t.name)*: $($f.name). $($f.detail)") }
            foreach ($f in @($t.known_failures)) { $L.Add(''); $L.Add("- Known failure in *$($t.name)*: $($f.name). $($f.detail)") }
            if ($t.error) { $L.Add(''); $L.Add("- **Did not run**: *$($t.name)*. $($t.error)") }
            if ($t.legs) { foreach ($leg in @($t.legs)) { $L.Add(''); $L.Add("- Fly-through leg *$($leg.name)*: average $($leg.average) fps, 1 percent low $($leg.one_percent_low) fps, worst frame $($leg.worst_frame_ms) ms.") } }
        }
        foreach ($e in @($ed.errors)) { $L.Add(''); $L.Add("- $e") }
    }
    if ($pkg.Count -gt 0) {
        $L.Add(''); $L.Add('## The packaged build'); $L.Add('')
        foreach ($conf in @('Shipping', 'Development')) {
            $r = $pkg[$conf]; if (-not $r) { continue }
            if ($r.ok) { $L.Add("- **$conf**: ``$($r.exe)``, $($r.size_mb) MB, packaged in $($r.minutes) minutes.") }
            else { $L.Add("- **$conf failed.** Log: [package-$conf.log]($($Prefix)package-$conf.log)"); foreach ($e in @($r.errors)) { $L.Add("  - ``$e``") } }
            foreach ($w in @($r.warnings)) { $L.Add("  - Note: $w") }
        }
    }
    if ($pc) {
        $L.Add(''); $L.Add('## The packaged game'); $L.Add('')
        if ($pc.smoke.screenshot) { $L.Add("![The packaged game's window]($($Prefix)$($pc.smoke.screenshot))"); $L.Add('') }
        if ($pc.perf.ran) { $L.Add("Frame rate: $($pc.perf.note) The first $($pc.perf.skipped_seconds) seconds are left out. Every frame is in [$($pc.perf.csv)]($($Prefix)$($pc.perf.csv)).") }
    }
    if ($ed -and @($ed.screenshots).Count -gt 0) {
        $L.Add(''); $L.Add('## Screenshots'); $L.Add('')
        foreach ($s in @($ed.screenshots)) { $rel = ($s -replace '\\', '/'); $L.Add("![$rel]($($Prefix)editor/$rel)"); $L.Add('') }
    }
    $pySummary = Join-Path $pyDir 'summary.md'
    if (Test-Path $pySummary) { $L.Add(''); foreach ($line in (Get-Content $pySummary)) { $L.Add($line) } }
    $L.Add(''); $L.Add('## What this report does not prove'); $L.Add('')
    $L.Add('- No real AI model spoke or judged: the Python tests use stand-in models. A real key or a local model is needed for that (TASKS M4-P6).')
    $L.Add('- No real key presses: the in-editor tests drive the game through its input system, not the keyboard.')
    $L.Add('- The packaged game is only started and measured standing still. Nobody walks or interviews in it.')
    $L.Add('- The conversation helper is put beside the Shipping game but never started with it: the check starts Nocturne.exe alone, not Play Nocturne.cmd.')
    $L.Add('- The editor frame rate is measured at the size of the editor''s game view, not at 1440p full screen. The packaged check is the 1440p number.')
    $L.Add('- Sound is never listened to.')
    $L.Add(''); $L.Add("Everything from this run is in ``$runDir``.")
    return ($L -join "`r`n") + "`r`n"
}

$utf8 = New-Object System.Text.UTF8Encoding($false)
[System.IO.File]::WriteAllText((Join-Path $runDir 'report.md'), (Build-Report ''), $utf8)
[System.IO.File]::WriteAllText((Join-Path $cfg.ReportsDir 'latest.md'), (Build-Report "$stamp/"), $utf8)
Write-JsonFile ([ordered]@{ verdict = $verdict; minutes = $minutes; stamp = $stamp; git = $git; steps = $steps }) (Join-Path $runDir 'report.json')

# Keep the newest runs only (these are this script's own folders, named by date and time).
$old = @(Get-ChildItem -Path $cfg.ReportsDir -Directory | Where-Object { $_.Name -match '^\d{8}-\d{4}$' } | Sort-Object Name -Descending | Select-Object -Skip $Keep)
foreach ($o in $old) { Remove-Item -Path $o.FullName -Recurse -Force -ErrorAction SilentlyContinue }

Write-Host ''
Write-Host "$verdict. Report: $(Join-Path $runDir 'report.md')"
if ($failed.Count -gt 0) { exit 1 } elseif ($notRun.Count -gt 0) { exit 2 } else { exit 0 }
