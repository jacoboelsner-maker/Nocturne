; BP_NocturneGameMode addition for the light and the air of the night (tools/suspect_brain/atmosphere.py,
; docs/NIGHT_LIGHT.md, D43). Written onto /Game/Nocturne/Blueprints/BP_NocturneGameMode by
; tools/unreal/clock/apply_clock.ps1, after bp_gamemode_clock.dsl and before the detective's clock graph, which
; calls it. NOT yet run in the editor. No variables: the helper remembers what it has sent, the game only sets.
;
; NightRow takes one row of the clock's answer, already split into fields, and sets what it names. Rows it does
; not know (clock, chime, strike, caption) fall through every test and do nothing. Tags are set by
; tools/unreal/night/place_night.py. Colours arrive linear. The fields of each row are listed in atmosphere.py.
; Least sure in 5.9: an array of strings as an event's parameter; `Light.LightComponent` and
; `ExponentialHeightFog.Component` read as properties; `PostProcessVolume.BlendWeight` set on a placed volume;
; MeshComponent.SetVectorParameterValueOnMaterials taking the colour as a vector; a cast used inline as a value;
; and AdjustVolume's level being a multiple of the emitter's own volume (if the sea jumps loud at the first row,
; it is not: see docs/NIGHT_LIGHT.md section 7).
(event `NightRow`
  (params (Fields :type "Array of String"))
  (bind nk (`KismetArrayLibrary.Array_Get` Fields 0))
  (bind nn (`KismetArrayLibrary.Array_Length` Fields))

  ; moon <pitch> <yaw> <lux> <r> <g> <b>
  (if (and (`KismetStringLibrary.EqualEqual_StrStr` nk "moon") (> nn 6))
    (for nmoon (`GameplayStatics.GetAllActorsWithTag` :`Tag` "NIGHT_MOON")
      (`Actor.K2_SetActorRotation` nmoon (`KismetMathLibrary.MakeRotator` 0.0 (`KismetStringLibrary.Conv_StringToDouble` (`KismetArrayLibrary.Array_Get` Fields 1)) (`KismetStringLibrary.Conv_StringToDouble` (`KismetArrayLibrary.Array_Get` Fields 2))) false)
      (bind nmoonc (`Light.LightComponent` (cast `Light` nmoon)))
      (`LightComponent.SetIntensity` nmoonc (`KismetStringLibrary.Conv_StringToDouble` (`KismetArrayLibrary.Array_Get` Fields 3)))
      ; bSRGB true, as the level's own script sets it: the stored colour is then read back as the linear one sent
      (`LightComponent.SetLightColor` nmoonc (`KismetMathLibrary.MakeColor` (`KismetStringLibrary.Conv_StringToDouble` (`KismetArrayLibrary.Array_Get` Fields 4)) (`KismetStringLibrary.Conv_StringToDouble` (`KismetArrayLibrary.Array_Get` Fields 5)) (`KismetStringLibrary.Conv_StringToDouble` (`KismetArrayLibrary.Array_Get` Fields 6)) 1.0) true)))

  ; glow <tag> <candelas>: a candle light
  (if (and (`KismetStringLibrary.EqualEqual_StrStr` nk "glow") (> nn 2))
    (for nglow (`GameplayStatics.GetAllActorsWithTag` (`KismetStringLibrary.Conv_StringToName` (`KismetArrayLibrary.Array_Get` Fields 1)))
      (`LightComponent.SetIntensity` (`Light.LightComponent` (cast `Light` nglow)) (`KismetStringLibrary.Conv_StringToDouble` (`KismetArrayLibrary.Array_Get` Fields 2)))))

  ; candle <index> <wax scale z> <wax further down cm> <flame further down cm> <lit 0|1>
  (if (and (`KismetStringLibrary.EqualEqual_StrStr` nk "candle") (> nn 5))
    (for nwax (`GameplayStatics.GetAllActorsWithTag` (`KismetStringLibrary.Conv_StringToName` (`KismetStringLibrary.Concat_StrStr` "NIGHT_WAX_" (`KismetArrayLibrary.Array_Get` Fields 1))))
      (bind (nwx nwy _nwz) (`KismetMathLibrary.BreakVector` (`Actor.GetActorScale3D` nwax)))
      (`Actor.SetActorScale3D` nwax (`KismetMathLibrary.MakeVector` nwx nwy (`KismetStringLibrary.Conv_StringToDouble` (`KismetArrayLibrary.Array_Get` Fields 2))))
      (`Actor.K2_AddActorWorldOffset` nwax (`KismetMathLibrary.MakeVector` 0.0 0.0 (- 0.0 (`KismetStringLibrary.Conv_StringToDouble` (`KismetArrayLibrary.Array_Get` Fields 3)))) false false))
    (for nflame (`GameplayStatics.GetAllActorsWithTag` (`KismetStringLibrary.Conv_StringToName` (`KismetStringLibrary.Concat_StrStr` "NIGHT_FLAME_" (`KismetArrayLibrary.Array_Get` Fields 1))))
      (`Actor.K2_AddActorWorldOffset` nflame (`KismetMathLibrary.MakeVector` 0.0 0.0 (- 0.0 (`KismetStringLibrary.Conv_StringToDouble` (`KismetArrayLibrary.Array_Get` Fields 4)))) false false)
      ; a flame that has died is hidden and never shown again: the level is loaded afresh for another night
      (if (`KismetStringLibrary.EqualEqual_StrStr` (`KismetArrayLibrary.Array_Get` Fields 5) "0")
        (`Actor.SetActorHiddenInGame` nflame true))))

  ; grade <tag> <weight>: how much of a grade volume is laid over the picture
  (if (and (`KismetStringLibrary.EqualEqual_StrStr` nk "grade") (> nn 2))
    (for ngrade (`GameplayStatics.GetAllActorsWithTag` (`KismetStringLibrary.Conv_StringToName` (`KismetArrayLibrary.Array_Get` Fields 1)))
      (set `PostProcessVolume.BlendWeight` (cast `PostProcessVolume` ngrade) (`KismetStringLibrary.Conv_StringToDouble` (`KismetArrayLibrary.Array_Get` Fields 2)))))

  ; fog <density>: its colour is the sky's own doing and is not touched
  (if (and (`KismetStringLibrary.EqualEqual_StrStr` nk "fog") (> nn 1))
    (for nfog (`GameplayStatics.GetAllActorsOfClass` :`ActorClass` "/Script/Engine.ExponentialHeightFog")
      (`ExponentialHeightFogComponent.SetFogDensity` (`ExponentialHeightFog.Component` (cast `ExponentialHeightFog` nfog)) (`KismetStringLibrary.Conv_StringToDouble` (`KismetArrayLibrary.Array_Get` Fields 1)))))

  ; skytint <r> <g> <b>: the sky light's colour. Its strength is the clock's (ApplyNight)
  (if (and (`KismetStringLibrary.EqualEqual_StrStr` nk "skytint") (> nn 3))
    (for nsky2 (`GameplayStatics.GetAllActorsOfClass` :`ActorClass` "/Script/Engine.SkyLight")
      (`SkyLightComponent.SetLightColor` (`SkyLight.LightComponent` (cast `SkyLight` nsky2)) (`KismetMathLibrary.MakeColor` (`KismetStringLibrary.Conv_StringToDouble` (`KismetArrayLibrary.Array_Get` Fields 1)) (`KismetStringLibrary.Conv_StringToDouble` (`KismetArrayLibrary.Array_Get` Fields 2)) (`KismetStringLibrary.Conv_StringToDouble` (`KismetArrayLibrary.Array_Get` Fields 3)) 1.0))))

  ; dome <r> <g> <b>: the sky itself, as a multiple of its night brightness per channel (1 1 1 until five).
  ; Least sure in 5.9: `SkyAtmosphere.SkyAtmosphereComponent` read as a property. If it is refused, take the
  ; component with Actor.GetComponentByClass (SkyAtmosphereComponent) and cast it.
  (if (and (`KismetStringLibrary.EqualEqual_StrStr` nk "dome") (> nn 3))
    (for ndome (`GameplayStatics.GetAllActorsOfClass` :`ActorClass` "/Script/Engine.SkyAtmosphere")
      (`SkyAtmosphereComponent.SetSkyLuminanceFactor` (`SkyAtmosphere.SkyAtmosphereComponent` (cast `SkyAtmosphere` ndome)) (`KismetMathLibrary.MakeColor` (`KismetStringLibrary.Conv_StringToDouble` (`KismetArrayLibrary.Array_Get` Fields 1)) (`KismetStringLibrary.Conv_StringToDouble` (`KismetArrayLibrary.Array_Get` Fields 2)) (`KismetStringLibrary.Conv_StringToDouble` (`KismetArrayLibrary.Array_Get` Fields 3)) 1.0))))

  ; sea <r> <g> <b>: the Tint of the sea's material (M_Nocturne_Base), on every surface tagged as sea
  (if (and (`KismetStringLibrary.EqualEqual_StrStr` nk "sea") (> nn 3))
    (for nsea (`GameplayStatics.GetAllActorsWithTag` :`Tag` "NIGHT_SEA")
      (`MeshComponent.SetVectorParameterValueOnMaterials` (`StaticMeshActor.StaticMeshComponent` (cast `StaticMeshActor` nsea)) "Tint" (`KismetMathLibrary.MakeVector` (`KismetStringLibrary.Conv_StringToDouble` (`KismetArrayLibrary.Array_Get` Fields 1)) (`KismetStringLibrary.Conv_StringToDouble` (`KismetArrayLibrary.Array_Get` Fields 2)) (`KismetStringLibrary.Conv_StringToDouble` (`KismetArrayLibrary.Array_Get` Fields 3))))))

  ; bed <tag> <level>: a looping sound, eased over four seconds like the crickets
  (if (and (`KismetStringLibrary.EqualEqual_StrStr` nk "bed") (> nn 2))
    (for nbed (`GameplayStatics.GetAllActorsWithTag` (`KismetStringLibrary.Conv_StringToName` (`KismetArrayLibrary.Array_Get` Fields 1)))
      (`AudioComponent.AdjustVolume` :`self` (`AmbientSound.AudioComponent` (cast `AmbientSound` nbed)) :`AdjustVolumeDuration` 4.0 :`AdjustVolumeLevel` (`KismetMathLibrary.FMax` (`KismetStringLibrary.Conv_StringToDouble` (`KismetArrayLibrary.Array_Get` Fields 2)) 0.001))))

  ; show <tag> <0|1>: the fishing lamps go home
  (if (and (`KismetStringLibrary.EqualEqual_StrStr` nk "show") (> nn 2))
    (for nshow (`GameplayStatics.GetAllActorsWithTag` (`KismetStringLibrary.Conv_StringToName` (`KismetArrayLibrary.Array_Get` Fields 1)))
      (`Actor.SetActorHiddenInGame` nshow (`KismetStringLibrary.EqualEqual_StrStr` (`KismetArrayLibrary.Array_Get` Fields 2) "0"))))

  ; spot <tag> <volume>: a sound that happens now and then, once, where its emitter stands
  (if (and (`KismetStringLibrary.EqualEqual_StrStr` nk "spot") (> nn 2))
    (for nspot (`GameplayStatics.GetAllActorsWithTag` (`KismetStringLibrary.Conv_StringToName` (`KismetArrayLibrary.Array_Get` Fields 1)))
      (bind nspotc (`AmbientSound.AudioComponent` (cast `AmbientSound` nspot)))
      (`AudioComponent.SetVolumeMultiplier` nspotc (`KismetStringLibrary.Conv_StringToDouble` (`KismetArrayLibrary.Array_Get` Fields 2)))
      (`AudioComponent.Play` nspotc 0.0))))
