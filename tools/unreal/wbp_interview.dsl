(event `self.PlayerInput.OnTextCommitted`
  (params (Text :type "Text (by ref)") (CommitMethod :type "ETextCommit Enum" :default "Default"))
  (switch `ETextCommit` CommitMethod
    (:`OnEnter`
      (if (and (not (`KismetTextLibrary.TextIsEmpty` Text)) (not (`/Game/Nocturne/Blueprints/BP_Suspect.bBusy` (`self.Suspect`))))
        (`/Game/Nocturne/Blueprints/BP_Suspect.Ask` (`self.Suspect`) (`KismetTextLibrary.Conv_TextToString` Text) "")
        (`EditableTextBox.SetText` (`self.PlayerInput`) "")
        (`Widget.SetKeyboardFocus` (`self.PlayerInput`))))
    (:`OnCleared`
      (`/Game/Nocturne/Blueprints/BP_Suspect.EndInterview` (`self.Suspect`)))))

(event `self.BtnLeave.OnClicked`
  (`/Game/Nocturne/Blueprints/BP_Suspect.EndInterview` (`self.Suspect`)))

(event `self.BtnNotebook.OnClicked`
  (bind det (cast `/Game/Nocturne/Blueprints/BP_Detective` (`GameplayStatics.GetPlayerPawn` :`PlayerIndex` 0)))
  (`/Game/Nocturne/UI/WBP_Notebook.Toggle` (`/Game/Nocturne/Blueprints/BP_Detective.Notebook` det))
  (`Widget.SetKeyboardFocus` (`self.PlayerInput`)))
