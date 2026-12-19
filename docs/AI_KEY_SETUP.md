# AI key setup: the first-launch prompt and the Settings screen

Decision D11 (Jacob, 2026-12-19): the suspects speak through an AI service the player already pays for. The player pastes their own key for Claude, OpenAI or Grok, once, before the first game or later in Settings. Nocturne runs no server and pays for nothing.

This page is the spec for those two screens, the words on them, where the key is kept, and what a play-through costs the player. The logic behind the screens is built and tested (`tools/suspect_brain/player_ai.py`, `providers/`, `keystore.py`). The screens themselves are Unreal work for M4 and are not built.

**Not yet proven:** no real key has been used. Every service was tested against a stand-in on this PC that speaks its format. Section 8 lists what the first live run must confirm.

## 1. When the player sees it

- **First launch.** After the title card, before New Game can start, if no key is saved. One panel, described in section 2.
- **Settings > AI service.** The same panel, reachable from the main menu and the pause menu at any time. It is the only AI setting. One level deep (STYLE.md section 9).
- **During an interview**, only if the service fails. A small card over the interview with a title, one sentence and one button (section 4). The typed question stays in the box.

The player is never asked for an account, an email or a payment by Nocturne.

## 2. The panel

Ivory card on the dark title background, the UI grotesque, one red accent on the primary button (STYLE.md). Top to bottom:

1. **Heading:** "Who gives the suspects their voices?"
2. **One line under it:** "Lucia, Nico and Enzo answer through an AI service. Use your own key for one of these. It stays on this PC."
3. **Three large choices, side by side:** Claude, OpenAI, Grok. Each shows the name, the maker in small type, and "about $X per play-through" for its selected model (from section 6). A choice with a saved key shows a small tick and the key's last four characters ("····cdef"). One is selected at a time.
4. **Key box.** Label: "Your [service] key". Placeholder: the start of a real key ("sk-ant-…", "sk-…", "xai-…"). The text is masked as dots once pasted, with a show/hide eye. Under it, a link: "Where do I get a key?" which opens the service's key page in the player's browser.
5. **Model, two radio buttons:** "Best acting" (selected by default) and "Faster and cheaper". Each shows its own cost. The model names sit in small type under the buttons for the curious.
6. **Buttons:** "Test connection" and the primary "Save and begin" (first launch) or "Save" (Settings). Save runs the test first and only saves a key that passed.
7. **Small print, one line:** "Your key is stored in Windows Credential Manager on this PC and is sent only to [service]. Tip: make a key just for Nocturne and set a monthly limit on their site."
8. **Settings only:** "Remove this key", and at the bottom, set apart, "Run the AI on this PC instead (advanced)", the optional on-device fallback.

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
- There is no "skip". Without a key or the on-device fallback the suspects cannot speak, so New Game stays disabled, with the line "Add a key to begin."

## 3. Where the key is kept

- **Windows Credential Manager**, as "Nocturne AI key (claude)", "(openai)" or "(grok)". Windows encrypts it for the signed-in Windows user. Another user of the PC, or someone who copies the game folder or a save file, cannot read it. The player can see and delete it under Control Panel > Credential Manager > Windows Credentials.
- **Which service and model** (not secret) are in `%APPDATA%\Nocturne\ai_settings.json`.
- **Sent only to the chosen service**, over HTTPS, straight from the player's PC. A Claude key goes to Anthropic's own address even if the PC's environment names another.
- **Honest limit:** other programs running as the same Windows user can ask Windows for the key, as with any saved password. Hence the tip to use a key made for the game with a spending limit.
- The small helper that holds the game's conversation logic listens on this PC only, never returns a key in any reply, and refuses requests that come from a web page.

## 4. When the service fails

Every failure becomes one of eleven cards. "[service]" is the chosen service's name.

| Title | Sentence | Button | Does the suspect still answer? |
|---|---|---|---|
| No AI key yet | The suspects need an AI key to speak. Add one in Settings. | Open Settings | No. The turn is taken back. |
| That key was not accepted | [service] did not accept the key. Check it was pasted whole, or make a new one. | Open Settings | No. The turn is taken back. |
| The AI account is out of credit | Your [service] account has no credit left. Add credit on their site, then try again. | Try again | No. The turn is taken back. |
| This key cannot be used here | [service] will not let this key use the chosen model. Try the other model, or check the account. | Open Settings | No. The turn is taken back. |
| That AI model is not available | [service] no longer offers the chosen model to this key. Pick another model in Settings. | Open Settings | No. The turn is taken back. |
| No connection | Nocturne could not reach [service]. Check the internet connection and try again. | Try again | No. The turn is taken back. |
| One moment | [service] is asking us to slow down. Wait a few seconds and ask again. | Try again | Yes. The suspect stalls with a written line. |
| The AI service is busy | [service] is having trouble right now. Ask again in a moment. | Try again | Yes. The suspect stalls with a written line. |
| No answer in time | [service] took too long to answer. Ask again. | Try again | Yes. The suspect stalls with a written line. |
| The line was declined | [service] declined to write that answer. Try putting the question another way. | Try again | Yes. The suspect stalls with a written line. |
| Something went wrong | [service] rejected the request. This is a fault in the game, not in your key. | Try again | Yes. The suspect stalls with a written line. |

- **Turn taken back** (the "No" rows): nothing is spoken, nothing is added to the notebook, no secret cracks, and the suspect's composure is unchanged. Once fixed, the same question works as if it had never failed.
- **Covered in character** (the "Yes" rows): the suspect says one of their written deflections, as for any model hiccup, and the card is a small notice that fades. If the question had cracked a secret, the written admission from CASE.md is spoken and the notebook still updates.
- A brief "slow down" from the service (two seconds or less) is waited out once, silently, before the first word. Nothing is ever retried after a suspect has started speaking.
- "The AI account is out of credit" also links to the service's billing page.

## 5. Shortest wait before the first word

- Every service streams, and each sentence is spoken as soon as it is complete and checked.
- The suspect's first reaction (a look, a breath) is decided by rule and sent before the service is called.
- Thinking is set as low as each model allows, and off where the model accepts that.
- The long, unchanging part of the prompt (about 1,706 tokens) is served from each service's cache from the second turn on, which is both quicker and far cheaper.
- "Test connection" shows the measured first-word time, so a player can compare the two models on their own connection.

The M4 target is 1.2 s to the first audible word. No real timing exists yet.

## 6. Models and what a play-through costs the player

Two choices per service. Prices are US dollars per million tokens, read from each service's own pricing page on 2026-12-19.

| Service | Choice | Model | Name sent to the service | Input | Cached input | Output |
|---|---|---|---|---|---|---|
| Claude (Anthropic) | Best acting | Claude Opus 5.5 | `claude-opus-5-5` | $4.00 | $0.20 | $20.00 |
| Claude (Anthropic) | Faster and cheaper | Claude Haiku 5.5 | `claude-haiku-5-5` | $0.10 | $0.01 | $0.50 |
| OpenAI (OpenAI) | Best acting | GPT-6.2 Sol | `gpt-6.2-sol` | $2.00 | $0.10 | $10.00 |
| OpenAI (OpenAI) | Faster and cheaper | GPT-6 Luna | `gpt-6-luna` | $0.10 | $0.01 | $0.50 |
| Grok (xAI) | Best acting | Grok 4.7 | `grok-4.7` | $2.00 | $0.50 | $6.00 |
| Grok (xAI) | Faster and cheaper | Grok 4.20 (quick) | `grok-4.20-0309-non-reasoning` | $1.25 | $0.20 | $2.50 |

**Estimated cost of one play-through** (the brain only; the voice is separate and not part of this change):

| Service | Model | Typical (150 exchanges) | Heavy (400 exchanges) | Typical if the cache never helps |
|---|---|---|---|---|
| Claude | Claude Opus 5.5 (best) | $1.50 | $4.13 | $3.03 |
| Claude | Claude Haiku 5.5 (fast) | $0.03 | $0.08 | $0.06 |
| OpenAI | GPT-6.2 Sol (best) | $0.75 | $2.06 | $1.52 |
| OpenAI | GPT-6 Luna (fast) | $0.03 | $0.08 | $0.06 |
| Grok | Grok 4.7 (best) | $0.72 | $2.02 | $1.37 |
| Grok | Grok 4.20 (quick) (fast) | $0.30 | $0.86 | $0.76 |

How to read it:

- These are estimates from assumptions, not measurements: 150 exchanges for a typical play-through and 400 for a heavy one, split across the three suspects; replies of about 90 tokens; about 150 hidden thinking tokens per reply on the models that think; and the cache helping on 80 percent of turns. The last column is the same play-through if the cache never helps.
- The typical play-through sends about 0.58 million tokens in and gets about 13 thousand tokens of speech back. Almost all the cost is re-reading the prompt each turn, which is why the cache matters so much.
- Read every figure as "about", give or take a third. Regenerate the table with `python -m tools.suspect_brain.cost`; a test fails if this page falls out of date.
- **None of the three gives free credit today.** Claude needs credit bought in advance ($5 minimum). OpenAI's free tier cannot use these models. Grok's free monthly credits ended in 2025. So a free Grok key will not run the game. The cheapest way to play is a few cents on a "Faster and cheaper" model.

**The default is "Best acting"** on every service. Whether the cheap models hold a layered lie well enough to be the default instead is exactly what the interrogation suite measures, and it has not been run on any real model yet.

## 7. How the game talks to it

The Unreal screens call the local helper (`python -m tools.suspect_brain.server`, this PC only):

| Call | Use |
|---|---|
| `GET /ai` | Everything the panel shows: services, models, costs, which has a key (last four characters only), and `ready`. `ready: false` means show the first-launch panel. |
| `POST /ai/test` `{service, key, model}` | Try a typed key without saving. Without `key`, tries the saved one. |
| `POST /ai/save` `{service, key, model}` | Save the key and make the service active. |
| `POST /ai/select` `{service, model}` | Change service or model. `"local"` is the on-device fallback. |
| `POST /ai/forget` `{service}` | Remove a saved key. |
| `POST /turn` | Unchanged. A failure arrives as a `problem` event: `{kind, title, message, action}`. |

Until the screens exist, `python -m tools.suspect_brain.player_ai grok` is a plain-terminal stand-in: paste a key (hidden), it is tested, then saved.

## 8. What the first live run must confirm

Nothing below could be checked without a real key.

1. Each service accepts the request as written. The riskiest guesses: OpenAI and Grok accepting `max_completion_tokens` and the thinking setting on these exact models, and Grok's address (its docs now say `api.grok.com`; the older `api.x.ai` may be the one that works).
2. Grok's "bad key" and "no credit" replies. xAI reports these with unusual status codes, so they are recognised partly by their wording. The other two services are recognised by status and error code only.
3. Windows Credential Manager on a real PC: `python -m tools.suspect_brain.keystore --selftest`.
4. Real first-word times and real token counts per turn, to replace the estimates in section 6.
5. The interrogation suite (`python -m tests.interrogation.run --provider player`) on both models of each service, to choose the default.
6. The three "Where do I get a key?" links open the right page. They were written from memory, not checked.

## 9. Sources (checked 2026-12-19)

- OpenAI: [pricing](https://developers.openai.com/api/docs/pricing), [GPT-6.2 Sol](https://developers.openai.com/api/docs/models/gpt-6.2-sol), [GPT-6 Luna](https://developers.openai.com/api/docs/models/gpt-6-luna)
- xAI: [models and pricing](https://docs.x.ai/developers/models.md), [Grok 4.7 developer guide](https://docs.x.ai/developers/grok-4-7), and for the end of free credits a third-party summary, [aifreeapi.com](https://www.aifreeapi.com/en/posts/xai-grok-api-pricing)
- Anthropic: [pricing](https://platform.claude.com/docs/en/about-claude/pricing)
