# M3 art plan: the parlor and terrace at final quality, at night

Author: art-agent, 2026-12-19. For the level-builder holding the editor lock. Look A, Riviera Technicolor (STYLE.md section 1). Contains light spoilers from CASE.md.

Units are cm. +X east, +Y south (sea), +Z up, origin at the parlor floor centre. Box names are those in `tools/unreal/build_parlor_blockout.py`. Yaw 0 looks east, yaw 90 looks south.

All lighting, exposure and grade numbers are starting values worked out on paper. None has been seen in the editor. Tune each against the Look A reference frames and record the final value in PROGRESS.md.

Hex values marked (p) are proposed here because STYLE.md names the material but gives no colour.

## 1. Surfaces

### 1.1 How Megascans are obtained (checked by web search, 2026-12-19)

- Megascans are distributed only through Fab. In the editor that is the Fab window, signed in with an Epic Games account.
- Trade press (CG Channel, 80.lv, Digital Production, November 2026) reports that the whole Megascans library became free on Fab around 12 November 2026, under the Fab Standard License, which allows commercial games. I did not open Fab's own listings, so the price shown on each listing is the authority.
- I could not confirm the exact button labels in the 5.9 Fab window.

**What Jacob must do himself.** Sign in to Fab with his own Epic account, then find each item in the table below and add it to his library, accepting the licence. Only items whose listing shows Free. If one shows a price, skip it and tell us. We will not sign in, accept a licence or acquire anything for him. Once an item is in his library, the level-builder adds it to the project.

### 1.2 Owner's Fab list (12 items, in priority order)

| # | Item | Fab search terms | Fallback so work is not blocked |
|---|---|---|---|
| 1 | Whitewashed interior plaster | "white plaster wall", "painted plaster", "lime plaster" | Procedural: flat `#EDE6D6` with two noise layers driving roughness and a weak normal |
| 2 | Terracotta floor tile (cotto) | "terracotta tiles", "clay floor tiles", "cotto" | Procedural 30 cm tile grid with per-tile tint variation |
| 3 | Limestone paving slabs | "limestone floor", "beige stone pavement", "sandstone slabs" | Procedural slab grid, `#E9DCC3`, noise roughness |
| 4 | Smooth limestone or travertine block | "limestone", "travertine", "beige stone smooth" | Item 3's fallback without joints |
| 5 | Rough exterior stucco | "stucco wall", "rough plaster", "weathered white wall" | Item 1's fallback with a stronger normal and a grime gradient at the base |
| 6 | Dark walnut wood | "walnut wood", "dark wood veneer", "varnished wood" | Starter Content `M_Wood_Walnut` if the pack is added; otherwise procedural grain |
| 7 | Sun-faded painted wood | "painted wood weathered", "old painted planks", "peeling paint wood" | Item 6's fallback, recoloured, roughness 0.7 |
| 8 | White gravel or crushed shell | "white gravel", "crushed shell", "beach pebbles white" | Procedural: tinted cellular noise with a height-driven normal |
| 9 | Lemon tree (3D plant) | "lemon tree", "citrus tree", "orange tree" | Meshy background tree, kept more than 3 m from the player's path, listed as placeholder |
| 10 | Bougainvillea or a flowering climber | "bougainvillea", "flowering vine", "ivy" | Any free ivy with blossom cards tinted `#C2375B`; otherwise omit and list as placeholder |
| 11 | Beige or cream marble | "cream marble", "beige marble polished", "botticino" | Procedural veined marble |
| 12 | Sooty brick for the firebox | "old brick dark", "fire brick", "soot brick" | Item 2's fallback, darkened to `#2A2422` |

Vietri majolica, brass, glass, linen, velvet and the sea are not on the list. The art-agent authors them in the engine (procedural materials and its own tile pattern), so they need nothing from Jacob.

### 1.3 Surface list

| Surface (greybox element) | Material | Colour | Roughness | Tiling | Source |
|---|---|---|---|---|---|
| `Parlor_Floor`, field | Cotto tile 30 x 30, waxed, laid on the diagonal | `#B5683F` (p) | 0.35 to 0.55, polished along walking lines | 240 cm | Item 2 |
| `Parlor_Floor`, border band 40 wide, set 60 in from the walls | Vietri majolica 20 x 20 | Blue `#1F4E8C`, yellow `#E8C547`, green `#3F7D5A` (p) on off-white glaze | 0.15, crazed glaze | 80 cm | Authored |
| Interior walls (`Wall_N_*`, `Wall_W_*`, `Wall_E`, inner faces of `Wall_S_*`) | Whitewashed plaster | `#EDE6D6` (p) | 0.85 | 300 cm | Item 1 |
| `Parlor_Ceiling` | Same plaster between beams | `#EDE6D6` (p) | 0.9 | 300 cm | Item 1 |
| Ceiling beams, hall door, furniture | Dark walnut, oiled | `#3B2618` (p) | 0.45 | 200 cm along the grain | Item 6 |
| Skirting, door surrounds, thresholds, fireplace surround and mantel | Honed honey limestone | `#E9DCC3` | 0.5; thresholds scuffed to 0.7 | 150 cm | Item 4 |
| Hearth slab, coffee table top | Cream marble, polished | `#E4D9C6` (p) | 0.15 | 150 cm | Item 11 |
| Firebox interior | Sooty brick | `#2A2422` (p) | 0.9 | 100 cm | Item 12 |
| `Terrace_Floor` | Limestone slabs 60 x 40, worn, moss in the joints near the balustrade | `#E9DCC3`, 15 percent darker than indoors | 0.6 | 240 cm | Item 3 |
| Shell path (new strip on `Terrace_Floor`, x 630 to 1400, y 430 to 550) | Crushed white shell. CASE.md C11 needs this exact surface outside the study doors | `#EFEBE2` (p) | 0.8 | 150 cm | Item 8 |
| `Balustrade_S`, `Balustrade_W`, `LemonWalk_Planter_E` | Limestone, weathered, lichen on top faces | `#E9DCC3`, 20 percent darker | 0.7 | 150 cm | Item 4 |
| Exterior faces of `Wall_S_*` and `Study_Wall_*` | Whitewashed stucco, damp staining in the lowest 40 cm | `#E6DFCF` (p) | 0.9 | 300 cm | Item 5 |
| Shutters and French door frames | Sun-faded paint over wood | Grey-green `#6F8F86` (p) | 0.7 | 100 cm | Item 7 |
| Handles, lamp stems, trolley, mirror frame | Polished brass, worn on the grips | `#B8893B` (p), metallic 1 | 0.25 | none | Authored |
| Door glass | Clear glass with slight waviness in the normal | none | 0.05 | none | Authored |
| Overmantel mirror | Smoked mirror glass | `#3A332C` (p) tint | 0.2 (see section 5) | none | Authored |
| `Sea` | Dark water with a moon glitter path | `#14325C` | 0.1, two panning normals | 800 cm | Authored |

## 2. Architecture upgrades

| Greybox element | Becomes | Dimensions |
|---|---|---|
| Three south openings, with `Wall_S_OverDoor_0..2` | Arched French doors. The semicircular head replaces the flat lintel. | Opening 160 wide. Spring line at z 180, crown at z 260 (radius 80). Two glazed leaves, each 80 x 180 x 5, with three panes per leaf and a fixed fanlight above. Leaves open inward 90 degrees against the 30 cm reveals. Limestone threshold 160 x 30 x 2. |
| Same openings, exterior | Louvred shutters folded flat against the outer wall | Two per opening, each 80 x 260 x 4, louvres at 6 cm pitch |
| `Door_Study_French_Closed`, `Study_Wall_OverDoor` | The same arched French door, closed and unlit, with a drawn linen sheer inside so no empty room shows. Shutters open. | 160 x 260 |
| `Door_Hall_Closed`, `Wall_N_OverDoor` | Double panelled walnut door, closed, in a limestone architrave | Leaves 60 x 220 x 5; architrave 12 wide, projecting 4; brass knobs at z 100 |
| `Door_Service_Closed`, `Wall_W_OverDoor` | Jib door, flush with the wall and plastered to match, one small brass knob. Easy to miss, which suits the fuse passage. | 100 x 220 x 5 |
| `Parlor_Ceiling` | Five walnut beams running north to south, with a small plaster cove at the wall head | Beams 20 wide x 25 deep, z 375 to 400, at x = -500, -250, 0, 250, 500. Cove 10 x 10. |
| Interior walls | Limestone skirting | 15 high x 2 deep, mitred at corners |
| `Fireplace_Surround`, `Fireplace_Mantel` | Carved limestone surround, marble hearth slab, brick firebox. Unlit (see section 4). | Surround 220 x 40 x 140. Opening 110 wide x 90 high x 35 deep. Mantel 260 x 55 x 15 as built. Hearth slab 240 x 60 x 3. |
| `Wall_E` above the mantel | Smoked mirror in a brass frame | 160 wide x 120 high, z 165 to 285, centred on y = 0 |
| `Balustrade_S`, `Balustrade_W` | Turned balusters between piers | Plinth 15 high, balusters 65 high at 18 cm centres, rail 20 high x 30 wide. Piers 40 x 40 x 110 every 300 cm. About 145 balusters, one instanced mesh. |
| `LemonWalk_Planter_E` | Raised limestone planter holding two lemon trees | Widen from 30 to 90 (x 1340 to 1430), keep 120 high. The planter's own collision covers the added 60 cm; do not move `Blocker_E`. Rebuild navigation. |
| `Blocker_*`, `NavBounds`, `PlayerStart` | Unchanged | none |

## 3. Furniture and props

HERO means seen within 1 m and built or reviewed by hand. BACKGROUND may be a Meshy mesh; anything within 2 m of the player's path still needs the 50 cm review (PLAN.md M3).

| Prop | Tag | Size (w x d x h) | Position | Material and period notes |
|---|---|---|---|---|
| Sofa | HERO | 220 x 90 x 80 | `Sofa` box | 1950s Italian, low and long, tapered walnut legs. Velvet in sea blue `#14325C`. |
| Armchairs x2 | HERO | 90 x 90 x 85 | `Armchair_N`, `Armchair_S` | Same family, cream linen. A suspect sits here in M4, so the seat and arms get the most care. |
| Coffee table | HERO | 120 x 80 x 42 | `CoffeeTable` | Walnut frame, cream marble top |
| Bowl of lemons | BACKGROUND | 30 dia x 12 | Centre of `CoffeeTable`, z 42 | Majolica bowl. No cut flowers anywhere in the parlor: tuberose scent is clue C07 in the study. |
| Card table | HERO | 100 x 100 x 74 | `CardTable` | Walnut, green baize top, brass corners |
| Card chairs x4 | BACKGROUND | 44 x 44 x 90 | `CardChair_0..3` | Walnut, cane seats |
| **C02** role cards | HERO | Each card 7 x 12 | On `CardTable`, around (-290, -90, 74) | Fictional Casa Vale card backs in blue and gold. No red on faces or backs. Which cards lie face up is a question (section 6). |
| **C01** printed programme | HERO | 14 x 21, folded card | One on `CardTable` at (-250, -55, 74); a second on `CoffeeTable` at (450, 25, 42) | Cream card, letterpress look, period serif, Casa Vale crest. Text exactly as CASE.md section 3 item 3. Must be legible at 50 cm. |
| Candlestick | HERO | 10 dia x 16 | `CardTable` at (-280, -80, 74) | Brass, ivory candle, real flame card |
| Radiogram | HERO | 120 x 45 x 90 | `Radiogram` | Walnut cabinet, cloth grille, lit amber dial, fictional maker's badge. One LP sleeve with a fictional cover leans against it. |
| Drinks trolley | HERO | 80 x 50 x 85 | `DrinksTrolley` | Brass and glass, two tiers. Cut-glass decanters, soda siphon, ice bucket, six glasses. Hero glass material. Fictional labels. No red liquid (see section 6). |
| Writing desk | BACKGROUND | 140 x 60 x 76 | `WritingDesk` | Walnut, leather blotter, pen tray. No telephone. |
| Desk lamp | BACKGROUND | 20 dia x 40 | `WritingDesk` at (170, -370, 76) | Brass, cream shade |
| Standard lamps x2 | HERO | 45 dia shade x 160 | `Lamp_Standard_NE`, `Lamp_Standard_SW` | Brass stem, pleated linen shade, cloth flex |
| Rug | HERO | 620 x 400 | `Rug` box, trimmed to end at x 520 so it clears the hearth | Flat-woven wool in navy, ochre and cream. No red. |
| Mantel clock | HERO | 30 x 15 x 40 | Mantel at (572, 0, 155) | Brass and walnut. This is the clock of STYLE.md section 7. Separate hand meshes so code can set the time later. |
| Mantel candelabra x2 | BACKGROUND | 25 x 12 x 35 | Mantel at (572, -90, 155) and (572, 90, 155) | Brass, three candles each |
| Bookcase | BACKGROUND | 240 x 35 x 220 | Against `Wall_N_West`, x -450 to -210, y -400 to -365 | Walnut. Meshy books allowed; needs the 50 cm review. |
| Curtains, three pairs | BACKGROUND | Each panel 100 x 300 | Inside each south opening, tied back to the piers | Unlined cream linen, brass rods at z 320 |
| Seascape painting | BACKGROUND | 120 x 90 | `Wall_W_South`, centred at y 200, z 180 | Gilt frame, original image, no signature |
| Ashtrays x2 | BACKGROUND | 12 dia | `CoffeeTable`, `CardTable` | Brass. Left empty until writer-agent says what they should hold. |
| Terrace table | HERO | 100 x 100 x 75 | `Terrace_Table` | Wrought iron painted white, marble top (see section 6 on size) |
| Terrace chairs x4 | BACKGROUND | 45 x 45 x 88 | Around `Terrace_Table` | Wrought iron, linen cushions. No plastic. |
| Hurricane lamp | HERO | 15 dia x 30 | `Terrace_Table` at (250, 670, 75) | Glass chimney, brass base |
| Wall lanterns x2 | BACKGROUND | 20 x 25 x 45 | South face of the piers at (-200, 438, 230) and (200, 438, 230) | Wrought iron and glass |
| Lemon trees in pots x4 | BACKGROUND | Pot 60 dia x 55, tree to 260 | Beside balustrade piers at x = -450, -150, 450, 750, y 860 | Terracotta pots, fruit `#E8C547` |
| Lemon trees x2 | BACKGROUND | To 300 | In `LemonWalk_Planter_E` at (1385, 560) and (1385, 800) | Item 9 |
| Bougainvillea | BACKGROUND | About 300 x 40 x 350 | Climbing the exterior of `Study_Wall_W`, x 640 to 920, y 430 to 470 | `#C2375B`. The only red in either area. |
| Stone bench | BACKGROUND | 150 x 45 x 45 | Against `Balustrade_S`, centre (1200, 870) | Limestone, weathered |
| **C12 / C16** lemon walk ashtray | HERO | 28 dia x 8 | On the stone bench at (1200, 870, 45). Provisional (section 6). | Majolica dish. Inside: grey ash and a half-burnt sheet about 9 x 6 with the Casa Vale letterhead and the fragment text exactly as CASE.md C12. No cigarette end (C16). One mesh reads as "cigarette ash" from standing height and as a page at 50 cm. |

Not placed in M3: Enzo's lighter (C14) and the cufflinks (C03, C15) are worn by the characters and arrive in M4 and M5. The fuse cupboard is behind the closed service door.

## 4. Lighting, Look A, night

**Moon** (`Moon`, directional). Keep the greybox rotation, pitch -28 and yaw -115, which puts the moon over the sea to the south-south-east so it rakes in through the south doors. 1.5 lux, colour (0.75, 0.85, 1.0), source angle 0.6 degrees, shadows on, volumetric scattering 1.0.

**Sky.** `SkyAtmosphere` with the moon as its atmosphere light. `SkyLight` with real-time capture, intensity 1.0, no tint. Add a star layer only if it costs nothing measurable.

**Fog** (`HeightFog`). Density 0.008, height falloff 0.2, inscattering colour `#14325C`, volumetric fog on, scattering distribution 0.3, view distance 6000.

**Local lights.** All in candelas, temperature mode on. The fireplace is unlit: it is a warm August night with a sirocco (CASE.md section 1). Delete `Fire_Glow`; the mantel candles replace it.

| Light | Type | Position | Colour | Intensity | Attenuation | Source radius | Shadows |
|---|---|---|---|---|---|---|---|
| `Lamp_NE` | Point | (555, -345, 140) | 2700 K | 60 cd | 900 | 8 | On |
| `Lamp_SW` | Point | (-545, 345, 140) | 2700 K | 60 cd | 900 | 8 | On |
| `Candle_CardTable` | Point | (-280, -80, 94) | 1900 K | 8 cd | 350 | 1 | On |
| `Lamp_Desk` | Point | (170, -370, 108) | 2700 K | 20 cd | 450 | 5 | Off |
| `Sconce_Trolley` (replaces `Trolley_Lamp`; add a brass wall sconce) | Point | (-80, -392, 180) | 2700 K | 20 cd | 500 | 5 | Off |
| `Candles_Mantel_N`, `_S` | Point | (572, -90, 195), (572, 90, 195) | 1900 K | 6 cd each | 300 | 2 | Off |
| `Radiogram_Dial` | Rect, 20 x 6, facing east | (-553, 60, 70) | `#F2A33A` | 1.5 cd | 150 | none | Off |
| `Lantern_W`, `Lantern_E` | Point | (-200, 450, 230), (200, 450, 230) | 2700 K | 12 cd each | 600 | 5 | Off |
| `Candle_Terrace` | Point | (250, 670, 92) | 1900 K | 6 cd | 400 | 1 | On |

That is 11 local lights, 4 of them casting shadows, plus the moon.

- Lampshades and candle flames carry an emissive of about 20 cd/m2 so they bloom.
- No light of any kind east of x = 630. The lemon walk and the study doors are lit by the moon only. The story depends on it: at 22:49 a lighter flare is the only thing that shows a face there.

**Exposure.** Manual, locked per area, set in two bounded post-process volumes. `PPV_Global` keeps the grade.

- `PPV_Parlor` covers the parlor box: exposure compensation -2.0.
- `PPV_Terrace` covers the terrace: exposure compensation -1.0.
- Blend radius 150 on each. The terrace must still read darker than the parlor when seen through the doors.

**Grade** (in `PPV_Global`).

| Setting | Value |
|---|---|
| White balance | 6500 K, tint 0 |
| Bloom | Standard, intensity 0.6, threshold -1; tint the two largest bloom sizes `#FFC872` to stand in for halation |
| Film | Slope 0.85, toe 0.5, shoulder 0.35 |
| Saturation | Global 1.10 |
| Shadows gain | (0.94, 0.96, 1.08), which keeps shadows navy and plum |
| Highlights gain | (1.05, 1.00, 0.92) |
| Film grain | 0.25 |
| Vignette | 0.35 |
| Chromatic aberration, motion blur, depth of field | 0 or off during exploration |
| Lumen | Global illumination quality 1; final gather quality 2; reflection quality 1 |

**Beauty cameras** (16:9; field of view 80 unless stated).

| # | Shot | Position | Yaw, pitch |
|---|---|---|---|
| 1 | Parlor wide from the north-west corner | (-540, -340, 160) | 30, -5 |
| 2 | Hearth group: sofa back, mantel clock, mirror (field of view 40) | (120, 0, 130) | 0, 0 |
| 3 | Card table by candlelight: programme and cards (field of view 40) | (-150, 40, 125) | -137, -15 |
| 4 | Moon and sea through the middle doors | (0, 150, 160) | 90, 0 |
| 5 | The glowing parlor from the terrace | (0, 880, 160) | -90, 0 |
| 6 | Lemon walk: ashtray in the foreground, dark study doors, parlor glow beyond | (1360, 860, 150) | 195, -8 |

## 5. Performance budget

Target is 60 fps at 1440p with Lumen. Jacob's GPU is not recorded anywhere, so these assume a mid to high card and need one measurement on his machine.

| Area | Limit |
|---|---|
| GPU frame time in M3 | 10.5 ms or less in the empty rooms. That leaves about 4 ms for three MetaHumans in M4 and M5 and 2 ms of margin. |
| Upscaling | TSR from 67 percent screen percentage |
| Lumen | 5 ms or less for global illumination plus reflections. Try hardware ray tracing first; fall back to software tracing if the frame budget is missed. |
| Local lights | 12 in the level; at most 3 overlapping any one surface; attenuation radius 900 or less |
| Shadow-casting lights | The moon plus at most 4 local lights in any view. Virtual shadow maps, 2.5 ms or less. |
| Textures | Tiling surfaces 4K only for the floor, walls and terrace paving, otherwise 2K. Hero props 2K. Background props 1K. C01 and C12 get a dedicated 2K so the text stays sharp. Streaming pool 3 GB or less. |
| Nanite | On for every opaque static mesh over about 300 triangles (architecture, balusters, furniture). Off for glass, curtains and flame cards. Lemon trees: Nanite only if the asset ships that way, otherwise three LODs. At most 8 trees. |
| Translucency | Six door leaves, the trolley glass, the hurricane lamp. No stacked refraction outside the trolley. |
| Mirror | Roughness 0.2 or more and smoked, so it never needs a sharp full-scene reflection |
| Draw calls | 1,500 or less; balusters and shutter louvres instanced |

## 6. Open questions and proposals (not designed here)

1. **The lemon walk is too short for the story.** In the greybox the terrace ends at x = 1400, about 4 m from the study doors (x 930 to 1090). CASE.md has Lucia at the "far end" of a walk "along the cliff", unseen by Enzo at the ashtray on a bright night. Proposal: decide the walk's real length and the ashtray's position before M5. The M3 ashtray position is provisional.
2. **The garden steps are missing.** Nico sees the study doors from "the garden steps, below the terrace" (T1). No steps exist and `Balustrade_W` closes the west end. Proposal: director to place them.
3. **Dinner table.** CASE.md puts dinner for five on the terrace; `Terrace_Table` is 100 x 100. Either dinner was at another table or this one should grow to about 240 x 100. Related: the staff left after serving, so is the table still laid?
4. **Fire.** The greybox has `Fire_Glow`; this plan removes it for an August night. Say so if a lit fire is wanted.
5. **Red.** STYLE.md limits red to the scarf, the lipstick and the bougainvillea. Lucia's fixed answer is "Campari soda", a red drink and a real brand, and playing-card faces are normally red. This plan keeps red out of the trolley and the cards. Confirm.
6. **Role cards on the table.** CASE.md C02 can be gathered by "look at the card table", yet each guest holds their own card. Which cards lie there, and face up or down?
7. **Clock hands.** STYLE.md makes the parlor clock the player's timekeeper. Driving the hands from game time is code, not art.
8. **Colours missing from STYLE.md.** Majolica, walnut, brass, shutter paint and plaster have no hex values. The (p) values above should be accepted or replaced, then added to STYLE.md by the director.
9. **Moon colour.** STYLE.md says a 6500 K moon; at a 6500 K white balance that renders neutral, not blue. This plan tints the moon slightly blue to reach the palette's ultramarine night.
