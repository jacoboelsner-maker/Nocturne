# PLAN.md — Nocturne milestones

One milestone at a time. Each ends with `checkpoints/M<n>.md` and a stop until Jacob says go. A milestone is done only when every line of its "done means" test is true, qa-agent's automated checks pass, and screenshots show it working.

The loop, always: **Talk → Gather → Connect → Reveal → Accuse.** Every milestone serves it or it isn't in the plan.

---

## M1 — Case and look
**Build:** the full case in `docs/CASE.md` (true story, timeline, evidence, reveal graph, a truth sheet per suspect, accusation rubric); a one-page pitch (`docs/PITCH.md`); a style sheet (`docs/STYLE.md`); two candidate looks for Jacob to choose from (`docs/looks/`).
**Done means:**
- [ ] CASE.md has one killer and one true story, a minute-by-minute timeline for all five people from 20:00 to 23:10, and every clue placed in a room with how it is gathered.
- [ ] Every clue in the reveal graph exists in the evidence table, and every admission names its exact crack condition.
- [ ] A consistency check (qa-agent) walks the timeline and finds no person in two places at once, no clue that the killer could not have left, and no admission that contradicts another sheet.
- [ ] The minimum path to a *Sufficient* accusation is reachable from the starting rooms with no dead ends.
- [ ] Each truth sheet has: voice, wants, knowledge, baseline lie, layered secrets with crack conditions, lying style, tells, fixed answers, must-never-say.
- [ ] PITCH.md fits on one page (under 450 words).
- [ ] STYLE.md covers palette, lighting, materials, camera, characters, sound, music, UI and writing voice.
- [ ] Two looks are shown side by side with palette, lighting recipe and a mood image each, plus a recommendation.
- [ ] Reviewer confirms nothing outside the core loop was added.

## M2 — Walkable blockout of the parlor
**Build:** greybox parlor and the terrace edge at true scale, first-person movement, cinematic interview camera, controls (keyboard/mouse and gamepad), a placeholder suspect (mannequin) the player can walk up to and enter an "interview" view with a typed line and a canned reply.
**Done means:**
- [ ] A packaged or PIE build starts in the parlor; the player can walk every part of it and the terrace edge with no falls through geometry (automated walk test over a navmesh grid).
- [ ] Walking up to the placeholder suspect and pressing Interact enters the interview camera within 0.5 s; leaving returns control.
- [ ] Typing a line in the interview shows a canned reply on screen.
- [ ] 60 fps or better in PIE on Jacob's machine in the blockout (stat capture recorded).
- [ ] Unreal automation tests for movement, interaction and camera pass.
- [ ] Screenshots: overview, player view, interview view.

## M3 — The parlor at final quality, at night
**Build:** the parlor and its terrace edge in the chosen look: Megascans surfaces, period props (hero props hand-checked, Meshy only for background), Lumen night lighting (moonlight through glass doors, lamps, candle), ambient sound (sea, cicadas, the house), a placeholder music bed.
**Done means:**
- [ ] Every surface and prop is final or explicitly listed as placeholder in the checkpoint.
- [ ] Every Meshy prop within 2 m of the player's path passes art-agent's close-up review or is replaced.
- [ ] 60 fps at 1440p on Jacob's machine with Lumen on (stat capture over a scripted fly-through).
- [ ] Lighting matches the chosen look's reference frames side by side (reviewer sign-off).
- [ ] Sound: ambient bed with at least three positioned sources; no clipping (audio meter capture).
- [ ] Screenshots: four hero angles at night.

## M4 — One living suspect: Lucia
**Prerequisite:** the suspect-AI runtime choice is made by Jacob (options with costs in DECISIONS.md, written before M4 starts).
**Build:** Lucia as a MetaHuman in the parlor, interviewable in the player's own words, with her truth sheet driving the AI, a live voice, lip sync, facial reactions and body language from the emitted tags, and the notebook catching her clues automatically. Confrontation with T1 (stubbed, given at start for this milestone) and C07/C09 (stubbed) works.
**Done means:**
- [ ] Median time from the player's last word to Lucia's first audible word is under 1.2 s, and the 95th percentile under 2.0 s, across 50 scripted turns (logged).
- [ ] Lip sync and face match the audio with no visible drift over a 30 s answer (video capture).
- [ ] Notebook records C04 and her baseline story without the player typing anything.
- [ ] Confronting with the stubbed T1 produces L1; C09 after L1 produces L2; nothing produces L3 without its condition.
- [ ] qa-agent's scripted interrogation suite (CASE.md section 9) passes for Lucia: zero slips on the strict items.
- [ ] 60 fps holds during an interview.
- [ ] Screenshots: close-up mid-answer, a reaction when caught, the notebook.

## M5 — Vertical slice: the whole crime
**Build:** all three suspects, the parlor, the terrace and lemon walk, and the study with the body; the opening discovery scene; every clue in CASE.md; connecting clues and confronting; every reveal; the accusation with the AI judge and the four endings; the dawn clock.
**Done means:**
- [ ] A tester (or the automated play-through bot) can go from the opening to *The truth* ending following the reveal graph, with every step logged.
- [ ] All three suspects pass the interrogation suite.
- [ ] The judge grades 20 prepared accusations (5 per outcome) correctly in at least 19 of 20.
- [ ] No reveal can fire before its condition (automated graph test).
- [ ] 60 fps throughout the scripted play-through.
- [ ] Screenshots: opening, each suspect, study, lemon walk, accusation.

## M6 — Depth in small batches
**Build:** in batches Jacob approves one at a time, only in service of the loop: richer interviews (more personal history, more reactions), possibly one or two more villa rooms that hold existing or new clues (candidates: the perfume organ room, the boathouse). Each batch is a proposal in DECISIONS.md first.
**Done means (per batch):**
- [ ] The batch's proposal was approved by Jacob.
- [ ] Interrogation suite and reveal graph tests still pass; the minimum path is unchanged or still reachable.
- [ ] No new system or mechanic outside the loop (reviewer sign-off).
- [ ] 60 fps holds in every room.

## M7 — Polish
**Build:** cinematics, camera work, music (final score), sound mix, UI and notebook finish, pacing pass, accessibility (subtitles, text size, remappable keys), bug fixing.
**Done means:**
- [ ] Zero known crash or blocker bugs; every known minor bug is listed.
- [ ] Three full play-throughs by the bot and the interrogation suite pass on the release candidate.
- [ ] Subtitles for every spoken line; text size options; key remapping.
- [ ] 60 fps on Jacob's machine for the whole play-through; load times under 10 s.
- [ ] Screenshots of every room and every ending.

## M8 — Release prep
**Build:** a packaged Windows build, settings menu, save/continue, store-page materials (screenshots, trailer cut, description) as drafts for Jacob, the chosen AI runtime set up for release with its cost cap, legal notices for third-party assets.
**Done means:**
- [ ] A clean Windows machine (or a clean user account) installs and runs the packaged build start to finish.
- [ ] AI cost per play-through measured and within the cap Jacob chose.
- [ ] Every asset's license is listed (MetaHuman, Megascans/Fab, Meshy, ElevenLabs, Suno, fonts).
- [ ] Store materials are drafts in the repo. Nothing is published: Jacob publishes.
