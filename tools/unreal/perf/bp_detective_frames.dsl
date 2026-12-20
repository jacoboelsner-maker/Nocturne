; BP_Detective additions for the frame record (tools/suspect_brain/frames.py, docs/release/PERF_MEASURE_ON_PC.md).
; Write onto /Game/Nocturne/Blueprints/BP_Detective AFTER ui/graphs/bp_detective_ui.dsl, whose ReceiveBeginPlay
; starts the one-second timer on SendFrames (tools/unreal/perf/apply_frames.ps1 does it). NOT yet run in the editor.
; Variables (apply_frames.ps1 adds them): FrameCount, FrameSlow (Integer), FrameSum, FrameWorst (Float),
; FramesRequest (HttpRequestProxyObject, held as Object).
;
; The Shipping game has no "stat unit". So the detective counts frames: how many, how long together, the longest,
; and how many took over 33 ms. Once a second the four numbers go to the helper, which writes them down only if it
; was started with NOCTURNE_FRAME_LOG=1, together with whether a suspect was answering. If the helper says the
; record is off, the timer is stopped and nothing more is sent that night; the counting itself is four additions.
; The request is never waited for: an answer that comes late or not at all costs the game nothing.
; Least sure in 5.9: the name of ReceiveTick's parameter (DeltaSeconds), K2_ClearTimer by function name, and that a
; timer set by name reaches an event written by a later graph file (the clock relies on the same).
(event `self.ReceiveTick`
  (params (DeltaSeconds))
  (set `self.FrameCount` (+ (`self.FrameCount`) 1))
  (set `self.FrameSum` (+ (`self.FrameSum`) DeltaSeconds))
  (if (> DeltaSeconds (`self.FrameWorst`))
    (set `self.FrameWorst` DeltaSeconds))
  (if (> DeltaSeconds 0.0333)
    (set `self.FrameSlow` (+ (`self.FrameSlow`) 1))))

(event `SendFrames`
  (if (> (`self.FrameCount`) 0)
    (bind fgm (cast `/Game/Nocturne/Blueprints/BP_NocturneGameMode` (`GameplayStatics.GetGameMode`)))
    (bind freq (`HttpRequestProxyObject.CreateHttpRequestProxyObject`
      (`KismetStringLibrary.Concat_StrStr` (`KismetStringLibrary.Concat_StrStr` (`KismetStringLibrary.Concat_StrStr` (`KismetStringLibrary.Concat_StrStr` (`KismetStringLibrary.Concat_StrStr` (`KismetStringLibrary.Concat_StrStr` (`KismetStringLibrary.Concat_StrStr` (`KismetStringLibrary.Concat_StrStr` (`/Game/Nocturne/Blueprints/BP_NocturneGameMode.BrainUrl` fgm) "/bp/frames?n=") (`KismetStringLibrary.Conv_IntToString` (`self.FrameCount`))) "&s=") (`KismetStringLibrary.Conv_DoubleToString` (`self.FrameSum`))) "&worst=") (`KismetStringLibrary.Conv_DoubleToString` (`self.FrameWorst`))) "&slow=") (`KismetStringLibrary.Conv_IntToString` (`self.FrameSlow`)))
      "POST" (make `HttpHeader`) ""))
    (set `self.FramesRequest` freq)
    (add `HttpRequestProxyObject.OnRequestComplete` freq (delegate `OnFrames`))
    (set `self.FrameCount` 0)
    (set `self.FrameSum` 0.0)
    (set `self.FrameWorst` 0.0)
    (set `self.FrameSlow` 0)))

(event `OnFrames`
  (params (Response :type String) (bSuccessful :type Boolean) (OutHeader :type "HttpHeader Structure"))
  (if (and bSuccessful (`KismetStringLibrary.StartsWith` Response "frames<t>off"))
    (`KismetSystemLibrary.K2_ClearTimer` self "SendFrames")))
