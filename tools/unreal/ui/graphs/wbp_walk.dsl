; WBP_Walk: what is on screen while the detective walks (docs/FIRST_NIGHT.md). Write onto /Game/Nocturne/UI/WBP_Walk
; after build_ui.py. Variables (added by build_ui.py): CardLeft, SayLeft (Float). NOT yet run in the editor.
; BP_Detective owns it (tools/unreal/first_night/bp_detective_walk.dsl) and calls:
;   SetPrompt Key Words      the label under the aim dot; empty Words takes it away, empty Key shows words alone
;   ShowCard Key Words Sec   a teaching line on the Inspector's card, for that many seconds
;   Say Name Words Sec       a written line someone says across the room, as a subtitle
;   Away true|false          an interview or a held-up clue is in front (screens with the mouse are seen by Tick)
; Nothing here can be clicked: the whole view lets the mouse through.
; Least sure in 5.9: "HitTestInvisible" as the name SetVisibility takes for that state, and that a widget's Tick
; runs while the game is paused (the Settings screen's 15-second clock rests on the same).

(event `self.Construct`
  (`Widget.SetVisibility` self "HitTestInvisible"))

(event `SetPrompt`
  (params (Key :type String) (Words :type String))
  (if (> (`KismetStringLibrary.Len` Words) 0)
    (`TextBlock.SetText` (`self.PromptWords`) (`KismetTextLibrary.Conv_StringToText` Words))
    (`TextBlock.SetText` (`self.PromptKey`) (`KismetTextLibrary.Conv_StringToText` Key))
    (if (> (`KismetStringLibrary.Len` Key) 0)
      (`Widget.SetVisibility` (`self.PromptKeyCap`) "HitTestInvisible")
      (else
        (`Widget.SetVisibility` (`self.PromptKeyCap`) "Collapsed")))
    (`Widget.SetVisibility` (`self.PromptRow`) "HitTestInvisible")
    (else
      (`Widget.SetVisibility` (`self.PromptRow`) "Collapsed"))))

(event `ShowCard`
  (params (Key :type String) (Words :type String) (Seconds :type "Float (double-precision)"))
  (`TextBlock.SetText` (`self.CardWords`) (`KismetTextLibrary.Conv_StringToText` Words))
  (`TextBlock.SetText` (`self.CardKey`) (`KismetTextLibrary.Conv_StringToText` Key))
  (if (> (`KismetStringLibrary.Len` Key) 0)
    (`Widget.SetVisibility` (`self.CardKeyCap`) "HitTestInvisible")
    (else
      (`Widget.SetVisibility` (`self.CardKeyCap`) "Collapsed")))
  (set `self.CardLeft` Seconds)
  (`Widget.SetVisibility` (`self.Card`) "HitTestInvisible"))

(event `Say`
  (params (Name :type String) (Words :type String) (Seconds :type "Float (double-precision)"))
  (`TextBlock.SetText` (`self.SayName`) (`KismetTextLibrary.Conv_StringToText` Name))
  (`TextBlock.SetText` (`self.SayWords`) (`KismetTextLibrary.Conv_StringToText` Words))
  (set `self.SayLeft` Seconds)
  (`Widget.SetVisibility` (`self.SayRow`) "HitTestInvisible"))

; The detective says when an interview or a held-up clue is in front. Any screen that has the mouse (the notebook,
; pause, settings, the headset card) is seen here by itself, because Tick still runs while the game is paused and the
; detective's timer does not.
(event `Away`
  (params (bAway :type Boolean))
  (set `self.bAway` bAway))

; Everything sits in the holder All, hidden while something is in front. The card and the spoken line count down
; only while they can be seen, so neither is used up under a menu or during an interview.
(event `self.Tick`
  (params (MyGeometry) (InDeltaTime))
  (if (or (`self.bAway`) (`PlayerController.bShowMouseCursor` (`UserWidget.GetOwningPlayer` self)))
    (`Widget.SetVisibility` (`self.All`) "Collapsed")
    (else
      (`Widget.SetVisibility` (`self.All`) "HitTestInvisible")
      (if (`Widget.IsVisible` (`self.Card`))
        (set `self.CardLeft` (- (`self.CardLeft`) InDeltaTime))
        (if (< (`self.CardLeft`) 0.0)
          (`Widget.SetVisibility` (`self.Card`) "Collapsed")))
      (if (`Widget.IsVisible` (`self.SayRow`))
        (set `self.SayLeft` (- (`self.SayLeft`) InDeltaTime))
        (if (< (`self.SayLeft`) 0.0)
          (`Widget.SetVisibility` (`self.SayRow`) "Collapsed"))))))
