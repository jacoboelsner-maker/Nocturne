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
- Tests: `python -m unittest tests.test_providers`, 48 of 48 pass against stand-in services; the earlier 28 still pass; the interrogation suite still passes on the stand-in model.
- **Not done:** no real key was used, so no service has actually answered. The Windows key vault code has only run against a stand-in for the Windows calls. Section 8 of the spec lists what the first live run must confirm. The Unreal screens are not built.
- Found while checking prices: none of the three services gives free credit today, so "a free Grok key" will not run the game.
