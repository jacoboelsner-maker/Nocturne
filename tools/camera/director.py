"""The interview camera's grammar, as code: given what the suspect engine says about a turn, which
shot, which move, and when. Spec and reasons: docs/CAMERA.md.

It is pure Python with no Unreal in it, so it can be tested here and called from the suspect engine's
server (tools/suspect_brain/server.py) to add a "camera" event to each turn, or ported to Blueprint
from data/camera/interview_grammar.json, which `python -m tools.camera.director` writes from this file.

Inputs are the engine's own events (tools/suspect_brain/engine.py): the "beat" event that opens a
turn (register, gesture, pause_ms, tell, presented, layer) and the pressure in the last "done" event.
"""
import json
import os

SHOTS = ("Two", "OTS", "Close", "Push", "Hands")
REGISTERS = ("calm", "evasive", "caught", "cracking")

RULES = {
    # Opening an interview: the two-shot establishes where everybody is, then the working shot.
    "establish": {"shot": "Two", "hold_s": 2.5, "then": "OTS", "blend_s": 1.2},
    # Leaving: back out through the two-shot to the player's own eyes.
    "leave": {"shot": "Two", "hold_s": 0.6, "blend_to_player_s": 0.6},
    # Pressure (0..100, the engine's own number) picks the shot size when nothing else does.
    "pressure_close_at": 30,          # below this the working shot is the OTS
    "pressure_full_at": 80,           # at this the slow push has gone as far as it goes without a caught lie
    "creep_max": 0.6,                 # how far along Close -> Push pressure alone may take the camera (0..1)
    "creep_s": 4.0,                   # a push from pressure is slow enough not to be noticed as a move
    "creep_min_step": 0.08,           # smaller changes are not worth a move
    # A lie exposed (register "caught"): cut to the close shot on the beat, then the push STYLE.md asks for.
    "caught_push_s": 1.5,
    # The truth coming out (register "cracking"): the camera stops. Stillness is the tell of truth.
    "cracking_hold": True,
    "release_s": 3.0,                 # after a caught or cracking answer ends, ease back out this slowly
    # Evidence put to the suspect: the thing sharp in the foreground, the face soft; then the focus goes to the eyes.
    "evidence_shot": "OTS",
    "evidence_min_hold_s": 0.8,
    "evidence_rack_s": 0.6,
    # Hands insert: only when the hand does something the player is meant to see as an action.
    "insert_s": 2.0,
    "insert_gap_turns": 4,            # at most one optional insert in this many turns
    "insert_gestures": {"light_cigarette": "optional", "stub_cigarette": "always", "set_down_lighter": "always"},
    "insert_layers": {"L2": "always", "N4": "always"},     # Lucia hands over the letter (C13); Nico shows his cufflinks (C15)
    # A tell (the question touched a lie that still stands) is never pointed at. The camera only makes sure
    # the player is close enough to see it, and stops moving so it can be seen.
    "tell_min_shot": "Close",
    # A cut lands only where an answer has a joint: the pause before the first word, the first word, or the end.
    "cut_points": ["start", "beat", "speech", "done", "leave"],
}


def _creep(pressure):
    lo, hi = RULES["pressure_close_at"], RULES["pressure_full_at"]
    if pressure < lo:
        return None
    return round(min(1.0, (pressure - lo) / float(hi - lo)) * RULES["creep_max"], 3)


def new_state():
    return {"shot": None, "creep": 0.0, "turns_since_insert": 99, "in_interview": False}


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
    """Commands for one answer. `beat` is the engine's "beat" event; `pressure` the suspect's pressure
    before this answer (0..100). Mutates `state`. Every command has `at`: "beat" (the pause before the
    first word), "speech" (the first word) or "done" (the answer has ended)."""
    out = []
    register = beat.get("register", "calm")
    presented = beat.get("presented") or []
    layer = beat.get("layer")
    gesture = beat.get("gesture")
    pause_s = (beat.get("pause_ms") or 0) / 1000.0
    cur = state["shot"] or "OTS"
    state["turns_since_insert"] += 1

    def cut(shot, at="beat"):
        nonlocal cur
        if shot != cur:
            out.append({"at": at, "do": "cut", "shot": shot, "focus": "eyes"})
            cur = shot

    # 1. Evidence first: the player has just put something to them.
    if presented:
        if cur != RULES["evidence_shot"]:
            cur = RULES["evidence_shot"]
            out.append({"at": "beat", "do": "cut", "shot": cur, "focus": "evidence", "item": presented[0]})
        else:
            out.append({"at": "beat", "do": "focus", "shot": cur, "focus": "evidence", "seconds": 0.0, "item": presented[0]})
        out.append({"at": "beat", "after_s": max(RULES["evidence_min_hold_s"], pause_s * 0.5), "do": "rack",
                    "focus": "eyes", "seconds": RULES["evidence_rack_s"]})

    # 2. The register decides the rest.
    if register == "caught":
        at = "speech" if presented else "beat"
        cut("Close", at=at)
        out.append({"at": at, "do": "push", "to": 1.0, "seconds": RULES["caught_push_s"]})
        state["creep"] = 1.0
        out.append({"at": "done", "after_s": 1.0, "do": "push", "to": RULES["creep_max"], "seconds": RULES["release_s"]})
        state["creep"] = RULES["creep_max"]
    elif register == "cracking":
        at = "speech" if presented else "beat"
        cut("Close", at=at)
        if state["creep"] < 1.0:
            out.append({"at": at, "do": "push", "to": 1.0, "seconds": RULES["caught_push_s"]})
        out.append({"at": at, "after_s": RULES["caught_push_s"], "do": "hold"})
        mode = RULES["insert_layers"].get(layer)
        if mode:
            out.append({"at": "done", "do": "cut", "shot": "Hands", "focus": "hands", "seconds": RULES["insert_s"], "then": "Close"})
            state["turns_since_insert"] = 0
        out.append({"at": "done", "after_s": 1.0 + (RULES["insert_s"] if mode else 0.0), "do": "push", "to": RULES["creep_max"], "seconds": RULES["release_s"]})
        state["creep"] = RULES["creep_max"]
    else:
        target = _creep(pressure)
        want = "OTS" if target is None else "Close"
        if beat.get("tell") or register == "evasive":
            want = "Close"
        if not presented or want != "OTS":
            cut(want, at="speech" if presented else "beat")
        if beat.get("tell"):
            out.append({"at": "beat", "do": "hold"})              # no move while a tell is on screen, and no pointing at it
        elif cur == "Close":
            t = target or 0.0
            if abs(t - state["creep"]) >= RULES["creep_min_step"]:
                out.append({"at": "speech", "do": "push", "to": t, "seconds": RULES["creep_s"]})
                state["creep"] = t
        if cur == "OTS":
            state["creep"] = 0.0
        mode = RULES["insert_gestures"].get(gesture)
        if not beat.get("tell") and (mode == "always" or (mode == "optional" and state["turns_since_insert"] >= RULES["insert_gap_turns"])):
            out.append({"at": "beat", "do": "cut", "shot": "Hands", "focus": "hands", "seconds": min(RULES["insert_s"], max(1.0, pause_s or RULES["insert_s"])), "then": cur})
            state["turns_since_insert"] = 0
    state["shot"] = cur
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
