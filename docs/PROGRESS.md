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
