; BP_Detective: the game's side of the Keys list (D60, docs/KEYS.md), written alone by tools/unreal/keys/apply_keys.ps1.
; These are the same entries as tools/unreal/ui/graphs/bp_detective_ui.dsl (a test keeps them alike). They are
; written here on their own so this step does not write that whole file again, which would undo the first night's
; and the clock's entries written over it. A full rebuild by apply_graphs.ps1 writes them from bp_detective_ui.dsl,
; after tools/unreal/keys/setup_keys.py has made the input actions they listen to.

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

(event `MapKey`
  (params (Mapping :type String) (NewKey :type "Key Structure"))
  (bind map_us (`EnhancedInputLocalPlayerSubsystem.GetUserSettings` (pcsubsystem `EnhancedInputLocalPlayerSubsystem` (`GameplayStatics.GetPlayerController` :`PlayerIndex` 0))))
  (if (`KismetSystemLibrary.IsValid` map_us)
    (if (not (`EnhancedInputUserSettings.IsMappingContextRegistered` map_us "/Game/Nocturne/Input/IMC_Nocturne.IMC_Nocturne"))
      (`EnhancedInputUserSettings.RegisterInputMappingContext` map_us "/Game/Nocturne/Input/IMC_Nocturne.IMC_Nocturne"))
    (bind _map_why (`EnhancedInputUserSettings.MapPlayerKey` map_us (make `MapPlayerKeyArgs` :`MappingName` (`KismetStringLibrary.Conv_StringToName` Mapping) :`Slot` (enumliteral `EPlayerMappableKeySlot` "First") :`NewKey` NewKey) :!pure false))
    (`EnhancedInputUserSettings.ApplySettings` map_us)
    (`EnhancedInputUserSettings.SaveSettings` map_us)))

(event `UnmapKey`
  (params (Mapping :type String))
  (bind unmap_us (`EnhancedInputLocalPlayerSubsystem.GetUserSettings` (pcsubsystem `EnhancedInputLocalPlayerSubsystem` (`GameplayStatics.GetPlayerController` :`PlayerIndex` 0))))
  (if (`KismetSystemLibrary.IsValid` unmap_us)
    (if (not (`EnhancedInputUserSettings.IsMappingContextRegistered` unmap_us "/Game/Nocturne/Input/IMC_Nocturne.IMC_Nocturne"))
      (`EnhancedInputUserSettings.RegisterInputMappingContext` unmap_us "/Game/Nocturne/Input/IMC_Nocturne.IMC_Nocturne"))
    (bind _unmap_why (`EnhancedInputUserSettings.ResetAllPlayerKeysInRow` unmap_us (make `MapPlayerKeyArgs` :`MappingName` (`KismetStringLibrary.Conv_StringToName` Mapping) :`Slot` (enumliteral `EPlayerMappableKeySlot` "First")) :!pure false))
    (`EnhancedInputUserSettings.ApplySettings` unmap_us)
    (`EnhancedInputUserSettings.SaveSettings` unmap_us)))

(event `EnhancedInput|/Game/Nocturne/Input/IA_Notebook`
  (params (ActionValue :type Boolean))
  (:`Started` (`self.OpenNotebook`)))

(event `EnhancedInput|/Game/Nocturne/Input/IA_Pause`
  (params (ActionValue :type Boolean))
  (:`Started`
    (if (not (`/Game/InspectionSystemPro/Blueprints/Player/BP_InspectionCharacterComponent.bInspectionMenuOpen` (`self.InspectionCharacter`)))
      (`self.OpenPause`))))

(event `Key|Tab` :!delete)
(event `Key|P` :!delete)
