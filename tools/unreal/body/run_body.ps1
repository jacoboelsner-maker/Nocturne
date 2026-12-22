# The suspects' bodies (docs/ANIMATION.md section 6, D62). NOT yet run on the PC.
# Run from the repo root with the Nocturne editor open on Lvl_Parlor, after place_characters.py, tailor_characters.py and
# dress_characters.py, and with no game playing:
#     .\tools\unreal\body\run_body.ps1               seats Lucia and Enzo, builds the three rigs, hooks them to the figures,
#                                                    then writes the driver's graph
#     .\tools\unreal\body\run_body.ps1 -GraphsOnly   only the driver's graph again
#     .\tools\unreal\body\run_body.ps1 -Only Nico    one person's rig only
#     .\tools\unreal\body\run_body.ps1 -Undo         takes the components off (the Body plays its idle again) and stands Lucia and Enzo where they were
# Prints the build report (JSON) and one line per graph step. Paste both into docs/PROGRESS.md.
param([switch]$GraphsOnly, [switch]$Undo, [string]$Only)
$repo = Split-Path (Split-Path (Split-Path $PSScriptRoot))
. (Join-Path $repo 'tools\mcp.ps1'); Connect-UnrealMcp | Out-Null
function Tool($ts,$tool,$a){ for($i=0;$i -lt 20;$i++){ $r = try { Invoke-UnrealTool -Toolset $ts -Tool "$ts.$tool" -Arguments $a } catch { "$_" }; if("$r" -match 'slow task'){ Start-Sleep 8 } else { return "$r" } }; return "$r" }
function Cut($s,$n){ if($s.Length -gt $n){ $s.Substring(0,$n) } else { $s } }
$U = Join-Path $repo 'tools\unreal'
if(-not $GraphsOnly){
  $head = ''
  if($Undo){ $head += "UNDO = True`n" }
  if($Only){ $head += "ONLY = '$Only'`n" }
  $code = $head + (@('villa_kit.py','camera_values.py','body_values.py','body\rig_plan.py','body\build_body_rig.py') | ForEach-Object { [IO.File]::ReadAllText((Join-Path $U $_)) }) -join "`n"
  '--- build_body_rig.py:'
  Invoke-UnrealPython -Code ($code -replace "`r","") -TimeoutSec 900
  if($Undo){ return } }
$B = 'BlueprintToolsets.BlueprintToolset'
$DRV = '/Game/Nocturne/Blueprints/BPC_SuspectBody'
# If a type name is refused, add that variable by hand with the type in the comment and rerun with -GraphsOnly.
$vars = @(
  @('Rig','ControlRigComponent Object Reference'),
  @('Suspect','Actor Object Reference'),
  @('BodyMesh','SkeletalMeshComponent Object Reference'), @('FaceMesh','SkeletalMeshComponent Object Reference'),
  @('Names','String'), @('Curves','String'),
  @('Count','Integer'), @('Frames','Integer'), @('Index','Integer'),
  @('Fps','Float'), @('Started','Float'), @('AskedAt','Float'), @('LifeNow','Float'),
  @('bAsking','Boolean'), @('bMapped','Boolean'), @('bFaceFollows','Boolean'),
  @('BodyRequest','Object Object Reference'))       # holds an HttpRequestProxyObject, as the other requests do
$ref = @{ refPath = ($DRV + '.' + $DRV.Split('/')[-1]) }
if(-not $GraphsOnly){
  foreach($v in $vars){
    Tool $B 'RemoveVariable' @{ blueprint=$ref; variableName=$v[0] } | Out-Null
    ('BPC_SuspectBody.' + $v[0] + ': ' + (Tool $B 'AddVariable' @{ blueprint=$ref; variableName=$v[0]; typeName=$v[1] })) } }
$dsl = [IO.File]::ReadAllText((Join-Path $PSScriptRoot 'bpc_suspect_body.dsl')) -replace "`r",""
$r = Tool 'BlueprintToolsets.BlueprintDslToolset' 'Write' @{ assetPath=$DRV; scope=''; dsl=$dsl }
$c = Tool $B 'CompileBlueprint' @{ blueprint=$ref }
$w = 'ok'; if($r -match 'TOOL ERROR'){ $w = Cut $r 1500 }
('--- bpc_suspect_body: write ' + $w + ' | compile ' + (Cut $c 600))
