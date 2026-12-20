"""The face around the words: blinks, eyes, brows, head, and the flinch when caught.

The engine names a register, an emotion and a gesture for every turn before the
model has answered (docs/VOICES.md). This file turns those into a moving face,
made up moment by moment so it never loops: an expression that settles in,
blinks at a human rate, eyes that hold the detective or slide away, a head that
is never quite still, and short written reactions on top (a glance at the
terrace, a smile held a beat too long, the jolt of being caught).

It is sent to the game the same way as the lip sync (visemes.Track): one letter
per curve per frame. The game plays it; all the judgement is here, where it can
be tested without Unreal.

Standard library only.
"""
from __future__ import annotations

import math
import random

from .casting import CASTING
from .visemes import FPS, Track

FACE = ["browInnerUp", "browDown", "browOuterUp", "eyeBlink", "eyeWide", "eyeSquint", "cheekSquint", "noseSneer",
        "mouthSmile", "mouthFrown", "mouthDimple", "gazeYaw", "gazePitch", "headYaw", "headPitch", "headRoll"]
SIGNED = {"gazeYaw": 30.0, "gazePitch": 30.0, "headYaw": 15.0, "headPitch": 15.0, "headRoll": 15.0}
# A signed curve is sent as 0..1 with 0.5 in the middle: degrees = (value - 0.5) * 2 * range.
# Yaw is positive to the suspect's left, pitch positive is up, roll positive tips the head to their left.

# Expression, and how the eyes and head behave under it.
#   blink    seconds between blinks, on average
#   contact  how much of the time the eyes stay on the detective
#   sway     how much the head moves
EMOTION = {
    "calm":      {"pose": {}, "blink": 4.0, "contact": 0.80, "sway": 0.6},
    "amused":    {"pose": {"mouthSmile": 0.35, "cheekSquint": 0.25, "browOuterUp": 0.10}, "blink": 3.6, "contact": 0.85, "sway": 0.8},
    "warm":      {"pose": {"mouthSmile": 0.30, "cheekSquint": 0.15, "browInnerUp": 0.10}, "blink": 4.0, "contact": 0.90, "sway": 0.6},
    "bitter":    {"pose": {"mouthFrown": 0.25, "noseSneer": 0.20, "browDown": 0.20, "mouthDimple": 0.20}, "blink": 3.2, "contact": 0.60, "sway": 0.9},
    "guarded":   {"pose": {"eyeSquint": 0.20, "browDown": 0.15, "mouthDimple": 0.25}, "blink": 3.0, "contact": 0.60, "sway": 0.5},
    "defensive": {"pose": {"browDown": 0.30, "eyeSquint": 0.15, "mouthFrown": 0.15, "headPitch": 3.0}, "blink": 2.2, "contact": 0.40, "sway": 1.3},
    "cold":      {"pose": {"eyeSquint": 0.15, "mouthDimple": 0.20, "browDown": 0.10}, "blink": 6.5, "contact": 1.00, "sway": 0.15},
    "angry":     {"pose": {"browDown": 0.60, "noseSneer": 0.30, "eyeSquint": 0.30, "mouthFrown": 0.30}, "blink": 3.0, "contact": 0.85, "sway": 1.1},
    "furious":   {"pose": {"browDown": 0.85, "noseSneer": 0.50, "eyeWide": 0.25, "mouthFrown": 0.40}, "blink": 2.6, "contact": 0.90, "sway": 1.6},
    "afraid":    {"pose": {"browInnerUp": 0.60, "eyeWide": 0.35, "mouthFrown": 0.15}, "blink": 2.0, "contact": 0.50, "sway": 0.5},
    "ashamed":   {"pose": {"browInnerUp": 0.35, "mouthFrown": 0.30, "headPitch": -8.0, "gazePitch": -12.0}, "blink": 3.0, "contact": 0.10, "sway": 0.3},
    "caught":    {"pose": {"eyeWide": 0.30, "browInnerUp": 0.30, "mouthDimple": 0.30}, "blink": 5.0, "contact": 0.90, "sway": 0.1},
    "shaken":    {"pose": {"browInnerUp": 0.50, "eyeWide": 0.20, "mouthFrown": 0.20}, "blink": 1.8, "contact": 0.40, "sway": 0.6},
    "focused":   {"pose": {"browDown": 0.25, "eyeSquint": 0.25}, "blink": 6.0, "contact": 0.70, "sway": 0.3},
    "grieving":  {"pose": {"browInnerUp": 0.55, "mouthFrown": 0.35, "eyeSquint": 0.10, "headPitch": -4.0}, "blink": 3.0, "contact": 0.50, "sway": 0.3},
    "cracked":   {"pose": {"mouthFrown": 0.20, "browInnerUp": 0.20}, "blink": 5.0, "contact": 0.30, "sway": 0.1},
    "puzzled":   {"pose": {"browDown": 0.20, "browOuterUp": 0.25, "eyeSquint": 0.10, "headRoll": 5.0}, "blink": 3.5, "contact": 0.80, "sway": 0.6},
}
REGISTER = {"calm": {"contact": 1.0, "sway": 1.0}, "evasive": {"contact": 0.8, "sway": 1.1},
            "caught": {"contact": 1.1, "sway": 0.4}, "cracking": {"contact": 0.9, "sway": 0.5}}

# The part of each gesture the face can play. The rest (hands, lighter, glass, posture)
# belongs to the body animation of the same name. Every entry is a list of moves:
#   (curve, amount, start s, attack s, hold s, release s)
# "terrace" and "door" amounts are multiplied by which side they are on for that suspect.
T, D = "terrace", "door"
GESTURE = {
    "glance_terrace":   [("gazeYaw", (T, 24), 0.05, 0.07, 0.55, 0.12), ("headYaw", (T, 5), 0.10, 0.25, 0.40, 0.40)],
    "glance_door":      [("gazeYaw", (D, 24), 0.05, 0.07, 0.50, 0.12), ("headYaw", (D, 6), 0.10, 0.25, 0.35, 0.40)],
    "look_away":        [("gazeYaw", (D, 16), 0.0, 0.10, 1.40, 0.30), ("gazePitch", -8, 0.0, 0.10, 1.40, 0.30), ("headYaw", (D, 4), 0.1, 0.4, 1.0, 0.5)],
    "look_floor":       [("gazePitch", -20, 0.0, 0.10, 1.30, 0.25), ("headPitch", -7, 0.05, 0.35, 1.00, 0.50)],
    "quick_look_up":    [("gazePitch", -18, 0.0, 0.08, 0.35, 0.06), ("eyeWide", 0.25, 0.45, 0.06, 0.30, 0.30)],
    "level_stare":      [("HOLD", 1.0, 0.0, 0.0, 2.6, 0.0), ("eyeSquint", 0.12, 0.0, 0.3, 2.0, 0.6)],
    "meet_eyes":        [("HOLD", 1.0, 0.0, 0.0, 2.6, 0.0)],
    "still":            [("HOLD", 1.0, 0.0, 0.0, 2.2, 0.0)],
    "freeze":           [("HOLD", 1.0, 0.0, 0.0, 1.6, 0.0), ("eyeWide", 0.30, 0.0, 0.06, 0.6, 0.6)],
    "close_eyes":       [("eyeBlink", 1.0, 0.10, 0.18, 1.40, 0.30)],
    "smell_eyes_closed": [("eyeBlink", 1.0, 0.10, 0.20, 2.20, 0.35), ("headPitch", 3, 0.1, 0.5, 1.8, 0.6)],
    "sniff_air":        [("noseSneer", 0.35, 0.0, 0.10, 0.25, 0.25), ("headPitch", 3, 0.0, 0.15, 0.25, 0.4)],
    "quick_smile":      [("mouthSmile", 0.55, 0.0, 0.07, 0.30, 0.25), ("cheekSquint", 0.15, 0.0, 0.07, 0.25, 0.25)],
    "half_smile":       [("mouthSmile", 0.30, 0.0, 0.35, 1.20, 0.80)],
    "small_smile":      [("mouthSmile", 0.22, 0.0, 0.40, 1.50, 0.90)],
    "hold_smile":       [("mouthSmile", 0.35, 0.0, 0.25, 1.90, 0.50)],      # a beat too long, and it never reaches the eyes
    "tilt_head":        [("headRoll", 6, 0.0, 0.35, 1.20, 0.60)],
    "lean_in":          [("headPitch", -3, 0.0, 0.40, 1.50, 0.80)],
    "half_rise":        [("headPitch", 5, 0.0, 0.20, 0.40, 0.50), ("eyeWide", 0.20, 0.0, 0.10, 0.40, 0.40)],
    "exhale_smoke":     [("eyeBlink", 0.45, 0.20, 0.25, 0.60, 0.40), ("headPitch", 3, 0.1, 0.4, 0.6, 0.6)],
    "shrug":            [("browOuterUp", 0.40, 0.0, 0.15, 0.40, 0.35), ("browInnerUp", 0.30, 0.0, 0.15, 0.40, 0.35), ("mouthFrown", 0.20, 0.0, 0.15, 0.40, 0.35)],
    "stub_cigarette":   [("gazePitch", -22, 0.0, 0.15, 2.00, 0.30), ("headPitch", -8, 0.05, 0.4, 1.8, 0.6), ("HOLD", 1.0, 0.0, 0.0, 2.3, 0.0)],
    "set_down_lighter": [("gazePitch", -18, 0.0, 0.15, 1.00, 0.30), ("headPitch", -5, 0.05, 0.4, 0.8, 0.5)],
    "reach_lighter":    [("gazePitch", -10, 0.25, 0.10, 0.30, 0.12)],
    "show_wrists":      [("gazePitch", -15, 0.0, 0.12, 0.70, 0.20), ("browInnerUp", 0.35, 0.0, 0.2, 0.9, 0.5)],
    "throw_letter":     [("browDown", 0.30, 0.0, 0.08, 0.50, 0.40), ("headPitch", -4, 0.0, 0.10, 0.30, 0.40)],
    "touch_earring":    [("gazeYaw", (D, 9), 0.10, 0.10, 0.45, 0.15), ("headRoll", 3, 0.0, 0.30, 0.60, 0.50)],
    "rub_fingertips":   [("gazePitch", -12, 0.05, 0.10, 0.60, 0.15)],
    "bite_nail":        [("gazePitch", -6, 0.0, 0.15, 0.50, 0.20)],
}
# Gestures with nothing for the face to do: hands and props only.
# The camera work (PR 20) has the suspects standing, so three body gestures were renamed in voice.py:
# turn_glass -> smooth_gown, hands_on_knees -> hands_still, half_rise -> step_forward. The old names stay
# so nothing that still sends them goes without a face.
BODY_ONLY = {"turn_glass", "smooth_gown", "lower_hand", "hands_on_knees", "hands_still", "turn_lighter", "light_cigarette",
             "tap_ash", "open_hand"}
GESTURE["step_forward"] = GESTURE["half_rise"]

# The jolt of being caught: over in half a second, and the same in every face. How much
# shows is the suspect's `leak` (casting.py): Nico cannot hide it, Enzo's is the size of a breath.
FLINCH = [("eyeWide", 0.70, 0.0, 0.05, 0.10, 0.22), ("browInnerUp", 0.50, 0.0, 0.06, 0.14, 0.30),
          ("headPitch", 3.5, 0.02, 0.08, 0.10, 0.35), ("eyeBlink", 1.0, 0.24, 0.05, 0.03, 0.12),
          ("gazePitch", -9, 0.30, 0.06, 0.25, 0.20)]
BLINK = [0.55, 1.0, 1.0, 0.7, 0.4, 0.15]            # one blink, frame by frame at 30 a second


class Face:
    """One suspect's face, played forward in time. Not thread-safe: one caller."""

    def __init__(self, suspect: str, seed: int = 0, fps: int = FPS):
        self.suspect, self.fps = suspect, fps
        self.sides = CASTING[suspect]["face"]
        self.leak = self.sides["leak"]
        self.contact = {r: v["contact"] for r, v in CASTING[suspect]["registers"].items() if "contact" in v}
        self.rng = random.Random(f"{suspect}:{seed}")
        self.t = 0.0
        self.emotion, self.register = "calm", "calm"
        self.pose = dict.fromkeys(FACE, 0.0)        # the settled expression, in real units
        self.moves: list = []                       # written reactions under way
        self.hold_until = 0.0                       # eyes locked on the detective, head still
        self.blink_at, self.blink_i = self.rng.uniform(0.5, 2.5), None
        self.gaze, self.gaze_until = (0.0, 0.0), 0.0
        self.head = [0.0, 0.0]                      # how far the head has followed the eyes
        self.talk_until = 0.0
        self.phase = self.rng.uniform(0, 6.28)

    # ------------------------------------------------------------- direction
    def react(self, register: str | None = None, emotion: str | None = None, gesture: str | None = None,
              flinch: float = 0.0) -> None:
        """Change what the face is doing, from this moment."""
        if register in REGISTER:
            self.register = register
        if emotion in EMOTION:
            self.emotion = emotion
        if flinch > 0:
            self._play(FLINCH, flinch * self.leak)
            self.gaze, self.gaze_until = (0.0, 0.0), self.t + 0.9
        if gesture in GESTURE:
            self._play(GESTURE[gesture], 1.0, delay=0.30 if flinch > 0 else 0.0)

    def speaking(self, seconds: float) -> None:
        """The suspect will be talking for this long: livelier brows and head."""
        self.talk_until = max(self.talk_until, self.t) + seconds     # clips are made ahead of playback: add them up

    def _play(self, moves, scale: float, delay: float = 0.0) -> None:
        for curve, amount, start, attack, hold, release in moves:
            if isinstance(amount, tuple):
                amount = amount[1] * self.sides["terrace_yaw" if amount[0] == T else "door_yaw"]
            if curve == "HOLD":
                self.hold_until = max(self.hold_until, self.t + delay + start + hold)
                continue
            self.moves.append((curve, amount * scale, self.t + delay + start, attack, hold, release))

    # --------------------------------------------------------------- playing
    def chunk(self, seconds: float) -> Track:
        """The next `seconds` of face, continuing from where the last chunk ended."""
        frames = [self._frame() for _ in range(max(1, round(seconds * self.fps)))]
        return Track(list(FACE), frames, self.fps)

    def _frame(self) -> list:
        dt, t = 1 / self.fps, self.t
        mood, reg = EMOTION[self.emotion], REGISTER[self.register]
        held = t < self.hold_until
        talking = t < self.talk_until

        # The expression settles in over a third of a second.
        ease = min(1.0, dt / 0.30)
        for ch in FACE:
            self.pose[ch] += (mood["pose"].get(ch, 0.0) - self.pose[ch]) * ease
        out = dict(self.pose)

        # Eyes: hold the detective, or slide away and come back. Eyes jump; they do not glide.
        if held:
            self.gaze, self.gaze_until = (0.0, 0.0), max(self.gaze_until, self.hold_until)
        elif t >= self.gaze_until:
            contact = self.contact.get(self.register)       # the voice bible may fix it ("he never looks away")
            if contact is None:
                contact = max(0.0, min(1.0, mood["contact"] * reg["contact"]))
            if self.gaze == (0.0, 0.0) and self.rng.random() > contact:
                side = self.rng.choice((-1, 1))
                self.gaze = (side * self.rng.uniform(7, 15), self.rng.uniform(-8, -2))
                self.gaze_until = t + self.rng.uniform(0.4, 1.2)
                if self.rng.random() < 0.5:
                    self.blink_at = min(self.blink_at, t + 0.03)     # people blink as they look away
            else:
                self.gaze = (0.0, 0.0)
                self.gaze_until = t + self.rng.uniform(1.4, 3.8) * (0.6 + contact)
        jitter = 0.0 if held else 0.6
        out["gazeYaw"] += self.gaze[0] + self.rng.uniform(-jitter, jitter)
        out["gazePitch"] += self.gaze[1] + self.rng.uniform(-jitter, jitter) * 0.5

        # Head: follows the eyes a little and late, and is never quite still.
        follow = min(1.0, dt / 0.45)
        self.head[0] += (self.gaze[0] * 0.25 - self.head[0]) * follow
        self.head[1] += (self.gaze[1] * 0.20 - self.head[1]) * follow
        sway = 0.0 if held else mood["sway"] * reg["sway"] * (1.5 if talking else 1.0)
        out["headYaw"] += self.head[0] + sway * 1.1 * math.sin(t * 0.83 + self.phase)
        out["headPitch"] += self.head[1] + sway * 0.8 * math.sin(t * 1.31 + self.phase * 2) \
            + (sway * 0.9 * math.sin(t * 5.2 + self.phase) if talking else 0.0)
        out["headRoll"] += sway * 0.6 * math.sin(t * 0.47 + self.phase * 3)
        if talking:
            out["browInnerUp"] += 0.06 * (1 + math.sin(t * 2.3 + self.phase))

        # Blinks. Held eyes blink half as often: a stare is noticed.
        if self.blink_i is None and t >= self.blink_at:
            self.blink_i = 0
        if self.blink_i is not None:
            step = self.blink_i * 30 / self.fps
            out["eyeBlink"] = max(out["eyeBlink"], BLINK[min(len(BLINK) - 1, int(step))])
            self.blink_i += 1
            if step >= len(BLINK) - 1:
                self.blink_i = None
                every = mood["blink"] * (2.0 if held else 1.0) * (0.85 if talking else 1.0)
                self.blink_at = t + max(0.6, self.rng.gauss(every, every * 0.35))

        # Written reactions on top.
        alive = []
        for move in self.moves:
            curve, amount, start, attack, hold, release = move
            age = t - start
            if age > attack + hold + release:
                continue
            alive.append(move)
            if age < 0:
                continue
            if age < attack:
                k = age / attack if attack else 1.0
            elif age < attack + hold:
                k = 1.0
            else:
                k = 1.0 - (age - attack - hold) / release if release else 0.0
            k = k * k * (3 - 2 * k)                                 # ease in and out
            if curve == "eyeBlink":
                out[curve] = max(out[curve], amount * k)
            else:
                out[curve] += amount * k
        self.moves = alive
        if out["eyeBlink"] > 0.5:
            out["eyeWide"] = 0.0

        self.t += dt
        return [_unit(ch, out[ch]) for ch in FACE]


def _unit(curve: str, value: float) -> float:
    if curve in SIGNED:
        return max(0.0, min(1.0, 0.5 + value / (2 * SIGNED[curve])))
    return max(0.0, min(1.0, value))


def degrees(curve: str, unit: float) -> float:
    """Back from the 0..1 that is sent to real degrees. The Blueprint does the same sum."""
    return (unit - 0.5) * 2 * SIGNED[curve]


def flinch_for(beat: dict) -> float:
    """How hard a turn's first reaction hits, from the engine's beat event."""
    if beat.get("beat") == "crack":
        return 1.0
    if beat.get("register") == "caught":
        return 0.8
    if beat.get("tell"):
        return 0.45
    return 0.0
