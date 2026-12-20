# Checks the packaged game itself, outside the editor.
#
#   powershell -ExecutionPolicy Bypass -File tools\build\packaged_check.ps1
#
# 1. Start-up check on the Shipping build: start it the way a player would, give it time, confirm it
#    is still running and answering, take a picture of its window, look for crash reports, close it.
# 2. Frame-rate check on the Development build at 2560 x 1440 full screen (or the screen's own size
#    if smaller): Unreal's CSV profiler records every frame from start-up; the first seconds
#    (loading and settling) are left out; average, 1 percent low and worst frame are reported.
#    Unreal's ready-made Shipping program has the profiler removed, which is why the Development
#    build of the same content is the one measured.
#
# Honest limits: the camera stands at the player's start point for the whole measurement (a moving
# route inside the packaged game needs a small Blueprint in the project), and nobody plays: this
# does not prove an interview works in the packaged game.
# This script only closes the game it started itself. Writes packaged-results.json.
param(
    [string]$ShippingDir = '',
    [string]$DevelopmentDir = '',
    [string]$OutDir = '',
    [int]$SmokeSeconds = 0,       # 0: the configured value (45)
    [int]$SkipSeconds = 15,
    [int]$CaptureFrames = 12000,
    [int]$PerfTimeoutMinutes = 6,
    [switch]$SkipSmoke,
    [switch]$SkipPerf
)
$ErrorActionPreference = 'Stop'
. "$PSScriptRoot\common.ps1"
$cfg = Get-NocturneConfig
if (-not $ShippingDir)    { $ShippingDir    = Join-Path $cfg.ArchiveDir 'Windows-Shipping' }
if (-not $DevelopmentDir) { $DevelopmentDir = Join-Path $cfg.ArchiveDir 'Windows-Development' }
if (-not $OutDir)         { $OutDir = Join-Path $cfg.ReportsDir 'packaged' }
if ($SmokeSeconds -le 0)  { $SmokeSeconds = [int]$cfg.SmokeSeconds }
New-Item -ItemType Directory -Force -Path $OutDir | Out-Null

$out = [ordered]@{
    smoke = [ordered]@{ ran = $false; ok = $false; exe = ''; seconds = 0; still_running = $false; answering = $false
                        crash_reports = @(); screenshot = ''; error = 'Not run: tonight''s Shipping build failed or this part was switched off.' }
    perf  = [ordered]@{ ran = $false; ok = $false; exe = ''; width = 0; height = 0; stats = $null; csv = ''
                        skipped_seconds = $SkipSeconds; error = 'Not run: tonight''s Development build failed or this part was switched off.'; note = 'Camera at the player start, standing still.' }
}

function Find-GameExe([string]$Dir) {
    if (-not (Test-Path $Dir)) { return $null }
    return (Get-ChildItem -Path $Dir -Filter 'Nocturne.exe' -Recurse -ErrorAction SilentlyContinue | Select-Object -First 1)
}

function Get-Descendants($Root) {
    # The small Nocturne.exe at the top of a packaged build starts the real game program as a child.
    # Only processes created after the game was started count, so a reused process id can never
    # make an unrelated program look like a child.
    $since = $Root.StartTime.AddSeconds(-2)
    $all = @(Get-CimInstance Win32_Process -ErrorAction SilentlyContinue | Where-Object { $_.CreationDate -and $_.CreationDate -ge $since })
    $ids = @($Root.Id); $found = @()
    for ($depth = 0; $depth -lt 4; $depth++) {
        $next = @($all | Where-Object { $ids -contains $_.ParentProcessId -and $found -notcontains $_.ProcessId -and $_.ProcessId -ne $Root.Id } | ForEach-Object { [int]$_.ProcessId })
        if ($next.Count -eq 0) { break }
        $found += $next; $ids = $next
    }
    return $found
}

function Get-GameWindowProcess($Root) {
    foreach ($id in (@($Root.Id) + (Get-Descendants $Root))) {
        $p = Get-Process -Id $id -ErrorAction SilentlyContinue
        if ($p -and $p.MainWindowHandle -ne [IntPtr]::Zero) { return $p }
    }
    return $null
}

function Stop-Game($Root) {
    # Ask politely first (as Alt+F4 would), then stop the game this script started and the
    # children it was seen to start. Nothing else is touched.
    $children = @(Get-Descendants $Root)
    $w = Get-GameWindowProcess $Root
    if ($w) { try { [void]$w.CloseMainWindow() } catch { } }
    if (-not $Root.WaitForExit(15000)) {
        foreach ($id in $children) { Stop-Process -Id $id -Force -ErrorAction SilentlyContinue }
        Stop-Process -Id $Root.Id -Force -ErrorAction SilentlyContinue
    }
    Start-Sleep -Seconds 2
}

function Get-CrashFolders([string]$BuildDir, [datetime]$Since) {
    # BuildDir is the folder that holds Nocturne.exe; a Development build keeps its Saved folder there.
    $places = @((Join-Path $env:LOCALAPPDATA 'Nocturne\Saved\Crashes'), (Join-Path $BuildDir 'Nocturne\Saved\Crashes'))
    $hits = @()
    foreach ($pl in $places) {
        if (Test-Path $pl) {
            $hits += @(Get-ChildItem -Path $pl -Directory -ErrorAction SilentlyContinue | Where-Object { $_.LastWriteTime -ge $Since } | ForEach-Object { $_.FullName })
        }
    }
    return $hits
}

function Save-WindowPicture($Process, [string]$Path) {
    try {
        Add-Type -AssemblyName System.Drawing, System.Windows.Forms
        if (-not ('NocturneNative.Win32' -as [type])) {
            Add-Type -Namespace 'NocturneNative' -Name 'Win32' -MemberDefinition @'
[System.Runtime.InteropServices.DllImport("user32.dll")] public static extern bool GetWindowRect(System.IntPtr hWnd, out RECT rect);
[System.Runtime.InteropServices.StructLayout(System.Runtime.InteropServices.LayoutKind.Sequential)] public struct RECT { public int Left; public int Top; public int Right; public int Bottom; }
'@
        }
        $rect = New-Object 'NocturneNative.Win32+RECT'
        if (-not [NocturneNative.Win32]::GetWindowRect($Process.MainWindowHandle, [ref]$rect)) { return $false }
        $w = $rect.Right - $rect.Left; $h = $rect.Bottom - $rect.Top
        if ($w -lt 50 -or $h -lt 50) { return $false }
        $bmp = New-Object System.Drawing.Bitmap($w, $h)
        $g = [System.Drawing.Graphics]::FromImage($bmp)
        $g.CopyFromScreen($rect.Left, $rect.Top, 0, 0, (New-Object System.Drawing.Size($w, $h)))
        $bmp.Save($Path, [System.Drawing.Imaging.ImageFormat]::Png)
        $g.Dispose(); $bmp.Dispose()
        return $true
    } catch { return $false }
}

# ---- 1. Start-up check (Shipping)
if (-not $SkipSmoke) {
    $s = $out.smoke
    $exe = Find-GameExe $ShippingDir
    $s.error = ''
    if (-not $exe) { $s.error = "No packaged Shipping build in $ShippingDir. Run tools\build\package.ps1 first." }
    else {
        $s.ran = $true; $s.exe = $exe.FullName
        $started = Get-Date
        try {
            Write-Host "Starting the packaged game for $SmokeSeconds seconds..."
            $root = Start-Process -FilePath $exe.FullName -PassThru
            $deadline = $started.AddSeconds($SmokeSeconds)
            while ((Get-Date) -lt $deadline -and -not $root.HasExited) { Start-Sleep -Seconds 2 }
            $s.seconds = [math]::Round(((Get-Date) - $started).TotalSeconds, 0)
            $s.still_running = -not $root.HasExited
            if ($s.still_running) {
                $win = Get-GameWindowProcess $root
                if ($win) {
                    $win.Refresh(); $s.answering = [bool]$win.Responding
                    $pic = Join-Path $OutDir 'packaged-shipping.png'
                    if (Save-WindowPicture $win $pic) { $s.screenshot = 'packaged-shipping.png' }
                } else { $s.error = 'The game is running but has no window.' }
                Stop-Game $root
            } else { $s.error = "The game closed by itself after $($s.seconds) s (exit code $($root.ExitCode))." }
        } catch { $s.error = $_.Exception.Message }
        $s.crash_reports = @(Get-CrashFolders (Split-Path $exe.FullName -Parent) $started)
        $s.ok = ($s.still_running -and $s.answering -and $s.crash_reports.Count -eq 0)
    }
}

# ---- 2. Frame rate (Development, full screen)
if (-not $SkipPerf) {
    $p = $out.perf
    $exe = Find-GameExe $DevelopmentDir
    $p.error = ''
    if (-not $exe) { $p.error = "No packaged Development build in $DevelopmentDir. Run tools\build\package.ps1 -Configuration Development first." }
    else {
        $p.ran = $true; $p.exe = $exe.FullName
        $w = [int]$cfg.PerfWidth; $h = [int]$cfg.PerfHeight
        try {
            Add-Type -AssemblyName System.Windows.Forms
            $screen = [System.Windows.Forms.Screen]::PrimaryScreen.Bounds
            if ($screen.Width -lt $w -or $screen.Height -lt $h) {
                $p.note += " The screen is $($screen.Width) x $($screen.Height), smaller than $w x $h, so its own size was used."
                $w = $screen.Width; $h = $screen.Height
            }
        } catch { }
        $p.width = $w; $p.height = $h
        $csvDir = Join-Path (Split-Path $exe.FullName -Parent) 'Nocturne\Saved\Profiling\CSV'
        $started = Get-Date
        try {
            Write-Host "Measuring the packaged game's frame rate at $w x $h..."
            $gameArgs = "-fullscreen -ResX=$w -ResY=$h -novsync -csvCaptureFrames=$CaptureFrames"
            $root = Start-Process -FilePath $exe.FullName -ArgumentList $gameArgs -PassThru
            $deadline = $started.AddMinutes($PerfTimeoutMinutes)
            $csv = $null; $lastSize = -1; $stable = 0
            while ((Get-Date) -lt $deadline -and -not $root.HasExited) {
                Start-Sleep -Seconds 3
                if (Test-Path $csvDir) {
                    $csv = Get-ChildItem -Path $csvDir -Filter '*.csv' -ErrorAction SilentlyContinue |
                           Where-Object { $_.LastWriteTime -ge $started } | Sort-Object LastWriteTime -Descending | Select-Object -First 1
                }
                if ($csv) {
                    if ($csv.Length -gt 0 -and $csv.Length -eq $lastSize) { $stable++ } else { $stable = 0 }
                    $lastSize = $csv.Length
                    if ($stable -ge 3) { break }     # nothing written for about 9 s: the capture is finished
                }
            }
            if (-not $root.HasExited) { Stop-Game $root }
            if (-not $csv) { $p.error = "No frame recording appeared in $csvDir." }
            else {
                $copy = Join-Path $OutDir 'packaged-frames.csv'
                Copy-Item $csv.FullName $copy -Force
                $p.csv = 'packaged-frames.csv'
                $frames = Read-CsvProfile $copy $SkipSeconds
                $stats = Get-FrameStats $frames ([double]$cfg.TargetFps)
                if (-not $stats -or $stats.seconds -lt 8) { $p.error = 'Fewer than 8 seconds of frames were left after the start-up was removed.' }
                else {
                    $p.stats = $stats
                    # Half a frame per second of tolerance, for a display that holds the game at exactly 60.
                    $p.ok = ($stats.average_fps -ge ([double]$cfg.TargetFps - 0.5))
                }
            }
        } catch { $p.error = $_.Exception.Message }
        $crashes = @(Get-CrashFolders (Split-Path $exe.FullName -Parent) $started)
        if ($crashes.Count -gt 0) { $p.ok = $false; $p.error = ("Crash report: " + ($crashes -join '; ') + ' ' + $p.error).Trim() }
    }
}

Write-JsonFile $out (Join-Path $OutDir 'packaged-results.json')
$fail = (($out.smoke.ran -and -not $out.smoke.ok) -or ($out.perf.ran -and -not $out.perf.ok))
if ($fail) { exit 1 } else { exit 0 }
