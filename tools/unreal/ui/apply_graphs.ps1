# UI step 4: fixes the object-reference variables build_ui.py makes (UE 5.9's Python gives them the
# wrong type), then writes the graphs in the order docs/UI_SPEC.md section 9 gives.
# Run from the repo root with the Nocturne editor open:  .\tools\unreal\ui\apply_graphs.ps1
# -GraphsOnly skips the variable fix (removing a variable that graphs already use breaks them).
# Since D60 (docs/KEYS.md) bp_detective_ui and bp_suspect_ear listen to IA_Notebook, IA_Pause and IA_Talk: run
# tools/unreal/keys/setup_keys.py once before this script, or those two graphs are refused.
param([switch]$GraphsOnly, [string[]]$Only)
$repo = Split-Path (Split-Path (Split-Path $PSScriptRoot))
. (Join-Path $repo 'tools\mcp.ps1'); Connect-UnrealMcp | Out-Null
function Tool($ts,$tool,$a){ for($i=0;$i -lt 20;$i++){ $r = try { Invoke-UnrealTool -Toolset $ts -Tool "$ts.$tool" -Arguments $a } catch { "$_" }; if("$r" -match 'slow task'){ Start-Sleep 8 } else { return "$r" } }; return "$r" }
function Cut($s,$n){ if($s.Length -gt $n){ $s.Substring(0,$n) } else { $s } }
$B = 'BlueprintToolsets.BlueprintToolset'
# The HTTP request class is not a Blueprint type, so a plain object variable holds it.
$vars = @(
  @('/Game/Nocturne/UI/WBP_Title','Request','Object Object Reference'),
  @('/Game/Nocturne/UI/WBP_Accusation','Request','Object Object Reference'),
  @('/Game/Nocturne/Blueprints/BP_Detective','TitleScreen','UserWidget Object Reference'),
  @('/Game/Nocturne/Blueprints/BP_Detective','PauseScreen','UserWidget Object Reference'),
  # Added by a cloud thread for the Settings screen and the teaching lines; not yet run on the PC.
  @('/Game/Nocturne/UI/WBP_Settings','Request','Object Object Reference'),
  @('/Game/Nocturne/Blueprints/BP_Detective','SettingsRequest','Object Object Reference'),
  @('/Game/Nocturne/Blueprints/BP_Detective','HintRequest','Object Object Reference'),
  # Added by a cloud thread for the saved night (docs/release/SAVE_GAME.md); not yet run on the PC.
  @('/Game/Nocturne/UI/WBP_Title','SaveRequest','Object Object Reference'),
  @('/Game/Nocturne/Blueprints/BP_Detective','SaveRequest','Object Object Reference'),
  @('/Game/Nocturne/Blueprints/BP_Detective','ContinueRequest','Object Object Reference'),
  # Added by a cloud thread for the detective's own voice (docs/SPEAKING.md); not yet run on the PC.
  @('/Game/Nocturne/UI/WBP_MicCheck','Request','Object Object Reference'),
  @('/Game/Nocturne/UI/WBP_MicCheck','PollRequest','Object Object Reference'),
  @('/Game/Nocturne/Blueprints/BP_Detective','EarRequest','Object Object Reference'),
  @('/Game/Nocturne/Blueprints/BP_Suspect','EarRequest','Object Object Reference'),
  @('/Game/Nocturne/Blueprints/BP_Suspect','EarPollRequest','Object Object Reference'),
  @('/Game/Nocturne/Blueprints/BP_Suspect','EarKeyRequest','Object Object Reference'))
if(-not $GraphsOnly){
  foreach($v in $vars){ $name = $v[0].Split('/')[-1]; $ref = @{ refPath = ($v[0] + '.' + $name) }
    Tool $B 'RemoveVariable' @{ blueprint=$ref; variableName=$v[1] } | Out-Null
    ($name + '.' + $v[1] + ': ' + (Tool $B 'AddVariable' @{ blueprint=$ref; variableName=$v[1]; typeName=$v[2] })) } }
$G = Join-Path $PSScriptRoot 'graphs'
$order = @(@('bp_gamemode_save','/Game/Nocturne/Blueprints/BP_NocturneGameMode'),@('bp_detective_ui','/Game/Nocturne/Blueprints/BP_Detective'),@('wbp_title','/Game/Nocturne/UI/WBP_Title'),@('wbp_pause','/Game/Nocturne/UI/WBP_Pause'),@('wbp_settings','/Game/Nocturne/UI/WBP_Settings'),@('wbp_credits','/Game/Nocturne/UI/WBP_Credits'),@('wbp_keysetup_ui','/Game/Nocturne/UI/WBP_KeySetup'),@('wbp_ending','/Game/Nocturne/UI/WBP_Ending'),@('wbp_accusation','/Game/Nocturne/UI/WBP_Accusation'),@('wbp_notebook_ui','/Game/Nocturne/UI/WBP_Notebook'),@('wbp_miccheck','/Game/Nocturne/UI/WBP_MicCheck'),@('bp_suspect_ear','/Game/Nocturne/Blueprints/BP_Suspect'))
foreach($o in $order){
  if($Only -and ($Only -notcontains $o[0])){ continue }
  $dsl = [IO.File]::ReadAllText((Join-Path $G ($o[0] + '.dsl'))) -replace "`r",""
  $r = Tool 'BlueprintToolsets.BlueprintDslToolset' 'Write' @{ assetPath=$o[1]; scope=''; dsl=$dsl }
  $c = Tool $B 'CompileBlueprint' @{ blueprint=@{ refPath = ($o[1] + '.' + $o[1].Split('/')[-1]) } }
  $w = 'ok'; if($r -match 'TOOL ERROR'){ $w = Cut $r 1000 }
  ('--- ' + $o[0] + ': write ' + $w + ' | compile ' + (Cut $c 400)) }
# This script writes bp_detective_ui, whose Hint and OnHint are the older ones (the notebook's toast). The first
# night's graph replaces them and two look entries (docs/FIRST_NIGHT.md), so it is written again last, every time.
if(-not $Only){ $fn = Join-Path $repo 'tools\unreal\first_night\apply_first_night.ps1'
  if(Test-Path $fn){ '--- then the first night''s graphs (apply_first_night.ps1 -GraphsOnly):'; & $fn -GraphsOnly } }
