# CLOSEUPS.md — the close-up dressing pass

What the camera sees within one metre of a face or a piece of evidence, room by room, and which free
asset fills it. This is a list for the session with the editor to work down. Nothing here has been
placed or looked at in Unreal. Item numbers in brackets are rows of `docs/FAB_SHORTLIST.md`.

**Contains spoilers** (it names what each suspect wears and holds).

## 1. How close is close

- The interview camera (`BP_Suspect`, `InterviewCam`) stands 1.75 m in front of the suspect and 40 cm
  to one side, at 1.52 m, turned 13 degrees off the suspect's axis and tilted 3 degrees, field of
  view 42 degrees. It is set for a standing face at about 1.6 m. **A seated face (about 1.15 m) falls
  out of the bottom of the frame**, so a seated place needs its own camera height (section 6). STYLE.md asks for 50 to 85 mm close-ups with the focus on the eyes, and a
  slow push-in when a suspect is caught.
- At that distance the frame is about 1.3 m wide at the face. Sharp: the head, shoulders, hands when
  raised, and anything within about 30 cm of the face's depth. Soft but readable as shape and colour:
  everything else within one metre. Beyond one metre: lights and large shapes only.
- So three bands per suspect: **on the person** (must pass at 50 cm), **in reach** (the table or arm
  beside them, must pass at one metre), **behind** (blurred lights and shapes, only colour matters).
- STYLE.md: a Meshy prop may enter the first two bands only after a close-up review at 50 cm.
  Megascans and the hero Fab picks go there by default.

## 2. Rules that protect the case

These matter more than looks. A wrong object in a close-up is a false clue. Rules marked *proposed*
are new here and are not in CASE.md, STYLE.md or EVIDENCE.md; they and the interview places in
section 3 are for the director to record in DECISIONS.md or strike.

| Rule | Why |
|---|---|
| Red appears only on the scarf (C05), Lucia's lipstick and the bougainvillea (STYLE.md section 1). No red cloth, red drink or red glass in any close-up | Red always means danger or desire |
| No lipstick-marked glass outside the study | C07 is Lucia's glass on Arturo's desk |
| No tuberose, and no white flowers that could pass for it, in the parlor or the study | Tuberose in the study's air is C07 |
| No glass at all beside Lucia in the parlor | The brandy is what she hides until L1; the Campari was at dinner and is red; and any glass she has drunk from without a lip print weakens C07 |
| Nico's place has water only. No wine glass, no spirits | His fixed answer: "alcohol ruins the nose" |
| Cufflinks: Enzo's are plain black onyx with no gold on them (C03). Nico's are gold stoppers (C15). *Proposed:* no other cufflinks, studs or gold buttons in frame | C06 is the gold stopper cufflink under the desk; the pair on Nico must be complete, both wrists |
| Enzo's lighter is gold (C14). *Proposed:* it is the only lighter seen in the game, and nobody else is shown lighting anything | Lucia saw his face in its flare; a second flame source beside another suspect points the burnt page (C12) at them |
| Cigarette ends: Enzo's Turkish ends may lie in the parlor ashtray beside him. Nico's ends are a different, cheaper cigarette. **None at all on the lemon walk** | C16: the lemon walk ashtray holds only ash and the burnt page |
| No readable paper in any close-up except the documents in `docs/PROPS_TEXT.md` | A readable scrap looks like evidence |
| No real logos. Cigarette packs, the lighter and bottles carry no brand marks | STYLE.md section 4 |
| *Proposed:* no clock face readable in an interview close-up | The dawn clock is the game's; a wall clock showing another time contradicts it |

## 3. The parlor: three interview places

CASE.md says the suspects gather in the parlor. Where each one stands is not fixed anywhere yet, so
the three places below are **a proposal**, worked out by hand from the coordinates in
`dress_parlor.py` and the camera in `create_blueprints.py`. Positions are in cm, parlor origin; north
is -Y. None of it has been looked at through the camera.

| Suspect | Place and facing | Light on the face (lamps that exist) | Behind, out of focus |
|---|---|---|---|
| Lucia | Seated on the sofa at about (330, -60), facing east to the fireplace, as the sofa does | `Lamp_NE` from her front left at about 45 degrees, the key. The mantel candles ahead of her, as fill and a point in the eyes | The length of the room to the west: the rug, the card table and its candle six metres off, the radiogram's dial glow |
| Enzo | Seated in `CardChair_0` at (-280, -170), turned to face south-west across the corner of the card table | `Candle_CardTable`, the key (see below). `Sconce_Trolley` behind him, a rim on his hair and shoulder | The drinks cart and its sconce, the dark bookcase to one side |
| Nico | Standing in the west arch at about (-420, 330), facing north into the room, his back to the terrace | `Lamp_SW` close on his left side. Moonlight through the arch on his right shoulder | Through the arch: the balustrade, the sea, the fishing lamps |

Notes on the three places:

- **Every face gets the same kind of light**: a warm lamp or candle as key, flattering, as STYLE.md
  asks for Look A. No suspect is lit from below or more harshly than the others; that would point at
  one of them.
- **Enzo's candle is too low as placed** (flame at 97 cm, a seated face at about 115 cm). It needs a
  taller candlestick so the flame sits at or just above his eye line, or it becomes fill and a lamp is
  found for the key. To be settled by screenshot.
- **Nico's lamp is beside him, not in front.** It may read as a hard side light. If it does, the
  cure is to move the floor lamp a metre north along the west wall, not to move him out of the arch.
- **The moon rim** STYLE.md asks for reaches only Nico. The sofa is 4.6 m inside the arches and the
  card table further, so Lucia and Enzo get a warm rim from the lamps behind them instead.
- **Clocks.** `Mantel_Clock` is ahead of Lucia and so behind her camera. `Longcase_Clock` at
  (330, -383) is at right angles to her. Neither should be in her frame; check it on the push-in.
- **Each other.** Enzo's chair is close to the line behind Lucia. If all three wait in the room at
  once he is a blurred white jacket behind her shoulder. That may be good or bad; it needs a look.
- **Clearance.** Nico stands about 0.9 m from `Lounger_Parlor` at (-470, 250), whose real size is
  not known. `Lounger_Terrace2` at (-400, 800) lies on the line behind him, low, probably under the frame.
- **Seated places need two things that do not exist yet:** a camera height per place and seated
  idle animations (section 6). If those are not to be had, all three stand, at the same spots.

### 3.1 Lucia

| Band | What | Asset | Note |
|---|---|---|---|
| On her | Midnight-blue silk gown | MetaHuman clothing with a silk material from the free Fabric pack [38] | Blue must stay blue under 1900 K candlelight; check it does not go black |
| On her | Pearl earrings, both ears | Two small spheres with a pearl material, or a bead from Two Pearl Necklaces (swap 10; unrated, so it needs the 50 cm review first) | **Her tell is touching an earring.** They must catch a highlight at 85 mm. The necklace itself is optional |
| On her | Lipstick, *Rosso Capri* | MetaHuman make-up | The same red as the print on the study glass (C07). It is a lip colour, not cloth, so it does not break the red rule |
| In reach | Sofa arm and cushion | `Vintage_Retro_Sofa`, as `dress_parlor.py` places it, in ultramarine velvet | Velvet nap is what fills the bottom of the frame; check it holds up. Blue gown on blue velvet: check she separates from it |
| In reach | An evening bag on the cushion, shut | Simple shape, silk material | The letter (C13) comes out of it at L2. Shut until then |
| Behind | The dark room, the card table candle, the radiogram dial | Candle VFX [15] | Points of warm light only. The smoked mirror over the fireplace is ahead of her and out of her frame |

### 3.2 Enzo

| Band | What | Asset | Note |
|---|---|---|---|
| On him | White dinner jacket, impeccable (STYLE.md). A black bow tie is assumed, not stated anywhere | MetaHuman clothing | The same white as Nico's: from a distance the two men must look alike |
| On him | **Plain black onyx cufflinks, both wrists (C03)** | Two flat black discs, no rim or a dark one | Must read at the wrist when he lifts the lighter. Not stoppers, and no gold anywhere on them |
| On him | **The gold lighter, in his hand (C14)** | Vintage Lighter Komet 300 with a gold material (swap 7) | On screen in every interview. A hand pose from 60 Finger Poses [41]. Unrated asset: 50 cm review first. His tell is "reaches for the lighter" while it is always in his hand, so the performance needs a readable version, such as turning it over |
| On him | A Turkish cigarette, oval and unfiltered | Megascans cigarette scan (swap 11), flattened a little | He puts it out at E4. Smoke: a thin Niagara wisp, only if it costs nothing at 60 fps |
| In reach | Ashtray with two or three Turkish ends | Megascans burned cigarette scans (swap 11) in a glass or brass dish from shapes. The Ashtray (used) pack [32] is allowed here after a 50 cm review (CC BY, credit owed) | This is the contrast with the lemon walk ashtray, which has none (C16) |
| In reach | The card table candle, in a taller stick | Candle VFX [15] | **The Assassin card is not on the table.** `place_evidence.py` tells the player so and CASE.md has Enzo keep it; it stays in his pocket until he shows it (C02). The card itself is art owed |
| In reach | A deck of cards, squared | 52 Card Decks [29] | Period backs only; no jokers with modern art |
| Behind | The drinks cart: decanters and glasses | `Modern_Serving_Cart`, as `dress_parlor.py` places it (the Vintage Serving Table of swap 5 if it replaces it) | Blurred glass highlights; this is where the hero glass material earns its cost |

### 3.3 Nico

| Band | What | Asset | Note |
|---|---|---|---|
| On him | White dinner jacket, a little too big (STYLE.md). A loosened tie is assumed, not stated anywhere | MetaHuman clothing | The same white as Enzo's |
| On him | **Gold stopper cufflinks, both wrists (C15)** | The same mesh as the study cufflink (C06) | The pair must be visibly complete. He rubs his fingertips together when lying, so the wrists are often in frame |
| On him | Bitten nails, ink and stains on his fingertips | MetaHuman hand texture | CASE.md and STYLE.md. His tell is rubbing his fingertips, so the hands are looked at |
| On him | A cheap cigarette, round, in his fingers, already lit | Megascans cigarette scan (swap 11) | Nobody sees him light it |
| In reach | A glass of water on a small side table by the arch | Megascans glass, clear water. **The side table does not exist**: a small walnut table from shapes, owed (section 6) | Water only |
| In reach | A crushed soft pack of cheap cigarettes, no brand mark | Simple shapes with a plain paper material | Nazionali in the case, but no logo on screen. No matches and no lighter beside him |
| In reach | A small ashtray with several short ends | Megascans burned cigarette scans, round, filterless | Rounder and shorter than Enzo's oval ends, so the two men's ends cannot be confused |
| Behind | The arch, the balustrade, fishing lamps on the sea | `build_vista.py` (the lampare), terrace dressing | The fishing lamps become soft discs behind his shoulder |

## 4. The study: evidence close-ups

No interview happens here. The close-ups are the examine views (Inspection System Pro [10]) and the
player leaning in. This table was written against the earlier reference layout: in the room as built
(`build_study.py`, ROOMS.md section 3) there are no `Mark_` points in the study, each clue is the examine
actor tagged with its id, the body is under a sheet (D23), the cufflink lies just south of the desk and
outside the moon patch, the cheque book is on the side table, and there is no credenza. The rows below
have not been rewritten: read them with that in mind.

| At | Within one metre | Asset | Note |
|---|---|---|---|
| `Mark_Body` | Arturo across the desk, the white jacket's back and collar, the scarf at the neck | MetaHuman, Dead Bodies poses [12], scarf as an engine cloth sheet with silk material (swap 8) | Ligature marks under the scarf are the clue (C05). The face is turned away: no close-up of a dead face is needed |
| `Mark_C06` | The gold stopper cufflink on the rug under the desk's south edge, in the kneehole, at the far edge of the moon patch | The same mesh as Nico's pair | The kneehole must stay open to the south. Rug pile around it must be dense enough to half-hide it. Persian rug: Megascans or the Fabric pack [38] |
| `Mark_C07` | The brandy glass with the lipstick print, on the desk | Megascans glass, Advanced Realistic Glass [16] | The print is a decal in Lucia's lip colour. One glass on the desk. Arturo's own glass and the decanter stand on the credenza 2.7 m away (`build_study.py`) and that glass must never carry a print |
| `Mark_C08` to `Mark_C10` | Letter file, cheque book, desk calendar, the desk lamp, blotter, pen | Paper Stack Generator [30] for the piles, the Vintage desk lamp the script uses, documents from `PROPS_TEXT.md` | Only the case documents are readable. The piles are blank or blurred type. C09 is in the open drawer, not on the desk top |
| `Mark_C11`, `Mark_C11_Shell` | White shell grit on the dark rug by the French doors | Broken Shells Ground [5] as scattered decals or a few scanned fragments | Must match the lemon walk path exactly: same scan, same white |
| Desk top in general | Leather desk top, brass edge | Antique Desk (installed), or walnut and leather materials | No ashtray and no flowers in this room (ROOMS.md) |

## 5. Terrace and lemon walk: evidence close-ups

| At | Within one metre | Asset | Note |
|---|---|---|---|
| `Mark_C12` | The stone ashtray: grey ash, the burnt page with its readable fragment, **no cigarette end** | Built from shapes in `build_grounds.py`; ash as a decal; the page is art owed (ROOMS.md section 4) | The fragment stays unreadable before L3 (gameplay hook owed) |
| Lucia's bench | Limestone seat, shell path, the last lemon tree's leaves | Megascans Limestone, Broken Shells Ground [5] | Seen at one metre if the player stands where she sat. The last lemon tree is 3 m away, so its leaves are background here |
| Dinner table | Five place settings, wine bottle, water carafe, two candles, crumpled napkins | Megascans glasses and plates, Candle VFX [15], linen from the Fabric pack [38] | One setting with a water glass only (Nico). Lucia's Campari glass is empty, so no red drink shows. No lipstick prints |
| Garden steps | Worn stone treads | Megascans stone | **No shell grit here.** Shell off the path is clue C11, and grit where Nico stood would wrongly tie him to the terrace route. No cigarette ends either: where Nico smoked is not stated (ROOMS.md) |
| Balustrade | The rail under the player's hands, lichen, the sea beyond | Urban European Park Railing Stone [7] | The rail is the nearest thing to the camera in every terrace view south |

## 6. What is owed that no free asset covers

1. The three wardrobe pieces (gown, two dinner jackets) depend on the MetaHuman clothing Jacob's
   install offers; MetaHuman Creator core data is on his morning list.
2. Cufflinks (onyx and gold stopper), pearl earrings, the evening bag, the cigarette pack and the
   matchbook are small enough to build from shapes with good materials. If they fail at 50 cm, they
   are candidates for Meshy with a close-up review.
3. The burnt page (C12), the lipstick decal (C07) and the Assassin role card (C02) are art owed.
4. A camera height per interview place in `BP_Suspect`, and seated idle animations for Lucia and
   Enzo. No row of the shortlist promises seated idles. Without them, all three stand.
5. A small side table for Nico's water, and a taller candlestick for the card table.
6. The 50 cm review, before they enter a close-up, of the unrated picks: the Komet lighter, the
   Ashtray (used), the Faceted Decanter, Two Pearl Necklaces. The ashtray and decanter are CC BY and
   need a credit line.

## 7. Check by screenshot, per suspect

1. Neutral close-up at 50 mm and at 85 mm: eyes sharp, the clue item on the person readable.
2. The tell: Lucia's hand at her earring; Enzo's hand on the lighter; Nico's fingertips.
3. The push-in when caught: nothing new and wrong enters the frame.
4. The blurred background: no red, no readable text, no clock.
5. 60 fps held with the hero glass and candle effects in frame.
