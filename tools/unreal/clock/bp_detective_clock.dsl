; BP_Detective additions for the clock of the night (tools/suspect_brain/clock.py, docs/CLOCK.md).
; Write onto /Game/Nocturne/Blueprints/BP_Detective AFTER ui/graphs/bp_detective_ui.dsl, whose ReceiveBeginPlay
; starts the two-second timer on AskClock (tools/unreal/clock/apply_clock.ps1 does it). NOT yet run in the editor.
; Variables (apply_clock.ps1 adds them): ClockRequest (HttpRequestProxyObject, held as Object), bLastCall, bNightSeen (Boolean).
; fresh is 1 until an answer has carried the hour's light: on such an asking the helper sends it whole
; (tools/suspect_brain/atmosphere.py), and BP_NocturneGameMode.NightRow sets it (tools/unreal/night/).
;
; AskClock tells the helper where the player stands and is told the time. The helper works out the room, counts a
; minute for a change of room, and answers with lines:
;   clock<t>minutes<t>HH:MM<t>phase<t>room<t>crickets<t>birds<t>sky      always, first
;   chime<t>1..4      strike<t>1..12      caption<t>beat id<t>words<t>seconds      each at most once
; Walking is 0 while a suspect is being questioned (BeginInterview hides the pawn), while a clue is held up, and
; while the notebook is open: then no caption is handed over, so none is lost under a screen. A paused game stops
; the timer by itself.
; Least sure in 5.9: `Actor.bHidden` read on self, Conv_StringToInt, and that a timer set by name reaches an event
; written by a later graph file.
(event `AskClock`
  (bind kgm (cast `/Game/Nocturne/Blueprints/BP_NocturneGameMode` (`GameplayStatics.GetGameMode`)))
  (bind (kx ky _kz) (`KismetMathLibrary.BreakVector` (`Actor.K2_GetActorLocation` self)))
  (bind kbusy (or (or (`Actor.bHidden` self) (`/Game/InspectionSystemPro/Blueprints/Player/BP_InspectionCharacterComponent.bInspectionMenuOpen` (`self.InspectionCharacter`))) (`Widget.IsVisible` (`/Game/Nocturne/UI/WBP_Notebook.Panel` (`self.Notebook`)))))
  (bind kreq (`HttpRequestProxyObject.CreateHttpRequestProxyObject`
    (`KismetStringLibrary.Concat_StrStr` (`KismetStringLibrary.Concat_StrStr` (`KismetStringLibrary.Concat_StrStr` (`KismetStringLibrary.Concat_StrStr` (`KismetStringLibrary.Concat_StrStr` (`KismetStringLibrary.Concat_StrStr` (`KismetStringLibrary.Concat_StrStr` (`KismetStringLibrary.Concat_StrStr` (`KismetStringLibrary.Concat_StrStr` (`KismetStringLibrary.Concat_StrStr` (`/Game/Nocturne/Blueprints/BP_NocturneGameMode.BrainUrl` kgm) "/bp/clock?game=") (`/Game/Nocturne/Blueprints/BP_NocturneGameMode.GameId` kgm)) "&x=") (`KismetStringLibrary.Conv_DoubleToString` kx)) "&y=") (`KismetStringLibrary.Conv_DoubleToString` ky)) "&walking=") (`KismetMathLibrary.SelectString` "0" "1" kbusy)) "&fresh=") (`KismetMathLibrary.SelectString` "0" "1" (`self.bNightSeen`)))
    "POST" (make `HttpHeader`) ""))
  (set `self.ClockRequest` kreq)
  (add `HttpRequestProxyObject.OnRequestComplete` kreq (delegate `OnClock`)))

(event `OnClock`
  (params (Response :type String) (bSuccessful :type Boolean) (OutHeader :type "HttpHeader Structure"))
  (if (and bSuccessful (`KismetStringLibrary.StartsWith` Response "clock<t>"))
    (bind ogm (cast `/Game/Nocturne/Blueprints/BP_NocturneGameMode` (`GameplayStatics.GetGameMode`)))
    ; the same test AskClock sends as walking: the last call never opens over an interview, a clue held up or the notebook
    (bind obusy (or (or (`Actor.bHidden` self) (`/Game/InspectionSystemPro/Blueprints/Player/BP_InspectionCharacterComponent.bInspectionMenuOpen` (`self.InspectionCharacter`))) (`Widget.IsVisible` (`/Game/Nocturne/UI/WBP_Notebook.Panel` (`self.Notebook`)))))
    ; once an answer has carried the hour (a moon row), the level has been told it: fresh goes to 0 (AskClock)
    (if (`KismetStringLibrary.Contains` Response "<br>moon<t>" false false)
      (set `self.bNightSeen` true))
    (for orow (`KismetStringLibrary.ParseIntoArray` Response "<br>" true)
      (bind of (`KismetStringLibrary.ParseIntoArray` orow "<t>" false))
      ; the hour's light and air: every row goes to the game mode, which sets what it knows (bp_gamemode_night.dsl)
      (`/Game/Nocturne/Blueprints/BP_NocturneGameMode.NightRow` ogm of)
      (if (and (`KismetStringLibrary.EqualEqual_StrStr` (`KismetArrayLibrary.Array_Get` of 0) "clock") (> (`KismetArrayLibrary.Array_Length` of) 7))
        (set `/Game/Nocturne/Blueprints/BP_NocturneGameMode.NightMinutes` ogm (`KismetStringLibrary.Conv_StringToDouble` (`KismetArrayLibrary.Array_Get` of 1)))
        (set `/Game/Nocturne/Blueprints/BP_NocturneGameMode.Phase` ogm (`KismetArrayLibrary.Array_Get` of 3))
        (set `/Game/Nocturne/Blueprints/BP_NocturneGameMode.Room` ogm (`KismetArrayLibrary.Array_Get` of 4))
        (`/Game/Nocturne/Blueprints/BP_NocturneGameMode.ApplyNight` ogm
          (`KismetStringLibrary.Conv_StringToDouble` (`KismetArrayLibrary.Array_Get` of 5))
          (`KismetStringLibrary.Conv_StringToDouble` (`KismetArrayLibrary.Array_Get` of 6))
          (`KismetStringLibrary.Conv_StringToDouble` (`KismetArrayLibrary.Array_Get` of 7)))
        ; six o'clock, and nobody finally accused: once, while the player walks, the last call (LastCall, below)
        (if (and (`KismetStringLibrary.EqualEqual_StrStr` (`KismetArrayLibrary.Array_Get` of 3) "lastcall") (and (not (`self.bLastCall`)) (not obusy)))
          (set `self.bLastCall` true)
          (`self.LastCall`))
        (if (`KismetStringLibrary.EqualEqual_StrStr` (`KismetArrayLibrary.Array_Get` of 3) "night")
          (set `self.bLastCall` false)))
      ; a chime of 4 is the hour: the strike line that follows rings the four phrases and the strokes as one
      (if (and (and (`KismetStringLibrary.EqualEqual_StrStr` (`KismetArrayLibrary.Array_Get` of 0) "chime") (> (`KismetArrayLibrary.Array_Length` of) 1)) (not (`KismetStringLibrary.EqualEqual_StrStr` (`KismetArrayLibrary.Array_Get` of 1) "4")))
        (`/Game/Nocturne/Blueprints/BP_NocturneGameMode.Ring` ogm (`KismetStringLibrary.Conv_StringToInt` (`KismetArrayLibrary.Array_Get` of 1)) 0))
      (if (and (`KismetStringLibrary.EqualEqual_StrStr` (`KismetArrayLibrary.Array_Get` of 0) "strike") (> (`KismetArrayLibrary.Array_Length` of) 1))
        (`/Game/Nocturne/Blueprints/BP_NocturneGameMode.Ring` ogm 4 (`KismetStringLibrary.Conv_StringToInt` (`KismetArrayLibrary.Array_Get` of 1))))
      ; the detective's caption for the hour, in the one line of text the walking view has today (as the teaching
      ; lines are, bp_detective_ui.dsl OnHint; its own typewriter line is UI_SPEC.md section 4.3)
      (if (and (`KismetStringLibrary.EqualEqual_StrStr` (`KismetArrayLibrary.Array_Get` of 0) "caption") (> (`KismetArrayLibrary.Array_Length` of) 2))
        (`/Game/Nocturne/UI/WBP_Notebook.ShowToast` (`self.Notebook`) (`KismetArrayLibrary.Array_Get` of 2))))))

; Six o'clock. The helper takes no more questions from here (it answers "lastcall" to one), so the only thing left
; is the accusation. This opens the accusation page the notebook's Accuse button opens, after the detective's line.
; The story-extras work adds the scene before it (DAWN_LAST_CALL: the clock strikes six, Enzo speaks) and what
; happens if the player names nobody (POST /bp/silence): when that is in the editor, it is played from here.
(event `LastCall`
  (`/Game/Nocturne/UI/WBP_Notebook.ShowToast` (`self.Notebook`) "Six o'clock. There is a launch on the water, and ten minutes of the night left.")
  (bind (lpc _lok) (cast `PlayerController` (`self.GetController`) :!pure true))
  (bind lw (`|CreateWidget` :`Class` "/Game/Nocturne/UI/WBP_Accusation.WBP_Accusation_C" :`OwningPlayer` lpc))
  (`UserWidget.AddToViewport` lw 20)
  (`WidgetBlueprintLibrary.SetInputMode_UIOnlyEx` lpc lw "DoNotLock" false)
  (set `PlayerController.bShowMouseCursor` lpc true))
