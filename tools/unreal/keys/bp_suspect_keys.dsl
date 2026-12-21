; BP_Suspect: the hold-to-speak key as the player's own (D60, docs/KEYS.md). The same entry as
; tools/unreal/ui/graphs/bp_suspect_ear.dsl (a test keeps them alike), written alone by tools/unreal/keys/apply_keys.ps1.

(event `EnhancedInput|/Game/Nocturne/Input/IA_Talk`
  (params (ActionValue :type Boolean))
  (:`Started` (`self.EarKey` "/bp/listen/down"))
  (:`Completed` (`self.EarKey` "/bp/listen/up")))

(event `Key|SpaceBar` :!delete)
