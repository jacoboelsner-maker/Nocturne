; WBP_Accusation: the accusation in three steps (who, why, say it). Write onto /Game/Nocturne/UI/WBP_Accusation
; after build_ui.py and after wbp_ending.dsl.
; Variables (added by build_ui.py): Accused, AccusedName (String), Request, PickRequest (HttpRequestProxyObject),
; Picks (String), PickAt (Integer), Laid1..3 and LaidName1..3 (String): the picker, at the end of this file.
; Same route and same answer as the old WBP_Accuse (POST /bp/accuse?game=&accused=, body = the reasoning), with
; &attached= added for the lines laid beside the words:
;   verdict<t>outcome<t>ending title<t>ending text<t>can_retry     or     refused<t>why
; A refusal or no answer is not counted as an attempt: the player goes back to the page with the reason in plain words.
; The steps are three borders on one page; only one is visible at a time.

(event `Choose`
  (params (Id :type String) (Full :type String))
  (set `self.Accused` Id)
  (set `self.AccusedName` Full)
  (`TextBlock.SetText` (`self.Chosen`) (`KismetTextLibrary.Conv_StringToText` (`KismetStringLibrary.Concat_StrStr` (`KismetStringLibrary.Concat_StrStr` "You name " Full) "."))))

(event `self.BtnLucia.OnClicked`
  (`self.Choose` "lucia" "Lucia Vale"))

(event `self.BtnNico.OnClicked`
  (`self.Choose` "nico" "Nico Serra"))

(event `self.BtnEnzo.OnClicked`
  (`self.Choose` "enzo" "Enzo Rinaldi"))

; step: 1 who, 2 why, 3 say it
(event `ShowStep`
  (params (Step :type Integer))
  (`Widget.SetVisibility` (`self.StepWho`) "Collapsed")
  (`Widget.SetVisibility` (`self.StepWhy`) "Collapsed")
  (`Widget.SetVisibility` (`self.StepSay`) "Collapsed")
  (if (== Step 1)
    (`Widget.SetVisibility` (`self.StepWho`) "Visible")
    (else
      (if (== Step 2)
        (`Widget.SetVisibility` (`self.StepWhy`) "Visible")
        (else
          (`Widget.SetVisibility` (`self.StepSay`) "Visible"))))))

(event `self.BtnNext.OnClicked`
  (if (> (`KismetStringLibrary.Len` (`self.Accused`)) 0)
    (`TextBlock.SetText` (`self.WhyHead`) (`KismetTextLibrary.Conv_StringToText` (`KismetStringLibrary.Concat_StrStr` (`KismetStringLibrary.Concat_StrStr` "You name " (`self.AccusedName`)) ".")))
    (`TextBlock.SetText` (`self.WhyNote`) "")
    (`self.ShowStep` 2)
    (`self.LoadPicks`)
    (else
      (`TextBlock.SetText` (`self.Chosen`) "Name one of the three first."))))

(event `self.BtnChange.OnClicked`
  (`self.ShowStep` 1))

(event `self.BtnRead.OnClicked`
  (bind said (`KismetStringLibrary.TrimTrailing` (`KismetStringLibrary.Trim` (`KismetTextLibrary.Conv_TextToString` (`MultiLineEditableTextBox.GetText` (`self.Reason`))))))
  (if (> (`KismetStringLibrary.Len` said) 0)
    (`TextBlock.SetText` (`self.SayHead`) (`KismetTextLibrary.Conv_StringToText` (`KismetStringLibrary.Concat_StrStr` (`KismetStringLibrary.Concat_StrStr` "You name " (`self.AccusedName`)) ".")))
    (`TextBlock.SetText` (`self.SayReason`) (`KismetTextLibrary.Conv_StringToText` said))
    (`TextBlock.SetText` (`self.SayNote`) "")
    (`TextBlock.SetText` (`self.WhyNote`) "")
    (`Widget.SetIsEnabled` (`self.BtnSay`) true)
    (`Widget.SetIsEnabled` (`self.BtnEdit`) true)
    (`self.ShowStep` 3)
    (else
      (`TextBlock.SetText` (`self.WhyNote`) "Say how, when and why first."))))

(event `self.BtnEdit.OnClicked`
  (`self.ShowStep` 2))

(event `self.BtnSay.OnClicked`
  (bind gm (cast `/Game/Nocturne/Blueprints/BP_NocturneGameMode` (`GameplayStatics.GetGameMode`)))
  (`Widget.SetIsEnabled` (`self.BtnSay`) false)
  (`Widget.SetIsEnabled` (`self.BtnEdit`) false)
  (`TextBlock.SetText` (`self.SayNote`) "The room is very quiet.")
  (`GameplayStatics.PlaySound2D` :`Sound` "/Game/Nocturne/Audio/Stingers/ST_Accuse.ST_Accuse")
  (bind req (`HttpRequestProxyObject.CreateHttpRequestProxyObject`
    ; only the lines the player laid down go with the words (the helper drops an empty place)
    (`KismetStringLibrary.Concat_StrStr` (`KismetStringLibrary.Concat_StrStr` (`KismetStringLibrary.Concat_StrStr` (`KismetStringLibrary.Concat_StrStr` (`KismetStringLibrary.Concat_StrStr` (`KismetStringLibrary.Concat_StrStr` (`KismetStringLibrary.Concat_StrStr` (`KismetStringLibrary.Concat_StrStr` (`KismetStringLibrary.Concat_StrStr` (`KismetStringLibrary.Concat_StrStr` (`/Game/Nocturne/Blueprints/BP_NocturneGameMode.BrainUrl` (cast `/Game/Nocturne/Blueprints/BP_NocturneGameMode` (`GameplayStatics.GetGameMode`))) "/bp/accuse?game=") (`/Game/Nocturne/Blueprints/BP_NocturneGameMode.GameId` gm)) "&accused=") (`self.Accused`)) "&attached=") (`self.Laid1`)) ",") (`self.Laid2`)) ",") (`self.Laid3`))
    "POST" (make `HttpHeader`) (`KismetStringLibrary.TrimTrailing` (`KismetStringLibrary.Trim` (`KismetTextLibrary.Conv_TextToString` (`MultiLineEditableTextBox.GetText` (`self.Reason`)))))))
  (set `self.Request` req)
  (add `HttpRequestProxyObject.OnRequestComplete` req (delegate `OnVerdict`)))

(event `OnVerdict`
  (params (Response :type String) (bSuccessful :type Boolean) (OutHeader :type "HttpHeader Structure"))
  (bind vf (`KismetStringLibrary.ParseIntoArray` Response "<t>" false))
  (if (and bSuccessful (`KismetStringLibrary.EqualEqual_StrStr` (`KismetArrayLibrary.Array_Get` vf 0) "verdict"))
    (bind pc (`UserWidget.GetOwningPlayer` self))
    (bind card (`|CreateWidget` :`Class` "/Game/Nocturne/UI/WBP_Ending.WBP_Ending_C" :`OwningPlayer` pc))
    (`/Game/Nocturne/UI/WBP_Ending.Show` card (`KismetArrayLibrary.Array_Get` vf 2) (`KismetArrayLibrary.Array_Get` vf 3) (`KismetStringLibrary.EqualEqual_StrStr` (`KismetArrayLibrary.Array_Get` vf 4) "1"))
    (`UserWidget.AddToViewport` card 30)
    (`WidgetBlueprintLibrary.SetInputMode_UIOnlyEx` pc card "DoNotLock" false)
    (`Widget.RemoveFromParent` self)
    (else
      (if bSuccessful
        (`TextBlock.SetText` (`self.WhyNote`) (`KismetTextLibrary.Conv_StringToText` (`KismetStringLibrary.Concat_StrStr` "Not yet:  " (`KismetArrayLibrary.Array_Get` vf 1))))
        (else
          (`TextBlock.SetText` (`self.WhyNote`) "No answer. The suspects' AI helper is not running on this PC.")))
      (`self.ShowStep` 2))))

; ---------------------------------------------------------------------------------------------------------------
; The picker on step two (ui_text "accuse.attach"): the player may lay up to three notebook lines beside their words.
; GET /bp/attachable?game=  ->  pick<t>id<t>title, one row for each line that can be laid (never dressing), or "none".
; Picks keeps that answer as it came; PickAt is the row on show; Laid1..3 are the ids laid down ("" = empty place) and
; LaidName1..3 their titles. Only those ids are sent, as &attached=id,id,id: never the whole notebook.
(event `LoadPicks`
  (set `self.Picks` "")
  (set `self.PickAt` 0)
  (`self.ShowPick`)
  (bind preq (`HttpRequestProxyObject.CreateHttpRequestProxyObject`
    (`KismetStringLibrary.Concat_StrStr` (`KismetStringLibrary.Concat_StrStr` (`/Game/Nocturne/Blueprints/BP_NocturneGameMode.BrainUrl` (cast `/Game/Nocturne/Blueprints/BP_NocturneGameMode` (`GameplayStatics.GetGameMode`))) "/bp/attachable?game=") (`/Game/Nocturne/Blueprints/BP_NocturneGameMode.GameId` (cast `/Game/Nocturne/Blueprints/BP_NocturneGameMode` (`GameplayStatics.GetGameMode`))))
    "GET" (make `HttpHeader`) ""))
  (set `self.PickRequest` preq)
  (add `HttpRequestProxyObject.OnRequestComplete` preq (delegate `OnPicks`)))

(event `OnPicks`
  (params (Response :type String) (bSuccessful :type Boolean) (OutHeader :type "HttpHeader Structure"))
  (if (and bSuccessful (`KismetStringLibrary.StartsWith` Response "pick<t>"))
    (set `self.Picks` Response))
  (`self.ShowPick`))

; The row on show, and what is laid down. A line that is laid down says so in front of its title.
(event `ShowPick`
  (bind prow (`KismetStringLibrary.ParseIntoArray` (`self.Picks`) "<br>" true))
  (bind pn (`KismetArrayLibrary.Array_Length` prow))
  (if (== pn 0)
    (`TextBlock.SetText` (`self.PickTitle`) "Nothing in your notebook can be laid down yet.")
    (`Widget.SetIsEnabled` (`self.BtnLay`) false)
    (else
      (if (>= (`self.PickAt`) pn)
        (set `self.PickAt` 0))
      (if (< (`self.PickAt`) 0)
        (set `self.PickAt` (- pn 1)))
      (bind pf (`KismetStringLibrary.ParseIntoArray` (`KismetArrayLibrary.Array_Get` prow (`self.PickAt`)) "<t>" false))
      (bind pid (`KismetArrayLibrary.Array_Get` pf 1))
      (`Widget.SetIsEnabled` (`self.BtnLay`) true)
      (if (or (`KismetStringLibrary.EqualEqual_StrStr` pid (`self.Laid1`)) (or (`KismetStringLibrary.EqualEqual_StrStr` pid (`self.Laid2`)) (`KismetStringLibrary.EqualEqual_StrStr` pid (`self.Laid3`))))
        (`TextBlock.SetText` (`self.PickTitle`) (`KismetTextLibrary.Conv_StringToText` (`KismetStringLibrary.Concat_StrStr` "Laid down:  " (`KismetArrayLibrary.Array_Get` pf 2))))
        (else
          (`TextBlock.SetText` (`self.PickTitle`) (`KismetTextLibrary.Conv_StringToText` (`KismetArrayLibrary.Array_Get` pf 2)))))))
  (if (and (== (`KismetStringLibrary.Len` (`self.Laid1`)) 0) (and (== (`KismetStringLibrary.Len` (`self.Laid2`)) 0) (== (`KismetStringLibrary.Len` (`self.Laid3`)) 0)))
    (`TextBlock.SetText` (`self.LaidList`) "Nothing is laid beside your words. Three lines at most; none is needed.")
    (`TextBlock.SetText` (`self.SayLaid`) "")
    (else
      (`TextBlock.SetText` (`self.LaidList`) (`KismetTextLibrary.Conv_StringToText` (`KismetStringLibrary.Concat_StrStr` (`KismetStringLibrary.Concat_StrStr` (`KismetStringLibrary.Concat_StrStr` (`KismetStringLibrary.Concat_StrStr` (`KismetStringLibrary.Concat_StrStr` "Beside your words:  " (`self.LaidName1`)) "   ") (`self.LaidName2`)) "   ") (`self.LaidName3`))))
      (`TextBlock.SetText` (`self.SayLaid`) (`KismetTextLibrary.Conv_StringToText` (`KismetStringLibrary.Concat_StrStr` (`KismetStringLibrary.Concat_StrStr` (`KismetStringLibrary.Concat_StrStr` (`KismetStringLibrary.Concat_StrStr` (`KismetStringLibrary.Concat_StrStr` "Laid beside your words:  " (`self.LaidName1`)) "   ") (`self.LaidName2`)) "   ") (`self.LaidName3`)))))))

(event `self.BtnPickNext.OnClicked`
  (set `self.PickAt` (+ (`self.PickAt`) 1))
  (`self.ShowPick`))

(event `self.BtnPickPrev.OnClicked`
  (set `self.PickAt` (- (`self.PickAt`) 1))
  (`self.ShowPick`))

; Lay the line on show down, or take it back if it is down already. Three places; a fourth is refused in plain words.
(event `self.BtnLay.OnClicked`
  (bind lrow (`KismetStringLibrary.ParseIntoArray` (`self.Picks`) "<br>" true))
  (if (> (`KismetArrayLibrary.Array_Length` lrow) 0)
    (bind lf (`KismetStringLibrary.ParseIntoArray` (`KismetArrayLibrary.Array_Get` lrow (`self.PickAt`)) "<t>" false))
    (bind lid (`KismetArrayLibrary.Array_Get` lf 1))
    (bind lname (`KismetArrayLibrary.Array_Get` lf 2))
    (`TextBlock.SetText` (`self.WhyNote`) "")
    ; One two-way choice inside the next: the graph language has no elif, and an else must be the last thing in its if.
    (if (`KismetStringLibrary.EqualEqual_StrStr` lid (`self.Laid1`))
      (set `self.Laid1` "")
      (set `self.LaidName1` "")
      (else
        (if (`KismetStringLibrary.EqualEqual_StrStr` lid (`self.Laid2`))
          (set `self.Laid2` "")
          (set `self.LaidName2` "")
          (else
            (if (`KismetStringLibrary.EqualEqual_StrStr` lid (`self.Laid3`))
              (set `self.Laid3` "")
              (set `self.LaidName3` "")
              (else
                (if (== (`KismetStringLibrary.Len` (`self.Laid1`)) 0)
                  (set `self.Laid1` lid)
                  (set `self.LaidName1` lname)
                  (else
                    (if (== (`KismetStringLibrary.Len` (`self.Laid2`)) 0)
                      (set `self.Laid2` lid)
                      (set `self.LaidName2` lname)
                      (else
                        (if (== (`KismetStringLibrary.Len` (`self.Laid3`)) 0)
                          (set `self.Laid3` lid)
                          (set `self.LaidName3` lname)
                          (else
                            (`TextBlock.SetText` (`self.WhyNote`) "Three lines at most. Take one back first.")))))))))))))
    (`self.ShowPick`)))

(event `self.BtnBack.OnClicked`
  (`WidgetBlueprintLibrary.SetInputMode_GameOnly` (`UserWidget.GetOwningPlayer` self) false)   ; the notebook was put away, so nothing is open
  (set `PlayerController.bShowMouseCursor` (`UserWidget.GetOwningPlayer` self) false)
  (`Widget.RemoveFromParent` self))
