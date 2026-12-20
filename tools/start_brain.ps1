# Starts the suspect brain (tools/suspect_brain) on this PC with the Python that ships inside Unreal Engine.
# Nothing is installed. -Provider player (default) uses the key the player saved; mock needs no key.
# -Stub: M4 only. Items every new game starts holding until the study and Nico exist (PLAN.md M4).
param([string]$Provider = 'player', [int]$Port = 8765, [string]$Stub = 'T1,C07,C09')
$repo = Split-Path -Parent $PSScriptRoot
$py = Get-ChildItem 'C:\Users\jacob\Epic Games\UE_5.9\Engine\Binaries\ThirdParty\Python3' -Recurse -Filter python.exe | Select-Object -First 1 -ExpandProperty FullName
if (-not $py) { throw 'No Python found inside the Unreal Engine folder.' }
if ((Test-NetConnection 127.0.0.1 -Port $Port -WarningAction SilentlyContinue).TcpTestSucceeded) { "Already running on port $Port"; return }
$p = Start-Process -FilePath $py -ArgumentList '-m','tools.suspect_brain.server','--provider',$Provider,'--port',$Port,'--stub',$Stub -WorkingDirectory $repo -PassThru -WindowStyle Hidden
"Suspect brain started (process $($p.Id), provider $Provider, port $Port)"