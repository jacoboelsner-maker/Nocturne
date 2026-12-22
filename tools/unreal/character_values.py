# The four people of Nocturne as data: who they are to the eye, what they wear, what is pinned on them.
# Read by build_characters.py and dress_characters.py, and by tests/characters. docs/CHARACTERS.md is the
# readable copy and gives the reasons. Nothing here has been run in MetaHuman Creator: every number is a
# starting point to be judged by eye under the interview light.
#
# Sources of a wardrobe piece:
#   'builtin'      comes with MetaHuman Creator (the names are not known until probe_metahuman.py has run)
#   'fab_free'     a free Fab listing, uid given (https://www.fab.com/listings/<uid>)
#   'city_sample'  Epic's free City Sample Crowds pack (UE-only licence)
#   'made'         a simple piece built from basic shapes by dress_characters.py

CHAR_PATH = '/Game/Nocturne/Characters'

# ---------- the colours that carry meaning ----------
WHITE_JACKET = '#F1ECE0'    # one white for all three men: from a distance, in moonlight, they must look alike (CASE.md)
SHIRT_WHITE = '#F7F5F0'
BLACK_CLOTH = '#0C0C0E'
# Lucia's tailored crepe: the same blue lifted, because under the warm lamps #16224F on matt cloth read black
TUNIC_BLUE = '#3655AE'
TUNIC_DUSK = '#2F4FB8'     # the tunic as worn since the PC's look pass: brighter, with a faint glow (CLOTHS TunicDusk)
MIDNIGHT_BLUE = '#16224F'   # Lucia's gown: darker and glossier than the ultramarine sofa she sits on
ROSSO_CAPRI = '#B0182C'     # Lucia's lipstick. The print on the study glass (C07) must use this same value
PEARL = '#EFE7DA'
ONYX = '#0B0B0D'            # Enzo's cufflinks now (C03): black, no rim, no gold
SCARF_RED = '#C42730'       # build_study.py, MI_Silk_Red: its linear tint (0.55, 0.02, 0.03) as sRGB. Listed so the tests can keep every other cloth away from it

LISTINGS = {
    'city_sample_crowds': '903037e9-e1ac-4f41-96e8-1683c6fa7ad4',   # Epic: tops, bottoms, shoes fitted to six body types
    'oxfords': '25b79aec-45c7-4f9a-88eb-5c3220d975bd',              # Epic, parametric, colour in the Details panel
    'flats': '735c8256-e1b2-4157-b411-9e53ed6f34f2',                # Epic, parametric
    'slim_jeans': 'c5ed3971-03fd-4cec-804c-646422881fb3',           # Epic, parametric: trousers of last resort, in black
    'updo_messy_bun': '513ddbde-b618-42f5-bd8d-17e5073a637b',       # Epic groom
    'slick_ponytail': '81e087c3-fffb-4cbb-9ed9-1052bcf3f758',       # Epic groom
    'nomad_wave': '0d3d4066-49b8-4c7c-a416-a0b5c12ba7d0',           # Quang Phan groom, UE 5.7 or later
    'male_11': 'eb7f2500-56d2-49ed-bbf4-ce48f639b373',              # Superior Content groom, free sample
    'short_hair_02': '3909c0bc-b7de-447b-b25e-13d16260398e',        # CGModelsNet groom
    'sleeveless_turtleneck': '5eb49a9d-3b0a-4dc2-962a-5a0203ce6dab',  # WhiteBoxx, parametric, fits every body
    'clara_bodysuit': '8001aaeb-fb52-4cf0-bd3b-9f37100521f6',       # QuingKhaos, parametric, recolourable
    'mini_dress_01': '8a2c223f-4fd2-4ca0-ba7a-e63bcda33531',        # Mukilartz, parametric: last resort
    'bow_tie': 'afda29db-75d3-4bee-991e-9487ca66e6c5',              # ostrich3333, CC BY (credit), a plain mesh
    'two_pearl_necklaces': '654d0f31-1e0c-4604-810e-f5e17c2b38a6',  # optional, unrated
}

MEN_WARDROBE = [
    {'slot': 'top', 'piece': 'suit jacket over shirt', 'source': 'city_sample', 'uid': LISTINGS['city_sample_crowds'],
     'color': WHITE_JACKET, 'rough': 0.62, 'shirt': SHIRT_WHITE},
    {'slot': 'bottom', 'piece': 'suit trousers', 'source': 'city_sample', 'uid': LISTINGS['city_sample_crowds'],
     'color': BLACK_CLOTH, 'rough': 0.7, 'fallback': LISTINGS['slim_jeans']},
    {'slot': 'shoes', 'piece': 'MetaHuman Oxfords', 'source': 'fab_free', 'uid': LISTINGS['oxfords'], 'color': BLACK_CLOTH, 'rough': 0.25},
]

# A preset may bring a lip, eye or blush style of its own. The men wear none, so red stays on Lucia's lips alone.
NO_MAKEUP = {'foundation': {'apply_foundation': False},
             'lips': {'type': 'enum:MetaHumanCharacterLipsMakeupType.NONE'},
             'eyes': {'type': 'enum:MetaHumanCharacterEyeMakeupType.NONE'},
             'blush': {'type': 'enum:MetaHumanCharacterBlushMakeupType.NONE'}}

# ---------- the people ----------
# `scripted` is written through MetaHuman Creator's settings structs and committed (commit_makeup_settings
# and its sisters). The names are from Epic's Python reference for 5.9's classes; the script still reports
# every one it could not find, with the names it did find. A value 'enum:<Enum>.<MEMBER>' is looked up.
CHARACTERS = {
    'Lucia': {
        'age': 47, 'from': 'Rome', 'height_cm': 166, 'legacy_body': 'f_med_nrw', 'posture': 'seated',
        'quality': 'HIGH', 'rig': 'JOINTS_AND_BLEND_SHAPES',
        'look_for': 'an oval face with high cheekbones, a straight strong nose, a full mouth and dark almond eyes; a woman who was the most beautiful person in any room for ten years and knows the light',
        'skin': {'tone': '#D8B08C', 'note': 'light olive, warm. Fine lines at the eyes and mouth, none smoothed away; powdered, not shiny'},
        'eyes': {'iris': '#3A2618', 'note': 'dark brown, large iris, clear whites'},
        'hair': {'color': '#1C140F', 'grey': 0.0, 'note': 'dyed near-black chestnut, glossy, set and lacquered: up, off the forehead, both ears bare',
                 'grooms': ['a built-in chignon, bun or swept-back updo', LISTINGS['updo_messy_bun'], LISTINGS['slick_ponytail']]},
        'brows': 'thin, arched high, pencilled dark',
        'facial_hair': None,
        'scripted': {
            'makeup_settings': {
                'foundation': {'apply_foundation': True, 'intensity': 0.55, 'roughness': 0.7, 'concealer': 0.5},
                # `type` is the style. Without one the colours do not show. The names are the members of
                # MetaHumanCharacterEyeMakeupType, ...BlushMakeupType and ...LipsMakeupType.
                'eyes': {'type': 'enum:MetaHumanCharacterEyeMakeupType.CAT_EYE', 'primary_color': '#6B5A50',
                         'secondary_color': '#17110E', 'roughness': 0.6, 'opacity': 0.35, 'metalness': 0.0},
                'blush': {'type': 'enum:MetaHumanCharacterBlushMakeupType.HIGH_CURVE', 'color': '#B07A68',
                          'intensity': 0.25, 'roughness': 0.7},
                # Epic's page says of this Opacity that lower values give a more opaque lip, so 0.08 is meant as
                # nearly solid colour. A guess to check: if her lips are pale, this is the number to turn round.
                'lips': {'type': 'enum:MetaHumanCharacterLipsMakeupType.HOLLYWOOD', 'color': ROSSO_CAPRI,
                         'roughness': 0.32, 'opacity': 0.08, 'metalness': 0.0},
            },
        },
        'wardrobe': [
            {'slot': 'dress', 'piece': 'plain sleeveless dress', 'source': 'city_sample', 'uid': LISTINGS['city_sample_crowds'],
             'color': MIDNIGHT_BLUE, 'rough': 0.3},
            {'slot': 'shoes', 'piece': 'MetaHuman Flats', 'source': 'fab_free', 'uid': LISTINGS['flats'], 'color': '#10173A', 'rough': 0.35},
        ],
        'wardrobe_fallbacks': [LISTINGS['sleeveless_turtleneck'], LISTINGS['clara_bodysuit'], LISTINGS['mini_dress_01']],
    },
    'Nico': {
        'age': 31, 'from': 'Naples', 'height_cm': 174, 'legacy_body': 'm_med_unw', 'posture': 'standing',
        'quality': 'HIGH', 'rig': 'JOINTS_AND_BLEND_SHAPES',
        'look_for': 'a lean, angular face with a long straight nose, quick dark eyes with shadows under them and heavy brows; clever, underfed, never at rest',
        'skin': {'tone': '#C99A73', 'note': 'olive, tanned on the face and hands only. A dark shave shadow by this hour. Not powdered'},
        'eyes': {'iris': '#2E1E14', 'note': 'very dark brown, a little bloodshot'},
        'hair': {'color': '#0F0C0A', 'grey': 0.0, 'note': 'black, thick, wavy. Cut short at the back and sides, long on top, brilliantined at eight and falling loose by eleven',
                 'grooms': ['a built-in short wavy cut with length on top', LISTINGS['nomad_wave'], LISTINGS['male_11'], LISTINGS['short_hair_02']]},
        'brows': 'thick, dark, straight',
        'facial_hair': None,
        'scripted': {'makeup_settings': NO_MAKEUP},
        'wardrobe': [dict(MEN_WARDROBE[0], fit='one size up: the jacket fitted to m_med_nrw on his m_med_unw body, cuffs pushed back'),
                     MEN_WARDROBE[1], MEN_WARDROBE[2]],
        'neck': 'collar open, no tie',
    },
    'Enzo': {
        'age': 64, 'from': 'Milan', 'height_cm': 180, 'legacy_body': 'm_med_nrw', 'posture': 'seated',
        'quality': 'HIGH', 'rig': 'JOINTS_AND_BLEND_SHAPES',
        'look_for': 'a long oval face with a high forehead, an aquiline nose and a thin mouth that rests in a small smile; the kindest face at the table',
        'skin': {'tone': '#D6B397', 'note': 'fair, with a light August tan. Deep fine lines, a few age spots at the temples. Close shaven'},
        'eyes': {'iris': '#77868C', 'note': 'grey, pale, steady'},
        'hair': {'color': '#C9CCCF', 'grey': 1.0, 'note': 'silver, still full, combed straight back from the forehead with a low side part; barbered that week',
                 'grooms': ['a built-in short swept-back or side-parted cut', LISTINGS['male_11'], LISTINGS['short_hair_02']]},
        'brows': 'grey, tidy',
        'facial_hair': None,
        'scripted': {'makeup_settings': NO_MAKEUP},
        'wardrobe': [dict(MEN_WARDROBE[0], fit='exact: the jacket fitted to his own body, buttoned'), MEN_WARDROBE[1], MEN_WARDROBE[2]],
        'neck': 'black tie; a bow tie if the free mesh passes review',
    },
    'Arturo': {
        'age': 61, 'from': 'Grasse', 'height_cm': 176, 'legacy_body': 'm_med_ovw', 'posture': 'slumped over the desk, face turned away',
        'quality': 'MEDIUM', 'rig': 'JOINTS_ONLY',
        'look_for': 'a broad, heavy head on a thick neck; a man who ate and drank well for thirty years',
        'skin': {'tone': '#C6976F', 'note': 'deep tan. Only the back of the neck, one ear, the jaw line and the hands are ever seen'},
        'eyes': {'iris': '#4A3423', 'note': 'never seen: the face is turned away'},
        'hair': {'color': '#8C8E90', 'grey': 0.85, 'note': 'iron grey, thick, worn a little long over the collar, swept back',
                 'grooms': ['a built-in medium swept-back cut', LISTINGS['male_11']]},
        'brows': 'not seen',
        'facial_hair': None,
        'scripted': {'makeup_settings': NO_MAKEUP},
        'wardrobe': [dict(MEN_WARDROBE[0], fit='exact'), MEN_WARDROBE[1], MEN_WARDROBE[2]],
        'neck': 'collar open under the scarf; the red scarf is the study set\'s own piece (C05)',
    },
}

# ---------- what is pinned on them (dress_characters.py) ----------
# Each piece is one basic shape: 'sphere' or 'disc' (a short cylinder), size in centimetres (width, width,
# height), pinned to a bone of the Face or Body mesh with an offset in that bone's own axes. The offsets
# are placeholders: the bones' axes differ from rig to rig, so each is nudged by hand once and written back.
MATERIALS = {
    'MI_Gold': ('#FFDD90', 0.25, 1.0),       # the study's gold (build_study.py makes it first: linear 1.0, 0.72, 0.28)
    'MI_Pearl': (PEARL, 0.22, 0.0),
    'MI_Onyx': (ONYX, 0.12, 0.0),
}
EAR_BONES = {'l': ['FACIAL_L_Ear', 'head'], 'r': ['FACIAL_R_Ear', 'head']}
# A cuff sits on the forearm, not the hand: pinned to the hand it would swing out of the sleeve whenever a
# wrist bends, which is when the cufflinks are looked at. The hand is only the fallback.
CUFF_BONES = {'l': ['lowerarm_twist_01_l', 'lowerarm_l', 'hand_l'], 'r': ['lowerarm_twist_01_r', 'lowerarm_r', 'hand_r']}

# The stopper cufflink is three shapes: a disc for the base, a neck, and a flattened ball for the stopper.
# The cufflink by the study desk (C06) is the same thing in the same gold: build_study.py lathes one mesh,
# SM_Study_Cufflink, to these three shapes and sizes (task M5-P10). Change one, change the other.
STOPPER = [('disc', (1.5, 1.5, 0.25), 0.0), ('disc', (0.6, 0.6, 0.35), 0.3), ('sphere', (1.15, 1.15, 0.9), 0.95)]
ONYX_LINK = [('disc', (1.5, 1.5, 0.3), 0.0)]
PEARL_CLIP = [('sphere', (1.25, 1.25, 0.95), 0.0)]


def _piece(person, name, mesh, recipe, material, bones, offset, rot=(0.0, 0.0, 0.0)):
    # offset in cm and rot (roll, pitch, yaw) in degrees, both in the bone's own axes. Left and right have
    # their own rows because right-side bones are usually mirrored: each side is corrected on its own.
    return {'person': person, 'name': name, 'mesh': mesh, 'recipe': recipe, 'material': material,
            'bones': bones, 'offset': offset, 'rot': rot}


JEWELLERY = [
    _piece('Lucia', 'Earring_L', 'Face', PEARL_CLIP, 'MI_Pearl', EAR_BONES['l'], (0.0, 0.0, -2.6)),
    _piece('Lucia', 'Earring_R', 'Face', PEARL_CLIP, 'MI_Pearl', EAR_BONES['r'], (0.0, 0.0, -2.6)),
    _piece('Nico', 'Cufflink_L', 'Body', STOPPER, 'MI_Gold', CUFF_BONES['l'], (4.0, 0.0, 2.8)),
    _piece('Nico', 'Cufflink_R', 'Body', STOPPER, 'MI_Gold', CUFF_BONES['r'], (-4.0, 0.0, -2.8)),
    _piece('Enzo', 'Cufflink_L', 'Body', ONYX_LINK, 'MI_Onyx', CUFF_BONES['l'], (4.0, 0.0, 2.8)),
    _piece('Enzo', 'Cufflink_R', 'Body', ONYX_LINK, 'MI_Onyx', CUFF_BONES['r'], (-4.0, 0.0, -2.8)),
]
# Arturo has none on purpose: two-button cuffs, covered shirt front. No cufflink, stud or gold button
# may be in frame except Nico's pair and the one under the desk (CLOSEUPS.md).

# How dress_characters.py finds each person in the level: an actor that has a Face or Body skeletal mesh
# and whose label is one of these or, failing that, that carries the person's name as a tag. (The interview
# marks and cameras carry the same tags, which is why the mesh is asked for first.)
ACTOR_LABELS = {n: ['BP_%s' % n, 'MH_%s' % n, n] for n in ('Lucia', 'Nico', 'Enzo')}

# How place_characters.py finds a suspect's stand-in in the level, and what it calls the finished figure.
SUSPECT_LABELS = {n: 'Suspect_%s' % n for n in ('Lucia', 'Nico', 'Enzo')}
MANNEQUIN_COMPONENT = 'Mannequin'           # create_blueprints.py: the stand-in mesh inside BP_Suspect
# A built MetaHuman faces +Y in its own actor, like the mannequin mesh, and BP_Suspect faces +X.
FIGURE_YAW = -90.0
IDLE_SOURCE = '/Game/Characters/Mannequins/Anims/Unarmed/MM_Idle'           # the stand-in's own idle (free, in the project)
IDLE_SOURCE_MESH = '/Game/Characters/Mannequins/Meshes/SKM_Quinn_Simple'
IDLE_PATH = CHAR_PATH + '/Animation/A_Suspect_Idle'                         # the name docs/ANIMATION.md step 2 asks for
# The Creator ships animations made for the MetaHuman skeleton, and retargeters. An idle from there is first choice.
MH_ANIM_DIRS = ('/MetaHumanCharacter/Optional/Animation/TemplateAnimations', '/MetaHumanCharacter/Animation')
MH_RETARGET_DIR = '/MetaHumanCharacter/Animation/Retargeting'

# ---------- the recipe build_characters.py follows ----------
# What Jacob's PC has (its own listing, 2026-12-20, in project files characters-pc.zip): 29 presets in
# /MetaHumanCharacter/Optional/Presets (Ada, Aera, Aoi, Asha, Bo, Bruce, Cameron, Celeste, Dominic, Etta,
# Grace, Isaiah, Jelena, Jorge, Kelvin, Lani, Lorenzo, Mateo, Mikel, Omari, Orlando, Sook-ja, Sunita, Trey,
# Tuya, Victor, Vivian, Walter, Zuri), about 37 head-hair items in .../Optional/Grooms/Bindings/Hair
# (WI_Hair_<S|M|L>_<Style>), and one garment, .../Optional/Clothing/WI_DefaultGarment, in the slot "Outfits".
# No face, groom or garment has been seen from the cloud: a preset is named here for its name alone, and
# grooms are found by words. The script lists what it found, what it chose and what it could not find, so
# a wrong word costs one more run and nothing else.
PRESET_DIRS = ('/MetaHumanCharacter/Optional/Presets',)
WARDROBE_DIRS = ('/MetaHumanCharacter/Optional/Grooms/Bindings', '/MetaHumanCharacter/Optional/Clothing')
# Head hair is only what sits in a folder of this name. The PC's first run put a goatee on Nico's head: its
# name, WI_Goatee_L_Wavy, has "wavy" in it and the Bindings folder holds beards and brows beside the hair.
# Where no item is in such a folder (another install), the script falls back to words and says so.
HAIR_DIRS = ('/Bindings/Hair/',)

# Who is built. Arturo is under the linen sheet in the study and nothing of him is modelled (D23). His rows
# stay below as a record of the look only; making him would need a decision first.
BUILD_PEOPLE = ('Lucia', 'Nico', 'Enzo')

# The face. `base` is the Creator preset the person starts as: a copy of it becomes MHC_<Name>, so the person
# has that preset's skin, eyes, body, hair and clothes before anything else is done, and is never less than
# a finished Epic character. The first name found wins. `sex` is checked by the eye, not by the script: the
# PC session confirms each base and blend from its thumbnail before the first run (docs/CHARACTERS.md
# section 1). `blend` moves the face model toward other presets by the given shares, and `vary` adds a small
# fixed variation on top, so no preset can be recognised (STYLE.md: no preset as it comes).
# Chosen from the PC's sheet of all 29 presets (project files presets_sheet.png, 2026-12-21). Lucia: Vivian is the
# one woman who can be a Roman of 47 (Grace and Sook-ja are seventy, Jelena and Celeste are girls). Nico: Mateo,
# young, lean and dark; Lorenzo, built first, is a man of fifty-five. Enzo: Walter, grey and sixty.
FACE = {
    'Lucia': {'sex': 'woman', 'base': ['Vivian', 'Celeste', 'Grace'], 'blend': [('Celeste', 0.25), ('Grace', 0.15)], 'vary': 0.05, 'seed': 1915},
    'Nico': {'sex': 'man', 'base': ['Mateo', 'Lorenzo', 'Orlando'], 'blend': [('Lorenzo', 0.25), ('Orlando', 0.15)], 'vary': 0.05, 'seed': 1931},
    'Enzo': {'sex': 'man', 'base': ['Walter', 'Bruce', 'Victor'], 'blend': [('Bruce', 0.25), ('Victor', 0.15)], 'vary': 0.05, 'seed': 1898},
    'Arturo': {'sex': 'man', 'base': ['Bruce', 'Walter'], 'blend': [], 'vary': 0.05, 'seed': 1901},
}

# The body. `height` in centimetres goes to the measurement named Height. Every other entry is a word to
# look for in a measurement's name (the shortest name that has it) and where to set it between that
# measurement's own least (0.0) and most (1.0), so no unit has to be known. The script's own body is
# checked against the person's height in the table above by the tests.
BODY = {
    'Lucia': {'height': 166, 'shape': {'bust': 0.5, 'waist': 0.2, 'hip': 0.32}},
    'Nico': {'height': 174, 'shape': {'chest': 0.3, 'waist': 0.28, 'shoulder': 0.35}},
    'Enzo': {'height': 180, 'shape': {'chest': 0.15, 'waist': 0.3}},
    'Arturo': {'height': 176, 'shape': {'chest': 0.7, 'waist': 0.8, 'neck': 0.8}},
}

# The skin. MetaHuman Creator's Python has NO age control (Epic's reference and example_modify_skin.py,
# read 2026-12-21). What there is: `face_texture_index` and `body_texture_index` pick which of Epic's scanned
# skins gives the pores and lines, apart from the skin's colour (`u`, `v`); nothing says which number is
# old. So the skin step (STEPS=('skin',), never in a plain run) lists every preset's numbers under
# `skin_of_presets`, and gives a person the face texture of the preset named in `like`, or the numbers given.
# Lucia takes the lines of Etta, the one preset in her forties; Enzo keeps Walter's own, which are sixty.
# A person's high-resolution textures are for the old numbers: REQUEST_TEXTURES and BUILD again afterwards.
SKIN = {
    'Lucia': {'like': 'Etta', 'face_texture_index': None, 'body_texture_index': None, 'roughness': None},
    'Nico': {'like': None, 'face_texture_index': None, 'body_texture_index': None, 'roughness': None},
    'Enzo': {'like': None, 'face_texture_index': None, 'body_texture_index': None, 'roughness': None},
}

# Words that tell the kinds of wardrobe slot apart, tried against the slot names the Creator reports.
HAIR_SLOT = ('hair',)
HAIRISH_SLOTS = ('hair', 'brow', 'lash', 'beard', 'mustache', 'moustache', 'stache', 'fuzz')
NOT_HEAD_HAIR = ('brow', 'lash', 'beard', 'mustache', 'moustache', 'stache', 'fuzz')

# Seen on the PC's own sheet of the grooms (project files hair_sheet.png, 2026-12-21): S_Updo, S_UpdoBraids and
# S_UpdoBuns all have a fringe and a top knot and made Lucia a girl; M_BobStraight is a dark bob with no fringe,
# the nearest to 1962. S_Clean is a short side parting with a quiff: Nico's.
# Hair. `want`: words in a groom's name, best first; `avoid`: words that rule one out. If nothing is found the
# preset's own hair stays and the script lists every groom there is. `set` colours whatever hair is worn:
# each row is (words to find in a parameter's name, value); the first row that fits a parameter is used.
# Epic's own example sets a number called "Melanin".
HAIR = {
    'Lucia': {'want': ['hair_m_bobstraight', 'bobstraight', 'chignon', 'updo', 'bun', 'twist', 'pinned', 'tied', 'slick', 'ponytail', 'pixie', 'short'],
              'avoid': ['afro', 'braid', 'dread', 'mohawk', 'buzz', 'bobbangs', 'fringe', 'bangs', 'coil'],
              'set': [(('melanin',), 0.88), (('redness',), 0.22), (('white', 'grey', 'gray', 'salt'), 0.0), (('roughness',), 0.25), (('dye',), False), (('dye',), 0.0)]},
    'Nico': {'want': ['hair_s_clean', 'hair_s_casual', 'hair_s_messy', 'wavy', 'wave', 'curl', 'quiff', 'messy', 'tousled', 'short', 'side'],
             'avoid': ['goatee', 'beard', 'stubble', 'mustache', 'afro', 'braid', 'dread', 'mohawk', 'buzz', 'fade', 'undercut', 'bun', 'ponytail', 'bald', 'coil'],
             'set': [(('melanin',), 0.98), (('redness',), 0.08), (('white', 'grey', 'gray', 'salt'), 0.0), (('roughness',), 0.3), (('dye',), False), (('dye',), 0.0)]},
    'Enzo': {'want': ['swept', 'slick', 'back', 'side', 'part', 'comb', 'classic', 'short'],
             'avoid': ['afro', 'braid', 'dread', 'mohawk', 'buzz', 'fade', 'undercut', 'bun', 'ponytail', 'bald', 'messy', 'coil'],
             'set': [(('melanin',), 0.08), (('redness',), 0.0), (('white', 'grey', 'gray', 'salt'), 1.0), (('roughness',), 0.4), (('dye',), False), (('dye',), 0.0)]},
    'Arturo': {'want': ['swept', 'back', 'medium'], 'avoid': ['afro', 'braid', 'dread', 'mohawk', 'buzz', 'bun', 'bald'],
               'set': [(('melanin',), 0.2), (('redness',), 0.0), (('white', 'grey', 'gray', 'salt'), 0.85), (('dye',), False), (('dye',), 0.0)]},
}
# No one has a beard or moustache (D33): a selection in such a slot is cleared.
CLEAR_SLOTS = ('beard', 'mustache', 'moustache', 'stache', 'facial')

# Clothes. One row per garment looked for: the words that find its slot (best first), then `want` and
# `avoid` as for hair. This PC has one garment, the Creator's default, in one slot, so the first row finds
# it and the others find nothing, which is reported and is no fault. If nothing is found in a slot, what the
# preset wears there stays, and is still coloured. `CLOTH_SET` colours whatever is worn, by words in the
# slot's name and the parameter's name together (Epic's example names one "PrimaryColorShirt"); rows are
# tried in order, so trousers and shoes are named before the catch-all that makes every other cloth the
# jacket's white or the gown's blue.
MEN_CLOTHES = [
    {'slot': ('outfit', 'top', 'torso', 'upper', 'garment', 'cloth'), 'want': ['dinner', 'tux', 'suit', 'blazer', 'jacket', 'sweater', 'crew', 'shirt', 'garment'],
     'avoid': ['hood', 'tank', 'sleeveless', 'crop', 'dress', 'skirt', 'short', 'tee', 'tshirt', 't_shirt', 'polo']},
    {'slot': ('bottom', 'leg', 'pant', 'trouser', 'lower'), 'want': ['trouser', 'slack', 'chino', 'pant', 'jean'], 'avoid': ['short', 'skirt', 'cargo', 'ripped']},
    {'slot': ('shoe', 'foot', 'feet'), 'want': ['oxford', 'dress', 'loafer', 'derby', 'shoe'], 'avoid': ['sneaker', 'trainer', 'boot', 'sandal', 'flip']},
]
MEN_CLOTH_SET = [
    (('pant', 'trouser', 'bottom', 'leg', 'jean', 'belt', 'short'), BLACK_CLOTH), (('shoe', 'sole', 'lace', 'boot', 'sock', 'foot'), BLACK_CLOTH),
    (('tie',), BLACK_CLOTH), (('logo', 'print', 'decal', 'graphic'), False),
    (('color', 'colour', 'tint', 'shirt', 'top', 'jacket', 'fabric'), WHITE_JACKET),
]
# Lucia wears the same garment as the men, there being one: all of it midnight blue, which reads as the
# evening trouser suit Capri wore in 1962 (D53). A gown takes its place if a dress is ever installed.
CLOTHES = {
    'Lucia': [
        {'slot': ('outfit', 'top', 'torso', 'upper', 'dress', 'garment', 'cloth'), 'want': ['gown', 'dress', 'sheath', 'turtleneck', 'sleeveless', 'blouse', 'garment'],
         'avoid': ['hood', 'jacket', 'crop', 'mini', 'tee', 'tshirt', 't_shirt']},
        {'slot': ('bottom', 'leg', 'pant', 'trouser', 'lower', 'skirt'), 'want': ['skirt', 'maxi', 'wide', 'trouser', 'slack', 'pant'], 'avoid': ['short', 'cargo', 'ripped', 'jean']},
        {'slot': ('shoe', 'foot', 'feet'), 'want': ['heel', 'pump', 'flat', 'ballet', 'loafer', 'shoe'], 'avoid': ['sneaker', 'trainer', 'boot', 'flip']},
    ],
    'Nico': MEN_CLOTHES, 'Enzo': MEN_CLOTHES, 'Arturo': MEN_CLOTHES,
}
CLOTH_SET = {
    'Lucia': [(('shoe', 'sole', 'lace', 'boot', 'sock', 'foot'), '#10173A'), (('logo', 'print', 'decal', 'graphic'), False),
              (('color', 'colour', 'tint', 'shirt', 'top', 'dress', 'skirt', 'fabric', 'pant', 'bottom', 'leg'), MIDNIGHT_BLUE)],
    'Nico': MEN_CLOTH_SET, 'Enzo': MEN_CLOTH_SET, 'Arturo': MEN_CLOTH_SET,
}

# The build. Where the finished figures go, and the two spellings of the rig enum seen so far (Epic's page
# and example write JOINTS_AND_BLENDSHAPES; the PC's 5.9 run on 2026-12-20 accepted JOINTS_AND_BLEND_SHAPES).
BUILT_PATH = CHAR_PATH + '/Built'

# ---------- colours on the built figures (recolour_built.py) ----------
# The Creator offered no colour parameters on this PC, before or after a build (2026-12-20), so the colours
# are set on the material instances the build writes, and again after every build. A hair number is found
# by how its name ends, or by its whole name, never by a word inside it: "MelaninVariation" and "WhiteMelinin" are other
# things and are left alone. Values are (melanin, redness, white).
BUILT_HAIR = {'Lucia': (0.88, 0.22, 0.0), 'Nico': (0.98, 0.08, 0.0), 'Enzo': (0.5, 0.0, 0.3)}   # Enzo: steel grey; pure white (0.12, 0, 1) burned out under the sconce
BUILT_HAIR_ENDS = {'melanin': 0, 'redness': 1}                 # the name ends with the word
BUILT_HAIR_WHITE = ('whiteamount', 'white', 'saltandpepper')   # the whole name, lower case
BUILT_HAIR_NOT = ('variation', 'whitemel', 'eyelash')
BUILT_CLOTH = {'Lucia': {'Shirt': MIDNIGHT_BLUE, 'Short': MIDNIGHT_BLUE}, 'Nico': {'Shirt': '#F1ECE0', 'Short': '#0C0C0E'},
               'Enzo': {'Shirt': '#F1ECE0', 'Short': '#0C0C0E'}}
BUILT_CLOTH_PARAMS = ('diffuse_color_1', 'diffuse_color_2', 'B_diffuse_color_1')

# ---------- evening clothes made from each person's own body (tailor_characters.py, D54) ----------
# The Creator's one garment is a T-shirt and shorts. These pieces are cut from a copy of the body mesh and
# stood off the skin. Lengths are centimetres on the body as built.
#   off     how far the cloth stands off the skin
#   top:    hem (from the hip joint, minus is below), sleeve (share of the arm from shoulder to wrist; none
#           for a tie), neck (how far below the top of the body mesh it ends: the shirt's collar stands
#           higher than the jacket's), flare (how far the hem stands out), open (the V of a jacket front:
#           button height above the hip, and half the angle of the opening at the collar, in degrees seen
#           from the middle of the chest), strip (only a band down the front is kept: half its angle, and
#           where it ends above the hip). The trunk of a top HANGS: it takes the taut outline round the body
#           at each height, so it bridges the chest, the back and the two thighs and shows no muscle.
#   legs:   rise (above the hip), ankle (where the hem ends above the ankle), flare (extra width at the hem)
#   feet:   top (how far up the ankle), toe (extra over the toes, which makes them one toe cap)
# An outer piece stands further off than what it covers: shirt 0.4, trousers 0.7, tie 0.9, jacket 1.7. The ankle is
# the top of the foot's own points (about 8 to 10 cm up), so a trouser hem a few centimetres below it breaks on the shoe.
CLOTHES_PATH = CHAR_PATH + '/Clothes'
# Whoever is named here is BUILT WITH NO GARMENT: the clothes step empties the outfit slot. A build removes
# the skin a garment covers (Nico's first built body had no torso, hips or neck at all: 2026-12-21), and the
# tailor needs the whole body to cut from. Take a name out to give that person the Creator's garment back.
TAILORED = ('Lucia', 'Nico', 'Enzo')
CLOTH_FOLDER = 'Characters/Clothes'
# The trunk under the clothes, taken in before anything is cut (tailor_characters.trim_body): `front` is the share
# of the stomach's depth that goes, `side` of its width. Enzo was built stout (BODY chest 0.15, waist 0.3) and his
# dinner jacket showed a chest over a stomach. The body as the Creator made it is kept as <body mesh>_Before.
# `line` is the front he is given instead: (cm below the shoulder, cm forward of the middle of the trunk), then straight down.
BODY_TRIM = {'Enzo': {'side': 0.08, 'line': [(4.0, 10.5), (24.0, 14.0)]}}
# collar: a MetaHuman body is open at the top in a scoop from shoulder to shoulder (the neck and upper chest
# are the head's mesh). A top with `collar` is closed over the shoulders, in to a ring round the neck of
# that radius; `height` stands a collar band on the ring (the shirt); `drop` is how much lower the ring is
# at the throat than at the nape.
# drop: the trunk also falls from the chest and shoulder blades instead of coming in at the waist, coming
# in by that many cm per cm of fall (a jacket: boxy; a shirt has none).
# band: the piece is only a band along the edge of the jacket's V (a shawl lapel, faced in satin).
JACKET_V = {'button': 13.0, 'angle': 40.0, 'under': 0.6, 'edge': 0.6}   # under, edge: see cut_top and painted
MEN_OUTFIT = [
    {'name': 'Shirt', 'kind': 'top', 'cloth': 'ShirtWhite', 'off': 0.4, 'hem': -4.0, 'sleeve': 0.97,
     'collar': {'radius': 6.6, 'height': 2.6, 'drop': 4.0, 'wide': 1.4}},
    {'name': 'Tie', 'kind': 'top', 'cloth': 'Black', 'off': 1.3, 'hem': -4.0, 'sleeve': None, 'strip': {'half': 2.4, 'low': 5.0},
     'collar': {'radius': 6.9, 'height': 0.0, 'drop': 4.0, 'swell': 1.9, 'wide': 0.5}},
    {'name': 'Trousers', 'kind': 'legs', 'cloth': 'Black', 'off': 1.2, 'rise': 9.0, 'ankle': -3.0, 'flare': 1.2},
    {'name': 'Jacket', 'kind': 'top', 'cloth': 'JacketWhite', 'off': 2.6, 'hem': -7.0, 'sleeve': 0.92, 'flare': 0.5, 'drop': 0.12, 'smooth': 12,
     'board': {'below': 14.0, 'strip': 3.0, 'slope': 0.9, 'from': 4.0},   # the front falls flat from the chest line (a canvas front)
     'paint': {'width': 6.5, 'colour': '#9C8558', 'rough': 0.28, 'below_shoulder': 1.0},
     'open': JACKET_V, 'collar': {'radius': 7.4, 'height': 0.0, 'drop': 4.0, 'swell': 0.6}},
    # No lapel piece: three times a band of cloth along the V read as ragged tan braces (its edge can only
    # be as clean as the body's mesh). The lapel is painted into the jacket's own material instead (`paint`).
    {'name': 'Shoes', 'kind': 'feet', 'cloth': 'ShoeBlack', 'off': 0.6, 'top': 3.0, 'toe': 0.5},
]
# Lucia: evening pyjamas, the Roman fashion of 1960 to 1962 (a hip-length tunic over wide palazzo trousers).
# It is the "Capri trouser suit" of D53 and can be cut from a body, which a gown with a skirt cannot.
OUTFIT = {
    'Nico': MEN_OUTFIT,
    'Enzo': MEN_OUTFIT,
    'Lucia': [
        {'name': 'Trousers', 'kind': 'legs', 'cloth': 'TunicDusk', 'off': 1.2, 'rise': 8.0, 'ankle': -4.0, 'flare': 6.0},
        {'name': 'Tunic', 'kind': 'top', 'cloth': 'TunicDusk', 'off': 1.7, 'hem': -22.0, 'sleeve': 0.42, 'flare': 2.5, 'drop': 0.45, 'smooth': 10,
         'collar': {'radius': 8.5, 'height': 0.0, 'drop': 5.0}},
        {'name': 'Slippers', 'kind': 'feet', 'cloth': 'MidnightSatin', 'off': 0.5, 'top': 0.0, 'toe': 0.4},
    ],
}
# cloth: (colour, roughness). Red is on Lucia's lips and nowhere else.
# The jacket is ivory, a clear step warmer and darker than the shirt: under the lamps two whites were one.
# The lapel is the same ivory in satin, a touch deeper: it is what draws the V. (A full shade deeper read as
# tan braces under the lamps.)
CLOTHS = {'ShirtWhite': ('#FAF9F6', 0.55), 'JacketWhite': ('#D6C6A4', 0.88), 'LapelSatin': ('#CDBB96', 0.35), 'Black': ('#0C0C0E', 0.75), 'ShoeBlack': ('#08080A', 0.2),
          'Midnight': (MIDNIGHT_BLUE, 0.45), 'MidnightSatin': (MIDNIGHT_BLUE, 0.25),
          # matt crepe, under a new name so a new material is made: at 0.45 the tunic read as black leather
          'MidnightCrepe': (MIDNIGHT_BLUE, 0.95),
          # a new name again, so a new material is made (an existing cloth material is never changed)
          'TunicBlue': ('#2B4396', 0.9),
          # at interview distance the matt blue was a dark mass: lighter, with the sheen of heavy silk
          'TunicSatin': (TUNIC_BLUE, 0.5), 'LapelTrim': ('#A8936A', 0.3),
          # under the orange lamps even the lifted blue read as slate: a brighter blue with a faint glow of its own
          'TunicDusk': (TUNIC_DUSK, 0.5, 0.07)}
# Which part of the body a bone belongs to, by words in its name, first match wins (toes before fingers,
# fingers before hands, toes before feet). A bone that fits nothing is torso.
PARTS = [
    ('toe', ('ball', 'toe')),                 # before hand: a MetaHuman foot has bones named indextoe, ringtoe
    ('hand', ('hand', 'thumb', 'index', 'middle', 'ring', 'pinky', 'metacarpal', 'wrist')),
    ('foot', ('foot', 'ankle')),
    ('shin', ('calf', 'knee', 'shin')),
    ('thigh', ('thigh',)),
    ('forearm', ('lowerarm', 'forearm', 'elbow')),
    ('upperarm', ('upperarm', 'bicep', 'tricep')),
    ('head', ('head', 'facial', 'jaw')),
    ('neck', ('neck',)),
    ('pelvis', ('pelvis', 'butt', 'glute')),
]
# Parts of the built figure: which are the Creator's garment (hidden under the made clothes), which never are.
GARMENT_WORDS = ('outfit', 'garment', 'cloth', 'torso', 'legs', 'feet', 'shirt', 'short', 'top', 'bottom', 'shoe')
GARMENT_NAMES = ('SkeletalMesh',)      # the part's whole name on the PC's built figures (2026-12-21)
KEEP_WORDS = ('hair', 'groom', 'brow', 'lash', 'beard', 'fuzz', 'mustache', 'teeth', 'eye')
RIG_NAMES = {'JOINTS_AND_BLEND_SHAPES': ('JOINTS_AND_BLEND_SHAPES', 'JOINTS_AND_BLENDSHAPES'), 'JOINTS_ONLY': ('JOINTS_ONLY',)}

# ---------- switches for build_characters.py ----------
SAVE = globals().get('SAVE', True)
CREATE_ASSETS = globals().get('CREATE_ASSETS', True)
REQUEST_TEXTURES = globals().get('REQUEST_TEXTURES', False)
REQUEST_RIG = globals().get('REQUEST_RIG', False)
BUILD = globals().get('BUILD', False)
ONLY = globals().get('ONLY', None)          # a name, to work on one person. The slow steps insist on it
# STEPS are the steps that stay on this PC. The three switches above reach Epic's MetaHuman service
# (textures, rig) or take minutes and gigabytes of memory (build), so each is asked for by name, one per
# run. A run that asks for one of them does none of the STEPS unless STEPS is given too: changing a face or
# a body after its textures and rig have come back would throw them away.
# 'face' is NOT among them: on Jacob's PC (5.9, 2026-12-20) set_face_model_coefficients brought the whole
# editor down ("Autorigger: failure to set state parameters ... Deserialize from vector failed", then an
# access violation in MetaHumanCoreTechLib), which no script can catch. It runs only when STEPS names it,
# on a saved project, by someone ready to restart the editor. Until then a person's face is the base
# preset's own, and the three differ by preset, body, make-up, hair and clothes.
# 'colour' alone sets the hair and cloth colours again on what is already worn (a BUILD run does it too).
STEPS = globals().get('STEPS', () if (REQUEST_TEXTURES or REQUEST_RIG or BUILD) else ('base', 'body', 'makeup', 'hair', 'clothes'))
FORCE = globals().get('FORCE', False)       # redo the face and body even if this recipe was already applied (removes the rig)
