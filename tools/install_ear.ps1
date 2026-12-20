# Puts the speech recogniser for spoken questions into ear_models\ in this repo (docs\SPEAKING.md), with the
# Python that ships inside Unreal Engine: the same one tools\start_brain.ps1 runs the helper with.
# Nothing is installed into Windows. About 210 MB is fetched; 190 MB stays on disk. -Check only reports.
param([switch]$Check)
$repo = Split-Path -Parent $PSScriptRoot
. (Join-Path $PSScriptRoot 'build\common.ps1')
$engine = Find-UnrealEngine (Get-NocturneConfig)
$py = Get-ChildItem (Join-Path $engine 'Engine\Binaries\ThirdParty\Python3') -Recurse -Filter python.exe | Select-Object -First 1 -ExpandProperty FullName
if (-not $py) { throw 'No Python found inside the Unreal Engine folder.' }
$a = @('-m','tools.suspect_ear.install')
if ($Check) { $a += '--check' }
Push-Location $repo
try { & $py @a; $code = $LASTEXITCODE } finally { Pop-Location }
if ($code -ne 0) { throw "The speech recogniser is not ready (exit code $code). See the lines above." }
'The speech recogniser is ready. Restart the helper (tools\start_brain.ps1) so it loads.'
