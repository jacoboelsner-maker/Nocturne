# ANIMATION.md — the suspects' bodies

How Lucia, Nico and Enzo sit or stand, breathe, listen, talk with their hands and give themselves away.
The face and the lip sync are in `docs/VOICE_PIPELINE.md`; this is everything below the neck, and it
travels to the game by the same road.

## 1. Where this stands

**Nothing here has been seen on a MetaHuman.** It was written and tested in the cloud. What is proven
is what the body track says (which curve moves when, that nothing jumps, that a tell is never seen
unasked) and that the editor scripts run against a stand-in for Unreal. Whether an arm really reaches,
whether a spine bends the right way round, and how any of it looks are for the PC session, by screenshot.

| Piece | File | Proven by |
|---|---|---|
| The body engine | `tools/suspect_voice/body.py` | `tests/test_suspect_body.py`, 45 tests |
| Sent with the voice and face | `tools/suspect_voice/pipeline.py`, `server.py` (`body` on `beat`, `say` and `tags`; `/body`, `/face?body=1`) | the same file |
| Everything Unreal needs, as data | `data/animation/suspect_body.json` (written by `python -m tools.suspect_voice.body_doc`) | a test compares it with the code |
| Where hands, hips and feet go | `tools/unreal/body_values.py` | `tests/animation/test_animation.py`, 13 dry-run checks, in CI through `tests/test_scene_dry_runs.py` |
| Editor scripts | `tools/unreal/probe_body_anim.py` (read-only), `build_suspect_anim.py` | the same dry run |

## 2. Free animation, and why the body is not a set of clips

The rule is free assets only (D11). Looked at on 2026-12-20:

- **Seated idles.** Fab has them (Misery Studio "Seated Animation Pack", XM3 Studios "Sitting Idle Animations Pack #01" and
  "Sitting Talking Animations Pack #01"), all with Buy buttons and no free licence. The earlier sweep found the same:
  "No row of the shortlist promises seated idles" (`docs/CLOSEUPS.md` section 6). Mixamo has free ones but needs an
  Adobe account, which the team may not open.
- **Standing idles.** Free: the engine's own mannequin idle, Epic's Game Animation Sample (locomotion and traversal; row 11 of
  `docs/FAB_SHORTLIST.md`), MoCap Central's sample pack (row 39). A mannequin animation needs retargeting to a MetaHuman.
- **The written gestures.** No pack, free or paid, has a hand going to a pearl earring, a lighter turned over on green
  baize or a perfumer rubbing his fingertips.

So the body uses **one** free animation, a standing idle, for the breathing and small life of a person, and
everything else is made the way the face already is: the helper writes a track of curves, and the animation
blueprint turns the curves into bones. Lucia and Enzo are sat down by lowering the hips to the seat and holding
the feet on the floor; the legs fold by themselves. Hands are moved by naming where they go.
This is decision D42. If Jacob later buys a seated pack, it replaces the idle underneath and nothing else changes.

## 3. What the track says

Thirty frames a second, like the face, but **two letters a value** (625 steps instead of 25: a hand needs finer
steps than an eyebrow). `body.sample()` is the reference for reading it.

| Curves | Meaning |
|---|---|
| `leanFwd`, `leanSide`, `twist` | the spine, in degrees (signed) |
| `shrugL`, `shrugR`, `breath` | shoulders up, chest lifted, 0 to 1 |
| `pelvisFwd`, `pelvisSide` | the hips, in cm (signed). Nico's shift of weight |
| `stepR` | Nico only in practice: the right foot forward, 0 to 1 of 30 cm |
| `R_<place>`, `L_<place>` | for each hand, a weight toward each place it can be. They never add up to more than 1; what is left is the idle's own arm. A seated hand's weights always add up to 1 |
| `liftR/L`, `rollR/L`, `curlR/L`, `pinchR/L` | the arc of a move, the palm turning up (degrees), fingers closing, thumb to fingertips |
| props | Enzo: `lighterTurn`, `lighterDown`, `flame`, `ember`, `smoke`, `cigOut`. Nico: `letterHand`, `letterDown` |

Each suspect has their own list, in a fixed order (22, 27 and 31 curves): `data/animation/suspect_body.json`, `suspects.<name>.curves`.

**Places.** A place is a mark in the level, so a hand that goes to the ear arrives at the ear wherever the head is.

| | Right hand | Left hand |
|---|---|---|
| Lucia (sofa) | `lap_r` (rest), `ear`, `thigh`, `knee` | `lap_l` (rest) |
| Nico (stands) | `waist`, `mouth`, `nose`, `offer_r`, `breast`, `throw`, `talk`; rest is the idle's arm | `offer_l`; his cigarette is in this hand |
| Enzo (card table) | `knee_r` (rest, the cigarette), `mouth_r`, `ashtray`, `open` | `table_l` (rest, the lighter), `near`, `mouth_l`, `set` |

**What moves it.** The body is told exactly what the face is told, by the same call: the register, the emotion,
the gesture and how hard the flinch is. On top of that it knows two things: whether the detective is in front of
this suspect (`attend`), and when the suspect is speaking and where the stressed words fall, read off the lip sync.

| State | What the body does |
|---|---|
| Left alone | sits back, sways a little, a small movement now and then (a settle, a sigh, a shift of weight). Enzo does not draw on his cigarette while waiting: smoke is what he does when caught |
| Listening | leans in a few degrees, fidgets far less |
| The beat lands | the flinch (shoulders, a caught breath) scaled by how much each of them lets show: Nico all of it, Lucia about half, Enzo a quarter. The written gesture begins with it, and is under way within half a second, before any model has answered. It is not always finished inside the written pause: Lucia's hand reaches the pearl about half a second after the beat, and her pause is 350 ms |
| Speaking | marks stressed words where they are spoken: each `say` tells the body when its clip will be heard and brings the track made again from there. Nico with his whole body and a talking hand, Lucia a little, Enzo almost not at all. Cornered, Nico's hands stay down. A written line spoken through `/say` has no clock to go by, so its marks are approximate |
| `still`, `freeze`, `level_stare`, `meet_eyes`, `hands_still` | the sway, the fidgets and the talking hand stop dead. A hand already on its way finishes its move |

## 4. The gestures

Every gesture the voice bible can name has a body, or is the face's alone (`half_smile`, `quick_smile`,
`small_smile`, `hold_smile`). The table of seconds, hands and places is in the data file.

- **Lucia.** `touch_earring` (her tell): the right hand leaves her lap, fingers find the pearl, and it comes home.
  `smooth_gown`: the hand strokes from thigh to knee. `lower_hand`: both hands settle in her lap, slowly, and she is still.
- **Nico.** `rub_fingertips` (his tell): the hand comes up in front of him and the thumb works across the fingertips.
  `step_forward`: a half step at the detective, right foot first. `throw_letter` (N1): the hand goes inside the jacket and
  throws down; the letter stays where it lands and a second throw only points at it. `show_wrists` (N4): both cuffs held out.
  `smell_eyes_closed` (N3): the wrist to the nose.
- **Enzo.** The lighter is in his left hand on the baize from the first frame (C14). `turn_lighter`: he turns it end over
  end. `reach_lighter` (his tell): the hand draws the lighter 6 cm toward himself and closes on it, and that is all.
  `exhale_smoke`, `tap_ash`, `light_cigarette` (the only flame in the game). `stub_cigarette` (E4): he leans to the ashtray
  and puts it out, and **it stays out** until he lights another; with no cigarette, `exhale_smoke` is a breath and
  `tap_ash` is fingers on the baize. `set_down_lighter`: it stays on the table, and later gestures go to it there.

## 5. The Unreal side

All of this is in `data/animation/suspect_body.json` under `blueprint`, to be read by whoever wires it.

**One animation blueprint, `ABP_Suspect_Body`, for all three.** Python cannot wire an animation graph, so the script
makes the asset empty and the nodes are wired by hand or through unreal-mcp, in this order:

1. Sequence Player: the standing idle.
2. Transform Bone `pelvis`: sits Lucia and Enzo down; Nico's shift of weight.
3. Two Bone IK on `foot_l` and `foot_r`: the feet stay on the floor when the hips move.
4. Transform Bone on `spine_01`, `spine_03`, `spine_05`: the lean, shared between three so the back curves; a breath lifts the chest.
5. Transform Bone on `clavicle_l`, `clavicle_r`: the shrug.
6. Two Bone IK on `hand_l` and `hand_r`: the hand goes to the weighted mean of its places; alpha 0 leaves the idle's arm.
7. Transform Bone on `lowerarm_l`, `lowerarm_r`: the palm turns up.
8. Transform Bone on `head`: the face track's head (VOICE_PIPELINE.md step 11 put it here).
9. Optional: Layered blend per bone for the fingers, from the free "60 Finger Poses" pack (FAB_SHORTLIST row 41).

**`BP_Suspect` each tick** (the `tick` list in the data file): read one frame of the track, ease the values, sum each
hand's places into a target and an alpha (`body.hand_target()` is the reference), set the blueprint's variables, and
show or move the props. It asks for more track with the face's own call: `GET /face?...&body=1` returns both, so the
two never drift. `&attend=1` when an interview opens, `&attend=0` when it closes.

**Replacing the track.** A `body` on a `beat`, a `say` or `tags` replaces what the game holds. The helper makes the
track up to two seconds ahead, so before it makes a replacement it goes back to the moment the game has reached, by
the clock (`Body.rewind`, `VoicePipeline._body`): the new track starts where the hands are on screen. For that to hold
the game must start playing a track when it arrives and ask for more only when under half a second is left.

**The lip sync** is unchanged: the mouth and face curves and the MetaHuman curve each one drives are listed in the
same data file under `face`, so step 11 of VOICE_PIPELINE.md can be wired from data instead of from a table in prose.

## 6. Steps for the session on Jacob's PC

1. Run `tools/unreal/probe_body_anim.py` with the parlor open and paste the answer into `docs/PROGRESS.md`. Section 7 says what it decides.
2. Get one standing idle onto the MetaHuman body skeleton and save it as `/Game/Nocturne/Characters/Animation/A_Suspect_Idle`
   (the probe lists what is already in the project and what plays as it is).
3. Stand the three on their interview marks. Run `villa_kit.py + camera_values.py + body_values.py + build_suspect_anim.py`.
   It marks every place, the seats and feet, and makes the empty blueprint.
4. Wire the graph (section 5). Test each input alone with a constant first: `LeanFwd = 20` must lean forward; if it
   leans sideways the skeleton's axes differ, so swap roll and pitch in the three spine nodes.
5. Wire the tick in `BP_Suspect`, start `python -m tools.suspect_voice.server --provider mock --voice mock`, and ask a question.
6. Tune `body_values.py` by screenshot and rerun step 3. **A place is where the wrist goes**, not the fingertips.
7. Prove it (CLOSEUPS.md section 7): a screenshot of each tell in the working shot: Lucia's hand at her earring, Enzo's hand
   closing on the lighter, Nico's fingertips. A capture of one whole interview at 60 fps. Run `qa-agent`.

## 7. What the probe decides

| Answer | Then |
|---|---|
| `people.<name>.missing_bones` not empty | the graph's bone names differ on this skeleton: change them in the graph, and in `BODY_ANCHORS` if `head`, `pelvis` or `spine_03` is one |
| `idles` has a row with `plays_on_a_suspect_as_it_is` true | use it as the idle, no retargeting |
| no such row | retarget the mannequin idle (the row with `MM_Idle`) with the engine's IK Retargeter and save it under the name in step 2 |
| `seated` not empty | a seated animation is already in the project: try it under Lucia and Enzo in place of lowering the hips |
| `finger_poses` empty | leave the optional finger node out; hands keep the idle's fingers |
| `classes.AnimBlueprintFactory` false | make `ABP_Suspect_Body` by hand on the body skeleton |

## 8. Rules, and where each is checked

1. **The camera reads none of this.** A tell that moved the camera would make it a lie detector (CAMERA.md 2.2). `director.py` does not import the voice package and the grammar names no gesture or body curve (test).
2. **A tell is only seen when the rules name it, on a beat.** The model's own choice of gesture (its tags) reaches the body only if it is an everyday one: never a tell, never an admission's gesture, never one that changes a prop for the night (`body.from_tags`), so nobody can talk Nico into throwing his letter down or Enzo into putting his cigarette out early. A changed emotion alone does not play the gesture twice. Ten minutes of each suspect waiting, listening, talking and flinching with no gesture named: the place and the fingers of the tell are never used, and no fidget is written with them (tests). **The face is not filtered this way yet**: its share of a tell can still come from the model's tags, as before this work (`pipeline.py`, the `tags` branch).
3. **The body cannot know who is lying.** It is told what the face is told and imports nothing of the engine (test).
4. **Lucia's hand goes to her earring for one reason.** No other gesture of hers uses that place (test).
5. **Nobody but Enzo has a flame** (CLOSEUPS.md, the lighter is how Lucia knew him): only his track has the curve (test).
6. **Enzo's tell is the size of a breath**: under 10 cm of travel, against 40 for Lucia's (dry-run check).
7. **Each tell is inside the working shot**, and Lucia's inside the close shot (dry-run check on the camera rigs).

## 9. What this turned up

- **Enzo's right hand cannot rest on the card table.** He sits 40 cm from a round table and is turned 20 degrees from it
  toward the detective, so the table is at his left. Staging call made here: left forearm on the baize with the lighter,
  right hand with the cigarette on his knee, the ashtray at the nearest point of the table, and he leans to reach it.
- **The cameras' hands mark for Enzo hung in the air** off the table (38, 14, 82), 44 cm from the lighter, which would have
  put C14 outside the Hands insert. It now sits at the lighter (`camera_values.py`); the camera checks still pass.
- **A seated Enzo of 180 cm has his eyes about 8 cm higher** than the cameras assume (128 against 120). Inside the
  tolerance used here; the first screenshot will say whether his cameras need raising.
- **Props are owed** (art, CLOSEUPS.md): the lighter, the two cigarettes, an ashtray on the card table, Nico's letter. Until
  they exist the hands act them. The smoke and the flame are levels in the track; whether they are drawn is the look
  team's call ("only if it costs nothing at 60 fps").

## 10. Known limits

- A stubbed cigarette and a set-down lighter are remembered by the helper, not in the save: after Continue, Enzo has both in hand again.
- When he lights another after E4, `cigOut` falls in a tenth of a second: the stubbed cigarette would jump from the ashtray to his hand. The prop needs a second cigarette, or the stub left in the dish.
- The face track is still replaced without going back (it was built that way before this work), so the eyes can jump at a join where the hands no longer do.
- The idle underneath is a standing one. Seated, the upper body keeps a standing person's small sway, which may read as restless.
- Fingers are two numbers a hand. A hand that should hold a cigarette between two fingers needs the finger poses pack or a hand-made pose.
- The legs of a seated suspect are wherever the IK puts them. Lucia's gown hides most of it; Enzo's trousers will not.

## 11. Sources

- Fab: [Seated Animation Pack](https://www.fab.com/listings/a2279a5e-3973-4c2a-bc5f-a2a808ec945e), [Sitting Idle Animations Pack #01](https://www.fab.com/listings/005be6a1-9e87-468b-8057-c44130ebab7a) (both paid), read 2026-12-20.
- Epic: [Game Animation Sample Project](https://dev.epicgames.com/documentation/unreal-engine/game-animation-sample-project-in-unreal-engine), [AnimationDataController in Python](https://dev.epicgames.com/documentation/en-us/unreal-engine/python-api/class/AnimationDataController).
