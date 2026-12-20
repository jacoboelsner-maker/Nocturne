"""The plain-text door the Unreal game uses (tools/suspect_brain/bridge.py), on the scripted stand-in."""
import time
import unittest

from tools.suspect_brain import bridge
from tools.suspect_brain.engine import Engine
from tools.suspect_brain.providers import make


def rows(text):
    return [r.split(bridge.FIELD) for r in text.split(bridge.ROW)]


class Bridge(unittest.TestCase):
    def setUp(self):
        self.engine = Engine(make("mock"))

    def ask(self, suspect, text, present=()):
        turn = bridge.start_turn(self.engine, suspect, text, present)
        for _ in range(200):
            out = rows(bridge.poll(turn, 0))
            if out[0][2] == "1":
                return out
            time.sleep(0.02)
        self.fail("the turn never finished")

    def test_fields_cannot_carry_separators(self):
        self.assertEqual(bridge.line("say", "a<t>b<BR>c <T> d"), "say<t>a b c d")

    def test_a_turn_arrives_as_rows_and_ends(self):
        out = self.ask("lucia", "Did anything odd happen at dinner?")
        kinds = [r[0] for r in out]
        self.assertEqual(kinds[0], "next")
        self.assertIn("say", kinds)
        self.assertIn(["note", "C04"], [r[:2] for r in out])

    def test_an_unknown_turn_is_a_problem_not_a_hang(self):
        out = rows(bridge.poll("nope", 0))
        self.assertEqual((out[0][2], out[1][0]), ("1", "problem"))

    def test_the_notebook_lists_what_is_held(self):
        self.assertEqual(bridge.items(self.engine), "none")
        self.engine.grant("T1", "C09")
        got = rows(bridge.items(self.engine))
        self.assertEqual([r[1] for r in got], ["T1", "C09"])
        self.assertTrue(all(r[0] == "item" and len(r) == 6 for r in got))   # the sixth field is the "Ask about" leads (D27)

    def test_presenting_a_held_clue_cracks_her_without_naming_it(self):
        self.engine.grant("T1")
        out = self.ask("lucia", "Explain this.", ["T1"])
        self.assertIn(["note", "L1"], [r[:2] for r in out])

    def test_presenting_a_clue_not_held_does_nothing(self):
        out = self.ask("lucia", "Explain this.", ["T1"])
        self.assertNotIn("L1", [r[1] for r in out if r[0] == "note"])

    def test_linking(self):
        self.engine.grant("C13", "C04", "C01")
        good = rows(bridge.link(self.engine, "C13", "C04"))[0]
        self.assertEqual(good[:3], ["link", "1", "D_NOTE"])
        self.assertEqual(rows(bridge.link(self.engine, "C13", "C01"))[0][:2], ["link", "0"])
        self.assertEqual(rows(bridge.link(self.engine, "C13", "C99"))[0][:2], ["link", "0"])
        self.assertIn("D_NOTE", [r[1] for r in rows(bridge.items(self.engine))])

    def test_an_accusation_with_no_reasons_is_refused_and_not_counted(self):
        self.assertEqual(rows(bridge.accuse(self.engine, "enzo", ""))[0][0], "refused")
        self.assertEqual(self.engine.state.accusations, [])

    def test_accusing_the_wrong_person_gives_their_ending(self):
        out = rows(bridge.accuse(self.engine, "lucia", "Lucia strangled him with the red scarf at a quarter to eleven for the money."))[0]
        self.assertEqual(out[0], "verdict")
        self.assertEqual(out[2], "The wrong person")
        self.assertIn("Lucia", out[3])


if __name__ == "__main__":
    unittest.main()