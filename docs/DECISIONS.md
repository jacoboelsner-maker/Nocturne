# DECISIONS.md

Big choices, newest last. A decision is not reopened unless Jacob asks. Proposals outside the core loop wait here for Jacob's sign-off at a checkpoint.

## Decisions

**D1 — 2026-12-19 — The killer and the true story.** Enzo Rinaldi, the business partner, strangles Arturo with the party game's red scarf during the scripted blackout he himself causes as the game's Assassin, because Arturo was going to expose him at midnight for selling the Nocturne formula to Maison Duvall. Adopted from the first draft CASE.md in the Unreal project folder and deepened in docs/CASE.md. *By: director.*

**D2 — 2026-12-19 — Three rooms for the vertical slice.** Parlor (hub), terrace and lemon walk, study (crime scene). The study opens through its never-locked French doors once Lucia admits leaving by them. Further rooms are M6 proposals only. *By: director.*

**D3 — 2026-12-19 — Date and clock.** Saturday 18 August 1962. Investigation from 23:10 to the police launch at 06:10. Staff are on Capri for the night, so there are no other characters. *By: director.*

**D4 — 2026-12-19 — Crack conditions are game flags, not AI judgement.** The game decides when a suspect's secret layer may be admitted (from evidence presented); the language model only improvises inside the unlocked layers. This is what makes suspects untrickable. *By: director.*

**D5 — 2026-12-19 — Repo layout.** Design, agents and tooling live in `C:\Users\jacob\nocturne`; the Unreal project stays at `Documents\Unreal Projects\Nocturne` for now. When Git and Diversion are set up, the director will propose whether to move the Unreal project under the repo. *By: director.*

**D6 — 2026-12-19 — Working without Git in M1.** Git is not installed, so M1's documents were written without branches or commits. Branch-per-task starts as soon as Jacob installs Git. M1 contained no editor changes. *By: director.*

**D7 — 2026-12-19 — The look: A, Riviera Technicolor.** Chosen by Jacob at the M1 checkpoint ("A is fine"), with the red-accent rule borrowed from B. Jacob's pick also gave the go-ahead for M2. *By: Jacob.*

**D8 — 2026-12-19 — Blueprints only, for now.** Jacob's PC has no C++ build tools and the studio may not install system software, so all gameplay is built in Blueprints, written through the editor's Blueprint tools from script files in `tools/unreal/`. If M4's AI connection needs C++, that goes in a checkpoint as a need. *By: director.*

**D9 — 2026-12-19 — Controls.** Walk with WASD or left stick, look with mouse or right stick, Interact with E, left mouse or gamepad A. No jump, no sprint, no crouch: a detective strolls. In an interview, type and press Enter; Esc leaves. *By: director.*

**D10 — 2026-12-19 — M3 go-ahead and parallel work.** Jacob could not test M2 yet and asked for the team to keep working, so M3 started with M2's key-press check still on his list. The coordinator runs two separate threads on GitHub (AI runtime options; a conversation-engine prototype outside Unreal); their work is pulled from `main` at M4. *By: Jacob (go-ahead), director.*

**D11 — 2026-12-19 — Small world facts settled for M3.** No fire in the parlor (a warm August night with a sirocco); the mantel candles light the hearth. Night insects are crickets, not cicadas, at 23:00. Red stays reserved for the scarf, Lucia's lipstick and the bougainvillea: no red drinks on the trolley (Lucia's drink is described in words only) and the role cards are blue and gold. White balance is set at 5000 K so lamps read amber and the moon reads ultramarine. Colours proposed in docs/M3_ART_PLAN.md (marked p) are accepted. *By: director.*

**D12 — 2026-12-19 — Layout fixes owed to the story, scheduled for M5.** The lemon walk must be long enough for Lucia to stand unseen at its far end, the garden steps Nico names must exist below the west end of the terrace, and the terrace dinner table grows to seat five. These change the level when the study is built (M5); the M3 ashtray position is provisional. *By: director.*

**D13 — 2026-12-19 — The player brings their own AI key. Replaces D16 as the default.** Jacob, the same day: "I think we should just have people put on their API key for their Claude gpt or grok for the AI support. Keeps it lighter right?" and "the player is asked before beginning the session or in the settings beforehand they put in an ai key". So: the suspects' words come from Claude (Anthropic), GPT (OpenAI) or Grok (xAI) on a key the player pastes once, at first launch or in Settings. Nocturne runs no relay server and carries no per-player cost; the player pays their own service, an estimated few cents to about $1.70 per typical play-through depending on the model. The on-device route of D16 stays as an optional fallback in Settings, not the default, so D16's hardware floor (an RTX card with roughly 12 GB) no longer applies to ordinary players. The game now needs internet to play. The spec for the key prompt and Settings screen, key storage, error messages and costs is `docs/AI_KEY_SETUP.md`; the code is `tools/suspect_brain/providers/`, `player_ai.py` and `keystore.py`. Not covered by this decision: the suspects' voice. D16 put the voice on the player's PC and nothing here changes that. *By: Jacob.*

Three additions from Jacob later the same day, all part of D13:
- **Cheap models are the default.** Asked whether the game should default to the cheap models: "Yes default to a cheap one". Every service starts on "Faster and cheaper" (about 3 cents a play-through on Claude and OpenAI); "Best acting" is one click away.
- **The game starts with no key.** "It will work without anything tho right". The key prompt can be skipped and New Game is never blocked: with no key saved the suspects are voiced by the on-device AI of D16. That only helps once an on-device AI ships with the game, which is M4 work not yet done and limited to strong graphics cards. Until then a player with no key gets a card pointing to Settings when they first speak to a suspect.
- **A free online option.** Jacob asked: "Is there a free AI we can link to online?" The answer and what was built for it are proposal P2 below, which waits for his sign-off. The key screen moves up to M4 (it was release prep).

**D14 — 2026-12-19 — Physical evidence steers the questions.** Jacob: clues are physical things around the villa whose job is to point the player at what to ask which suspect; the player picks them up and examines them. Plan in `docs/EVIDENCE.md`. Built with "Inspection System Pro", which Jacob added to his Fab library, used for the examine view only. Examine is not an inventory: nothing is carried or combined. The case has no knife (the weapon is the scarf), so none is added. *By: Jacob; plan by director.*

**D15 — 2026-12-19 — Free assets first: change the need to fit them.** Jacob: "if you are stuck on assets not in there, change the need to fit what's in there if you can. Using as much free assets should save us time." Where a wanted asset is not free on Fab, the need is reworded to fit a free one, as long as no clue, reveal or the killer changes. First uses, listed in `docs/FAB_SHORTLIST.md`: the parlor's majolica floor becomes patterned cement tiles in majolica colours; the radiogram becomes a 1940s valve radio on a cabinet; the drinks trolley becomes a drinks table; Arturo's perfumes sit in working bottles and cut-glass decanters; the lemon walk keeps its name and is planted with free fruit trees carrying scanned lemons; the study's French doors are built from scanned door and window pieces and stay glazed; the Olivetti typewriter is dropped as dressing. Clue C14 keeps its wording ("gold Dunhill lighter"); the prop is an unbranded gold lighter with no logo, as STYLE.md requires. Built so far (sources and licences in `docs/CREDITS.md`): the Meshy props are dropped because its free plan releases no model files; the sofa is a free mesh recoloured to ultramarine; a free plywood serving cart tinted walnut serves as the drinks trolley, so the drinks-table swap is not needed; the parlor gains a longcase clock as its timekeeper. Not solved by a swap: period clothes for the MetaHumans, the stopper cufflinks, some sounds, lip sync. *Rule by Jacob; the first swaps were chosen by the director and are shown to Jacob at the next checkpoint.*

**D16 — 2026-12-19 — Suspect AI runs on the player's PC (superseded by D13).** Kept as the record; it was written on another branch as D10 and renumbered here. Jacob chose option B of proposal P1 ("Keep it on the players pc"): the language model and the voice both run on the player's machine, with no paid online service, no relay server, no per-player cost and no internet needed. The director had recommended the online option; Jacob's choice stands. What follows from it, for M4 to prove with measurements: the minimum graphics card (P1 estimates an NVIDIA RTX card with roughly 12 GB), 60 fps during an interview with the model loaded, the 1.2 s wait target, and the interrogation suite on a small model. The on-device voice is plainer than a paid one, so M4 runs a listening test of the available on-device voices. NVIDIA's Unreal plugins are listed up to engine 5.7 and D8 limits us to Blueprints, so M4's first task is to find what loads in 5.9 and list any need in the checkpoint. *By: Jacob.*

**D30 (written as D18 in the rooms thread, and for a while numbered D20 here; D20 is the helper decision below) — 2026-12-20 — Three calls on the rooms beyond the parlor.** (1) The service passage stays shut and is not entered: the case never needs the player inside, and the scope rule says "when in doubt, cut it". Its build script stays in the repo, unrun, door shut by default. (2) The study's blackout candle is out: CASE.md does not say it was left burning, and a lit candle would hint at the time of death. (3) Lucia's bench on the lemon walk stands in moonlight, past the last tree, because CASE.md has her read Arturo's letter there by moonlight; it keeps its sightline to the ashtray and the study doors. See `docs/ROOMS.md`. *By: director (the project's coordinating session), relayed to the rooms thread; raised by the reviewer on PR 9.*

**D17 — 2026-12-19 — Director calls on the connection and accusation rules.** From the M5 groundwork thread: (1) C10 with C04, C03 and N2 are support only and never carry a pillar of the accusation alone. (2) Where CASE.md sections 6 and 8 disagree, section 8 rules: the lesser verdict "Enough" can be reached without L2 or L3, and section 6 describes the path to "The truth". (3) If the judging model fails twice, the written rules alone may award at most "Enough", and that attempt does not use up the player's retry, because the rules cannot read a denial. (4) Lucia can be confronted with her own contradiction as well as with T1. Item 3 is a code change still to make (TASKS M5-P2). *By: director.*

**D18 — 2026-12-19 — M4 go-ahead; how the game reaches the suspect brain during development.** Jacob answered the M3 checkpoint with "Do whatever you think looks good": M4 started, M3 leftovers carried in. Because the project is Blueprints only (D8), the game does not contain the conversation rules; it talks to `tools/suspect_brain` running beside it on the same PC, over a plain-text door on 127.0.0.1 (`bridge.py`). In development the brain runs on the Python inside Unreal Engine and starts with the editor. How the released game carries it is proposal P3. Until the study and Nico exist, every new game starts holding T1, C07 and C09 (PLAN.md M4); that stub must be removed in M5. *By: Jacob (go-ahead), director.*

**D19 — 2026-12-19 — Work straight through; checkpoints are reports, not stops.** Jacob, late on 2026-12-19: "This is an entire video game. String out a bunch of agents plug away at this whole beast. [...] Keep working. Non stop." From now on milestones overlap: M5 work starts while M4 waits on his two steps (MetaHuman core data, his AI key). A `checkpoints/M<n>.md` is still written as each milestone completes, with its question, but work does not wait for the answer. Everything else in the team rules stands: the scope rule, review before merge, tests and a screenshot before "done", one agent in the editor at a time, nothing bought or signed up for. This changes the "wait for my go-ahead" rule only, at Jacob's instruction. *By: Jacob.*

**D32 (written as D-UI1 in the screens thread, and for a while numbered D22 here; D22 is the staging decision) — 2026-12-20 — The four typefaces.** Jost (labels and buttons), Bodoni Moda (titles and suspects' names), Special Elite (typed notebook and documents), Homemade Apple (the detective's hand). All four are free for commercial use: the first two under the SIL Open Font License, the last two under Apache 2.0; files and licence texts are in `art/fonts/`. This settles the "license to be confirmed" note in STYLE.md section 9. Raised as proposal P4 by the UI thread; the director's rule was to use the recommended faces provided they are free for commercial use. Swapping one later is one line in `tools/unreal/ui/layout.py` and a rerun of `style_ui.py`. It takes a plain D number when the branches meet. *By: director.*
**D31 (written as D19 in the builds thread, and for a while numbered D21 here; D21 is the voice decision) — 2026-12-20 — The store-page draft stays out of the public repository.** PLAN.md M8 says store materials are "drafts in the repo". The GitHub repository is public, so the draft is kept in the project's private files (`release/STORE_PAGE_DRAFT.md`) instead, and `docs/release/RELEASE_PREP.md` only points to it. If Jacob makes the repository private, the draft moves into `docs/release/` as PLAN.md says. *By: the build and release cloud thread; for the director to confirm.*

**D23 — 2026-12-20 — The body is in the study, under a sheet.** Arturo lies where he fell, behind his desk, covered with a linen dust sheet; the red scarf shows at the sheet's edge and is the one thing on him the player examines (C05). Nothing of the man is modelled or shown, which keeps to "he is never seen alive" in the story text, avoids a fourth MetaHuman, and suits the tone. *By: director, under Jacob's "Do whatever you think looks good".*

**D24 — 2026-12-20 — The rooms beyond the parlor: what is and is not shown.** Confirms D30 and adds the view. (a) The service passage door is shut and the passage is not entered: the case never needs the player inside, so under the scope rule it is not a room. (b) The study's blackout candle stays out. (c) Lucia's bench moves a few steps west into the moonlight, matching CASE.md and keeping her sightline to the ashtray. (d) The jetty is not shown: `BUILD_JETTY_SET` stays off and `build_vista.py` builds only the sea, the cliff, the rock arm and the fishing lamps. If the jetty ever returns it is a camera shot only, with Jacob's sign-off. *By: director.*

**D25 — 2026-12-20 — No phase permissions; work end to end.** Jacob, overnight: "I don't want to micromanage this at all. If you can do it do it... Forget what I said about my permission for phases. Just crank it out. If my input is stopping you consider a different path otherwise find more work and set it aside for the morning." Milestones are built straight through. Anything only Jacob can do goes on a morning list in the checkpoint report and the work routes around it. Proposals outside the core loop still wait for him (scope rule unchanged), and nothing is bought, signed up for, published or installed. *By: Jacob.*
**D26 — 2026-12-20 — Where each suspect is questioned, and what a close-up may show.** (f) Lucia sits on the sofa facing the fireplace, Enzo sits at the card table, Nico stands in the west arch. Each place gets its own interview camera height, and Lucia and Enzo get seated idles. (g) In interview close-ups Enzo's lighter is the only flame in frame, no clock face is readable, and no cufflinks or studs other than the suspect's own are in frame, so the picture never gives or muddles a clue. Dressing list: `docs/CLOSEUPS.md`. *By: director.*

**D27 — 2026-12-20 — What the notebook points at, and which text it shows.** From the stress test's second round (`docs/STRESS_REPORT.md` section 8). (1) Spoken admissions and sightings get no written "Ask about" line. The entry names the person it is about, and that is the pointer: a written lead from one suspect's words to another suspect would do the Connect step for the player. Physical evidence keeps its leads, because an object does not say whom to ask. (2) The screen shows the story file's short notebook line (`data/story/evidence.json`). The engine's fuller text is what the suspects' prompts and the accusation judge read, and is never shown. *By: the stress-test thread at the coordinator's word, recorded by the director.*

**D28 — 2026-12-20 — What Enzo wears is noticed when the detective sits down with him.** EVIDENCE.md puts his onyx cufflinks (C03) and gold lighter (C14) on his person, seen in the interview. Until his MetaHuman wears them, both go into the notebook when his first interview begins. When the character exists, the note should wait for the camera to show them. Interviews are standing at the three places of D26 until seated animations exist. *By: director.*

**D29 — 2026-12-20 — Two camera rules that go with the staging (D22).** Enzo faces yaw 110 so the longcase clock stays out of his close-ups (done in the level 2026-12-20, `place_interviews.py`). The interview camera's grammar ignores tells and bluffs on purpose, so the camera can never give away a lie. The staging itself (jetty never shown, launch far off at dawn, card table alone for the Truth ending, the study's hall door open at 23:00) is D22 and is not repeated here. *By: the camera thread, relayed by the coordinator, recorded by the director.*

**D20 — 2026-12-20 — The conversation helper ships with its own Python, in a folder beside the game.** The suspects' logic is the Python helper (`tools/suspect_brain`); a player's PC has no Python and D8 rules out C++. The released game's folder therefore holds a `Helper` folder with Python itself (the Python Software Foundation's own Windows package, unpacked, about 30 MB), the helper's code, and Anthropic's SDK for the Claude route (about 35 MB; 80 MB in all once compiled ahead). Nothing is installed on the player's PC: that copy of Python reads code from its own folder only and ignores any Python or Python setting on the PC. The player starts `Play Nocturne.cmd` (a store's Play button runs the same line): a windowless launcher opens the helper on this PC only, starts `Nocturne.exe` with `-NocturneHelperPort=<port>` on its command line, and closes the helper when the game closes. Port 8765 unless another program holds it. Rejected: rewriting the logic in Blueprints (large, and it would leave its 144 tests behind); a single frozen .exe made with PyInstaller or Nuitka (one more build tool to install on the PC, a program that antivirus software flags more often, and nothing gained over a folder); an engine plugin to start the helper from inside the game (needs C++ or a marketplace plugin with a 5.9 build). What stays open, for the PC session: the game's Blueprints must read the port from the command line and call the helper, and starting `Nocturne.exe` directly (not through the launcher) gives a game whose suspects cannot answer, so the game needs one plain sentence for that case. Guide and what is proven: `docs/release/HELPER_BUNDLE.md`. *By: director.*

**D21 — 2026-12-20 — The suspects' voice and face: an on-device voice, lip sync from its own timings.** With ElevenLabs not connected and no budget, the suspects speak through Kokoro-82M, a free voice model that runs on the player's processor (weights Apache 2.0; no key, no internet, no cost per player). It keeps D16's "the voice is on the player's PC", which D13 left standing. The model reports how long each speech sound lasts, so the lip sync is drawn from the same numbers as the audio and sent to the game as ten mouth curves under ARKit names; blinks, eyes, brows, head movement and the flinch when a suspect is caught are generated beside it from the engine's register, emotion and gesture. All of it lives in the local helper (`tools/suspect_voice/`), so the Blueprint side only plays what it is sent, which fits D8 (no C++). Not chosen: Epic's own audio-driven MetaHuman animation (its live mode takes a microphone or a file, and Epic's staff say generated speech needs a custom C++ source; `tools/unreal/probe_voice_face.py` checks what 5.9 added, and it is the upgrade if a Blueprint route now exists); paid lip sync plugins on Fab (no buying); NVIDIA Audio2Face (plugin listed to 5.6, C++); OpenAI's speech service (its speech models shut down on 6 January 2027); Piper (GPL engine, voices under mixed licences). Measured in a cloud machine, not on Jacob's PC, in one run of 18 turns a pace: the voice adds a median of 0.6 to 0.7 s after the model's first sentence; with a fast model the audio is ready at a median of 1.14 s and a 95th of 1.98 s, just inside M4's 1.2 s and 2.0 s, and with an ordinary model at 1.78 s and 2.49 s, outside both (`tests/voice/reports/kokoro/report.md`). Not proven: how the voices sound (nobody has listened; `python -m tools.suspect_voice.audition` renders them), how the face looks (nothing has run in Unreal), and the speed with the game running. One licence point to settle before release: the step that turns English words into sounds uses espeak-ng, which is GPL-3 (`docs/VOICE_PIPELINE.md`, section 9). **Provisional until someone has listened:** the route stands or falls on how the voices sound, and that is the first thing to check. *By: the voice thread, on Jacob's "if you can do it do it". Reviewer on pull request 22: APPROVE WITH FIXES, scope clean; the fixes were applied (see PROGRESS). Jacob can reopen it after listening.*

**D22 — 2026-12-20 — Staging: the jetty is never shown.** A director's staging decision, relayed by the coordinator on 2026-12-20 after the camera work (PR 20). The jetty is never shown (scope rule), and BUILD_JETTY_SET stays off. The 22:45 jetty beats and the key are heard over black. At dawn the launch is seen far off from the terrace, and people leave by the garden steps. The Truth ending's dawn is the card table alone. The study's hall door stands open at 23:00, with a dark backing. If the jetty ever returns, it's a camera shot only, with Jacob's sign-off. The story text's stage directions follow this (`data/story/scenes.json`; a check in `tests/test_story_text.py` holds it). *By: director, via the coordinator.*

**D33 — 2026-12-20 — How the four people look: six calls.** From `docs/CHARACTERS.md` section 9, made by the director under D25 and D15 (fit the need to what is free). (1) Lucia's gown may end at the knee if that is what the free dress gives; her line in CASE.md stays "a midnight-blue silk Fontana gown". (2) Nico wears his collar open with no tie. (3) Enzo is clean shaven. (4) Arturo has two-button cuffs and no studs. (5) Lucia's lipstick is `#B0182C`, and the lip print on the study glass (C07) uses the same value. (6) Lucia's hair is up, so the earrings and her hand at them are always in view. Nothing in the case depends on any of them except (5), which ties the glass to her. *By: director (cloud thread's spec), recorded by the PC session.*

**D34 — 2026-12-20 — The written case follows the study as built.** Five places where the level and the words differed are settled in the level's favour; none changes what a clue means, who can find it or the killer. (1) The cufflink (C06) lies on the floor at the foot of the desk, on the terrace side, not under it; the loose phrase "under the desk" stays in conversation data and the notebook, where it is near enough. (2) The cheque book (C09) lies on the side table by the visitor's armchair, not in a desk drawer (the free desk has no drawer that opens). (3) The carbon copy (C08) is a loose sheet on the desk; there is no letter file. (4) The opening's lines describe a figure under the linen sheet (D23), never Arturo uncovered; Enzo draws the sheet over him at 22:49. (5) The captions of the study's four objects are read from `data/story/evidence.json` (`look`), not written in `build_study.py`. *By: director, relayed by the coordinator on 2026-12-20 to the rooms thread, which found the five while merging the study scripts (PR 29).*

**D35 — 2026-12-20 — One save, kept by itself (was proposal P5).** Jacob lifted the approval gates on 2026-12-20 ("Forget what I said about my permission for phases. Just crank it out... End to end."), and PLAN.md already lists "save/continue" under M8, so P5 is built in its smallest form. One night is kept, with no slots and no Save button: the helper writes it after every question, look, connection and accusation, and the game adds where the player stands and the time of night when the pause menu opens and once a minute. The title gains "Continue the night", shown only when a night was left unfinished; "Begin the night" asks once before a new night writes over a kept one. A night that has ended is not kept. Nothing else is added: no save screen, no load screen, no manual saves, no cloud. The rules are in the helper (`tools/suspect_brain/saves.py`), as D8 and D18 put them there; the game's side is screen data and graph files, not yet run in Unreal. Guide and the PC's queue: `docs/release/SAVE_GAME.md`. *By: Jacob (the go-ahead for everything), built by a cloud thread at the coordinator's instruction.*

**D36 — 2026-12-20 — With no key, the suspects run free on the player's PC through Ollama.** Jacob asked for the on-device AI in place of a key for his own play and installed Ollama on the PC; the PC session pulled `gemma4:12b` (about 8 GB). So the no-key route of D13, which until now pointed at an on-device AI that did not exist, is real: no key saved means Ollama on this PC answers, with that model, at no cost and with no account. A saved key still takes over (D13 stands). The route uses Ollama's own chat format with thinking off, asks for 8,192 tokens of memory, loads the model when the helper starts and never makes a question wait for a load (`tools/suspect_brain/providers/ollama.py`, README section "The free AI on this PC"). The guard, the notebook and the crack rules are unchanged, and a locked secret is still not in the prompt. **Not decided here, for Jacob:** how a player who is not Jacob gets Ollama and the model. Today they install Ollama and run one command themselves, and the cards say so. Shipping or downloading it from inside the game is a separate choice (size, licences of Ollama and of the model, and the team rule against installing software). **Not proven:** how well this model plays a suspect, the wait before the first word, and 60 fps with the model loaded beside the game; D16's guess of a 12 GB graphics card stands until measured. If gemma4:12b fails the interrogation suite the default model is one line (`DEFAULT_MODEL`). *By: the on-device thread, on Jacob's instruction relayed by the coordinator; the PC session measured the three faults the route answers.*

**D37 — 2026-12-20 — Steam achievements go in (was proposal P10).** Jacob lifted the approval gates on 2026-12-20 ("If you can do it do it... Forget what I said about my permission for phases"), and the director asked for them to be wired. Fourteen, each marking a step of the loop itself (a first question, a first look, a good connection, a changed story, the accusation); three are hidden, and no wording names a guest or hints at the solution. Nothing is asked of the player and nothing is added to a screen; the game plays the same without Steam. The list is `data/steam/achievements.json`, the rules are in the helper (`tools/suspect_brain/achievements.py`, `POST /bp/achievements`), and the files Steam takes are generated into `docs/release/steam/`. Still owed: the Unreal side (the engine's Steam plugin and one call), which waits for Jacob's Steamworks account and app id, a sign-up and a fee that are his alone. If he would rather not have them, deleting the module, its route and `tests/test_achievements.py` removes them whole. Guide: `docs/release/ACHIEVEMENTS.md`. *By: director, relayed by the coordinator.*

**D38 — 2026-12-20 — Players' problem reports go to a pinned Steam discussion and one mail address.** `Report a problem.cmd` makes a zip and sends nothing; the player posts in the pinned discussion or mails the zip. The mail address is a placeholder until Jacob makes one for the game, so none is written into the tool or the store draft yet. No hosted crash service for release, and no issues on the public repository, which also holds the solution. *By: director, relayed by the coordinator, on this thread's recommendation.*

**D40 — 2026-12-20 — The story details of proposal P6 are in the game.** Jacob had these on his morning list and said to finish the list without him and to stop gating work on his sign-off; the coordinator relayed it. All eight items of P6 are accepted as written there, and nothing in the data is marked proposed any more. What that switched on: (1) the detective raises Capri on the boathouse radio-telephone after the study is locked; (2) at 06:00, with the case still open, Enzo asks for the accusation, and if the player names no one the night ends as "Not enough" after a short scene (`engine.silence()`, `story.last_call()`; no fifth ending); (3) Arturo is heard once, three lines of his toast over black, with a fourth voice cast for those lines only (`tools/suspect_voice/casting.py`, `HEARD`); (6) the "two names" card in "The truth"; (7) three readable pieces of dressing, D01 to D03, which are not clues (CASE.md section 5, "Readable dressing"). They have a notebook line each so that their one question can show under it, and the engine treats them as notes: no connection, no reaction from a suspect, nothing in the accusation. Items 4, 5 and 8 were already wording in the text. Not proven: nothing here has run in Unreal; `tools/unreal/place_dressing.py` and the 06:00 call from the game's clock are queued for the PC session. *By: Jacob (no gates, finish the morning list), relayed by the coordinator; built by the story-extras cloud thread. Jacob can reopen any item.*

**D41 — 2026-12-20 — Catching Enzo pays off, and the opportunity pillar needs Enzo (proposal P8).** Accepted on the same instruction as D40. (1) Each of Enzo's retreats on the cigarette, the scent and "Arturo was ill" can now be broken by putting the connected contradiction to him: he gives ground in a short written beat (E1c, E3c, E4c in CASE.md 7.3), which goes in the notebook and is support for the opportunity, means and motive pillars in turn. Support follows D17 item 1: it may stand in for naming the evidence it was caught on, and never earns a pillar alone. None of the three is a confession or adds a fact about the crime. (2) Without Lucia's sighting, the opportunity pillar now also needs something from Enzo himself: his account of the blackout, or his Assassin's card once the detective has spoken to him. "Enough" can no longer be reached without a word to the man accused. The card lying on the table does not count, because the engine writes "Enzo holds L'Assassino" when the player looks at the table, where the cards as written name nobody; that mismatch is older than this decision and is left for the director. *By: Jacob (no gates), relayed by the coordinator; proposed by the qa cloud thread, built by the story-extras cloud thread.*

**D42 — 2026-12-20 — "Asked Enzo about the card" means the card was put to him.** Director's call on a point the reviewer of pull request 43 left open: under D41 one word to Enzo, with the role cards seen, was enough for the opportunity pillar. Now the Assassin's card counts only when the player presents it to Enzo, or asks him a question that names the card, the cards or the game. A greeting does not count. Naming the card presses nobody and breaks nothing; it is only remembered. Tests in `tests/test_case_loop.py`.

## Due before M4
**Suspect-AI runtime options with costs:** done. Written as proposal P1 below, decided by Jacob as D16, then replaced by D13 (the player's own key).

**Default model per service, for M4 to confirm.** Each service offers two models, "Best acting" and "Faster and cheaper" (names and prices in `docs/AI_KEY_SETUP.md`, section 6). Jacob set the default to "Faster and cheaper" (D13). M4 must run the interrogation suite and first-word timings on real keys; if a cheap model cannot hold character, the director reports that at the M4 checkpoint with the cost of the alternative.

## Proposals (waiting for Jacob)

### P11 — 2026-12-20 — May a problem report hold the last things said

**Status: waiting for Jacob. Nothing is built for it.** A wrong or broken answer from a suspect cannot be looked into without the words. The helper keeps no conversation text for reports today, and `docs/release/HELPER_BUNDLE.md` promises that. The proposal: the helper keeps the last twenty exchanges in a file on the player's PC only, and the report tool asks before adding it. *Recommended: yes, asked each time, off unless the player says yes.* Where reports go is decided (D38). Details: `docs/release/BUG_REPORTS.md`.

### P9 (was the voice thread's P6) — 2026-12-20 — An acted online voice on the player's own Google key

**Status: waiting for Jacob. Built but switched off (`--voice gemini`); never run against the real service.**

The on-device voice of D21 is clear but it does not act: it cannot whisper, laugh or sound afraid, only speak slower, quieter and with longer silences. Google's speech model takes a style sentence with every line ("near a whisper, afraid"), has a free allowance, and would use the same Google key a player may already have pasted for the suspects' words (P2). Offered as an optional "Acted voice (online)" switch in Settings, off by default.

- **Gain:** the voices could carry the registers the voice bibles describe. Free for most play.
- **Cost:** needs internet and a Google key; as built the helper reads that key from an environment variable (`GEMINI_API_KEY`), so accepting this also means wiring it to the key the player saved in Settings; the free allowance is unpublished and Google may use free-tier text to improve its products (the same concerns as P2); paid prices double on 1 January 2027; the service does not report speech timings, so the lip sync is estimated from the text and will be less exact; one more thing to maintain.
- **Not offered:** OpenAI's speech service (its speech models shut down on 6 January 2027) and xAI's ($15 per million characters, about 56 cents a play-through, no free allowance).

**Question for Jacob:** after hearing the on-device auditions, do you want the online acted voice offered as an option?

### P8 (was the stress-test thread's P5) — 2026-12-20 — Make connections pay off, and tighten the opportunity pillar

**Status: accepted and built, D41.** From the stress test (`docs/STRESS_REPORT.md`, sections 3, 4 and 10). Both changed CASE.md.

1. Catching Enzo in a contradiction (the cigarette with no end, tonight's scent, "Arturo was ill") gives a notebook line and nothing more. Proposed: a short written "caught" reaction for Enzo on each, and each counts as support for its pillar in the accusation. Twelve of the 50 notebook lines currently lead nowhere; this would give three of them a use.
2. The opportunity pillar can be earned with the programme and the unlatched doors alone, so "Enough" is reachable in 6 actions without ever speaking to Enzo. Proposed: also require Enzo's card or his own account.

*By: the qa cloud thread; for the director and Jacob.*

### P7 (was the builds thread's P4) — 2026-12-20 — Accessibility and performance options beyond the plan

From the settings-menu requirements (`docs/release/SETTINGS_MENU.md`, section 8). None is built. Each needs a yes or no from Jacob.

1. **Captions for what a suspect's face and body do** ("[Lucia touches her earring]"). The tells are part of catching a lie, so a player who cannot see them well gets less of the game. Cheap: the reactions are already emitted as tags from closed lists. It adds on-screen text, which STYLE.md keeps minimal. *Recommended: yes, as an option that is off by default.*
2. **A relaxed clock.** If the dawn clock runs in real time, slow readers and typists are pressed for a reason that has nothing to do with deduction. Either the clock moves only when the player acts, or a switch slows it. Touches the clock's design (M5). *Recommended: the clock never moves while the player types, reads the notebook or is in a menu; the switch only if play-testing shows a need.*
3. **Upscalers from the graphics-card makers** (DLSS, FSR, XeSS). More frame rate on weak cards, but one plugin per maker and their plugins have lagged behind new engine versions. *Recommended: no for release; the engine's own upscaler is used.*
4. **A screen reader for menus and the notebook.** Valuable and not small. *Recommended: no for release; say so on the store page.*
5. **Three options that depart from STYLE.md**, marked *(proposal)* in the settings draft: a Performance preset with Lumen off (against section 2), a field of view slider (section 5 fixes 80 degrees), a film grain switch (section 1 makes grain part of the look). *Recommended: yes to the field of view slider, for players who get motion-sick; no to the other two unless testing on a weak PC forces it.*

### P6 (was the story thread's P3) — 2026-12-20 — Small story details written into the game's text

**Status: accepted and switched on, D40.** The story text (`data/story/`, readable in `docs/STORY_TEXT.md`) changed nothing in CASE.md when it was written. Writing it out needed a few details the case does not fix. Items 1, 2, 3 and 7, and the two-names card in 6, were marked PROPOSED in the data and left out until D40; they are in now. Items 4, 5, 8 and the other cards in 6 are wording that is simply there; saying no to one means rewriting those lines. Recommended: accept all.

1. **How the police are called.** CASE.md gives the launch at 06:10 but not who sends for it. The opening has the detective raise Capri on the boathouse radio-telephone; the Carabinieri "put out at first light".
2. **What happens at dawn if nobody has been accused.** At 06:00 Enzo asks the detective to "say it properly, in front of everyone", which opens the accusation. If the player still names no one, a short scene plays and the night ends as "Not enough". No fifth ending is added.
3. **Arturo is heard once.** Three lines of his toast at dinner, over black, open the game. It needs a fourth cast voice, for those three lines only. He is never seen alive, so the note and the gold cufflinks stay hidden. The detective has no voice: their thoughts are notebook captions.
4. **The police are a launch, an engine and boots on stone.** No faces and no voices, so no new characters.
5. **Arturo's midnight speech and Enzo's confession.** New wording, built so the burnt fragment (C12) is word for word inside it.
6. **Epilogue cards.** One to four lines per ending. "Enough" names the pillar that was missing, so the judge must pass that on. In "The truth", Nocturne is presented in October with two names on it; that line is the one most worth a second look.
7. **Three pieces of dressing that can be read**, none a clue: the dinner menu on the terrace (five covers, staff to Capri), a framed 1949 Notturno advertisement with Lucia's face, and a printer's proof of the Paris invitation with one name on it. Each sends the player to one person with one question.
8. **Small things seen up close:** a thread of white cotton in the torn cufflink, a silver rim on Enzo's onyx, an English reading under the cheque stub and the calendar.

### P2 — 2026-12-19 — Offer Google Gemini as a free way to play

**Status: waiting for Jacob, at the M4 checkpoint.** The code is merged but the choice is not his yet: the coordinator chose how it is presented, to keep work moving.

Jacob asked whether there is a free AI to link to online. Google Gemini, Groq, Cerebras and OpenRouter were checked on 2026-12-19. Only Gemini's free allowance needs no card and is large enough for a play-through (developers report about 500 answers a day on the quick model; Google publishes no figure). Groq and OpenRouter run out mid-game; Cerebras needs a payment method. Figures and sources: `docs/AI_KEY_SETUP.md`, section 6.

What is built: Gemini is a fourth service in the key panel, tagged "Free", not pre-selected, with its caveats written beside it.

Why it needs a decision rather than just shipping:
- Google's terms describe the service as for developers, "not for consumer use".
- The free allowance may not be used for apps offered to people in the EEA, the UK or Switzerland.
- On the free allowance Google may read what players type.
- The allowance is unpublished and Google has cut it before.

Options: keep it listed as now; promote it as the suggested choice; or remove it and leave the three paid services (cheapest about 3 cents a play-through). To decide after a live test, and to look at again before the Steam release (M8).

### P1 — 2026-12-19 — How the suspects' AI runs in the released game

**Status: decided, then changed. Jacob first chose option B (D16), then replaced it with the player's own API key (D13).** The text below is kept as the record of what was weighed. Prices and speeds were looked up on 2026-12-19 and are linked at the end. Every per-player cost below is an estimate from the stated assumptions, not a measurement. M4 will measure the real numbers.

**The director's recommendation was option A.** Paid online services for both the suspect's words and the suspect's voice, behind a small relay server that enforces a spending cap per copy of the game. When a copy reaches its cap, the voice switches to a free on-device voice, so the game never locks anyone out.

#### What a suspect's answer needs

Each answer has two paid parts:

1. **The brain.** A language model reads the suspect's truth sheet and the conversation so far, and writes the next line with its emotion, gesture and clue tags.
2. **The voice.** A text-to-speech service turns that line into audio as it is written. The face and lip sync run on the player's PC from that audio.

The voice costs far more than the brain. In every option that uses a paid voice, the voice is 60 to 95 percent of the bill.

#### Assumptions behind the cost figures

- A **typical** play-through is 150 question-and-answer exchanges over about three hours. A **heavy** one is 400.
- An answer is one to four sentences (CASE.md section 7), about 250 spoken characters.
- Each exchange sends the model about 4,000 tokens of fixed instructions and truth sheet, plus the conversation so far with that suspect. That is about 1.05 million input tokens for a typical play-through and 4.8 million for a heavy one.
- No discount for prompt caching is counted, so the brain figures are upper estimates. Caching would cut them further.
- The accusation judge runs once per play-through and adds a cent or less.

#### The three options

| | A. Online brain and online voice | B. Everything on the player's PC | C. Mix: online brain, on-device voice |
|---|---|---|---|
| Cost per typical play-through | $0.70 to $1.85 | $0 | $0.11 to $0.35 |
| Cost per heavy play-through | $2.00 to $5.50 | $0 | $0.50 to $1.55 |
| Cost for 1,000 typical players | $700 to $1,850 | $0 | $110 to $350 |
| Voice quality | Best. Acted, emotional delivery | Plain. Little emotion | Plain. Little emotion |
| Suspect consistency | Best | Weakest. Needs testing | Best |
| Who can play | Anyone whose PC runs the game, online | NVIDIA RTX owners with roughly 12 GB of video memory or more | Anyone whose PC runs the game, online |
| Needs internet | Yes | No | Yes |
| Risk to 60 fps | None | High | Low |
| Keeps working if a service shuts down | No, needs upkeep | Yes | Brain needs upkeep |

**A. Online brain and online voice, with a cap per copy.**
- Brain: a small fast model. Claude Haiku 5.5 costs $0.10 per million input tokens and $0.50 per million output tokens, about $0.11 for a typical play-through. Gemini 3.5 Flash-Lite costs $0.30 and $2.50, about $0.35.
- Voice: ElevenLabs Flash or v4 Turbo costs $0.04 per 1,000 characters, about $1.50 for a typical play-through and $4.00 for a heavy one. Inworld Realtime TTS-2 Flash costs $15 per million characters, about $0.56 and $1.50. ElevenLabs' top models (v4, v3) cost double, $0.08 per 1,000 characters.
- Speed: ElevenLabs lists about 75 to 100 ms before the voice starts. The brain is the slow part. One provider's live traffic from September to November 2026 showed a median wait for the first word of about 0.8 s for Gemini 3.5 Flash-Lite and 2.3 s for Claude Haiku 5.5. M4's target is 1.2 s to the first audible word, so Flash-Lite fits on paper and Haiku only fits if it is much faster with its thinking step turned off. That traffic is other people's prompts, so M4 measures both with ours.
- The suspect reacts at once with a breath, a look or a pause while the answer arrives, which covers part of the wait.

**B. Everything on the player's PC.**
- Brain: NVIDIA's ACE Game Agent SDK runs a small model (Qwen3.5-4B) on the player's graphics card and uses about 3.8 GB of video memory. It supports NVIDIA RTX 30-series cards and newer only. No AMD or Intel.
- The one large shipped game using it for conversation, PUBG's AI teammate, needs an RTX card with at least 8 GB and uses a smaller 2-billion-parameter model squeezed to fit.
- Nocturne's Lumen lighting and MetaHuman faces already use most of an 8 GB card (director's estimate, not measured). Adding 3.8 GB means roughly 12 GB cards and up. In the November 2026 Steam survey, 8 GB cards were 35 percent of players and 12 GB cards 21 percent, so B would shut out a large share of buyers.
- Small models are noticeably worse at holding a layered lie across a long conversation. Decision D4 helps, because the game decides when a secret may come out, but the interrogation tests would need to prove it.
- Voice: on-device voices such as Kokoro (free for commercial use) run in real time on an ordinary PC but do not act. No laughs, sighs or fear in the voice.
- NVIDIA's Unreal plugins are listed for engine versions up to 5.7. Nocturne is on 5.9, so support is unconfirmed.

**C. Mix: online brain, on-device voice.**
- The same brain as A, so suspects are as sharp and consistent as in A, for cents per player.
- The same plain on-device voice as B, which runs on the processor and leaves the graphics card alone.
- This removes almost all of the running cost. It gives up the acted voice, which the brief names as part of what sells every answer.

#### Why A

1. Conversations are the heart of the game, and the voice is half of a conversation. Only a paid voice performs the line with emotion today.
2. It runs on every PC that can run the game, with no extra load on the graphics card.
3. The cost is real but bounded. At the low end ($0.70 with Inworld's voice) it is small. At the high end ($1.85 with ElevenLabs) it is a noticeable slice of each sale, which is why the cap matters.
4. The on-device voice from option C becomes the safety net after the cap, so a heavy player or a replayer is never stopped.

The M4 pipeline will be built so the brain and the voice can each be swapped without touching the rest. That keeps C available as a later fallback for the whole game if costs or a provider change, and it lets M4 pick the brain and voice by measured speed and a listening test.

**Proposed cap: $5 of service use per copy.** That covers about three typical play-throughs on ElevenLabs, or one heavy one. After that the brain stays online (it costs cents) and the voice switches to on-device. Jacob can set a different number.

#### What every online option needs from Jacob

Nothing now. These go in the M4 checkpoint as needs, because the studio may not sign up for anything:

- An account with the chosen brain provider and one with the chosen voice provider, each with a monthly spending limit set.
- A small relay server account. The game cannot hold the secret service keys itself, because anyone could copy them out of the game files. The relay holds the keys and counts each copy's spending. At this scale it usually costs a few dollars a month or less (director's estimate, not priced).
- Streaming answers into Unreal needs either a plugin or C++ build tools. Decision D8 limits us to Blueprints today, so M4 will list the exact need.

#### Open points to confirm later

- ElevenLabs' terms for generating speech live inside a sold game were not on its pricing page and need reading before release.
- Steam asks games with live AI-generated content to disclose it and describe their guardrails. To confirm at M8.
- Online models are retired every year or two, so a released game on A or C needs an occasional update to stay playable.

#### Question for Jacob

Answered on 2026-12-19: option B.

#### Sources (checked 2026-12-19)

- Claude prices: [Anthropic pricing](https://platform.claude.com/docs/en/about-claude/pricing), [Haiku 5.5 overview](https://platform.claude.com/docs/en/models/haiku-5-5/overview)
- Voice prices and speed: [ElevenLabs API pricing](https://elevenlabs.io/pricing/api), [ElevenLabs models](https://elevenlabs.io/docs/overview/models)
- Model speed and Gemini prices: [Requesty price and latency comparison, Nov 2026](https://www.requesty.ai/blog/gpt-vs-claude-vs-gemini-api-price-latency)
- Inworld voice prices and NVIDIA ACE plugin versions: [Tech Insider comparison, Oct 2026](https://tech-insider.org/inworld-ai-vs-convai-vs-nvidia-ace-2026/), [Inworld](https://inworld.ai/resources/best-self-hosted-tts)
- On-device models and requirements: [NVIDIA ACE explained, Sept 2026](https://arcanumrpgs.com/blog/nvidia-ace/), [Spheron guide to AI characters](https://www.spheron.network/blog/gpu-cloud-ai-npc-self-hosting-guide/), [NVIDIA developer blog](https://developer.nvidia.com/blog/nvidia-ace-adds-open-source-qwen3-slm-for-on-device-deployment-in-pc-games/)
- Player hardware: [Steam survey, Nov 2026, via Wccftech](https://wccftech.com/steam-records-a-big-jump-in-8-gb-and-12-gb-gpu-share/)
- On-device voices: [Kokoro and Piper compared](https://www.promptquorum.com/power-local-llm/piper-vs-kokoro-tts)
