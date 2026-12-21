; WBP_Interview.SetLook: the two subtitle rows of Settings ("Subtitles and text") acted on. Size is small, medium or
; large: the font is copied from one of three unseen lines (tools/unreal/add_subtitle_sizes.py), because a graph cannot
; build a font. Back is none, soft or solid: how dark the shade behind the words is. Called by BP_Suspect.BeginInterview
; with what BP_Detective.ApplySetting last heard (SubSize, SubBack; empty reads as medium and soft).
(event `SetLook`
  (params (Size :type String) (Back :type String))
  (if (`KismetStringLibrary.EqualEqual_StrStr` Size "small")
    (`TextBlock.SetFont` (`self.SuspectLine`) (`TextBlock.Font` (`self.FontSmall`)))
    (elif (`KismetStringLibrary.EqualEqual_StrStr` Size "large")
      (`TextBlock.SetFont` (`self.SuspectLine`) (`TextBlock.Font` (`self.FontLarge`)))
      (else
        (`TextBlock.SetFont` (`self.SuspectLine`) (`TextBlock.Font` (`self.FontMedium`))))))
  (bind shade (`KismetMathLibrary.SelectFloat` 0.0 (`KismetMathLibrary.SelectFloat` 1.0 0.78 (`KismetStringLibrary.EqualEqual_StrStr` Back "solid")) (`KismetStringLibrary.EqualEqual_StrStr` Back "none")))
  (`Border.SetBrushColor` (`self.Panel`) (`KismetMathLibrary.MakeColor` 0.0024 0.0018 0.0044 shade)))
