# The talking mouth on BP_Suspect (bp_suspect_talk.dsl), then the live interview graph that calls it.
# Run from the repo root with the Nocturne editor open, after build_talk_anim.py has made AS_Talk:
#     .\tools\unreal\apply_talk.ps1
# -GraphsOnly skips the variable (removing a variable that graphs already use breaks them).
param([switch]$GraphsOnly)
$repo = Split-Path (Split-Path $PSScriptRoot)
. (Join-Path $repo 'tools\mcp.ps1'); Connect-UnrealMcp | Out-Null
function Tool($ts,$tool,$a){ for($i=0;$i -lt 20;$i++){ $r = try { Invoke-UnrealTool -Toolset $ts -Tool "$ts.$tool" -Arguments $a } catch { "$_" }; if("$r" -match 'slow task'){ Start-Sleep 8 } else { return "$r" } }; "$r" }
function Cut($s,$n){ if($s.Length -gt $n){ $s.Substring(0,$n) } else { $s } }
$B = 'BlueprintToolsets.BlueprintToolset'
$SUS = '/Game/Nocturne/Blueprints/BP_Suspect'
$ref = @{ refPath = ($SUS + '.BP_Suspect') }
if(-not $GraphsOnly){
  Tool $B 'RemoveVariable' @{ blueprint=$ref; variableName='bTalking' } | Out-Null
  ('BP_Suspect.bTalking: ' + (Tool $B 'AddVariable' @{ blueprint=$ref; variableName='bTalking'; typeName='Boolean' }))
  ('BP_Suspect.BodyAt: ' + (Tool $B 'AddVariable' @{ blueprint=$ref; variableName='BodyAt'; typeName='Float' })) }
foreach($o in @('bp_suspect_talk','bp_suspect','bp_suspect_live')){
  $dsl = [IO.File]::ReadAllText((Join-Path $PSScriptRoot ($o + '.dsl'))) -replace "`r",""
  $r = Tool 'BlueprintToolsets.BlueprintDslToolset' 'Write' @{ assetPath=$SUS; scope=''; dsl=$dsl }
  $c = Tool $B 'CompileBlueprint' @{ blueprint=$ref }
  $w = 'ok'; if($r -match 'TOOL ERROR'){ $w = Cut $r 1500 }
  ('--- ' + $o + ': write ' + $w + ' | compile ' + (Cut $c 400)) }
