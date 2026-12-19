# AUDIO_M3.md — sound plan for the parlor and terrace at night

Written by story-audio-agent, 2026-12-19. Scope: M3 only, the parlor and its terrace at night (PLAN.md M3: "ambient sound (sea, cicadas, the house), a placeholder music bed"). The study, the lemon walk's far end, voices and the opening scene are not covered.

**Nothing has been generated.** ElevenLabs and Suno may not be connected. Every prompt below is ready to paste when they are. If they are not connected by the M3 checkpoint, both go on the "Needs from Jacob" list.

## 1. Ground rules

- **Period:** 18 August 1962. Every sound has a source that existed then. No electronic beeps, synth pads, sub drops, digital clicks, whooshes or modern UI sounds.
- **Story time:** the investigation starts at 23:10. The house holds three shaken people and a dead host. The room is quiet, not festive. No party murmur, no staff, no boats (the launch is in Capri until dawn, and a boat engine would mislead the player).
- **Mix (STYLE.md 7):** dialogue always wins. Music ducks 8 dB under speech and stays out for the first two seconds of an answer. Ambience ducks 4 dB during interviews.
- **Delivery format:** WAV, 48 kHz, 24 bit. Beds in stereo, spot sounds in mono. Convert if the tool returns MP3.
- **Loudness columns:** "File" is what the delivered file is normalised to. "In mix" is the level in the level, relative to the dialogue anchor (dialogue at about -20 LUFS short-term at the interview distance).
- **ElevenLabs length:** one generation has a maximum length (about 30 seconds: check the current limit when connecting). Loops are generated at the maximum with the loop option on, then checked at the seam. Where a bed needs to feel longer, generate three takes and crossfade them at random in a Sound Cue.
- **Actor names** below are suggestions for the level-builder. I have not seen the level.

## 2. Three decisions that need a nod

1. **Cicadas at 23:00: no, crickets.** Cicadas sing in daytime heat and stop around dusk. A Capri night in August is crickets and tree crickets. STYLE.md 7 and PLAN.md M3 both say "cicadas". This plan uses a cricket bed, plus one late cicada that rasps now and then near the terrace lamp (they do call under lamps on hot nights). The insects thin out after midnight, which keeps the intent of "fading after midnight". If the director wants STYLE.md read literally, swap prompt A3 for the alternative given under it.
2. **Fire: none.** It is a sirocco night in August with the glass doors open. A lit hearth would be wrong. The warm flicker comes from candles (PLAN.md M3 lists "candle"). If the level has a fireplace, it is cold and silent. Candle sound is S5.
3. **Radiogram: on, but not playing.** Nobody puts on a record at 23:10 tonight. The set is still switched on from before dinner: valve hum, and the last record turning in its run-out groove. This gives the room a small, uneasy heartbeat without adding anything to interact with.

## 3. Ambience beds

| Id | What | Length | Loop | File | In mix | Attaches to |
|---|---|---|---|---|---|---|
| A1 | Sea below the cliff | 30 s × 3 takes | yes | -23 LUFS | -22 dB on terrace, -34 dB in parlor | `Amb_Sea`: spline or 3 emitters along the cliff edge below the terrace balustrade. Falloff 60 m. Low-pass at 1.2 kHz when the listener is inside. |
| A2 | Wind in the lemon trees | 30 s × 2 takes | yes | -26 LUFS | -28 dB | `Amb_LemonWind`: one emitter per lemon tree group at the terrace edge, canopy height. Falloff 12 m. |
| A3 | Night crickets | 30 s × 2 takes | yes | -26 LUFS | -26 dB on terrace, -40 dB in parlor | `Amb_Crickets`: 2D bed inside a terrace audio volume, plus 2 point emitters in the planting. Volume drops 6 dB after 00:00 and another 6 dB after 03:00 on the game clock. |
| A4 | Parlor room tone | 30 s | yes | -40 LUFS | -44 dB | `Amb_ParlorTone`: 2D inside the parlor audio volume. This is also the room tone matched under voices. |

**A1 prompt (ElevenLabs):**
> Calm Mediterranean sea at night heard from the top of a limestone cliff, twenty metres above the water. Slow, low swells washing into rocks and drawing back, long gaps between waves, soft hiss of foam. No wind, no gulls, no boats, no people, no music. Distant, wide, natural field recording. Seamless loop.

**A2 prompt (ElevenLabs):**
> Warm light night breeze moving through the leaves of a few small lemon trees, dry glossy leaves brushing, gentle and irregular, rising and falling. Close, soft, natural. No birds, no insects, no traffic, no voices. Seamless loop.

**A3 prompt (ElevenLabs):**
> Southern Italian garden on a hot summer night. A sparse chorus of field crickets and tree crickets, steady soft chirping, a few individuals nearer than the rest, pauses now and then. Quiet and spacious, not a dense jungle. No frogs, no birds, no wind, no people. Natural field recording. Seamless loop.

*A3 alternative if cicadas are required:* 
> Southern Italian garden on a hot summer night. A few late cicadas rasping slowly and tiredly from the trees over a soft bed of crickets, long pauses, quiet and spacious. No frogs, no birds, no wind, no people. Natural field recording. Seamless loop.

**A4 prompt (ElevenLabs):**
> Room tone of a large, quiet, old Italian villa drawing room at night. Tiled floor, plaster walls, high ceiling, tall glass doors open to the outside. Very soft air, almost silence, a faint sense of space. No hum, no clock, no voices, no footsteps, no music. Seamless loop.

## 4. Spot sounds tied to objects

| Id | What | Length | Loop | File | In mix | Attaches to |
|---|---|---|---|---|---|---|
| S1 | Clock: tick | 20 s | yes | -30 LUFS | -30 dB at 1 m | `SFX_Clock` on the parlor clock (mantel or bracket clock). Mono, falloff 8 m. |
| S2 | Clock: quarter chime, one phrase | 3 s | no | peak -6 dBFS | -14 dB at 1 m | Same emitter. Code plays it 1, 2 or 3 times at :15, :30, :45, and 4 times before the hour. Falloff 20 m so it carries faintly to the terrace. |
| S3 | Clock: hour strike, one stroke | 4 s with tail | no | peak -6 dBFS | -12 dB at 1 m | Same emitter. Code repeats it for the hour (12 at midnight, 1 to 6 after), 1.6 s apart. |
| S4 | Radiogram: valve hum | 20 s | yes | -36 LUFS | -38 dB at 1 m | `SFX_Radiogram_Hum` on the radiogram cabinet, speaker grille. Falloff 4 m. |
| S4b | Radiogram: run-out groove | 1.8 s (one turn at 33⅓) | yes | -30 LUFS | -32 dB at 1 m | `SFX_Radiogram_Groove` at the turntable lid. Falloff 3 m. Cut to exactly one revolution so it loops in time. |
| S5 | Candle flame | 15 s | yes | -40 LUFS | -40 dB at 0.5 m | `SFX_Candle` on each lit candle. Falloff 1.5 m. Heard only when the player is close. |
| S6 | Ice settling in the bucket | 6 one-shots, 1 to 2 s | no | peak -9 dBFS | -24 dB at 1 m | `SFX_Trolley_Ice` on the drinks trolley's ice bucket. Random one-shot every 40 to 110 s. Falloff 5 m. |
| S7 | Glass doors moving in the breeze | 4 one-shots, 2 s | no | peak -9 dBFS | -22 dB at 1 m | `SFX_GlassDoor` on the parlor's open glass door leaf. Random every 60 to 150 s. Falloff 8 m. |
| S8 | Shutter knocking | 4 one-shots, 1 to 2 s | no | peak -9 dBFS | -24 dB at 3 m | `SFX_Shutter` on one upper-floor shutter above the terrace. Random every 90 to 240 s, tied to gusts in A2 if practical. Falloff 25 m. |
| S9 | The house settling | 5 one-shots, 1 to 3 s | no | peak -12 dBFS | -30 dB | `SFX_HouseSettle`: 3 emitters in the parlor ceiling and the hall doorway. One random every 2 to 5 minutes. Never during an interview answer. |
| S10 | Moths at the terrace lamp | 20 s | yes | -38 LUFS | -36 dB at 0.5 m | `SFX_LampMoths` on the terrace wall lamp. Falloff 2 m. |

**S1 prompt:**
> Slow, steady tick-tock of an antique brass mantel clock with a pendulum movement, in a quiet room. Dry, close, mechanical, slightly uneven between tick and tock. No chime, no room echo, no other sound. Seamless loop.

**S2 prompt:**
> A single two-note chime, high then low, struck by small hammers on coiled gongs inside an antique mantel clock. Soft, mellow, a little out of tune with age, a short natural ring. One phrase only, then silence.

**S3 prompt:**
> One single deep strike of an antique mantel clock's hour gong, a soft hammer on a coiled steel gong, warm and mellow with a three second natural decay. One strike only. Quiet room.

**S4 prompt:**
> The low steady mains hum of a 1950s valve radiogram left switched on with nothing playing. Warm 50 hertz hum with a faint soft hiss from the loudspeaker, heard close to a wooden cabinet. No music, no speech, no tuning noise, no crackle. Seamless loop.

**S4b prompt:**
> A vinyl record turning in its run-out groove on a 1950s record player, the needle stuck at the end of the side. A soft low thump and a light crackle, repeating once per turn, slow and regular. No music. Close, quiet.

**S5 prompt:**
> A single wax candle burning in still air, heard very close. Faint soft flutter of the flame, a tiny wick crackle now and then. Extremely quiet and intimate. No wind, no fire roar, no other sound. Seamless loop.

**S6 prompt:**
> Melting ice cubes shifting and settling by themselves inside a silver ice bucket. One small slide and clink of ice against metal, then silence. Close, delicate. Nobody touching it. Six separate variations.

**S7 prompt:**
> A tall old glass-paned wooden door standing open and moved slightly by a breeze. A soft creak of the brass hinge and a light rattle of loose glass in its frame, then still. Four separate variations, gentle, no slam.

**S8 prompt:**
> A wooden window shutter on an old stone house knocking loosely against the wall in a light night breeze. One or two dull wooden knocks and a small iron latch rattle. Heard from below, outdoors, at a distance. Four separate variations.

**S9 prompt:**
> An old villa settling at night as it cools. A single soft creak of a wooden ceiling beam, or one quiet tick of contracting timber, with a short natural room decay. Subtle, not frightening, no footsteps. Five separate variations.

**S10 prompt:**
> Two or three moths fluttering against the glass of an outdoor lantern at night. Soft papery wingbeats and light taps on glass, irregular, very quiet. No buzzing electrical sound, no other insects. Seamless loop.

## 5. Footsteps

The detective wears leather-soled evening shoes with a low heel. The sound is the same for any player. Walk only (this plan assumes there is no run: to be confirmed by whoever owns player movement). Each set is 8 single steps, cut from one generation, played at random with ±4% pitch and ±2 dB volume. Selected by the physical material under the player.

| Id | Surface | Where | Length | Loop | File | In mix |
|---|---|---|---|---|---|---|
| F1 | Glazed majolica tile | Parlor floor | 8 steps, 0.4 s each | no | peak -9 dBFS | -20 dB |
| F2 | Wool rug over tile | Parlor rugs | 8 steps, 0.4 s each | no | peak -12 dBFS | -28 dB |
| F3 | Limestone paving | Terrace | 8 steps, 0.4 s each | no | peak -9 dBFS | -21 dB |
| F4 | Crushed white shell | Terrace path towards the lemon walk | 8 steps, 0.5 s each | no | peak -9 dBFS | -19 dB |

Attach: `PhysMat_Tile`, `PhysMat_Rug`, `PhysMat_Limestone`, `PhysMat_Shell` on the floor surfaces, read by the player's footstep notify. F4 matters to the story: the crushed shell on the study rug (C11) is this path, so the player should already know its sound.

**F1 prompt:**
> Single footsteps of a person in leather-soled dress shoes walking slowly across a glazed ceramic tile floor in a large quiet room. Crisp heel then sole, a short hard room reflection. Eight separate steps with a clear gap between each. No other sound.

**F2 prompt:**
> Single footsteps of a person in leather-soled dress shoes walking slowly across a thick wool rug. Soft, muffled, low, almost silent, a slight brush of pile. Eight separate steps with a clear gap between each. No other sound.

**F3 prompt:**
> Single footsteps of a person in leather-soled dress shoes walking slowly across worn limestone paving outdoors at night. Dry, gritty, solid, no echo. Eight separate steps with a clear gap between each. No other sound.

**F4 prompt:**
> Single footsteps of a person in leather-soled dress shoes walking slowly on a garden path of crushed seashells. A bright, brittle crunch, lighter and higher than gravel. Outdoors, no echo. Eight separate steps with a clear gap between each. No other sound.

## 6. Interview entry

One sound when the camera cuts to the two-shot and the conversation begins. It must be quiet, physical and of the period: the detective sits down and opens the notebook. It also covers the camera cut.

| Id | What | Length | Loop | File | In mix | Attaches to |
|---|---|---|---|---|---|---|
| I1 | Sit down, open the notebook | 2.0 s | no | peak -9 dBFS | -18 dB | 2D, non-spatial, fired by the interview-start event. Room ambience ducks 4 dB over the same 2 s. |
| I2 | Close the notebook (interview exit) | 0.8 s | no | peak -12 dBFS | -20 dB | 2D, fired by the interview-end event. |

**I1 prompt:**
> A person sits down in an upholstered armchair: a soft creak of wood and a settle of cushion. Then a small leather-bound notebook is opened, the cover creaks and one paper page turns. Close, dry, quiet, unhurried. Two seconds. No voice, no music.

**I2 prompt:**
> A small leather-bound notebook being closed softly with one hand. A light paper thump and a faint creak of leather. Close, dry, quiet. Under one second.

## 7. Music: one cue for the room

Score, not source music. It is the M3 placeholder bed and may stay if it works.

| Id | What | Length | Loop | File | In mix | Attaches to |
|---|---|---|---|---|---|---|
| M1 | "Salone, 23:10" | 2:30 to 3:00 | yes, with a 20 to 40 s silence between plays | -20 LUFS | -30 dB, ducks 8 dB under speech, silent for the first 2 s of any answer | 2D music track, started on entering the parlor audio volume, fades over 4 s to silence on the terrace (the terrace has no music: the sea is its score). |

**M1 prompt (Suno, instrumental, no artist names):**

Style field:
> Instrumental. 1962 Italian film score, slow nocturne for small ensemble. Felt-soft piano, vibraphone with slow motor, a small string section playing long quiet chords, one lonely muted trumpet far back in the room. Very sparse, lots of silence between phrases. Elegant, melancholy, uneasy, restrained. Minor key, about 60 bpm, rubato. Recorded live to tape in a small studio, mono-like warmth, close ribbon microphones. No drums, no bass guitar, no synthesizer, no vocals, no choir.

Structure field:
> [Intro: solo piano, four slow notes, long pause] [Vibraphone answers] [Strings enter very quietly, sustained] [Muted trumpet, one short phrase, distant] [Piano and vibraphone alone] [Strings return, unresolved] [Outro: single piano note, long decay to silence]

Notes: reject any take with a beat, a modern reverb wash, or a melody that resembles an existing film theme. The ending must decay to real silence so the loop gap works.

## 8. What the room should sound like, in one pass

Standing in the parlor at 23:10: the clock ticks. The radiogram hums and its record turns, thump, thump. Through the open doors, the sea, far down and slow. A few bars of piano and vibraphone, then nothing. Ice shifts on the trolley. Step onto the terrace: tile becomes stone, the music is gone, the crickets and the sea come up, leaves move, a moth taps the lamp. At a quarter past, the clock chimes once behind you.

## 9. Asset count and needs

- 4 beds (9 takes), 11 spot sounds (about 30 files), 4 footstep sets (32 files), 2 interview sounds, 1 music cue.
- **Needs:** ElevenLabs sound effects and Suno connected, with licence terms recorded for PLAN.md's licence list. Neither is bought or signed up for by the studio.
- **Needs from level-builder:** which clock model is in the parlor (the chime prompts assume a mantel clock with gongs), whether any hearth exists, where the lit candles are, and the final floor materials.

## New small details (invented, need approval)

- The radiogram was left switched on, with a record turning in its run-out groove.
- The parlor clock is a brass mantel clock that strikes on gongs, with a two-note quarter chime.
- A silver ice bucket on the drinks trolley.
- A wall lamp on the terrace with moths at it.
- One loose shutter on the upper floor above the terrace (STYLE.md lists "a shutter knocking").
- The detective wears leather-soled evening shoes.
- The parlor floor is majolica tile with wool rugs, and the terrace is limestone (taken from STYLE.md's material list, not confirmed against the level).
- No fire is lit anywhere in the parlor.
