# The frame record (docs/release/PERF_MEASURE_ON_PC.md section 5). NOT yet run on the PC.
# Adds the variables the frame-count graph needs, then writes the graph onto the detective.
# Run from the repo root with the Nocturne editor open, AFTER tools\unreal\ui\apply_graphs.ps1 (the
# detective's BeginPlay there starts the one-second timer on SendFrames) and after the clock's graphs:
#     .\tools\unreal\perf\apply_frames.ps1
# -GraphsOnly skips the variables (removing a variable that graphs already use breaks them).
param([switch]$GraphsOnly)
$repo = Split-Path (Split-Path (Split-Path $PSScriptRoot))
. (Join-Path $repo 'tools\mcp.ps1'); Connect-UnrealMcp | Out-Null
function Tool($ts,$tool,$a){ for($i=0;$i -lt 20;$i++){ $r = try { Invoke-UnrealTool -Toolset $ts -Tool "$ts.$tool" -Arguments $a } catch { "$_" }; if("$r" -match 'slow task'){ Start-Sleep 8 } else { return "$r" } }; return "$r" }
function Cut($s,$n){ if($s.Length -gt $n){ $s.Substring(0,$n) } else { $s } }
$B = 'BlueprintToolsets.BlueprintToolset'
$DET = '/Game/Nocturne/Blueprints/BP_Detective'
# If a type name is refused, add that variable by hand in the editor with the type in the comment and rerun with -GraphsOnly.
$vars = @(,@($DET,'TourAt','Integer'))
$unused = @(
  @($DET,'FrameCount','Integer'),                # Integer
  @($DET,'FrameSlow','Integer'),                 # Integer
  @($DET,'FrameSum','Float'),                    # Float (double-precision), default 0
  @($DET,'FrameWorst','Float'),                  # Float (double-precision), default 0
  @($DET,'FramesRequest','Object Object Reference'))   # holds an HttpRequestProxyObject, as the other requests do
if(-not $GraphsOnly){
  foreach($v in $vars){ $name = $v[0].Split('/')[-1]; $ref = @{ refPath = ($v[0] + '.' + $name) }
    Tool $B 'RemoveVariable' @{ blueprint=$ref; variableName=$v[1] } | Out-Null
    ($name + '.' + $v[1] + ': ' + (Tool $B 'AddVariable' @{ blueprint=$ref; variableName=$v[1]; typeName=$v[2] })) } }
$order = @(,@('bp_detective_tour',$DET))
foreach($o in $order){
  $dsl = [IO.File]::ReadAllText((Join-Path $PSScriptRoot ($o[0] + '.dsl'))) -replace "`r",""
  $r = Tool 'BlueprintToolsets.BlueprintDslToolset' 'Write' @{ assetPath=$o[1]; scope=''; dsl=$dsl }
  $c = Tool $B 'CompileBlueprint' @{ blueprint=@{ refPath = ($o[1] + '.' + $o[1].Split('/')[-1]) } }
  $w = 'ok'; if($r -match 'TOOL ERROR'){ $w = Cut $r 1000 }
  ('--- ' + $o[0] + ': write ' + $w + ' | compile ' + (Cut $c 400)) }
