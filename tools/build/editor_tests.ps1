# Runs Nocturne's in-editor tests, the frame-rate fly-through and the screenshots through the
# open Nocturne editor (unreal-mcp), and writes editor-results.json plus one JSON file per test.
#
#   powershell -ExecutionPolicy Bypass -File tools\build\editor_tests.ps1
#   ... -LaunchEditor     start the Nocturne editor if it is not open, and close it again afterwards
#   ... -Force            run even if docs\TASKS.md says an agent holds the editor
#   ... -Only play,flythrough     just these tests (ids from tests\editor_tests.json)
#   ... -NoShots          skip the screenshots
#   ... -Manifest tests\perf_tests.json     another list of tests (tools\perf.cmd uses this)
#
# The tests are listed in tests\editor_tests.json and the camera positions in tools\build\shots.json.
# Team rule: only one agent drives the editor at a time. If docs\TASKS.md names a holder on its
# "Editor lock" line, this script does nothing and says so, unless -Force is given.
param(
    [string]$OutDir = '',
    [switch]$LaunchEditor,
    [switch]$Force,
    [string[]]$Only = @(),
    [switch]$NoShots,
    [string]$Manifest = 'tests\editor_tests.json',   # which list of tests to run, relative to the repo
    [int]$EditorStartMinutes = 15
)
$ErrorActionPreference = 'Stop'
$Only = @($Only | ForEach-Object { "$_" -split ',' } | ForEach-Object { $_.Trim() } | Where-Object { $_ })
. "$PSScriptRoot\common.ps1"
. (Join-Path $script:NocturneRepo 'tools\mcp.ps1')

$cfg = Get-NocturneConfig
$script:McpUrl = $cfg.McpUrl
if (-not $OutDir) { $OutDir = Join-Path $cfg.ReportsDir 'editor' }
New-Item -ItemType Directory -Force -Path $OutDir | Out-Null
$shotDir = Join-Path $OutDir 'screenshots'

$out = [ordered]@{ ran = $false; ok = $false; skipped = ''; editor_launched = $false; tests = @(); screenshots = @(); errors = @() }

function Save-AndExit([int]$Code) {
    Write-JsonFile $out (Join-Path $OutDir 'editor-results.json')
    exit $Code
}

function Test-Mcp {
    try { $script:McpSession = $null; Connect-UnrealMcp; return '' } catch { return $_.Exception.Message }
}

function Invoke-EditorScript([string]$Code, [int]$TimeoutSec) {
    # Returns the tool's text, or a text starting with ERROR / TOOL ERROR.
    try { return "$(Invoke-UnrealPython -Code $Code -TimeoutSec $TimeoutSec)" }
    catch { return "ERROR: $($_.Exception.Message)" }
}

function Stop-PlayInEditor {
    $code = "les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)`nif les.is_in_play_in_editor():`n    les.editor_request_end_play()`n'ended'"
    Invoke-EditorScript $code 60 | Out-Null
}

function PyPath([string]$Path) { return "r'" + $Path + "'" }

# ---- 1. May we use the editor?
$lock = Get-EditorLock
if ($lock -notmatch '^nobody' -and -not $Force) {
    $out.skipped = "The editor is held by: $lock (docs\TASKS.md). In-editor tests were not run. Use -Force to run anyway."
    Write-Host $out.skipped
    Save-AndExit 0
}

# ---- 2. Is the Nocturne editor answering?
$problem = Test-Mcp
$editorProcess = $null
$openEditors = @(Get-Process -Name 'UnrealEditor' -ErrorAction SilentlyContinue)
if ($problem -and $LaunchEditor -and $openEditors.Count -gt 0) {
    # Never start a second editor beside one that is open: it may be the Nocturne editor, busy.
    $problem = "An Unreal editor is open but not answering as Nocturne ($problem)."
} elseif ($problem -and $LaunchEditor) {
    try {
        $engine  = Find-UnrealEngine $cfg
        $project = Find-NocturneProject $cfg
        $exe = Join-Path $engine 'Engine\Binaries\Win64\UnrealEditor.exe'
        Write-Host "Starting the Nocturne editor (up to $EditorStartMinutes minutes)..."
        $editorProcess = Start-Process -FilePath $exe -ArgumentList ('"' + $project + '"') -PassThru
        $out.editor_launched = $true
        $deadline = (Get-Date).AddMinutes($EditorStartMinutes)
        while ((Get-Date) -lt $deadline) {
            Start-Sleep -Seconds 10
            if ($editorProcess.HasExited) { $problem = 'The editor closed while starting.'; break }
            $problem = Test-Mcp
            if (-not $problem) { Start-Sleep -Seconds 20; break }
        }
    } catch { $problem = $_.Exception.Message }
}
if ($problem) {
    $hint = 'Open the Nocturne project in Unreal Engine (only that editor), or run with -LaunchEditor. If another editor holds port 8000, close it and run ModelContextProtocol.StartServer in the Nocturne editor console.'
    $out.skipped = "The Nocturne editor is not answering: $problem $hint"
    Write-Host $out.skipped
    if ($editorProcess -and -not $editorProcess.HasExited) { Stop-Process -Id $editorProcess.Id -Force -ErrorAction SilentlyContinue }
    Save-AndExit 2
}
$out.ran = $true

# ---- 3. The tests
$testList = Read-JsonFile (Join-Path $script:NocturneRepo ($Manifest -replace '/', '\'))
if (-not $testList -or -not $testList.tests) { $out.errors += "No tests found in $Manifest." }
# A test may name the AI it needs ("brain" in editor_tests.json): its checks expect the stand-in's fixed answers, and the
# editor's own helper answers with the real model. The helper on port 8765 is swapped for that test and put back after.
$script:BrainWas = $null
function Get-Brain { try { return (Invoke-WebRequest -UseBasicParsing -TimeoutSec 5 -Uri 'http://127.0.0.1:8765/bp/who').Content } catch { return '' } }
function Set-Brain([string]$Want) {
    $now = Get-Brain
    if ($now -eq $Want) { return }
    if ($null -eq $script:BrainWas) { $script:BrainWas = $now }
    Get-NetTCPConnection -LocalPort 8765 -State Listen -ErrorAction SilentlyContinue | ForEach-Object { Stop-Process -Id $_.OwningProcess -Force -ErrorAction SilentlyContinue }
    Start-Sleep 1
    # A helper that cannot be started (no Python inside the engine folder, as in CI's stand-in engine) is reported,
    # and the tests still run against whatever answers: they say for themselves whether the answers were the stand-in's.
    try { & (Join-Path $script:NocturneRepo 'tools\start_brain.ps1') -Provider $Want -Test | Out-Null }
    catch { $out.errors += "Could not start the '$Want' helper for a test: $($_.Exception.Message)"; return }
    for ($i = 0; $i -lt 40 -and (Get-Brain) -ne $Want; $i++) { Start-Sleep -Milliseconds 500 }
}
foreach ($t in $testList.tests) {
    if ($Only.Count -gt 0 -and $Only -notcontains $t.id) { continue }
    if ($t.brain) { Set-Brain $t.brain } elseif ($script:BrainWas) { Set-Brain $script:BrainWas; $script:BrainWas = $null }
    $file = Join-Path $script:NocturneRepo ($t.file -replace '/', '\')
    $resultFile = Join-Path $OutDir ("test-" + $t.id + ".json")
    Remove-Item $resultFile -ErrorAction SilentlyContinue
    $r = [ordered]@{ id = $t.id; name = $t.name; status = 'error'; passed = 0; total = 0; new_failures = @(); known_failures = @()
                     seconds = 0; fps = $null; legs = $null; view = $null; error = ''; perf = [bool]$t.perf }
    Write-Host "... $($t.name)"
    if (-not (Test-Path $file)) {
        $r.error = "Test file not found: $($t.file)"
    } else {
        $pre = "OUT_FILE = " + (PyPath $resultFile) + "`n"
        if ($t.shots) { New-Item -ItemType Directory -Force -Path $shotDir | Out-Null; $pre += "SHOT_DIR = " + (PyPath (Join-Path $shotDir $t.id)) + "`n" }
        else { $pre += "SHOT_DIR = None`n" }
        if ($t.perf) { $pre += "TARGET_FPS = " + [double]$cfg.TargetFps + "`n" }
        $inputsProblem = ''
        if ($t.inputs) {
            # A JSON file handed to the test as INPUTS. Read by Python's own JSON reader, so true, false and null are safe.
            $inputsFile = Join-Path $script:NocturneRepo ($t.inputs -replace '/', '\')
            if (-not (Test-Path $inputsFile)) { $inputsProblem = "Inputs file not found: $($t.inputs)" }
            else {
                $inputText = [System.IO.File]::ReadAllText($inputsFile)
                if ($inputText.Contains("'''")) { $inputsProblem = "The inputs file $($t.inputs) may not contain three single quotes in a row." }
                else { $pre += "import json as _json`nINPUTS = _json.loads(r'''" + $inputText + "''')`n" }
            }
        }
        # The editor may run the script inside a function, where the names above are locals and a test's
        # globals().get('OUT_FILE') finds nothing. Hand them over as globals as well; at module level this changes nothing.
        $pre += "globals().update({k: v for k, v in dict(locals()).items() if k in ('OUT_FILE', 'SHOT_DIR', 'TARGET_FPS', 'INPUTS')})`n"
        $code = $pre + [System.IO.File]::ReadAllText($file)
        $timeout = 300; if ($t.timeout_s) { $timeout = [int]$t.timeout_s }
        $started = Get-Date
        if ($inputsProblem) { $text = "ERROR: $inputsProblem" } else { $text = Invoke-EditorScript $code $timeout }
        $r.seconds = [math]::Round(((Get-Date) - $started).TotalSeconds, 0)
        $data = Read-JsonFile $resultFile
        if (-not $data -or -not $data.checks) {
            # No file: read what the test returned (the editor wraps it in "returnValue"), and keep it as the
            # file, so the reports that read test-<id>.json find it.
            $data = ConvertFrom-EditorResult $text
            if ($data) { Write-JsonFile $data $resultFile }
        }
        if ($data -and $data.checks) {
            $known = @(); if ($t.known) { $known = @($t.known) }
            $r.total  = @($data.checks).Count
            $r.passed = @($data.checks | Where-Object { $_.ok }).Count
            foreach ($c in @($data.checks | Where-Object { -not $_.ok })) {
                $entry = [ordered]@{ name = $c.name; detail = "$($c.detail)" }
                if ($known -contains $c.name) { $r.known_failures += $entry } else { $r.new_failures += $entry }
            }
            if ($data.fps)  { $r.fps = $data.fps }
            if ($data.legs) { $r.legs = $data.legs }
            if ($data.view) { $r.view = $data.view }
            if ($r.new_failures.Count -gt 0) { $r.status = 'fail' }
            elseif ($r.known_failures.Count -gt 0) { $r.status = 'known' }
            else { $r.status = 'pass' }
        } else {
            $short = $text; if ($short.Length -gt 600) { $short = $short.Substring(0, 600) }
            $r.error = "No result came back. The editor said: $short"
            Stop-PlayInEditor
        }
    }
    Write-Host ("    {0}  {1} of {2}  ({3} s) {4}" -f $r.status, $r.passed, $r.total, $r.seconds, $r.error)
    $out.tests += $r
}

# ---- 4. Screenshots from the real game view
if (-not $NoShots -and $Only.Count -eq 0) {
    $shots = Read-JsonFile (Join-Path $PSScriptRoot 'shots.json')
    $capture = Join-Path $script:NocturneRepo 'tools\unreal\capture_pie.py'
    if ($shots -and (Test-Path $capture)) {
        $beauty = Join-Path $shotDir 'rooms'
        New-Item -ItemType Directory -Force -Path $beauty | Out-Null
        # A JSON list of names, numbers and lists is also a valid Python literal.
        $literal = ($shots.shots | ConvertTo-Json -Depth 5 -Compress)
        $code = "OUT_DIR = " + (PyPath $beauty) + "`nSHOTS = " + $literal + "`n" + [System.IO.File]::ReadAllText($capture)
        Write-Host '... Screenshots'
        $text = Invoke-EditorScript $code 600
        if ($text -match '^(ERROR|TOOL ERROR)') { $out.errors += "Screenshots: $text"; Stop-PlayInEditor }
    }
}
if (Test-Path $shotDir) {
    $out.screenshots = @(Get-ChildItem -Path $shotDir -Recurse -Filter '*.png' | ForEach-Object { $_.FullName.Substring($OutDir.Length + 1) })
}

# ---- 5. Close the editor only if this script opened it
if ($editorProcess -and -not $editorProcess.HasExited) {
    Invoke-EditorScript "unreal.SystemLibrary.quit_editor()`n'bye'" 30 | Out-Null
    if (-not $editorProcess.WaitForExit(90000)) { Stop-Process -Id $editorProcess.Id -Force -ErrorAction SilentlyContinue }
}

$bad = @($out.tests | Where-Object { $_.status -eq 'fail' -or $_.status -eq 'error' })
$out.ok = ($bad.Count -eq 0 -and $out.tests.Count -gt 0)
if ($out.ok) { Save-AndExit 0 } else { Save-AndExit 1 }
