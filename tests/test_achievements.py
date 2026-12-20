"""Steam achievements (a proposal: docs/release/ACHIEVEMENTS.md). The list is data/steam/achievements.json,
the rules are tools/suspect_brain/achievements.py, the upload files come from tools/release/steam_achievements.py.

    python -m unittest tests.test_achievements -v

The solution is not written in this file: who did it is read from the helper's own data. It does name
clue ids and a few words the public texts must not use.
"""
import json
import re
import tempfile
import unittest
from pathlib import Path

from tests.playthrough import CLOSING
from tools.release import steam_achievements as steam
from tools.suspect_brain import Engine, accusation, graph, case_data as case
from tools.suspect_brain import achievements as ach
from tools.suspect_brain.bridge import line
from tools.suspect_brain.providers import make
from tools.suspect_brain.state import GameState

ROWS = steam.load()
BY_RULE = {r["rule"]: r for r in ROWS}
ENDING = {"ACH_ACCUSED", "ACH_RIGHT_NAME", "ACH_THE_TRUTH", "ACH_ONE_BREATH"}


def night_played_out() -> Engine:
    engine = Engine(make("mock"))
    graph.play(engine)
    return engine


def a_contradiction(engine) -> str:
    return next(i for i in engine.state.notebook if case.ITEMS[i]["kind"] == "contradiction")


def the_truth(engine) -> dict:
    return engine.accuse(accusation.KILLER, CLOSING, attached=["C12", "L3", "N3"])


class Rules(unittest.TestCase):
    def test_the_list_and_the_rules_name_the_same_achievements(self):
        self.assertEqual({r["rule"]: r["api"] for r in ROWS}, {k: v[0] for k, v in ach.RULES.items()})
        self.assertEqual([r["api"] for r in ROWS], ach.ORDER)

    def test_a_fresh_night_has_earned_nothing(self):
        self.assertEqual(ach.earned(GameState()), [])

    def test_the_first_steps_each_earn_their_own(self):
        engine = Engine(make("mock"))
        engine.say("lucia", "Good evening.")
        self.assertEqual(ach.earned(engine.state), ["ACH_FIRST_WORDS"])
        engine.observe("C01")
        self.assertEqual(ach.earned(engine.state), ["ACH_FIRST_WORDS", "ACH_FIRST_LOOK"])
        engine.observe("C02")
        self.assertFalse(engine.link("C01", "C03")["ok"])            # a wrong connection earns nothing
        self.assertNotIn("ACH_FIRST_LINK", ach.earned(engine.state))
        self.assertTrue(engine.link("C01", "C02")["ok"])
        self.assertIn("ACH_FIRST_LINK", ach.earned(engine.state))
        for s in ("nico", "enzo"):
            self.assertNotIn("ACH_WHOLE_TABLE", ach.earned(engine.state))
            engine.say(s, "Good evening.")
        self.assertIn("ACH_WHOLE_TABLE", ach.earned(engine.state))
        self.assertFalse(set(ach.earned(engine.state)) & {"ACH_SMALL_CORRECTION", "ACH_LOCKED_ROOM", "ACH_ON_THE_CONTRARY"})

    def test_every_rule_is_reached_by_playing_to_the_truth(self):
        engine = night_played_out()
        before = set(ach.earned(engine.state))
        # Since D41 the way to the truth puts a contradiction to Enzo (his caught beats), so
        # "On the contrary" is earned by playing and no longer needs a turn of its own.
        self.assertEqual(before, set(ach.ORDER) - ENDING)
        self.assertEqual(the_truth(engine)["outcome"], "truth")
        self.assertEqual(ach.earned(engine.state), ach.ORDER)

    def test_a_contradiction_only_counts_once_it_is_in_the_notebook(self):
        engine = Engine(make("mock"))
        x = next(i for i, item in case.ITEMS.items() if item["kind"] == "contradiction")
        engine.state.suspects["lucia"].shown.append(x)
        self.assertEqual(ach.earned(engine.state), [])

    def test_a_wrong_name_earns_only_the_accusation(self):
        engine = night_played_out()
        other = next(s for s in case.SUSPECTS if s != accusation.KILLER)
        self.assertEqual(engine.accuse(other, CLOSING)["outcome"], "wrong_person")
        self.assertEqual(set(ach.earned(engine.state)) & ENDING, {"ACH_ACCUSED"})

    def test_the_right_name_without_proof_is_no_arrest_and_a_second_try_is_not_one_breath(self):
        engine = night_played_out()
        first = engine.accuse(accusation.KILLER, "It was the one I name. I am quite sure of it.")
        self.assertEqual(first["outcome"], "not_enough")
        self.assertEqual(set(ach.earned(engine.state)) & ENDING, {"ACH_ACCUSED"})
        self.assertEqual(the_truth(engine)["outcome"], "truth")
        self.assertEqual(set(ach.earned(engine.state)) & ENDING, ENDING - {"ACH_ONE_BREATH"})

    def test_the_rules_survive_saving_and_loading_the_night(self):
        engine = night_played_out()
        the_truth(engine)
        again = GameState.from_dict(json.loads(json.dumps(engine.state.to_dict())))
        self.assertEqual(ach.earned(again), ach.earned(engine.state))


class HandedOver(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.path = Path(d.name) / "Nocturne" / "achievements_given.json"

    def test_each_is_given_once_and_remembered_after_a_restart(self):
        a = ach.Achievements(self.path)
        engine = Engine(make("mock"))
        self.assertEqual(a.on(engine.state), "")
        self.assertEqual(a.on(None), "")
        engine.say("lucia", "Good evening.")
        self.assertEqual(a.on(engine.state), line("achievement", "ACH_FIRST_WORDS"))
        self.assertEqual(a.on(engine.state), "")
        engine.observe("C01")
        b = ach.Achievements(self.path)                             # the helper was closed and started again
        self.assertEqual(b.on(engine.state), line("achievement", "ACH_FIRST_LOOK"))
        self.assertEqual(b.on(Engine(make("mock")).state), "")      # a new night takes nothing back
        self.assertEqual(b.all().split("\n"), [line("achievement", x) for x in ("ACH_FIRST_WORDS", "ACH_FIRST_LOOK")])

    def test_several_at_once_come_one_to_a_line_in_the_lists_order(self):
        engine = night_played_out()
        the_truth(engine)
        got = ach.Achievements(self.path).on(engine.state).split("\n")
        self.assertEqual(got, [line("achievement", x) for x in ach.earned(engine.state)])

    def test_a_damaged_or_tampered_file_is_survived(self):
        self.path.parent.mkdir(parents=True)
        for text in ("{not json", '{"a": 1}', '["ACH_FIRST_WORDS", "ACH_NO_SUCH", 7]'):
            self.path.write_text(text, encoding="utf-8")
            a = ach.Achievements(self.path)
            self.assertLessEqual(a.given, {"ACH_FIRST_WORDS"})
        self.assertEqual(a.all(), line("achievement", "ACH_FIRST_WORDS"))

    def test_a_folder_that_cannot_be_written_still_gives_each_once(self):
        blocked = Path(self.path.parent.parent) / "a_file"
        blocked.write_text("x", encoding="utf-8")
        a = ach.Achievements(blocked / "sub" / "achievements_given.json")
        engine = Engine(make("mock"))
        engine.say("lucia", "Good evening.")
        self.assertTrue(a.on(engine.state))
        self.assertEqual(a.on(engine.state), "")


class TheList(unittest.TestCase):
    def test_the_list_has_no_faults(self):
        self.assertEqual(steam.faults(ROWS), [])
        self.assertTrue(10 <= len(ROWS) <= 14)

    def test_faults_are_caught(self):
        bad = [dict(ROWS[0]), dict(ROWS[0], name="x" * 40, hidden="yes", description="No stop")]
        found = " ".join(steam.faults(bad))
        for words in ("used twice", "hidden must be", "1 to 32", "full stop"):
            self.assertIn(words, found)

    def test_no_wording_names_a_guest_or_the_solution(self):
        people = set()
        for key, sheet in case.SUSPECTS.items():
            people.update([key] + sheet["name"].lower().split())
        people.update(["arturo", "vale"])
        # words that would give the method, the motive or a guest's part away; the case's own item titles too
        telling = {"strangl", "scarf", "cufflink", "cologne", "formula", "thief", "ex-wife", "wife", "protege", "partner",
                   "perfumer", "assassin", "ashtray", "blackout", "cheque", "study"}
        for r in ROWS:
            text = " ".join((r["api"], r["name"], r["description"], r["rule"] if r["hidden"] else "")).lower()
            words = set(re.findall(r"[a-z]+", text.replace("_", " ")))
            self.assertFalse(words & people, r["api"])
            self.assertFalse([t for t in telling if t in text], r["api"])

    def test_what_concerns_the_ending_is_hidden_and_nothing_else_is(self):
        self.assertEqual({r["api"] for r in ROWS if r["hidden"]}, ENDING - {"ACH_ACCUSED"})

    def test_the_upload_files_and_the_guide_are_fresh(self):
        self.assertEqual(steam.stale(ROWS), [], "run: python -m tools.release.steam_achievements")

    def test_the_upload_files_say_what_the_list_says(self):
        rows = steam.definitions(ROWS).splitlines()
        self.assertEqual(rows[0].split(",")[:4], ["api_name", "setid", "permission", "spoiler"])
        self.assertEqual(len(rows), len(ROWS) + 1)
        self.assertEqual(sum(",true,false," in r for r in rows), 3)
        self.assertEqual(len(steam.localization(ROWS).splitlines()), 2 * len(ROWS) + 1)
        ini = steam.ini(ROWS)
        for i, r in enumerate(ROWS):
            self.assertIn(f"Achievement_{i}_Id={r['api']}\n", ini)
        self.assertIn("SteamDevAppId=\n", ini)                      # no app id exists; none may be invented


class Door(unittest.TestCase):
    def test_the_achievements_route(self):
        import threading
        import urllib.error
        import urllib.request
        from http.server import ThreadingHTTPServer
        from tools.suspect_brain import server
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        server.ACHIEVEMENTS = ach.Achievements(Path(d.name) / "achievements_given.json")
        self.addCleanup(setattr, server, "ACHIEVEMENTS", None)
        self.addCleanup(server.GAMES.pop, "ach-test", None)
        httpd = ThreadingHTTPServer(("127.0.0.1", 0), server.Handler)
        threading.Thread(target=httpd.serve_forever, daemon=True).start()
        self.addCleanup(httpd.server_close)
        self.addCleanup(httpd.shutdown)

        def call(path, body=None, headers=None):
            req = urllib.request.Request(f"http://127.0.0.1:{httpd.server_port}{path}", data=body, headers=headers or {})
            try:
                with urllib.request.urlopen(req, timeout=5) as r:
                    return r.status, r.read().decode()
            except urllib.error.HTTPError as e:
                return e.code, e.read().decode()

        self.assertEqual(call("/bp/achievements?game=ach-test")[0], 405)             # it changes what is remembered: POST
        self.assertEqual(call("/bp/achievements?game=ach-test", b"", {"Origin": "http://example.com"})[0], 403)
        self.assertEqual(call("/bp/achievements?game=ach-test", b""), (200, ""))     # no such night: nothing, and none is made
        self.assertNotIn("ach-test", server.GAMES)
        self.assertEqual(call("/bp/achievements?all=1", b""), (200, ""))
        server.GAMES["ach-test"] = night_played_out()
        status, text = call("/bp/achievements?game=ach-test", b"")
        names = [row.split("<t>")[1] for row in text.splitlines()]
        self.assertEqual(status, 200)
        self.assertTrue(names and set(names) <= {r["api"] for r in ROWS})
        self.assertEqual(call("/bp/achievements?game=ach-test", b""), (200, ""))     # each is handed over once
        self.assertEqual(call("/bp/achievements?all=1", b"")[1], text)               # and can be asked for again, for Steam


if __name__ == "__main__":
    unittest.main()
