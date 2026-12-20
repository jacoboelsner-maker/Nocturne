# Performance budget

The promise is 60 frames per second on Jacob's PC, in every room, with Lumen on (CLAUDE.md). That is 16.7 milliseconds for each frame. This page says how those milliseconds are shared out, what each room may contain, which settings each graphics preset uses, and how it is all measured. It is a budget to build against, written before most rooms exist; the numbers marked *start* are opening positions to be replaced by measurements from the PC.

**Nothing here has been measured yet with this page's tools.** The only numbers so far are from the M3 walk test: about 118 fps in the editor's game view with the dressed parlor, not at 1440p.

## 1. The frame

| | Budget | Why |
|---|---|---|
| A whole frame | 16.7 ms | 60 fps |
| Target when measured in the editor | 13.3 ms (75 fps) | One fifth kept back: for the suspect's face and voice during an interview, for the notebook, and because a packaged game and the editor do not cost the same |
| A single bad frame | under 33 ms | One dropped frame is not seen; two in a row are |
| The slowest 1 percent of frames | 60 fps or better | Smoothness matters more than the average in a slow, quiet game |
| Loading into the villa | under 10 s | PLAN.md M7 |

Where the 13.3 ms may go on the graphics card (*start*; Epic states its own Lumen budget as about 4 ms at 1080p for its 60 fps setting, and the picture here is drawn larger than that):

| Part | Budget |
|---|---|
| Lumen: bounce light and reflections | 5 ms |
| Shadows (virtual shadow maps) | 2 ms |
| Drawing the room itself (Nanite and base pass) | 2 ms |
| Direct lights | 1.5 ms |
| Upscaling and anti-aliasing (TSR) | 1.5 ms |
| Post-processing: grade, bloom, grain | 1 ms |
| Translucency: glass, candle flames | 0.3 ms |

The processor's share (game logic and preparing the frame) must stay under 8 ms. Nocturne has almost no game logic, so if the processor is ever the limit, the cause will be the number of separate objects in view, not code.

## 2. What a room may contain

*Start* values, per view, meaning what the camera can see at once from the worst spot in the room.

| Thing | Budget | Note |
|---|---|---|
| Lights that cast shadows | 6 in view | The parlor has a moon, lamps, a sconce and lanterns. Each shadow-casting light costs shadow time and Lumen time |
| Lights that cast no shadow | 12 in view | Candles: one small non-shadowing light per candle group, never one per flame |
| Light sources that overlap on one surface | 4 | Lumen's own limit is per patch of surface, not per room, so spread lamps out rather than stack them |
| Separate objects in view | 1,500 | The M3 parlor is about 200 pieces plus 89 balusters. Repeated pieces (balusters, lemons, books) should be instanced |
| Scanned meshes | Nanite on | Megascans arrive with it. A scanned prop without Nanite is a budget risk |
| Glass and other see-through surfaces layered in one line of sight | 3 | Decanters in front of a window in front of the sea is the bad case |
| Candle flames (Niagara) in view | 12 | |
| Texture memory | 4 GB | Leaves room on an 8 GB card for Lumen, shadows and a MetaHuman |
| A MetaHuman in an interview | 1 at full detail | The other two, if visible across the room, at a lower level of detail. Their hair is the expensive part |

Rules that follow from how Lumen works, from Epic's Lumen performance guide:

- **Things that do not move must be marked as not moving.** Moving something marked static makes Lumen rebuild its picture of the scene.
- **Small props do not need to be in Lumen's scene.** For lemons, cutlery, books and other small dressing, switch off "Affect Distance Field Lighting". They are still lit; they just stop costing bounce-light time.
- **Rough surfaces are cheap, mirrors are not.** Only surfaces smoother than a set roughness trace real reflections. Marble, glass and the smoked mirror do; plaster and terracotta do not. Keep large polished areas few.
- **Software ray tracing first.** It is the faster of Lumen's two modes. Hardware ray tracing is sharper in mirrors and costs more, rising with the number of objects. Stay on software unless a look problem forces the change, and measure both before deciding.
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

This corrects the settings draft, which called the 60 fps Lumen level "High" correctly but assumed Lumen had to be off below it. It does not: Performance keeps Lumen, which keeps the look (STYLE.md section 2). The Lumen-off proposal in DECISIONS.md P4 is therefore not needed unless measurements say otherwise.

The exact settings are in `tools/build/perf_rooms.json`, which the profiling run reads, so the page and the measurement cannot drift apart.

## 4. How it is measured

| Command | Measures | When |
|---|---|---|
| `tools\perf.cmd` | Every room view in `tools/build/perf_rooms.json` under every preset: average, 1 percent low, worst frame. About 4 minutes. Report: `reports\perf\latest.md` | After a room is built or relit, and before a checkpoint |
| `tools\nightly.cmd` | A moving fly-through in the editor, and the packaged game at 2560 x 1440 | Nightly |

`tools\perf.cmd` needs the Nocturne editor open with the level loaded, and the editor to itself: it obeys the Editor lock line in `docs/TASKS.md` like the nightly does. It changes graphics settings while it runs and puts them back; nothing is saved into the project.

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

- Jacob's graphics card and processor are not written down anywhere in the repository. The first `tools\perf.cmd` report should open with them, because every number here is relative to that PC.
- Whether software or hardware ray tracing is switched on in the project today.
- Whether the editor's "Use less CPU when in background" preference is on. If it is, every automated measurement reads low whenever the editor is not the front window.
- An interview with a MetaHuman on screen is the heaviest moment in the game and cannot be measured until Lucia is in the level (M4). The one fifth held back in section 1 is a guess until then.

Source for the Lumen facts: Epic's [Lumen Performance Guide](https://dev.epicgames.com/documentation/en-us/unreal-engine/lumen-performance-guide-for-unreal-engine), read 2026-12-20.
