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

## 2026-12-19 — Third session (M3 start)
- Jacob asked for the team to keep working without waiting on his M2 play test (D10). Three agents ran side by side with no editor access: art-agent (art plan), story-audio-agent (document texts and sound plan), art-agent (Meshy check).
- Meshy: not usable. Node.js and the Meshy CLI are not installed and there is no sign-in. Nothing generated. On the needs list.
- Fab: the editor can search Fab and install free listings, but only once Jacob is signed in to Fab. Free Megascans surfaces for plaster, terracotta, marble and wood are there.
- Geometry Script is not enabled in the project, so curved shapes (arches) cannot be modelled by script yet.
- Backed up Content and Config to `backups/pre-M3-20261219/`.
- level-builder: 26-surface material kit in Look A colours; first dressing pass of 205 pieces from boxes, cylinders and spheres (beams, skirting, door surrounds, shutters, curtains, balustrade with 89 balusters, hearth, mirror, shell path, bench, lamps and candles); 11 local lights to the art plan; exposure and grade tuned by eye in the game view (parlor -2.6, terrace -2.2, white balance 5000 K, lamps at 0.7 of plan).
- Found that the offscreen capture tool ignores the level's exposure, so beauty shots now come from the game view (`tools/unreal/capture_pie.py`).
- qa: walk test 5/5, play test 15/15, 120 fps in the dressed room.
- Settled small world facts (D11) and scheduled three layout fixes for M5 (D12) from the agents' findings.

## 2026-12-19 - Fourth session (M3, surfaces and evidence)
- Jacob signed in to Fab. Installed nine free Megascans surfaces at 2K and built a world-aligned master material so textures keep real size on scaled boxes; tints tuned in the game view.
- Jacob approved an editor restart. Enabled Geometry Script in Nocturne.uproject (original kept in backups/pre-M3-20261219). Its Python classes are named GeometryScript_*; arched door heads, frames and fanlights are now real meshes (tools/unreal/create_meshes.py).
- Tests after these changes: walk 5/5, play 15/15, 120 fps, worst frame 8.7 ms. Six beauty shots refreshed in checkpoints/M3.
- Plants: no free lemon tree on Fab. Placed Megascans lemons in a bowl and English ivy as the climber stand-in. Installed Megaplants Lavender by mistake of judgement: it needs the experimental Procedural Vegetation Editor plugin and raised a missing-plugin prompt; Jacob chose enable and restart. The lavender is unused so far.
- Jacob said yes to Node.js; installed the LTS with winget. Meshy still needs his sign-in.
- Jacob's direction on evidence (D14): wrote docs/EVIDENCE.md. Added his Inspection System Pro from Fab to the project.
- Jacob changed the AI route to the player's own API key (D13); M4 tasks planned.
- Examine view (M3-12): Inspection System Pro wired in by tools/unreal/setup_inspection.py (own controller BP_NocturnePlayerController, component on BP_Detective, Interact falls through to evidence when no suspect is hit). Programme (C01) and role cards (C02) placed by place_evidence.py with the PROPS_TEXT wording. tests/m3_evidence.py: 8 of 9; the Back key cannot be proven by injected input (the menu listens through CommonUI), so it is on Jacob's play-check list. The paper mesh still shows the asset's sample letter.
- Turned balusters from a revolved profile replace the 89 cylinders.
- Three cloud threads now cover clue connections and the accusation judge, the suspects' voice bibles, and the AI key providers. This thread keeps the editor, M3 and the physical evidence.
- Printed programme: tools/make_paper_texture.ps1 draws the card face, place_evidence.py imports it and applies it to the paper prop.
- Meshy: Jacob approved the device sign-in. Free plan, 100 credits. Generated a potted lemon tree and a 1950s armchair (preview 20 + texture 10 credits each, 60 spent, 40 left). Both look right in their thumbnails (checkpoints/M3/meshy-*.png), but the free plan returns no model files to download (model_urls is empty on finished tasks; Meshy's help pages say downloads of current-model output need a paid plan). Stopped spending. Third prop (bar trolley) not submitted. Also learned: the free plan runs one task at a time.
- Free Fab furniture (Jacob's suggestion after Meshy stalled): installed seven props, wired their materials with a new master `M_Prop_PBR` (`tools/unreal/setup_fab_props.py`), and swapped the boxy sofa, armchairs and trolley for real meshes in `dress_parlor.py` (boxes remain the fallback). Added loungers, a radio and a banker's lamp. Sources and licences in `docs/CREDITS.md`; six are CC BY and need a credits line. Tests after the swap: walk 5/5 at 119.7 fps, play 15/15, evidence 8/9 (same Back-key gap).
## 2026-12-19 — Cloud thread: suspect conversation brain (M4 groundwork)
- Worked outside the editor on branch `claude/project-thread-kwkpyi`, while the PC session worked on M3. No Unreal content or source touched.
- Built `tools/suspect_brain/` (Python, standard library only): the three truth sheets as data, game state, prompt builder, streaming guard, automatic notebook, confront and link rules, a local web server and a terminal chat. Model providers are swappable; the on-device route (D16, since replaced by D13) is the default target, through any llama.cpp or Ollama style server.
- Built `tests/interrogation/`: the scripted interrogations of CASE.md section 9 for all three suspects (153 turns), with a report of every slip and the exact lines.
- Tests: `python -m unittest tests.test_suspect_brain`, 27 of 27 pass. Harness on the well-behaved stand-in model: pass. On the deliberately badly behaved stand-in: 62 model slips, all stopped by the guard, none reached the player; with the guard switched off the harness fails, as it should.
- **Not done:** no real language model has answered a single line yet. No model or key was available in the cloud container. Everything about how a small model acts, and the 1.2 s target, is still unmeasured.
- The harness found one real hole while it was being built: a reply could leak its first sentences before the guard saw the slip in a later one. Fixed by checking risky replies whole before speaking.

## 2026-12-19 — Cloud thread: the player's own AI key (D13)
- Jacob changed the default: players paste their own key for Claude, OpenAI or Grok, at first launch or in Settings. Recorded as D13; D16 (on-device) is now the optional fallback. Worked on branch `claude/project-thread-7mym1q`. No Unreal content touched.
- Providers: Claude through Anthropic's own API and SDK, OpenAI and Grok through their chat format. All stream. Thinking is set as low as each model allows and the long prompt is cached, for the shortest wait before the first word.
- Model names and prices checked on each service's own pages today and kept in one file (`providers/catalog.py`). Two choices per service: "Best acting" and "Faster and cheaper".
- Every failure (bad key, no credit, slow down, no connection and seven more) becomes one plain card for the player. A failure the player must fix takes the turn back: nothing is spoken, learned or cracked. Passing trouble is covered by the suspect in character.
- Key storage: Windows Credential Manager, one entry per service. Nothing that the screens, the save game or the logs can read holds the key.
- The local helper gained the Settings calls (`/ai`, `/ai/test`, `/ai/save`, `/ai/select`, `/ai/forget`) and now refuses requests from web pages.
- Wrote `docs/AI_KEY_SETUP.md`: the first-launch prompt and Settings panel, wording, storage, error cards, and estimated cost per play-through (about 3 cents on the cheap models, $0.70 to $1.50 on the best ones).
- Tests: `python -m unittest tests.test_providers`, 48 of 48 pass against stand-in services at this point; the earlier 28 still pass; the interrogation suite still passes on the stand-in model.
- **Not done:** no real key was used, so no service has actually answered. The Windows key vault code has only run against a stand-in for the Windows calls. Section 8 of the spec lists what the first live run must confirm. The Unreal screens are not built.
- Found while checking prices: Claude, OpenAI and Grok give no free credit today, so "a free Grok key" will not run the game.
- Later the same day, three more asks from Jacob (all in D13): the cheap model is now the default on every service; the game starts with no key and falls back to the on-device AI (which does not ship yet, so for now that ends in a card pointing to Settings); and a free option was researched. Gemini's free allowance is the only one that is card-free and big enough, so Gemini is a fourth service tagged "Free", not pre-selected, with its terms caveats written beside it. Groq, OpenRouter and Cerebras fell short (figures in the spec).
- Merged main (the M5 connections and accusation work) into the branch. Tests: 123 of 123 passed across the three suites at that point.
- Merged main a second time (voice bibles and in-character traps). The longer prompts raised the cost estimates a little; the spec's table was regenerated.
- Reviewer (a separate agent, read-only, could not run tests): APPROVE WITH FIXES, scope clean. Fixed: a redirect could have carried the key to another address (redirects are now refused, and only HTTPS is allowed off this PC); Google's in-stream errors and cut-off replies escaped as crashes; a provider that could not be built crashed the Settings test call; the take-back replaced the suspect's state object and left fields out of its `done` event, which would have broken the interrogation harness on a live run; an accusation made while the judging AI was unreachable was counted and judged by the lenient rules alone (now it is not counted); Gemini's ordinary "slow down" was read as "out of credit"; Claude's retry behaviour did not match the spec (now one brief retry, like the others). Also: validation before saving a key, atomic settings writes, browser GETs refused, four tests tightened. Gemini moved out of D13 into proposal P2 for Jacob, and unproven claims in the spec are marked as such.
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
- Follow-up the same day: Jacob said to change the need to fit free assets. The shortlist's gaps became eleven swaps, the small wording changes went into STYLE.md and CASE.md (parlor dressing only, no clue touched), and the rule is recorded as D15 (renumbered from D11 when the branches met).
- Reviewer (a separate agent, read-only, no shell): APPROVE WITH FIXES, scope clean, no clue or truth sheet touched. Fixed: the lemon walk ashtray must have no cigarette ends (C16); Lucia's pearl earrings stay a gap; references to EVIDENCE.md, D10 and PLAN.md corrected; stale radiogram and trolley rows; the credits list; claims, accounts and plugin installs worded as Jacob's; D11's attribution; a TASKS.md row.
- Process note: the branch name was set by the thread, not `task/<id>`.

## 2026-12-19 - Fifth session (M3, free assets first)
- Jacob's rule (D15): fit the need to free assets. Picked from `docs/FAB_SHORTLIST.md` and installed: Candle VFX, Megascans longcase clock, wooden chair and ceramic pot, glass decanter, Free Shrubs Pack, Procedural Sea Waves and Wind, Advanced Glass Material Pack.
- Placed through `dress_parlor.py`: Niagara candle flames on every candle, the clock on the north wall, decanters on the trolley, scanned chairs at the card table, four terrace pots, and the lemon walk as shrubs hung with scanned lemons. `place_audio.py` adds sea and wind beds (levels unheard, a first guess).
- Merged main three times (PRs 4, 6, 7) into the dressing branch, resolved conflicts in the logs, and renumbered the free-assets decision to D15. Merged the M3-02 branch (PROPS_TEXT, AUDIO_M3).
- Tests after all of it: walk 5/5 at 119 fps, play 15/15, evidence 8/9 (Back key still unproven).
- Not done from the shortlist: Game Animation Sample (M4, large), bougainvillea (a texture sheet, not a plant), the used ashtray (must be ash only, no ends).
- Role cards (M3-07): printed textures from `make_paper_texture.ps1`; three cards on the table, the Assassin's stays with Enzo.
- Close-up review at 50 cm: Fab and Megascans pieces pass; decanters, ice bucket, mantel candelabras, bookcase and mantel clock are placeholders.
- Reviewer (separate agent, read-only): APPROVE WITH FIXES. Fixed: role card count against CASE.md, `dress_parlor.py` rerun safety and pre-checks, `place_audio.py` now saves, TASKS statuses, D10b renumbered D16, red wording in PROPS_TEXT, stale screenshots removed. Open: test clean-up on a failed game start; the bench ashtray moves to M5.
- Director calls on connection and accusation rules recorded as D17.
- Tests after the fixes: walk 5/5 at 118 fps, play 15/15, evidence 8/9. `checkpoints/M3.md` written; waiting for Jacob.

## 2026-12-20 — Cloud thread: the in-world documents and story beats (M5 groundwork)
- Worked outside the editor on branch `claude/project-thread-d3wki6`. No Unreal content touched. CASE.md not changed.
- Wrote all the game's fixed text as data in `data/story/`: `evidence.json` (18 examinable things for the 15 found clues, with what is on them, what is seen up close, the notebook line and the questions each points to, plus 3 proposed pieces of dressing), `scenes.json` (the opening, the night's captions, the accusation, five endings and the dawn; 140 beats), `ambient.json` (61 short lines for walking up, passing, silence and leaving, tied to what has come out and to the hour), `ui_text.json` (interface words, subtitle rules, 31 sound captions).
- `tools/story/` loads it, picks ambient lines and scene beats for a game state, splits speech into subtitle cues (two lines of 42), and writes nine DataTable CSVs to `data/story/csv/` and the readable `docs/STORY_TEXT.md`.
- `tests/test_story_text.py`, 35 tests: notebook and ask-about lines are the ones in EVIDENCE.md; letters match PROPS_TEXT.md; C01 and C02 match what `place_evidence.py` already built; no object names its owner; Duvall and the sum only on C12; every written suspect line passes the live guard in the state it is allowed in; the only confession is Enzo's in "The truth"; the opening never mentions the terrace doors, the note or the cufflinks; times are CASE.md's; cues fit; tables are current.
- Details the case does not fix are listed as proposal P3 in DECISIONS.md (how the police are called, dawn with no accusation, Arturo heard once, epilogue cards, three readable pieces of dressing).
- Reviewer (a separate agent, read-only, no shell, so it ran no tests): APPROVE WITH FIXES, no contradiction with CASE.md found. Fixed: three "Ask about" lines now wait for what they take for granted (Lucia's sighting, Enzo's cigarette, the gold pair at dinner); a conclusion cut from the ashtray text; proposed beats really are left out by default; no police bodies in the dawn staging; P3 says which items are optional. Tests after the fixes: 35 of 35, whole suite 179.
- **Not done:** nothing is in the editor. The CSVs have not been imported into Unreal, and `place_evidence.py` still carries its own copy of C01 and C02 (a test keeps the two the same). No line has been voiced. The judge does not yet report which pillar was missing, which the "Enough" epilogue needs.

## 2026-12-20 — Cloud thread: story text into Unreal, and a read against the voice bibles
- PR 10 (story text as data) merged to main. Proposal P3 stays switched off for Jacob's list.
- `tools/unreal/import_story.py`, for the PC session to run in the editor: makes an Inspection System Pro data asset (title and pages) for each of the 9 evidence documents, and a DataTable in `/Game/Nocturne/Data/Story` for each of the nine CSVs. It places nothing and changes no level. The row structs are listed with their fields in `tools/story/build.py` (`SCHEMA`).
- **Not run in the editor.** Dry-run only, against a stand-in (`tests/test_story_import.py`, 10 tests). Two limits believed, to confirm in the editor: stock editor Python cannot add fields to a Blueprint struct, so the eight row structs must be made first (the script lists exactly what is missing and is run again; the project's own struct tool may lift this); and it has no call to fill a String Table, so interface words and captions are DataTables instead. Proposed text (P3) is left out of the import unless switched on.
- Read every written line against `docs/VOICES.md`. Four lines changed: Nico's first line of the night was brief while he is hiding something (he never is); Enzo gave a bare order at the discovery and a curt line after E4 (his courtesy never drops); one of Lucia's lines was sorry for herself out loud. Five checks added so these rules hold from now on (Enzo never exclaims, swears, pleads or cracks for more than a beat; Lucia has no Italian when cold; Nico has no Neapolitan when the truth is coming out; each uses their own word for the detective; gestures fit the emotion).
- Reviewer (separate agent, read-only, ran no tests): APPROVE WITH FIXES, no leak, scope clean. Fixed: a stale build now stops the import; saves and loads are checked and read back; a failed table import is reported as unsaved; proposed text is filtered out of the tables too; the dry run now covers failure, stale files and assets that already exist.
- Tests: story text 40 of 40, import dry run 10 of 10.


## 2026-12-20 — Cloud thread: the rooms beyond the parlor (M5 groundwork)
- `docs/ROOMS.md`: layout with true dimensions, evidence positions, night lighting and a free-asset dressing list for the lemon walk, the garden steps, the dinner table (the three fixes of D12), the service passage with the fuse cupboard, and the study.
- Editor scripts, Blueprint-only (editor Python): `villa_kit.py` (shared helpers), `build_grounds.py`, `build_service_passage.py`, `build_study.py`, each with a values file. Every dressing piece uses a free Fab or Megascans mesh when installed and a version built from shapes when not (D15).
- The study script is kept as reference only: the session on Jacob's PC is building the study in the editor.
- Layout calls made for the story: lemon trees on the sea side so the moon throws their shadow across the path; Lucia's bench 16.4 m from the ashtray, shaded by the end wall; Nico's sightline from the steps to the study doors cleared (one M3 pot removed); the ashtray built from shapes so it can never hold a cigarette end (C16); every fuse in place (the cupboard is not a clue).
- Tests: `tests/rooms/test_rooms.py`, 10 checks against a stand-in for the `unreal` module: scripts run with and without the free meshes, rerun cleanly, sightlines, moon shadow, walkability, no light east of the parlor. **Nothing was run in Unreal.** No screenshot yet, so by the team rule this is not done.
- Reviewer (a separate agent, read-only, no shell): APPROVE WITH FIXES. Applied: no invented facts (where Nico smoked, a still-burning candle), study doors look shut before R1, honest wording on what the dry run shows, kerb too high to step onto, a retaining wall under the west terrace, a main fuse carrier in place of a switch, corrected numbers.
- Director's calls recorded as D18: the service passage stays shut and its script is not run; the study candle is out; Lucia's bench moved into moonlight (the pergola is gone).

## 2026-12-20 — Cloud thread: around the villa, and lighting per room (M5 groundwork)
- `build_vista.py`: sea all round, the cliff under the villa, a rock arm and cove, the jetty (a set for the detective's alibi in the opening, and where the police launch arrives), six fishing lamps, Capri as three dark hills with 80 lights 2 km north. Marks for the opening, the dawn and three cameras.
- `build_room_post.py` and `docs/LIGHTING.md`: locked exposure and grade for the lemon walk, garden steps and jetty, and one table of every room's sources, colour, shadow lights and exposure.
- Geography call: CASE.md puts the island south of Capri and the terrace faces south, so Capri is seen from the jetty only, not from the terrace or the garden steps. The terrace gets the moon's path and the fishing lamps.
- Reviewer (separate agent, read-only): REJECT on the first pass. Fixed: the rock arm buried the jetty and hid Capri (it now runs east of the jetty, which moved 30 m west); a camera mark that faced a wall is gone; outdoor exposure volumes rank below the rooms'; the jetty is a set for the opening, not a player start; Capri moved to 2 km; east and west labels on the jetty. New checks for each.
- Tests: 12 dry-run checks pass: straight lines from the jetty end to a terrace lantern and an arch clear the balustrade, 64 of 80 Capri lights are in view, no rock above the deck. **Nothing was run in Unreal.**
