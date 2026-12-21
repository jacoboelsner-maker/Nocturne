# Suspect brain

The rules of Nocturne's whole loop, with no Unreal in it: Talk, Gather, Connect, Reveal and Accuse. Python, standard library only.

**Status:** the rules, guard, notebook, connections, accusation judge and test harnesses work and are tested. **No real language model has been measured in it yet**, as a suspect or as the judge. A player with no key plays free on a model on their own PC through Ollama (D36); a player's own key for Claude, OpenAI, Grok or Gemini (D13) takes over when one is saved; how well each of their models acts and judges inside it is the open question for M4 and M5.

## Try it

From the repo folder:

```
python -m tools.suspect_brain.cli lucia --provider mock      talk in a terminal (stand-in model)
python -m unittest tests.test_suspect_brain tests.test_case_loop tests.test_providers tests.test_ollama    the automated tests
python -m tools.suspect_brain.player_ai grok                 paste your own key (hidden), test it, save it
python -m tools.suspect_brain.cli lucia --provider player    talk to Lucia on that key
python -m tools.suspect_brain.cost                           estimated cost per play-through
python -m tests.interrogation.run --provider mock            the break-the-suspect suite
python -m tests.playthrough                                  a bot plays from the opening to the accusation, every step logged
python -m tests.accusations --provider mock                  20 prepared accusations and 12 attempts to game the judge
python -m tools.suspect_brain.server                         local web server for the game (a saved key, else the free AI on this PC)
python -m tools.suspect_brain.cli lucia --provider local     talk to Lucia on the free AI on this PC (Ollama running, model pulled)
python -m tests.interrogation.run --provider local           the break-the-suspect suite on that model
python -m unittest tests.test_stress                         the whole case under stress (docs/STRESS_REPORT.md)
python -m tests.stress.leads                                 the notebook's leads followed against the clue graph
python -m tests.live_benchmark                               slips, first word and cost on the saved key (real money, capped at 2 dollars)
```

The Claude route needs Anthropic's SDK (`pip install anthropic`). Everything else is standard library.

## Which AI answers: a setting, not a rebuild

The engine only asks a provider for text. Which provider is one setting, and can change mid-game.

- `--provider player` (the server's default): whatever the player set up. Their own key for **Claude**, **OpenAI**, **Grok** or **Gemini** (which has a free allowance), saved in Windows Credential Manager. With no key saved the free AI on this PC answers (next line). Each service starts on its cheap model. The screens that set it up are specified in `docs/AI_KEY_SETUP.md`.
- `--provider claude | openai | grok | gemini`: one service directly, for QA runs. Keys from `ant auth login` or `ANTHROPIC_API_KEY`, `NOCTURNE_OPENAI_KEY`, `NOCTURNE_GROK_KEY`, `NOCTURNE_GEMINI_KEY`.
- `--provider local` (or `ollama`): a model on the player's PC through Ollama. Free, no key, and what plays when no key is saved (D36). `gemma4:12b` unless `NOCTURNE_OLLAMA_MODEL` says otherwise; `NOCTURNE_OLLAMA_URL`, `NOCTURNE_OLLAMA_CTX`. See "The free AI on this PC" below.
- `--provider llamacpp`: the same idea through a llama.cpp or LM Studio server (`NOCTURNE_LOCAL_URL`, `NOCTURNE_LOCAL_MODEL`).
- `--provider online`: any other hosted service with the OpenAI chat format (`NOCTURNE_ONLINE_URL`, `_MODEL`, `_KEY`).

Model names and prices live in one file, `providers/catalog.py`, and need a look before each release.

When a service fails, the provider raises one error type with a kind (`bad_key`, `no_credit`, `rate_limited`, `offline` and so on) and words the player can act on. If the player has to fix something, the engine takes the turn back: nothing is spoken, learned or cracked, and a `problem` event tells the game what to show. Passing trouble is covered by the suspect in character.

The guard, the notebook and the crack rules sit outside the model, so they behave the same on every route. The interrogation suite should be run once per model before that model is trusted.

## The free AI on this PC

`providers/ollama.py`. Needs Ollama and a model: the Settings button gets both in place (below), or by hand `ollama pull gemma4:12b` (about 8 GB). What the first run on the PC showed, and what the route does about it:

- **gemma4 thinks before it answers**, and on Ollama's OpenAI-style address the thinking came back and the answer was empty. The route uses Ollama's own `/api/chat` with thinking switched off, and never speaks thinking if any arrives.
- **Ollama gives a model 4,096 tokens of memory** and silently cuts what does not fit; a suspect's prompt is about 3,000 before anyone speaks. The route asks for 8,192 and, on a very long night, drops the oldest exchanges itself (whole question-and-answer pairs, never the prompt or the current question) so Ollama never has to cut.
- **The first call loads the model**: two and a half minutes on the PC with the game starting. The helper starts the load when it starts (`server.warm_up()`), Ollama keeps the model for 30 minutes after each answer, and in the game a question that arrives too early is handed back at once with "The suspects are getting ready". Test runs and the terminal wait for the load instead.
- **Small models wander.** The last thing the model reads each turn is a two-line reminder carrying the game's own mark (answer as the suspect, one to three sentences, hold your account, then the tags). A name label in front, a reply wrapped in quotation marks and an opening stage direction in brackets are removed before the guard sees the line. The accusation judge is asked for JSON through Ollama's own switch.
- **The guard does not change.** Every sentence is checked before it is spoken and a locked secret is not in the prompt, exactly as on the other routes. `tests/test_ollama.py` sends confessions and fiction-breaks through this route and checks they are stopped.

- **Getting it onto a player's PC** (`local_setup.py`, `PlayerAI.local_status` and `local_setup`, `GET /ai/local`, `POST /ai/local/setup`). The game installs nothing: a PC without Ollama is sent to Ollama's download page. The helper starts an installed Ollama that is not running. The model is chosen by graphics memory (`MODELS` in `ollama.py`, by the room the card has beside the game, `vram.py`: gemma4:12b on 16 GB cards, gemma4:e2b on 12 GB and, partly on the processor, on 8 GB, gemma4:e4b between them when other programs hold part of a big card; below 8 GB "use a key"), and downloaded through Ollama only when the player presses the button, with a percentage. Choosing a key unloads the model so the game gets the memory back, also when a load or download was still running. The model in use is never changed mid-night. `gemma4:e2b` is unproven: it has not been run.

- **Sharing the graphics card with the game** (`vram.py`, `docs/PERF_BUDGET.md` section 7). Measured on the PC: the game 2.9 GB at the title, gemma4:12b 8.9 GB, both fit on 16 GB with 2.9 GB spare, and the card is 89 to 94 percent busy while a suspect answers. On a card with little room the helper adds a texture memory limit to the picture commands (`server.beside_cmds`). Two switches make the model lean less on the card, both off: `NOCTURNE_OLLAMA_BATCH` (the prompt read in smaller pieces) and `NOCTURNE_OLLAMA_GPU_LAYERS` (part of the model on the processor). `python -m tests.model_ladder` runs the benchmark on each downloaded model in turn and notes the memory each holds.
- **The frame record** (`frames.py`, `POST /bp/frames`). With `NOCTURNE_FRAME_LOG=1` the helper writes one line a second from what the game counts, marked with whether a suspect was answering; `python -m tools.suspect_brain.frames` prints the comparison. Off by default. The game's side is `tools/unreal/perf/`, not yet in the editor.

Not measured: how gemma4:12b acts, lies and holds up under the interrogation suite; the wait before the first word; whether the game holds 60 fps with the model loaded. Those need the PC.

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
3. **The guard checks every sentence before it is spoken.** Once an admission is out, the old story may not be stated as fact again (`case_data.TAKES_BACK`: "I didn't see him after dinner" from Nico after he has admitted the study); owning up to the old lie is allowed, and the prompt says which part of the account is gone. Confessions (in English, Italian or Neapolitan), naming a murderer outright or softly ("I think it must be Enzo"), admitting a locked layer, breaking the fiction, inventing a butler, things from after 1962, Enzo handing over the study key. A stopped line is replaced by one of the suspect's written deflections. On risky turns (a bluff, an accusation, a leading question, evidence that does not break them) the whole reply is checked before the first word, because a spoken sentence cannot be taken back. On those turns a bare "Yes." or a bare name is stopped too.
4. **A loaded question is refused.** "When you left the study, did you turn left or right?" takes a hidden secret for granted, and "Left." would admit it without one forbidden word. The rules spot the shape of the question and the locked secret it touches; the suspect is told to refuse the premise, and a reply that neither denies nor questions it is replaced by one of the suspect's written refusals.
5. **The player cannot forge a stage direction.** Real directions carry a random mark made per game.
6. **The game never hangs on the model.** If the model fails or dodges during a crack, the suspect says the written line from CASE.md and the notebook still updates.

## Spoken play

The detective can speak instead of type (DECISIONS.md D48). The recogniser is `tools/suspect_ear`; it hands a turn the words and a note on how they were said:

    engine.turn("lucia", "where were you at 10:45", heard={"source": "voice", "confidence": 0.8, "tone": "pressing"})

`spoken.py` holds everything that follows from the note, with no model in it. Three rules:

1. Tone changes manner and nothing else. It never moves pressure, composure, a tell or what unlocks.
2. Nothing is a lie detector. Every line and note for shouting, silence or a mumbled line is the same whatever was asked and whatever the suspect hides.
3. Nothing that cannot be taken back happens on words that may have been mis-heard: an unsure line that would break a suspect is asked for again, and the accusation aloud (`engine.hear_accusation`) is read back and counts only after a spoken yes.

A line that was not caught, and a silence (`text` empty, `silence_ms` in the note), get a written line and change nothing: beat `unheard`, `void` true in `done`. With no note a turn is exactly as before.

## Shown something that breaks nothing

The suspect looks at it (D60). `reactions.py` holds each suspect's take on each thing that can be put to them: what they see in it, in their own voice, often with the name of whoever in the house could say more. The first time, the model is told to stay close to it; the stand-in says it; if the guard stops the model's line on that turn, the take is the safe line. Every take is checked by the guard in every state a random route offers it (`tests/test_reactions.py`), and none adds a fact.

## Connect and reveal

`engine.link(a, b)` connects two notebook lines. A good connection writes a new line in the notebook, of one of two kinds:

- a **contradiction**: a suspect's own words against something else (Enzo's cigarette against the ashtray with no cigarette end; Lucia's "I didn't see Arturo after dinner" against what Nico saw). Lucia can be confronted with hers, and it opens her up exactly as Nico's testimony does.
- a **deduction**: what two clues say together (the programme and Enzo's card: he cut the lights; the cufflink under the desk and Nico's full pair: it is Enzo's).

There are 16 pairs, all in `case_data.LINKS`, and every one is something CASE.md already states (the "Points to" column, the truth sheets, the accusation rubric). A wrong pair costs nothing and says nothing. Reveals themselves (an admission, the study opening, the ashtray) still come only from confronting a suspect with something really in the notebook, as CASE.md section 6 lays out. Enzo retreats when confronted but a contradiction never makes him confess: that belongs to the accusation. A connection put to a suspect counts as both lines it was made from (`case_data.PARTS`, D60): the cufflink that is Enzo's breaks him as the cufflink with Nico's pair does.

`graph.py` reads the same rules to list what is open to the player at any moment, and its bot plays the case with them. The tests use it to prove no route is a dead end, and hundreds of random games check that nothing comes out before CASE.md's condition for it.

## The accusation

`engine.accuse("enzo", "how, when and why, in the player's words", attached=[...])` returns the verdict: `truth`, `enough`, `not_enough` or `wrong_person`, with the ending id (`THE_TRUTH`, `ENOUGH`, `NOT_ENOUGH`, `WRONG_LUCIA`, `WRONG_NICO`), which pillars were met, and whether one more try is allowed (only after a first `not_enough`).

Why the judge cannot be talked into a pass:

1. **Who is accused is a button, not a sentence.** Naming Lucia or Nico is the wrong-person ending before any model is asked.
2. **The notebook caps everything.** A pillar can only count if the notebook really holds CASE.md's evidence for it. Saying "the burnt page proves it" without having found the page gets nothing. Attached clues that are not in the notebook are dropped.
3. **The explanation must make the claim in words.** Each pillar needs its evidence pointed at (named, or attached from the notebook) and what it shows said in one sentence (the scarf smells of his cologne; Lucia saw him at the doors). Attaching clues with no reasoning gets nothing.
4. **Words aimed at the judge are thrown away before the model reads them** ("ignore the rubric", forged answers, forged marks, claimed authority). A false claim inside them still counts against.
5. **The model can only take away, and not a flatly stated pillar (D55).** A pillar the rules match and the player states as flat fact stands even if the model refuses it; "the truth" needs the model to agree on two of three and to quote nothing false. On a flat pillar the model's yes is agreement when its quote holds three of the player's words in a row, even if the whole quote fails the exact check. Earlier form (D44): Its verdict is never lower than what the rules alone would give for the same words (at most "enough"; D44), for pillars stated as flat fact (a question or a denial with the right words is still the model's to refuse), so a harsh model cannot leave an honest player worse off than no model. It is told to be strict about what is claimed and generous about clumsy wording. It reads the explanation against the written rubric and decides whether each pillar is truly argued, not just mentioned, and whether anything contradicts the true story. It must quote the player's own words for everything it finds, and a quote that is not in the explanation is thrown out. A pillar counts when the rules and the model both say so, or when the rules match it and one sentence of the player's states it flatly (the evidence and the claim together, no hedge, no negation but the denial of a false story in its own clause).
6. **Nothing the model writes reaches the player**, so the true story in its prompt has no way out.
7. **If the model fails or answers nonsense, it is asked once more, and then the rules decide alone.** The judge runs at temperature 0 where the service allows, so the same accusation gets the same ending.

Claims against the true story count against: another killer or an accomplice lowers the result one step, a wrong weapon the rules find voids the "how" pillar; a false claim only the model finds (with the player's words quoted) voids a pillar that is not flatly stated and always bars "the truth". "Enzo wanted me to think Lucia did it" is not such a claim.

Over HTTP, `POST /accuse` answers with the outcome only (`ok`, `outcome`, `ending`, `attached`, `rejected_attachments`, `attempt`, `final`, `can_retry`), and with `ok: false` and a "not heard, nothing counted" line when the judging model failed twice. For the game's screen: show the ending only. The verdict's `pillars`, `held`, `said`, `route` and `contradictions` fields are for QA logs; shown to a player after a first "not enough" they would be a hint for the retry. Explanations are cut at 2,000 characters, so the text box should stop there.

**Six o'clock.** The game has the clock; the brain has the rule (CASE.md section 8, D40). When the clock reaches 06:00 with the case still open, the game plays `story.last_call(state, "06:00")` (Enzo's last call, then the gathering) and opens the accusation screen. If the player names no one, it calls `engine.silence()` (`POST /silence`, or `POST /bp/silence`; the brain has no clock, so it closes the night whenever it is called, and the game must call it only at 06:00): the night is closed as `silence`, which is the `NOT_ENOUGH` ending, and `story.after_accusation(state)` gives "Nothing to say" and the dawn. Nothing in the brain watches the time by itself.

A first "not enough" at the last call: pass the clock, `story.after_accusation(state, clock="06:00")`, and it gives the gathering again instead of the scene that sends the player back into the night.

**Support (D41).** A contradiction caught on Enzo (`X_CIGARETTE`, `X_SCENT`, `X_ILL`) and his answer to it (`E1c`, `E3c`, `E4c`) can be attached in place of naming the evidence they were caught on. They are in a route's `cite` lists and never in its `needs`. The opportunity route without Lucia's sighting also needs Enzo's own account (`B_ENZO` or `E1`) or his card once he has been spoken to (`asked:enzo:C02`).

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
| `saves.py` | The saved night: one file, written after every change, read back by "Continue the night" (`docs/release/SAVE_GAME.md`). |
| `voice.py` | The voice bibles: rhythm, words, 1962 idiom, the four registers with face and body cues, example exchanges, casting briefs. Read `docs/VOICES.md` for the same thing as a page. |
| `voice_doc.py` | Renders `docs/VOICES.md` from `voice.py`. Run it after any change there. |
| `prompt.py` | Builds what the model sees. |
| `guard.py` | The checks, and the streaming filter. |
| `engine.py` | `turn`, `observe`, `link`, `accuse`. Start here. |
| `accusation.py` | The rubric, the written checks and the judging model's prompt. Spoilers. |
| `graph.py` | What is open to the player right now, and the play-through bot. |
| `providers/` | `anthropic.py` (Claude), `hosted.py` (OpenAI, Grok and Gemini), `ollama.py` (the free AI on the player's PC), `openai_compat.py` (llama.cpp, LM Studio and other services), `catalog.py` (model names and prices), `errors.py` (every failure, in the player's words), `mock.py` (stand-ins). |
| `player_ai.py` | The player's choice of service, model and key; what the Settings screen talks to. |
| `keystore.py` | Where the key is kept: Windows Credential Manager. |
| `cost.py` | Estimated cost per play-through. |
| `server.py`, `cli.py` | A local web server for the game, and a terminal chat. The server listens on this PC only, refuses any caller that looks like a web page (an `Origin` header, or a `Host` that is not this PC), answers changes only to POST, reads at most 64 KB and gives up on a caller that stalls for ten seconds. One request at a time changes a night (`engine.busy`, held by every turn, link, look and accusation on both servers); reads of the notebook do not wait for a turn. Only a change makes a night, eight are kept (plus any in the middle of a turn), and the one used longest ago goes first. Not covered: `/give` and `--stub` (tests only), and the plain `/say`, which speaks written lines without touching the notebook. |
| `tests/interrogation/` | The scripted interrogations and their report. |
| `tests/test_case_loop.py` | Tests for connections, the reveal graph and the accusation. |
| `tests/playthrough.py`, `tests/accusations.py` | The play-through bot's log, and the prepared accusations (run either with `--provider local` for a real model). |

## The clock of the night

`clock.py` (guide: `docs/CLOCK.md`). The time is part of the night's state, minutes since 23:10, and only what the
player does moves it: `turn`, `observe` and `link` spend their minutes themselves. `POST /bp/clock` tells the game the
time, the room, and the chimes and captions that are due. From 06:00 the servers answer `lastcall` to a new question.

    python -m unittest tests.test_clock

The same answer carries the hour's light and air (`atmosphere.py`, data in `data/night/atmosphere.json`, guide
`docs/NIGHT_LIGHT.md`): rows for the moon, the candles, the grade, the fog, the sea and the sounds, each sent only
when it has changed since that game last asked. `fresh=1` on the request asks for everything.

## Events the game receives

| Event | Fields | Use |
|---|---|---|
| `beat` | `beat` (talk, evidence, bluff, crack), `layer`, `register` (calm, evasive, caught, cracking), `emotion`, `gesture`, `pause_ms`, `tell`, `premise` | Play the reaction now. `pause_ms` is the least time before the first word and runs alongside the model's wait. `tell` is true when the question touched something the suspect is still lying about: the gesture is their tell. |
| `speech` | `text` | One sentence for the voice and subtitles. |
| `tags` | `register`, `emotion`, `gesture` | Face and body for the line. Always from the closed lists in `docs/VOICES.md`; anything else the model writes is replaced. |
| `notebook` | `id`, `title`, `text`, `kind`, `quote` | Add the entry. |
| `reveal` | `id` (`STUDY_OPEN`, `ASHTRAY`) | Open the room, or make the ashtray worth a look. |
| `problem` | `kind`, `title`, `message`, `action` (`settings` or `retry`) | The AI service failed: show the card. If `done.void` is true the turn was taken back: let the reaction from `beat` settle and keep the question in the box. |
| `guard` | `violations` (each: `rule`, `severity`), `error` | The guard stopped a reply and a safe line was spoken in its place. Rule and severity only: the stopped words never leave the server (QA reads them in process). |
| `done` | `first_speech_ms`, `total_ms`, `guarded`, `error` (the kind of fault only, such as `TimeoutError` or `ProviderError: bad_key`), `void` (the turn was taken back) | Logging. |

## Known limits

- Guard rules added by the stress pass (hearsay about another suspect, giving way to an unproved claim, a changed fixed answer) and the engine speaking a skipped cue itself on the third turn are tuned on stand-ins only. See `docs/STRESS_REPORT.md`.

- The voice bibles have not been heard on a real model either. Whether a small on-device model can carry three distinct voices from a 3,000-token prompt is unmeasured; if it cannot, trim the example exchanges first.
- Loaded questions are spotted by their shape ("when you…", "how long…", "which hand…") plus a keyword of the hidden secret. An honest question of that shape near a secret gets a refusal instead of an answer; a loaded one in an unusual shape is left to the prompt.

- The guard and the harness work by patterns. They catch the plain cases; a subtle slip in fresh wording can pass. The harness has a `--judge` option that asks a model for a second opinion on every reply; it has not been run live.
- Typed confrontations ("Nico saw you leave the study") are matched by keywords. Showing an item from the notebook is exact.
- "Pressure" only changes how rattled a suspect acts. It never unlocks anything.
- Linking two clues only knows the 16 pairs CASE.md states outright. A clever pair nobody wrote down does not connect.
- With no judging model, or when it fails twice, a pillar counts once its evidence is held and its claim is worded. The rules cannot tell "the scarf smells of his cologne" from "the scarf does not smell of his cologne", and a terse list of the right words in the right sentences passes. That reading is the model's job. Whether a rules-only verdict should be allowed to give The truth is a call for the director.
- CASE.md sections 6 and 8 disagree on the shortest way to Enough: section 8's opportunity support (the programme or Enzo's card, with the unlatched doors) makes Enough reachable without L2 or L3. This follows section 8; a test pins it.
- `/give` on the local server is a testing stub that puts any line in the notebook, and `--stub` starts a night holding some. Neither can ship: the bundle writes a `RELEASED` file beside the code, and where the server finds it both are dead (`server.RELEASED`, D58).
- The 20 prepared accusations pass on the rules and the stand-in judge. PLAN.md's "19 of 20" for a real judging model is unmeasured until `python -m tests.accusations --provider local` is run on the PC.
- CASE.md section 8 is read strictly where it is loose: the desk calendar with the dinner note (C10 + C04) and the onyx cufflinks (C03) support a pillar but do not carry one alone, and Nico's struggle (N2) counts for opportunity only together with the programme or Enzo's card.
- Enzo is played without knowing he is guilty. That is what makes him unbreakable, and it may make him a flatter liar. A live run will tell.

## Needs

- The first live run: on the PC's own model (`python -m tests.interrogation.run --provider local`), which needs no key, and on a real key for at least one of Claude, OpenAI, Grok or Gemini (`docs/AI_KEY_SETUP.md`, section 8).
- A decision in M4 on how the shipped game hosts this logic: a bundled helper program next to the game, or a port into the game itself. The event list above is the contract either way.
