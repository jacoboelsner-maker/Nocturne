; BP_NocturnePlayerController: gives the player the walking, looking and interact keys.
; Without this nothing adds the input mapping contexts, so W A S D, the mouse and E do nothing in a real game
; (found 2026-12-20 in the first packaged build; the editor tests inject input and never noticed).
(event `self.ReceiveBeginPlay`
  (`KismetSystemLibrary.DelayUntilNextFrame`)
  (if (`self.IsLocalPlayerController`)
    (`EnhancedInputSubsystemInterface.AddMappingContext` (subsystem `EnhancedInputLocalPlayerSubsystem`) "/Game/Input/IMC_Default.IMC_Default" 0 (struct))
    (`EnhancedInputSubsystemInterface.AddMappingContext` (subsystem `EnhancedInputLocalPlayerSubsystem`) "/Game/Input/IMC_MouseLook.IMC_MouseLook" 0 (struct))))
