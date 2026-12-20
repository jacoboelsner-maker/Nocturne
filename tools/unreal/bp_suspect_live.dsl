(event `Ask`
  (params (Question :type String) (Present :type String))
  (if (not (`self.bBusy`))
    (set `self.bBusy` true)
    (set `self.bTurnDone` false)
    (set `self.Spoken` "")
    (set `self.PollFrom` 0)
    (set `self.PollFails` 0)
    (bind gm (cast `/Game/Nocturne/Blueprints/BP_NocturneGameMode` (`GameplayStatics.GetGameMode`)))
    (set `self.BrainUrl` (`/Game/Nocturne/Blueprints/BP_NocturneGameMode.BrainUrl` gm))
    (`TextBlock.SetText` (`/Game/Nocturne/UI/WBP_Interview.SuspectLine` (`self.ActiveWidget`)) "...")
    (bind req (`HttpRequestProxyObject.CreateHttpRequestProxyObject`
      (`KismetStringLibrary.Concat_StrStr` (`KismetStringLibrary.Concat_StrStr` (`KismetStringLibrary.Concat_StrStr` (`KismetStringLibrary.Concat_StrStr` (`self.BrainUrl`) "/bp/turn?game=") (`/Game/Nocturne/Blueprints/BP_NocturneGameMode.GameId` gm)) "&suspect=") (`KismetStringLibrary.Concat_StrStr` (`KismetStringLibrary.Concat_StrStr` (`self.SuspectId`) "&present=") Present))
      "POST" (make `HttpHeader`) Question))
    (set `self.Request` req)
    (add `HttpRequestProxyObject.OnRequestComplete` req (delegate `OnTurnStarted`))))

(event `OnTurnStarted`
  (params (Response :type String) (bSuccessful :type Boolean) (OutHeader :type "HttpHeader Structure"))
  (if (and bSuccessful (< (`KismetStringLibrary.Len` Response) 40))
    (set `self.TurnId` Response)
    (`self.Poll`)
    (else
      (set `self.bBusy` false)
      (`TextBlock.SetText` (`/Game/Nocturne/UI/WBP_Interview.SuspectLine` (`self.ActiveWidget`)) "(No answer. The suspects' AI helper is not running on this PC.)"))))

(event `Poll`
  (bind req2 (`HttpRequestProxyObject.CreateHttpRequestProxyObject`
    (`KismetStringLibrary.Concat_StrStr`
      (`KismetStringLibrary.Concat_StrStr`
        (`KismetStringLibrary.Concat_StrStr` (`KismetStringLibrary.Concat_StrStr` (`self.BrainUrl`) "/bp/poll?turn=") (`self.TurnId`))
        "&from=")
      (`KismetStringLibrary.Conv_IntToString` (`self.PollFrom`)))
    "GET" (make `HttpHeader`) ""))
  (set `self.Request` req2)
  (add `HttpRequestProxyObject.OnRequestComplete` req2 (delegate `OnPolled`)))

(event `OnPolled`
  (params (Response :type String) (bSuccessful :type Boolean) (OutHeader :type "HttpHeader Structure"))
  (if bSuccessful
    (set `self.PollFails` 0)
    (for row (`KismetStringLibrary.ParseIntoArray` Response "<br>" true)
      (bind f (`KismetStringLibrary.ParseIntoArray` row "<t>" false))
      (bind kind (`KismetArrayLibrary.Array_Get` f 0))
      (if (`KismetStringLibrary.EqualEqual_StrStr` kind "next")
        (set `self.PollFrom` (`KismetStringLibrary.Conv_StringToInt` (`KismetArrayLibrary.Array_Get` f 1)))
        (set `self.bTurnDone` (`KismetStringLibrary.EqualEqual_StrStr` (`KismetArrayLibrary.Array_Get` f 2) "1")))
      (if (`KismetStringLibrary.EqualEqual_StrStr` kind "say")
        (set `self.Spoken` (`KismetStringLibrary.Concat_StrStr` (`KismetStringLibrary.Concat_StrStr` (`self.Spoken`) " ") (`KismetArrayLibrary.Array_Get` f 1)))
        (`TextBlock.SetText` (`/Game/Nocturne/UI/WBP_Interview.SuspectLine` (`self.ActiveWidget`)) (`KismetTextLibrary.Conv_StringToText` (`self.Spoken`))))
      (if (`KismetStringLibrary.EqualEqual_StrStr` kind "note")
        (`TextBlock.SetText` (`/Game/Nocturne/UI/WBP_Interview.Notes` (`self.ActiveWidget`))
          (`KismetTextLibrary.Conv_StringToText` (`KismetStringLibrary.Concat_StrStr` "Notebook:  " (`KismetArrayLibrary.Array_Get` f 2)))))
      (if (`KismetStringLibrary.EqualEqual_StrStr` kind "reveal")
        (`/Game/Nocturne/Blueprints/BP_NocturneGameMode.Reveal` (cast `/Game/Nocturne/Blueprints/BP_NocturneGameMode` (`GameplayStatics.GetGameMode`)) (`KismetArrayLibrary.Array_Get` f 1)))
      (if (`KismetStringLibrary.EqualEqual_StrStr` kind "problem")
        (`TextBlock.SetText` (`/Game/Nocturne/UI/WBP_Interview.SuspectLine` (`self.ActiveWidget`))
          (`KismetTextLibrary.Conv_StringToText` (`KismetStringLibrary.Concat_StrStr` (`KismetStringLibrary.Concat_StrStr` (`KismetArrayLibrary.Array_Get` f 3) "  ") (`KismetArrayLibrary.Array_Get` f 4))))))
    (else
      ; one lost poll must not lose the turn: a reveal is sent once, at its end
      (set `self.PollFails` (+ (`self.PollFails`) 1))
      (if (> (`self.PollFails`) 8)
        (set `self.bTurnDone` true))))
  (if (`self.bTurnDone`)   ; keep asking until the answer is whole, also when the player has walked off: the reveal comes last
    (set `self.bBusy` false)
    (else
      (`KismetSystemLibrary.Delay` 0.12)
      (`self.Poll`))))
