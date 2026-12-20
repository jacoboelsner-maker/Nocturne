# The clock of the night, editor step 2 of 2 (docs/CLOCK.md). NOT yet run on the PC.
# Adds the variables the two clock graphs need, then writes the graphs: the game mode first, because the
# detective's graph calls it. Run from the repo root with the Nocturne editor open, AFTER
# tools\unreal\ui\apply_graphs.ps1 (the detective's BeginPlay there starts the timer on AskClock):
#     .\tools\unreal\clock\apply_clock.ps1
# -GraphsOnly skips the variables (removing a variable that graphs already use breaks them).
param([switch]$GraphsOnly)
$repo = Split-Path (Split-Path (Split-Path $PSScriptRoot))
. (Join-Path $repo 'tools\mcp.ps1'); Connect-UnrealMcp | Out-Null
function Tool($ts,$tool,$a){ for($i=0;$i -lt 20;$i++){ $r = try { Invoke-UnrealTool -Toolset $ts -Tool "$ts.$tool" -Arguments $a } catch { "$_" }; if("$r" -match 'slow task'){ Start-Sleep 8 } else { return "$r" } }; return "$r" }
function Cut($s,$n){ if($s.Length -gt $n){ $s.Substring(0,$n) } else { $s } }
$B = 'BlueprintToolsets.BlueprintToolset'
$GM = '/Game/Nocturne/Blueprints/BP_NocturneGameMode'
$DET = '/Game/Nocturne/Blueprints/BP_Detective'
# If a type name is refused, add that variable by hand in the editor with the type in the comment and rerun with -GraphsOnly.
$vars = @(
  @($GM,'ChimesLeft','Integer'),                 # Integer
  @($GM,'StrikesLeft','Integer'),                # Integer
  @($GM,'SkyNight','Float'),                     # Float (double-precision), default 0
  @($GM,'Phase','String'),                       # String
  @($GM,'Room','String'),                        # String
  @($DET,'ClockRequest','Object Object Reference'),   # holds an HttpRequestProxyObject, as the other requests do
  @($DET,'bLastCall','Boolean'),                 # Boolean
  @($DET,'bNightSeen','Boolean'))                # Boolean, default false: the light of the hour (docs/NIGHT_LIGHT.md)
if(-not $GraphsOnly){
  foreach($v in $vars){ $name = $v[0].Split('/')[-1]; $ref = @{ refPath = ($v[0] + '.' + $name) }
    Tool $B 'RemoveVariable' @{ blueprint=$ref; variableName=$v[1] } | Out-Null
    ($name + '.' + $v[1] + ': ' + (Tool $B 'AddVariable' @{ blueprint=$ref; variableName=$v[1]; typeName=$v[2] })) } }
# the light and the air of the night (..\night\bp_gamemode_night.dsl) sits between the two: the detective's graph calls it
$order = @(@('bp_gamemode_clock',$GM),@('..\night\bp_gamemode_night',$GM),@('bp_detective_clock',$DET))
$failed = $false
foreach($o in $order){
  # the detective's graph calls the two before it: written over a game mode that lacks them, it would not compile and the clock would stop
  if($failed -and $o[1] -eq $DET){ '--- ' + $o[0] + ': NOT written, because a game mode graph above was refused. Fix that graph and run again with -GraphsOnly. The detective keeps the graph it had.'; continue }
  $dsl = [IO.File]::ReadAllText((Join-Path $PSScriptRoot ($o[0] + '.dsl'))) -replace "`r",""
  $r = Tool 'BlueprintToolsets.BlueprintDslToolset' 'Write' @{ assetPath=$o[1]; scope=''; dsl=$dsl }
  $c = Tool $B 'CompileBlueprint' @{ blueprint=@{ refPath = ($o[1] + '.' + $o[1].Split('/')[-1]) } }
  $w = 'ok'; if($r -match 'TOOL ERROR'){ $w = Cut $r 1000; $failed = $true }
  ('--- ' + $o[0] + ': write ' + $w + ' | compile ' + (Cut $c 400)) }
