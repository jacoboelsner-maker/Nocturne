; BP_NocturneGameMode additions for the saved night (docs/release/SAVE_GAME.md). Write onto
; /Game/Nocturne/Blueprints/BP_NocturneGameMode AFTER tools/unreal/bp_gamemode.dsl and bp_gamemode_reveal.dsl.
; Variable (added by build_ui.py): NightMinutes (Float), the time of night in minutes since 23:10.
; BP_Detective.SaveNow sends it to the helper and OnContinued sets it from a saved night. Nothing moves it yet:
; whatever builds the night's clock (the hour captions, the dawn) must count in this variable, and then the time
; is saved and restored with no further work. NOT yet run in the editor.
;
; Restore: what Reveal does to the level, without the sound and without the notebook's line. Called once for each
; thing that had already opened in a night that is continued (STUDY_OPEN, ASHTRAY).
(event `Restore`
  (params (Name :type String))
  (for rgone (`GameplayStatics.GetAllActorsWithTag` (`KismetStringLibrary.Conv_StringToName` Name))
    (`Actor.K2_DestroyActor` rgone))
  (for rshown (`GameplayStatics.GetAllActorsWithTag` (`KismetStringLibrary.Conv_StringToName` (`KismetStringLibrary.Concat_StrStr` Name "_ON")))
    (`Actor.SetActorHiddenInGame` rshown false)))
