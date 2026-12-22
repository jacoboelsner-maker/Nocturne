"""Suspects' takes on evidence, and connections put to a suspect (DECISIONS.md D61).

    python -m unittest tests.test_reactions

SPOILERS. Stand-in models only: this proves the lines are safe and the rules
reach them, not how a real model plays them.
"""
import re
import unittest

from tools.suspect_brain import Engine, case_data as case, graph, guard, reactions, voice
from tools.suspect_brain.prompt import directive
from tools.suspect_brain.providers import make

CONFRONT = graph.CONFRONT
SEEDS = range(10)


def walk(seeds=SEEDS):
    """Every take that the rules offer at any step of many random routes, with the state it came in.
    Yields (suspect, item, line, violations)."""
    for seed in seeds:
        e = Engine(make("mock"))
        found = []

        def look(engine):
            for s in case.SUSPECTS:
                for i in list(engine.state.notebook):
                    b = engine.resolve(s, CONFRONT, [i])
                    if b["take"]:
                        bad = [v for v in guard.violations(s, engine.state, b["take"]["line"]) if v["severity"] != "style"]
                        found.append((s, i, b["take"]["line"], bad))
            return False
        graph.play(e, seed=seed, until=look)
        yield from found


class Lines(unittest.TestCase):
    def test_every_take_is_for_a_real_thing_someone_else_owns(self):
        for s, d in reactions.REACTIONS.items():
            self.assertIn(s, case.SUSPECTS)
            for i, variants in d.items():
                self.assertIn(i, case.ITEMS, i)
                self.assertNotEqual(case.ITEMS[i].get("by"), s, f"{s} is never shown their own {i}")
                self.assertNotEqual(case.ITEMS[i]["kind"], "note", f"dressing breaks nobody and has no take: {i}")
                self.assertTrue(variants)

    def test_spoken_lines_of_1962(self):
        for s, d in reactions.REACTIONS.items():
            for i, variants in d.items():
                for _, line in variants:
                    with self.subTest(suspect=s, item=i):
                        self.assertLessEqual(len(line.split()), 32, "spoken, at midnight: keep it short")
                        self.assertFalse(re.search(r"\d|[\[\]()*]", line), "times and numbers as words, nothing in brackets")
                        self.assertFalse(any(re.search(p, line, re.I) for p in voice.MODERN_IDIOM), line)
                        self.assertFalse(any(re.search(p, line, re.I) for p in case.ANACHRONISM), line)

    def test_the_killer_is_treated_like_the_others(self):
        """Whatever Lucia or Nico has a take on, Enzo has one too, or it breaks him, or it is his own:
        a thing that leaves only him silent would point at him."""
        enzo = case.SUSPECTS["enzo"]
        breaks = {i for l in enzo["layers"] for a in l["alts"] for i in a["present"]}
        for other in ("lucia", "nico"):
            for i in reactions.REACTIONS[other]:
                parts = set(case.PARTS.get(i, ()))
                with self.subTest(item=i):
                    self.assertTrue(i in reactions.REACTIONS["enzo"] or i in breaks or parts & breaks
                                    or case.ITEMS[i].get("by") == "enzo", i)


class NothingAdmitted(unittest.TestCase):
    """The PC's run on the real model held every clue at once with nobody's secret out, as a
    test door or a hand-built save can (2026-12-21). A take must then stay silent or stay safe:
    it is gated on every admission it takes for granted."""

    def test_every_take_is_safe_with_only_its_own_thing_held(self):
        for s, d in reactions.REACTIONS.items():
            for i in d:
                e = Engine(make("mock"))
                e.grant(i)
                beat = e.resolve(s, CONFRONT, [i])
                if beat["take"]:
                    with self.subTest(suspect=s, item=i):
                        bad = [v for v in guard.violations(s, e.state, beat["take"]["line"]) if v["severity"] != "style"]
                        self.assertEqual(bad, [])

    def test_every_take_is_safe_with_everything_held_and_nothing_admitted(self):
        e = Engine(make("mock"))
        e.grant(*[i for i in case.ITEMS if case.ITEMS[i]["kind"] != "note"])
        for s, d in reactions.REACTIONS.items():
            for i in d:
                line = reactions.take(e.state, s, i)
                if line:
                    with self.subTest(suspect=s, item=i):
                        bad = [v for v in guard.violations(s, e.state, line) if v["severity"] != "style"]
                        self.assertEqual(bad, [])


class OnTheRoute(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.found = list(walk())

    def test_every_take_passes_the_guard_where_it_is_said(self):
        bad = {(s, i, line): v for s, i, line, v in self.found if v}
        self.assertEqual(bad, {}, "a take broke a rule in a state where the rules offer it")

    def test_every_take_can_be_reached(self):
        reached = {(s, i, line) for s, i, line, _ in self.found}
        written = {(s, i, line) for s, d in reactions.REACTIONS.items() for i, vs in d.items() for _, line in vs}
        self.assertEqual(written - reached, set(), "a written take that no route ever offers")


class Engine_(unittest.TestCase):
    def engine(self, *items):
        e = Engine(make("mock"))
        e.grant(*items)
        return e

    def test_first_showing_gets_the_take_and_the_second_does_not(self):
        e = self.engine("C01")
        first = e.say("lucia", CONFRONT, ["C01"])
        self.assertEqual(first["spoken"], reactions.take(e.state, "lucia", "C01"))
        again = e.resolve("lucia", CONFRONT, ["C01"])
        self.assertIsNone(again["take"])
        self.assertNotIn(first["spoken"], directive("lucia", e.state, again))

    def test_the_take_is_in_the_direction_for_a_real_model(self):
        e = self.engine("C10")
        beat = e.resolve("enzo", CONFRONT, ["C10"])
        self.assertIn(reactions.take(e.state, "enzo", "C10"), directive("enzo", e.state, beat))

    def test_a_volunteered_line_comes_before_a_take(self):
        """Enzo's "he was ill", put to Lucia, draws her fixed answer into the notebook."""
        e = self.engine("C12", "C13", "E4")
        r = e.say("lucia", CONFRONT, ["E4"])
        self.assertIn("F_LUCIA_NOT_ILL", r["notebook"])
        r = e.say("nico", CONFRONT, ["E4"])
        self.assertIn("F_NICO_NOT_ILL", r["notebook"])

    def test_enzos_days_put_to_nico_draws_the_bergamot(self):
        e = self.engine("E3")
        e.state.flags.append("STUDY_OPEN")
        self.assertIn("F_NICO_SCENT", e.say("nico", CONFRONT, ["E3"])["notebook"])

    def test_enzos_lost_cufflink_put_to_lucia_draws_the_gold(self):
        e = self.engine("C06", "E2")
        e.state.suspects["lucia"].unlocked += ["L1", "L2"]
        self.assertIn("F_LUCIA_GOLD", e.say("lucia", CONFRONT, ["E2"])["notebook"])


class Gates(unittest.TestCase):
    """States random routes may never reach, set up by hand (reviewer, S-11)."""

    def test_enzo_does_not_own_the_cufflink_before_its_time(self):
        e = Engine(make("mock"))
        e.grant("C06", "C15", "D_CUFFLINK")
        beat = e.resolve("enzo", CONFRONT, ["D_CUFFLINK"])
        self.assertFalse(beat["take"] and "mine" in beat["take"]["line"].lower())

    def test_lucia_says_no_gold_before_she_may(self):
        e = Engine(make("mock"))
        e.grant("C06", "E2")
        e.state.suspects["lucia"].unlocked.append("L1")
        r = e.say("lucia", CONFRONT, ["E2"])
        self.assertNotIn("gold", r["spoken"].lower())
        self.assertNotIn("F_LUCIA_GOLD", r["notebook"])


class Connections(unittest.TestCase):
    """A connection put to a suspect puts both of its lines (D61)."""

    def cracks(self, suspect, item, held, unlocked=()):
        e = Engine(make("mock"))
        e.grant(*held, item)
        e.state.suspects[suspect].unlocked += list(unlocked)
        beat = e.resolve(suspect, CONFRONT, [item])
        return beat["layer"]["id"] if beat["layer"] else None

    def test_enzos_cufflink_breaks_him_as_the_cufflink_does(self):
        self.assertEqual(self.cracks("enzo", "D_CUFFLINK", ["C06", "C15", "N4"]), "E2")

    def test_the_lighter_in_the_dark_breaks_him_as_lucias_word_does(self):
        self.assertEqual(self.cracks("enzo", "D_LIGHTER", ["C14", "L3"]), "E1")

    def test_the_midnight_speech_breaks_him_as_the_page_does(self):
        self.assertEqual(self.cracks("enzo", "D_SPEECH", ["C12", "C13"]), "E4")
        self.assertEqual(self.cracks("enzo", "D_NOTE", ["C13", "C04"]), "E4")

    def test_the_struggle_breaks_lucia_only_in_its_turn(self):
        self.assertEqual(self.cracks("lucia", "D_BLACKOUT", ["N1", "N2"], ["L1", "L2"]), "L3")
        self.assertIsNone(self.cracks("lucia", "D_BLACKOUT", ["N1", "N2"], ["L1"]), "L3 still needs L2")

    def test_a_connection_needs_its_parts_in_the_notebook(self):
        self.assertIsNone(self.cracks("enzo", "D_CUFFLINK", []), "the parts are what break him")

    def test_what_was_shown_is_the_connection_not_its_parts(self):
        e = Engine(make("mock"))
        e.grant("C06", "C15", "N4", "D_CUFFLINK")
        e.say("enzo", CONFRONT, ["D_CUFFLINK"])
        self.assertEqual(e.state.suspects["enzo"].shown, ["D_CUFFLINK"])

    def test_parts_are_what_the_links_say(self):
        for link in case.LINKS:
            for i in link["pair"]:
                self.assertIn(i, case.PARTS[link["grants"]])


if __name__ == "__main__":
    unittest.main()
