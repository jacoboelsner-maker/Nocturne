; WBP_Credits: the credits, reached from the title. The words are built into the screen by build_ui.py from
; docs/release/credits_screen.txt, so this graph only closes it. The title stays underneath and has the mouse again.
; NOT yet run in the editor.

(event `self.BtnBack.OnClicked`
  (`Widget.RemoveFromParent` self))
