"""The body around the words: how each suspect sits or stands, breathes, listens, and what the hands do.

face.py moves the face. This file moves everything below it, by the same route and for the
same reason: all the judgement is here, where it can be tested without Unreal, and the game
only plays numbers.

No free animation pack has a hand going to a pearl earring, a lighter turned over on green
baize or a perfumer rubbing his fingertips, and none that is free has a seated idle at all
(docs/ANIMATION.md, section 2). So the body is not a library of clips. It is one free
standing idle underneath (for the breathing), and on top of it a small set of curves that
the animation blueprint turns into bones:

    posture   lean, twist, shrug, a breath, the hips (and for Nico, who stands, one foot)
    hands     for each hand, a weight toward each named place it can be ("the ear", "the lap",
              "the ashtray"). The places are sockets in Unreal, so a hand that goes to the ear
              arrives at the ear wherever the head is. The weights of one hand never add up
              to more than 1; what is left over is the idle animation's own arm.
    fingers   curl and pinch, and how far the palm is turned up
    props     Enzo's lighter and cigarette, Nico's letter

Rules this file keeps (tests/test_suspect_body.py):

    * Every gesture the voice bible can name has a body here, or is the face's alone.
    * A tell is only ever played when the engine names it. Nothing a suspect does while
      waiting, listening or talking uses the hand, the place or the fingers of their tell.
    * The body is told the register, the emotion, the gesture and the flinch, exactly what
      the face is told, and nothing else. It cannot know who is lying.
    * A seated suspect's hands are always somewhere (lap or table): they never hang
      through the furniture. Nothing jumps: every move is eased.
    * The camera reads none of this (docs/CAMERA.md 2.2).

A track is sent as letters like the face's, but two letters a value (625 steps, not 25):
a hand needs finer steps than an eyebrow. `sample()` below is the Blueprint's whole job.

Standard library only.
"""
from __future__ import annotations

import math
import random

from .casting import CASTING
from .face import EMOTION, REGISTER
from .visemes import FPS, Track

POSTURE = {"lucia": "seated", "nico": "standing", "enzo": "seated"}

CORE = ["leanFwd", "leanSide", "twist", "shrugL", "shrugR", "breath", "pelvisFwd", "pelvisSide", "stepR"]
HAND = ["lift", "roll", "curl", "pinch"]                # followed by R or L
# A signed curve is sent as 0..1 with 0.5 in the middle: real = (value - 0.5) * 2 * range.
#   leanFwd   degrees, forward is positive      twist      degrees, to the suspect's left is positive
#   leanSide  degrees, to their left            pelvisFwd  cm toward the detective; pelvisSide cm to their left
#   roll      degrees, palm turning up
SIGNED = {"leanFwd": 20.0, "leanSide": 10.0, "twist": 20.0, "pelvisFwd": 30.0, "pelvisSide": 8.0,
          "rollR": 90.0, "rollL": 90.0}
LIFT_CM = 10.0                      # lift 1.0 raises a hand's target this far: the arc of a move
STEP_CM = 30.0                      # stepR 1.0 puts the right foot this far forward

# Where each hand can be. The first place of a seated suspect's hand is where it rests.
# Nico stands: with no weight anywhere his arms are the idle animation's own.
ANCHORS = {
    "lucia": {"R": ["lap_r", "ear", "thigh", "knee"], "L": ["lap_l"]},
    "nico": {"R": ["waist", "mouth", "nose", "offer_r", "breast", "throw", "talk"], "L": ["offer_l"]},
    "enzo": {"R": ["knee_r", "mouth_r", "ashtray", "open"], "L": ["table_l", "near", "mouth_l", "set"]},
}
REST = {"lucia": {"R": "lap_r", "L": "lap_l"}, "nico": {"R": None, "L": None}, "enzo": {"R": "knee_r", "L": "table_l"}}
# How closed each hand is at rest. Nico's left holds his cigarette, Enzo's right his, Enzo's left the lighter.
CURL = {"lucia": {"R": 0.20, "L": 0.20}, "nico": {"R": 0.15, "L": 0.45}, "enzo": {"R": 0.35, "L": 0.50}}
# Props. A name in KEPT stays as it was left for the rest of the night (the cigarette stays stubbed).
PROPS = {"lucia": [], "nico": ["letterHand", "letterDown"],
         "enzo": ["lighterTurn", "lighterDown", "flame", "ember", "smoke", "cigOut"]}
KEPT = {"letterDown", "lighterDown", "cigOut"}

# How each of them carries a conversation.
#   talk      how much the body moves on a stressed word      hand   the hand talks too (a place name)
#   lean      degrees forward when listening, and when left alone
#   fidget    seconds between small movements when nothing else is happening
MANNER = {
    "lucia": {"talk": 0.45, "hand": None, "lean": (2.0, -3.0), "fidget": 11.0},
    "nico": {"talk": 1.00, "hand": "talk", "lean": (3.0, 0.0), "fidget": 6.0},
    "enzo": {"talk": 0.15, "hand": None, "lean": (1.5, -2.0), "fidget": 16.0},
}
# What a register does to the posture, on top: (curve, amount).
STANCE = {
    "lucia": {"caught": [("leanFwd", -2.0)], "cracking": [("leanFwd", 1.5), ("shrugL", 0.08), ("shrugR", 0.08)]},
    "nico": {"evasive": [("shrugL", 0.10), ("shrugR", 0.10)], "caught": [("shrugL", 0.15), ("shrugR", 0.15)],
             "cracking": [("leanFwd", 3.0)]},
    "enzo": {"cracking": [("leanFwd", 4.0)]},
}

# A gesture is a list of steps. Times are seconds from the moment the engine names it.
#   ("hand", side, place, start, travel, lift)      the hand goes there. place None = back to rest
#   ("env", curve, amount, start, attack, hold, release)   a curve rises, stays, falls back
#   ("osc", curve, amount, start, seconds, hz)      a curve wobbles (fingers rubbing, a wrist turning)
#   ("set", prop, value, start, seconds)            a prop changes and stays changed
#   ("hold", start, seconds)                        stillness: no sway, no fidget, no talking hands
# Every script that moves a hand ends by sending it back (a test checks).
H, E, O, S, HOLD = "hand", "env", "osc", "set", "hold"
BODY = {
    "lucia": {
        # Her tell. Fingers find the pearl before she answers (the written pause is 350 ms).
        "touch_earring": [(H, "R", "ear", 0.05, 0.45, 0.35), (E, "pinchR", 0.7, 0.45, 0.10, 0.60, 0.20),
                          (H, "R", None, 1.20, 0.55, 0.20)],
        "smooth_gown": [(H, "R", "thigh", 0.0, 0.35, 0.15), (H, "R", "knee", 0.40, 0.70, 0.0), (E, "curlR", -0.15, 0.3, 0.2, 0.8, 0.3),
                        (E, "leanFwd", 3.0, 0.2, 0.4, 0.6, 0.6), (H, "R", None, 1.25, 0.50, 0.25)],
        "lower_hand": [(H, "R", None, 0.0, 0.90, 0.0), (H, "L", None, 0.0, 0.90, 0.0), (E, "curlR", -0.15, 0.4, 0.5, 1.2, 0.6),
                       (HOLD, 0.9, 1.5)],
        "still": [(HOLD, 0.0, 2.2)],
        "level_stare": [(HOLD, 0.0, 2.6)],
        "glance_terrace": [(E, "twist", ("terrace", 4.0), 0.10, 0.25, 0.40, 0.40)],
        "glance_door": [(E, "twist", ("door", 5.0), 0.10, 0.25, 0.35, 0.40)],
        "look_away": [(E, "twist", ("door", 5.0), 0.1, 0.4, 1.0, 0.5), (E, "leanFwd", -2.0, 0.1, 0.4, 1.0, 0.6)],
        "tilt_head": [(E, "leanSide", 2.0, 0.0, 0.35, 1.20, 0.60)],
    },
    "nico": {
        # His tell: thumb across the fingertips, as if testing an oil.
        "rub_fingertips": [(H, "R", "waist", 0.0, 0.30, 0.0), (O, "pinchR", 0.8, 0.30, 1.10, 3.2),
                           (H, "R", None, 1.50, 0.45, 0.0)],
        "bite_nail": [(H, "R", "mouth", 0.0, 0.40, 0.2), (E, "curlR", 0.40, 0.3, 0.1, 0.7, 0.2), (H, "R", None, 1.20, 0.40, 0.1)],
        "sniff_air": [(E, "leanFwd", -3.0, 0.0, 0.15, 0.25, 0.4), (E, "breath", 0.7, 0.0, 0.20, 0.20, 0.5)],
        "lean_in": [(E, "leanFwd", 9.0, 0.0, 0.40, 1.50, 0.80), (E, "pelvisFwd", 4.0, 0.0, 0.40, 1.50, 0.80)],
        "look_floor": [(E, "leanFwd", 4.0, 0.05, 0.35, 1.00, 0.50), (E, "shrugL", 0.15, 0.05, 0.35, 1.0, 0.5),
                       (E, "shrugR", 0.15, 0.05, 0.35, 1.0, 0.5)],
        # He stands (CAMERA.md 2.4): a half step at the detective, the right foot first, and back.
        "step_forward": [(E, "stepR", 1.0, 0.0, 0.30, 1.30, 0.70), (E, "pelvisFwd", 14.0, 0.08, 0.32, 1.20, 0.80),
                         (E, "leanFwd", 6.0, 0.05, 0.30, 1.10, 0.70)],
        "freeze": [(HOLD, 0.0, 1.6), (E, "shrugL", 0.20, 0.0, 0.06, 0.6, 0.6), (E, "shrugR", 0.20, 0.0, 0.06, 0.6, 0.6)],
        "quick_look_up": [(E, "leanFwd", 3.0, 0.0, 0.08, 0.35, 0.30)],
        "meet_eyes": [(HOLD, 0.0, 2.6)],
        "hands_still": [(H, "R", None, 0.0, 0.40, 0.0), (H, "L", None, 0.0, 0.40, 0.0), (HOLD, 0.0, 3.0)],
        "close_eyes": [(E, "leanFwd", 2.0, 0.1, 0.4, 1.2, 0.5)],
        # N1. The letter comes out of the jacket and is thrown down. Once in a night: it stays where it lands.
        "throw_letter": [(H, "R", "breast", 0.0, 0.28, 0.0), (E, "letterHand", 1.0, 0.28, 0.02, 0.33, 0.02),
                         (H, "R", "throw", 0.45, 0.18, 0.20), (S, "letterDown", 1.0, 0.62, 0.05),
                         (E, "leanFwd", 6.0, 0.35, 0.15, 0.30, 0.50), (H, "R", None, 0.95, 0.50, 0.0)],
        # N3. The wrist comes up as if to a blotter.
        "smell_eyes_closed": [(H, "R", "nose", 0.0, 0.50, 0.1), (E, "breath", 1.0, 0.5, 0.9, 0.5, 0.8),
                              (HOLD, 0.5, 2.0), (H, "R", None, 2.50, 0.60, 0.0)],
        # N4. Both cuffs, out where the detective can see them.
        "show_wrists": [(H, "R", "offer_r", 0.0, 0.45, 0.1), (H, "L", "offer_l", 0.0, 0.45, 0.1),
                        (E, "rollR", -25.0, 0.2, 0.3, 1.5, 0.4), (E, "rollL", -25.0, 0.2, 0.3, 1.5, 0.4),
                        (H, "R", None, 2.20, 0.50, 0.0), (H, "L", None, 2.20, 0.50, 0.0)],
    },
    "enzo": {
        # The lighter lives in his left hand on the baize, on screen in every interview (C14). He sits turned
        # from the table toward the detective, so the hand with the cigarette rests on his knee.
        "turn_lighter": [(S, "lighterTurn", 1.0, 0.0, 1.6), (O, "rollL", 18.0, 0.0, 1.6, 0.6)],
        "light_cigarette": [(S, "cigOut", 0.0, 0.0, 0.1), (H, "R", "mouth_r", 0.0, 0.50, 0.2), (H, "L", "mouth_l", 0.15, 0.50, 0.3),
                            (E, "flame", 1.0, 0.70, 0.05, 0.50, 0.05), (E, "ember", 1.0, 0.90, 0.2, 0.3, 0.4),
                            (H, "R", None, 1.40, 0.60, 0.1), (H, "L", None, 1.40, 0.60, 0.1), (E, "smoke", 1.0, 2.10, 0.2, 0.5, 0.6)],
        # His tell, the size of a breath: the hand with the lighter draws it in and closes on it.
        "reach_lighter": [(H, "L", "near", 0.25, 0.20, 0.0), (E, "curlL", 0.30, 0.25, 0.15, 0.40, 0.30),
                          (H, "L", None, 0.90, 0.50, 0.0)],
        # The ashtray is on the table and he sits turned from it: he leans to reach it.
        "tap_ash": [(H, "R", "ashtray", 0.0, 0.45, 0.2), (E, "leanFwd", 8.0, 0.0, 0.40, 0.55, 0.50), (E, "twist", 6.0, 0.0, 0.40, 0.55, 0.50),
                    (O, "liftR", 0.25, 0.47, 0.45, 4.4), (H, "R", None, 1.00, 0.50, 0.15)],
        "exhale_smoke": [(H, "R", "mouth_r", 0.0, 0.50, 0.2), (E, "ember", 1.0, 0.50, 0.15, 0.25, 0.3),
                         (H, "R", None, 1.00, 0.60, 0.1), (E, "smoke", 1.0, 1.20, 0.2, 0.6, 0.6),
                         (E, "leanFwd", -2.0, 0.9, 0.5, 0.8, 0.8), (E, "breath", 0.6, 1.1, 0.2, 0.5, 0.6)],
        "open_hand": [(H, "R", "open", 0.0, 0.40, 0.1), (E, "rollR", 70.0, 0.1, 0.35, 1.0, 0.4), (E, "curlR", -0.2, 0.1, 0.3, 1.0, 0.4),
                      (H, "R", None, 1.50, 0.50, 0.0)],
        "shrug": [(E, "shrugL", 0.6, 0.0, 0.15, 0.40, 0.35), (E, "shrugR", 0.6, 0.0, 0.15, 0.40, 0.35),
                  (E, "rollR", 30.0, 0.0, 0.15, 0.40, 0.35)],
        # E4. The only time he looks down for long. The cigarette stays in the ashtray.
        "stub_cigarette": [(HOLD, 0.0, 2.3), (H, "R", "ashtray", 0.0, 0.50, 0.15), (O, "rollR", 20.0, 0.55, 0.75, 2.0),
                           (E, "leanFwd", 8.0, 0.0, 0.5, 1.2, 0.8), (E, "twist", 6.0, 0.0, 0.5, 1.2, 0.8),
                           (S, "cigOut", 1.0, 1.30, 0.1), (H, "R", None, 1.60, 0.60, 0.1)],
        "set_down_lighter": [(H, "L", "set", 0.0, 0.50, 0.15), (E, "leanFwd", 8.0, 0.0, 0.45, 0.30, 0.60),
                             (S, "lighterDown", 1.0, 0.50, 0.1), (H, "L", None, 0.90, 0.60, 0.1)],
        "still": [(HOLD, 0.0, 2.2)],
    },
}
# The same gesture when a prop is not where the script expects it. (suspect, gesture, prop that is set): steps.
OTHERWISE = {
    # No cigarette: he has put it out (E4). A breath out, sitting back; fingers tap the baize.
    ("enzo", "exhale_smoke", "cigOut"): [(E, "leanFwd", -2.0, 0.2, 0.5, 0.8, 0.8), (E, "breath", 0.6, 0.3, 0.2, 0.5, 0.6)],
    ("enzo", "tap_ash", "cigOut"): [(O, "liftR", 0.15, 0.1, 0.45, 4.4)],
    # The lighter is on the table: the hand goes to it first.
    ("enzo", "turn_lighter", "lighterDown"): [(H, "L", "set", 0.0, 0.35, 0.1), (E, "leanFwd", 8.0, 0.0, 0.35, 1.4, 0.6), (S, "lighterTurn", 1.0, 0.35, 1.4),
                                               (H, "L", None, 1.90, 0.45, 0.0)],
    ("enzo", "reach_lighter", "lighterDown"): [(H, "L", "set", 0.25, 0.30, 0.0), (E, "leanFwd", 8.0, 0.2, 0.30, 0.40, 0.50),
                                                (H, "L", None, 0.95, 0.50, 0.0)],
    ("enzo", "light_cigarette", "lighterDown"): [(S, "cigOut", 0.0, 0.0, 0.1), (H, "L", "set", 0.0, 0.30, 0.1), (E, "leanFwd", 8.0, 0.0, 0.25, 0.10, 0.50),
                                                  (S, "lighterDown", 0.0, 0.30, 0.05),
                                                  (H, "R", "mouth_r", 0.10, 0.50, 0.2), (H, "L", "mouth_l", 0.35, 0.50, 0.3),
                                                  (E, "flame", 1.0, 0.90, 0.05, 0.50, 0.05), (E, "ember", 1.0, 1.10, 0.2, 0.3, 0.4),
                                                  (H, "R", None, 1.60, 0.60, 0.1), (H, "L", None, 1.60, 0.60, 0.1),
                                                  (E, "smoke", 1.0, 2.30, 0.2, 0.5, 0.6)],
    ("enzo", "set_down_lighter", "lighterDown"): [(HOLD, 0.0, 1.0)],
    ("nico", "throw_letter", "letterDown"): [(H, "R", "throw", 0.0, 0.25, 0.2), (E, "leanFwd", 6.0, 0.0, 0.15, 0.30, 0.50),
                                             (H, "R", None, 0.60, 0.50, 0.0)],     # it is already down: he points at it
}
# Gestures that are the face's alone (face.GESTURE plays them).
FACE_ONLY = {"half_smile", "quick_smile", "small_smile", "hold_smile"}

# The jolt of being caught, below the neck: the shoulders, and a breath that stops. Scaled by the
# suspect's `leak` like the face's (casting.py).
FLINCH = [(E, "shrugL", 0.35, 0.0, 0.06, 0.12, 0.35), (E, "shrugR", 0.35, 0.0, 0.06, 0.12, 0.35),
          (E, "leanFwd", -3.0, 0.02, 0.08, 0.10, 0.40), (E, "breath", 0.6, 0.0, 0.15, 0.20, 0.50)]

# What they do when nothing is being asked of them. Never a written gesture, and never the hand,
# the place or the fingers of a tell (a test checks): a tell seen at random stops being a tell.
FIDGET = {
    "lucia": {"settle": [(E, "leanSide", 2.5, 0.0, 0.8, 1.5, 1.2), (E, "pelvisSide", 1.0, 0.0, 0.8, 1.5, 1.2)],
              "sigh": [(E, "breath", 0.7, 0.0, 0.9, 0.3, 1.2), (E, "shrugL", 0.08, 0.0, 0.9, 0.3, 1.2), (E, "shrugR", 0.08, 0.0, 0.9, 0.3, 1.2)],
              "fold_hands": [(E, "liftL", 0.25, 0.0, 0.5, 0.2, 0.6), (E, "curlL", 0.15, 0.3, 0.4, 2.5, 0.8)]},
    "nico": {"shift_weight": [(E, "pelvisSide", 4.0, 0.0, 0.7, 2.5, 0.9), (E, "leanSide", -2.0, 0.0, 0.7, 2.5, 0.9)],
             "shift_back": [(E, "pelvisSide", -4.0, 0.0, 0.7, 2.5, 0.9), (E, "leanSide", 2.0, 0.0, 0.7, 2.5, 0.9)],
             "roll_shoulders": [(E, "shrugL", 0.30, 0.0, 0.35, 0.15, 0.5), (E, "shrugR", 0.30, 0.12, 0.35, 0.15, 0.5)],
             "sigh": [(E, "breath", 0.8, 0.0, 0.6, 0.2, 0.9)]},
    "enzo": {"settle": [(E, "leanSide", -1.5, 0.0, 1.0, 2.0, 1.4)],
             "sigh": [(E, "breath", 0.5, 0.0, 1.0, 0.3, 1.4)],
             "drag": [(H, "R", "mouth_r", 0.0, 0.70, 0.2), (E, "ember", 1.0, 0.70, 0.2, 0.3, 0.3), (H, "R", None, 1.30, 0.80, 0.1),
                      (E, "smoke", 0.7, 1.80, 0.3, 0.6, 0.8)]},
}
NEEDS = {("enzo", "drag"): "cigOut"}        # a fidget that cannot be played once this prop is set

MODES = ("away", "listening")


def channels(suspect: str) -> list:
    """The curves of this suspect's body track, in the order they are sent."""
    out = list(CORE)
    for side in "RL":
        out += [f"{side}_{a}" for a in ANCHORS[suspect][side]] + [h + side for h in HAND]
    return out + PROPS[suspect]


def tells(suspect: str) -> set:
    """The gestures that give this suspect away: the lying gesture and the sore spots'."""
    from ..suspect_brain import case_data as case, voice as bible
    return {case.SUSPECTS[suspect]["gesture_lying"]} | {s["gesture"] for s in bible.VOICES[suspect]["sore_spots"]}


def _smooth(k: float) -> float:
    k = max(0.0, min(1.0, k))
    return k * k * (3 - 2 * k)


class Body:
    """One suspect's body, played forward in time. Not thread-safe: one caller."""

    def __init__(self, suspect: str, seed: int = 0, fps: int = FPS):
        self.suspect, self.fps = suspect, fps
        self.sides = CASTING[suspect]["face"]
        self.leak = self.sides["leak"]
        self.manner = MANNER[suspect]
        self.channels = channels(suspect)
        self.rng = random.Random(f"body:{suspect}:{seed}")
        self.t = 0.0
        self.mode, self.register, self.emotion = "away", "calm", "calm"
        self.gesture = None                         # the last written gesture, for anyone who asks
        rest = REST[suspect]
        self.w = {s: {a: (1.0 if a == rest[s] else 0.0) for a in ANCHORS[suspect][s]} for s in "RL"}
        self.goal = dict(rest)                      # where each hand is going, or is
        self.move = {"R": None, "L": None}          # (from weights, place, start, travel, lift)
        self.todo: list = []                        # hand moves still to come: (start, side, place, travel, lift)
        self.envs: list = []                        # (curve, amount, start, attack, hold, release)
        self.oscs: list = []                        # (curve, amount, start, seconds, hz)
        self.sets: list = []                        # (prop, from, to, start, seconds)
        self.kept = dict.fromkeys(KEPT & set(self.channels), 0.0)
        self.turn = 0.0                             # the lighter's turn: 0..1, and 1 is 0 again
        self.hold_until = 0.0
        self.busy_until = 0.0                       # a written gesture or a fidget is under way
        self.talk_until = 0.0
        self.accents: list = []
        self.quiet = 0.0                            # 1 = held still. Eased, so stillness does not snap
        self.lean = self.manner["lean"][1]
        self.fidget_at = self.rng.uniform(3.0, self.manner["fidget"])
        self.phase = self.rng.uniform(0, 6.28)

    # ------------------------------------------------------------- direction
    def attend(self, listening: bool) -> None:
        """The detective has sat down in front of this suspect, or has walked away."""
        self.mode = "listening" if listening else "away"

    def react(self, register: str | None = None, emotion: str | None = None, gesture: str | None = None,
              flinch: float = 0.0) -> None:
        """Change what the body is doing, from this moment. The same four things the face is told."""
        self.mode = "listening"                     # a question has been put: the interview is on
        if register in REGISTER:
            self.register = register
        if emotion in EMOTION:
            self.emotion = emotion
        if flinch > 0:
            self._play(FLINCH, flinch * self.leak)
        script = self.script(gesture)
        if script is not None:
            self.gesture = gesture
            self._clear()
            self._play(script, 1.0, delay=0.30 if flinch > 0 else 0.0, written=True)

    def script(self, gesture: str | None):
        """The steps of a gesture as it would be played now, or None if the body has no part in it."""
        steps = BODY[self.suspect].get(gesture)
        if steps is None:
            return None
        for (who, name, prop), other in OTHERWISE.items():
            if (who, name) == (self.suspect, gesture) and self.kept.get(prop, 0.0) > 0.5:
                return other
        return steps

    def speaking(self, seconds: float, accents=()) -> None:
        """The suspect will be talking for this long. `accents`: seconds into it of each stressed word."""
        start = max(self.talk_until, self.t)        # clips are made ahead of playback: add them up
        self.accents += [start + a for a in accents if 0 <= a <= seconds]
        self.talk_until = start + seconds

    def _clear(self) -> None:
        """A new gesture takes over: what the old one still meant to do with the hands is dropped,
        and any hand it left somewhere goes home, unless the new gesture wants it."""
        self.todo = []
        for side in "RL":
            if self.goal[side] != REST[self.suspect][side]:
                self._go(side, None, self.t, 0.45, 0.0)

    def _go(self, side, place, start, travel, lift) -> None:
        self.todo.append((start, side, place if place is not None else REST[self.suspect][side], max(0.05, travel), lift))
        self.todo.sort(key=lambda m: m[0])

    def _play(self, steps, scale: float, delay: float = 0.0, written: bool = False) -> float:
        t0, end = self.t + delay, self.t + delay
        for step in steps:
            kind = step[0]
            if kind == H:
                _, side, place, start, travel, lift = step
                self._go(side, place, t0 + start, travel, lift)
                end = max(end, t0 + start + travel)
            elif kind == E:
                _, curve, amount, start, attack, hold, release = step
                if isinstance(amount, tuple):
                    amount = amount[1] * self.sides[amount[0] + "_yaw"]
                self.envs.append((curve, amount * scale, t0 + start, attack, hold, release))
                end = max(end, t0 + start + attack + hold + release)
            elif kind == O:
                _, curve, amount, start, seconds, hz = step
                self.oscs.append((curve, amount * scale, t0 + start, seconds, hz))
                end = max(end, t0 + start + seconds)
            elif kind == S:
                _, prop, value, start, seconds = step
                self.sets.append((prop, None, value, t0 + start, max(0.01, seconds)))
                end = max(end, t0 + start + seconds)
            elif kind == HOLD:
                _, start, seconds = step
                self.hold_until = max(self.hold_until, t0 + start + seconds)
                end = max(end, t0 + start + seconds)
        self.busy_until = max(self.busy_until, end)
        return end

    # --------------------------------------------------------------- playing
    def chunk(self, seconds: float) -> Track:
        """The next `seconds` of body, continuing from where the last chunk ended."""
        frames = [self._frame() for _ in range(max(1, round(seconds * self.fps)))]
        return Track(list(self.channels), frames, self.fps)

    def _frame(self) -> list:
        dt, t, who = 1 / self.fps, self.t, self.suspect
        mood, reg = EMOTION[self.emotion], REGISTER[self.register]
        held = t < self.hold_until
        talking = t < self.talk_until
        busy = t < self.busy_until
        out = dict.fromkeys(self.channels, 0.0)

        # Posture: leaning in to listen, sitting back when left alone, and what the register does.
        want = self.manner["lean"][0 if self.mode == "listening" else 1]
        self.lean += (want - self.lean) * min(1.0, dt / 0.8)
        out["leanFwd"] = self.lean
        for curve, amount in STANCE[who].get(self.register, ()):
            out[curve] += amount

        # Never quite still, unless held. Stillness comes on and goes over a third of a second.
        self.quiet += ((1.0 if held else 0.0) - self.quiet) * min(1.0, dt / 0.33)
        sway = mood["sway"] * reg["sway"] * (1.0 - self.quiet)
        out["leanSide"] += sway * 1.2 * math.sin(t * 0.31 + self.phase)
        out["twist"] += sway * 1.5 * math.sin(t * 0.23 + self.phase * 2)
        out["leanFwd"] += sway * 0.8 * math.sin(t * 0.41 + self.phase * 3)
        if POSTURE[who] == "standing":
            out["pelvisSide"] += sway * 1.5 * math.sin(t * 0.19 + self.phase)

        # Talking: the body marks the stressed words, as much as this person's body ever does.
        while self.accents and self.accents[0] <= t:
            at = self.accents.pop(0)
            amount = self.manner["talk"] * (0.3 if self.register in ("caught", "cracking") else 1.0)
            if not held and t - at < 0.1:
                self.envs.append(("leanFwd", 2.2 * amount, t, 0.10, 0.05, 0.30))
                if self.goal["R"] == self.manner["hand"]:
                    self.envs.append(("rollR", 28.0 * amount, t, 0.09, 0.06, 0.28))
                    self.envs.append(("liftR", 0.35 * amount, t, 0.09, 0.04, 0.30))
        hand = self.manner["hand"]
        if hand and not self.todo:
            free = not busy and not held and self.register in ("calm", "evasive")
            if talking and free and self.goal["R"] is None:
                self._go("R", hand, t, 0.35, 0.1)
            elif self.goal["R"] == hand and not (talking and free):
                self._go("R", None, t, 0.50, 0.0)

        # A small movement now and then when nothing else is happening.
        if t >= self.fidget_at:
            every = self.manner["fidget"] * (2.5 if self.mode == "listening" else 1.0)
            self.fidget_at = t + max(2.0, self.rng.gauss(every, every * 0.3))
            names = [n for n in FIDGET[who] if self.kept.get(NEEDS.get((who, n)), 0.0) < 0.5]
            if names and not (busy or held or talking):
                self._play(FIDGET[who][self.rng.choice(names)], 1.0)

        # Hands: begin the moves whose time has come, then ease each hand toward where it is going.
        while self.todo and self.todo[0][0] <= t:
            start, side, place, travel, lift = self.todo.pop(0)
            self.move[side] = (dict(self.w[side]), place, start, travel, lift)
            self.goal[side] = place
        for side in "RL":
            if self.move[side]:
                was, place, start, travel, lift = self.move[side]
                k = _smooth((t - start) / travel)
                for a in self.w[side]:
                    self.w[side][a] = was[a] * (1 - k) + (k if a == place else 0.0)
                out["lift" + side] += lift * math.sin(math.pi * k)
                if k >= 1.0:
                    self.move[side] = None
            for a, v in self.w[side].items():
                out[f"{side}_{a}"] = v
            out["curl" + side] = CURL[who][side]

        # Written moves on top.
        alive = []
        for env in self.envs:
            curve, amount, start, attack, hold, release = env
            age = t - start
            if age > attack + hold + release:
                continue
            alive.append(env)
            if age < 0 or curve not in out:
                continue
            if age < attack:
                k = age / attack if attack else 1.0
            elif age < attack + hold:
                k = 1.0
            else:
                k = 1.0 - (age - attack - hold) / release if release else 0.0
            out[curve] += amount * _smooth(k)
        self.envs = alive
        alive = []
        for osc in self.oscs:
            curve, amount, start, seconds, hz = osc
            age = t - start
            if age > seconds:
                continue
            alive.append(osc)
            if age >= 0 and curve in out:
                fade = _smooth(min(age, seconds - age) / 0.15)          # in and out, so nothing snaps
                wave = math.sin(2 * math.pi * hz * age)
                out[curve] += amount * fade * (wave if curve in SIGNED else 0.5 * (1 - math.cos(2 * math.pi * hz * age)))
        self.oscs = alive

        # Props that change and stay changed.
        alive = []
        for i, (prop, was, to, start, seconds) in enumerate(self.sets):
            if t < start:
                alive.append(self.sets[i])
                continue
            if prop == "lighterTurn":
                self.turn = _smooth((t - start) / seconds) % 1.0 if t - start < seconds else 0.0
            else:
                if was is None:
                    was = self.kept.get(prop, 0.0)
                self.kept[prop] = was + (to - was) * _smooth((t - start) / seconds)
            if t - start < seconds:
                alive.append((prop, was, to, start, seconds))
        self.sets = alive
        for prop, v in self.kept.items():
            out[prop] = v
        if "lighterTurn" in out:
            out["lighterTurn"] = self.turn
        if out.get("cigOut", 0.0) > 0.5:                                # no cigarette: nothing glows or smokes
            out["ember"] = out["smoke"] = 0.0
            out["curlR"] = min(out["curlR"], 0.20)                      # and the hand that held it lies open

        self.t += dt
        return [_unit(ch, out[ch]) for ch in self.channels]


def _unit(curve: str, value: float) -> float:
    if curve in SIGNED:
        return max(0.0, min(1.0, 0.5 + value / (2 * SIGNED[curve])))
    return max(0.0, min(1.0, value))


def real(curve: str, unit: float) -> float:
    """Back from the 0..1 that is sent to degrees or centimetres. The Blueprint does the same sum."""
    return (unit - 0.5) * 2 * SIGNED[curve] if curve in SIGNED else unit


# ------------------------------------------------------------------ sending
WIDE = 25                           # two letters a value: 'AA' is 0.0, 'YY' is 1.0, 625 steps


def encode(track: Track) -> str:
    out = []
    for frame in track.frames:
        for v in frame:
            n = max(0, min(WIDE * WIDE - 1, round(v * (WIDE * WIDE - 1))))
            out.append(chr(65 + n // WIDE) + chr(65 + n % WIDE))
    return "".join(out)


def sample(curves: str, count: int, fps: int, seconds: float) -> list:
    """Every curve's value at a moment: the whole of the Blueprint's per-frame work.
    Frame `floor(seconds * fps)`, two letters a value: ((first - 65) * 25 + (second - 65)) / 624.
    Before the start it is the first frame; past the end the last one is held (never zero:
    zero on a signed curve is hard over to one side)."""
    frames = len(curves) // (2 * count)
    if frames == 0:
        return []
    at = max(0, min(frames - 1, int(seconds * fps))) * 2 * count
    return [((ord(curves[i]) - 65) * WIDE + ord(curves[i + 1]) - 65) / (WIDE * WIDE - 1) for i in range(at, at + 2 * count, 2)]


def decode(curves: str, suspect: str, fps: int = FPS) -> Track:
    names = channels(suspect)
    n = len(curves) // (2 * len(names))
    return Track(names, [sample(curves, len(names), fps, (i + 0.5) / fps) for i in range(n)], fps)


def accents(mouth: Track, least: float = 0.30, apart: float = 0.35) -> list:
    """Where the stressed words fall in a clip, read off its lip sync: the moments the jaw
    opens widest. Seconds from the start of the clip."""
    if "jawOpen" not in mouth.channels:
        return []
    i = mouth.channels.index("jawOpen")
    jaw = [f[i] for f in mouth.frames]
    out = []
    for n in range(1, len(jaw) - 1):
        if jaw[n] >= least and jaw[n] >= jaw[n - 1] and jaw[n] > jaw[n + 1]:
            at = n / mouth.fps
            if not out or at - out[-1] >= apart:
                out.append(at)
    return out


def hand_target(values: dict, side: str, places: dict, idle_hand: tuple) -> tuple:
    """Where a hand's wrist should be and how strongly, from one frame of the track: the reference
    for the Blueprint's sum. `values`: curve name to value at this moment. `places`: place name to
    (x, y, z) in the room, read from the Anchor_ marks. `idle_hand`: where the idle animation alone
    would have the wrist. Returns ((x, y, z), alpha): feed both to the hand's Two Bone IK."""
    weights = {name[2:]: v for name, v in values.items() if name.startswith(side + "_") and v > 0}
    total = sum(weights.values())
    if total <= 0:
        return tuple(idle_hand), 0.0
    at = [sum(w * places[a][i] for a, w in weights.items()) / total for i in range(3)]
    at[2] += LIFT_CM * values.get("lift" + side, 0.0)
    return tuple(at), min(1.0, total)
