# Tuning values for build_interview_cameras.py (prepend after villa_kit.py). Spec: docs/CAMERA.md.
# Every number is a first guess made without the editor: tune here, by screenshot.
# Units cm. A place is where a suspect waits; its shots are given in the suspect's own frame:
# f = cm in front of the suspect, r = cm to the suspect's right, z = cm above the floor.
SAVE = globals().get('SAVE', True)
SENSOR_W, SENSOR_H = 36.0, 20.25        # full-frame width, 16:9, so focal lengths are the "35 mm equivalent" STYLE.md speaks in

# name: x, y, floor z, yaw the suspect faces (0 = east, 90 = south), eye height, hands (f, r, z), seated
PLACES = {
    'Lucia': {'x': 330.0, 'y': -60.0, 'z': 0.0, 'yaw': 0.0, 'eye': 118.0, 'hands': (28.0, 12.0, 72.0), 'seated': True},      # sofa, facing the fireplace
    'Enzo': {'x': -280.0, 'y': -170.0, 'z': 0.0, 'yaw': 110.0, 'eye': 120.0, 'hands': (44.0, -22.0, 76.0), 'seated': True},   # card table, turned a little west of south: yaw 135 put the longcase clock behind him. Hands: the lighter in his left hand on the baize (body_values.py); the old mark (38, 14, 82) hung in the air off the table
    'Nico': {'x': -420.0, 'y': 330.0, 'z': 0.0, 'yaw': -90.0, 'eye': 163.0, 'hands': (26.0, 8.0, 124.0), 'seated': False},   # west arch, facing north
}

# One side of the line between detective and suspect is used for every shot of a place (r > 0),
# so cutting between them never flips the suspect's eye-line.
# shot: f, r, dz (camera height above the eye line), focal mm, f-stop, look ('eyes' or 'hands'), dzl (aim offset above the look point)
# Distances are short on purpose: Lucia's sofa faces a fireplace 2.3 m away, and all three are shot from
# the same distances so that nobody is framed bigger, lower or closer than the others.
SHOTS = {
    'Two':    {'f': 212.0, 'r': 92.0, 'dz': 6.0, 'focal': 35.0, 'stop': 4.0, 'look': 'eyes', 'dzl': -16.0},     # the wide: the suspect in their place, room for the detective's shoulder
    'OTS':    {'f': 192.0, 'r': 48.0, 'dz': 3.0, 'focal': 50.0, 'stop': 2.8, 'look': 'eyes', 'dzl': -20.0},     # the working shot: head, chest and the hands (Enzo's lighter, C14, must be in it)
    'Close':  {'f': 205.0, 'r': 30.0, 'dz': 1.0, 'focal': 85.0, 'stop': 2.0, 'look': 'eyes', 'dzl': -3.0},      # head and shoulders, eyes sharp
    'Push':   {'f': 150.0, 'r': 22.0, 'dz': 0.0, 'focal': 85.0, 'stop': 2.0, 'look': 'eyes', 'dzl': -1.0},      # where the Close camera ends its push-in: the face fills the frame
    'Hands':  {'f': 140.0, 'r': 55.0, 'dz': -8.0, 'focal': 85.0, 'stop': 2.8, 'look': 'hands', 'dzl': 0.0},     # the insert: the lighter, the letter, the cufflinks
}
# Per place changes, where the room gets in the way. name: {shot: {field: value}}
SHOT_OVERRIDES = {}

# Where the detective's hand holds a presented item: this far along the OTS camera's line of sight, then down and to the side (cm).
EVIDENCE_HOLD = {'along': 60.0, 'down': 7.0, 'side': 9.0}
