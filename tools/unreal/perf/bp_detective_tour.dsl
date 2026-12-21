; BP_Detective: a scripted tour for measuring the packaged game, which nobody can click from outside.
; Only when the game is started with -NocturneTour (the launcher passes unknown switches on to the game).
; Every 10 seconds one step: begin the night, three heavy views, then an interview with Lucia and one typed
; question, then quit. The frame record (bp_detective_frames.dsl) writes the frames to frames.csv meanwhile.
; Variable: TourAt (Integer). Started by TourMaybe, which ReceiveBeginPlay in bp_detective_ui.dsl calls.
(event `TourMaybe`
  (if (`KismetStringLibrary.Contains` (`KismetSystemLibrary.GetCommandLine`) "NocturneTour" false false)
    (`KismetSystemLibrary.K2_SetTimer` self "TourStep" 10.0 true)))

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
  (if (== (`self.TourAt`) 4)
    (`Actor.K2_TeleportTo` self (`KismetMathLibrary.MakeVector` 350.0 -100.0 98.0) (`KismetMathLibrary.MakeRotator` 0.0 0.0 170.0))
    (`Controller.SetControlRotation` tpc (`KismetMathLibrary.MakeRotator` 0.0 0.0 170.0)))
  (if (== (`self.TourAt`) 5)
    (for ts (`GameplayStatics.GetAllActorsOfClass` :`ActorClass` "/Game/Nocturne/Blueprints/BP_Suspect.BP_Suspect_C")
      (bind tsu (cast `/Game/Nocturne/Blueprints/BP_Suspect` ts))
      (if (`KismetStringLibrary.EqualEqual_StrStr` (`/Game/Nocturne/Blueprints/BP_Suspect.SuspectId` tsu) "lucia")
        (`/Game/Nocturne/Blueprints/BP_Suspect.BeginInterview` tsu tpc)
        (`/Game/Nocturne/Blueprints/BP_Suspect.Ask` tsu "Where were you at eleven o'clock, and who saw you there?" ""))))
  (if (== (`self.TourAt`) 8)
    (`KismetSystemLibrary.QuitGame` tpc "Quit" false))
  (set `self.TourAt` (+ (`self.TourAt`) 1)))
