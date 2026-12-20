# BEAUTY.md: the art-direction pass on the villa

What read plain or unfinished in each room, what was chosen to fix it in Look A (Riviera Technicolor,
`docs/STYLE.md`), and the editor script that places it. Decision D50, task M6-P3.

**Status, honestly.** Written in a cloud thread with no Unreal editor, from the room screenshots in the
project files and from the build scripts. The pictures and shapes were looked at here (the sheet below);
nothing has been seen in the level. The script passes a dry run against the stand-in `unreal` module
(`tests/rooms/test_beauty.py`), which proves layout and rules, not looks. Every number is a first guess in
`tools/unreal/beauty_values.py`, to tune by screenshot on the PC.

![the pictures and shapes](rooms/beauty_sheet.jpg)

## 1. What read plain, room by room

| Room | What the screenshots show | Why it matters |
|---|---|---|
| Parlor | The rug is one flat navy slab, the largest thing in the room. The floor border is a flat blue band where STYLE.md promises majolica. Walls run bare from skirting to ceiling with no cornice. The curtains are six cream boards. The fireplace is a black rectangle. The painting on the west wall is a flat dark blue panel. No plant, nothing left lying on a table but the lemons | The parlor is where two of three interviews happen: it is behind the suspects' heads for hours |
| Study | Walls meet the ceiling with no cornice; the French doors have no curtains | Kept deliberately small: every object in this room is read as possible evidence |
| Terrace | Look A's palette names bougainvillea `#C2375B` as one of only three reds, and there is none in the level (ivy stands in). The wall lanterns are plain boxes, a modern shape. The facade between the arches is empty. The paving is one even tone. The sky has no stars | The terrace is the first thing seen through the arches and the game's postcard view |
| Lemon walk | The bed under the trees is bare soil | The walk must stay dark and plain (the case needs it), so very little is added |
| Garden steps, sea, cliff | Left alone | Sightline-critical or far off; see section 3 |

## 2. What was chosen

Everything is either already in the project (free Fab and Megascans pieces installed and unused or
underused) or made by the studio from nothing: pictures drawn by `tools/art/make_beauty_textures.py`, shapes
from `tools/unreal/beauty_shapes.py`. So the pass needs nothing from Jacob to run, and there is nothing new
to credit.

**Parlor**
- **The rug** gets a pattern: an ultramarine field with a quiet lattice, an ivory and ochre border, one
  long medallion. No red in it (red is the scarf, the lipstick and the bougainvillea only). It is laid on
  the existing rug by world position, so it cannot come out turned or stretched.
- **Majolica tiles** in the floor border: 20 cm tiles in cobalt, lemon and leaf green on a white glaze,
  glossier than the terracotta round them so the lamps catch them.
- **A plaster cornice** round the room, two steps, under the beams.
- **Curtains that hang in folds**, drawn back and tied at the waist, in the same ivory linen, in place of
  the flat boards. The old boards are hidden only once the new ones are in.
- **A brass fan screen** in the mouth of the unlit August hearth. It stands before the flat firebox (covering its middle, not all of it) and
  gives the mantel candles something to glint on.
- **Three painted plates** on the west wall between the service door and the radio, as on every wall of
  that coast.
- **Two botanical prints** over the writing desk, a lemon branch and lavender, in walnut frames. They carry
  no lettering: a named plant on a perfumer's wall could be read as a hint about a scent.
- **A painting in the west wall's frame**: the sea stacks off Capri by day, in place of the flat panel.
- **A palm in the south-east corner** (the free potted tree already in the project, which "reads as
  bamboo": right for a parlor corner) and **three books on the coffee table**.

**Study**: the cornice, and curtains with a brass rod at the French doors. They hang clear of the opening
and of the two leaves that swing in at the reveal. Nothing else.

**Terrace**
- **Bougainvillea** over the ivy on the study's outer wall, west of the French doors, where the east
  lantern and the parlor's light fall: fourteen sprays of papery bracts in the palette's own red. No petals
  on the ground: a player could take them for a trace.
- **The lanterns** get a cap, a small roof, a finial, a foot and a bracket in black iron: carriage lanterns.
- **Terracotta oil jars** under each lantern, on the piers between the arches: a tall one planted with a
  free shrub (agave if Jacob adds the pack in section 6), a small one with lavender (in the project, unused
  until now).
- **Damp marks on the paving** round the jars, under the folded shutters (never in a doorway) and along the balustrade:
  eight soft decals, so the stone is not one even tone. `BUILD_DECALS = False` removes them.
- **Stars**: one dome of about 1,700 stars, more along one band, none in the last degrees above the sea.
  The night's own data hides them at 05:20, before the sky greys (`data/night/atmosphere.json`, row
  `show NIGHT_SHOW_STARS`; `place_night.py` tags the dome by its label).

**Lemon walk**: ten windfall lemons on the soil of the bed and four low lavender plants between the
trees. Nothing under the first tree, nothing on the path.

## 3. What was left alone, on purpose

- **Every clue and everything near one.** Nothing is added with its middle within 70 cm of any actor tagged `Evidence`, and
  the script removes its own piece and says so if the real level differs from the dry run.
- **The study's rug, desk, side table and floor.** The crushed shell (C11) must read on that rug.
- **Ashtrays, cigarettes, cut flowers, glasses, decanters, candles.** Each is a clue's material somewhere
  (C07, C12, C16), so none is added anywhere.
- **The lemon walk's path, ashtray, wall and bench**, and the **garden steps**: sightlines of the case.
- **The balustrade's top and the view south**: the dawn shots look over it.
- **The card table and the writing desk's top** (C01, C02, D03).
- **Lights.** The pass makes none. Every light is still one of LIGHTING.md's.
- **The mirror, the sea's surface, the cliff.** Reflections and water are judged in the editor, not from here.

## 4. Budget (docs/PERF_BUDGET.md)

- At most 140 actors, held by a test. The dry run makes 81 with no free mesh, 94 with the meshes known to be in the project, and about ten more once the lavender is found.
- No light, no translucent surface but the eight decals and the star dome, and nothing solid but one unseen block round each pair of terrace jars.
- Small pieces cast no shadow and are asked to stay out of Lumen's scene (`affect_distance_field_lighting`
  off; the name of that switch in 5.9 is unchecked, and the script reports it if it is refused).
- Nine textures, 6.2 MB as PNG. The star map is 4096 x 1024, the rug 1488 x 960, the rest 1024 or less.
- Shapes are small: the largest is a bougainvillea spray at 2,880 triangles.

## 5. For the PC: run, look, tune

Run after every other room script and **before** `tools/unreal/night/place_night.py` (which must tag the
stars). Rerun after any rerun of `dress_parlor.py`, `build_grounds.py` or `build_study.py`.

```powershell
. .\tools\mcp.ps1
Invoke-UnrealPython -Code ((Get-Content tools\unreal\villa_kit.py, tools\unreal\beauty_shapes.py, tools\unreal\beauty_values.py, tools\unreal\beauty_pass.py -Raw) -join "`n")
```

Commit first. It deletes and rebuilds only the outliner folder `Beauty/`. It returns JSON: read `warnings`,
`skipped` (a picture or shape that did not arrive) and `removed` (pieces taken out for standing near
evidence). Then run `tests\m2_walk_fps.py` and `tools\perf.cmd`.

Look at these first, each with the value that fixes it:

1. **The rug.** If the pattern does not sit on the rug, the floor material's world mapping did not connect
   (the report says so). `RUG_TINT` darkens it if it pulls the eye from faces.
2. **The stars.** If they crowd the horizon and thin out overhead, set `STARS_FLIP_V = True` and
   `REMAKE = ('SM_Beauty_StarDome',)`. `STARS_BRIGHT` if they are too loud or cannot be seen. Check they are
   not fogged out, and that they are gone at clock 05:20.
3. **The pictures.** If they come in reversed or upside down, `PICTURE_MIRROR` or `PICTURE_FLIP`. Thin shapes are written with both faces sharing points, so their shading may look odd: a two-sided material is the fix to try.
4. **The curtains and the fan.** Shapes come in through the OBJ importer as the study's props did. If one
   is inside out it will still show (thin shapes are written both ways round) but may shade oddly.
5. **The bougainvillea.** It should read as flowers on the ivy by lantern light, not as confetti. Fewer and
   larger is the first thing to try (the list of places is in the script); `BOUGAINVILLEA = False` removes it.
6. **The damp marks.** Subtle or gone: `DECAL_OPACITY`, `BUILD_DECALS`.
7. **The plants.** `plants` in the report shows which meshes the search found. Pin a path in
   `BEAUTY_ASSETS` if it picked the wrong one; `''` switches a plant off. The parlor palm must not sway.
8. **From each suspect's interview camera**, that nothing new sits badly behind a head.

## 6. For Jacob: one optional thing to add to the Fab library

Nothing is needed. One free pack would improve the terrace, and the script uses it by itself once it is in
the project:

- [Mediterranean Vegetation: Plant Pack I](https://www.fab.com/listings/41b3889d-1a98-41e1-850e-c8b417840da0)
  (Project Nature, free on 2026-12-20). Its agave goes in the two tall terrace jars in place of the shrub.
  Pack II by the same maker is already in the project.

## 7. Not proven, and open

- Nothing has been seen in Unreal: the three small materials the script builds (a picture on a mesh, a
  picture laid on the floor, the decal, the stars), the decal actor's property names, and how any of it
  looks under Lumen at night.
- The painting and the prints are drawn by a program. They were judged at a small size here; at 50 cm they
  may read as flat print. They are background (2 m and beyond), not examine objects.
- A scanned rug and scanned tiles would beat drawn ones close up. Megascans has free candidates (a rug scan,
  "Patterned Floor Tiles"), but their look could not be judged from here, so none is asked for yet.
- Megascans "Bougainvillea Flower" is a free leaf and petal sheet; a vine built from it in the editor would
  beat the modelled sprays.
- The terrace dinner table's white pedestal and the smoked mirror reading as black are noted and not touched.
