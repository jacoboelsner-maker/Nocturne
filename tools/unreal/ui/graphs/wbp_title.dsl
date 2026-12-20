; WBP_Title: the title screen. Write onto /Game/Nocturne/UI/WBP_Title after build_ui.py.
; Variables (added by build_ui.py): Request (HttpRequestProxyObject), bReady (Boolean).
; Begin puts the title away; with no AI key saved it then opens the key screen (docs/AI_KEY_SETUP.md section 1).

(event `self.Construct`
  (`self.RefreshAi`))

; Asked again by the key screen when it closes over the title, so a key saved there shows at once.
(event `RefreshAi`
  (bind req (`HttpRequestProxyObject.CreateHttpRequestProxyObject` (`KismetStringLibrary.Concat_StrStr` (`/Game/Nocturne/Blueprints/BP_NocturneGameMode.BrainUrl` (cast `/Game/Nocturne/Blueprints/BP_NocturneGameMode` (`GameplayStatics.GetGameMode`))) "/bp/ai") "GET" (make `HttpHeader`) ""))
  (set `self.Request` req)
  (add `HttpRequestProxyObject.OnRequestComplete` req (delegate `OnAi`)))

(event `OnAi`
  (params (Response :type String) (bSuccessful :type Boolean) (OutHeader :type "HttpHeader Structure"))
  (if bSuccessful
    (bind first (`KismetArrayLibrary.Array_Get` (`KismetStringLibrary.ParseIntoArray` Response "<br>" true) 0))
    (bind f (`KismetStringLibrary.ParseIntoArray` first "<t>" false))
    (set `self.bReady` (`KismetStringLibrary.EqualEqual_StrStr` (`KismetArrayLibrary.Array_Get` f 1) "1"))
    (if (`self.bReady`)
      (`TextBlock.SetText` (`self.AiLine`) (`KismetTextLibrary.Conv_StringToText` (`KismetArrayLibrary.Array_Get` f 3)))
      (else
        (`TextBlock.SetText` (`self.AiLine`) "no key yet")))
    (else
      (`TextBlock.SetText` (`self.AiLine`) "the AI helper is not running"))))

(event `self.BtnBegin.OnClicked`
  (bind pc (`UserWidget.GetOwningPlayer` self))
  (`WidgetBlueprintLibrary.SetInputMode_GameOnly` pc false)
  (set `PlayerController.bShowMouseCursor` pc false)
  (`Widget.RemoveFromParent` self)
  (if (not (`self.bReady`))
    (bind det (cast `/Game/Nocturne/Blueprints/BP_Detective` (`GameplayStatics.GetPlayerPawn` :`PlayerIndex` 0)))
    (`/Game/Nocturne/Blueprints/BP_Detective.OpenKeyScreen` det)))

(event `self.BtnAI.OnClicked`
  (bind det2 (cast `/Game/Nocturne/Blueprints/BP_Detective` (`GameplayStatics.GetPlayerPawn` :`PlayerIndex` 0)))
  (`/Game/Nocturne/Blueprints/BP_Detective.OpenKeyScreen` det2))

(event `self.BtnQuit.OnClicked`
  (`KismetSystemLibrary.QuitGame` (`UserWidget.GetOwningPlayer` self) "Quit" false))

; Settings opens over this screen and is removed by its own Done; this screen stays as it is underneath.
(event `self.BtnSettings.OnClicked`
  (bind spc (`UserWidget.GetOwningPlayer` self))
  (bind sw (`|CreateWidget` :`Class` "/Game/Nocturne/UI/WBP_Settings.WBP_Settings_C" :`OwningPlayer` spc))
  (`UserWidget.AddToViewport` sw 12)
  (`WidgetBlueprintLibrary.SetInputMode_UIOnlyEx` spc sw "DoNotLock" false))

; Credits opens over this screen and is removed by its own Back.
(event `self.BtnCredits.OnClicked`
  (bind cpc (`UserWidget.GetOwningPlayer` self))
  (bind cw (`|CreateWidget` :`Class` "/Game/Nocturne/UI/WBP_Credits.WBP_Credits_C" :`OwningPlayer` cpc))
  (`UserWidget.AddToViewport` cw 12)
  (`WidgetBlueprintLibrary.SetInputMode_UIOnlyEx` cpc cw "DoNotLock" false))
