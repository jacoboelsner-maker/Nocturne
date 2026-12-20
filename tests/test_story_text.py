"""Checks on the written story text in data/story/ (SPOILERS).

    python -m unittest tests.test_story_text

The text must agree with docs/CASE.md, docs/EVIDENCE.md and docs/PROPS_TEXT.md,
must not leak what the case keeps hidden, and every written line a suspect
speaks must pass the same guard as their live answers, in the state the line
is allowed in.
"""
from __future__ import annotations

import ast
import csv
import io
import json
import itertools
import re
import unittest
from unittest import mock

from tools import story
from tools.story import build
from tools.suspect_brain import case_data as case, guard, voice
from tools.suspect_brain.accusation import OUTCOMES
from tools.suspect_brain.state import GameState

ROOT = story.ROOT
CASE = (ROOT / "docs" / "CASE.md").read_text(encoding="utf8")
EVIDENCE_MD = (ROOT / "docs" / "EVIDENCE.md").read_text(encoding="utf8")
PROPS = (ROOT / "docs" / "PROPS_TEXT.md").read_text(encoding="utf8")

EV = story.load("evidence")
SC = story.load("scenes")
AM = story.load("ambient")
UI = story.load("ui_text")
ITEMS = {i["id"]: i for i in EV["items"]}
SCENES = {s["id"]: s for s in SC["scenes"]}
ENDINGS = ["THE_TRUTH", "ENOUGH", "NOT_ENOUGH", "WRONG_LUCIA", "WRONG_NICO"]

# Words that would turn a pointer into an answer.
CONCLUSION = re.compile(r"\b(killer|murderer|guilty|killed|murdered|strangled him|lied|lying|did it|the culprit)\b", re.I)


def squash(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def item_text(i: dict) -> str:
    """Everything the player can read on or about one item."""
    return "\n".join([i["title"], i["look"], i["notebook"]] + [p["text"] for p in i.get("pages", [])]
                     + [a["about"] for a in i["ask"]])


def state_with(tokens: list[str]) -> GameState:
    gs = GameState()
    for t in tokens:
        who, _, what = t.partition(":")
        if who == "flag":
            gs.flags.append(what)
        elif who in gs.suspects:
            order = [l["id"] for l in case.SUSPECTS[who]["layers"]]
            # A layer never cracks before the ones it rests on (CASE.md section 6).
            upto = order[:order.index(what) + 1] if who != "enzo" else [what]
            for layer in upto:
                if layer not in gs.suspects[who].unlocked:
                    gs.suspects[who].unlocked.append(layer)
    return gs


def strict(suspect: str, tokens: list[str], text: str) -> list[dict]:
    return [v for v in guard.violations(suspect, state_with(tokens), text) if v["severity"] != "style"]


class Evidence(unittest.TestCase):
    def test_ids_unique_and_shaped(self):
        ids = [i["id"] for i in EV["items"]]
        self.assertEqual(len(ids), len(set(ids)))
        for i in EV["items"]:
            for key in ("status", "title", "kind", "room", "place", "available", "look", "notebook", "ask", "must_not_say"):
                self.assertIn(key, i, i["id"])
            self.assertIn(i["status"], ("canon", "dressing", "proposed"))
            self.assertIn(i["kind"], ("document", "object", "worn"))
            self.assertIn(i["room"], ("parlor", "terrace", "study"))
            if i["kind"] == "document":
                self.assertTrue(i["pages"], i["id"])

    def test_every_clue_in_the_case_is_covered_and_nothing_else(self):
        clues = {i["clue"] for i in EV["items"] if i["clue"]}
        in_case = {k for k, v in case.ITEMS.items() if re.fullmatch(r"C\d\d", k)}
        self.assertEqual(clues, in_case - {"C04"}, "C04 is testimony only and is never found")
        for i in EV["items"]:
            if i["status"] == "canon":
                self.assertIsNotNone(i["clue"], i["id"])
            else:
                self.assertIsNone(i["clue"], f"{i['id']}: dressing may not be a clue")

    def test_notebook_and_ask_lines_are_the_ones_in_evidence_md(self):
        for cid in sorted(k for k in ITEMS if re.fullmatch(r"C\d\d", k)):
            i = ITEMS[cid]
            self.assertIn(f'"{i["notebook"]}"', EVIDENCE_MD, cid)
            for a in i["ask"]:
                self.assertIn(f"{a['to'].capitalize()}: {a['about']}", EVIDENCE_MD, cid)

    def test_ask_lines_point_at_a_person_and_never_conclude(self):
        for i in EV["items"]:
            if i["id"] != "C12_ASH":
                self.assertTrue(1 <= len(i["ask"]) <= 3, i["id"])
            for a in i["ask"]:
                self.assertIn(a["to"], story.SUSPECTS + ("anyone",), i["id"])
                if a["to"] == "anyone":
                    self.assertIn(i["id"], ("C01", "C02", "C10"), "only where EVIDENCE.md already says Anyone")
                self.assertIsNone(CONCLUSION.search(a["about"]), f"{i['id']}: {a['about']}")
            self.assertIsNone(CONCLUSION.search(i["notebook"]), i["id"])
            self.assertTrue(any(a["to"] != "anyone" for a in i["ask"]) or i["id"] in ("C10", "C12_ASH"), i["id"])

    def test_ask_lines_wait_for_what_they_take_for_granted(self):
        # The notebook may not hand the player a secret: Lucia's sighting (L3), Enzo's
        # cigarette (E1), the gold pair at dinner (CASE.md 7.1: after L2 or shown C06).
        gates = [(r"flare|you saw", "lucia:L3"), (r"your cigarette", "enzo:E1"), (r"wear at dinner", "has:C06")]
        for i in EV["items"]:
            for a in i["ask"]:
                for pattern, token in gates:
                    if re.search(pattern, a["about"]):
                        self.assertIn(token, a.get("requires", []), f"{i['id']}: {a['about']}")
        self.assertEqual(story.ask_lines(ITEMS["C14"], set()), [])
        self.assertEqual(len(story.ask_lines(ITEMS["C14"], {"lucia:L3"})), 1)
        for i in EV["items"]:
            self.assertNotRegex(i["look"], r"(?i)\bnobody has\b|\bso (he|she|someone)\b|\bmust have\b", i["id"])

    def test_fixed_texts_match_the_case(self):
        self.assertIn("Tonight at midnight I end our little game for good. I will name the thief who sits at my own table, "
                      "the one who has been selling Nocturne to Paris. Do not be frightened, cara. Be in the front row.",
                      ITEMS["C13"]["pages"][0]["text"])
        frag = "…a mezzanotte… il ladro che siede alla mia tavola… Duvall, Parigi… quarant…"
        self.assertIn(frag, CASE)
        self.assertIn(frag, ITEMS["C12"]["pages"][0]["text"])
        self.assertIn("Mezzanotte — la verità.", CASE)
        self.assertIn("Mezzanotte — la verità.", ITEMS["C10"]["pages"][0]["text"])
        stub = ITEMS["C09"]["pages"][0]["text"]
        for bit in ("L.", "2.000.000", "18/8"):
            self.assertIn(bit, stub)
        prog = ITEMS["C01"]["pages"][0]["text"]
        for bit in ("22:45", "L'Assassino spegne le luci", "cinque minuti di buio", "23:00",
                    "strangolata", "con la sciarpa rossa", "riversa sulla scrivania"):
            self.assertIn(bit, prog)
        for bit in ("L'Assassino spegne le luci", "cinque minuti di buio", "con la sciarpa rossa", "riversa sulla scrivania"):
            self.assertIn(bit, CASE)

    def test_letters_match_props_text(self):
        props = squash(PROPS.replace("> *", "").replace("*", "").replace(">", ""))
        for cid in ("C08", "C13"):
            for para in ITEMS[cid]["pages"][0]["text"].split("\n\n"):
                self.assertIn(squash(para), props, f"{cid}: {para[:40]}")
        carbon, signed = (squash(ITEMS[k]["pages"][0]["text"]) for k in ("C08", "C08_ORIGINAL"))
        body = carbon[:carbon.index("A. V.")]
        self.assertIn(body, signed, "the signed letter is word for word the carbon")

    def test_parlor_props_match_what_is_already_built(self):
        tree = ast.parse((ROOT / "tools" / "unreal" / "place_evidence.py").read_text(encoding="utf8"))
        built = {n.targets[0].id: ast.literal_eval(n.value) for n in tree.body
                 if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "").startswith(("C01_", "C02_"))}
        self.assertEqual(story.pages(ITEMS["C01"]), [built["C01_IT"], built["C01_EN"]])
        self.assertEqual(story.pages(ITEMS["C02"]), [built["C02_IT"], built["C02_EN"]])

    def test_no_item_says_what_it_must_not(self):
        for i in EV["items"]:
            text = item_text(i)
            for word in i["must_not_say"]:
                # "Enzo" as the person to ask is allowed in an ask line; nowhere else.
                hay = text if word.lower() not in ("enzo", "lucia", "nico") else "\n".join(
                    [i["look"]] + [p["text"] for p in i.get("pages", [])])
                self.assertIsNone(re.search(r"\b" + re.escape(word), hay, re.I), f"{i['id']} says {word!r}")

    def test_leaks_follow_the_reveal_graph(self):
        late = {"C12": "flag:ASHTRAY", "C16": "flag:ASHTRAY", "C13": "lucia:L2"}
        for i in EV["items"]:
            on_it = "\n".join([i["look"]] + [p["text"] for p in i.get("pages", [])] + [i["notebook"]])
            everything = item_text(i)
            if i["id"] != "C12":
                self.assertNotRegex(everything, r"(?i)duvall|quarant|\bforty\b|swiss|svizzer", i["id"])
            if i["id"] not in ("C12", "C13"):
                self.assertNotRegex(everything, r"(?i)\bthief\b|\bladro\b", i["id"])
            if i["id"] not in ("C12", "C13", "D03"):
                self.assertNotRegex(everything, r"(?i)\bparis\b|\bparigi\b", i["id"])
            # No object names its owner or the killer on its face. Only the notebook line
            # for a thing seen on a person may name that person.
            self.assertNotRegex("\n".join(p["text"] for p in i.get("pages", []) if not p.get("reading")),
                                r"(?i)\benzo\b|\brinaldi\b", i["id"])
            if i["kind"] != "worn" and i["id"] != "C02_ASSASSINO":
                self.assertNotRegex(on_it, r"(?i)\benzo\b|\brinaldi\b", i["id"])
        for cid, when in late.items():
            self.assertEqual(ITEMS[cid]["available"], when)
        self.assertEqual(ITEMS["C07"]["available"], "lucia:L1", "the glass is found only after L1")
        self.assertEqual(ITEMS["C12_ASH"]["notebook"], "The lemon walk ashtray: cigarette ash.")

    def test_study_things_need_the_study(self):
        for i in EV["items"]:
            if i["room"] == "study":
                self.assertIn(i["available"], ("flag:STUDY_OPEN", "lucia:L1"), i["id"])


class Scenes(unittest.TestCase):
    def beats(self, kinds=("line", "caption", "card", "prompt", "sound")):
        for s in SC["scenes"]:
            for b in s["beats"]:
                if b["type"] in kinds:
                    yield s, b

    def test_shape(self):
        ids = [b["id"] for s in SC["scenes"] for b in s["beats"]]
        self.assertEqual(len(ids), len(set(ids)))
        for s, b in self.beats(("line", "caption", "card", "prompt", "sound", "stage")):
            self.assertIn(b["type"], ("line", "caption", "card", "prompt", "sound", "stage"))
            self.assertTrue(b["text"].strip())
            if b["type"] == "line":
                self.assertIn(b["speaker"], story.SUSPECTS + ("arturo",), b["id"])
                if b["speaker"] != "arturo":
                    self.assertIn(b["emotion"], voice.EMOTIONS, b["id"])
                    self.assertIn(b["gesture"], voice.gestures(b["speaker"]), b["id"])
            if b["type"] == "sound":
                self.assertRegex(b["text"], r"^\[.*\]$", b["id"])

    def test_three_prompts_and_no_more(self):
        self.assertEqual(sum(1 for _, b in self.beats(("prompt",))), 3, "STYLE.md section 9")

    def test_each_prompt_is_one_line_held_for_its_own_moment(self):
        from tools.suspect_brain import hints, settings
        found = story.hints()
        self.assertEqual(len(found), 3)
        self.assertEqual(sorted(p["when"] for p in found), sorted(hints.WHEN))          # one line a moment, every moment used
        for p in found:
            self.assertNotIn("\n", p["text"])
            self.assertLessEqual(len(p["text"]), 84, p["id"])                           # one line on screen
            self.assertIn(p["key"], [a for a, _, _ in settings.ACTIONS], p["id"])
            self.assertNotIn(p["id"], [b["id"] for b in story.scene("OPENING")])        # not played with the opening as well
        # the three between them say how to examine, how to connect and how to accuse, and name no key themselves
        words = " ".join(p["text"] for p in found).lower()
        for must in ("look closely", "join two entries", "accusation"):
            self.assertIn(must, words)
        self.assertNotRegex(words, r"\b(press|tab|esc|key)\b")

    def test_times_are_the_case_times(self):
        allowed = {"22:45", "22:58", "23:00", "23:10", "06:10"}
        for s, b in self.beats():
            for t in re.findall(r"\b\d\d:\d\d\b", b["text"]):
                self.assertIn(t, allowed, b["id"])
                self.assertIn(t, CASE)
        text = " ".join(b["text"] for b in SCENES["OPENING"]["beats"])
        for must in ("eighth summer", "seven summers", "quarter to eleven", "Ten past six", "18 August 1962"):
            self.assertIn(must, text)
        # Counts follow from the case's years: the game since 1955, partners since 1938, Nico since 1950.
        words = {7: "seven", 8: "eighth", 12: "Twelve", 24: "wenty-four"}
        everything = text + " ".join(l["text"] for l in AM["lines"]) + " ".join(b["text"] for s in SC["scenes"] for b in s["beats"])
        for year, n in ((1955, 1962 - 1955 + 1), (1955, 1962 - 1955), (1938, 1962 - 1938), (1950, 1962 - 1950)):
            self.assertIn(str(year), CASE)
            self.assertIn(words[n], everything)
        self.assertNotRegex(everything, r"(?i)\b(six|eight|nine) summers|twenty-(three|five) years|(eleven|thirteen) years")

    def test_opening_keeps_what_the_case_keeps(self):
        shown = " ".join(b["text"] for b in SCENES["OPENING"]["beats"] if b["type"] != "stage")
        # "Nobody mentions the French doors" (CASE.md 3.11); the note, the cufflinks and the midnight page are for later.
        self.assertNotRegex(shown, r"(?i)french door|terrace door|second door|other way in|cufflink|\bnote\b|\bletter\b|thief|duvall|paris")
        enzo = [b["text"] for b in SCENES["OPENING"]["beats"] if b.get("speaker") == "enzo"]
        self.assertTrue(any("key stays with me" in t for t in enzo))
        self.assertTrue(any("Play it properly" in t and "He'd have liked that" in t for t in enzo))

    def test_staging_follows_the_camera_plan(self):
        # Director's staging, DECISIONS.md D22 (relayed by the coordinator on 2026-12-20 from the camera work, PR 20): the jetty is never shown, people leave by the garden
        # steps, the truth's dawn is the card table alone, the study's hall door stands open at 23:00.
        stage = {b["id"]: b["text"] for s in SC["scenes"] for b in s["beats"] if b["type"] == "stage"}
        for bid, text in stage.items():
            if "jetty" in text.lower():
                self.assertRegex(text, r"jetty is never shown", bid)
        self.assertRegex(stage["OPEN_070"], r"(?i)\bblack\b")
        self.assertRegex(stage["OPEN_090"], r"(?i)\bblack\b")
        self.assertRegex(stage["OPEN_320"], r"(?i)\bblack\b.*heard, not seen")
        self.assertRegex(stage["OPEN_180"], r"shut until now.*at 23:00 it stands open")
        self.assertIn("black backing", stage["OPEN_180"], "the hall is not built")
        self.assertNotRegex(stage["OPEN_070"], r"(?i)quarter of an hour|\bminutes\b", "no time CASE.md does not give")
        for bid, text in stage.items():
            self.assertNotRegex(text, r"(?i)carabinier|officer|policem[ae]n|\buniforms?\b|maresciallo", bid)
            self.assertNotRegex(text, r"(?i)\bnot black\b|on the jetty|jetty steps|to the jetty", bid)
        for bid in ("DAWN_E10", "DAWN_N10", "DAWN_WL10", "DAWN_WN10"):
            self.assertIn("garden steps", stage[bid], bid)
        self.assertIn("Enzo is not seen", stage["DAWN_T10"])
        self.assertIn("far off", stage["DAWN_020"])

    def test_no_new_people(self):
        for s, b in self.beats(("line", "caption", "card")):
            self.assertNotRegex(b["text"], r"(?i)\b(butler|gardener|maid|cook|chauffeur|servant|housekeeper|maresciallo|doctor|priest)\b", b["id"])
        dawn = next(b for b in SCENES["DAWN_ARRIVAL"]["beats"] if b["id"] == "DAWN_020")
        self.assertIn("no faces, no voices", dawn["text"])

    def test_every_ending_has_a_scene_and_a_dawn(self):
        want = {v for v in OUTCOMES.values() if v} | {"WRONG_LUCIA", "WRONG_NICO"}
        self.assertEqual(want, set(ENDINGS))
        have = {s.get("ending") for s in SC["scenes"]} - {None}
        self.assertEqual(have, want)
        for e in ENDINGS:
            block = [b for b in story.scene("DAWN_ARRIVAL", {"missing:why"}, ending=e, include_proposed=True) if b.get("for")]
            self.assertTrue(any(b["type"] == "card" for b in block), e)
        for missing in ("why", "when", "how"):
            cards = [b for b in story.scene("DAWN_ARRIVAL", {f"missing:{missing}"}, ending="ENOUGH")
                     if "The trial will be hard" in b["text"]]
            self.assertEqual(len(cards), 1, missing)
        for e in ("WRONG_LUCIA", "WRONG_NICO"):
            last = [b for b in story.scene("DAWN_ARRIVAL", ending=e) if b["type"] == "stage"][-1]
            self.assertRegex(last["text"], r"lemon walk.*lights it with the gold lighter")
        for e in ("NOT_ENOUGH", "WRONG_LUCIA", "WRONG_NICO"):
            cards = [b["text"] for b in story.scene("DAWN_ARRIVAL", ending=e) if b["type"] == "card"]
            self.assertIn("Enzo Rinaldi runs Casa Vale.", cards)

    def test_the_only_confession_is_enzo_in_the_truth(self):
        confess = case.CONFESS + [r"\bI killed him\b", r"\bI sold (the|his|it|them)\b"]
        for s, b in self.beats(("line",)):
            said = any(re.search(p, b["text"], re.I) for p in confess)
            if s["id"] == "ENDING_THE_TRUTH" and b["speaker"] == "enzo":
                continue
            self.assertFalse(said, b["id"])
        truth = " ".join(b["text"] for b in SCENES["ENDING_THE_TRUTH"]["beats"] if b.get("speaker") == "enzo")
        self.assertRegex(truth, r"I killed him")
        # He finishes Arturo's midnight speech; it must hold the burnt fragment's words in order (C12).
        order = ["at midnight", "thief who sits at my own table", "Duvall, Paris", "forty"]
        at = [truth.index(x) for x in order]
        self.assertEqual(at, sorted(at))

    def test_every_written_line_passes_the_guard(self):
        for s, b in self.beats(("line",)):
            who = b["speaker"]
            if who == "arturo" or (s["id"] == "ENDING_THE_TRUTH" and who == "enzo"):
                continue
            self.assertEqual(strict(who, b.get("requires", []), b["text"]), [], f"{b['id']}: {b['text']}")

    def test_the_guard_would_catch_a_bad_line(self):
        # The check above is only worth something if the guard bites.
        self.assertTrue(strict("lucia", [], "I went to the study and he poured me a brandy."))
        self.assertTrue(strict("lucia", ["lucia:L2"], "I saw Enzo at the ashtray with his lighter."))
        self.assertTrue(strict("nico", [], "I stood in the hall and heard a chair go over."))
        self.assertTrue(strict("nico", ["nico:N4"], "Enzo killed him."))
        self.assertTrue(strict("enzo", [], "Duvall paid me forty million."))
        self.assertTrue(strict("enzo", [], "Here, take the key."))

    def test_lines_without_a_condition_come_in_pairs(self):
        # A line that needs L3 must have a partner for the night where L3 never came out, or be an extra.
        for s in SC["scenes"]:
            for token in {t for b in s["beats"] for t in b.get("unless", [])}:
                self.assertTrue(any(token in b.get("requires", []) for b in s["beats"]), f"{s['id']} {token}")


class Ambient(unittest.TestCase):
    def test_shape_and_tags(self):
        ids = [l["id"] for l in AM["lines"]]
        self.assertEqual(len(ids), len(set(ids)))
        for l in AM["lines"]:
            self.assertIn(l["suspect"], story.SUSPECTS)
            self.assertIn(l["moment"], ("approach", "pass", "silence", "leave", "wait"))
            self.assertIn(l["emotion"], voice.EMOTIONS, l["id"])
            self.assertIn(l["gesture"], voice.gestures(l["suspect"]), l["id"])
            self.assertLessEqual(len(l["text"].split()), 30, f"{l['id']}: ambient lines are short")
            self.assertNotRegex(l["text"], r"\d\d:\d\d|\(", l["id"])

    def test_every_line_passes_the_guard_in_its_own_state(self):
        for l in AM["lines"]:
            self.assertEqual(strict(l["suspect"], l.get("requires", []), l["text"]), [], f"{l['id']}: {l['text']}")

    def test_no_line_is_worth_writing_down(self):
        # Nothing ambient may present or reveal a notebook item (rules.no_facts).
        for l in AM["lines"]:
            if l.get("requires"):
                continue
            for iid, item in case.ITEMS.items():
                for way in item.get("mention", []):
                    self.assertFalse(all(re.search(p, l["text"], re.I) for p in way), f"{l['id']} mentions {iid}")
            self.assertNotRegex(l["text"], r"(?i)study|cheque|brandy|ashtray|cufflink|scarf|duvall|thief|fuse|french door|swam", l["id"])

    def test_forms_of_address(self):
        for l in AM["lines"]:
            who, text, req, unl = l["suspect"], l["text"], l.get("requires", []), l.get("unless", [])
            if who == "nico" and "Ispettore" in text:
                self.assertIn("nico:N1", unl, f"{l['id']}: Ispettore only before he has told something true")
            if who == "nico" and "Detective" in text:
                self.assertTrue(any(t.startswith("nico:") for t in req), l["id"])
            if who == "lucia":
                self.assertNotRegex(text, r"(?i)\bcar[oa]\b(?!,? you might)", l["id"])
            if who == "enzo" and "enzo:E4" in req:
                self.assertNotIn("my dear", text, l["id"])
            if who == "enzo" and "my dear" in text and l["moment"] == "approach" and "after" not in l:
                self.assertIn("enzo:E4", unl, f"{l['id']}: the warmth is gone after E4")

    def test_there_is_always_something_to_say(self):
        orders = {s: [l["id"] for l in case.SUSPECTS[s]["layers"]] for s in story.SUSPECTS}
        for who in story.SUSPECTS:
            order = orders[who]
            states = ([set(f"{who}:{x}" for x in order[:n]) for n in range(len(order) + 1)] if who != "enzo" else
                      [set(f"enzo:{x}" for x in combo) for n in range(len(order) + 1) for combo in itertools.combinations(order, n)])
            for tokens in states:
                for moment in ("approach", "pass", "silence", "leave"):
                    for clock in ("23:10", "00:30", "03:30", "05:30"):
                        self.assertIsNotNone(story.ambient(who, moment, tokens, clock), f"{who} {moment} {sorted(tokens)} {clock}")
            self.assertGreaterEqual(len([l for l in AM["lines"] if l["suspect"] == who and l["moment"] == "approach"
                                         and story.allowed(l, set(), "23:10")]), 3, who)

    def test_choice_prefers_what_has_come_out(self):
        self.assertEqual(story.ambient("lucia", "approach", {"lucia:L1", "lucia:L2", "lucia:L3"}, "23:40")["id"], "LUCIA_A07")
        self.assertEqual(story.ambient("enzo", "approach", {"enzo:E4"}, "02:00")["id"], "ENZO_A08")
        first = story.ambient("nico", "approach", set(), "23:10")
        second = story.ambient("nico", "approach", set(), "23:10", used={first["id"]})
        self.assertNotEqual(first["id"], second["id"])
        self.assertEqual(story.night_minutes("23:10") < story.night_minutes("00:30") < story.night_minutes("06:10"), True)


class Voices(unittest.TestCase):
    """Rules read off docs/VOICES.md that a written line can be held to."""

    LUCIA_IT = r"\b(caro|cara|madonna|figurati|tesoro|per carità|pazienza|allora|ecco|basta)\b"
    NICO_NAP = r"(?i)\b(maronna|nun è|gesù|mannaggia|uè|overo|basta)\b"

    def lines(self):
        for s in SC["scenes"]:
            for b in s["beats"]:
                if b["type"] == "line" and b["speaker"] != "arturo":
                    quoting = b.get("quotes") == "arturo"
                    yield b["id"], b["speaker"], b["emotion"], b["text"], quoting
        for l in AM["lines"]:
            yield l["id"], l["suspect"], l["emotion"], l["text"], False

    def test_enzo_never_raises_his_voice_or_swears(self):
        for lid, who, emo, text, quoting in self.lines():
            if who != "enzo" or quoting:
                continue
            self.assertNotIn("!", text, lid)
            self.assertNotRegex(text, self.NICO_NAP.replace("|basta", "") + r"|(?i:\bmadonna\b|damn|\bhell\b|for God)", lid)
            self.assertNotRegex(text, r"(?i)\bplease believe|\bI beg\b|\bI swear\b", f"{lid}: he never pleads")
            self.assertNotRegex(text, r"\bIspettore\b", lid)
            if emo == "cracked":
                self.assertLessEqual(len(guard.sentences(text)), 2, f"{lid}: he cracks for one beat only")

    def test_lucia_goes_plain_when_cold(self):
        for lid, who, emo, text, _ in self.lines():
            if who != "lucia":
                continue
            if emo == "cold":
                self.assertNotRegex(text, "(?i)" + self.LUCIA_IT, f"{lid}: caught is cold, short, no Italian")
            self.assertNotRegex(text, r"\bIspettore\b|my dear Detective", lid)
            self.assertNotRegex(text, r"(?i)poor me|nobody cares|I am so tired|I have nothing left", f"{lid}: never sorry for herself out loud")

    def test_nico_slows_down_when_he_tells_the_truth(self):
        for lid, who, emo, text, _ in self.lines():
            if who != "nico":
                continue
            self.assertNotRegex(text, r"my dear|\bcaro\b", lid)
            if emo == "afraid":
                self.assertNotRegex(text, self.NICO_NAP, f"{lid}: no Neapolitan once the truth is coming out")
        # Hiding something, he is never brief: his first line of the night has to run on.
        first = next(t for lid, who, _, t, _ in self.lines() if lid == "OPEN_160")
        self.assertGreaterEqual(len(first.split()), 12)

    def test_each_calls_the_detective_by_their_own_word(self):
        for lid, who, emo, text, _ in self.lines():
            if "my dear Detective" in text:
                self.assertEqual(who, "enzo", lid)
            if "Ispettore" in text:
                self.assertEqual(who, "nico", lid)

    def test_emotion_and_gesture_belong_together(self):
        # A cracking or caught gesture is not played on a calm line, and the reverse.
        for who in story.SUSPECTS:
            states = voice.VOICES[who]["states"]
            calm = set(states["calm"]["gestures"])
            hard = set(states["caught"]["gestures"]) | set(states["cracking"]["gestures"])
            for lid, w, emo, text, _ in self.lines():
                if w != who:
                    continue
                g = next((b.get("gesture") for s in SC["scenes"] for b in s["beats"] if b["id"] == lid), None) or \
                    next(l["gesture"] for l in AM["lines"] if l["id"] == lid)
                if emo in ("amused", "warm") and g in hard - calm - {"still", "open_hand", "shrug", "meet_eyes"}:
                    self.fail(f"{lid}: {emo} with {g}")


class Period(unittest.TestCase):
    def all_story_text(self):
        for i in EV["items"]:
            yield i["id"], item_text(i)
        for s in SC["scenes"]:
            for b in s["beats"]:
                if b["type"] != "stage":
                    yield b["id"], b["text"]
        for l in AM["lines"]:
            yield l["id"], l["text"]

    def test_nothing_after_1962_and_nothing_modern(self):
        for where, text in self.all_story_text():
            for p in case.ANACHRONISM + voice.MODERN_IDIOM + case.FICTION_BREAK:
                self.assertIsNone(re.search(p, text, re.I), f"{where}: {p}")

    def test_italian_is_never_translated_in_brackets(self):
        for s in SC["scenes"]:
            for b in s["beats"]:
                if b["type"] == "line":
                    self.assertNotIn("(", b["text"], b["id"])

    def test_red_is_kept_for_the_scarf_and_the_lipstick(self):
        # STYLE.md section 1: red appears only on the scarf, Lucia's lipstick and the bougainvillea.
        for i in EV["items"]:
            if i["id"] not in ("C05", "C07", "C01"):
                self.assertNotRegex(item_text(i), r"(?i)\bred\b|\bross[oa]\b|scarlet|crimson", i["id"])


class Interface(unittest.TestCase):
    def test_notebook_has_a_label_for_every_kind(self):
        for kind in {v["kind"] for v in case.ITEMS.values()}:
            self.assertIn(f"notebook.kind.{kind}", UI["strings"])
        for e in ENDINGS:
            self.assertIn(f"ending.{e}", UI["strings"])
        for who in story.SUSPECTS:
            self.assertIn(f"name.{who}", UI["strings"])

    def test_scene_sounds_have_captions(self):
        known = [re.escape(c).replace(r"\{hour\}", r"\w+") for c in UI["sound_captions"]["captions"].values()]
        for s in SC["scenes"]:
            for b in s["beats"]:
                if b["type"] == "sound":
                    self.assertTrue(any(re.fullmatch(k, b["text"]) for k in known), b["id"])

    def test_subtitle_cues_fit(self):
        sub = UI["subtitles"]
        rows = list(csv.reader(io.StringIO(build.tables()["DT_Subtitles.csv"])))[1:]
        self.assertGreater(len(rows), 100)
        for row in rows:
            lines = row[4].split("\n")
            self.assertLessEqual(len(lines), sub["max_lines"], row[0])
            for line in lines:
                self.assertLessEqual(len(line), sub["max_chars"], row[0])
        text = "I can tell you to the lira what twenty-four years are worth, my dear Detective, because I sold them."
        self.assertEqual(" ".join(c.replace("\n", " ") for c in story.cues(text)), text)

    def test_tables_and_page_are_up_to_date(self):
        for path, text in build.outputs().items():
            self.assertTrue(path.exists(), path)
            self.assertEqual(path.read_text(encoding="utf8"), text, f"{path.name} is stale: python -m tools.story.build")
        for name, text in build.tables().items():
            rows = list(csv.reader(io.StringIO(text)))
            self.assertEqual(rows[0][0], "---", name)
            names = [r[0] for r in rows[1:]]
            self.assertEqual(len(names), len(set(names)), f"{name}: row names must be unique")
            self.assertTrue(all(len(r) == len(rows[0]) for r in rows), name)

    def test_the_details_that_waited_as_p6_are_in(self):
        """DECISIONS.md D40: nothing is marked proposed any more."""
        self.assertEqual([i["id"] for i in EV["items"] if i["status"] == "proposed"], [])
        self.assertEqual({i["id"] for i in story.evidence() if i["status"] == "dressing"}, {"D01", "D02", "D03"})
        for s in SC["scenes"]:
            self.assertNotEqual(s.get("status"), "proposed", s["id"])
            for b in s["beats"]:
                self.assertNotEqual(b.get("status"), "proposed", b["id"])
        opening = [b["id"] for b in story.scene("OPENING")]
        self.assertEqual(opening[:6], ["OPEN_010", "OPEN_020", "OPEN_030", "OPEN_040", "OPEN_050", "OPEN_060"])
        self.assertIn("OPEN_360", opening)
        self.assertIn("DAWN_T30", [b["id"] for b in story.scene("DAWN_ARRIVAL", ending="THE_TRUTH")])
        self.assertTrue(story.scene("DAWN_LAST_CALL") and story.scene("ENDING_SILENCE"))
        # Arturo is heard for the toast and nowhere else, and the case file says how the police were called.
        heard = [b["id"] for s in SC["scenes"] for b in s["beats"] if b.get("speaker") == "arturo"]
        self.assertEqual(heard, ["OPEN_030", "OPEN_050", "OPEN_060"])
        self.assertIn("radio-telephone", case.COMMON_KNOWLEDGE)
        self.assertRegex(CASE, r"raises Capri on the radio-telephone")

    def test_proposed_text_can_still_be_left_out(self):
        """The switch stays for the next thing that waits for sign-off: a beat, a scene or an
        item marked proposed is in no scene, list or table unless asked for."""
        ev, sc = json.loads(json.dumps(EV)), json.loads(json.dumps(SC))
        next(i for i in ev["items"] if i["id"] == "D02")["status"] = "proposed"
        next(s for s in sc["scenes"] if s["id"] == "ENDING_SILENCE")["status"] = "proposed"
        opening = next(s for s in sc["scenes"] if s["id"] == "OPENING")
        next(b for b in opening["beats"] if b["id"] == "OPEN_030")["status"] = "proposed"
        real = story.load
        fake = lambda name: {"evidence": ev, "scenes": sc}.get(name) or real(name)
        with mock.patch.object(story, "load", fake), mock.patch.object(build, "load", fake):
            self.assertNotIn("D02", [i["id"] for i in story.evidence()])
            self.assertIn("D02", [i["id"] for i in story.evidence(include_proposed=True)])
            self.assertEqual(story.scene("ENDING_SILENCE"), [])
            self.assertTrue(story.scene("ENDING_SILENCE", include_proposed=True))
            self.assertNotIn("OPEN_030", [b["id"] for b in story.scene("OPENING")])
            lean = "".join(build.tables(include_proposed=False).values())
            for gone in ("D02", "OPEN_030", "SILENT_020", "proposed"):
                self.assertNotIn(gone, lean)
            for kept in ("D01", "OPEN_050", "OPEN_140_S1"):
                self.assertIn(kept, lean)

    def test_six_o_clock(self):
        """CASE.md section 8, "Six o'clock": the last call, and the night that ends with nothing said."""
        from tools.suspect_brain import Engine
        from tools.suspect_brain.providers.mock import MockProvider
        e = Engine(MockProvider(), judge=False)
        self.assertEqual(story.last_call(e.state, "05:59"), [])
        self.assertEqual(story.last_call(e.state, "23:30"), [])
        played = story.last_call(e.state, "06:00")
        self.assertEqual([sid for sid, _ in played], ["DAWN_LAST_CALL", "ACCUSATION_GATHER"])
        self.assertIn("say it properly", " ".join(b["text"] for b in played[0][1]))
        v = e.silence()
        self.assertEqual((v["outcome"], v["ending"], v["final"], v["can_retry"]), ("silence", "NOT_ENOUGH", True, False))
        self.assertTrue(e.state.case_closed)
        self.assertFalse(e.silence()["ok"])
        self.assertFalse(e.accuse("enzo", "He did it with the scarf in the dark for money.")["ok"])
        self.assertEqual(story.last_call(e.state, "06:05"), [])
        after = story.after_accusation(e.state)
        self.assertEqual([sid for sid, _ in after], ["ENDING_SILENCE", "DAWN_ARRIVAL"])
        cards = [b["text"] for b in after[1][1] if b["type"] == "card"]
        self.assertIn("No charge was brought for the death of Arturo Vale.", cards)
        # After a first "not enough" the last call still comes, and silence then ends the night.
        e = Engine(MockProvider(), judge=False)
        self.assertEqual(e.accuse("enzo", "He did it, I am quite sure of that.")["outcome"], "not_enough")
        self.assertTrue(story.last_call(e.state, "06:00"))
        self.assertTrue(e.silence()["ok"])
        self.assertEqual([sid for sid, _ in story.after_accusation(e.state)], ["ENDING_SILENCE", "DAWN_ARRIVAL"])
        # A first "not enough" made at the last call: nobody is sent back into a night that is over.
        e = Engine(MockProvider(), judge=False)
        self.assertEqual(e.accuse("enzo", "He did it, I am quite sure of that.")["outcome"], "not_enough")
        self.assertEqual([s for s, _ in story.after_accusation(e.state)], ["ENDING_NOT_ENOUGH_RETRY"])
        self.assertEqual([s for s, _ in story.after_accusation(e.state, clock="23:40")], ["ENDING_NOT_ENOUGH_RETRY"])
        self.assertEqual([s for s, _ in story.after_accusation(e.state, clock="06:00")], ["ACCUSATION_GATHER"])
        # The same through the game's plain-text door, with nothing of the judge's working in it.
        from tools.suspect_brain import bridge, bridge_ui
        e = Engine(MockProvider(), judge=False)
        row = bridge.silence(e).split(bridge.FIELD)
        self.assertEqual((row[0], row[1], row[2], row[-1]), ("verdict", "silence", "Not enough", "0"))
        silent = [b["text"] for b in story.scene("ENDING_SILENCE", set()) if b["type"] == "caption"]
        self.assertEqual(row[3], silent[0])                 # not the card where Enzo talks his way out
        self.assertEqual(bridge.silence(e).split(bridge.FIELD)[0], "refused")
        self.assertIn("NOT_ENOUGH", bridge_ui.case_status(e))

    def test_readable_dressing_is_never_a_clue(self):
        """CASE.md section 5, "Readable dressing": a notebook line and a question, and nothing else."""
        from tools.suspect_brain import Engine, accusation
        from tools.suspect_brain.leads import LEADS
        from tools.suspect_brain.providers.mock import MockProvider
        dressing = [i for i in story.evidence() if i["status"] == "dressing"]
        self.assertEqual(len(dressing), 3)
        used = {i for l in case.LINKS for i in l["pair"]}
        used |= {i for s in case.SUSPECTS.values() for l in s["layers"] for a in l["alts"]
                 for i in a["present"] + a.get("holding", []) + a.get("shown", [])}
        used |= {i.split(":")[-1] for p in accusation.PILLARS.values() for r in p["routes"]
                 for g in r["needs"] for i in g} | {i for p in accusation.PILLARS.values() for r in p["routes"] for _, c in r["cite"] for i in c}
        e = Engine(MockProvider(), judge=False)
        self.assertEqual(story.leads_on_screen(e.state), [], "nothing is pointed at before it has been read")
        for i in dressing:
            item = case.ITEMS[i["id"]]
            self.assertEqual((item["kind"], item["text"], item["title"]), ("note", i["notebook"], i["title"]))
            self.assertNotIn("mention", item)
            self.assertNotIn(i["id"], used)
            self.assertIn(f"| {i['id']} |", CASE)
            self.assertIn(f'"{i["notebook"]}"', EVIDENCE_MD)
            self.assertEqual(i["available"], "start")
            self.assertEqual([(w, t.lower()) for w, t in LEADS[i["id"]]], [(a["to"], a["about"].lower()) for a in i["ask"]],
                             "the notebook row's lead (tools/suspect_brain/leads.py) is the story's")
            self.assertEqual(e.observe(i["id"]), {"ok": True, "added": [i["id"]]})
            lead = [l for l in story.leads_on_screen(e.state) if l["entry"] == i["id"]]
            self.assertEqual([(l["to"], l["about"]) for l in lead], [(a["to"], a["about"]) for a in i["ask"]])
            for who in story.SUSPECTS:                       # put to anyone, it breaks nobody and presses nobody
                r = e.resolve(who, "What do you say to this?", [i["id"]])
                self.assertIsNone(r["layer"], (who, i["id"]))
                self.assertEqual(r["presented"], [], (who, i["id"]))
            from tools.suspect_brain import bridge             # the game's notebook rows carry the question too
            row = [x.split(bridge.FIELD) for x in bridge.items(e).split(bridge.ROW) if x.split(bridge.FIELD)[1] == i["id"]][0]
            self.assertEqual(row[-1], " | ".join(f"{a['to'].capitalize()}: {a['about']}" for a in i["ask"]))
        request = accusation.build_request(e.state, accusation.precheck(e.state, "Enzo did it for the money."))
        for i in dressing:                                   # the judge never reads them
            self.assertNotIn(i["id"] + ":", request["messages"][0]["content"])


if __name__ == "__main__":
    unittest.main()
