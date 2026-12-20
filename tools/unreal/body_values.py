# Tuning values for build_suspect_anim.py and probe_body_anim.py (prepend after villa_kit.py and camera_values.py).
# Spec: docs/ANIMATION.md. Every number is a first guess made without the editor: tune here, by screenshot.
# Units cm. A point is given in the suspect's own frame, like the cameras' (camera_values.py):
# f = cm in front of the suspect, r = cm to the suspect's right, z = cm above the floor.
SAVE = globals().get('SAVE', True)
ANIM_DIR = '/Game/Nocturne/Characters/Animation'
ABP_BODY = ANIM_DIR + '/ABP_Suspect_Body'

# Bones of the MetaHuman body skeleton the graph drives (data/animation/suspect_body.json names the same ones).
# The probe reports any that are missing.
BODY_BONES = ['pelvis', 'spine_01', 'spine_03', 'spine_04', 'spine_05', 'clavicle_l', 'clavicle_r', 'upperarm_l', 'upperarm_r',
              'lowerarm_l', 'lowerarm_r', 'hand_l', 'hand_r', 'thigh_l', 'thigh_r', 'calf_l', 'calf_r', 'foot_l', 'foot_r', 'head']

# Seated people: the top of the cushion under them, how far the hip joint rides above it, and where the ankles go (f, r).
# The graph drops the hips to the seat and holds the feet on these marks; the legs fold by themselves.
SEATS = {
    'Lucia': {'seat_z': 44.0, 'hip_up': 9.0, 'feet': {'L': (44.0, -8.0), 'R': (47.0, 8.0)}},     # sofa: knees together, one foot a little forward
    'Enzo': {'seat_z': 47.0, 'hip_up': 9.0, 'feet': {'L': (40.0, -13.0), 'R': (43.0, 13.0)}},    # card chair
}
ANKLE_Z = 9.0                       # height of the foot bone above the floor in a shoe
KNEE_AHEAD = 60.0                   # the knees bend toward a point this far in front, at seat height

# Where a hand can go: the place the WRIST arrives (the fingers reach about 15 cm past it).
#   ('place', (f, r, z))         fixed in the room, in the suspect's frame
#   ('bone', bone, (f, r, up))   rides a bone: this far in front of, to the right of and above the bone, in the suspect's frame
# The names are the ones tools/suspect_voice/body.py sends weights for (a test compares the two lists).
BODY_ANCHORS = {
    'Lucia': {
        'lap_r': ('place', (27.0, 7.0, 62.0)),
        'lap_l': ('place', (25.0, -6.0, 61.0)),
        'ear': ('bone', 'head', (5.0, 10.0, -6.0)),             # fingertips at the right pearl. HER TELL: must read in the working shot
        'thigh': ('place', (20.0, 14.0, 62.0)),                 # the start of the stroke down the gown
        'knee': ('place', (36.0, 13.0, 62.0)),                  # and its end
    },
    'Nico': {
        'waist': ('bone', 'pelvis', (22.0, 5.0, 24.0)),         # fingertips rubbed together in front of him. HIS TELL
        'mouth': ('bone', 'head', (13.0, 4.0, -9.0)),
        'nose': ('bone', 'head', (15.0, 3.0, -4.0)),
        'offer_r': ('bone', 'spine_03', (36.0, 12.0, -8.0)),    # both cuffs held out (N4)
        'offer_l': ('bone', 'spine_03', (36.0, -12.0, -8.0)),
        'breast': ('bone', 'spine_03', (12.0, -8.0, 6.0)),      # inside the jacket, left breast: where the letter is
        'throw': ('bone', 'pelvis', (30.0, 12.0, 4.0)),        # the end of the throw
        'talk': ('bone', 'spine_03', (28.0, 15.0, -12.0)),      # where his hand talks
    },
    'Enzo': {
        'table_l': ('place', (46.0, -30.0, 78.0)),              # left wrist on the baize, the lighter in the fingers (C14)
        'near': ('place', (40.0, -28.0, 78.0)),                 # the lighter drawn in toward himself. HIS TELL
        'set': ('place', (48.0, -34.0, 78.0)),                  # where the lighter is set down (E4)
        'mouth_l': ('bone', 'head', (17.0, -5.0, -11.0)),       # the lighter at the cigarette's tip
        'knee_r': ('place', (30.0, 13.0, 65.0)),                # right wrist on his knee, the cigarette up between two fingers
        'mouth_r': ('bone', 'head', (13.0, 5.0, -9.0)),
        'ashtray': ('place', (46.0, -8.0, 84.0)),               # the wrist short of the ashtray, the fingers over it
        'open': ('place', (42.0, 16.0, 80.0)),                  # the open hand, palm up, toward the detective
    },
}
# Small props that ride a hand or lie at a place. Art for them is owed (docs/CLOSEUPS.md): until then the hands act them.
#   in: (bone, when)   'when' names the body curve that decides: the prop is in the hand while that curve is below 0.5
#   at: an anchor name: where it lies otherwise
PROPS = {
    'Enzo': {'Lighter': {'in': ('hand_l', 'lighterDown'), 'at': 'set'},
             'Cigarette': {'in': ('hand_r', 'cigOut'), 'at': 'ashtray'}},
    'Nico': {'Cigarette': {'in': ('hand_l', None), 'at': None},
             'Letter': {'in': ('hand_r', 'letterHand'), 'at': 'throw'}},
}
ASHTRAY = {'Enzo': (54.0, -12.0, 74.4)}      # where Enzo's ashtray stands on the card table (the dressing script owns the mesh)

# The one animation underneath: a free standing idle, for the breathing. The first that exists is used.
# Only free sources (D11): the MetaHuman's own, the engine's mannequin idle, Epic's Game Animation Sample.
# A mannequin animation plays on a MetaHuman only after retargeting (the probe says which of these loads as it is).
BASE_IDLE = [
    ANIM_DIR + '/A_Suspect_Idle',                                           # one already retargeted and saved here by the PC session
    '/Game/MetaHumans/Common/Common/Mocap/mh_idle',
    '/Game/Characters/Mannequins/Animations/Manny/MM_Idle',
    '/Game/Characters/UEFN_Mannequin/Animations/Idle/M_Neutral_Stand_Idle_Loop',
]
# Hand shapes, if the free '60 Finger Poses' pack is in the project (docs/FAB_SHORTLIST.md row 41). Without it the fingers stay as the idle has them.
FINGER_POSES = {'curl': '/Game/Fab/60_Finger_Poses', 'pinch': '/Game/Fab/60_Finger_Poses'}

# How big each of them is, for placing a bone's anchors when that person is not in the level yet, and for the dry-run checks.
HEIGHT_CM = {'Lucia': 166.0, 'Nico': 174.0, 'Enzo': 180.0}


def nominal_bones(name, place):
    """Roughly where the bones are, in the suspect's frame (f, r, z), from height and posture alone."""
    h = HEIGHT_CM[name]
    if place['seated']:
        hip = SEATS[name]['seat_z'] + SEATS[name]['hip_up']
    else:
        hip = 0.53 * h
    return {'pelvis': (0.0, 0.0, hip), 'spine_03': (-2.0, 0.0, hip + 0.19 * h), 'head': (-4.0, 0.0, hip + 0.36 * h),
            'shoulder_r': (-5.0, 0.115 * h, hip + 0.29 * h), 'shoulder_l': (-5.0, -0.115 * h, hip + 0.29 * h),
            'eye': (5.0, 0.0, hip + 0.405 * h), 'arm': 0.33 * h}


def anchor_point(name, anchor, place):
    """An anchor's place in the suspect's frame (f, r, z), with the bones where nominal_bones puts them."""
    spec = BODY_ANCHORS[name][anchor]
    if spec[0] == 'place':
        return spec[1]
    b = nominal_bones(name, place)[spec[1]]
    return (b[0] + spec[2][0], b[1] + spec[2][1], b[2] + spec[2][2])
