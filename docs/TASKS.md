# TASKS.md

Status: `todo` · `doing` · `review` · `done` · `blocked`. Each task gets a branch `task/<id>-<slug>`.

**Editor lock:** director (PC session), M4 and M5 build, since 2026-12-19.

## M1 — Case and look

| Id | Task | Owner | Status | Notes |
|---|---|---|---|---|
| M1-01 | Verify editor connection (list toolsets) | director | done | Port clash with an empty editor fixed by Jacob; server answers as project "Nocturne", ~128 toolsets |
| M1-02 | CLAUDE.md, docs skeleton, checkpoints/ | director | done | |
| M1-03 | Six subagents in .claude/agents/ | director | done | |
| M1-04 | PLAN.md, M1–M8 with "done means" tests | director | done | |
| M1-05 | CASE.md: true story, timeline, evidence, reveal graph, truth sheets, accusation rubric | story-audio-agent (director drafted) | done | |
| M1-06 | CASE.md consistency check | qa-agent | done | PASS WITH FIXES; 13 issues found and fixed |
| M1-07 | PITCH.md, one page | story-audio-agent (director drafted) | done | |
| M1-08 | STYLE.md style sheet | art-agent (director drafted) | done | |
| M1-09 | Two looks board + screenshots | art-agent (director drafted) | done | docs/looks/looks.html; checkpoints/M1/*.png |
| M1-10 | Scope review of all M1 docs | reviewer | done | Director's review against the scope rule: nothing outside the loop. The reviewer agent file only loads in the next session |
| M1-11 | checkpoints/M1.md | director | done | |

## M2 — Walkable blockout of the parlor

| Id | Task | Owner | Status | Notes |
|---|---|---|---|---|
| M2-01 | Git repo, M1 commit, GitHub remote, backup of the Unreal project before editor work | director | done | `main` is on github.com/jacoboelsner-maker/Nocturne; backup in `backups/` (not in Git) |
| M2-02 | Greybox level `Lvl_Parlor`: parlor, terrace, sea, blockers, night lighting | level-builder | done | `tools/unreal/build_parlor_blockout.py`, 48 boxes; layout follows the rooms described in CASE.md (sizes chosen by the level-builder) |
| M2-03 | Player: walk, look, Interact input, no jump, 80° camera, game mode | gameplay-engineer | done | `BP_Detective`, `BP_NocturneGameMode`, `IA_Interact` |
| M2-04 | Placeholder suspect, interview camera, interview UI with a typed line and a canned reply | gameplay-engineer | done | `BP_Suspect`, `WBP_Interview` |
| M2-05 | Automated tests: play test, walk coverage, frame rate | qa-agent | done | `tests/m2_pie_smoke.py` 15/15, `tests/m2_walk_fps.py` 5/5; results in checkpoints/M2/*.json |
| M2-06 | Real key-press test through the editor's UI automation | qa-agent | blocked | Failed three times (see PROGRESS); dropped for now, the input paths are tested another way |
| M2-07 | Scope and quality review of M2 | reviewer | done | APPROVE WITH FIXES; fixes applied, two items carried forward (below) |
| M2-09 | Carried forward: Interact trace must be blocked by walls (before M5); a Leave button in the interview (M4); script the hand-made editor steps | gameplay-engineer | done | From the M2 review Done 2026-12-20: evidence needs a clear line of sight; the Leave button exists. |
| M2-08 | Screenshots and checkpoints/M2.md | director | done | |

## M4 — One living suspect: Lucia (in the editor)

Started 2026-12-19 on Jacob's go-ahead ("Do whatever you think looks good"). Branch `task/M4-01-lucia-live`.

| Id | Task | Owner | Status | Notes |
|---|---|---|---|---|
| M4-01 | Live interview: the interview screen sends the player's words to the suspect brain and shows the answer as it arrives | gameplay-engineer | reviewed | `bridge.py`, `bp_suspect_live.dsl`; `tests/m4_live_interview.py` 14 of 14 on the stand-in model, with Notebook and Leave buttons on the interview screen. Open from review: no unit tests for the `/bp` routes |
| M4-02 | Key screen: opens at the start with no key saved and on F2; tests a key before saving it | gameplay-engineer | reviewed | `tests/m4_key_screen.py` 6 of 6. Key path reviewed and sound. No real key has been through it |
| M4-03 | Notebook: Tab opens it; it writes itself from answers and from examined evidence | gameplay-engineer | reviewed | `tests/m4_notebook.py` 8 of 8. Open from review: the notebook page overlaps the interview panel; the examined item is found by view direction, not from the examine system |
| M4-04 | Confrontation stubs: games start holding T1, C07 and C09 (PLAN.md M4) | gameplay-engineer | reviewed | `server.py --stub`, off by default, announced loudly when on; the editor start-up passes it. Removal is M5-03 |
| M4-05 | The brain starts with the editor, on the Python inside Unreal Engine | gameplay-engineer | review | The reviewer found the start-up script did not parse; fixed. Not yet proven by a real editor restart |
| M4-06 | Lucia as a MetaHuman in place of the grey stand-in | art-agent | blocked | Needs "MetaHuman Creator Core Data" installed from the Epic Games Launcher (asked 2026-12-19) |
| M4-07 | First run on a real model: first-word times over 50 turns, Lucia's interrogation suite | qa-agent | blocked | Needs a key typed into the game by Jacob (same as M4-P6) |
| M4-08 | Voice, lip sync, and face and body from the emitted tags | story-audio-agent, gameplay-engineer | todo | No voice source is chosen or connected; options go to Jacob at the checkpoint |
| M4-09 | Windows fixes for the brain's unit tests | qa-agent | reviewed | 144 run, all pass, 11 skipped |
| M4-10 | M3 leftovers carried in: box props, sound levels, bench ashtray | level-builder, story-audio-agent | doing | Done: bookcases with books, antique desk, round card table, mantel clock (free Fab). Coffee table, the radio's cabinet and the mantel candelabra are modelled by script (M5-P17), waiting for a run in the editor. Left: sound levels |
| M4-11 | Reviewer pass, screenshots, checkpoints/M4.md | reviewer, director | doing | First review 2026-12-19: approve with fixes; fixes 1, 3, 4, 5, 6 and part of 7 applied the same night |
All M4 tasks share the branch `task/M4-01-lucia-live` (one commit per task): they all edit the same few Blueprints, so separate branches could not be merged by tool. Director's call, noted by the reviewer.

## M5 — carried forward

| Id | Task | Owner | Status | Notes |
|---|---|---|---|---|
| M5-03 | Remove the M4 starting stubs (`--stub` in `init_unreal.py`, the tests and `server.py`) once the study and Nico exist | gameplay-engineer | done | CASE.md: C07 can only be found after L1 Done 2026-12-20: the editor starts the brain with no starting items; tests seed through /give, which needs --test. |

## M4 groundwork (outside the editor, done in parallel with M3)

| Id | Task | Owner | Status | Notes |
|---|---|---|---|---|
| M4-P1 | Suspect conversation brain, engine-agnostic: truth sheets as data, state, prompts, guard, notebook, confront rules, swappable model provider (local model first, D16; the player's own key is D13) | gameplay-engineer (cloud thread) | review | `tools/suspect_brain/`; 27 unit tests pass; not yet run on a real model |
| M4-P2 | Scripted break-the-suspect interrogation harness (CASE.md section 9) | qa-agent (cloud thread) | review | `tests/interrogation/`; passes on the stand-in models only; a live run needs a local model |
| M4-P3 | Voice bibles for Lucia, Nico and Enzo, wired into the suspects' prompts: rhythm, vocabulary, 1962 idiom, four registers with face and body cues, example exchanges, casting briefs | story-audio-agent (cloud thread) | review | `tools/suspect_brain/voice.py`, rendered to `docs/VOICES.md`; not yet heard on a real model or a real voice |
| M4-P4 | In-character traps for the interrogation harness (the game's own rules, quoting and translating, loaded questions, anachronisms as small talk, patient leading) and the guard fixes they forced | qa-agent (cloud thread) | review | 241 turns, up from 153; stand-in models only |
| M4-P5 | Player's own AI key (D13): Claude, OpenAI, Grok and Gemini providers (cheap model by default, on-device fallback when no key) with streaming, plain-language errors, Windows key storage, Settings endpoints, cost estimate; spec for the first-launch prompt and Settings screen | gameplay-engineer (cloud thread) | review | `tools/suspect_brain/providers/`, `player_ai.py`, `keystore.py`, `docs/AI_KEY_SETUP.md`; 57 tests against stand-in services pass; reviewer: approve with fixes, applied; no real key used yet, so not done until M4-P6 |
| M4-P6 | First live run on a real key: the checks in `docs/AI_KEY_SETUP.md` section 8, then the interrogation suite on both models of each service | qa-agent | todo | Needs a key from Jacob for at least one service; a free Gemini key would do for a first run |
| M4-P7 | Build the first-launch key prompt and the Settings panel in Unreal to the spec | gameplay-engineer | doing | First cut built as M4-02 below; the full panel (four large choices, model choice, remove key) follows the first live run |
| M4-P8 | The suspects' voice and face outside the editor (D21): a free on-device voice with per-suspect settings from the casting briefs, lip sync from the voice model's own timings, blinks, eyes, head and the flinch when caught, a sentence-by-sentence pipeline that cuts the opening at its first comma, a local server Blueprints can poll, a terminal player, latency runs; research and the PC steps | gameplay-engineer with story-audio-agent (cloud thread) | awaiting editor run | `tools/suspect_voice/`, `docs/VOICE_PIPELINE.md`, `tests/test_suspect_voice.py` (66 tests, 4 of them only with the voice model), `tests/voice/reports/kokoro/report.md`. Reviewer on pull request 22: APPROVE WITH FIXES, scope clean; fixes applied, and a second pass confirmed all five must-fix items in the code with one wording fix, also applied (see PROGRESS). Timed in a cloud machine only. **No voice has been heard and nothing has run in Unreal**, so by the team rule this is not done. Done means: steps 1 to 12 of VOICE_PIPELINE.md section 6 on the PC, someone has listened to the auditions, and M4's video and timing checks pass |
| M4-P9 | Editor side of the voice and face: run `probe_voice_face.py` and `setup_voice_face.py`, build the poll loop, clip queue and curve reader in BP_Suspect, the Modify Curve nodes in the face animation blueprint | gameplay-engineer (PC session) | todo | VOICE_PIPELINE.md section 6, steps 5 to 11; `tools/suspect_voice/player.py` is the reference to port |
| M4-P10 | Listen to the audition clips and tune `casting.py`; body animations for the gestures (hands, lighter, glass, posture) under the names in VOICES.md | story-audio-agent, art-agent | todo | Auditions: `python -m tools.suspect_voice.audition`; a cloud-rendered set is in the project files, `voices/audition/` |
| M4-P11 | Carried forward from the voice review: the brain's own server (`tools/suspect_brain/server.py`) still returns the guard's stopped words, in `/state` (`guard_log`) and in `guard` events from `/turn` (`sentence`). The voice server hides both. Either strip them there too, or make sure the game and D20's launcher start `tools.suspect_voice.server` | gameplay-engineer (cloud thread) | review | Stripped there too: one rule (`for_the_game`, `state_for_the_game`) now lives in `tools/suspect_brain/server.py` and the voice server uses it. A `guard` event carries rule and severity only; `/state` leaves `guard_log` out; QA reads both in process. Test `test_game_server_never_returns_words_the_guard_stopped`. Reviewer (subagent, read-only): APPROVE WITH FIXES, applied. Both leads the reviewer left were closed the same day: the plain `POST /accuse` route answers with the outcome only (`verdict_for_the_game`, same rule as `/bp/accuse`), and a fault's message no longer travels in `error` (its kind only) |
| M4-P12 | The people's look: MetaHuman spec for Lucia, Nico, Enzo and Arturo's body, wardrobe from free pieces, pearl earrings and cufflinks as made pieces (`docs/CHARACTERS.md`) | art-agent (cloud thread) | review | `tools/unreal/character_values.py`, `probe_metahuman.py`, `build_characters.py`, `dress_characters.py`; 15 dry-run checks pass; reviewer: APPROVE WITH FIXES, 8 must-fix applied; **nothing made in MetaHuman Creator yet**, so not done. Needs Core Data and the editor signed in to MetaHuman (Jacob) |
| M4-P13 | Nico's fingertip stains and bitten nails; the ligature marks on Arturo's neck (C05) (`docs/CHARACTERS.md` section 5) | art-agent | todo | Small decals or painted texture; needs the MetaHumans built first |
| M4-P14 | The free AI on the player's PC (D36): Ollama as a provider and as what answers with no key (gemma4:12b, thinking off, 8,192 tokens of memory, loaded when the helper starts, never a question waiting on a load), four plain cards for what can be missing, a closing reminder and reply tidying for a small model, the state for Settings (`/ai/local`, `/bp/local`) | gameplay-engineer (cloud thread) | review | `providers/ollama.py`, `tests/test_ollama.py` (32 tests against a stand-in Ollama). Reviewer on pull request 38: APPROVE WITH FIXES, scope clean; the four must-fix items were applied with a test each (see PROGRESS). **No model has been measured**: not done until the PC runs `python -m tests.interrogation.run --provider local` and an interview in the game |

## M5 groundwork (outside the editor, done in parallel with M3)

| Id | Task | Owner | Status | Notes |
|---|---|---|---|---|
| M5-P1 | Connect and reveal, engine-agnostic: the 16 clue pairs CASE.md states, contradictions and deductions in the notebook, confronting Lucia with her contradiction, a reveal-graph walker | gameplay-engineer (cloud thread) | review | `case_data.LINKS`, `engine.link`, `graph.py` |
| M5-P2 | The accusation: written rubric from CASE.md section 8, rule checks that cap the judging model, four outcomes, one retry | gameplay-engineer (cloud thread) | review | `accusation.py`, `engine.accuse`, `/accuse` on the local server; not yet run with a real model as judge |
| M5-P4 | Scope and correctness review of M5-P1 to P3 | reviewer | done | APPROVE WITH FIXES, scope clean; the eight must-fix items applied (see PROGRESS) |
| M5-P3 | Tests: reveal-graph and random-play checks, the play-through bot from opening to accusation, 20 prepared accusations, 12 attempts to game the judge | qa-agent (cloud thread) | review | `tests/test_case_loop.py` (45 tests), `tests/playthrough.py`, `tests/accusations.py` |

| M5-P5 | Rooms beyond the parlor: design (`docs/ROOMS.md`) and editor build scripts for the lemon walk, garden steps and dinner table (D12), the service passage with the fuse cupboard, and a reference study | level-builder (cloud thread) | review | `tools/unreal/build_grounds.py`, `build_service_passage.py`, `build_study.py`, `villa_kit.py`; dry-run checks in `tests/rooms/` pass; reviewer (subagent, read-only): APPROVE WITH FIXES, fixes applied; **not yet run in Unreal**, so not done |

| M5-P6 | Around the villa: the cliff, the cove and a jetty set (the alibi in the opening, the dawn launch), fishing lamps, Capri's lights (`docs/ROOMS.md` section 5); night lighting and grade per room (`docs/LIGHTING.md`) | level-builder (cloud thread) | review | `tools/unreal/build_vista.py`, `build_room_post.py`; dry-run checks pass; **not yet run in Unreal**, so not done |
| M5-P7 | Close-up dressing pass: what the camera sees within one metre in interviews and at each piece of evidence, from free assets (`docs/CLOSEUPS.md`) | art-agent (cloud thread) | review | A list only; the three interview places in the parlor are a proposal; **nothing placed or seen in Unreal** |
| M5-P8 | The cinematic camera: interview grammar and rigs for the three places, Level Sequences for the opening and the dawn (`docs/CAMERA.md`) | level-builder (cloud thread) | review | `tools/camera/director.py`, `tools/unreal/build_interview_cameras.py`, `build_sequences.py`; dry-run checks pass; **not yet run in Unreal**, so not done. Wiring the grammar into the game and binding people to the sequences are owed |
| M5-P10 | Rebuild the cufflink by the study desk (C06) from the stopper recipe (`STOPPER` in `tools/unreal/character_values.py`) so it matches the pair on Nico (C15) | level-builder (PC session) | done | C06 is lathed to the same three shapes, and since the study scripts were merged Nico's pair uses the same `MI_Gold`. Seen in the level for C06 only; Nico's pair waits for his MetaHuman |
| M5-P14 | Wire the study's hall door into the opening: hide actors tagged `STUDY_HALL_SHUT` and show `STUDY_HALL_OPEN` from shot A7 to the end of `SEQ_Opening_B`, put them back at 23:10 (D22). Rerun `build_study.py` and `build_sequences.py` first: the open state and the restaged marks are not in the level yet | gameplay-engineer (PC session) | todo | `docs/ROOMS.md` section 3, `docs/CAMERA.md` section 4 |
| M5-P15 | One study script: `build_study.py` is now the script the level was built with, with the earlier reference version folded in; `build_study_built.py` is gone. Opening shots A7 and B restaged to the built room. Two clue places (C06, C09) differ from the case and wait for the director | level-builder (cloud thread) | review | `tests/rooms/test_rooms.py` (14 checks), `tests/camera/test_camera.py` (19), `tests/characters/test_characters.py` (15) pass as dry runs; not run in Unreal. Reviewer (subagent, read-only, could not run anything): APPROVE WITH FIXES, fixes applied (Enzo's mark out of the wall, the doorway behind Lucia in B1, study shots checked against the furniture blockers, stale exposure note) |
| M5-P16 | Shell (C11), ash (C12) and brandy glass (C07) remade as modelled props for the examine view: fragments and grit, a heap of paper ash with thin flakes, a glass with brandy and a lipstick print | art-agent (cloud thread) | review | Reviewer (subagent, read-only): APPROVE WITH FIXES, applied (ash no longer has cigarette-shaped pieces, materials assigned by exact part name, two wordings). In `build_study.py`; dry-run check in `tests/rooms/test_rooms.py`; shapes seen only in a render outside Unreal. PC session to rerun `build_study.py` then `place_grounds_evidence.py`, check `glass_parts` is 3 and look at the three in the examine view |
| M5-P17 | Parlor props that were still boxes, modelled by script: mantel candelabra (turned brass stem, hoop arms, cups, three tapers), coffee table (rounded marble top, brass band, walnut apron, tapered legs) and the radio's cabinet (walnut, tapered legs, two doors with brass pulls; the Fab radio moves onto it from the desk, as D15 and CASE.md have it) | art-agent (cloud thread) | review | Reviewer (subagent, read-only, ran nothing): APPROVE WITH FIXES, applied (the heavy Fab coffee table is not used; the west piece is a cabinet, not a second radio set; the greybox shows again when the meshes are missing). `prop_shapes.py` + `create_prop_meshes.py` (Geometry Script, as `create_meshes.py`), placed by `dress_parlor.py`, which falls back to the boxes while the meshes are missing. Dry-run check in `tests/rooms/test_rooms.py`; shapes seen only in a render outside Unreal. PC session to run the two scripts, rerun `dress_parlor.py` and the room scripts, and look: flat tops (`SLAB_REVERSE`), the door pulls face the room, the radio and its hum sit on the cabinet, and the Fab candelabra beside it (placed with its base at 62, tuned before) still stands on the top at 90 |

## Across milestones
| ID | Task | Owner | Status | Notes |
|---|---|---|---|---|
| X-1 | Sweep Fab for free assets and systems; ranked shortlist, flagged list, swaps where a need changes to fit a free asset (D15) | art-agent (cloud thread) | review | `docs/FAB_SHORTLIST.md`; reviewer: APPROVE WITH FIXES, fixes applied; nothing opened in Unreal yet |
| X-2 | All story text as data: every examinable document, the opening, the night's captions, the accusation and five endings, the dawn, ambient lines, interface words, subtitles and sound captions; engine tables and checks against CASE.md | story-audio-agent (cloud thread) | done | `data/story/`, `tools/story/`, `tests/test_story_text.py` (40 tests), `docs/STORY_TEXT.md`; reviewer APPROVE WITH FIXES, the six must-fix items applied; proposal P3 waits for Jacob |
| X-3 | Unreal import script for the story text (evidence documents, nine DataTables) and a read of every line against the voice bibles | story-audio-agent (cloud thread) | awaiting editor run | Reviewer APPROVE WITH FIXES, fixes applied. Done means: run in the editor with `ok: true`, and a screenshot of one new document and one table. `tools/unreal/import_story.py`, not yet run in the editor; needs eight row structs made first (`SCHEMA` in `tools/story/build.py`); `tests/test_story_import.py` |

## M3 — The parlor at final quality

| Id | Task | Owner | Status | Notes |
|---|---|---|---|---|
| M3-01 | Art plan: surfaces, architecture, props, lighting, budget | art-agent | done | docs/M3_ART_PLAN.md |
| M3-02 | In-world document texts and the sound plan | story-audio-agent | review | docs/PROPS_TEXT.md, docs/AUDIO_M3.md; director to check the new small details |
| M3-03 | Material kit, first dressing pass, Look A lighting and grade | level-builder | done | tools/unreal/create_materials.py, dress_parlor.py; 205 pieces from simple shapes; tests pass at 120 fps |
| M3-04 | Meshy background props (incl. lemon trees: none free on Fab) | art-agent | blocked | Signed in; lemon tree and armchair generated, but the free plan releases no model files. Replaced by free Fab assets for furniture (M3-06); lemon trees still have no source |
| M3-05 | Megascans surfaces and plants from Fab | level-builder | done | Nine surfaces on a world-aligned master (create_surface_materials.py); lemons and a climber placed by dress_parlor.py |
| M3-06 | Arched French doors, real furniture and prop shapes | level-builder | doing | Arches and balusters done (create_meshes.py). Sofa, armchairs, card chairs, trolley, loungers, clock, radio and lamp are free Fab meshes (setup_fab_props.py, docs/CREDITS.md). Card table, desk and bookcases are free Fab meshes since M4-10. Coffee table and the radio's cabinet: M5-P17 |
| M3-07 | Clue props with readable text (C01 programme, C02 cards) | art-agent | done | Programme printed; three role cards on the card table, the Assassin's is with Enzo (place_evidence.py) |
| M3-11 | Physical evidence plan: each clue, where it lies, the questions it points to | director | done | docs/EVIDENCE.md, D14 |
| M3-12 | Examine view: pick up and read C01 and C02 in the parlor with Jacob's Inspection System Pro | gameplay-engineer | review | 8 of 9 checks; Esc by real key unproven. Notebook hook is a log line until M4. The bench ashtray (ash only, no ends) is not placed yet and moves to M5 with the study clues |
| M3-08 | Sound: ambience and spot sounds in the level | story-audio-agent | doing | Free Fab sea and wind beds placed (place_audio.py), unheard. Crickets, clock chime and music have no source: ElevenLabs and Suno are not connected |
| M3-13 | Free sound and music in place of ElevenLabs and Suno: sources with licences, the studio's own score and stingers, a map per room and loop moment, an Unreal import and mix script | story-audio-agent (cloud thread) | review | `docs/AUDIO_MAP.md`, `tools/unreal/audio_manifest.json`, `tools/unreal/import_audio.py`, `tools/audio/render_music.py`, `art/audio/original/`; nothing heard and nothing run in Unreal yet |
| M3-09 | Tests, 50 cm close-up review, reviewer pass | qa-agent, reviewer | done | Walk 5/5, play 15/15, evidence 8/9; reviewer APPROVE WITH FIXES, fixes applied |
| M3-10 | Screenshots and checkpoints/M3.md | director | done | Waiting for Jacob's go-ahead |

## M4, planned early (from D13 and D14)

| Id | Task | Owner | Status | Notes |
|---|---|---|---|---|
| M4-01 | Key-entry screen: the player pastes their own Claude, GPT or Grok key; stored on their PC only | gameplay-engineer | todo | D13 |
| M4-02 | Conversation engine: add Anthropic's API beside the OpenAI-format route; on-device stays as fallback | conversation-engineer | todo | Pull the engine from main first |
| M4-03 | Notebook: examined evidence becomes entries with Ask-about lines; entries can be presented to Lucia | gameplay-engineer | todo | docs/EVIDENCE.md |

## UI, across M4 and M5 (cloud thread)

| Id | Task | Owner | Status | Notes |
|---|---|---|---|---|
| UI-01 | Mockups and spec of the loop's screens in Look A | director (cloud) | done | Reviewer: APPROVE WITH FIXES, nine findings: eight fixed, one (how a compile failure is detected) noted in UI_SPEC.md 9 for the first run. docs/ui/mockups.html, docs/UI_SPEC.md |
| UI-02 | Import the four fonts and restyle the five existing screens in place | gameplay-engineer (PC session) | done | tools/unreal/import_ui_fonts.py, then style_ui.py. Never run in Unreal Done on the PC 2026-12-20. |
| UI-03 | Build the title and pause screens and wire them to BP_Detective | gameplay-engineer (PC session) | done | tools/unreal/build_ui.py. Graph files never compiled. Includes updating the in-game tests to click Begin on the title first (UI_SPEC.md 9.5); not done until qa-agent is green Done on the PC 2026-12-20. |
| UI-06 | Build the three-step accusation and the ending card, point the notebook's Accuse at them, update the accusation test | gameplay-engineer (PC session) | done | build_ui.py, then wbp_ending.dsl, wbp_accusation.dsl, wbp_notebook_ui.dsl (UI_SPEC.md 4.6, 4.7, 9). Never run in Unreal. The old WBP_Accuse stays as the way back Done on the PC 2026-12-20; tests/m5_accuse.py 12 of 12. |
| UI-07 | Interview panel grows upward with a long answer instead of cutting it off | director (cloud), then PC session | done | In layout.py and restyle.json; needs `style_ui.py` rerun with ONLY = ['WBP_Interview'] and a screenshot of a seven-line answer; the run must report `skipped: []` (a refused auto-size would leave the panel 360 high without saying so). Not run in Unreal Done on the PC 2026-12-20: restyled and photographed with a long answer. |
| UI-04 | Notebook rows show their "ask about" leads from /bp/entries | gameplay-engineer (PC session) | done | Route exists and is tested; the widget does not call it yet Done 2026-12-20 through /bp/items (short line and leads, D27). |
| UI-05 | Screenshots of the restyled screens against frames 02, 03, 09, 12 | qa-agent | done | After UI-02 tests/m5_screens.py photographs every screen; nobody has compared them with the frames by eye. |

## Build, test and release automation (cloud thread, outside the editor)

| Id | Task | Owner | Status | Notes |
|---|---|---|---|---|
| B-1 | GitHub Actions: every Python test, interrogation, play-through and accusation run on every pull request, on Linux and Windows | qa-agent (cloud thread) | review | `.github/workflows/tests.yml`, `tools/ci/run_python_tests.py`. Found and fixed three provider tests that failed on Windows only |
| B-2 | Windows packaging script (RunUAT, Shipping and Development, Blueprints only) | qa-agent (cloud thread) | review | `tools/build/package.ps1`. Dry-run on GitHub against a stand-in engine; **not yet run on the PC with the real engine** |
| B-3 | In-editor test runner, fly-through 60 fps test, nightly screenshots, packaged-game start-up and 1440p frame-rate check | qa-agent (cloud thread) | review | `tools/build/editor_tests.ps1`, `packaged_check.ps1`, `tests/perf_flythrough.py`, `tests/editor_tests.json`, `tools/build/shots.json`. Same caveat |
| B-4 | One-command nightly with a report | qa-agent (cloud thread) | review | `tools\nightly.cmd`, guide in `docs/BUILD.md` |
| B-5 | First real nightly on the PC: `tools\nightly.cmd -Quick`, then the full run; fix what the real engine rejects | qa-agent (device thread) | doing | Needs the editor lock. Camera positions in `shots.json` are from the blockout's coordinates and want an eye Quick nightly passes on the PC (2026-12-20). The full run needs the packaged build, which needs Windows build tools. |
| M8-P1 | Release prep drafts: settings menu requirements, credits process with generated credits files, release gaps, private store-page draft | director (cloud thread) | review | `docs/release/`; the store draft is in the private project files, not this public repository |
| B-6 | Scope and correctness review of B-1 to B-4 and M8-P1 | reviewer | done | APPROVE WITH FIXES, scope clean; all 13 must-fix items applied (see PROGRESS) |
| B-7 | Performance budget and the profiling run: frame split, room limits, Lumen rules, presets; every room view under every preset in one table | qa-agent (cloud thread) | review | `docs/PERF_BUDGET.md`, `tools\perf.cmd`, `tests/perf_rooms.py`, `tools/build/perf_rooms.json`. Dry-run on GitHub against the stand-in editor; **not yet run in the real editor** |
| B-9 | Scope and correctness review of B-7 | reviewer | done | APPROVE WITH FIXES, scope clean; all 9 must-fix items applied (see PROGRESS) |
| B-8 | First real profile on the PC: `tools\perf.cmd`, then replace the *start* numbers in PERF_BUDGET.md with measured ones and write Jacob's graphics card and processor at its top | qa-agent (device thread) | todo | After B-5. View positions for the study and lemon walk come from `docs/ROOMS.md` and want an eye once those rooms are in the level |
| M8-P2 | Decide how the conversation helper ships inside the packaged game | director (cloud thread) | review | Decision D20: its own Python in a `Helper` folder, started by `Play Nocturne.cmd`. `tools/release/bundle_helper.py`, `helper_launch.py`, `docs/release/HELPER_BUNDLE.md`. Proven with a stand-in game on GitHub's Windows machines; **not yet with the real game** |
| B-10 | Scope and correctness review of M8-P2 | reviewer | done | APPROVE WITH FIXES, scope clean; all 6 must-fix items applied (see PROGRESS) |
| B-11 | Packaging script: clear generated target files of a failed run, plain message when Build Tools or the Windows SDK are missing | qa-agent (cloud thread) | review | `tools/build/package.ps1`, `common.ps1`; found by the first real run on the PC. Reviewer: APPROVE WITH FIXES, all 5 applied. Packaging itself waits for Jacob to install Build Tools |
| M8-P3 | The game reads `-NocturneHelperPort=` and calls the helper; one plain sentence when the helper does not answer | gameplay-engineer (device thread) | done | `docs/release/HELPER_BUNDLE.md`, "What the Unreal side must do". Needs the web-call answer from D16 Done in the editor 2026-12-20; unproven in a packaged game. |
| M8-P4 | First real bundle on the PC: full `tools\nightly.cmd`, then start `Play Nocturne.cmd` in `builds\Windows-Shipping\Windows` and read `%LOCALAPPDATA%\Nocturne\helper.log` | qa-agent (device thread) | todo | After B-5 |
| M8-P5 | Settings screen from `docs/release/SETTINGS_MENU.md`: five tabs, one row per setting, saved in `settings.json`; the rules in the helper (`tools/suspect_brain/settings.py`, `/bp/settings...`), the screen and its generated graph in `tools/unreal/ui/` | gameplay-engineer (cloud thread) | review | 12 tests in `tests/test_settings.py`, 4 in `tests/test_ui_data.py`; not run in the editor (the pictures in `docs/ui/shots/18` to `22` are drawn previews, not screenshots). Reviewer on pull request 34: approve with fixes, applied (presets now match the measured ones, the unkept change is not saved, the AI tab's button cut). Proposals in the draft are not built. Queued for the PC: rebuild title and pause, build `WBP_Settings`, fill `BP_Detective.ApplySetting`, post screen size and benchmark, key capture (SETTINGS_MENU.md section 10) |
| M8-P6 | Credits screen: sounds (from `tools/unreal/audio_manifest.json`) and typefaces join the generated credits; `WBP_Credits` built line for line from `docs/release/credits_screen.txt`, opened from the title | director (cloud thread) | review | `tools/release/credits.py`, `tools/unreal/ui/layout.py`; 3 new tests in `tests/test_release.py`, 2 in `tests/test_ui_data.py`; not run in the editor. Queued for the PC: build the screen, rebuild the title, write the two graphs, commit `docs/release/sound_provenance.json` from `audio_src/provenance.json`. The font licence texts and the notices file are now copied by `tools/release/bundle_helper.py` (S-7). Reviewer on pull request 35: approve with fixes, applied |
| M8-P7 | The three teaching lines (the story's three prompts) held for their moments, shown once with the player's key: `tools/suspect_brain/hints.py`, `POST /bp/hint`, `Hint` on BP_Detective | story-audio-agent (cloud thread) | review | 3 tests in `tests/test_hints.py`, 1 in `tests/test_story_text.py`; not run in the editor. Queued for the PC: the three calls to `Hint`, and leaving the prompt beats out of the opening (UI_SPEC.md section 9c). Reviewer on pull request 35: approve with fixes, applied (the bundle now carries the story data) |
| M8-P8 | The saved night (D36): one save kept by itself, "Continue the night" on the title, a question before a new night writes over a kept one; rules in the helper (`tools/suspect_brain/saves.py`, `/bp/save`, `/bp/continue`), title, pause, detective and game mode graphs in `tools/unreal/ui/` | gameplay-engineer (cloud thread) | review | 23 tests in `tests/test_saves.py`, 7 in `tests/test_ui_data.py`; a night left at any point plays on to The truth. Reviewer on pull request 39 (read-only): APPROVE WITH FIXES, scope clean; fixes applied (see PROGRESS). Not done until the PC run and its screenshots. Not run in the editor. Queued for the PC: `docs/release/SAVE_GAME.md` section 6. The clock was built after it: M6-P1 |
| M6-P1 | The clock of the night (D38): time moved by what the detective does, chimes, hour captions, time stamps on notebook lines, the air toward dawn, no more questions from 06:00; rules in the helper (`tools/suspect_brain/clock.py`, `POST /bp/clock`), placement script and two graphs in `tools/unreal/clock/` | gameplay-engineer (cloud thread) | review | 35 tests in `tests/test_clock.py`; the scripted play-throughs still reach The truth, using 90 of the night's 410 minutes. Not run in the editor, and not done until the PC run and its screenshots. Queued for the PC: `docs/CLOCK.md` section 6. The scene at 06:00 and the ending for silence are the story-extras work |
| S-7 | Packaging carries the papers: `THIRD_PARTY_NOTICES.txt` beside the game and the four typefaces' licence texts in `Licenses\Fonts` | director (cloud thread) | review | `tools/release/bundle_helper.py` (`copy_notices`), 2 new tests in `tests/test_helper_bundle.py`; a typeface without its licence text fails the bundle step before anything is unpacked. Not yet seen in a real packaged folder. Reviewer on pull request 37: approve with fixes, applied |

## Whole-case stress test (cloud thread, outside the editor)

| Id | Task | Owner | Status | Notes |
|---|---|---|---|---|
| S-1 | Long-game, cross-suspect and awkward-player sessions; reveal paths, dead ends and softlocks; judge fairness | qa-agent (cloud thread) | review | `tests/test_stress.py` (64 tests), `tests/stress/`; findings in `docs/STRESS_REPORT.md`; reviewer: APPROVE WITH FIXES, fixes applied |
| S-2 | Fix the engine holes the stress test found | qa-agent (cloud thread) | review | Eleven, listed in the report; each has a test |
| S-3 | Live benchmark: slips, first word and cost on a real key | qa-agent (cloud thread) | review | `tests/live_benchmark.py`; proved on stand-ins only |
| S-5 | Second round: the notebook's leads against the clue graph; the accusation from the button to the dawn | qa-agent (cloud thread) | review | `tests/test_leads_and_accusation_flow.py` (28 tests), `tests/stress/leads.py`; three dead leads fixed; `story.after_accusation`, `story.leads_on_screen`; reviewer: APPROVE WITH FIXES, fixes applied |
| S-6 | Rerun the stress suite and the bots after D34; correctness and security review of the suspect server and key handling as on main | qa-agent (cloud thread) | review | Rerun: all pass, nothing to fix (`docs/STRESS_REPORT.md` section 9). Review: ten faults fixed; eight tests in `tests/test_bridge.py` (`ServerHardening`) and two in `tests/test_suspect_voice.py`; the ten-second give-up is untested. Reviewer on pull request 36: reject, then the rework listed in PROGRESS; second pass approve with fixes, applied |
| S-4 | Run the live benchmark on the PC with Jacob's key | director | todo | Needs a saved key; `python -m tests.live_benchmark` |
