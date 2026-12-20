"""The interview camera's grammar, as code: given what the suspect engine says about a turn, which
shot, which move, and when. Spec and reasons: docs/CAMERA.md.

It is pure Python with no Unreal in it, so it can be tested here and called from the suspect engine's
server (tools/suspect_brain/server.py) to add a "camera" event to each turn, or ported to Blueprint
from data/camera/interview_grammar.json, which `python -m tools.camera.director` writes from this file.

Inputs are the engine's own events (tools/suspect_brain/engine.py): the "beat" event that opens a
turn (beat, layer, presented) and the pressure in the last "done" event. The register, the gesture,
the pause and `tell` are in that event too and are not read: see RULES.
"""
import json
import os

SHOTS = ("Two", "OTS", "Close", "Push", "Hands")
REGISTERS = ("calm", "evasive", "caught", "cracking")

RULES = {
    # Opening an interview: the wide establishes where everybody is, then the working shot.
    "establish": {"shot": "Two", "hold_s": 2.5, "then": "OTS", "blend_s": 1.2},
    # Leaving: back out through the wide to the player's own eyes.
    "leave": {"shot": "Two", "hold_s": 0.6, "blend_to_player_s": 0.6},
    # Shot size comes from two things only: pressure (0..100, the engine's own number) and what the
    # player has just done. Never from the register and never from a tell: either would let the camera
    # say which questions touch a lie.
    "pressure_close_at": 30,          # below this the working shot is the OTS
    "pressure_full_at": 80,           # at this the slow push has gone as far as pressure alone takes it
    "creep_max": 0.6,                 # how far along Close -> Push pressure alone may take the camera (0..1)
    "creep_s": 4.0,                   # a push from pressure is slow enough not to be noticed as a move
    "creep_min_step": 0.08,           # smaller changes are not worth a move
    # Evidence the player holds and presents takes the answer close. A bluff (naming something not held) does
    # not: the engine only calls it a bluff when the words match a real clue, so reacting would confirm a guess.
    "close_on": ["evidence"],
    # An admission (the engine's "crack": a layer of the story giving way): cut close on the beat, then the
    # push STYLE.md asks for, then hold. Every admission by every suspect gets the same, true or not.
    "crack_push_s": 1.5,
    "release_s": 3.0,                 # one second after the answer ends, ease back out this slowly
    # Evidence put to the suspect: the thing sharp in the foreground, the face soft; then the focus goes to the eyes.
    "evidence_shot": "OTS",
    "evidence_hold_s": 0.8,           # fixed: it must not follow the engine's pause, which is longer on a sore question
    "evidence_rack_s": 0.6,
    # The hands insert: one admission per suspect is an action of the hand, and it is shown once the words are out.
    # L2: Lucia hands over the letter. N4: Nico shows his cufflinks. E4: Enzo puts out his cigarette.
    "insert_s": 2.0,
    "insert_layers": ["L2", "N4", "E4"],
    # While the camera moves in or out, the focus follows the eyes.
    "focus_tracks_eyes": True,
    # A cut lands only where an answer has a joint: the pause before the first word, the first word, or the end.
    # The one exception is the return from an insert, insert_s after the end.
    "cut_points": ["start", "beat", "speech", "done", "leave"],
}
# A tell (the engine's `tell`: the question touched a lie that still stands) and the register that goes
# with it are deliberately not read anywhere below.


def _creep(pressure):
    lo, hi = RULES["pressure_close_at"], RULES["pressure_full_at"]
    if pressure < lo:
        return None
    return round(min(1.0, (pressure - lo) / float(hi - lo)) * RULES["creep_max"], 3)


def new_state():
    return {"shot": None, "creep": 0.0, "in_interview": False}


def begin(state):
    """Commands for walking up to a suspect and starting to talk."""
    r = RULES["establish"]
    state.update(shot=r["then"], creep=0.0, in_interview=True)
    return [{"at": "start", "do": "cut", "shot": r["shot"], "focus": "eyes"},
            {"at": "start", "after_s": r["hold_s"], "do": "blend", "shot": r["then"], "seconds": r["blend_s"], "focus": "eyes"}]


def end(state):
    r = RULES["leave"]
    state.update(shot=None, creep=0.0, in_interview=False)
    return [{"at": "leave", "do": "cut", "shot": r["shot"], "focus": "eyes"},
            {"at": "leave", "after_s": r["hold_s"], "do": "blend_to_player", "seconds": r["blend_to_player_s"]}]


def turn(state, beat, pressure):
    """Commands for one answer. `beat` is the engine's "beat" event for this answer; `pressure` is the
    suspect's pressure as the last "done" event gave it, that is, before this answer (0 at first).
    Mutates `state`. Every command has `at`: "beat" (the pause before the first word), "speech" (the
    first word) or "done" (the answer has ended), and may have `after_s`, a delay from that point.
    A cut to Close carries `push_at`, where along Close -> Push the camera stands when it cuts in.
    Whoever plays the commands keeps two rules: a "speech" command waits until every "beat" command
    before it has finished, and a "done" event marked void (the AI service never answered) drops what
    is pending and puts `state` back as it was before the call."""
    out = []
    kind = beat.get("beat", "talk")
    presented = beat.get("presented") or []
    layer = beat.get("layer")
    cur = state["shot"] or "OTS"
    creep = state["creep"] if cur == "Close" else 0.0

    # 1. Evidence first: the player has just put something to them.
    if presented:
        if cur != RULES["evidence_shot"]:
            cur = RULES["evidence_shot"]              # creep is kept: the cut back to Close returns to where it was
            out.append({"at": "beat", "do": "cut", "shot": cur, "focus": "evidence", "item": presented[0]})
        else:
            out.append({"at": "beat", "do": "rack", "focus": "evidence", "seconds": 0.3, "item": presented[0]})
        out.append({"at": "beat", "after_s": RULES["evidence_hold_s"], "do": "rack",
                    "focus": "eyes", "seconds": RULES["evidence_rack_s"]})
    at = "speech" if presented else "beat"

    # 2. Size: an admission, something put to them, or pressure.
    target = _creep(pressure)
    close = bool(layer) or kind == "crack" or kind in RULES["close_on"] or target is not None
    if close and cur != "Close":
        cur = "Close"
        out.append({"at": at, "do": "cut", "shot": "Close", "focus": "eyes", "push_at": creep})
    elif not close and cur != "OTS":
        cur, creep = "OTS", 0.0
        out.append({"at": at, "do": "cut", "shot": "OTS", "focus": "eyes"})

    # 3. Movement.
    if layer or kind == "crack":
        out.append({"at": at, "do": "push", "to": 1.0, "seconds": RULES["crack_push_s"]})
        out.append({"at": at, "after_s": RULES["crack_push_s"], "do": "hold"})
        tail = 1.0
        if layer in RULES["insert_layers"]:
            out.append({"at": "done", "do": "cut", "shot": "Hands", "focus": "hands"})
            out.append({"at": "done", "after_s": RULES["insert_s"], "do": "cut", "shot": "Close", "focus": "eyes", "push_at": 1.0})
            tail += RULES["insert_s"]
        out.append({"at": "done", "after_s": tail, "do": "push", "to": RULES["creep_max"], "seconds": RULES["release_s"]})
        creep = RULES["creep_max"]
    elif cur == "Close":
        t = target or 0.0
        if abs(t - creep) >= RULES["creep_min_step"]:
            out.append({"at": "speech", "do": "push", "to": t, "seconds": RULES["creep_s"]})
            creep = t
    state["shot"], state["creep"] = cur, creep
    return out


def write_grammar(path=None):
    path = path or os.path.join(os.path.dirname(__file__), "..", "..", "data", "camera", "interview_grammar.json")
    doc = {"about": "The interview camera's rules, written from tools/camera/director.py. Do not edit by hand: "
                    "change that file and run `python -m tools.camera.director`. A test fails if the two differ.",
           "shots": list(SHOTS), "registers": list(REGISTERS), "rules": RULES}
    text = json.dumps(doc, indent=2, sort_keys=True) + "\n"
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    return text


if __name__ == "__main__":
    write_grammar()
