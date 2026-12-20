"""The clock of the night (tools/suspect_brain/clock.py, docs/CLOCK.md): what moves the time, what the hour
brings, six o'clock, and that the time is kept with the night."""
import json
import re
import tempfile
import threading
import time
import unittest
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

from tools import story
from tools.suspect_brain import Engine, bridge_ui, clock, graph, saves, server
from tools.suspect_brain.providers import make
from tools.suspect_brain.providers.errors import ProviderError
from tools.suspect_brain.state import GameState


def night() -> Engine:
    return Engine(make("mock"))


class Time(unittest.TestCase):
    def test_the_night_runs_from_ten_past_eleven_to_ten_past_six(self):
        self.assertEqual(clock.hhmm(0), "23:10")
        self.assertEqual(clock.hhmm(50), "00:00")
        self.assertEqual(clock.hhmm(clock.LAST_CALL), "06:00")
        self.assertEqual(clock.hhmm(clock.NIGHT), "06:10")
        self.assertEqual(clock.hhmm(99999), "06:10")
        self.assertEqual(clock.hhmm("late"), "23:10")
        self.assertEqual(clock.hhmm(float("nan")), "23:10")
        self.assertEqual(clock.NIGHT, saves.NIGHT_MINUTES)
        for t in ("23:10", "00:00", "02:00", "05:45", "06:00", "06:10"):
            self.assertEqual(clock.hhmm(clock.minutes_at(t)), t)

    def test_it_agrees_with_the_story_and_the_case(self):
        case = (Path(story.ROOT) / "docs" / "CASE.md").read_text(encoding="utf-8")
        self.assertIn("**06:10**", case)
        self.assertIn("from 23:10 to dawn", case)
        self.assertEqual(story.night_minutes("06:10") - story.night_minutes("23:10"), clock.NIGHT)
        # the story's own clock strings sort the same way as the helper's minutes
        for a, b in (("23:10", "00:00"), ("00:00", "03:00"), ("05:00", "06:00")):
            self.assertLess(clock.minutes_at(a), clock.minutes_at(b))
            self.assertLess(story.night_minutes(a), story.night_minutes(b))
        # a suspect's line for the hour is allowed exactly when the helper's clock says that hour
        lines = story.load("ambient")["lines"]
        late = next(l for l in lines if l.get("after") == "03:00")
        self.assertFalse(story.allowed(late, set(), clock.hhmm(clock.minutes_at("03:00") - 1)))
        self.assertTrue(story.allowed(late, set(), clock.hhmm(clock.minutes_at("03:00"))))


class Spending(unittest.TestCase):
    def test_only_what_the_detective_does_moves_the_time(self):
        e = night()
        self.assertEqual(e.state.clock, 0)
        e.observe("C01")
        self.assertEqual(e.state.clock, clock.COST["look"])
        e.observe("C01")                                    # looking again is free
        e.observe("no such thing")
        self.assertEqual(e.state.clock, 2)
        e.say("enzo", "Good evening.")
        self.assertEqual(e.state.clock, 4)
        e.say("enzo", "What do you make of this?", present=["C01"])
        self.assertEqual(e.state.clock, 4 + clock.COST["confront"])

    def test_a_connection_that_holds_costs_a_minute_and_a_wrong_one_nothing(self):
        e = night()
        graph.play(e, until=lambda e: len(e.state.notebook) >= 12)
        from tools.suspect_brain import case_data as case
        held = list(e.state.notebook)
        good = next((l for l in case.LINKS if set(l["pair"]) <= set(held) and l["grants"] not in held), None)
        self.assertIsNotNone(good, "the bot should hold a pair it has not yet connected")
        before = e.state.clock
        wrong = next((a, b) for a in held for b in held
                     if a != b and not any(set(l["pair"]) == {a, b} for l in case.LINKS))
        self.assertFalse(e.link(*wrong)["ok"])
        self.assertEqual(e.state.clock, before)
        self.assertTrue(e.link(*good["pair"])["ok"])
        self.assertEqual(e.state.clock, before + clock.COST["connect"])
        e.link(*good["pair"])                               # made already: nothing more
        self.assertEqual(e.state.clock, before + 1)

    def test_a_question_the_ai_never_answered_costs_nothing(self):
        class Down:
            def stream(self, request):
                raise ProviderError("no_key")
                yield ""
        e = Engine(Down())
        r = e.say("lucia", "Where were you?")
        self.assertTrue(r.get("void"))
        self.assertEqual(e.state.clock, 0)

    def test_a_new_line_is_stamped_with_the_time_it_was_written(self):
        e = night()
        e.observe("C01")
        e.say("enzo", "Where were you during the blackout?")
        self.assertEqual(e.state.notebook["C01"].at, 2)
        self.assertEqual(e.state.notebook["B_ENZO"].at, 4)
        rows = [r.split("<t>") for r in bridge_ui.entries(e).split("<br>")[1:]]
        self.assertEqual({r[1]: r[8] for r in rows}["C01"], "23:12")
        self.assertEqual({r[1]: r[8] for r in rows}["B_ENZO"], "23:14")
        self.assertTrue(all(len(r) == 10 for r in rows))                     # the row is the shape the notebook reads
        e.grant("T1")
        e.state.notebook["T1"].at = None                                     # a line from a night kept before the clock
        self.assertEqual(bridge_ui.entries(e).split("<br>")[-1].split("<t>")[8], "")

    def test_the_whole_case_fits_in_the_night_with_room_to_spare(self):
        for seed in (None, 1, 2, 3, 4, 5):
            e = night()
            graph.play(e, seed=seed)
            self.assertGreater(e.state.clock, 30)
            self.assertLess(e.state.clock, clock.LAST_CALL / 3, seed)        # the bot wastes nothing; a player has three times that

    def test_nothing_is_spent_once_the_case_is_closed(self):
        s = GameState()
        s.clock = 100
        s.accusations.append({"accused": "lucia", "outcome": "wrong_person"})
        self.assertTrue(s.case_closed)
        self.assertEqual(clock.spend(s, "question"), 0)
        self.assertEqual(s.clock, 100)
        self.assertEqual(clock.phase(s), "over")


class SixOClock(unittest.TestCase):
    def test_nothing_the_detective_does_carries_the_clock_past_six(self):
        s = GameState()
        s.clock = clock.LAST_CALL - 1
        self.assertFalse(clock.last_call(s))
        self.assertEqual(clock.spend(s, "confront"), 1)
        self.assertEqual(s.clock, clock.LAST_CALL)
        self.assertEqual(clock.spend(s, "question"), 0)
        self.assertTrue(clock.last_call(s))
        self.assertEqual(clock.phase(s), "lastcall")
        s.clock = clock.NIGHT                                # a hand-edited save: the clock does not go backwards
        clock.spend(s, "look")
        self.assertEqual(s.clock, clock.NIGHT)

    def test_a_first_not_enough_leaves_the_last_call_standing_and_a_final_verdict_ends_it(self):
        s = GameState()
        s.clock = clock.LAST_CALL
        s.accusations.append({"accused": "enzo", "outcome": "not_enough"})
        self.assertTrue(clock.last_call(s))                  # the one retry is still owed, in front of everyone
        s.accusations.append({"accused": "enzo", "outcome": "not_enough"})
        self.assertFalse(clock.last_call(s))
        self.assertEqual(clock.phase(s), "over")

    def test_the_story_calls_it_at_the_same_minute(self):
        scenes = {s["id"]: s for s in story.load("scenes")["scenes"]}
        self.assertIn("06:00", scenes["DAWN_LAST_CALL"]["trigger"])
        self.assertIn("ten minutes of the night left", json.dumps(scenes["DAWN_LAST_CALL"]["beats"]))
        self.assertEqual(clock.NIGHT - clock.LAST_CALL, 10)
        self.assertEqual(getattr(story, "LAST_CALL", "06:00"), clock.hhmm(clock.LAST_CALL))


class Rooms(unittest.TestCase):
    def test_the_floor_plan_is_the_levels(self):
        at = clock.room_at
        self.assertEqual(at(0, 0), "parlor")                 # the level's origin is the parlor floor's centre
        self.assertEqual(at(1000, 100), "study")
        self.assertEqual(at(250, 670), "terrace")            # by the dinner table
        self.assertEqual(at(2400, 620), "lemon_walk")
        self.assertEqual(at(-900, 680), "garden_steps")
        self.assertEqual(at(0, 5000), "")                    # out at sea: no room
        # where the level's own scripts put things
        root = Path(story.ROOT) / "tools" / "unreal"
        self.assertIn("box('Parlor_Floor', -630, -430, -20, 630, 430, 0", (root / "build_parlor_blockout.py").read_text(encoding="utf-8"))
        self.assertIn("Interior: x 630..1400 (7.7 m), y -200..400", (root / "build_study.py").read_text(encoding="utf-8"))
        grounds = (root / "build_grounds.py").read_text(encoding="utf-8")
        self.assertIn("THE LEMON WALK: x 1430..3290, y 400..850", grounds)
        self.assertIn("SY0, SY1 = 600.0, 760.0", grounds)
        self.assertEqual(set(clock.ROOM_NAMES), {"parlor", "study", "terrace", "lemon_walk", "garden_steps"})

    def test_no_two_rooms_claim_the_same_floor(self):
        for i, a in enumerate(clock.ROOMS):
            for b in clock.ROOMS[i + 1:]:
                apart = a[3] <= b[1] or b[3] <= a[1] or a[4] <= b[2] or b[4] <= a[2]
                self.assertTrue(apart, (a[0], b[0]))

    def test_walking_into_another_room_is_a_minute_and_a_doorway_is_not(self):
        s = GameState()
        self.assertFalse(clock.walk(s, 0, 0))                # where the night begins is not a walk
        self.assertEqual((s.room, s.clock), ("parlor", 0))
        for y in (380, 420, 440, 410, 430, 455, 400):        # dithering in the terrace doors
            clock.walk(s, 0, y)
        self.assertEqual((s.room, s.clock), ("parlor", 0))
        self.assertTrue(clock.walk(s, 0, 500))               # out onto the terrace
        self.assertEqual((s.room, s.clock), ("terrace", 1))
        self.assertFalse(clock.walk(s, 0, 440))              # back to the threshold: still the terrace
        self.assertTrue(clock.walk(s, 0, 300))
        self.assertEqual((s.room, s.clock), ("parlor", 2))
        for bad in (("x", 1), (None, None), (float("nan"), 0), (float("inf"), 0), (1e9, 0)):
            self.assertFalse(clock.walk(s, *bad))
        self.assertFalse(clock.walk(s, 0, 5000))             # off the plan: the room stands
        self.assertEqual((s.room, s.clock), ("parlor", 2))


class Hours(unittest.TestCase):
    def test_the_clock_chimes_the_quarters_and_strikes_the_hours(self):
        s = GameState()
        self.assertEqual(clock.due(s), [])                   # 23:10: nothing yet
        s.clock = 4
        self.assertEqual(clock.due(s), [])
        s.clock = 6                                          # 23:16
        self.assertEqual(clock.due(s), [("chime", 1)])
        self.assertEqual(clock.due(s), [])                   # once
        s.clock = 36                                         # 23:46, past the half and the three-quarters: the latest only
        self.assertEqual(clock.due(s), [("chime", 3)])
        s.clock = 50                                         # midnight exactly
        self.assertEqual(clock.due(s, walking=False), [("chime", 4), ("strike", 12)])
        s.clock = 112                                        # 01:02
        self.assertEqual(clock.due(s, walking=False), [("chime", 4), ("strike", 1)])
        s.clock = clock.LAST_CALL
        self.assertEqual(clock.due(s, walking=False), [("chime", 4), ("strike", 6)])

    def test_each_hour_caption_is_written_once_and_only_while_walking(self):
        written = {c["id"]: c for c in clock.hour_captions()}
        beats = next(sc for sc in story.load("scenes")["scenes"] if sc["id"] == "NIGHT_HOURS")["beats"]
        self.assertEqual(set(written), {b["id"] for b in beats})
        self.assertEqual(written["HOUR_0000"]["at"], 50)
        s, seen = GameState(), []
        for minute in range(0, clock.LAST_CALL + 1):
            s.clock = minute
            in_interview = 160 <= minute <= 175              # two o'clock passes during a conversation
            for row in clock.due(s, walking=not in_interview):
                if row[0] == "caption":
                    seen.append((minute, row[1]))
                    self.assertEqual(row[2], written[row[1]]["text"])
        self.assertEqual([i for _, i in seen], [b["id"] for b in beats])     # all five, in order, once each
        self.assertEqual(dict((i, m) for m, i in seen)["HOUR_0200"], 176)    # held until the player could read it
        self.assertEqual(dict((i, m) for m, i in seen)["HOUR_0000"], 50)

    def test_two_captions_passed_at_once_show_the_later_one(self):
        s = GameState()
        s.clock = s.heard = s.told = clock.minutes_at("05:00")
        s.clock = clock.minutes_at("05:50")
        captions = [r for r in clock.due(s) if r[0] == "caption"]
        self.assertEqual([c[1] for c in captions], ["HOUR_0545"])
        self.assertEqual([r for r in clock.due(s) if r[0] == "caption"], [])

    def test_a_caption_that_could_not_be_read_is_still_owed(self):
        s = GameState()
        s.clock = 51.0
        kept, clock._CAPTIONS = clock._CAPTIONS, None
        real = story.load
        try:
            story.load = lambda name: (_ for _ in ()).throw(OSError("gone"))
            self.assertEqual([r[0] for r in clock.due(s)], ["chime", "strike"])
        finally:
            story.load, clock._CAPTIONS = real, kept
        self.assertEqual([r[1] for r in clock.due(s) if r[0] == "caption"], ["HOUR_0000"])

    def test_no_caption_after_the_verdict(self):
        s = GameState()
        s.accusations.append({"accused": "nico", "outcome": "wrong_person"})
        s.clock = 60
        self.assertEqual([r[0] for r in clock.due(s)], ["chime", "strike"])

    def test_the_air_changes_with_the_hour(self):
        self.assertEqual(clock.air(0), (1.0, 0.0, 1.0))
        self.assertEqual(clock.air(clock.minutes_at("02:00")), (1.0, 0.0, 1.0))
        thin = clock.air(clock.minutes_at("03:00"))
        self.assertLess(thin[0], 0.5)                        # "The crickets have thinned" (02:00), "have stopped" to Nico (03:00)
        self.assertEqual(clock.air(clock.minutes_at("05:15"))[1:], (0.0, 1.0))
        grey = clock.air(clock.minutes_at("05:45"))
        self.assertGreater(grey[1], 0)                       # the first birds, over the last half hour (AUDIO_MAP.md)
        self.assertGreater(grey[2], 1.0)
        self.assertEqual(clock.air(clock.NIGHT), (0.0, 1.0, 3.0))
        last = (2.0, -1.0, 0.0)
        for m in range(0, clock.NIGHT + 1):                  # no jumps and no going back
            c, b, k = clock.air(m)
            self.assertLessEqual(c, last[0]); self.assertGreaterEqual(b, last[1]); self.assertGreaterEqual(k, last[2])
            last = (c, b, k)
        from tools.unreal import sequence_values
        self.assertLess(clock.air(clock.NIGHT)[2], sequence_values.DAWN_SKY_SCALE)   # the dawn sequence is still the brightest


class Kept(unittest.TestCase):
    def test_the_time_comes_back_with_the_night_and_nothing_is_played_twice(self):
        e = night()
        graph.play(e, until=lambda e: len(e.state.notebook) >= 9)
        e.state.clock = 55.0                                 # just past midnight
        clock.walk(e.state, 0, 0)
        heard = clock.due(e.state)
        self.assertIn(("strike", 12), heard)
        with tempfile.TemporaryDirectory() as d:
            s = saves.Saves(Path(d) / "save.json")
            s.keep("g", e.state)
            state, lines = saves.Saves(Path(d) / "save.json").resume("h")
        self.assertIn("clock<t>55.00", lines)
        self.assertEqual((state.clock, state.room), (55.0, "parlor"))
        self.assertEqual(clock.due(state), [])               # midnight was heard and read on the night itself
        self.assertEqual({k: v.at for k, v in state.notebook.items()}, {k: v.at for k, v in e.state.notebook.items()})

    def test_a_caption_owed_when_the_night_was_left_is_still_owed(self):
        e = night()
        e.observe("C01")
        e.state.clock = 52.0
        clock.due(e.state, walking=False)                    # in an interview at midnight: the chime, no caption yet
        state = saves.unpack(saves.pack(e.state))
        self.assertEqual([r[1] for r in clock.due(state) if r[0] == "caption"], ["HOUR_0000"])

    def test_a_hand_edited_or_older_file_gives_a_sane_clock(self):
        e = night()
        e.observe("C01")
        d = saves.pack(e.state)
        for bad in ("late", -5, 1e12, None, [], float("nan")):
            state = saves.unpack({**d, "clock": bad, "heard": 9999, "told": "x", "room": "the moon"})
            self.assertTrue(0 <= state.clock <= clock.NIGHT)
            self.assertLessEqual(state.heard, state.clock)
            self.assertEqual(state.room, "")
        late = saves.unpack({**d, "clock": 10, "notebook": [{"id": "C01", "source": "look", "at": 300}]})
        self.assertIsNone(late.notebook["C01"].at)           # a stamp later than the night has got to is dropped
        with tempfile.TemporaryDirectory() as tmp:           # a night kept before the helper had a clock (PR 39)
            path = Path(tmp) / "save.json"
            old = {k: v for k, v in d.items() if k not in ("clock", "heard", "told", "room")}
            path.write_text(json.dumps({"game": "nocturne", "version": 1, "night": "n", "saved_at": 1, "place": {},
                                        "clock": 120, "state": old}), encoding="utf-8")
            state, _ = saves.Saves(path).load()
            self.assertEqual(state.clock, 120)
            self.assertEqual(clock.due(state), [])


class Door(unittest.TestCase):
    """Through the real server, as the game asks."""
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.path = Path(d.name) / "Nocturne" / "save.json"
        old = (server.PROVIDER, server.GAMES, server.SAVES)
        server.PROVIDER, server.GAMES = make("mock"), {}
        self.addCleanup(lambda: setattr(server, "PROVIDER", old[0]) or setattr(server, "GAMES", old[1])
                        or setattr(server, "SAVES", old[2]))
        server.start_saving(self.path)
        httpd = ThreadingHTTPServer(("127.0.0.1", 0), server.Handler)
        threading.Thread(target=httpd.serve_forever, daemon=True).start()
        self.addCleanup(httpd.server_close)
        self.addCleanup(httpd.shutdown)
        self.url = f"http://127.0.0.1:{httpd.server_port}"

    def call(self, path, body=None):
        req = urllib.request.Request(self.url + path, data=body)
        try:
            with urllib.request.urlopen(req, timeout=5) as r:
                return r.status, r.read().decode()
        except urllib.error.HTTPError as e:
            return e.code, e.read().decode()

    def clock(self, query):
        status, text = self.call("/bp/clock?" + query, b"")
        self.assertEqual(status, 200)
        rows = [row.split("<t>") for row in text.split("<br>")]
        # the same answer carries the hour's light and air (atmosphere.py), which tests/test_atmosphere.py reads
        return [r for r in rows if r[0] in ("clock", "chime", "strike", "caption")]

    def turn(self, game, suspect, text):
        status, turn = self.call(f"/bp/turn?game={game}&suspect={suspect}", text.encode())
        if status != 200:
            return status, turn
        for _ in range(500):
            if self.call(f"/bp/poll?turn={turn}&from=0")[1].split("<br>")[0].endswith("<t>1"):
                return status, turn
            time.sleep(0.01)
        self.fail("the turn did not end")

    def test_it_needs_post(self):
        self.assertEqual(self.call("/bp/clock?game=g")[0], 405)

    def test_before_anything_has_happened_it_is_ten_past_eleven_and_no_night_is_made(self):
        rows = self.clock("game=g&x=0&y=0&walking=1")
        self.assertEqual(rows, [["clock", "0", "23:10", "night", "parlor", "1.0", "0.0", "1.0"]])
        self.assertEqual(self.clock("game=g&x=0&y=600")[0][4], "terrace")
        self.assertNotIn("g", server.GAMES)                  # looking about makes no night ...
        self.assertFalse(self.path.exists())                 # ... and keeps none
        self.assertEqual(self.clock("game=g&x=junk")[0][1], "0")

    def test_the_game_is_told_the_time_the_room_and_what_the_hour_brought(self):
        self.call("/bp/observe?game=g&item=C01", b"")
        self.assertEqual(self.clock("game=g&x=0&y=0")[0][:5], ["clock", "2", "23:12", "night", "parlor"])
        rows = self.clock("game=g&x=0&y=600")                # out to the terrace: a minute
        self.assertEqual(rows[0][:5], ["clock", "3", "23:13", "night", "terrace"])
        self.turn("g", "enzo", "Good evening.")
        rows = self.clock("game=g&x=0&y=600")                # 23:15: the first quarter
        self.assertEqual(rows[0][2], "23:15")
        self.assertEqual(rows[1:], [["chime", "1"]])
        self.assertEqual(len(self.clock("game=g&x=0&y=600")), 1)
        saved = json.loads(self.path.read_text(encoding="utf-8"))
        self.assertEqual((saved["clock"], saved["state"]["room"], saved["state"]["heard"]), (5.0, "terrace", 5.0))
        server.GAMES["g"].state.clock = 51.0                 # midnight has passed
        self.assertEqual([r[0] for r in self.clock("game=g&x=0&y=600&walking=0")], ["clock", "chime", "strike"])
        rows = self.clock("game=g&x=0&y=600&walking=1")
        self.assertEqual(rows[1][:2], ["caption", "HOUR_0000"])
        self.assertEqual(rows[1][2], "Midnight. The hour of the solution. Nobody sits up.")
        self.assertEqual(len(rows[1]), 4)

    def test_while_a_suspect_answers_only_the_time_is_told(self):
        self.call("/bp/observe?game=g&item=C01", b"")
        engine = server.GAMES["g"]
        engine.state.clock = 51.0
        held = threading.Event()
        def answering():
            with engine.busy:
                held.set()
                time.sleep(0.4)
        t = threading.Thread(target=answering); t.start(); held.wait(2)
        rows = self.clock("game=g&x=0&y=600")
        t.join()
        self.assertEqual([r[0] for r in rows], ["clock"])
        self.assertEqual(engine.state.room, "")              # nothing was counted
        self.assertEqual([r[0] for r in self.clock("game=g&x=0&y=600")], ["clock", "chime", "strike", "caption"])

    def test_at_six_no_more_questions_are_taken_but_the_accusation_is(self):
        self.call("/bp/observe?game=g&item=C01", b"")
        state = server.GAMES["g"].state
        state.clock = clock.LAST_CALL - 1.0
        self.assertEqual(self.turn("g", "lucia", "One last thing.")[0], 200)
        self.assertEqual(state.clock, clock.LAST_CALL)
        self.assertEqual(self.clock("game=g&x=0&y=0")[0][1:4], ["410", "06:00", "lastcall"])
        self.assertEqual(self.clock("game=g&x=0&y=0")[0][3], "lastcall")       # a state, not a message: said every time
        asked = len(state.suspects["lucia"].history)
        self.assertEqual(self.turn("g", "lucia", "And another."), (409, "lastcall"))
        req = urllib.request.Request(self.url + "/turn", data=json.dumps({"game": "g", "suspect": "lucia", "text": "Again."}).encode())
        with self.assertRaises(urllib.error.HTTPError) as refused:
            urllib.request.urlopen(req, timeout=5)
        self.assertEqual(refused.exception.code, 409)
        self.assertEqual(len(state.suspects["lucia"].history), asked)
        self.assertEqual(self.call("/bp/observe?game=g&item=C02", b""), (200, "none"))     # no free looks either
        self.assertNotIn("C02", state.notebook)
        self.assertEqual(self.call("/bp/link?game=g&a=C01&b=C02", b"")[1].split("<t>")[:2], ["link", "0"])
        status, verdict = self.call("/bp/accuse?game=g&accused=nico", b"He did it, because he was angry.")
        self.assertEqual(verdict.split("<t>")[0], "verdict")
        self.assertEqual(self.clock("game=g&x=0&y=0")[0][3], "over")

    def test_at_six_naming_nobody_is_still_taken_and_ends_the_night(self):
        self.call("/bp/observe?game=g&item=C01", b"")
        state = server.GAMES["g"].state
        state.clock = float(clock.LAST_CALL)
        self.assertEqual([sid for sid, _ in story.last_call(state, clock.hhmm(state.clock))][0], "DAWN_LAST_CALL")
        status, verdict = self.call("/bp/silence?game=g", b"")
        self.assertEqual((status, verdict.split("<t>")[0]), (200, "verdict"))
        self.assertTrue(state.case_closed)
        self.assertEqual(self.clock("game=g&x=0&y=0")[0][3], "over")

    def test_the_voice_server_refuses_the_same_question(self):
        import inspect
        from tools.suspect_voice import server as voice_server
        talk = inspect.getsource(voice_server.Handler.do_POST)
        self.assertIn("night.last_call(p.engine.state)", talk)
        self.assertIn("brain.LAST_CALL", talk)
        self.assertLess(talk.index("night.last_call"), talk.index("turn.start("))


class Editor(unittest.TestCase):
    """The game's side, as files for the PC to run (tools/unreal/clock/). Not run in Unreal here: these tests
    only hold the files to what the helper really sends."""
    ROOT = Path(story.ROOT) / "tools" / "unreal"

    def g(self, name):
        return (self.ROOT / "clock" / name).read_text(encoding="utf-8")

    def code(self, name):
        return "\n".join(l for l in self.g(name).splitlines() if not l.lstrip().startswith(";"))

    def test_parentheses_balance(self):
        for name in ("bp_gamemode_clock.dsl", "bp_detective_clock.dsl"):
            depth = 0
            for ch in "".join(l.split(" ; ")[0] for l in self.code(name).splitlines()):
                depth += (ch == "(") - (ch == ")")
                self.assertGreaterEqual(depth, 0, name)
            self.assertEqual(depth, 0, name)

    def test_the_detective_asks_the_route_the_helper_has_with_what_it_reads(self):
        import inspect
        det = self.code("bp_detective_clock.dsl")
        ask = det.split("(event `AskClock`")[1].split("(event ")[0]
        self.assertIn('"/bp/clock?game="', ask)
        self.assertIn('"/bp/clock"', inspect.getsource(server.Handler._bp))
        sent = set(re.findall(r'[?&](\w+)="', ask))
        self.assertEqual(sent, {"game", "x", "y", "walking", "fresh"})     # fresh: the light of the hour (atmosphere.py)
        door = inspect.getsource(server.clock_door)
        for key in sent:
            self.assertIn('q.get("%s"' % key, door)
        self.assertIn('"POST"', ask)
        # walking is "0" when something is in the way (SelectString picks its first value when the flag is true)
        self.assertIn('`KismetMathLibrary.SelectString` "0" "1" kbusy', ask)

    def test_every_line_the_helper_sends_is_read_with_enough_fields(self):
        read = self.code("bp_detective_clock.dsl").split("(event `OnClock`")[1].split("(event ")[0]
        s = GameState()
        s.clock = 51.0
        rows = [clock.reading(s)] + clock.due(s)
        self.assertEqual({r[0] for r in rows}, {"clock", "chime", "strike", "caption"})
        for row in rows:
            block = read.split('"%s")' % row[0])[1].split("(if (and (`KismetStringLibrary.EqualEqual_StrStr` (`KismetArrayLibrary.Array_Get` of 0)")[0]
            used = [int(i) for i in re.findall(r"Array_Get` of (\d)", block)]
            self.assertTrue(used, row[0])
            self.assertLess(max(used), len(row), row[0])
        for phase in ("lastcall", "night"):
            self.assertIn('"%s"' % phase, read)
        self.assertIn("BP_NocturneGameMode.NightMinutes` ogm", read)         # the save's variable is the one that is set
        self.assertIn("`self.LastCall`", read)

    def test_the_game_mode_has_what_the_detective_calls(self):
        gm, det = self.code("bp_gamemode_clock.dsl"), self.code("bp_detective_clock.dsl")
        for event in set(re.findall(r"BP_NocturneGameMode\.(ApplyNight|Ring)`", det)):
            self.assertIn("(event `%s`" % event, gm)
        self.assertEqual(len(re.findall(r"BP_NocturneGameMode\.Ring` ogm", det)), 2)
        self.assertIn("BP_NocturneGameMode.Ring` ogm 4 ", det)                # the hour: four phrases, then the strokes
        chime = det.split('"chime")')[1].split("BP_NocturneGameMode.Ring`")[0]
        self.assertIn('"4"', chime)                                           # ... rung once, by the strike line alone
        self.assertIn("(not obusy)", det)                                     # the last call never opens over another screen
        ring = gm.split("(event `ClockSound`")[1]
        self.assertIn("SFX_Clock_Chime_Quarter", ring)
        self.assertIn("SFX_Clock_Strike", ring)
        names = {x["name"]: x for x in json.loads((self.ROOT / "audio_manifest.json").read_text(encoding="utf-8"))["sounds"]}
        for name, folder in (("SFX_Clock_Chime_Quarter", "Spot"), ("SFX_Clock_Strike", "Spot"),
                             ("AMB_Crickets_Bed", "Ambience"), ("AMB_Dawn_Birds", "Ambience")):
            self.assertEqual(names[name]["folder"], folder)
        # the chime sounds where the room's clock stands
        self.assertIn("fab('Longcase_Clock',", (self.ROOT / "dress_parlor.py").read_text(encoding="utf-8"))
        self.assertRegex((self.ROOT / "dress_parlor.py").read_text(encoding="utf-8"), r"fab\('Longcase_Clock', '[^']+', 330, -383,")
        self.assertIn("`KismetMathLibrary.MakeVector` 330.0 -383.0", ring)
        self.assertIn("CLOCK_AT = (330.0, -383.0)", self.g("place_clock.py"))

    def test_the_pc_script_makes_every_variable_the_graphs_use_and_writes_the_game_mode_first(self):
        ps = self.g("apply_clock.ps1")
        made = {("GM" if owner == "$GM" else "DET", var) for owner, var in re.findall(r"@\((\$GM|\$DET),'(\w+)'", ps)}
        own = {"GM": {"NightMinutes", "BrainUrl", "GameId"}, "DET": {"Notebook", "InspectionCharacter"}}   # there already
        for key, name in (("GM", "bp_gamemode_clock.dsl"), ("DET", "bp_detective_clock.dsl")):
            events = set(re.findall(r"\(event `(\w+)`", self.code(name)))
            for member in set(re.findall(r"`self\.(\w+)`", self.code(name))) - events - {"GetController"}:
                self.assertTrue((key, member) in made or member in own[key], (name, member))
        for member in set(re.findall(r"BP_NocturneGameMode\.(\w+)` ogm", self.code("bp_detective_clock.dsl"))) - {"ApplyNight", "Ring", "NightRow"}:     # NightRow: ..\night\bp_gamemode_night.dsl
            self.assertTrue(("GM", member) in made or member in own["GM"], member)
        self.assertLess(ps.index("'bp_gamemode_clock'"), ps.index("'bp_detective_clock'"))
        begin = (self.ROOT / "ui" / "graphs" / "bp_detective_ui.dsl").read_text(encoding="utf-8")
        self.assertIn('"AskClock" 2.0 true', begin.split("(event `self.ReceiveBeginPlay`")[1].split("(event ")[0])

    def test_the_placement_script_marks_what_the_graph_looks_for(self):
        place, gm = self.g("place_clock.py"), self.code("bp_gamemode_clock.dsl")
        for tag in set(re.findall(r':`Tag` "(\w+)"', gm)):
            self.assertIn("'%s'" % tag, place)
        compile(place, "place_clock.py", "exec")

    def test_no_clock_is_put_on_the_screen(self):
        """UI_SPEC rule 3. The game is told the time as HH:MM and must not show it: field 2 is never read."""
        read = self.code("bp_detective_clock.dsl").split("(event `OnClock`")[1]
        self.assertNotIn("Array_Get` of 2)", read.split('"chime")')[0])
        shown = re.findall(r'ShowToast` \(`self\.Notebook`\) "([^"]+)"', self.code("bp_detective_clock.dsl"))
        for words in shown:
            self.assertNotRegex(words, r"\d\d[:.]\d\d")


if __name__ == "__main__":
    unittest.main()
