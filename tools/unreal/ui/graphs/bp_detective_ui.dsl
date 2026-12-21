; BP_Detective additions for the title and pause menus. Write onto /Game/Nocturne/Blueprints/BP_Detective
; AFTER tools/unreal/bp_detective.dsl (entries here replace same-named ones there; the rest are kept).
; Variables (added by build_ui.py): TitleScreen, PauseScreen (UserWidget object references).
;
; Changed from bp_detective.dsl:
;   ReceiveBeginPlay  the same, plus the title screen at the end
;   OnAiStatus        no longer opens the key screen while the title is up; the title's Begin does that
;   Key|Tab           now calls OpenNotebook, so the pause menu can open the notebook the same way
; New: ShowTitle, OpenNotebook, OpenPause, Key|P, Key|Escape, ApplySavedSettings, OnSavedSettings, ApplySetting.
; D59 (docs/KEYS.md): Key|Tab and Key|P became the IA_Notebook and IA_Pause events, so the player can move them;
; this file deletes the old Key|Tab and Key|P entries. OnSavedSettings passes unmap lines on to UnmapKey, below it.
; Variables for those (added by build_ui.py): SettingsRequest (HttpRequestProxyObject), LastSetting (String).
; New at the end: Hint, OnHint (the three teaching lines). Variable: HintRequest (HttpRequestProxyObject).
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
  ; the saved night: where the player stands is reported every minute (SaveNow, below)
  (`KismetSystemLibrary.K2_SetTimer` self "SaveNow" 60.0 true)
  ; the clock of the night: the helper is told where the player stands and answers with the time (AskClock,
  ; tools/unreal/clock/bp_detective_clock.dsl, written after this file)
  (`KismetSystemLibrary.K2_SetTimer` self "AskClock" 2.0 true)
  ; the frame record: once a second the helper is told how the last second drew (SendFrames,
  ; tools/unreal/perf/bp_detective_frames.dsl, written after this file); it stops itself if the record is off
  (`KismetSystemLibrary.K2_SetTimer` self "SendFrames" 1.0 true)
  (`self.ShowTitle`)
  ; the scripted tour for measuring the packaged game: only with -NocturneTour (tools/unreal/perf/bp_detective_tour.dsl)
  (`self.TourMaybe`))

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
        (`self.ApplySetting` (`KismetArrayLibrary.Array_Get` sf 0) (`KismetArrayLibrary.Array_Get` sf 1) (`KismetArrayLibrary.Array_Get` sf 2)))
      (if (and (`KismetStringLibrary.EqualEqual_StrStr` (`KismetArrayLibrary.Array_Get` sf 0) "unmap") (> (`KismetArrayLibrary.Array_Length` sf) 1))
        (`self.UnmapKey` (`KismetArrayLibrary.Array_Get` sf 1))))))

; The game's side of the Keys list (D59, docs/KEYS.md). The keys themselves live in Enhanced Input's user settings,
; which save them in the player's own save slot and load them when the game starts. The helper
; (tools/suspect_brain/settings.py) decides whether a key may be used; these two only carry its decision into the
; game's input. IMC_Nocturne is registered here too, because a start-up unmap line can come before the controller has.

; Give a mapping of IMC_Nocturne the key the Settings screen has just caught, and keep it.
(event `MapKey`
  (params (Mapping :type String) (NewKey :type "Key Structure"))
  (bind map_us (`EnhancedInputLocalPlayerSubsystem.GetUserSettings` (pcsubsystem `EnhancedInputLocalPlayerSubsystem` (`GameplayStatics.GetPlayerController` :`PlayerIndex` 0))))
  (if (`KismetSystemLibrary.IsValid` map_us)
    (if (not (`EnhancedInputUserSettings.IsMappingContextRegistered` map_us "/Game/Nocturne/Input/IMC_Nocturne.IMC_Nocturne"))
      (`EnhancedInputUserSettings.RegisterInputMappingContext` map_us "/Game/Nocturne/Input/IMC_Nocturne.IMC_Nocturne"))
    (bind _map_why (`EnhancedInputUserSettings.MapPlayerKey` map_us (make `MapPlayerKeyArgs` :`MappingName` (`KismetStringLibrary.Conv_StringToName` Mapping) :`Slot` (enumliteral `EPlayerMappableKeySlot` "First") :`NewKey` NewKey) :!pure false))
    (`EnhancedInputUserSettings.ApplySettings` map_us)
    (`EnhancedInputUserSettings.SaveSettings` map_us)))

; Put a mapping back on the key the game ships with (Reset this tab, and at the start for every key the helper
; holds at its default, so the two never tell the player different things).
(event `UnmapKey`
  (params (Mapping :type String))
  (bind unmap_us (`EnhancedInputLocalPlayerSubsystem.GetUserSettings` (pcsubsystem `EnhancedInputLocalPlayerSubsystem` (`GameplayStatics.GetPlayerController` :`PlayerIndex` 0))))
  (if (`KismetSystemLibrary.IsValid` unmap_us)
    (if (not (`EnhancedInputUserSettings.IsMappingContextRegistered` unmap_us "/Game/Nocturne/Input/IMC_Nocturne.IMC_Nocturne"))
      (`EnhancedInputUserSettings.RegisterInputMappingContext` unmap_us "/Game/Nocturne/Input/IMC_Nocturne.IMC_Nocturne"))
    (bind _unmap_why (`EnhancedInputUserSettings.ResetAllPlayerKeysInRow` unmap_us (make `MapPlayerKeyArgs` :`MappingName` (`KismetStringLibrary.Conv_StringToName` Mapping) :`Slot` (enumliteral `EPlayerMappableKeySlot` "First")) :!pure false))
    (`EnhancedInputUserSettings.ApplySettings` unmap_us)
    (`EnhancedInputUserSettings.SaveSettings` unmap_us)))

; The key events the player's keys replaced (D59). Deleting one that is already gone only warns.
(event `Key|Tab` :!delete)
(event `Key|P` :!delete)


; Where the game acts on a setting that is not a console command. Kind is "vol" (Key: everything, voices, music,
; room; Value: 0..1) or "opt" (Key: subtitles, subtitle_size, subtitle_back, text_size, plain_notebook, mono,
; mouse_speed, stick_speed, invert_look, key_<action>; Value as in settings.py).
; Acted on here (PC, 2026-12-21): the four volumes, through one sound mix that holds an override for each group
; (Mix_Settings, made by tools/unreal/make_settings_mix.py), and mouse speed, stick speed and invert look, which the look
; handlers in bp_detective_input.dsl read, and subtitle size and background, which BP_Suspect.BeginInterview hands to
; WBP_Interview.SetLook. Mono, text size and plain notebook are not acted on, and the Settings screen does not show them
; (settings.HIDDEN). The key_<action> lines need nothing here: the keys themselves are moved by MapKey and UnmapKey
; (tools/unreal/keys/bp_detective_keys.dsl, D59); the lines only tell the walking view which key to name.
; Variables: LookMouse, LookStick (Float; 0 means not set, read as 1), bInvertLook (Boolean), SubSize, SubBack (String).
(event `ApplySetting`
  (params (Kind :type String) (Key :type String) (Value :type String))
  (set `self.LastSetting` (`KismetStringLibrary.Concat_StrStr` (`KismetStringLibrary.Concat_StrStr` Key "=") Value))
  (bind av (`KismetStringLibrary.Conv_StringToDouble` Value))
  (if (`KismetStringLibrary.EqualEqual_StrStr` Kind "vol")
    (if (`KismetStringLibrary.EqualEqual_StrStr` Key "everything")
      (`GameplayStatics.SetSoundMixClassOverride` :`InSoundMixModifier` "/Game/Nocturne/Audio/Mixes/Mix_Settings.Mix_Settings" :`InSoundClass` "/Game/Nocturne/Audio/Classes/SC_Master.SC_Master" :`Volume` av :`Pitch` 1.0 :`FadeInTime` 0.2 :`bApplyToChildren` true))
    (if (`KismetStringLibrary.EqualEqual_StrStr` Key "voices")
      (`GameplayStatics.SetSoundMixClassOverride` :`InSoundMixModifier` "/Game/Nocturne/Audio/Mixes/Mix_Settings.Mix_Settings" :`InSoundClass` "/Game/Nocturne/Audio/Classes/SC_Voice.SC_Voice" :`Volume` av :`Pitch` 1.0 :`FadeInTime` 0.2 :`bApplyToChildren` true))
    (if (`KismetStringLibrary.EqualEqual_StrStr` Key "music")
      (`GameplayStatics.SetSoundMixClassOverride` :`InSoundMixModifier` "/Game/Nocturne/Audio/Mixes/Mix_Settings.Mix_Settings" :`InSoundClass` "/Game/Nocturne/Audio/Classes/SC_Music.SC_Music" :`Volume` av :`Pitch` 1.0 :`FadeInTime` 0.2 :`bApplyToChildren` true))
    (if (`KismetStringLibrary.EqualEqual_StrStr` Key "room")
      (`GameplayStatics.SetSoundMixClassOverride` :`InSoundMixModifier` "/Game/Nocturne/Audio/Mixes/Mix_Settings.Mix_Settings" :`InSoundClass` "/Game/Nocturne/Audio/Classes/SC_Ambience.SC_Ambience" :`Volume` av :`Pitch` 1.0 :`FadeInTime` 0.2 :`bApplyToChildren` true))
    (if (`KismetStringLibrary.EqualEqual_StrStr` Key "room")
      (`GameplayStatics.SetSoundMixClassOverride` :`InSoundMixModifier` "/Game/Nocturne/Audio/Mixes/Mix_Settings.Mix_Settings" :`InSoundClass` "/Game/Nocturne/Audio/Classes/SC_SFX.SC_SFX" :`Volume` av :`Pitch` 1.0 :`FadeInTime` 0.2 :`bApplyToChildren` true))
    (`GameplayStatics.PushSoundMixModifier` :`InSoundMixModifier` "/Game/Nocturne/Audio/Mixes/Mix_Settings.Mix_Settings"))
  (if (`KismetStringLibrary.EqualEqual_StrStr` Kind "opt")
    (if (`KismetStringLibrary.EqualEqual_StrStr` Key "mouse_speed")
      (set `self.LookMouse` av))
    (if (`KismetStringLibrary.EqualEqual_StrStr` Key "stick_speed")
      (set `self.LookStick` av))
    (if (`KismetStringLibrary.EqualEqual_StrStr` Key "subtitle_size")
      (set `self.SubSize` Value))
    (if (`KismetStringLibrary.EqualEqual_StrStr` Key "subtitle_back")
      (set `self.SubBack` Value))
    (if (`KismetStringLibrary.EqualEqual_StrStr` Key "invert_look")
      (set `self.bInvertLook` (`KismetStringLibrary.EqualEqual_StrStr` Value "on")))))

(event `ShowTitle`
  (bind title_pc (`GameplayStatics.GetPlayerController` :`PlayerIndex` 0))
  (bind title_w (`|CreateWidget` :`Class` "/Game/Nocturne/UI/WBP_Title.WBP_Title_C" :`OwningPlayer` title_pc))
  (set `self.TitleScreen` title_w)
  (`UserWidget.AddToViewport` title_w 5)
  (`WidgetBlueprintLibrary.SetInputMode_UIOnlyEx` title_pc title_w "DoNotLock" false)
  (set `PlayerController.bShowMouseCursor` title_pc true))

; The key screen never opens by itself (Jacob, 2026-12-20: "give me an ai key for this test" was the wrong first
; thing to meet). With no key saved the helper uses the on-device AI; the screen is the title's "AI service" and F2.
(event `OnAiStatus`
  (params (Response :type String) (bSuccessful :type Boolean) (OutHeader :type "HttpHeader Structure"))
  (set `self.LastSetting` Response))

(event `OpenNotebook`
  (`/Game/Nocturne/UI/WBP_Notebook.Toggle` (`self.Notebook`))
  (bind (tpc _tok) (cast `PlayerController` (`self.GetController`) :!pure true))
  (if (`Widget.IsVisible` (`/Game/Nocturne/UI/WBP_Notebook.Panel` (`self.Notebook`)))
    (`WidgetBlueprintLibrary.SetInputMode_GameAndUIEx` tpc :`InMouseLockMode` "DoNotLock" :`bHideCursorDuringCapture` false)
    (set `PlayerController.bShowMouseCursor` tpc true)
    (else
      (`WidgetBlueprintLibrary.SetInputMode_GameOnly` tpc false)
      (set `PlayerController.bShowMouseCursor` tpc false))))

; The notebook's key is the player's (D59, IA_Notebook in IMC_Nocturne; Tab until they change it).
(event `EnhancedInput|/Game/Nocturne/Input/IA_Notebook`
  (params (ActionValue :type Boolean))
  (:`Started` (`self.OpenNotebook`)))

(event `OpenPause`
  (bind (ppc _pok) (cast `PlayerController` (`self.GetController`) :!pure true))
  (if (`Widget.IsVisible` (`/Game/Nocturne/UI/WBP_Notebook.Panel` (`self.Notebook`)))
    (`/Game/Nocturne/UI/WBP_Notebook.Toggle` (`self.Notebook`)))
  (bind pause_w (`|CreateWidget` :`Class` "/Game/Nocturne/UI/WBP_Pause.WBP_Pause_C" :`OwningPlayer` ppc))
  (set `self.PauseScreen` pause_w)
  (`UserWidget.AddToViewport` pause_w 8)
  (`GameplayStatics.SetGamePaused` true)
  (`WidgetBlueprintLibrary.SetInputMode_UIOnlyEx` ppc pause_w "DoNotLock" false)
  (set `PlayerController.bShowMouseCursor` ppc true)
  (`self.SaveNow`))

; While a clue is held up to look at, Escape belongs to the examine view (it closes it), not to the pause menu.
; P is the player's pause key (D59, IA_Pause in IMC_Nocturne); Escape, below, always pauses too.
(event `EnhancedInput|/Game/Nocturne/Input/IA_Pause`
  (params (ActionValue :type Boolean))
  (:`Started`
    (if (not (`/Game/InspectionSystemPro/Blueprints/Player/BP_InspectionCharacterComponent.bInspectionMenuOpen` (`self.InspectionCharacter`)))
      (`self.OpenPause`))))

(event `Key|Escape`
  (params (Key))
  (:`Pressed`
    (if (not (`/Game/InspectionSystemPro/Blueprints/Player/BP_InspectionCharacterComponent.bInspectionMenuOpen` (`self.InspectionCharacter`)))
      (`self.OpenPause`))))
; The three teaching lines (tools/suspect_brain/hints.py; the words are the story's, data/story/scenes.json).
; Call Hint with "person" when someone comes within reach, "thing" when something that can be examined does,
; and "entry" after a new notebook line. The helper answers with a line only the first time each is due:
;   hint<t>beat id<t>key name<t>words<t>seconds
; It is shown where a new notebook line is announced, the one place the walking view already has for a line of text.
; NOT yet run in the editor. QUEUED for the PC session: the three calls (nothing in the game reports "within reach" yet).
; The helper counts a line as shown once it has answered, so call Hint only while walking, never under a menu or in an
; interview, and not twice at once (one HintRequest is held). Known rough edges of showing it as the notebook's toast:
; it replaces a "Notebook: ..." line that is up, plays the new-note sound, and stays 6 seconds whatever the helper says.
; Its own line of text and timer in the walking view is the better home (UI_SPEC.md section 4.3).
(event `Hint`
  (params (On :type String))
  (bind hgm (cast `/Game/Nocturne/Blueprints/BP_NocturneGameMode` (`GameplayStatics.GetGameMode`)))
  (bind hreq (`HttpRequestProxyObject.CreateHttpRequestProxyObject`
    (`KismetStringLibrary.Concat_StrStr`
      (`KismetStringLibrary.Concat_StrStr`
        (`KismetStringLibrary.Concat_StrStr` (`KismetStringLibrary.Concat_StrStr` (`/Game/Nocturne/Blueprints/BP_NocturneGameMode.BrainUrl` hgm) "/bp/hint?game=") (`/Game/Nocturne/Blueprints/BP_NocturneGameMode.GameId` hgm))
        "&on=")
      On)
    "POST" (make `HttpHeader`) ""))
  (set `self.HintRequest` hreq)
  (add `HttpRequestProxyObject.OnRequestComplete` hreq (delegate `OnHint`)))

(event `OnHint`
  (params (Response :type String) (bSuccessful :type Boolean) (OutHeader :type "HttpHeader Structure"))
  (if (and bSuccessful (`KismetStringLibrary.StartsWith` Response "hint<t>"))
    (bind hf (`KismetStringLibrary.ParseIntoArray` Response "<t>" false))
    (if (> (`KismetArrayLibrary.Array_Length` hf) 3)
      (`/Game/Nocturne/UI/WBP_Notebook.ShowToast` (`self.Notebook`)
        (`KismetStringLibrary.Concat_StrStr` (`KismetStringLibrary.Concat_StrStr` (`KismetArrayLibrary.Array_Get` hf 2) "   ") (`KismetArrayLibrary.Array_Get` hf 3))))))

; ---------------------------------------------------------------------------------------------------------------
; The saved night (tools/suspect_brain/saves.py, docs/release/SAVE_GAME.md). NOT yet run in the editor.
; The helper keeps the notebook, the conversations and what has opened by itself, after every question, look,
; connection and accusation. All the game adds is where the player stands. (The time of night is the helper's own
; since the clock was built, tools/suspect_brain/clock.py; the clock= sent below is read and no longer used.)
;   SaveNow        tells the helper both. Called when the pause menu opens, every minute by the timer set in
;                  ReceiveBeginPlay, and by anything else that wants the place kept (leaving an interview).
;                  Before anything has happened in a night the helper answers saved<t>0 and keeps nothing,
;                  so the timer running under the title screen is harmless.
;   ContinueNight  called by the title's "Continue the night". The helper makes the saved night this game's night
;                  and answers with lines:  continue<t>1   where<t>x<t>y<t>z<t>yaw   clock<t>minutes
;                  reveal<t>id (one per thing that has opened)   or   continue<t>0<t>why
; Least sure in the editor: K2_SetTimer by function name on a custom event, BreakVector/BreakRotator outputs by
; position, Conv_DoubleToString, and K2_TeleportTo (the pawn must end up standing, not falling: z is the pawn's own).
(event `SaveNow`
  (bind vgm (cast `/Game/Nocturne/Blueprints/BP_NocturneGameMode` (`GameplayStatics.GetGameMode`)))
  (bind (vx vy vz) (`KismetMathLibrary.BreakVector` (`Actor.K2_GetActorLocation` self)))
  (bind (_vroll _vpitch vyaw) (`KismetMathLibrary.BreakRotator` (`Pawn.GetControlRotation` self)))
  (bind vreq (`HttpRequestProxyObject.CreateHttpRequestProxyObject`
    (`KismetStringLibrary.Concat_StrStr` (`KismetStringLibrary.Concat_StrStr` (`KismetStringLibrary.Concat_StrStr` (`KismetStringLibrary.Concat_StrStr` (`KismetStringLibrary.Concat_StrStr` (`KismetStringLibrary.Concat_StrStr` (`KismetStringLibrary.Concat_StrStr` (`KismetStringLibrary.Concat_StrStr` (`KismetStringLibrary.Concat_StrStr` (`KismetStringLibrary.Concat_StrStr` (`KismetStringLibrary.Concat_StrStr` (`KismetStringLibrary.Concat_StrStr` (`/Game/Nocturne/Blueprints/BP_NocturneGameMode.BrainUrl` (cast `/Game/Nocturne/Blueprints/BP_NocturneGameMode` (`GameplayStatics.GetGameMode`))) "/bp/save?game=") (`/Game/Nocturne/Blueprints/BP_NocturneGameMode.GameId` vgm)) "&x=") (`KismetStringLibrary.Conv_DoubleToString` vx)) "&y=") (`KismetStringLibrary.Conv_DoubleToString` vy)) "&z=") (`KismetStringLibrary.Conv_DoubleToString` vz)) "&yaw=") (`KismetStringLibrary.Conv_DoubleToString` vyaw)) "&clock=") (`KismetStringLibrary.Conv_DoubleToString` (`/Game/Nocturne/Blueprints/BP_NocturneGameMode.NightMinutes` vgm)))
    "POST" (make `HttpHeader`) ""))
  (set `self.SaveRequest` vreq)
  (add `HttpRequestProxyObject.OnRequestComplete` vreq (delegate `OnSaved`)))

; The pause menu says the night is kept only once the helper has really written it.
(event `OnSaved`
  (params (Response :type String) (bSuccessful :type Boolean) (OutHeader :type "HttpHeader Structure"))
  (if (and bSuccessful (`KismetStringLibrary.StartsWith` Response "saved<t>1"))
    (if (`KismetSystemLibrary.IsValid` (`self.PauseScreen`))
      (`TextBlock.SetText` (`/Game/Nocturne/UI/WBP_Pause.SaveLine` (cast `/Game/Nocturne/UI/WBP_Pause` (`self.PauseScreen`))) "The night is kept as you go. You can leave and come back to it."))))

(event `ContinueNight`
  (bind cgm (cast `/Game/Nocturne/Blueprints/BP_NocturneGameMode` (`GameplayStatics.GetGameMode`)))
  (bind creq (`HttpRequestProxyObject.CreateHttpRequestProxyObject`
    (`KismetStringLibrary.Concat_StrStr` (`KismetStringLibrary.Concat_StrStr` (`/Game/Nocturne/Blueprints/BP_NocturneGameMode.BrainUrl` (cast `/Game/Nocturne/Blueprints/BP_NocturneGameMode` (`GameplayStatics.GetGameMode`))) "/bp/continue?game=") (`/Game/Nocturne/Blueprints/BP_NocturneGameMode.GameId` cgm))
    "POST" (make `HttpHeader`) ""))
  (set `self.ContinueRequest` creq)
  (add `HttpRequestProxyObject.OnRequestComplete` creq (delegate `OnContinued`)))

(event `OnContinued`
  (params (Response :type String) (bSuccessful :type Boolean) (OutHeader :type "HttpHeader Structure"))
  (if (and bSuccessful (`KismetStringLibrary.StartsWith` Response "continue<t>1"))
    (bind ngm (cast `/Game/Nocturne/Blueprints/BP_NocturneGameMode` (`GameplayStatics.GetGameMode`)))
    (for nrow (`KismetStringLibrary.ParseIntoArray` Response "<br>" true)
      (bind nf (`KismetStringLibrary.ParseIntoArray` nrow "<t>" false))
      (if (and (`KismetStringLibrary.EqualEqual_StrStr` (`KismetArrayLibrary.Array_Get` nf 0) "where") (> (`KismetArrayLibrary.Array_Length` nf) 4))
        (bind nyaw (`KismetMathLibrary.MakeRotator` 0.0 0.0 (`KismetStringLibrary.Conv_StringToDouble` (`KismetArrayLibrary.Array_Get` nf 4))))
        (`Actor.K2_TeleportTo` self
          (`KismetMathLibrary.MakeVector` (`KismetStringLibrary.Conv_StringToDouble` (`KismetArrayLibrary.Array_Get` nf 1)) (`KismetStringLibrary.Conv_StringToDouble` (`KismetArrayLibrary.Array_Get` nf 2)) (`KismetStringLibrary.Conv_StringToDouble` (`KismetArrayLibrary.Array_Get` nf 3)))
          nyaw)
        (`Controller.SetControlRotation` (`self.GetController`) nyaw))
      (if (and (`KismetStringLibrary.EqualEqual_StrStr` (`KismetArrayLibrary.Array_Get` nf 0) "clock") (> (`KismetArrayLibrary.Array_Length` nf) 1))
        (set `/Game/Nocturne/Blueprints/BP_NocturneGameMode.NightMinutes` ngm (`KismetStringLibrary.Conv_StringToDouble` (`KismetArrayLibrary.Array_Get` nf 1))))
      (if (and (`KismetStringLibrary.EqualEqual_StrStr` (`KismetArrayLibrary.Array_Get` nf 0) "reveal") (> (`KismetArrayLibrary.Array_Length` nf) 1))
        (`/Game/Nocturne/Blueprints/BP_NocturneGameMode.Restore` ngm (`KismetArrayLibrary.Array_Get` nf 1))))
    (else
      ; the night could not be read after all, or the helper did not answer: the player is in a new night, and is told so in the one line the walking view has
      (`/Game/Nocturne/UI/WBP_Notebook.ShowToast` (`self.Notebook`) "The night you left could not be opened. This is a new one."))))

; The detective's own voice (docs/SPEAKING.md). When the night begins the title calls MaybeMicCheck: if the player
; can speak here (field 1, the way that will be used: it is "type" when the recogniser is not installed or no
; microphone is found, whatever was chosen) and the microphone has never been checked, "Put on a headset" opens once. Settings
; opens the same screen from its Speaking tab. Variable: EarRequest (HttpRequestProxyObject). NOT yet run in the editor.
;   ear<t>way<t>chosen<t>engine<t>mic<t>checked<t>headset|speakers<t>talk key<t>problem<t>show what was heard
(event `MaybeMicCheck`
  (bind ear_req (`HttpRequestProxyObject.CreateHttpRequestProxyObject` (`KismetStringLibrary.Concat_StrStr` (`/Game/Nocturne/Blueprints/BP_NocturneGameMode.BrainUrl` (cast `/Game/Nocturne/Blueprints/BP_NocturneGameMode` (`GameplayStatics.GetGameMode`))) "/bp/listen") "GET" (make `HttpHeader`) ""))
  (set `self.EarRequest` ear_req)
  (add `HttpRequestProxyObject.OnRequestComplete` ear_req (delegate `OnEarStatus`)))

(event `OnEarStatus`
  (params (Response :type String) (bSuccessful :type Boolean) (OutHeader :type "HttpHeader Structure"))
  (bind ef (`KismetStringLibrary.ParseIntoArray` Response "<t>" false))
  (if (and bSuccessful (> (`KismetArrayLibrary.Array_Length` ef) 5))
    (if (and (`KismetStringLibrary.EqualEqual_StrStr` (`KismetArrayLibrary.Array_Get` ef 5) "0") (not (`KismetStringLibrary.EqualEqual_StrStr` (`KismetArrayLibrary.Array_Get` ef 1) "type")))
      (`self.OpenMicCheck`))))

(event `OpenMicCheck`
  (bind mic_pc (`GameplayStatics.GetPlayerController` :`PlayerIndex` 0))
  (bind mic_w (`|CreateWidget` :`Class` "/Game/Nocturne/UI/WBP_MicCheck.WBP_MicCheck_C" :`OwningPlayer` mic_pc))
  (set `/Game/Nocturne/UI/WBP_MicCheck.bFromGame` mic_w true)
  (`UserWidget.AddToViewport` mic_w 14)
  (`WidgetBlueprintLibrary.SetInputMode_UIOnlyEx` mic_pc mic_w "DoNotLock" false)
  (set `PlayerController.bShowMouseCursor` mic_pc true))
