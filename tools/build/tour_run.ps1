# The measuring tour on the PACKAGED game (-NocturneTour: three heavy views, the lemon walk on foot, one question to
# Lucia, quit), with the frame record on. The game's test switches do nothing in a released bundle, so the bundle's
# RELEASED mark is set aside for the run and put back. The player's own save is not touched (the run has its own folder).
#   .\tools\build\tour_run.ps1          Do not run it while the Unreal editor is open.
$repo = Split-Path (Split-Path $PSScriptRoot)
$build = Join-Path $repo 'builds\Windows-Shipping'
$home2 = Join-Path $env:TEMP 'noct-appdata'
New-Item -ItemType Directory -Force (Join-Path $home2 'Nocturne') | Out-Null
Remove-Item (Join-Path $home2 'Nocturne\frames.csv'),(Join-Path $home2 'Nocturne\save.json') -ErrorAction SilentlyContinue
$mark = Join-Path $build 'Helper\app\RELEASED'; $aside = Join-Path $build 'Helper\app\RELEASED.aside'
$oldAppData = $env:APPDATA
try {
  if(Test-Path $mark){ Move-Item $mark $aside -Force }
  $env:APPDATA = $home2; $env:NOCTURNE_FRAME_LOG = '1'
  Start-Process -FilePath (Join-Path $build 'Helper\python\pythonw.exe') -ArgumentList ('"' + (Join-Path $build 'Helper\app\launch.py') + '"'),'-NocturneTour' -WorkingDirectory $build
  Start-Sleep 50
  for($i=0;$i -lt 40 -and (Get-Process Nocturne-Win64-Shipping -ErrorAction SilentlyContinue);$i++){ Start-Sleep 5 }
  if(Get-Process Nocturne-Win64-Shipping -ErrorAction SilentlyContinue){ 'the game was still running after four minutes; stopped'; Get-Process Nocturne-Win64-Shipping | Stop-Process -Force }
} finally {
  $env:APPDATA = $oldAppData; $env:NOCTURNE_FRAME_LOG = ''
  if(Test-Path $aside){ Move-Item $aside $mark -Force } }
$csv = Join-Path $home2 'Nocturne\frames.csv'
if(-not (Test-Path $csv)){ 'no frame record was written'; exit 1 }
$rows = Import-Csv $csv
('frames per second: ' + (($rows | ForEach-Object { $_.frames }) -join ' '))
('while answering: ' + (($rows | Where-Object { $_.answering -eq '1' } | ForEach-Object { $_.frames }) -join ' '))
$save = Join-Path $home2 'Nocturne\save.json'
if(Test-Path $save){ ('walk ended at: ' + ((Get-Content $save -Raw) -replace '(?s).*?"x":\s*([-\d.]+).*','$1')) }
