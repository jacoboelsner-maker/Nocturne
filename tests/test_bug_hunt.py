"""Bugs found by the whole-game review of 2026-12-20, each kept fixed by a test here.

    python -m unittest tests.test_bug_hunt
"""
import re
import unittest
from pathlib import Path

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
        for name, layer in (("lucia", "L1"), ("nico", "N1")):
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


class TheFiveCalls(unittest.TestCase):
    """DECISIONS.md, D56: each chosen for a player on a first night."""

    def test_after_a_verdict_the_clock_reads_the_launch_whenever_it_was_given(self):
        engine = Engine(make("mock"), judge=False)
        self.assertEqual(clock.reading(engine.state)[5:], (1.0, 0.0, 1.0))
        engine.accuse("nico", "He did it in the study because he was angry about the letter.")
        self.assertTrue(engine.state.case_closed)
        self.assertEqual(clock.reading(engine.state)[1:4], ("420", "06:10", "over"))
        self.assertEqual(clock.reading(engine.state)[5:], (0.0, 1.0, 3.0))      # crickets gone, birds up, the sky grey
        self.assertLess(engine.state.clock, clock.LAST_CALL)                   # the night's own count is not rewritten

    def test_enzo_showing_his_card_unasked_counts_as_the_card_asked_about(self):
        engine = Engine(Reply("I sat here in the parlor in the dark. I'm the Assassin, Detective. Arturo's joke."))
        said = engine.say("enzo", "Where were you when the lights went out?")
        self.assertIn("C02", said["notebook"])
        self.assertIn("C02", engine.state.suspects["enzo"].asked)
        self.assertIn("enzo:asked_card", story.tokens_from_state(engine.state))

    def test_the_joining_lesson_waits_for_two_lines_that_can_be_used(self):
        from tools.suspect_brain import server
        import tempfile
        old = (server.GAMES, server.HINTS, server.SETTINGS, server.PROVIDER)
        tmp = Path(tempfile.mkdtemp())
        from tools.suspect_brain.hints import Hints
        from tools.suspect_brain.settings import Settings
        server.GAMES, server.HINTS, server.SETTINGS, server.PROVIDER = {}, Hints(tmp / "h.json"), Settings(tmp / "s.json"), make("mock")
        try:
            engine = server.game("n")
            notes = [i for i, item in case.ITEMS.items() if item["kind"] == "note"][:2]
            self.assertEqual(len(notes), 2)
            engine.grant(*notes)

            class Caller(server.Handler):
                def __init__(self):
                    self.sent = None

                def _text(self, text, code=200):
                    self.sent = text

            from urllib.parse import urlparse
            c = Caller()
            c.command = "POST"
            c._bp(urlparse("/bp/hint?game=n&on=entry"), b"")
            self.assertEqual(c.sent, "")
            engine.grant("C01", "C02")
            c._bp(urlparse("/bp/hint?game=n&on=entry"), b"")
            self.assertTrue(c.sent.startswith("hint" + bridge.FIELD), c.sent)
        finally:
            server.GAMES, server.HINTS, server.SETTINGS, server.PROVIDER = old

    def test_every_room_the_clock_names_has_its_words_and_no_other(self):
        rooms = {k.split(".", 1)[1] for k in story.load("ui_text")["strings"] if k.startswith("room.")}
        self.assertEqual(rooms, set(clock.ROOM_NAMES))


class TestsKeepOutOfThePlayersFolder(unittest.TestCase):
    def setUp(self):
        import os
        from tools.suspect_brain import keystore
        self.os, self.keystore = os, keystore
        self.before = os.environ.pop(keystore.SETTINGS_DIR_ENV, None)

    def tearDown(self):
        self.os.environ.pop(self.keystore.SETTINGS_DIR_ENV, None)
        if self.before is not None:
            self.os.environ[self.keystore.SETTINGS_DIR_ENV] = self.before

    def test_a_test_helper_keeps_its_settings_in_a_temporary_folder(self):
        from tools.suspect_brain import server
        from tools.suspect_brain.settings import Settings
        own = self.keystore.settings_dir()
        self.assertEqual(server.use_test_settings(False), "")
        self.assertEqual(self.keystore.settings_dir(), own)
        folder = server.use_test_settings(True)
        self.assertTrue(folder and Path(folder).is_dir())
        self.assertNotEqual(Path(folder), own)
        self.assertEqual(self.keystore.settings_dir(), Path(folder))
        st = Settings()
        st.step("vsync", 1) or st.step("vsync", -1)
        st._save()
        self.assertEqual(st.path, Path(folder) / "settings.json")
        self.assertTrue(st.path.exists())
        self.assertEqual(server.use_test_settings(True), folder)       # a folder already named is kept

    def test_a_named_folder_wins(self):
        import tempfile
        from tools.suspect_brain import server
        named = tempfile.mkdtemp()
        self.assertEqual(server.use_test_settings(True, named), named)
        self.assertEqual(self.keystore.settings_dir(), Path(named))


class LaidBesideTheWords(unittest.TestCase):
    """The picker on the accusation's second step (WBP_Accusation)."""

    def test_the_helper_lists_what_can_be_laid_down_and_never_dressing(self):
        engine = Engine(make("mock"))
        self.assertEqual(bridge_ui.attachable(engine), "none")
        notes = [i for i, item in case.ITEMS.items() if item["kind"] == "note"][:1]
        engine.grant("C01", "C12", *notes)
        rows = fields(bridge_ui.attachable(engine))
        self.assertEqual([r[:2] for r in rows], [["pick", "C01"], ["pick", "C12"]])
        self.assertEqual(rows[0][2], case.ITEMS["C01"]["title"])

    def test_the_screen_sends_only_what_was_laid_down(self):
        g = graph("ui/graphs/wbp_accusation.dsl")
        self.assertIn('"/bp/attachable?game="', g)
        self.assertRegex(g, r'"&attached="\) \(`self\.Laid1`\)\) ","\) \(`self\.Laid2`\)\) ","\) \(`self\.Laid3`\)\)')
        self.assertNotIn("/bp/items", g)                    # never the whole notebook
        self.assertIn("Three lines at most. Take one back first.", g)

    def test_the_door_takes_three_lines_at_most(self):
        from tools.suspect_brain import server
        self.assertEqual(server.MAX_ATTACHED, 3)
        self.assertIn("[:MAX_ATTACHED]", Path(server.__file__).read_text(encoding="utf-8"))

    def test_the_label_is_the_story_files_own(self):
        import json
        screens = json.loads((UNREAL / "ui" / "screens.json").read_text(encoding="utf-8"))
        self.assertIn(story.load("ui_text")["strings"]["accuse.attach"], json.dumps(screens))


UNREAL = Path(__file__).resolve().parents[1] / "tools" / "unreal"


def graph(name):
    return (UNREAL / name).read_text(encoding="utf-8")


class Graphs(unittest.TestCase):
    """What can be held without the editor: the text of the graphs and editor scripts."""

    def test_keep_this_is_shown_or_hidden_never_both(self):
        g = graph("ui/graphs/wbp_settings.dsl")
        at = g.index('(if (> (`self.KeepLeft`) 0.0)')
        branch = g[at:g.index("(if (and (or", at)]
        self.assertRegex(branch, r'"Visible"\)\s*\(else \(`Widget.SetVisibility` \(`self.KeepPanel`\) "Collapsed"\)\)')

    def test_a_refusal_is_never_polled_as_a_turn(self):
        g = graph("bp_suspect_live.dsl")
        self.assertIn("(== (`KismetStringLibrary.Len` Response) 12)", g)
        self.assertIn("uuid.uuid4().hex[:12]", (UNREAL.parent / "suspect_brain" / "bridge.py").read_text(encoding="utf-8"))
        server = (UNREAL.parent / "suspect_brain" / "server.py").read_text(encoding="utf-8")
        refusals = re.findall(r'self\._text\("([^"]+)", 4\d\d\)', server) + ["lastcall"]
        self.assertIn("a turn is still running", refusals)
        for words in refusals:
            self.assertNotEqual(len(words), 12, words)
        for words in ("lastcall", "a turn is still running"):
            self.assertIn(f'Response "{words}"', g)

    def test_adjust_volume_names_its_pins(self):
        for name in ("clock/bp_gamemode_clock.dsl", "night/bp_gamemode_night.dsl"):
            calls = re.findall(r"\(`AudioComponent\.AdjustVolume` .*", graph(name))
            self.assertTrue(calls, name)
            for call in calls:
                self.assertIn(":`AdjustVolumeDuration` 4.0 :`AdjustVolumeLevel` ", call, name)
                self.assertIn("(`AudioComponent.AdjustVolume` :`self` ", call, name)   # found on the PC: the component by name too

    def test_the_dawn_birds_are_placed_at_full_volume_and_faded_in(self):
        place, g = graph("clock/place_clock.py"), graph("clock/bp_gamemode_clock.dsl")
        self.assertIn("('Night_Birds', 'AMB_Dawn_Birds', None, 'NIGHT_BIRDS')", place)
        self.assertIn("'volume_multiplier', volume or 1.0", place)
        self.assertIn("'auto_activate', volume is not None", place)
        self.assertNotIn("0.001", place)
        self.assertIn("(`AudioComponent.FadeIn` :`self` nbdc :`FadeInDuration` 4.0 :`FadeVolumeLevel` ", g)

    def test_room_pictures_are_taken_past_the_title_screen(self):
        shots = graph("capture_pie.py")
        self.assertLess(shots.index("'BtnBegin').on_clicked.broadcast()"), shots.index("for s in SHOTS:"))


if __name__ == "__main__":
    unittest.main()
