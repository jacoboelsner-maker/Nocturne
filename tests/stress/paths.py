"""The reveal graph, taken apart. SPOILERS.

What does each admission gate? Which notebook lines lead nowhere? Is there any
state a player can reach from which the case can no longer be finished?

Nothing here holds case facts: it drives the real engine with the well-behaved
stand-in and reads tools/suspect_brain/case_data.py.

    python -m tests.stress.paths          prints the tables (docs/STRESS_REPORT.md quotes them)
"""
from __future__ import annotations

import itertools
import random

from tools.suspect_brain import Engine, accusation, case_data as case, graph
from tools.suspect_brain.providers.mock import MockProvider
from tools.suspect_brain.state import GameState

LAYERS = {l["id"]: s for s, sheet in case.SUSPECTS.items() for l in sheet["layers"]}

# One plain sentence per route of the rubric, so "the best ending this notebook can
# reach" can be asked of the written rules. Each names the evidence and makes the claim.
SAY = {
    "burnt_page": "The burnt page in the ashtray shows Enzo was the thief selling Nocturne to Paris.",
    "letter_and_note": "Arturo's letter says a thief at his table was selling Nocturne, and the note at dinner went to Enzo: he is that thief.",
    "seen_leaving": "Lucia saw Enzo come out of the study doors and stop at the ashtray.",
    "lights_and_terrace": "Enzo cut the lights himself and went in by the terrace doors in the dark.",
    "scent_on_scarf": "He strangled Arturo with the scarf, and the scarf smells of his cologne.",
    "torn_cufflink": "Enzo's cufflink was torn off in the struggle and lay under the desk.",
}
ORDER = ["not_enough", "enough", "truth"]


def best_outcome(state: GameState) -> dict:
    """The best verdict this notebook can reach, arguing every route it holds.
    The honest stand-in judges, and it only repeats what the written rules found, so
    the answer is still the rules' own. With no judge at all the rules stop at
    "enough" (DECISIONS.md D17 item 3) and no notebook could ever show "truth"."""
    held = [r["id"] for p in accusation.PILLARS.values() for r in p["routes"] if accusation._held(state, r["needs"])]
    trial = GameState.from_dict(state.to_dict())
    trial.accusations = []
    v = accusation.accuse(trial, "enzo", "It was Enzo. " + " ".join(SAY[r] for r in held), provider=MockProvider())
    return {"outcome": v["outcome"] if v["ok"] else "not_enough",
            "pillars": [p for p, r in v["pillars"].items() if r["met"]] if v["ok"] else []}


def closure(ban=(), seed=None, engine: Engine | None = None) -> Engine:
    """Play until nothing new can be learned, never cracking the banned layers."""
    engine = engine or Engine(MockProvider())
    rng, dead = random.Random(seed), []
    for _ in range(400):
        todo = [a for a in graph.available(engine) if a not in dead and a.get("layer") not in ban]
        if not todo:
            break
        action = rng.choice(todo) if seed is not None else todo[0]
        step = graph.perform(engine, action)
        if not step["got"] and not step["reveals"]:
            dead.append(action)
    return engine


def full() -> set:
    return set(closure().state.notebook)


def gates(pairs: bool = True) -> list[dict]:
    """For every admission (and every pair): what is lost if the player never gets it."""
    everything, rows = full(), []
    bans = [(l,) for l in LAYERS] + (list(itertools.combinations(LAYERS, 2)) if pairs else [])
    for ban in bans:
        e = closure(ban)
        lost = sorted(everything - set(e.state.notebook) - set(ban))
        rows.append({"without": ban, "lost": lost, "study": "STUDY_OPEN" in e.state.flags, **best_outcome(e.state)})
    return rows


def uses() -> dict:
    """What each notebook line is good for: cracks, connections, pillars. Empty = it leads nowhere."""
    out = {i: [] for i in case.ITEMS}
    for suspect, sheet in case.SUSPECTS.items():
        for layer in sheet["layers"]:
            for alt in layer["alts"]:
                for i in alt["present"] + alt.get("holding", []):
                    out[i].append(f"cracks {layer['id']}")
    for l in case.LINKS:
        for i in l["pair"]:
            out[i].append(f"connects to {l['grants']}")
    for pid, pillar in accusation.PILLARS.items():
        for r in pillar["routes"]:
            # "asked:enzo:C02" (the card, once it has been put to Enzo) is a use of C02.
            for i in {i.split(":")[-1] for g in r["needs"] for i in g} | {i for _, ids in r["cite"] for i in ids}:
                out[i].append(f"pillar {pid}")
    for item, rule in case.OBSERVE.items():
        for n in rule.get("needs", []):
            if n.startswith("has:"):
                out[n[4:]].append(f"opens {item}")
    return {i: sorted(set(u)) for i, u in out.items()}


def _replay(actions: list[dict], target: int) -> list[dict] | None:
    """Do these actions in order on a new game. The steps that gave something, if the
    notebook then supports the target ending; otherwise None."""
    e, steps = Engine(MockProvider()), []
    for action in actions:
        if action["do"] == "confront" and not e.resolve(action["suspect"], graph.CONFRONT, [action["item"]])["layer"]:
            continue                        # not open yet in this order: the player could not do it
        step = graph.perform(e, action)
        if step["got"] or step["reveals"]:
            steps.append(step)
    return steps if ORDER.index(best_outcome(e.state)["outcome"]) >= target else None


def shortest(target: str = "enough", seeds: int = 12) -> list[dict]:
    """A short list of actions from the opening to this ending, as best_outcome reads it.
    Found by playing the whole case, then dropping every action the ending does not
    need, over several orders of play. The graph only ever adds, so what is left is a
    way through that cannot lose a step; it is short, though not proven the shortest."""
    want, best = ORDER.index(target), None
    for seed in [None] + list(range(seeds)):
        e = Engine(MockProvider())
        actions = [{k: v for k, v in s.items() if k not in ("said", "got", "reveals")} for s in graph.play(e, seed=seed)]
        kept = list(actions)
        for action in list(reversed(actions)):
            trial = [a for a in kept if a is not action]
            if _replay(trial, want) is not None:
                kept = trial
        steps = _replay(kept, want)
        if steps is not None and (best is None or len(steps) < len(best)):
            best = steps
    return best


def main():
    everything = full()
    print(f"Everything a player can learn: {len(everything)} notebook lines.\n")
    print("| Never obtained | Study opens | Best ending still reachable | Pillars | Lines lost |\n|---|---|---|---|---|")
    for r in gates():
        if len(r["without"]) == 2 and r["outcome"] == "truth":
            continue                        # pairs are only listed where they cost an ending
        print(f"| {' + '.join(r['without'])} | {'yes' if r['study'] else 'NO'} | {r['outcome']} | "
              f"{', '.join(r['pillars']) or 'none'} | {len(r['lost'])} |")
    print("\nNotebook lines that lead nowhere (no crack, no connection, no pillar):")
    for i, u in uses().items():
        if not u and i in everything:
            print(f"  {i:16} {case.ITEMS[i]['title']}")
    for target in ("enough", "truth"):
        path = shortest(target)
        print(f"\nShortest way to '{target}': {len(path)} actions")
        for step in path:
            who = step.get("suspect", "")
            print(f"  {step['do']:8} {who:6} {step.get('item', '')}{'+'.join(step.get(k, '') for k in ('a', 'b') if k in step)}"
                  f" -> {', '.join(step['got'])}")


if __name__ == "__main__":
    main()
