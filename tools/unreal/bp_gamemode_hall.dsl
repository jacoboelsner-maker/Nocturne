(event `SetStudyHallOpen`
  (params (Open :type Boolean))
  ; D22: the study's hall door stands open from shot A7 to the end of SEQ_Opening_B, and is shut again at 23:10.
  ; build_study.py tags the shut door STUDY_HALL_SHUT and the open leaf STUDY_HALL_OPEN (hidden at the start).
  (for shut (`GameplayStatics.GetAllActorsWithTag` "STUDY_HALL_SHUT")
    (`Actor.SetActorHiddenInGame` shut Open)
    (`Actor.SetActorEnableCollision` shut (not Open)))
  (for leaf (`GameplayStatics.GetAllActorsWithTag` "STUDY_HALL_OPEN")
    (`Actor.SetActorHiddenInGame` leaf (not Open))))