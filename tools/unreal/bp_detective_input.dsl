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
      (bind ls1 (`KismetMathLibrary.SelectFloat` (`self.LookMouse`) 1.0 (> (`self.LookMouse`) 0.0)))
      (`self.Aim` (`KismetMathLibrary.Multiply_DoubleDouble` lx1 ls1) (`KismetMathLibrary.Multiply_DoubleDouble` (`KismetMathLibrary.Multiply_DoubleDouble` ly1 ls1) (`KismetMathLibrary.SelectFloat` 1.0 -1.0 (`self.bInvertLook`)))))))

(event `EnhancedInput|/Game/InspectionSystemPro/Blueprints/Input/InspectionCharacter/IA_InspectionLook_Gamepad`
  (params (ActionValue :type "Vector2D Structure"))
  (:`Triggered`
    (if (not (`/Game/InspectionSystemPro/Blueprints/Player/BP_InspectionCharacterComponent.bInspectionMenuOpen` (`self.InspectionCharacter`)))
      (bind (lx2 ly2) (`KismetMathLibrary.BreakVector2D` ActionValue))
      (bind ls2 (`KismetMathLibrary.SelectFloat` (`self.LookStick`) 1.0 (> (`self.LookStick`) 0.0)))
      (`self.Aim` (`KismetMathLibrary.Multiply_DoubleDouble` lx2 ls2) (`KismetMathLibrary.Multiply_DoubleDouble` (`KismetMathLibrary.Multiply_DoubleDouble` ly2 ls2) (`KismetMathLibrary.SelectFloat` 1.0 -1.0 (`self.bInvertLook`)))))))

(event `EnhancedInput|/Game/InspectionSystemPro/Blueprints/Input/InspectionCharacter/IA_InspectionInteract`
  (params (ActionValue :type Boolean))
  (:`Started`
    (`self.TryInteract`)))
