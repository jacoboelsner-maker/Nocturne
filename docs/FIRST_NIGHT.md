# FIRST_NIGHT.md: the first five minutes

What a player who has never seen Nocturne meets between the title and the first question, and how each thing they need is taught. Written after Jacob's first hand test (2026-12-20): he could walk, did not know how to start, and had to press Enter before he could type.

**Status, plainly.** The rules, the words, the screen and the graphs are written and tested outside Unreal. **Nothing here has been run in the editor.** Section 7 is the PC's queue. The two pictures (`docs/ui/shots/25-first-night-keys.jpg`, `26-first-night-gamepad.jpg`) are drawn over an old parlor screenshot, not taken from the game.

## 1. The rule this works inside

STYLE.md section 9: no objective markers, no quest log, no tutorials beyond three one-line prompts. Nothing here adds a fourth. A new player is carried by four things, and only the second is teaching:

1. **A label under the aim dot**, every time, for every player: the key and what it would do now.
2. **The three teaching lines**, each once on this PC, shown on the Inspector's card.
3. **The people in the story.** Arturo gives the rules in his toast. Enzo hands over the role. If nobody is questioned, one of the three says so.
4. **Screens that say what they are for**: the headset card, the interview's own line, the notebook's empty page.

## 2. The five minutes, beat by beat

| When | What the player meets | What it teaches | Built |
|---|---|---|---|
| 0:00 | Title. "Begin the night" is the first choice | How to start | Yes |
| Begin | "Put on a headset": on a headset, on speakers, or "I would rather type". One line said aloud and heard back | That questions are spoken, and that typing is always there | Card yes (SPEAKING.md); not run on the PC |
| Opening, over black | Arturo's toast. His third line now carries the rules: "Tonight you may ask anyone anything, and look wherever you please. They are allowed to lie to you. That is what guests are for." | Talk, look, and that answers are not to be trusted | Words yes; the opening is not played in the game yet |
| 23:10 | Enzo: "Arturo dealt you the Inspector tonight... Play it properly until dawn." Two notebook captions: four guests, seven hours | The role, the deadline | Words yes |
| Standing in the parlor | The aim dot, and nothing else | | This change |
| Looking at Lucia, in reach | `E  Speak with Lucia Vale`. The first time on this PC, the Inspector's card: "Walk up to someone and ask them, aloud, in your own words." | The one key | This change |
| Looking at the programme or the role cards on the card table | `E  Read`. The first time, the card: "Look closely at anything that interests you. The notebook keeps what matters." | Examining, and that notes write themselves | This change |
| 45 seconds of walking in the parlor, nobody questioned | Lucia, across the room: "Detective. You are allowed to speak to us, you know. We are not the furniture." Then Nico after 45 more, then Enzo, then nobody. Time under a menu or the headset card does not count, nobody calls to a player who has left the parlor, and opening any interview ends it for the night | What to do first, from inside the story | This change |
| First interview | The suspect's own greeting (an "approach" line). Under it the screen's own line: "Ask aloud, in your own words", or the typing line. No key is needed to begin speaking; typing needs one click | How to ask | Yes (PRs 49, 51, 55) |
| Two lines in the notebook | The card: "In the notebook: join two entries, put one to a suspect, or make your accusation." with Tab in front | Connect, confront, accuse | Rule yes; the game does not report a new line yet (section 7) |

The loop's last three steps are taught by one line and by the notebook itself: its buttons are named for what they do ("Connect these two", "Show this to the suspect", "Accuse"), and Enzo says the form of an accusation aloud twice ("how, when and why").

## 3. The label under the aim dot

`GET /bp/prompts?pad=0|1` answers with one row for everything that can be acted on: `prompt<t>target<t>key<t>words`. The game asks once when the night begins and again when the player changes between keys and gamepad, keeps the answer, and five times a second looks where the Interact key would look (the same two traces as `TryInteract`; a test holds the numbers alike).

- A person: "Speak with Lucia Vale". Everyone was named in the opening.
- A thing: "Read", "Examine" or "Look closely", by its kind. **A label names the act and never the thing**, so nothing is described before it has been examined, and no label can say which clue matters (UI_SPEC rule 5).
- The key is the player's own (Settings, Controls), or the gamepad's button.
- No label while a suspect is being questioned, a clue is held up, or any screen is open (the view hides itself whenever a screen has the mouse, paused or not).
- If someone stands between the player and a thing, no label is offered for the thing, because the key would not reach it.
- The label and the line across the room sit on a soft shade, as subtitles do, so they pass the contrast check over a lit wall.
- The labels are asked for again until the helper has answered, and after any screen closes, so a key changed in Settings shows at once.

This is not a fourth teaching line: it does not explain, it is not shown once, and it is the same on the hundredth look as the first.

## 4. The Inspector's card

The three teaching lines used to be queued for the notebook's toast, which plays the new-note sound and replaces a "Notebook: ..." line. They now have their own place: a small ivory card at the lower left, headed L'ISPETTORE, the role card Arturo dealt the player, turned up for eight seconds with one line on it. Same three lines, same once-a-PC memory (`hints.py`); only where they land has changed.

With a gamepad the line shows the gamepad's button (`&pad=1`). When the game does not say whether the player speaks or types, the helper works it out from the Speaking settings, so the first line reads "ask them, aloud" for a player on a headset and "ask" for one who types.

## 5. Gamepad

| Button | Does | State |
|---|---|---|
| Left stick, right stick | Walk, look | Works today |
| A | Speak to, examine (D9) | Works today |
| Y | Notebook | This change, graph not run |
| Menu | Pause | This change, graph not run |

The game knows which is in the player's hands from the two look actions it already has (mouse look, gamepad look) and from Y and Menu; the labels follow within a moment. With spoken questions a player can now reach and hold a first interview without touching the keyboard. **Not done:** leaving an interview by a button (B), hold-to-speak on a trigger, and moving through the menus and the notebook with the stick, which rests on Unreal's default focus and has never been tried (REL-5).

## 6. What is where

| | |
|---|---|
| Rules | `tools/suspect_brain/first_night.py` (labels, gamepad buttons, who speaks up), `hints.py` (the three lines) |
| Routes | `GET /bp/prompts`, `POST /bp/nudge`, `POST /bp/hint ... &pad=` in `server.py` |
| Words | `data/story/scenes.json` OPEN_060 (the toast), `data/story/ambient.json` moment `wait` (three lines), `ui_text.json` `prompt.*` (unchanged) |
| Screen | `WBP_Walk` in `tools/unreal/ui/layout.py` (`walk_view`), graph `tools/unreal/ui/graphs/wbp_walk.dsl` |
| Detective | `tools/unreal/first_night/bp_detective_walk.dsl`; the title's Begin calls `BeginWalking` |
| Tests | `python -m unittest tests.test_first_night` (25) |

## 7. Steps for the session on Jacob's PC

In order. None has been run. Commit the Unreal project first.

1. `build_ui.py` with `ONLY = ['WBP_Walk']`. *Proves it:* `compiled: true` and the two Float variables listed.
2. `.\tools\unreal\first_night\apply_first_night.ps1`. It adds twelve variables to `BP_Detective` and writes `wbp_walk.dsl`, then `bp_detective_walk.dsl`. *Proves it:* both lines end `write ok` and a clean compile.
3. `.\tools\unreal\ui\apply_graphs.ps1 -GraphsOnly` (the title's graph changed: Begin calls `BeginWalking`). **From now on this script ends by running step 2 again with `-GraphsOnly`**, because it writes `bp_detective_ui`, whose older `Hint` and `OnHint` would otherwise put the teaching lines back on the notebook's toast. If `bp_detective_input.dsl` is ever written again by hand, run step 2 after it for the same reason (two look entries).
4. Delete `hints_shown.json` beside `settings.json` (the folder AI_KEY_SETUP.md section 3 names), so the lines are due again.
5. Play. Begin the night, look at Lucia from two metres. *Proves it:* a screenshot with the label and the Inspector's card, to set beside `25-first-night-keys.jpg`. Walk to the card table: "Read", and the second card. Stand in the parlor for 45 seconds in a new night without opening an interview: Lucia's line. Open the pause menu while a label is up: the label goes.
6. With a gamepad plugged in, move the right stick: the label's key becomes A. Y opens the notebook, Menu pauses.
7. **Still to wire (small, each one call):** `Hint "entry"` after a new notebook line (`OnObserved` in `bp_detective.dsl`, and where the interview adds a note). When the opening is played in the game, move the `BeginWalking` call from the title's Begin to the opening's end, so nobody "waits" during it, and leave the three prompt beats out of it (UI_SPEC 9c).

Least sure in 5.9, each named in its graph file: `HitTestInvisible` as the visibility's name; a timer set by name reaching an entry of a later graph file; `bShowMouseCursor` read as "a screen is in front"; a widget's Tick running while the game is paused; `Percent_IntInt`; whether the Inspection System already uses Y or Menu; the gamepad key names `Gamepad_FaceButton_Top` and `Gamepad_Special_Right`; a border given a fixed 6 by 6 size on the canvas for the aim dot.

## 8. Known limits

- **A reviewer's objection, left for Jacob.** The read-only reviewer judged the three lines across the room to be teaching prompts "in costume" and asked for D49 to be a proposal. They were kept, because Jacob asked for design calls to be made without him and because suspects already speak written lines when the detective passes. To cut them: delete the three `wait` lines from `data/story/ambient.json`; the game then never shows one.

- **Nobody has seen it.** No frame of this is from the game.
- **The suspect who speaks up has no voice** and does not turn to the player: it is a subtitle with a name. The voice and the body are other threads' work (VOICE_PIPELINE.md, ANIMATION.md); the route already sends the line's emotion and gesture for them.
- **The toast is longer.** Arturo's third line grew by about eight seconds. It is still three lines (CASE.md section 1); the audition clip `arturo-OPEN_060.wav` must be rendered again.
- **The examine view's own keys** (turn, turn the page, put back) are the Inspection System's and are not covered here. Jacob still owes the Esc check there.
- The third teaching line can still fire on two notes from dressing (bug-hunt note, left for the director).
