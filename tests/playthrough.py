"""The play-through bot: from the opening to the accusation, every step logged.

    python -m tests.playthrough                      the first open action each time
    python -m tests.playthrough --seed 7             a different route through the graph
    python -m tests.playthrough --provider local     with a real model speaking and judging

The bot only does what the rules say is open (tools/suspect_brain/graph.py), so
it cannot reach anything a player could not. SPOILERS in the output.
"""
import argparse

from tools.suspect_brain import Engine, graph, case_data as case
from tools.suspect_brain.providers import make

CLOSING = ("Enzo Rinaldi. He cut the lights himself, as the Assassin, and crossed the dark terrace to the study's French doors. "
           "Lucia saw him come out of those doors at ten to eleven and burn a page at the ashtray. "
           "He strangled Arturo with the red scarf, and the scarf smells of Cuoio Nero, the cologne only he wears. "
           "The burnt page says why: he was the thief selling Nocturne to Duvall in Paris, and Arturo was going to name him at midnight.")


def describe(step: dict) -> str:
    who = case.SUSPECTS[step["suspect"]]["name"].split()[0] if "suspect" in step else ""
    title = lambda i: case.ITEMS[i]["title"]
    what = {"look": lambda: f"Look: {title(step['item'])}",
            "ask": lambda: f"Ask {who}: \"{step['text']}\"",
            "confront": lambda: f"Confront {who} with: {title(step['item'])}",
            "link": lambda: f"Connect: {title(step['a'])} + {title(step['b'])}"}[step["do"]]()
    got = "; ".join(f"{i} {title(i)}" for i in step["got"]) or "nothing new"
    opened = "".join(f"  ==> {r}" for r in step["reveals"])
    return f"{what}\n      notebook: {got}{opened}"


def run(provider, seed=None, out=print) -> dict:
    engine = Engine(provider)
    steps = graph.play(engine, seed=seed)
    for n, step in enumerate(steps, 1):
        out(f"{n:3}. {describe(step)}")
    verdict = engine.accuse("enzo", CLOSING, attached=["C12", "L3", "N3"])
    met = [p for p, r in verdict["pillars"].items() if r["met"]]
    out(f"{len(steps) + 1:3}. Accuse Enzo: \"{CLOSING}\"\n      verdict: {verdict['outcome']} ({verdict['ending']}), "
        f"pillars: {', '.join(met) or 'none'}, judged by {verdict['judged_by']}")
    return {"engine": engine, "steps": steps, "verdict": verdict}


def main():
    ap = argparse.ArgumentParser(description="Play Nocturne's case from the opening to the accusation.")
    ap.add_argument("--provider", default="mock")
    ap.add_argument("--seed", type=int, default=None)
    args = ap.parse_args()
    result = run(make(args.provider), args.seed)
    raise SystemExit(0 if result["verdict"]["outcome"] == "truth" else 1)


if __name__ == "__main__":
    main()
