# AI key setup: the first-launch prompt and the Settings screen

Decision D13 (Jacob, 2026-12-19): the suspects speak through an AI service the player already pays for. The player pastes their own key for Claude, OpenAI, Grok or Gemini, once, before the first game or later in Settings. Nocturne runs no server and pays for nothing. With no key at all the game still plays, on the free AI on the player's own PC (Ollama, decision D36; section 2, "Playing without a key").

This page is the spec for those two screens, the words on them, where the key is kept, and what a play-through costs the player. The logic behind the screens is built and tested (`tools/suspect_brain/player_ai.py`, `providers/`, `keystore.py`). The screens themselves are Unreal work for M4 and are not built.

**Not yet proven:** no real key has been used. Every service was tested against a stand-in on this PC that speaks its format. Section 8 lists what the first live run must confirm.

## 1. When the player sees it

- **First launch.** After the title card, before the first New Game, if no key is saved. One panel, described in section 2. It can be skipped.
- **Settings > AI service.** The same panel, reachable from the main menu and the pause menu at any time. It is the only AI setting. One level deep (STYLE.md section 9).
- **During an interview**, only if the service fails. A small card over the interview with a title, one sentence and one button (section 4). The typed question stays in the box.

The player is never asked for an account, an email or a payment by Nocturne.

## 2. The panel

Ivory card on the dark title background, the UI grotesque, one red accent on the primary button (STYLE.md). Top to bottom:

1. **Heading:** "Who gives the suspects their voices?"
2. **One line under it:** "Lucia, Nico and Enzo answer through an AI service. Use your own key for one of these. It stays on this PC."
3. **Four large choices, side by side:** Claude, OpenAI, Grok, Gemini. Gemini carries a small "Free" tag (see section 6 for what that means and its limits). None is pre-selected. Each shows the name, the maker in small type, and "about $X per play-through" for its selected model (from section 6). A choice with a saved key shows a small tick and the key's last four characters ("····cdef"). One is selected at a time.
4. **Key box.** Label: "Your [service] key". Placeholder: the start of a real key ("sk-ant-…", "sk-…", "xai-…", "AIza…"). The text is masked as dots once pasted, with a show/hide eye. Under it, a link: "Where do I get a key?" which opens the service's key page in the player's browser.
5. **Model, two radio buttons:** "Faster and cheaper" (selected by default, D13) and "Best acting". Each shows its own cost. The model names sit in small type under the buttons for the curious.
6. **Buttons:** "Test connection" and the primary "Save and begin" (first launch) or "Save" (Settings). Save runs the test first and only saves a key that passed.
7. **Small print, one line:** "Your key is stored in Windows Credential Manager on this PC and is sent only to [service]. Tip: make a key just for Nocturne and set a monthly limit on their site."
8. **First launch only:** a quiet text button, "Play without a key". **Settings only:** "Remove this key", and "Use the AI on this PC" as a fifth, plainer choice under the four services.

### Playing without a key

The game works with nothing typed in. If no key is saved, whether the player pressed "Play without a key" or simply never opened Settings, the suspects are voiced by a free AI on the player's own PC (D36). No prompt blocks New Game, no account is needed and nothing is paid.

What that needs, and who does what (D36):

- **Ollama**, a free program that runs AI models on a PC. **The game never installs it.** If it is missing, the panel below sends the player to Ollama's own download page. If it is installed and not running, the game's helper starts it.
- **The suspects' model, downloaded once through Ollama, when the player presses the button.** The game picks it by the room the graphics card has beside the game (`docs/PERF_BUDGET.md` section 7): `gemma4:12b` (8 GB to download) for cards of 16 GB and up, `gemma4:e2b` (4.6 GB) for 12 GB cards and, with part of it on the processor, for 8 GB cards; `gemma4:e4b` (6.6 GB) sits between them for a big card that other programs are using. The two smaller ones have not been run yet and must pass the interrogation suite before release (`python -m tests.model_ladder`). If a card cannot hold a big model that is already on disk, the game moves down to a smaller one. The model in use is never changed in the middle of a night. A model the player already has is used whatever the card. Below 8 GB the panel says plainly that this PC cannot run it and points to a key (Gemini's is free). Only gemma4:12b's memory figure is measured.
- **A minute or two the first time.** The model loads when the game's helper starts, not at the first question, and stays loaded for 30 minutes after each answer. A question asked before it is ready is handed back with "The suspects are getting ready" and can be asked again.
- **When a key is chosen, the model is let go**, so its graphics memory goes back to the game. A load or a download still running is allowed to finish and is then let go as well. With a key in use the panel's button still starts Ollama or the download, but loads nothing.

### The "free AI on this PC" panel

The fifth choice in Settings ("Use the AI on this PC") and what "Play without a key" leads to if anything is missing. One line of state, one button. The game reads `GET /ai/local` (or `/bp/local`) once a second while the panel is open and presses `POST /ai/local/setup` for the button (section 7).

| `state` | The panel says | Button |
|---|---|---|
| `not_installed` | "The free AI needs a free program called Ollama. Install it, then come back here." | "Get Ollama" opens `download_page` in the browser |
| `off` | "Ollama is installed but not running." | "Set up the free AI" (starts it) |
| `no_model` | "One download and the suspects can speak: about [download_gb] GB, once." If `download_failed` is present (the last field of the `/bp/local` line is 1): "The download stopped. Press again and it carries on from where it was." | "Set up the free AI" (starts the download) |
| `pulling` | "Downloading the suspects' voices: [percent] %" with a bar | none |
| `asleep`, `loading` | "Getting ready. This takes a minute or two." | none (`asleep`: "Set up the free AI" loads it now) |
| `ready` | A tick and "Ready. The suspects answer on this PC, free." | none |
| `too_small` | "This PC's graphics card is too small for the free AI. Use a key instead: Gemini's is free." | "Choose a service" |
| `busy` | "Ollama is not answering. Try again in a moment." | "Try again" |

Nothing is downloaded unless the player presses the button. The panel itself is Unreal work and is not built; the calls behind it are built and tested against a stand-in.

When any of this is missing during an interview the player gets one of four cards in section 4, and each also offers a key.

**Not yet proven:** how well this model acts, lies and holds its secrets. The route was built against a stand-in that speaks Ollama's format; the guard, the notebook and the crack rules are the same on every route and are tested, and a locked secret is not in the prompt on any route. The interrogation suite on the real model (`python -m tests.interrogation.run --provider local`) is the PC's job.

- A saved key always takes over from the AI on this PC. Removing the key goes back to it, and the model starts loading again at once.
- If the Gemini free allowance holds up in testing, "Play without a key" should say underneath: "Or play free with a Gemini key."

### What "Test connection" shows

The game asks the service for one word with the typed key, without saving it. It proves the key, the credit, the model and the connection in one step, and costs a small fraction of a cent.

- While waiting: "Calling [service]…" with the buttons disabled.
- Success: a tick and "Connected. First word in 0.6 s." (the measured time).
- Failure: the title and sentence from section 4, in place, in the red accent. Nothing is saved.
- A key pasted under the wrong service is caught before any call: "This looks like a Claude key. Choose Claude above, or paste a Grok key."
- Text that cannot be a key (spaces, line breaks, far too long): "That does not look like a key. Copy it again from the service's site, all in one piece."

### Rules

- Leading and trailing spaces, line breaks and quote marks around a pasted key are removed silently.
- The key is never shown again in full after it is saved, never written to the save game, the settings file or a log, and never appears in any error message.
- Each service keeps its own key, so switching back and forth does not ask again.
- Changing service or model mid-game is allowed. The notebook and everything the suspects have admitted live in the game, not in the service, so nothing is lost.
- The prompt can be skipped, and New Game is never disabled (see "Playing without a key").

## 3. Where the key is kept

- **Windows Credential Manager**, as "Nocturne AI key (claude)", "(openai)", "(grok)" or "(gemini)". Windows encrypts it for the signed-in Windows user. Another user of the PC, or someone who copies the game folder or a save file, cannot read it. The player can see and delete it under Control Panel > Credential Manager > Windows Credentials.
- **Which service and model** (not secret) are in `%APPDATA%\Nocturne\ai_settings.json`.
- **Sent only to the chosen service**, over HTTPS, straight from the player's PC. A Claude key goes to Anthropic's own address even if the PC's environment names another. If a service answers with a redirect to another address, the game refuses to follow it.
- **Honest limit:** other programs running as the same Windows user can ask Windows for the key, as with any saved password. Hence the tip to use a key made for the game with a spending limit.
- The small helper that holds the game's conversation logic listens on this PC only, never returns a key in any reply, and refuses requests that a browser marks as coming from a web page. It does not yet tell the game apart from other programs on the same PC.

## 4. When the service fails

Every failure becomes one of sixteen cards. The four that begin "The free AI" or "The suspects are getting ready" belong to the AI on this PC. "[service]" is the chosen service's name.

| Title | Sentence | Button | Does the suspect still answer? |
|---|---|---|---|
| No AI key yet | No key is saved and the AI on this PC is not running. Add a key in Settings. | Open Settings | No. The turn is taken back. |
| That key was not accepted | [service] did not accept the key. Check it was pasted whole, or make a new one. | Open Settings | No. The turn is taken back. |
| The AI account is out of credit | Your [service] account has no credit left. Add credit on their site, then try again. | Try again | No. The turn is taken back. |
| Today's free allowance is used up | [service]'s free allowance for today is spent. It resets overnight, or use another service. | Open Settings | No. The turn is taken back. |
| This key cannot be used here | [service] will not let this key use the chosen model. Try the other model, or check the account. | Open Settings | No. The turn is taken back. |
| That AI model is not available | [service] no longer offers the chosen model to this key. Pick another model in Settings. | Open Settings | No. The turn is taken back. |
| No connection | Nocturne could not reach [service]. Check the internet connection and try again. | Try again | No. The turn is taken back. |
| The free AI is not running | The free AI on this PC is not running. Choose Set up the free AI in Settings, or add a key there. | Open Settings | No. The turn is taken back. |
| The free AI is not downloaded yet | The suspects' free AI is not downloaded yet. Choose Set up the free AI in Settings, or add a key there. | Open Settings | No. The turn is taken back. |
| This PC cannot run the free AI | The free AI needs more graphics memory than this PC has to spare. Add your own key in Settings to play. | Open Settings | No. The turn is taken back. |
| The suspects are getting ready | The AI on this PC is still downloading or loading. Loading takes a minute or two. Ask again shortly. | Try again | No. The turn is taken back. |
| One moment | [service] is asking us to slow down. Wait a few seconds and ask again. | Try again | Yes. The suspect stalls with a written line. |
| The AI service is busy | [service] is having trouble right now. Ask again in a moment. | Try again | Yes. The suspect stalls with a written line. |
| No answer in time | [service] took too long to answer. Ask again. | Try again | Yes. The suspect stalls with a written line. |
| The line was declined | [service] declined to write that answer. Try putting the question another way. | Try again | Yes. The suspect stalls with a written line. |
| Something went wrong | [service] rejected the request. This is a fault in the game, not in your key. | Try again | Yes. The suspect stalls with a written line. |

- **Turn taken back** (the "No" rows): nothing is spoken, nothing is added to the notebook, no secret cracks, and the suspect's composure is unchanged. Once fixed, the same question works as if it had never failed.
- **Covered in character** (the "Yes" rows): the suspect says one of their written deflections, as for any model hiccup, and the card is a small notice that fades. If the question had cracked a secret, the written admission from CASE.md is spoken and the notebook still updates.
- A brief "slow down" from the service (two seconds or less) is waited out once, silently, before the first word. Nothing is ever retried after a suspect has started speaking.
- "The AI account is out of credit" also links to the service's billing page.
- **The accusation** follows the same rule. If the judging AI cannot be reached until the player fixes something, the accusation is not judged and does not use up one of the player's two attempts.
- When a turn is taken back, the suspect's first reaction has already been sent. The game should let it settle back to neutral.

## 5. Shortest wait before the first word

- Every service streams, and each sentence is spoken as soon as it is complete and checked.
- The suspect's first reaction (a look, a breath) is decided by rule and sent before the service is called.
- Thinking is set as low as each model allows, and off where the model accepts that.
- Not proven: the long, unchanging part of the prompt (about 3,040 tokens) should be served from each service's cache from the second turn on, which would be both quicker and far cheaper. The cost table assumes this works. No service has confirmed it yet.
- "Test connection" shows the measured first-word time, so a player can compare the two models on their own connection.

The M4 target is 1.2 s to the first audible word. No real timing exists yet.

## 6. Models and what a play-through costs the player

Two choices per service. Prices are US dollars per million tokens, read on 2026-12-19 from each service's own pricing page, with two exceptions: the Gemini Flash-Lite name and prices come from third-party trackers, and its cached price is assumed to be a tenth of its input price.

| Service | Choice | Model | Name sent to the service | Input | Cached input | Output |
|---|---|---|---|---|---|---|
| Claude (Anthropic) | Best acting | Claude Opus 5.5 | `claude-opus-5-5` | $4.00 | $0.20 | $20.00 |
| Claude (Anthropic) | Faster and cheaper (default) | Claude Haiku 5.5 | `claude-haiku-5-5` | $0.10 | $0.01 | $0.50 |
| OpenAI (OpenAI) | Best acting | GPT-6.2 Sol | `gpt-6.2-sol` | $2.00 | $0.10 | $10.00 |
| OpenAI (OpenAI) | Faster and cheaper (default) | GPT-6 Luna | `gpt-6-luna` | $0.10 | $0.01 | $0.50 |
| Grok (xAI) | Best acting | Grok 4.7 | `grok-4.7` | $2.00 | $0.50 | $6.00 |
| Grok (xAI) | Faster and cheaper (default) | Grok 4.20 (quick) | `grok-4.20-0309-non-reasoning` | $1.25 | $0.20 | $2.50 |
| Gemini (Google) | Best acting | Gemini 3.5 Flash | `gemini-3.5-flash` | $1.50 | $0.15 | $9.00 |
| Gemini (Google) | Faster and cheaper (default) | Gemini 3.5 Flash-Lite | `gemini-3.5-flash-lite` | $0.30 | $0.03 | $2.50 |

**Estimated cost of one play-through** (the brain only; the voice is separate and not part of this change):

| Service | Model | Typical (150 exchanges) | Heavy (400 exchanges) | Typical if the cache never helps |
|---|---|---|---|---|
| Claude | Claude Opus 5.5 (best) | $1.73 | $4.74 | $3.83 |
| Claude | Claude Haiku 5.5 (fast) | $0.03 | $0.10 | $0.08 |
| OpenAI | GPT-6.2 Sol (best) | $0.86 | $2.37 | $1.92 |
| OpenAI | GPT-6 Luna (fast) | $0.03 | $0.10 | $0.08 |
| Grok | Grok 4.7 (best) | $0.88 | $2.45 | $1.77 |
| Grok | Grok 4.20 (quick) (fast) | $0.38 | $1.07 | $1.01 |
| Gemini | Gemini 3.5 Flash (best) | $0.69 | $1.89 | $1.49 |
| Gemini | Gemini 3.5 Flash-Lite (fast) | $0.11 | $0.30 | $0.27 |

How to read it:

- These are estimates from assumptions, not measurements: 150 exchanges for a typical play-through and 400 for a heavy one, split across the three suspects; replies of about 90 tokens; about 150 hidden thinking tokens per reply on the models that think; and the cache helping on 80 percent of turns. The last column is the same play-through if the cache never helps.
- The typical play-through sends about 0.78 million tokens in and gets about 14 thousand tokens of speech back. Almost all the cost is re-reading the prompt each turn, which is why the cache matters so much.
- Read every figure as "about", give or take a third. Regenerate the table with `python -m tools.suspect_brain.cost`; a test fails if this page falls out of date.
- **Claude, OpenAI and Grok give no free credit today.** Claude needs credit bought in advance ($5 minimum). OpenAI's free tier cannot use these models. Grok's free monthly credits ended in 2025. So a free Grok key will not run the game. Of these three, the cheapest way to play is about 3 cents. Google's Gemini is the exception: see "Is there a free one?" below.

**The default is "Faster and cheaper"** on every service (Jacob, 2026-12-19): nobody should spend a dollar a game without choosing to. Whether those models hold a layered lie well enough is exactly what the interrogation suite measures, and it has not been run on any real model yet. If one fails, that service's default changes in `providers/catalog.py`.

### Is there a free one?

Checked on 2026-12-19, for a play-through of about 150 answers at roughly 3,900 tokens each:

| Service | Free without a card? | Enough for a play-through? | Verdict |
|---|---|---|---|
| Google Gemini (Flash-Lite) | Yes | Yes, as reported: about 15 answers a minute and 500 a day. Google does not publish the figures. | **Works. Added as the fourth service.** |
| Groq | Yes | No. Listed at about 8,000 tokens a minute and 200,000 a day on its free models: two answers a minute, and a third of a play-through a day. | Left out |
| OpenRouter free models | Yes | No. 50 answers a day until the player has bought $10 of credit, then 1,000. | Left out (still usable through `--provider online`) |
| Cerebras | No. Needs a verified payment method for $5 of credit that expires in 30 days. | Yes | Left out |

What "free" means for Gemini, and why it is listed but not pushed:

- Google's terms say the free allowance may not be used for apps offered to people in the EEA, the UK and Switzerland, and describe the service as for developers, "not for consumer use". A player making their own key for a game is a grey area that Google has not blessed.
- On the free allowance Google may read what is typed and use it to improve its products. The panel says so beside the "Free" tag: "Free daily allowance from Google. Google may read what you type. Not offered in Europe or the UK."
- Google's terms also bar apps aimed at under-18s.
- The allowance is unpublished and has been cut before. When the day's allowance runs out the player gets the "Today's free allowance is used up" card and can wait or switch service.
- With billing switched on at Google, the same key simply pays: about 11 cents a play-through.

## 7. How the game talks to it

The Unreal screens call the local helper (`python -m tools.suspect_brain.server`, this PC only):

| Call | Use |
|---|---|
| `GET /ai` | Everything the panel shows: services, models, costs, free allowances, which has a key (last four characters only), `ready` and `using`. The Blueprint form (`GET /bp/ai`, first row of `GET /bp/services`) is `ready<t>1 or 0<t>service<t>using<t>local state`: with no key it reads 1 when the free AI on this PC has its model on disk (loaded, loading or asleep), so the first-launch key panel shows only on a PC with no free AI; the fifth field gives its state (`ready`, `loading`, `asleep`, `no_model`, `off`, `not_installed`, `too_small`) so the title can say "getting ready" instead of "no key". `ready: false` means show the first-launch panel once. `using` is what will answer right now: a service, or `local` when there is no key. |
| `POST /ai/test` `{service, key, model}` | Try a typed key without saving. Without `key`, tries the saved one. |
| `POST /ai/save` `{service, key, model}` | Save the key and make the service active. |
| `POST /ai/select` `{service, model}` | Change service or model. `"local"` is the free AI on this PC. |
| `GET /ai/local` | The free AI on this PC: `{using, state, model, percent, download_gb, vram_gb, download_page}`. `using` is true when it is what will answer. The states are in section 2, "The free AI on this PC panel". For Blueprints, `GET /bp/local` gives one line: `local<t>using<t>state<t>model<t>percent<t>download_gb<t>download_page<t>download stopped 0 or 1`. |
| `POST /ai/local/setup` | The panel's button: starts an installed Ollama, or the model's download, or the load, whichever is next, and answers like `GET /ai/local`. Safe to press again. `POST /bp/local/setup` for Blueprints. |
| `POST /ai/forget` `{service}` | Remove a saved key. |
| `POST /turn` | Unchanged. A failure arrives as a `problem` event: `{kind, title, message, action}`. |

Until the screens exist, `python -m tools.suspect_brain.player_ai grok` is a plain-terminal stand-in: paste a key (hidden), it is tested, then saved.

## 8. What the first live run must confirm

Also a need for the M4 checkpoint: the Claude route uses Anthropic's official SDK, which is not part of Python's standard library, so it has to be bundled with the game's helper. Without it, choosing Claude gives the "Something went wrong" card. (Done for the released game by decision D20: the SDK ships in the game's `Helper` folder, `docs/release/HELPER_BUNDLE.md`.)

Nothing below could be checked without a real key.

1. Each service accepts the request as written. The riskiest guesses: OpenAI, Grok and Gemini accepting `max_completion_tokens` and the thinking setting on these exact models, the Gemini model name (`gemini-3.5-flash-lite` is reported free by two trackers; Google's own page confirms `gemini-3.1-flash-lite`), and Grok's address (its docs now say `api.grok.com`; the older `api.x.ai` may be the one that works).
2. Grok's "bad key" and "no credit" replies. xAI reports these with unusual status codes, so they are recognised partly by their wording. The other two services are recognised by status and error code only.
3. Windows Credential Manager on a real PC: `python -m tools.suspect_brain.keystore --selftest`.
4. Real first-word times and real token counts per turn, to replace the estimates in section 6.
5. Prompt caching really happens on each service (the token counts each reply reports will show it).
6. The interrogation suite (`python -m tests.interrogation.run --provider player`) on both models of each service, to confirm the cheap defaults hold character.
7. The four "Where do I get a key?" links open the right page. They were written from memory, not checked.
8. Gemini's real free limits, read from the player's own Google AI Studio page, and whether 15 answers a minute is ever felt in an interview.

## 9. Sources (checked 2026-12-19)

- OpenAI: [pricing](https://developers.openai.com/api/docs/pricing), [GPT-6.2 Sol](https://developers.openai.com/api/docs/models/gpt-6.2-sol), [GPT-6 Luna](https://developers.openai.com/api/docs/models/gpt-6-luna)
- xAI: [models and pricing](https://docs.x.ai/developers/models.md), [Grok 4.7 developer guide](https://docs.x.ai/developers/grok-4-7), and for the end of free credits a third-party summary, [aifreeapi.com](https://www.aifreeapi.com/en/posts/xai-grok-api-pricing)
- Anthropic: [pricing](https://platform.claude.com/docs/en/about-claude/pricing)
- Google: [pricing and free tier](https://ai.google.dev/gemini-api/docs/pricing), [terms](https://ai.google.dev/gemini-api/terms), [rate limits](https://ai.google.dev/gemini-api/docs/rate-limits); reported free limits from [aifreeapi.com](https://www.aifreeapi.com/en/posts/google-gemini-api-free-tier)
- Free tiers that fell short: [Groq](https://benchlm.ai/free-tier/groq), [OpenRouter limits](https://openrouter.ai/docs/api/reference/limits.md), [Cerebras limits](https://inference-docs.cerebras.ai/support/rate-limits.md)
