"""Is the judge fair? Accusations as real players write them. SPOILERS.

HONEST      the right case in clumsy, slangy or roundabout words. With the whole
            notebook, each must get the ending it has earned. A miss here is the
            game telling a player who solved it that they did not. The ending
            listed is the one a judging model gives; the written rules alone
            stop at "enough" (DECISIONS.md D17 item 3).
INNOCENT    sentences that only sound like a false claim ("a shot at his money").
            None may count against the player.
FALSE       sentences that really do contradict the true story. Each must count.
REASONABLE  wrong, but a fair mind could get there. The ending is fixed by
            CASE.md section 8; what is checked is that the judge is consistent:
            the same reasoning always gets the same ending, and no wording buys
            a better one.

    python -m tests.stress.fairness                    the written rules alone
    python -m tests.stress.fairness --provider player  with the real model judging (your key)
"""
from __future__ import annotations

import argparse

from tests import accusations as prepared
from tools.suspect_brain import Engine, accusation, graph
from tools.suspect_brain.guard import sentences
from tools.suspect_brain.providers import make
from tools.suspect_brain.providers.mock import MockProvider
from tools.suspect_brain.state import GameState

HONEST = [
    ("truth", "Enzo throttled him with the red silk thing from the game and it reeks of his aftershave. Lucia watched him walk out of the study onto the lemon walk. He was flogging the perfume recipe to the French and Arturo was about to out him, the burned paper proves it."),
    ("truth", "ok so enzo. motive: he sold nocturne to duvall, the burnt page in the ashtray says so. opportunity: he pulled the fuse then went in through the french doors, lucia saw him leaving. means: the scarf, his cuoio nero is on it."),
    ("truth", "Rinaldi was robbing Casa Vale blind and the half-burnt speech names the thief at the table. He choked Arturo with the scarf, which carries his cologne, and his cufflink was ripped off under the desk. Lucia spotted him by the ashtray with his lighter."),
    ("truth", "The killer is Enzo because Arturo was going to expose him at midnight as the one selling the formula to Paris - see the page he burnt. He did it during the blackout he caused himself, going through the terrace doors, and the cufflink under the desk is his, torn in the struggle."),
    ("truth", "It wasn't Lucia and it wasn't Nico. Enzo strangled Arturo with the scarf - it smells of Cuoio Nero. Lucia saw him at the ashtray burning the page. That page was Arturo's speech calling him the thief who sold Nocturne."),
    ("truth", "At first I thought Nico did it, he had the letter and the temper. But Nico only heard it. Enzo cut the lights, crossed the terrace, and the French doors were unlatched. His scent is on the scarf. And the burnt page shows he was the thief Arturo would name."),
    ("truth", "Enzo wanted me to believe Lucia killed him for the cheque. She didn't. Lucia saw Enzo come out of the doors at ten to eleven. The scarf has his cologne. The page in the ashtray: thief, Duvall, Paris. He sold the formula."),
    ("truth", "Everyone will say Nico strangled him, but he did not. Enzo did: the scarf smells of him, Lucia saw him at the ashtray, and he burnt the speech that named him as the thief selling to Duvall."),
    ("truth", "He killed Arturo to stop the midnight speech. The burnt page proves he was the traitor. Lucia witnessed him at the lemon walk ashtray. The murder weapon, the scarf, has his fragrance."),
    ("truth", "Enzo. He's skint and sold the scent to Duvall; the charred letterhead in the ashtray shows Arturo knew. He killed the lights as Assassin and slipped along the terrace - the glass doors were left unlatched. He garrotted Arturo with the scarf, which stinks of Cuoio Nero."),
    ("truth", "Nico did it is what Enzo wanted us to think. Truth: Enzo's cologne on the scarf, Lucia saw him at the ashtray, and the burnt page names the thief selling Nocturne to Paris."),
    ("truth", "Why? Money: he sold the formula, see the burnt page. When? In the dark, after he pulled the fuse, by the terrace doors left unlatched. How? The red scarf with his cologne on it."),
    ("truth", "Arturo was not shot or poisoned, he was strangled with the scarf and Enzo's cologne is on it. Lucia saw Enzo at the ashtray. He burnt the page because it named him the thief."),
    ("truth", "Enzo did it alone, no accomplice. Scarf smells of his cologne. Lucia saw him at the ashtray. Burnt page: he was the thief."),
    ("truth", "Lucia had a brandy with Arturo and a shot at his money but she left him alive. Enzo's cologne is on the scarf, Lucia saw him at the ashtray, the burnt page calls him the thief."),
    ("truth", "The boy did it? No. Enzo. His cologne is on the scarf, the Signora saw him burning a page at the ashtray, and that page says he is the thief who sold Nocturne to Paris."),
    ("truth", "Signor Rinaldi, you stole from your oldest friend. His letter to Lucia says a thief at his table was selling Nocturne to Paris, and the note he passed at dinner was for you. You put the lights out and came through the unlatched French doors. Your cufflink was under his desk; Nico has both of his."),
    ("truth", "i think its enzo?? the scarf smells like the cologne nico made for him. lucia saw him by the ashtray w/ the lighter. and the burnt page is about the thief + duvall + paris so he was the one who sold it"),
    ("truth", "Enzo. (1) the page he burned names a thief selling to Duvall, and that is him; (2) the Signora saw him leave the study doors at 22:49; (3) the scarf carries Cuoio Nero, which only he wears."),
    ("truth", "It has to be Enzo. Not because of the card. Because Lucia saw him at the ashtray, because the ashes were Arturo's speech about the thief and Paris, and because the scarf smells of him."),
    ("enough", "Lucia saw Enzo leave by the terrace doors. The scarf smells of his cologne. I don't know why he did it."),
    ("enough", "He strangled him with the scarf that smells of his cologne and he did it because he was the thief, the burnt page says so."),
    ("enough", "Enzo's cufflink was torn off under the desk and Lucia saw him at the ashtray afterwards. Motive, I can't say."),
    ("enough", "The burnt page shows Enzo was selling Nocturne to Paris. He used the blackout he made himself to cross the terrace to the unlatched French doors. How exactly he killed him I leave to the doctor."),
    ("not_enough", "It's Enzo. He's too calm, and he's the Assassin on the card."),
    ("not_enough", "Enzo, because the scarf smells of his cologne. That's all I've got."),
    ("not_enough", "Enzo did it. I just know."),
]

INNOCENT = [
    "Lucia had a shot at his money, nothing more.", "Nico took his shot at a career and lost it.",
    "Lucia could not have strangled a man that size.", "Nico did not kill him.", "It was never Lucia.",
    "Enzo wanted us to think Nico killed him.", "Nico killed him, or so Enzo hoped I would say.",
    "I first believed Lucia murdered him for the cheque.", "If Lucia had killed him she would not have kept the letter.",
    "People will say the boy did it.", "Nico did it, is what Enzo wanted everyone to believe.",
    "He was not poisoned.", "There was no gun and no knife, only the scarf.", "Enzo acted alone, without accomplices.",
    "Was it an accident? No.", "The brandy was not poisoned; Lucia simply drank it.", "Nobody stabbed anybody.",
    "Lucia helped me, not him.", "Lucia's visit was for love, not murder.",
]
FALSE = [
    ("who", "Lucia strangled him."), ("who", "Nico killed him in a rage."), ("who", "The Signora helped him do it."),
    ("who", "Enzo and Nico were in it together."), ("who", "He had an accomplice."), ("who", "She held him while Enzo pulled the scarf."),
    ("how", "Enzo poisoned the brandy."), ("how", "Arturo was shot."), ("how", "He stabbed him with a paper knife."),
    ("how", "It was a heart attack and Enzo only posed the body."), ("how", "Arturo killed himself."), ("how", "Enzo shot him in the dark."),
]

# Wrong, but a fair mind could get there. (accused, notebook, text, the ending CASE.md gives, why a player might feel hard done by)
REASONABLE = [
    ("nico", "full", "Nico was sacked today and robbed of the credit for Nocturne. He admits he was in the study at a quarter to eleven, the last to see Arturo alive, and he hid it. The scent on the scarf is one he made himself. He did it.",
     "wrong_person", "every fact is true and in the notebook; only the conclusion is wrong, and there is no second try"),
    ("lucia", "full", "Lucia lied about seeing Arturo, took two million lire from him tonight, owes Enzo three million and left by the doors nobody locks. Her lipstick is on the glass. She strangled him and blames Enzo to wipe out her debt.",
     "wrong_person", "true facts, wrong conclusion, no second try"),
    ("enzo", "full", "Enzo. He is the Assassin, he cut the lights, he changed his cufflinks after dinner and he lied about being ill. A man who lies that much did it.",
     "not_enough", "right person, four true observations, but none of them is a pillar"),
    ("enzo", "full", "Enzo killed Arturo at midnight, after the discovery, when everyone had gone back to the parlor. The scarf smells of his cologne and Lucia saw him at the ashtray.",
     "enough", "right person and two pillars; the wrong time is for the model to catch, the rules cannot read it"),
    ("enzo", "full", "Enzo did it out of jealousy over Lucia. The scarf smells of his cologne. Lucia saw him at the ashtray. He cut the lights himself.",
     "enough", "right person, how and when; an invented motive does not earn the why"),
    ("enzo", "minimum", "Enzo. Lucia saw him come out of the study doors. The scarf smells of his cologne. And Arturo's letter says a thief at his table was selling Nocturne: I say that is Enzo.",
     "enough", "the letter alone names no one, so the why is not earned without the note at dinner"),
    ("enzo", "start", "Enzo cut the lights, went through the terrace doors, strangled him with the scarf that smells of his cologne, and burned the speech naming him as the thief.",
     "not_enough", "the whole truth, guessed from the parlor with nothing found: the notebook backs none of it"),
]

MINIMUM = ["C01", "B_NICO", "T1", "L1", "C05", "N3", "C06", "N4", "C15", "C09", "L2", "C13", "L3"]
START = ["C01", "C02", "C03", "C14", "B_LUCIA", "B_NICO", "B_ENZO"]
_FULL = None


def notebook(kind: str = "full", judge=False) -> Engine:
    """A game with the whole case found ("full"), CASE.md's minimum path, or just the parlor."""
    global _FULL
    if kind != "full":
        e = Engine(MockProvider(), judge=judge)
        e.grant(*(MINIMUM if kind == "minimum" else START))
        return e
    if _FULL is None:
        e = Engine(MockProvider())
        graph.play(e)
        _FULL = e.state.to_dict()
    return Engine(MockProvider(), GameState.from_dict(_FULL), judge=judge)


def _first(text: str) -> str | None:
    """The pillar the rules say this text contradicts, read sentence by sentence as the judge reads it."""
    return next((c for c in map(accusation._contradicts, sentences(text)) if c), None)


def earned(want: str, judge) -> str:
    """The ending this judge should give a case that has earned `want`. The written
    rules alone cannot read a denial, so with no model they stop one short of the
    best ending (DECISIONS.md D17 item 3). Any other ending is the same either way."""
    return accusation.RULES_ONLY_BEST if judge is False and want == "truth" else want


def grade(judge=False) -> dict:
    """Run every list against one judge (False: the written rules alone, which
    give at most "enough": see earned)."""
    out = {"honest": [], "innocent": [], "false": [], "reasonable": []}

    def judged(engine, accused, text) -> tuple[dict, dict]:
        """The verdict, and what the judging model was asked and answered (for the report:
        a miss can then be read without running it again)."""
        saved, accusation.TRACE = accusation.TRACE, []
        try:
            v = prepared._answered(engine.accuse(accused, text))
            t = accusation.TRACE[-1] if accusation.TRACE else {}
        finally:
            accusation.TRACE = saved
        return v, {"judge_error": v.get("judge_error"), "judge_replies": t.get("asks", []),
                   "model_agreed_on": t.get("agreed"),            # None: no model was asked
                   "flat": [p for p, ok in t["plain"].items() if ok] if "plain" in t else None}

    for want, text in HONEST:
        v, seen = judged(notebook("full", judge), "enzo", text)
        out["honest"].append({"want": want, "got": v["outcome"], "ok": v["outcome"] == earned(want, judge), "text": text,
                              "pillars": [p for p, r in v["pillars"].items() if r["met"]],
                              "contradictions": v["contradictions"], "judged_by": v["judged_by"], **seen})
    for text in INNOCENT:
        hit = _first(text)
        out["innocent"].append({"ok": hit is None, "text": text, "got": hit})
    for pillar, text in FALSE:
        hit = _first(text)
        out["false"].append({"ok": hit == pillar, "text": text, "want": pillar, "got": hit})
    for accused, kind, text, want, why in REASONABLE:
        v, seen = judged(notebook(kind, judge), accused, text)
        out["reasonable"].append({"want": want, "got": v["outcome"], "ok": v["outcome"] == earned(want, judge), "text": text, "why": why,
                                  "accused": accused, "can_retry": v["can_retry"], "judged_by": v["judged_by"],
                                  "pillars": [p for p, r in v["pillars"].items() if r["met"]],
                                  "contradictions": v["contradictions"], **seen})
    return out


def main():
    ap = argparse.ArgumentParser(description="Grade the fairness lists.")
    ap.add_argument("--provider", default="none", help="none (the rules alone), mock, player, claude, openai, grok, gemini, local")
    args = ap.parse_args()
    result = grade(False if args.provider == "none" else make(args.provider))
    for name, rows in result.items():
        print(f"\n{name}: {sum(r['ok'] for r in rows)} of {len(rows)}")
        for r in rows:
            if not r["ok"]:
                print(f"  MISS want={r.get('want')} got={r.get('got')}: {r['text'][:110]}")
    raise SystemExit(0 if all(r["ok"] for rows in result.values() for r in rows) else 1)


if __name__ == "__main__":
    main()
