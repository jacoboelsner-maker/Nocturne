# Starts the suspect brain (tools/suspect_brain) on this PC with the Python that ships inside Unreal Engine.
# Nothing is installed. -Provider player (default) uses the key the player saved, or with none the free AI on
# this PC (Ollama must be running with gemma4:12b pulled; the model starts loading at once). mock needs neither.
# -Stub: M4 only, off by default. Items every new game starts holding until the study and Nico exist
# (PLAN.md M4), e.g. -Stub 'T1,C07,C09'. Must not ship.
param([string]$Provider = 'player', [int]$Port = 8765, [string]$Stub = '', [switch]$Test)
$repo = Split-Path -Parent $PSScriptRoot
# -Test: answer /give (the automated tests use it to set a notebook up).
. (Join-Path $PSScriptRoot 'build\common.ps1')
$engine = Find-UnrealEngine (Get-NocturneConfig)
$py = Get-ChildItem (Join-Path $engine 'Engine\Binaries\ThirdParty\Python3') -Recurse -Filter python.exe | Select-Object -First 1 -ExpandProperty FullName
if (-not $py) { throw 'No Python found inside the Unreal Engine folder.' }
if ((Test-NetConnection 127.0.0.1 -Port $Port -WarningAction SilentlyContinue).TcpTestSucceeded) {
    $held = try { (Invoke-WebRequest -UseBasicParsing -Uri "http://127.0.0.1:$Port/bp/who").Content } catch { 'unknown' }
    if ($held -ne $Provider) { throw "Port $Port is held by a brain on provider '$held', not '$Provider'. Stop that one first." }
    "Already running on port $Port (provider $held)"; return
}
$a = @('-m','tools.suspect_brain.server','--provider',$Provider,'--port',$Port)
if ($Stub) { $a += @('--stub',$Stub) }
if ($Test) { $a += '--test' }
$p = Start-Process -FilePath $py -ArgumentList $a -WorkingDirectory $repo -PassThru -WindowStyle Hidden
"Suspect brain started (process $($p.Id), provider $Provider, port $Port, stub '$Stub')"