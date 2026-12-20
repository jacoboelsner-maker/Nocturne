# ROOMS.md: the villa beyond the parlor (SPOILERS)

Layouts, evidence positions, night lighting and dressing for every space the case needs outside the
parlor, and the editor scripts that build them. Facts come from `docs/CASE.md`; how clues are found
comes from `docs/EVIDENCE.md`; the look from `docs/STYLE.md`. Nothing here adds a clue, a suspect
fact or a mechanic. Rooms are the three of decision D2, plus the service passage that CASE.md
places off the parlor.

**Status, honestly.** Written in a cloud thread with no Unreal editor. The scripts pass a dry run
against a stand-in for the `unreal` module (`tests/rooms/`). That shows they are valid Python, rerun
cleanly, and pass the position checks the tests make (sightlines, shadow, walkability). The stand-in
accepts any `unreal` name and treats every free mesh as a 50 cm cube, so it cannot catch a wrong
property name or a mesh of an unexpected size. They have **not been run in Unreal**: materials,
light levels, real mesh sizes and the look are untested until the session on Jacob's PC runs them
and takes screenshots. Tuning numbers live in the `*_values.py` files for that reason.

Units are centimetres. +X is east, +Y is south (the sea), origin is the centre of the parlor floor.
Everything is in the one level, `Lvl_Parlor`, so the player walks between rooms with no loading.

| Space | Script | Size | Lights | Pieces (all from shapes) |
|---|---|---|---|---|
| Terrace, lemon walk, garden steps | `build_grounds.py` | walk 18.3 m x 2.7 m path; steps 1.6 m wide, 6 risers | 2 dinner candles, moon | 305 |
| Service passage and fuse cupboard (door shut, not to be run: D30) | `build_service_passage.py` | 2.7 x 1.4 x 2.6 m | 1 bare bulb | 54 |
| Sea, cliff, rock arm, fishing lamps (section 5) | `build_vista.py` | sea to 7 km, six boats | none | 48 |
| The jetty and Capri (section 5; **not built**: the jetty is never shown; `BUILD_JETTY_SET` stays False) | `build_vista.py` | jetty 16 m long, about 165 m from the villa | 1 jetty lantern | 119 more |
| Exposure and grade for the outdoor spaces (docs/LIGHTING.md) | `build_room_post.py` | 2 volumes (3 with the jetty set) | none | 0 |
| Study (as built in the level, see section 3; Fab furniture, not shapes) | `build_study.py` | 7.7 x 6.0 x 4.0 m | desk lamp, one soft fill, moon | 100 with the free pieces installed |

## How to run

Each room is three files sent together through `unreal-mcp` `execute_python`: the shared helpers,
the room's tuning values, the room script.

```powershell
. .\tools\mcp.ps1
Invoke-UnrealPython -Code ((Get-Content tools\unreal\villa_kit.py, tools\unreal\grounds_values.py, tools\unreal\build_grounds.py -Raw) -join "`n")
```

- Run order: `build_parlor_blockout.py`, `create_materials.py`, `create_meshes.py`, `prop_shapes.py` + `create_prop_meshes.py`, `dress_parlor.py`, then these. Last of all, the art-direction pass (`beauty_pass.py`, `docs/BEAUTY.md`), and after it `night/place_night.py`.
- `create_prop_meshes.py` makes the parlor's modelled props (mantel candelabra, coffee table, the radio's cabinet) under `/Game/Nocturne/Props`. Until it has run, `dress_parlor.py` builds those three from boxes as before and lists them under `props_still_boxes` in its report. With the cabinet modelled, the Fab radio moves from the writing desk onto it with its dial glow (D15: a valve radio on a cabinet); `RADIO_ON_CABINET = False` keeps it on the desk. If a flat top comes out inside out, set `SLAB_REVERSE = True` and rerun `create_prop_meshes.py`.
- **Rerun these after any rerun of the parlor scripts.** The parlor scripts put back the provisional
  M3 pieces (the east planter, the small terrace table) that these remove.
- Each script deletes and rebuilds only its own outliner folder (`Grounds/`, `Passage/`, `Study/`, `Vista/`, `Post/`).
  Commit before running, as the team rule says.
- Each returns JSON: pieces made, which free meshes it found (`fab_used`), what it built from simple
  shapes instead (`built_from_shapes`), and warnings to read.
- **Free assets only (D15).** Every dressing piece names a free Fab or Megascans mesh and has a
  version built from boxes and cylinders in the M3 material kit. If the mesh is installed it is
  used; if not, the shape version is, and the room is still complete. No script installs anything.
- The scripts add a few plain colour instances to the M3 material kit (leaf, soil, paper, porcelain,
  leather, red silk) under `/Game/Nocturne/Materials`. That is the only content they create.

Check after changes: `python3 tests/rooms/test_rooms.py` (also redraws the plan SVGs in `docs/rooms/`),
then `node tests/rooms/render_plans.js` to refresh the PNGs shown here.

---

## 1. Terrace, lemon walk and garden steps (`build_grounds.py`)

Decision D12 owed three layout fixes to the story. All three are here.

### 1a. The lemon walk

![plan](rooms/lemon_walk_plan.png)

**What the story needs.** At 22:49 Enzo leaves the study by the French doors, stops at the lemon
walk ashtray and burns two papers. The lighter flare shows his face to Lucia, who sits unseen at the
far end, where she had gone to read Arturo's letter by moonlight. So the walk must be long and
straight, dark at the ashtray, with a clear line from her seat to both the ashtray and the study
doors.

**Layout.** The walk runs east from the terrace, x 1430 to 3260 (18.3 m), on the line of the study's
south wall.

| Band (north to south) | y | What |
|---|---|---|
| Garden wall | 400 to 430 | Stucco, 2.6 m high, limestone cap, climber. Carries on the study's wall line |
| Shell path | 430 to 700 | Crushed white shell, 2.7 m wide. The same shell that is on the study rug (C11) |
| Lemon bed | 700 to 790 | Limestone kerb 55 cm high (too high to step onto), six trees at 2.4 m spacing |
| Planted strip | 790 to 820 | Not walkable |
| Balustrade | 820 to 850 | 1 m high, on the cliff edge, the sea beyond |

- **Head of the walk (west):** the ashtray at (1560, 662), a stone pedestal 80 cm high with a
  majolica dish. Enzo's mark is beside it.
- **Far end (east):** an end wall at x 3260 and, standing 1.4 m clear of it past the last tree, a
  stone bench in open moonlight. Lucia's mark is on the bench, **15.6 m** from the ashtray.
- The terrace's shell path widens into the walk, so the route from the study doors to the ashtray
  is one unbroken line of white.

**Why the trees are on the sea side.** The moon stands in the south-east at 28 degrees. Trees
between the path and the sea throw their shadows across the path, so the whole walk is dappled
dark, and from the path the lemons show as rim-lit shapes against the bright sea. That answers the
M3 note that "the lemons barely read" without adding a light.

**Reading by moonlight (D30).** CASE.md has Lucia read Arturo's letter by moonlight at the far end,
so the bench stands where the moon reaches it: past the last tree and clear of the end wall's
shadow (true of the dry-run geometry, where the trees are stand-in spheres; confirm by screenshot
with the real trees). An earlier draft put the bench in shadow under a pergola; the pergola is gone.
Enzo not seeing her at 15.6 m rests on distance, her dark gown and his hurry, not on shade.

**Evidence.**

| Clue | Where | Mark | Notes |
|---|---|---|---|
| C12 burnt page | In the ashtray dish, top at z 84 | `Mark_C12` (tags Evidence, C12, C16) | Before L3 the notebook says only "cigarette ash". Stand-in: three charred scraps and one ivory fragment |
| C16 no cigarette end | The same dish | `Mark_C12` | **Ash and paper only.** The free "Ashtray (used)" mesh has modelled ends and must never be placed here; the script builds the ashtray itself and a check forbids a pack ashtray in `Grounds/` |

Staging marks for cinematics and tests: `Mark_Enzo_2249`, `Mark_Lucia_2249`.

**Lighting.** The moon and the sky. **No light is placed east of x = 630**, as in M3. The dark is the
point: Lucia could not tell which white jacket it was until the lighter flared.

**Dressing.**

| Piece | Free source | If not installed |
|---|---|---|
| Six lemon trees | Greenleaf Vision Free Shrubs Pack scaled to 3 m, hung with Megascans lemons (D15, as in M3) | Walnut trunk, dark leaf sphere, yellow beads |
| Climber on the garden wall | Megascans English Ivy (bougainvillea stand-in, as in M3) | Left bare |
| Balustrade | `SM_Baluster_65` from `create_meshes.py`, limestone | Plain cylinders |
| Bench, kerb, walls, pedestal | Megascans surfaces on simple shapes (stucco, weathered limestone) | The same, flat colour |

### 1b. The garden steps

![plan](rooms/terrace_west_plan.png)

**What the story needs.** Nico's first statement (T1): he saw Lucia come out of the study's French
doors at 22:40 "from the garden steps, below the terrace. You can see his doors from there."

**Layout.** A 1.6 m gap in the terrace's west balustrade (y 600 to 760). Six steps (17 cm rise,
32 cm tread) go down west to a landing 1.9 m x 2.4 m at 1.02 m below the terrace. The landing has a
low wall to the south (the sea), a high wall to the north, and a closed iron gate to the west. The
lower garden beyond the gate is dark shrubs and is not part of the game. North of the steps a
walled bank at terrace level carries five shrubs and hides the underside of the house from the
steps. It is not walkable. CASE.md does not say where in the garden Nico smoked, and this does not
decide it.

**The sightline.** From `Mark_Nico_T1` on the fourth step, eye height, the line to a person one step
outside the study doors (18 m east) clears the dinner table and chairs in the dry-run geometry. One
M3 pot (Pot_2) sits about half a metre from the line; it is removed to be safe, since real bush
sizes are unknown here. Confirm from the step in the editor.

The player can walk down and stand where Nico stood. That is Gather ("what the player notices"); it
writes nothing in the notebook, because it is not a clue in CASE.md.

### 1c. The dinner table

D12: the table seats five. A marble top on white iron, 2.6 m x 1.1 m, at (150, 745), laid as the
guests left it when the staff went to Capri: five places, glasses, a wine bottle, a water carafe, the fruit dish
with scanned lemons, two candles burnt low. Arturo's place is at the head (west). Chairs are the
Megascans wooden chair, pushed back unevenly.

**The folded note is not on the table.** C04 is testimony only and is never found (EVIDENCE.md).

**Lighting.** The two table candles (1900 K, 5 cd, scaled by `GROUNDS_LAMP_SCALE`). They replace the
single M3 terrace candle. The terrace stays darker than the parlor.

### Things removed from M3, by label

`LemonWalk_Planter_E`, `Blocker_E`, `Planter_Body`, `LemonTree_*`, `Bench_*`, `Terrace_Table`,
`TerraceTable_*`, `Hurricane_*`, `Balustrade_W`, `Blocker_W`, `Bal_W_*`, `Baluster_W_*`,
`Lounger_Terrace`, `Candle_Terrace`, `Pot_2`, `Pot_2_Bush`. Each has a replacement in `Grounds/`.

---

## 2. The service passage and the fuse cupboard (`build_service_passage.py`)

![plan](rooms/passage_plan.png)

**What the story needs.** CASE.md lists "the fuse cupboard in the service passage" among what the
parlor holds, and at 22:45 Enzo, as the Assassin, pulls the main fuse there. C01 and C02 point the
player at that moment; this is the place it happened.

**Decided (D30): the door stays shut and the passage is not entered.** The scope rule says "when in
doubt, cut it", and the case never needs the player inside. The parlor keeps its closed service
door as it is, and this script is **not run**. It stays in the repo, door shut by default, in case
a later batch gives the passage a reason to open.

**Layout, if it is ever opened.** Behind the parlor's west door: 2.7 m long, 1.4 m wide, 2.6 m high,
whitewashed, a terracotta floor. On the
end wall, facing the doorway, the open fuse cupboard: a walnut board with six porcelain fuses and
the main fuse in its carrier, pushed home.

**It is not a clue.** Every fuse is in place, because Enzo restored the lights at 22:50. Nothing in
the passage can be examined and nothing enters the notebook. The reviewer flagged an enterable
room with no clue as a scope question under D2, and the director cut it (D30).

**Lighting.** One bare bulb on a flex (2700 K, 12 cd). Exposure locked to the parlor's value.

**Dressing.** Built from shapes only: a shelf with a storm lantern, a peg rail. A back passage
should be nearly empty.

---

## 3. The study (`build_study.py`), as built

One script, and it is the room in the level. The session on Jacob's PC built the study with it on
2026-12-20; the earlier reference version from this document (a different layout, never built) was
folded into it the same day and is in Git history. Run `dress_parlor_values.py` + `study_values.py` +
`build_study.py` after `dress_parlor.py`. It stands alone (no `villa_kit.py`), deletes and rebuilds the
outliner folders `Study/` and `StudyEvidence`, and tags two placeholder actors it does not own.

![plan](rooms/study_plan.png)

**Shell.** Interior x 630 to 1400, y -200 to 400: 7.7 m x 6.0 m, ceiling 4.0 m, three walnut beams. The
west wall is the parlor's east wall. The French doors are the existing opening at x 930 to 1090 in the
south wall.

**Doors, all found by tag.**

| Door | Tags | When |
|---|---|---|
| French doors | `STUDY_OPEN` on the shut placeholder (`Door_Study_French_Closed`, `StudyDoor_Split`), `STUDY_OPEN_ON` on two hidden leaves | Reveal `STUDY_OPEN` (Lucia admits she left by them): the game removes the first and shows the second |
| Hall door (north wall, x 700 to 820) | `STUDY_HALL_SHUT` on the door and its knob, `STUDY_HALL_OPEN` on a hidden leaf swung in against the west jamb; a black panel stands behind the shut door | Shut and locked for all of play (Enzo locks it at 23:10 and keeps the key). At 23:00 in the opening it stands open on that dark backing, since the hall is not built (D22) |

The hall door's open state is **new in the merged script and not yet in the level**: it appears on the
next run, and showing it during the opening is wiring owed by gameplay (task M5-P14).

**Furniture.** Free pieces from Fab, each scaled to a set height: the Antique Desk at (1010, 60) with
Arturo's chair north of it, facing the sea; six Antique Bookcases along the north wall, filled with
Leather Books by a seeded shuffle; a Mid-Century armchair and a small made side table for the visitor
at about (1185, 190); the Vintage desk lamp; the Faceted Glass Decanter on the side table; a longcase
clock on the east wall; a potted tree; a navy rug. If a piece is missing from the project the script
says so in its report and leaves the place empty. **No ashtray in the study, and no flowers:** an
ashtray would muddy C16 and tuberose in the air is C07.

**The body** is a shape under a linen sheet (D23): a height field draped over the chair, the body and
the desk top, written as an OBJ file and imported. The red silk scarf trails out from under it across
the desk and over the south edge. Red in the room is the scarf and, on the brandy glass, the print of Lucia's lipstick; nothing else (STYLE.md).

**Light.** The desk lamp (2600 K, 11 cd at the parlor's lamp scale of 0.7, casts shadows) and one soft
fill without shadows (3000 K, 5 cd at the same scale) so the bookcases read. Exposure is locked at -2.6,
the same as the parlor. The moon through the French doors lays a patch about 3.3 m long toward the
north-west once the leaves are open; it finds the crushed shell (C11). It does **not** reach the
cufflink: the desk stands north and west of the patch.

**Evidence** (desk top at z 78). Each clue is an examine actor from Inspection System Pro in the folder
`StudyEvidence`, tagged with its id and `Evidence`. Positions are in the `PLACES` table in the script;
`STUDY_PLACES` in `study_values.py` moves one without editing the script.

| Clue | Position | Note |
|---|---|---|
| Body | In the chair at (1010, 2), fallen forward across the desk | `Study_Sheet`, with a hidden blocker |
| C05 scarf | (1030, 81, 79) | Out from under the sheet, over the desk's south edge. A ribbon mesh made by the script |
| C06 cufflink | (966, 104, floor) | A gold stopper, lathed by the script. 13 cm south of the desk's footprint: "at the foot of the desk" (D34) |
| C07 brandy glass | (1074, 40, desk) | East end of the desk. A lathed balloon glass |
| C08 carbon copy | (1070, 66, desk) | A document; its paper texture is used when `art/textures/T_C08_CarbonLetter.png` exists |
| C09 cheque book | (1118, 222, 56) | On the side table by the armchair (D34; the free desk has no drawer that opens) |
| C10 calendar | (950, 78, desk) | By the lamp |
| C11 shell | (1012, 322, floor) | On the rug inside the French doors, in the moon patch |

**The written case follows this room (D34).** Five differences between the level and the words were found
while merging the scripts and settled in the level's favour: C06 is "at the foot of the desk", C09 "on the
side table by the visitor's armchair", C08 "a loose sheet on the desk" in `docs/CASE.md`, `docs/EVIDENCE.md`
and `data/story/evidence.json`; the opening's lines describe the figure under its sheet; and the four
objects' captions are read by the script from the story data (`look`), with the old lines kept only as a
fallback. The looser phrase "under the desk" remains in conversation data and the notebook.

**Three props remade for the close view** (after the PC session saw the first versions read as flat cards
in the examine view). All three are modelled by the script, written as OBJ files and imported under new
names, so the first versions in the project are not picked up again. The crushed shell
(`SM_Study_ShellCrushed`) is 70 small curved fragments with real thickness and 150 grains of grit, about
30 cm across, lying loose on the rug. The ash for the lemon walk ashtray (`SM_Grounds_Ash`, used by
`place_grounds_evidence.py`) is a low uneven grey heap with nine thin curled flakes, in a new
`MI_Ash_Grey`: paper ash that passes for cigarette ash at a glance, with nothing shaped like a cigarette. The brandy glass (`SM_Study_BrandyGlass_B`) has a rounder bowl
and three material parts: the glass, a finger of brandy (`MI_Brandy`), and the print of a lower lip under
the rim in `MI_Lipstick_RossoCapri` (`#B0182C`, D33). **Unproven:** whether Unreal's OBJ import keeps the
three parts as three material slots. The script reports `glass_parts` (3 is right) and warns if not, and
then the whole glass gets the glass material, as before. The shapes were checked here by a simple render
outside Unreal, not in the editor; the starting turns set by eye for the flat shell and ash may want
another look, and the lipstick print is on the glass's +x side, so the glass may need a starting yaw to
show it.

**Examine views.** Each object's starting turn and centre in the examine view were set by eye in the
editor and are written in the script's `item(...)` calls, so a rerun keeps them. Run
`place_examine_stages.py` afterwards: the examine camera follows the clue actor's own rotation, so no clue
may be laid down by rolling its actor.

**Not proven here.** The dry run checks positions, tags, the two lights and that the player can walk to
the desk, behind it and to the side table, and that the opening's cameras and sight lines clear the desk's,
the body's and the armchair's blockers and the open door leaf. It has no furniture meshes in it and it
cannot see the room: the lamp will sit in the foreground of A7, near the head, and wants a look in the editor. Whether the cufflink is easy to find
by lamp light alone is a check for the editor.

---

## 5. Around the villa: the cliff, the jetty and the view (`build_vista.py`)

![plan](rooms/vista_plan.png)

Run after `build_grounds.py`: `villa_kit.py` + `vista_values.py` + `build_vista.py`. Folder `Vista/`.
Everything here is seen from a distance. It adds no clue and no room.

**What is built, and what is not.** The script builds only what the terrace sees: the sea, the
cliff, the rock arm and the fishing lamps (48 pieces). The jetty, Capri, the jetty's opening and
dawn marks and `Post_Jetty` (119 more pieces) sit behind `BUILD_JETTY_SET` in `vista_values.py`,
which stays False: the jetty is never shown (the director's staging decision of 2026-12-20 (DECISIONS.md),
section 4, item 7), as D30 shut the service passage. The code is kept, unrun, in case the jetty
ever comes back as a camera shot, which would need Jacob's sign-off.

**Geography, from CASE.md.** The island lies two kilometres off the *south* coast of Capri, and the
terrace faces south. So Capri is behind the house, and the terrace looks out on open sea.

| What | Where | Built as |
|---|---|---|
| The sea, all round | To 7 km in every direction, just under the M2 sea | One plane. The M2 sea only lay to the south |
| The cliff | Under the house, terrace and lemon walk, 30 m to the water | Limestone blocks, buttresses and fallen rock. Dark shapes at night; the place for Megascans Limestone Rocks (shortlist item 8) when dressed in the editor |
| The arm and the cove | A rock arm curls from the island's south-east corner round to the jetty, ending in a low causeway. It lies east of the jetty, so the jetty's view north is open water | Six stepped blocks |
| **The jetty** | About 130 m south and 90 m west of the villa (165 m in a straight line), deck 1.3 m above the water, 16 m long | Stone deck on piles, four bollards, one oil lantern on an iron post, the shut boathouse, the first flight of the cliff steps |
| Fishing lamps (lampare) | Six boats, 450 m to 1.6 km out, across the southern horizon | A hull and one hard white lamp on a post each, the lamp oversized (1.4 m) so it does not shimmer below a pixel. A real sight off Capri at night, and something for the eye from the terrace |
| Capri | The saddle's south shore is 2 km north; two hills (589 m and 335 m) either side | Three dark shapes and 80 warm points of light, each about 4 m across, most on the saddle (the town) |

**A set for the opening (not built; kept for reference).** The game opens on the 23:00 discovery (CASE.md, PLAN.md); the jetty is
the detective's alibi, "mentioned in the opening". CASE.md puts the detective there at 22:45,
"watching the lights of Capri", and has them see the villa go dark. This set would have made that showable
as a flashback or cinematic; the decision is to tell it over black instead (docs/CAMERA.md). `Mark_Opening_Jetty` is at the jetty's end, facing north over open
water: in the dry-run geometry 64 of the 80 lights are in clear view (all of the western hill and
the town). The eastern hill's 16 are hidden behind the villa's own island. `Mark_Cam_Jetty_Villa`
turns to the villa: across the cove, 10 degrees up, straight lines to a terrace lantern and to the
middle arch's fanlight clear the balustrade in the dry-run geometry. Whether the blackout reads
from there is for a screenshot to say. The cliff steps the detective climbs (22:49 to 22:58) are
suggested by one flight going up into the dark; the climb is a cut, not a walk.

**Decided: the jetty is not shown and not walked on.** Under the scope rule (D2 fixes three
rooms), the quarter to eleven on the jetty plays over black, and at dawn the launch is seen far off
from the terrace while people leave by the garden steps (docs/CAMERA.md section 3).

**The dawn.** `Mark_Launch_Dawn` (jetty set only) is where the launch would tie up at 06:10. The
dawn sequence does not use it: `build_sequences.py` moves its own launch across open water.

**The boathouse** is a shut, dark shell beside the jetty, because CASE.md says the radio-telephone
is there. It is not a room; the boathouse as a room stays an M6 proposal (D2).

**From the terrace.** South: the moon's path on the water and the fishing lamps
(`Mark_Cam_Terrace_South`). To the south-east the rock arm runs down to the water. Capri is
behind the house. It is not wholly hidden: if the jetty set were built, the dry-run geometry says about
17 of Capri's lights show from the middle of the terrace, past the west side of the house and above
the garden wall. With the set unbuilt there is no Capri to see.

**Unknowns to check in the editor.** Whether the height fog (density 0.008) swallows Capri at 2 km;
whether points of light 4 m wide read at that distance or need to be larger (`CAPRI_LIGHT_SIZE`);
how Lumen copes with a 14 km sea plane and hills 3.8 km long; the 4 cm step where the M2 sea
(z -3000) meets the far sea (z -3004);
whether the flat sea material reflects the villa's lights across the cove; whether the plain cliff
blocks pass at night from the jetty.

## 4. Owed, and the director's calls

1. **Run and tune.** The session with the editor runs the grounds script, screenshots it, and tunes
   `grounds_values.py`.
2. **Gameplay hooks** (gameplay-engineer): the C12 entry changing from "cigarette ash" to the burnt
   page after L3, on `Mark_C12`. The fragment's text must also stay unreadable before L3.
3. **Art owed:** the C12 paper prop with its readable fragment (text is in PROPS_TEXT.md).
4. **Footsteps:** the walk is shell, the steps are stone.
5. **Director's calls made (D30, confirmed with the jetty call in D24):** the service passage stays shut; the study's blackout candle is
   out; Lucia's bench is in moonlight.
6. **Not built, on purpose:** the hall and the lower garden. The case never sends the
   player there. The perfume organ room and the boathouse stay M6 proposals (D2).
7. **Decided: the jetty is not shown** (the director's staging decision of 2026-12-20 (DECISIONS.md)).
   The jetty beats of the opening play over black; the dawn launch is seen far off and people leave
   by the garden steps; the study's hall door stands open at 23:00 on a dark backing. The jetty,
   Capri and their marks stay unbuilt (`BUILD_JETTY_SET = False`). If the jetty ever comes back it
   is a camera shot only and needs Jacob's sign-off.
