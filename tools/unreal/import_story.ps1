# Makes the Blueprint row structs the story tables need, then runs the story import.
# tools/unreal/import_story.py lists the structs it is missing under "needs"; this creates each one
# with the editor's struct tool and runs the import again. Safe to run again.
# Run from the repo root with the Nocturne editor open:  .\tools\unreal\import_story.ps1
$repo = Split-Path (Split-Path $PSScriptRoot)
. (Join-Path $repo 'tools\mcp.ps1'); Connect-UnrealMcp | Out-Null
function Run($code,$t=500){ for($i=0;$i -lt 30;$i++){ $r = try { Invoke-UnrealPython -Code $code -TimeoutSec $t } catch { "$_" }; if("$r" -match 'slow task'){ Start-Sleep 12 } else { return $r } }; return $r }
function Tool($tool,$a){ $ts='EditorToolset.UserDefinedStructToolset'; for($i=0;$i -lt 20;$i++){ $r = try { Invoke-UnrealTool -Toolset $ts -Tool "$ts.$tool" -Arguments $a } catch { "$_" }; if("$r" -match 'slow task'){ Start-Sleep 8 } else { return "$r" } }; return "$r" }
$code = [IO.File]::ReadAllText((Join-Path $PSScriptRoot 'import_story.py'))
function Import-Story { $raw = "$(Run $code)"; try { return (($raw | ConvertFrom-Json).returnValue | ConvertFrom-Json) } catch { throw ('import_story.py did not return a result: ' + $raw) } }
$types = @{ 'String'='string'; 'Text'='text'; 'Integer'='int'; 'Boolean'='bool' }
$r = Import-Story
foreach($n in $r.needs){
  $folder = $n.struct.Substring(0, $n.struct.LastIndexOf('/')); $name = $n.struct.Substring($n.struct.LastIndexOf('/') + 1)
  $ref = @{ refPath = ($n.struct + '.' + $name) }
  if($n.why -match 'does not exist'){ $c = Tool 'Create' @{ folderPath=$folder; assetName=$name }; if($c -match 'TOOL ERROR'){ ($name + ': ' + $c); continue } }
  $have = @(((Tool 'ListVariables' @{ struct=$ref }) | ConvertFrom-Json).returnValue | ForEach-Object { $_.name })
  $want = @($n.fields | ForEach-Object { $_.name })
  foreach($f in $n.fields){ if($have -notcontains $f.name){ $a = Tool 'AddVariable' @{ struct=$ref; typeName=$types[$f.type]; spec=@{ name=$f.name } }; if($a -match 'TOOL ERROR'){ ($name + '.' + $f.name + ': ' + $a) } } }
  foreach($h in $have){ if($want -notcontains $h){ Tool 'RemoveVariable' @{ struct=$ref; variableName=$h } | Out-Null } }   # the bool every new struct starts with
  ($name + ': ' + $want.Count + ' fields') }
Run 'unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)' 300 | Out-Null
$r = Import-Story
('ok: ' + $r.ok + ', documents: ' + @($r.documents.PSObject.Properties).Count + ', tables: ' + @($r.tables.PSObject.Properties).Count + ', still needed: ' + @($r.needs).Count)
$r.tables.PSObject.Properties | ForEach-Object { ('  ' + $_.Name + ': ' + ($_.Value | ConvertTo-Json -Compress)) }
$r.errors | ForEach-Object { ('  ERROR ' + $_) }
$r.needs | ForEach-Object { ('  NEEDS ' + ($_ | ConvertTo-Json -Compress -Depth 4)) }