# NIGHT_SOUNDS.md: the villa's sounds, made in code

Written 2026-12-21 by a cloud thread (task AUD-N1, decision D59). The night was silent where its sounds waited on
downloads Jacob does not allow. They are now built from nothing in `tools/audio/render_nature.py`: no recording, no
download, no AI service, nothing to credit. 44 files in `art/audio/original/`, listed in
`tools/unreal/audio_manifest.json` (each with `"made": "tools/audio/render_nature.py"`) and in `docs/AUDIO_MAP.md` section 3a.

| Sound | How it is made |
|---|---|
| `SFX_Clock_Tick` | Seconds pendulum, 8 s loop. Each beat: an escapement click and its drop, ringing a few metal and wooden-case modes. Tick and tock differ a little |
| `SFX_Clock_Chime_Quarter` | Four struck rod gongs, the studio's own phrase A4, F#4, G4, D4 (not Westminster). Paired partials beat slowly, as a coiled gong does. Through the case and the parlor's reverb. 3 s between phrases, as the clock graph plays them |
| `SFX_Clock_Strike` | One deep stroke on D3 with the coil's faint fifth, 7 s ring; the graph repeats it 1.6 s apart |
| `AMB_Crickets_Bed` | Seven Italian tree crickets (*Oecanthus pellucens*, soft trills at 2.4 to 3 kHz) and five field crickets (three to five pulse chirps near 4.7 kHz) at 6 to 40 m, panned, the far ones dulled by air. 32 s stereo loop |
| `AMB_Cricket_Solo` | One field cricket in a terracotta pot, close, with one short rest. 12 s loop |
| `AMB_Cicada_Lamp` | One cicada woken by the lamp: tymbal clicks at about 225 a second, rising, held, sagging away. 4 s one-shot |
| `AMB_Sea_Rocks` | Small waves on rocks every 5 to 8 s: the climb, the crash and thump, spray, the wash going dull as it spreads, bubbles, the backwash draining through pebbles; a low swell and the far bay under it. 48 s loop, mono (it is placed along the cliff) |
| `AMB_Dawn_Birds` | Collared doves on the roof and one further off, sparrows in the lemon trees, a blackbird far away, one gull over the water. 48 s stereo loop |
| `AMB_Parlor_RoomTone` | Still air in a stone room and the sea's rumble through the walls. 30 s stereo loop |
| `AMB_Leaves_Breeze` | Gusts in leathery lemon leaves. 30 s loop (optional layer) |
| `SFX_Radio_Hum` | A valve set left on between stations: 100 Hz ripple, a little 50, faint hiss. No crackle, no broadcast. 20 s loop |
| `SFX_Launch_Arriving` | A six-cylinder diesel launch coming in from 1.2 km, throttling back at 22 s, cut at the jetty at 31 s, the water lapping on. 34 s one-shot |
| `FS_Tile_01..08` | Leather heel then sole on cement tile: a sharp tick with a short hard ring, a little of the room |
| `FS_Rug_01..08` | A soft thud and the hush of pile, no ring |
| `FS_Stone_01..08` | Limestone outdoors: a dull knock and a few grains of sea grit |
| `FS_Shell_01..08` | Crushed shell: no knock, a long bright crunch of thin pieces that ring a little (clue C11: it must be told from stone with eyes shut) |

## What is proven and what is not

- **Proven here** (`tests/test_nature_sounds.py`, 12 tests): every slot the clock, the night air and the steps need
  has a file in the repository and no download; loops have no seam; one-shots start and end on silence; nothing clips
  or carries DC; placed sounds are mono and 2D beds stereo; the strike is a D3; shell steps are brighter and longer
  than stone; the sea rises and falls between 8 and 25 dB. The same seed renders the same file, byte for byte.
- **Checked by eye on spectrograms**, once: the waves, the bird calls, the launch's engine note (75 Hz firing).
- **Not proven: that they sound natural.** Nobody has heard them. They are models, not recordings; the risk is that
  one sounds synthetic. Every knob is at the top of its function in `render_nature.py`; change, run, import again.
- **Not run in Unreal.** FLAC import on 5.9 is as unproven as it was for the music (AUDIO_MAP.md section 1).

## Steps on the PC (about ten minutes, editor lock needed)

1. **Pull** the branch with these files (or main once merged). Nothing to download or install.
2. **Import.** In the Nocturne editor's Output Log, `Cmd` box:
   `py "C:/Users/jacob/nocturne/tools/unreal/import_audio.py"`
   It takes local files first, needs no network for any of these, and puts them under `/Game/Nocturne/Audio/`
   (`Ambience/`, `Spot/`, `Footsteps/Tile`, `/Rug`, `/Stone`, `/Shell`) with their sound class, falloff and volume.
   If the earlier download attempt left assets with the same names (it should not have: the downloads never ran),
   set `NOCTURNE_AUDIO_FORCE = True` once, before any tuning. Read `audio_src/import_report.json`: `problems` must
   not name any of these 44.
3. **The clock and the night air.** Run `tools/unreal/clock/place_clock.py` again (it reported the chimes, crickets
   and birds as "not imported yet" before). The clock graph already plays `SFX_Clock_Chime_Quarter` and
   `SFX_Clock_Strike` by these paths; `Night_Crickets` and `Night_Birds` now find their sounds.
4. **Spot emitters.** Run the importer once more with `NOCTURNE_AUDIO_PLACE = True`: it places the clock tick on the
   longcase clock, the cricket in the pots, the radio hum and the sea rocks on the lemon walk's cliff balustrade
   (`Bal_Walk_S`), each labelled with its sound's name, in outliner folder `Audio/Sourced`. The label `AMB_Sea_Rocks`
   is the one `data/night/atmosphere.json` turns up and down by the hour, beside the procedural `Amb_Sea`. Place the cicada
   (one-shot, by the terrace wall lamp, every 3 to 8 min) and the leaves (only if the lemon trees want a layer) by hand
   or leave them out.
5. **Footsteps in `BP_Detective`.** As `docs/FAB_GAMEPLAY_SYSTEMS.md` "Footsteps" (task FAB-2, PR 44) planned, but
   with these sounds instead of the Fab pack, so nothing is added from Fab:
   - Project Settings, Physics, Physical Surface: `Tile`, `Rug`, `Limestone`, `Shell`. Make `PhysMat_Tile`,
     `PhysMat_Rug`, `PhysMat_Limestone`, `PhysMat_Shell` and set them on the floor materials (parlor tiles, both rugs,
     terrace and steps, the lemon walk path, the study floor and rug).
   - On tick, while walking on the ground, add the horizontal distance moved to `StepDistance`. At 150 cm, reset it,
     trace 120 cm down from the capsule centre with *Return Physical Material* on, and `Play Sound 2D` one of the
     eight sounds for that surface (`Footsteps/Tile/FS_Tile_01..08`; Limestone uses `FS_Stone_*`), never the same one
     twice running, pitch 0.96 to 1.04. Unknown surface plays tile. After 0.3 s standing still set `StepDistance` to 100.
   - No steps while an interview, the examine view, the notebook, a menu, or the opening or dawn sequence is open.
   - The captions `[Footsteps on tile]`, `[Footsteps on crushed shell]`, `[Footsteps, muffled]` are already in
     `data/story/ui_text.json`.
6. **Listen**, in this order, and fix by the knobs in `render_nature.py`, not in Unreal, so the next render keeps it:
   the quarter chime and the strike (the player's timekeeper); shell against stone with eyes shut; the sea from the
   terrace and through the parlor doors; the crickets bed; dawn birds, and the launch when the clock runs out at 06:10 (34 s, so it can start a little before the caption). AUDIO_MAP.md section 8
   lists what could mislead a player.
7. **Report** in `docs/PROGRESS.md`: what was heard, what was changed. If a sound is synthetic beyond saving, say which,
   and it goes back on the list for a recording when Jacob allows one.

A preview reel of everything, about two and a half minutes, is in the Claude project's shared files (not in Git) as
`audio/night/NIGHT_REEL.ogg`, beside copies of all 44 files.

The boots on the jetty steps after the launch (CASE.md, caption `launch_arrives`) have no sound of their own: play
`FS_Stone_01..08` slower (one every 0.7 s) at pitch 0.88 with the `Att_Sea` falloff, from the jetty, after the
launch's engine is cut.
