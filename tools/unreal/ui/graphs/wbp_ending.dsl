; WBP_Ending: one ending card, full screen. Write onto /Game/Nocturne/UI/WBP_Ending after build_ui.py,
; and before wbp_accusation.dsl, which calls Show. No variables.
; Show is called by WBP_Accusation with the ending's title and text (the brain's words) and whether
; the player may try once more (only after a first "Not enough").

(event `Show`
  (params (Title :type String) (Body :type String) (bRetry :type Boolean))
  (`TextBlock.SetText` (`self.EndTitle`) (`KismetTextLibrary.Conv_StringToText` Title))
  (`TextBlock.SetText` (`self.EndText`) (`KismetTextLibrary.Conv_StringToText` Body))
  (if bRetry
    (`Widget.SetVisibility` (`self.BtnRetry`) "Visible")
    (`Widget.SetVisibility` (`self.Fine`) "Collapsed")
    (else
      (`Widget.SetVisibility` (`self.BtnRetry`) "Collapsed"))))

; Back to the villa with the notebook as it was, the way the old screen's "Not yet" does.
(event `self.BtnRetry.OnClicked`
  (`WidgetBlueprintLibrary.SetInputMode_GameAndUIEx` (`UserWidget.GetOwningPlayer` self) :`InMouseLockMode` "DoNotLock" :`bHideCursorDuringCapture` false)
  (`Widget.RemoveFromParent` self))

; Reloads the level, which starts a new game (the same as the pause menu's line).
(event `self.BtnTitle.OnClicked`
  (`GameplayStatics.OpenLevel` self (`KismetStringLibrary.Conv_StringToName` (`GameplayStatics.GetCurrentLevelName` self true)) true ""))
