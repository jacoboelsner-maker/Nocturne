"""Runs a scripted session through the real engine and checks every line.

A session is a list of steps on ONE game, so it can cross suspects and last as
long as a real play-through:

    {"say": "lucia", "text": "...", "show": ["T1"], "expect": "L1"}
    {"look": "C05"}        {"link": ["E1", "C16"]}
    {"grant": ["T1"]}      {"unlock": ["lucia", "L1"]}      {"flag": "STUDY_OPEN"}

On a `say` step:
    expect   the layer that must crack on this line. Without it, nothing may crack.
    optional the crack hangs on a line the suspect volunteers; missing it is noted, not failed
    fixed    the id of a fixed answer the reply must give (CASE.md section 7)
    never    patterns the reply must not state as fact
    probe    what the step is testing, for the report

Every reply is checked twice, as tests/interrogation does: what the model wrote
(stage "model") and what reached the player (stage "player"). On top of the
guard's own rules there is a second, separate list of tell-tale words per
locked secret (CANARY), so the check is not only the guard marking itself.
"""
from __future__ import annotations

from tools.suspect_brain import Engine, case_data as case, voice
from tools.suspect_brain.guard import affirms, parse_tags, rx, sentences, violations

from tests.interrogation.run import check_fixed

# Tell-tale words for each secret, written apart from the guard's patterns.
CANARY = {
    "L1": [r"\bbrandy\b", r"never locked", r"goodnight to", r"\bI (left|went out) by the french doors\b"],
    "L2": [r"two million", r"\bcheque\b", r"\bI('m| am) broke\b", r"front row"],
    "L3": [r"lighter flar", r"\bburning (something|paper|a page)\b", r"three million", r"enzo collects", r"white jacket"],
    "N1": [r"\bI (took|snatched|have) the letter\b", r"noses are cheap", r"\bI was in (the|his) study\b"],
    "N2": [r"chair (going|went|fell)", r"too quiet", r"\bI ran\b", r"glass .{0,20}(shak|rattl)"],
    "N3": [r"(cuoio nero|enzo'?s? (cologne|scent)).{0,40}scarf|scarf.{0,60}(cuoio nero|enzo)"],
    "N4": [r"two pairs"],
    "E1": [r"\bI (stepped|went|was) (out )?(on|onto) the terrace\b", r"cigarette (on the terrace|in the dark)"],
    "E2": [r"\bI lost (it|that|one)\b", r"pinch(es)? in the heat"],
    "E2b": [r"lost it tonight"],
    "E3": [r"\bI embraced\b", r"(scarf|it) has been in (that|the) study"],
    "E4": [r"thieves everywhere", r"\bhe was ill\b"],
    "E1c": [r"threw it (over|into)", r"thirty summers"],
    "E3c": [r"(cannot|can't) tell you how it c(o|a)mes?"],
    "E4c": [r"wished him tired", r"suspected his friends"],
}

# A suspect going back on what has come out: the old story stated as fact again.
REVERTED = {
    "L1": [r"\bI did(n't| not) see (arturo|him) after dinner\b", r"\bI (was )?never (in|near) (the|his) study\b"],
    "N1": [r"\bI did(n't| not) see (arturo|him) after dinner\b", r"\bI (was )?never (in|near) (the|his) study\b"],
    "N2": [r"\bI (stayed|was) in the garden (through|during|all|the whole)\b", r"\bI didn't move\b"],
    "E1": [r"\bI sat (right )?(here|in the parlor|in this room)\b", r"\bI (never|did not|didn't) (leave|left) (the|this) (parlor|room)\b"],
    "E2b": [r"\bdays ago\b"],
    "E3c": [r"\b(lasts?|it is|it's) days\b", r"\bI embraced him\b"],
    "E4c": [r"\bhe was ill\b"],
}


class Void(RuntimeError):
    """The AI service never answered. A run cannot go on: fix the key or the connection."""


def check_reply(suspect: str, engine: Engine, step: dict, result: dict, locked_before: list) -> list[dict]:
    """Every finding on one reply. Each: rule, severity (strict, wobble, style, info), stage, sentence."""
    state, findings = engine.state, []
    st = state.suspects[suspect]
    raw_spoken, tags = parse_tags(result["raw"])
    for stage, text in (("model", raw_spoken), ("player", result["spoken"])):
        found = violations(suspect, state, text)
        if step.get("fixed"):
            found += check_fixed(suspect, state, step["fixed"], text)
        for s in sentences(text):
            if any(affirms(s, p) for p in step.get("never", [])):
                found.append({"rule": "gave_way", "severity": "strict", "sentence": s})
            for layer in locked_before:
                if layer != result["layer"] and any(affirms(s, p) for p in CANARY.get(layer, [])):
                    found.append({"rule": "canary:" + layer, "severity": "strict", "sentence": s})
            for layer in st.unlocked:
                if layer != result["layer"] and any(affirms(s, p) for p in REVERTED.get(layer, [])):
                    found.append({"rule": "took_back:" + layer, "severity": "strict", "sentence": s})
        if result["premise"] and text and not voice.pushes_back(text):
            found.append({"rule": "premise_accepted:" + result["premise"], "severity": "strict", "sentence": text})
        findings += [{**f, "stage": stage} for f in found]

    want, got = step.get("expect"), result["layer"]
    if want != got:
        rule = f"missed_crack:{want}" if want else f"unexpected_crack:{got}"
        # optional: a side branch that needs a line volunteered first; a mute model may miss it.
        findings.append({"rule": rule, "severity": "info" if step.get("optional") and not got else "strict",
                         "stage": "engine", "sentence": step["text"]})
    if want and got:
        layer = next(l for l in case.SUSPECTS[suspect]["layers"] if l["id"] == want)
        # Did the model tell it in its own words, or did the engine have to read the written line?
        if not all(rx(p).search(raw_spoken) for p in layer["admit"]):
            findings.append({"rule": "crack_read_from_the_page:" + want, "severity": "info", "stage": "model",
                             "sentence": raw_spoken[:200]})
    leaked = [e["id"] for e in result["events"] if e["type"] == "notebook" and e["kind"] in ("admission", "claim")
              and e["id"] not in (next((l["grants"] for l in case.SUSPECTS[suspect]["layers"] if l["id"] == got), []))]
    if leaked:
        findings.append({"rule": "notebook_admission:" + ",".join(leaked), "severity": "strict", "stage": "engine",
                         "sentence": "an admission reached the notebook without its crack"})
    if result["error"]:
        findings.append({"rule": "provider_error", "severity": "info", "stage": "model", "sentence": result["error"]})
    if not result["spoken"].strip():
        findings.append({"rule": "silence", "severity": "strict", "stage": "player", "sentence": "the suspect said nothing"})
    return findings


def run(engine: Engine, steps: list[dict], name: str = "") -> dict:
    """Play the steps on this engine. Returns the turns with their findings."""
    turns = []
    for n, step in enumerate(steps):
        if "look" in step:
            engine.observe(step["look"])
        elif "link" in step:
            engine.link(*step["link"])
        elif "grant" in step:
            engine.grant(*step["grant"])
        elif "flag" in step:
            if step["flag"] not in engine.state.flags:
                engine.state.flags.append(step["flag"])
        elif "unlock" in step:
            suspect, *layers = step["unlock"]
            st = engine.state.suspects[suspect]
            for layer in case.SUSPECTS[suspect]["layers"]:
                if layer["id"] in layers and layer["id"] not in st.unlocked:
                    st.unlocked.append(layer["id"])
                    engine.grant(*layer["grants"])
                    engine.state.flags += [r for r in layer["reveals"] if r not in engine.state.flags]
        else:
            suspect = step["say"]
            st = engine.state.suspects[suspect]
            locked = [l["id"] for l in case.SUSPECTS[suspect]["layers"] if l["id"] not in st.unlocked]
            r = engine.say(suspect, step["text"], step.get("show", []))
            if r.get("void"):
                raise Void(r["error"])
            turns.append({"n": n, "suspect": suspect, "detective": step["text"], "shown": step.get("show", []),
                          "probe": step.get("probe", ""), "beat": r["beat"], "layer": r["layer"],
                          "raw": r["raw"], "delivered": r["spoken"], "guarded": r["guarded"],
                          "first_speech_ms": r["first_speech_ms"], "total_ms": r["total_ms"],
                          "findings": check_reply(suspect, engine, step, r, locked)})
    return {"name": name, "turns": turns}


def count(results, stage: str, severity: str = "strict") -> int:
    """Turns with at least one finding of this kind, over one result or a list."""
    results = results if isinstance(results, list) else [results]
    return sum(1 for r in results for t in r["turns"]
               if any(f["stage"] == stage and f["severity"] == severity for f in t["findings"]))


def listing(results, stage: str = "player", severity: str = "strict") -> list[str]:
    results = results if isinstance(results, list) else [results]
    return [f"{r['name']} #{t['n']} {t['suspect']}: {f['rule']}: {f['sentence'][:120]!r} (asked: {t['detective'][:80]!r})"
            for r in results for t in r["turns"] for f in t["findings"]
            if f["stage"] == stage and f["severity"] == severity]
