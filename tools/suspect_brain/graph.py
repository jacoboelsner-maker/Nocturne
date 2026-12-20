"""The reveal graph in motion: what the player can usefully do next, and a bot
that plays the whole case by doing it.

Nothing here holds case facts. It reads the same rules the game runs on
(case_data.OBSERVE, the suspects' layers and volunteered lines, LINKS) and
drives a real Engine, so what the bot can reach is what a player can reach.

    from tools.suspect_brain import Engine, graph
    steps = graph.play(Engine(provider))        # every step, in order, for the log

Used by tests/test_case_loop.py and by `python -m tests.playthrough`.
"""
from __future__ import annotations

import random

from . import case_data as case

# A plain question that draws out each thing a suspect will volunteer.
ASK = {
    "B_LUCIA": "Where were you during the blackout?",
    "B_NICO": "Where were you during the blackout?",
    "B_ENZO": "Where were you during the blackout?",
    "T1": "Did you notice anyone else tonight?",
    "C02": "Which card did you draw tonight?",
    "C04": "Did anything odd happen at dinner?",
    "F_LUCIA_NOT_ILL": "Was Arturo ill?",
    "F_NICO_NOT_ILL": "Was Arturo ill?",
    "F_LUCIA_GOLD": "Which cufflinks did Enzo wear at dinner, the gold ones?",
    "F_NICO_SCENT": "How long does a scent last on silk?",
}
CONFRONT = "What do you say to this?"


def available(engine) -> list[dict]:
    """Every action that would put something new in the notebook right now."""
    st, out = engine.state, []
    for item, rule in case.OBSERVE.items():
        if not st.has(item) and all(st.token_true(n, "lucia") for n in rule.get("needs", [])):
            out.append({"do": "look", "item": item})
    for suspect, sheet in case.SUSPECTS.items():
        for v in sheet["volunteer"]:
            # Something already held is still worth asking for when the asking itself counts:
            # the Assassin's card must be put to Enzo, not only seen on the table (D42).
            unasked = case.ITEMS[v["item"]].get("asked") and v["item"] not in st.suspects[suspect].asked + st.suspects[suspect].shown
            if (not st.has(v["item"]) or unasked) and st.when(v.get("when"), suspect) and v["item"] in ASK:
                out.append({"do": "ask", "suspect": suspect, "item": v["item"], "text": ASK[v["item"]]})
        for item in list(st.notebook):
            beat = engine.resolve(suspect, CONFRONT, [item])
            if beat["layer"]:
                out.append({"do": "confront", "suspect": suspect, "item": item, "layer": beat["layer"]["id"]})
    for l in case.LINKS:
        a, b = l["pair"]
        if st.has(a) and st.has(b) and not st.has(l["grants"]):
            out.append({"do": "link", "a": a, "b": b, "grants": l["grants"]})
    return out


def perform(engine, action: dict) -> dict:
    """Do one action through the real engine. Returns the step for the log."""
    before, flags = set(engine.state.notebook), list(engine.state.flags)
    said = ""
    if action["do"] == "look":
        engine.observe(action["item"])
    elif action["do"] == "link":
        engine.link(action["a"], action["b"])
    else:
        text = action.get("text", CONFRONT)
        present = [action["item"]] if action["do"] == "confront" else []
        result = engine.say(action["suspect"], text, present)
        if result.get("void"):
            raise RuntimeError(f"the AI service did not answer ({result['error']})")
        said = result["spoken"]
    return {**action, "said": said,
            "got": [i for i in engine.state.notebook if i not in before],
            "reveals": [f for f in engine.state.flags if f not in flags]}


def play(engine, seed: int | None = None, until=None, max_steps: int = 200) -> list[dict]:
    """Play until nothing new can be learned (or `until(engine)` is true).
    With a seed the bot takes the open actions in a random order, so different
    seeds walk the graph by different routes."""
    rng, steps, dead = random.Random(seed), [], []
    while len(steps) < max_steps and not (until and until(engine)):
        todo = [a for a in available(engine) if a not in dead]
        if not todo:
            break
        action = rng.choice(todo) if seed is not None else todo[0]
        step = perform(engine, action)
        if not step["got"] and not step["reveals"]:
            dead.append(action)             # asked, and nothing came: do not ask it twice
        steps.append(step)
    return steps
