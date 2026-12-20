# VOICE_PIPELINE.md — the suspects' voice, lip sync and face

How a suspect's written answer becomes a voice, a moving mouth and a living face, with the shortest wait we can manage and no money spent. Decision D21. Code in `tools/suspect_voice/`.

## 1. Where this stands

Built and tested outside Unreal, on 2026-12-20, in a cloud machine:

- A free voice that runs on the player's PC, with a different voice, pace and accent for each suspect.
- Lip sync made from the voice model's own timings.
- Blinks, eyes, brows, head movement, each gesture's face, and a flinch when a suspect is caught.
- A pipeline that speaks a reply one sentence at a time while the model is still writing it.
- A local server the game can use from Blueprints, a terminal player to hear it without Unreal, latency runs and 66 automated tests (62 on stand-ins, 4 more when the voice model is installed).

**Not proven, and nobody should say otherwise:**

- **Nobody has heard a voice.** The voice blends and accent rules in `casting.py` are first guesses. Section 6, step 3 renders them for listening.
- **Nothing has run in Unreal.** No MetaHuman has moved. The two editor scripts and the Blueprint steps in section 6 are unrun.
- **The timings are from a 4-core cloud machine with no game running.** Jacob's PC will differ, in both directions: a faster processor, and a game using it.
- No real language model was used: the latency runs use a stand-in speaking written lines at a set pace.

**Needs from Jacob** (none stops the PC session from starting):

- Listen to the audition clips in the project files, `voices/audition/`, and say for each suspect: the cast voice, the plain one, or neither.
- An answer to proposal P6 in `docs/DECISIONS.md` (an optional online acted voice), after listening.
- Before release, not now: the 340 MB voice download is fetched from GitHub by the PC session under his standing go-ahead, and the espeak-ng licence point in section 9 needs a choice between its two ways out.

## 2. The route, and what was ruled out

**Chosen: an on-device voice (Kokoro-82M), with the lip sync and face worked out in the helper and sent to the game as curves.**

Why this one:

- **Free for us and for players.** No key, no internet, no cost per answer. It keeps "the voice is on the player's PC" from D16, which D13 left standing.
- **Fast enough on a processor.** It leaves the graphics card to the game. Measured: section 8.
- **It tells us when each sound is spoken.** The model reports the length of every speech sound, so the mouth is drawn from the same numbers as the audio. Nothing has to listen to the audio and guess, and the lip sync adds no wait.
- **It needs no C++ and no plugin** (D8). The game side only plays audio files and reads letters out of a string.

What it cannot do: act. It has no whisper, laugh or sob. A register changes the pace, the loudness, the silences and how wide the mouth opens, and the face carries the rest. Proposal P6 is the answer to that if Jacob wants one.

Everything looked at (all checked 2026-12-20; links in section 11):

| Option | Cost | Licence | Works with UE 5.9, Blueprints only | Verdict |
|---|---|---|---|---|
| **Kokoro-82M** on the player's PC | Free | Weights Apache 2.0; trained on permissive audio; `kokoro-onnx` MIT; ONNX Runtime MIT | Yes: it runs in the helper, not in the engine | **Chosen.** 54 stock voices, two of them Italian; voices can be blended; reports sound timings |
| Piper on the player's PC | Free | Engine GPL-3 (the maintained version); each voice has its own licence, several from research data | Yes, same way | Not chosen: the licences are a patchwork and the project calls itself for personal use and research |
| Pocket TTS (Kyutai) | Free | CC BY 4.0 with prohibited-use terms | Yes | Not chosen: no control of pauses, no timings. Worth a second look only if Kokoro sounds wrong |
| Supertonic 3, Chatterbox, Qwen3-TTS, Orpheus, Dia | Free | Mixed (OpenRAIL-M, MIT, Apache 2.0) | Yes | Not chosen: either need a graphics card, or carry use restrictions, or report no timings. Chatterbox and Qwen3-TTS clone voices, which the briefs forbid ("do not imitate or clone any real actress") |
| XTTS-v2, F5-TTS, Fish Audio, IndexTTS | Free to try | Non-commercial | - | **Ruled out:** cannot be sold in a game |
| Google Gemini speech, on the player's own key | Free allowance, then about $6 to $9 per million audio tokens (doubling 1 January 2027) | Google's terms | Yes | **Built, switched off: proposal P6.** It can act. No timings, needs internet |
| xAI Grok speech, on the player's key | $15 per million characters, about 56 cents a play-through | xAI's terms | Yes | Not built: no free allowance, no style control beyond tags |
| OpenAI speech, on the player's key | - | - | - | **Ruled out:** its speech models shut down on 6 January 2027; the replacement is a different, live-conversation service |
| ElevenLabs | Paid | - | - | Not connected, no budget |
| **Epic's audio-driven MetaHuman animation** (in the engine) | Free | Engine | Its live mode takes a microphone or a file. Epic's staff (5.6 to 5.7) say generated speech needs a custom Live Link source in C++, and that in-game use "isn't directly supported yet" | **The upgrade, if 5.9 changed this.** Best quality on paper. `tools/unreal/probe_voice_face.py` lists what 5.9 exposes (section 7) |
| Runtime MetaHuman Lip Sync (Fab) | Paid | - | Lists 5.9 | Ruled out: no buying. The one to buy if Jacob ever wants a ready-made answer |
| MetaHuman Audio to Face Runtime (Fab) | Paid | - | Lists 5.8 | Ruled out: no buying |
| NVIDIA Audio2Face-3D | Free | Plugin MIT, models "NVIDIA Open Model" | Plugin listed for 5.5 and 5.6, as C++ source | Ruled out: no 5.9 build, needs C++ |
| Runtime Audio Importer (Fab) | Listed without a readable price | - | Unknown | Not needed: the engine's own media player opens `.wav` files |

## 3. How a turn flows

```
detective's line
   │
   ▼
rules (tools/suspect_brain) ─► beat ─► FACE REACTS AT ONCE: the flinch, the tell, the look
   │                                    (a few milliseconds; no model has run)
   ▼
model writes its first sentence
   │
   ▼
guard checks the sentence ──► voice makes the opening piece, up to the first comma
   │
   ▼
say #0 ─► say #1 ─► say #2 ...   each with audio + mouth curves, made while the one before plays
   │
   ▼
tags, notebook, reveal, done (timings)
```

Four things keep the wait short:

1. **The face answers first.** The reaction is chosen by rule and sent before the model is called.
2. **Sentence by sentence.** Each sentence is voiced as soon as the guard has passed it.
3. **A short opening piece.** The opening sentence is cut at its first comma, so the first clip is a few words and quick to make. Nothing is made or played before the guard has passed the whole sentence, because a spoken word cannot be taken back.
4. **Never falling behind.** While one clip plays the next is made. If a long sentence would take longer to make than the audio still waiting, it is cut at a comma so the speech keeps flowing. The pipeline learns how fast the machine makes speech as it goes.

There is a further head start that is **built but switched off** (`VoicePipeline.early`): making the opening piece while the model is still writing, on a guess, and throwing it away if the guard changes the line. In the committed run the audio was ready 0.27 s sooner at the median with it (0.22 s at the 95th; the voice's own share fell by 0.17 s); in three earlier runs the gain was between nothing and 0.11 s. So it may well be worth having, but on an opening of under four words its guess disagrees with the guard (which judges such an opening together with the next sentence), so the work is wasted. It is only ever allowed with a voice on this PC, since the guessed words have not passed the guard. Measure it on the game's PC before turning it on.

The written pause before an answer (`pause_ms`, up to 2.5 s when a suspect is cornered) runs alongside all of this and is never added to it.

## 4. What the game receives

The events of `tools/suspect_brain` (its README, "Events the game receives"), with these changes.

**`beat`** gains:

| Field | Meaning |
|---|---|
| `turn` | Id of this turn, for `/talk/poll` |
| `face` | `{suspect, fps, ms, flush, curves}`: the next stretch of face. `flush: true` means drop whatever face is still waiting and play this now |

**`say`** replaces `speech`:

| Field | Meaning |
|---|---|
| `seq` | 0, 1, 2... play in this order |
| `text` | The words, for the subtitle |
| `audio`, `url`, `file` | Clip id; `GET` path on the local server; path of the `.wav` on disk when the server was started with `--audio-dir`. All `null` if the voice failed: show the subtitle for `ms` and carry on |
| `ms` | Length of the clip |
| `gap_ms` | Silence to leave after the clip before this one |
| `not_before_ms` | On `seq` 0 only: do not start sooner than this after the beat (the written pause) |
| `mouth`, `fps` | The lip sync for this clip (below). Starts when the clip starts |
| `rough` | True when the lip sync was estimated from the text (the online voice) |

**`tags`** gains `face` when the model chose a different emotion or gesture from the beat's.

`say` also carries `suspect`, `register`, `synth_ms` (time taken to make the clip), `ready_ms` and `at_ms` (when it was ready, and the earliest it could start, since the question), and `voice_error` (the kind of fault only, no message) when there is no audio.

**`guard`** (the guard stopped a reply) carries only each broken rule's `rule` and `severity`. The stopped words never leave the helper: they stay in its QA log, and `GET /state` on this server leaves that log out.

**`done`** gains `turn`, `first_audio_ms`, `first_audible_ms`, `stall_ms`, `play_end_ms`, `clips`, `speech_ms`, `synth_ms`, `voice_errors`, `early`, `voice`, `voice_down`, and `fault` (the kind of fault only) if the voice side broke (the words then arrive as `say` events with no audio).

Two endpoints differ from the brain's server. `POST /turn` is refused: a turn goes through `/talk`, so only one runs in a game at a time. `POST /say` speaks a line exactly as given and does **not** pass it through the guard: it is for written lines from `data/story` only, never for a model's words.

**The rule for playing clips:** start a clip when it has arrived, the clip before it has ended plus `gap_ms`, and (for `seq` 0) `not_before_ms` has passed since the beat.

### Curves as letters

A track is a string. Every frame is one letter per curve, in a fixed order; `A` is 0.0 and `Y` is 1.0, so `value = (code - 65) / 24`. Thirty frames a second. At time `t` seconds into a track, frame `floor(t * fps)` starts at character `frame * curveCount`. Before the first frame use the first frame; **past the end, hold the last frame**. Never fall back to 0: on a signed curve 0 is hard to one side, so the eyes would snap away. A mouth track always ends at rest, so holding its last frame is a closed mouth. `sample()` in `player.py` is the reference.

**Mouth track, 10 curves, in order** (the `mouth` of a `say`):

| Curve sent | Drive these MetaHuman ARKit curves |
|---|---|
| `jawOpen` | `jawOpen` |
| `mouthClose` | `mouthClose` |
| `mouthFunnel` | `mouthFunnel` |
| `mouthPucker` | `mouthPucker` |
| `mouthStretch` | `mouthStretchLeft`, `mouthStretchRight` |
| `mouthRollLower` | `mouthRollLower` |
| `mouthUpperUp` | `mouthUpperUpLeft`, `mouthUpperUpRight` |
| `mouthLowerDown` | `mouthLowerDownLeft`, `mouthLowerDownRight` |
| `mouthPress` | `mouthPressLeft`, `mouthPressRight` |
| `tongueOut` | `tongueOut` |

**Face track, 16 curves, in order** (the `curves` of a `face`):

| Curve sent | Drive |
|---|---|
| `browInnerUp` | `browInnerUp` |
| `browDown`, `browOuterUp`, `eyeBlink`, `eyeWide`, `eyeSquint`, `cheekSquint`, `noseSneer`, `mouthSmile`, `mouthFrown`, `mouthDimple` | the `...Left` and `...Right` curve of the same name |
| `gazeYaw`, `gazePitch` | Signed: `degrees = (value - 0.5) * 60`. Yaw positive is the suspect's left, pitch positive is up. Drive `eyeLookOutLeft`/`eyeLookInRight` (left), `eyeLookInLeft`/`eyeLookOutRight` (right), `eyeLookUp...`, `eyeLookDown...` with `abs(degrees) / 30`, or feed the MetaHuman's own eye look-at |
| `headYaw`, `headPitch`, `headRoll` | Signed: `degrees = (value - 0.5) * 30`. Add to the head bone, on top of the body animation |

The two tracks never touch the same curve, so the game adds nothing together: mouth curves come from the clip that is playing (all 0 before any clip has played), face curves from the face track. One thing to check by eye in the editor: `mouthClose` on top of a nearly closed jaw may push the lips through each other on some MetaHumans; if it does, scale that curve down in the animation blueprint.

The face track never ends. The game holds about two seconds of it and asks `GET /face` for more before it runs out.

Gestures are also body animations (a hand to an earring, a lighter turned over). The face track plays the face's share of each; the body's share travels beside it as a `body` on the same `beat` and `tags`, and on `GET /face?...&body=1` (`docs/ANIMATION.md`). Seven gestures have no face share at all (`face.BODY_ONLY`).

## 5. The three voices

From the casting briefs in `docs/VOICES.md`. One file holds all of it: `tools/suspect_voice/casting.py`.

| | Lucia | Nico | Enzo |
|---|---|---|---|
| Brief | Warm contralto with smoke in it, Roman | Light quick tenor with gravel, Neapolitan | Dry warm baritone, Milanese |
| Stock voices blended | Italian woman 50%, a warm American 30%, a breathy American 20% | Italian man 60%, an upbeat young American 40% | An older British man 45%, Italian man 30%, a deep American 25% |
| English it starts from | British | American | British |
| Pitch | 4% lower | 3% higher | 7% lower |
| Accent rules on English words | soft r, open a | soft r, open a, "ship" toward "sheep", "this" toward "dis" | soft r only |
| Pace, calm / cornered / cracking | 135 / 110 / 95 words a minute | 175 / 120 / 105 | 125 / 115 / 100 |
| Silence between sentences, calm to cracking | 0.22 s to 0.75 s | 0.12 s to 0.8 s | 0.32 s to 0.9 s |
| How much a flinch shows | about half | all of it | a quarter: "the size of a breath" |

- **Pace is read from the voice bible**, not typed twice. **The table shows the brief's pace, not what comes out.** The voice model slurs below about 62% speed, so the slowest registers are held at that floor and get the rest of their slowness from longer breaths at commas and full stops. Measured on the audition clips, Lucia's calm lines come out near 130 words a minute and her cornered and cracking lines near 120, not 110 and 95.
- **Italian words are spoken with Italian sounds.** `text.py` lists the Italian and Neapolitan of the voice bibles and the names of the case (Lucia, Enzo, Ispettore, Maronna mia...).
- **Accent rules are small on purpose.** The briefs say "never comic". They are the first thing to judge by ear.
- **Clock times** written as `22:45` are said "a quarter to eleven".

## 6. Steps for the session on Jacob's PC

In order. Each step says what proves it.

1. **Install the voice.** In the repo folder: `pip install kokoro-onnx`. Download `kokoro-v1.0.onnx` (310 MB) and `voices-v1.0.bin` (27 MB) from the `model-files-v1.1` release of `github.com/thewh1teagle/kokoro-onnx` into a new folder `voice_models/` in the repo (it is git-ignored). *Proves it:* `python -m unittest tests.test_suspect_voice` runs 66 tests with none skipped.
2. **Hear a suspect without Unreal.** `python -m tools.suspect_voice.server --provider mock` in one window, `python -m tools.suspect_voice.player lucia` in another, and type a question. With a real AI key saved, leave out `--provider mock`. *Proves it:* her voice from the speakers and a "first word heard after ... ms" line.
3. **Audition the voices.** `python -m tools.suspect_voice.audition --out auditions`, then `--seams` for the joins. Listen. Edit `casting.py` (blends, accent rules, pitch) until each suspect sounds like their brief, then run the audition again. A first set rendered in the cloud is in the project files under `voices/audition/` for Jacob. *Proves it:* someone has listened and said so in `docs/PROGRESS.md`.
4. **Measure on this PC.** `python -m tools.suspect_voice.bench --out tests/voice/reports/kokoro-pc`, once with the editor closed and once while the parlor is playing in the editor. If speech stalls with the game running, see section 8, "If it is too slow".
5. **Probe the editor.** Run `tools/unreal/probe_voice_face.py` through the editor's Python and paste the answer into `docs/PROGRESS.md`. Section 7 says what each answer decides.
6. **Enable the engine plugins** the probe reports as off: `HttpBlueprint` and `JsonBlueprintUtilities` (HTTP and JSON nodes), `WmfMedia` (plays `.wav` files). They ship with the engine; no download. Restart the editor.
7. **Make the audio assets.** Run `tools/unreal/setup_voice_face.py`: a media player per suspect and a sound attenuation, under `/Game/Nocturne/Audio/Voice`.
8. **Start the server with the game.** `python -m tools.suspect_voice.server --audio-dir "<project>/Saved/Voice"`. It replaces `python -m tools.suspect_brain.server` and answers what that one did, except that a turn goes through `/talk` (`/turn` is refused) and `/state` leaves out the QA log.
9. **BP_Suspect: the voice.**
   - Add a `MediaSoundComponent` attached to the head bone, with that suspect's `MP_Voice_...` as its media player and `SA_SuspectVoice` as its attenuation.
   - Variables: `Turn` (string), `Next` (int), `Queue` (array of `say` objects), `PlayEnd` (seconds), `BeatTime`, `Mouth` (string), `MouthStart`, `FaceCurves` (string), `FaceStart`.
   - **Ask:** `POST /talk` with the question. On the reply: store `turn` and `next`, set `BeatTime` to now, take the beat's `face` (below), and start a looping timer.
   - **The timer** (every 0.1 s): if the last poll has not answered yet, do nothing (keep a `Polling` flag; two polls in flight would hand the same events over twice). Otherwise `GET /talk/poll?turn=..&since=Next&wait=300`, and on the answer set `Next` to its `next`. For each event: a `say` goes on `Queue`; `notebook`, `reveal`, `problem` go where they already go; `tags` with a `face` replaces the face; when `done` is true stop the timer.
   - **Each tick:** if `Queue` is not empty and now ≥ `PlayEnd + gap_ms` (and, for `seq` 0, now ≥ `BeatTime + not_before_ms`): take the first `say`, show its `text` as the subtitle, `Open File` its `file` on the media player (it plays on open) and set `PlayEnd` to a far-off time so nothing else starts. On the media player's **On Media Opened** event (not at `Open File`: opening takes a few frames, and the lips would lead the sound by that much) set `Mouth` to its `mouth`, `MouthStart` to now, and `PlayEnd` to now + `ms`. If `file` is null, or opening fails, show the subtitle and set `PlayEnd` to now + `ms`.
   - *Reference:* `play()` in `tools/suspect_voice/player.py` follows the same order for the sound. It has no face: `sample()` and `Reader` in the same file are the reference for step 10, and its `--face` switch prints the values.
10. **BP_Suspect: the curves.** Each tick, for the mouth: `frame = floor((now - MouthStart) * 30)`; clamp the frame to the last one in the string (hold the last frame past the end; ten zeros only while `Mouth` is empty), then read ten letters with `Get Substring` and `Get Character As Number`, `(code - 65) / 24` each. The same for the face with sixteen letters and `FaceStart`. When less than half a second of face is left, `GET /face?game=..&suspect=..&ms=2000` (the same `game` as `/talk`, or the face comes from another game's suspect), cut off the letters already played, move `FaceStart` forward by the time they covered, and append the new `curves`, so the string never grows. A `face` on a beat or tags (`flush`) replaces the string instead and sets `FaceStart` to now. Write the 26 values into a `Map` of name to float on the suspect.
11. **The face animation blueprint.** In a copy of the MetaHuman's face animation blueprint, before the node that turns ARKit curves into the face (the probe lists the pose asset): add a `Modify Curve` node, apply mode *Add*, with one pin per ARKit curve named in section 4, each fed from the suspect's map through a short interpolation (`FInterp To`, speed 25) so thirty frames a second look smooth at sixty. Head yaw, pitch and roll go on the head bone in the body animation blueprint with a `Transform (Modify) Bone` node, additive.
12. **Prove it.** PLAN.md M4: a video capture of a 30 second answer with no visible drift between lips and sound; the wait before the first audible word over 50 scripted turns, median under 1.2 s and 95th under 2.0 s (`done.first_audio_ms`, plus the measured time from `Open File` to On Media Opened; `first_audible_ms` also counts the written pause, which is acting); 60 fps held while a suspect speaks; a screenshot of the flinch (frame of a `crack` beat against the frame before). Run `qa-agent`.

## 7. What the probe decides

| The probe says | Then |
|---|---|
| `HttpBlueprint` or `JsonBlueprintUtilities` not installed | The Blueprint cannot call the server. List it as a need; the fallback is a small C++ module, which D8 rules out today |
| `MediaPlayer`, `FileMediaSource` present | Step 9 works as written |
| `WmfMedia` missing | Try the engine's other media plugins for `.wav`; otherwise look for a free 5.9 build of Runtime Audio Importer on Fab |
| `metahuman_realtime` lists Blueprint-callable classes for a Live Link audio source that takes a **file or sound wave at run time** | **The upgrade.** Feed each clip's `.wav` to Epic's own solver for the mouth and keep this pipeline's face track for the rest. Expect a better mouth and a small added wait; measure both before switching |
| Only a microphone source | Stay with this pipeline's mouth curves |
| `arkit_pose_assets` empty | The MetaHumans have no ARKit mapping pose. Drive the `CTRL_expressions_...` curves instead; the mapping from ARKit names is one-to-one for every curve used here |
| `curves` shows the ARKit names missing but `CTRL_expressions_jawOpen` present | The same as the line above |
| `curves` says `unknown` | This editor's Python cannot list curves. It does not mean they are missing: open the face skeleton and look in its Curves panel |

## 8. Latency

Measured on 2026-12-20 with the real voice model, on a 4-core cloud machine with nothing else running, with the settings as shipped (early start off). The suspects' model was a stand-in speaking the voice bible's example lines (18 turns) at three paces. Times are from the detective's line. This is one run; the table is copied from `tests/voice/reports/kokoro/report.md`, which has every turn.

| Suspects' model | Its first sentence is checked (median) | The voice adds (median / 95th) | Audio ready (median / 95th) | Ready within 1.2 s | Turns where speech stalled |
|---|---|---|---|---|---|
| Fast (first word after 0.35 s) | 0.49 s | 0.57 s / 1.29 s | 1.14 s / 1.98 s | 11 of 18 | 0 |
| Ordinary (first word after 0.8 s) | 1.00 s | 0.69 s / 1.36 s | 1.78 s / 2.49 s | 0 of 18 | 0 |
| Slow (first word after 2.3 s) | 2.57 s | 0.59 s / 1.05 s | 3.27 s / 3.89 s | 0 of 18 | 0 |

**The target.** PLAN.md, M4: the median wait before the first audible word under 1.2 s and the 95th under 2.0 s, across 50 scripted turns. Read against "audio ready", the fast-model row is inside both by a hair (1.14 s and 1.98 s), and the ordinary and slow rows are outside both. That is 18 turns on another machine with no game running and a stand-in model, so it neither passes nor fails M4: step 12 of section 6 does that, on the PC.

What this says:

- **On this machine the voice adds between half and seven tenths of a second** to whatever the model takes, and about 1.3 s on a long opening with no comma.
- **The model's speed is the larger half of the wait.** With an ordinary model the first sentence alone takes 1.0 s, so no voice could bring the median under 1.2 s. Jacob's PC should make speech faster than this machine, but that is a guess until step 4 of section 6 is run.
- **The face is not waiting.** The reaction is sent within milliseconds of the question, and where the voice bible writes a pause (0.3 to 2.5 s on cornered answers) the wait is inside the acting.
- **Runs differ.** An earlier run the same night, same code path apart from the early start, gave 1.62 s / 2.24 s at the ordinary pace against 1.78 s / 2.49 s here, and had one stall of 0.18 s at the slow pace where this run had none. Treat differences under about 0.2 s as noise.
- **Cutting the opening sentence at its first comma** took the voice's share from 0.78 to 0.97 s down to 0.50 to 0.56 s in three earlier runs. In this run the gain was smaller: the voice's share was 0.69 s cut against 0.81 s whole, the audio-ready medians were level (1.78 s and 1.76 s), and the cut was ahead at the 95th (2.49 s against 2.72 s).
- **The early start (off)** had the audio ready 0.27 s sooner at the median in this run (1.52 s against 1.78 s) and 0.22 s at the 95th, which is above the noise; three earlier runs showed between nothing and 0.11 s. It stays off for the reason in section 3, and is the first thing to measure on the PC.
- **Speech rarely stalls once begun:** making a second of speech takes about a quarter of a second, so later sentences are ready before they are needed. One stall of 0.18 s was seen in one earlier run.
- A clip of 1 to 4 words takes about 0.37 s to make, 5 to 9 words 0.72 s, 10 to 16 words 1.3 s.

### If it is too slow on the PC

In order of least harm:

1. Turn on `PHRASE_CUT` in `text.py` once the joins have been listened to (`audition --seams`), and try `VoicePipeline.early` (section 3).
2. Give the voice the graphics card: `pip install onnxruntime-directml` makes speech several times faster, at the price of sharing the card with the game. Measure 60 fps before keeping it.
3. Use a faster model on the suspects' side: the wait before the first sentence is the larger half of the total.

## 9. Licences, and what to settle before release

| Part | Licence | What it asks of us |
|---|---|---|
| Kokoro-82M weights | Apache 2.0 | Credit and the licence text with the game |
| `kokoro-onnx` | MIT | Credit and the licence text |
| ONNX Runtime | MIT | Credit and the licence text |
| **espeak-ng** (turns English words into sounds; loaded by `kokoro-onnx`) | **GPL-3** | **To settle.** Shipping it inside the helper program ties the helper to the GPL. Two clean ways out: run espeak-ng as its own small program beside the helper (the usual reading is that this keeps the two separate, with espeak's source offered), or replace it with the Apache-licensed `misaki` word-to-sound package the voice model's author recommends. Neither is done. This is a note for release prep, not legal advice |

- The model's stock voices are synthetic and not copies of real people. The briefs forbid cloning a real actor, and nothing here clones anyone.
- If proposal P6 is accepted, Google's terms apply to the online voice, and services of that kind commonly require telling the player the voice is machine-made. A line in the credits covers it.
- The voice model adds about 340 MB to the download, and ONNX Runtime with its number library about 100 MB more.
- **How the released game carries this.** D20 (pull request 19, merged) ships the helper with its own Python in a folder beside the game. The voice fits that plan: the folder also needs `kokoro-onnx`, ONNX Runtime and the two model files, and the launcher starts `tools.suspect_voice.server` in place of `tools.suspect_brain.server` (it answers everything the other did). That packaging work is not done here.

## 10. Known limits

- The voice cannot act (section 2). "A small laugh", "the exhale is audible before the first word" and "near a whisper" in the voice bibles are not in the sound. The face plays them; a set of recorded breaths and laughs is a possible later addition, and would be a proposal.
- An accent made by swapping sounds is not a native accent. It may be too little or too much. Audition before anyone builds on it.
- The Italian word list is closed. An Italian word the model invents outside it is read as English.
- Lip sync from the online voice (P6) is estimated from the text and will drift on long sentences.
- The face track is generated ahead by up to two seconds, so a face event that is not flagged `flush` shows that much later. Beats and tags are flagged.
- The reactions are the face only. Hands, props and posture need body animations of the same names.
- One voice at a time: two suspects cannot speak over each other. The case never needs it.
- If the voice files are missing the game still plays: every line arrives as a subtitle with no audio, and `GET /voice` says why.
- `text.PHRASE_CUT` and the accent rules are untested by ear. The seam test exists so that somebody can.

## 11. Sources

Read on 2026-12-20.

- Kokoro-82M model card (licence, training data): https://huggingface.co/hexgrad/Kokoro-82M
- kokoro-onnx (package, model files): https://pypi.org/project/kokoro-onnx/
- Piper, maintained version (GPL): https://github.com/OHF-Voice/piper1-gpl/releases
- Local speech models compared, with licences: https://www.yaps.ai/blog/best-local-tts-models
- Epic, audio-driven animation: https://dev.epicgames.com/documentation/en-us/metahuman/audio-driven-animation
- Epic staff on live sources for generated speech in a packaged game: https://forums.unrealengine.com/t/creating-a-new-live-link-source-on-game-start-up-packaged-game/2680349
- MetaHuman 5.7 notes (Blueprint interface for live sources): https://forums.unrealengine.com/t/metahuman-5-7-released/2672724
- Runtime MetaHuman Lip Sync (paid plugin): https://solutions.georgy.dev/runtime-metahuman-lip-sync
- MetaHuman Audio to Face Runtime (paid plugin): https://www.fab.com/listings/7ba4ef64-5026-4c83-b3b1-bd4e1e0e5ff5
- NVIDIA Audio2Face-3D: https://github.com/NVIDIA/Audio2Face-3D
- OpenAI text to speech (shutdown date): https://developers.openai.com/api/docs/guides/text-to-speech
- Google Gemini speech generation: https://ai.google.dev/gemini-api/docs/generate-content/speech-generation
- xAI voice: https://docs.grok.com/developers/model-capabilities/audio/voice
