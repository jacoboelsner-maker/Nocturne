(event `self.PlayerInput.OnTextCommitted`
  (params (Text :type "Text (by ref)") (CommitMethod :type "ETextCommit Enum" :default "Default"))
  (switch `ETextCommit` CommitMethod
    (:`OnEnter`
      (if (not (`KismetTextLibrary.TextIsEmpty` Text))
        (`/Game/Nocturne/Blueprints/BP_Suspect.Ask` (`self.Suspect`) (`KismetTextLibrary.Conv_TextToString` Text))
        (`EditableTextBox.SetText` (`self.PlayerInput`) "")
        (`Widget.SetKeyboardFocus` (`self.PlayerInput`))))
    (:`OnCleared`
      (`/Game/Nocturne/Blueprints/BP_Suspect.EndInterview` (`self.Suspect`)))))
