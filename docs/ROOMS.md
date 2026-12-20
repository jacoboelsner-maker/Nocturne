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
| Study (offered as reference, see section 3) | `build_study.py` | 7.7 x 5.5 x 4.0 m | desk lamp, moon | 316 |

## How to run

Each room is three files sent together through `unreal-mcp` `execute_python`: the shared helpers,
the room's tuning values, the room script.

```powershell
. .\tools\mcp.ps1
Invoke-UnrealPython -Code ((Get-Content tools\unreal\villa_kit.py, tools\unreal\grounds_values.py, tools\unreal\build_grounds.py -Raw) -join "`n")
```

- Run order: `build_parlor_blockout.py`, `create_materials.py`, `create_meshes.py`, `dress_parlor.py`, then these.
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

## 3. The study (`build_study.py`), offered as reference

The session on Jacob's PC is building the study in the editor itself, so **this script is not
meant to be run over that work.** It is kept because the layout reasoning and the evidence
positions were worked out and checked, and may save that session time. If it is run, it only
touches the outliner folder `Study/` and hides two placeholder actors.

![plan](rooms/study_plan.png)

**Shell.** Interior x 630 to 1400, y -150 to 400: 7.7 m x 5.5 m, ceiling 4.0 m. The west wall is the
parlor's east wall. The French doors are the existing opening at x 930 to 1090 in the south wall.
The hall door (north wall, x 1180 to 1280) stands open at the 23:00 discovery, when the three guests
come in by it (docs/CAMERA.md, shot A7), onto a dark backing, since the hall is not built. Enzo
locks it at 23:10 and keeps the key, so it is shut and locked for all of play. The reference script
still builds it shut (`Door_StudyHall_Locked`); opening it for the opening is by hand in the editor.

**The one idea worth keeping: light leads to the clues.**

| Light | Where | What it finds |
|---|---|---|
| The moon through the French doors (28 degrees, from the south-east) | A blue patch running 3.3 m north-west from the doors | The crushed shell on the rug (C11), and the gold cufflink in the desk's kneehole (C06) at the patch's far edge |
| The desk lamp (2700 K, 14 cd) | East end of the desk | The body and the red scarf (C05), the calendar (C10), Lucia's glass (C07) |
| The blackout candle on the credenza (off by default) | North wall | If lit: the open drawer and cheque book (C09), and a rim of light on the body |

The candle is **out** (D30). CASE.md says Arturo "turns his back to blow out the candle" but
not that it was left burning, and a lit candle would hint at the time of death, which is no clue.
The moon patch reaches the cufflink only once the door
leaves have swung in at R1, which is the only time the player is in the room. The scarf is the
only red thing in the room (STYLE.md). The desk had to sit at
y 80 to 165 for the moon to reach under it; 60 cm further north and the cufflink is in the dark.

**Evidence positions** (desk top at z 76; marks are `Mark_C05` and so on, tagged `Evidence`):

| Clue | Position | Note |
|---|---|---|
| Body | Seated at (900, 50), fallen forward across the desk | `Mark_Body` |
| C05 scarf | (902, 132, 88) | Round his neck, a tail across the desk |
| C06 cufflink | (888, 153, floor) | Under the desk's south edge; the desk needs a kneehole open to the south |
| C07 brandy glass | (958, 153, desk) | The visitor's side, where Lucia sat |
| C08 letter file | (836, 110, desk) | West end |
| C09 cheque book | (960, 68, 59) | In the top drawer of the east pedestal, left open on the sitter's side |
| C10 calendar | (938, 92, desk) | Turned to the sitter |
| C11 doors and shell | Latch at (1010, 396, 100); grit on the rug from (990, 318) toward the desk | The doors look shut before R1; "unlatched" is found at the latch |

**Opening at R1.** `Gate_Study_R1` (tag `Gate.R1`) blocks the doorway; the two door leaves carry
the tag `StudyDoor` and are movable. At R1 the game removes the gate and swings the leaves in.

**Dressing and free sources.** Folders named `Antique_Desk`, `Antique_Bookcase`, `Leather_Books` and
`Antique_Mantel_Clock` were in `Content/Fab` on Jacob's PC on 2026-12-20 (names seen in a folder
listing; the meshes inside are unverified and not yet in CREDITS.md). The script takes the largest
mesh in each folder if it exists. Desk lamp: Vintage desk lamp. Visitor's
chair: Megascans wooden chair. Decanter: Faceted Glass Decanter. Candle flame: Vefects Candle VFX.
Perfume cabinet, credenza, panelling: walnut shapes. **No ashtray in the study, and no flowers:**
an ashtray would muddy C16 and tuberose in the air is C07.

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
