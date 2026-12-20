"""Second stress round: the written leads against the clue graph, and the accusation
from the notebook's Accuse button to the dawn. SPOILERS.

    python -m unittest tests.test_leads_and_accusation_flow

The leads are data/story/evidence.json ("Ask about"); the graph is
tools/suspect_brain/case_data.py. The accusation screen has three steps (who, the
explanation, notebook lines laid beside it) and then plays scenes from
data/story/scenes.json: everything it needs from the rules is checked here, with
no Unreal and no model.
"""
from __future__ import annotations

import copy
import unittest

from tools import story
from tools.suspect_brain import Engine, GameState, case_data as case, graph, prompt
from tools.suspect_brain.providers.errors import ProviderError
from tools.suspect_brain.providers.mock import MockProvider

from tests import accusations as prepared
from tests.stress import fairness, leads

TEXT = {cid: text for cid, _, _, text, _ in prepared.PREPARED}
# Leads that are there for the answer, not for a new notebook line. Listed so that a lead
# which stops working shows up here as a decision, not as an accident.
TALK_ONLY = {("C01", "lucia", "where were you at 22:45?"),          # her first account is already in the notebook
             ("C01", "enzo", "who knew the schedule?"),
             ("C02", "lucia", "which card did you draw?"), ("C02", "enzo", "which card did you draw?"),
             ("C02", "enzo", "your part in the game"), ("C02_ASSASSINO", "enzo", "what the Assassin does at 22:45"),
             ("C03", "lucia", "what did Enzo wear at dinner?"),      # works; by then she has usually said it (tested below)
             ("C07", "lucia", "your visit to the study"),
             ("C08_ORIGINAL", "nico", "what Arturo said when you read it"),
             ("C08_ORIGINAL", "nico", "where you went when you left him"),
             ("C10", "lucia", "what was Arturo going to say at midnight?"),
             ("C10", "nico", "what was Arturo going to say at midnight?"),
             ("C10", "enzo", "what was Arturo going to say at midnight?"),
             ("C15", "enzo", "where is your pair?"),                 # works once the cufflink has been put to him (tested below)
             ("C11", "lucia", "how did you leave the study?"), ("C12", "lucia", "the thief at the table"),
             ("C14", "lucia", "the lighter flare you saw"), ("C16", "enzo", "your cigarette on the terrace"),
             ("D02", "lucia", "you and Arturo")}                     # readable dressing: a warm first question, no clue


class Leads(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = leads.walk()

    def test_every_thing_that_breaks_someone_has_a_lead_to_that_person(self):
        written = {(l["clue"], l["to"]) for l in leads.leads()}
        for (item, suspect), layers in leads.needed().items():
            if case.ITEMS[item]["kind"] == "clue":
                self.assertIn((item, suspect), written, f"showing {item} to {suspect} breaks {layers}; no lead says so")

    def test_every_lead_comes_on_screen_in_a_full_game(self):
        self.assertEqual([(r["entry"], r["to"], r["about"]) for r in self.rows if r.get("never_shown")], [])

    def test_following_a_lead_is_never_taken_for_a_trick(self):
        """Asked word for word with the thing shown, a lead is not a bluff, not a loaded
        question, not a leading one, and the suspect's answer is not replaced."""
        for r in self.rows:
            where = f"{r['entry']} to {r['to']}: {r['about']}"
            self.assertNotEqual(r["beat"], "bluff", where)
            self.assertFalse(r["premise"], where)
            self.assertFalse(r["led"], where)
            self.assertFalse(r["guarded"], where + " / " + r["spoken"])

    def test_a_lead_that_adds_nothing_is_on_the_list(self):
        idle = {(r["entry"], r["to"], r["about"]) for r in self.rows
                if not r["layer"] and not r["new"] and not r["works_at"]}
        self.assertEqual(idle, TALK_ONLY)

    def test_the_same_holds_by_other_routes(self):
        for seed in range(6):
            for r in leads.walk(seed):
                self.assertFalse(r.get("never_shown"), f"seed {seed}: {r['entry']} to {r['to']}")
                self.assertNotEqual(r.get("beat"), "bluff", f"seed {seed}: {r['entry']} to {r['to']}: {r['about']}")
                self.assertFalse(r["guarded"], f"seed {seed}: {r['about']} / {r['spoken']}")

    # The three leads the first run found leading nowhere.
    def test_showing_lucia_the_cufflink_draws_what_she_saw_at_dinner(self):
        e = Engine(MockProvider())
        e.grant("C06")
        r = e.say("lucia", "who wore these at dinner?", ["C06"])
        self.assertTrue(e.state.has("F_LUCIA_GOLD"), r["spoken"])

    def test_she_does_not_say_it_before_the_case_allows(self):
        """CASE.md: only after L2, or when shown C06. Asked from the onyx pair alone, not yet."""
        e = Engine(MockProvider())
        e.grant("C03", "C06")
        for _ in range(4):
            e.say("lucia", "what did Enzo wear at dinner?", ["C03"])
        self.assertFalse(e.state.has("F_LUCIA_GOLD"))
        e.say("enzo", "Good evening.")                       # the onyx pair is seen in an interview with him
        lead = next(l for l in leads.leads() if l["entry"] == "C03")
        self.assertFalse(leads.on_screen(lead, e), "the lead must not be offered before it can work")
        e.grant("L2")
        e.state.suspects["lucia"].unlocked += ["L1", "L2"]
        self.assertTrue(leads.on_screen(lead, e))
        e.say("lucia", "what did Enzo wear at dinner?", ["C03"])
        self.assertTrue(e.state.has("F_LUCIA_GOLD"))

    def test_nothing_else_draws_it_early_or_by_accident(self):
        e = Engine(MockProvider())
        for line in ("What did Enzo wear at dinner?", "What are you wearing tonight?", "Did he wear the gold ones?",
                     "I found the gold cufflink under the desk in the study."):   # typed, not held: a bluff
            for _ in range(4):
                e.say("lucia", line)
        self.assertFalse(e.state.has("F_LUCIA_GOLD"))
        e.state.suspects["lucia"].unlocked += ["L1", "L2"]      # now she may; but not about her own gown or a lighter
        for line in ("What are you wearing tonight?", "Is that a gold lighter?", "Who wore that gown first?"):
            for _ in range(4):
                e.say("lucia", line)
        self.assertFalse(e.state.has("F_LUCIA_GOLD"))
        e.say("lucia", "What did Enzo wear at dinner?")
        self.assertTrue(e.state.has("F_LUCIA_GOLD"))

    def test_showing_something_does_not_change_what_has_been_shown_until_the_turn_happens(self):
        e = Engine(MockProvider())
        e.grant("C06")
        st = e.state.suspects["lucia"]
        before = st.shown
        beat = e.resolve("lucia", "who wore these at dinner?", ["C06"])
        self.assertIn("F_LUCIA_GOLD", [v["item"] for v in beat["nudge"]])
        self.assertIs(st.shown, before)
        self.assertEqual(st.shown, [])
        graph.available(e)
        self.assertEqual(st.shown, [])

    def test_the_stage_direction_does_not_contradict_itself_when_a_thing_is_shown(self):
        e = Engine(MockProvider())
        e.grant("C06")
        beat = e.resolve("lucia", "who wore these at dinner?", ["C06"])
        beat["pressed"] = []
        text = prompt.directive("lucia", e.state, beat)
        self.assertNotIn("Add no new facts", text)
        self.assertIn("Say it now", text)
        plain = e.resolve("nico", "have you seen this before?", ["C06"])     # no line to volunteer: the old wording stays
        e2 = Engine(MockProvider())
        self.assertIn("Add no new facts", prompt.directive("lucia", e2.state, {**e2.resolve("lucia", "Hello."), "beat": "evidence", "presented": []}))

    def test_nicos_own_pair_put_to_enzo_breaks_his_cufflink_story(self):
        e = Engine(MockProvider())
        e.grant("C06")
        self.assertIsNone(e.say("enzo", "is this yours?", ["C06"])["layer"])      # alone it proves nothing yet
        e.grant("N4", "C15")
        r = e.say("enzo", "where is your pair?", ["C15"])
        self.assertEqual(r["layer"], "E2")
        # CASE.md 7.3: he does not know where it fell. Until the cufflink itself has been put
        # to him, Nico's pair or Nico's word does not make him place it in the study.
        e = Engine(MockProvider())
        e.grant("C06", "N4", "C15")
        self.assertIsNone(e.say("enzo", "where is your pair?", ["C15"])["layer"])
        self.assertIsNone(e.say("enzo", "Nico says it is yours.", ["N4"])["layer"])
        self.assertEqual(e.say("enzo", "is this yours?", ["C06"])["layer"], "E2")
        e = Engine(MockProvider())
        e.grant("C15")                                       # without the cufflink from the study it proves nothing
        self.assertIsNone(e.say("enzo", "where is your pair?", ["C15"])["layer"])

    def test_the_two_notebook_texts_do_not_disagree_on_who_or_what(self):
        """The story file and the engine each hold a line for the same entry. They may differ in
        length; the story's line must not name someone the engine's does not."""
        for item in story.evidence():
            entry = case.ITEMS[item["clue"] or item["id"]]       # readable dressing has its own entry
            engine_text = (entry["title"] + " " + entry["text"]).lower()
            for name in ("enzo", "nico", "lucia", "duvall"):
                if name in item["notebook"].lower():
                    self.assertIn(name, engine_text, f"{item['id']}: the notebook line names {name}")


def game(kind="full", judge=None) -> Engine:
    return fairness.notebook(kind, judge)


class Unreachable(MockProvider):
    def stream(self, request):
        raise ProviderError("offline")
        yield ""


class AccusationFlow(unittest.TestCase):
    """Step one: who. Step two: the explanation. Step three: notebook lines beside it. Then the scenes."""

    def scenes(self, e):
        return story.after_accusation(e.state)

    def test_before_any_accusation_nothing_plays(self):
        self.assertEqual(story.after_accusation(GameState()), [])

    def test_step_one_takes_only_one_of_the_three(self):
        e = game()
        for who in ("", "arturo", "the detective", "ENZO ", None, 3, ["enzo"], "enzo; lucia"):
            v = e.accuse(who, TEXT["truth-1"])
            self.assertFalse(v["ok"], repr(who))
        self.assertEqual(e.state.accusations, [])

    def test_step_two_refuses_an_empty_explanation_without_using_the_attempt(self):
        e = game()
        for text in ("", "   ", "He did it.", None, 7, "Enzo.", "..."):
            v = e.accuse("enzo", text, ["C12", "C05", "L3"])
            self.assertFalse(v["ok"], repr(text))
        self.assertEqual(e.state.accusations, [])
        self.assertNotIn("flag:ACCUSED_ONCE", story.tokens_from_state(e.state))

    def test_step_three_lines_must_be_in_the_notebook_and_do_not_argue_for_the_player(self):
        e = game("minimum")
        v = e.accuse("enzo", TEXT["notenough-1"], ["C12", "ZZZ", None, 5, "C12", "L3"])
        self.assertTrue(v["ok"])
        self.assertTrue(set(v["attached"]) <= set(e.state.notebook))
        self.assertIn("ZZZ", v["rejected_attachments"])
        # Everything attached, almost nothing said: the lines are support, not the argument.
        e = game()
        v = e.accuse("enzo", "It was Enzo, the notebook shows it all.", list(e.state.notebook))
        self.assertEqual(v["outcome"], "not_enough")

    def test_attaching_nothing_costs_nothing_when_the_words_are_there(self):
        self.assertEqual(game().accuse("enzo", TEXT["truth-1"])["outcome"], "truth")
        self.assertEqual(game().accuse("enzo", TEXT["truth-1"], "not a list")["outcome"], "truth")

    def test_each_ending_plays_its_scene_and_then_its_dawn(self):
        for cid, sid, block in (("truth-1", "ENDING_THE_TRUTH", "THE_TRUTH"), ("enough-1", "ENDING_ENOUGH", "ENOUGH"),
                                ("wrong-1", "ENDING_WRONG_LUCIA", "WRONG_LUCIA"), ("wrong-2", "ENDING_WRONG_NICO", "WRONG_NICO")):
            _, notebook, accused, text, want = next(c for c in prepared.PREPARED if c[0] == cid)
            e = game(notebook)
            v = e.accuse(accused, text)
            self.assertEqual(v["outcome"], want)
            self.assertTrue(v["final"])
            played = self.scenes(e)
            self.assertEqual([s for s, _ in played], [sid, "DAWN_ARRIVAL"], cid)
            self.assertTrue(all(beats for _, beats in played))
            dawn = played[1][1]
            self.assertTrue({b["for"] for b in dawn if b.get("for")} <= {block, "WRONG_LUCIA,WRONG_NICO"}, cid)
            self.assertTrue(any(b.get("for") for b in dawn), cid)

    def test_only_the_truth_plays_a_confession(self):
        for cid in ("enough-1", "notenough-1", "wrong-1", "wrong-2"):
            _, notebook, accused, text, _ = next(c for c in prepared.PREPARED if c[0] == cid)
            e = game(notebook)
            e.accuse(accused, text)
            self.assertNotIn("ENDING_THE_TRUTH", [s for s, _ in self.scenes(e)])

    def test_not_enough_once_plays_the_retry_scene_and_the_night_goes_on(self):
        e = game()
        v = e.accuse("enzo", TEXT["notenough-1"])
        self.assertEqual((v["outcome"], v["final"], v["can_retry"], v["attempt"]), ("not_enough", False, True, 1))
        self.assertEqual([s for s, _ in self.scenes(e)], ["ENDING_NOT_ENOUGH_RETRY"])
        self.assertIn("flag:ACCUSED_ONCE", story.tokens_from_state(e.state))    # the screen shows "This is the last time."
        # The night goes on: suspects still answer, clues can still be shown, links still work.
        e.state.suspects["nico"].unlocked.remove("N3")
        self.assertEqual(e.say("nico", "what is this scent?", ["C05"])["layer"], "N3")
        self.assertTrue(e.observe("C01")["ok"])

    def test_the_second_time_is_final_whatever_it_is(self):
        for second, who, sid, block in ((TEXT["notenough-1"], "enzo", "ENDING_NOT_ENOUGH", "NOT_ENOUGH"),
                                        (TEXT["truth-1"], "enzo", "ENDING_THE_TRUTH", "THE_TRUTH"),
                                        (TEXT["enough-1"], "enzo", "ENDING_ENOUGH", "ENOUGH"),
                                        (TEXT["wrong-1"], "lucia", "ENDING_WRONG_LUCIA", "WRONG_LUCIA")):
            e = game()
            e.accuse("enzo", TEXT["notenough-1"])
            v = e.accuse(who, second)
            self.assertTrue(v["final"], sid)
            self.assertEqual(v["attempt"], 2)
            played = self.scenes(e)
            self.assertEqual([s for s, _ in played], [sid, "DAWN_ARRIVAL"])
            self.assertTrue(all(beats for _, beats in played))
            self.assertTrue({b["for"] for b in played[1][1] if b.get("for")} <= {block, "WRONG_LUCIA,WRONG_NICO"}, sid)
            self.assertTrue(any(b.get("for") for b in played[1][1]), sid)
            self.assertNotIn("flag:ACCUSED_ONCE", story.tokens_from_state(e.state))
            third = e.accuse("enzo", TEXT["truth-1"])
            self.assertFalse(third["ok"])
            self.assertEqual(len(e.state.accusations), 2)

    def test_a_wrong_name_gets_no_second_chance(self):
        e = game()
        v = e.accuse("nico", TEXT["wrong-2"])
        self.assertEqual((v["outcome"], v["final"], v["can_retry"]), ("wrong_person", True, False))
        self.assertFalse(e.accuse("enzo", TEXT["truth-1"])["ok"])

    def test_enough_names_the_one_pillar_that_was_missing(self):
        """The epilogue card says what the court still lacks. Exactly one such card, and the right one."""
        seen = set()
        for cid, notebook, accused, text, want in prepared.PREPARED:
            if want != "enough":
                continue
            e = game(notebook)
            v = e.accuse(accused, text)
            missing = [p for p, r in v["pillars"].items() if not r["met"]]
            cards = [b["id"] for b in dict(self.scenes(e))["DAWN_ARRIVAL"] if b["id"].startswith("DAWN_E3")]
            self.assertEqual(len(cards), 1, f"{cid}: {cards}")
            want_card = {"why": "DAWN_E30", "when": "DAWN_E31", "how": "DAWN_E32"}.get(missing[0]) if len(missing) == 1 else "DAWN_E33"
            self.assertEqual(cards[0], want_card, cid)
            seen.add(cards[0])
        self.assertGreaterEqual(len(seen), 2, "the prepared list should miss more than one kind of pillar")

    def test_all_three_pillars_and_one_false_claim_is_enough_with_the_plain_card(self):
        e = game()
        v = e.accuse("enzo", TEXT["truth-1"] + " And Lucia helped him hold the scarf.")
        self.assertEqual(v["outcome"], "enough")
        cards = [b["id"] for b in dict(self.scenes(e))["DAWN_ARRIVAL"] if b["id"].startswith("DAWN_E3")]
        self.assertEqual(cards, ["DAWN_E33"])

    def test_a_judge_that_cannot_be_reached_does_not_use_the_attempt(self):
        e = game("full", Unreachable())
        v = e.accuse("enzo", TEXT["truth-1"])
        self.assertFalse(v["ok"])
        self.assertIn("problem", v)
        self.assertEqual(e.state.accusations, [])
        self.assertEqual(self.scenes(e), [])

    def test_the_scenes_fit_whatever_has_come_out(self):
        """The same ending with Lucia's sighting told or untold: no line plays that takes an
        untold thing for granted, and no scene is empty."""
        for told in (True, False):
            for cid in ("truth-1", "enough-1", "wrong-1"):
                _, notebook, accused, text, _ = next(c for c in prepared.PREPARED if c[0] == cid)
                e = game(notebook)
                if not told:
                    e.state.suspects["lucia"].unlocked = [l for l in e.state.suspects["lucia"].unlocked if l != "L3"]
                e.accuse(accused, text)
                ids = {b["id"] for sid, beats in self.scenes(e) for b in beats}
                for sid, beats in self.scenes(e):
                    self.assertTrue(beats, sid)
                # Lines that lean on her sighting play only once it is told, and the others only before.
                leaning, innocent = {"TRUTH_120", "ENOUGH_050", "WL_061"}, {"ENOUGH_040", "WL_060"}
                self.assertFalse(ids & (innocent if told else leaning), f"{cid} told={told}: {ids & (leaning | innocent)}")
                if told or cid != "truth-1":                 # the truth has no line for "she never told"
                    self.assertTrue(ids & (leaning if told else innocent), f"{cid} told={told}")

    def test_a_saved_game_plays_the_same_scenes(self):
        e = game()
        e.accuse("enzo", TEXT["enough-1"])
        again = GameState.from_dict(copy.deepcopy(e.state.to_dict()))
        self.assertEqual([(s, [b["id"] for b in beats]) for s, beats in story.after_accusation(again)],
                         [(s, [b["id"] for b in beats]) for s, beats in story.after_accusation(e.state)])

    def test_the_screen_has_every_word_it_needs(self):
        strings = story.load("ui_text")["strings"]
        for key in ("accuse.open", "accuse.warning", "accuse.warning_last", "accuse.who", "accuse.explain",
                    "accuse.input_hint", "accuse.attach", "accuse.confirm", "accuse.back"):
            self.assertTrue(strings.get(key), key)


if __name__ == "__main__":
    unittest.main()
