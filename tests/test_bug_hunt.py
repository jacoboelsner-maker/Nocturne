"""Bugs found by the whole-game review of 2026-12-20, each kept fixed by a test here.

    python -m unittest tests.test_bug_hunt
"""
import unittest

from tools import story
from tools.suspect_brain import Engine, achievements, bridge, bridge_ui, case_data as case, clock
from tools.suspect_brain.providers import make


class Reply:
    """A model that says exactly this."""

    def __init__(self, words):
        self.words = words

    def stream(self, request):
        yield self.words


def fields(text):
    return [row.split(bridge.FIELD) for row in text.split(bridge.ROW)]


class SilenceIsNotAnAccusation(unittest.TestCase):
    def test_naming_no_one_does_not_earn_the_accusation_achievement(self):
        engine = Engine(make("mock"))
        engine.silence()
        self.assertNotIn("ACH_ACCUSED", achievements.earned(engine.state))

    def test_naming_someone_still_does(self):
        engine = Engine(make("mock"), judge=False)
        engine.accuse("lucia", "She did it in the study with the cord, for the money he refused her.")
        self.assertIn("ACH_ACCUSED", achievements.earned(engine.state))


class FirstNotEnough(unittest.TestCase):
    WORDS = "It was him because I have a feeling about the way he smiles at people."

    def test_the_first_card_offers_the_second_try_and_not_the_epilogue(self):
        engine = Engine(make("mock"), judge=False)
        first = fields(bridge.accuse(engine, "enzo", self.WORDS))[0]
        self.assertEqual(first[:2] + first[-1:], ["verdict", "not_enough", "1"])
        self.assertEqual(first[3], bridge.NOT_YET_CARD)
        self.assertNotIn("Casa Vale", first[3])
        second = fields(bridge.accuse(engine, "enzo", self.WORDS))[0]
        self.assertEqual(second[-1], "0")
        self.assertEqual(second[3], bridge.ENDINGS["NOT_ENOUGH"][1])

    def test_the_card_is_the_story_files_own_caption(self):
        scene = next(s for s in story.load("scenes")["scenes"] if any(b["id"] == "NOTYET_070" for b in s["beats"]))
        caption = next(b["text"] for b in scene["beats"] if b["id"] == "NOTYET_070")
        self.assertTrue(caption.endswith(bridge.NOT_YET_CARD))


class AttachedThroughTheGamesDoor(unittest.TestCase):
    def test_lines_laid_beside_the_words_reach_the_judge(self):
        engine = Engine(make("mock"), judge=False)
        engine.grant("C12")
        seen = {}
        real = engine.accuse
        engine.accuse = lambda accused, text, attached=(): seen.update(attached=tuple(attached)) or real(accused, text, attached)
        bridge.accuse(engine, "enzo", FirstNotEnough.WORDS, ["C12"])
        self.assertEqual(seen["attached"], ("C12",))
        self.assertEqual(engine.state.accusations[0]["attached"], ["C12"])


class AFirstStoryIsNotWrittenAfterItIsTakenBack(unittest.TestCase):
    TOLD = "I went to my room, then to the study to say goodnight, and out onto the terrace by the lemons."

    def test_lucia_after_her_admission(self):
        engine = Engine(Reply(self.TOLD))
        engine.state.suspects["lucia"].unlocked.append("L1")
        engine.grant("T1", "L1")
        said = engine.say("lucia", "Where were you after dinner?")
        self.assertNotIn("B_LUCIA", said["notebook"])
        self.assertFalse(engine.state.has("B_LUCIA"))

    def test_lucia_before_it(self):
        engine = Engine(Reply("I went to my room, then took the air at the far end of the terrace."))
        self.assertIn("B_LUCIA", engine.say("lucia", "Where were you after dinner?")["notebook"])

    def test_each_first_story_is_tied_to_the_layer_that_replaces_it(self):
        for name, layer in (("lucia", "L1"), ("nico", "N1"), ("enzo", "E1")):
            v = next(v for v in case.SUSPECTS[name]["volunteer"] if v["item"].startswith("B_"))
            self.assertEqual(v.get("when"), {"not": [layer]})

    def test_no_achievement_needs_a_line_a_night_can_pass_by(self):
        engine = Engine(make("mock"))
        engine.grant(*[i for i in case.ITEMS if i not in achievements._MISSABLE])
        earned = achievements.earned(engine.state)
        self.assertIn("ACH_FULL_NOTEBOOK", earned)
        self.assertIn("ACH_LOOSE_ENDS", earned)
        self.assertEqual(achievements._MISSABLE, {"B_LUCIA", "B_NICO", "B_ENZO", "X_LUCIA"})


class OneRuleForAskAbout(unittest.TestCase):
    def leads(self, text, kind, at):
        return {row[1]: row[at] for row in fields(text) if row[0] == kind}

    def test_both_lists_show_the_same_lines(self):
        engine = Engine(make("mock"))
        for item in ("C14", "C03", "C01", "C06"):
            engine.observe(item)
        engine.grant("E1", "C16")
        engine.link("E1", "C16")
        by_items = self.leads(bridge.items(engine), "item", 5)
        by_entries = self.leads(bridge_ui.entries(engine), "entry", 9)
        self.assertEqual(by_items, by_entries)
        self.assertTrue(by_entries["X_CIGARETTE"].startswith("Enzo: "))

    def test_no_line_shows_before_what_it_speaks_of(self):
        engine = Engine(make("mock"))
        engine.observe("C14")           # the lighter, before Lucia has said anything of a flare
        self.assertEqual(self.leads(bridge_ui.entries(engine), "entry", 9)["C14"], "")


class TheCricketsAtThree(unittest.TestCase):
    def test_nobody_says_they_have_stopped_while_they_still_sound(self):
        for row in story.load("ambient")["lines"]:
            if "crickets have stopped" in row["text"].lower():
                self.assertEqual(clock.air(clock.minutes_at(row.get("after", "23:10")))[0], 0.0, row["id"])


if __name__ == "__main__":
    unittest.main()
