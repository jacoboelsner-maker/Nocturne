# CHARACTERS.md — the look of the four people

**SPOILERS** (the cufflinks). How Lucia, Nico and Enzo should look as MetaHumans, what they wear, and how
the session with the editor makes them. Arturo's rows are kept as a record of his look only: he is under
the sheet and nothing of him is modelled (D23). Drawn from `docs/CASE.md`, `docs/VOICES.md`,
`docs/STYLE.md` section 6 and `docs/CLOSEUPS.md`. The same facts as data: `tools/unreal/character_values.py`.

**What is proven (2026-12-20, second pass).** On the PC: MetaHuman Character assets exist for the three
suspects, the Creator's own hair and its one garment attach by script, and Jacob has installed the
Creator's Core Data and signed the editor in to MetaHuman. **The build stops**: "The Character is missing
textures, use Download Texture Sources" (`has_high_resolution_textures` is false for all three; an earlier
note that textures had come back was wrong). That download from Epic waits on Jacob's yes. Nobody is built
or placed, so the game still shows mannequins. From the cloud: the scripts follow Epic's Python reference
for 5.9 and the 19 example scripts Epic ships with the engine (read from the PC's copy; section 7), and are
proven only by a dry run against a stand-in shaped like them (`tests/characters/test_characters.py`, 44
checks). No face, groom or garment has been seen from here.

**First PC run of these scripts (2026-12-20, 22:50 UTC).** Bases Vivian, Lorenzo and Walter were copied;
bodies and make-up applied; hair Updo, Casual and SweptUp; the one garment worn. Three things failed and
are changed here: (1) **the face step crashed the editor** (`set_face_model_coefficients`: "Autorigger:
failure to set state parameters ... Deserialize from vector failed", then an access violation), so it is
out of the default run and each person keeps the face of their base preset; (2) no colour was set, because
the instance listed no parameters, so each worn item is now asked directly, as Epic's examples do, and
again before a build; (3) Nico was first given a goatee for hair, so head hair now comes only from the
`Hair` folder. The no-download trial (section 10) found **no way to a finished face without the download**.

**Built and placed (2026-12-20, 23:30 UTC).** Jacob said yes to the download; all three are built and
stand in the parlor with human faces and hair. Found then and changed here: the colours cannot be set in
the Creator at all on this PC, so `recolour_built.py` sets them on the built materials after each build;
a person saved before its note was written lost it, and a hair change was not saved (saves are now forced,
and a textured person is never copied afresh); bodies were too heavy (`BODY`). **Still not right:** the
only garment is a T-shirt and shorts and all are barefoot: section 11 makes evening clothes. Lucia's base,
Vivian, reads younger than 47 with a fringe: choosing another base by eye (step 3) means textures, rig
and build again for her.

**What the PC has** (its own listing, project files `characters-pc.zip`): 29 presets (Ada, Aera, Aoi, Asha,
Bo, Bruce, Cameron, Celeste, Dominic, Etta, Grace, Isaiah, Jelena, Jorge, Kelvin, Lani, Lorenzo, Mateo,
Mikel, Omari, Orlando, Sook-ja, Sunita, Trey, Tuya, Victor, Vivian, Walter, Zuri), about 37 head-hair
pieces, **one garment** (the Creator's default outfit), the Creator's own animations and retargeters. No
City Sample pack, no Fab clothes or hair. Sections 4.1 to 4.3 describe a wardrobe that is not installed;
they stay as the wish (section 9).

## 1. How to run, on the PC

**What this makes.** Lucia, Nico and Enzo as finished MetaHumans standing where the mannequins stand: each
a copy of one of Epic's presets (its face as it comes, until the face step is safe), period hair, no beards, Lucia's
make-up, the men in the one white over black, Lucia in midnight blue, earrings and cufflinks pinned on.
Arturo is not made: he is under the sheet (D23). Nothing is bought or added from Fab.

**The one thing that needs Jacob (asked 2026-12-20): step 6 downloads from Epic.** `REQUEST_TEXTURES`
fetches each person's skin textures from Epic's MetaHuman service and `REQUEST_RIG` sends the face there to
be rigged. Both are free and use the sign-in he already made, but they are downloads, and his word was no
downloads without asking. **Do steps 1 to 5 now. Do not run step 6 until he has said yes.** If he says no,
go to section 10.

Every script is run through `execute_python` with `character_values.py` in front of it. Each returns a
report; read it before the next step. After any editor restart, confirm the MCP `initialize` reply names
`projectName: "Nocturne"` and reopen `Lvl_Parlor`.

1. **Commit first** (`CLAUDE.md`: commit before a large editor change). Open `Lvl_Parlor`.
2. **Probe.** `probe_metahuman.py`, alone. It changes nothing. If `assets.MetaHumanCharacter` lists no
   presets, the build script still finds them by folder; if its own report then shows
   `available.presets` empty, stop: the Creator's Core Data is not where the script looks
   (`PRESET_DIRS` in `character_values.py`).
3. **Choose the faces, by eye.** `FACE` in `character_values.py` names a base and two blend presets per
   person, chosen from the names alone: Lucia from Vivian toward Celeste and Grace; Nico from Lorenzo
   toward Mateo and Orlando; Enzo from Walter toward Bruce and Victor. **Nobody has seen these faces.**
   Open the Creator's preset browser (or `Optional/Grooms/Thumbnails` for hair) and check each against the
   "look for" line in section 3: a woman in her forties for Lucia, a lean dark man of about thirty for
   Nico, an older fair man with a kind face for Enzo, and the two blends the same sex as the base. Change
   the names if they are wrong and commit the edit. Once a person has been copied from a base, changing
   the base means renaming or deleting `MHC_<Name>` by hand first; the script says so and will not do it.
4. **Look.** `character_values.py + build_characters.py`. Does base, body, make-up, hair and clothes
   for the three; asks Epic for nothing. **It does not do the face step**: that call crashed the editor
   on this PC. Do not add `'face'` to `STEPS` unless everything is saved and a restart is acceptable; the
   two blend presets in step 3 matter only then. Read the report:
   - `choose`: a base was not found or the old asset could not be set aside. That person was left exactly
     as they were. Fix what it names and run again.
   - `hair`, `clothes`: what was worn. `kept` means no installed piece fitted the words: pick one from
     `available.hair`, put a word of its name first in `HAIR[<Name>]['want']`, and run again with
     `STEPS=('hair', 'clothes')`. `clothes.no_slot` for trousers and shoes is expected: this PC has one
     garment in one slot.
   - `parameters`: every colour, number and switch each worn piece offers and what was set. A piece whose
     colour was not set has a parameter name the words in `HAIR[...]['set']` or `CLOTH_SET` do not cover:
     add the word and run the step again. Check here that the trousers and shoes went black and no colour
     was left as the preset had it. `coloured` counts the values set per person. **If it is 0** the
     Creator offered no parameters (the first run met this): go on, and run `STEPS=('colour',)` for that
     person after the textures are in. `BUILD` sets the colours itself first, and if they can only be set
     after the build it says to build once more.
   - `missed`, `warnings`: a call or a name the engine refused, with what it does offer.
   Hair, clothes, colours and make-up are applied again on every run that includes those steps: a piece
   chosen by hand in the Creator is replaced, so leave the step out of `STEPS` once a hand choice is made.
5. **Accept the look.** Open each `MHC_<Name>` in the Creator, look, then **close the Creator window**
   (an open one stops the next script run). Each must read as their age: a Lucia of 35 loses her motive.
   Accept here, before the slow steps: a face changed later loses its textures and rig.
6. **Textures, then rig, then build, for Lucia only. Needs Jacob's yes.** One switch per run:
   `ONLY='Lucia'; REQUEST_TEXTURES=True`, then `ONLY='Lucia'; REQUEST_RIG=True`, then
   `ONLY='Lucia'; BUILD=True`. Each blocks the editor until it is done. If the editor asks to sign in
   again, stop and put it on Jacob's list; do not retry (each try freezes the editor for ten minutes).
   The report's `built` names the Blueprint under `/Game/Nocturne/Characters/Built/Lucia/`. The script
   saves the build; do File, Save All as well. **After every build** run `character_values.py +
   recolour_built.py` (`ONLY='<Name>'`): the Creator offers no colours on this PC, so the hair and garment
   colours are set on the built figure's own materials, and a build writes those afresh.
7. **Lucia into the level, and measured, before the other two.** `character_values.py +
   place_characters.py` with `ONLY='Lucia'`. Take her interview picture. Close the editor and run
   `tests/perf_rooms.py` with the on-device AI loaded, as the game is played: the graphics card was
   already full on 2026-12-20 (`docs/PERF_BUDGET.md`). If the frame or the video memory fails, rebuild her
   with `'quality': 'MEDIUM'` and set the same for all three: any of them may be the one in close-up.
8. **Nico, then Enzo:** restart the editor, step 6, restart, step 6. Then `place_characters.py` for all.
   Each built figure stands on its suspect's spot, the mannequin is hidden, the figure plays a standing
   idle (`idle` in the report says where it came from). Someone not built yet keeps the mannequin. If
   `built` named no Blueprint, give its path in `FIGURES = {'Lucia': '/Game/...'}`. `UNDO=True` removes
   the figures and their jewellery and shows the mannequins again. `place_suspects.py` respawns the
   suspects: run `place_characters.py` again after it.
   **Then the evening clothes: section 11** (`tailor_characters.py`), before the jewellery.
9. **Jewellery.** `villa_kit.py + character_values.py + dress_characters.py`, then nudge the pieces as
   section 5 says. Run it again after every run of `place_characters.py`, which removes the pieces pinned
   to a figure it replaces.
10. **Restart the editor, reopen the parlor and look again**: the three must still stand and move. Then
    save, commit, and have `qa-agent` run `tests/m2_pie_smoke.py`, `tests/m5_three_suspects.py` and
    `tests/m5_playthrough.py`: walking up to a suspect, opening the interview and the full case must pass
    as before, since `BP_Suspect` is untouched.

**Acceptance. Not done until all of these are true and the pictures are in `checkpoints/M4/`:**

| Check | How |
|---|---|
| A picture of each of Lucia, Nico and Enzo **in the interview**, taken in play (`tests/m5_screens.py` or `capture_pie.py`), showing a human face, hair and clothes; no mannequin visible in any of them | by eye |
| No grey mannequin anywhere in a walk round the parlor; nobody in the build pose with arms out; the same after an editor restart | by eye, one wide picture |
| The three faces are plainly three people, none is a preset as it comes, and each reads as their age in `docs/CASE.md` (47, 31, 64) | the three pictures side by side, against the preset thumbnails |
| No beard, moustache or styled stubble on anyone (D33) | the pictures |
| Lucia: lips red, hair off both ears, a pearl on each ear. Nothing else red on anybody | the pictures |
| The men: the same white above, black below; gold stoppers at both of Nico's wrists and black onyx at both of Enzo's, on a covered wrist. No logo, zip, print or metal button on anyone | the pictures, hands in frame |
| Aiming at each suspect still shows the prompt and opens the interview | `tests/m5_three_suspects.py` |
| The parlor holds 60 fps with all three in view, the on-device AI loaded and the editor closed, and video memory stays inside `docs/PERF_BUDGET.md` | `tests/perf_rooms.py` (step 7) |
| The packaged game shows the same three faces | `tools\build\package.ps1`, then one picture from the desktop build |

**Known gaps when this is done** (say so in the checkpoint, do not hide them): the three stand (no seated
idle exists, `docs/ANIMATION.md`); faces do not move with speech until the voice and face hookup
(`docs/VOICE_PIPELINE.md` section 6); the clothes are the Creator's one casual garment recoloured, not a
lapelled dinner jacket or a gown, and if its sleeves are short the cufflinks have no cuff to sit on
(section 9, D53); Nico's stains and bitten nails are owed (M4-P13).

## 2. Rules that hold for all four

| Rule | Where it comes from |
|---|---|
| The three men wear the same white dinner jacket: the same design in each man's size, one material, one white (`#F1ECE0`). From a distance, in moonlight, they must look alike | CASE.md, dress code; Lucia's "a man in a white jacket" and Enzo's answer to it |
| Red is on Lucia's lips and nowhere else on anybody: no red cloth, pocket square, flower, nail varnish or stone | STYLE.md section 1; CLOSEUPS.md |
| Cufflinks: gold stoppers on Nico, both wrists; plain black onyx on Enzo, both wrists; nobody else wears a cufflink, a shirt stud or a gold button | C03, C06, C15; CLOSEUPS.md |
| Lucia wears a pearl on each ear, and both ears are bare of hair | Her tell is touching one (CASE.md, VOICES.md) |
| Nico's fingertips are stained and his nails bitten; his hands are in frame | His tell is rubbing his fingertips |
| Enzo's hands are clean and still; the gold lighter is a prop in his right hand, not part of him | C14; his tell is reaching for it |
| Nothing after August 1962: no undercut fades, no stubble worn as a style, no visible modern seams, zips or logos | STYLE.md section 4 |
| Faces are real and understated. No preset is used as it comes, and no real actor is copied | STYLE.md section 6; VOICES.md ("the type only") |

## 3. The people

Heights are standing heights. Colours are sRGB hex. "Look for" is the line to hold a preset against.

### Lucia Vale, 47. Rome. A film star of the early 1950s

- **Look for:** an oval face with high cheekbones, a straight strong nose, a full mouth and dark almond
  eyes. A woman who was the most beautiful person in any room for ten years and knows where the light is.
- **Age, honestly:** 47 in 1962, after sun, cigarettes and studio make-up. Fine lines at the outer eyes
  and from nose to mouth, a little softness under the jaw, the neck not smoothed. She is flattered by the
  lamp, not by the model. If she looks 35, the fading star is gone and so is her motive.
- **Skin:** light olive, warm (`#D8B08C` as a tone to aim at). Powdered matte: no shine on forehead or nose.
- **Eyes:** dark brown (`#3A2618`), large iris, clear whites. Brows thin, arched high, pencilled dark.
- **Hair:** dyed near-black chestnut (`#1C140F`), no grey showing, glossy. Set and lacquered: **up**, off
  the forehead, with height at the crown, in a chignon or French twist. A 1950s star's hair as worn in
  1962. Both ears and the whole neck are bare.
- **Make-up, 1962:** matte foundation a shade lighter than the skin; black-brown liner drawn out to a
  short wing, taupe shadow, no shimmer; a little brown-rose blush high on the cheekbone; lips **Rosso
  Capri, `#B0182C`**, satin, drawn a touch over the natural line at the bow. Nails: pale, natural.
- **Body:** 166 cm. A full bust and hips with a narrow waist; shoulders back; she sits like someone being
  photographed.
- **Wardrobe:** the midnight-blue silk gown (`#16224F`), sleeveless, plain. Section 4.2.
- **Pinned on her:** two pearl clips (section 5). No necklace, no ring: the hand that goes to the earring
  is bare.
- **Check in the Close shot (85 mm):** the pearl takes a highlight from the lamp; the lips read red and
  the gown blue under the 1900 K candle; she separates from the ultramarine sofa.

### Nico Serra, 31. Naples. The perfumer

- **Look for:** a lean, angular face, a long straight nose (it is his instrument: give it presence),
  quick dark eyes with shadows under them, heavy straight brows. Clever, underfed, never at rest.
- **Skin:** olive, tanned on the face and hands only (`#C99A73`). Not powdered: a little shine by eleven
  at night in August. A dark shave shadow, as on a man who shaved at seven. Not a beard and not styled
  stubble.
- **Eyes:** very dark brown (`#2E1E14`), a little bloodshot.
- **Hair:** black (`#0F0C0A`), thick, wavy. Short at the back and sides, scissor-cut, long on top;
  brilliantined at eight and falling loose over the forehead by eleven.
- **Hands:** nails bitten short; blue-black ink on the right thumb, index and middle fingertips, and
  amber-brown tincture stains on both hands' fingertips. Section 5.
- **Body:** 174 cm, slight, narrow in the shoulder. He stands all night (the west arch), weight going
  from foot to foot.
- **Wardrobe:** the white dinner jacket **one size up**, cuffs pushed back; collar open, no tie.
  Section 4.1.
- **Pinned on him:** the gold stopper cufflinks, both wrists.
- **Check in the Hands shot:** a shirt cuff shows beyond the jacket sleeve with a cufflink on it at each
  wrist, and they read as the same object as the one under the study desk.

### Enzo Rinaldi, 64. Milan. The partner

- **Look for:** a long oval face with a high forehead, an aquiline nose and a thin mouth that rests in a
  small smile. The kindest, most reassuring face at the table. Nothing about him should hint at the truth:
  no hard eyes, no scar, no villain's brow.
- **Skin:** fair with a light August tan (`#D6B397`). Deep fine lines at the eyes and across the
  forehead, a few age spots at the temples. Close shaven, with no shadow.
- **Eyes:** grey (`#77868C`), pale and steady. Brows grey and tidy.
- **Hair:** silver (`#C9CCCF`), still full, combed straight back from the forehead with a low side
  part, barbered that week. **Clean shaven.** His tell is a smile that stays a fraction too long, and a
  moustache would hide the mouth.
- **Body:** 180 cm, spare, upright. He sits back with his legs crossed and the jacket buttoned.
- **Wardrobe:** the white dinner jacket, exact fit, buttoned; black tie. Section 4.1.
- **Pinned on him:** plain black onyx cufflinks, both wrists.
- **Check in the Hands shot:** the onyx reads as black and flat at the wrist when he lifts the lighter,
  cannot be taken for a stopper, and does not pick up gold from the lighter beside it (if it does, raise
  its roughness).
- **Check in the Close shot:** the pale eyes read as mild, not cold. He is the only fair, light-eyed
  person in the game; if that alone makes him look like the answer, darken the eyes toward hazel.

### Arturo Vale, 61. The body (not made: D23)

Seen only slumped across his desk with his face turned away (CLOSEUPS.md): the back of the head, one ear,
the jaw line, the neck, the jacket's back and collar, the hands.

- **Look for:** a broad, heavy head on a thick neck. A man who ate and drank well for thirty years.
- **Skin:** deep tan (`#C6976F`).
- **Hair:** iron grey (`#8C8E90`), thick, worn a little long over the collar, swept back.
- **Body:** 176 cm, heavy.
- **Wardrobe:** the same white jacket. Collar open under the scarf. **Two-button cuffs and a covered
  shirt front**: no cufflink or stud on him.
- **The marks (C05):** a narrow plum-dark band round the neck, mostly under the scarf, showing at its
  upper edge. Section 5.
- **Made cheaply:** the lightest face rig (joints only), medium quality (section 8). The face still needs to be a face, in case
  the player leans round.

## 4. Wardrobe from free pieces (the wish: none of it is installed, see section 9 and D53)

**The finding.** On 2026-12-20, about fifty searches of Fab's free listings by title found no dinner
jacket, suit jacket, collared dress shirt, long dress or heeled shoe in MetaHuman form. A listing under
an unexpected name could have been missed. Epic's own free MetaHuman garments are casual (T-shirts, hoodie,
sweater, jeans, shorts, boots, Oxfords, loafers, flats). So the design below leans on one pack and says
plainly what happens if that pack fails.

### 4.1 The men: one jacket, three wearers

| Piece | From | Colour | Note |
|---|---|---|---|
| Jacket over shirt | [City Sample Crowds](https://www.fab.com/listings/903037e9-e1ac-4f41-96e8-1683c6fa7ad4) (Epic, free, licensed for Unreal Engine products only) | jacket `#F1ECE0`, roughness 0.62; shirt `#F7F5F0` | The listing promises "a wardrobe of tops, bottoms, and shoes fitted to six body types", adapted from MetaHumans. From memory the tops include office jackets over shirts. **Not confirmed**: open the pack and look |
| Trousers | the same pack | `#0C0C0E`, roughness 0.7 | If it has none that pass: Epic's [Slim Jeans](https://www.fab.com/listings/c5ed3971-03fd-4cec-804c-646422881fb3) in matte black. Trousers are below every interview frame |
| Shoes | Epic's [MetaHuman Oxfords](https://www.fab.com/listings/25b79aec-45c7-4f9a-88eb-5c3220d975bd) (free, resizes with the body, colour in the Details panel) | black, roughness 0.25 | |
| Enzo's tie | whatever the jacket piece carries, in black. A [bow tie mesh](https://www.fab.com/listings/afda29db-75d3-4bee-991e-9487ca66e6c5) exists free (CC BY, credit needed, unrated) and may be pinned at the collar if it passes a 50 cm look | `#0C0C0E` | A bow tie is assumed in CLOSEUPS.md, not stated in the case |
| Nico's collar | open, no tie | | A swap to fit what is free. VOICES.md already has his cuffs pushed back |

How the pack's clothes fit, **as far as I know and not checked**: they are ordinary rigged meshes cut for
six fixed body types, so they would not resize, and whether 5.9's Creator accepts them in a wardrobe slot
is unknown. Which six types is also unknown; from memory, one height in three weights for men and for
women. If so:

- Each man's body is set to the body type his jacket was cut for and left there. **The body type wins
  over the height in section 3**: if the pack has no tall type, Enzo is the same height as Nico, which
  only helps "from a distance the two men look alike".
- **Enzo and Arturo:** the jacket cut for their own body type.
- **Nico, "a little too big":** his body is the slight type, wearing the jacket cut for the normal one.
  If jacket and shirt are one mesh this may gap at the neck; check it first.
- **Recolour:** one material instance of the jacket's material, white as above, on all three.
- **Checks before accepting the jacket:** it has lapels; a shirt cuff shows beyond the sleeve (the
  cufflinks need it); it has no metal or gold buttons (CLOSEUPS.md); the white holds under the candle.

**If the pack fails** (no lapelled jacket, it cannot be recoloured to a clean white, or it does not hold
up at 85 mm): there is no second free route to a white dinner jacket, and the jacket cannot be swapped
away because the case turns on it. That becomes a need for Jacob (section 9).

### 4.2 Lucia's gown

Tried in this order. The first that passes at 85 mm, seated, wins.

1. **A plain sleeveless dress from City Sample Crowds**, if it has one, in midnight-blue silk (`#16224F`,
   roughness 0.3). It is likely to end at the knee. That is accepted: a cocktail-length silk sheath is right
   for an island dinner in 1962, and nothing in the case depends on the hem.
2. **A bodice from a free resizable piece, with a made skirt.** Bodice:
   [Sleeveless Turtleneck](https://www.fab.com/listings/5eb49a9d-3b0a-4dc2-962a-5a0203ce6dab) (WhiteBoxx,
   fits every body), a high-necked sleeveless line that is very 1962, or the
   [Clara Bodysuit](https://www.fab.com/listings/8001aaeb-fb52-4cf0-bd3b-9f37100521f6) (QuingKhaos,
   recolourable, with roughness and specular controls). Skirt: a plain column from the waist to the ankle,
   made in the editor's Modeling Mode (a tapered cylinder, open at both ends), bound to the pelvis and thigh
   bones with the Skeletal Mesh editor's skin-weight tools, in the same silk material. It must be tried
   seated before anything else, since that is how she is seen.
3. **Last resort:** the [Customizable Mini Dress](https://www.fab.com/listings/8a2c223f-4fd2-4ca0-ba7a-e63bcda33531)
   (Mukilartz), recoloured. A mini dress is wrong for her and for the year; use it only as a stand-in.

Shoes: Epic's [MetaHuman Flats](https://www.fab.com/listings/735c8256-e1b2-4157-b411-9e53ed6f34f2) in dark
blue satin (`#10173A`). The searches found no free heel. Her shoes are below the interview frame, though the wide shot and
the `smooth_gown` gesture do show the hem.

The silk: the gown must stay blue under the 1900 K candle. If it goes black, lift the value before
lifting the saturation.

### 4.3 Hair

MetaHuman Creator should come with grooms of its own (Epic's page says the wardrobe starts with
"grooms and an outfit" installed as additional content); the probe should list them. Prefer one of those. The free Fab grooms are second choices:

| For | Free groom | Note |
|---|---|---|
| Lucia | Epic's [Updo Messy Bun](https://www.fab.com/listings/513ddbde-b618-42f5-bd8d-17e5073a637b), then Epic's [Slick Ponytail](https://www.fab.com/listings/81e087c3-fffb-4cbb-9ed9-1052bcf3f758) | Chosen by name only. A bun is the right outline for her; "messy" may be too loose for lacquered hair. A ponytail is the wrong back view for 1962 evening dress |
| Nico | [Nomad Wave Undercut](https://www.fab.com/listings/0d3d4066-49b8-4c7c-a416-a0b5c12ba7d0) (Quang Phan, UE 5.7 or later), then [Hairstyle Male 11](https://www.fab.com/listings/eb7f2500-56d2-49ed-bbf4-ce48f639b373) (Superior Content, free sample), then [CGMShortHair02](https://www.fab.com/listings/3909c0bc-b7de-447b-b25e-13d16260398e) | Chosen by name only. A wave on top is wanted; if the sides read as a modern undercut, it is out |
| Enzo, Arturo | a built-in swept-back cut first; then Male 11 or CGMShortHair02 | Silver for Enzo, iron grey for Arturo |

Optional and unrated: [Two Pearl Necklaces](https://www.fab.com/listings/654d0f31-1e0c-4604-810e-f5e17c2b38a6).
Not needed; her neck is better bare.

## 5. The small made pieces

The searches found no free pearl earring on Fab. One listing, a "vintage" earring by Dashen, is free on the
personal tier only, is unrated, and is tagged for men. A pearl is a sphere, so the earrings are made, and
so are the cufflinks, from the engine's basic shapes by `dress_characters.py`:

| Piece | Made of | Material | Pinned to |
|---|---|---|---|
| Lucia's pearl clip, each ear | one flattened ball, 12.5 mm across: a 1962 button clip, large enough to catch the lamp | `MI_Pearl` (`#EFE7DA`, roughness 0.22) | the face mesh's ear bone (`FACIAL_L_Ear`, `FACIAL_R_Ear` from memory of the face rig; to confirm), or `head` if the rig has none |
| Stopper cufflink, Nico, each wrist | a 15 mm disc, a short neck, a flattened ball on top: a perfume stopper in small | `MI_Gold`, the gold `build_study.py` gives the one by the desk | the body mesh's forearm, at the cuff (`lowerarm_twist_01_l/_r`, then `lowerarm_l/_r`; the hand only as a last resort, since a piece on the hand leaves the sleeve when the wrist bends) |
| Onyx cufflink, Enzo, each wrist | one flat 15 mm disc, no rim | `MI_Onyx` (`#0B0B0D`, roughness 0.12, not metal) | the same bones |

The offsets in `character_values.py` are placeholders, and left and right have their own rows. After the
first run, move and turn the first shape of each piece (its label ends `_0`; the stopper's other two
shapes ride on it) into place on the lobe or the cuff by hand, read its relative location and rotation in
the Details panel, and write them back into `JEWELLERY`. The pieces cast no shadow. The script only finds
people who are placed in the level as actors with a `Face` or `Body` mesh; if the game spawns them at run
time, the same pieces belong inside their Blueprint.

**The cufflink by the desk (C06)** is, in the study as built, one mesh (`SM_Study_Cufflink`) lathed to
these same three shapes, in `MI_Gold` (task M5-P10, done by the PC session). Nico's pair uses the same gold
and the same sizes, so the lost one and the pair read as one object, as reveal R5 needs.

Two more small things, owed and not scripted (task M4-P13):

- **Nico's stains:** three small decals (ink) on the right thumb, index and middle fingertips and a faint
  amber one on each hand, each attached to the last finger bone so it moves with the hand. Whether MetaHuman
  skin takes decals well is not checked; if not, the stains are painted into a copy of the hand texture.
- **The marks on Arturo's neck:** one decal, a plum band (`#4A2433`, not red), attached to the neck bone.

## 6. By hand in MetaHuman Creator, where the script falls short

`build_characters.py` now does steps 2, 6, 8 (height), 9, 10 and 11 below. This section is what to do by
hand when its report says a step was refused, and how to refine a face the script left too close to its
preset (steps 3 to 5 and 7 are not scripted). MetaHuman Creator is inside the engine. The names in bold were checked against Epic's documentation; the
others describe the control and may be labelled differently in 5.9.

1. **Open** `MHC_<Name>` (made by `build_characters.py`, or Content Browser, Add, MetaHuman, MetaHuman
   Character).
2. **Start from presets, blended.** Pick three presets against the "look for" line: one for the bones,
   one for the age, one for the skin. Blend toward each by region until none of the three can be
   recognised. Names to try first, from memory of the Creator's long-standing set and **not checked in
   5.9**: Lucia: Vivian, Irene, Valerie. Nico: Emanuel, Ettore, Vincent. Enzo: Oskar, Wallace, Cooper.
   Arturo: Hudson, Bryan. Trust the line over the name.
3. **Head.** Sculpt only what the "look for" line names: Lucia's cheekbones and mouth, Nico's nose and
   eye sockets, Enzo's forehead, nose and the resting corners of the mouth, Arturo's neck and jaw.
4. **Skin.** Tone to the hex given. Choose the skin texture by age first. Lucia and Enzo: the older
   textures with the lines kept. Nico: a young texture with more redness round the eyes. Freckles off for
   all; a few age spots for Enzo if the control exists.
5. **Eyes.** Iris colour to the hex given. Nico: a little more redness in the whites.
6. **Materials, Makeup.** Lucia only; `build_characters.py` writes the colours and the styles (section 7).
   **Foundation**: Apply Foundation on, Intensity about 0.55, matte. **Eyes**: the style nearest a short
   wing; Primary Color taupe `#6B5A50`, Secondary Color `#17110E`. **Blush**: `#B07A68`, low. **Lips**:
   a full classic style, Color `#B0182C`, satin. The men: Apply Foundation off.
7. **Teeth & Eyelash Controls.** Lucia: long lashes. Nico: teeth a little uneven. Enzo: even, not white.
8. **Body.** Set the body type from the table below and do not sculpt it further if the person wears the
   City Sample pieces, which do not resize.
9. **Hair & Clothing.** Drag each chosen item into its slot, then **Wear** (double-click). Hair colour
   from section 3. Clothing colours in the item's Details panel. To make a folder of garments show for
   every character: Project Settings, **MetaHuman Character**, **Wardrobe**, add the folder with its
   **Slot Name** and **Class to Filter**.
10. **Textures and rig.** Download the texture sources and run the auto-rig. Both need the editor signed
    in to MetaHuman. Suspects: joints and blend shapes. Arturo: joints only.
11. **Assemble** with the **UE Optimized** pipeline, to `/Game/Nocturne/Characters/Built/<Name>`.
12. **Look at them where they will be seen**: on their interview mark, through `Cam_<Name>_Close`
    (docs/CAMERA.md), under that place's lamp. Judge nothing in the Creator's own light.

| | Height | Body type to set | Quality | Face rig |
|---|---|---|---|---|
| Lucia | 166 cm | `f_med_nrw`, then fuller at bust and hip if her dress resizes | High | joints and blend shapes |
| Nico | 174 cm | `m_med_unw` | High | joints and blend shapes |
| Enzo | 180 cm | `m_tal_nrw`, else `m_med_nrw` | High | joints and blend shapes |
| Arturo | 176 cm | `m_med_ovw` | Medium | joints only |

The body codes come from a 2023 list of the Creator's body types and are a guide for the eye only: the
script sets the height and a few measurements (`BODY` in `character_values.py`), and no fixed-size
garment is installed that would override them.

The interview cameras in `tools/unreal/camera_values.py` were set for seated places (eyes at 118 and 120
cm for Lucia and Enzo) that are not in use: under D53 all three stand and the game uses `BP_Suspect`'s own
camera, which looks at about 160 cm. `place_characters.py` reports each head's height above the floor;
if a face is cut off, move that camera, not the person's height.

## 7. What the scripts call

From Epic's Python reference for the 5.9 classes, read 2026-12-20 (links under Sources). The first pass
guessed these names from the scripting guide; the differences found are marked **was wrong**.

| Step | Calls | Notes |
|---|---|---|
| Open for editing | `MetaHumanCharacterEditorSubsystem.try_add_object_to_edit(ch)`, `remove_object_to_edit(ch)` | Needed before any change, any read of the face model, and the build |
| Base | `EditorAssetLibrary.duplicate_asset(preset, MHC_<Name>)` | Presets are `MetaHumanCharacter` assets outside `/Game/Nocturne/Characters`. Not on Epic's page: the page has no call that picks a preset, so a copy is the route |
| Face (off) | `get_face_model_coefficients(ch)`, `set_face_model_coefficients(ch, numbers)`, `commit_face_state(ch)`, `remove_face_rig(ch)` | The blend is arithmetic on the face model's numbers: base + share x (other - base), plus a seeded variation. **Crashed the 5.9 editor on the PC** (2026-12-20, in MetaHumanCoreTechLib, "Deserialize from vector failed. invalid offset or size: 68 0"); the cause is not known (the numbers may not be a vector this call accepts back). Runs only when `STEPS` names `face` |
| Body | `get_body_constraints(ch)`, set `target_measurement` and `is_active`, `set_body_constraints(ch, list)`, `commit_body_state(ch)` | `name`, `min_measurement`, `max_measurement` are read-only. The measurement names are not listed by Epic: the report gives them |
| Make-up | read `ch.makeup_settings`, change, `commit_makeup_settings(ch, struct)` | Members: `foundation` (`apply_foundation`, `color`, `concealer`, `intensity`, `preset_index`, `roughness`), `eyes` (`type`, `primary_color`, `secondary_color`, `roughness`, `opacity`, `metalness`), `blush` (`type`, `color`, `intensity`, `roughness`), `lips` (`type`, `color`, `roughness`, `opacity`, `metalness`). **Was wrong:** no style was set; `type` is the style (`MetaHumanCharacterLipsMakeupType`: NONE, NATURAL, HOLLYWOOD, CUPID; `...EyeMakeupType`: THIN_LINER, SOFT_SMOKEY, FULL_THIN_LINER, CAT_EYE, PANDA_SMUDGE, DRAMATIC_SMUDGE, DOUBLE_MOD, CLASSIC_BAR; `...BlushMakeupType`: ANGLED, APPLE, LOW_SWEEP, HIGH_CURVE) |
| Skin, eyes, teeth, lashes | `commit_skin_settings`, `commit_eyes_settings`, `commit_head_model_settings` | Not used: the base preset supplies them. `skin_settings` and `head_model_settings` are read-only on the asset (**was wrong** to write them as properties). Skin tone is `skin.u`, `skin.v` and `skin.face_texture_index`, with no documented meaning, so a hex cannot be turned into them; to try, add the table under the person's `scripted` |
| Hair, clothes | `ch.internal_collection` (a `MetaHumanCollection`): `get_slot_names()`, `get_item_keys_for_wardrobe_item(item)`, `try_add_item_from_wardrobe_item(slot, item)`, `get_item_slot_name(key)`; its `default_instance` (a `MetaHumanInstance`): `set_single_slot_selection(slot, key)` | A selection with an empty `MetaHumanPaletteItemKey` clears a slot (how beards go). Slot names differ between Epic's pages ("Hair", "Outfits", "Top Garment"), so they are matched by words |
| Colours | `assemble_for_preview(ch)`, then `get_instance_parameters(MetaHumanPaletteItemPath(item_key=key))` for each worn item's key (Epic's examples), and `default_instance.get_instance_parameter_item_paths()` for anything else (empty on the PC before a build); each parameter: `name`, `get_color/float/bool()`, `set_color/float/bool(v)` | Parameters exist only after the preview assembly. Their names are not documented: the report lists them |
| Textures | `request_texture_sources(ch, MetaHumanCharacterTextureRequestParams)` with `blocking = True` | Epic's service |
| Rig | `request_auto_rigging(ch, MetaHumanCharacterAutoRiggingRequestParams)` with `rig_type`, `blocking = True` | Epic's page spells the enum `JOINTS_AND_BLENDSHAPES`; the PC's run accepted `JOINTS_AND_BLEND_SHAPES`. Both are tried |
| Build | `can_build_meta_human(ch, True)`, `build_meta_human(ch, MetaHumanCharacterEditorBuildParameters)` with `pipeline_type = MetaHumanDefaultPipelineType.OPTIMIZED`, `pipeline_quality`, `absolute_build_path`, `name_override` | Other members: `common_folder_path`, `animation_system_name`, `enable_wardrobe_item_validation`. `absolute_build_path` is a content path (Epic's example) |

**Checked against the examples Epic ships** (`Engine/Plugins/MetaHuman/MetaHumanCharacter/Content/Python/examples/`,
19 files, read from the PC's copy on 2026-12-20). Confirmed: wardrobe edits go on `internal_collection`
(`example_add_grooms.py`, `example_add_clothing.py`); the slots are named `Hair` and `Outfits`; the
garment is `/MetaHumanCharacter/Optional/Clothing/WI_DefaultGarment` and one of its colours is called
`PrimaryColorShirt`; a groom's is `Melanin`; parameters appear only after `assemble_for_preview`; the
build path is a content path (`example_assembly.py` uses `/Game/MetaHumans`); `blocking = True` is
"required for running in batch" for textures and rig; body measurements are named as the Creator's
panel names them (`example_sculpt_body.py`: "height", "upper_arm_length"). Different from this script,
both accepted by the reference: Epic's examples select with `try_add_slot_selection` (the script uses
`set_single_slot_selection` and falls back to it), and write make-up straight onto the asset (the script
commits it and falls back to that). **Not in any example:** copying a preset, the face model's numbers,
clearing a slot. Those rest on the reference alone.

A forum report describes editor memory growing by several gigabytes per scripted build in 5.8.4. Build
one person per editor session until that is known to be fixed in 5.9.

**Into the level** (`place_characters.py`): the figure is the Blueprint the build writes; it is attached to
the placed `BP_Suspect`, its collision is off, and its `Body` mesh plays `A_Suspect_Idle`. That idle is
found or made once, in this order: an idle among the animations the Creator ships for its own skeleton
(`/MetaHumanCharacter/Optional/Animation/TemplateAnimations`, 32 files on the PC, names not seen); the
mannequin's `MM_Idle` carried over by `IKRetargetBatchOperation.duplicate_and_retarget` with a retargeter
the Creator ships (`/MetaHumanCharacter/Animation/Retargeting`), then with none given (the engine makes
one); last, the MetaHuman skeleton is given the mannequin's as a compatible skeleton and plays `MM_Idle`
itself. None is **confirmed in 5.9**; the report says which was used, and what to do by hand if none.

## 8. Cost

`docs/PERF_BUDGET.md` allows one MetaHuman at full detail in an interview, with the other two at lower
detail across the room, and names hair as the likely cost. So: High quality for the three, Medium for
Arturo; prefer the Creator's own grooms; give Arturo the cheapest hair that holds from two metres. None of
this is measured.

## 9. Needed from Jacob, and calls for the director

**Jacob:** one yes is needed (asked 2026-12-20): the skin textures and the face rig come from Epic's
MetaHuman service, free, under the sign-in he already made (section 1, step 6). Without it the build
refuses and section 10 applies. Done already: the Creator's Core Data and the MetaHuman sign-in.

1. **Only if he wants the lapelled white dinner jacket and a real gown**, and only on his word, since it
   means adding Fab items and a large download: City Sample Crowds (free, Epic, contents not confirmed),
   MetaHuman Oxfords and Flats (free), the two Epic grooms (free). Until then the three wear what the
   Creator has.
2. **Optional, only if the free jacket or gown fails at 85 mm**, and only if he chooses to: paid pieces exist. Seen
   by title and price only, none of them looked at: "Men Dinner Jacket - Metahuman Tuxedo Clothes" (Cindy,
   12.99 USD, unrated), which would dress all three men; "Satin Cowl Neck Midi Dress" (GUS Studio, 13.99
   USD, unrated); "Mermaid Gown Dress" (2AwesomeWork, 34.99 USD, unrated).

**Director's calls, second pass (D53, 2026-12-20)**, made so the three can be finished without waiting:

1. Each person starts as a copy of an Epic preset and is moved away from it by the script. A finished
   Epic face that is a little too near its preset beats a mannequin. (Since the first PC run the moving
   is switched off, because it crashed the editor: until it is safe, or done by hand in the Creator
   (section 6), the three are Vivian, Lorenzo and Walter as Epic made them, told apart by body, make-up,
   hair and clothes. STYLE.md's "no preset as it comes" is knowingly not met.)
2. They wear what MetaHuman Creator has installed, which on this PC is one garment, recoloured: the men in
   the one white above and black below; Lucia in midnight blue from neck to ankle, which reads as the
   evening trouser suit Capri wore in 1962, with dark blue shoes. The words in the case still say "white
   jacket" and "gown"; the white and the blue carry them. The jacket and gown of section 4 stay the wish,
   not a condition.
3. Hair is the nearest installed groom to the year. For Lucia, bare ears outrank the exact style.
4. Arturo is not made: he is under the sheet (D23).
5. High quality for all three; Medium for whoever is across the room if the budget fails.
6. They stand, on the mannequin's idle, until a seated idle exists.

**Director's calls, first pass.** All six were accepted on 2026-12-20 and are recorded as D33 in `docs/DECISIONS.md`.
The six calls:

1. Lucia's gown may end at the knee if that is what the free dress gives. Her fixed answer in CASE.md is
   "a midnight-blue silk Fontana gown".
2. Nico wears his collar open with no tie.
3. Enzo is clean shaven.
4. Arturo has two-button cuffs and no studs.
5. Lucia's lipstick is `#B0182C`, and the lip print on the study glass (C07) uses the same value.
6. Lucia's hair is up, so the earrings and her hand at them are always in view.

**Licences.** City Sample Crowds is "UE-Only Content". The bow tie is CC BY and needs a line in
`docs/CREDITS.md` if used. Every Fab listing read here carries a flag named `isAiForbidden`. I take it to be Fab's
"NoAI" tag, which concerns feeding an asset to a generative AI program, not placing it in a game. That is
my reading, not Fab's wording: Jacob should read the tag's terms before relying on it, and in any case
nobody should feed these meshes or textures to a generator.

## 10. If Jacob says no to the texture download

The build refuses without Epic's texture sources. Three ways round it are worth one run each before
anything is designed around them; `tools/unreal/try_local_build.py` (with `ONLY='Lucia'`) tries all three on
a copy of the person, touches nothing the game uses, and reports what each answered:

| Trial | What it is | If it works |
|---|---|---|
| Unbaked | The build with material baking switched off ("unbaked assembly" on Epic's pages): the figure keeps the Creator's live skin, made from the textures this PC synthesises itself at 1024 | The finished figure, with hair and clothes. Epic warns the unbaked skin "has significant runtime GPU cost": measure the frame before accepting (section 1, step 7) |
| Override | The build with the skin's material overrides on; Epic's page says custom override materials are applied as they are and baking does not run | As above, if the skin looks right |
| Geometry | No build: head and body exported as bare skeletal meshes (`export_geometry`, which the reference says needs only an open character) | Bare, bald bodies. Skin materials from the PC's own face textures, hair and clothes would all have to be made by the studio: days of work with an uncertain result |

**Tried on the PC, 2026-12-20:** the build pipeline offers no switch for baking, so the unbaked trial
could not be asked for; the override build answered not ready; the geometry export works (Body, FullBody
and Head under `Characters/Trial/Geometry`). So the first two do not get past the "missing textures"
check, and only bare meshes can be had without the download. The
face rig is a second call to the same service; without it the face has no blend shapes, so lip sync
would be jaw and joints only. That is also Jacob's yes or no.

None worked: there is no finished human face on this engine without the download, and the question goes
back to Jacob with that said plainly. The fallback then is not a MetaHuman at all: the mannequins dressed
by the studio's own made pieces (a white jacket shell, a gown, hair shapes) and a half mask for each
guest, since Arturo's party is a game of masks already. That changes how the three are seen in every
interview, so it is a proposal for Jacob and is not built.

## 12. Faces, hair and skin chosen from the PC's sheets (2026-12-21)

From `presets_sheet.png` and `hair_sheet.png` in project files, the first time any of these was seen:

- **Lucia: Vivian**, hair **M_BobStraight** (a dark bob, no fringe). Grace and Sook-ja are seventy; Jelena
  and Celeste are girls. Her youth in the first pictures was the fringed top-knot (S_Updo) as much as
  the face.
- **Nico: Mateo**, hair **S_Clean** (short, side parting). Lorenzo, built first, is a man of about
  fifty-five. `FACE` now names Mateo first; the script will not replace the built Nico by itself: rename or
  delete `MHC_Nico` by hand, then base, textures, rig, build (the same Epic service Jacob agreed to).
  Mateo's long hair and beard go with the hair step.
- **Enzo: Walter**, as built.
- **Skin age: there is no such control.** Epic's Python reference and `example_modify_skin.py` offer the
  skin's colour (`u`, `v`), `roughness`, freckles, accents and two numbers, `face_texture_index` and
  `body_texture_index`, that pick which of Epic's scanned skins supplies pores and lines; nothing says
  which number is old. `STEPS=('skin',)` (never in a plain run) reports every preset's numbers under
  `skin_of_presets` and gives a person the face texture of the preset named in `SKIN[<Name>]['like']`:
  Lucia borrows Etta's, the one preset in her forties. Look at her in the Creator before paying for it:
  the downloaded textures were for the old skin, so `REQUEST_TEXTURES` and `BUILD` must follow. If Etta's
  lines do not suit Vivian's colour, set `like` to another name from the sheet or to `None`.

## 11. Evening clothes made on the PC (D54)

**Why.** The three were built on 2026-12-20 and stand in the parlor, but the only garment the Creator has
is a T-shirt and shorts, and they are barefoot. Nothing on the PC or in the engine is evening dress
(`asset_listing.txt`: no outfit, wardrobe or cloth asset beyond the default garment), and nothing may be
downloaded or bought. Framing the interviews above the waist would hide it there, but the player walks the
room and sees all three full length, so the clothes are made.

**How.** `tools/unreal/tailor_characters.py` cuts each piece from a copy of the person's own body mesh and
stands it off the skin by one or two centimetres, with Geometry Script (ships with the engine; the prop
scripts already use it). A piece keeps the body's skin weights, so it fits and bends with its wearer. The
men: dress shirt with a collar band, black trousers, a white dinner jacket open in a V over the shirt,
black shoes. Lucia: evening pyjamas, the Roman fashion of 1960 to 1962: a hip-length tunic with sleeves
to above the elbow over wide palazzo trousers, and slippers, all midnight blue. Outlines and distances
are `OUTFIT` in `character_values.py`; cloth colours are `CLOTHS`.

**What it is not.** It is cloth-shaped skin: no lapels, buttons, pockets, creases or bow tie, and a sleeve
is as tight as the offset allows. It reads as dress across a lamplit room and in a head-and-shoulders
interview; it will not survive a close-up of a cuff. **Nothing here has run in Unreal.** The cutting is
proven on a toy body in the tests only.

**Steps** (parlor open, the three placed by step 8, the editor not in play):

0. **Build the person bare first.** The first try (2026-12-21) made nothing: Nico's built body had 23,780
   points and none on the torso, hips or neck, because a build removes the skin its garment covers. So
   everyone named in `TAILORED` (all three) is built with no garment: `character_values.py +
   build_characters.py` with `ONLY='Nico'; STEPS=('clothes',)` (the report's `clothes.Nico.emptied` must
   name the outfit slot), then `ONLY='Nico'; BUILD=True`, then `recolour_built.py`, then
   `place_characters.py`. The textures and rig are kept; nothing is downloaded again. If the bare build
   still has holes, or is refused without a garment, say so: the tailor's own message names a holed body.
   **Second cut (2026-12-21).** The first pieces on Nico stood 10 to 15 cm off him, tore at the thighs,
   knees and elbow and had ragged hems (project files `nico_tailor_front.png`). Cause, as far as can be
   told from the pictures: each piece was a new mesh on the shared MetaHuman skeleton, whose bones are an
   average person's, not Nico's. Now a piece is a copy of the body's own mesh asset with the geometry
   replaced (the report's `how` must say "a copy of the body mesh"); hems and cuffs are drawn to a level
   line; the cloth sits closer (shirt 0.4, trousers 0.7, jacket 1.3 cm); the report's `check` counts body
   points left bare and cloth points inside the body before any pose (both should be empty), and a piece
   more than 10 cm larger than the body is a warning. The bare clothes step now runs the hair step too.
   The first cut's meshes are deleted and made again by the script.
   **Third cut (2026-12-21).** The second cut sat on him properly (no bloat, no holes, shoes and hair
   right) but read as a leotard: a scoop neck from shoulder to shoulder, shirt and jacket one skin-tight
   white, a ragged hip hem with a notch at the fork (`nico_t2_*.png`). Changed: (a) the trunk of a top now
   **hangs**: at each height it takes the taut outline round the body, so it bridges the chest, the back
   and both thighs, shows no muscle, and the skirt of a jacket is one cloth with no notch; (b) points high
   on the trunk are trunk whatever bone moves them (`body.<Name>.points_taken_for_trunk`), and the shirt
   runs to the top of the body mesh as a collar band, the jacket ending 3.5 cm lower; (c) the jacket front
   is an open V cut by angle with a clean edge, standing 1.7 cm off against the shirt's 0.4; (d) a narrow
   black tie hangs in the V; (e) the jacket is ivory, the shirt white. There are still no lapels: a lapel
   is a fold, and nothing here can fold. **Please send `body.Nico.bones_seen` once**: which bone holds the
   collar is still a guess.
   **Fourth cut (2026-12-21).** The third cut still showed his collarbones bare from shoulder to shoulder
   (`nico_t3_*.png`), with `points_taken_for_trunk` 0. Cause as read from the pictures and the bone list:
   **a MetaHuman body mesh has no skin there at all.** It ends open at the top in a wide scoop; the neck
   and the upper chest belong to the head's mesh, so there was nothing to cut cloth from. Changed: (a) the
   script finds the edge of that opening (`body.<Name>.neck_opening_edges`, some dozens to a few hundred)
   and **builds new cloth** from it over the shoulders in to a ring round the neck (the bone `neck_01`,
   `body.<Name>.neck_bone_at`), each new point moving with the body point it grew from; the shirt's ends in
   a collar band 3.5 cm high, the jacket's lies lower and wider and stays open in front, the tie's is a
   strip up to the collar (`shoulder_and_collar_points` per piece); (b) the jacket no longer follows the
   waist: below the chest it falls from its widest line (`drop`), stands 1.9 cm off, its V is wider (30
   degrees a side from the button), and a sixth piece, `Lapel`, is a darker satin band along each edge of
   the V; (c) the jacket is a deeper ivory so it parts from the shirt in lamp light. If the report warns
   "the shoulders and collar could not be added", the piece is made as before and the line above it in
   `warnings` is the engine's reason: send it. Likely corrections in `MEN_OUTFIT`: collar too wide or
   too tight on the neck: `collar.radius` (shirt 6.6, jacket 8.6 cm); band too high: `collar.height`;
   throat too high or low: `collar.drop`; new cloth dark or see-through from one side: say so (it faces
   the wrong way).
   **Fifth cut (2026-12-21).** The fourth closed the neck and read right from across the room
   (`nico_t4_*.png`; 92 edges round the opening, neck bone at 146.4). Its five faults and what changed:
   (1) the added shoulders were pale and flat: added triangles carry no normals, so every point of a
   piece with added cloth now gets one normal before they are worked out; and the jacket's shoulders are
   laid above the shirt's by their own thickness, so the shirt cannot show through. (2) and (3) skin at
   the throat and a notch behind the collar: the added cloth was laid by rule, blind to the skin. The
   script now **reads the head's mesh** (the `Face` part holds the neck, collarbones and upper chest;
   `body.<Name>.head_points_near_the_neck`, some thousands, and `head_lowest_cm`, which should be near
   the shoulder height) and lays six rows of cloth over it: no row lies lower than the skin under it,
   and the ring and band are as wide as the neck plus ease. If the head is not read a warning says so
   and the rule is used. (4) the lapels are a point at the button and widen to the collar, their edges
   drawn onto a line from further out, and only a touch deeper than the jacket. (5) the hem of a top
   draws points from 3 cm below onto the hem line (thigh points lie further apart than 1.5 cm).
   **Sixth cut (2026-12-21).** The fifth read the head mesh on all three (8 to 10 thousand points) and in
   the room both men read as white dinner jackets (`t5_*.png`). But cloth laid "no lower than the skin
   under it" climbed the throat, which is a wall and not ground: a funnel to Nico's chin, a spike on Enzo,
   a cone over Lucia's mouth. Now the skin under a point counts for at most 2 cm above the lowest skin
   there, no ring stands above the nape (`neck_01` + 0.5 cm, plus the cloth's thickness) and no row more
   than 1.5 cm above that; the band is 3 cm. Each row is smoothed round the neck (Enzo's shoulders were
   angular plates) and the shoulders swell less. **The lapel piece is gone**: twice it read as tan braces;
   old `<Name>_Clothes_Lapel` actors are removed by the run. Lucia's tunic and trousers are a matt crepe
   (`MidnightCrepe`, a new material: the old one read as black leather), and hung cloth is no longer
   stepped between directions (her tunic read as quilted, Enzo's jacket lumpy). Run with `REMAKE=True`.
   **Polish after the sixth cut (2026-12-21).** The sixth was accepted and packaged (`t6_*.png`: no skin
   gaps, no cone). Changed in `character_values.py` only, plus one line of the collar: Lucia's tunic and
   trousers are a lifted blue (`TUNIC_BLUE` #2B4396, cloth `TunicBlue`, a new material; #16224F on matt
   cloth read black under the lamps); cloth stands further off the body (jacket 2.6, trousers 1.2, tunic
   1.7 cm) because everything read skin-tight; the jacket's neck ring is closer to the shirt collar (7.4)
   and never stands more than 1.5 cm above the nape, for the two dark dashes at Nico's shoulder points
   (a guess: they look like a shadowed gap between jacket and collar). **Not done:** buttons (an ivory
   button on an ivory jacket would not be seen from where the player stands, and a misplaced one would);
   the faint panel edge on Nico's left chest (hung cloth is flat between the chest and the shoulder).
   PC steps: `character_values.py + tailor_characters.py` with `REMAKE=True` for each of the three, then
   `dress_characters.py`; look at Lucia under the floor lamp and at Nico's collar from the front.
   **Second polish (2026-12-21).** Seen (`t7_*.png`): Lucia blue and clean, Nico's dashes gone; but the
   jacket read as a long smock with no front opening, and the tie as a short wavy strip. **Found: the V
   had never been open below the chest.** The body has a line of points down its middle and triangles
   across it; where the V was narrower than the trim those points were kept and drawn to an edge, and
   the triangles closed the front. Points on the middle line now always go above the button. The V is 34
   degrees a side. The jacket's hem is 7 cm below the hip joint (was 15: mid-thigh), the shirt's 4. The
   tie is a straight strip 4.8 cm wide measured in cm, not by angle, standing 1.3 cm off, down to the
   waistband. Enzo's two dark stripes beside the tie are not explained; the straight tie and the open
   front change everything there, so look again. `dress_characters.py` needs `villa_kit.py` prepended
   as well (it calls `open_level`): `villa_kit.py + character_values.py + dress_characters.py`.
   **Third polish, at interview distance (2026-12-21).** Seen in the interviews
   (`t11_interviews_grid.png`, `t11_iv_enzo.png`, `t11_iv_lucia_talking.png`): the men's jackets lumpy,
   jacket and shirt one white so the V did not read, the shirt's collar band notched like a battlement,
   Lucia a dark mass. Changed: (a) pieces with `smooth` are **ironed** (`relax`): each point moves toward
   the middle of its neighbours 10 to 12 times, edges of the piece held, never closer to the skin than
   70% of the cloth's thickness; jacket, lapel and tunic ask for it. (b) The V is 40 degrees a side and
   the **lapel is back** as a darker satin band (`LapelTrim`, 13 degrees wide at the collar, a point at
   the button): with the front truly open it is what parts jacket from shirt. If it reads as braces
   again, take the `Lapel` line out of `MEN_OUTFIT` and say so. (c) The top of a collar band is a level
   line. (d) Lucia: lighter blue with the sheen of heavy silk (`TunicSatin`, #3655AE, roughness 0.5),
   and the tunic comes in more at the waist (`drop` 0.45). PC steps: `character_values.py +
   tailor_characters.py` with `REMAKE=True` for all three, then `villa_kit.py + character_values.py +
   dress_characters.py`; look at each in the interview shot.
   **Last try at a dinner jacket (2026-12-21).** Seen (`t13_men_with_lapel.png`, `t14_men_no_lapel.png`):
   no sinking or pinching, Lucia reads as a blue tunic; the lapel band was ragged tan braces a third time,
   and without it the men wear a plain white top with a tie and a lumpy ring of cloth round the neck.
   A band of cloth can only be as clean as the body's mesh, so **the lapel piece is gone for good and the
   lapel is painted into the jacket's material**: `painted()` makes one material per man
   (`M_Cloth_JacketWhite_<Name>_L<number>`) that darkens a satin band beside the V, a point at the button
   widening to 6.5 cm at the shoulder, drawn by where each point of the jacket was cut (the engine's
   "pre-skinned position", carried through a vertex interpolator), so its edge is a straight clean line
   and it moves with the cloth. The numbers are measured on the jacket as cut (`made.<Name>.Jacket.lapel`)
   and the jacket's mesh is noted with the material (`worn.<Name>.Jacket` says "lapel painted in").
   The cloth round the neck is smoothed three times over, round the neck and from shoulder to neck.
   PC steps: delete the hidden `*_Clothes_Lapel` actors (the run does it); `character_values.py +
   tailor_characters.py` with `REMAKE=True` for Nico and Enzo; then `villa_kit.py + character_values.py +
   dress_characters.py`. Open the new material once: **if it shows a compile error** (a grey chequered
   jacket), send the error text; to go back to the plain jacket remove the `paint` entry from the Jacket
   line in `MEN_OUTFIT` and run again. **If this does not read as a jacket either, stop here**: the men
   are clothed, and a real dinner jacket needs a made garment (the paid ones in section 4, Jacob's call).
1. `character_values.py + tailor_characters.py` with `ONLY='Nico'` first. If the report says Geometry
   Script is not loaded: Edit, Plugins, tick "Geometry Script", restart (it is part of the engine, not a
   download).
2. Read the report. `body.Nico.parts` must show points in every part (thigh, shin, foot, upperarm,
   forearm, torso, pelvis, neck); `body.Nico.cm` are the heights it measured (ankle near 8, knee near
   48, hip near 90, shoulder near 140 for a man of 174 cm): if they are far off, the bones were not
   told apart and `PARTS` needs a word from `body.Nico.bones_seen`. Torso and pelvis should hold
   thousands of points: a few hundred means the build removed the skin under the T-shirt, and the shirt
   and trousers will have holes (say so; the clothes must then be cut from the Creator's exported body,
   `Characters/Trial/Geometry`). `made` lists a mesh per piece, `worn` says
   how each follows the body, `hidden` names the Creator's garment parts it hid, `components` lists every
   part of the figure (put a word of the T-shirt's part in `GARMENT_WORDS` if it was not hidden).
3. Look at him from the front, the side and behind, and in his interview. Likely corrections, all in
   `OUTFIT`, then run again (it replaces): skin or T-shirt showing through a piece: raise its `off` by
   0.3; jacket front open too wide or too low: `open.width`, `open.button`; hem or cuff in the wrong
   place: `hem`, `sleeve`, `ankle`; pieces inside out or pushed into the body: say so, the direction test
   failed. If a piece looks faceted or torn at a seam, that is the body's seam: note where.
4. Press play and watch for ten seconds: the clothes must move with the body's idle and not lag or
   stand still. Then **save, restart the editor, reopen the parlor and play again**: whether the clothes
   still follow after a reload is the one thing the script cannot promise (it asks for it two ways). If
   they stand still or drift after the restart, report that; the fix is one node in the figure's
   Blueprint and is not written yet.
5. `ONLY='Enzo'`, then `ONLY='Lucia'`. For Lucia check that the trouser legs do not run into each other
   at the hem (`flare`), and that the tunic clears the hip. For all three look between the legs from the
   front: the skirt of a jacket or tunic must not pass through itself there.
   A run that cannot finish a person takes their made pieces off and shows the Creator's garment again.
6. Then jewellery (step 9): the cufflinks now have a cuff to sit on.

`UNDO=True` takes the made clothes off and shows the Creator's garment again. `REMAKE=False` dresses the
figures from the meshes already made without cutting them again. After any `place_characters.py`, run the
tailor again, then the jewellery.

**Acceptance, added to section 1's table:**

| Check | How |
|---|---|
| No T-shirt, shorts, bare leg or bare foot on any of the three, from any side | by eye, walking round each |
| Each man reads as white jacket over black trousers, shirt showing at the chest; Lucia as one midnight-blue figure | by eye from the doorway |
| Clothes move with the body in play, before and after an editor restart | by eye |
| No red anywhere on the clothes; hands, neck and head uncovered | by eye |
| A picture of each in the interview and one full length, in play | `tests/m5_screens.py` or `capture_pie.py` |
| Frame time and video memory still inside `docs/PERF_BUDGET.md` with all three dressed (eleven more skinned meshes) | `tests/perf_rooms.py` |

**If it does not hold up on the PC** (the meshes come without skin weights, or the result looks wrong in a
way `OUTFIT` cannot mend): the fallback, not built, is to keep the Creator's garment recoloured and stage
round it: the men seated at the card table, Lucia on her bench, cameras above the waist. That needs the
seated pose of `docs/ANIMATION.md`, which is also unproven.

## Sources

- [MetaHuman Creator Python scripting in Unreal Engine](https://dev.epicgames.com/documentation/metahuman/metahuman-creator-python-scripting-in-unreal-engine) (Epic)
- Epic's Python reference, one page per class: [MetaHumanCharacterEditorSubsystem](https://dev.epicgames.com/documentation/en-us/unreal-engine/python-api/class/MetaHumanCharacterEditorSubsystem), [MetaHumanCharacter](https://dev.epicgames.com/documentation/en-us/unreal-engine/python-api/class/MetaHumanCharacter), [MetaHumanCharacterPalette](https://dev.epicgames.com/documentation/en-us/unreal-engine/python-api/class/MetaHumanCharacterPalette), [MetaHumanInstance](https://dev.epicgames.com/documentation/en-us/unreal-engine/python-api/class/MetaHumanInstance), [MetaHumanCharacterInstanceParameter](https://dev.epicgames.com/documentation/en-us/unreal-engine/python-api/class/MetaHumanCharacterInstanceParameter), [MetaHumanCharacterEditorBuildParameters](https://dev.epicgames.com/documentation/en-us/unreal-engine/python-api/class/MetaHumanCharacterEditorBuildParameters), [MetaHumanCharacterMakeupSettings](https://dev.epicgames.com/documentation/en-us/unreal-engine/python-api/class/MetaHumanCharacterMakeupSettings)
- [Hair and Clothing Tools](https://dev.epicgames.com/documentation/metahuman/hair-and-clothing-tools) (Epic)
- [Makeup Material Tools](https://dev.epicgames.com/documentation/metahuman/makeup-material-tools) (Epic)
- [List of MetaHuman body types and presets](https://virtualfilmer.com/list-of-metahuman-body-types-presets/) (the body type codes; dated 2023)
- [Forum report on memory growth in scripted builds](https://forums.unrealengine.com/t/5-8-4-metahuman-creator-editor-memory-grows-by-5-18-gb-per-scripted-build-and-is-never-released/2848954)
- Fab listings as linked, read 2026-12-20. Search method: `docs/FAB_SHORTLIST.md`.
