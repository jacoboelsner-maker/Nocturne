; WBP_Notebook: one entry replaced, so that Accuse opens the three-step screen. Write onto
; /Game/Nocturne/UI/WBP_Notebook after tools/unreal/wbp_notebook.dsl and after wbp_accusation.dsl.
; To go back to the old single page, write the same entry from tools/unreal/wbp_notebook.dsl again:
; WBP_Accuse is not touched or removed.

(event `self.BtnAccuse.OnClicked`
  (`self.OpenAccusation`))

; A named event, so the scripted night for the packaged game (tools/unreal/perf/bp_detective_case.dsl) presses what the button presses.
(event `OpenAccusation`
  (bind apc (`UserWidget.GetOwningPlayer` self))
  (bind aw (`|CreateWidget` :`Class` "/Game/Nocturne/UI/WBP_Accusation.WBP_Accusation_C" :`OwningPlayer` apc))
  (`UserWidget.AddToViewport` aw 20)
  (`WidgetBlueprintLibrary.SetInputMode_UIOnlyEx` apc aw "DoNotLock" false)
  (set `PlayerController.bShowMouseCursor` apc true)
  (`self.Toggle`))   ; the page is put away, so it does not show through the accusation and the ending card
