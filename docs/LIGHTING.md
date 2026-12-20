# LIGHTING.md: night lighting and grade, room by room

The rules are in `docs/STYLE.md` section 2 (Look A: warm practicals against a cool moon; every light
has a source; exposure locked per room; the terrace darker than the parlor; the study the darkest
room). This file is the per-room spec that the build scripts implement, in one place, so a change to
one room can be weighed against the others.

**Status.** The parlor and terrace numbers were tuned by eye in M3 (`dress_parlor_values.py`). Every
other number is a first guess written without the editor and must be tuned by screenshot.

## Shared sources

| Source | Setting | Where set |
|---|---|---|
| Moon | Directional, from the south-east, 28 degrees up (pitch -28, yaw -115), 1.2 lux, colour (0.62, 0.75, 1.0) | `dress_parlor.py` |
| Sky | Real-time capture, intensity 1.0 | `dress_parlor.py` |
| Air | Height fog 0.008 with volumetric fog | `dress_parlor.py` |
| Global grade | Bloom 0.45 (`BLOOM`; 0.6 until D52), soft shoulder, saturation 1.10, blue-leaning shadows, warm highlights, grain 0.25, vignette 0.35 | `PPV_Global` in `dress_parlor.py` |

The moon's direction does work in three places: it rakes through the study's French doors toward
the desk, it throws the lemon trees' shadows across the walk, and it lays a path on the sea south
of the terrace. Do not change it for one room without checking the others.

## Through the night

Everything in this file is the villa at 23:10. From there the hour moves the moon, burns the candles down, and lays two grades over the global one (the small hours, and the grey before dawn); the lamps and every exposure stay as they are here. The values, the reasons and the PC's checks are in `docs/NIGHT_LIGHT.md` (D43), the numbers in `data/night/atmosphere.json`. If the moon, a candle light or a candle is retuned here, change the data's `built` values and first points too: `tests/test_atmosphere.py` fails until the two agree.

## Per room

Exposure is the locked bias of the room's post-process volume; higher is brighter. Darker places
get a wider exposure, as eyes do, and each volume blends over a few steps at its edge.

| Room | Sources (all motivated) | Colour | Shadow-casting | Exposure | Grade on top of global | Script |
|---|---|---|---|---|---|---|
| Parlor | Two standard lamps, desk lamp, sconce (each shaded lamp is a key and a glow, see below), card-table candle, mantel candles, radio dial | 2700 K lamps, 1900 K candles | 3 (the two lamps' keys, one candle) | -2.6 | none | `dress_parlor.py` |
| Terrace | Two wall lanterns, two candles on the dinner table, spill from the three arches, the moon | 2700 K, 1900 K | 1 (one table candle) | -2.2 (global) | none | `dress_parlor.py`, `build_grounds.py` |
| Study (as built) | Desk lamp, one soft shadowless fill so the bookcases read, the moon through the French doors. No candle (D30) | 2600 K lamp, 3000 K fill | 1 | -2.6 | none | `build_study.py` |
| Lemon walk | The moon only. **No light east of x = 630** | cool | 0 | -1.5 | shadows to blue, saturation just under 1, vignette 0.45 | `build_room_post.py` |
| Garden steps | The moon, spill from the parlor | cool | 0 | -1.8 | shadows to blue, vignette 0.40 | `build_room_post.py` |
| Jetty (not built: the jetty is never shown, `BUILD_JETTY_SET` stays False; values kept for reference) | One oil lantern, the moon on the water, Capri's lights | 2200 K | 1 | -1.2 | bloom 0.9, shadows to blue, vignette 0.50, grain 0.30 | `build_vista.py`, `build_room_post.py` |

Why these exposures: the parlor is the brightest place and sets the anchor. Stepping out to the
terrace opens up 0.4 stop; walking east into the lemon walk opens another 0.7 over three metres, so
the white shell path and the fruit come up out of the dark without a lamp. The study as built is locked
at the parlor's own -2.6: with its one lamp and a faint fill it is still the darkest room, and the
moon patch on the floor is the second brightest thing in it.

## The shaded lamps (D52)

Jacob's play test of the desktop build, 2026-12-20: "the room around the lamp looked very overexposed".

**Cause.** Every lamp was one bare point light inside its shade, and the shades cast no shadow. A point light
falls off with the square of the distance, and the lamps stand hard against white plaster: the standard lamps
45 cm from two walls, the desk lamp 30 cm, the sconce 12 cm. Worked out from the scripts' own numbers at the
parlor's locked exposure (-2.6), where 1.0 is a full white before the film curve:

| Place | Before | Now |
|---|---|---|
| East wall beside `Lamp_NE` | 209 lux, 7.3 | 35 lux, 1.2 |
| North wall behind the sconce | 913 lux, 32 | 18 lux, 0.64 |
| North wall behind the desk lamp | 155 lux, 5.4 | under 0.5 |
| Brightest plaster anywhere in the room | 32 | 1.3 (above the mantel candles) |
| Lucia's face on the sofa | 0.06 | 0.08 |
| Enzo's face at the card table | 0.12 | 0.12 |
| Nico's face in the west arch | 0.24 | 0.25 |

The wall by a lamp was up to five hundred times brighter than a face across the room, and the exposure was
set for the faces. No exposure holds both. Bloom at 0.6 with no threshold then spread each white patch into
a haze over the corner.

**Fix.** A shade lets light out into the room and glows itself; it does not light the wall behind it like a
bare bulb. So each shaded lamp is two lights (`dress_parlor.py`, numbers in `dress_parlor_values.py`):

| Light | Kind | What it does | Strength (before `LAMP_SCALE` 0.7) |
|---|---|---|---|
| `Lamp_NE`, `Lamp_SW` | Spot, half angles 50 and 75, 12 degrees down, turned into the room | The key: floor, furniture, faces. Casts the shadows. Nothing on the two walls of its own corner | 75 and 36 cd (`LAMP_KEYS`). SW is lower because Nico stands 1.3 m from it |
| `Lamp_NE_Glow`, `Lamp_SW_Glow` | Point, no shadows, reach 3 m | The warm patch on the wall beside the shade | 10 cd (`LAMP_GLOW_CD`) |
| `Lamp_Desk` | Spot, 30 and 60, 75 degrees down, leaning off the wall | A banker's lamp has a metal shade: a pool on the desk | 9 cd |
| `Sconce_Trolley` | Spot, 40 and 75, 35 degrees down, out from the wall | The drinks trolley, and the rim on Enzo's hair and shoulder | 24 cd |
| `Sconce_Trolley_Glow` | Point, no shadows, 22 cm off the wall | The wall round the sconce | 1.2 cd |

The candles are as they were (a candle is a bare flame). The terrace lantern lights moved from 25 to 32 cm
off the wall (`LANTERN_LIGHT_Y`). Bloom is 0.45. No exposure changed: the room's level is still -2.6, and
the night's data moves none of these lights.

**Held by** `tests/rooms/test_exposure.py`: no plaster in the parlor above 2.0, the terrace wall the same, no
face dimmer than the dimmest was before, the brightest plaster within 30 times the dimmest face, and the
check fails on the old lamps. It counts direct light only: Lumen's bounce comes on top, so the real room is
a little brighter everywhere than these numbers.

**What to turn if it still looks wrong on the PC** (all in `dress_parlor_values.py`, then rerun the script):

- A wall patch by a lamp still white: lower `LAMP_GLOW_CD` (or `SCONCE_GLOW_CD`).
- The whole room too bright or too dark: `EXPOSURE_PARLOR`, a third of a stop at a time (-2.9 is darker). Not `LAMP_SCALE`, which the study and the terrace share.
- Faces too dark on the sofa: raise `Lamp_NE` in `LAMP_KEYS`. The walls do not see it.
- A hard edge of light on the floor or the far wall: widen the gap between the two numbers of `LAMP_KEY_CONE` (the outer cannot pass 80).
- The corner behind a standard lamp reads dead: raise `LAMP_GLOW_CD` to 14 at most (the test stops it near 16, at the burn-out line).
- A haze round the lamps: `BLOOM` down to 0.35.

### Queue for the PC session

Commit the Unreal project first. The editor must be closed while Jacob plays (PERF notes), so do this when he is not.

1. Fetch main. Take the "before" pictures of step 4 from the level as it stands.
2. Rerun `dress_parlor_values.py` + `dress_parlor.py` the usual way, then everything that must follow it: the room scripts, `beauty_pass.py` if it has been run, `clock/place_clock.py` and `night/place_night.py` (they rebuild their actors and drop the tags). Read `warnings` in the parlor script's answer: a line naming `inner_cone_angle` or `outer_cone_angle` means the spot kept the engine's 44 degree cone and the room will be dark at the edges. In that case set the cones with `set_inner_cone_angle` / `set_outer_cone_angle` on the component and say so.
3. In the outliner, `Lighting/` must hold `Lamp_NE`, `Lamp_SW`, `Lamp_Desk` and `Sconce_Trolley` as spot lights and the three `_Glow` point lights. `place_night.py` must report no new problem: it only names candle lights.
4. Screenshots, before and after from the same places (`tools/unreal/capture.py`, 1600 x 900), into `checkpoints/M6/lamps/`:
   - `ne-corner`: from (250, -150, 160) looking at `Lamp_NE` (pitch -3, yaw -33). The plaster beside the shade must keep its cream colour and its texture; the shade is the brightest thing.
   - `sw-corner`: from (-250, 150, 160), pitch -3, yaw 147. The same, with Nico's mark in view.
   - `north-wall`: from (40, -60, 150), pitch 0, yaw -90: the sconce, the desk lamp, the clock. No white patch behind either; the desk top lit.
   - `parlor-wide`: the M3 wide shot (`p1-parlor-wide`). The room should read as pools of warm light with darker plaster between, not an even yellow.
   - `terrace-lanterns`: from (0, 700, 170), pitch 5, yaw -90.
   - one interview close-up of each suspect (the interview cameras): the key side of the face must not be darker than before.
5. The same six at 01:00, 03:00 and 05:45 (set the clock as in NIGHT_LIGHT.md section 6, step 6: 110, 230, 395). As candles die the lamps carry more of the room; at 05:45 the grey grade lifts the whole picture by 1.18, so look again at the wall beside each shade.
6. Package, and take `ne-corner` and `parlor-wide` in the packaged game, since that is where Jacob saw it. Also check the Picture page's Brightness is at its default (2.2) on his save before judging: he pressed those buttons in his test, and a raised value lifts everything.
7. `tests\m2_walk_fps.py` and `tools\perf.cmd`: three more lights without shadows in the parlor (eleven plain lights in view of twelve allowed).

**Not proven:** nothing here has been seen in Unreal. The numbers are direct light by arithmetic. The arithmetic also leaves out the fade toward each light's reach, so the sconce's rim on Enzo is about a quarter under its figure, and the keys cast shadows through a 150 degree cone, whose edges may come out soft or stretched. Unknown until
step 4: how much Lumen's bounce adds, whether the spots' edges show on the floor, whether the standard lamps'
corners now read too dark, and whether the study desk (67 lux on a white paper under `Study_Lamp_Light`, about
2.3) wants the same treatment. The study was left alone: nobody reported it.

## Budgets

- The outdoor volumes have priority 0.5: above the global grade, below the rooms' volumes (1.0), so a
  blend edge that touches a room's corner cannot pull that room's exposure.
- At most three shadow-casting local lights in any room, and none on the lemon walk. Everything
  else is shadowless. (The dry-run check allows two per new space.)
- Emissive beads (candle flames, Capri's lights, the fishing lamps) are not light actors.
- Red appears only on the scarf, Lucia's lipstick and the bougainvillea. No red light, ever.

## Faces

Interviews happen in the parlor. STYLE.md asks for a warm key at 45 degrees from a lamp and a cool
rim from the moon. The two standard lamps (north-east and south-west corners) and the three arches
on the south wall give that to anyone seated on the sofa, the armchairs or at the card table
facing into the room. If an interview is ever staged on the terrace, the key is the dinner candles
and the rim is the moon; the lemon walk has no key and is not an interview place.

## To check by screenshot

1. Capri at 2 km through the fog, and the size of its lights (about 4 m across) and of the fishing lamps.
2. The lemon walk at -1.5: do the lemons read, and is Enzo's mark at the ashtray still dark enough
   that a white jacket there cannot be told apart?
3. The step from the terrace into the walk: does the 3 m blend feel like eyes adjusting, or pump?
4. The M3 problem of a bright disc low through the balusters (the moon's glow): still open.
5. The shaded lamps (D52): the queue above.
