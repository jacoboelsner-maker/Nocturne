; BP_Suspect additions: the detective speaks. Write onto /Game/Nocturne/Blueprints/BP_Suspect AFTER
; tools/unreal/bp_suspect.dsl and bp_suspect_live.dsl (entries here are new; nothing there is replaced).
; Guide: docs/SPEAKING.md. Routes: tools/suspect_ear/door.py. NOT yet run in the editor.
; Variables (added by build_ui.py): EarRequest, EarPollRequest, EarKeyRequest (HttpRequestProxyObject), bEarOn,
; bEarPolling, bShowHeard (Boolean), EarFrom (Integer), PendingQuestion, PendingHeard (String).
;
; TWO LINES TO ADD BY HAND in bp_suspect.dsl (that file is the PC session's):
;   at the end of BeginInterview:    (`self.StartListening`)
;   at the start of EndInterview:    (`self.StopListening`)
; Nothing else changes: a spoken question goes through the same Ask as a typed one. Its second argument is
; put straight after "&present=" in the address, so "&heard=<id>" rides on it and tells the helper which
; spoken question this is (its tone, whether it cut in).
;
; While an interview is open this asks the helper ten times a second what the microphone heard:
;   next<t>N<t>off|idle|hearing|working<t>level<t>a line to show
;   hearing<t>cut 0|1      the player began to speak (cut 1: while the suspect was speaking)
;   heard<t>id<t>text<t>tone
;   missed<t>message       problem<t>title<t>message       silence<t>id<t>ms
; "speaking" tells the helper the suspect's answer is awaited or on screen. Once the suspects have voices
; (docs/VOICE_PIPELINE.md step 9) it must mean "a clip is playing", and "hearing<t>1" must stop that clip.
; A "silence" line is not acted on yet: the suspects' side must first answer a turn with no words
; (tools/suspect_brain/spoken.py, another thread's work). When it does: Ask "" with "&heard=<id>".
; Least sure in the editor: Key events on an Actor that has had EnableInput, with the interview widget focused
; in Game and UI mode; and whether the widget itself can take focus (if not, set Is Focusable on WBP_Interview).

(event `StartListening`
  (set `self.PendingQuestion` "")
  (bind req (`HttpRequestProxyObject.CreateHttpRequestProxyObject` (`KismetStringLibrary.Concat_StrStr` (`/Game/Nocturne/Blueprints/BP_NocturneGameMode.BrainUrl` (cast `/Game/Nocturne/Blueprints/BP_NocturneGameMode` (`GameplayStatics.GetGameMode`))) "/bp/listen/open") "POST" (make `HttpHeader`) ""))
  (set `self.EarRequest` req)
  (add `HttpRequestProxyObject.OnRequestComplete` req (delegate `OnEarOpened`)))

; ear<t>way<t>chosen<t>engine<t>mic<t>checked<t>headset|speakers<t>talk key<t>problem<t>show what was heard 0|1
(event `OnEarOpened`
  (params (Response :type String) (bSuccessful :type Boolean) (OutHeader :type "HttpHeader Structure"))
  (bind f (`KismetStringLibrary.ParseIntoArray` Response "<t>" false))
  (if (and (and bSuccessful (`self.bInInterview`)) (> (`KismetArrayLibrary.Array_Length` f) 9))
    (if (`KismetStringLibrary.EqualEqual_StrStr` (`KismetArrayLibrary.Array_Get` f 1) "type")
      ; typing: the line says why if speaking was wanted and cannot work here; the text box keeps the keyboard
      (`TextBlock.SetText` (`/Game/Nocturne/UI/WBP_Interview.EarLine` (`self.ActiveWidget`)) (`KismetTextLibrary.Conv_StringToText` (`KismetArrayLibrary.Array_Get` f 8)))
      (else
        (set `self.bEarOn` true)
        (set `self.EarFrom` 0)
        (set `self.bShowHeard` (`KismetStringLibrary.EqualEqual_StrStr` (`KismetArrayLibrary.Array_Get` f 9) "1"))
        ; the keyboard leaves the text box, so the talk key is a key and not a space; a click on the line types
        (`WidgetBlueprintLibrary.SetInputMode_GameAndUIEx` (`self.InterviewPC`) (`self.ActiveWidget`) :`InMouseLockMode` "DoNotLock" :`bHideCursorDuringCapture` false)
        (`Actor.EnableInput` self (`self.InterviewPC`))
        (`self.EarPoll`)))))

(event `EarPoll`
  (if (and (`self.bEarOn`) (not (`self.bEarPolling`)))
    (set `self.bEarPolling` true)
    (bind preq (`HttpRequestProxyObject.CreateHttpRequestProxyObject`
      (`KismetStringLibrary.Concat_StrStr` (`/Game/Nocturne/Blueprints/BP_NocturneGameMode.BrainUrl` (cast `/Game/Nocturne/Blueprints/BP_NocturneGameMode` (`GameplayStatics.GetGameMode`))) (`KismetStringLibrary.Concat_StrStr` (`KismetStringLibrary.Concat_StrStr` (`KismetStringLibrary.Concat_StrStr` "/bp/listen/poll?from=" (`KismetStringLibrary.Conv_IntToString` (`self.EarFrom`))) "&speaking=") (`KismetStringLibrary.Conv_BoolToString` (`self.bBusy`))))
      "GET" (make `HttpHeader`) ""))
    (set `self.EarPollRequest` preq)
    (add `HttpRequestProxyObject.OnRequestComplete` preq (delegate `OnEarPolled`))))

(event `OnEarPolled`
  (params (Response :type String) (bSuccessful :type Boolean) (OutHeader :type "HttpHeader Structure"))
  (set `self.bEarPolling` false)
  (if (and bSuccessful (`self.bEarOn`))
    (for row (`KismetStringLibrary.ParseIntoArray` Response "<br>" true)
      (bind e (`KismetStringLibrary.ParseIntoArray` row "<t>" false))
      (bind kind (`KismetArrayLibrary.Array_Get` e 0))
      (if (and (`KismetStringLibrary.EqualEqual_StrStr` kind "next") (> (`KismetArrayLibrary.Array_Length` e) 4))
        (set `self.EarFrom` (`KismetStringLibrary.Conv_StringToInt` (`KismetArrayLibrary.Array_Get` e 1)))
        (`TextBlock.SetText` (`/Game/Nocturne/UI/WBP_Interview.EarLine` (`self.ActiveWidget`)) (`KismetTextLibrary.Conv_StringToText` (`KismetArrayLibrary.Array_Get` e 4))))
      (if (and (`KismetStringLibrary.EqualEqual_StrStr` kind "heard") (> (`KismetArrayLibrary.Array_Length` e) 2))
        (set `self.PendingHeard` (`KismetArrayLibrary.Array_Get` e 1))
        (set `self.PendingQuestion` (`KismetArrayLibrary.Array_Get` e 2))
        (if (`self.bShowHeard`)
          (`TextBlock.SetText` (`/Game/Nocturne/UI/WBP_Interview.HeardLine` (`self.ActiveWidget`)) (`KismetTextLibrary.Conv_StringToText` (`KismetStringLibrary.Concat_StrStr` "You:  " (`KismetArrayLibrary.Array_Get` e 2))))))
      (if (and (or (`KismetStringLibrary.EqualEqual_StrStr` kind "missed") (`KismetStringLibrary.EqualEqual_StrStr` kind "problem")) (> (`KismetArrayLibrary.Array_Length` e) 1))
        (`TextBlock.SetText` (`/Game/Nocturne/UI/WBP_Interview.HeardLine` (`self.ActiveWidget`)) (`KismetTextLibrary.Conv_StringToText` (`KismetArrayLibrary.Array_Get` e (- (`KismetArrayLibrary.Array_Length` e) 1)))))))
  ; a question heard while the last answer was still coming waits here until the suspect can be asked
  (if (and (and (`self.bEarOn`) (not (`self.bBusy`))) (not (`KismetStringLibrary.IsEmpty` (`self.PendingQuestion`))))
    (bind q (`self.PendingQuestion`))
    (set `self.PendingQuestion` "")
    (`self.Ask` q (`KismetStringLibrary.Concat_StrStr` "&heard=" (`self.PendingHeard`))))
  (if (`self.bEarOn`)
    (`KismetSystemLibrary.Delay` 0.1)
    (`self.EarPoll`)))

(event `StopListening`
  (if (`self.bEarOn`)
    (set `self.bEarOn` false)
    (`Actor.DisableInput` self (`self.InterviewPC`)))
  (bind creq (`HttpRequestProxyObject.CreateHttpRequestProxyObject` (`KismetStringLibrary.Concat_StrStr` (`/Game/Nocturne/Blueprints/BP_NocturneGameMode.BrainUrl` (cast `/Game/Nocturne/Blueprints/BP_NocturneGameMode` (`GameplayStatics.GetGameMode`))) "/bp/listen/close") "POST" (make `HttpHeader`) ""))
  (set `self.EarRequest` creq))

; "Hold a key to speak". The helper ignores these in the other two ways of talking.
(event `EarKey`
  (params (Path :type String))
  (if (`self.bEarOn`)
    (bind kreq (`HttpRequestProxyObject.CreateHttpRequestProxyObject` (`KismetStringLibrary.Concat_StrStr` (`/Game/Nocturne/Blueprints/BP_NocturneGameMode.BrainUrl` (cast `/Game/Nocturne/Blueprints/BP_NocturneGameMode` (`GameplayStatics.GetGameMode`))) Path) "POST" (make `HttpHeader`) ""))
    (set `self.EarKeyRequest` kreq)))

; The hold-to-speak key is the player's (D59; IA_Talk in IMC_Nocturne, Space Bar until they change it).
; The Key|SpaceBar entry this replaced is deleted at the end of this file.
(event `EnhancedInput|/Game/Nocturne/Input/IA_Talk`
  (params (ActionValue :type Boolean))
  (:`Started` (`self.EarKey` "/bp/listen/down"))
  (:`Completed` (`self.EarKey` "/bp/listen/up")))

; With the keyboard off the text box, Escape no longer reaches it: leave from here.
(event `Key|Escape`
  (params (Key))
  (:`Pressed`
    (if (`self.bEarOn`)
      (`self.EndInterview`))))

; The key event the player's talk key replaced (D59). Deleting one that is already gone only warns.
(event `Key|SpaceBar` :!delete)
