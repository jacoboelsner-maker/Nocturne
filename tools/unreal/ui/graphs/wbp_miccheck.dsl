; WBP_MicCheck: "Put on a headset". Write onto /Game/Nocturne/UI/WBP_MicCheck after build_ui.py (docs/SPEAKING.md).
; Variables (added by build_ui.py): Request, PollRequest (HttpRequestProxyObject), bChecking (Boolean),
; and bFromGame (Boolean, set by whoever opens the screen over the game itself: on closing, the mouse goes back to the villa).
; Two steps. "How are you listening?" sends the answer to the helper (POST /bp/listen/setup). Unless the answer was
; typing, the check then runs: the helper listens to the room, then to one spoken line, and this screen asks how it
; is going eight times a second and shows the helper's own words (tools/suspect_ear/session.py, VERDICTS and PHASES).
;   ear<t>way<t>chosen<t>engine<t>mic<t>checked<t>headset|speakers<t>talk key<t>problem<t>show what was heard
;   check<t>phase<t>level 0..100<t>verdict<t>message<t>what was heard<t>usable 0|1
; NOT yet run in the editor. Least sure: SetRenderScale on the bar (it grows from its middle), and Delay inside a
; widget graph (if the editor refuses it, use a looping timer on PollCheck instead).

(event `Setup`
  (params (How :type String))
  (bind req (`HttpRequestProxyObject.CreateHttpRequestProxyObject` (`KismetStringLibrary.Concat_StrStr` (`/Game/Nocturne/Blueprints/BP_NocturneGameMode.BrainUrl` (cast `/Game/Nocturne/Blueprints/BP_NocturneGameMode` (`GameplayStatics.GetGameMode`))) (`KismetStringLibrary.Concat_StrStr` "/bp/listen/setup?how=" How)) "POST" (make `HttpHeader`) ""))
  (set `self.Request` req)
  (add `HttpRequestProxyObject.OnRequestComplete` req (delegate `OnSetup`)))

(event `OnSetup`
  (params (Response :type String) (bSuccessful :type Boolean) (OutHeader :type "HttpHeader Structure"))
  (bind f (`KismetStringLibrary.ParseIntoArray` Response "<t>" false))
  (if (and bSuccessful (> (`KismetArrayLibrary.Array_Length` f) 8))
    (if (`KismetStringLibrary.EqualEqual_StrStr` (`KismetArrayLibrary.Array_Get` f 1) "type")
      (if (`KismetStringLibrary.EqualEqual_StrStr` (`KismetArrayLibrary.Array_Get` f 2) "type")
        (`self.Close`)                                  ; the player chose to type
        (else                                            ; speaking cannot work on this PC: say why, typing is offered
          (`self.ShowSay`)
          (`Widget.SetVisibility` (`self.BtnBegin`) "Collapsed")
          (`TextBlock.SetText` (`self.CheckLine`) (`KismetTextLibrary.Conv_StringToText` (`KismetArrayLibrary.Array_Get` f 8)))))
      (else
        (`self.StartCheck`)))
    (else
      (`self.ShowSay`)
      (`Widget.SetVisibility` (`self.BtnBegin`) "Collapsed")
      (`TextBlock.SetText` (`self.CheckLine`) "The suspects' helper is not running on this PC. You can type your questions."))))

(event `ShowSay`
  (`Widget.SetVisibility` (`self.StepHow`) "Collapsed")
  (`Widget.SetVisibility` (`self.StepSay`) "Visible"))

(event `StartCheck`
  (`self.ShowSay`)
  (`Widget.SetVisibility` (`self.BtnBegin`) "Collapsed")
  (`TextBlock.SetText` (`self.HeardLine`) "")
  (set `self.bChecking` true)
  (bind creq (`HttpRequestProxyObject.CreateHttpRequestProxyObject` (`KismetStringLibrary.Concat_StrStr` (`/Game/Nocturne/Blueprints/BP_NocturneGameMode.BrainUrl` (cast `/Game/Nocturne/Blueprints/BP_NocturneGameMode` (`GameplayStatics.GetGameMode`))) "/bp/listen/check") "POST" (make `HttpHeader`) ""))
  (set `self.PollRequest` creq)
  (add `HttpRequestProxyObject.OnRequestComplete` creq (delegate `OnCheck`)))

(event `PollCheck`
  (bind preq (`HttpRequestProxyObject.CreateHttpRequestProxyObject` (`KismetStringLibrary.Concat_StrStr` (`/Game/Nocturne/Blueprints/BP_NocturneGameMode.BrainUrl` (cast `/Game/Nocturne/Blueprints/BP_NocturneGameMode` (`GameplayStatics.GetGameMode`))) "/bp/listen/check") "GET" (make `HttpHeader`) ""))
  (set `self.PollRequest` preq)
  (add `HttpRequestProxyObject.OnRequestComplete` preq (delegate `OnCheck`)))

(event `OnCheck`
  (params (Response :type String) (bSuccessful :type Boolean) (OutHeader :type "HttpHeader Structure"))
  (bind c (`KismetStringLibrary.ParseIntoArray` Response "<t>" false))
  (if (and bSuccessful (> (`KismetArrayLibrary.Array_Length` c) 6))
    (`Widget.SetRenderScale` (`self.MeterFill`) (`KismetMathLibrary.MakeVector2D` (/ (`KismetStringLibrary.Conv_StringToDouble` (`KismetArrayLibrary.Array_Get` c 2)) 100.0) 1.0))
    (`TextBlock.SetText` (`self.CheckLine`) (`KismetTextLibrary.Conv_StringToText` (`KismetArrayLibrary.Array_Get` c 4)))
    (if (not (`KismetStringLibrary.IsEmpty` (`KismetArrayLibrary.Array_Get` c 5)))
      (`TextBlock.SetText` (`self.HeardLine`) (`KismetTextLibrary.Conv_StringToText` (`KismetStringLibrary.Concat_StrStr` "Heard:  " (`KismetArrayLibrary.Array_Get` c 5)))))
    (if (`KismetStringLibrary.EqualEqual_StrStr` (`KismetArrayLibrary.Array_Get` c 1) "done")
      (set `self.bChecking` false)
      (if (`KismetStringLibrary.EqualEqual_StrStr` (`KismetArrayLibrary.Array_Get` c 6) "1")
        (`Widget.SetVisibility` (`self.BtnBegin`) "Visible")))
    (else                                                ; the helper went away: stop asking
      (set `self.bChecking` false)
      (`TextBlock.SetText` (`self.CheckLine`) "The suspects' helper stopped answering. You can type your questions.")))
  (if (`self.bChecking`)
    (`KismetSystemLibrary.Delay` 0.12)
    (`self.PollCheck`)))

; Closing with a check still running shuts the microphone again.
(event `Close`
  (if (`self.bChecking`)
    (set `self.bChecking` false)
    (bind xreq (`HttpRequestProxyObject.CreateHttpRequestProxyObject` (`KismetStringLibrary.Concat_StrStr` (`/Game/Nocturne/Blueprints/BP_NocturneGameMode.BrainUrl` (cast `/Game/Nocturne/Blueprints/BP_NocturneGameMode` (`GameplayStatics.GetGameMode`))) "/bp/listen/check/cancel") "POST" (make `HttpHeader`) ""))
    (set `self.Request` xreq))
  (if (`self.bFromGame`)
    (bind pc (`UserWidget.GetOwningPlayer` self))
    (`WidgetBlueprintLibrary.SetInputMode_GameOnly` pc false)
    (set `PlayerController.bShowMouseCursor` pc false))
  (`Widget.RemoveFromParent` self))

(event `self.BtnHeadset.OnClicked`
  (`self.Setup` "headset"))

(event `self.BtnSpeakers.OnClicked`
  (`self.Setup` "speakers"))

(event `self.BtnType.OnClicked`
  (`self.Setup` "type"))

(event `self.BtnTypeInstead.OnClicked`
  (`self.Setup` "type"))

(event `self.BtnAgain.OnClicked`
  (if (not (`self.bChecking`))
    (`self.StartCheck`)))

(event `self.BtnBegin.OnClicked`
  (`self.Close`))
