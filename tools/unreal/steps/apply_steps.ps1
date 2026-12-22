# Footsteps on BP_Detective (docs/NIGHT_SOUNDS.md step 5). Run from the repo root with the Nocturne editor open,
# after tools\unreal\import_audio.py has imported the FS_* sounds and tag_floors.py has marked the floors:
#     .\tools\unreal\steps\apply_steps.ps1          -GraphsOnly skips the variables
param([switch]$GraphsOnly)
$repo = Split-Path (Split-Path (Split-Path $PSScriptRoot))
. (Join-Path $repo 'tools\mcp.ps1'); Connect-UnrealMcp | Out-Null
function Tool($ts,$tool,$a){ for($i=0;$i -lt 20;$i++){ $r = try { Invoke-UnrealTool -Toolset $ts -Tool "$ts.$tool" -Arguments $a } catch { "$_" }; if("$r" -match 'slow task'){ Start-Sleep 8 } else { return "$r" } }; return "$r" }
function Cut($s,$n){ if($s.Length -gt $n){ $s.Substring(0,$n) } else { $s } }
$B = 'BlueprintToolsets.BlueprintToolset'
$DET = '/Game/Nocturne/Blueprints/BP_Detective'; $ref = @{ refPath = ($DET + '.BP_Detective') }
if(-not $GraphsOnly){
  foreach($v in @(@('StepDistance','Float'),@('StepStill','Integer'),@('StepLast','Integer'))){
    Tool $B 'RemoveVariable' @{ blueprint=$ref; variableName=$v[0] } | Out-Null
    ('BP_Detective.' + $v[0] + ': ' + (Tool $B 'AddVariable' @{ blueprint=$ref; variableName=$v[0]; typeName=$v[1] })) } }
foreach($f in @('steps\bp_detective_steps','first_night\bp_detective_walk')){
  $dsl = [IO.File]::ReadAllText((Join-Path (Split-Path $PSScriptRoot) ($f + '.dsl'))) -replace "`r",""
  $r = Tool 'BlueprintToolsets.BlueprintDslToolset' 'Write' @{ assetPath=$DET; scope=''; dsl=$dsl }
  $c = Tool $B 'CompileBlueprint' @{ blueprint=$ref }
  $w = 'ok'; if($r -match 'TOOL ERROR'){ $w = Cut $r 1500 }
  ('--- ' + $f + ': write ' + $w + ' | compile ' + (Cut $c 500)) }
