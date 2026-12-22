# STYLE.md — Nocturne style sheet

Everything that is seen, heard or read in Nocturne follows this sheet. Section 1 is the look Jacob picks at the M1 checkpoint (two candidates, see `docs/looks/`). Sections 2 to 9 hold for either look.

## 1. The look: **Look A, Riviera Technicolor** (chosen by Jacob, D7). Look B is kept below for reference only.

| | **Look A — Riviera Technicolor** (recommended) | **Look B — Moonlight Noir** |
|---|---|---|
| Idea | The glamour of a 1962 colour film: night as deep ultramarine, the house glowing amber from inside, faces lit warm and flattering. The murder intrudes on a beautiful evening. | The night as a cool silver threat: moonlight and black shadow, colour drained to almost nothing, one warm accent at a time. The beautiful evening is already over. |
| Palette | Night sky `#0E1A3A`, sea `#14325C`, lamp amber `#F2A33A`, candle `#FFC872`, lemon `#E8C547`, bougainvillea `#C2375B`, limestone `#E9DCC3`, shadow `#1A1420` | Moon silver `#B9C6D3`, sea steel `#3E5468`, shadow black `#07090C`, stone grey `#8C8A86`, skin warm `#C99A7E`, accent red `#B3122B` (scarf, lipstick only) |
| Key light | Warm interior practicals (lamps 2700 K, candles 1900 K) against a cool moon fill (6500 K, low) | Hard cool moon key (7000 K) through doors and shutters; practicals small, dim, warm pools |
| Contrast | Medium; shadows keep colour (navy, plum) | High; shadows go to near black |
| Saturation | Rich, lifted reds/yellows/blues, film-like | Low overall (about 40 percent), the red accent at full |
| Post | Gentle bloom on practicals, soft halation, fine grain, warm highlight roll-off, slight vignette | Crisp, light grain, cool toe, stronger vignette, no bloom except candle flames |
| Faces in interviews | Warm key from a lamp at 45 degrees, cool rim from the moon; always flattering | Split light: moon on one side, darkness on the other; faces half hidden when lying |
| Risk | Can drift towards postcard pretty; must keep the dread in sound and staging | Can feel cold and samey over hours; harder to read faces at 60 fps with Lumen noise in deep shadow |

**Recommendation:** Look A, borrowing one rule from B: red appears only on the scarf, Lucia's lipstick and the bougainvillea, so red always means danger or desire.

## 2. Lighting rules (both looks)
- Lumen global illumination and reflections, hardware ray tracing where it holds 60 fps.
- Every light has a source you can see or infer: the moon, a lamp, a candle, a doorway. No unmotivated fill.
- Interior/exterior balance: the terrace is always darker than the parlor; the study is the darkest room.
- The blackout (in the opening flashback and in Lucia's memory, if shown) uses moonlight only.
- Exposure is locked per room; no auto-exposure pumping when turning between doors and lamps.

## 3. Materials and surfaces
- Megascans for stone, plaster, terracotta, marble, wood, plants and the lemon trees.
- The villa: whitewashed plaster, honey limestone, patterned cement tiles in majolica colours (blue, yellow, green), dark walnut furniture, brass, smoked mirror glass, linen, silk, velvet.
- Wear is honest: a 1920s villa, refreshed in the 1950s. Scuffed thresholds, sun-faded shutters, polished brass handles.
- Glass and perfume bottles are hero materials: high-quality refraction, caustics faked where needed.
- Meshy props: background only (books on far shelves, garden pots, kitchen clutter) unless they pass close-up review at 50 cm.

## 4. Period accuracy (August 1962)
- Allowed: valve radios and radiograms, rotary phones (not on the island), Dunhill lighters, Nazionali and Turkish cigarettes, Vespa posters, Olivetti typewriter, LP sleeves of Italian pop (fictional covers only), Fontana and Pucci-style gowns, white dinner jackets.
- Not allowed: anything after 1962, plastic chairs, modern fonts, LED colour temperatures, stainless steel kitchens, digital clocks.
- All brands seen in the game are fictional (Casa Vale, Maison Duvall) except generic period objects. No real logos.

## 5. Camera
- Exploration: first person, 80 degree field of view, gentle head bob off by default, no camera shake.
- Interviews: a cinematic two-shot to establish, then over-the-shoulder close-ups at 50 to 85 mm equivalent, shallow depth of field on the suspect's eyes. Cuts on emotional beats (caught in a lie: push in slowly over 1.5 s).
- The interview view the player questions in (D63, 2026-12-22): a working shot, head to hands, about 34 mm equivalent from 2.05 m at the suspect's eye height, the same for all three, so the tells and Enzo's lighter are seen above the words panel. The 50 to 85 mm close-ups above stay the rule for the cinematic cameras.
- Cinematics: locked-off and slow dolly moves only, in the manner of 1960s European cinema. No handheld.
- Aspect: 16:9 in play; 2.39:1 letterbox for cinematics.

## 6. Characters
- Every person is a MetaHuman. Ages and builds per CASE.md. Period hair and grooming.
- Lucia: midnight-blue silk gown, pearls, a 1950s star's hair, red lipstick. Nico: white dinner jacket a little too big, gold stopper cufflinks, ink and stains on his fingertips. Enzo: impeccable white dinner jacket, onyx cufflinks, silver hair, a gold lighter always in his hand.
- Performances are understated. Lies show in small things (see the tells in each truth sheet), never in cartoon expressions.

## 7. Sound
- The island at night: the sea below the cliff, cicadas fading after midnight, wind in the lemon trees, a shutter knocking, the house settling.
- Interiors: clocks (the parlor clock chimes the quarter hours, the player's timekeeper), the radio's hum, ice in glasses, footsteps on tile vs. gravel vs. rug.
- Voices: close, dry, intimate; room tone matched per room; no music under the first two seconds of an answer.
- Mix: dialogue always wins; ducking music by 8 dB during speech.

## 8. Music
- Source music in the villa: 1950s and 60s Italian dance-band and lounge, original pieces in that style (Suno, if connected, or commissioned later; never real songs).
- Score: small ensemble (piano, strings, vibraphone, a lonely trumpet), used sparingly: the opening, reveals, the accusation, dawn. Silence is allowed.

## 9. UI and writing voice
- Fonts: a 1960s grotesque for UI (a free font such as "Jost" or "Josefin Sans", license to be confirmed), a typewriter face for the notebook, a period serif for title cards. Final picks need license checks.
- The notebook: an ivory, leather-bound detective's notebook. Entries appear in handwriting-style type as people speak. Clues are short, factual, timestamped ("23:40 — Nico: saw Lucia leave the study at about 22:40").
- Connections: drag one entry onto another, or onto a suspect's portrait to confront. No menus deeper than one level.
- On-screen text is minimal: no objective markers, no quest log, no damage numbers, no tutorials beyond three one-line prompts.
- Writing: spare, adult, witty, never winking at the player. Italian words only where a real person would use them, never translated in brackets.
