; The question line has the keyboard from the moment the interview opens and keeps it after every Enter.
; Focus set in the frame the screen is made does not hold (found by Jacob in the packaged game, 2026-12-20),
; so it is set one frame later; the box itself no longer drops focus on Enter (clear_keyboard_focus_on_commit off).
(event `self.Construct`
  (`KismetSystemLibrary.DelayUntilNextFrame`)
  (`Widget.SetKeyboardFocus` (`self.PlayerInput`)))

(event `self.PlayerInput.OnTextCommitted`
  (params (Text :type "Text (by ref)") (CommitMethod :type "ETextCommit Enum" :default "Default"))
  (switch `ETextCommit` CommitMethod
    (:`OnEnter`
      (if (and (not (`KismetTextLibrary.TextIsEmpty` Text)) (not (`/Game/Nocturne/Blueprints/BP_Suspect.bBusy` (`self.Suspect`))))
        (`/Game/Nocturne/Blueprints/BP_Suspect.Ask` (`self.Suspect`) (`KismetTextLibrary.Conv_TextToString` Text) "")
        (`EditableTextBox.SetText` (`self.PlayerInput`) ""))
      (`self.Refocus`))
    (:`OnCleared`
      (`/Game/Nocturne/Blueprints/BP_Suspect.EndInterview` (`self.Suspect`)))))

(event `Refocus`
  (`KismetSystemLibrary.DelayUntilNextFrame`)
  (`Widget.SetKeyboardFocus` (`self.PlayerInput`)))

(event `self.BtnLeave.OnClicked`
  (`/Game/Nocturne/Blueprints/BP_Suspect.EndInterview` (`self.Suspect`)))

(event `self.BtnNotebook.OnClicked`
  (bind det (cast `/Game/Nocturne/Blueprints/BP_Detective` (`GameplayStatics.GetPlayerPawn` :`PlayerIndex` 0)))
  (`/Game/Nocturne/UI/WBP_Notebook.Toggle` (`/Game/Nocturne/Blueprints/BP_Detective.Notebook` det))
  (`Widget.SetKeyboardFocus` (`self.PlayerInput`)))
