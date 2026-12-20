# CAMERA.md — the cinematic camera

How the camera behaves in interviews, and the Sequencer setups for the opening and the dawn.
It serves the loop and nothing else: Talk (interviews), the confrontation in Connect (evidence put to
a suspect), and the two scripted scenes that frame the night. **Contains spoilers.**

**Status: nothing here has been run in Unreal.** The scripts are proven only by a dry run against a
stand-in for the `unreal` module (`tests/camera/test_camera.py`, 15 checks). The stand-in records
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
- If a Sequencer call fails in the editor, the likely places are named in section 6.

## 2. The interview camera

### 2.1 The three places and the five shots

The places are the ones in `docs/CLOSEUPS.md` section 3. Each gets a mark for the suspect
(`Mark_Interview_<Name>`, tagged `Seated` or `Standing`), a mark at the hands, a mark where the
detective's hand holds a presented item, and five cine cameras tagged `InterviewCam`, the name, the shot.

| Shot | Lens (35 mm equivalent) | From the eyes | Stop | Use |
|---|---|---|---|---|
| `Two` | 35 mm | 2.3 m | f/4 | The wide that opens and closes an interview: the suspect in their place |
| `OTS` | 50 mm | 2.0 m | f/2.8 | The working shot: head and chest. Also the evidence shot |
| `Close` | 85 mm | 2.1 m | f/2 | Head and shoulders, eyes sharp |
| `Push` | 85 mm | 1.5 m | f/2 | Not a shot to cut to: where `Close` ends its push-in |
| `Hands` | 85 mm | at the hands | f/2.8 | The insert: the lighter, the letter, the cufflinks |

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

What the dry-run geometry says is behind each face: Lucia, the length of the room, no clock in any
of her frames; Enzo, the drinks cart, its sconce in the `OTS`; Nico, the west arch and the night.

### 2.2 The grammar: which shot, when

The suspect engine opens each answer with a "beat" event: the register (`calm`, `evasive`,
`caught`, `cracking`), a gesture, a pause before the first word, whether the question touched a lie
that still stands (`tell`), any evidence presented, and the admission being made if there is one.
It also keeps a pressure number, 0 to 100. The camera listens to those and nothing else.

| What the engine says | What the camera does | Why |
|---|---|---|
| The player walks up and starts | Cut to `Two`, hold 2.5 s, blend to `OTS` over 1.2 s | Establish, then get to work |
| `calm`, pressure under 30 | Stay on `OTS`. No move | Nothing is pressing |
| Pressure 30 or more, or `evasive` | Cut to `Close` at the start of the answer. As pressure rises to 80, creep toward `Push` over 4 s, never more than 60 per cent of the way | The slow push-in. Slow enough not to read as a move |
| `tell` is true | Make sure the shot is `Close`, then **hold still**. No push, no rack focus, no insert | The tells are small and the player has to catch them. The camera makes that possible and does not point |
| `caught` | Cut to `Close` on the beat, push all the way to `Push` in 1.5 s, hold. One second after the answer ends, ease back over 3 s | STYLE.md: caught in a lie, push in slowly over 1.5 s |
| `cracking` (the truth coming out) | Finish the push if it is not finished, then stop dead | Stillness is the tell of truth, in the performance and in the camera |
| Evidence put to the suspect | Cut to `OTS` with the item held in the foreground and **the focus on the item**. After at least 0.8 s, rack focus to the eyes over 0.6 s. Then whatever the register asks for, starting at the first word | The player sees what they showed, then sees it land |
| Lucia hands over the letter (L2), Nico shows his cufflinks (N4) | When the words are out, cut to `Hands` for 2 s, back to `Close` | The hand does something the player must see |
| Enzo stubs out his cigarette or sets down the lighter | `Hands` for up to 2 s, in the pause before he speaks | The one break in his composure (E4) is an action of the hand |
| Enzo lights a cigarette | `Hands`, at most once in four answers | C14 is "seen on Enzo in interviews"; it has to be seen, not laboured |
| The player leaves | Cut to `Two` for 0.6 s, blend back to the player's own eyes over 0.6 s | |

Rules that hold throughout:

- **A cut lands only on a joint of the answer**: the pause before the first word, the first word, or
  the end. Never in the middle of a sentence.
- **The pause is the camera's time.** The engine's pause runs alongside the model's own wait, so cuts
  and racks happen while the player is waiting anyway and cost nothing.
- **The rack focus belongs to evidence.** It is never used on a tell.
- **Reveals and notebook entries do not move the camera.** The notebook writes itself; the face stays.

### 2.3 Wiring it up (owed, gameplay)

`director.turn(state, beat, pressure)` returns a list of commands (`cut`, `blend`, `push`, `rack`,
`focus`, `hold`), each with when it happens (`beat`, `speech`, `done`). Two ways to use it:

1. The suspect engine's server calls it and adds a `camera` event to each turn's stream. One line
   in `tools/suspect_brain/server.py`; not done here because that file belongs to the engine's thread.
2. Blueprint reads `interview_grammar.json` and applies the same table.

In Blueprint the commands map to: `cut` and `blend`, `SetViewTargetWithBlend` to the tagged camera;
`push`, moving the `Close` camera along the straight line to the `Push` camera's place (0 to 1);
`rack`, a timeline on the camera's manual focus distance between the three distances the build
script reports for every camera (eyes, hands, evidence).

### 2.4 Things this turned up

- **Nico's gestures assume a chair.** His voice bible has `half_rise` and `hands_on_knees`; his
  accepted place has him standing. Either he gets a seat or those two gestures get standing versions.
- **Lucia has no glass to turn.** Her calm gesture is `turn_glass`; CLOSEUPS.md gives her no glass
  in the parlor (a red drink or an unmarked glass both cause trouble). The gesture needs replacing
  or the glass rule needs an exception.
- **Seated idles** for Lucia and Enzo are still owed (CLOSEUPS.md section 6).

## 3. What is not shown, and why the sequences are staged as they are

Three earlier calls shape the scripted scenes:

- **D20: the jetty is not shown.** The opening's quarter to eleven on the jetty (OPEN_070 to
  OPEN_110) therefore plays **over black**: the 22:45 card and the notebook captions carry it. At
  dawn nobody is seen on the jetty; people leave by the garden steps and the launch is seen from
  the terrace.
- **The hall is not built** (ROOMS.md). The key turning in the study door (OPEN_310 to OPEN_330) is
  heard over black, and Enzo's line about the key is played as he comes back into the parlor.
- **The toast (OPEN_030 to OPEN_060) is still proposal P3.** It is over black, so if it is struck
  the black simply gets shorter.

**The story text still describes the old staging** in several stage directions (OPEN_070, OPEN_090,
OPEN_320, and the jetty in DAWN_020, DAWN_T10, DAWN_E10, DAWN_N10, DAWN_WL10, DAWN_WN10). Stage
directions are not shown to the player, so nothing wrong reaches the screen, but the story thread
should reword them to match, or the director should say the staging here is wrong.

## 4. The opening

Three sequences with play between them. Every story beat has a marked frame carrying its id, so
whatever plays the cards, captions, lines and sounds can keep time with the picture.

| Sequence | Shot | Beats | Seconds | Picture |
|---|---|---|---|---|
| `SEQ_Opening_A` | A1 | OPEN_010 to 060 | 27 | Black. The dinner heard, the place card, the toast |
| | A2 | OPEN_070 to 110 | 15 | Black. 22:45, the dark, the climb, told by card and caption |
| | A3 | OPEN_120, 130 | 7 | Fade in. The parlor, wide, from the hall door. 28 mm, a slow step forward |
| | A4, A5, A6 | OPEN_140, 150, 160 | 6.5 each | Enzo at the drinks cart; Lucia in through the terrace doors; Nico in by the hall. 50 mm singles |
| | A7 | OPEN_170 to 210 | 21 | The study from the hall door: the tableau, a slow dolly in, 35 to 40 mm. It ends where the player's own eyes take over |
| (play) | | OPEN_220 to 260 | | First person: the player walks to the desk and finds him dead |
| `SEQ_Opening_B` | B1, B2, B3 | OPEN_270 to 300 | 17.5 | From the desk, 85 mm, each face in turn as they read the detective's: Lucia, Nico, Enzo. Fade out |
| `SEQ_Opening_C` | C1 | OPEN_310 to 330 | 5 | Black. 23:10, a key turns |
| | C2, C3 | OPEN_340 to 360 | 15 | Enzo back in the parlor with the key; Nico, "what police?" |
| | C4, C5 | OPEN_370, 380 | 16 | Lucia on the sofa and Enzo at the card table, each already in their interview place, in its working shot |
| | C6 | OPEN_390 to 410 | 11 | The parlor, wide, pulling back to the hall door. The title. Fade out into play |

The opening leaves each suspect where the player will find them. All three get the same lens from
the same spot in B, and no one is lit differently.

## 5. The dawn

`SEQ_Dawn` always plays, then one tail chosen by the ending. In all of them the moon is keyed to
nothing, a low sun (`Dawn_Sun`, from the east-north-east, 5 degrees up) to 6 lux and the sky light
to six times its night value; the sections restore the night when they finish.

| Sequence | Beats | Seconds | Picture |
|---|---|---|---|
| `SEQ_Dawn` | DAWN_010 to 060 | 31 | Black and the 06:10 card. The terrace at first light, lamps still on inside. From the balustrade on a long lens, a grey launch rounding the low end of the rock arm. The balustrade and the sea as the engine cuts. Fade |
| `SEQ_Dawn_Truth` | DAWN_T10 to T40 | 16 | The card table: four role cards and a gold lighter, a slow move in. Enzo is not seen |
| `SEQ_Dawn_Enough` | DAWN_E10 to E40 | 16 | From the terrace, Enzo going down the garden steps, unhurried, not looking back |
| `SEQ_Dawn_NotEnough` | DAWN_N10 to N40 | 15 | Enzo at the head of the garden steps, watching the sea, turning back to the house as its host |
| `SEQ_Dawn_WrongLucia`, `SEQ_Dawn_WrongNico` | their beats | 15 each | The accused going down the garden steps, the same shot for both |
| `SEQ_Dawn_LastShot` | DAWN_W90, W91 | 13 | After either wrong ending: the lemon walk by day, the ashtray, the lighter's flare on Enzo's face. Cut to black on the last frame |

The police are the launch and nothing else, as the story text asks: no faces, no voices. The launch
is a grey hull, cabin and mast built from shapes. It waits under the sea and is lifted to the
surface only inside `SEQ_Dawn`.

Staging marks (`Mark_Open_*`, `Mark_Dawn_Steps_Top`, `Mark_Dawn_Steps_Foot`) say where people
stand or walk. **The sequences hold cameras, light and the launch, not people.** Binding the three
MetaHumans, their animation, the cards and captions, and sound to the marks and marked frames is owed.

## 6. What to check in the editor

1. **Sequencer calls.** `build_sequences.py` uses `add_track`, `add_possessable` on a component with
   `set_parent`, `get_all_channels`, `add_key`, `set_camera_binding_id(get_binding_id(...))`,
   `add_marked_frame` and float tracks on `CurrentFocalLength`, `FocusSettings.ManualFocusDistance`
   and a light's `Intensity`. Any of these may be named differently in 5.9; the script stops with the
   error at the first one that is.
2. **The study.** A7 and B assume the study as `build_study.py` lays it out. The PC session builds the
   study by hand, so the desk, the hall door and the threshold marks may sit elsewhere.
3. **Interview frames**, per suspect: the three sizes, the push, the evidence rack (CLOSEUPS.md
   section 7 lists what must and must not be in frame).
4. **Lucia's cameras stand at the hearth**, about 20 to 80 cm from the fireplace. Check nothing of the
   mantel or the fire screen crosses the lens.
5. **The dawn light**: 6 lux of sun against exposures locked for the night will need the exposure
   or the sun adjusted. The night's lamps staying on is intended.
6. **The launch** at 135 mm from the terrace: size, and whether a box hull passes at that distance.
7. 60 fps with a cine camera's depth of field at f/2.
