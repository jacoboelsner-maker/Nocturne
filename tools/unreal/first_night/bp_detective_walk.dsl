; BP_Detective additions for the first five minutes (tools/suspect_brain/first_night.py, docs/FIRST_NIGHT.md).
; Write onto /Game/Nocturne/Blueprints/BP_Detective AFTER ui/graphs/bp_detective_ui.dsl and bp_detective_input.dsl:
; entries here replace same-named ones there (tools/unreal/first_night/apply_first_night.ps1 does it). NOT yet run in the editor.
; Variables (the script adds them): WalkView (UserWidget), PromptRequest, NudgeRequest (HttpRequestProxyObject, held
; as Object), PromptRows, LookTarget (String), bPad, bWasAway, bNudgeDone (Boolean), LookTicks, NudgeTicks (Integer),
; LookDot (Float), LookEvidence (Actor).
;
; New: BeginWalking, AskPrompts, OnPrompts, LookAhead, ShowTarget, UsePad, Nudge, OnNudge, and the gamepad's
;   Y (notebook) and Menu (pause).
; Replaced: Hint and OnHint (bp_detective_ui.dsl): the line now says which button to show and lands on the
;   Inspector's card in the walking view, not on the notebook's toast.
; Replaced: the two look entries of bp_detective_input.dsl, each with ONE added line (UsePad), which is how the game
;   knows whether the player holds a mouse or a gamepad. tests/test_first_night.py fails if the rest of either
;   entry drifts from that file, so change them there first.
;
; The title's Begin calls BeginWalking (ui/graphs/wbp_title.dsl). When the opening scene is played in the game, the
; call belongs at its end instead, so nobody "waits" during it.
; Least sure in 5.9: `KismetMathLibrary.Percent_IntInt` by that name; a timer set by name reaching an event of a later graph file (the clock does the same);
; `Actor.bHidden` read on self; `PlayerController.bShowMouseCursor` read as "a screen is in front"; the two
; gamepad key names; Array_Get 0 of `Actor.Tags` on an actor placed without tags.

; Arturo's toast (D40): his three lines at dinner, shown as captions on the walking view's one line as a new night
; begins (not on Continue). There is no voice for him on this PC; when there is, it is played from here.
; GET /bp/opening -> say<t>Arturo Vale<t>text, one row a line. Variables: OpeningRequest (Object), OpeningLines (String), OpeningAt (Integer). Called by the title's Begin.
(event `PlayOpening`
  (if (not (`KismetSystemLibrary.IsValid` (`self.ContinueRequest`)))
    (bind ogm2 (cast `/Game/Nocturne/Blueprints/BP_NocturneGameMode` (`GameplayStatics.GetGameMode`)))
    (bind oreq2 (`HttpRequestProxyObject.CreateHttpRequestProxyObject`
      (`KismetStringLibrary.Concat_StrStr` (`/Game/Nocturne/Blueprints/BP_NocturneGameMode.BrainUrl` ogm2) "/bp/opening")
      "GET" (make `HttpHeader`) ""))
    (set `self.OpeningRequest` oreq2)
    (add `HttpRequestProxyObject.OnRequestComplete` oreq2 (delegate `OnOpening`))))

(event `OnOpening`
  (params (Response :type String) (bSuccessful :type Boolean) (OutHeader :type "HttpHeader Structure"))
  (if (and bSuccessful (`KismetStringLibrary.StartsWith` Response "say<t>"))
    (set `self.OpeningLines` Response)
    (set `self.OpeningAt` 0)
    (`KismetSystemLibrary.K2_SetTimer` self "OpeningNext" 9.0 true)
    (`self.OpeningNext`)))

; One line each nine seconds (a wait inside a loop does not hold the loop, so a timer steps through them).
(event `OpeningNext`
  (bind orows (`KismetStringLibrary.ParseIntoArray` (`self.OpeningLines`) "<br>" true))
  (if (< (`self.OpeningAt`) (`KismetArrayLibrary.Array_Length` orows))
    (bind orf (`KismetStringLibrary.ParseIntoArray` (`KismetArrayLibrary.Array_Get` orows (`self.OpeningAt`)) "<t>" false))
    (if (> (`KismetArrayLibrary.Array_Length` orf) 2)
      (`/Game/Nocturne/UI/WBP_Notebook.ShowCaption` (`self.Notebook`) (`KismetStringLibrary.Concat_StrStr` (`KismetStringLibrary.Concat_StrStr` (`KismetArrayLibrary.Array_Get` orf 1) ":  ") (`KismetArrayLibrary.Array_Get` orf 2))))
    (set `self.OpeningAt` (+ (`self.OpeningAt`) 1))
    (else
      (`KismetSystemLibrary.K2_ClearTimer` self "OpeningNext"))))

(event `BeginWalking`
  (if (not (`KismetSystemLibrary.IsValid` (`self.WalkView`)))
    (bind wv (`|CreateWidget` :`Class` "/Game/Nocturne/UI/WBP_Walk.WBP_Walk_C" :`OwningPlayer` (`GameplayStatics.GetPlayerController` :`PlayerIndex` 0)))
    (`UserWidget.AddToViewport` wv 0)
    (set `self.WalkView` wv)
    (`self.AskPrompts`)
    (`KismetSystemLibrary.K2_SetTimer` self "LookAhead" 0.2 true)
    (`KismetSystemLibrary.K2_SetTimer` self "StepWatch" 0.05 true)))   ; footsteps (steps/bp_detective_steps.dsl)

; Every label the walking view can show, with the key or button in front, asked when the night begins and when the
; player changes between keys and gamepad:   prompt<t>target<t>key<t>words   a row each
(event `AskPrompts`
  (bind pgm (cast `/Game/Nocturne/Blueprints/BP_NocturneGameMode` (`GameplayStatics.GetGameMode`)))
  (bind preq (`HttpRequestProxyObject.CreateHttpRequestProxyObject`
    (`KismetStringLibrary.Concat_StrStr` (`KismetStringLibrary.Concat_StrStr` (`/Game/Nocturne/Blueprints/BP_NocturneGameMode.BrainUrl` pgm) "/bp/prompts?pad=") (`KismetMathLibrary.SelectString` "1" "0" (`self.bPad`)))
    "GET" (make `HttpHeader`) ""))
  (set `self.PromptRequest` preq)
  (add `HttpRequestProxyObject.OnRequestComplete` preq (delegate `OnPrompts`)))

(event `OnPrompts`
  (params (Response :type String) (bSuccessful :type Boolean) (OutHeader :type "HttpHeader Structure"))
  (if (and bSuccessful (`KismetStringLibrary.StartsWith` Response "prompt<t>"))
    (set `self.PromptRows` Response)
    (`self.ShowTarget`)))

(event `UsePad`
  (params (bNow :type Boolean))
  (if (`KismetMathLibrary.NotEqual_BoolBool` bNow (`self.bPad`))
    (set `self.bPad` bNow)
    (if (`KismetSystemLibrary.IsValid` (`self.WalkView`))
      (`self.AskPrompts`))))

; Five times a second: what would the Interact key do now? The same two looks as TryInteract (bp_detective.dsl), with
; nothing done about the answer but the label. Away while the pawn is hidden (an interview), a clue is held up, or
; any screen has the mouse. The same beat keeps three small counts:
;   the labels are asked for again every two seconds until they have come (the helper may still be starting), and
;     whenever the player comes back from a screen (a key may have been changed in Settings);
;   45 seconds of walking with nobody questioned, and the helper is asked whether someone speaks up (Nudge);
;   once an interview has been opened (the pawn is hidden), nobody speaks up again this night.
(event `LookAhead`
  (bind (lpc _lok) (cast `PlayerController` (`self.GetController`) :!pure true))
  (bind lfront (or (`Actor.bHidden` self) (`/Game/InspectionSystemPro/Blueprints/Player/BP_InspectionCharacterComponent.bInspectionMenuOpen` (`self.InspectionCharacter`))))
  (bind laway (or lfront (`PlayerController.bShowMouseCursor` lpc)))
  (`/Game/Nocturne/UI/WBP_Walk.Away` (cast `/Game/Nocturne/UI/WBP_Walk` (`self.WalkView`)) lfront)
  (set `self.LookTicks` (+ (`self.LookTicks`) 1))
  (if (or (and (not laway) (`self.bWasAway`)) (and (== (`KismetStringLibrary.Len` (`self.PromptRows`)) 0) (== (`KismetMathLibrary.Percent_IntInt` (`self.LookTicks`) 10) 0)))
    (`self.AskPrompts`))
  (set `self.bWasAway` laway)
  (if (`Actor.bHidden` self)
    (set `self.bNudgeDone` true))
  (if (and (not laway) (not (`self.bNudgeDone`)))
    (set `self.NudgeTicks` (+ (`self.NudgeTicks`) 1))
    (if (> (`self.NudgeTicks`) 224)
      (set `self.NudgeTicks` 0)
      (`self.Nudge`)))
  (set `self.LookDot` 0.955)
  (set `self.LookEvidence` null)
  (bind (eye_loc eye_rot) (`self.GetActorEyesViewPoint`))
  (bind fwd (`KismetMathLibrary.GetForwardVector` eye_rot))
  (bind (out_hit did_hit) (`KismetSystemLibrary.SphereTraceSingleForObjects` eye_loc (+ eye_loc (* fwd 250.0)) 20.0 (`|MakeArray` (enumliteral `EObjectTypeQuery` "ObjectTypeQuery3") :!type "EObjectTypeQuery Enum") false (`|MakeArray` self :!type "Actor Object Reference") "None" true (struct :`R` 1.0) (struct :`G` 1.0) 0.0))
  (bind (_b0 _b1 _t _d _l _ip _n _in _pm hit_actor) (`GameplayStatics.BreakHitResult` out_hit))
  ; a pure cast: an impure one that fails would end the entry, and the label would never be taken away
  (bind (suspect is_suspect) (cast `/Game/Nocturne/Blueprints/BP_Suspect` hit_actor :!pure true))
  (if laway
    (`self.Look` "")
    (else
      (if did_hit
        ; someone is in the way. TryInteract does nothing more once its trace has hit, so no thing is offered behind them
        (if is_suspect
          (`self.Look` (`/Game/Nocturne/Blueprints/BP_Suspect.SuspectId` suspect))
          (else
            (`self.Look` "")))
        (else
          (for ev (`GameplayStatics.GetAllActorsWithTag` :`Tag` "Evidence")
            (bind to_ev (- (`Actor.K2_GetActorLocation` ev) eye_loc))
            (bind ev_dot (`KismetMathLibrary.Dot_VectorVector` (`KismetMathLibrary.Normal` to_ev) fwd))
            (bind (los_hit los_blocked) (`KismetSystemLibrary.LineTraceSingle` eye_loc (+ eye_loc (* (`KismetMathLibrary.Normal` to_ev) (- (`KismetMathLibrary.VSize` to_ev) 35.0))) "TraceTypeQuery1" true (`|MakeArray` self ev :!type "Actor Object Reference") "None" true (struct :`R` 1.0) (struct :`G` 1.0) 0.0))
            (if (and (and (not los_blocked) (not (`Actor.bHidden` ev))) (and (< (`KismetMathLibrary.VSize` to_ev) 230.0) (> ev_dot (`self.LookDot`))))
              (set `self.LookDot` ev_dot)
              (set `self.LookEvidence` ev)))
          (if (`KismetSystemLibrary.IsValid` (`self.LookEvidence`))
            (`self.Look` (`KismetStringLibrary.Conv_NameToString` (`KismetArrayLibrary.Array_Get` (`Actor.Tags` (`self.LookEvidence`)) 0)))
            (else
              (`self.Look` ""))))))))

; What is in front has changed: the label changes, and the first time it is a person or a thing the helper may
; hand over that teaching line (it answers with one only the first time each is due on this PC).
(event `Look`
  (params (Target :type String))
  (if (`KismetStringLibrary.NotEqual_StrStr` Target (`self.LookTarget`))
    (set `self.LookTarget` Target)
    (`self.ShowTarget`)
    (if (or (or (`KismetStringLibrary.EqualEqual_StrStr` Target "lucia") (`KismetStringLibrary.EqualEqual_StrStr` Target "nico")) (`KismetStringLibrary.EqualEqual_StrStr` Target "enzo"))
      (`self.Hint` "person")
      (else
        (if (> (`KismetStringLibrary.Len` Target) 0)
          (`self.Hint` "thing"))))))

(event `ShowTarget`
  (bind sw (cast `/Game/Nocturne/UI/WBP_Walk` (`self.WalkView`)))
  (`/Game/Nocturne/UI/WBP_Walk.SetPrompt` sw "" "")
  (if (> (`KismetStringLibrary.Len` (`self.LookTarget`)) 0)
    (for prow (`KismetStringLibrary.ParseIntoArray` (`self.PromptRows`) "<br>" true)
      (bind pf (`KismetStringLibrary.ParseIntoArray` prow "<t>" false))
      (if (and (> (`KismetArrayLibrary.Array_Length` pf) 3) (`KismetStringLibrary.EqualEqual_StrStr` (`KismetArrayLibrary.Array_Get` pf 1) (`self.LookTarget`)))
        (`/Game/Nocturne/UI/WBP_Walk.SetPrompt` sw (`KismetArrayLibrary.Array_Get` pf 2) (`KismetArrayLibrary.Array_Get` pf 3))))))

; The three teaching lines (tools/suspect_brain/hints.py). On is "person", "thing" or "entry" ("entry" is still to be
; called after a new notebook line: OnObserved in bp_detective.dsl and the interview's own note, the PC's queue).
;   hint<t>beat id<t>key or button<t>words<t>seconds
(event `Hint`
  (params (On :type String))
  (bind hgm (cast `/Game/Nocturne/Blueprints/BP_NocturneGameMode` (`GameplayStatics.GetGameMode`)))
  (bind hreq (`HttpRequestProxyObject.CreateHttpRequestProxyObject`
    (`KismetStringLibrary.Concat_StrStr` (`KismetStringLibrary.Concat_StrStr` (`KismetStringLibrary.Concat_StrStr` (`KismetStringLibrary.Concat_StrStr` (`KismetStringLibrary.Concat_StrStr` (`KismetStringLibrary.Concat_StrStr` (`/Game/Nocturne/Blueprints/BP_NocturneGameMode.BrainUrl` hgm) "/bp/hint?game=") (`/Game/Nocturne/Blueprints/BP_NocturneGameMode.GameId` hgm)) "&pad=") (`KismetMathLibrary.SelectString` "1" "0" (`self.bPad`))) "&on=") On)
    "POST" (make `HttpHeader`) ""))
  (set `self.HintRequest` hreq)
  (add `HttpRequestProxyObject.OnRequestComplete` hreq (delegate `OnHint`)))

(event `OnHint`
  (params (Response :type String) (bSuccessful :type Boolean) (OutHeader :type "HttpHeader Structure"))
  (if (and bSuccessful (`KismetStringLibrary.StartsWith` Response "hint<t>"))
    (bind hf (`KismetStringLibrary.ParseIntoArray` Response "<t>" false))
    (if (> (`KismetArrayLibrary.Array_Length` hf) 4)
      (`/Game/Nocturne/UI/WBP_Walk.ShowCard` (cast `/Game/Nocturne/UI/WBP_Walk` (`self.WalkView`)) (`KismetArrayLibrary.Array_Get` hf 2) (`KismetArrayLibrary.Array_Get` hf 3) (`KismetStringLibrary.Conv_StringToDouble` (`KismetArrayLibrary.Array_Get` hf 4))))))

; Nobody questioned yet: after every 45 seconds of walking (LookAhead counts them) the helper is told where the
; player stands and asked whether one of the three speaks up. It answers with a line at most three times a night,
; with nothing while the player is out of the parlor, and with nothing for good once anyone has been questioned.
;   say<t>suspect<t>line id<t>NAME<t>words<t>emotion<t>gesture<t>seconds
(event `Nudge`
  (bind ngm (cast `/Game/Nocturne/Blueprints/BP_NocturneGameMode` (`GameplayStatics.GetGameMode`)))
  (bind (nx ny _nz) (`KismetMathLibrary.BreakVector` (`Actor.K2_GetActorLocation` self)))
  (bind nreq (`HttpRequestProxyObject.CreateHttpRequestProxyObject`
    (`KismetStringLibrary.Concat_StrStr` (`KismetStringLibrary.Concat_StrStr` (`KismetStringLibrary.Concat_StrStr` (`KismetStringLibrary.Concat_StrStr` (`KismetStringLibrary.Concat_StrStr` (`KismetStringLibrary.Concat_StrStr` (`/Game/Nocturne/Blueprints/BP_NocturneGameMode.BrainUrl` ngm) "/bp/nudge?game=") (`/Game/Nocturne/Blueprints/BP_NocturneGameMode.GameId` ngm)) "&x=") (`KismetStringLibrary.Conv_DoubleToString` nx)) "&y=") (`KismetStringLibrary.Conv_DoubleToString` ny))
    "POST" (make `HttpHeader`) ""))
  (set `self.NudgeRequest` nreq)
  (add `HttpRequestProxyObject.OnRequestComplete` nreq (delegate `OnNudge`)))

(event `OnNudge`
  (params (Response :type String) (bSuccessful :type Boolean) (OutHeader :type "HttpHeader Structure"))
  (if (and bSuccessful (`KismetStringLibrary.StartsWith` Response "say<t>"))
    (bind nf (`KismetStringLibrary.ParseIntoArray` Response "<t>" false))
    (if (> (`KismetArrayLibrary.Array_Length` nf) 7)
      (`/Game/Nocturne/UI/WBP_Walk.Say` (cast `/Game/Nocturne/UI/WBP_Walk` (`self.WalkView`)) (`KismetArrayLibrary.Array_Get` nf 3) (`KismetArrayLibrary.Array_Get` nf 4) (`KismetStringLibrary.Conv_StringToDouble` (`KismetArrayLibrary.Array_Get` nf 7))))))

; The gamepad while walking: A is Interact already (tools/unreal/setup_input.py). Y opens the notebook and Menu
; pauses, as Tab and P do.
(event `Key|Gamepad_FaceButton_Top`
  (params (Key))
  (:`Pressed`
    (`self.UsePad` true)
    (`self.OpenNotebook`)))

(event `Key|Gamepad_Special_Right`
  (params (Key))
  (:`Pressed`
    (`self.UsePad` true)
    (if (not (`/Game/InspectionSystemPro/Blueprints/Player/BP_InspectionCharacterComponent.bInspectionMenuOpen` (`self.InspectionCharacter`)))
      (`self.OpenPause`))))

; The two look entries of bp_detective_input.dsl, each with the UsePad line added and nothing else changed.
(event `EnhancedInput|/Game/InspectionSystemPro/Blueprints/Input/InspectionCharacter/IA_InspectionLook`
  (params (ActionValue :type "Vector2D Structure"))
  (:`Triggered`
    (`self.UsePad` false)
    (if (not (`/Game/InspectionSystemPro/Blueprints/Player/BP_InspectionCharacterComponent.bInspectionMenuOpen` (`self.InspectionCharacter`)))
      (bind (lx1 ly1) (`KismetMathLibrary.BreakVector2D` ActionValue))
      (bind ls1 (`KismetMathLibrary.SelectFloat` (`self.LookMouse`) 1.0 (> (`self.LookMouse`) 0.0)))
      (`self.Aim` (`KismetMathLibrary.Multiply_DoubleDouble` lx1 ls1) (`KismetMathLibrary.Multiply_DoubleDouble` (`KismetMathLibrary.Multiply_DoubleDouble` ly1 ls1) (`KismetMathLibrary.SelectFloat` 1.0 -1.0 (`self.bInvertLook`)))))))

(event `EnhancedInput|/Game/InspectionSystemPro/Blueprints/Input/InspectionCharacter/IA_InspectionLook_Gamepad`
  (params (ActionValue :type "Vector2D Structure"))
  (:`Triggered`
    (`self.UsePad` true)
    (if (not (`/Game/InspectionSystemPro/Blueprints/Player/BP_InspectionCharacterComponent.bInspectionMenuOpen` (`self.InspectionCharacter`)))
      (bind (lx2 ly2) (`KismetMathLibrary.BreakVector2D` ActionValue))
      (bind ls2 (`KismetMathLibrary.SelectFloat` (`self.LookStick`) 1.0 (> (`self.LookStick`) 0.0)))
      (`self.Aim` (`KismetMathLibrary.Multiply_DoubleDouble` lx2 ls2) (`KismetMathLibrary.Multiply_DoubleDouble` (`KismetMathLibrary.Multiply_DoubleDouble` ly2 ls2) (`KismetMathLibrary.SelectFloat` 1.0 -1.0 (`self.bInvertLook`)))))))
