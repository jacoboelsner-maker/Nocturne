; BP_NocturnePlayerController: gives the player the walking, looking and interact keys.
; Without this nothing adds the input mapping contexts, so W A S D, the mouse and E do nothing in a real game
; (found 2026-12-20 in the first packaged build; the editor tests inject input and never noticed).
; Write AFTER tools/unreal/keys/setup_keys.py has made IMC_Nocturne (docs/KEYS.md).
(event `self.ReceiveBeginPlay`
  (`KismetSystemLibrary.DelayUntilNextFrame`)
  (if (`self.IsLocalPlayerController`)
    (`EnhancedInputSubsystemInterface.AddMappingContext` (subsystem `EnhancedInputLocalPlayerSubsystem`) "/Game/Input/IMC_Default.IMC_Default" 0 (struct))
    (`EnhancedInputSubsystemInterface.AddMappingContext` (subsystem `EnhancedInputLocalPlayerSubsystem`) "/Game/Input/IMC_MouseLook.IMC_MouseLook" 0 (struct))
    ; D60: every key the player can change (tools/unreal/keys/setup_keys.py), above the others, and registered with
    ; Enhanced Input's user settings, which load the player's own keys for it from their save.
    (`EnhancedInputSubsystemInterface.AddMappingContext` (subsystem `EnhancedInputLocalPlayerSubsystem`) "/Game/Nocturne/Input/IMC_Nocturne.IMC_Nocturne" 2 (struct))
    (bind keys_us (`EnhancedInputLocalPlayerSubsystem.GetUserSettings` (subsystem `EnhancedInputLocalPlayerSubsystem`)))
    (if (`KismetSystemLibrary.IsValid` keys_us)
      (`EnhancedInputUserSettings.RegisterInputMappingContext` keys_us "/Game/Nocturne/Input/IMC_Nocturne.IMC_Nocturne")
      (`EnhancedInputSubsystemInterface.RequestRebuildControlMappings` (subsystem `EnhancedInputLocalPlayerSubsystem`) (struct) _))))
