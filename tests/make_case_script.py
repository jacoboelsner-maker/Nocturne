"""Writes the scripted night the packaged game plays when started with -NocturneCase (tools/suspect_brain/script.py).

    python -m tests.make_case_script <folder>

Two files, one for each start of the game: part1.tsv (every Settings page from the title, begin, the first
half of the play-through bot's route, save, quit) and part2.tsv (Continue, the rest of the route, the
accusation in three steps, the ending, quit). The route is tests/playthrough.py's, so only what the rules
say is open is ever done. SPOILERS in the files.
"""
import sys
from pathlib import Path

from tests import playthrough as p
from tools.suspect_brain.providers import make

TABS = ("picture", "ai", "sound", "speaking", "text", "controls")
STAND = ("0", "200", "170")             # where the detective is left before the save, to see Continue put them back (350, -100 is where Lucia now sits)


def row(verb, a="", b="", c="", expect=(), until="", patience=""):
    return "\t".join([verb, a, b, c, ",".join(expect), until, str(patience)])


class Night:
    def __init__(self):
        self.rows, self.facing, self.met, self.have = [], None, set(), []

    def add(self, *a, **k):
        self.rows.append(row(*a, **k))

    def shot(self, name):
        self.add("shot", name)
        self.add("hold")

    def leave(self):
        if self.facing:
            self.add("leave", until="!with")
            self.facing = None

    def face(self, who):
        if self.facing != who:
            self.leave()
            self.add("face", who, until="with=" + who)
            self.facing = who
            if who not in self.met:
                self.met.add(who)
                self.shot("interview-" + who)

    def step(self, s):
        got = [g for g in s.get("got", [])]
        if s["do"] == "look":
            self.leave()
            self.add("look", s["item"], expect=got)
        elif s["do"] == "ask":
            self.face(s["suspect"])
            self.add("ask", s["suspect"], s["text"], expect=got, patience=60)
        elif s["do"] == "confront":
            self.face(s["suspect"])
            self.add("ask", s["suspect"], "What do you say to this?", s["item"], expect=got, patience=60)
        else:
            self.leave()
            self.add("link", s["a"], s["b"], expect=got)
        self.have += [g for g in got if g not in self.have]


def build(route, closing, split=None):
    split = len(route) // 2 if split is None else split
    one = Night()
    one.add("hold", until="title=1")
    one.add("settings", "open", until="settings=1")
    for tab in TABS:
        one.add("settings", tab)
        one.shot("settings-" + tab)
    one.add("settings", "close", until="!settings")
    one.add("begin", until="!title")
    one.shot("night-begins")
    for s in route[:split]:
        one.step(s)
    one.leave()
    one.add("goto", *STAND, until="x=" + STAND[0])
    one.add("save")
    one.add("hold")
    one.add("hold")
    one.add("quit")

    two = Night()
    two.met, two.have = set(one.met), list(one.have)
    two.add("hold", until="hassave=true")
    two.shot("title-with-a-night-kept")
    two.add("continue", expect=one.have, until="!title")
    two.add("hold", until="x=" + STAND[0])
    two.shot("continued")
    for s in route[split:]:
        two.step(s)
    two.leave()
    two.add("notebook")
    two.shot("notebook-full")
    two.add("accuse", "open", until="accusation=1")
    two.add("accuse", "name", "enzo", "Enzo Rinaldi")
    two.add("accuse", "next")
    two.add("accuse", "why", closing)
    two.add("accuse", "read")
    two.shot("accusation-read-back")
    two.add("accuse", "say", until="ending", patience=240)
    two.shot("ending")
    two.add("hold", until="ending=The truth", patience=2)
    two.add("quit")
    return one.rows, two.rows


def main():
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    r = p.run(make("mock"), out=lambda s: None)
    one, two = build(r["steps"], p.CLOSING)
    (out / "part1.tsv").write_text("\n".join(one) + "\n", encoding="utf-8")
    (out / "part2.tsv").write_text("\n".join(two) + "\n", encoding="utf-8")
    print(len(one), len(two))


if __name__ == "__main__":
    main()
