(event `Toggle`
  (if (`Widget.IsVisible` (`self.Panel`))
    (`Widget.SetVisibility` (`self.Panel`) "Collapsed")
    (else
      (`Widget.SetVisibility` (`self.Panel`) "SelfHitTestInvisible")
      (`TextBlock.SetText` (`self.Result`) "")
      (`self.Refresh`))))

(event `Refresh`
  (bind gm (cast `/Game/Nocturne/Blueprints/BP_NocturneGameMode` (`GameplayStatics.GetGameMode`)))
  (bind req (`HttpRequestProxyObject.CreateHttpRequestProxyObject`
    (`KismetStringLibrary.Concat_StrStr` (`KismetStringLibrary.Concat_StrStr` (`/Game/Nocturne/Blueprints/BP_NocturneGameMode.BrainUrl` (cast `/Game/Nocturne/Blueprints/BP_NocturneGameMode` (`GameplayStatics.GetGameMode`))) "/bp/items?game=") (`/Game/Nocturne/Blueprints/BP_NocturneGameMode.GameId` gm))
    "GET" (make `HttpHeader`) ""))
  (set `self.Request` req)
  (add `HttpRequestProxyObject.OnRequestComplete` req (delegate `OnItems`)))

(event `OnItems`
  (params (Response :type String) (bSuccessful :type Boolean) (OutHeader :type "HttpHeader Structure"))
  (if bSuccessful
    (set `self.Items` Response)
    (`self.Draw`)))

(event `Draw`
  (`PanelWidget.ClearChildren` (`self.List`))
  (if (`KismetStringLibrary.EqualEqual_StrStr` (`self.Items`) "none")
    (`TextBlock.SetText` (`self.Body`) "Nothing yet. What the suspects tell you, and what you examine, is written here.")
    (else
      (`TextBlock.SetText` (`self.Body`) "")))
  (for row (`KismetStringLibrary.ParseIntoArray` (`self.Items`) "<br>" true)
    (bind f (`KismetStringLibrary.ParseIntoArray` row "<t>" false))
    (if (`KismetStringLibrary.EqualEqual_StrStr` (`KismetArrayLibrary.Array_Get` f 0) "item")
      (bind w (`|CreateWidget` :`Class` "/Game/Nocturne/UI/WBP_NoteRow.WBP_NoteRow_C" :`OwningPlayer` (`UserWidget.GetOwningPlayer` self)))
      (set `/Game/Nocturne/UI/WBP_NoteRow.ItemId` w (`KismetArrayLibrary.Array_Get` f 1))
      (set `/Game/Nocturne/UI/WBP_NoteRow.Owner` w self)
      (`TextBlock.SetText` (`/Game/Nocturne/UI/WBP_NoteRow.RowTitle` w) (`KismetTextLibrary.Conv_StringToText` (`KismetStringLibrary.ToUpper` (`KismetArrayLibrary.Array_Get` f 3))))
      ; D27: under a physical clue, whom it suggests asking and about what. Spoken lines carry none.
      (if (and (> (`KismetArrayLibrary.Array_Length` f) 5) (> (`KismetStringLibrary.Len` (`KismetArrayLibrary.Array_Get` f 5)) 0))
        (`TextBlock.SetText` (`/Game/Nocturne/UI/WBP_NoteRow.RowText` w) (`KismetTextLibrary.Conv_StringToText` (`KismetStringLibrary.Concat_StrStr` (`KismetStringLibrary.Concat_StrStr` (`KismetArrayLibrary.Array_Get` f 4) "   Ask  ") (`KismetStringLibrary.Replace` (`KismetArrayLibrary.Array_Get` f 5) " | " "  ·  "))))
        (else
          (`TextBlock.SetText` (`/Game/Nocturne/UI/WBP_NoteRow.RowText` w) (`KismetTextLibrary.Conv_StringToText` (`KismetArrayLibrary.Array_Get` f 4)))))
      (if (or (`KismetStringLibrary.EqualEqual_StrStr` (`KismetArrayLibrary.Array_Get` f 1) (`self.SelA`)) (`KismetStringLibrary.EqualEqual_StrStr` (`KismetArrayLibrary.Array_Get` f 1) (`self.SelB`)))
        (`Button.SetBackgroundColor` (`/Game/Nocturne/UI/WBP_NoteRow.RowBtn` w) (struct :`R` 0.95 :`G` 0.72 :`B` 0.2 :`A` 0.55)))
      (`PanelWidget.AddChild` (`self.List`) w)))
  (`Widget.SetIsEnabled` (`self.BtnConnect`) (and (> (`KismetStringLibrary.Len` (`self.SelA`)) 0) (> (`KismetStringLibrary.Len` (`self.SelB`)) 0)))
  (if (`KismetSystemLibrary.IsValid` (`self.Suspect`))
    (`Widget.SetIsEnabled` (`self.BtnAccuse`) (not (`/Game/Nocturne/Blueprints/BP_Suspect.bInInterview` (`self.Suspect`))))
    (`Widget.SetIsEnabled` (`self.BtnShow`) (and (`/Game/Nocturne/Blueprints/BP_Suspect.bInInterview` (`self.Suspect`)) (and (> (`KismetStringLibrary.Len` (`self.SelA`)) 0) (not (> (`KismetStringLibrary.Len` (`self.SelB`)) 0)))))
    (else
      (`Widget.SetIsEnabled` (`self.BtnShow`) false))))

(event `Pick`
  (params (Id :type String))
  (`TextBlock.SetText` (`self.Result`) "")
  (if (`KismetStringLibrary.EqualEqual_StrStr` Id (`self.SelA`))
    (set `self.SelA` (`self.SelB`))
    (set `self.SelB` "")
    (else
      (if (`KismetStringLibrary.EqualEqual_StrStr` Id (`self.SelB`))
        (set `self.SelB` "")
        (else
          (if (> (`KismetStringLibrary.Len` (`self.SelA`)) 0)
            (set `self.SelB` Id)
            (else
              (set `self.SelA` Id)))))))
  (`self.Draw`))

(event `self.BtnConnect.OnClicked`
  (`self.ConnectPicked`))

; A named event, so the scripted night for the packaged game (tools/unreal/perf/bp_detective_case.dsl) presses what the button presses.
(event `ConnectPicked`
  (bind gm (cast `/Game/Nocturne/Blueprints/BP_NocturneGameMode` (`GameplayStatics.GetGameMode`)))
  (bind req (`HttpRequestProxyObject.CreateHttpRequestProxyObject`
    (`KismetStringLibrary.Concat_StrStr` (`KismetStringLibrary.Concat_StrStr` (`KismetStringLibrary.Concat_StrStr` (`KismetStringLibrary.Concat_StrStr` (`KismetStringLibrary.Concat_StrStr` (`KismetStringLibrary.Concat_StrStr` (`/Game/Nocturne/Blueprints/BP_NocturneGameMode.BrainUrl` (cast `/Game/Nocturne/Blueprints/BP_NocturneGameMode` (`GameplayStatics.GetGameMode`))) "/bp/link?game=") (`/Game/Nocturne/Blueprints/BP_NocturneGameMode.GameId` gm)) "&a=") (`self.SelA`)) "&b=") (`self.SelB`))
    "POST" (make `HttpHeader`) ""))
  (set `self.Request` req)
  (add `HttpRequestProxyObject.OnRequestComplete` req (delegate `OnLinked`)))

(event `OnLinked`
  (params (Response :type String) (bSuccessful :type Boolean) (OutHeader :type "HttpHeader Structure"))
  (bind lf (`KismetStringLibrary.ParseIntoArray` Response "<t>" false))
  (if (and bSuccessful (`KismetStringLibrary.EqualEqual_StrStr` (`KismetArrayLibrary.Array_Get` lf 1) "1"))
    (`TextBlock.SetText` (`self.Result`) (`KismetTextLibrary.Conv_StringToText` (`KismetStringLibrary.Concat_StrStr` "New in the notebook:  " (`KismetArrayLibrary.Array_Get` lf 3))))
    (set `self.SelA` "")
    (set `self.SelB` "")
    (`GameplayStatics.PlaySound2D` :`Sound` "/Game/Nocturne/Audio/Stingers/ST_Connect_Good.ST_Connect_Good")
    (`self.Refresh`)
    (else
      (`GameplayStatics.PlaySound2D` :`Sound` "/Game/Nocturne/Audio/Stingers/ST_Connect_None.ST_Connect_None")
      (`TextBlock.SetText` (`self.Result`) "Those two lines do not connect."))))

(event `self.BtnShow.OnClicked`
  (if (and (`KismetSystemLibrary.IsValid` (`self.Suspect`)) (> (`KismetStringLibrary.Len` (`self.SelA`)) 0))
    (`/Game/Nocturne/Blueprints/BP_Suspect.Ask` (`self.Suspect`) "What do you say to this?" (`self.SelA`))
    (set `self.SelA` "")
    (`self.Toggle`)))

(event `ShowToast`
  (params (Message :type String))
  (`GameplayStatics.PlaySound2D` :`Sound` "/Game/Nocturne/Audio/Stingers/ST_Note_01.ST_Note_01")   ; a new line in the notebook (AUDIO_MAP section 4)
  (`TextBlock.SetText` (`self.Toast`) (`KismetTextLibrary.Conv_StringToText` Message))
  (if (`Widget.IsVisible` (`self.Panel`))
    (`self.Refresh`))
  (`KismetSystemLibrary.RetriggerableDelay` 6.0)
  (`TextBlock.SetText` (`self.Toast`) ""))

(event `self.BtnAccuse.OnClicked`
  (bind apc (`UserWidget.GetOwningPlayer` self))
  (bind aw (`|CreateWidget` :`Class` "/Game/Nocturne/UI/WBP_Accuse.WBP_Accuse_C" :`OwningPlayer` apc))
  (`UserWidget.AddToViewport` aw 20)
  (`WidgetBlueprintLibrary.SetInputMode_UIOnlyEx` apc (`/Game/Nocturne/UI/WBP_Accuse.Reason` aw) "DoNotLock" false)
  (set `PlayerController.bShowMouseCursor` apc true))

; A spoken line shown as a caption on the same line the notes use, without the note's sound, and for longer.
(event `ShowCaption`
  (params (Message :type String))
  (`TextBlock.SetText` (`self.Toast`) (`KismetTextLibrary.Conv_StringToText` Message))
  (`KismetSystemLibrary.RetriggerableDelay` 9.0)
  (`TextBlock.SetText` (`self.Toast`) ""))
