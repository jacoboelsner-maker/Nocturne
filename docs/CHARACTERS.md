# CHARACTERS.md — the look of the four people

**SPOILERS** (the cufflinks). How Lucia, Nico, Enzo and Arturo's body should look as MetaHumans, what they
wear, and how the session with the editor makes them. Drawn from `docs/CASE.md`, `docs/VOICES.md`,
`docs/STYLE.md` section 6 and `docs/CLOSEUPS.md`. The same facts as data: `tools/unreal/character_values.py`.

**What is proven: nothing in Unreal.** No MetaHuman has been made from this. The Fab listings were read on
2026-12-20 through Fab's own search, from their titles and descriptions only: I did not see a single
preview image, so every "should suit" below is a guess to be checked by eye. The scripts are proven only by
a dry run against a stand-in (`tests/characters/test_characters.py`, 15 checks). The Python property names
come from Epic's documentation page, not from a run.

## 1. How to run

1. Jacob's two one-time steps come first (section 9): MetaHuman Creator's Core Data, and signing the
   editor in to MetaHuman.
2. `tools/unreal/probe_metahuman.py`, alone. It changes nothing and writes `Saved/metahuman_probe.json`:
   the MetaHuman classes and member names Python can see, and the MetaHuman assets it can find (its list
   of asset classes is itself a guess). Read section 7 with it.
3. `character_values.py` + `build_characters.py`. Tries to make `/Game/Nocturne/Characters/<Name>/MHC_<Name>`
   for the four and to write the make-up. Read its `missed` list and correct the names in the values file.
4. By hand in MetaHuman Creator, per person: sections 3 and 6.
5. Wardrobe: section 4.
6. `villa_kit.py` + `character_values.py` + `dress_characters.py`, once the three are in the level:
   earrings and cufflinks (section 5).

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

### Arturo Vale, 61. The body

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

## 4. Wardrobe from free pieces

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

**The cufflink by the desk (C06)** is, in the study as built, one lathed mesh (`SM_Study_Cufflink`: base,
neck, faceted stopper) in `MI_Gold`. Nico's pair now uses the same gold but is still made of three plain
shapes, so the two match in colour and outline, not exactly. Pinning the study's own mesh on his cuffs
would make them identical, which reveal R5 deserves: task M5-P10.

Two more small things, owed and not scripted (task M4-P13):

- **Nico's stains:** three small decals (ink) on the right thumb, index and middle fingertips and a faint
  amber one on each hand, each attached to the last finger bone so it moves with the hand. Whether MetaHuman
  skin takes decals well is not checked; if not, the stains are painted into a copy of the hand texture.
- **The marks on Arturo's neck:** one decal, a plum band (`#4A2433`, not red), attached to the neck bone.

## 6. Step by step in MetaHuman Creator

MetaHuman Creator is inside the engine. The names in bold were checked against Epic's documentation; the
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
6. **Materials, Makeup.** Lucia only; `build_characters.py` tries to write the colours, and the styles
   are chosen by hand.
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
11. **Assemble** with the **UE Optimized** pipeline, to `/Game/Nocturne/Characters/<Name>/Built`.
12. **Look at them where they will be seen**: on their interview mark, through `Cam_<Name>_Close`
    (docs/CAMERA.md), under that place's lamp. Judge nothing in the Creator's own light.

| | Height | Body type to set | Quality | Face rig |
|---|---|---|---|---|
| Lucia | 166 cm | `f_med_nrw`, then fuller at bust and hip if her dress resizes | High | joints and blend shapes |
| Nico | 174 cm | `m_med_unw` | High | joints and blend shapes |
| Enzo | 180 cm if a tall jacket exists | `m_tal_nrw`, else `m_med_nrw` | High | joints and blend shapes |
| Arturo | 176 cm | `m_med_ovw` | Medium | joints only |

The body codes come from a 2023 list of the Creator's body types; whether 5.9 offers them under those
names is not known, and section 4.1 says when the body type overrides the height.

The interview cameras were set before these heights (`tools/unreal/camera_values.py`: eyes at 118, 163
and 120 cm). Nico and Lucia should land close. Enzo at 180 cm may sit a few centimetres above his: change
his `eye` there, not his height.

## 7. What a script can do, and what the probe is for

Epic documents Python control of MetaHuman Creator from UE 5.8. From that page:

- **Can be scripted:** make-up, eyes and skin settings; teeth and lashes; face landmarks and body
  constraints; putting on wardrobe items and grooms and changing their parameters; the texture download;
  the auto-rig; the build. Epic ships example scripts at
  `Engine/Plugins/MetaHuman/MetaHumanCharacter/Content/Python/examples/`. **Read those before trusting
  anything here.**
- **Not on that page:** choosing or blending presets. Treat it as hand work.
- **What `build_characters.py` does:** tries to make the four assets and to write the make-up through the
  asset's properties, registering each character with the Creator's subsystem first. With
  `REQUEST_TEXTURES`, `REQUEST_RIG` or `BUILD` switched on it also tries that step. They are off by
  default: Epic's page says the cloud steps need the editor signed in, and a build takes minutes and
  memory. Switch on one step per run, and the script turns them off again at its end.
- **What is uncertain:** the property names inside `makeup_settings` (`foundation`, `lips`, `color` and
  so on) are my reading of the documented panel names, not of the API. The script reports each name it
  cannot find together with the names Python can see on that object (not always every property). When a
  parent name is wrong the names under it are not tried, so correcting the table can take more than one
  pass. A name is counted as applied only if the asset accepted the write; whether the write then shows on
  the face is for the eye. The factory
  class used to create the asset is also a guess; if it is wrong the script says "create by hand".
- **Face, body, hair and wardrobe are not scripted here.** Once the probe has listed the real item paths
  and parameter names, the wardrobe and hair colours are worth adding (`try_add_item_from_wardrobe_item`,
  then the instance parameters after `assemble_for_preview`), so that a rebuilt character keeps its
  colours.
- A forum report describes editor memory growing by several gigabytes per scripted build in 5.8.4. Build
  one person per editor session until that is known to be fixed in 5.9.

## 8. Cost

`docs/PERF_BUDGET.md` allows one MetaHuman at full detail in an interview, with the other two at lower
detail across the room, and names hair as the likely cost. So: High quality for the three, Medium for
Arturo; prefer the Creator's own grooms; give Arturo the cheapest hair that holds from two metres. None of
this is measured.

## 9. Needed from Jacob, and calls for the director

**Jacob, one time:**

1. MetaHuman Creator's Core Data (already on the morning list).
2. Sign the editor in to MetaHuman when it asks. The texture download and the auto-rig run on Epic's
   servers.
3. Add to the Fab library (all free): City Sample Crowds, MetaHuman Oxfords, MetaHuman Flats, the two
   Epic grooms, and the pieces in section 4 that the session decides to try.
4. **Optional, only if the free jacket or gown fails at 85 mm**, and only if he chooses to: paid pieces exist. Seen
   by title and price only, none of them looked at: "Men Dinner Jacket - Metahuman Tuxedo Clothes" (Cindy,
   12.99 USD, unrated), which would dress all three men; "Satin Cowl Neck Midi Dress" (GUS Studio, 13.99
   USD, unrated); "Mermaid Gown Dress" (2AwesomeWork, 34.99 USD, unrated).

**Director's calls.** All six were accepted on 2026-12-20 and are recorded as D33 in `docs/DECISIONS.md`.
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

## Sources

- [MetaHuman Creator Python scripting in Unreal Engine](https://dev.epicgames.com/documentation/metahuman/metahuman-creator-python-scripting-in-unreal-engine) (Epic)
- [Hair and Clothing Tools](https://dev.epicgames.com/documentation/metahuman/hair-and-clothing-tools) (Epic)
- [Makeup Material Tools](https://dev.epicgames.com/documentation/metahuman/makeup-material-tools) (Epic)
- [List of MetaHuman body types and presets](https://virtualfilmer.com/list-of-metahuman-body-types-presets/) (the body type codes; dated 2023)
- [Forum report on memory growth in scripted builds](https://forums.unrealengine.com/t/5-8-4-metahuman-creator-editor-memory-grows-by-5-18-gb-per-scripted-build-and-is-never-released/2848954)
- Fab listings as linked, read 2026-12-20. Search method: `docs/FAB_SHORTLIST.md`.
