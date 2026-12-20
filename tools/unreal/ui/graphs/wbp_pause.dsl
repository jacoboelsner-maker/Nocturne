; WBP_Pause: the pause menu. Write onto /Game/Nocturne/UI/WBP_Pause after build_ui.py. No variables.
; Opened by BP_Detective.OpenPause, which pauses the game first and then calls SaveNow: the night is written
; before either "Return to the title" or closing the game can lose anything, and SaveLine says so
; (set by BP_Detective.OnSaved; docs/release/SAVE_GAME.md).

(event `Resume`
  (bind pc (`UserWidget.GetOwningPlayer` self))
  (`GameplayStatics.SetGamePaused` false)
  (`WidgetBlueprintLibrary.SetInputMode_GameOnly` pc false)
  (set `PlayerController.bShowMouseCursor` pc false)
  (`Widget.RemoveFromParent` self))

(event `self.BtnResume.OnClicked`
  (`self.Resume`))

(event `self.BtnNotebook.OnClicked`
  (bind det (cast `/Game/Nocturne/Blueprints/BP_Detective` (`GameplayStatics.GetPlayerPawn` :`PlayerIndex` 0)))
  (`self.Resume`)
  (`/Game/Nocturne/Blueprints/BP_Detective.OpenNotebook` det))

(event `self.BtnAI.OnClicked`
  (bind det2 (cast `/Game/Nocturne/Blueprints/BP_Detective` (`GameplayStatics.GetPlayerPawn` :`PlayerIndex` 0)))
  (`self.Resume`)
  (`/Game/Nocturne/Blueprints/BP_Detective.OpenKeyScreen` det2))

(event `self.BtnTitle.OnClicked`
  (`GameplayStatics.SetGamePaused` false)
  (`GameplayStatics.OpenLevel` (`KismetStringLibrary.Conv_StringToName` (`GameplayStatics.GetCurrentLevelName` true)) true ""))

; Settings opens over this screen and is removed by its own Done; this screen stays as it is underneath.
(event `self.BtnSettings.OnClicked`
  (bind spc (`UserWidget.GetOwningPlayer` self))
  (bind sw (`|CreateWidget` :`Class` "/Game/Nocturne/UI/WBP_Settings.WBP_Settings_C" :`OwningPlayer` spc))
  (`UserWidget.AddToViewport` sw 12)
  (`WidgetBlueprintLibrary.SetInputMode_UIOnlyEx` spc sw "DoNotLock" false))
