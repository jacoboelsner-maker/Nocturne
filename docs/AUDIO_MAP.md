# AUDIO_MAP.md: free sound and music for the villa

Written 2026-12-20 by a cloud thread (story-audio work). It fills `docs/AUDIO_M3.md`, which planned every sound
for ElevenLabs and Suno. Neither is connected and there is no budget, so this map uses free recordings (CC0 or
CC BY), music the studio renders itself from public-domain samples, and (since 2026-12-21) the night's sounds
built from nothing in code: clock, sea, crickets, cicada, dawn birds, room tone, leaves, radio hum, the launch and
every footstep (section 3a). The tables are generated from
`tools/unreal/audio_manifest.json` by `tools/audio/make_audio_map.py`: edit the manifest, not this file.

## 1. Where this stands

- **Nobody has listened to any of it.** The cloud threads cannot play audio. Every recording was chosen from its page
  (title, description, licence, length), and the code-made sounds were checked by numbers and spectrograms, not by ear
  (section 3a). The first job on Jacob's PC is to listen.
- **What still needs a download:** only the sounds in section 7 (lamp moths, ice, the glass door, creaks, the bolt,
  pages, a glass set down). Everything the night needs to be heard (clock, sea, crickets, birds, steps) is in the
  repository now and imports with no network.
- **Nothing has been run in Unreal.** `tools/unreal/import_audio.py` is written against the UE Python API from
  memory and Epic's import page. Each stage is guarded: a failure is listed in the report and the later stages still run.
- **MP3 import is unproven on 5.9.** The downloaded previews are MP3. Epic's import page lists MP3, but nobody has
  tried it here. If the importer refuses them, the report says so, the studio's own music still imports (FLAC and Ogg),
  and the recordings wait for originals from a free Freesound account. MP3 loops also click at the seam, so the looped
  beds (tick, crickets, room tone, hum) want the originals anyway.
- **Proven here:** the manifest is consistent, every Freesound source is CC0 or CC BY, every author is named in
  the generated credits (`docs/release/`), and the downloader and level maths work (`tests/test_audio_manifest.py`, 9 tests). The 21 studio-made
  files render and are peak-normalised to -6 dBFS (-8 for the accusation bed). Pitches were spot-checked by hand once,
  not by a test. The Fab packs are under the Fab Standard licence, as in D15.
- **Format:** AUDIO_M3 asked for 24-bit WAV at set loudness. Delivered are 16-bit FLAC and Ogg (Epic's page advises
  16-bit) and MP3 previews, none loudness-normalised.
- **Levels are first guesses.** They are AUDIO_M3's levels (relative to dialogue) plus 12 dB, because the free
  files are not normalised and the suspects' voices do not exist yet. Tune by ear once a voice is in.
- Web lookups from the cloud were capped, so some needs have one candidate, and a few have none (section 9).

## 2. Getting it into the game (about five minutes)

The code-made night sounds have their own PC steps, footsteps included: `docs/NIGHT_SOUNDS.md`.

1. With the Nocturne editor open, run in the Output Log's `Cmd` box:
   `py "C:/Users/jacob/nocturne/tools/unreal/import_audio.py"`
   It downloads the free preview files into `audio_src/` (ignored by Git), imports everything to
   `/Game/Nocturne/Audio/`, builds the sound classes, the mixes and the falloff presets, and writes
   `audio_src/import_report.json`.
2. Read the report: `manual` lists files it could not fetch, `problems` lists anything Unreal refused.
3. Listen, cut the files marked "cut needed" (Unreal's waveform editor can trim), and place emitters. To let the
   script place the ones that need no cut (clock tick, radio, sea rocks, glass door, lamp moths, one cricket), set
   `NOCTURNE_AUDIO_PLACE = True` before running it. They go in the outliner folder `Audio/Sourced`.

Running it again is safe: anything already in the project is left as it is, so trims and levels survive. Better
files later: Freesound gives the full-quality original only to a signed-in account (free). Save an original as
`audio_src/originals/<Sound name>.wav`, set `NOCTURNE_AUDIO_FORCE = True` and run again. Force re-imports everything
and resets levels, classes and mixes to the manifest, so use it before tuning, not after. `audio_src/provenance.json`
records which source each downloaded file came from, for the credits.

## 3. Map by room

### Parlor (23:10 onwards)

| Sound | Where and when | Plays | Level in mix | Falloff |
|---|---|---|---|---|
| `AMB_Parlor_RoomTone` | Whole room, always | loop | -44 dB (asset volume 0.03) | 2D |
| `MU_Salone_2310` | On entering, then again after 20 to 40 s of silence. Fades out over 4 s on the terrace | one-shot | -30 dB (asset volume 0.13) | 2D |
| `SFX_Clock_Tick` | Longcase clock, north wall | loop | -30 dB (asset volume 0.13) | Att_Clock |
| `SFX_Clock_Chime_Quarter` | Same clock, at :15 :30 :45 and four times before the hour | one-shot | -14 dB (asset volume 0.79) | Att_Chime |
| `SFX_Clock_Strike` | Same clock, once per hour stroke | one-shot | -12 dB (asset volume 1.00) | Att_Chime |
| `SFX_Radio_Hum` | The valve radio | loop | -38 dB (asset volume 0.05) | Att_Spot_Small |
| `SFX_Ice_Settle` | Drinks trolley, random every 40 to 110 s | one-shot | -24 dB (asset volume 0.25) | Att_Spot_Room |
| `SFX_Candle_Flame` | Each lit candle | loop | -40 dB (asset volume 0.04) | Att_Tiny |
| `SFX_GlassDoor_Creak` | Open glass door leaf, random every 60 to 150 s | one-shot | -22 dB (asset volume 0.32) | Att_Spot_Room |
| `SFX_Door_Creaks_RAW` | Ceiling and hall doorway once cut: the house settling, one every 2 to 5 min, never during an answer | one-shot | -26 dB (asset volume 0.20) | Att_Spot_Room |
| `AMB_Sea_Rocks` | Heard through the open doors: low-passed at 1.2 kHz and 12 dB down indoors | loop | -22 dB (asset volume 0.32) | Att_Sea |
| `FS_Tile_01` | Player steps on the cement tiles: `FS_Tile_01` to `08` at random | one-shot | -20 dB (asset volume 0.40) | 2D |
| `FS_Rug_01` | Player steps on the rugs: `FS_Rug_01` to `08` | one-shot | -28 dB (asset volume 0.16) | 2D |

Not in the parlor: any party murmur, staff, boats, a lit fire, or a record playing (AUDIO_M3 section 2).
A record's run-out groove was planned (AUDIO_M3 S4b) but D15 turned the radiogram into a radio, so it is only a lead (section 6).

### Terrace

| Sound | Where and when | Plays | Level in mix | Falloff |
|---|---|---|---|---|
| `AMB_Sea_Rocks` | Along the cliff edge below the balustrade, with the procedural sea already placed | loop | -22 dB (asset volume 0.32) | Att_Sea |
| `AMB_Crickets_Bed` | Whole terrace. Down 6 dB after 00:00 and another 6 dB after 03:00 | loop | -26 dB (asset volume 0.20) | 2D |
| `AMB_Cricket_Solo` | Two emitters in the pots | loop | -30 dB (asset volume 0.13) | Att_Planting |
| `AMB_Cicada_Lamp` | By the wall lamp, one rasp every 3 to 8 min | one-shot | -28 dB (asset volume 0.16) | Att_Spot_Small |
| `AMB_Leaves_Breeze` | Lemon trees, only if the procedural wind needs a leaf layer | loop | -28 dB (asset volume 0.16) | Att_Trees |
| `SFX_Lamp_Moths` | Terrace wall lamp | loop | -36 dB (asset volume 0.06) | Att_Tiny |
| `SFX_Shutter_Knock_01` | Upper-floor shutter above the terrace: `SFX_Shutter_Knock_01`, `SFX_Shutter_Knock_02`, `SFX_Shutter_Knock_03`, `SFX_Shutter_Knock_04` at random, every 90 to 240 s | one-shot | -24 dB (asset volume 0.25) | Att_Chime |
| `FS_Stone_01` | Player steps on the limestone: `FS_Stone_01` to `08` | one-shot | -21 dB (asset volume 0.35) | 2D |
| `FS_Shell_01` | Player steps on the crushed-shell path: `FS_Shell_01` to `08` | one-shot | -19 dB (asset volume 0.45) | 2D |

No music on the terrace: the sea is its score.

### Lemon walk and the study (not built yet)

- **Lemon walk:** the terrace beds carry over. Crickets up 3 dB, sea down 6 dB, shell footsteps throughout.
- **Study (the darkest room):** `AMB_Parlor_RoomTone` 3 dB lower, the parlor clock through the wall (tick off, chime and
  strike at -12 dB with a 600 Hz low-pass), no music until the first reveal there. The door uses `SFX_Door_Bolt_RAW`.

### Dawn (the ending)

| Sound | Where and when | Plays | Level in mix | Falloff |
|---|---|---|---|---|
| `AMB_Dawn_Birds` | Fades in over the last half hour of the game clock as the crickets fade out | loop | -24 dB (asset volume 0.25) | 2D |
| `SFX_Launch_Arriving` | Once, when the clock runs out. Never earlier | one-shot | -20 dB (asset volume 0.40) | Att_Sea |
| `MU_Dawn` | After the verdict | one-shot | -22 dB (asset volume 0.32) | 2D |

## 3a. Made in code (no recordings)

| Sound | Plays | Channels | What it is |
|---|---|---|---|
| `AMB_Sea_Rocks` | loop | mono | Sea below the cliff; layer under the procedural sea already on the terrace |
| `AMB_Crickets_Bed` | loop | stereo | Night crickets, 2D bed inside the terrace volume |
| `AMB_Cricket_Solo` | loop | mono | One near cricket in the terrace planting, two emitters |
| `AMB_Cicada_Lamp` | one-shot | mono | One rasp now and then near the terrace lamp, random every 3 to 8 minutes |
| `AMB_Leaves_Breeze` | loop | mono | Optional layer under the procedural wind already in the lemon trees |
| `AMB_Parlor_RoomTone` | loop | stereo | Parlor room tone, 2D inside the parlor volume; also under voices |
| `AMB_Dawn_Birds` | loop | stereo | First birds at dawn, fades in with the last half hour of the game clock |
| `SFX_Launch_Arriving` | one-shot | mono | The police launch at dawn. Never before dawn: a boat earlier would mislead the player |
| `SFX_Clock_Tick` | loop | mono | Longcase clock tick |
| `SFX_Clock_Chime_Quarter` | one-shot | mono | Quarter-hour chime, the player's timekeeper |
| `SFX_Clock_Strike` | one-shot | mono | One hour stroke; code repeats it for the hour, 1.6 s apart |
| `SFX_Radio_Hum` | loop | mono | Valve radio left switched on |
| `FS_Tile_01`, `FS_Tile_02`, `FS_Tile_03`, `FS_Tile_04`, `FS_Tile_05`, `FS_Tile_06`, `FS_Tile_07`, `FS_Tile_08` | one-shot | mono | Leather dress shoe on the parlor's cement tiles: heel tick, sole tap, a short hard ring |
| `FS_Rug_01`, `FS_Rug_02`, `FS_Rug_03`, `FS_Rug_04`, `FS_Rug_05`, `FS_Rug_06`, `FS_Rug_07`, `FS_Rug_08` | one-shot | mono | Steps on the rugs: a soft thud and the hush of the pile, no ring |
| `FS_Stone_01`, `FS_Stone_02`, `FS_Stone_03`, `FS_Stone_04`, `FS_Stone_05`, `FS_Stone_06`, `FS_Stone_07`, `FS_Stone_08` | one-shot | mono | Steps on the terrace limestone: a dull hard knock with a few grains of sea grit |
| `FS_Shell_01`, `FS_Shell_02`, `FS_Shell_03`, `FS_Shell_04`, `FS_Shell_05`, `FS_Shell_06`, `FS_Shell_07`, `FS_Shell_08` | one-shot | mono | Steps on the crushed-shell path (clue C11): a long bright crunch, nothing like the stone |

How: `tools/audio/render_nature.py` builds each one from noise and sine waves with small physical models (struck rod
gongs for the clock, tymbal clicks for the cicada, bubbles and pebble knocks for the backwash, heel and sole contacts
ringing the floor's modes for steps). Run `python tools/audio/render_nature.py` (needs numpy, scipy, soundfile,
pyloudnorm) to make them again; the same seed gives the same file. Loops are built on a circle, so they have no seam.
Beds are normalised to -24 LUFS, spot sounds to -20 LUFS, and steps on their loudest 50 ms (-17 dBFS), so the levels
in the tables above stay the only knob. Spot sounds and steps are mono, so Unreal can place them; the 2D beds are stereo.
`tests/test_nature_sounds.py` checks each file is there, loops cleanly, is not clipped and sits at its level.

Checked by numbers, not by ear: seams, peaks, loudness, the clock's pitches, the sea's rise and fall (13 dB between
waves), the launch's engine note (75 Hz firing, throttling back at 22 s). Whether they sound natural is for the
first listen on the PC. The knobs for each sound are at the top of its function in `render_nature.py`.

## 4. Map by loop moment

| Moment | Sound | Level in mix | What the code does |
|---|---|---|---|
| **Talk:** interview starts | `FOL_Pages_RAW` cut as notebook open (AUDIO_M3 I1) | -18 dB (asset volume 0.50) | Play on the camera cut. |
| **Talk:** a suspect speaks | their voice on `SC_Voice` | anchor | Nothing: `Mix_Interview` ducks music 8 dB and the room 4 dB by itself. |
| **Talk:** first 2 s of an answer | none | | Hold the score silent for 2 s (STYLE.md 7). This needs a line of code: the mix can only duck. |
| **Talk:** interview ends | notebook close cut from `FOL_Pages_RAW` (I2) | -18 dB (asset volume 0.50) | Play on exit. |
| **Gather:** new notebook entry | `ST_Note_01`, `ST_Note_02`, `ST_Note_03` in rotation | -28 dB (asset volume 0.16) | At most one every 3 s, so a talkative answer does not chime. |
| **Gather:** evidence picked up | paper pick or `FOL_Glass_Down` | -20 dB (asset volume 0.40) | Push `Mix_Examine` while the examine view is open. |
| **Connect:** two clues link | `ST_Connect_Good` | -20 dB (asset volume 0.40) | |
| **Connect:** no link | `ST_Connect_None` | -24 dB (asset volume 0.25) | Quiet on purpose: a wrong guess is not punished. |
| **Reveal:** new admission | `ST_Reveal_Admission` | -18 dB (asset volume 0.50) | Play after the suspect's line ends, never over it. |
| **Reveal:** a room opens | `ST_Reveal_Room`, then the door unlock cut from `SFX_Door_Bolt_RAW` at the door | -18 dB (asset volume 0.50) | |
| **Caught in a lie** | `ST_Lie_A` or `ST_Lie_B`, alternating | -16 dB (asset volume 0.63) | Start with the 1.5 s push-in (STYLE.md 5). Stop the score for 6 s after. |
| **Accuse:** the player names the killer | `ST_Accuse`, then `MU_Accusation_Bed` looping | -16 dB (asset volume 0.63), then -26 dB (asset volume 0.20) | Crossfade the bed's loop by 3 s. |
| **Verdict** | `ST_Verdict_Right` or `ST_Verdict_Wrong` | -16 dB (asset volume 0.63) | Stop the bed first. |
| **Dawn** | `SFX_Launch_Arriving`, `AMB_Dawn_Birds`, `MU_Dawn` | -22 dB (asset volume 0.32) | |

Rules for every stinger: it never starts while a voice is playing or in the first 2 s of an answer. If one is still
ringing when a suspect speaks, `Mix_Interview` takes it down 8 dB with the score. The notebook notes sit in `SC_UI`,
so they do not dip the score.

## 5. The mix

Sound classes, all under `/Game/Nocturne/Audio/Classes`:

```
SC_Master
  SC_Voice            suspects and the detective: the anchor, never ducked
  SC_Music
    SC_Music_Score    the studio's cues
    SC_Music_Source   anything playing from an object in the room
    SC_Music_Stinger  reveal, lie, connection, accusation, verdict
  SC_Ambience         sea, crickets, wind, room tone, dawn
  SC_SFX
    SC_SFX_Spot       clock, radio, ice, doors
    SC_SFX_Footsteps
    SC_SFX_Foley      paper, glass, notebook
  SC_UI               the notebook's note sounds
```

| Mix | Switches on | Changes | Why |
|---|---|---|---|
| `Mix_Interview` | automatic while `SC_Voice` is heard | SC_Music_Score -8 dB, SC_Music_Source -8 dB, SC_Ambience -4 dB, SC_SFX_Spot -4 dB, SC_Music_Stinger -8 dB | Dialogue always wins (STYLE.md 7): while any voice plays, music drops 8 dB and the room 4 dB. |
| `Mix_Stinger` | automatic while `SC_Music_Stinger` is heard | SC_Music_Score -6 dB | A stinger clears a little room for itself in the score. |
| `Mix_Examine` | pushed by code | SC_Ambience -3 dB, SC_Music -3 dB | Pushed by the examine view: the room steps back while the player reads. |

| Falloff preset | Full volume within | Silent beyond |
|---|---|---|
| `Att_Tiny` | 20 cm | 200 cm |
| `Att_Spot_Small` | 50 cm | 400 cm |
| `Att_Spot_Room` | 100 cm | 800 cm |
| `Att_Clock` | 100 cm | 800 cm |
| `Att_Chime` | 200 cm | 2000 cm |
| `Att_Planting` | 100 cm | 1200 cm |
| `Att_Trees` | 200 cm | 1200 cm |
| `Att_Sea` | 1500 cm | 6000 cm |

## 6. Music

### The studio's own cues and stingers (in the repository now)

Twenty-one files in `art/audio/original/`, also in the project's files under `audio/`. They are written note by note
in `tools/audio/render_music.py` and played on a public-domain sample library (VSCO 2 Community Edition, CC0): upright
piano, strings, harp, harmon-muted trumpet, contrabass, timpani, and a glockenspiel played low with a slow tremolo
to stand in for the vibraphone. No AI service, no existing tune, nothing to license. They follow STYLE.md 8 (small
ensemble, sparse) and AUDIO_M3 section 7's structure for "Salone, 23:10".

| File | Length | For |
|---|---|---|
| `MU_Salone_2310.ogg` | 2:24 | Parlor score bed, D minor: piano alone, vibraphone answers, strings, a far trumpet, an unresolved close |
| `MU_Accusation_Bed.ogg` | 1:02 | Tension under the accusation, loops |
| `MU_Dawn.ogg` | 0:47 | D major at last, for the ending |
| `MU_Gramophone_Beguine.ogg` | 1:35 | A small dance band (muted trumpet, clarinet, piano, bass, claves, conga, guiro) playing a slow beguine, heard as a 78 rpm record: mono, narrow, with wow, hiss and crackle |
| `SFX_Candle_Flame.flac`, `SFX_Shutter_Knock_01` to `04` | 15 s loop, 1 s each | Made, not recorded: filtered noise for the flame, a pitched-down log drum for the shutter |
| `ST_Reveal_Admission`, `ST_Reveal_Room` | 6 to 7 s | Reveals |
| `ST_Lie_A`, `ST_Lie_B` | 5 to 6 s | Caught in a lie |
| `ST_Connect_Good`, `ST_Connect_None` | 4 s, 2 s | Connections |
| `ST_Note_01` to `03` | 2 s | New notebook entry |
| `ST_Accuse`, `ST_Verdict_Right`, `ST_Verdict_Wrong` | 15 s, 8 s, 8 s | Accusation and verdict |

They are placeholders that may stay if they work: a sampled sketch, not a recording of players. To change a note,
edit the cue in `render_music.py` and run it again (instructions at the top of the file).

### Source music for a radio or gramophone

`MU_Gramophone_Beguine` is the studio's own record, in the style STYLE.md 8 asks for ("original pieces in that style,
never real songs"). AUDIO_M3 keeps the parlor's radio silent at 23:10, so it is for the party before the blackout in
the opening, or for a room that has a gramophone. Where it plays is the director's call.

Free tracks by others, as leads only. None was checked to the file, and none has been heard:

- Kevin MacLeod, CC BY (credit required). Listed on [his Jazz Sampler at Free Music Archive](https://freemusicarchive.org/music/Kevin_MacLeod/Jazz_Sampler):
  [Night on the Docks - Sax](https://freemusicarchive.org/music/Kevin_MacLeod/Jazz_Sampler/Night_on_the_Docks_-_Sax_1206/) (2:54),
  [Backed Vibes Clean](https://freemusicarchive.org/music/Kevin_MacLeod/Jazz_Sampler/Backed_Vibes_Clean_1973/) (3:48), I Knew a Guy, Dances and Dames, As I Figure, Faster Does It.
  His own site, incompetech.com, offers the files with no account.
- Pre-1926 records are in the public domain in the United States (recordings published before 1926, as of 2026), and
  these songs' composers died before 1956. The UC Santa Barbara discography lists Victor sides of "Torna a Surriento":
  [Francesco Daddi, matrix B-6050](https://adp.library.ucsb.edu/index.php/matrix/refer/200006978) and
  [Pasquale Amato, matrix B-14367](https://adp.library.ucsb.edu/index.php/matrix/refer/200014642). Dates, audio and rights lines were not read.
- Do not use "'O sole mio": it is still in copyright in Italy (a 2002 court ruling added a co-author who died in 1972).
- Record noise, not imported, leads only: [COMPhono_Vinyl record.Dead Wax 3_EM](https://freesound.org/people/newlocknew/sounds/800345/) by newlocknew, CC BY 4.0. Only if a turntable is ever in a room.; [vinyl_record_needle_static_01.wav](https://freesound.org/people/joedeshon/sounds/140295/) by joedeshon, CC BY 4.0. Lay over source music so it reads as a record.
- STYLE.md 8 says "never real songs" for source music. A public-domain Neapolitan song on the gramophone bends that
  rule, so it is the director's call, recorded here and not decided.

## 7. Recordings: sources and licences

Every row was opened on its own page and the licence read there. "Preview file" is what the script downloads
(Freesound's public MP3 preview; the script tries the higher-quality one beside it first).

| Sound | Plan id | Source | Author | Licence | Notes | Cut needed |
|---|---|---|---|---|---|---|
| `SFX_Lamp_Moths` | S10 | [Wing Flap Flutter](https://freesound.org/people/clgood/sounds/498180/) ([preview file](https://cdn.freesound.org/previews/498/498180_4632327-lq.mp3)) | clgood | CC0 1.0 | Foley flutter, no taps on glass. Pitch up a little. |  |
| `SFX_Ice_Settle` | S6 | [IceJangle44.wav](https://freesound.org/people/ahill86/sounds/206161/) ([preview file](https://cdn.freesound.org/previews/206/206161_2568776-lq.mp3)) | ahill86 | CC0 1.0 | Ice jangling in a glass, 5.7 s. A hand is moving it: cut the smallest clinks. | Cut two or three single clinks. |
| `SFX_GlassDoor_Creak` | S7 | [Door Squeak, Normal, A.wav](https://freesound.org/people/InspectorJ/sounds/342241/) ([preview file](https://cdn.freesound.org/previews/342/342241_5121236-lq.mp3)) | InspectorJ | CC BY 4.0 | Wooden door squeak, 1.8 s. Credit required by the author. |  |
| `SFX_Door_Creaks_RAW` | S7, S9 | [R29-47-Giant Door Creaks and Rattles.wav](https://freesound.org/people/craigsmith/sounds/483357/) ([preview file](https://cdn.freesound.org/previews/483/483357_2524442-lq.mp3)) | craigsmith | CC0 1.0 | Old film effects reel, 80 s of creaks and rattles. | Cut four or five short single creaks as SFX_House_Settle_01..05. |
| `SFX_Door_Bolt_RAW` | reveal: a room opens | [door_open_close_bolt_lock.wav](https://freesound.org/people/Mystikuum/sounds/376461/) ([preview file](https://cdn.freesound.org/previews/376/376461_1643758-lq.mp3)) | Mystikuum | CC0 1.0 | Old wooden door and bolt locks, 46 s. | Cut SFX_Door_Open, SFX_Door_Close and SFX_Door_Unlock. |
| `FOL_Pages_RAW` | I1, I2, examine | [Pages- Turning and Riffling.flac](https://freesound.org/people/Hephaestus/sounds/232167/) ([preview file](https://cdn.freesound.org/previews/232/232167_3258707-lq.mp3)) | Hephaestus | CC0 1.0 | Close pages turned and riffled, 80 s. | Cut FOL_Notebook_Open, FOL_Notebook_Close, FOL_Page_Turn_01..03, FOL_Paper_Pick_01..02. |
| `FOL_Glass_Down` | examine | [glass being put down.wav](https://freesound.org/people/ToddBradley/sounds/32912/) (no direct file: download from the page) | ToddBradley | CC0 1.0 | Thick glass on a hard counter. The page copy read had no preview link: download by hand. |  |

Free Fab packs from `docs/FAB_SHORTLIST.md`, first choice where they cover a need because they arrive as Unreal assets.
The script sets their sound class if they are in the project:

| Pack | Licence | Class set | Use |
|---|---|---|---|
| [Essential Footsteps SFX (Sound Kajiya)](https://www.fab.com/listings/d8833d76-3270-41d5-8fd0-efeae4057750) | Fab Standard (free) | `SC_SFX_Footsteps` | First choice for F1 to F4: single steps per surface, ready to use |
| [Essential Ambience SFX (Sound Kajiya)](https://www.fab.com/listings/c4e9f60e-f1c1-433c-8b1b-fb5867da0d64) | Fab Standard (free) | `SC_Ambience` | Beach and night beds to compare with A1 and A3 |
| [Small Sound Kit (Sound Works 12)](https://www.fab.com/listings/7191b22b-b183-4d21-8beb-cb29f641f333) | Fab Standard (free) | `SC_SFX_Foley` | Household sounds: glass, paper, small objects |
| [SFX Essentials sample (InspectorJ)](https://www.fab.com/listings/c1913024-9011-41c6-95e9-3273724c3bd0) | Fab Standard (free) | `SC_SFX_Foley` | Doors, paper, small household sounds |

## 8. Listen for these before anything is placed

Some of these sounds could mislead a player about the case if they read wrongly:

- **Shell against stone (clue C11).** The player must learn the shell path by ear. `FS_Stone_*` is a dull knock
  with a few grains; `FS_Shell_*` is a long bright crunch with no knock at all. If they still sound alike, turn the
  stone's grains down in `render_nature.py` (`step`, surface `Stone`) and render again.
- **The house settling.** `SFX_Door_Creaks_RAW` is a door. Each cut must read as timber, never as someone opening a door.
- **The glass door.** `SFX_GlassDoor_Creak` is a hand-opened squeak. It must read as breeze (CASE.md N2 turns on that door's glass).
- **The radio.** Hum only. No crackle that sounds like tuning, and no trace of a broadcast.
- **The clock.** The tick is an 8 s loop of tick and tock, a seconds pendulum. The quarter phrase is the studio's own
  four notes (A, F sharp, G, D), not Westminster: it must not sound like any chime the player knows.
- **The launch.** Dawn only.

## 9. Gaps

- **Source music.** Filled by the studio's own MU_Gramophone_Beguine. Free period tracks stay as leads in section 6.
- **G4 sitting down in an armchair, D2 metal on wood, D3 lighter.** Not searched to the end. Try the free Fab kits above and the CC0 pack https://opengameart.org/content/100-cc0-sfx first.
- **Public-domain period recordings.** Leads only (pre-1926 Victor sides of Torna a Surriento). Not verified.

## 10. Needs from Jacob (none blocks the import)

- **A free Freesound account**, for the full-quality originals of the sounds below. The previews work without one, but
  these either loop (an MP3 loop clicks at its seam) or need cutting (better done once, from the original):
  - `SFX_Lamp_Moths`: [Wing Flap Flutter](https://freesound.org/people/clgood/sounds/498180/) (loops)
  - `SFX_Ice_Settle`: [IceJangle44.wav](https://freesound.org/people/ahill86/sounds/206161/) (needs cutting)
  - `SFX_Door_Creaks_RAW`: [R29-47-Giant Door Creaks and Rattles.wav](https://freesound.org/people/craigsmith/sounds/483357/) (needs cutting)
  - `SFX_Door_Bolt_RAW`: [door_open_close_bolt_lock.wav](https://freesound.org/people/Mystikuum/sounds/376461/) (needs cutting)
  - `FOL_Pages_RAW`: [Pages- Turning and Riffling.flac](https://freesound.org/people/Hephaestus/sounds/232167/) (needs cutting)
- **Add the four free Fab packs above to the project** from Fab (already signed in). Optional now: the footsteps are made in code.
- Nothing was bought, signed up for or installed.
