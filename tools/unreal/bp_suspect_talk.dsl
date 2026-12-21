; BP_Suspect: the mouth moves while an answer is being shown. Until the voices are in (docs/VOICE_PIPELINE.md
; steps 9 to 11), this plays AS_Talk (tools/unreal/build_talk_anim.py) on the Face of the figure that
; carries the suspect's name as a tag (place_characters.py tags MH_<Name> with the name and 'Figure').
; It is timed to the text, not to its sounds. Variable: bTalking (Boolean), added by apply_talk.ps1.
; TalkStart is called by OnPolled (bp_suspect_live.dsl) at each piece of the answer; TalkEnd when the turn is whole.
(event `TalkStart`
  (if (not (`self.bTalking`))
    (set `self.bTalking` true)
    (for fig (`GameplayStatics.GetAllActorsWithTag` :`Tag` (`KismetStringLibrary.Conv_StringToName` (`self.SuspectId`)))
      (for comp (`Actor.K2_GetComponentsByClass` :`self` fig :`ComponentClass` "/Script/Engine.SkeletalMeshComponent")
        (if (`KismetStringLibrary.EqualEqual_StrStr` (`KismetSystemLibrary.GetObjectName` comp) "Face")
          (`SkeletalMeshComponent.PlayAnimation` :`self` (cast `/Script/Engine.SkeletalMeshComponent` comp) :`NewAnimToPlay` "/Game/Nocturne/Characters/Talk/AS_Talk.AS_Talk" :`bLooping` true))))))

; The words arrive faster than anyone says them: keep the mouth going for about as long as the rest would take to say.
(event `TalkEnd`
  (`KismetSystemLibrary.Delay` (`KismetMathLibrary.FMin` 14.0 (* 0.06 (`KismetMathLibrary.Conv_IntToDouble` (`KismetStringLibrary.Len` (`self.Spoken`))))))
  (if (not (`self.bBusy`))
    (`self.TalkStop`)))

(event `TalkStop`
  (set `self.bTalking` false)
  (for fig2 (`GameplayStatics.GetAllActorsWithTag` :`Tag` (`KismetStringLibrary.Conv_StringToName` (`self.SuspectId`)))
    (for comp2 (`Actor.K2_GetComponentsByClass` :`self` fig2 :`ComponentClass` "/Script/Engine.SkeletalMeshComponent")
      (if (`KismetStringLibrary.EqualEqual_StrStr` (`KismetSystemLibrary.GetObjectName` comp2) "Face")
        (`SkeletalMeshComponent.SetAnimationMode` :`self` (cast `/Script/Engine.SkeletalMeshComponent` comp2) :`InAnimationMode` "AnimationBlueprint")))))
