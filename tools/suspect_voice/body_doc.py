"""Writes data/animation/suspect_body.json: everything the Unreal side needs to play the body
track, as data. The animation blueprint's nodes, the variables, what the suspect's Blueprint
sums each tick, the curve lists and the face's curve names.

    python -m tools.suspect_voice.body_doc            write the file
    python -m tools.suspect_voice.body_doc --check    exit 1 if the file is out of date

Rerun after any change to body.py, face.py or visemes.py; a test compares.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

from ..suspect_brain import voice as bible
from . import body, face, visemes

OUT = Path(__file__).resolve().parents[2] / "data" / "animation" / "suspect_body.json"

# The animation blueprint ABP_Suspect_Body, one for all three. Nodes in the order they are chained,
# each feeding the next. "cs" = component space. Every input is a variable the suspect's Blueprint sets.
VARIABLES = {
    "BaseIdle": "AnimSequence: the standing idle underneath (body_values.py BASE_IDLE)",
    "PelvisOffset": "Vector, cs cm: hips to the seat (seated), plus pelvisFwd along the body's forward and pelvisSide to its left",
    "FootTargetL": "Vector, cs", "FootTargetR": "Vector, cs", "KneeTarget": "Vector, cs",
    "FootAlpha": "Float: 1, always. The feet are held where they stand or rest",
    "LeanFwd": "Float, degrees", "LeanSide": "Float, degrees", "Twist": "Float, degrees", "Breath": "Float 0..1",
    "ShrugL": "Float 0..1", "ShrugR": "Float 0..1",
    "HandTargetL": "Vector, cs", "HandTargetR": "Vector, cs", "HandAlphaL": "Float 0..1", "HandAlphaR": "Float 0..1",
    "ElbowTargetL": "Vector, cs: 30 cm out from the shoulder and 25 cm below it", "ElbowTargetR": "Vector, cs",
    "RollL": "Float, degrees", "RollR": "Float, degrees", "CurlL": "Float 0..1", "CurlR": "Float 0..1",
    "PinchL": "Float 0..1", "PinchR": "Float 0..1",
    "HeadYaw": "Float, degrees, from the FACE track", "HeadPitch": "Float, degrees", "HeadRoll": "Float, degrees",
}
NODES = [
    {"node": "Sequence Player", "sequence": "BaseIdle", "loop": True, "why": "the breathing and the small life of a standing idle"},
    {"node": "Local To Component"},
    {"node": "Transform (Modify) Bone", "bone": "pelvis", "translation": "PelvisOffset", "mode": "Add to Existing", "space": "Component",
     "why": "sits Lucia and Enzo down; Nico's shift of weight and his half step"},
    {"node": "Two Bone IK", "ik_bone": "foot_l", "effector": "FootTargetL", "effector_space": "Component", "joint_target": "KneeTarget",
     "alpha": "FootAlpha", "allow_stretching": False, "why": "the feet stay on the floor when the hips move: the legs fold by themselves"},
    {"node": "Two Bone IK", "ik_bone": "foot_r", "effector": "FootTargetR", "effector_space": "Component", "joint_target": "KneeTarget",
     "alpha": "FootAlpha", "allow_stretching": False},
    {"node": "Transform (Modify) Bone", "bone": "spine_01", "rotation": "(Roll=LeanSide/3, Pitch=LeanFwd/3, Yaw=Twist/3)", "mode": "Add to Existing", "space": "Component",
     "why": "the lean, shared between three bones so the back curves. Which of roll and pitch leans forward depends on the skeleton's axes: check with LeanFwd = 20"},
    {"node": "Transform (Modify) Bone", "bone": "spine_03", "rotation": "(Roll=LeanSide/3, Pitch=LeanFwd/3, Yaw=Twist/3)", "mode": "Add to Existing", "space": "Component"},
    {"node": "Transform (Modify) Bone", "bone": "spine_05", "rotation": "(Roll=LeanSide/3, Pitch=LeanFwd/3 - 1.5*Breath, Yaw=Twist/3)", "mode": "Add to Existing", "space": "Component",
     "why": "and a breath lifts the chest"},
    {"node": "Transform (Modify) Bone", "bone": "clavicle_l", "translation": "(0, 0, 3*ShrugL + 0.5*Breath)", "mode": "Add to Existing", "space": "Component"},
    {"node": "Transform (Modify) Bone", "bone": "clavicle_r", "translation": "(0, 0, 3*ShrugR + 0.5*Breath)", "mode": "Add to Existing", "space": "Component"},
    {"node": "Two Bone IK", "ik_bone": "hand_l", "effector": "HandTargetL", "effector_space": "Component", "joint_target": "ElbowTargetL",
     "alpha": "HandAlphaL", "allow_stretching": False, "why": "the hand goes where the track says; alpha 0 leaves the idle's own arm"},
    {"node": "Two Bone IK", "ik_bone": "hand_r", "effector": "HandTargetR", "effector_space": "Component", "joint_target": "ElbowTargetR",
     "alpha": "HandAlphaR", "allow_stretching": False},
    {"node": "Transform (Modify) Bone", "bone": "lowerarm_l", "rotation": "about the forearm's own long axis by RollL", "mode": "Add to Existing", "space": "Bone",
     "why": "the palm turns up. After the IK, so the wrist stays where it was put"},
    {"node": "Transform (Modify) Bone", "bone": "lowerarm_r", "rotation": "about the forearm's own long axis by RollR", "mode": "Add to Existing", "space": "Bone"},
    {"node": "Transform (Modify) Bone", "bone": "head", "rotation": "(Roll=HeadRoll, Pitch=HeadPitch, Yaw=HeadYaw)", "mode": "Add to Existing", "space": "Component",
     "why": "the face track's head (docs/VOICE_PIPELINE.md, step 11)"},
    {"node": "Component To Local"},
    {"node": "Layered blend per bone", "optional": True, "layers": [
        {"pose": "a closed hand from the free 60 Finger Poses pack", "branch": "hand_l", "weight": "CurlL"},
        {"pose": "the same", "branch": "hand_r", "weight": "CurlR"},
        {"pose": "thumb to fingertips", "branch": "hand_l", "weight": "PinchL"},
        {"pose": "the same", "branch": "hand_r", "weight": "PinchR"}],
     "why": "fingers. Leave it out until the pack is in the project: the hands then keep the idle's fingers"},
    {"node": "Output Pose"},
]
# What BP_Suspect does each tick with one frame of the body track (body.sample and body.hand_target are the reference).
TICK = [
    "Read one frame: frame = floor((now - BodyStart) * fps), held at the last frame; `count` values of two letters each, value = ((first - 65) * 25 + (second - 65)) / 624.",
    "A signed curve: real = (value - 0.5) * 2 * range (the `signed` table). The others are used as they are.",
    "Ease every value toward what was read (FInterp To, speed 25), so thirty frames a second look smooth at sixty.",
    "For each hand: total = the sum of its place weights. HandAlpha = min(1, total). HandTarget = the weighted mean of the Anchor_ marks' locations (weights / total), raised by lift * lift_cm, turned into the Body mesh's component space.",
    "PelvisOffset = (seated: the Seat_ mark minus where the idle has the pelvis, read once at BeginPlay) + forward * pelvisFwd + left * pelvisSide.",
    "FootTarget: seated, the Foot_ marks. Standing, where the idle has each foot at BeginPlay; the right one moved forward by stepR * step_cm and lifted by 5 * sin(pi * stepR) cm.",
    "Props: a prop is in its hand while its curve is below 0.5, otherwise at its Prop_ mark. lighterTurn turns the lighter once end over end (0 and 1 are the same way up). flame, ember and smoke are levels 0..1 for the lighter's flame, the cigarette's glow and a breath of smoke.",
    "When less than half a second of body is left, GET /face?game=..&suspect=..&ms=2000&body=1 and append both tracks. Ask then and not sooner: the helper works out what the game has shown from the clock.", "A `body` on any event (a beat, a say, tags) has flush true: it replaces the track and sets BodyStart to now. It was made from the moment the game had reached, so the join does not jump.",
    "On opening an interview call /face once with &attend=1, on closing it with &attend=0.",
]
# The face and mouth curves, and the MetaHuman (ARKit) curves each one drives (docs/VOICE_PIPELINE.md section 4).
PAIRS = ["browDown", "browOuterUp", "eyeBlink", "eyeWide", "eyeSquint", "cheekSquint", "noseSneer", "mouthSmile", "mouthFrown", "mouthDimple",
         "mouthStretch", "mouthUpperUp", "mouthLowerDown", "mouthPress"]


def drives(curve: str) -> list:
    if curve in PAIRS:
        return [curve + "Left", curve + "Right"]
    if curve == "gazeYaw":
        return ["eyeLookOutLeft", "eyeLookInRight", "eyeLookInLeft", "eyeLookOutRight"]
    if curve == "gazePitch":
        return ["eyeLookUpLeft", "eyeLookUpRight", "eyeLookDownLeft", "eyeLookDownRight"]
    if curve in ("headYaw", "headPitch", "headRoll"):
        return ["(the head bone, in the body graph)"]
    return [curve]


def seconds(steps) -> float:
    end = 0.0
    for s in steps:
        if s[0] == body.H:
            end = max(end, s[3] + s[4])
        elif s[0] == body.E:
            end = max(end, s[3] + s[4] + s[5] + s[6])
        elif s[0] in (body.O, body.S):
            end = max(end, s[3] + s[4])
        elif s[0] == body.HOLD:
            end = max(end, s[1] + s[2])
    return round(end, 2)


def build() -> dict:
    suspects = {}
    for who in body.ANCHORS:
        gestures = {}
        for g in bible.gestures(who):
            steps = body.BODY[who].get(g)
            gestures[g] = {"body": steps is not None, "face": g in face.GESTURE,
                           "seconds": seconds(steps) if steps else 0.0,
                           "hands": sorted({s[1] for s in steps or () if s[0] == body.H}),
                           "places": sorted({s[2] for s in steps or () if s[0] == body.H and s[2]})}
        suspects[who] = {
            "posture": body.POSTURE[who], "count": len(body.channels(who)), "curves": body.channels(who),
            "places": body.ANCHORS[who], "rest": body.REST[who], "props": body.PROPS[who],
            "gestures": gestures, "fidgets": sorted(body.FIDGET[who]),
        }
    return {
        "about": "Written by `python -m tools.suspect_voice.body_doc`. Do not edit by hand. Guide: docs/ANIMATION.md.",
        "fps": body.FPS, "letters_per_value": 2, "levels": body.WIDE * body.WIDE,
        "signed": body.SIGNED, "lift_cm": body.LIFT_CM, "step_cm": body.STEP_CM, "kept_props": sorted(body.KEPT),
        "suspects": suspects,
        "blueprint": {"asset": "/Game/Nocturne/Characters/Animation/ABP_Suspect_Body", "variables": VARIABLES, "nodes": NODES, "tick": TICK},
        "face": {"letters_per_value": 1, "levels": visemes.LEVELS + 1,
                 "mouth": {c: drives(c) for c in visemes.MOUTH}, "face": {c: drives(c) for c in face.FACE},
                 "signed": face.SIGNED},
    }


def text() -> str:
    return json.dumps(build(), indent=1, ensure_ascii=False) + "\n"


if __name__ == "__main__":
    if "--check" in sys.argv:
        sys.exit(0 if OUT.exists() and OUT.read_text(encoding="utf-8") == text() else 1)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(text(), encoding="utf-8", newline="\n")
    print("wrote", OUT)
