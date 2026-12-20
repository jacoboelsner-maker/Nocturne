# Plays the whole case in the open Nocturne editor (tests/m5_playthrough.py) on a clean stand-in brain.
# Run from the repo root:  .\tests\run_playthrough.ps1      The brain must have no starting items.
$repo = Split-Path $PSScriptRoot
. (Join-Path $repo 'tools\mcp.ps1'); Connect-UnrealMcp | Out-Null
function Run($code,$t=580){ for($i=0;$i -lt 30;$i++){ $r = try { Invoke-UnrealPython -Code $code -TimeoutSec $t } catch { "$_" }; if("$r" -match 'slow task'){ Start-Sleep 12 } else { return $r } }; return $r }
$out = Join-Path $repo 'checkpoints\M5'
$j = Get-Content (Join-Path $out 'route.json') -Raw | ConvertFrom-Json
$routeJson = ($j.route | ConvertTo-Json -Depth 6 -Compress)
$pre = "SHOT_DIR = r'" + (Join-Path $out 'wip') + "'`nOUT_FILE = r'" + (Join-Path $out 'test-playthrough.json') + "'`nROUTE = json.loads(r'''" + $routeJson + "''')`nCLOSING = r'''" + $j.closing + "'''`n"
$code = ([IO.File]::ReadAllText((Join-Path $PSScriptRoot 'm5_playthrough.py')) -replace "`r","")
$code = $code.Replace("import asyncio, json, time, base64, os`n", "import asyncio, json, time, base64, os`n" + $pre)
"$(Run $code)"
$r = Get-Content (Join-Path $out 'test-playthrough.json') -Raw | ConvertFrom-Json
('checks ' + @($r.checks | Where-Object { $_.ok }).Count + ' of ' + @($r.checks).Count + '; ending "' + $r.ending + '"; ' + $r.seconds + ' s; noted without an object: ' + ($r.no_object_yet -join ',') + ' ' + $r.error)
$r.checks | Where-Object { -not $_.ok } | ForEach-Object { ('   FAIL ' + $_.name + ': ' + $_.detail) }
if (-not $r.pass) { exit 1 }
