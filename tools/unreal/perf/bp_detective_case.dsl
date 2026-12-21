; BP_Detective: a scripted night, for testing the packaged game from the title to the ending.
; Only when the game is started with -NocturneCase, and only while the helper hands out steps: it reads them
; from a file a test names (tools/suspect_brain/script.py) and a released helper answers "off" at the first asking,
; which stops the timer for good. Every second and a half the detective reports what is on screen and is handed
; one thing to do, carried out through the same events the player's clicks reach.
; Variables: CaseRequest (Object), CaseSaw (String), CaseHold (Boolean). Started by TourMaybe (bp_detective_tour.dsl).
(event `CaseStep`
  (bind kgm (cast `/Game/Nocturne/Blueprints/BP_NocturneGameMode` (`GameplayStatics.GetGameMode`)))
  (bind (kx _ky _kz) (`KismetMathLibrary.BreakVector` (`Actor.K2_GetActorLocation` self)))
  (set `self.CaseHold` false)
  (set `self.CaseSaw` (`KismetStringLibrary.Concat_StrStr` "x=" (`KismetStringLibrary.Conv_IntToString` (`KismetMathLibrary.Round` kx))))
  (for ks (`GameplayStatics.GetAllActorsOfClass` :`ActorClass` "/Game/Nocturne/Blueprints/BP_Suspect.BP_Suspect_C")
    (bind ksu (cast `/Game/Nocturne/Blueprints/BP_Suspect` ks))
    (if (`/Game/Nocturne/Blueprints/BP_Suspect.bBusy` ksu)
      (set `self.CaseHold` true))
    (if (`/Game/Nocturne/Blueprints/BP_Suspect.bInInterview` ksu)
      (set `self.CaseSaw` (`KismetStringLibrary.Concat_StrStr` (`KismetStringLibrary.Concat_StrStr` (`KismetStringLibrary.Concat_StrStr` (`KismetStringLibrary.Concat_StrStr` (`self.CaseSaw`) "|with=") (`/Game/Nocturne/Blueprints/BP_Suspect.SuspectId` ksu)) "|spoken=") (`KismetStringLibrary.Conv_IntToString` (`KismetStringLibrary.Len` (`/Game/Nocturne/Blueprints/BP_Suspect.Spoken` ksu)))))))
  (for kt (`WidgetBlueprintLibrary.GetAllWidgetsOfClass` :`WidgetClass` "/Game/Nocturne/UI/WBP_Title.WBP_Title_C" :`TopLevelOnly` true)
    (set `self.CaseSaw` (`KismetStringLibrary.Concat_StrStr` (`KismetStringLibrary.Concat_StrStr` (`self.CaseSaw`) "|title=1|hassave=") (`KismetStringLibrary.Conv_BoolToString` (`/Game/Nocturne/UI/WBP_Title.bHasSave` (cast `/Game/Nocturne/UI/WBP_Title` kt))))))
  (for kse (`WidgetBlueprintLibrary.GetAllWidgetsOfClass` :`WidgetClass` "/Game/Nocturne/UI/WBP_Settings.WBP_Settings_C" :`TopLevelOnly` true)
    (set `self.CaseSaw` (`KismetStringLibrary.Concat_StrStr` (`self.CaseSaw`) "|settings=1")))
  (for kac (`WidgetBlueprintLibrary.GetAllWidgetsOfClass` :`WidgetClass` "/Game/Nocturne/UI/WBP_Accusation.WBP_Accusation_C" :`TopLevelOnly` true)
    (set `self.CaseSaw` (`KismetStringLibrary.Concat_StrStr` (`self.CaseSaw`) "|accusation=1")))
  (for ken (`WidgetBlueprintLibrary.GetAllWidgetsOfClass` :`WidgetClass` "/Game/Nocturne/UI/WBP_Ending.WBP_Ending_C" :`TopLevelOnly` true)
    (set `self.CaseSaw` (`KismetStringLibrary.Concat_StrStr` (`KismetStringLibrary.Concat_StrStr` (`self.CaseSaw`) "|ending=") (`KismetTextLibrary.Conv_TextToString` (`TextBlock.GetText` (`/Game/Nocturne/UI/WBP_Ending.EndTitle` (cast `/Game/Nocturne/UI/WBP_Ending` ken)))))))
  (set `self.CaseSaw` (`KismetStringLibrary.Concat_StrStr` (`KismetStringLibrary.Concat_StrStr` (`self.CaseSaw`) "|result=") (`KismetTextLibrary.Conv_TextToString` (`TextBlock.GetText` (`/Game/Nocturne/UI/WBP_Notebook.Result` (`self.Notebook`))))))
  ; while a suspect is answering nothing new is asked for: the next step waits, as a player would
  (if (not (`self.CaseHold`))
    (bind kreq (`HttpRequestProxyObject.CreateHttpRequestProxyObject`
      (`KismetStringLibrary.Concat_StrStr` (`KismetStringLibrary.Concat_StrStr` (`/Game/Nocturne/Blueprints/BP_NocturneGameMode.BrainUrl` kgm) "/bp/script?game=") (`/Game/Nocturne/Blueprints/BP_NocturneGameMode.GameId` kgm))
      "POST" (make `HttpHeader`) (`self.CaseSaw`)))
    (set `self.CaseRequest` kreq)
    (add `HttpRequestProxyObject.OnRequestComplete` kreq (delegate `OnCaseLine`))))

(event `OnCaseLine`
  (params (Response :type String) (bSuccessful :type Boolean) (OutHeader :type "HttpHeader Structure"))
  (bind kf (`KismetStringLibrary.ParseIntoArray` Response "<t>" false))
  (if (and bSuccessful (> (`KismetArrayLibrary.Array_Length` kf) 4))
    (`self.CaseDo` (`KismetArrayLibrary.Array_Get` kf 1) (`KismetArrayLibrary.Array_Get` kf 2) (`KismetArrayLibrary.Array_Get` kf 3) (`KismetArrayLibrary.Array_Get` kf 4))))

(event `CaseDo`
  (params (Verb :type String) (A :type String) (B :type String) (C :type String))
  (bind kpc (`GameplayStatics.GetPlayerController` :`PlayerIndex` 0))
  (if (`KismetStringLibrary.EqualEqual_StrStr` Verb "off")
    (`KismetSystemLibrary.K2_ClearTimer` self "CaseStep"))
  (if (`KismetStringLibrary.EqualEqual_StrStr` Verb "quit")
    (`KismetSystemLibrary.QuitGame` kpc "Quit" false))
  (if (`KismetStringLibrary.EqualEqual_StrStr` Verb "save")
    (`self.SaveNow`))
  (if (`KismetStringLibrary.EqualEqual_StrStr` Verb "look")
    (`self.Observe` A))
  (if (`KismetStringLibrary.EqualEqual_StrStr` Verb "notebook")
    (`self.OpenNotebook`))
  (if (`KismetStringLibrary.EqualEqual_StrStr` Verb "goto")
    (`Actor.K2_TeleportTo` self (`KismetMathLibrary.MakeVector` (`KismetStringLibrary.Conv_StringToDouble` A) (`KismetStringLibrary.Conv_StringToDouble` B) 98.0) (`KismetMathLibrary.MakeRotator` 0.0 0.0 (`KismetStringLibrary.Conv_StringToDouble` C)))
    (`Controller.SetControlRotation` kpc (`KismetMathLibrary.MakeRotator` 0.0 0.0 (`KismetStringLibrary.Conv_StringToDouble` C))))
  ; the title: Begin, or Continue as its button does it
  (if (or (`KismetStringLibrary.EqualEqual_StrStr` Verb "begin") (`KismetStringLibrary.EqualEqual_StrStr` Verb "continue"))
    (if (`KismetStringLibrary.EqualEqual_StrStr` Verb "continue")
      (`self.ContinueNight`))
    (for kt2 (`WidgetBlueprintLibrary.GetAllWidgetsOfClass` :`WidgetClass` "/Game/Nocturne/UI/WBP_Title.WBP_Title_C" :`TopLevelOnly` true)
      (`/Game/Nocturne/UI/WBP_Title.Begin` (cast `/Game/Nocturne/UI/WBP_Title` kt2))))
  ; the suspects: sit down with one, ask (C is a notebook line shown with the question), get up
  (if (or (or (`KismetStringLibrary.EqualEqual_StrStr` Verb "face") (`KismetStringLibrary.EqualEqual_StrStr` Verb "ask")) (`KismetStringLibrary.EqualEqual_StrStr` Verb "leave"))
    (for ks2 (`GameplayStatics.GetAllActorsOfClass` :`ActorClass` "/Game/Nocturne/Blueprints/BP_Suspect.BP_Suspect_C")
      (bind ksu2 (cast `/Game/Nocturne/Blueprints/BP_Suspect` ks2))
      (if (`KismetStringLibrary.EqualEqual_StrStr` Verb "leave")
        (`/Game/Nocturne/Blueprints/BP_Suspect.EndInterview` ksu2))
      (if (`KismetStringLibrary.EqualEqual_StrStr` (`/Game/Nocturne/Blueprints/BP_Suspect.SuspectId` ksu2) A)
        (if (`KismetStringLibrary.EqualEqual_StrStr` Verb "face")
          (`/Game/Nocturne/Blueprints/BP_Suspect.BeginInterview` ksu2 kpc))
        (if (`KismetStringLibrary.EqualEqual_StrStr` Verb "ask")
          (`/Game/Nocturne/Blueprints/BP_Suspect.Ask` ksu2 B C)))))
  ; the notebook: two lines picked, then Connect
  (if (`KismetStringLibrary.EqualEqual_StrStr` Verb "link")
    (`/Game/Nocturne/UI/WBP_Notebook.Pick` (`self.Notebook`) A)
    (`/Game/Nocturne/UI/WBP_Notebook.Pick` (`self.Notebook`) B)
    (`/Game/Nocturne/UI/WBP_Notebook.ConnectPicked` (`self.Notebook`)))
  ; Settings, opened as the title's button opens it; A is "open", "close" or a page
  (if (`KismetStringLibrary.EqualEqual_StrStr` Verb "settings")
    (if (`KismetStringLibrary.EqualEqual_StrStr` A "open")
      (bind ksw (`|CreateWidget` :`Class` "/Game/Nocturne/UI/WBP_Settings.WBP_Settings_C" :`OwningPlayer` kpc))
      (`UserWidget.AddToViewport` ksw 12)
      (else
        (for kse2 (`WidgetBlueprintLibrary.GetAllWidgetsOfClass` :`WidgetClass` "/Game/Nocturne/UI/WBP_Settings.WBP_Settings_C" :`TopLevelOnly` true)
          (if (`KismetStringLibrary.EqualEqual_StrStr` A "close")
            (`Widget.RemoveFromParent` kse2)
            (else
              (`/Game/Nocturne/UI/WBP_Settings.ShowTab` (cast `/Game/Nocturne/UI/WBP_Settings` kse2) A)))))))
  ; the accusation, a step at a time: open, name (B the id, C the name), next, why (B the words), read, say
  (if (`KismetStringLibrary.EqualEqual_StrStr` Verb "accuse")
    (if (`KismetStringLibrary.EqualEqual_StrStr` A "open")
      (`/Game/Nocturne/UI/WBP_Notebook.OpenAccusation` (`self.Notebook`))
      (else
        (for kac2 (`WidgetBlueprintLibrary.GetAllWidgetsOfClass` :`WidgetClass` "/Game/Nocturne/UI/WBP_Accusation.WBP_Accusation_C" :`TopLevelOnly` true)
          (bind kacc (cast `/Game/Nocturne/UI/WBP_Accusation` kac2))
          (if (`KismetStringLibrary.EqualEqual_StrStr` A "name")
            (`/Game/Nocturne/UI/WBP_Accusation.Choose` kacc B C))
          (if (`KismetStringLibrary.EqualEqual_StrStr` A "next")
            (`/Game/Nocturne/UI/WBP_Accusation.GoNext` kacc))
          (if (`KismetStringLibrary.EqualEqual_StrStr` A "why")
            (`MultiLineEditableTextBox.SetText` (`/Game/Nocturne/UI/WBP_Accusation.Reason` kacc) (`KismetTextLibrary.Conv_StringToText` B)))
          (if (`KismetStringLibrary.EqualEqual_StrStr` A "read")
            (`/Game/Nocturne/UI/WBP_Accusation.ReadBack` kacc))
          (if (`KismetStringLibrary.EqualEqual_StrStr` A "say")
            (`/Game/Nocturne/UI/WBP_Accusation.SayIt` kacc)))))))
