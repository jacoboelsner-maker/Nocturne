(event `EnhancedInput|/Game/Nocturne/Input/IA_Interact`
  (params (ActionValue :type Boolean) (ElapsedSeconds :type "Float (double-precision)") (TriggeredSeconds :type "Float (double-precision)") (InputAction :type "InputAction Object Reference" :default "/Game/Nocturne/Input/IA_Interact.IA_Interact"))
  (:`Started`
    (`self.TryInteract`)))

(event `TryInteract`
  (bind (eye_loc eye_rot) (`self.GetActorEyesViewPoint`))
  (bind fwd (`KismetMathLibrary.GetForwardVector` eye_rot))
  (bind (out_hit did_hit) (`KismetSystemLibrary.SphereTraceSingleForObjects` eye_loc (+ eye_loc (* fwd 250.0)) 20.0 (`|MakeArray` (enumliteral `EObjectTypeQuery` "ObjectTypeQuery3") :!type "EObjectTypeQuery Enum") false (`|MakeArray` self :!type "Actor Object Reference") "None" true (struct :`R` 1.0) (struct :`G` 1.0) 0.0))
  (if did_hit
    (bind (_b0 _b1 _t _d _l _ip _n _in _pm hit_actor) (`GameplayStatics.BreakHitResult` out_hit))
    (bind suspect (cast `/Game/Nocturne/Blueprints/BP_Suspect` hit_actor))
    (bind (pc _ok) (cast `PlayerController` (`self.GetController`) :!pure true))
    (`/Game/Nocturne/Blueprints/BP_Suspect.BeginInterview` suspect pc)
    (else
      (`/Game/InspectionSystemPro/Blueprints/Player/BP_InspectionCharacterComponent.Interact` (`self.InspectionCharacter`)))))

(event `self.ReceivePossessed`
  (params (NewController :type "Controller Object Reference"))
  (`/Game/InspectionSystemPro/Blueprints/Player/BP_InspectionCharacterComponent.SetupPlayerControllerReference` (`self.InspectionCharacter`) NewController)
  (`/Game/InspectionSystemPro/Blueprints/Player/BP_InspectionCharacterComponent.OnPossessed_Server` (`self.InspectionCharacter`) NewController))

