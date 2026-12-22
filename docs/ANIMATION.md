# ANIMATION.md — the suspects' bodies

How Lucia, Nico and Enzo sit or stand, breathe, listen, talk with their hands and give themselves away.
The face and the lip sync are in `docs/VOICE_PIPELINE.md`; this is everything below the neck, and it
travels to the game by the same road.

## 1. Where this stands

**Nothing here has been seen on a MetaHuman.** It was written and tested in the cloud. Since D62 the body moves through a Control Rig built entirely by script (section 5), with no graph to wire by hand. What is proven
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
| The rig, as arithmetic (D62) | `tools/unreal/body/rig_plan.py` | `tests/test_body_rig.py`: the plan played on stand-in skeletons |
| The rig, built in the editor | `tools/unreal/body/build_body_rig.py`, `run_body.ps1` | the same file, dry (every pin it names is found, every step chained) |
| The Blueprint that plays the track | `tools/unreal/body/bpc_suspect_body.dsl` | the same file (its variables are the ones `run_body.ps1` adds) |
| The track through the game's own door | `tools/suspect_brain/body_door.py` (`GET /bp/body`) | `tests/test_body_door.py` |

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
This is decision D46. If Jacob later buys a seated pack, it replaces the idle underneath and nothing else changes.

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

## 5. The Unreal side (D62: a Control Rig built by script)

D46 asked for an animation blueprint, but Python cannot wire an animation graph, so the graph waited for hand work
and nobody moved. A **Control Rig** graph can be written from Python, and a Control Rig component runs a rig on a
skeletal mesh with no animation blueprint at all. So:

**One rig per suspect, `CR_Suspect_Body_<Name>`** (`/Game/Nocturne/Characters/Animation/Rig`), on the Body's skeleton,
written by `tools/unreal/body/build_body_rig.py` from the plan in `rig_plan.py`. Its controls are the channels of that
suspect's body track (section 3), each at the value that means nothing (the middle of a signed curve, the resting
curl, no weight anywhere), plus `Time` and `Life`. Its Forwards Solve, from the bind pose every frame:

1. `pelvis` to the seat (Lucia, Enzo) or 1.5 cm down (Nico, knees soft), plus `pelvisFwd`, `pelvisSide`.
2. Two-bone IK on each leg: feet on their marks (seated) or where they stand, `stepR` carries Nico's right foot 30 cm forward with a lift; knees aimed forward.
3. `spine_01`, `spine_03`, `spine_05` each a third of `leanFwd`, `leanSide`, `twist`, about the suspect's own axes; the breath tips the chest back.
4. `clavicle_l/r`: `shrugL/R` (14 degrees at 1) and a little with every breath.
5. Two-bone IK on each arm: the wrist goes to `rest + sum(weight x (place - rest))` + `lift x 10 cm` up. A place fixed in the room is a constant; one that rides a bone (the ear, the mouth, Nico's waist) is that bone's position now plus an offset, so a hand to the ear finds the ear after the lean. Nico's rest is his hands hanging at his sides, riding his hips. The elbow aims out, down and back.
6. The wrist straight (the hand keeps its bind-pose turn from the forearm), then the forearm turns about its length by `roll` (the palm up; `ROLL_SIGN` in `body_values.py`).
7. The fingers: `curl` bends every joint of the four fingers toward the palm (62, 82, 55 degrees at 1), the thumb takes 0.4 of the curl and all of `pinch`.

The rig's own life: a breath every 4 to 5 seconds always, and, scaled by `Life`, the small sway `body.py` makes
(lean, side lean, turn, and Nico's weight from foot to foot). The driver keeps `Life` at 1 while no track is coming and
eases it to 0 while one plays (the track has its own sway). So a suspect breathes and shifts with the helper away.

All of it is worked out in the Body's component space: the script reads the bind pose from the rig's own hierarchy
and the suspect's frame (floor point, forward, right, up) from the level, so no axis of the skeleton is assumed.
The IK's two axes are read off each limb at the bind pose, so at rest it turns nothing about a bone's length.

**On each figure `MH_<Name>`:** a Control Rig component `BodyRig`, attached to the Body (so the rig's space is the
Body's), set to that suspect's rig; and a `BodyDriver` (`BPC_SuspectBody`, graph in `bpc_suspect_body.dsl`). The driver:

- at BeginPlay maps the rig onto the Body (`AddMappedCompleteSkeletalMesh`, Output). From then on the rig makes the Body's whole pose; the standing idle no longer plays. Then (`FollowTheBody`) every other mesh on the figure and every piece of clothing (actors tagged with the suspect's name) is set to follow the Body by leader pose, at play, because the leader pose `tailor_characters.py` sets is lost with a saved level and the clothes fell back to playing the idle on their own. The driver ticks after the animation (post update work);
- each tick it also keeps the head on the neck: the Face plays its own clips (listening, talking), so it cannot follow outright; it is placed in the world as a whole so that its `neck_01` lies on the Body's (the Face's `neck_01` in its own space inverted, then the Body's `neck_01` in the world). Where the face blueprint copies the Body already this works out to no move at all. Found on the PC's first run (2026-12-22): seated, the heads were left at a standing man's height, out of the lowered camera, and the clothes stood up off the sofa;
- each tick sets `Time`, plays the last track (frame = seconds since it arrived x fps; value = `((first - 65) x 25 + (second - 65)) / 624`, one `SetControlFloat` per channel by name), and eases `Life`;
- asks `GET /bp/body?game=&suspect=&ms=2000&attend=0|1` four times a second while this suspect is being questioned, once a second otherwise, and plays each answer from its first frame the moment it arrives.

**The helper side.** The shipped game talks to the brain helper's `/bp` door and has no voice server, so the brain
keeps the three bodies itself (`tools/suspect_brain/body_door.py`, one set a night, or a loose set before a night
exists). Each turn's events reach them as they happen: the beat (register, emotion, gesture, flinch: what the face
would be told), each line (talking for as long as it takes to read, the longer words marked as the stresses), and the
model's tags only through `body.from_tags`. Every answer is made from where the game is by the clock (the body is
rewound first), so a beat that landed a quarter of a second ago is in the next answer and nothing jumps.

`ABP_Suspect_Body` and `build_suspect_anim.py` (PR 48) are kept for the marks they place but no longer needed for motion.
If the rig route fails outright on the PC, the old one is still the fallback: section 5 of the data file lists its graph.

## 6. Steps for the session on Jacob's PC

1. Close any game that is playing. With the parlor open and the figures placed and dressed, run
   `.\tools\unreal\body\run_body.ps1` from the repo root. It seats Lucia and Enzo, builds the three rigs, hooks them
   up and writes the driver's graph. Paste the JSON report and the graph line into `docs/PROGRESS.md`.
2. Read the report. `rigs.<Name>.pin_problems` and `unit_misses` must be empty: a miss names the node and lists the pins
   it does have, so correct the name in `UNITS` (top of `build_body_rig.py`) and run again. `missing_bones` must be
   empty (else correct `BODY_BONES` and the finger names). `notes` should be empty (an IK limb whose two bones point or
   roll differently is named there). `hooked.<Name>.rig_class_by` must not be null.
3. Open `CR_Suspect_Body_Lucia` in the Control Rig editor: the graph should compile with no red nodes. In its preview,
   set `leanFwd` to 1: she must lean toward her front. Set `R_ear` to 1: the right hand must go to the right ear. If the
   lean is sideways or backward, the frame was read wrongly: check `rigs.Lucia.frame` (F must point the way she faces).
4. Start `python -m tools.suspect_brain.server --provider mock`, press Play, walk to each of them, and look: seated, breathing,
   hands in the lap or on the table, Nico at ease with his hands at his sides. Open an interview and ask anything.
   The head must sit on the neck and the clothes on the body, seated and standing, in the interview and outside it.
   If a head is off, read the log for `GetSocketTransform`/`neck_01` (the Face or Body may name the bone otherwise;
   `bFaceFollows` stays false then and the head is not moved). If clothes still stand apart, the leader pose was refused:
   check the log for `SetLeaderPoseComponent`.
5. If a body does not move at all: the driver did not map the rig. Check the log for the driver's BeginPlay; if
   `AddMappedCompleteSkeletalMesh` is refused at BeginPlay, map in the BodyRig's own `On Pre Initialize` event instead
   (select the component, Details, Events) and rerun `run_body.ps1 -GraphsOnly`.
6. Tune by screenshot in `body_values.py` (places, seats, `ELBOW_AIM`, `ROLL_SIGN`, `PALM_BASE`, `FINGER_BEND`) and run
   step 1 again: it rebuilds the rigs in place. **A place is where the wrist goes**, not the fingertips.
7. Prove it (CLOSEUPS.md section 7): a screenshot of each tell in the working shot (Lucia's hand at her earring, Enzo's
   hand closing on the lighter, Nico's fingertips), each suspect at rest, and a capture of one whole interview at 60 fps.
   The three bodies cost one rig evaluation each a frame: check `stat unit` before and after. Run `qa-agent`.
8. To take it all back: `run_body.ps1 -Undo` (the figures play their idle again, Lucia and Enzo stand where they stood). `place_interviews.py` seats them again if it is run afterwards: give it the old spots by hand to keep them standing.

9. **After every `run_body.ps1`, run `tools/unreal/body/frame_seated.py`** (it plays the level and frames each interview
   camera on the face as it is in play; `frame_interviews.py` measures the standing build pose and aims a head too high
   at a seated person). **After `run_body.ps1 -Undo`, run `frame_interviews.py`** (prepend `import math, unreal`): Undo
   leaves the cameras at 152 cm pitched up 3 degrees. Either way, look at the built game's own interview pictures before
   calling a build good. Since 2026-12-22 (D63) both scripts also place each camera 2.05 m from the eyes along its own
   line, at the eyes' height, with one lens for all three (`INTERVIEW_FRAME`, about 55 degrees, looking down about 12):
   the hands' line is above the words panel, so Enzo's lighter on the baize and Nico's rubbed fingertips show. The report gives
   `distance_was_cm`, `lens_deg` and `looks_down_deg`. Photograph Enzo with a two-line answer first: his lighter has the least room. If the panel's top sits higher than 58% down with two lines, set `panel_top` to what it is. Check in the built game: each tell in the interview view above the panel (with a
   two-line answer), every head whole, nothing between camera and face, and the face still reading at that size.
10. The rig is fastened to the Body at play, in the driver's BeginPlay (`bpc_suspect_body.dsl`). The attach
   `build_body_rig.py` makes in the editor does not survive into play: without the driver's attach every body is drawn at
   the world's origin.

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
