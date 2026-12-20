(event `Reveal`
  (params (Name :type String))
  (`GameplayStatics.PlaySound2D` :`Sound` "/Game/Nocturne/Audio/Stingers/ST_Reveal_Room.ST_Reveal_Room")   ; docs/AUDIO_MAP.md section 4
  (for gone (`GameplayStatics.GetAllActorsWithTag` (`KismetStringLibrary.Conv_StringToName` Name))
    (`Actor.K2_DestroyActor` gone))
  (for shown (`GameplayStatics.GetAllActorsWithTag` (`KismetStringLibrary.Conv_StringToName` (`KismetStringLibrary.Concat_StrStr` Name "_ON")))
    (`Actor.SetActorHiddenInGame` shown false))
  (if (`KismetStringLibrary.EqualEqual_StrStr` Name "STUDY_OPEN")
    (bind det (cast `/Game/Nocturne/Blueprints/BP_Detective` (`GameplayStatics.GetPlayerPawn` 0)))
    (`/Game/Nocturne/UI/WBP_Notebook.ShowToast` (`/Game/Nocturne/Blueprints/BP_Detective.Notebook` det) "The study's terrace doors were never locked. You can go in from the terrace.")))
