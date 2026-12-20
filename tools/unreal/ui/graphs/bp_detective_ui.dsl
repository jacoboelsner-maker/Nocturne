; BP_Detective additions for the title and pause menus. Write onto /Game/Nocturne/Blueprints/BP_Detective
; AFTER tools/unreal/bp_detective.dsl (entries here replace same-named ones there; the rest are kept).
; Variables (added by build_ui.py): TitleScreen, PauseScreen (UserWidget object references).
;
; Changed from bp_detective.dsl:
;   ReceiveBeginPlay  the same, plus the title screen at the end
;   OnAiStatus        no longer opens the key screen while the title is up; the title's Begin does that
;   Key|Tab           now calls OpenNotebook, so the pause menu can open the notebook the same way
; New: ShowTitle, OpenNotebook, OpenPause, Key|P, Key|Escape, ApplySavedSettings, OnSavedSettings, ApplySetting.
; Variables for those (added by build_ui.py): SettingsRequest (HttpRequestProxyObject), LastSetting (String).
; In the editor's Play mode Escape also stops play, so P is the key to test with.

(event `self.ReceiveBeginPlay`
  (bind nb (`|CreateWidget` :`Class` "/Game/Nocturne/UI/WBP_Notebook.WBP_Notebook_C" :`OwningPlayer` (`GameplayStatics.GetPlayerController` :`PlayerIndex` 0)))
  (`UserWidget.AddToViewport` nb 1)
  (set `self.Notebook` nb)
  (bind ai_req (`HttpRequestProxyObject.CreateHttpRequestProxyObject` (`KismetStringLibrary.Concat_StrStr` (`/Game/Nocturne/Blueprints/BP_NocturneGameMode.BrainUrl` (cast `/Game/Nocturne/Blueprints/BP_NocturneGameMode` (`GameplayStatics.GetGameMode`))) "/bp/ai") "GET" (make `HttpHeader`) ""))
  (set `self.Request` ai_req)
  (add `HttpRequestProxyObject.OnRequestComplete` ai_req (delegate `OnAiStatus`))
  (`GameplayStatics.PlaySound2D` :`Sound` "/Game/Nocturne/Audio/Music/MU_Salone_2310.MU_Salone_2310")   ; the salon's music, looping (AUDIO_MAP section 3)
  (`self.WatchEvidence`)   ; from bp_detective.dsl: notes a clue when its examine view opens
  (`self.ApplySavedSettings`)
  (`self.ShowTitle`))

; The player's saved settings take hold when the game starts (tools/suspect_brain/settings.py):
; picture settings come back as console commands, the rest as vol and opt lines for ApplySetting.
(event `ApplySavedSettings`
  (bind set_req (`HttpRequestProxyObject.CreateHttpRequestProxyObject` (`KismetStringLibrary.Concat_StrStr` (`/Game/Nocturne/Blueprints/BP_NocturneGameMode.BrainUrl` (cast `/Game/Nocturne/Blueprints/BP_NocturneGameMode` (`GameplayStatics.GetGameMode`))) "/bp/settings/apply") "GET" (make `HttpHeader`) ""))
  (set `self.SettingsRequest` set_req)
  (add `HttpRequestProxyObject.OnRequestComplete` set_req (delegate `OnSavedSettings`)))

(event `OnSavedSettings`
  (params (Response :type String) (bSuccessful :type Boolean) (OutHeader :type "HttpHeader Structure"))
  (if bSuccessful
    (for srow (`KismetStringLibrary.ParseIntoArray` Response "<br>" true)
      (bind sf (`KismetStringLibrary.ParseIntoArray` srow "<t>" false))
      (if (and (`KismetStringLibrary.EqualEqual_StrStr` (`KismetArrayLibrary.Array_Get` sf 0) "cmd") (> (`KismetArrayLibrary.Array_Length` sf) 1))
        (`KismetSystemLibrary.ExecuteConsoleCommand` (`KismetArrayLibrary.Array_Get` sf 1)))
      (if (and (or (`KismetStringLibrary.EqualEqual_StrStr` (`KismetArrayLibrary.Array_Get` sf 0) "vol") (`KismetStringLibrary.EqualEqual_StrStr` (`KismetArrayLibrary.Array_Get` sf 0) "opt")) (> (`KismetArrayLibrary.Array_Length` sf) 2))
        (`self.ApplySetting` (`KismetArrayLibrary.Array_Get` sf 0) (`KismetArrayLibrary.Array_Get` sf 1) (`KismetArrayLibrary.Array_Get` sf 2))))))

; Where the game acts on a setting that is not a console command. Kind is "vol" (Key: everything, voices, music,
; room; Value: 0..1) or "opt" (Key: subtitles, subtitle_size, subtitle_back, text_size, plain_notebook, mono,
; mouse_speed, stick_speed, invert_look, key_<action>; Value as in settings.py).
; TO BE FILLED IN THE EDITOR (queued for the PC session, docs/UI_SPEC.md section 10): it remembers the last
; setting and does nothing else yet, so the Settings screen works and saves while these have no effect.
(event `ApplySetting`
  (params (Kind :type String) (Key :type String) (Value :type String))
  (set `self.LastSetting` (`KismetStringLibrary.Concat_StrStr` (`KismetStringLibrary.Concat_StrStr` Key "=") Value)))

(event `ShowTitle`
  (bind title_pc (`GameplayStatics.GetPlayerController` :`PlayerIndex` 0))
  (bind title_w (`|CreateWidget` :`Class` "/Game/Nocturne/UI/WBP_Title.WBP_Title_C" :`OwningPlayer` title_pc))
  (set `self.TitleScreen` title_w)
  (`UserWidget.AddToViewport` title_w 5)
  (`WidgetBlueprintLibrary.SetInputMode_UIOnlyEx` title_pc title_w "DoNotLock" false)
  (set `PlayerController.bShowMouseCursor` title_pc true))

(event `OnAiStatus`
  (params (Response :type String) (bSuccessful :type Boolean) (OutHeader :type "HttpHeader Structure"))
  (if (and bSuccessful (`KismetStringLibrary.StartsWith` Response "ready<t>0"))
    (if (`KismetSystemLibrary.IsValid` (`self.TitleScreen`))
      (if (not (`UserWidget.IsInViewport` (`self.TitleScreen`)))
        (`self.OpenKeyScreen`))
      (else
        (`self.OpenKeyScreen`)))))

(event `OpenNotebook`
  (`/Game/Nocturne/UI/WBP_Notebook.Toggle` (`self.Notebook`))
  (bind (tpc _tok) (cast `PlayerController` (`self.GetController`) :!pure true))
  (if (`Widget.IsVisible` (`/Game/Nocturne/UI/WBP_Notebook.Panel` (`self.Notebook`)))
    (`WidgetBlueprintLibrary.SetInputMode_GameAndUIEx` tpc :`InMouseLockMode` "DoNotLock" :`bHideCursorDuringCapture` false)
    (set `PlayerController.bShowMouseCursor` tpc true)
    (else
      (`WidgetBlueprintLibrary.SetInputMode_GameOnly` tpc false)
      (set `PlayerController.bShowMouseCursor` tpc false))))

(event `Key|Tab`
  (params (Key))
  (:`Pressed` (`self.OpenNotebook`)))

(event `OpenPause`
  (bind (ppc _pok) (cast `PlayerController` (`self.GetController`) :!pure true))
  (if (`Widget.IsVisible` (`/Game/Nocturne/UI/WBP_Notebook.Panel` (`self.Notebook`)))
    (`/Game/Nocturne/UI/WBP_Notebook.Toggle` (`self.Notebook`)))
  (bind pause_w (`|CreateWidget` :`Class` "/Game/Nocturne/UI/WBP_Pause.WBP_Pause_C" :`OwningPlayer` ppc))
  (set `self.PauseScreen` pause_w)
  (`UserWidget.AddToViewport` pause_w 8)
  (`GameplayStatics.SetGamePaused` true)
  (`WidgetBlueprintLibrary.SetInputMode_UIOnlyEx` ppc pause_w "DoNotLock" false)
  (set `PlayerController.bShowMouseCursor` ppc true))

; While a clue is held up to look at, Escape belongs to the examine view (it closes it), not to the pause menu.
(event `Key|P`
  (params (Key))
  (:`Pressed`
    (if (not (`/Game/InspectionSystemPro/Blueprints/Player/BP_InspectionCharacterComponent.bInspectionMenuOpen` (`self.InspectionCharacter`)))
      (`self.OpenPause`))))

(event `Key|Escape`
  (params (Key))
  (:`Pressed`
    (if (not (`/Game/InspectionSystemPro/Blueprints/Player/BP_InspectionCharacterComponent.bInspectionMenuOpen` (`self.InspectionCharacter`)))
      (`self.OpenPause`))))