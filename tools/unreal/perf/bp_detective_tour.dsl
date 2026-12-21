; BP_Detective: a scripted tour for measuring the packaged game, which nobody can click from outside.
; Only when the game is started with -NocturneTour (the launcher passes unknown switches on to the game).
; Every 10 seconds one step: begin the night, three heavy views, then an interview with Lucia and one typed
; question, then quit. The frame record (bp_detective_frames.dsl) writes the frames to frames.csv meanwhile.
; Variable: TourAt (Integer). Started by TourMaybe, which ReceiveBeginPlay in bp_detective_ui.dsl calls.
; Neither switch does anything in the released game: the helper is asked first (POST /bp/script with "may I"), and a
; released helper answers "off" (tools/suspect_brain/server.py, RELEASED). tools\build\case_run.ps1 and tour_run.ps1 set the
; bundle's mark aside for a test and put it back.
(event `TourMaybe`
  (if (`KismetStringLibrary.Contains` (`KismetSystemLibrary.GetCommandLine`) "-Nocturne" false false)
    (bind tgm (cast `/Game/Nocturne/Blueprints/BP_NocturneGameMode` (`GameplayStatics.GetGameMode`)))
    (bind treq (`HttpRequestProxyObject.CreateHttpRequestProxyObject`
      (`KismetStringLibrary.Concat_StrStr` (`/Game/Nocturne/Blueprints/BP_NocturneGameMode.BrainUrl` tgm) "/bp/script?ask=may")
      "POST" (make `HttpHeader`) ""))
    (set `self.CaseRequest` treq)
    (add `HttpRequestProxyObject.OnRequestComplete` treq (delegate `OnTourMay`))))

(event `OnTourMay`
  (params (Response :type String) (bSuccessful :type Boolean) (OutHeader :type "HttpHeader Structure"))
  (if (and bSuccessful (`KismetStringLibrary.StartsWith` Response "script<t>may"))
    (`self.TourStart`)))

(event `TourStart`
  (if (`KismetStringLibrary.Contains` (`KismetSystemLibrary.GetCommandLine`) "NocturneTour" false false)
    (`KismetSystemLibrary.K2_SetTimer` self "TourStep" 10.0 true))
  ; the scripted night (bp_detective_case.dsl): the helper hands the steps out, and a released helper hands out none
  (if (`KismetStringLibrary.Contains` (`KismetSystemLibrary.GetCommandLine`) "NocturneCase" false false)
    (`KismetSystemLibrary.K2_SetTimer` self "CaseStep" 1.5 true)))

(event `TourStep`
  (bind tpc (`GameplayStatics.GetPlayerController` :`PlayerIndex` 0))
  (if (== (`self.TourAt`) 0)
    (for tw (`WidgetBlueprintLibrary.GetAllWidgetsOfClass` :`WidgetClass` "/Game/Nocturne/UI/WBP_Title.WBP_Title_C" :`TopLevelOnly` true)
      (`/Game/Nocturne/UI/WBP_Title.Begin` (cast `/Game/Nocturne/UI/WBP_Title` tw))))
  (if (== (`self.TourAt`) 1)
    (`Actor.K2_TeleportTo` self (`KismetMathLibrary.MakeVector` -540.0 -340.0 98.0) (`KismetMathLibrary.MakeRotator` 0.0 0.0 35.0))
    (`Controller.SetControlRotation` tpc (`KismetMathLibrary.MakeRotator` 0.0 -6.0 35.0)))
  (if (== (`self.TourAt`) 2)
    (`Actor.K2_TeleportTo` self (`KismetMathLibrary.MakeVector` 20.0 -330.0 98.0) (`KismetMathLibrary.MakeRotator` 0.0 0.0 90.0))
    (`Controller.SetControlRotation` tpc (`KismetMathLibrary.MakeRotator` 0.0 -3.0 90.0)))
  (if (== (`self.TourAt`) 3)
    (`Actor.K2_TeleportTo` self (`KismetMathLibrary.MakeVector` 380.0 840.0 98.0) (`KismetMathLibrary.MakeRotator` 0.0 0.0 -100.0))
    (`Controller.SetControlRotation` tpc (`KismetMathLibrary.MakeRotator` 0.0 -3.0 -100.0)))
  ; walk the lemon walk on foot, as the stick would push: proves nothing stops the player between the terrace and its far end
  (if (== (`self.TourAt`) 4)
    (`Actor.K2_TeleportTo` self (`KismetMathLibrary.MakeVector` 700.0 565.0 98.0) (`KismetMathLibrary.MakeRotator` 0.0 0.0 0.0))
    (`Controller.SetControlRotation` tpc (`KismetMathLibrary.MakeRotator` 0.0 0.0 0.0))
    (`KismetSystemLibrary.K2_SetTimer` self "TourWalk" 0.001 true))
  ; twenty seconds on: stop, and have the save write down where the walk ended (save.json: x near 3060, the far end, if nothing stopped it)
  (if (== (`self.TourAt`) 6)
    (`KismetSystemLibrary.K2_ClearTimer` self "TourWalk")
    (`self.SaveNow`)
    (`Actor.K2_TeleportTo` self (`KismetMathLibrary.MakeVector` 350.0 -100.0 98.0) (`KismetMathLibrary.MakeRotator` 0.0 0.0 170.0))
    (`Controller.SetControlRotation` tpc (`KismetMathLibrary.MakeRotator` 0.0 0.0 170.0)))
  (if (== (`self.TourAt`) 7)
    (for ts (`GameplayStatics.GetAllActorsOfClass` :`ActorClass` "/Game/Nocturne/Blueprints/BP_Suspect.BP_Suspect_C")
      (bind tsu (cast `/Game/Nocturne/Blueprints/BP_Suspect` ts))
      (if (`KismetStringLibrary.EqualEqual_StrStr` (`/Game/Nocturne/Blueprints/BP_Suspect.SuspectId` tsu) "lucia")
        (`/Game/Nocturne/Blueprints/BP_Suspect.BeginInterview` tsu tpc)
        (`/Game/Nocturne/Blueprints/BP_Suspect.Ask` tsu "Where were you at eleven o'clock, and who saw you there?" ""))))
  (if (== (`self.TourAt`) 10)
    (`KismetSystemLibrary.QuitGame` tpc "Quit" false))
  (set `self.TourAt` (+ (`self.TourAt`) 1)))

(event `TourWalk`
  (`Pawn.AddMovementInput` self (`KismetMathLibrary.MakeVector` 1.0 0.0 0.0) 1.0 false))
