# Dry run of the Windows build scripts without Unreal Engine, for GitHub Actions (and any Windows PC).
#
#   powershell -ExecutionPolicy Bypass -File tests\ci\dry_run.ps1 [-Python C:\path\python.exe]
#
# It needs a Python 3.10 or newer to play the editor. It looks on the PATH, then for the py
# launcher, then inside the real Unreal Engine on this PC; -Python names one outright.
# Every stand-in listens on a port that is free at that moment, so the real editor (8000) and
# the real conversation helper (8765) can stay open.
#
# It builds three stand-ins in a temporary folder: an "engine" whose RunUAT.bat copies a tiny
# window program to where the packaged game would go, that tiny "game" (it opens a window and
# writes a frame-time recording when asked), and an "editor" (tests\ci\fake_unreal_mcp.py).
# Then it runs tools\nightly.ps1 for real against them, four times: everything fine, a failed
# build with a slow fly-through, no editor at all, and another project's editor. It also runs the packaging script alone
# against a PC that cannot compile. It checks the exit codes and the reports.
# This proves the scripts' plumbing, error handling and report. It proves nothing about the real
# engine: the real RunUAT switches and the real editor are only tested on the PC.
param([string]$Python = '')
$ErrorActionPreference = 'Stop'
$repo = (Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
. (Join-Path $repo 'tools\build\common.ps1')

$base = $env:RUNNER_TEMP; if (-not $base) { $base = $env:TEMP }
$root = Join-Path $base ("nocturne dry run " + (Get-Date -Format 'HHmmss'))     # a space on purpose
New-Item -ItemType Directory -Force -Path $root | Out-Null
$script:failures = 0
function Assert([bool]$Ok, [string]$What) {
    if ($Ok) { Write-Host "  ok    $What" } else { Write-Host "  FAIL  $What"; $script:failures++ }
}

# ---- frame statistics, on numbers with a known answer
Write-Host 'Frame statistics'
$csv = Join-Path $root 'known.csv'
$lines = @('EVENTS,GameThreadTime,FrameTime,RenderThreadTime')
1..100 | ForEach-Object { $lines += ',1,100.0,1' }          # 10 s of slow start-up
1..990 | ForEach-Object { $lines += ',1,10.0,1' }
1..10  | ForEach-Object { $lines += ',1,40.0,1' }
$lines += '[HasHeaderRowAtEnd],1'
Set-Content -Path $csv -Value $lines -Encoding ASCII
$st = Get-FrameStats (Read-CsvProfile $csv 10) 60
Assert ($st.frames -eq 1000) "start-up frames are left out (kept $($st.frames))"
Assert ([math]::Abs($st.average_fps - 97.1) -lt 0.2) "average fps ($($st.average_fps))"
Assert ($st.one_percent_low -eq 25) "1 percent low ($($st.one_percent_low))"
Assert ($st.worst_frame_ms -eq 40) "worst frame ($($st.worst_frame_ms))"

# the same frames with the header written last, as Unreal does when columns are added while recording
$csv2 = Join-Path $root 'header-last.csv'
$body = @($lines | Select-Object -Skip 1 | Where-Object { $_ -notmatch '^\[' })
Set-Content -Path $csv2 -Value (@($body) + @('EVENTS,GameThreadTime,FrameTime,RenderThreadTime', '[HasHeaderRowAtEnd],1')) -Encoding ASCII
$st2 = Get-FrameStats (Read-CsvProfile $csv2 10) 60
Assert ($st2 -and $st2.frames -eq 1000 -and $st2.worst_frame_ms -eq 40) "a recording with its header at the end reads the same (kept $($st2.frames))"
Assert ((Get-EditorLock) -notmatch '^unknown') "the Editor lock line in docs\TASKS.md is found ($(Get-EditorLock))"

# ---- the stand-in game: a real window program
$game = Join-Path $root 'FakeGame.exe'
Add-Type -OutputAssembly $game -OutputType WindowsApplication -ReferencedAssemblies System.Windows.Forms, System.Drawing -TypeDefinition @'
using System; using System.IO; using System.Text; using System.Windows.Forms;
public static class FakeGame {
    [STAThread] public static void Main(string[] args) {
        int frames = 0;
        foreach (string a in args) if (a.StartsWith("-csvCaptureFrames=")) frames = int.Parse(a.Substring(18));
        if (frames > 0) {
            string dir = Path.Combine(Path.Combine(Path.Combine(Path.Combine(AppDomain.CurrentDomain.BaseDirectory, "Nocturne"), "Saved"), "Profiling"), "CSV");
            Directory.CreateDirectory(dir);
            StringBuilder sb = new StringBuilder("EVENTS,GameThreadTime,FrameTime\n");
            for (int i = 0; i < frames; i++) sb.Append(i < 290 ? ",1,50.0\n" : ",1,8.0\n");
            File.WriteAllText(Path.Combine(dir, "Profile(stand-in).csv"), sb.ToString());
        }
        Form f = new Form(); f.Text = "Nocturne (stand-in)"; f.Width = 640; f.Height = 360;
        Application.Run(f);
    }
}
'@

# ---- the stand-in engine and project
$engine = Join-Path $root 'UE_fake'
$bat = Join-Path $engine 'Engine\Build\BatchFiles'
New-Item -ItemType Directory -Force -Path $bat | Out-Null
Set-Content -Path (Join-Path $bat 'RunUAT.bat') -Encoding ASCII -Value @'
@echo off
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0fake_uat.ps1" %*
exit /b %ERRORLEVEL%
'@
Set-Content -Path (Join-Path $bat 'fake_uat.ps1') -Encoding ASCII -Value @'
$line = $args -join ' '
Write-Host "Stand-in RunUAT: $line"
$conf = ''; if ($line -match '-clientconfig=(\w+)') { $conf = $Matches[1] }
$dir = ''
foreach ($a in $args) { if ("$a" -match '^-archivedirectory=(.+)$') { $dir = $Matches[1].Trim('"') } }
foreach ($need in @('BuildCookRun', '-platform=Win64', '-cook', '-stage', '-pak', '-archive', '-nocompileeditor', '-installed')) {
    if ($line -notmatch [regex]::Escape($need)) { Write-Host "ERROR: missing switch $need"; exit 5 }
}
Write-Host 'Using Visual Studio 2022 14.38.33130 toolchain (C:\Program Files\Microsoft Visual Studio\2022\BuildTools\VC\Tools\MSVC\14.38.33130) and Windows 10.0.22621.0 SDK (C:\Program Files (x86)\Windows Kits\10).'
if ($env:FAKE_UAT_SDK -eq '1') { Write-Host 'ERROR: Windows SDK must be installed in order to build this target.'; Write-Host 'AutomationTool exiting with ExitCode=6 (Error_UnknownBuildFailure)'; exit 6 }
if ($env:FAKE_UAT_FAIL -eq $conf) { Write-Host 'LogCook: Error: stand-in cook failure'; Write-Host 'AutomationTool exiting with ExitCode=25 (Error_UnknownCookFailure)'; exit 25 }
if (-not $dir) { Write-Host 'ERROR: no archive directory'; exit 5 }
New-Item -ItemType Directory -Force -Path (Join-Path $dir 'Windows') | Out-Null
Copy-Item $env:FAKE_GAME_EXE (Join-Path $dir 'Windows\Nocturne.exe') -Force
Write-Host 'BUILD SUCCESSFUL'
exit 0
'@
$projectDir = Join-Path $root 'Unreal Projects\Nocturne'
New-Item -ItemType Directory -Force -Path $projectDir | Out-Null
Set-Content -Path (Join-Path $projectDir 'Nocturne.uproject') -Value '{"FileVersion": 3, "EngineAssociation": "5.9"}' -Encoding ASCII

$realEngine = ''; try { $realEngine = Find-UnrealEngine (Get-NocturneConfig) } catch { }
$env:FAKE_GAME_EXE = $game
$env:NOCTURNE_ENGINE = $engine
$env:NOCTURNE_UPROJECT = Join-Path $projectDir 'Nocturne.uproject'
$env:NOCTURNE_ARCHIVE_DIR = Join-Path $root 'builds'
$env:NOCTURNE_SMOKE_SECONDS = '8'
$nightly = Join-Path $repo 'tools\nightly.ps1'
# The Python to use, found before the stand-in engine replaces the real one in the settings.
if (-not $Python) {
    $found = Find-Python $realEngine
    if ($found) { if ($found.Count -gt 1) { $Python = (& $found[0] $found[1] -c "import sys; print(sys.executable)") } else { $Python = $found[0] } }
}
else {
    # -Python may be a path or a command name; it must exist and be 3.10 or newer.
    $given = $Python
    $cmd = Get-Command $given -ErrorAction SilentlyContinue
    if (-not $cmd) { Write-Host "FAIL  -Python '$given' is not a program this PC can find."; exit 1 }
    $Python = $cmd.Source
    $v = ''; try { $v = "$(& $Python -c "import sys; print('%d.%d' % sys.version_info[:2])" 2>$null)".Trim() } catch { }
    $ok = $false; if ($v -match '^3\.(\d+)$') { $ok = ([int]$Matches[1] -ge 10) }
    if (-not $ok) { Write-Host "FAIL  -Python '$Python' is Python '$v'; the dry run needs 3.10 or newer."; exit 1 }
}
if (-not $Python -or -not (Test-Path $Python)) { Write-Host 'FAIL  No Python 3.10 or newer was found for the dry run (PATH, the py launcher, Unreal Engine). Pass one with -Python C:\path\python.exe'; exit 1 }
$env:NOCTURNE_PYTHON = $python        # the scripts under test use the same one (see Find-Python)
Write-Host "Python for the dry run: $python"

function Get-FreePort {
    $l = New-Object System.Net.Sockets.TcpListener([System.Net.IPAddress]::Loopback, 0)
    $l.Start(); $p = $l.LocalEndpoint.Port; $l.Stop()
    return $p
}
function Wait-Port([int]$Port, [int]$Seconds = 20) {
    $until = (Get-Date).AddSeconds($Seconds)
    while ((Get-Date) -lt $until) {
        $c = New-Object System.Net.Sockets.TcpClient
        try { $c.Connect('127.0.0.1', $Port); $c.Close(); return $true } catch { Start-Sleep -Milliseconds 300 } finally { $c.Close() }
    }
    return $false
}

function Start-FakeEditor([int]$Port, [string]$FailTest, [switch]$NoOutFile) {
    $a = @('"' + (Join-Path $repo 'tests\ci\fake_unreal_mcp.py') + '"', '--port', $Port)
    if ($FailTest) { $a += @('--fail-test', $FailTest) }
    if ($NoOutFile) { $a += '--no-out-file' }
    $p = Start-Process -FilePath $python -ArgumentList $a -PassThru -WindowStyle Hidden
    if (-not (Wait-Port $Port)) { Write-Host "  FAIL  the stand-in editor did not start on port $Port"; $script:failures++ }
    return $p
}
function Run-Nightly([string]$Name, [string[]]$Switches) {
    $env:NOCTURNE_REPORTS_DIR = Join-Path $root "reports-$Name"
    Write-Host ''
    Write-Host "Scenario: $Name"
    & powershell -NoProfile -ExecutionPolicy Bypass -File $nightly @Switches | ForEach-Object { Write-Host "    $_" }
    $code = $LASTEXITCODE
    $latest = Join-Path $env:NOCTURNE_REPORTS_DIR 'latest.md'
    $text = ''; if (Test-Path $latest) { $text = [System.IO.File]::ReadAllText($latest) }
    return @{ code = $code; report = $text; dir = $env:NOCTURNE_REPORTS_DIR }
}

# ---- scenario 1: everything works
$port = Get-FreePort
$editor = Start-FakeEditor $port ''
$env:NOCTURNE_MCP_URL = "http://127.0.0.1:$port/mcp"
$env:FAKE_UAT_FAIL = ''
try { $a = Run-Nightly 'all-good' @('-NoLaunchEditor', '-Force') } finally { Stop-Process -Id $editor.Id -Force -ErrorAction SilentlyContinue }
Assert ($a.code -eq 0) "exit code 0 (got $($a.code))"
Assert ($a.report -match 'PASS, with problems already known') 'verdict names the known problem'
Assert ($a.report -match '\| Python tests \| pass \|') 'Python tests ran and passed'
Assert ($a.report -match 'Known failure in .*Closing the examine view works') 'the known evidence failure is listed, not hidden'
Assert ($a.report -match 'fly-through\) \| pass \| average 118(\.0)? fps') 'the fly-through numbers are in the report'
Assert ($a.report -match '\| Windows Shipping build \| pass \|') 'the Shipping build is reported'
Assert ($a.report -match '\| Conversation helper in the Shipping build \| pass \| Helper bundled') 'the conversation helper was put beside the Shipping game'
Assert ($a.report -match '\| Packaged game starts and stays up \| pass \|') 'the packaged game started and was closed'
Assert ($a.report -match 'fps in the packaged game \| pass \| average 125 fps') 'the packaged frame rate leaves out start-up (125 fps)'
Assert ($a.report -match '!\[screenshots/rooms/01-parlor-wide.png\]') 'room screenshots are linked'
Assert (@(Get-Process -Name Nocturne -ErrorAction SilentlyContinue).Count -eq 0) 'no stand-in game was left running'
$one = Get-ChildItem -Path $a.dir -Directory | Select-Object -First 1
Assert (Test-Path (Join-Path $one.FullName 'packaged-shipping.png')) "a picture of the game's window was saved"
Write-Host ''; Write-Host '----- report of scenario 1 -----'; Write-Host $a.report; Write-Host '----- end -----'
if ($env:GITHUB_STEP_SUMMARY) { Add-Content -Path $env:GITHUB_STEP_SUMMARY -Value "## Dry run of the nightly script (stand-in engine)`n`n$($a.report)" }

# ---- scenario 2: the Shipping build fails and the fly-through is slow
$port = Get-FreePort
$editor = Start-FakeEditor $port 'flythrough'
$env:NOCTURNE_MCP_URL = "http://127.0.0.1:$port/mcp"
$env:FAKE_UAT_FAIL = 'Shipping'
try { $b = Run-Nightly 'build-fails' @('-NoLaunchEditor', '-Force', '-SkipPython') } finally { Stop-Process -Id $editor.Id -Force -ErrorAction SilentlyContinue }
Assert ($b.code -eq 1) "exit code 1 (got $($b.code))"
Assert ($b.report -match '\*\*FAIL: ') 'verdict is FAIL'
Assert ($b.report -match 'Windows Shipping build \| \*\*FAIL\*\*') 'the failed build is reported'
Assert ($b.report -match 'stand-in cook failure') "the build log's error line is quoted"
Assert ($b.report -notmatch 'needs Visual Studio Build Tools') 'an ordinary cook failure is not blamed on missing build tools'
Assert ($b.report -match 'fps in the editor \(fly-through\) \| \*\*FAIL\*\* \| average 41(\.0)? fps') 'the slow fly-through fails'
Assert ($b.report -match 'Packaged game starts and stays up \| \*\*not run\*\*') 'the Shipping build failed, so the start-up check says not run'
Assert (-not (Test-Path (Join-Path $env:NOCTURNE_ARCHIVE_DIR 'Windows-Shipping\Windows\Nocturne.exe'))) "the first scenario's Shipping build was not left behind to be tested as tonight's"
Assert ($b.report -match '\| Python tests \| skipped \|') 'a switched-off part says skipped'

# ---- the packaging script alone: Unreal wants to compile and the PC cannot; an earlier run left files behind
$intSrc = Join-Path $projectDir 'Intermediate\Source'
New-Item -ItemType Directory -Force -Path $intSrc | Out-Null
Set-Content -Path (Join-Path $intSrc 'Nocturne.Target.cs') -Value '// left by a failed run' -Encoding ASCII
Set-Content -Path (Join-Path $intSrc 'NocturneEditor.Target.cs') -Value '// left by a failed run' -Encoding ASCII
Set-Content -Path (Join-Path $intSrc 'keep.txt') -Value 'not ours to delete' -Encoding ASCII
$env:FAKE_UAT_SDK = '1'
$sdkOut = Join-Path $root 'sdk-missing'
& powershell -NoProfile -ExecutionPolicy Bypass -File (Join-Path $repo 'tools\build\package.ps1') -Configuration Development -OutDir $sdkOut | ForEach-Object { Write-Host "    $_" }
$sdkCode = $LASTEXITCODE
$env:FAKE_UAT_SDK = ''
$sdkRes = Get-Content (Join-Path $sdkOut 'package-result-Development.json') -Raw | ConvertFrom-Json
Assert ($sdkCode -eq 1) "packaging without build tools ends with exit code 1 (got $sdkCode)"
Assert (@($sdkRes.errors)[0] -match 'needs Visual Studio Build Tools 2022 .* and Windows SDK 10\.0\.22621\.0') 'the first error says in plain words what is needed'
Assert (@($sdkRes.errors)[0] -match 'Windows SDK must be installed') "it quotes Unreal's own line"
Assert (@(Get-ChildItem -Path $intSrc -Filter '*.Target.cs').Count -eq 0) 'target files left by an earlier run were removed first'
Assert (Test-Path (Join-Path $intSrc 'keep.txt')) 'nothing else in that folder was touched'
Assert ((@($sdkRes.warnings) -join ' ') -match 'Removed 2 generated target file') 'the report says they were removed'

# ---- scenario 3: no editor answering, quick run
$env:NOCTURNE_MCP_URL = "http://127.0.0.1:$(Get-FreePort)/mcp"        # free, and nobody listening
$env:FAKE_UAT_FAIL = ''
$c = Run-Nightly 'no-editor' @('-NoLaunchEditor', '-Force', '-Quick', '-SkipPython')
Assert ($c.code -eq 2) "exit code 2 (got $($c.code))"
Assert ($c.report -match 'INCOMPLETE') 'verdict is INCOMPLETE'
Assert ($c.report -match 'The Nocturne editor is not answering') 'the report says the editor was not answering'

# ---- scenario 4: another project's editor is on the port
$port = Get-FreePort
$editor = Start-Process -FilePath $python -ArgumentList @('"' + (Join-Path $repo 'tests\ci\fake_unreal_mcp.py') + '"', '--port', $port, '--project', 'SomethingElse') -PassThru -WindowStyle Hidden
[void](Wait-Port $port)
$env:NOCTURNE_MCP_URL = "http://127.0.0.1:$port/mcp"
try { $d = Run-Nightly 'wrong-project' @('-NoLaunchEditor', '-Force', '-Quick', '-SkipPython') } finally { Stop-Process -Id $editor.Id -Force -ErrorAction SilentlyContinue }
Assert ($d.code -eq 2) "exit code 2 (got $($d.code))"
Assert ($d.report -match "serving project 'SomethingElse', not Nocturne") 'an editor with another project open is refused'

# ---- the in-editor tests when no result file is left: the result is only in what the editor's tool returns
# (on the PC every test said "No result came back" although each had returned its checks in returnValue)
function Run-EditorTests([string]$Name, [string]$FailTest) {
    $port = Get-FreePort
    $editor = Start-FakeEditor $port $FailTest -NoOutFile
    $env:NOCTURNE_MCP_URL = "http://127.0.0.1:$port/mcp"
    $dir = Join-Path $root "reports-$Name"
    Write-Host ''; Write-Host "Scenario: $Name"
    try { & powershell -NoProfile -ExecutionPolicy Bypass -File (Join-Path $repo 'tools\build\editor_tests.ps1') -Force -NoShots -OutDir $dir | ForEach-Object { Write-Host "    $_" }; $code = $LASTEXITCODE }
    finally { Stop-Process -Id $editor.Id -Force -ErrorAction SilentlyContinue }
    $res = $null; $file = Join-Path $dir 'editor-results.json'
    if (Test-Path $file) { $res = [System.IO.File]::ReadAllText($file) | ConvertFrom-Json }
    return @{ code = $code; res = $res; dir = $dir }
}
$g = Run-EditorTests 'returned-only' ''
Assert ($g.code -eq 0) "exit code 0 when the results come back only as the tool's answer (got $($g.code))"
Assert ($g.res -and @($g.res.tests).Count -gt 3) 'every listed test was run'
Assert ($g.res -and @($g.res.tests | Where-Object { $_.status -eq 'error' -or $_.error }).Count -eq 0) 'no test says "No result came back"'
Assert ($g.res -and @($g.res.tests | Where-Object { $_.total -lt 1 }).Count -eq 0) 'every test has its checks counted'
Assert ($g.res -and @($g.res.tests | Where-Object { $_.id -eq 'evidence' -and $_.status -eq 'known' }).Count -eq 1) 'a known failure is still told apart'
Assert ($g.res -and @($g.res.tests | Where-Object { $_.id -eq 'flythrough' -and $_.fps.average -gt 100 }).Count -eq 1) 'the frame rate is read from the returned result'
Assert (Test-Path (Join-Path $g.dir 'test-play.json')) 'the returned result is kept as the test file the reports read'
$h = Run-EditorTests 'returned-only-fail' 'play'
Assert ($h.code -eq 1) "exit code 1 when a returned result holds a failed check (got $($h.code))"
Assert ($h.res -and @($h.res.tests | Where-Object { $_.status -eq 'fail' -and @($_.new_failures).Count -eq 1 }).Count -ge 1) 'the failed check is named, not lost'
$i = Run-EditorTests 'returned-nothing' 'hang-play'
Assert ($i.code -eq 1) "exit code 1 when a test returns nothing (got $($i.code))"
Assert ($i.res -and @($i.res.tests | Where-Object { $_.error -match 'No result came back' }).Count -ge 1) 'a test that really returned nothing still says so'

# ---- the profiling run: every room view under every preset
function Run-Perf([string]$Name, [int]$Port, [string]$FailTest) {
    $editor = Start-FakeEditor $Port $FailTest
    $env:NOCTURNE_MCP_URL = "http://127.0.0.1:$Port/mcp"
    $env:NOCTURNE_REPORTS_DIR = Join-Path $root "reports-$Name\nightly"
    Write-Host ''; Write-Host "Scenario: $Name"
    try { & powershell -NoProfile -ExecutionPolicy Bypass -File (Join-Path $repo 'tools\build\perf_profile.ps1') -Force | ForEach-Object { Write-Host "    $_" }; $code = $LASTEXITCODE }
    finally { Stop-Process -Id $editor.Id -Force -ErrorAction SilentlyContinue }
    $latest = Join-Path $root "reports-$Name\perf\latest.md"
    $text = ''; if (Test-Path $latest) { $text = [System.IO.File]::ReadAllText($latest) }
    return @{ code = $code; report = $text }
}
$e = Run-Perf 'perf-good' (Get-FreePort) ''
Assert ($e.code -eq 0) "exit code 0 (got $($e.code))"
Assert ($e.report -match '\*\*PASS\.\*\* The Quality preset holds an average of 60 fps in 7 of 8 views; 1 not built') 'the required preset passes, and the room that is not built is counted out, not counted as a pass'
Assert ($e.report -match 'Not built in this level, so not measured: study') 'the unbuilt room is named'
Assert ($e.report -match '\| lemon walk \| down the walk from its head \| 135(\.0)? \| 115(\.0)? \| 85(\.0)? \| \*\*47(\.0)?\*\* \|') 'one row per view, one column per preset, slow cells in bold'
Assert ($e.report -match '\| Cinematic \| 49[.,]0 \|') 'the cost of each preset is averaged over the views'
Write-Host ''; Write-Host '----- profile report -----'; Write-Host $e.report; Write-Host '----- end -----'
$f = Run-Perf 'perf-slow' (Get-FreePort) 'perf-rooms'
Assert ($f.code -eq 1) "exit code 1 when the required preset is slow somewhere (got $($f.code))"
Assert ($f.report -match '\*\*FAIL\.\*\* The Quality preset is under 60 fps in 2 of 7 views') 'the report counts the slow views'
$env:NOCTURNE_MCP_URL = "http://127.0.0.1:$(Get-FreePort)/mcp"        # free, and nobody listening
$env:NOCTURNE_REPORTS_DIR = Join-Path $root 'reports-perf-none\nightly'
& powershell -NoProfile -ExecutionPolicy Bypass -File (Join-Path $repo 'tools\build\perf_profile.ps1') -Force | Out-Null
Assert ($LASTEXITCODE -eq 2) "exit code 2 when no editor answers (got $LASTEXITCODE)"
Assert ([System.IO.File]::ReadAllText((Join-Path $root 'reports-perf-none\perf\latest.md')) -match 'NOT RUN') 'and the report says NOT RUN'

Write-Host ''
if ($script:failures -gt 0) { Write-Host "$($script:failures) check(s) failed."; exit 1 }
Write-Host 'All dry-run checks passed.'
exit 0
