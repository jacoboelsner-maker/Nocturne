# CAMERA.md — the cinematic camera

How the camera behaves in interviews, and the Sequencer setups for the opening and the dawn.
It serves the loop and nothing else: Talk (interviews), the confrontation in Connect (evidence put to
a suspect), and the two scripted scenes that frame the night. **Contains spoilers.**

**Status: nothing here has been run in Unreal.** The scripts are proven only by a dry run against a
stand-in for the `unreal` module (`tests/camera/test_camera.py`, 18 checks). The stand-in records
what the scripts key, so shot lists and geometry are checked. It cannot tell whether Unreal's
Sequencer accepts every call, or how anything looks. Every number is a first guess to tune by
screenshot.

| Piece | File |
|---|---|
| The grammar as rules, testable without Unreal | `tools/camera/director.py` |
| The same rules as data, for Blueprint | `data/camera/interview_grammar.json` (written by `python -m tools.camera.director`) |
| Interview rigs: marks and five cine cameras per place | `tools/unreal/camera_values.py`, `build_interview_cameras.py` |
| Level Sequences: opening and dawn | `tools/unreal/sequence_values.py`, `build_sequences.py` |
| Checks | `tests/camera/test_camera.py`; `tests/test_scene_dry_runs.py` puts these and the room checks into GitHub's tests |

## 1. How to run

```powershell
. .\tools\mcp.ps1
Invoke-UnrealPython -Code ((Get-Content tools\unreal\villa_kit.py, tools\unreal\camera_values.py, tools\unreal\build_interview_cameras.py -Raw) -join "`n")
Invoke-UnrealPython -Code ((Get-Content tools\unreal\villa_kit.py, tools\unreal\sequence_values.py, tools\unreal\build_sequences.py -Raw) -join "`n")
```

- Run after the parlor, grounds and vista scripts. Commit first, as the team rule says.
- The first script rebuilds only the outliner folder `Cameras/Interview`. The second rebuilds only
  `Cameras/Cinematics` and the ten sequence assets it names under `/Game/Nocturne/Cinematics`. It
  deletes and recreates those ten assets on each run, so do hand polish in copies or in the values file.
- Neither adds a light to the night. `Dawn_Sun` has intensity 0 outside the dawn sequences.
- Read the `warnings` list in each script's report: property names the editor refuses are collected
  there and do not stop the script. The calls most likely to differ in 5.9 are named in section 6.
- This is groundwork: PLAN.md puts cinematics polish in M7.

## 2. The interview camera

### 2.1 The three places and the five shots

The places are the ones in `docs/CLOSEUPS.md` section 3. Each gets a mark for the suspect
(`Mark_Interview_<Name>`, tagged `Seated` or `Standing`), a mark at the hands, a mark where the
detective's hand holds a presented item, and five cine cameras tagged `InterviewCam`, the name, the shot.

| Shot | Lens (35 mm equivalent) | From the eyes | Stop | Use |
|---|---|---|---|---|
| `Two` | 35 mm | 2.3 m | f/4 | The wide that opens and closes an interview: the suspect in their place |
| `OTS` | 50 mm | 2.0 m | f/2.8 | The working shot: head, chest and hands. Also the evidence shot |
| `Close` | 85 mm | 2.1 m | f/2 | Head and shoulders, eyes sharp |
| `Push` | 85 mm | 1.5 m | f/2 | Not a shot to cut to: where `Close` ends its push-in |
| `Hands` | 85 mm | at the hands | f/2.8 | The insert: the letter, the cufflinks, the cigarette put out |

- **The sensor is set to 36 mm wide**, so the focal lengths are the equivalents STYLE.md speaks in.
- **Eye-line.** `OTS`, `Close` and `Push` sit at the suspect's own eye height, seated or standing,
  within 3 cm. Nobody is looked down on or up at. The suspect looks just past the lens, at the detective.
- **One side of the line.** All five cameras of a place stand on the suspect's right of the line
  between detective and suspect, so no cut flips which way they face.
- **All three are shot alike.** Same lenses, same distances, same heights relative to the eyes. The
  distances are short because Lucia's sofa faces a fireplace 2.3 m away; the other two take the same
  numbers so that no suspect is framed bigger or closer than the others. The grammar does not know
  which suspect it is looking at (a test checks this).
- **This replaces the single `InterviewCam` in `BP_Suspect`**, which sits at 1.52 m for a standing
  face and would lose a seated one out of the bottom of the frame.

- **The hands are in the working shot.** The `OTS` is aimed 20 cm under the eyes so the hands stay in
  frame. That is how Enzo's lighter (C14, "on screen in every interview") is seen: it is simply there,
  as Lucia's and Nico's hands are. No camera move is spent on it.
- **Focus follows the eyes** whenever the camera moves in or out.

What the dry-run geometry says is behind each face: Lucia, the length of the room; Enzo, the drinks
cart, with its sconce just above the frame; Nico, the west arch and the night. No clock is in any
`OTS`, `Close`, `Push` or `Hands` frame. Enzo is turned to yaw 110 (a little west of south) instead of
due south-west, because at 135 the longcase clock stood behind his head; it is still at the edge of
his wide.

### 2.2 The grammar: which shot, when

The suspect engine opens each answer with a "beat" event. The camera reads three things from it:
what kind of turn it is (`talk`, `evidence`, `bluff`, or `crack`, an admission), which admission if
any, and what evidence was presented. It also reads the suspect's pressure, 0 to 100, from the end of
the previous answer. In the engine, pressure moves only with what the player does (an admission won,
evidence shown, a failed bluff, an accusation), never because a question touched a lie.

**It does not read the register, the gesture, the pause or `tell`.** The engine marks a question that touched
a standing lie with `tell` and a shift to the `evasive` register. If the camera reacted to either,
a cut or a held frame would say "that question mattered", and late in the game the only suspect
with lies still standing is the killer. So a sore question and a plain one get exactly the same
camera (two tests check this, one with the real engine). The player catches a tell by looking.

| What happened | What the camera does | Why |
|---|---|---|
| The player walks up and starts | Cut to `Two`, hold 2.5 s, blend to `OTS` over 1.2 s | Establish, then get to work |
| Talk or a bluff, pressure under 30 | `OTS`, no move. If the last answer was taken in `Close`, cut back to `OTS` at the start of this one | Nothing is pressing |
| Pressure 30 or more | `Close`, cutting to it at the start of the answer if need be. From 30 to 80 the camera creeps toward `Push` over 4 s, never more than 60 per cent of the way, and creeps back out if pressure falls. Changes under 8 per cent of the way are skipped | The slow push-in. Slow enough not to read as a move |
| The player presents evidence they hold | `OTS` with the item held in the foreground and **the focus on the item** (a cut if the shot was `Close`, a 0.3 s rack if it was already `OTS`). After 0.8 s, rack focus to the eyes over 0.6 s. At the first word, cut to `Close`, at the same point of the creep as before | The player sees what they showed, then sees it land |
| The player bluffs (names something they do not hold) | Nothing: the same camera as plain talk | The engine only counts it a bluff when the words match a real clue, so any reaction would confirm a guess |
| An admission (any suspect, any layer) | Every admission is won with evidence, so the evidence shot comes first. Then, at the first word: `Close`, a push all the way to `Push` in 1.5 s, hold. One second after the answer ends, ease back over 3 s to 60 per cent of the way and stay in `Close` | STYLE.md: caught in a lie, push in slowly over 1.5 s |
| Lucia hands over the letter (L2), Nico shows his cufflinks (N4), Enzo puts out his cigarette (E4) | As any admission, and when the words are out, cut to `Hands` for 2 s, then back to `Close`; the ease back starts a second after that | One admission each is an action of the hand |
| The player leaves | Cut to `Two` for 0.6 s, blend back to the player's own eyes over 0.6 s | |

Rules that hold throughout:

- **Every admission gets the same camera**, true or false. Enzo's admissions are new lies; the camera
  does not vouch for them and does not doubt them.
- **High pressure alone never triggers the fast push.** The engine's `caught` register also covers
  plain talk at pressure 60 and over; only an admission gets the 1.5 s push.
- **A cut lands on a joint of the answer**: the pause before the first word, the first word, or the
  end. The one exception is the return from the hands insert, 2 s after the end.
- **The pause is the camera's time.** The engine's pause runs alongside the model's own wait, so cuts
  and racks happen while the player is waiting anyway.
- **The rack focus belongs to evidence.** Nothing else causes one.
- **Reveals and notebook entries do not move the camera.**

### 2.3 Wiring it up (owed, gameplay)

`director.begin`, `director.turn(state, beat, pressure)` and `director.end` return lists of commands
(`cut`, `blend`, `push`, `rack`, `hold`, `blend_to_player`), each with when it happens (`start`, `beat`,
`speech`, `done`, `leave`) and sometimes a delay after that. Whoever plays them keeps two rules: a
`speech` command waits until the `beat` commands before it have finished (an answer can start with no
pause, and the 0.8 s on the evidence must still be held), and a `done` event marked void, where the AI
service never answered, drops what is pending and restores the state. Two ways to use it:

1. The suspect engine's server calls it and adds a `camera` event to each turn's stream. One line
   in `tools/suspect_brain/server.py`; not done here because that file belongs to the engine's thread.
2. Blueprint reads `interview_grammar.json` and applies the same table.

In Blueprint the commands map to: `cut` and `blend`, `SetViewTargetWithBlend` to the tagged camera;
`push`, moving the `Close` camera along the straight line to the `Push` camera's place (0 to 1; a
cut to `Close` says where on that line to start), with the focus distance following the eyes;
`rack`, a timeline on the camera's manual focus distance between the three distances the build
script reports for every camera (eyes, hands, evidence).

### 2.4 Things this turned up

- **Nico's gestures assumed a chair** (`half_rise`, `hands_on_knees`) though his place is standing.
  By the director's call they are now `step_forward` and `hands_still` in the voice bible and the
  story text.
- **Lucia had a glass to turn** (`turn_glass`) that CLOSEUPS.md took away. Her calm gesture is now
  `smooth_gown`, which needs no prop and is not her earring.
- **Seated idles** for Lucia and Enzo are still owed (CLOSEUPS.md section 6).

## 3. What is not shown, and why the sequences are staged as they are

Three things shape the scripted scenes:

- **The jetty is not shown.** This is the director's staging decision of 2026-12-20
  (D22 in DECISIONS.md; ROOMS.md section 4, item 7). The opening's quarter to eleven on the jetty (OPEN_070 to OPEN_110)
  therefore plays **over black**: the 22:45 card and the notebook captions carry it. At dawn nobody
  is seen on the jetty.
- **The hall is not built** (ROOMS.md). The key turning in the study door (OPEN_310 to OPEN_330) is
  heard over black, and Enzo's line about the key is played as he comes back into the parlor. Where
  people enter by the parlor's hall door (A6, C2), the door is already shut behind them on camera.
- **The toast (OPEN_030 to OPEN_060) is still proposal P6.** It is over black; if it is struck,
  shorten shot A1 in `sequence_values.py`.

**Staging chosen here, confirmed by the director on 2026-12-20 (D22; the two camera rules are D29):**

1. At dawn the launch is shown from the terrace, far off, and people leave **by the garden steps**
   (down to the landing; the gate and whatever lies beyond are not shown).
2. `SEQ_Dawn_Truth` shows only the card table, with no Enzo.
3. In the opening the study's hall door stands open at 23:00 and the three come in by it. `build_study.py`
   now makes both states: for the scene the game hides the actors tagged `STUDY_HALL_SHUT` and shows the
   one tagged `STUDY_HALL_OPEN`, which leaves a black panel in the doorway, since there is no hall. It
   puts them back at 23:10. That wiring is owed (task M5-P14).

**The story text follows this staging** since PR 23: the stage directions in `data/story/scenes.json` were
reworded to match, and `tests/test_story_text.py` holds them to it.

## 4. The opening

Three sequences with play between them. Every story beat has a marked frame carrying its id, so
whatever plays the cards, captions, lines and sounds can keep time with the picture.

| Sequence | Shot | Beats | Seconds | Picture |
|---|---|---|---|---|
| `SEQ_Opening_A` | A1 | OPEN_010 to 060 | 27 | Black. The dinner heard, the place card, the toast |
| | A2 | OPEN_070 to 110 | 15 | Black. 22:45, the dark, the climb, told by card and caption |
| | A3 | OPEN_120, 130 | 7 | Fade in. The parlor, wide, from the hall door. 28 mm, a slow step forward |
| | A4, A5, A6 | OPEN_140, 150, 160 | 6.5 each | Enzo at the drinks cart; Lucia in through the terrace doors; Nico in by the hall. 50 mm singles |
| | A7 | OPEN_170 to 210 | 21 | The study from just inside the hall door, the three guests behind the camera: the tableau, a slow dolly in, 35 to 40 mm. It ends where the player's own eyes take over |
| (play) | | OPEN_220 to 260 | | First person: the player walks to the desk and finds him dead |
| `SEQ_Opening_B` | B1, B2, B3 | OPEN_270 to 300 | 17.5 | From the desk, 85 mm, one camera position, each face alone in turn as they read the detective's: Lucia, Nico, Enzo. They stand strung out across the view so no one is in another's frame. Fade out |
| `SEQ_Opening_C` | C1 | OPEN_310 to 330 | 5 | Black. 23:10, a key turns |
| | C2 | OPEN_340 | 7 | Enzo back in the parlor with the key |
| | C3, C4, C5 | OPEN_350 to 380 | 24 | Nico in the west arch ("what police?"), Lucia on the sofa, Enzo at the card table: each already in their interview place, in its working shot |
| | C6 | OPEN_390 to 410 | 11 | The parlor, wide, pulling back to the hall door. The title. Fade out into play |

The opening leaves each suspect where the player will find them. All three get the same lens from
the same spot in B, and no one is lit differently.

## 5. The dawn

`SEQ_Dawn` always plays, then one tail chosen by the ending. In all of them the moon is keyed to
nothing, a low sun (`Dawn_Sun`, from the east-north-east, 5 degrees up) to 6 lux and the sky light
to six times its night value; the sections restore the night when they finish.

| Sequence | Beats | Seconds | Picture |
|---|---|---|---|
| `SEQ_Dawn` | DAWN_010 to 060 | 31 | Black and the 06:10 card. The terrace at first light, lamps still on inside. From the balustrade on a long lens, a grey launch outside the rock arm, running along it toward its low end. The balustrade and the sea as the engine cuts. Fade |
| `SEQ_Dawn_Truth` | DAWN_T10 to T40 | 16 | The card table: four role cards and a gold lighter, a slow move in. Enzo is not seen |
| `SEQ_Dawn_Enough` | DAWN_E10 to E40 | 16 | From the terrace, Enzo going down the garden steps, unhurried, not looking back |
| `SEQ_Dawn_NotEnough` | DAWN_N10 to N40 | 15 | Enzo at the head of the garden steps, watching the sea, turning back to the house as its host |
| `SEQ_Dawn_WrongLucia`, `SEQ_Dawn_WrongNico` | their beats | 15 each | The accused going down the garden steps, the same shot for both |
| `SEQ_Dawn_LastShot` | DAWN_W90, W91 | 13 | After either wrong ending: the lemon walk by day, Enzo at the ashtray, the lighter's flare on his face. Cut to black on the last frame |

The police are the launch and nothing else, as the story text asks: no faces, no voices. The launch
is a grey hull, cabin and mast built from shapes. It waits under the sea and is lifted to the
surface only inside `SEQ_Dawn`. After its shot it lies stopped on the water and may sit small in the
last frame of that sequence.

Staging marks (`Mark_Open_*`, `Mark_Dawn_Steps_Top`, `Mark_Dawn_Steps_Foot`) say where people
stand or walk. **The sequences hold cameras, light and the launch, not people.** Binding the three
MetaHumans, their animation, the cards and captions, and sound to the marks and marked frames is owed.

## 6. What to check in the editor

1. **Sequencer calls.** None is verified against 5.9. Believed right for 5.x: creating the asset,
   display rate and playback range, `add_track` on the sequence and on a binding, `add_possessable`
   for an actor and for its component with `set_parent`, `set_camera_binding_id(get_binding_id(...))`,
   `get_all_channels` and `add_key`, the fade track. Least sure, check these first:
   - the transform channels are taken by position (x, y, z, roll, pitch, yaw);
   - marked frames are written in ticks (the script converts from display frames);
   - `set_completion_mode(RESTORE_STATE)`, which is what gives the night back after a dawn sequence
     (a failure is put in `warnings`, and then the dawn light would stay on);
   - the float track on `FocusSettings.ManualFocusDistance`;
   - deleting and recreating a sequence that is open in the editor (the script stops and says so);
   - `Dawn_Sun` as the second atmosphere light (index 1). If the dawn sky renders black, this is why.
2. **The study.** A7 and B were restaged on 2026-12-20 to the study as built (`build_study.py` is now
   that room): the hall door at x 700 to 820 in the north wall, the desk at (1010, 60). A7 starts 1.2 m
   inside the door and dollies toward the sheeted figure; B takes the three faces from the north-west
   corner of the desk, Lucia with the dark doorway behind her. The dry run holds them clear of the walls,
   of each other and of the furniture's blockers, but with no furniture meshes in it: check in the editor that the lamp, the chair and the
   first bookcase do not cross the lens. `build_sequences.py` must be run again for the new marks.
3. **Interview frames**, per suspect: the three sizes, the push, the evidence rack (CLOSEUPS.md
   section 7 lists what must and must not be in frame).
4. **Lucia's cameras stand at the hearth.** The wide is 18 cm from the fireplace surround and just
   under the mantel's overhang. Check nothing crosses the lens; pull it in if it does.
5. **The dawn light**: 6 lux of sun against exposures locked for the night will need the exposure
   or the sun adjusted. The night's lamps staying on is intended.
6. **The launch** at 135 mm from the terrace: size, and whether a box hull passes at that distance.
7. 60 fps with a cine camera's depth of field at f/2.

## 7. Not in this piece

- **The letterbox.** scenes.json marks scenes as letterboxed; the bars belong to the UI, not to these sequences.
- **The accusation and ending scenes** (ACCUSATION_GATHER, the ENDING scenes, DAWN_LAST_CALL) have no
  sequences yet. They play in the parlor and can reuse the interview rigs.
- **People and props.** No character is bound to any sequence. The four role cards and the lighter on
  the card table (`SEQ_Dawn_Truth`) are props owed.
- `build_sequences.py` also makes one plain material, `MI_Launch_Grey`.
