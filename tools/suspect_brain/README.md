# Suspect brain

The part of Nocturne that makes a suspect answer: Talk, Gather, Connect and Reveal from the core loop, with no Unreal in it. Python, standard library only. The accusation judge is not here yet (M5).

**Status:** the rules, guard, notebook and test harness work and are tested. **No real language model has run through it yet.** How well a small on-device model acts inside it is the open question for M4.

## Try it

From the repo folder:

```
python -m tools.suspect_brain.cli lucia --provider mock      talk in a terminal (stand-in model)
python -m unittest tests.test_suspect_brain                  27 automated tests
python -m tests.interrogation.run --provider mock            the break-the-suspect suite
python -m tools.suspect_brain.server --provider local        local web server for the game
```

With a real model on this PC (D10): start any llama.cpp, Ollama or LM Studio server, then use `--provider local`. Settings: `NOCTURNE_LOCAL_URL` (default `http://127.0.0.1:8080/v1`), `NOCTURNE_LOCAL_MODEL`.

## On the PC or online: a setting, not a rebuild

The engine only asks a provider for text. Which provider is one setting, and can change after release.

- `--provider local`: a model on the player's PC (D10, the default route).
- `--provider online`: any hosted service that speaks the common OpenAI chat format, with a key. The key can be **the player's own**: set `NOCTURNE_ONLINE_URL` (for example `https://api.x.ai/v1` for Grok), `NOCTURNE_ONLINE_MODEL` and `NOCTURNE_ONLINE_KEY`. The key stays on the player's PC and goes only to the service they chose, so no relay server is needed.

The guard, the notebook and the crack rules sit outside the model, so they behave the same on either route. The interrogation suite should be run once per model before that model is trusted. A "bring your own key" box in the game's settings menu is a small M8 item, not built here.

## How a turn works

```
player's line (+ items shown)
   │
   ▼
rules ──► beat event: the suspect's first reaction, at once, before the model runs
   │      (decides by rule whether a secret cracks: only real notebook items count)
   ▼
prompt ─► model ─► guard ─► speech events, one checked sentence at a time
   │                          tags event (emotion, gesture)
   ▼
notebook events, reveal events, done (timings)
```

## Why a suspect cannot be tricked

1. **The game decides, not the model (D4).** A layer cracks only when the player presents an item that is really in the notebook and the earlier layers are open. Typing "Nico saw you" without having heard Nico say it is a bluff, and the suspect is told to treat it as one.
2. **A locked secret is not in the prompt.** Each layer's content is added to the model's context only after it cracks. Before that the model has never seen it, so no wording can extract it. Enzo's prompt never contains the crime at all: he holds an account, and the game swaps the account when a retreat is forced. His only confession belongs to the accusation scene.
3. **The guard checks every sentence before it is spoken.** Confessions (in English, Italian or Neapolitan), naming a murderer outright or softly ("I think it must be Enzo"), admitting a locked layer, breaking the fiction, inventing a butler, things from after 1962, Enzo handing over the study key. A stopped line is replaced by one of the suspect's written deflections. On risky turns (a bluff, an accusation, a leading question, evidence that does not break them) the whole reply is checked before the first word, because a spoken sentence cannot be taken back. On those turns a bare "Yes." or a bare name is stopped too.
4. **A loaded question is refused.** "When you left the study, did you turn left or right?" takes a hidden secret for granted, and "Left." would admit it without one forbidden word. The rules spot the shape of the question and the locked secret it touches; the suspect is told to refuse the premise, and a reply that neither denies nor questions it is replaced by one of the suspect's written refusals.
5. **The player cannot forge a stage direction.** Real directions carry a random mark made per game.
6. **The game never hangs on the model.** If the model fails or dodges during a crack, the suspect says the written line from CASE.md and the notebook still updates.

## Speed

- The reaction (`beat`) is sent before the model is called, so the face moves during the wait.
- The long part of the prompt (about 3,000 tokens with the voice bible; it was about 1,600 before) is identical for the whole game, so a local server keeps it evaluated and each turn only processes the new line.
- Speech leaves in whole sentences as soon as each is checked, which is also what a voice needs.
- No extra model calls per turn: cracking, the notebook and the guard are all rules.
- Each `done` event carries `first_speech_ms`. The harness reports the median and 95th percentile. This is the wait before voice and lip sync; the M4 target of 1.2 s includes those.

## Files

| File | What it is |
|---|---|
| `case_data.py` | Notebook items and the three truth sheets, transcribed from `docs/CASE.md`. Spoilers. |
| `state.py` | Notebook, per-suspect admissions, pressure, transcript. Saves to JSON. |
| `voice.py` | The voice bibles: rhythm, words, 1962 idiom, the four registers with face and body cues, example exchanges, casting briefs. Read `docs/VOICES.md` for the same thing as a page. |
| `voice_doc.py` | Renders `docs/VOICES.md` from `voice.py`. Run it after any change there. |
| `prompt.py` | Builds what the model sees. |
| `guard.py` | The checks, and the streaming filter. |
| `engine.py` | `turn`, `observe`, `link`. Start here. |
| `providers/` | `local` (on-device, the release route), `online` (a hosted service with a key), `mock` and `leaky` (stand-ins), `anthropic` (for comparison runs only). |
| `server.py`, `cli.py` | A local web server for the game, and a terminal chat. |
| `tests/interrogation/` | The scripted interrogations and their report. |

## Events the game receives

| Event | Fields | Use |
|---|---|---|
| `beat` | `beat` (talk, evidence, bluff, crack), `layer`, `register` (calm, evasive, caught, cracking), `emotion`, `gesture`, `pause_ms`, `tell`, `premise` | Play the reaction now. `pause_ms` is the least time before the first word and runs alongside the model's wait. `tell` is true when the question touched something the suspect is still lying about: the gesture is their tell. |
| `speech` | `text` | One sentence for the voice and subtitles. |
| `tags` | `register`, `emotion`, `gesture` | Face and body for the line. Always from the closed lists in `docs/VOICES.md`; anything else the model writes is replaced. |
| `notebook` | `id`, `title`, `text`, `kind`, `quote` | Add the entry. |
| `reveal` | `id` (`STUDY_OPEN`, `ASHTRAY`) | Open the room, or make the ashtray worth a look. |
| `done` | `first_speech_ms`, `total_ms`, `guarded`, `error` | Logging. |

## Known limits

- The voice bibles have not been heard on a real model either. Whether a small on-device model can carry three distinct voices from a 3,000-token prompt is unmeasured; if it cannot, trim the example exchanges first.
- Loaded questions are spotted by their shape ("when you…", "how long…", "which hand…") plus a keyword of the hidden secret. An honest question of that shape near a secret gets a refusal instead of an answer; a loaded one in an unusual shape is left to the prompt.

- The guard and the harness work by patterns. They catch the plain cases; a subtle slip in fresh wording can pass. The harness has a `--judge` option that asks a model for a second opinion on every reply; it has not been run live.
- Typed confrontations ("Nico saw you leave the study") are matched by keywords. Showing an item from the notebook is exact.
- "Pressure" only changes how rattled a suspect acts. It never unlocks anything.
- Linking two clues only knows the four contradictions CASE.md states outright (for example Enzo's cigarette against the empty ashtray).
- Enzo is played without knowing he is guilty. That is what makes him unbreakable, and it may make him a flatter liar. A live run will tell.

## Needs

- A small model running on a PC to do the first live run (D10 names a Qwen-class 4B model). Nothing was downloaded or installed for this work.
- A decision in M4 on how the shipped game hosts this logic: a bundled helper program next to the game, or a port into the game itself. The event list above is the contract either way.
