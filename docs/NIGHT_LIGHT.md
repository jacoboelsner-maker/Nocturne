# The light and the air of the night

What the hour does to the villa between 23:10 and the launch at 06:10, in Look A (Riviera Technicolor): where the moon stands, how far the candles have burned, the colour of the sea and the sky, the grey before dawn, and the sounds of the island. Decision: `docs/DECISIONS.md`, D43. Task: M6-P2. It rides on the clock of the night (`docs/CLOCK.md`, D39).

**State on 2026-12-20:** the values are data, the helper works them out and hands them to the game, and all of that is tested in the cloud (`tests/test_atmosphere.py`). The game's side is one editor script and one graph, and has **not been run in Unreal**. Every number after 23:10 is a first guess nobody has seen or heard. Section 6 is the queue for the PC.

![The night at a glance](rooms/night_hours.png)

The chart is drawn from the data (`python -m tools.unreal.night.draw_hours`). It is not a picture of the game.

## 1. What the player notices

- **23:10.** The level exactly as it was tuned in M3: a bright moon in the south-east, every candle lit, a sirocco moving the shutter, moths at the lantern, the fishing boats' lamps out on the water.
- **Towards one.** The moon climbs and swings south. The ice in the glasses on the trolley stops settling. The cicada by the lantern gives up.
- **Two to four, the small hours.** The moon is at its highest and its patch on the study floor is at its shortest, square to the doors. The crickets thin (the clock's doing) and the sea is the loudest thing on the island. The wind drops until the shutter stops knocking. The house creaks more as it cools. The picture is a little colder and closer. By four the first mantel candle has guttered out and the rest are stubs: "the lamps look tired".
- **Half past four to five.** A candle on the dinner table goes out, and the terrace has one shadow-casting light fewer. The fishing boats go home. A dead calm.
- **A quarter past five.** A grey line where the sea ends: the sky itself begins to lift, and goes on lifting until the launch. Colour starts to drain out of the picture, the blue leaves the shadows, a thin mist stands on the water, the sea turns from ultramarine to pewter, and the moon, now low in the south-west, pales in colour but not in strength.
- **A quarter to six.** The sky is going pale. The moths are gone, the first birds are in (the clock's), a morning air moves the shutter again.
- **Six.** The parlor in grey light, the lamps still on and no longer needed, three candles left of nine. The dawn sequences take the light from here: the sun and the launch are theirs (`tools/unreal/build_sequences.py`). They key only the sun, the moon and the sky light, so when the case is closed the helper sends one last set that takes both grades off and puts the fog, the sea and the fishing lamps as they are at 06:10, whatever the hour of the verdict. The endings play in colour.

Nothing here is a clue, and nothing here is put on screen as text. The story's five hour captions (`data/story/scenes.json`, NIGHT_HOURS) were written first; the light was fitted to them and tests hold the two together.

## 2. The night in numbers

| Time | Moon: height, bearing, lux | Candles lit | Shortest left | Small-hours grade | Grey | Sky light | Sky itself | Fog | Wind | Sea (sound) | Crickets | Birds | Moths | Fishing lamps | Shadow lights, worst view |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 23:10 | 28°, 155°, 1.20 | 9 of 9 | 6.0 cm | 0.00 | 0.00 | x1.00 | x1.00 | 0.0080 | 1.00 | 1.00 | 1.00 | 0.00 | 1.00 | out | 5 |
| 00:00 | 33°, 162°, 1.23 | 9 of 9 | 5.3 cm | 0.14 | 0.00 | x1.00 | x1.00 | 0.0080 | 0.91 | 1.00 | 1.00 | 0.00 | 0.91 | out | 5 |
| 01:00 | 38°, 171°, 1.26 | 9 of 9 | 4.4 cm | 0.30 | 0.00 | x1.00 | x1.00 | 0.0080 | 0.80 | 1.00 | 1.00 | 0.00 | 0.81 | out | 5 |
| 02:00 | 41°, 180°, 1.30 | 9 of 9 | 3.5 cm | 0.55 | 0.00 | x1.00 | x1.00 | 0.0080 | 0.65 | 1.00 | 1.00 | 0.00 | 0.70 | out | 5 |
| 03:00 | 40°, 190°, 1.23 | 9 of 9 | 2.7 cm | 0.80 | 0.00 | x1.00 | x1.00 | 0.0090 | 0.50 | 1.15 | 0.30 | 0.00 | 0.60 | out | 5 |
| 04:00 | 36°, 200°, 1.15 | 8 of 9 | 1.8 cm | 1.00 | 0.00 | x1.00 | x1.00 | 0.0100 | 0.33 | 1.12 | 0.30 | 0.00 | 0.42 | out | 5 |
| 05:00 | 30°, 209°, 1.11 | 6 of 9 | 1.6 cm | 0.60 | 0.00 | x1.00 | x1.00 | 0.0116 | 0.38 | 1.10 | 0.30 | 0.00 | 0.24 | gone | 4 |
| 05:15 | 28.2°, 211°, 1.10 | 6 of 9 | 1.4 cm | 0.40 | 0.25 | x1.00 | x1.60 | 0.0120 | 0.44 | 1.08 | 0.30 | 0.00 | 0.20 | gone | 4 |
| 05:30 | 26.5°, 213°, 1.07 | 5 of 9 | 1.3 cm | 0.20 | 0.60 | x1.55 | x2.60 | 0.0125 | 0.50 | 1.06 | 0.30 | 0.00 | 0.10 | gone | 4 |
| 05:45 | 24.8°, 215°, 1.05 | 4 of 9 | 1.8 cm | 0.00 | 0.90 | x2.09 | x4.00 | 0.0130 | 0.65 | 1.04 | 0.25 | 0.17 | 0.00 | gone | 4 |
| 06:00 | 23°, 217°, 1.02 | 3 of 9 | 2.4 cm | 0.00 | 1.00 | x2.64 | x5.50 | 0.0124 | 0.80 | 1.01 | 0.10 | 0.67 | 0.00 | gone | 4 |
| 06:10 | 22°, 218°, 1.00 | 3 of 9 | 2.2 cm | 0.00 | 0.80 | x3.00 | x6.00 | 0.0120 | 0.90 | 1.00 | 0.00 | 1.00 | 0.00 | gone | 4 |

The moon's bearing is by the compass (180 is due south). The grades are weights, 0 to 1. Sky light is a multiple of its night strength (the clock's). Sky itself is how many times its night brightness the sky dome is, before its colour (section 3). Sound columns are multiples of each sound's own level. "Shadow lights, worst view" counts the heaviest view there is, from the terrace through the arches: the parlor's, the terrace's and the moon.

## 3. Why it is this way

- **The moon moves, a little.** 18 August 1962 was three nights after a full moon (from memory, not checked against an almanac), so a real moon that night rose in the evening, stood high in the south in the small hours and was still up in the south-west at dawn. The game's moon does the same over a shorter arc: from the south-east at 28 degrees (where M3 put it) through due south at 41 degrees at two, to the south-west at 23 degrees by six. It never sets and never leaves the sea side of the house, so it keeps doing its three jobs (`docs/LIGHTING.md`): its patch stays on the study floor and crosses it from west to east like the hand of a clock, the lemon walk stays moonlit, and it lies on the sea south of the terrace. A test walks the patch across the floor and checks Lucia's bench is in moonlight at every hour.
- **Candles are the clock you can see.** Each of the nine burns down from its length at 23:10 and the flame follows the tip. Six die during the night, one at a time, each guttering for six minutes first: the short mantel tapers at 03:40 and 04:25, a dinner candle at 04:40, the middle tapers at 05:20 and 05:50, the other dinner candle at 05:35. The card table candle, which is Enzo's key light, and one taper in each mantel group last the night, so no interview place loses its light before the last call.
- **Electric lamps do not change.** Every light has a source (STYLE.md section 2), and a lamp has no reason to dim. The lamps look tired at four because the candles round them are low, and unneeded at six because the sky has come up.
- **The grey is a grade and a brighter sky, not a new light.** Two unbound grade volumes are laid over the global grade by weight: a small-hours grade (colder, deeper navy, peaking at four) and the grey before dawn (colour drained, neutral shadows, thinner bloom, and a small lift: gain 1.18, offset 0.012). Neither touches exposure, which stays locked per room. The sky light's rise is the clock's and is left alone.
- **The sky itself lifts from five.** First seen on the PC (2026-12-20): at 05:45 the picture was darker than at 23:10 and the sky black, because the moon is the sky's only light and was being dimmed toward dawn, and the grey grade only took colour out. Now the moon keeps its strength (1.1 lux at 05:15, 1.0 at 06:10; it pales by colour alone), and the sky atmosphere's own brightness (its sky luminance factor) is multiplied: 1 until 05:00, 1.6 at 05:15, 2.6 at 05:30, 4 at 05:45, 5.5 at 06:00, 6 at 06:10. The multiplier is warm (red most, blue least) because a sky lit by a blue moon is blue and the hour wants grey. The sky light captures the sky as it is, so the terrace and the lemon walk lift with it. No sun is lit below the horizon: that would be a new light, and the dawn sequences own the sun.
- **No red light, ever.** The dawn here is grey going to pale, never pink: red stays on the scarf, the lipstick and the bougainvillea. A test checks every colour at every hour.
- **Nothing is added.** The night never has more lights than 23:10 has, and from 04:40 it has fewer.

## 4. Performance (docs/PERF_BUDGET.md)

- **No new light, no new shadow.** The editor script adds two grade volumes and a few silent sound emitters, nothing else (a test checks it adds no light and moves nothing). Shadow-casting lights in the worst view: five at 23:10, four from 04:40. Budget: six in view, three in a room.
- **The moon costs a shadow redraw only when the clock moves.** The clock moves when the detective does something, by one to three minutes, and the moon by at most 0.6 degrees with it: too small to see as a jump, and one frame's worth of shadow work after a question, not a cost per frame. Standing still, nothing in the scene changes at all. To check on the PC: that one moon step after a question is not felt as a hitch (section 6, step 6).
- **Things that move are marked as moving, and kept out of Lumen's scene.** The moon, nine candles and their flames are made movable; the candles are 2 cm wide and are switched out of distance field lighting, as section 2 of the budget asks for small props.
- **Most answers carry one row.** The moon is sent whenever the clock moves; the grade, fog, sea and sound beds every five minutes of the night; candle lengths every ten; a flame dying at its own minute. The helper remembers what each game has been sent, so the game sets nothing twice.
- **Fog.** Only its density is set; its colour is left to the sky (in Unreal 5 the sky atmosphere lights the fog, and a colour written in would be added on top). Its density rises from 0.008 to 0.013 before dawn. Volumetric fog's cost does not depend on density, but this is unmeasured: `tools\perf.cmd` should be run once with the helper's clock set to 05:45 (section 6, step 7).

## 5. Where it lives

| File | What it is |
|---|---|
| `data/night/atmosphere.json` | Every value: the curves, the candles, the two grades, the sound beds, the now-and-then sounds, the budget. Change the night here |
| `tools/suspect_brain/atmosphere.py` | Reads the data, works out any minute, and hands a game only what changed |
| `tools/suspect_brain/server.py` | `POST /bp/clock` now carries the rows after the clock's own; `fresh=1` asks for everything |
| `tools/unreal/night/place_night.py` | Editor script: tags what the hour changes, makes the two grade volumes and the emitters |
| `tools/unreal/night/bp_gamemode_night.dsl` | `BP_NocturneGameMode.NightRow`: sets what a row names. `dome` sets `SkyAtmosphereComponent.SetSkyLuminanceFactor` |
| `tools/unreal/clock/bp_detective_clock.dsl` | Two lines added: every row of the clock's answer goes to `NightRow`, and `fresh` is sent until the first answer |
| `tools/unreal/clock/apply_clock.ps1` | Now also adds `bNightSeen` and writes the night graph between the clock's two |
| `tools/unreal/night/draw_hours.py` | Draws the chart above |

The rows, after the clock's own line on the same answer (fields separated as the clock's are):

```
moon     pitch  yaw  lux  r  g  b
glow     tag  candelas                                  a candle light
candle   index  wax scale z  wax further down cm  flame further down cm  lit 0|1
grade    tag  weight
fog      density
skytint  r  g  b                                        the sky light's colour
dome     r  g  b                                        the sky itself, times its night brightness per channel
sea      r  g  b
bed      tag  level                                     a looping sound
show     tag  0|1                                       the fishing lamps, the stars
spot     tag  volume                                    a sound that happens now and then: play it once
```

- The first row sent at 23:10 sets the level to what it already is: the data's first values are the build scripts' values, and a test fails if either side moves without the other.
- A candle's two distances are how much further down to move it than the last row said, from where the level put it: the game keeps no record of where a candle began. A level that has just loaded has a new game id and so a new count here; a continued night is forgotten on purpose and sent whole. The game also says `fresh=1` until an answer has carried the hour to it, as a second guard.
- Now-and-then sounds are a matter of real seconds and chance, kept by the helper per game and not saved. They are handed over only while the player walks, never over a suspect's answer, and never in an interview.
- When the case is closed one last set is sent (both grades off, the air as at 06:10), then nothing: the dawn sequences have the light.
- If the data file is missing or wrong in any way, nothing is sent, nothing is marked as sent, and the clock's own answer is untouched.
- Time in an interview, the notebook or a pause does not count toward the now-and-then sounds, so a long talk does not end with all five at once.
- Crickets, dawn birds and the sky light's strength stay the clock's (`clock.air`, `ApplyNight`). Nothing is set twice.

## 6. Queue for the PC session

Commit the Unreal project first. This goes with the clock's queue (`docs/CLOCK.md` section 6) and replaces its steps 2 and 3:

0. **The sounds first.** The clock's and the night's sounds are not in the project until `tools/unreal/import_audio.py` has been run in the editor (`py "C:/Users/jacob/nocturne/tools/unreal/import_audio.py"`; it downloads, imports and sets classes, and leaves what exists alone). Then `place_audio.py`. Check `audio_src/import_report.json` for these, by name: `SFX_Clock_Tick`, `SFX_Clock_Chime_Quarter`, `SFX_Clock_Strike`, `AMB_Crickets_Bed`, `AMB_Dawn_Birds`, `AMB_Sea_Rocks`, `AMB_Leaves_Breeze`, `SFX_Lamp_Moths`, `SFX_Shutter_Knock_01` to `04`, `SFX_GlassDoor_Creak`, `SFX_Ice_Settle`, `AMB_Cicada_Lamp`. A sound that is missing only silences itself, and `place_clock.py` and `place_night.py` name each one under `problems`.
1. Fetch main. Restart the editor's brain so it has the new rows.
2. Run `tools/unreal/clock/place_clock.py`, then `tools/unreal/night/place_night.py`, through execute_python. Both after `dress_parlor.py`, the room scripts, `build_vista.py`, `place_audio.py` and `import_audio.py`, and again whenever one of those is rerun (they rebuild their actors and drop the tags). Read `problems` in the answer: each line says what will not change and why. A level tuned by hand since M3 shows up there as "the first row will reset it".
3. Run `.\tools\unreal\ui\apply_graphs.ps1 -GraphsOnly -Only bp_detective_ui`, then `.\tools\unreal\clock\apply_clock.ps1`. It writes three graphs: the clock's game mode graph, the night graph, the detective's clock graph. If either game mode graph is refused it does not write the detective's, so a clock that worked keeps working; fix the graph and run it again with `-GraphsOnly`.
4. Least sure in 5.9, to check first if the night graph will not compile (the list is also at the top of the graph file): an array of strings as an event's parameter (if refused, pass the row as one string and split it inside `NightRow`); `Light.LightComponent` and `ExponentialHeightFog.Component` read as properties; `PostProcessVolume.BlendWeight` set on a placed volume; `MeshComponent.SetVectorParameterValueOnMaterials`; a cast used inline as a value; `Actor.K2_AddActorWorldOffset` with two booleans after the vector; `SkyAtmosphere.SkyAtmosphereComponent` read as a property (if refused, `Actor.GetComponentByClass` and a cast); `AudioComponent.AdjustVolume` wants its pins by name in 5.9 (found on the PC, 2026-12-20: keep the PC's version of those two lines when merging).
5. With a screenshot each, at 23:10: nothing has changed from before this work (parlor wide, terrace, study through the doors). This is the first thing to prove.
6. To see the night without playing it: stop play, start the brain with `--test --save %TEMP%\nocturne-save.json`, examine one thing, quit to the title, edit `"clock"` inside `"state"` in that file, Continue. Take the same three screenshots and the lemon walk at 110 (01:00), 230 (03:00), 290 (04:00), 365 (05:15), 395 (05:45) and 408 (two questions from the last call). Then ask one question at 290 and watch for a hitch as the moon steps.
7. Run `tools\perf.cmd` once at 23:10 and once with the clock at 395. The Quality preset must hold 60 fps in both.
8. Look for, and fix in `data/night/atmosphere.json` (no graph changes needed for any of these):
   - the moon's glow disc through the balusters (LIGHTING.md, open point 4) is worse when the moon is low in the south-west after five: lower `moon_lux` there, or raise the last `moon_pitch` points;
   - whether the grey grade reads as dawn or as a dull picture (`grades`, `grade_grey`). It takes the blue out of the shadows for the last 45 minutes, which leans toward Look B: the 06:00 scene asks for grey light, but it is Jacob's look to judge;
   - **the grey before dawn (fixed once after the first PC look, to be looked at again).** `place_night.py` must be rerun (the grey volume now has `color_gain` 1.18, 1.18, 1.2 and `color_offset` 0.012, 0.012, 0.014) and `apply_clock.ps1 -GraphsOnly` (the night graph has the new `dome` row). Expected at clock 395 (05:45), to check by hand in the editor if the picture is still wrong: Moon intensity 1.05 lux; SkyAtmosphere, Sky Luminance Factor R 4.0, G 3.07, B 2.21 (4 times a warm white, #FFE3C4); SkyLight intensity 2.09 times its night value (the clock's); PPV_Night_Grey blend weight 0.9. At 410 (06:00): Moon 1.02; factor 5.5, 3.98, 2.65; sky light 2.64; grey weight 1.0. At 23:10 the factor is 1, 1, 1 and nothing has changed. If the sky is still dark, raise `dome_gain`; if it lifts but is blue, lower the green and blue of `dome_colour`; if the terrace floods, lower `dome_gain` before touching the grade. If the sky luminance factor does not reach the sky light's capture in 5.9 (the sky lifts and the ground does not), say so: the ground's share then goes on the clock's sky scale;
   - whether the launch "far out" at six still shows through fog at 0.012 (the last set leaves the fog there for the dawn shots): if not, lower the last `fog_density` points;
   - that an ending after a verdict at four and one at six both play in colour, with no fishing lamps;
   - whether the sea's pewter at 05:45 holds against the sky light at twice its night strength;
   - candles: that the tapers shorten from the top and stay in their cups, that the flames sit on the tips, and that the card table candle sinks into its stick and not through the table. If a flame floats or sinks, the mesh's origin is not where `pivot` says;
   - sound: that the sea does not jump loud at the first row. If it does, `AdjustVolume` sets the level outright in 5.9: say so, and the beds' levels become their own volumes times the curve;
   - that the fishing lamps go out without a pop in view (they are far off; if it shows, fade them by scale instead).
9. Run the in-game tests. The scripted play-through ends at 00:40, so it sees the moon swing about 13 degrees and no candle die.

## 7. Open, for whoever builds next

- **Stars.** The art-direction pass adds a star dome labelled `Stars` (`docs/BEAUTY.md`, D48). Curve `stars` and row `show NIGHT_SHOW_STARS` hide it at 05:20, between the second and third step of the dome's brightening; `place_night.py` tags it and only notes it when the pass has not run. A fade would be gentler than a cut: if the cut shows, give the star material's `Bright` a strength row instead.
- **The lemon walk at dawn.** The sky light at three times its night strength on the widest exposure in the game (-1.5) may be too bright by six. LIGHTING.md's question 2 (a white jacket at the ashtray cannot be told apart) is about 22:49, before play, and is not touched.
- **Capri's lights and the jetty lantern** are not built (D22) and have no hour.
- **The house settling** has no sound yet: `SFX_House_Settle_01` to `05` are cut by hand from `SFX_Door_Creaks_RAW` (AUDIO_MAP.md). Until then the row is sent and nothing answers it.
- **The candle flame's hiss** (`SFX_Candle_Flame`, one per lit candle in AUDIO_MAP.md) is not placed by any script, so it does not die with its flame.
- **The real sun.** Italy kept no summer time in 1962, so on the real island the sun was up by about a quarter past five. The story's hours (a grey line at 05:15, the launch at dawn, 06:10) are kept as written; nobody playing will check.
- **A lost answer.** A candle is moved by steps. If one answer from the helper is lost on the way, that candle stands a millimetre or two high until the level is next loaded. Rare on one PC, and not worth a handshake.
- **Easing.** Values are set at once, in steps too small to see. If a step shows (the grey grade moves by up to a tenth of its weight every five minutes), lower `steps.air_minutes` to 2 in the data: more rows, smaller steps, no graph change.
