; WBP_Accusation: the accusation in three steps (who, why, say it). Write onto /Game/Nocturne/UI/WBP_Accusation
; after build_ui.py and after wbp_ending.dsl.
; Variables (added by build_ui.py): Accused (String), AccusedName (String), Request (HttpRequestProxyObject).
; Same route and same answer as the old WBP_Accuse (POST /bp/accuse?game=&accused=, body = the reasoning):
;   verdict<t>outcome<t>ending title<t>ending text<t>can_retry     or     refused<t>why
; A refusal or no answer is not counted as an attempt: the player goes back to the page with the reason in plain words.
; The steps are three borders on one page; only one is visible at a time.

(event `Choose`
  (params (Id :type String) (Full :type String))
  (set `self.Accused` Id)
  (set `self.AccusedName` Full)
  (`TextBlock.SetText` (`self.Chosen`) (`KismetTextLibrary.Conv_StringToText` (`KismetStringLibrary.Concat_StrStr` (`KismetStringLibrary.Concat_StrStr` "You name " Full) "."))))

(event `self.BtnLucia.OnClicked`
  (`self.Choose` "lucia" "Lucia Vale"))

(event `self.BtnNico.OnClicked`
  (`self.Choose` "nico" "Nico Serra"))

(event `self.BtnEnzo.OnClicked`
  (`self.Choose` "enzo" "Enzo Rinaldi"))

; step: 1 who, 2 why, 3 say it
(event `ShowStep`
  (params (Step :type Integer))
  (`Widget.SetVisibility` (`self.StepWho`) "Collapsed")
  (`Widget.SetVisibility` (`self.StepWhy`) "Collapsed")
  (`Widget.SetVisibility` (`self.StepSay`) "Collapsed")
  (if (== Step 1)
    (`Widget.SetVisibility` (`self.StepWho`) "Visible")
    (else
      (if (== Step 2)
        (`Widget.SetVisibility` (`self.StepWhy`) "Visible")
        (else
          (`Widget.SetVisibility` (`self.StepSay`) "Visible"))))))

(event `self.BtnNext.OnClicked`
  (if (> (`KismetStringLibrary.Len` (`self.Accused`)) 0)
    (`TextBlock.SetText` (`self.WhyHead`) (`KismetTextLibrary.Conv_StringToText` (`KismetStringLibrary.Concat_StrStr` (`KismetStringLibrary.Concat_StrStr` "You name " (`self.AccusedName`)) ".")))
    (`TextBlock.SetText` (`self.WhyNote`) "")
    (`self.ShowStep` 2)
    (else
      (`TextBlock.SetText` (`self.Chosen`) "Name one of the three first."))))

(event `self.BtnChange.OnClicked`
  (`self.ShowStep` 1))

(event `self.BtnRead.OnClicked`
  (bind said (`KismetStringLibrary.TrimTrailing` (`KismetStringLibrary.Trim` (`KismetTextLibrary.Conv_TextToString` (`MultiLineEditableTextBox.GetText` (`self.Reason`))))))
  (if (> (`KismetStringLibrary.Len` said) 0)
    (`TextBlock.SetText` (`self.SayHead`) (`KismetTextLibrary.Conv_StringToText` (`KismetStringLibrary.Concat_StrStr` (`KismetStringLibrary.Concat_StrStr` "You name " (`self.AccusedName`)) ".")))
    (`TextBlock.SetText` (`self.SayReason`) (`KismetTextLibrary.Conv_StringToText` said))
    (`TextBlock.SetText` (`self.SayNote`) "")
    (`TextBlock.SetText` (`self.WhyNote`) "")
    (`Widget.SetIsEnabled` (`self.BtnSay`) true)
    (`Widget.SetIsEnabled` (`self.BtnEdit`) true)
    (`self.ShowStep` 3)
    (else
      (`TextBlock.SetText` (`self.WhyNote`) "Say how, when and why first."))))

(event `self.BtnEdit.OnClicked`
  (`self.ShowStep` 2))

(event `self.BtnSay.OnClicked`
  (bind gm (cast `/Game/Nocturne/Blueprints/BP_NocturneGameMode` (`GameplayStatics.GetGameMode`)))
  (`Widget.SetIsEnabled` (`self.BtnSay`) false)
  (`Widget.SetIsEnabled` (`self.BtnEdit`) false)
  (`TextBlock.SetText` (`self.SayNote`) "The room is very quiet.")
  (`GameplayStatics.PlaySound2D` :`Sound` "/Game/Nocturne/Audio/Stingers/ST_Accuse.ST_Accuse")
  (bind req (`HttpRequestProxyObject.CreateHttpRequestProxyObject`
    (`KismetStringLibrary.Concat_StrStr` (`KismetStringLibrary.Concat_StrStr` (`KismetStringLibrary.Concat_StrStr` (`KismetStringLibrary.Concat_StrStr` (`/Game/Nocturne/Blueprints/BP_NocturneGameMode.BrainUrl` (cast `/Game/Nocturne/Blueprints/BP_NocturneGameMode` (`GameplayStatics.GetGameMode`))) "/bp/accuse?game=") (`/Game/Nocturne/Blueprints/BP_NocturneGameMode.GameId` gm)) "&accused=") (`self.Accused`))
    "POST" (make `HttpHeader`) (`KismetStringLibrary.TrimTrailing` (`KismetStringLibrary.Trim` (`KismetTextLibrary.Conv_TextToString` (`MultiLineEditableTextBox.GetText` (`self.Reason`)))))))
  (set `self.Request` req)
  (add `HttpRequestProxyObject.OnRequestComplete` req (delegate `OnVerdict`)))

(event `OnVerdict`
  (params (Response :type String) (bSuccessful :type Boolean) (OutHeader :type "HttpHeader Structure"))
  (bind vf (`KismetStringLibrary.ParseIntoArray` Response "<t>" false))
  (if (and bSuccessful (`KismetStringLibrary.EqualEqual_StrStr` (`KismetArrayLibrary.Array_Get` vf 0) "verdict"))
    (bind pc (`UserWidget.GetOwningPlayer` self))
    (bind card (`|CreateWidget` :`Class` "/Game/Nocturne/UI/WBP_Ending.WBP_Ending_C" :`OwningPlayer` pc))
    (`/Game/Nocturne/UI/WBP_Ending.Show` card (`KismetArrayLibrary.Array_Get` vf 2) (`KismetArrayLibrary.Array_Get` vf 3) (`KismetStringLibrary.EqualEqual_StrStr` (`KismetArrayLibrary.Array_Get` vf 4) "1"))
    (`UserWidget.AddToViewport` card 30)
    (`WidgetBlueprintLibrary.SetInputMode_UIOnlyEx` pc card "DoNotLock" false)
    (`Widget.RemoveFromParent` self)
    (else
      (if bSuccessful
        (`TextBlock.SetText` (`self.WhyNote`) (`KismetTextLibrary.Conv_StringToText` (`KismetStringLibrary.Concat_StrStr` "Not yet:  " (`KismetArrayLibrary.Array_Get` vf 1))))
        (else
          (`TextBlock.SetText` (`self.WhyNote`) "No answer. The suspects' AI helper is not running on this PC.")))
      (`self.ShowStep` 2))))

(event `self.BtnBack.OnClicked`
  (`WidgetBlueprintLibrary.SetInputMode_GameOnly` (`UserWidget.GetOwningPlayer` self) false)   ; the notebook was put away, so nothing is open
  (set `PlayerController.bShowMouseCursor` (`UserWidget.GetOwningPlayer` self) false)
  (`Widget.RemoveFromParent` self))
