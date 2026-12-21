# Shot lists for build_sequences.py (prepend after villa_kit.py). Spec: docs/CAMERA.md, sections 4 and 5.
# The words of each beat are in data/story/scenes.json; a shot lists the beat ids that play over it.
# Every position, lens and length is a first guess made without the editor. Units cm, seconds, mm.
# A shot: id, beats, s (length), then either black=True or a camera:
#   frm, to (camera position at the start and end; to=None is a locked-off shot), look, look_to (what it
#   points at, start and end), focal, focal_to, stop. fade_in / fade_out are seconds at the ends of the shot.
SAVE = globals().get('SAVE', True)
FPS = 24
SEQ_PATH = '/Game/Nocturne/Cinematics'
DAWN_SUN_LUX = 6.0          # a low first sun; the moon is keyed to nothing over the same shots
SKY_NIGHT = 1.0             # the sky light's night value: SKY_INTENSITY in dress_parlor_values.py
DAWN_SKY_SCALE = 6.0        # the sky light at dawn, as a multiple of its night value
SEA_Z = -3000.0

def shot(id, beats, s, frm=None, look=None, focal=35.0, to=None, look_to=None, focal_to=None, stop=2.8, black=False, fade_in=0.0, fade_out=0.0):
    return {'id': id, 'beats': beats, 's': s, 'frm': frm, 'to': to, 'look': look, 'look_to': look_to, 'focal': focal,
            'focal_to': focal_to, 'stop': stop, 'black': black, 'fade_in': fade_in, 'fade_out': fade_out}

def B(prefix, *nums):
    return ['%s_%s' % (prefix, n) for n in nums]

# Where people stand in the scripted scenes: label: (x, y, z, yaw, tags). The character work snaps to these.
STAGING = {
    'Mark_Open_Enzo_Drinks': (-80, -295, 0, 60, ['Staging', 'Opening', 'Enzo']),          # at the drinks cart, turning from it
    'Mark_Open_Lucia_Arch': (0, 385, 0, -90, ['Staging', 'Opening', 'Lucia']),            # in through the middle terrace doors
    'Mark_Open_Nico_Hall': (0, -375, 0, 90, ['Staging', 'Opening', 'Nico']),              # in by the hall door
    # 23:00, the study's hall door as built (north wall, x 700..820, open on its dark backing): two a step inside the
    # doorway, Enzo behind and between them. The A7 camera is ahead of all three. They face the desk (1010, 60).
    'Mark_Open_Lucia_Threshold': (742, -110, 0, 32, ['Staging', 'Opening', 'Lucia']),
    'Mark_Open_Nico_Threshold': (812, -110, 0, 41, ['Staging', 'Opening', 'Nico']),
    'Mark_Open_Enzo_Threshold': (777, -165, 0, 41, ['Staging', 'Opening', 'Enzo']),          # 35 cm clear of the wall behind him
    # A minute later they have come in and stopped along the west side of the room, strung out across the player's
    # view from the desk so that each face can be taken alone: Lucia with the dark doorway behind her.
    'Mark_Open_Lucia_In': (800, -135, 0, 47, ['Staging', 'Opening', 'Lucia']),             # the camera's line through her ends in the open doorway
    'Mark_Open_Nico_In': (720, -50, 0, 12, ['Staging', 'Opening', 'Nico']),
    'Mark_Open_Enzo_In': (735, 50, 0, -18, ['Staging', 'Opening', 'Enzo']),
    'Mark_Open_Enzo_Key': (0, -365, 0, 90, ['Staging', 'Opening', 'Enzo']),               # back in the parlor, pocketing the key
    'Mark_Open_Nico_2310': (-200, 335, 0, -90, ['Staging', 'Opening', 'Nico']),            # his interview place, the wall between the west and middle arches (he blocked the west arch at -420)
    'Mark_Dawn_Steps_Top': (-615, 680, 0, 180, ['Staging', 'Dawn']),                      # the head of the garden steps
    'Mark_Dawn_Steps_Foot': (-1010, 680, -102, 180, ['Staging', 'Dawn']),                 # the landing below
}

OPENING_A = [
    shot('A1_Black_Toast', B('OPEN', '010', '020', '030', '040', '050', '060'), 27.0, black=True),
    # The jetty is not shown (director's staging decision, 2026-12-20). The quarter to eleven on the jetty is told over black, by its card and captions.
    shot('A2_Black_2245', B('OPEN', '070', '080', '090', '100', '110'), 15.0, black=True),
    shot('A3_Parlor_Wide', B('OPEN', '120', '130'), 7.0, frm=(62, -330, 168), to=(62, -285, 162), look=(0, 180, 105), focal=28.0, stop=4.0, fade_in=1.5),
    shot('A4_Enzo_Drinks', B('OPEN', '140'), 6.5, frm=(70, -150, 152), look=(-80, -295, 160), focal=50.0),
    shot('A5_Lucia_Arch', B('OPEN', '150'), 6.5, frm=(-95, 150, 152), look=(0, 385, 158), focal=50.0),
    shot('A6_Nico_Hall', B('OPEN', '160'), 6.5, frm=(115, -195, 152), look=(0, -375, 160), focal=50.0),
    # The tableau from the hall door, a slow dolly in. It ends where the player's own eyes take over.
    shot('A7_Study_Tableau', B('OPEN', '170', '180', '190', '200', '210'), 21.0, frm=(775, -40, 166), to=(840, 0, 158), look=(1010, 40, 92), focal=35.0, focal_to=40.0, stop=2.8),
]
# Between A and B the player walks to the desk and finds him dead (OPEN_220 to OPEN_260): first person, no sequence.
OPENING_B = [
    shot('B1_Lucia_Reads', B('OPEN', '270', '280'), 6.5, frm=(915, -10, 160), look=(800, -135, 158), focal=85.0, stop=2.0),
    shot('B2_Nico_Reads', B('OPEN', '290'), 4.5, frm=(915, -10, 160), look=(720, -50, 163), focal=85.0, stop=2.0),
    shot('B3_Enzo_Reads', B('OPEN', '300'), 6.5, frm=(915, -10, 160), look=(735, 50, 165), focal=85.0, stop=2.0, fade_out=0.8),
]
# 23:10. The hall is not built (ROOMS.md), so the key is heard over black and Enzo comes back into the parlor with it.
OPENING_C = [
    shot('C1_Black_Key', B('OPEN', '310', '320', '330'), 5.0, black=True),
    shot('C2_Enzo_Key', B('OPEN', '340'), 7.0, frm=(125, -185, 152), look=(0, -365, 160), focal=50.0, fade_in=0.6),
    shot('C3_Nico_Police', B('OPEN', '350', '360'), 8.0, frm=(-152, 143, 166), look=(-200, 335, 143), focal=50.0),               # his interview place, the working shot
    shot('C4_Lucia_Waits', B('OPEN', '370'), 6.0, frm=(522, -12, 121), look=(330, -60, 98), focal=50.0),            # her interview place, the working shot
    shot('C5_Enzo_Dealt', B('OPEN', '380'), 10.0, frm=(-391, -6, 123), look=(-280, -170, 100), focal=50.0),         # his interview place, the working shot
    shot('C6_Parlor_Title', B('OPEN', '390', '400', '410'), 11.0, frm=(72, -220, 172), to=(72, -330, 190), look=(0, 150, 105), focal=28.0, stop=4.0, fade_out=1.5),
]

# The dawn. The police are a grey launch seen from the terrace and nothing more (scenes.json: no faces, no voices).
LAUNCH_PATH = ((-2500.0, 17000.0), (-8500.0, 13800.0))     # outside the rock arm, rounding its low end, heading west-north-west, at SEA_Z
DAWN = [
    shot('D1_Black_0610', B('DAWN', '010'), 3.0, black=True),
    shot('D2_Terrace_FirstLight', B('DAWN', '020'), 8.0, frm=(565, 860, 168), to=(540, 850, 168), look=(-300, 610, 140), focal=28.0, stop=5.6, fade_in=2.0),
    shot('D3_Launch', B('DAWN', '030', '040'), 12.0, frm=(40, 885, 172), look='launch', focal=135.0, stop=5.6),
    shot('D4_Balustrade', B('DAWN', '050', '060'), 8.0, frm=(-250, 700, 160), look=(-520, 960, 95), focal=40.0, stop=4.0, fade_out=1.5),
]
# One tail per ending. People go down the garden steps toward the cliff path; the jetty itself is never shown.
DAWN_TRUTH = [shot('T1_Cards_Lighter', B('DAWN', 'T10', 'T20', 'T30', 'T40'), 16.0, frm=(-150, 30, 128), to=(-185, 0, 118), look=(-280, -80, 77), focal=85.0, stop=2.8, fade_in=1.0, fade_out=2.0)]
DAWN_ENOUGH = [shot('E1_Enzo_Goes_Down', B('DAWN', 'E10', 'E20', 'E30', 'E31', 'E32', 'E33', 'E40'), 16.0, frm=(-300, 770, 166), look=(-640, 680, 120), look_to=(-960, 680, 30), focal=50.0, stop=4.0, fade_in=1.0, fade_out=2.0)]
DAWN_NOT_ENOUGH = [shot('N1_Enzo_Host', B('DAWN', 'N10', 'N20', 'N30', 'N40'), 15.0, frm=(-380, 560, 162), to=(-400, 575, 162), look=(-615, 680, 160), focal=50.0, stop=2.8, fade_in=1.0, fade_out=2.0)]
DAWN_WRONG_LUCIA = [shot('WL1_Lucia_Goes_Down', B('DAWN', 'WL10', 'WL20', 'WL30', 'WL40'), 15.0, frm=(-300, 770, 166), look=(-640, 680, 120), look_to=(-960, 680, 30), focal=50.0, stop=4.0, fade_in=1.0, fade_out=1.0)]
DAWN_WRONG_NICO = [shot('WN1_Nico_Goes_Down', B('DAWN', 'WN10', 'WN20', 'WN30', 'WN40'), 15.0, frm=(-300, 770, 166), look=(-640, 680, 120), look_to=(-960, 680, 30), focal=50.0, stop=4.0, fade_in=1.0, fade_out=1.0)]
# The last shot of both wrong endings: the lemon walk by day, the ashtray, the lighter. Cuts to black on its last frame.
DAWN_LAST = [shot('W9_Lighter', B('DAWN', 'W90', 'W91'), 13.0, frm=(1765, 520, 140), to=(1740, 530, 140), look=(1553, 625, 128), focal=40.0, focal_to=45.0, stop=2.8, fade_in=0.8)]

# name: (shots, uses the dawn light, shows the launch)
SEQUENCES = {
    'SEQ_Opening_A': (OPENING_A, False, False),
    'SEQ_Opening_B': (OPENING_B, False, False),
    'SEQ_Opening_C': (OPENING_C, False, False),
    'SEQ_Dawn': (DAWN, True, True),
    'SEQ_Dawn_Truth': (DAWN_TRUTH, True, False),
    'SEQ_Dawn_Enough': (DAWN_ENOUGH, True, False),
    'SEQ_Dawn_NotEnough': (DAWN_NOT_ENOUGH, True, False),
    'SEQ_Dawn_WrongLucia': (DAWN_WRONG_LUCIA, True, False),
    'SEQ_Dawn_WrongNico': (DAWN_WRONG_NICO, True, False),
    'SEQ_Dawn_LastShot': (DAWN_LAST, True, False),
}
