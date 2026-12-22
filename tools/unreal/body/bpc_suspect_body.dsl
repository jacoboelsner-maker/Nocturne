; BPC_SuspectBody: the component that moves a suspect's body (docs/ANIMATION.md section 5, D62). Written onto
; /Game/Nocturne/Blueprints/BPC_SuspectBody by tools/unreal/body/run_body.ps1, after build_body_rig.py made the asset
; and put one on each figure (MH_<Name>, as 'BodyDriver', beside the 'BodyRig' Control Rig component). NOT yet run in the editor.
; Variables (run_body.ps1 adds them): Rig (ControlRigComponent), Suspect (Actor), BodyMesh, FaceMesh (SkeletalMeshComponent),
; Names, Curves (String), Count, Frames, Index (Integer), Fps, Started, AskedAt, LifeNow (Float), bAsking, bMapped,
; bFaceFollows (Boolean), BodyRequest (HttpRequestProxyObject, held as Object).
;
; What it does:
;   BeginPlay   finds the BodyRig component and the Body mesh on its own figure, and maps the rig onto the Body:
;               from then on the rig makes the Body's whole pose (seated, breathing, hands at their places). Then
;               FollowTheBody: the clothes follow the Body by leader pose, and the Face is kept on the neck each Tick.
;   Tick        tells the rig the time; plays the body track the helper last sent (two letters a value, body.sample's sum:
;               ((first - 65) * 25 + (second - 65)) / 624), one control per channel, by name; lets the rig sway by
;               itself ("Life") only while no fresh track is playing; asks for the next stretch four times a second
;               during this suspect's interview and once a second otherwise.
;   OnBody      body<t>fps<t>count<t>names<t>letters (tools/suspect_brain/body_door.py): played from its first frame at once.
;               "body<t>off<t>..." or no answer: nothing changes, and the rig keeps breathing by itself.
; Least sure in 5.9: AddMappedCompleteSkeletalMesh's direction literal ("Output"), SetControlFloat's name pin taking a Name
; made from a String, and GetComponentByClass with a class path. If the body does not move at all, see ANIMATION.md 6.

(event `self.ReceiveBeginPlay`
  (bind owner (`ActorComponent.GetOwner` self))
  (set `self.Suspect` (`Actor.GetAttachParentActor` owner))
  (for rc (`Actor.K2_GetComponentsByClass` owner "/Script/ControlRig.ControlRigComponent")   ; the one build_body_rig.py named
    (if (`KismetStringLibrary.EqualEqual_StrStr` (`KismetSystemLibrary.GetObjectName` rc) "BodyRig")
      (set `self.Rig` (cast `ControlRigComponent` rc))))
  (set `self.LifeNow` 1.0)
  (set `self.Frames` 0)
  (for part (`Actor.K2_GetComponentsByClass` owner "/Script/Engine.SkeletalMeshComponent")
    (if (and (`KismetSystemLibrary.IsValid` (`self.Rig`)) (and (not (`self.bMapped`)) (`KismetStringLibrary.EqualEqual_StrStr` (`KismetSystemLibrary.GetObjectName` part) "Body")))
      ; In play the BodyRig comes up unattached at the world's origin and its bones are mapped in world space,
      ; so all three bodies were drawn in the middle of the parlor. Fastened to the Body, its space is the Body's.
      (`SceneComponent.K2_AttachToComponent` (`self.Rig`) part "" "SnapToTarget" "SnapToTarget" "SnapToTarget" false)
      (`ControlRigComponent.AddMappedCompleteSkeletalMesh` (`self.Rig`) (cast `SkeletalMeshComponent` part) "Output")
      (set `self.BodyMesh` (cast `SkeletalMeshComponent` part))
      (set `self.bMapped` true)))
  (if (`self.bMapped`)
    (`self.FollowTheBody`)))

; Everything worn must take the rig's pose, not play the idle on its own (the PC's first run, 2026-12-22: the clothes
; stood up off the sofa while the body sat, and the heads were left where a standing man's head is).
;   - the clothes and any other mesh on the figure follow the Body outright (leader pose). Set here, at play, because
;     tailor_characters.py's leader pose does not outlive a saved level and they fell back to playing the idle.
;   - the Face keeps its own animation (listening, talking: bp_suspect_talk.dsl plays clips on it) and so cannot follow
;     outright. Each frame it is moved as a whole so that its neck_01 lies on the Body's (Tick, below). Where the face
;     blueprint already copies the Body that move works out to nothing.
; The driver ticks after the animation (post update work), so it reads this frame's pose of both.
(event `FollowTheBody`
  (`ActorComponent.SetTickGroup` :`self` self :`NewTickGroup` "TG_PostUpdateWork")
  (bind wearer (`ActorComponent.GetOwner` self))
  (for mine (`Actor.K2_GetComponentsByClass` wearer "/Script/Engine.SkeletalMeshComponent")
    (if (`KismetStringLibrary.EqualEqual_StrStr` (`KismetSystemLibrary.GetObjectName` mine) "Face")
      (set `self.FaceMesh` (cast `SkeletalMeshComponent` mine))
      (else
        (if (not (`KismetStringLibrary.EqualEqual_StrStr` (`KismetSystemLibrary.GetObjectName` mine) "Body"))
          (`SkinnedMeshComponent.SetLeaderPoseComponent` :`self` (cast `SkeletalMeshComponent` mine) :`NewLeaderBoneComponent` (`self.BodyMesh`))))))
  (bind who (cast `/Game/Nocturne/Blueprints/BP_Suspect` (`self.Suspect`)))
  (for worn (`GameplayStatics.GetAllActorsWithTag` :`Tag` (`KismetStringLibrary.Conv_StringToName` (`/Game/Nocturne/Blueprints/BP_Suspect.SuspectId` who)))
    (if (not (`KismetMathLibrary.EqualEqual_ObjectObject` worn wearer))
      (for piece (`Actor.K2_GetComponentsByClass` worn "/Script/Engine.SkeletalMeshComponent")
        (`SkinnedMeshComponent.SetLeaderPoseComponent` :`self` (cast `SkeletalMeshComponent` piece) :`NewLeaderBoneComponent` (`self.BodyMesh`)))))
  (set `self.bFaceFollows` (and (`KismetSystemLibrary.IsValid` (`self.FaceMesh`))
    (and (>= (`SkinnedMeshComponent.GetBoneIndex` :`self` (`self.FaceMesh`) :`BoneName` "neck_01") 0)
         (>= (`SkinnedMeshComponent.GetBoneIndex` :`self` (`self.BodyMesh`) :`BoneName` "neck_01") 0)))))

(event `self.ReceiveTick`
  (params (DeltaSeconds))
  ; nothing to move (no BodyRig, or the figure is not on a suspect): stay quiet rather than log every frame
  (if (and (`self.bMapped`) (`KismetSystemLibrary.IsValid` (`self.Suspect`)))
    (bind now (`GameplayStatics.GetRealTimeSeconds`))
    (`ControlRigComponent.SetControlFloat` (`self.Rig`) "Time" now)
    (bind age (- now (`self.Started`)))
    (if (> (`self.Frames`) 0)
      (bind frame (`KismetMathLibrary.Clamp` (`KismetMathLibrary.FTrunc` (* age (`self.Fps`))) 0 (- (`self.Frames`) 1)))
      (set `self.Index` 0)
      (for nm (`KismetStringLibrary.ParseIntoArray` (`self.Names`) "," true)
        (bind at (* (+ (* frame (`self.Count`)) (`self.Index`)) 2))
        (bind hi (- (`KismetStringLibrary.GetCharacterAsNumber` (`self.Curves`) at) 65))
        (bind lo (- (`KismetStringLibrary.GetCharacterAsNumber` (`self.Curves`) (+ at 1)) 65))
        (`ControlRigComponent.SetControlFloat` (`self.Rig`) (`KismetStringLibrary.Conv_StringToName` nm)
          (/ (`KismetMathLibrary.Conv_IntToDouble` (+ (* hi 25) lo)) 624.0))
        (set `self.Index` (+ (`self.Index`) 1))))
    ; the rig's own sway comes back slowly once the track has run out (a second past its end) and goes as one arrives
    (bind fresh (and (> (`self.Frames`) 0) (< age (+ (/ (`KismetMathLibrary.Conv_IntToDouble` (`self.Frames`)) (`KismetMathLibrary.FMax` (`self.Fps`) 1.0)) 1.0))))
    (set `self.LifeNow` (`KismetMathLibrary.FInterpTo` (`self.LifeNow`) (`KismetMathLibrary.SelectFloat` 0.0 1.0 fresh) DeltaSeconds 1.5))
    (`ControlRigComponent.SetControlFloat` (`self.Rig`) "Life" (`self.LifeNow`))
    (bind talking (`/Game/Nocturne/Blueprints/BP_Suspect.bInInterview` (cast `/Game/Nocturne/Blueprints/BP_Suspect` (`self.Suspect`))))
    (if (and (not (`self.bAsking`)) (> (- now (`self.AskedAt`)) (`KismetMathLibrary.SelectFloat` 0.25 1.0 talking)))
      (`self.AskBody`))
    ; the head on the neck: the Face placed in the world so its neck_01 is where the Body's is. Face in the world =
    ; (the Face's neck_01 in the Face's own space) inverted, then the Body's neck_01 in the world. Done in world space
    ; so it holds whatever the Face is attached to. The controls set above reach the rig a frame late (this component
    ; ticks after the animation): harmless for a body.
    (if (`self.bFaceFollows`)
      (`SceneComponent.K2_SetWorldTransform` :`self` (`self.FaceMesh`)
        :`NewTransform` (`KismetMathLibrary.ComposeTransforms`
          :`A` (`KismetMathLibrary.InvertTransform` :`T` (`SceneComponent.GetSocketTransform` :`self` (`self.FaceMesh`) :`InSocketName` "neck_01" :`TransformSpace` "RTS_Component"))
          :`B` (`SceneComponent.GetSocketTransform` :`self` (`self.BodyMesh`) :`InSocketName` "neck_01" :`TransformSpace` "RTS_World"))
        :`bSweep` false :`bTeleport` true))))

(event `AskBody`
  (bind sus (cast `/Game/Nocturne/Blueprints/BP_Suspect` (`self.Suspect`)))
  (bind gm (cast `/Game/Nocturne/Blueprints/BP_NocturneGameMode` (`GameplayStatics.GetGameMode`)))
  (set `self.bAsking` true)
  (set `self.AskedAt` (`GameplayStatics.GetRealTimeSeconds`))
  (bind breq (`HttpRequestProxyObject.CreateHttpRequestProxyObject`
    (`KismetStringLibrary.Concat_StrStr`
      (`KismetStringLibrary.Concat_StrStr`
        (`KismetStringLibrary.Concat_StrStr` (`KismetStringLibrary.Concat_StrStr` (`/Game/Nocturne/Blueprints/BP_NocturneGameMode.BrainUrl` gm) "/bp/body?game=") (`/Game/Nocturne/Blueprints/BP_NocturneGameMode.GameId` gm))
        (`KismetStringLibrary.Concat_StrStr` "&ms=2000&suspect=" (`/Game/Nocturne/Blueprints/BP_Suspect.SuspectId` sus)))
      (`KismetStringLibrary.Concat_StrStr` "&attend=" (`KismetMathLibrary.SelectString` "1" "0" (`/Game/Nocturne/Blueprints/BP_Suspect.bInInterview` sus))))
    "GET" (make `HttpHeader`) ""))
  (set `self.BodyRequest` breq)
  (add `HttpRequestProxyObject.OnRequestComplete` breq (delegate `OnBody`)))

(event `OnBody`
  (params (Response :type String) (bSuccessful :type Boolean) (OutHeader :type "HttpHeader Structure"))
  (set `self.bAsking` false)
  (if bSuccessful
    (bind bf (`KismetStringLibrary.ParseIntoArray` Response "<t>" false))
    (if (and (== (`KismetArrayLibrary.Array_Length` bf) 5) (`KismetStringLibrary.EqualEqual_StrStr` (`KismetArrayLibrary.Array_Get` bf 0) "body"))
      (bind bcount (`KismetStringLibrary.Conv_StringToInt` (`KismetArrayLibrary.Array_Get` bf 2)))
      (if (> bcount 0)
        (set `self.Fps` (`KismetStringLibrary.Conv_StringToDouble` (`KismetArrayLibrary.Array_Get` bf 1)))
        (set `self.Count` bcount)
        (set `self.Names` (`KismetArrayLibrary.Array_Get` bf 3))
        (set `self.Curves` (`KismetArrayLibrary.Array_Get` bf 4))
        (set `self.Frames` (/ (`KismetStringLibrary.Len` (`self.Curves`)) (* 2 bcount)))
        (set `self.Started` (`GameplayStatics.GetRealTimeSeconds`))))))
