# Performance budget

The promise is 60 frames per second on Jacob's PC, in every room, with Lumen on (CLAUDE.md). That is 16.7 milliseconds for each frame. This page says how those milliseconds are shared out, what each room may contain, which settings each graphics preset uses, and how it is all measured. It is a budget to build against, written before most rooms exist; the numbers marked *start* are opening positions to be replaced by measurements from the PC.

**Nothing here has been measured yet with this page's tools, and the tools themselves have not yet run in the real editor** (only against a stand-in on GitHub). The only numbers so far are from the M3 walk test: about 118 fps in the editor's game view with the dressed parlor, not at 1440p.

## 1. The frame

| | Budget | Why |
|---|---|---|
| A whole frame | 16.7 ms | 60 fps |
| Target when measured in the editor | 13.3 ms (75 fps) | One fifth kept back: for the suspect's face and voice during an interview, for the notebook, and because a packaged game and the editor do not cost the same |
| A single bad frame | under 33 ms (*start*) | Two frames' worth; a rule of thumb, not a measurement |
| The slowest 1 percent of frames | 60 fps or better | Smoothness matters more than the average in a slow, quiet game |
| Loading into the villa | under 10 s | PLAN.md M7 |

Where the 13.3 ms may go on the graphics card (*start*; Epic's Lumen performance guide gives its own Lumen budget on consoles as about 4 ms at 1080p for the 60 fps setting, and the picture here is drawn larger than that):

| Part | Budget |
|---|---|
| Lumen: bounce light and reflections | 5 ms |
| Shadows (virtual shadow maps) | 2 ms |
| Drawing the room itself (Nanite and base pass) | 2 ms |
| Direct lights | 1.5 ms |
| Upscaling and anti-aliasing (TSR) | 1.5 ms |
| Post-processing: grade, bloom, grain | 1 ms |
| Translucency: glass, candle flames | 0.3 ms |

The processor's share (game logic and preparing the frame) should stay under 8 ms (*start*). Nocturne has almost no game logic, so if the processor is ever the limit, the cause will be the number of separate objects in view, not code.

## 2. What a room may contain

*Start* values, per view, meaning what the camera can see at once from the worst spot in the room.

| Thing | Budget | Note |
|---|---|---|
| Lights that cast shadows | 6 in view | The parlor has a moon, lamps, a sconce and lanterns. Each shadow-casting light costs shadow time and Lumen time |
| Lights that cast no shadow | 12 in view | Candles: one small non-shadowing light per candle group, never one per flame |
| Light sources that overlap on one surface | 4 | Lumen's own limit is per patch of surface, not per room, so spread lamps out rather than stack them |
| Separate objects in view | 1,500 | The M3 parlor is about 200 pieces plus 89 balusters. Repeated pieces (balusters, lemons, books) should be instanced |
| Scanned meshes | Nanite on where it helps | The Megascans used so far are the medium-detail versions, which do not have Nanite switched on by default. Check each large one and switch it on where missing |
| Glass and other see-through surfaces layered in one line of sight | 3 | Decanters in front of a window in front of the sea is the bad case |
| Candle flames (Niagara) in view | 12 | |
| Texture memory | 3 GB of streamed textures (*start*) | Less on a card that also holds the suspects' model: section 7 |
| A MetaHuman in an interview | 1 at full detail | The other two, if visible across the room, at a lower level of detail. Hair is usually the expensive part of a MetaHuman; to confirm in M4 |

Rules that follow from how Lumen works, from Epic's Lumen performance guide:

- **Things that do not move must be marked as not moving.** Moving something marked static makes Lumen rebuild its picture of the scene.
- **Small props do not need to be in Lumen's scene.** Epic's guide says the cost of software ray tracing falls when low-importance meshes have "Affects Distance Field Lighting" switched off. For lemons, cutlery, books and other small dressing, try it and compare screenshots: the exact name of the switch in 5.9 and its effect on the look are not checked yet.
- **Rough surfaces are cheap, mirrors are not.** Only surfaces smoother than a set roughness trace real reflections. Marble, glass and the smoked mirror do; plaster and terracotta do not. Keep large polished areas few.
- **Hardware ray tracing where it holds 60 fps** is what STYLE.md section 2 asks for. It is sharper in mirrors and costs more, rising with the number of objects; software ray tracing is the faster mode and the fallback. Measure both with `tools\perf.cmd` before settling, and record the choice in DECISIONS.md.
- **Leaves and plants do not need reflections** (`r.Lumen.Reflections.MaxRoughnessToTraceForFoliage 0`): a saving with little visible loss on the lemon walk.

## 3. The presets

Unreal's quality levels are numbered: 0 Low, 1 Medium, 2 High, 3 Epic, 4 Cinematic. Epic tunes Lumen at **High for 60 fps** and at **Epic for 30 fps** on consoles. Low switches Lumen off. Cinematic is for offline rendering and is never used. At Medium, Lumen's bounce light stays on in a cheaper form and its reflections are replaced by screen-space ones.

So the game's own presets (the names from `docs/release/SETTINGS_MENU.md`) are:

| Preset | Overall level | Bounce light | Reflections | Textures, shadows | Picture drawn at | For |
|---|---|---|---|---|---|---|
| Performance | High | Medium (Lumen, cheaper form) | Medium (screen-space) | High | 67 percent | weak cards |
| Balanced | High | High | High | High | 75 percent | mid-range cards |
| **Quality** | High | High | High | Epic | 100 percent | **the preset that must hold 60 fps on Jacob's PC** |
| Cinematic | Epic | Epic | Epic | Epic | 100 percent | only a PC that holds 60 fps with it |

This corrects the settings draft, which called the 60 fps Lumen level "High" correctly but assumed Lumen had to be off below it. It does not: Performance keeps Lumen in its cheaper form. Whether that still holds the look is unseen; the art-agent's side-by-side check (SETTINGS_MENU.md P-4) decides. The Lumen-off proposal in DECISIONS.md P4 may not be needed, and stays open for Jacob.

The game's "Cinematic" preset is Unreal's level 3 (Epic), not Unreal's own level 4, which is also called Cinematic and is never used.

The exact settings are in `tools/build/perf_rooms.json`, which the profiling run reads, so the page and the measurement cannot drift apart.

## 4. How it is measured

| Command | Measures | When |
|---|---|---|
| `tools\perf.cmd` | Every room view in `tools/build/perf_rooms.json` under every preset: average, 1 percent low, worst frame. About 4 minutes. Report: `reports\perf\latest.md` | After a room is built or relit, and before a checkpoint |
| `tools\nightly.cmd` | A moving fly-through in the editor, and the packaged game at 2560 x 1440 | Nightly |

`tools\perf.cmd` needs the Nocturne editor open with the level loaded, and the editor to itself: it obeys the Editor lock line in `docs/TASKS.md` like the nightly does. It changes graphics settings while it runs, is written to put each one back (it reads them back to check) and saves nothing into the project. That is unproven until its first run in the real editor.

**What PASS means:** the Quality preset averages 60 fps in every view that is built. The stricter lines of section 1 (75 fps in the editor, the 1 percent low, no frame over 33 ms) do not fail the run; views that miss them are marked "over" in the report. A room that is not in the level yet is listed as not built and left out. A game view smaller than 1600 x 900 is reported as not a fair run.

Three limits to keep in mind when reading its table:

- It measures the editor's game view at the size that view has on screen. Make the view large, or the numbers flatter the game.
- The editor may not obey the "picture drawn at" percentage, in which case Performance and Balanced will read alike. The packaged game does obey it.
- It stands still. The fly-through is what catches hitches while moving.

## 5. When a view is over budget

In this order, because the early steps cost nothing in looks:

1. **Find out which part is slow.** In the editor, at the slow view, open the console and type `stat gpu`. It lists the milliseconds for Lumen, shadows, base pass and the rest. Compare with section 1. (`stat unit` shows whether the graphics card or the processor is the limit.)
2. **Lumen over 5 ms:** look for stacked lights, large polished surfaces, and small props that are in Lumen's scene without needing to be (section 2).
3. **Shadows over 2 ms:** count the shadow-casting lights in view. Candles and small lamps rarely need shadows. A light that only grazes a wall can have its shadow switched off with no visible change.
4. **Room drawing over 2 ms:** a scanned mesh without Nanite, or too many separate pieces. Instance repeated pieces.
5. **Translucency:** layered glass. Give a decanter a cheaper glass material when it sits in front of a window.
6. **Only then** lower something the player can see, and record it in DECISIONS.md with a before and after screenshot.

Never fix a slow view by lowering the Quality preset's settings: that hides the cost and moves it to every other PC.

## 6. Open, for the first real run

- Jacob's graphics card is an RTX 5080 with 16 GB, at 2560 x 1440 and 164 Hz (section 7). The processor is still not written down. The first `tools\perf.cmd` report should open with both, because every number here is relative to that PC.
- Whether software or hardware ray tracing is switched on in the project today.
- Whether the editor's "Use less CPU when in background" preference is on. If it is, every automated measurement reads low whenever the editor is not the front window.
- An interview with a MetaHuman on screen is the heaviest moment in the game and cannot be measured until Lucia is in the level (M4). The one fifth held back in section 1 is a guess until then.

## 7. Video memory: the game and the suspects' model on one card

Measured on Jacob's PC on 2026-12-20 (RTX 5080, 16,303 MiB, 2560 x 1440 at 164 Hz; the processor is still not written down):

| | Video memory |
|---|---|
| Windows and the desktop, nothing open | 1,365 MiB |
| The game, at the title | 2,984 MiB |
| gemma4:12b loaded through Ollama, 8,192 tokens of memory | 9,074 MiB |
| All three | 13,420 MiB, about 2.9 GB spare |

A card that fills does not fail. Windows moves the overflow into ordinary memory and frames wait for it. In the first hand test the editor and test runs held 14.8 GB before the game started, so that is taken as the cause of its stutter. It is a reading of the memory figures: no frame time and no shared-memory figure was taken then or since. **Never judge the game's smoothness with the editor open.**

The budget (`tools/suspect_brain/vram.py`):

| Share | Gigabytes | |
|---|---|---|
| Windows and the desktop | 1.4 | measured |
| The game | 4.0 | *start*: 2.9 measured at the title, the rooms and an interview not yet |
| Margin, so the card never quite fills | 0.8 | *start* |
| The suspects' model | what is left | |

What is left decides the model (`choose` in `tools/suspect_brain/providers/ollama.py`). All three are Ollama's plain tags, which are already the 4-bit builds; there is no smaller build of the same model to fall back on, only a smaller model.

| Model | Download | Holds when loaded | Cards it is chosen for |
|---|---|---|---|
| gemma4:12b | 8.0 GB | 8.9 GB, measured | 16 GB and up |
| gemma4:e4b | 6.6 GB | 7.4 GB (*start*) | a 16 GB card with other programs holding part of it |
| gemma4:e2b | 4.6 GB | 5.4 GB (*start*) | 12 GB; and 8 GB, where part of it runs on the processor |

- On NVIDIA cards the helper reads what is in use whenever it chooses a model (one look is kept for half a minute), so other programs holding more than the game's own share move the choice down a model instead of overfilling. The game's share is counted once, whether the game is already running or not. Other makes are judged by the card's size alone.
- A model the player already has is still used if no downloaded model fits, so a player who downloaded gemma4:12b on a 12 GB card keeps it, over-full. The helper's answer to `/ai/local` then carries `tight`; the line the game's own Settings screen reads (`/bp/local`) does not carry it yet, so the player is not told. Open.
- While a model is loaded or loading on a card with little room, the helper adds a texture memory limit to the picture commands it sends the game (`r.Streaming.PoolSize`, between 800 and 3,000 MB). With no model on the card nothing is sent. On Jacob's PC there is room and nothing is limited. Two things about it are unchecked and on the PC's list (TASKS B-13): the 3,000 MB taken as the engine's own pool, and whether the limit goes away again when a key takes over mid-session, since the commands are only sent when the game starts or a picture setting changes.
- The model in use is never changed in the middle of a night (D36).

**While a suspect answers** the model takes the card to 89 to 94 percent for those seconds. What holds frame time steady, in the order of what it costs:

1. **No frames the screen cannot show.** The game's default is "No limit" with V-Sync on, so frames follow the screen. With V-Sync switched off, the helper turns "No limit" into a limit at the primary screen's refresh rate, which it asks of Windows (`Settings._fps_cap`, `local_setup.screen_hz`), so the card is not spent on frames nobody sees. With V-Sync on no number is sent: Windows gives the rate as a whole number and for the primary screen only, and a limit a shade off the true rate judders. The first default, a 60 limit, was reported by the PC to judder on the 164 Hz screen of the first hand test and was changed there; no frame time was taken of that either. A player may still choose 30, 60 or 120.
2. **The prompt read in smaller pieces** (`NOCTURNE_OLLAMA_BATCH`), so the card comes back to the game more often during an answer.
3. **A smaller model**, if it passes the interrogations (`python -m tests.model_ladder`).
4. **Part of the model on the processor** (`NOCTURNE_OLLAMA_GPU_LAYERS`), at the price of slower answers.

Only the first is on by default. The others are switches until the frame record says which is needed: `docs/release/PERF_MEASURE_ON_PC.md` section 5. **Not measured: any frame time.** At 164 frames per second the game asks more of the card than it would at 60, so a dip while a suspect answers is likelier on a fast screen; how large it is, is not known yet. If it shows, a 60 limit during interviews only is worth trying on a screen with G-Sync or FreeSync, where it does not judder.

Source for the Lumen facts: Epic's [Lumen Performance Guide](https://dev.epicgames.com/documentation/en-us/unreal-engine/lumen-performance-guide-for-unreal-engine), read 2026-12-20.
