(event `self.BtnLucia.OnClicked`
  (set `self.Accused` "lucia")
  (`TextBlock.SetText` (`self.Chosen`) "You name Lucia Vale."))

(event `self.BtnNico.OnClicked`
  (set `self.Accused` "nico")
  (`TextBlock.SetText` (`self.Chosen`) "You name Nico Serra."))

(event `self.BtnEnzo.OnClicked`
  (set `self.Accused` "enzo")
  (`TextBlock.SetText` (`self.Chosen`) "You name Enzo Rinaldi."))

(event `self.BtnSubmit.OnClicked`
  (if (> (`KismetStringLibrary.Len` (`self.Accused`)) 0)
    (bind gm (cast `/Game/Nocturne/Blueprints/BP_NocturneGameMode` (`GameplayStatics.GetGameMode`)))
    (`TextBlock.SetText` (`self.VerdictTitle`) "")
    (`TextBlock.SetText` (`self.VerdictText`) "...")
    (bind req (`HttpRequestProxyObject.CreateHttpRequestProxyObject`
      (`KismetStringLibrary.Concat_StrStr` (`KismetStringLibrary.Concat_StrStr` (`KismetStringLibrary.Concat_StrStr` (`KismetStringLibrary.Concat_StrStr` (`/Game/Nocturne/Blueprints/BP_NocturneGameMode.BrainUrl` (cast `/Game/Nocturne/Blueprints/BP_NocturneGameMode` (`GameplayStatics.GetGameMode`))) "/bp/accuse?game=") (`/Game/Nocturne/Blueprints/BP_NocturneGameMode.GameId` gm)) "&accused=") (`self.Accused`))
      "POST" (make `HttpHeader`) (`KismetTextLibrary.Conv_TextToString` (`MultiLineEditableTextBox.GetText` (`self.Reason`)))))
    (set `self.Request` req)
    (add `HttpRequestProxyObject.OnRequestComplete` req (delegate `OnVerdict`))
    (else
      (`TextBlock.SetText` (`self.VerdictText`) "Name one of the three first."))))

(event `OnVerdict`
  (params (Response :type String) (bSuccessful :type Boolean) (OutHeader :type "HttpHeader Structure"))
  (bind vf (`KismetStringLibrary.ParseIntoArray` Response "<t>" false))
  (if (and bSuccessful (`KismetStringLibrary.EqualEqual_StrStr` (`KismetArrayLibrary.Array_Get` vf 0) "verdict"))
    (`TextBlock.SetText` (`self.VerdictTitle`) (`KismetTextLibrary.Conv_StringToText` (`KismetArrayLibrary.Array_Get` vf 2)))
    (`TextBlock.SetText` (`self.VerdictText`) (`KismetTextLibrary.Conv_StringToText` (`KismetArrayLibrary.Array_Get` vf 3)))
    (if (`KismetStringLibrary.EqualEqual_StrStr` (`KismetArrayLibrary.Array_Get` vf 4) "1")
      (`TextBlock.SetText` (`self.Sub`) "You may make your case once more before dawn.")
      (else
        (`TextBlock.SetText` (`self.Sub`) "The case is closed.")
        (`Widget.SetIsEnabled` (`self.BtnSubmit`) false)
        (`Widget.SetIsEnabled` (`self.BtnLucia`) false)
        (`Widget.SetIsEnabled` (`self.BtnNico`) false)
        (`Widget.SetIsEnabled` (`self.BtnEnzo`) false)))
    (else
      (`TextBlock.SetText` (`self.VerdictTitle`) "")
      (if bSuccessful
        (`TextBlock.SetText` (`self.VerdictText`) (`KismetTextLibrary.Conv_StringToText` (`KismetStringLibrary.Concat_StrStr` "Not yet:  " (`KismetArrayLibrary.Array_Get` vf 1))))
        (else
          (`TextBlock.SetText` (`self.VerdictText`) "No answer. The suspects' AI helper is not running on this PC."))))))

(event `self.BtnBack.OnClicked`
  (`WidgetBlueprintLibrary.SetInputMode_GameAndUIEx` (`UserWidget.GetOwningPlayer` self) :`InMouseLockMode` "DoNotLock" :`bHideCursorDuringCapture` false)
  (`Widget.RemoveFromParent` self))
