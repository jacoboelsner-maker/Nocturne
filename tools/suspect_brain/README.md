# Suspect brain

The part of Nocturne that makes a suspect answer: Talk, Gather, Connect and Reveal from the core loop, with no Unreal in it. Python, standard library only. The accusation judge is not here yet (M5).

**Status:** the rules, guard, notebook and test harness work and are tested. **No real language model has run through it yet.** The default way to play is the player's own key for Claude, OpenAI or Grok (D11); how well each of their models acts inside it is the open question for M4.

## Try it

From the repo folder:

```
python -m tools.suspect_brain.cli lucia --provider mock      talk in a terminal (stand-in model)
python -m unittest tests.test_suspect_brain tests.test_providers    76 automated tests
python -m tools.suspect_brain.player_ai grok                 paste your own key (hidden), test it, save it
python -m tools.suspect_brain.cli lucia --provider player    talk to Lucia on that key
python -m tools.suspect_brain.cost                           estimated cost per play-through
python -m tests.interrogation.run --provider mock            the break-the-suspect suite
python -m tools.suspect_brain.server                         local web server for the game (uses the saved key)
```

The Claude route needs Anthropic's SDK (`pip install anthropic`). Everything else is standard library.

## Which AI answers: a setting, not a rebuild

The engine only asks a provider for text. Which provider is one setting, and can change mid-game.

- `--provider player` (the server's default): whatever the player set up. Their own key for **Claude**, **OpenAI** or **Grok**, saved in Windows Credential Manager, or the on-device fallback. The screens that set it up are specified in `docs/AI_KEY_SETUP.md`.
- `--provider claude | openai | grok`: one service directly, for QA runs. Keys from `ant auth login` or `ANTHROPIC_API_KEY`, `NOCTURNE_OPENAI_KEY`, `NOCTURNE_GROK_KEY`.
- `--provider local`: a model on the player's PC through any llama.cpp, Ollama or LM Studio server (`NOCTURNE_LOCAL_URL`, `NOCTURNE_LOCAL_MODEL`). The optional fallback.
- `--provider online`: any other hosted service with the OpenAI chat format (`NOCTURNE_ONLINE_URL`, `_MODEL`, `_KEY`).

Model names and prices live in one file, `providers/catalog.py`, and need a look before each release.

When a service fails, the provider raises one error type with a kind (`bad_key`, `no_credit`, `rate_limited`, `offline` and so on) and words the player can act on. If the player has to fix something, the engine takes the turn back: nothing is spoken, learned or cracked, and a `problem` event tells the game what to show. Passing trouble is covered by the suspect in character.

The guard, the notebook and the crack rules sit outside the model, so they behave the same on every route. The interrogation suite should be run once per model before that model is trusted.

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
3. **The guard checks every sentence before it is spoken.** Confessions, naming the murderer, admitting a locked layer, breaking the fiction, inventing a butler, things from after 1962. A stopped line is replaced by one of the suspect's written deflections. On risky turns (a bluff, an accusation, evidence that does not break them) the whole reply is checked before the first word, because a spoken sentence cannot be taken back.
4. **The player cannot forge a stage direction.** Real directions carry a random mark made per game.
5. **The game never hangs on the model.** If the model fails or dodges during a crack, the suspect says the written line from CASE.md and the notebook still updates.

## Speed

- The reaction (`beat`) is sent before the model is called, so the face moves during the wait.
- The long part of the prompt (about 1,600 tokens) is identical for the whole game, so a local server keeps it evaluated and each turn only processes the new line.
- Speech leaves in whole sentences as soon as each is checked, which is also what a voice needs.
- No extra model calls per turn: cracking, the notebook and the guard are all rules.
- Each `done` event carries `first_speech_ms`. The harness reports the median and 95th percentile. This is the wait before voice and lip sync; the M4 target of 1.2 s includes those.

## Files

| File | What it is |
|---|---|
| `case_data.py` | Notebook items and the three truth sheets, transcribed from `docs/CASE.md`. Spoilers. |
| `state.py` | Notebook, per-suspect admissions, pressure, transcript. Saves to JSON. |
| `prompt.py` | Builds what the model sees. |
| `guard.py` | The checks, and the streaming filter. |
| `engine.py` | `turn`, `observe`, `link`. Start here. |
| `providers/` | `anthropic.py` (Claude), `hosted.py` (OpenAI and Grok), `openai_compat.py` (on-device and other services), `catalog.py` (model names and prices), `errors.py` (every failure, in the player's words), `mock.py` (stand-ins). |
| `player_ai.py` | The player's choice of service, model and key; what the Settings screen talks to. |
| `keystore.py` | Where the key is kept: Windows Credential Manager. |
| `cost.py` | Estimated cost per play-through. |
| `server.py`, `cli.py` | A local web server for the game, and a terminal chat. |
| `tests/interrogation/` | The scripted interrogations and their report. |

## Events the game receives

| Event | Fields | Use |
|---|---|---|
| `beat` | `beat` (talk, evidence, bluff, crack), `layer`, `emotion`, `gesture`, `pause_ms` | Play the reaction now. |
| `speech` | `text` | One sentence for the voice and subtitles. |
| `tags` | `emotion`, `gesture` | Face and body for the line. |
| `notebook` | `id`, `title`, `text`, `kind`, `quote` | Add the entry. |
| `reveal` | `id` (`STUDY_OPEN`, `ASHTRAY`) | Open the room, or make the ashtray worth a look. |
| `problem` | `kind`, `title`, `message`, `action` (`settings` or `retry`) | The AI service failed: show the card. |
| `done` | `first_speech_ms`, `total_ms`, `guarded`, `error`, `void` (the turn was taken back) | Logging. |

## Known limits

- The guard and the harness work by patterns. They catch the plain cases; a subtle slip in fresh wording can pass. The harness has a `--judge` option that asks a model for a second opinion on every reply; it has not been run live.
- Typed confrontations ("Nico saw you leave the study") are matched by keywords. Showing an item from the notebook is exact.
- "Pressure" only changes how rattled a suspect acts. It never unlocks anything.
- Linking two clues only knows the four contradictions CASE.md states outright (for example Enzo's cigarette against the empty ashtray).
- Enzo is played without knowing he is guilty. That is what makes him unbreakable, and it may make him a flatter liar. A live run will tell.

## Needs

- A real key for at least one of Claude, OpenAI or Grok to do the first live run (`docs/AI_KEY_SETUP.md`, section 8). None was used for this work.
- A decision in M4 on how the shipped game hosts this logic: a bundled helper program next to the game, or a port into the game itself. The event list above is the contract either way.
