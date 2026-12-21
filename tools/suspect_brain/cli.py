"""Talk to a suspect in a terminal.

    python -m tools.suspect_brain.cli lucia --provider mock
    python -m tools.suspect_brain.cli lucia --provider player    (your own key: set it up first
                                                                  with python -m tools.suspect_brain.player_ai)

Type a line to say it. Commands:
    /show C09 [words]   say something while showing a notebook item
    /look C05           look at something in the villa
    /link E1 C16        connect two notebook lines
    /accuse enzo words  name the killer and say how, when and why
    /give T1            put an item straight into the notebook (a stub, for testing)
    /notebook           list the notebook      /who nico   switch suspect      /quit
"""
import argparse

from . import Engine, case_data as case
from .providers import make


def main():
    ap = argparse.ArgumentParser(description="Talk to a Nocturne suspect.")
    ap.add_argument("suspect", choices=list(case.SUSPECTS))
    ap.add_argument("--provider", default=None)
    args = ap.parse_args()
    engine, who = Engine(make(args.provider)), args.suspect
    print(__doc__)
    while True:
        try:
            line = input(f"\nYou to {who}> ").strip()
        except (EOFError, KeyboardInterrupt):
            return
        if not line:
            continue
        cmd, *rest = line.split()
        present = []
        if cmd == "/quit":
            return
        if cmd == "/who" and rest and rest[0] in case.SUSPECTS:
            who = rest[0]
            continue
        if cmd == "/notebook":
            for e in engine.state.notebook.values():
                print(f"  {e.id:16} {e.title}: {e.text}")
            continue
        if cmd == "/look" and rest:
            print(" ", engine.observe(rest[0]))
            continue
        if cmd == "/link" and len(rest) == 2:
            print(" ", engine.link(*rest))
            continue
        if cmd == "/accuse" and rest:
            v = engine.accuse(rest[0], " ".join(rest[1:]))
            if not v["ok"]:
                print(" ", v["why"])
            else:
                met = [p for p, r in v["pillars"].items() if r["met"]]
                print(f"  [verdict] {v['outcome']} ({v['ending']}); pillars: {', '.join(met) or 'none'}; "
                      f"judged by {v['judged_by']}; {'you may try once more' if v['can_retry'] else 'the case is closed'}")
            continue
        if cmd == "/give" and rest:
            from . import server
            if server.RELEASED:             # the terminal chat ships in the helper's folder too: no clues handed out there
                print("  not in the released game")
            else:
                engine.grant(*rest)
            continue
        if cmd == "/show" and rest:
            present, line = [rest[0]], " ".join(rest[1:]) or "Explain this."
        for ev in engine.turn(who, line, present):
            if ev["type"] == "beat":
                tell = ", tell" if ev["tell"] else ""
                print(f"  ({ev['beat']}, {ev['register']}: {ev['emotion']}, {ev['gesture']}, pause {ev['pause_ms']} ms{tell})")
            elif ev["type"] == "speech":
                print(f"  {case.SUSPECTS[who]['name']}: {ev['text']}")
            elif ev["type"] == "notebook":
                print(f"  [notebook] {ev['title']}: {ev['text']}")
            elif ev["type"] == "reveal":
                print(f"  [reveal] {ev['id']}")
            elif ev["type"] == "problem":
                print(f"  [{ev['title']}] {ev['message']}")
            elif ev["type"] == "guard":
                print(f"  [guard stopped a line] {ev}")


if __name__ == "__main__":
    main()
