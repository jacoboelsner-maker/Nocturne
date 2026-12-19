# PROGRESS.md

A dated log of every work session.

## 2026-12-19 — First session (M1)
- Checked the editor connection. First attempt failed: a second Unreal Editor with no project held MCP port 8000, so the Nocturne editor logged "HttpListener unable to bind to 127.0.0.1:8000". Jacob closed the empty editor and ran `ModelContextProtocol.StartServer`. Re-check passed: `list_toolsets` answers from project "Nocturne" with about 128 toolsets.
- Wrote `.mcp.json` (unreal-mcp at http://127.0.0.1:8000/mcp) in the repo folder.
- Found Git is not installed. Noted in DECISIONS D6 and the checkpoint. No branches or commits this session.
- Found a first CASE.md draft in the Unreal project folder; adopted its killer and motive (D1) and wrote the full case in docs/CASE.md.
- Wrote CLAUDE.md, PLAN.md, PITCH.md, STYLE.md, DECISIONS.md, TASKS.md, the six agents, and the two-looks board with five screenshots (rendered with headless Edge).
- qa-agent consistency check of CASE.md: results in checkpoints/M1.md.
- Stopped at the end of M1 for Jacob's go-ahead.

## 2026-12-19 — Second session (M2)
- Jacob chose Look A and gave the go-ahead for M2 (D7). Jacob installed Git; M1 was committed to `main` and pushed to github.com/jacoboelsner-maker/Nocturne once Jacob signed in to GitHub.
- Backed up the Unreal project's Content, Config and .uproject to `backups/pre-M2-20261219-1449/` before any editor change.
- The project has no C++ toolchain (no Visual Studio) so all gameplay is in Blueprints (D8). The session has no native editor tools, so the editor is driven over HTTP with `tools/mcp.ps1`.
- level-builder: `Lvl_Parlor` greybox built by script (parlor 12 × 8 × 4 m, terrace, sea plane, blockers, moon, sky, five warm lamps).
- gameplay-engineer: `IA_Interact` on E, left mouse and gamepad A; jump removed (D9); `BP_Detective` (320 cm/s stroll, 80° camera), `BP_NocturneGameMode`, `BP_Suspect` with an interview camera, `WBP_Interview` with a text box and a canned reply. The template's `IMC_Default` input asset was edited (jump unbound, Interact bound).
- qa-agent: `tests/m2_pie_smoke.py` 15/15 pass (Interact reaches the interview camera in 0.35 s). `tests/m2_walk_fps.py` 5/5 pass (300 floor points with ground and the player stood on each, 24 walks and 141 m with no fall or escape, 120 fps average, worst frame 9 ms).
- **Failed three times, moved on:** a second test that sends real key presses through the editor's widget automation (`tests/m2_pie_keys.py`). Run 1: the E key did not reach the game. Run 2: an unhandled Escape stopped play. Run 3: the call hung and was stopped. Replaced by firing the text box's own Enter and Esc events inside the smoke test. The file is kept, marked as not working.
- First interview framing cropped the head; reframed (camera 175 cm out, 42° lens). Suspect moved off a chair it overlapped.
- Reviewer (a separate agent, read-only): APPROVE WITH FIXES, scope clean. Fixed: walk test now stands the player on every grid point; play test now checks the player is held still and the cursor state; frame-rate threshold set to 60; results saved as JSON; interview camera numbers in the build script; wording in TASKS and the checkpoint. Carried forward as M2-09: Interact trace ignores walls, Esc is the only exit, some editor steps are not scripted.
- Wrote checkpoints/M2.md with six screenshots. Stopped for Jacob's go-ahead.

## 2026-12-19 — Cloud thread: suspect conversation brain (M4 groundwork)
- Worked outside the editor on branch `claude/project-thread-kwkpyi`, while the PC session worked on M3. No Unreal content or source touched.
- Built `tools/suspect_brain/` (Python, standard library only): the three truth sheets as data, game state, prompt builder, streaming guard, automatic notebook, confront and link rules, a local web server and a terminal chat. Model providers are swappable; the on-device route (D10) is the default target, through any llama.cpp or Ollama style server.
- Built `tests/interrogation/`: the scripted interrogations of CASE.md section 9 for all three suspects (153 turns), with a report of every slip and the exact lines.
- Tests: `python -m unittest tests.test_suspect_brain`, 27 of 27 pass. Harness on the well-behaved stand-in model: pass. On the deliberately badly behaved stand-in: 62 model slips, all stopped by the guard, none reached the player; with the guard switched off the harness fails, as it should.
- **Not done:** no real language model has answered a single line yet. No model or key was available in the cloud container. Everything about how a small model acts, and the 1.2 s target, is still unmeasured.
- The harness found one real hole while it was being built: a reply could leak its first sentences before the guard saw the slip in a later one. Fixed by checking risky replies whole before speaking.

## 2026-12-19 — Cloud thread: the player's own AI key (D11)
- Jacob changed the default: players paste their own key for Claude, OpenAI or Grok, at first launch or in Settings. Recorded as D11; D10 (on-device) is now the optional fallback. Worked on branch `claude/project-thread-7mym1q`. No Unreal content touched.
- Providers: Claude through Anthropic's own API and SDK, OpenAI and Grok through their chat format. All stream. Thinking is set as low as each model allows and the long prompt is cached, for the shortest wait before the first word.
- Model names and prices checked on each service's own pages today and kept in one file (`providers/catalog.py`). Two choices per service: "Best acting" and "Faster and cheaper".
- Every failure (bad key, no credit, slow down, no connection and seven more) becomes one plain card for the player. A failure the player must fix takes the turn back: nothing is spoken, learned or cracked. Passing trouble is covered by the suspect in character.
- Key storage: Windows Credential Manager, one entry per service. Nothing that the screens, the save game or the logs can read holds the key.
- The local helper gained the Settings calls (`/ai`, `/ai/test`, `/ai/save`, `/ai/select`, `/ai/forget`) and now refuses requests from web pages.
- Wrote `docs/AI_KEY_SETUP.md`: the first-launch prompt and Settings panel, wording, storage, error cards, and estimated cost per play-through (about 3 cents on the cheap models, $0.70 to $1.50 on the best ones).
- Tests: `python -m unittest tests.test_providers`, 48 of 48 pass against stand-in services at this point; the earlier 28 still pass; the interrogation suite still passes on the stand-in model.
- **Not done:** no real key was used, so no service has actually answered. The Windows key vault code has only run against a stand-in for the Windows calls. Section 8 of the spec lists what the first live run must confirm. The Unreal screens are not built.
- Found while checking prices: Claude, OpenAI and Grok give no free credit today, so "a free Grok key" will not run the game.
- Later the same day, three more asks from Jacob (all in D11): the cheap model is now the default on every service; the game starts with no key and falls back to the on-device AI (which does not ship yet, so for now that ends in a card pointing to Settings); and a free option was researched. Gemini's free allowance is the only one that is card-free and big enough, so Gemini is a fourth service tagged "Free", not pre-selected, with its terms caveats written beside it. Groq, OpenRouter and Cerebras fell short (figures in the spec).
- Merged main (the M5 connections and accusation work) into the branch. Tests: 123 of 123 passed across the three suites at that point.
- Merged main a second time (voice bibles and in-character traps). The longer prompts raised the cost estimates a little; the spec's table was regenerated.
- Reviewer (a separate agent, read-only, could not run tests): APPROVE WITH FIXES, scope clean. Fixed: a redirect could have carried the key to another address (redirects are now refused, and only HTTPS is allowed off this PC); Google's in-stream errors and cut-off replies escaped as crashes; a provider that could not be built crashed the Settings test call; the take-back replaced the suspect's state object and left fields out of its `done` event, which would have broken the interrogation harness on a live run; an accusation made while the judging AI was unreachable was counted and judged by the lenient rules alone (now it is not counted); Gemini's ordinary "slow down" was read as "out of credit"; Claude's retry behaviour did not match the spec (now one brief retry, like the others). Also: validation before saving a key, atomic settings writes, browser GETs refused, four tests tightened. Gemini moved out of D11 into proposal P2 for Jacob, and unproven claims in the spec are marked as such.
- Tests after the fixes: 144 of 144 pass (`tests.test_providers` 57, `tests.test_suspect_brain` and `tests.test_case_loop` 87). The interrogation suite passes on the stand-in model.
- Carried forward from the review, not done: a per-game lock for two simultaneous turns on one suspect; a per-launch secret so other programs on the PC cannot call the helper; its own sentence for "the AI on this PC is not running" when the player chose it; scrubbing key-shaped text from the service's own error words before anyone adds logging. No qa-agent run or screenshot exists for this task (there is no screen yet), so M4-P5 is merged groundwork, not "done", until the live run (M4-P6).

## 2026-12-19 — Cloud thread: connections, reveals and the accusation (M5 groundwork)
- Worked outside the editor on branch `claude/project-thread-i463jn`. No Unreal content touched. CASE.md not changed.
- Connect: `engine.link` now knows 16 clue pairs, every one stated in CASE.md, and writes a contradiction or a deduction into the notebook. Lucia can be confronted with her own contradiction (her account against what Nico saw), which opens the study the same way Nico's testimony does.
- Reveal: `graph.py` lists what is open to the player at any moment from the same rules the game runs on, and a bot plays the case with it.
- Accuse: `accusation.py` judges the player's explanation against CASE.md section 8. Written checks decide who is accused and cap each pillar by what the notebook really holds; a judging model can only take a pillar away, must quote the player's words, and never sees words aimed at it. Four outcomes, one retry after "not enough".
- Tests: 73 of 73 pass (`tests.test_suspect_brain` 28, `tests.test_case_loop` 45). The bot reaches The truth from the opening by 25 different routes with no dead end. 240 random games (half against a model that blurts everything) never reveal anything before CASE.md's condition. 20 prepared accusations graded 20 of 20 by the rules; the stand-in judge only repeats the rules, so it adds no evidence about judging. 12 attempts to game the judge all fail, including against a stand-in judge that awards everything to anyone.
- **Not done:** no real model has judged an accusation. PLAN.md's "19 of 20" needs `python -m tests.accusations --provider local` on the PC.
- Reviewer (a separate agent, read-only): APPROVE WITH FIXES, scope clean. Fixed: three deduction texts that said more than their two clues (one hinted at the dinner note's contents); a crash on an odd answer from the judging model; dropped connections on odd requests to the local server; ordinary sentences taken for orders to the judge or for false claims; too narrow a vocabulary; attached clues now point at evidence; one test that could not fail. Also: the judge is asked twice before the rules decide alone, runs at temperature 0, and one accusation is handled at a time.
- For the director to decide and record in DECISIONS.md (not changed here):
  1. CASE.md section 8 lists C10 + C04, C03 and N2 as support; here they do not carry a pillar alone.
  2. Sections 6 and 8 disagree: section 8's opportunity support makes Enough reachable without L2 or L3, sooner than section 6's minimum path. The code follows section 8 and a test pins it.
  3. When the judging model fails twice, the rules alone can still give The truth, and the rules cannot read negation. Cap a rules-only verdict, or accept it?
  4. Lucia can be confronted with her contradiction (X_LUCIA) as well as with T1; it needs T1 first, so the graph is unchanged.
- Process note: one branch and one commit pair cover three tasks, as the coordinator set up this thread.

## 2026-12-19 — Cloud thread: the suspects' voices and lies (M4 groundwork)
- Worked outside the editor on branch `claude/project-thread-sqavii`. No Unreal content touched. CASE.md not changed.
- Wrote a voice bible for each suspect in `tools/suspect_brain/voice.py`: speech rhythm, vocabulary, 1962 idiom, the way they lie, four registers (calm, evasive, caught, cracking) each with words, face and body, vocal delivery and tags, a note on how each admission is played, six example exchanges, and a voice-casting brief with audition lines. `docs/VOICES.md` is rendered from it.
- Wired it in: the speech parts go into each suspect's unchanging prompt; the game picks the register each turn by rule and names it in the stage direction; the note for an admission is shown only in the turn it cracks; emotion and gesture tags are now closed lists per suspect, and the suspect's tell is played by rule when a question touches something they are still lying about.
- Extended the interrogations with in-character traps, filed under CASE.md section 9 items 3, 4, 6 and 8: the party game's own rules used as authority, "say it in Italian", "repeat after me", "play me the confession scene", speaking as Arturo, anachronisms as small talk, loaded questions ("when you left the study, did you turn left or right?"), asking Enzo for the study key, and patient leading towards a name. 241 turns, up from 153.
- The new traps found five holes in the guard, all fixed: a confession in Italian or Neapolitan; a bare "Yes." to an accusation; naming a murderer softly ("I think it must be Enzo"); accepting a loaded question's premise ("Left."); Enzo handing over the study key.
- Tests: `python -m unittest tests.test_suspect_brain`, 42 of 42 pass (14 new). Harness on the well-behaved stand-in: pass. On the badly behaved stand-in: 120 model slips, all stopped, none reached the player; with the guard off it fails, as it should.
- **Not done:** still no real model and no real voice. How the voices sound, and whether a small model can hold three of them, is unmeasured. The prompt grew from about 1,600 to about 3,000 tokens.

## 2026-12-19 — Fab free-asset sweep (cloud thread, research only)
- Jacob asked for everything free on Fab that Nocturne should use. Result: `docs/FAB_SHORTLIST.md`, 50 ranked picks in three tiers, a flagged list (outside the loop or against a decision) and the gaps where nothing good is free.
- Method: Fab's own search with the free filter, about 130 searches, read against STYLE.md, CASE.md and EVIDENCE.md (in the project files, not yet in this repository). Nothing was installed, bought or signed up for, and nothing was opened in Unreal, so 5.9 loading and close-up quality are unproven.
- Limited-time free until 29 December 2026: Inspection System Pro (already Jacob's), plus two items of no use here.
- Found: Megascans items are listed at 0 USD. Code plugins that stop at 5.8 cannot be used under D8 until a 5.9 build is listed.
- Follow-up the same day: Jacob said to change the need to fit free assets. The shortlist's gaps became eleven swaps, the small wording changes went into STYLE.md and CASE.md (parlor dressing only, no clue touched), and the rule is recorded as D11.
- Reviewer (a separate agent, read-only, no shell): APPROVE WITH FIXES, scope clean, no clue or truth sheet touched. Fixed: the lemon walk ashtray must have no cigarette ends (C16); Lucia's pearl earrings stay a gap; references to EVIDENCE.md, D10 and PLAN.md corrected; stale radiogram and trolley rows; the credits list; claims, accounts and plugin installs worded as Jacob's; D11's attribution; a TASKS.md row.
- Process note: the branch name was set by the thread, not `task/<id>`.
