; WBP_Title: the title screen. Write onto /Game/Nocturne/UI/WBP_Title after build_ui.py.
; Variables (added by build_ui.py): Request, SaveRequest (HttpRequestProxyObject), bReady, bHasSave (Boolean).
; Begin puts the title away and never opens the key screen: that is the "AI service" button and F2 only.
; The saved night (docs/release/SAVE_GAME.md): "Continue the night" shows only when the helper says a night was
; left unfinished, and Begin then asks once before a new night writes over it. NOT yet run in the editor.

(event `self.Construct`
  (`self.RefreshAi`)
  (`self.RefreshSave`))

; Is there a night to go back to?  save<t>0|1<t>one line to show beside Continue
(event `RefreshSave`
  (bind sreq (`HttpRequestProxyObject.CreateHttpRequestProxyObject` (`KismetStringLibrary.Concat_StrStr` (`/Game/Nocturne/Blueprints/BP_NocturneGameMode.BrainUrl` (cast `/Game/Nocturne/Blueprints/BP_NocturneGameMode` (`GameplayStatics.GetGameMode`))) "/bp/save") "GET" (make `HttpHeader`) ""))
  (set `self.SaveRequest` sreq)
  (add `HttpRequestProxyObject.OnRequestComplete` sreq (delegate `OnSave`)))

(event `OnSave`
  (params (Response :type String) (bSuccessful :type Boolean) (OutHeader :type "HttpHeader Structure"))
  (if bSuccessful
    (bind sf (`KismetStringLibrary.ParseIntoArray` Response "<t>" false))
    (if (and (> (`KismetArrayLibrary.Array_Length` sf) 2) (`KismetStringLibrary.EqualEqual_StrStr` (`KismetArrayLibrary.Array_Get` sf 1) "1"))
      (set `self.bHasSave` true)
      (`TextBlock.SetText` (`self.SaveLine`) (`KismetTextLibrary.Conv_StringToText` (`KismetArrayLibrary.Array_Get` sf 2)))
      (`Widget.SetVisibility` (`self.ContinueRow`) "Visible"))))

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
    ; the fifth field is the free AI's state on this PC: ready, loading, asleep, or empty when a key is used
    (bind st (select `bool` (> (`KismetArrayLibrary.Array_Length` f) 4) :`false` "" :`true` (`KismetArrayLibrary.Array_Get` f 4)))
    (if (`self.bReady`)
      (if (or (`KismetStringLibrary.EqualEqual_StrStr` st "loading") (`KismetStringLibrary.EqualEqual_StrStr` st "asleep"))
        (`TextBlock.SetText` (`self.AiLine`) "the AI on this PC is getting ready")
        (`KismetSystemLibrary.Delay` 2.0)
        (`self.RefreshAi`)        ; asked again until it is ready
        (else
          (if (`KismetStringLibrary.EqualEqual_StrStr` st "ready")
            (`TextBlock.SetText` (`self.AiLine`) "the AI on this PC")
            (else
              (`TextBlock.SetText` (`self.AiLine`) (`KismetTextLibrary.Conv_StringToText` (`KismetArrayLibrary.Array_Get` f 3)))))))
      (else
        (`TextBlock.SetText` (`self.AiLine`) "no key yet")))
    (else
      (`TextBlock.SetText` (`self.AiLine`) "the AI helper is not running"))))

; With a night already kept, Begin asks first; the question's own button begins.
(event `self.BtnBegin.OnClicked`
  (if (`self.bHasSave`)
    (`Widget.SetVisibility` (`self.NewNight`) "Visible")
    (else
      (`self.Begin`))))

(event `self.BtnNewNight.OnClicked`
  (`self.Begin`))

(event `self.BtnKeepNight.OnClicked`
  (`Widget.SetVisibility` (`self.NewNight`) "Collapsed"))

; The night that was left: the detective asks the helper for it and stands where it says; the title goes away as for Begin.
(event `self.BtnContinue.OnClicked`
  (bind cdet (cast `/Game/Nocturne/Blueprints/BP_Detective` (`GameplayStatics.GetPlayerPawn` :`PlayerIndex` 0)))
  (`/Game/Nocturne/Blueprints/BP_Detective.ContinueNight` cdet)
  (`self.Begin`))

(event `Begin`
  (bind pc (`UserWidget.GetOwningPlayer` self))
  (`WidgetBlueprintLibrary.SetInputMode_GameOnly` pc false)
  (set `PlayerController.bShowMouseCursor` pc false)
  (`Widget.RemoveFromParent` self)
  ; the key screen never opens by itself: the AI on this PC answers with no key
  ; the walking view: the aim dot, the label under it, the Inspector's card (docs/FIRST_NIGHT.md)
  (`/Game/Nocturne/Blueprints/BP_Detective.BeginWalking` (cast `/Game/Nocturne/Blueprints/BP_Detective` (`GameplayStatics.GetPlayerPawn` :`PlayerIndex` 0)))
  ; Arturo's toast as captions, on a new night only (tools/unreal/first_night/bp_detective_walk.dsl)
  (`/Game/Nocturne/Blueprints/BP_Detective.PlayOpening` (cast `/Game/Nocturne/Blueprints/BP_Detective` (`GameplayStatics.GetPlayerPawn` :`PlayerIndex` 0)))
  ; "Put on a headset": once, if the player means to speak and the microphone was never checked (docs/SPEAKING.md)
  (`/Game/Nocturne/Blueprints/BP_Detective.MaybeMicCheck` (cast `/Game/Nocturne/Blueprints/BP_Detective` (`GameplayStatics.GetPlayerPawn` :`PlayerIndex` 0))))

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
