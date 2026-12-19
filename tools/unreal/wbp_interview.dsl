(event `self.PlayerInput.OnTextCommitted`
  (params (Text :type "Text (by ref)") (CommitMethod :type "ETextCommit Enum" :default "Default"))
  (switch `ETextCommit` CommitMethod
    (:`OnEnter`
      (if (not (`KismetTextLibrary.TextIsEmpty` Text))
        (`TextBlock.SetText` (`self.SuspectLine`) (`/Game/Nocturne/Blueprints/BP_Suspect.ReplyTo` (`self.Suspect`) Text))
        (`EditableTextBox.SetText` (`self.PlayerInput`) "")
        (`Widget.SetKeyboardFocus` (`self.PlayerInput`))))
    (:`OnCleared`
      (`/Game/Nocturne/Blueprints/BP_Suspect.EndInterview` (`self.Suspect`)))))
