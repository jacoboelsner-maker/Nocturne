(event `EnhancedInput|/Game/Nocturne/Input/IA_Interact`
  (params (ActionValue :type Boolean) (ElapsedSeconds :type "Float (double-precision)") (TriggeredSeconds :type "Float (double-precision)") (InputAction :type "InputAction Object Reference" :default "/Game/Nocturne/Input/IA_Interact.IA_Interact"))
  (:`Started`
    (`self.TryInteract`)))

(event `TryInteract`
  (bind (eye_loc eye_rot) (`self.GetActorEyesViewPoint`))
  (bind fwd (`KismetMathLibrary.GetForwardVector` eye_rot))
  (bind (out_hit did_hit) (`KismetSystemLibrary.SphereTraceSingleForObjects` eye_loc (+ eye_loc (* fwd 250.0)) 20.0 (`|MakeArray` (enumliteral `EObjectTypeQuery` "ObjectTypeQuery3") :!type "EObjectTypeQuery Enum") false (`|MakeArray` self :!type "Actor Object Reference") "None" true (struct :`R` 1.0) (struct :`G` 1.0) 0.0))
  (if did_hit
    (bind (_b0 _b1 _t _d _l _ip _n _in _pm hit_actor) (`GameplayStatics.BreakHitResult` out_hit))
    (bind suspect (cast `/Game/Nocturne/Blueprints/BP_Suspect` hit_actor))
    (bind (pc _ok) (cast `PlayerController` (`self.GetController`) :!pure true))
    (`/Game/Nocturne/Blueprints/BP_Suspect.BeginInterview` suspect pc)
    (else
      ; evidence: the piece nearest the centre of the view, within reach. The examine system's own
      ; look-at trace is marked experimental and keeps stale targets, so the choice is made here.
      (set `self.BestDot` 0.955)
      (set `self.BestEvidence` null)
      (for ev (`GameplayStatics.GetAllActorsWithTag` :`Tag` "Evidence")
        (bind to_ev (- (`Actor.K2_GetActorLocation` ev) eye_loc))
        (bind ev_dot (`KismetMathLibrary.Dot_VectorVector` (`KismetMathLibrary.Normal` to_ev) fwd))
        ; nothing may stand between the eye and the piece: a clue behind a shut door is not read through it.
        ; The line stops 35 cm short, so the table or body a clue lies on does not hide it.
        (bind (los_hit los_blocked) (`KismetSystemLibrary.LineTraceSingle` eye_loc (+ eye_loc (* (`KismetMathLibrary.Normal` to_ev) (- (`KismetMathLibrary.VSize` to_ev) 35.0))) "TraceTypeQuery1" true (`|MakeArray` self ev :!type "Actor Object Reference") "None" true (struct :`R` 1.0) (struct :`G` 1.0) 0.0))
        (if (and (and (not los_blocked) (not (`Actor.bHidden` ev))) (and (< (`KismetMathLibrary.VSize` to_ev) 230.0) (> ev_dot (`self.BestDot`))))
          (set `self.BestDot` ev_dot)
          (set `self.BestEvidence` ev)))
      (if (`KismetSystemLibrary.IsValid` (`self.BestEvidence`))
        (bind (epc _eok) (cast `PlayerController` (`self.GetController`) :!pure true))
        (`/Game/InspectionSystemPro/Blueprints/Player/BP_InspectionCharacterComponent.OnActorInteraction_Server` (`self.InspectionCharacter`) (`self.BestEvidence`) epc)))))

(event `WatchEvidence`
  (for wev (`GameplayStatics.GetAllActorsWithTag` :`Tag` "Evidence")
    (bind wbase (cast `/Game/InspectionSystemPro/Blueprints/Core/BP_InspectionActorBase` wev))
    (if (`KismetSystemLibrary.IsValid` wbase)
      (add `/Game/InspectionSystemPro/Blueprints/Core/BP_InspectionActorBase.OnInspectionStart` wbase (delegate `OnExamined`)))))

(event `OnExamined`
  (params (InspectionActor :type "/Game/InspectionSystemPro/Blueprints/Core/BP_InspectionActorBase Object Reference") (PlayerController :type "PlayerController Object Reference") (PlayerCharacter :type "Character Object Reference"))   ; the names are the delegate's own: UE 5.9 refuses others
  (`self.Observe` (`KismetStringLibrary.Conv_NameToString` (`KismetArrayLibrary.Array_Get` (`Actor.Tags` InspectionActor) 0))))
(event `self.ReceivePossessed`
  (params (NewController :type "Controller Object Reference"))
  (`/Game/InspectionSystemPro/Blueprints/Player/BP_InspectionCharacterComponent.SetupPlayerControllerReference` (`self.InspectionCharacter`) NewController)
  (`/Game/InspectionSystemPro/Blueprints/Player/BP_InspectionCharacterComponent.OnPossessed_Server` (`self.InspectionCharacter`) NewController))

(event `self.ReceiveBeginPlay`
  (bind nb (`|CreateWidget` :`Class` "/Game/Nocturne/UI/WBP_Notebook.WBP_Notebook_C" :`OwningPlayer` (`GameplayStatics.GetPlayerController` :`PlayerIndex` 0)))
  (`UserWidget.AddToViewport` nb 1)
  (set `self.Notebook` nb)
  (`self.WatchEvidence`)
  (bind ai_req (`HttpRequestProxyObject.CreateHttpRequestProxyObject` (`KismetStringLibrary.Concat_StrStr` (`/Game/Nocturne/Blueprints/BP_NocturneGameMode.BrainUrl` (cast `/Game/Nocturne/Blueprints/BP_NocturneGameMode` (`GameplayStatics.GetGameMode`))) "/bp/ai") "GET" (make `HttpHeader`) ""))
  (set `self.Request` ai_req)
  (add `HttpRequestProxyObject.OnRequestComplete` ai_req (delegate `OnAiStatus`)))

(event `OnAiStatus`
  (params (Response :type String) (bSuccessful :type Boolean) (OutHeader :type "HttpHeader Structure"))
  (if (and bSuccessful (`KismetStringLibrary.StartsWith` Response "ready<t>0"))
    (`self.OpenKeyScreen`)))

(event `OpenKeyScreen`
  (if (`KismetSystemLibrary.IsValid` (`self.KeyScreen`))
    (if (not (`UserWidget.IsInViewport` (`self.KeyScreen`)))
      (`self.ShowKeyScreen`))
    (else
      (`self.ShowKeyScreen`))))

(event `ShowKeyScreen`
  (bind (kpc _kok) (cast `PlayerController` (`self.GetController`) :!pure true))
  (bind kw (`|CreateWidget` :`Class` "/Game/Nocturne/UI/WBP_KeySetup.WBP_KeySetup_C" :`OwningPlayer` kpc))
  (set `self.KeyScreen` kw)
  (`UserWidget.AddToViewport` kw 10)
  (`WidgetBlueprintLibrary.SetInputMode_UIOnlyEx` kpc (`/Game/Nocturne/UI/WBP_KeySetup.KeyBox` kw) "DoNotLock" false)
  (set `PlayerController.bShowMouseCursor` kpc true))

(event `Key|F2`
  (params (Key))
  (:`Pressed` (`self.OpenKeyScreen`)))

; The notebook's key is the player's (D59; IA_Notebook in IMC_Nocturne). tools/unreal/ui/graphs/bp_detective_ui.dsl
; writes this entry again to call OpenNotebook.
(event `EnhancedInput|/Game/Nocturne/Input/IA_Notebook`
  (params (ActionValue :type Boolean))
  (:`Started`
    (`/Game/Nocturne/UI/WBP_Notebook.Toggle` (`self.Notebook`))
    (bind (tpc _tok) (cast `PlayerController` (`self.GetController`) :!pure true))
    (if (`Widget.IsVisible` (`/Game/Nocturne/UI/WBP_Notebook.Panel` (`self.Notebook`)))
      (`WidgetBlueprintLibrary.SetInputMode_GameAndUIEx` tpc :`InMouseLockMode` "DoNotLock" :`bHideCursorDuringCapture` false)
      (set `PlayerController.bShowMouseCursor` tpc true)
      (else
        (`WidgetBlueprintLibrary.SetInputMode_GameOnly` tpc false)
        (set `PlayerController.bShowMouseCursor` tpc false)))))

(event `Observe`
  (params (Item :type String))
  (bind ogm (cast `/Game/Nocturne/Blueprints/BP_NocturneGameMode` (`GameplayStatics.GetGameMode`)))
  (bind oreq (`HttpRequestProxyObject.CreateHttpRequestProxyObject`
    (`KismetStringLibrary.Concat_StrStr`
      (`KismetStringLibrary.Concat_StrStr`
        (`KismetStringLibrary.Concat_StrStr` (`KismetStringLibrary.Concat_StrStr` (`/Game/Nocturne/Blueprints/BP_NocturneGameMode.BrainUrl` (cast `/Game/Nocturne/Blueprints/BP_NocturneGameMode` (`GameplayStatics.GetGameMode`))) "/bp/observe?game=") (`/Game/Nocturne/Blueprints/BP_NocturneGameMode.GameId` ogm))
        "&item=")
      Item)
    "POST" (make `HttpHeader`) ""))
  (set `self.Request` oreq)
  (add `HttpRequestProxyObject.OnRequestComplete` oreq (delegate `OnObserved`)))

(event `OnObserved`
  (params (Response :type String) (bSuccessful :type Boolean) (OutHeader :type "HttpHeader Structure"))
  (if (and bSuccessful (`KismetStringLibrary.StartsWith` Response "note<t>"))
    (`/Game/Nocturne/UI/WBP_Notebook.ShowToast` (`self.Notebook`)
      (`KismetStringLibrary.Concat_StrStr` "Notebook:  " (`KismetArrayLibrary.Array_Get` (`KismetStringLibrary.ParseIntoArray` Response "<t>" false) 2)))))
