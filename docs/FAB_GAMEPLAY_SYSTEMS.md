# FAB_GAMEPLAY_SYSTEMS.md — can ready-made Fab systems make Nocturne play better?

Survey of 2026-12-20, asked by Jacob. Short answer: **mostly no, with one clear win (footsteps) and two
things worth holding in reserve.** Nothing here was installed or bought.

## How the survey was done

Fab's own search, from the browser on Jacob's PC: 25 searches (first-person interaction, doors, drawers,
footsteps, subtitles, photo mode, head bob and camera feel, accessibility, settings and options menus,
key rebinding, examine and inspection, interaction prompts, walking-simulator templates, journals, loading
screens, gamepad cursor, colour blindness), each run twice: free only, then everything up to 20 USD.
693 different listings came back. **92 list a UE 5.9 build**; the rest stop at 5.8 or earlier and were
dropped. Of the 92, most are props that only matched a word. The real systems are below.
Nothing was opened in Unreal, so "lists 5.9" is the seller's claim.

## What Nocturne has today, per area

| Area | State today | Is it a problem? |
|---|---|---|
| Walk and look | Works (`BP_Detective`, 320 cm/s, 80°). Broke once when Inspection System Pro's input mapping overrode ours; fixed | No |
| Examine | Inspection System Pro, wired and patched (caption wrap) | No |
| Doors | Rooms open on a reveal by script; no door the player swings by hand | No. A hand-opened door is not in the loop |
| Footsteps | **Not wired.** Sounds are chosen in AUDIO_MAP.md, nothing plays when the player walks | **Yes.** STYLE.md asks for tile against gravel against rug, and clue C11 wants the shell path known by ear |
| Subtitles | Our own, from the live text stream and the story tables | No. No Fab system can read our stream |
| Settings and rebinding | Our own screen is written (PR 34/35), waiting for its first run in the editor | Unproven, not broken |
| Menus by gamepad | Focus order untested (SETTINGS_MENU.md S-6) | Unknown until tested |
| Head bob, camera feel | STYLE.md: gentle bob, off by default, no shake | No. A few nodes; nothing on Fab lists 5.9 |
| Photo mode | None | Not in the loop (scope rule) |

## The short list

| # | Listing | Cost | Fixes | Risk | Verdict |
|---|---|---|---|---|---|
| 1 | [Essential Footsteps SFX](https://www.fab.com/listings/d8833d76-3270-41d5-8fd0-efeae4057750) (Sound Kajiya), rated 4.93 from 14 | Free | Ready-cut single steps for hard floor and gravel | None: sound files only, no code, no input | **Adopt**, with our own footstep nodes (steps below). It has concrete, gravel, wood, sand and others, but **no tile, no rug and no shell**, and they are boots, not dress shoes. Concrete stands in for tile and limestone, gravel for shell; the rug keeps the Freesound pick. If the boots sound wrong for 1962, use the four Freesound picks throughout |
| 2 | [OWUI Settings Menu](https://www.fab.com/listings/14a6ca40-b0be-4940-bb24-7234c57c68bc) (GOUTAM Lab) | Free | A finished settings screen: video, graphics, controls with rebinding, audio, accessibility, pause menu. Blueprint only, lists 5.0 to 5.9 | **High.** Published two days ago, no ratings. Ships its own pause menu and input handling, the same kind of clash that broke walking. Its look is not STYLE.md's, and it has no AI-service tab | **Hold as a fallback.** Use only if our own Settings screen fails its first editor run. Then take the rebinding widget alone, not the pause menu |
| 3 | [UI Navigation 3.0](https://www.fab.com/listings/a91f6e67-5c2d-46ef-926d-00a35525579c) (Goncas Mage), rated 4.73 from 56 | Free | Menus that work by gamepad and keyboard, with button prompts | Medium: a code plugin (has a 5.9 build), and every widget must be rebuilt on its components | **Hold.** Test our menus' focus order first (REL-5). Add only if that test fails |
| 4 | [Async Loading Screen](https://www.fab.com/listings/f8aabb9a-7c96-4f79-97ff-04bcc146e595) (Truong Bui), rated 4.52 from 141 | Free | A loading screen while the villa loads | Low to medium: code plugin with a 5.9 build | **Hold.** Only if the packaged game's first load is long enough to need one |
| 5 | [Full door system](https://www.fab.com/listings/b7d447fd-d655-44bd-8d7c-d134b24c8253) (WildFoxInt), rated 5 from 2 | 14.99 USD | Doors of every kind, opened by hand | Medium: its own interaction input | **Skip.** We have two or three doors and they open by story, not by hand |
| 6 | [Northgrid Photo Mode](https://www.fab.com/listings/e531e004-d859-4452-b059-4e267b92fd38) | 14.99 USD | A photo mode on P: free camera, lens, grain | Medium: code plugin, no ratings, published this week, takes the P key (ours pauses on P) | **Skip for the game** (outside the loop). Possible later as a tool for store screenshots and the trailer; Jacob's call |
| 7 | [Surface Footstep System](https://www.fab.com/listings/a679496b-80f5-4a91-ac4a-62b3c5ebe819) and [Auto Footstep](https://www.fab.com/listings/5fa12524-60c1-41a2-a4b0-c9579f2ec36a) | Free | Footsteps from an animated body's feet | Low | **Skip.** Both read foot animation. The detective has no body, so there is nothing for them to read. Ten nodes of our own do the job |

Found nothing usable with a 5.9 build for: first-person interaction, drawers, head bob, subtitles,
accessibility or colour-blind modes. The well-known first-person story templates stop at 5.2 and are whole
projects with their own character, inventory and save, which the scope rule forbids anyway.

## Why so little wins

The heart of the game is talking to suspects, and that is ours end to end. The parts a Fab system could
replace (walk, interact, examine, notebook, settings) are small and already built. Each ready-made system
brings its own player controller, input mapping and menus, and the one we did take cost a broken walk.
The place where free Fab things do win for Nocturne is assets (rooms, props, sounds), not systems.

## Rule for any Fab system from now on (from the walking fault)

Before a Fab system is added to the project:

1. Commit first.
2. List what it brings that touches input: every Input Mapping Context, every `Add Mapping Context` call
   and its priority, any player controller, pawn or game mode of its own, any key it claims (Esc, E, P, Tab).
3. Our `IMC_Default` must stay highest priority while walking. A system's context is added only while its
   screen is open and removed when it closes.
4. Run `tests/m2_walk_fps.py` and `tests/m2_pie_smoke.py` straight after adding it, before anything else.
5. Anything that fails twice comes out again.

## Footsteps: steps for the PC session (adopted, FAB-2)

No plugin and no new input. All in `BP_Detective` and the floor materials.

1. **Sounds.** Add Essential Footsteps SFX to the project from Fab (free; if it is not yet in Jacob's
   library, adding it is his click). Cut the Freesound rug steps (`FS_Rug_RAW`, eight single steps) as
   AUDIO_MAP.md says. Put all under `/Game/Nocturne/Audio/Footsteps/{Tile,Rug,Stone,Shell}`, eight per
   surface, sound class `SC_SFX_Footsteps`, volumes from AUDIO_MAP.md (tile -20 dB, rug -28, stone -21, shell -19).
   Tile and stone from the pack's Concrete (stone pitched 6 percent lower), shell from Gravel pitched
   8 percent higher so it reads lighter than gravel.
2. **Surfaces.** Project Settings, Physics, Physical Surface: `Tile`, `Rug`, `Limestone`, `Shell`. Make
   `PhysMat_Tile`, `PhysMat_Rug`, `PhysMat_Limestone`, `PhysMat_Shell` and set them on the floor materials
   (parlor tiles, both rugs, terrace and steps limestone, the lemon walk path, the study floor and rug).
   The shell scattered on the study rug (C11) is a prop, not a floor: the rug stays `Rug`.
3. **The step.** In `BP_Detective`, on tick: if moving on the ground, add the horizontal distance moved
   to `StepDistance`. At 150 cm (about two steps a second at the 320 cm/s stroll) set it to zero and:
   line trace 120 cm down from the capsule centre, visibility channel, *Return Physical Material* on;
   read the surface type; pick one of the eight sounds for it, never the same twice running; `Play Sound 2D`
   with pitch between 0.96 and 1.04. Unknown surface plays Tile. Standing still for 0.3 s sets
   `StepDistance` to 100 so the first step comes soon after setting off.
4. **Silences.** No step while an interview, the examine view, the notebook or a menu is open, or during
   the opening and dawn sequences (movement is already off there; check it by ear).
5. **Settings.** The steps follow the Sound tab's effects volume through their sound class.
6. **Test.** Extend `tests/m2_walk_fps.py`: walk a line across each room and log the surface of every
   step; expect tile and rug in the parlor, limestone on the terrace, shell on the lemon walk. Then
   listen once: shell must be told from limestone with eyes shut (AUDIO_MAP.md, "Shell against stone").

Head bob stays as STYLE.md has it: off by default. If the Settings screen offers it, it is a 1 cm,
two-per-stride camera offset driven by the same `StepDistance`, with no shake asset.
