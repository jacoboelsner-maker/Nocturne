# Plays the whole case in the PACKAGED game: every Settings page from the title, begin, half the route, save,
# quit; then a second start: Continue, the rest, the accusation, the ending. Nobody can click the packaged game
# from outside, so the game is started with -NocturneCase and the helper hands it the steps
# (tools/suspect_brain/script.py; the steps are tests/make_case_script.py's). The helper refuses that in a
# released bundle, so the bundle's RELEASED mark is set aside for the run and put back afterwards.
#   .\tools\build\case_run.ps1                      the stand-in AI (the same answers every time)
#   .\tools\build\case_run.ps1 -Provider player     the AI the player would get (on this PC: the local model)
#   .\tools\build\case_run.ps1 -NoWindow            the same run with the game drawn off screen (no pictures)
# The player's own save and settings are not touched: the run has its own folder in %TEMP%.
# Do not run it while the Unreal editor is open (they share the graphics card).
param([string]$Provider = 'mock', [string]$Out = '', [int]$MinutesEach = 20, [switch]$NoWindow)
$repo = Split-Path (Split-Path $PSScriptRoot)
$build = Join-Path $repo 'builds\Windows-Shipping'
if(-not $Out){ $Out = Join-Path $repo ('reports\case-' + $Provider) }
New-Item -ItemType Directory -Force $Out | Out-Null
Get-ChildItem $Out -Filter *.png -ErrorAction SilentlyContinue | Remove-Item
$env:PYTHONUTF8 = '1'
Push-Location $repo; & (Join-Path $repo '.venv\Scripts\python.exe') -m tests.make_case_script $Out | Out-Null; Pop-Location
$home2 = Join-Path $env:TEMP 'noct-case-appdata'
Remove-Item $home2 -Recurse -Force -ErrorAction SilentlyContinue
New-Item -ItemType Directory -Force (Join-Path $home2 'Nocturne') | Out-Null
$record = Join-Path $home2 'Nocturne\case_run.tsv'
$mark = Join-Path $build 'Helper\app\RELEASED'; $aside = Join-Path $build 'Helper\app\RELEASED.aside'
Add-Type -AssemblyName System.Drawing
# -NoWindow: the game draws off screen and shows no window, so a run does not come up over whatever the PC's owner
# is doing. The steps are all still played and checked; there are no pictures, because there is no window to picture.
$gameArgs = @('-NocturneCase'); if($NoWindow){ $gameArgs += '-RenderOffScreen' }
# The picture is of the game's own window and nothing else, whatever is in front of it on the screen.
Add-Type @"
using System; using System.Runtime.InteropServices;
public static class NoctWin {
  [StructLayout(LayoutKind.Sequential)] public struct RECT { public int L, T, R, B; }
  [DllImport("user32.dll")] public static extern bool GetClientRect(IntPtr h, out RECT r);
  [DllImport("user32.dll")] public static extern bool PrintWindow(IntPtr h, IntPtr dc, uint flags);
}
"@
function Shot($name){
  $p = Get-Process Nocturne-Win64-Shipping -ErrorAction SilentlyContinue | Where-Object { $_.MainWindowHandle -ne 0 } | Select-Object -First 1
  if(-not $p){ return }
  $r = New-Object NoctWin+RECT; [NoctWin]::GetClientRect($p.MainWindowHandle, [ref]$r) | Out-Null
  if($r.R -lt 16 -or $r.B -lt 16){ return }
  $bmp = New-Object System.Drawing.Bitmap $r.R, $r.B
  $g = [System.Drawing.Graphics]::FromImage($bmp); $dc = $g.GetHdc()
  [NoctWin]::PrintWindow($p.MainWindowHandle, $dc, 3) | Out-Null       # 3: the client area, as drawn by the graphics card
  $g.ReleaseHdc($dc); $g.Dispose()
  $bmp.Save((Join-Path $Out ($name + '.png')), [System.Drawing.Imaging.ImageFormat]::Png); $bmp.Dispose() }
$oldAppData = $env:APPDATA
try {
  if(Test-Path $mark){ Move-Item $mark $aside -Force }
  $env:APPDATA = $home2
  $seen = 0
  foreach($part in 'part1','part2'){
    $env:NOCTURNE_CASE_SCRIPT = Join-Path $Out ($part + '.tsv')
    Start-Process -FilePath (Join-Path $build 'Helper\python\pythonw.exe') -ArgumentList (@(('"' + (Join-Path $build 'Helper\app\launch.py') + '"'),'--provider',$Provider) + $gameArgs) -WorkingDirectory $build
    $up = $false; $until = (Get-Date).AddMinutes($MinutesEach)
    while((Get-Date) -lt $until){
      $running = [bool](Get-Process Nocturne-Win64-Shipping -ErrorAction SilentlyContinue)
      if($running){ $up = $true } elseif($up){ break }
      if(Test-Path $record){
        $rows = @(Get-Content $record -Encoding UTF8)
        for(; $seen -lt $rows.Count; $seen++){ $f = $rows[$seen].Split("`t"); if($f[1] -eq 'SENT' -and $f[3] -eq 'shot'){ Start-Sleep -Milliseconds 700; Shot $f[4] } } }
      Start-Sleep -Milliseconds 300 }
    if(Get-Process Nocturne-Win64-Shipping -ErrorAction SilentlyContinue){ ($part + ': the game was still running after ' + $MinutesEach + ' minutes; stopped'); Get-Process Nocturne-Win64-Shipping | Stop-Process -Force }
    Start-Sleep 4 }
} finally {
  $env:APPDATA = $oldAppData; $env:NOCTURNE_CASE_SCRIPT = ''
  if(Test-Path $aside){ Move-Item $aside $mark -Force } }
Copy-Item $record (Join-Path $Out 'case_run.tsv') -Force -ErrorAction SilentlyContinue
$rows = @(Get-Content (Join-Path $Out 'case_run.tsv') -Encoding UTF8 | ForEach-Object { ,$_.Split("`t") })
$ok = @($rows | Where-Object { $_[1] -eq 'OK' }).Count; $bad = @($rows | Where-Object { $_[1] -eq 'FAIL' })
$sent = @($rows | Where-Object { $_[1] -eq 'SENT' }).Count
$want = @(Get-Content (Join-Path $Out 'part1.tsv'),(Join-Path $Out 'part2.tsv')).Count
$last = $rows[-1]
('steps handed out ' + $sent + ' of ' + $want + '; settled OK ' + $ok + ', FAIL ' + $bad.Count + '; last: ' + $last[3] + ' ' + $last[4] + ' | ' + $last[6])
$bad | ForEach-Object { ('   FAIL step ' + $_[2] + ' ' + $_[3] + ' ' + $_[4] + ' ' + $_[5] + ' | saw ' + $_[6] + ' | notebook ' + $_[7]) }
('first and last times: ' + $rows[0][0] + ' ' + $last[0] + '; pictures: ' + @(Get-ChildItem $Out -Filter *.png).Count)
if($bad.Count -or $sent -lt $want){ exit 1 }
