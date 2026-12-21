# The scripted night for the packaged game (tools/unreal/perf/bp_detective_case.dsl, tools/suspect_brain/script.py).
# Run from the repo root with the Nocturne editor open:   .\tools\unreal\perf\apply_case.ps1
# Writes the widgets' named events first (the detective's graph calls them), then the detective's.
# -GraphsOnly skips the variables (removing a variable that graphs already use breaks them).
param([switch]$GraphsOnly)
$repo = Split-Path (Split-Path (Split-Path $PSScriptRoot))
. (Join-Path $repo 'tools\mcp.ps1'); Connect-UnrealMcp | Out-Null
function Tool($ts,$tool,$a){ for($i=0;$i -lt 20;$i++){ $r = try { Invoke-UnrealTool -Toolset $ts -Tool "$ts.$tool" -Arguments $a } catch { "$_" }; if("$r" -match 'slow task'){ Start-Sleep 8 } else { return "$r" } }; return 'TOOL ERROR: the editor stayed busy' }
function Cut($s,$n){ if($s.Length -gt $n){ $s.Substring(0,$n) } else { $s } }
$B = 'BlueprintToolsets.BlueprintToolset'
$DET = '/Game/Nocturne/Blueprints/BP_Detective'
$U = Join-Path $repo 'tools\unreal'
if(-not $GraphsOnly){
  foreach($v in @(@('CaseRequest','Object Object Reference'),@('CaseSaw','String'),@('CaseHold','Boolean'))){
    ('BP_Detective.' + $v[0] + ': ' + (Tool $B 'AddVariable' @{ blueprint=@{ refPath = ($DET + '.BP_Detective') }; variableName=$v[0]; typeName=$v[1] })) } }
$order = @(
  @((Join-Path $U 'wbp_notebook.dsl'),'/Game/Nocturne/UI/WBP_Notebook'),
  @((Join-Path $U 'ui\graphs\wbp_accusation.dsl'),'/Game/Nocturne/UI/WBP_Accusation'),
  @((Join-Path $U 'ui\graphs\wbp_notebook_ui.dsl'),'/Game/Nocturne/UI/WBP_Notebook'),
  @((Join-Path $U 'perf\bp_detective_case.dsl'),$DET),
  @((Join-Path $U 'perf\bp_detective_tour.dsl'),$DET))
foreach($o in $order){
  $dsl = [IO.File]::ReadAllText($o[0]) -replace "`r",""
  $r = Tool 'BlueprintToolsets.BlueprintDslToolset' 'Write' @{ assetPath=$o[1]; scope=''; dsl=$dsl }
  $c = Tool $B 'CompileBlueprint' @{ blueprint=@{ refPath = ($o[1] + '.' + $o[1].Split('/')[-1]) } }
  $w = 'ok'; if($r -match 'TOOL ERROR'){ $w = Cut $r 1200 }
  ('--- ' + (Split-Path $o[0] -Leaf) + ': write ' + $w + ' | compile ' + (Cut $c 500)) }
