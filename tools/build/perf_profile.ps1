# The profiling run for docs\PERF_BUDGET.md: frame rate for every room view under every graphics
# preset, measured through the open Nocturne editor, written as one table.
#
#   tools\perf.cmd                 measure and write reports\perf\<date-time>\perf.md (and latest.md)
#   tools\perf.cmd -Force          run although docs\TASKS.md names a holder of the editor (write your name there first)
#   tools\perf.cmd -LaunchEditor   start the Nocturne editor if none is open, and close it afterwards
#
# The views and presets are in tools\build\perf_rooms.json; the measuring is tests\perf_rooms.py.
# The test changes graphics settings while it runs and is written to put them back and to save
# nothing to the project; it reads each setting back to check. Not yet run in the real editor.
# Exit code: 0 the required preset holds the target in every view, 1 it does not, 2 it could not run.
param(
    [switch]$Force,
    [switch]$LaunchEditor,
    [string]$OutDir = ''
)
$ErrorActionPreference = 'Stop'
. "$PSScriptRoot\common.ps1"
$cfg = Get-NocturneConfig
$perfRoot = Join-Path (Split-Path $cfg.ReportsDir -Parent) 'perf'
$stamp = Get-Date -Format 'yyyyMMdd-HHmm'
if (-not $OutDir) { $OutDir = Join-Path $perfRoot $stamp }
New-Item -ItemType Directory -Force -Path $OutDir | Out-Null

$edArgs = @('-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', (Join-Path $PSScriptRoot 'editor_tests.ps1'),
            '-OutDir', $OutDir, '-Manifest', 'tests\perf_tests.json', '-NoShots')
if ($Force) { $edArgs += '-Force' }
if ($LaunchEditor) { $edArgs += '-LaunchEditor' }
& (Get-Process -Id $PID).Path @edArgs | ForEach-Object { Write-Host "   $_" }

$ed = Read-JsonFile (Join-Path $OutDir 'editor-results.json')
$data = Read-JsonFile (Join-Path $OutDir 'test-perf-rooms.json')
$inputs = Read-JsonFile (Join-Path $PSScriptRoot 'perf_rooms.json')
$git = Get-GitInfo
$L = New-Object System.Collections.Generic.List[string]
$L.Add("# Nocturne frame-rate profile, $(Get-Date -Format 'd MMMM yyyy, HH:mm')"); $L.Add('')
$code = 0
if (-not $ed -or -not $ed.ran -or -not $data -or -not $data.samples) {
    $why = 'The profiling test did not return results.'
    if ($ed -and $ed.skipped) { $why = $ed.skipped }
    elseif ($ed -and @($ed.tests).Count -gt 0 -and $ed.tests[0].error) { $why = $ed.tests[0].error }
    $L.Add("**NOT RUN.** $why")
    $code = 2
} else {
    $target = [double]$data.target_fps
    $required = "$($data.required)"
    $presets = @($inputs.presets | ForEach-Object { $_.name })
    $req = @($data.samples | Where-Object { $_.preset -eq $required })
    $slow = @($req | Where-Object { $_.average -lt ($target - 0.5) })
    $notBuilt = @($data.not_built)
    $failed = @($data.checks | Where-Object { -not $_.ok })
    $expected = @($inputs.views).Count - $notBuilt.Count
    $minW = 1600; if ($inputs.min_view_width) { $minW = [int]$inputs.min_view_width }
    $minH = 900;  if ($inputs.min_view_height) { $minH = [int]$inputs.min_view_height }
    $small = ([int]$data.view.width -lt $minW -or [int]$data.view.height -lt $minH)
    $built = "all $($req.Count) views"
    if ($notBuilt.Count -gt 0) { $built = "$($req.Count) of $(@($inputs.views).Count) views; $($notBuilt.Count) not built in this level" }
    if ($req.Count -eq 0 -or $req.Count -ne $expected) {
        $L.Add("**NOT RUN.** Expected $expected measurements under the $required preset and got $($req.Count). Check that 'required' in perf_rooms.json names one of its presets.")
        $code = 2
    } elseif ($slow.Count -gt 0) {
        $L.Add("**FAIL.** The $required preset is under $target fps in $($slow.Count) of $($req.Count) views.")
        $code = 1
    } elseif ($failed.Count -gt 0) {
        $L.Add("**FAIL.** The $required preset holds $target fps where measured, but $($failed.Count) check(s) failed (listed below).")
        $code = 1
    } elseif ($small) {
        $L.Add("**NOT A FAIR RUN.** The $required preset holds $target fps in $built, but the game view was only $($data.view.width) x $($data.view.height). Make it at least $minW x $minH and run again.")
        $code = 2
    } else {
        $L.Add("**PASS.** The $required preset holds an average of $target fps in $built.")
    }
    $over = @($req | Where-Object { $_.average -lt 75 -or $_.one_percent_low -lt ($target - 0.5) -or $_.worst_frame_ms -gt 33 })
    if ($code -eq 0 -and $over.Count -gt 0) {
        $L.Add(''); $L.Add("PASS means the 60 fps average only. **$($over.Count) view(s) are over the stricter budget** in ``docs/PERF_BUDGET.md`` section 1 (75 fps in the editor, 1 percent low of $target fps, no frame over 33 ms); they are marked in the second table.")
    }
    $L.Add('')
    $L.Add("Measured in the editor's game view at $($data.view.width) x $($data.view.height), standing still at each view for $($inputs.seconds_per_sample) seconds, frame-rate cap off. Design repo at ``$($git.commit)``. The editor may not obey the drawing-size percentage of a preset, so read differences between rows and columns as the finding; the nightly's packaged check gives the true 1440p number.")
    $L.Add('')
    $L.Add('## Average frames per second'); $L.Add('')
    $L.Add('| Room | View | ' + ($presets -join ' | ') + ' |')
    $L.Add('|---|---|' + (($presets | ForEach-Object { '---' }) -join '|') + '|')
    foreach ($v in $inputs.views) {
        $cells = @()
        foreach ($p in $presets) {
            $s = @($data.samples | Where-Object { $_.preset -eq $p -and $_.view -eq $v.name -and $_.room -eq $v.room })
            if ($s.Count -eq 0) { $cells += 'not built' }
            elseif ($s[0].average -lt ($target - 0.5)) { $cells += "**$($s[0].average)**" }
            else { $cells += "$($s[0].average)" }
        }
        $L.Add("| $($v.room) | $($v.name) | " + ($cells -join ' | ') + ' |')
    }
    $L.Add(''); $L.Add("Bold is under $target fps.")
    $L.Add(''); $L.Add("## The slowest 1 percent of frames, and the worst frame, under $required"); $L.Add('')
    $L.Add('| Room | View | 1 percent low (fps) | Worst frame (ms) | Median frame (ms) | Against the budget |'); $L.Add('|---|---|---|---|---|---|')
    foreach ($s in $req) {
        $notes = @()
        if ($s.average -lt 75) { $notes += 'under 75 fps' }
        if ($s.one_percent_low -lt ($target - 0.5)) { $notes += '1 percent low under target' }
        if ($s.worst_frame_ms -gt 33) { $notes += 'a frame over 33 ms' }
        $word = 'within'; if ($notes.Count -gt 0) { $word = '**over**: ' + ($notes -join ', ') }
        $L.Add("| $($s.room) | $($s.view) | $($s.one_percent_low) | $($s.worst_frame_ms) | $($s.median_frame_ms) | $word |")
    }
    $L.Add(''); $L.Add('## Cost of each step up, averaged over all views'); $L.Add('')
    $L.Add('| Preset | Average fps | Frame time (ms) | Share of the 16.7 ms budget |'); $L.Add('|---|---|---|---|')
    foreach ($p in $presets) {
        $s = @($data.samples | Where-Object { $_.preset -eq $p })
        if ($s.Count -eq 0) { continue }
        $avg = ($s | Measure-Object -Property average -Average).Average
        $ms = 1000.0 / $avg
        $L.Add(("| {0} | {1:N1} | {2:N1} | {3:N0} percent |" -f $p, $avg, $ms, (100.0 * $ms / (1000.0 / $target))))
    }
    if (-not $data.settings_restored) { $L.Add(''); $L.Add('**Warning: the graphics settings may not have been put back.** Restart the editor before judging the look.') }
    foreach ($c in $failed) { $L.Add(''); $L.Add("- Failed: $($c.name). $($c.detail)") }
    foreach ($n in $notBuilt) { $L.Add(''); $L.Add("- Not built in this level, so not measured: $($n.room), $($n.view).") }
    $L.Add(''); $L.Add('The test sets quality levels by console command. If the editor''s own quality menu seems to have no effect afterwards, restart the editor.')
    $L.Add(''); $L.Add('How to read this against the budget, and what to change when a view is over: `docs/PERF_BUDGET.md`.')
}
$text = ($L -join "`r`n") + "`r`n"
$utf8 = New-Object System.Text.UTF8Encoding($false)
[System.IO.File]::WriteAllText((Join-Path $OutDir 'perf.md'), $text, $utf8)
New-Item -ItemType Directory -Force -Path $perfRoot | Out-Null
[System.IO.File]::WriteAllText((Join-Path $perfRoot 'latest.md'), $text, $utf8)
Write-Host "Profile: $(Join-Path $OutDir 'perf.md')"
exit $code
