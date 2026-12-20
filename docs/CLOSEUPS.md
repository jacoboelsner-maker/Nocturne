# CLOSEUPS.md — the close-up dressing pass

What the camera sees within one metre of a face or a piece of evidence, room by room, and which free
asset fills it. This is a list for the session with the editor to work down. Nothing here has been
placed or looked at in Unreal. Item numbers in brackets are rows of `docs/FAB_SHORTLIST.md`.

**Contains spoilers** (it names what each suspect wears and holds).

## 1. How close is close

- The interview camera (`BP_Suspect`, `InterviewCam`) stands 1.75 m in front of the suspect at 1.52 m,
  field of view 42 degrees. STYLE.md asks for 50 to 85 mm close-ups with the focus on the eyes, and a
  slow push-in when a suspect is caught.
- At that distance the frame is about 1.3 m wide at the face. Sharp: the head, shoulders, hands when
  raised, and anything within about 30 cm of the face's depth. Soft but readable as shape and colour:
  everything else within one metre. Beyond one metre: lights and large shapes only.
- So three bands per suspect: **on the person** (must pass at 50 cm), **in reach** (the table or arm
  beside them, must pass at one metre), **behind** (blurred lights and shapes, only colour matters).
- STYLE.md: a Meshy prop may enter the first two bands only after a close-up review at 50 cm.
  Megascans and the hero Fab picks go there by default.

## 2. Rules that protect the case

These matter more than looks. A wrong object in a close-up is a false clue.

| Rule | Why |
|---|---|
| The only red silk in the game is the scarf (C05). No red cloth, red flowers or red glass in any close-up | The scarf must be the one red thing the eye remembers |
| No lipstick-marked glass outside the study | C07 is Lucia's glass on Arturo's desk |
| No tuberose, and no white flowers that could pass for it, in the parlor or the study | Tuberose in the study's air is C07 |
| No brandy glass near Lucia in the parlor. Her drink was Campari soda | Her fixed answer; the brandy is what she hides until L1 |
| Nico's place has water only. No wine glass, no spirits | His fixed answer: "alcohol ruins the nose" |
| Cufflinks: Enzo's are plain black onyx (C03). Nico's are gold stoppers (C15). No other man's cufflinks, studs or gold buttons in frame | C06 is the gold stopper cufflink under the desk; the pair on Nico must be complete, both wrists |
| Enzo's lighter is gold (C14) and is the only lighter in the game | Lucia saw his face in its flare |
| Cigarette ends: Enzo's Turkish ends may lie in the parlor ashtray beside him. Nico's ends are a different, cheaper cigarette. **None at all on the lemon walk** | C16: the lemon walk ashtray holds only ash and the burnt page |
| No readable paper in any close-up except the documents in `docs/PROPS_TEXT.md` | A readable scrap looks like evidence |
| No real logos. Cigarette packs, the lighter and bottles carry no brand marks | STYLE.md section 4 |
| No clock face readable in an interview close-up | The dawn clock is the game's; a wall clock showing another time contradicts it |

## 3. The parlor: three interview places

CASE.md says the suspects gather in the parlor. Where each one stands is not fixed anywhere yet, so
the three places below are **a proposal** made to give each face its own light and its own
background, using lamps that already exist in `dress_parlor.py`. Positions are in cm, parlor origin.

| Suspect | Place | Key light (already there) | Behind, out of focus |
|---|---|---|---|
| Lucia | Seated at the north end of the sofa, about (330, -60), facing west into the room | `Candles_Mantel_N` and `Lamp_NE`, warm, from her left and behind | The fireplace and the mantel candles |
| Enzo | Seated at the card table, about (-280, -150) on its north side, facing south-east | `Candle_CardTable` from below and in front, `Sconce_Trolley` as a rim light | The drinks table and its sconce |
| Nico | Standing by the west arch, about (-420, 330), his back to the terrace | `Lamp_SW` from his right, cool moonlight from the arch on his shoulder | The arch, the west lantern, the dark sea |

Three different pictures: Lucia in candle gold, Enzo lit from the table like a card player, Nico
half in moonlight with the night behind him (he is the one who was outside).

### 3.1 Lucia

| Band | What | Asset | Note |
|---|---|---|---|
| On her | Midnight-blue silk gown | MetaHuman clothing with a silk material from the free Fabric pack [38] | Blue must stay blue under 1900 K candlelight; check it does not go black |
| On her | Pearl earrings, both ears | Two small spheres with a pearl material, or a bead from Two Pearl Necklaces (swap 10) | **Her tell is touching an earring.** They must catch a highlight at 85 mm. The necklace itself is optional |
| On her | Lipstick, *Rosso Capri* | MetaHuman make-up | The same red as the print on the study glass (C07). It is a lip colour, not cloth, so it does not break the red rule |
| In reach | A tall glass of Campari soda, nearly empty, on the coffee table | Megascans glass with Advanced Realistic Glass [16], an orange-red liquid | Keep it more orange than the scarf. No lipstick print on it |
| In reach | Sofa arm and cushion | Historic Mansion sofa [6] | Velvet nap is what fills the bottom of the frame; check the scan holds up |
| In reach | An evening bag on the cushion, shut | Simple shape, silk material | The letter (C13) comes out of it at L2. Shut until then |
| Behind | Mantel candles, the smoked mirror over the fireplace | Candle VFX [15], Advanced Glass [17] | The mirror must not show the camera or an empty room where the player should be |

### 3.2 Enzo

| Band | What | Asset | Note |
|---|---|---|---|
| On him | White dinner jacket, black bow tie | MetaHuman clothing | Same cut and white as Nico's: from a distance the two men must look alike |
| On him | **Plain black onyx cufflinks, both wrists (C03)** | Two flat black discs in a thin gold rim | Must read at the wrist when he lifts the lighter. Not stoppers, not gold |
| On him | **The gold lighter, in his hand (C14)** | Vintage Lighter Komet 300 with a gold material (swap 7) | On screen in every interview. A hand pose from 60 Finger Poses [41]. Its flame is the one from Lucia's memory: same colour and size |
| On him | A Turkish cigarette, oval and unfiltered | Megascans cigarette scan (swap 11), flattened a little | He puts it out at E4. Smoke: a thin Niagara wisp, only if it costs nothing at 60 fps |
| In reach | Ashtray with two or three Turkish ends | Megascans burned cigarette scans (swap 11) in a glass or brass dish from shapes. The Ashtray (used) pack [32] is allowed here | This is the contrast with the lemon walk ashtray, which has none (C16) |
| In reach | His role card, face down, and the card table candle | The role card prop from `place_evidence.py`; Candle VFX [15] | He holds the Assassin card (CASE.md). Face down until the game turns it |
| In reach | A deck of cards, squared | 52 Card Decks [29] | Period backs only; no jokers with modern art |
| Behind | The drinks table: decanter and glasses | Vintage Serving Table (swap 5), Faceted Glass Decanter [32] | Blurred glass highlights; this is where the hero glass material earns its cost |

### 3.3 Nico

| Band | What | Asset | Note |
|---|---|---|---|
| On him | White dinner jacket, tie loosened | MetaHuman clothing | Same jacket as Enzo's |
| On him | **Gold stopper cufflinks, both wrists (C15)** | The same mesh as the study cufflink (C06) | The pair must be visibly complete. He rubs his fingertips together when lying, so the wrists are often in frame |
| On him | Bitten nails | MetaHuman hand detail, or left to the performance | CASE.md: he bites his nails. Only if the hand texture allows it cheaply |
| In reach | A glass of water on the lamp table | Megascans glass, clear water | Water only |
| In reach | A crushed soft pack of cheap cigarettes, no brand mark, and a book of matches | Simple shapes with a plain paper material | Nazionali in the case, but no logo on screen. Matches, because the only lighter is Enzo's |
| In reach | A small ashtray with several short ends | Megascans burned cigarette scans, round, filterless | Rounder and shorter than Enzo's oval ends, so the two men's ends cannot be confused |
| Behind | The arch, the west lantern, the balustrade, fishing lamps on the sea | `build_vista.py` (the lampare), terrace dressing | The fishing lamps become soft discs behind his shoulder |

## 4. The study: evidence close-ups

No interview happens here. The close-ups are the examine views (Inspection System Pro [10]) and the
player leaning in. Marks are from `build_study.py`.

| At | Within one metre | Asset | Note |
|---|---|---|---|
| `Mark_Body` | Arturo across the desk, the white jacket's back and collar, the scarf at the neck | MetaHuman, Dead Bodies poses [12], scarf as an engine cloth sheet with silk material (swap 8) | Ligature marks under the scarf are the clue (C05). The face is turned away: no close-up of a dead face is needed |
| `Mark_C06` | The gold stopper cufflink on the rug's edge, in the moon patch | The same mesh as Nico's pair | Rug pile around it must be dense enough to half-hide it. Persian rug: Megascans or the Fabric pack [38] |
| `Mark_C07` | The brandy glass with the lipstick print, the decanter | Megascans glass, Advanced Realistic Glass [16], Faceted Glass Decanter [32] | The print is a decal in Lucia's lip colour. One glass only |
| `Mark_C08` to `Mark_C10` | Letter file, cheque book, desk calendar, the desk lamp, blotter, pen | Paper Stack Generator [30] for the piles, Library Banker's Lamp [26], documents from `PROPS_TEXT.md` | Only the case documents are readable. The piles are blank or blurred type |
| `Mark_C11`, `C11_Shell` | White shell grit on the dark rug by the French doors | Broken Shells Ground [5] as scattered decals or a few scanned fragments | Must match the lemon walk path exactly: same scan, same white |
| Desk top in general | Leather desk top, brass edge | Antique Desk (installed), or walnut and leather materials | No ashtray and no flowers in this room (ROOMS.md) |

## 5. Terrace and lemon walk: evidence close-ups

| At | Within one metre | Asset | Note |
|---|---|---|---|
| `Mark_C12` | The stone ashtray: grey ash, the burnt page with its readable fragment, **no cigarette end** | Built from shapes in `build_grounds.py`; ash as a decal; the page is art owed (ROOMS.md section 4) | The fragment stays unreadable before L3 (gameplay hook owed) |
| Lucia's bench | Limestone seat, shell path, the last lemon tree's leaves | Megascans Limestone, Broken Shells Ground [5], Lemon [9] or the loquat (swap 1) | Seen at one metre if the player sits or stands where she sat |
| Dinner table | Five place settings, wine bottle, water carafe, two candles, crumpled napkins | Megascans glasses and plates, Candle VFX [15], linen from the Fabric pack [38] | One setting with a water glass only (Nico). One with a Campari glass (Lucia). No lipstick prints |
| Garden steps | Worn stone treads, a little shell grit carried from the path | Megascans stone, the shell scan | No cigarette ends here either: where Nico smoked is not stated (ROOMS.md) |
| Balustrade | The rail under the player's hands, lichen, the sea beyond | Urban European Park Railing Stone [7] | The rail is the nearest thing to the camera in every terrace view south |

## 6. What is owed that no free asset covers

1. The three wardrobe pieces (gown, two dinner jackets) depend on the MetaHuman clothing Jacob's
   install offers; MetaHuman Creator core data is on his morning list.
2. Cufflinks (onyx and gold stopper), pearl earrings, the evening bag, the cigarette pack and the
   matchbook are small enough to build from shapes with good materials. If they fail at 50 cm, they
   are candidates for Meshy with a close-up review.
3. The burnt page (C12) and the lipstick decal (C07) are art owed.

## 7. Check by screenshot, per suspect

1. Neutral close-up at 50 mm and at 85 mm: eyes sharp, the clue item on the person readable.
2. The tell: Lucia's hand at her earring; Enzo's hand on the lighter; Nico's fingertips.
3. The push-in when caught: nothing new and wrong enters the frame.
4. The blurred background: no red, no readable text, no clock.
5. 60 fps held with the hero glass and candle effects in frame.
