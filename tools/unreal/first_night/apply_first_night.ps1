# The first five minutes, editor step 2 of 2 (docs/FIRST_NIGHT.md section 7). NOT yet run on the PC.
# Step 1 is tools\unreal\build_ui.py with ONLY = ['WBP_Walk'], which makes the walking view.
# This adds the variables the detective's walking graph needs, then writes the two graphs: the view first, because
# the detective's graph calls it. Run from the repo root with the Nocturne editor open, AFTER
# tools\unreal\ui\apply_graphs.ps1 (which writes bp_detective_ui and wbp_title; the title's Begin calls BeginWalking)
# and after bp_detective_input.dsl is on the detective:
#     .\tools\unreal\first_night\apply_first_night.ps1
# -GraphsOnly skips the variables (removing a variable that graphs already use breaks them).
param([switch]$GraphsOnly)
$repo = Split-Path (Split-Path (Split-Path $PSScriptRoot))
. (Join-Path $repo 'tools\mcp.ps1'); Connect-UnrealMcp | Out-Null
function Tool($ts,$tool,$a){ for($i=0;$i -lt 20;$i++){ $r = try { Invoke-UnrealTool -Toolset $ts -Tool "$ts.$tool" -Arguments $a } catch { "$_" }; if("$r" -match 'slow task'){ Start-Sleep 8 } else { return "$r" } }; return "$r" }
function Cut($s,$n){ if($s.Length -gt $n){ $s.Substring(0,$n) } else { $s } }
$B = 'BlueprintToolsets.BlueprintToolset'
$DET = '/Game/Nocturne/Blueprints/BP_Detective'
$WALK = '/Game/Nocturne/UI/WBP_Walk'
# If a type name is refused, add that variable by hand in the editor with the type in the comment and rerun with -GraphsOnly.
$vars = @(
  @($DET,'WalkView','UserWidget Object Reference'),     # the walking view
  @($DET,'PromptRequest','Object Object Reference'),    # holds an HttpRequestProxyObject, as the other requests do
  @($DET,'NudgeRequest','Object Object Reference'),
  @($DET,'PromptRows','String'),                        # the helper's answer to /bp/prompts, kept whole
  @($DET,'LookTarget','String'),                        # what the Interact key would act on now; empty for nothing
  @($DET,'bPad','Boolean'),                             # the player is holding a gamepad
  @($DET,'bWasAway','Boolean'),                         # a screen was in front at the last look
  @($DET,'bNudgeDone','Boolean'),                       # an interview has been opened: nobody speaks up again
  @($DET,'LookTicks','Integer'),
  @($DET,'NudgeTicks','Integer'),                       # looks spent walking since anyone last spoke up
  @($DET,'LookDot','Float'),                            # Float (double-precision)
  @($DET,'LookEvidence','Actor Object Reference'),
  @($DET,'OpeningRequest','Object Object Reference'),
  @($DET,'OpeningLines','String'),
  @($DET,'OpeningAt','Integer'))   # Arturo's toast as captions (PlayOpening)
if(-not $GraphsOnly){
  foreach($v in $vars){ $name = $v[0].Split('/')[-1]; $ref = @{ refPath = ($v[0] + '.' + $name) }
    Tool $B 'RemoveVariable' @{ blueprint=$ref; variableName=$v[1] } | Out-Null
    ($name + '.' + $v[1] + ': ' + (Tool $B 'AddVariable' @{ blueprint=$ref; variableName=$v[1]; typeName=$v[2] })) } }
$order = @(@('..\ui\graphs\wbp_walk',$WALK),@('bp_detective_walk',$DET))
$failed = $false
foreach($o in $order){
  # the detective's graph calls the view: written over a view without its entries it would not compile
  if($failed -and $o[1] -eq $DET){ '--- ' + $o[0] + ': NOT written, because the walking view''s graph was refused. Fix that graph and run again with -GraphsOnly. The detective keeps the graph it had.'; continue }
  $dsl = [IO.File]::ReadAllText((Join-Path $PSScriptRoot ($o[0] + '.dsl'))) -replace "`r",""
  $r = Tool 'BlueprintToolsets.BlueprintDslToolset' 'Write' @{ assetPath=$o[1]; scope=''; dsl=$dsl }
  $c = Tool $B 'CompileBlueprint' @{ blueprint=@{ refPath = ($o[1] + '.' + $o[1].Split('/')[-1]) } }
  $w = 'ok'; if($r -match 'TOOL ERROR'){ $w = Cut $r 1000; $failed = $true }
  ('--- ' + $o[0] + ': write ' + $w + ' | compile ' + (Cut $c 400)) }
'Then: Play, Begin the night, walk up to Lucia. A label "E  Speak with Lucia Vale" and, once on this PC, the Inspector''s card.'
