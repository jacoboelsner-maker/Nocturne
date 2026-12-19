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

**D13 — 2026-12-19 — Suspects' AI: the player brings their own API key.** Jacob, relayed from the project chat: "I think we should just have people put on their API key for their Claude gpt or grok for the AI support. Keeps it lighter right?" The default is now that the player enters their own key for Claude, GPT or Grok. This replaces the earlier reported choice to run the AI entirely on the player's PC; that route stays as an optional fallback because the conversation-engine thread already built it. Jacob on the flow: the player is asked for their key before the first session begins, and can set or change it in Settings beforehand. Consequences: the key-entry screen moves from release prep up to M4; the engine needs Anthropic's API alongside the OpenAI-format route (which also covers Grok); the key is stored only on the player's PC and never sent anywhere but the chosen provider; the graphics budget no longer has to leave room for a language model. Voice stays on the player's PC for now, to be raised at the M4 checkpoint if it should change. *By: Jacob.*

**D14 — 2026-12-19 — Physical evidence steers the questions.** Jacob: clues are physical things around the villa whose job is to point the player at what to ask which suspect; the player picks them up and examines them. Plan in `docs/EVIDENCE.md`. Built with "Inspection System Pro", which Jacob added to his Fab library, used for the examine view only. Examine is not an inventory: nothing is carried or combined. The case has no knife (the weapon is the scarf), so none is added. *By: Jacob; plan by director.*

## Due before M4
**Suspect-AI runtime options with costs:** chosen, see D13 (player's own API key; on-device as fallback). The options and costs were written up by the AI-runtime thread on GitHub and are pulled from `main` at M4.

## Proposals (waiting for Jacob)
None yet.
