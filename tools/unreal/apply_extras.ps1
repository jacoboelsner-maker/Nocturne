# Settings that act (volumes, mouse and stick speed, invert look), the silence ending at six o'clock, and Arturo's
# toast as captions. Run from the repo root with the Nocturne editor open:   .\tools\unreal\apply_extras.ps1
# -GraphsOnly skips the variables and the sound mix.
param([switch]$GraphsOnly)
$repo = Split-Path (Split-Path $PSScriptRoot)
. (Join-Path $repo 'tools\mcp.ps1'); Connect-UnrealMcp | Out-Null
function Tool($ts,$tool,$a){ for($i=0;$i -lt 20;$i++){ $r = try { Invoke-UnrealTool -Toolset $ts -Tool "$ts.$tool" -Arguments $a } catch { "$_" }; if("$r" -match 'slow task'){ Start-Sleep 8 } else { return "$r" } }; return 'TOOL ERROR: the editor stayed busy' }
function Cut($s,$n){ if($s.Length -gt $n){ $s.Substring(0,$n) } else { $s } }
$B = 'BlueprintToolsets.BlueprintToolset'
$DET = '/Game/Nocturne/Blueprints/BP_Detective'; $UI = '/Game/Nocturne/UI/'
if(-not $GraphsOnly){
  "$(Invoke-UnrealPython -Code ([IO.File]::ReadAllText((Join-Path $PSScriptRoot 'make_settings_mix.py'))))"
  foreach($v in @(@('LookMouse','Float'),@('LookStick','Float'),@('bInvertLook','Boolean'),@('OpeningRequest','Object Object Reference'),@('OpeningLines','String'),@('OpeningAt','Integer'),@('SubSize','String'),@('SubBack','String'))){
    ('BP_Detective.' + $v[0] + ': ' + (Tool $B 'AddVariable' @{ blueprint=@{ refPath = ($DET + '.BP_Detective') }; variableName=$v[0]; typeName=$v[1] })) } }
$order = @(
  @('ui\graphs\wbp_interview_look.dsl',($UI + 'WBP_Interview')), @('ui\graphs\wbp_settings.dsl',($UI + 'WBP_Settings')),
  @('wbp_notebook.dsl',($UI + 'WBP_Notebook')), @('ui\graphs\wbp_notebook_ui.dsl',($UI + 'WBP_Notebook')),
  @('ui\graphs\wbp_accusation.dsl',($UI + 'WBP_Accusation')),
  @('ui\graphs\bp_detective_ui.dsl',$DET), @('bp_detective_input.dsl',$DET), @('first_night\bp_detective_walk.dsl',$DET),
  @('ui\graphs\wbp_title.dsl',($UI + 'WBP_Title')))
foreach($o in $order){
  $dsl = [IO.File]::ReadAllText((Join-Path $PSScriptRoot $o[0])) -replace "`r",""
  $r = Tool 'BlueprintToolsets.BlueprintDslToolset' 'Write' @{ assetPath=$o[1]; scope=''; dsl=$dsl }
  $c = Tool $B 'CompileBlueprint' @{ blueprint=@{ refPath = ($o[1] + '.' + $o[1].Split('/')[-1]) } }
  $w = 'ok'; if($r -match 'TOOL ERROR'){ $w = Cut $r 1500 }
  ('--- ' + $o[0] + ': write ' + $w + ' | compile ' + (Cut $c 600)) }
