; BP_Detective: footsteps that change with the floor (docs/NIGHT_SOUNDS.md step 5). The sounds are the studio's own,
; made in tools/audio/render_nature.py. Variables (apply_steps.ps1 adds them): StepDistance (Float), StepStill,
; StepLast (Integer). Floors carry a tag from tools/unreal/steps/tag_floors.py; no tag is cement tile.
; BeginWalking (first_night/bp_detective_walk.dsl) starts the timer. Twenty looks a second: every 150 cm walked is a
; step; after 0.3 s standing the next step comes early, as a first step does. No steps while a screen is in front,
; an interview is on (the pawn is hidden) or a clue is held up.
(event `StepWatch`
  (bind (spc _sok) (cast `PlayerController` (`self.GetController`) :!pure true))
  (bind saway (or (or (`Actor.bHidden` self) (`/Game/InspectionSystemPro/Blueprints/Player/BP_InspectionCharacterComponent.bInspectionMenuOpen` (`self.InspectionCharacter`))) (`PlayerController.bShowMouseCursor` spc)))
  (bind svel (`self.GetVelocity`))
  (bind sspeed (`KismetMathLibrary.VSizeXY` svel))
  (if (or saway (< sspeed 20.0))
    (set `self.StepStill` (+ (`self.StepStill`) 1))
    (if (> (`self.StepStill`) 6)
      (set `self.StepDistance` 100.0))
    (else
      (set `self.StepStill` 0)
      (set `self.StepDistance` (+ (`self.StepDistance`) (* sspeed 0.05)))
      (if (>= (`self.StepDistance`) 150.0)
        (set `self.StepDistance` 0.0)
        (bind sidx0 (`KismetMathLibrary.RandomIntegerInRange` 0 7))
        (bind sidx (`KismetMathLibrary.Percent_IntInt` (+ sidx0 (`KismetMathLibrary.SelectInt` 1 0 (== sidx0 (`self.StepLast`)))) 8))
        (set `self.StepLast` sidx)
        (bind sfrom (`self.K2_GetActorLocation`))
        (bind (shit sdid) (`KismetSystemLibrary.LineTraceSingle` sfrom (- sfrom (`KismetMathLibrary.MakeVector` 0.0 0.0 220.0)) "TraceTypeQuery1" true (`|MakeArray` self :!type "Actor Object Reference") "None" true (struct :`R` 1.0) (struct :`G` 1.0) 0.0))   ; complex: the rugs have no simple shape
        (bind (_s0 _s1 _st _sd _sl _sip _sn _sin _spm sfloor) (`GameplayStatics.BreakHitResult` shit))
        (bind spitch (`KismetMathLibrary.RandomFloatInRange` 0.96 1.04))
        (if (and sdid (`Actor.ActorHasTag` sfloor "FS_Shell"))
          (`GameplayStatics.PlaySound2D` :`Sound` (`KismetArrayLibrary.Array_Get` (`|MakeArray` "/Game/Nocturne/Audio/Footsteps/Shell/FS_Shell_01.FS_Shell_01" "/Game/Nocturne/Audio/Footsteps/Shell/FS_Shell_02.FS_Shell_02" "/Game/Nocturne/Audio/Footsteps/Shell/FS_Shell_03.FS_Shell_03" "/Game/Nocturne/Audio/Footsteps/Shell/FS_Shell_04.FS_Shell_04" "/Game/Nocturne/Audio/Footsteps/Shell/FS_Shell_05.FS_Shell_05" "/Game/Nocturne/Audio/Footsteps/Shell/FS_Shell_06.FS_Shell_06" "/Game/Nocturne/Audio/Footsteps/Shell/FS_Shell_07.FS_Shell_07" "/Game/Nocturne/Audio/Footsteps/Shell/FS_Shell_08.FS_Shell_08" :!type "SoundBase Object Reference") (`self.StepLast`)) :`PitchMultiplier` spitch)
          (elif (and sdid (`Actor.ActorHasTag` sfloor "FS_Rug"))
            (`GameplayStatics.PlaySound2D` :`Sound` (`KismetArrayLibrary.Array_Get` (`|MakeArray` "/Game/Nocturne/Audio/Footsteps/Rug/FS_Rug_01.FS_Rug_01" "/Game/Nocturne/Audio/Footsteps/Rug/FS_Rug_02.FS_Rug_02" "/Game/Nocturne/Audio/Footsteps/Rug/FS_Rug_03.FS_Rug_03" "/Game/Nocturne/Audio/Footsteps/Rug/FS_Rug_04.FS_Rug_04" "/Game/Nocturne/Audio/Footsteps/Rug/FS_Rug_05.FS_Rug_05" "/Game/Nocturne/Audio/Footsteps/Rug/FS_Rug_06.FS_Rug_06" "/Game/Nocturne/Audio/Footsteps/Rug/FS_Rug_07.FS_Rug_07" "/Game/Nocturne/Audio/Footsteps/Rug/FS_Rug_08.FS_Rug_08" :!type "SoundBase Object Reference") (`self.StepLast`)) :`PitchMultiplier` spitch)
            (elif (and sdid (`Actor.ActorHasTag` sfloor "FS_Stone"))
              (`GameplayStatics.PlaySound2D` :`Sound` (`KismetArrayLibrary.Array_Get` (`|MakeArray` "/Game/Nocturne/Audio/Footsteps/Stone/FS_Stone_01.FS_Stone_01" "/Game/Nocturne/Audio/Footsteps/Stone/FS_Stone_02.FS_Stone_02" "/Game/Nocturne/Audio/Footsteps/Stone/FS_Stone_03.FS_Stone_03" "/Game/Nocturne/Audio/Footsteps/Stone/FS_Stone_04.FS_Stone_04" "/Game/Nocturne/Audio/Footsteps/Stone/FS_Stone_05.FS_Stone_05" "/Game/Nocturne/Audio/Footsteps/Stone/FS_Stone_06.FS_Stone_06" "/Game/Nocturne/Audio/Footsteps/Stone/FS_Stone_07.FS_Stone_07" "/Game/Nocturne/Audio/Footsteps/Stone/FS_Stone_08.FS_Stone_08" :!type "SoundBase Object Reference") (`self.StepLast`)) :`PitchMultiplier` spitch)
              (else
                (`GameplayStatics.PlaySound2D` :`Sound` (`KismetArrayLibrary.Array_Get` (`|MakeArray` "/Game/Nocturne/Audio/Footsteps/Tile/FS_Tile_01.FS_Tile_01" "/Game/Nocturne/Audio/Footsteps/Tile/FS_Tile_02.FS_Tile_02" "/Game/Nocturne/Audio/Footsteps/Tile/FS_Tile_03.FS_Tile_03" "/Game/Nocturne/Audio/Footsteps/Tile/FS_Tile_04.FS_Tile_04" "/Game/Nocturne/Audio/Footsteps/Tile/FS_Tile_05.FS_Tile_05" "/Game/Nocturne/Audio/Footsteps/Tile/FS_Tile_06.FS_Tile_06" "/Game/Nocturne/Audio/Footsteps/Tile/FS_Tile_07.FS_Tile_07" "/Game/Nocturne/Audio/Footsteps/Tile/FS_Tile_08.FS_Tile_08" :!type "SoundBase Object Reference") (`self.StepLast`)) :`PitchMultiplier` spitch)))))))))
