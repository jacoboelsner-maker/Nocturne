# Key remapping in the editor (D60, docs/KEYS.md section 3). NOT yet run on the PC.
# Run from the repo root with only the Nocturne editor open, after `python tools\unreal\ui\layout.py`:
#     .\tools\unreal\keys\apply_keys.ps1
# Steps, each reported on its own line; a step that is refused does not stop the ones after it unless they need it.
#   1. setup_keys.py         user settings on, IA_Notebook/IA_Pause/IA_Talk, IMC_Nocturne, the same keys off other contexts
#   2. add_key_pickers.py    the Change button on every row of the Settings screen's Keys list
#   3. variables             WBP_Settings: KeyRequest, PendingKey, PendingAction
#   4. graphs                controller (IMC_Nocturne + user settings), BP_Detective's keys, BP_Suspect's talk key, WBP_Settings
#      The two Blueprint files end with tombstones that delete the key events they replace: Key|Tab and Key|P on
#      BP_Detective, Key|SpaceBar on BP_Suspect (a tombstone for an entry already gone only warns).
# -GraphsOnly runs only step 4 (after a graph was fixed by hand).
param([switch]$GraphsOnly)
$repo = Split-Path (Split-Path (Split-Path $PSScriptRoot))
. (Join-Path $repo 'tools\mcp.ps1'); Connect-UnrealMcp | Out-Null
function Tool($ts,$tool,$a){ for($i=0;$i -lt 20;$i++){ $r = try { Invoke-UnrealTool -Toolset $ts -Tool "$ts.$tool" -Arguments $a } catch { "$_" }; if("$r" -match 'slow task'){ Start-Sleep 8 } else { return "$r" } }; return "$r" }
function Py($file){ for($i=0;$i -lt 20;$i++){ $r = try { Invoke-UnrealPython -Code ([IO.File]::ReadAllText((Join-Path $PSScriptRoot $file))) } catch { "$_" }; if("$r" -match 'slow task'){ Start-Sleep 8 } else { return "$r" } }; return "$r" }
function Cut($s,$n){ if($s.Length -gt $n){ $s.Substring(0,$n) } else { $s } }
$B = 'BlueprintToolsets.BlueprintToolset'
$D = 'BlueprintToolsets.BlueprintDslToolset'
$DET = '/Game/Nocturne/Blueprints/BP_Detective'
$SUS = '/Game/Nocturne/Blueprints/BP_Suspect'
$PC  = '/Game/Nocturne/Blueprints/BP_NocturnePlayerController'
$SET = '/Game/Nocturne/UI/WBP_Settings'
function Ref($p){ @{ refPath = ($p + '.' + $p.Split('/')[-1]) } }
function Write-Dsl($file, $asset){
  $dsl = [IO.File]::ReadAllText($file) -replace "`r",""
  $r = Tool $D 'Write' @{ assetPath=$asset; scope=''; dsl=$dsl }
  $c = Tool $B 'CompileBlueprint' @{ blueprint=(Ref $asset) }
  $w = 'ok'; if($r -match 'TOOL ERROR'){ $w = Cut $r 1200 }
  ('--- ' + (Split-Path $file -Leaf) + ' onto ' + $asset.Split('/')[-1] + ': write ' + $w + ' | compile ' + (Cut $c 400)) }

if(-not $GraphsOnly){
  '--- 1. setup_keys.py: ' + (Cut (Py 'setup_keys.py') 4000)
  '--- 2. add_key_pickers.py: ' + (Cut (Py 'add_key_pickers.py') 3000)
  # 3. The HTTP request class is not a Blueprint type, so a plain object variable holds it (as apply_graphs.ps1 does).
  foreach($v in @(@('KeyRequest','Object Object Reference'),@('PendingKey','Key Structure'),@('PendingAction','String'))){
    Tool $B 'RemoveVariable' @{ blueprint=(Ref $SET); variableName=$v[0] } | Out-Null
    ('--- 3. WBP_Settings.' + $v[0] + ': ' + (Cut (Tool $B 'AddVariable' @{ blueprint=(Ref $SET); variableName=$v[0]; typeName=$v[1] }) 300)) } }

# 4. Graphs, in the order they call each other.
Write-Dsl (Join-Path $repo 'tools\unreal\bp_playercontroller.dsl') $PC
Write-Dsl (Join-Path $PSScriptRoot 'bp_detective_keys.dsl') $DET
Write-Dsl (Join-Path $PSScriptRoot 'bp_suspect_keys.dsl') $SUS
Write-Dsl (Join-Path $repo 'tools\unreal\ui\graphs\wbp_settings.dsl') $SET

'Then: docs/KEYS.md section 4 (the hand test, and the editor test in tests/editor_tests.json).'
