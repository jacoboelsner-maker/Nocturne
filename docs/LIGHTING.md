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
| Global grade | Bloom 0.6, soft shoulder, saturation 1.10, blue-leaning shadows, warm highlights, grain 0.25, vignette 0.35 | `PPV_Global` in `dress_parlor.py` |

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
| Parlor | Two standard lamps, desk lamp, sconce, card-table candle, mantel candles, radio dial | 2700 K lamps, 1900 K candles | 3 (two lamps, one candle) | -2.6 | none | `dress_parlor.py` |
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
