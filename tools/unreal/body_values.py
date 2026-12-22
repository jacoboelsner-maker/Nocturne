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
        'ear': ('bone', 'head', (0.0, 17.0, -7.0)),             # fingertips at the right pearl. HER TELL: must read in the working shot
        'thigh': ('place', (20.0, 14.0, 62.0)),                 # the start of the stroke down the gown
        'knee': ('place', (36.0, 13.0, 62.0)),                  # and its end
    },
    'Nico': {
        'waist': ('bone', 'pelvis', (22.0, 5.0, 30.0)),         # fingertips rubbed together in front of him. HIS TELL: must clear the words panel (frame_seated.py)
        'mouth': ('bone', 'head', (13.0, 4.0, -9.0)),
        'nose': ('bone', 'head', (15.0, 3.0, -4.0)),
        'offer_r': ('bone', 'spine_03', (36.0, 12.0, -2.0)),    # both cuffs held out (N4), high enough to clear the words panel
        'offer_l': ('bone', 'spine_03', (36.0, -12.0, -2.0)),
        'breast': ('bone', 'spine_03', (12.0, -8.0, 6.0)),      # inside the jacket, left breast: where the letter is
        'throw': ('bone', 'pelvis', (30.0, 12.0, 4.0)),        # the end of the throw
        'talk': ('bone', 'spine_03', (28.0, 15.0, -12.0)),      # where his hand talks
    },
    'Enzo': {
        'table_l': ('place', (40.0, -22.0, 77.0)),              # left wrist on the baize, the lighter in the fingers (C14)
        'near': ('place', (34.0, -21.0, 77.0)),                 # the lighter drawn in toward himself. HIS TELL
        'set': ('place', (42.0, -26.0, 77.0)),                  # where the lighter is set down (E4)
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

# ---------------------------------------------------------------------------------------------------------------
# The Control Rig route (D62, docs/ANIMATION.md section 5): body/rig_plan.py turns these into one rig per suspect,
# body/build_body_rig.py builds it. Every number is a first guess made without the editor: tune here, by screenshot.
RIG_DIR = ANIM_DIR + '/Rig'
RIG_NAME = 'CR_Suspect_Body_%s'                 # one rig per person: their places are written into it
DRIVER_BP = '/Game/Nocturne/Blueprints/BPC_SuspectBody'
# Mirrors of tools/suspect_voice/body.py, which this file cannot import inside the editor (a test keeps them equal).
RIG = {
    'channels': {
        'Lucia': ['leanFwd', 'leanSide', 'twist', 'shrugL', 'shrugR', 'breath', 'pelvisFwd', 'pelvisSide', 'stepR', 'R_lap_r', 'R_ear',
                  'R_thigh', 'R_knee', 'liftR', 'rollR', 'curlR', 'pinchR', 'L_lap_l', 'liftL', 'rollL', 'curlL', 'pinchL'],
        'Nico': ['leanFwd', 'leanSide', 'twist', 'shrugL', 'shrugR', 'breath', 'pelvisFwd', 'pelvisSide', 'stepR', 'R_waist', 'R_mouth',
                 'R_nose', 'R_offer_r', 'R_breast', 'R_throw', 'R_talk', 'liftR', 'rollR', 'curlR', 'pinchR', 'L_offer_l', 'liftL', 'rollL',
                 'curlL', 'pinchL', 'letterHand', 'letterDown'],
        'Enzo': ['leanFwd', 'leanSide', 'twist', 'shrugL', 'shrugR', 'breath', 'pelvisFwd', 'pelvisSide', 'stepR', 'R_knee_r', 'R_mouth_r',
                 'R_ashtray', 'R_open', 'liftR', 'rollR', 'curlR', 'pinchR', 'L_table_l', 'L_near', 'L_mouth_l', 'L_set', 'liftL', 'rollL',
                 'curlL', 'pinchL', 'lighterTurn', 'lighterDown', 'flame', 'ember', 'smoke', 'cigOut'],
    },
    'signed': {'leanFwd': 20.0, 'leanSide': 10.0, 'twist': 20.0, 'pelvisFwd': 30.0, 'pelvisSide': 8.0, 'rollR': 90.0, 'rollL': 90.0},
    'lift_cm': 10.0, 'step_cm': 30.0,
    'rest': {'Lucia': {'R': 'lap_r', 'L': 'lap_l'}, 'Nico': {'R': None, 'L': None}, 'Enzo': {'R': 'knee_r', 'L': 'table_l'}},
    'curl': {'Lucia': {'R': 0.20, 'L': 0.20}, 'Nico': {'R': 0.15, 'L': 0.45}, 'Enzo': {'R': 0.35, 'L': 0.50}},
}
# Where a hand is when the track puts no weight anywhere. A seated hand's rest is its first place (above);
# Nico stands, and his hands hang at his sides, riding the hips so a shift of weight carries them.
RIG_REST_PLACES = {'Nico': {'R': ('bone', 'pelvis', (4.0, 23.0, -9.0)), 'L': ('bone', 'pelvis', (4.0, -23.0, -9.0))}}
STAND_DROP = 1.5                 # a standing person's hips sit this much lower than the bind pose, so the knees are soft, never locked
# The elbow's aim, from the shoulder (upperarm bone), in the suspect's frame (f, out, z): 'out' is away from the body on each side.
ELBOW_AIM = (-4.0, 22.0, -40.0)
KNEE_AIM_STANDING = 60.0         # a standing knee bends toward a point this far in front of the hip
STEP_LIFT = 6.0                  # the right foot rises this much at the middle of Nico's half step
# Palm turning up (body.py's roll curves) is a turn of the forearm about its own length. Which sign turns the palm up
# depends on the side (UE axes): right -1, left +1 by arithmetic. If a palm turns down instead, flip that side here.
ROLL_SIGN = {'R': -1.0, 'L': 1.0}
PALM_BASE = {'R': 0.0, 'L': 0.0}  # degrees added to each forearm's turn at rest, if the hands lie on their edge in the lap
# How far each finger joint bends at curl 1 (degrees), knuckle first; the thumb takes 0.4 of the curl and all of the pinch.
FINGER_BEND = (62.0, 82.0, 55.0)
THUMB_BEND = (12.0, 30.0, 28.0)
FINGERS = ('index', 'middle', 'ring', 'pinky')
# The rig's own life, under the track: it never stops breathing, and when no track is coming (the helper is away, or
# nobody has asked yet) it sways a little by itself. Breath: one every BREATH_S seconds, chest and shoulders.
BREATH_S = {'Lucia': 4.4, 'Nico': 3.8, 'Enzo': 5.2}
BREATH_DEG = {'chest': 1.1, 'clavicle': 1.4}
# Sway with no track: degrees (lean forward, lean side, twist) and Nico's weight from foot to foot (cm), as in body.py's own sway.
LIFE_SWAY = {'Lucia': (0.6, 0.9, 1.0, 0.0), 'Nico': (0.8, 1.2, 1.5, 2.2), 'Enzo': (0.4, 0.6, 0.7, 0.0)}
SHRUG_DEG = 14.0                 # shrug 1.0 lifts the collarbone this far
