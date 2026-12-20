; BP_NocturneGameMode additions for the clock of the night (tools/suspect_brain/clock.py, docs/CLOCK.md).
; Write onto /Game/Nocturne/Blueprints/BP_NocturneGameMode AFTER bp_gamemode.dsl, bp_gamemode_reveal.dsl and
; ui/graphs/bp_gamemode_save.dsl (tools/unreal/clock/apply_clock.ps1 does it). NOT yet run in the editor.
; Variables (apply_clock.ps1 adds them): ChimesLeft, StrikesLeft (Integer), SkyNight (Float), Phase, Room (String).
; NightMinutes is the save's (bp_gamemode_save.dsl). The helper owns the time: BP_Detective.OnClock copies it here
; after every answer, so nothing in the game counts minutes.
;
; ApplyNight: what the hour does to the air. Crickets and Birds are volumes, 0 to 1; Sky is how many times its
; night value the sky light is (1 all night, rising from 05:15). Tags are set by tools/unreal/clock/place_clock.py.
; Least sure in 5.9: `AmbientSound.AudioComponent` and `SkyLight.LightComponent` read as properties, AudioComponent.FadeIn's
; pin names, and SkyLightComponent.SetIntensity on a movable sky light. AdjustVolume's pins are given by name
; (AdjustVolumeDuration, AdjustVolumeLevel): given by position they did not connect.
(event `ApplyNight`
  (params (Crickets :type "Float (double-precision)") (Birds :type "Float (double-precision)") (Sky :type "Float (double-precision)"))
  (for ncr (`GameplayStatics.GetAllActorsWithTag` :`Tag` "NIGHT_CRICKETS")
    (bind ncrc (`AmbientSound.AudioComponent` (cast `AmbientSound` ncr)))   ; the component named first, or 5.9 takes it for the duration
    (`AudioComponent.AdjustVolume` :`self` ncrc :`AdjustVolumeDuration` 4.0 :`AdjustVolumeLevel` (`KismetMathLibrary.FMax` Crickets 0.001)))
  (for nbd (`GameplayStatics.GetAllActorsWithTag` :`Tag` "NIGHT_BIRDS")
    ; The birds' emitter is placed at its full volume and not playing (place_clock.py): it is faded in the first
    ; time there is anything to hear, and eased after that. Right whether AdjustVolume's level is the volume
    ; itself or a multiple of the emitter's own (an emitter placed at 0.001 would stay silent if it multiplies).
    (bind nbdc (`AmbientSound.AudioComponent` (cast `AmbientSound` nbd)))
    (if (> Birds 0.0)
      (if (`AudioComponent.IsPlaying` :`self` nbdc)
        (`AudioComponent.AdjustVolume` :`self` nbdc :`AdjustVolumeDuration` 4.0 :`AdjustVolumeLevel` (`KismetMathLibrary.FMax` Birds 0.001))
        (else (`AudioComponent.FadeIn` :`self` nbdc :`FadeInDuration` 4.0 :`FadeVolumeLevel` (`KismetMathLibrary.FMax` Birds 0.001))))))
  (for nsky (`GameplayStatics.GetAllActorsOfClass` :`ActorClass` "/Script/Engine.SkyLight")
    (bind nskyc (`SkyLight.LightComponent` (cast `SkyLight` nsky)))
    ; the night's own value is read once, the first time, and every later value is a multiple of it
    (if (<= (`self.SkyNight`) 0.0)
      (set `self.SkyNight` (`LightComponentBase.Intensity` nskyc)))
    (`SkyLightComponent.SetIntensity` nskyc (* (`self.SkyNight`) Sky))))

; Ring: the parlor clock. Chimes is the number of quarter phrases (1 to 3, or 4 on the hour), Strikes the hour's
; strokes after them (0 unless it is the hour). One sound at a time, the next armed when the last has had its room:
; a phrase 3 seconds, a stroke 1.6 (AUDIO_M3.md, S2 and S3). A new ring replaces one still sounding.
(event `Ring`
  (params (Chimes :type Integer) (Strikes :type Integer))
  (set `self.ChimesLeft` Chimes)
  (set `self.StrikesLeft` Strikes)
  (`self.ClockSound`))

(event `ClockSound`
  (bind ring_at (`KismetMathLibrary.MakeVector` 330.0 -383.0 150.0))   ; where dress_parlor.py stands the longcase clock
  (if (> (`self.ChimesLeft`) 0)
    (set `self.ChimesLeft` (- (`self.ChimesLeft`) 1))
    (`GameplayStatics.PlaySoundAtLocation` :`Sound` "/Game/Nocturne/Audio/Spot/SFX_Clock_Chime_Quarter.SFX_Clock_Chime_Quarter" :`Location` ring_at)
    (`KismetSystemLibrary.K2_SetTimer` self "ClockSound" 3.0 false)
    (else
      (if (> (`self.StrikesLeft`) 0)
        (set `self.StrikesLeft` (- (`self.StrikesLeft`) 1))
        (`GameplayStatics.PlaySoundAtLocation` :`Sound` "/Game/Nocturne/Audio/Spot/SFX_Clock_Strike.SFX_Clock_Strike" :`Location` ring_at)
        (`KismetSystemLibrary.K2_SetTimer` self "ClockSound" 1.6 false)))))
