; WBP_KeySetup: one entry replaced, so that closing the key screen over the title screen gives the
; mouse back to the title
; and the title asks again whether a key is saved. The screen is removed first, so Close works even if a cast fails. Write onto /Game/Nocturne/UI/WBP_KeySetup after tools/unreal/wbp_keysetup.dsl.

(event `self.BtnClose.OnClicked`
  (bind pc (`UserWidget.GetOwningPlayer` self))
  (`Widget.RemoveFromParent` self)
  (bind det (cast `/Game/Nocturne/Blueprints/BP_Detective` (`GameplayStatics.GetPlayerPawn` :`PlayerIndex` 0)))
  (bind title (`/Game/Nocturne/Blueprints/BP_Detective.TitleScreen` det))
  (if (and (`KismetSystemLibrary.IsValid` title) (`UserWidget.IsInViewport` title))
    (bind tw (cast `/Game/Nocturne/UI/WBP_Title` title))
    (`/Game/Nocturne/UI/WBP_Title.RefreshAi` tw)
    (`WidgetBlueprintLibrary.SetInputMode_UIOnlyEx` pc title "DoNotLock" false)
    (set `PlayerController.bShowMouseCursor` pc true)
    (else
      (`WidgetBlueprintLibrary.SetInputMode_GameOnly` pc false)
      (set `PlayerController.bShowMouseCursor` pc false))))
