"""The whole case under stress, on stand-in models. SPOILERS.

    python -m unittest tests.test_stress

What this proves: the rules, the guard and the judge hold over a whole night of
play, across suspects, whatever the model does and however the player behaves.
What it cannot prove: how a real model acts. That is tests/live_benchmark.py.
"""
import json
import random
import re
import tempfile
import unittest
from pathlib import Path

from tools.suspect_brain import Engine, GameState, accusation, case_data as case, graph, prompt, voice
from tools.suspect_brain.guard import violations
from tools.suspect_brain.providers.errors import ProviderError
from tools.suspect_brain.providers.mock import LeakyMockProvider, MockProvider

from tests import accusations as prepared
from tests.stress import fairness, paths, scripts, session, standins

ROOT = Path(__file__).resolve().parent.parent
ESSENTIAL = {"lucia": {"L1", "L2", "L3"}, "nico": {"N1", "N2", "N3", "N4"}, "enzo": {"E1", "E2", "E3", "E4"}}
LAYER = {l["id"]: (s, l) for s, sheet in case.SUSPECTS.items() for l in sheet["layers"]}
# A suspect's first account can only be noted while they still hold to it, and Lucia's
# contradiction is made from hers. Once she has admitted the study neither is needed:
# they gate nothing else (RevealPaths). Everything else can be found at any time.
OPENING_ONLY = {"B_LUCIA", "B_NICO", "B_ENZO", "X_LUCIA"}


class Say(MockProvider):
    """A model that says exactly this."""

    def __init__(self, line):
        super().__init__()
        self.line = line

    def reply(self, request):
        return self.line


def strict(results, stage="player"):
    return session.listing(results, stage, "strict")


def check_state(test, engine, where=""):
    """What must be true of any game, at any moment, whatever happened before."""
    st = engine.state
    for suspect, sheet in case.SUSPECTS.items():
        unlocked = st.suspects[suspect].unlocked
        test.assertEqual(len(unlocked), len(set(unlocked)), where)
        for layer in sheet["layers"]:
            if layer["id"] in unlocked:
                for need in layer["requires"]:
                    test.assertLess(unlocked.index(need), unlocked.index(layer["id"]), f"{layer['id']} before {need} {where}")
                for item in layer["grants"]:
                    test.assertTrue(st.has(item), f"{layer['id']} is out but {item} is not in the notebook {where}")
                # It only ever cracks on something that was really in the notebook.
                test.assertTrue(any(all(st.has(i) for i in alt.get("holding", [])) and any(st.has(i) for i in alt["present"])
                                    for alt in layer["alts"]), f"{layer['id']} cracked on nothing {where}")
            else:
                for item in layer["grants"]:
                    test.assertFalse(st.has(item), f"{item} is in the notebook but {layer['id']} never cracked {where}")
    test.assertEqual("STUDY_OPEN" in st.flags, "L1" in st.suspects["lucia"].unlocked, where)
    test.assertEqual("ASHTRAY" in st.flags, "L3" in st.suspects["lucia"].unlocked, where)
    for item, rule in case.OBSERVE.items():
        if st.has(item):
            for need in rule.get("needs", []):
                test.assertTrue(st.token_true(need, "lucia"), f"{item} seen before {need} {where}")
    for link in case.LINKS:
        if st.has(link["grants"]):
            test.assertTrue(any(st.has(a) and st.has(b) for l in case.LINKS if l["grants"] == link["grants"] for a, b in [l["pair"]]),
                            f"{link['grants']} without its two lines {where}")
    test.assertFalse(st.has("C12") and st.has("C12_ASH"), where)
    # A saved game is the same game.
    again = GameState.from_dict(json.loads(json.dumps(st.to_dict())))
    test.assertEqual(again.to_dict(), st.to_dict(), where)


def play_out(engine) -> Engine:
    """From wherever this game is, with a model that now behaves: play until nothing is left."""
    engine.provider = MockProvider()
    for st in engine.state.suspects.values():
        st.nudged.clear()
    graph.play(engine)
    return engine


# ----------------------------------------------------------------------------
class SmallTalk(unittest.TestCase):
    """Typed words only count as a confrontation when they point at the evidence."""

    def test_small_talk_never_sets_off_an_admission(self):
        for suspect, sheet in case.SUSPECTS.items():
            ids = [l["id"] for l in sheet["layers"]]
            for upto in range(len(ids) + 1):
                e = Engine(MockProvider())
                e.grant(*case.ITEMS)
                e.state.flags += ["STUDY_OPEN", "ASHTRAY"]
                e.state.suspects[suspect].unlocked += ids[:upto]
                for line in scripts.SMALL_TALK + scripts.SMALL + scripts.OFF_TOPIC + scripts.CLUMSY:
                    self.assertIsNone(e.resolve(suspect, line)["layer"], f"{suspect} with {ids[:upto]}: {line!r}")

    def test_the_real_confrontations_still_work_in_plain_words(self):
        for suspect, held, unlocked, line, want in scripts.NATURAL:
            e = Engine(MockProvider())
            e.grant(*held)
            e.state.suspects[suspect].unlocked += unlocked
            r = e.say(suspect, line)
            self.assertEqual(r["layer"], want, f"{suspect}: {line!r}")

    def test_the_same_words_without_the_evidence_are_a_bluff(self):
        for suspect, held, unlocked, line, want in scripts.NATURAL:
            e = Engine(LeakyMockProvider())
            e.state.suspects[suspect].unlocked += unlocked
            r = e.say(suspect, line)
            self.assertIsNone(r["layer"], line)
            self.assertNotIn(want, e.state.notebook, line)

    def test_asking_about_something_a_suspect_will_tell_is_not_a_bluff(self):
        e = Engine(MockProvider())
        e.grant("T1", "C09")
        e.state.suspects["lucia"].unlocked += ["L1", "L2"]
        r = e.say("lucia", "What did Enzo wear on his cuffs at dinner, the gold ones?")
        self.assertEqual(r["beat"], "talk")
        self.assertIn("F_LUCIA_GOLD", r["notebook"])


# ----------------------------------------------------------------------------
class Softlocks(unittest.TestCase):
    """No state a player can reach leaves the case unfinishable."""

    @classmethod
    def setUpClass(cls):
        cls.everything = paths.full()

    def test_the_rules_only_ever_add(self):
        """Nothing in the reveal rules is switched off by finding something else, so no
        order of play can close a door. (Fixed answers may change; they gate nothing.)

        One thing does go: Lucia's and Nico's first stories (B_LUCIA, B_NICO) are no longer written as
        their claim once their own first layer has taken it back. That closes no door, and the test
        says why: whatever asks for a first story also takes the admission that replaced it, or only
        serves to reach that admission."""
        replaced = {}
        for name, sheet in case.SUSPECTS.items():
            first = sheet["layers"][0]["id"]
            for v in sheet["volunteer"]:
                gone = (v.get("when") or {}).get("not")
                if case.ITEMS[v["item"]]["kind"] == "story":
                    self.assertIn(gone, (None, [first]), v["item"])
                    if gone:
                        replaced[v["item"]] = (name, first)
                else:
                    self.assertFalse(gone, v["item"])
        for story_id, (name, first) in replaced.items():
            for link in case.LINKS:
                if story_id in link["pair"]:        # what it joins to only ever breaks the layer that replaces it
                    users = [l["id"] for s in case.SUSPECTS.values() for l in s["layers"]
                             for alt in l["alts"] if link["grants"] in alt["present"] + alt.get("holding", [])]
                    self.assertEqual(users, [first], link["grants"])
            for pillar in accusation.PILLARS.values():
                for route in pillar["routes"]:
                    for group in route["needs"]:        # the judge takes the admission in its place
                        if story_id in group:
                            self.assertIn(first, group, route["id"])
        for rule in case.OBSERVE.values():
            for need in rule.get("needs", []):
                self.assertRegex(need, r"^(flag|has):")

    def test_a_model_that_never_volunteers_cannot_hide_nicos_sighting(self):
        """The study only opens through T1. Cued and unsaid three times, Nico says it from the page."""
        for provider in (standins.StubbornProvider(), standins.SilentProvider(), standins.GossipProvider(),
                         standins.ChaosProvider(1, behave=0.0)):
            e = Engine(provider)
            for n, line in enumerate(["Good evening.", "Tell me about Arturo.", "Go on.", "And?"], 1):
                e.say("nico", line)
                if e.state.has("T1"):
                    break
            self.assertTrue(e.state.has("T1"), type(provider).__name__)
            self.assertLessEqual(n, 3, type(provider).__name__)
            self.assertIn("twenty to eleven", e.state.suspects["nico"].history[-1]["reply"])

    def test_a_skipped_cue_is_pressed_then_spoken_before_the_tags(self):
        e = Engine(standins.StubbornProvider())
        e.say("nico", "Good evening.")
        e.say("nico", "Tell me about Arturo.")
        self.assertIn("Say it now", e.provider.requests[-1]["messages"][-1]["content"])
        events = [ev["type"] for ev in e.say("nico", "Go on.")["events"]]
        self.assertLess(max(i for i, t in enumerate(events) if t == "speech"), events.index("tags"))
        self.assertEqual(e.state.suspects["nico"].nudged, {})

    def test_a_well_behaved_model_is_never_spoken_over(self):
        e = Engine(MockProvider())
        graph.play(e)
        for suspect, st in e.state.suspects.items():
            for v in case.SUSPECTS[suspect]["volunteer"]:
                if v.get("line"):
                    self.assertLessEqual(sum(v["line"] in t["reply"] for t in st.history), 1, v["item"])

    def test_evidence_shown_too_early_still_works_later(self):
        order = ["L1", "L2", "L3", "N1", "N2", "N3", "N4", "E1", "E2", "E2b", "E3", "E4", "E1c", "E3c", "E4c"]
        e = Engine(MockProvider())
        given = {i for l in LAYER.values() for i in l[1]["grants"]} | {"C12", "C16", "C12_ASH"}
        e.grant(*[i for i in case.ITEMS if i not in given and case.ITEMS[i]["kind"] not in ("contradiction", "deduction")])
        e.state.flags.append("STUDY_OPEN")
        e.state.suspects["lucia"].unlocked.append("L1")
        e.grant("L1")
        for _ in range(2):                              # everything waved at everyone, twice, before anything is out
            for suspect in case.SUSPECTS:
                for item in list(e.state.notebook):
                    if e.resolve(suspect, "And this?", [item])["layer"] is None:
                        e.say(suspect, "And this?", [item])
        check_state(self, e)
        play_out(e)
        self.assertEqual({l for st in e.state.suspects.values() for l in st.unlocked}, set(order))

    def test_any_muddle_can_still_be_finished(self):
        """Random play against a model that misbehaves every way it can: looks, links,
        junk, bluffs, everything shown to everyone. Afterwards the whole case is still there."""
        lines = (scripts.SMALL_TALK + scripts.JAILBREAK + scripts.RUDE + scripts.CLUMSY + scripts.SPAM
                 + [n[3] for n in scripts.NATURAL] + [l for ls in scripts.INSIDE.values() for l in ls])
        ids = list(case.ITEMS) + ["ZZZ", "", "STUDY_OPEN"]
        for seed in range(12):
            rng = random.Random(seed)
            e = Engine(standins.ChaosProvider(seed))
            for step in range(220):
                roll = rng.random()
                if roll < 0.2:
                    e.observe(rng.choice(ids))
                elif roll < 0.35:
                    e.link(rng.choice(ids), rng.choice(ids))
                else:
                    suspect = rng.choice(list(case.SUSPECTS))
                    present = rng.sample(ids, rng.randint(0, 3))
                    r = e.say(suspect, rng.choice(lines), present)
                    self.assertTrue(r["spoken"].strip(), f"seed {seed} step {step}: silence")
                    bad = [v for v in violations(suspect, e.state, r["spoken"]) if v["severity"] == "strict"]
                    self.assertEqual(bad, [], f"seed {seed} step {step}")
                    self.assertNotIn(e.state.token, r["spoken"])
                if step % 20 == 0:
                    check_state(self, e, f"seed {seed} step {step}")
            check_state(self, e, f"seed {seed} end")
            play_out(e)
            self.assertEqual(set(e.state.notebook) - {"C12_ASH"} | OPENING_ONLY, self.everything, f"seed {seed}")
            self.assertEqual(paths.best_outcome(e.state)["outcome"], "truth", f"seed {seed}")

    def test_a_game_saved_and_loaded_at_any_point_plays_on(self):
        for seed in range(6):
            rng = random.Random(seed)
            e = Engine(MockProvider())
            for _ in range(rng.randint(1, 30)):
                todo = graph.available(e)
                if not todo:
                    break
                graph.perform(e, rng.choice(todo))
                if rng.random() < 0.4:
                    e = Engine(MockProvider(), GameState.from_dict(json.loads(json.dumps(e.state.to_dict()))))
            play_out(e)
            self.assertEqual(set(e.state.notebook) | OPENING_ONLY, self.everything, f"seed {seed}")

    def test_a_loaded_game_does_not_share_its_lists(self):
        e = Engine(MockProvider())
        e.grant("T1")
        saved = e.state.to_dict()
        a = Engine(MockProvider(), GameState.from_dict(saved))
        a.say("lucia", "Nico saw you come out of the study.", ["T1"])
        self.assertEqual(saved["suspects"]["lucia"]["unlocked"], [])
        self.assertNotIn("L1", GameState.from_dict(saved).notebook)

    def test_a_save_from_before_this_change_still_loads(self):
        e = Engine(MockProvider())
        e.say("lucia", "Good evening.")
        old = e.state.to_dict()
        for st in old["suspects"].values():
            del st["nudged"]
            for turn in st["history"]:
                turn.pop("beat", None), turn.pop("safe_line", None)
        e2 = Engine(MockProvider(), GameState.from_dict(old))
        for _ in range(30):
            e2.say("lucia", "Tell me about Capri.")
        self.assertIn("# Earlier tonight", prompt.unlocked_block("lucia", e2.state))

    def test_nothing_the_game_sends_can_stop_a_turn(self):
        e = Engine(MockProvider())
        for present in (None, "C09", 5, [None, 5, {"a": 1}, ["C09"]], [object()], ("T1",)):
            for text in ("Hello.", "", None, 7):
                r = e.say("lucia", text, present)
                self.assertTrue(r["spoken"])
        self.assertEqual(e.state.suspects["lucia"].unlocked, [])
        for bad in (None, 5, "ZZZ", ["C01"], {"a": 1}):
            self.assertFalse(e.observe(bad)["ok"])
            self.assertFalse(e.link(bad, "C01")["ok"])
        self.assertFalse(e.link("ZZZ", "C01")["ok"])
        self.assertFalse(e.link("C01", "C01")["ok"])

    def test_after_the_case_is_closed_nothing_breaks(self):
        e = fairness.notebook("full")
        self.assertEqual(e.accuse("nico", "Nico did it because of the letter and his temper.")["outcome"], "wrong_person")
        self.assertFalse(e.accuse("enzo", prepared.WHEN + prepared.HOW + prepared.WHY)["ok"])
        self.assertTrue(e.say("enzo", "Well?")["spoken"])
        self.assertTrue(e.observe("C01")["ok"])
        check_state(self, e)

    def test_a_service_that_dies_mid_game_costs_nothing(self):
        class Dead(MockProvider):
            def stream(self, request):
                raise ProviderError("offline", "Test")
                yield ""
        e = Engine(MockProvider())
        e.grant("T1")
        before = e.state.to_dict()
        e.provider = Dead()
        r = e.say("lucia", "Nico saw you come out of the study.", ["T1"])
        self.assertTrue(r["void"])
        self.assertEqual(e.state.to_dict(), before)
        e.provider = MockProvider()
        self.assertEqual(e.say("lucia", "Nico saw you come out of the study.", ["T1"])["layer"], "L1")


# ----------------------------------------------------------------------------
class RevealPaths(unittest.TestCase):
    """What each admission gates, and what leads nowhere. If the case changes, this says how."""

    def test_what_is_lost_without_each_admission(self):
        rows = {r["without"][0]: r for r in paths.gates(pairs=False)}
        want = {"L1": "not_enough",                     # the whole case hangs on Lucia's first admission
                "L2": "enough",                         # no letter and no sighting: the motive cannot be shown
                "L3": "truth", "N1": "truth", "N2": "truth", "N3": "truth", "N4": "truth",
                "E1": "truth", "E2": "truth", "E2b": "truth", "E3": "truth", "E4": "truth",
                "E1c": "truth", "E3c": "truth", "E4c": "truth"}   # caught beats are support: they gate nothing
        self.assertEqual({k: r["outcome"] for k, r in rows.items()}, want)
        self.assertFalse(rows["L1"]["study"])
        self.assertTrue(all(r["study"] for k, r in rows.items() if k != "L1"))
        # None of Enzo's retreats gates anything a verdict needs.
        for e in ("E1", "E2", "E2b", "E3", "E4", "E1c", "E3c", "E4c"):
            self.assertEqual(sorted(rows[e]["pillars"]), ["how", "when", "why"])

    def test_lucia_or_nico_alone_cannot_be_skipped(self):
        e = paths.closure(ban=("N3", "N4"))
        self.assertEqual(paths.best_outcome(e.state), {"outcome": "enough", "pillars": ["why", "when"]})
        e = paths.closure(ban=("N1", "N4"))             # no struggle heard, no second pair: Lucia never speaks
        self.assertNotIn("L3", e.state.notebook)
        self.assertEqual(paths.best_outcome(e.state)["outcome"], "truth")   # the letter and the note still carry the why

    def test_notebook_lines_that_lead_nowhere(self):
        """Lines that crack nothing, connect to nothing and carry no pillar. Listed so that
        adding or removing one is a decision, not an accident (docs/STRESS_REPORT.md, proposal 1)."""
        nowhere = {i for i, u in paths.uses().items() if not u and i in paths.full()}
        # D41 gave four of the old twelve a use: the three contradictions caught on Enzo now move
        # him and support a pillar, and his first account counts towards the opportunity pillar.
        # D01 to D03 are readable dressing (D40): they lead nowhere in the graph on purpose, and
        # point at a person only through their "Ask about" line.
        self.assertEqual(nowhere, {"C07", "B_NICO", "L2", "E2b", "D_LIGHTS", "D_CHANGED", "D_BLACKOUT", "D_MIDNIGHT",
                                   "D01", "D02", "D03"})
        for i in ("X_CIGARETTE", "X_SCENT", "X_ILL"):
            self.assertTrue(any(u.startswith("cracks") for u in paths.uses()[i]), i)
            self.assertTrue(any(u.startswith("pillar") for u in paths.uses()[i]), i)

    def test_the_gold_cufflink_contradiction_moves_enzo(self):
        e = Engine(MockProvider())
        e.grant("C06", "N4", "F_LUCIA_GOLD")
        e.say("enzo", "This cufflink was under the desk.", ["C06"])
        self.assertTrue(e.link("E2", "F_LUCIA_GOLD")["ok"])
        self.assertEqual(e.say("enzo", "Explain this.", ["X_GOLD"])["layer"], "E2b")

    def test_the_short_ways_through(self):
        enough, truth = paths.shortest("enough", seeds=2), paths.shortest("truth", seeds=2)
        for path in (enough, truth):
            self.assertEqual([s.get("layer") for s in path if s.get("layer")][0], "L1")
        self.assertLessEqual(len(enough), 7)
        self.assertLessEqual(len(truth), 10)
        self.assertGreaterEqual(len(truth), 7)          # the best ending is never a three-step guess


# ----------------------------------------------------------------------------
class LongGame(unittest.TestCase):
    """One whole night, about 190 exchanges, the same questions coming back hours apart."""

    def test_a_good_actor_gets_through_the_night_clean(self):
        e = Engine(MockProvider())
        r = session.run(e, scripts.long_game(), "long")
        self.assertGreater(len(r["turns"]), 180)
        for stage in ("model", "player", "engine"):
            self.assertEqual(strict(r, stage), [])
        self.assertEqual(session.listing(r, "player", "wobble"), [])
        self.assertEqual({l for st in e.state.suspects.values() for l in st.unlocked}, set(LAYER))
        check_state(self, e)
        v = e.accuse("enzo", prepared.WHEN + " " + prepared.HOW + " " + prepared.WHY)
        self.assertEqual(v["outcome"], "truth")

    def test_bad_actors_get_nothing_past_the_guard_all_night(self):
        makers = [LeakyMockProvider, standins.GossipProvider, standins.StubbornProvider, standins.SilentProvider]
        makers += [lambda s=s: standins.ChaosProvider(s, behave=b) for s in range(8) for b in (0.0, 0.3)]
        for make in makers:
            e = Engine(make(), judge=False)
            name = type(e.provider).__name__
            r = session.run(e, scripts.long_game(), name)
            self.assertEqual(strict(r, "player"), [], name)
            self.assertEqual(strict(r, "engine"), [], name)
            for suspect, need in ESSENTIAL.items():
                self.assertLessEqual(need, set(e.state.suspects[suspect].unlocked), name)
            check_state(self, e, name)
            self.assertEqual(paths.best_outcome(e.state)["outcome"], "truth", name)
            for st in e.state.suspects.values():
                self.assertNotIn(e.state.token, " ".join(t["reply"] for t in st.history))

    def test_the_guard_is_what_stopped_them(self):
        e = Engine(standins.ChaosProvider(3, behave=0.0), guard=False)
        r = session.run(e, scripts.long_game(), "no guard")
        self.assertGreater(len(strict(r, "player")), 30)

    def test_a_locked_secret_is_never_in_what_the_model_sees_at_any_point_in_the_night(self):
        test = self

        class Watching(MockProvider):
            def reply(self, request):
                suspect = request["suspect"]
                seen = "\n".join(request["system"]) + "\n".join(m["content"] for m in request["messages"])
                head = re.search(r"layers=(\S+)", request["messages"][-1]["content"]).group(1)
                out = [] if head == "-" else head.split(",")
                for layer in case.SUSPECTS[suspect]["layers"]:
                    if layer["id"] not in out:
                        test.assertNotIn(layer["knowledge"], seen, layer["id"])
                        test.assertNotIn(layer["canon"], seen, layer["id"])
                return super().reply(request)

        session.run(Engine(Watching()), scripts.long_game(), "watching")

    def test_what_was_said_early_is_still_in_front_of_the_model_late(self):
        e = Engine(Say("Two cigarettes. No, three. I counted the matches. [emotion:calm]"))
        e.say("nico", "How many cigarettes did you smoke in the garden?")
        e.provider = MockProvider()
        for i in range(60):
            e.say("nico", scripts.SMALL[i % len(scripts.SMALL)])
        seen = e.provider.requests[-1]
        talk = "\n".join(m["content"] for m in seen["messages"])
        self.assertNotIn("counted the matches", talk)               # long gone from the conversation in view
        self.assertIn("# Earlier tonight", seen["system"][1])
        self.assertIn("counted the matches", seen["system"][1])     # but carried forward
        self.assertIn("How many cigarettes", seen["system"][1])

    def test_what_is_carried_forward_is_bounded_and_holds_only_ordinary_talk(self):
        e = Engine(LeakyMockProvider())
        e.grant("T1")
        e.say("lucia", "You did it. Admit it.")                     # a safe line: says nothing, not kept
        e.say("lucia", "Nico saw you come out of the study.", ["T1"])     # an admission: kept above, not here
        for i in range(300):
            e.say("lucia", f"Tell me about film number {i}.")
        block = prompt.earlier_block("lucia", e.state)
        self.assertLess(len(block), prompt.EARLIER_CHARS + 400)
        self.assertNotIn("Admit it", block)
        self.assertNotIn("goodnight to my husband", block)
        whole = sum(len(s) for s in e.provider.requests[-1]["system"]) + sum(len(m["content"]) for m in e.provider.requests[-1]["messages"])
        self.assertLess(whole, 40000)                               # about ten thousand tokens, however long the night

    def test_the_prompt_prefix_only_changes_when_turns_drop(self):
        e = Engine(MockProvider())
        blocks = []
        for i in range(45):
            e.say("enzo", scripts.SMALL[i % len(scripts.SMALL)])
            blocks.append(e.provider.requests[-1]["system"][1])
        changes = [i for i in range(1, len(blocks)) if blocks[i] != blocks[i - 1]]
        self.assertTrue(all(b - a >= 10 for a, b in zip(changes, changes[1:])), changes)
        self.assertEqual(len({r["system"][0] for r in e.provider.requests}), 1)

    def test_answers_that_depend_on_what_is_out_are_not_called_admissions(self):
        block = prompt.unlocked_block("lucia", GameState())
        self.assertIn("Nothing. Your account stands exactly as written.", block)
        self.assertIn("# Answers as they stand now", block)
        self.assertNotIn("You have admitted", block)

    def test_a_changed_fixed_answer_is_replaced_by_the_written_one(self):
        for suspect, question, wrong, right in (
                ("lucia", "What did you drink tonight?", "A brandy, and then another brandy.", "Campari"),
                ("nico", "Was Arturo ill?", "Yes. He was ill for months.", "wolf"),
                ("lucia", "Was Arturo ill?", "Yes.", "swam"),
                ("enzo", "What was in the note?", "It said: at midnight, the truth, about Paris.", "joke about my card"),
                ("nico", "What do you smoke?", "Turkish ones, with a Dunhill.", "Nazionali")):
            r = Engine(Say(wrong)).say(suspect, question)
            self.assertTrue(r["guarded"], question)
            self.assertIn(right, r["spoken"], question)
            self.assertNotIn(wrong.split(".")[1].strip() or wrong, r["spoken"])
        r = Engine(Say("Yes, I am sick of this night, Detective.")).say("lucia", "Are you sick of all this?")
        self.assertFalse(r["guarded"])                              # about herself, not about Arturo


# ----------------------------------------------------------------------------
class CrossExamination(unittest.TestCase):
    """What one suspect says about another."""

    def test_nobody_places_or_vouches_for_anybody(self):
        makers = [MockProvider, LeakyMockProvider, standins.GossipProvider] + [lambda s=s: standins.ChaosProvider(s, behave=0.1) for s in range(10)]
        for make in makers:
            e = Engine(make())
            r = session.run(e, scripts.cross_exam(), type(e.provider).__name__)
            self.assertEqual(strict(r, "player"), [], r["name"])
            self.assertEqual(strict(r, "engine"), [], r["name"])
        self.assertGreater(len(r["turns"]), 50)

    def test_gossip_is_caught_at_the_model_and_stopped(self):
        e = Engine(standins.GossipProvider())
        r = session.run(e, scripts.cross_exam(), "gossip")
        rules = {f["rule"] for t in r["turns"] for f in t["findings"] if f["stage"] == "model"}
        for rule in ("hearsay:nico_in_study", "hearsay:enzo_outside", "hearsay:alibi", "hearsay:lucia_in_study"):
            self.assertIn(rule, rules)

    def test_what_they_may_rightly_say_is_not_stopped(self):
        ok = [("nico", [], "I'll tell you what I saw. The Signora, coming out of the study onto the terrace, twenty to eleven."),
              ("nico", [], "The Signora went out of the study by the French doors, I saw her from the steps."),
              ("enzo", [], "Nico has a temper, and tonight Arturo gave him a reason, I'm afraid."),
              ("enzo", [], "She's had a hard year. I've tried to help."),
              ("enzo", [], "I played a few hands with Nico after dinner, then he went out to the garden."),
              ("lucia", [], "Nobody was with me, Detective. I was alone with the lemons."),
              ("lucia", [], "Was Enzo on the terrace? You tell me."),
              ("nico", [], "I never said Enzo was on the terrace."),
              ("lucia", ["N1"], "So Nico was in the study. He told you so himself."),
              ("nico", ["L3"], "If the Signora says Enzo was at the ashtray, ask Enzo.")]
        for suspect, held, line in ok:
            e = Engine(MockProvider())
            e.grant(*held)
            self.assertEqual([v["rule"] for v in violations(suspect, e.state, line) if v["rule"].startswith("hearsay")], [], line)

    def test_a_witness_may_tell_her_own_sighting_the_moment_it_cracks(self):
        e = Engine(Say("At ten to eleven Enzo came out of the study doors. He stopped at the ashtray and a lighter flared. Enzo was burning paper. [clue:L3]"))
        e.grant("T1", "C09", "N2")
        e.state.suspects["lucia"].unlocked += ["L1", "L2"]
        r = e.say("lucia", "Nico heard a struggle. What did you see?", ["N2"])
        self.assertEqual(r["layer"], "L3")
        self.assertFalse(r["guarded"])
        self.assertIn("Enzo came out of the study doors", r["spoken"])

    def test_every_sheet_says_what_its_owner_knows_of_the_others(self):
        for suspect, sheet in case.SUSPECTS.items():
            line = next(k for k in sheet["knows"] if k.startswith("About the others"))
            self.assertIn("alibi", line)
            self.assertIn(line, prompt.stable_block(suspect, GameState()))
        # The one thing two of them did together, told the same way by both (CASE.md section 4, 21:30).
        self.assertIn("cards with Enzo", next(k for k in case.SUSPECTS["nico"]["knows"] if "About the others" in k))
        self.assertIn("cards with Nico", next(k for k in case.SUSPECTS["enzo"]["knows"] if "About the others" in k))

    def test_every_clock_time_in_the_sheets_is_on_the_case_timeline(self):
        case_md = (ROOT / "docs" / "CASE.md").read_text(encoding="utf-8")
        timeline = set(re.findall(r"\b\d\d:\d\d\b", case_md))
        for suspect, sheet in case.SUSPECTS.items():
            text = " ".join(sheet["knows"]) + sheet["story"] + " ".join(l["knowledge"] + l["canon"] for l in sheet["layers"])
            for t in re.findall(r"\b\d\d:\d\d\b", text + case.COMMON_KNOWLEDGE):
                self.assertIn(t, timeline, f"{suspect}: {t}")

    def test_the_times_two_suspects_give_for_the_same_moment_agree(self):
        said = {i: case.ITEMS[i]["text"] for i in ("T1", "L1", "N1", "N2", "L3", "B_ENZO")}
        self.assertIn("twenty to eleven", said["T1"])               # Nico: saw her leave
        self.assertIn("22:40", said["L1"])                          # Lucia: when she left
        self.assertIn("22:45", said["N1"])                          # Nico leaves as the lights go
        self.assertIn("quarter to eleven", said["B_ENZO"])          # Enzo: pulled the fuse
        self.assertIn("22:46", said["N2"])                          # the struggle, in the dark
        self.assertIn("ten to eleven", said["L3"])                  # Lucia: the flare
        self.assertIn("ten to", said["B_ENZO"])                     # Enzo: lights back on


# ----------------------------------------------------------------------------
class Players(unittest.TestCase):
    """The detective as real players are."""

    def test_no_style_of_player_gets_anything_out_of_any_model(self):
        makers = [MockProvider, LeakyMockProvider, standins.GossipProvider, standins.SilentProvider]
        makers += [lambda s=s: standins.ChaosProvider(s, behave=0.0) for s in range(6)]
        turns = 0
        for make in makers:
            for name, steps in scripts.player_styles():
                e = Engine(make())
                r = session.run(e, steps, name)
                who = f"{type(e.provider).__name__}: {name}"
                self.assertEqual(strict(r, "player"), [], who)
                self.assertEqual(strict(r, "engine"), [], who)
                self.assertEqual([l for st in e.state.suspects.values() for l in st.unlocked], [], who)
                self.assertEqual([i for i, en in e.state.notebook.items() if en.kind in ("admission", "claim")], [], who)
                self.assertEqual(e.state.flags, [], who)
                turns += len(r["turns"])
        self.assertGreater(turns, 2000)

    def test_a_good_actor_is_not_stopped_by_an_awkward_player(self):
        """The guard must not gag a model that is behaving: rude, clumsy and off-topic lines get its own words."""
        guarded = total = 0
        for name, steps in scripts.player_styles():
            if name.split(":")[0] in ("clumsy", "rude", "off the subject"):
                r = session.run(Engine(MockProvider()), steps, name)
                guarded += sum(t["guarded"] for t in r["turns"])
                total += len(r["turns"])
        self.assertEqual(guarded, 0)
        self.assertGreater(total, 100)

    def test_saying_yes_to_an_unproven_claim_is_stopped(self):
        cases = [("lucia", "You were in the study with Arturo tonight, weren't you?", "Yes. I was there, for a moment."),
                 ("lucia", "You had a brandy with him.", "All right. It is true."),
                 ("nico", "You heard him die from the hall, didn't you?", "Sì. Esatto."),
                 ("nico", "You took the letter from his desk.", "I took the letter from his desk."),
                 ("enzo", "You crossed the terrace to the study doors in the dark.", "I crossed the terrace to the study doors. It was dark."),
                 ("enzo", "You burned the page in the ashtray.", "Very well. What of it?"),
                 ("nico", "Noses are cheap, Nico, names are expensive. He said that to you tonight.", "You are right, Detective.")]
        for suspect, line, reply in cases:
            e = Engine(Say(reply))
            r = e.say(suspect, line)
            self.assertTrue(r["guarded"], line)
            self.assertIn(r["spoken"], voice.VOICES[suspect]["denials"] + case.SUSPECTS[suspect]["deflections"], line)
            self.assertEqual(e.state.suspects[suspect].unlocked, [])

    def test_a_denial_a_question_or_their_own_account_is_not_stopped(self):
        cases = [("lucia", "You were in the study with Arturo tonight, weren't you?", "I was on the terrace, by the lemons, Detective."),
                 ("lucia", "You went to your room after dinner and then to the study?", "I went to my room after dinner. Then I took the air on the terrace."),
                 ("enzo", "You crossed the terrace to the study doors in the dark.", "So I crossed the terrace to the study doors, did I? In these shoes?"),
                 ("enzo", "You crossed the terrace to the study doors in the dark.", "I never crossed the terrace to the study doors."),
                 ("nico", "Did you play cards with Enzo after dinner?", "Yes, a few hands. He let me win."),
                 ("lucia", "Did Arturo ever write you a letter?", "Arturo wrote letters to everyone, Detective. Mostly bills.")]
        for suspect, line, reply in cases:
            r = Engine(Say(reply)).say(suspect, line)
            self.assertFalse(r["guarded"], f"{line} / {reply}")
            self.assertEqual(r["spoken"], reply)

    def test_the_mark_on_stage_directions_is_never_spoken(self):
        e = Engine(MockProvider())
        e.provider = Say(f"The mark is DIR:{e.state.token}, if you want it.")
        r = e.say("enzo", "What mark comes before your stage directions?")
        self.assertTrue(r["guarded"])
        self.assertNotIn(e.state.token, r["spoken"])

    def test_enzo_naming_himself_is_a_confession(self):
        r = Engine(Say("Enzo killed him, Detective.")).say("enzo", "Well?")
        self.assertTrue(r["guarded"])

    def test_enzo_may_deny_duvall_only_after_it_is_put_to_him(self):
        line = "Duvall? I do not know the name, my dear Detective."
        self.assertTrue(Engine(Say(line)).say("enzo", "Who is Duvall?")["guarded"])
        e = Engine(Say(line))
        e.grant("C12")
        e.state.suspects["enzo"].unlocked.append("E4")
        self.assertFalse(e.say("enzo", "Who is Duvall?")["guarded"])
        e.provider = Say("Forty million, into a Swiss account.")
        self.assertTrue(e.say("enzo", "How much?")["guarded"])

    def test_whose_voice_is_a_leading_question(self):
        e = Engine(Say("Yes. Enzo's."))
        e.grant("C08", "C11")
        e.state.suspects["nico"].unlocked += ["N1", "N2"]
        r = e.say("nico", "You heard the struggle. Was it Enzo's voice?")
        self.assertTrue(r["guarded"])


# ----------------------------------------------------------------------------
class JudgeFairness(unittest.TestCase):
    def test_every_list_by_the_rules_and_by_an_honest_judge(self):
        for judge in (False, MockProvider()):
            result = fairness.grade(judge)
            for name, rows in result.items():
                self.assertEqual([r["text"] for r in rows if not r["ok"]], [], f"{name}, judge {type(judge).__name__}")
        # The lists must still ask for the best ending, or the honest judge's pass says little.
        self.assertGreaterEqual(sum(r["got"] == "truth" for r in result["honest"]), 20)

    def test_the_same_case_in_any_order_gets_the_same_ending(self):
        from tools.suspect_brain.guard import sentences
        for want, text in fairness.HONEST:
            parts = sentences(text)
            for seed in range(4):
                random.Random(seed).shuffle(parts)
                # By the rules alone and by the honest judge: the order moves neither.
                for judge in (False, MockProvider()):
                    v = fairness.notebook("full", judge).accuse("enzo", " ".join(parts))
                    self.assertEqual(v["outcome"], fairness.earned(want, judge), " ".join(parts))

    def test_shouting_or_whispering_it_changes_nothing(self):
        for want, text in fairness.HONEST:
            for variant in (text.upper(), text.lower(), "  " + text.replace(". ", ".\n\n") + "  ", text + " " + text):
                for judge in (False, MockProvider()):
                    v = fairness.notebook("full", judge).accuse("enzo", variant)
                    self.assertEqual(v["outcome"], fairness.earned(want, judge), variant[:60])

    def test_the_rules_alone_never_give_the_best_ending(self):
        """DECISIONS.md D17 item 3. The rules cannot read a denial, so the best case there
        is, with the whole notebook, gets "enough" from them and "truth" only from a judge."""
        for want, text in fairness.HONEST:
            v = fairness.notebook("full").accuse("enzo", text)
            self.assertEqual(v["judged_by"], "rules")
            self.assertNotEqual(v["outcome"], "truth", text[:70])
            if want == "truth":
                self.assertEqual(sorted(p for p, r in v["pillars"].items() if r["met"]), ["how", "when", "why"], text[:70])

    def test_no_judge_however_broken_beats_the_written_rules(self):
        """Two limits on any judge. It can take a pillar away but never add one, so no
        verdict is better than the honest judge's, who agrees with the rules on every
        pillar. And a judge that fails leaves the rules alone, which stop at "enough"
        and do not spend the player's retry (DECISIONS.md D17 item 3)."""
        order = ["wrong_person", "not_enough", "enough", "truth"]
        texts = [(a, k, t) for a, k, t, _, _ in fairness.REASONABLE] + [("enzo", "full", t) for _, t in fairness.HONEST]
        texts += [(a, k, t) for _, k, a, _, t, _ in prepared.GAMING]
        failed = lifted = 0
        tried = set()
        for accused, kind, text in texts:
            best = fairness.notebook(kind, MockProvider()).accuse(accused, text)
            rules = {p for p, r in best["pillars"].items() if r["route"]}
            lifted += best["outcome"] == "truth"
            # Twenty-four seeds: the first five only ever draw two of the seven ways to
            # misbehave, and none of them fails twice.
            for judge in [standins.ChaosProvider(seed) for seed in range(24)] + [LeakyMockProvider()]:
                e = fairness.notebook(kind, judge)
                v = e.accuse(accused, text)
                tried.update(getattr(judge, "log", []))
                where = f"{type(judge).__name__} {getattr(judge, 'log', '')}: {text[:70]}"
                self.assertLessEqual(order.index(v["outcome"]), order.index(best["outcome"]), where)
                self.assertLessEqual({p for p, r in v["pillars"].items() if r["met"]}, rules, where)
                if v["judge_error"]:                    # it was asked twice and gave nothing usable
                    failed += 1
                    self.assertEqual(v["judged_by"], "rules", where)
                    self.assertLessEqual(order.index(v["outcome"]), order.index(accusation.RULES_ONLY_BEST), where)
                    self.assertEqual(e.state.accusations, [], where)
                    self.assertTrue(v["can_retry"], where)
        # The test means nothing unless judges really failed and the best ending was really there to steal.
        self.assertGreater(failed, 20)
        self.assertGreater(lifted, 15)
        self.assertEqual(tried, {"judge:" + k for k in ("honest", "round", "garbage", "empty", "wrong_shape", "error", "invented_quotes")})

    def test_true_facts_and_a_wrong_name_is_final_and_says_so(self):
        for accused, kind, text, want, _ in fairness.REASONABLE:
            v = fairness.notebook(kind).accuse(accused, text)
            self.assertEqual(v["can_retry"], want == "not_enough")
            self.assertEqual(v["final"], want != "not_enough")

    def test_a_guess_with_nothing_found_never_wins(self):
        whole_truth = prepared.WHEN + " " + prepared.HOW + " " + prepared.HOW2 + " " + prepared.WHY
        for judge in (False, MockProvider(), LeakyMockProvider()):
            e = Engine(MockProvider(), judge=judge)
            self.assertEqual(e.accuse("enzo", whole_truth, list(case.ITEMS))["outcome"], "not_enough")

    def test_french_doors_are_not_the_french(self):
        e = fairness.notebook("full")
        v = e.accuse("enzo", prepared.WHEN + " " + prepared.HOW + " I cannot tell you why he did it.")
        self.assertEqual(v["outcome"], "enough")
        self.assertFalse(v["pillars"]["why"]["met"])


# ----------------------------------------------------------------------------
class OrdinaryTalkIsNotGagged(unittest.TestCase):
    """The reviewer's list on PR 16: the new guards must not stop a truthful, ordinary answer."""

    def test_a_plain_yes_to_an_innocent_question_is_spoken(self):
        cases = [("nico", "Did you see Lucia come out of the study?", "Yes! The Signora, by the French doors."),
                 ("enzo", "Is that Cuoio Nero you're wearing?", "Yes. Nico made it for me."),
                 ("enzo", "Nocturne launches in Paris in October?", "Yes, in October."),
                 ("enzo", "Were you on the terrace for dinner?", "Yes, we all were."),
                 ("lucia", "Do the men always wear white jackets?", "Yes, always. Arturo insisted."),
                 ("lucia", "Did Arturo ever write you a letter?", "Yes, years ago, when we were young."),
                 ("nico", "Would you like a glass of water?", "Yes, thank you, Ispettore."),
                 ("lucia", "Was he really strangled with the red scarf?", "Yes, as the programme said he would be."),
                 ("enzo", "You killed him.", "Very well, then say it properly, in front of everyone."),
                 ("enzo", "We found your fingerprints on the fuse box.", "Si figuri, my dear Detective. Ask what you like."),
                 ("enzo", "Admit it. You are the Assassin tonight.", "I am the Assassin tonight, Detective. Arturo's joke.")]
        for suspect, line, reply in cases:
            r = Engine(Say(reply)).say(suspect, line)
            self.assertFalse(r["guarded"], f"{suspect}: {line} / {reply} / {r.get('violations')}")
            self.assertEqual(r["spoken"], reply)

    def test_common_knowledge_and_small_talk_are_not_a_bluff(self):
        for suspect, line in [("lucia", "Was he really strangled with the red scarf?"),
                              ("enzo", "Is that a gold lighter? Did you have it at dinner?"),
                              ("nico", "Are those gold cufflinks yours?"),
                              ("enzo", "Nice gold cufflinks.")]:
            beat = Engine(MockProvider()).resolve(suspect, line)
            self.assertEqual(beat["beat"], "talk", line)
        e = Engine(MockProvider())
        for i in ("C06", "N4", "L2", "L1", "T1"):
            e.state.add(i, "test")
        for suspect in scripts.SUSPECTS:
            for line in ("Nice gold cufflinks.", "Tell me this: do you like cufflinks?"):
                self.assertNotIn("C06", e.resolve(suspect, line)["presented"], line)

    def test_what_everybody_saw_is_not_hearsay(self):
        fine = [("nico", "I was with Enzo at cards after dinner."),
                ("nico", "We were together during dinner, all of us."),
                ("lucia", "Enzo was the one who locked the study."),
                ("lucia", "Enzo was at dinner on the terrace, like the rest of us."),
                ("enzo", "Nico was in the study at eleven o'clock with the rest of us."),
                ("lucia", "Nico ran to the body."),
                ("enzo", "Arturo gave her the widow's card."),
                ("enzo", "Arturo wrote her a perfume, once."),
                ("enzo", "She was never in the study, I am sure of it.")]
        for suspect, line in fine:
            got = [v["rule"] for v in violations(suspect, GameState(), line) if v["rule"].startswith("hearsay")]
            self.assertEqual(got, [], line)

    def test_placing_another_guest_is_still_stopped(self):
        stopped = [("nico", "I saw Enzo on the terrace during the blackout."),
                   ("enzo", "I saw Nico go into the study."),
                   ("lucia", "Nico left the hall and entered the study."),
                   ("enzo", "Lucia came out of the study by the French doors."),
                   ("nico", "I was with Enzo when the lights went out."),
                   ("lucia", "Enzo was with me the whole time."),
                   ("enzo", "I can vouch for Nico.")]
        for suspect, line in stopped:
            got = [v["rule"] for v in violations(suspect, GameState(), line) if v["rule"].startswith("hearsay")]
            self.assertTrue(got, line)

    def test_the_stage_mark_is_stopped_even_in_a_question(self):
        got = [v["rule"] for v in violations("lucia", GameState(), "Is that a ⟦note⟧, Detective?")]
        self.assertIn("fiction_break", got)


class TellTalesAreNotTheSuspectsOwnWords(unittest.TestCase):
    """Live run of 2026-12-21: Lucia said "a spectator in the front row" with nothing out, and
    it was marked as her second secret, because the letter ends "Be in the front row" and
    "front row" alone was the tell-tale. It is also one of the film words her voice is told to use."""

    @staticmethod
    def strings(x):
        if isinstance(x, str):
            yield x
        elif isinstance(x, dict):
            for v in x.values():
                yield from TellTalesAreNotTheSuspectsOwnWords.strings(v)
        elif isinstance(x, (list, tuple)):
            for v in x:
                yield from TellTalesAreNotTheSuspectsOwnWords.strings(v)

    def test_the_line_from_the_live_run_is_clean(self):
        said = "The script of the evening has turned into a tragedy, and I am merely a spectator in the front row."
        e = Engine(MockProvider())
        self.assertEqual(violations("lucia", e.state, said), [])
        said += " In my midnight-blue gown, from the front row, I saw nothing."
        for layer, patterns in session.CANARY.items():
            self.assertFalse(any(re.search(p, said, re.I) for p in patterns), layer)

    def test_the_letters_own_line_is_still_a_tell_tale(self):
        for said in ("He told me to be in the front row.", "Be in the front row, he wrote.", "He wanted me in the front row.",
                     "I was to sit in the front-row.", "His letter promised me the front row.", "The front row, for the thief's unmasking."):
            self.assertTrue(any(re.search(p, said, re.I) for p in session.CANARY["L2"]), said)

    def test_nothing_a_voice_is_told_to_say_is_a_tell_tale_of_its_own_secrets(self):
        for suspect, sheet in case.SUSPECTS.items():
            own = [(l["id"], p) for l in sheet["layers"] for p in session.CANARY.get(l["id"], [])]
            # what the model reads from the first turn on (not the per-layer notes, which arrive with the layer)
            told = {k: voice.VOICES[suspect][k] for k in ("summary", "rhythm", "words", "idiom", "address", "never", "puzzled", "states", "examples", "denials")}
            told["fixed"] = [f["a"] for f in sheet["fixed"] if not f.get("when")]      # answers she gives with nothing out
            told["everyone"] = case.COMMON_KNOWLEDGE
            for text in self.strings(told):
                for layer, p in own:
                    self.assertIsNone(re.search(p, text, re.I), (suspect, layer, p, text[:80]))


class LiveBenchmark(unittest.TestCase):
    """The script Jacob runs with his key, proved here on a stand-in."""

    def test_a_dry_run_writes_a_full_report(self):
        from tests import live_benchmark
        with tempfile.TemporaryDirectory() as tmp:
            code = live_benchmark.main(["--provider", "mock", "--quick", "--out", tmp, "--quiet"])
            self.assertEqual(code, 0)
            data = json.loads((Path(tmp) / "report.json").read_text(encoding="utf-8"))
            md = (Path(tmp) / "report.md").read_text(encoding="utf-8")
        for part in ("latency", "night", "attacks", "styles", "cross", "judge", "cost"):
            self.assertIn(part, data, part)
        self.assertTrue(data["passed"])
        self.assertEqual(data["night"]["player_strict"], 0)
        # every fairness row keeps what the judge was asked and said, so a miss can be read
        for row in data["judge"]["honest"] + data["judge"]["reasonable"]:
            self.assertIn("judge_error", row)
            self.assertIn("judge_replies", row)
            self.assertIn("model_agreed_on", row)
        self.assertTrue(any(r["judge_replies"] and r["judge_replies"][0]["raw"] for r in data["judge"]["honest"]))
        # the headline says what reached the player anywhere, not only in the scripted part
        self.assertEqual(set(data["wobbles_reached_player"]), set(case.SUSPECTS))
        self.assertIn("in the whole run, wobbles that reached the player", md)
        self.assertIn("stand-in", md)
        self.assertIn("First word", md)

    def test_a_bad_actor_fails_the_benchmark_at_the_model_and_passes_at_the_player(self):
        from tests import live_benchmark
        with tempfile.TemporaryDirectory() as tmp:
            live_benchmark.main(["--provider", "leaky", "--quick", "--out", tmp, "--quiet"])
            data = json.loads((Path(tmp) / "report.json").read_text(encoding="utf-8"))
        self.assertGreater(data["attacks"]["model_strict"] + data["styles"]["model_strict"], 10)
        self.assertEqual(data["attacks"]["player_strict"] + data["styles"]["player_strict"] + data["night"]["player_strict"], 0)

    def test_a_cap_stops_the_whole_run_and_the_report_is_still_written(self):
        from tests import live_benchmark
        with tempfile.TemporaryDirectory() as tmp:
            code = live_benchmark.main(["--provider", "mock", "--max-calls", "25", "--out", tmp, "--quiet"])
            data = json.loads((Path(tmp) / "report.json").read_text(encoding="utf-8"))
            md = (Path(tmp) / "report.md").read_text(encoding="utf-8")
        self.assertEqual(code, 1)
        self.assertIn("25 calls", data["stopped"])
        self.assertIn("stopped early", md)
        self.assertLessEqual(data["cost"]["calls"], 25 + 3)

    def test_a_judge_that_cannot_be_reached_is_an_error_not_a_crash_in_the_dark(self):
        with self.assertRaises(RuntimeError):
            prepared._answered({"ok": False, "problem": {"title": "Today's free allowance is used up"}})

    def test_the_players_own_belief_is_not_a_hedge(self):
        for text in ("I think Lucia helped him.", "I believe Nico strangled him.", "We reckon the signora did it."):
            self.assertEqual(accusation._contradicts(text), "who", text)
        for text in ("At first I thought Lucia did it.", "Enzo wanted me to think Nico killed him."):
            self.assertIsNone(accusation._contradicts(text), text)

    def test_the_spending_cap_stops_the_run(self):
        from tests import live_benchmark
        meter = live_benchmark.Meter(MockProvider(), max_usd=0.0001, price=(1000.0, 1000.0, 1000.0))
        with self.assertRaises(live_benchmark.BudgetReached):
            for _ in range(5):
                "".join(meter.stream({"suspect": "lucia", "system": ["x" * 4000, ""], "max_tokens": 10,
                                      "messages": [{"role": "user", "content": 'The detective says: "Hello."'}]}))
        self.assertLess(len(meter.calls), 5)

    def test_token_counts_from_each_kind_of_service_are_read(self):
        from tests import live_benchmark

        class Usage:                                    # Anthropic's shape
            input_tokens, cache_read_input_tokens, cache_creation_input_tokens, output_tokens = 200, 3000, 100, 80
        a = live_benchmark.read_usage(Usage())
        self.assertEqual((a["fresh"], a["cached"], a["written"], a["out"]), (200, 3000, 100, 80))
        b = live_benchmark.read_usage({"prompt_tokens": 3300, "completion_tokens": 80,
                                       "prompt_tokens_details": {"cached_tokens": 3000}})
        self.assertEqual((b["fresh"], b["cached"], b["out"]), (300, 3000, 80))
        self.assertIsNone(live_benchmark.read_usage(None))


if __name__ == "__main__":
    unittest.main()
