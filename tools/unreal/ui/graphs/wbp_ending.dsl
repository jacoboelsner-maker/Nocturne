; WBP_Ending: one ending card, full screen. Write onto /Game/Nocturne/UI/WBP_Ending after build_ui.py,
; and before wbp_accusation.dsl, which calls Show. No variables.
; Show is called by WBP_Accusation with the ending's title and text (the brain's words) and whether
; the player may try once more (only after a first "Not enough").

(event `Show`
  (params (Title :type String) (Body :type String) (bRetry :type Boolean))
  ; docs/AUDIO_MAP.md section 4: the verdict stinger
  (if (`KismetStringLibrary.EqualEqual_StrStr` Title "The truth")
    (`GameplayStatics.PlaySound2D` :`Sound` "/Game/Nocturne/Audio/Stingers/ST_Verdict_Right.ST_Verdict_Right")
    (else
      (`GameplayStatics.PlaySound2D` :`Sound` "/Game/Nocturne/Audio/Stingers/ST_Verdict_Wrong.ST_Verdict_Wrong")))
  (`TextBlock.SetText` (`self.EndTitle`) (`KismetTextLibrary.Conv_StringToText` Title))
  (`TextBlock.SetText` (`self.EndText`) (`KismetTextLibrary.Conv_StringToText` Body))
  (if bRetry
    (`Widget.SetVisibility` (`self.BtnRetry`) "Visible")
    (`Widget.SetVisibility` (`self.Fine`) "Collapsed")
    (else
      (`Widget.SetVisibility` (`self.BtnRetry`) "Collapsed"))))

; Back to the villa with the notebook as it was, the way the old screen's "Not yet" does.
(event `self.BtnRetry.OnClicked`
  (`WidgetBlueprintLibrary.SetInputMode_GameOnly` (`UserWidget.GetOwningPlayer` self) false)   ; the notebook was put away, so nothing is open
  (set `PlayerController.bShowMouseCursor` (`UserWidget.GetOwningPlayer` self) false)
  (`Widget.RemoveFromParent` self))

; Reloads the level, which starts a new game (the same as the pause menu's line).
(event `self.BtnTitle.OnClicked`
  (`GameplayStatics.OpenLevel` (`KismetStringLibrary.Conv_StringToName` (`GameplayStatics.GetCurrentLevelName` true)) true ""))
