(event `self.ReceiveBeginPlay`
  (set `self.GameId` (`KismetGuidLibrary.Conv_GuidToString` (`KismetGuidLibrary.NewGuid`)))
  ; Where the suspects' helper listens (docs/release/HELPER_BUNDLE.md). The released game's launcher passes
  ; -NocturneHelperPort=<port>; in the editor there is no such switch and the helper is on 8765.
  (set `self.BrainUrl` "http://127.0.0.1:8765")
  (bind (helper_port has_port) (`KismetSystemLibrary.ParseParamValue` (`KismetSystemLibrary.GetCommandLine`) "NocturneHelperPort="))
  (if has_port
    (set `self.BrainUrl` (`KismetStringLibrary.Concat_StrStr` "http://127.0.0.1:" helper_port))))
