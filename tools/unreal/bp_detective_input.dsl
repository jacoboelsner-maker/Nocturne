; The examine system (Inspection System Pro) adds its own key mappings above ours and takes W A S D, the mouse and E
; for its own actions. Nothing listened to those, so a real player could not walk, look or interact (found 2026-12-20
; with real keys in the packaged game; the editor tests inject our own actions and never saw it). These pass its
; actions on to the walking, looking and interact the detective already has. Nothing moves while a clue is held up.
(event `EnhancedInput|/Game/InspectionSystemPro/Blueprints/Input/InspectionCharacter/IA_InspectionMove`
  (params (ActionValue :type "Vector2D Structure"))
  (:`Triggered`
    (if (not (`/Game/InspectionSystemPro/Blueprints/Player/BP_InspectionCharacterComponent.bInspectionMenuOpen` (`self.InspectionCharacter`)))
      (bind (mvx mvy) (`KismetMathLibrary.BreakVector2D` ActionValue))
      (`self.Move` mvx mvy))))

(event `EnhancedInput|/Game/InspectionSystemPro/Blueprints/Input/InspectionCharacter/IA_InspectionLook`
  (params (ActionValue :type "Vector2D Structure"))
  (:`Triggered`
    (if (not (`/Game/InspectionSystemPro/Blueprints/Player/BP_InspectionCharacterComponent.bInspectionMenuOpen` (`self.InspectionCharacter`)))
      (bind (lx1 ly1) (`KismetMathLibrary.BreakVector2D` ActionValue))
      (`self.Aim` lx1 (`KismetMathLibrary.Multiply_DoubleDouble` ly1 -1.0)))))

(event `EnhancedInput|/Game/InspectionSystemPro/Blueprints/Input/InspectionCharacter/IA_InspectionLook_Gamepad`
  (params (ActionValue :type "Vector2D Structure"))
  (:`Triggered`
    (if (not (`/Game/InspectionSystemPro/Blueprints/Player/BP_InspectionCharacterComponent.bInspectionMenuOpen` (`self.InspectionCharacter`)))
      (bind (lx2 ly2) (`KismetMathLibrary.BreakVector2D` ActionValue))
      (`self.Aim` lx2 (`KismetMathLibrary.Multiply_DoubleDouble` ly2 -1.0)))))

(event `EnhancedInput|/Game/InspectionSystemPro/Blueprints/Input/InspectionCharacter/IA_InspectionInteract`
  (params (ActionValue :type Boolean))
  (:`Started`
    (`self.TryInteract`)))
