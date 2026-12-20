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
| Terrace, lemon walk, garden steps | `build_grounds.py` | walk 18.3 m x 2.7 m path; steps 1.6 m wide, 6 risers | 2 dinner candles, moon | 318 |
| Service passage and fuse cupboard | `build_service_passage.py` | 2.7 x 1.4 x 2.6 m | 1 bare bulb | 54 |
| Study (offered as reference, see section 3) | `build_study.py` | 7.7 x 5.5 x 4.0 m | desk lamp, moon | 316 |

## How to run

Each room is three files sent together through `unreal-mcp` `execute_python`: the shared helpers,
the room's tuning values, the room script.

```powershell
. .\tools\mcp.ps1
Invoke-UnrealPython -Code ((Get-Content tools\unreal\villa_kit.py, tools\unreal\grounds_values.py, tools\unreal\build_grounds.py -Raw) -join "`n")
Invoke-UnrealPython -Code ((Get-Content tools\unreal\villa_kit.py, tools\unreal\passage_values.py, tools\unreal\build_service_passage.py -Raw) -join "`n")
```

- Run order: `build_parlor_blockout.py`, `create_materials.py`, `create_meshes.py`, `dress_parlor.py`, then these.
- **Rerun these after any rerun of the parlor scripts.** The parlor scripts put back the provisional
  M3 pieces (the east planter, the small terrace table, the closed service door) that these remove.
- Each script deletes and rebuilds only its own outliner folder (`Grounds/`, `Passage/`, `Study/`).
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
far end. So the walk must be long, dark, and straight, with a clear line from her seat to both the
ashtray and the study doors.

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
- **Far end (east):** an end wall at x 3260, a pergola over the last three metres, and a stone bench
  against the end wall. Lucia's mark is on the bench, **16.4 m** from the ashtray.
- The terrace's shell path widens into the walk, so the route from the study doors to the ashtray
  is one unbroken line of white.

**Why the trees are on the sea side.** The moon stands in the south-east at 28 degrees. Trees
between the path and the sea throw their shadows across the path, so the whole walk is dappled
dark, and from the path the lemons show as rim-lit shapes against the bright sea. That answers the
M3 note that "the lemons barely read" without adding a light. The end wall throws the shadow that
hides Lucia (true of the dry-run geometry; confirm by screenshot).

**Reading by moonlight.** CASE.md has Lucia read Arturo's letter by moonlight at the far end. The
bench is in shadow, but the path a few steps west of the pergola is in open moonlight between the
tree shadows. She read there and then sat. If the director wants her reading on the bench, move the
bench out from the end wall.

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
| Pergola, bench, kerb, walls, pedestal | Megascans surfaces on simple shapes (stucco, weathered limestone, walnut) | The same, flat colour |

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

**Layout.** Behind the parlor's west door: 2.7 m long, 1.4 m wide, 2.6 m high, whitewashed, a
terracotta floor. The door (a plain painted door) stands open 75 degrees into the passage. On the
end wall, facing the doorway, the open fuse cupboard: a walnut board with six porcelain fuses and
the main fuse in its carrier, pushed home.

**It is not a clue.** Every fuse is in place, because Enzo restored the lights at 22:50. Nothing in
the passage can be examined and nothing enters the notebook. The reviewer flagged an enterable
room with no clue as a scope question under D2. The project's coordinating session asked on
2026-12-20 for the door to stand open by default; that call is not yet written in DECISIONS.md.
To shut it, set `PASSAGE_DOOR_OPEN = 0`: nothing else depends on it.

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
The hall door (north wall, x 1180 to 1280) is locked all game; Enzo has the key.

**The one idea worth keeping: light leads to the clues.**

| Light | Where | What it finds |
|---|---|---|
| The moon through the French doors (28 degrees, from the south-east) | A blue patch running 3.3 m north-west from the doors | The crushed shell on the rug (C11), and the gold cufflink in the desk's kneehole (C06) at the patch's far edge |
| The desk lamp (2700 K, 14 cd) | East end of the desk | The body and the red scarf (C05), the calendar (C10), Lucia's glass (C07) |
| The blackout candle on the credenza (off by default) | North wall | If lit: the open drawer and cheque book (C09), and a rim of light on the body |

The candle is **out by default**. CASE.md says Arturo "turns his back to blow out the candle" but
not that it was left burning, and a lit candle would hint at the time of death, which is no clue.
`STUDY_CANDLE_LIT` is the director's call. The moon patch reaches the cufflink only once the door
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

## 4. Owed, and open calls for the director

1. **Run and tune.** The session with the editor runs the grounds and passage scripts, screenshots
   them, and tunes `grounds_values.py` and `passage_values.py`.
2. **Gameplay hooks** (gameplay-engineer): the C12 entry changing from "cigarette ash" to the burnt
   page after L3, on `Mark_C12`. The fragment's text must also stay unreadable before L3.
3. **Art owed:** the C12 paper prop with its readable fragment (text is in PROPS_TEXT.md).
4. **Footsteps:** the walk is shell, the steps are stone, the passage is tile.
5. **Calls to record in DECISIONS.md:** the service passage door standing open (asked for by the
   coordinating session, not yet recorded). Still open: whether the study's blackout candle is
   lit, and whether Lucia's bench should sit in moonlight.
6. **Not built, on purpose:** the hall and the lower garden. The case never sends the
   player there. The perfume organ room and the boathouse stay M6 proposals (D2).
