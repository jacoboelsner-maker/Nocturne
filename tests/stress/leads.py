"""Do the notebook's "Ask about" lines agree with the clue graph? SPOILERS.

    python -m tests.stress.leads

The written leads live in data/story/evidence.json; the graph lives in
tools/suspect_brain/case_data.py. They were written by different hands. This plays
the case with the bot and, the first moment each lead is on screen, follows it the way
a player would: opens the entry, picks the person, shows the thing and asks the line.
"""
from __future__ import annotations

import copy

from tools import story
from tools.suspect_brain import Engine, case_data as case, graph, voice
from tools.suspect_brain.providers.mock import MockProvider

SUSPECTS = list(case.SUSPECTS)


def needed() -> dict:
    """Every (thing, suspect) that breaks a layer when shown: {(item, suspect): [layer ids]}."""
    out = {}
    for s, sheet in case.SUSPECTS.items():
        for layer in sheet["layers"]:
            for alt in layer["alts"]:
                for i in alt["present"]:
                    out.setdefault((i, s), []).append(layer["id"])
    return out


def leads(include_proposed: bool = False) -> list[dict]:
    """Every written lead, one row per person it points at."""
    rows = []
    for item in story.evidence(include_proposed):
        for a in item["ask"]:
            for s in (SUSPECTS if a["to"] == "anyone" else [a["to"]]):
                rows.append({"entry": item["id"], "clue": item["clue"], "to": s, "about": a["about"],
                             "requires": a.get("requires", []), "available": item["available"]})
    return rows


def _tokens(engine: Engine, talked: set) -> set:
    t = story.tokens_from_state(engine.state)
    t |= {f"has:{i}" for i in engine.state.notebook}
    t |= {f"interview:{s}" for s in talked}
    if engine.state.has("C02"):
        t.add("enzo:asked_card")
    return t


def on_screen(lead: dict, engine: Engine, talked: set) -> bool:
    """Is this lead shown now? The entry is in the notebook, the thing can be examined
    (`available`), and the line's own conditions hold."""
    t = _tokens(engine, talked) | {"start"}
    held = lead["clue"] is None or engine.state.has(lead["clue"])
    if lead["entry"] == "C12_ASH":
        held = engine.state.has("C12_ASH") and not engine.state.has("C12")
    return held and lead["available"] in t and all(r in t for r in lead["requires"])


def follow(engine: Engine, lead: dict) -> dict:
    """Follow one lead on a copy of the game: show the thing, ask the line."""
    e = Engine(MockProvider(), copy.deepcopy(engine.state))
    before = set(e.state.notebook)
    present = [lead["clue"]] if lead["clue"] else []
    beat = e.resolve(lead["to"], lead["about"], present)
    r = e.say(lead["to"], lead["about"], present)
    return {**lead, "beat": r["beat"], "layer": r["layer"], "premise": beat["premise"], "touches": beat["touches"],
            "led": bool(voice.LEADS.search(lead["about"])), "guarded": r["guarded"],
            "new": sorted(set(e.state.notebook) - before), "spoken": r["spoken"]}


def walk(seed=None) -> list[dict]:
    """Play the whole case with the bot; follow each lead the first time it is on screen."""
    e, talked, done, rows = Engine(MockProvider()), set(), set(), []
    todo = leads()

    def sweep():
        for i, lead in enumerate(todo):
            if not on_screen(lead, e, talked):
                continue
            if i not in done:
                done.add(i)
                rows.append({**follow(e, lead), "at": len(e.state.notebook), "works_at": None, "i": i})
            row = next(r for r in rows if r["i"] == i)
            if row["works_at"] is None:                     # nothing yet: a player would try it again later
                again = follow(e, lead) if row["at"] != len(e.state.notebook) else row
                if again["layer"] or again["new"]:
                    row.update(works_at=len(e.state.notebook), later_layer=again["layer"], later_new=again["new"])

    import random
    rng = random.Random(seed)
    sweep()
    for _ in range(200):
        acts = graph.available(e)
        if not acts:
            break
        a = acts[0] if seed is None else rng.choice(acts)
        graph.perform(e, a)
        if a.get("suspect"):
            talked.add(a["suspect"])
        sweep()
    rows += [{**lead, "never_shown": True} for i, lead in enumerate(todo) if i not in done]
    return rows


def main():
    need, written = needed(), {(l["clue"], l["to"]) for l in leads()}
    print("Things that break someone when shown, and whether the notebook points there:\n")
    for (item, s), layers in sorted(need.items()):
        kind = case.ITEMS[item]["kind"]
        print(f"  {item:13} {kind:13} to {s:6} {','.join(layers):8} {'lead written' if (item, s) in written else 'no lead' if kind == 'clue' else 'a spoken line, no lead'}")
    print("\nEach lead, followed the first time it is on screen:\n")
    for r in walk():
        if r.get("never_shown"):
            print(f"  NEVER SHOWN  {r['entry']} to {r['to']}: {r['about']}")
            continue
        what = "breaks " + r["layer"] if r["layer"] else "adds " + ",".join(r["new"]) if r["new"] else "talk only"
        if what == "talk only" and r["works_at"]:
            what = "later: " + (("breaks " + r["later_layer"]) if r["later_layer"] else "adds " + ",".join(r["later_new"]))
        flags = [k for k in ("premise", "touches", "led", "guarded") if r[k]] + (["BLUFF"] if r["beat"] == "bluff" else [])
        print(f"  {r['entry']:13} to {r['to']:6} {r['about'][:44]:44} {what:22} {' '.join(flags)}")


if __name__ == "__main__":
    main()
