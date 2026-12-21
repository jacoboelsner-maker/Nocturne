(fn `ReplyTo`
  (params (Question :type Text))
  (returns (Reply :type Text))
  (return (`|FormatText` :`Format` "\"{Question}\"... Ask me again when I have a face and a voice, Detective. For now I'm only a placeholder." :`Question` Question)))

(event `BeginInterview`
  (params (PC :type "PlayerController Object Reference"))
  (if (not (`self.bInInterview`))
    (set `self.bInInterview` true)
    (set `self.InterviewPC` PC)
    (`self.FaceDetective`)
    ; A close-up of someone standing still does not need more than 60 pictures a second, and the suspects' AI on this
    ; PC shares the graphics card: what the game leaves free, the answer gets. EndInterview puts the player's own limit back.
    (`KismetSystemLibrary.ExecuteConsoleCommand` "t.MaxFPS 60")
    ; While an answer is written the model takes most of the card: the close-up is drawn from three quarters of the
    ; points and sharpened up by the engine, which leaves the model room. EndInterview goes back to full.
    (`KismetSystemLibrary.ExecuteConsoleCommand` "r.ScreenPercentage 75")
    (`PlayerController.SetViewTargetWithBlend` PC self 0.4 "VTBlend_Cubic" 2.0 false)
    (`Actor.DisableInput` (`Controller.K2_GetPawn` PC) PC)
    (`Actor.SetActorHiddenInGame` (`Controller.K2_GetPawn` PC) true)   ; the detective's own body must not stand in the close-up
    (bind w (`|CreateWidget` :`Class` "/Game/Nocturne/UI/WBP_Interview.WBP_Interview_C" :`OwningPlayer` PC))
    (set `self.ActiveWidget` w)
    (set `/Game/Nocturne/UI/WBP_Notebook.Suspect` (`/Game/Nocturne/Blueprints/BP_Detective.Notebook` (cast `/Game/Nocturne/Blueprints/BP_Detective` (`Controller.K2_GetPawn` PC))) self)
    (set `/Game/Nocturne/UI/WBP_Interview.Suspect` w self)
    (`TextBlock.SetText` (`/Game/Nocturne/UI/WBP_Interview.SuspectName` w) (`KismetTextLibrary.Conv_StringToText` (`self.DisplayName`)))
    (`TextBlock.SetText` (`/Game/Nocturne/UI/WBP_Interview.SuspectLine` w) "Good evening, Detective. What would you like to know?")
    (bind sdet (cast `/Game/Nocturne/Blueprints/BP_Detective` (`Controller.K2_GetPawn` PC)))
    (`/Game/Nocturne/UI/WBP_Interview.SetLook` w (`/Game/Nocturne/Blueprints/BP_Detective.SubSize` sdet) (`/Game/Nocturne/Blueprints/BP_Detective.SubBack` sdet))   ; Settings: subtitle size and background
    (`UserWidget.AddToViewport` w 0)
    (`WidgetBlueprintLibrary.SetInputMode_UIOnlyEx` PC (`/Game/Nocturne/UI/WBP_Interview.PlayerInput` w) "DoNotLock" false)
    (set `PlayerController.bShowMouseCursor` PC true)
    (`self.StartListening`)   ; the detective may speak (docs/SPEAKING.md); before Enzo's notes, which wait a moment
    ; EVIDENCE.md: Enzo's onyx cufflinks (C03) and gold lighter (C14) are on him and seen in the interview.
    ; Until his MetaHuman wears them, the detective notes both on first sitting down with him.
    (if (`KismetStringLibrary.EqualEqual_StrStr` (`self.SuspectId`) "enzo")
      (bind edet (cast `/Game/Nocturne/Blueprints/BP_Detective` (`Controller.K2_GetPawn` PC)))
      (`/Game/Nocturne/Blueprints/BP_Detective.Observe` edet "C03")
      (`KismetSystemLibrary.Delay` 1.5)
      (`/Game/Nocturne/Blueprints/BP_Detective.Observe` edet "C14"))))

(event `EndInterview`
  (if (`self.bInInterview`)
    (`self.StopListening`)
    (set `self.bInInterview` false)
    (`self.FaceAway`)
    (`KismetSystemLibrary.ExecuteConsoleCommand` "r.ScreenPercentage 100")
    (`/Game/Nocturne/Blueprints/BP_Detective.ApplySavedSettings` (cast `/Game/Nocturne/Blueprints/BP_Detective` (`Controller.K2_GetPawn` (`self.InterviewPC`))))
    (`PlayerController.SetViewTargetWithBlend` (`self.InterviewPC`) (`Controller.K2_GetPawn` (`self.InterviewPC`)) 0.4 "VTBlend_Cubic" 2.0 false)
    (`Widget.RemoveFromParent` (`self.ActiveWidget`))
    (`WidgetBlueprintLibrary.SetInputMode_GameOnly` (`self.InterviewPC`) false)
    (set `PlayerController.bShowMouseCursor` (`self.InterviewPC`) false)
    (`Actor.SetActorHiddenInGame` (`Controller.K2_GetPawn` (`self.InterviewPC`)) false)
    (`Actor.EnableInput` (`Controller.K2_GetPawn` (`self.InterviewPC`)) (`self.InterviewPC`))))
