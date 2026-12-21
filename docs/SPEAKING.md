# Speaking to the suspects

How the detective's own voice reaches a suspect: the microphone, speech to words, tone, the screens, and what is and is not proven. Decision D47. Code: `tools/suspect_ear/`. Written 2026-12-20 by a cloud thread.

**Status in one paragraph.** The helper's side is built and tested: 40 tests on made-up sound with a stand-in recogniser, and the real speech model timed in a cloud machine on 24 machine-spoken questions. **No real microphone and no human voice has been through it. Nothing here has run in Unreal:** the screens and graphs are scripts for the PC session (section 9). The suspects' side of tone (what a raised voice does to Lucia) belongs to another thread, "Rewrite suspects' lines for spoken play", which reads the record in section 4.

## 1. What the player gets

- **Speaking is the default.** When the night begins, a card says "Put on a headset" and asks how the player is listening. On a headset they speak freely. On speakers they hold a key while speaking. Or they type. One spoken line is checked ("Good evening. I have a few questions."), and the card says whether it was heard and what was heard.
- **In an interview** the microphone listens while the interview is open and at no other time (if the game stops asking the helper for six seconds, for instance because it crashed, the helper lets the microphone go by itself). A question ends at a short silence; its words appear under the suspect's line ("You: ..."), and it is asked. Typing always works: click the line and type.
- **On a headset the player can cut in** while a suspect is speaking. The suspect's side is told.
- **Tone travels with the words:** shouting, pressing, quiet, hesitant or calm, judged against the player's own usual voice. It can be switched off.
- **Nothing is recorded.** The sound is turned into words on the player's PC and dropped. Only the words go on to the AI service, as typed words do.

## 2. The parts

```
microphone -> vad.py -> stt/whisper.py -> fix.py -> tone.py -> heard record -> the game -> /bp/turn ... &heard=<id>
 (mic.py)     a question   the words       names     manner      (session.py)
```

| Part | What it does | Why this way |
|---|---|---|
| `mic.py` | Opens the chosen microphone at 16 kHz, one channel, through `sounddevice` | The helper opens the microphone itself. Blueprints cannot hand sound to a web request, and D8 keeps the game to Blueprints |
| `vad.py` | Finds where a question starts and ends, by loudness against the room's own noise | No model, no cost, exact tests. Good for one voice near a headset microphone, which is what the game asks for |
| `stt/whisper.py` | OpenAI's Whisper "base" English model, 8-bit, run by sherpa-onnx **on the processor** | Section 6. The graphics card is full |
| `fix.py` | Drops phantom lines ("Thank you." over a breath), spells the case's names, writes "quarter to eleven" | The rules that decide what a question is about read these words |
| `tone.py` | Pace, loudness, pauses, cutting in | Section 4 |
| `session.py` | The three ways of talking, the check, what the game is told | Section 3 |

## 3. The three ways of talking

Chosen on the check card and in Settings, Speaking.

| Way | How it works | When |
|---|---|---|
| **Speak freely** (default) | The microphone is open through the interview. A question ends after a silence of 0.5, 0.7 or 1.2 s ("Wait before answering": Short, Normal, Long). After 0.24 s of silence the words are already being worked out, so they are ready when the silence is long enough; if the player goes on, that work is thrown away | A headset |
| Speak freely, on speakers | The same, but the microphone is deaf while the suspect speaks and for 0.3 s after, so it does not hear the game. No cutting in | Speakers, by choice |
| **Hold a key to speak** | Only what is said while the key (Space) is down counts | Speakers (the check card chooses this), noisy rooms |
| **Type** | The microphone is never opened | Always available; also what happens by itself when there is no microphone or the recogniser is not installed, with one plain line ("You can type your questions.", or that no microphone was found). The headset card does not open then, and the reason with the command that mends it goes to the helper's console only, never to the screen |

Things it will not do: listen outside an interview; keep any sound; send a line it could not make out (the game shows "Not heard clearly. Say it again, or type it."); hold the microphone for ever in a room louder than expected (a question is cut at 25 s and the room is learned again).

**Saying nothing.** With an open microphone (not hold to talk, where the helper cannot tell a silence from a hand off the key), if the player says nothing for 15 s after an answer, the game is told once (`silence`). What a suspect does with a silence is the other thread's work; the game's graph does not act on it yet.

## 4. Tone, and the record a question carries

Each spoken question gets an id. The game sends it with the question (`&heard=<id>`), and the suspects' side fetches the record with `tools.suspect_ear.take(id)`:

```
{"source": "voice", "confidence": 0.93, "partial": false, "interrupted": true, "heard_chars": 41,
 "tone": "pressing", "loud": "level", "pace": "fast", "halting": false,
 "voice_db": -23.5, "wpm": 204, "pauses": 0, "longest_pause_ms": 0}
```

| Field | Meaning |
|---|---|
| `tone` | One word, the first that fits: **shouting** (6 dB or more above the player's usual level), **pressing** (fast, or cut in), **quiet** (7 dB below), **hesitant** (two pauses, one long pause, or slow), **calm** |
| `interrupted`, `heard_chars` | The player began while the suspect was still speaking; how much of the answer had been voiced, if the game says |
| `partial` | The key was let go mid-word, or the question ran to 25 s |
| `confidence` | **A rough figure.** The recogniser gives no score, so this is the quality of the sound: how far the voice stood above the room, and whether it broke up. Not for fine thresholds |
| `silence_ms` | On a `silence` record only |

Rules that keep it fair:

- **Against the player's own voice.** The usual level starts from the microphone check and follows the night slowly, so one shouted question does not become "usual", and a naturally loud speaker is not shouting all evening. A voice heard once is not judged; pace is not judged for the first three questions, or on a question under five words.
- **Stopping to think is hesitant, not slow.** Pace is counted over the time spent speaking.
- **Manner only.** Tone never decides what a suspect admits: that stays with the notebook and the rules (D4). The other thread's engine enforces it on its side.
- **Off means off.** With "Suspects hear your tone" off, the record carries no tone and no measurements.

## 5. Settings

A sixth tab, **Speaking**, in `tools/suspect_brain/settings.py` (the screen and its graph are generated from it):

| Row | Choices | Default |
|---|---|---|
| Talking to suspects | Speak freely, Hold a key to speak, Type | Speak freely |
| You are listening on | A headset, Speakers | A headset |
| Microphone | Windows default, then each microphone by name | Windows default |
| Wait before answering | Short, Normal, Long | Normal |
| Show what was heard | Off, On | On |
| Suspects hear your tone | Off, On | On |

Plus a "Check the microphone" button, the line saying where the voice goes, and a new key in Controls: **Hold to speak** (Space). The chosen microphone is followed by name, so plugging something in does not move the choice. "Long" is there for anyone who pauses mid-sentence; tone off is there for anyone whose voice the measures would misread.

**When the recogniser is not on the PC (D58).** The helper looks for it, loading nothing, before the Settings screen is drawn and before the saved settings are sent to the game. If it is not there, the tab's line reads "Speaking is not set up on this PC. You can type your questions.", "Talking to suspects" reads "Type" with neither button live, and the game is told `talk_mode type`. The player's own choice stays in the file and holds again once the recogniser is installed. The same holds for the suspects' voices: until a helper has loaded a voice, Subtitles reads "On" and cannot be switched off. Held by `tests/test_no_voice_packages.py`.

## 6. Speed and memory

**The graphics card is not used.** Jacob's card has 16.3 GB; the on-device AI takes about 9 GB and the game stuttered at 14.8 GB used (measured on his PC, 2026-12-20). So the speech model runs on the processor: 160 MB on disk, about 0.35 GB of ordinary memory (measured), and at most four processor threads (half the processor, so the game keeps the rest; `NOCTURNE_EAR_THREADS` overrides).

Measured 2026-12-20 on a cloud machine (Xeon 2.3 GHz, **two** threads, nothing else running), on 24 detective questions spoken by the game's own voice model in six stock voices. Full tables: `tests/ear/reports/`.

| Model | Words ready after (median / 95th) | Words wrong, clean | Words wrong, hiss 12 dB under the voice | On disk |
|---|---|---|---|---|
| Whisper tiny, English | 0.23 s / 0.30 s | 3.8% | 13.1% | 100 MB |
| **Whisper base, English (chosen)** | **0.35 s / 0.49 s** | **2.7%** | **9.3%** | **160 MB** |
| Whisper small, English | 1.33 s / 1.71 s | 2.2% | 2.2% | 360 MB |

End to end, fed in real time through the whole path, the words were ready a median **0.74 s after the last word** on "Normal" (0.78 s at worst), and 0.69 s on "Short". Nearly all of that is the 0.7 s of silence that decides the player has finished; the model's own time hides inside it. Holding a key removes that wait: the words follow the key by the model's time alone.

How to read these numbers:

- **The word errors flatter the model.** The name rules in `fix.py` were written partly from this same set, the speakers are machine voices, and those voices mangle the Italian names themselves ("Lucia" came out as "Usha" from one of them, every time). Before the name rules, base got 8.2% wrong. A person with a headset is an easier voice and a harder test. Only the PC can say.
- **Base over tiny** for the hiss column; **base over small** because small takes a second longer on two threads, which is the whole budget. If Jacob's processor runs small in under half a second, `NOCTURNE_EAR_MODEL=small.en` is worth trying (the installer fetches only base; the tiny and small models must be unpacked by hand from the same release page into `ear_models\`, three files each): it was much the best in noise.
- **The whole wait** before a suspect answers a spoken question is this 0.74 s, then the AI's first sentence, then the voice (docs/VOICE_PIPELINE.md, section 8). The suspect's face reacts as soon as the question is in.

## 7. The routes

Plain text, as for the rest of the game (`tools/suspect_brain/bridge.py`). Every route refuses a web page; opening the microphone needs POST. Full list at the top of `tools/suspect_ear/door.py`.

```
GET  /bp/listen                  ear <way> <chosen> <engine> <mic> <checked> <headset|speakers> <talk key> <problem> <show heard>
POST /bp/listen/open | close     an interview begins | ends
POST /bp/listen/down | up        the talk key
GET  /bp/listen/poll?from=N&speaking=0|1&said=CHARS
                                 next <N2> <off|idle|hearing|working> <level 0..100> <a line to show>
                                 hearing <cut>, heard <id> <text> <tone>, missed <message>, silence <id> <ms>, problem <title> <message>
POST /bp/listen/setup?how=headset|speakers|type
POST /bp/listen/check, GET /bp/listen/check, POST /bp/listen/check/cancel
                                 check <phase> <level> <verdict> <message> <heard> <usable>
POST /bp/settings/set?key=&value=   set a row straight to a choice
```

## 8. The screens

- **WBP_MicCheck** (new): `tools/unreal/ui/layout.py`, `mic_check()`; graph `tools/unreal/ui/graphs/wbp_miccheck.dsl`. Mock-ups: `docs/ui/shots/23-mic-check-how.jpg`, `24-mic-check-say.jpg`. Opens once when the night begins, if the player means to speak and the microphone was never checked on this PC, and from Settings.
- **WBP_Interview**: two new lines, `HeardLine` ("You: ...") and `EarLine` (what the microphone is doing; its words come from the helper). The hint under the box no longer says "Enter to ask".
- **WBP_Settings**: the Speaking tab, generated.
- **BP_Suspect**: `tools/unreal/ui/graphs/bp_suspect_ear.dsl`. A spoken question goes through the same `Ask` as a typed one.

## 9. Steps for the session on Jacob's PC

In order. None has been run.

1. **Install the recogniser:** `.\tools\install_ear.ps1`. It fetches two packages and the speech model (210 MB) into `ear_models\` in the repo, checks the model's fingerprint (the two packages are pinned by version only, not by fingerprint: task EAR-8, before release), and installs nothing into Windows or Unreal. *Proves it:* it ends by listing the microphones Windows offers. If Unreal's Python has no pip, run `python -m ensurepip` with that Python first.
2. **Restart the helper** (`tools\start_brain.ps1`). *Proves it:* `http://127.0.0.1:8765/bp/listen` (from PowerShell, not a browser) starts `ear<t>open<t>open<t>loading`, and `ready` a few seconds later.
3. **Hear it without Unreal:** POST `/bp/listen/check`, say the line, GET `/bp/listen/check` until it says `done`. This is the first time a real microphone and a real voice go through it: note the verdict and what was heard in `docs/PROGRESS.md`.
4. **Measure on this PC:** record a few questions (16 kHz, one channel, .wav, with a .txt of what was said beside each) and run `python -m tools.suspect_ear.bench --wavs <folder> --models whisper-base.en` (add `whisper-tiny.en whisper-small.en` once those are unpacked by hand) with the game running. Keep base unless small is under half a second.
5. **Screens:** `python tools/unreal/ui/layout.py` is already run and committed. In the editor: `build_ui.py` with `ONLY = ['WBP_MicCheck']`; `build_ui.py` with `ONLY = ['WBP_Settings']` and `REPLACE = True` (it has a new tab); `add_interview_ear.py`; `style_ui.py` with `ONLY = ['WBP_Interview']`.
6. **Graphs:** add the two lines named at the top of `bp_suspect_ear.dsl` to `BeginInterview` and `EndInterview`, then `.\tools\unreal\ui\apply_graphs.ps1` (it now remakes six more variables and writes `wbp_miccheck` and `bp_suspect_ear`; `wbp_title`, `wbp_settings` and `bp_detective_ui` changed too).
7. **Play it.** Begin the night: the card. Sit with Lucia and ask aloud. *Proves it:* a screenshot of the card, and one of an interview with "You: ..." under her line.

Least sure in the editor (each is named in its graph file): key events on the suspect while the interview widget has the keyboard; whether the interview widget can take focus at all; `SetRenderScale` for the level bar; `Delay` inside a widget graph.

## 10. Known limits

- **Not heard by a person yet,** in either direction. Everything in section 6 is a machine talking to a machine.
- **English only.** The model is the English one. Other languages need the larger multilingual models and a decision.
- **Italian names are the weak point.** `fix.py` puts right the spellings seen so far and no others. It only corrects words that cannot be English ("Renaldi"), or that follow a first name ("Lucia veil"). A name the model turns into a real English word on its own ("Kosovo" for "Casa Vale", once) gets through.
- **The suspects have no voice in the game yet,** so "the suspect is speaking" means "the answer is awaited or on screen" for now, and cutting in stops nothing. When the voices are wired (VOICE_PIPELINE.md step 9) the poll's `speaking` must mean "a clip is playing" and `hearing 1` must stop it.
- **Open microphone on speakers** depends on the game telling the helper when a suspect speaks. With voices not wired, hold-to-speak is the safe way on speakers, and the check card chooses it.
- **The talk key is Space in the graph.** Settings lets the player change it, but, like every other key, the change does nothing until `BP_Detective.ApplySetting` is filled in (the PC's queue, UI_SPEC.md section 10).
- **Not in the shipped Helper folder yet.** `tools/release/bundle_helper.py` carries this code but not its two packages or the speech model (nor the voice). Until it does, a released game answers "type" and says speech is not set up. Task EAR-6.
- **The accusation is still typed.** A spoken accusation is the other thread's work.

## 11. Licences

| Part | Licence | Asks of us |
|---|---|---|
| Whisper base (English) weights | MIT (OpenAI) | Credit and the licence text |
| sherpa-onnx | Apache 2.0 | Credit and the licence text |
| ONNX Runtime (inside sherpa-onnx) | MIT | Credit and the licence text |
| sounddevice, PortAudio | MIT | Credit and the licence text |
| cffi, pycparser | MIT, BSD 3-Clause | Credit and the licence text |

All are in `docs/CREDITS.md` as "not yet (M8)". Nothing here is GPL. Read from each package's own licence files on 2026-12-20; a note for release prep, not legal advice.
