(event `Toggle`
  (if (`Widget.IsVisible` (`self.Panel`))
    (`Widget.SetVisibility` (`self.Panel`) "Collapsed")
    (else
      (`Widget.SetVisibility` (`self.Panel`) "HitTestInvisible")
      (`self.Refresh`))))

(event `Refresh`
  (bind gm (cast `/Game/Nocturne/Blueprints/BP_NocturneGameMode` (`GameplayStatics.GetGameMode`)))
  (bind req (`HttpRequestProxyObject.CreateHttpRequestProxyObject`
    (`KismetStringLibrary.Concat_StrStr` "http://127.0.0.1:8765/bp/notebook?game=" (`/Game/Nocturne/Blueprints/BP_NocturneGameMode.GameId` gm))
    "GET" (make `HttpHeader`) ""))
  (set `self.Request` req)
  (add `HttpRequestProxyObject.OnRequestComplete` req (delegate `OnNotebook`)))

(event `OnNotebook`
  (params (Response :type String) (bSuccessful :type Boolean) (OutHeader :type "HttpHeader Structure"))
  (if bSuccessful
    (`TextBlock.SetText` (`self.Body`) (`KismetTextLibrary.Conv_StringToText` Response))))

(event `ShowToast`
  (params (Message :type String))
  (`TextBlock.SetText` (`self.Toast`) (`KismetTextLibrary.Conv_StringToText` Message))
  (if (`Widget.IsVisible` (`self.Panel`))
    (`self.Refresh`))
  (`KismetSystemLibrary.RetriggerableDelay` 6.0)
  (`TextBlock.SetText` (`self.Toast`) ""))