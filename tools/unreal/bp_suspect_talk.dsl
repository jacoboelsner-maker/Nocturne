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

; When the answer is over the face goes back to listening (in an interview) or to its own blueprint (the player has left).
(event `TalkStop`
  (set `self.bTalking` false)
  (for fig2 (`GameplayStatics.GetAllActorsWithTag` :`Tag` (`KismetStringLibrary.Conv_StringToName` (`self.SuspectId`)))
    (for comp2 (`Actor.K2_GetComponentsByClass` :`self` fig2 :`ComponentClass` "/Script/Engine.SkeletalMeshComponent")
      (if (`KismetStringLibrary.EqualEqual_StrStr` (`KismetSystemLibrary.GetObjectName` comp2) "Face")
        (if (`self.bInInterview`)
          (`SkeletalMeshComponent.PlayAnimation` :`self` (cast `/Script/Engine.SkeletalMeshComponent` comp2) :`NewAnimToPlay` "/Game/Nocturne/Characters/Talk/AS_Listen.AS_Listen" :`bLooping` true)
          (else
            (`SkeletalMeshComponent.SetAnimationMode` :`self` (cast `/Script/Engine.SkeletalMeshComponent` comp2) :`InAnimationMode` "AnimationBlueprint")))))))

; In an interview the suspect looks at the detective: the standing idle turns the head well away for seconds
; at a time, so the body is held at the idle's first pose (head forward) and the face blinks and listens.
; Called by BeginInterview (bp_suspect.dsl), after bInInterview is set.
(event `FaceDetective`
  (for fig3 (`GameplayStatics.GetAllActorsWithTag` :`Tag` (`KismetStringLibrary.Conv_StringToName` (`self.SuspectId`)))
    (for comp3 (`Actor.K2_GetComponentsByClass` :`self` fig3 :`ComponentClass` "/Script/Engine.SkeletalMeshComponent")
      (if (`KismetStringLibrary.EqualEqual_StrStr` (`KismetSystemLibrary.GetObjectName` comp3) "Face")
        (`SkeletalMeshComponent.PlayAnimation` :`self` (cast `/Script/Engine.SkeletalMeshComponent` comp3) :`NewAnimToPlay` "/Game/Nocturne/Characters/Talk/AS_Listen.AS_Listen" :`bLooping` true)
        (else
          ; the Body, and each piece of clothing: the clothes carry the name too and play the same idle on their own
          ; (tailor_characters.py), so all are held at the same pose or the skin shows through the cloth. Once the body
          ; rig is mapped (BPC_SuspectBody) the clothes follow the Body by leader pose and this does nothing: a fallback
          (`SkeletalMeshComponent.SetPosition` :`self` (cast `/Script/Engine.SkeletalMeshComponent` comp3) :`InPos` 0.0 :`bFireNotifies` false)
          (`SkeletalMeshComponent.SetPlayRate` :`self` (cast `/Script/Engine.SkeletalMeshComponent` comp3) :`Rate` 0.0))))))

; Called by EndInterview, after bInInterview is cleared: body and clothes go back to the idle together, the face
; to its blueprint unless an answer is still being shown (TalkStop then sends it back).
(event `FaceAway`
  (for fig4 (`GameplayStatics.GetAllActorsWithTag` :`Tag` (`KismetStringLibrary.Conv_StringToName` (`self.SuspectId`)))
    (for comp4 (`Actor.K2_GetComponentsByClass` :`self` fig4 :`ComponentClass` "/Script/Engine.SkeletalMeshComponent")
      (if (`KismetStringLibrary.EqualEqual_StrStr` (`KismetSystemLibrary.GetObjectName` comp4) "Face")
        (if (not (`self.bTalking`))
          (`SkeletalMeshComponent.SetAnimationMode` :`self` (cast `/Script/Engine.SkeletalMeshComponent` comp4) :`InAnimationMode` "AnimationBlueprint"))
        (else
          (`SkeletalMeshComponent.SetPosition` :`self` (cast `/Script/Engine.SkeletalMeshComponent` comp4) :`InPos` 0.0 :`bFireNotifies` false)
          (`SkeletalMeshComponent.SetPlayRate` :`self` (cast `/Script/Engine.SkeletalMeshComponent` comp4) :`Rate` 1.0))))))

; Outside an interview the body and each piece of clothing play the same idle on their own (a leader pose does not
; outlive a saved level), and a piece that is off screen for a moment stops being ticked, so they slip apart and skin
; shows through. Once a second every piece is put where the body is. Started by BP_Suspect's BeginPlay.
(event `ClothesInStep`
  (if (not (`self.bInInterview`))
    (for ca (`GameplayStatics.GetAllActorsWithTag` :`Tag` (`KismetStringLibrary.Conv_StringToName` (`self.SuspectId`)))
      (for cb (`Actor.K2_GetComponentsByClass` :`self` ca :`ComponentClass` "/Script/Engine.SkeletalMeshComponent")
        (if (`KismetStringLibrary.EqualEqual_StrStr` (`KismetSystemLibrary.GetObjectName` cb) "Body")
          (set `self.BodyAt` (`SkeletalMeshComponent.GetPosition` :`self` (cast `/Script/Engine.SkeletalMeshComponent` cb))))))
    (for ca2 (`GameplayStatics.GetAllActorsWithTag` :`Tag` (`KismetStringLibrary.Conv_StringToName` (`self.SuspectId`)))
      (for cb2 (`Actor.K2_GetComponentsByClass` :`self` ca2 :`ComponentClass` "/Script/Engine.SkeletalMeshComponent")
        (if (and (not (`KismetStringLibrary.EqualEqual_StrStr` (`KismetSystemLibrary.GetObjectName` cb2) "Body")) (not (`KismetStringLibrary.EqualEqual_StrStr` (`KismetSystemLibrary.GetObjectName` cb2) "Face")))
          (if (> (`KismetMathLibrary.Abs` (- (`SkeletalMeshComponent.GetPosition` :`self` (cast `/Script/Engine.SkeletalMeshComponent` cb2)) (`self.BodyAt`))) 0.02)
            (`SkeletalMeshComponent.SetPosition` :`self` (cast `/Script/Engine.SkeletalMeshComponent` cb2) :`InPos` (`self.BodyAt`) :`bFireNotifies` false)))))))

(event `self.ReceiveBeginPlay`
  (`KismetSystemLibrary.K2_SetTimer` self "ClothesInStep" 1.0 true))
