# TASKS.md

Status: `todo` · `doing` · `review` · `done` · `blocked`. Each task gets a branch `task/<id>-<slug>`.

**Editor lock:** nobody (M2 is at its checkpoint).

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
| M2-09 | Carried forward: Interact trace must be blocked by walls (before M5); a Leave button in the interview (M4); script the hand-made editor steps | gameplay-engineer | todo | From the M2 review |
| M2-08 | Screenshots and checkpoints/M2.md | director | done | |

## M4 groundwork (outside the editor, done in parallel with M3)

| Id | Task | Owner | Status | Notes |
|---|---|---|---|---|
| M4-P1 | Suspect conversation brain, engine-agnostic: truth sheets as data, state, prompts, guard, notebook, confront rules, swappable model provider (local model first, D10) | gameplay-engineer (cloud thread) | review | `tools/suspect_brain/`; 27 unit tests pass; not yet run on a real model |
| M4-P2 | Scripted break-the-suspect interrogation harness (CASE.md section 9) | qa-agent (cloud thread) | review | `tests/interrogation/`; passes on the stand-in models only; a live run needs a local model |
| M4-P3 | Voice bibles for Lucia, Nico and Enzo, wired into the suspects' prompts: rhythm, vocabulary, 1962 idiom, four registers with face and body cues, example exchanges, casting briefs | story-audio-agent (cloud thread) | review | `tools/suspect_brain/voice.py`, rendered to `docs/VOICES.md`; not yet heard on a real model or a real voice |
| M4-P4 | In-character traps for the interrogation harness (the game's own rules, quoting and translating, loaded questions, anachronisms as small talk, patient leading) and the guard fixes they forced | qa-agent (cloud thread) | review | 241 turns, up from 153; stand-in models only |
| M4-P5 | Player's own AI key (D11): Claude, OpenAI, Grok and Gemini providers (cheap model by default, on-device fallback when no key) with streaming, plain-language errors, Windows key storage, Settings endpoints, cost estimate; spec for the first-launch prompt and Settings screen | gameplay-engineer (cloud thread) | review | `tools/suspect_brain/providers/`, `player_ai.py`, `keystore.py`, `docs/AI_KEY_SETUP.md`; 57 tests against stand-in services pass; reviewer: approve with fixes, applied; no real key used yet, so not done until M4-P6 |
| M4-P6 | First live run on a real key: the checks in `docs/AI_KEY_SETUP.md` section 8, then the interrogation suite on both models of each service | qa-agent | todo | Needs a key from Jacob for at least one service; a free Gemini key would do for a first run |
| M4-P7 | Build the first-launch key prompt and the Settings panel in Unreal to the spec | gameplay-engineer | todo | After M4-P6 |

## M5 groundwork (outside the editor, done in parallel with M3)

| Id | Task | Owner | Status | Notes |
|---|---|---|---|---|
| M5-P1 | Connect and reveal, engine-agnostic: the 16 clue pairs CASE.md states, contradictions and deductions in the notebook, confronting Lucia with her contradiction, a reveal-graph walker | gameplay-engineer (cloud thread) | review | `case_data.LINKS`, `engine.link`, `graph.py` |
| M5-P2 | The accusation: written rubric from CASE.md section 8, rule checks that cap the judging model, four outcomes, one retry | gameplay-engineer (cloud thread) | review | `accusation.py`, `engine.accuse`, `/accuse` on the local server; not yet run with a real model as judge |
| M5-P4 | Scope and correctness review of M5-P1 to P3 | reviewer | done | APPROVE WITH FIXES, scope clean; the eight must-fix items applied (see PROGRESS) |
| M5-P3 | Tests: reveal-graph and random-play checks, the play-through bot from opening to accusation, 20 prepared accusations, 12 attempts to game the judge | qa-agent (cloud thread) | review | `tests/test_case_loop.py` (45 tests), `tests/playthrough.py`, `tests/accusations.py` |

## Across milestones
| ID | Task | Owner | Status | Notes |
|---|---|---|---|---|
| X-1 | Sweep Fab for free assets and systems; ranked shortlist, flagged list, swaps where a need changes to fit a free asset (D11) | art-agent (cloud thread) | review | `docs/FAB_SHORTLIST.md`; reviewer: APPROVE WITH FIXES, fixes applied; nothing opened in Unreal yet |

## M3 — The parlor at final quality
Not started; tasks are written when Jacob gives the go-ahead.