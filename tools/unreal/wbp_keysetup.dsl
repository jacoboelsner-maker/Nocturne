(event `self.BtnSave.OnClicked`
  (bind typed (`KismetTextLibrary.Conv_TextToString` (`EditableTextBox.GetText` (`self.KeyBox`))))
  (if (== (`KismetStringLibrary.Len` typed) 0)
    (`TextBlock.SetText` (`self.Status`) "Paste your key into the box first.")
    (else
      (`TextBlock.SetText` (`self.Status`) "Testing the key. This takes a few seconds...")
      (bind req (`HttpRequestProxyObject.CreateHttpRequestProxyObject`
        (`KismetStringLibrary.Concat_StrStr`
          (`KismetStringLibrary.Concat_StrStr` (`KismetStringLibrary.Concat_StrStr` (`/Game/Nocturne/Blueprints/BP_NocturneGameMode.BrainUrl` (cast `/Game/Nocturne/Blueprints/BP_NocturneGameMode` (`GameplayStatics.GetGameMode`))) "/bp/key?service=") (`KismetStringLibrary.ToLower` (`ComboBoxString.GetSelectedOption` (`self.Service`))))
          "&model=fast")
        "POST" (make `HttpHeader`) typed))
      (set `self.Request` req)
      (add `HttpRequestProxyObject.OnRequestComplete` req (delegate `OnSaved`)))))

(event `OnSaved`
  (params (Response :type String) (bSuccessful :type Boolean) (OutHeader :type "HttpHeader Structure"))
  (if bSuccessful
    (bind f (`KismetStringLibrary.ParseIntoArray` Response "<t>" false))
    (if (`KismetStringLibrary.EqualEqual_StrStr` (`KismetArrayLibrary.Array_Get` f 0) "ok")
      (`EditableTextBox.SetText` (`self.KeyBox`) "")
      (`TextBlock.SetText` (`self.Status`) (`KismetTextLibrary.Conv_StringToText` (`KismetStringLibrary.Concat_StrStr` "The key works. " (`KismetArrayLibrary.Array_Get` f 1))))
      (else
        (`TextBlock.SetText` (`self.Status`) (`KismetTextLibrary.Conv_StringToText` (`KismetStringLibrary.Concat_StrStr` (`KismetStringLibrary.Concat_StrStr` (`KismetArrayLibrary.Array_Get` f 1) "  ") (`KismetArrayLibrary.Array_Get` f 2))))))
    (else
      (`TextBlock.SetText` (`self.Status`) "The suspects' AI helper is not running on this PC, so the key could not be tested."))))

(event `self.BtnClose.OnClicked`
  (bind pc (`UserWidget.GetOwningPlayer` self))
  (`WidgetBlueprintLibrary.SetInputMode_GameOnly` pc false)
  (set `PlayerController.bShowMouseCursor` pc false)
  (`Widget.RemoveFromParent` self))