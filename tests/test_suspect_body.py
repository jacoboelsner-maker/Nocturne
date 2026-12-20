"""The suspects' bodies (tools/suspect_voice/body.py): the rules the body keeps, checked without Unreal.

    python -m unittest tests.test_suspect_body

These prove what the body track says: which curve moves when, that nothing jumps, that a tell is
never seen unasked. They prove nothing about how it looks on a MetaHuman: nobody has seen it.
"""
import inspect
import json
import os
import random
import threading
import unittest
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer

from tools.suspect_brain import Engine, case_data as case, voice as bible
from tools.suspect_brain import server as brain_server
from tools.suspect_brain.providers import make
from tools.suspect_voice import VoicePipeline, body, body_doc, face, tts, visemes
from tools.suspect_voice import server as voice_server
from tools.suspect_voice.visemes import Track

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WHO = list(body.ANCHORS)
FINGERS = ("pinchR", "pinchL", "curlR", "curlL")


def frames(b, seconds):
    track = b.chunk(seconds)
    return [dict(zip(track.channels, f)) for f in track.frames]


def all_scripts(who):
    for name, steps in body.BODY[who].items():
        yield name, steps
    for (w, name, prop), steps in body.OTHERWISE.items():
        if w == who:
            yield f"{name} (when {prop})", steps
    for name, steps in body.FIDGET[who].items():
        yield "fidget " + name, steps


def curves_of(steps):
    return {s[1] for s in steps if s[0] in (body.E, body.O, body.S)}


def places_of(steps):
    return {(s[1], s[2]) for s in steps if s[0] == body.H and s[2]}


def signature(who):
    """What makes this suspect's tells recognisable: the places a hand goes and what the fingers do."""
    places, fingers = set(), set()
    for g in body.tells(who):
        steps = body.BODY[who].get(g, ())
        places |= places_of(steps)
        fingers |= curves_of(steps) & set(FINGERS)
    return places, fingers


class Coverage(unittest.TestCase):
    def test_every_gesture_the_voice_bible_names_has_a_body_or_is_the_faces_alone(self):
        for who in WHO:
            for g in bible.gestures(who):
                self.assertTrue(g in body.BODY[who] or g in body.FACE_ONLY, (who, g))
                if g in body.FACE_ONLY:
                    self.assertIn(g, face.GESTURE, (who, g))
            for g in body.BODY[who]:
                self.assertIn(g, bible.gestures(who), (who, g, "a body for a gesture nobody can name"))

    def test_what_the_face_leaves_to_the_body_the_body_plays(self):
        for g in face.BODY_ONLY:
            self.assertTrue(any(g in body.BODY[who] for who in WHO), g)

    def test_every_tell_has_something_to_see_below_the_neck_or_on_the_face(self):
        for who in WHO:
            for g in body.tells(who):
                self.assertTrue(g in body.BODY[who] or g in face.GESTURE, (who, g))
            lying = case.SUSPECTS[who]["gesture_lying"]
            self.assertTrue(places_of(body.BODY[who][lying]), (who, lying, "the lying gesture is a hand going somewhere"))

    def test_scripts_only_name_curves_and_places_that_suspect_has(self):
        for who in WHO:
            names = set(body.channels(who))
            for name, steps in all_scripts(who):
                for c in curves_of(steps):
                    self.assertIn(c, names, (who, name, c))
                for side, place in places_of(steps):
                    self.assertIn(place, body.ANCHORS[who][side], (who, name, place))
            for curve, _ in [x for reg in body.STANCE[who].values() for x in reg]:
                self.assertIn(curve, names)

    def test_every_script_that_moves_a_hand_sends_it_home(self):
        for who in WHO:
            for name, steps in all_scripts(who):
                for side in "RL":
                    moves = sorted((s[3], s[2]) for s in steps if s[0] == body.H and s[1] == side)
                    if moves:
                        self.assertIsNone(moves[-1][1], (who, name, side))

    def test_postures_are_the_staging(self):
        self.assertEqual(body.POSTURE, {"lucia": "seated", "nico": "standing", "enzo": "seated"})
        for who in WHO:
            seated = body.POSTURE[who] == "seated"
            self.assertEqual(all(body.REST[who].values()), seated, who)     # a seated hand always has a place
            for name, steps in all_scripts(who):
                if seated:
                    self.assertFalse(curves_of(steps) & {"stepR"}, (who, name, "a seated suspect does not step"))


class Tells(unittest.TestCase):
    def test_nothing_done_while_waiting_listening_or_talking_looks_like_a_tell(self):
        """Ten minutes of each suspect with no gesture named: waiting, listening, talking in every
        register, with flinches. The place and the fingers of the tell are never used."""
        for who in WHO:
            places, fingers = signature(who)
            self.assertTrue(places, who)
            for seed in range(3):
                b, rng = body.Body(who, seed), random.Random(seed)
                for _ in range(100):
                    b.attend(rng.random() < 0.6)
                    if rng.random() < 0.5:
                        b.react(register=rng.choice(bible.STATES), emotion=rng.choice(list(face.EMOTION)), flinch=rng.choice((0, 0.45, 1.0)))
                    if rng.random() < 0.6:
                        b.speaking(rng.uniform(1, 5), [rng.uniform(0, 5) for _ in range(6)])
                    for f in frames(b, 6.0):
                        for side, place in places:
                            self.assertEqual(f[f"{side}_{place}"], 0.0, (who, place))
                        for c in fingers:
                            rest = body.CURL[who][c[-1]] if c.startswith("curl") else 0.0
                            self.assertAlmostEqual(f[c], rest, 6, (who, c))

    def test_no_fidget_is_written_with_a_tells_hand_place_or_fingers(self):
        for who in WHO:
            places, fingers = signature(who)
            for name, steps in body.FIDGET[who].items():
                self.assertFalse(places_of(steps) & places, (who, name))
                self.assertFalse(curves_of(steps) & fingers, (who, name))
                self.assertNotIn(name, bible.gestures(who), (who, name, "a fidget is never a written gesture"))

    def test_lucias_hand_goes_to_her_earring_only_when_it_is_her_tell(self):
        for g in body.BODY["lucia"]:
            if g != "touch_earring":
                self.assertNotIn(("R", "ear"), places_of(body.BODY["lucia"][g]), g)

    def test_a_tell_starts_at_once_so_it_is_seen_before_the_first_word(self):
        for who in WHO:
            for g in body.tells(who):
                steps = body.BODY[who].get(g)
                if steps:
                    self.assertLessEqual(min(s[3] for s in steps if s[0] in (body.H, body.E, body.O)), 0.3, (who, g))

    def test_the_tell_is_played_when_named(self):
        for who in WHO:
            lying = case.SUSPECTS[who]["gesture_lying"]
            (side, place), = places_of(body.BODY[who][lying])
            b = body.Body(who)
            b.react(register="evasive", emotion="guarded", gesture=lying, flinch=0.45)
            self.assertGreater(max(f[f"{side}_{place}"] for f in frames(b, 2.0)), 0.95, who)

    def test_the_body_is_told_what_the_face_is_told_and_nothing_else(self):
        """It cannot know who is lying, what is unlocked or what was asked."""
        self.assertEqual(list(inspect.signature(body.Body.react).parameters), list(inspect.signature(face.Face.react).parameters))
        with open(os.path.join(ROOT, "tools", "suspect_voice", "body.py"), encoding="utf-8") as f:
            imports = [line.strip() for line in f if line.lstrip().startswith(("from ", "import "))]
        allowed = ("from __future__", "import math", "import random", "from .casting", "from .face", "from .visemes",
                   "from ..suspect_brain import case_data as case, voice as bible")       # the last only to list the tells by name
        for line in imports:
            self.assertTrue(line.startswith(allowed), line)

    def test_a_flinch_shows_as_much_as_each_of_them_lets_it(self):
        peak = {}
        for who in WHO:
            b = body.Body(who)
            before = frames(b, 0.1)[-1]["shrugR"]
            b.react(register="calm", emotion="calm", flinch=1.0)       # same register for all: only the flinch differs
            peak[who] = max(f["shrugR"] for f in frames(b, 0.6)) - before
        self.assertGreater(peak["nico"], peak["lucia"])
        self.assertGreater(peak["lucia"], peak["enzo"])
        self.assertGreater(peak["enzo"], 0.0)

    def test_the_camera_reads_none_of_this(self):
        with open(os.path.join(ROOT, "tools", "camera", "director.py"), encoding="utf-8") as f:
            self.assertNotIn("suspect_voice", f.read())
        with open(os.path.join(ROOT, "data", "camera", "interview_grammar.json"), encoding="utf-8") as f:
            grammar = f.read()
        names = {g for who in WHO for g in bible.gestures(who)} | {c for who in WHO for c in body.channels(who)}
        for name in names - {"still", "twist", "breath", "open"}:      # ordinary words a sentence may hold
            self.assertNotIn('"%s"' % name, grammar, name)


class Motion(unittest.TestCase):
    def stress(self, who, seed):
        """Gestures named at random moments, on top of one another, with talk and flinches."""
        b, rng, out = body.Body(who, seed), random.Random(seed), []
        gestures = bible.gestures(who)
        for _ in range(120):
            b.react(register=rng.choice(bible.STATES), emotion=rng.choice(list(face.EMOTION)), gesture=rng.choice(gestures),
                    flinch=rng.choice((0, 0, 0.45, 0.8, 1.0)))
            if rng.random() < 0.5:
                b.speaking(rng.uniform(0.5, 4), [rng.uniform(0, 4) for _ in range(5)])
            out += frames(b, rng.choice((0.1, 0.3, 0.8, 2.0, 4.0)))
        return b, out

    def test_values_stay_in_range_and_a_hands_places_never_add_up_to_more_than_one(self):
        for who in WHO:
            seated = body.POSTURE[who] == "seated"
            _, got = self.stress(who, 1)
            for f in got:
                for name, v in f.items():
                    self.assertTrue(0.0 <= v <= 1.0, (who, name, v))
                for side in "RL":
                    total = sum(v for n, v in f.items() if n.startswith(side + "_"))
                    if seated:
                        self.assertAlmostEqual(total, 1.0, 6, (who, side, "a seated hand never hangs through the furniture"))
                    else:
                        self.assertLessEqual(total, 1.0 + 1e-6, (who, side))

    def test_nothing_jumps(self):
        """Whatever interrupts whatever, no hand, shoulder or spine moves more than a little in one frame.
        (A flame, a letter appearing and the lighter's turn coming round are switches, and may.)"""
        for who in WHO:
            _, got = self.stress(who, 2)
            for a, c in zip(got, got[1:]):
                for name in a:
                    if name in body.PROPS[who]:
                        continue
                    self.assertLess(abs(c[name] - a[name]), 0.35, (who, name))

    def test_left_alone_every_hand_comes_home(self):
        for who in WHO:
            b, _ = self.stress(who, 3)
            b.react(register="caught", emotion="cold")                 # no talking hands in this register
            last = frames(b, 8.0)[-1]
            for side in "RL":
                rest = body.REST[who][side]
                for place in body.ANCHORS[who][side]:
                    self.assertAlmostEqual(last[f"{side}_{place}"], 1.0 if place == rest else 0.0, 3, (who, side, place))

    def test_stillness_is_still(self):
        """`still`, `freeze`, `level_stare`, `meet_eyes`: once it has settled, nothing below the neck moves."""
        for who, g in (("lucia", "still"), ("lucia", "level_stare"), ("nico", "meet_eyes"), ("enzo", "still")):
            b = body.Body(who)
            frames(b, 3.0)
            b.react(register="caught", emotion="cold", gesture=g)
            got = frames(b, 2.0)[36:]                                  # after 1.2 s
            for a, c in zip(got, got[1:]):
                for name in ("leanSide", "twist", "leanFwd", "pelvisSide"):
                    self.assertLess(abs(c[name] - a[name]), 0.002, (who, g, name))

    def test_the_same_night_plays_the_same_and_a_track_continues_where_it_stopped(self):
        one, two, three = body.Body("lucia", 4), body.Body("lucia", 4), body.Body("lucia", 5)
        for b in (one, two, three):
            b.react(register="evasive", emotion="guarded", gesture="touch_earring")
        self.assertEqual(one.chunk(1.0).frames + one.chunk(1.0).frames, two.chunk(2.0).frames)
        self.assertNotEqual(two.chunk(20.0).frames, three.chunk(2.0).frames + three.chunk(20.0).frames[:540])

    def test_listening_leans_in_and_being_left_alone_sits_back(self):
        for who in WHO:
            b = body.Body(who)
            b.attend(True)
            near = sum(f["leanFwd"] for f in frames(b, 30.0)[300:]) / 600
            b.attend(False)
            far = sum(f["leanFwd"] for f in frames(b, 30.0)[300:]) / 600
            self.assertGreaterEqual(near, far, who)
        b = body.Body("nico")
        b.react(register="calm", emotion="bitter")
        self.assertEqual(b.mode, "listening")                          # a question means the interview is on


class Props(unittest.TestCase):
    def play(self, b, gesture, seconds=5.0):
        b.react(register="calm", emotion="calm", gesture=gesture)
        return frames(b, seconds)

    def test_the_stubbed_cigarette_stays_out_until_he_lights_another(self):
        b = body.Body("enzo")
        self.assertEqual(self.play(b, "exhale_smoke")[-1]["cigOut"], 0.0)
        self.assertEqual(self.play(b, "stub_cigarette")[-1]["cigOut"], 1.0)
        for g in ("exhale_smoke", "tap_ash", "shrug", "still"):
            got = self.play(b, g)
            self.assertTrue(all(f["cigOut"] == 1.0 and f["ember"] == 0.0 and f["smoke"] == 0.0 for f in got), g)
            self.assertTrue(all(f["R_mouth_r"] == 0.0 and f["R_ashtray"] == 0.0 for f in got), (g, "no cigarette to smoke"))
        for _ in range(40):                                            # nor does he drag on it while waiting
            self.assertTrue(all(f["R_mouth_r"] == 0.0 for f in frames(b, 10.0)))
        got = self.play(b, "light_cigarette")
        self.assertEqual(got[-1]["cigOut"], 0.0)
        self.assertGreater(max(f["flame"] for f in got), 0.9)

    def test_the_lighter_stays_where_he_set_it_down_and_is_the_only_flame(self):
        b = body.Body("enzo")
        self.assertEqual(self.play(b, "set_down_lighter")[-1]["lighterDown"], 1.0)
        got = self.play(b, "turn_lighter")
        self.assertTrue(all(f["lighterDown"] == 1.0 for f in got))
        self.assertGreater(max(f["L_set"] for f in got), 0.95)         # he turns it where it lies
        self.assertEqual(self.play(b, "light_cigarette")[-1]["lighterDown"], 0.0)
        for who in ("lucia", "nico"):                                  # CLOSEUPS.md: nobody else is shown lighting anything
            self.assertNotIn("flame", body.channels(who))

    def test_the_lighter_is_in_his_hand_from_the_start(self):
        """C14: on screen in every interview."""
        first = frames(body.Body("enzo"), 0.1)[0]
        self.assertEqual((first["lighterDown"], first["L_table_l"]), (0.0, 1.0))

    def test_the_letter_is_thrown_once(self):
        b = body.Body("nico")
        got = self.play(b, "throw_letter")
        self.assertGreater(max(f["letterHand"] for f in got), 0.9)
        self.assertEqual(got[-1]["letterDown"], 1.0)
        again = self.play(b, "throw_letter")
        self.assertTrue(all(f["letterHand"] == 0.0 and f["letterDown"] == 1.0 for f in again))


class Talking(unittest.TestCase):
    def test_stressed_words_are_read_off_the_lip_sync(self):
        jaw = [0.0] * 60
        for at in (6, 21, 24, 45):
            jaw[at] = 0.6
        marks = body.accents(Track(["jawOpen"], [[v] for v in jaw], 30))
        self.assertEqual([round(m, 2) for m in marks], [0.2, 0.7, 1.5])     # the one 0.1 s after another is the same word
        self.assertEqual(body.accents(Track(["mouthClose"], [[1.0]], 30)), [])

    def test_nico_talks_with_his_hand_and_the_other_two_do_not(self):
        for who in WHO:
            b = body.Body(who)
            b.react(register="calm", emotion="calm")
            b.speaking(4.0, [0.5, 1.2, 2.0, 3.1])
            got = frames(b, 4.0)
            moved = max(abs(f[f"R_{p}"] - got[0][f"R_{p}"]) for f in got for p in body.ANCHORS[who]["R"])
            self.assertEqual(moved > 0.5, who == "nico", who)
            self.assertAlmostEqual(frames(b, 3.0)[-1].get("R_talk", 0.0), 0.0, 3, who)       # and it comes home when he stops

    def test_a_cornered_man_keeps_his_hands_to_himself(self):
        for register in ("caught", "cracking"):
            b = body.Body("nico")
            b.react(register=register, emotion="afraid")
            b.speaking(4.0, [0.5, 1.2, 2.0])
            self.assertTrue(all(f["R_talk"] == 0.0 for f in frames(b, 4.0)), register)

    def test_enzo_never_hurries(self):
        """The body of each marks a stressed word as much as that person's body ever does."""
        swing = {}
        for who in WHO:
            quiet, loud = body.Body(who, 7), body.Body(who, 7)
            for b in (quiet, loud):
                b.react(register="calm", emotion="calm")
            loud.speaking(6.0, [0.5 * n for n in range(1, 12)])
            swing[who] = max(abs(a["leanFwd"] - c["leanFwd"]) for a, c in zip(frames(quiet, 6.0), frames(loud, 6.0)))
        self.assertGreater(swing["nico"], swing["lucia"])
        self.assertGreater(swing["lucia"], swing["enzo"])


class Sending(unittest.TestCase):
    def test_two_letters_a_value_there_and_back(self):
        b = body.Body("enzo")
        b.react(register="caught", emotion="caught", gesture="exhale_smoke", flinch=0.8)
        track = b.chunk(2.0)
        text = body.encode(track)
        self.assertEqual(len(text), len(track.frames) * len(track.channels) * 2)
        self.assertTrue(set(text) <= set("ABCDEFGHIJKLMNOPQRSTUVWXY"))
        for i in (0, 17, 59):
            got = body.sample(text, len(track.channels), track.fps, (i + 0.5) / track.fps)
            for a, c in zip(got, track.frames[i]):
                self.assertAlmostEqual(a, c, delta=1 / 624)
        self.assertEqual(body.sample(text, len(track.channels), 30, -5.0), body.sample(text, len(track.channels), 30, 0.0))
        self.assertEqual(body.sample(text, len(track.channels), 30, 99.0), body.sample(text, len(track.channels), 30, 1.99))
        self.assertEqual(body.sample("", 31, 30, 0.0), [])
        self.assertEqual(len(body.decode(text, "enzo").frames), 60)

    def test_a_signed_curve_rests_in_the_middle(self):
        self.assertEqual(body._unit("twist", 0.0), 0.5)
        self.assertAlmostEqual(body.real("leanFwd", body._unit("leanFwd", 7.0)), 7.0)
        self.assertEqual(body.real("curlR", 0.4), 0.4)

    def test_the_hands_sum_as_the_blueprint_is_told_to_do_it(self):
        places = {"lap_r": (10.0, 0.0, 60.0), "ear": (0.0, 10.0, 110.0), "thigh": (0, 0, 0), "knee": (0, 0, 0)}
        at, alpha = body.hand_target({"R_lap_r": 0.5, "R_ear": 0.5, "liftR": 0.5}, "R", places, (1, 2, 3))
        self.assertEqual((at, alpha), ((5.0, 5.0, 85.0 + 0.5 * body.LIFT_CM), 1.0))
        at, alpha = body.hand_target({"R_waist": 0.0}, "R", {}, (1, 2, 3))
        self.assertEqual((at, alpha), ((1, 2, 3), 0.0))                # no weight anywhere: the idle's own arm
        at, alpha = body.hand_target({"R_waist": 0.25}, "R", {"waist": (4.0, 4.0, 4.0)}, (1, 2, 3))
        self.assertEqual((at, alpha), ((4.0, 4.0, 4.0), 0.25))         # on the way: the place, at a quarter strength

    def test_the_data_file_for_unreal_is_up_to_date(self):
        """Rerun `python -m tools.suspect_voice.body_doc` after changing body.py, face.py or visemes.py."""
        with open(body_doc.OUT, encoding="utf-8") as f:
            self.assertEqual(f.read(), body_doc.text())
        data = json.loads(body_doc.text())
        for who in WHO:
            self.assertEqual(data["suspects"][who]["curves"], body.channels(who))
        bones = {n.get("bone") or n.get("ik_bone") for n in data["blueprint"]["nodes"]} - {None}
        self.assertTrue({"pelvis", "hand_l", "hand_r", "foot_l", "foot_r", "head"} <= bones)
        for node in data["blueprint"]["nodes"]:                        # every input a node reads is a declared variable
            for key in ("effector", "joint_target", "alpha", "sequence"):
                if key in node:
                    self.assertIn(node[key], data["blueprint"]["variables"], node)
        for c in visemes.MOUTH + face.FACE:
            self.assertTrue(body_doc.drives(c), c)


class Pipeline(unittest.TestCase):
    def pipeline(self):
        return VoicePipeline(Engine(make("mock")), tts.make("mock"))

    def test_a_turn_carries_the_body_with_the_face(self):
        p = self.pipeline()
        events = list(p.turn("lucia", "Where were you when the lights went out?"))
        beat = events[0]
        self.assertEqual(beat["type"], "beat")
        self.assertTrue(beat["tell"])
        got = beat["body"]
        self.assertEqual((got["suspect"], got["flush"], got["count"]), ("lucia", True, len(body.channels("lucia"))))
        self.assertEqual(got["ms"], beat["face"]["ms"])                # the two stay in step
        track = body.decode(got["curves"], "lucia")
        ear = track.channels.index("R_ear")
        self.assertGreater(max(f[ear] for f in track.frames), 0.95)    # her hand is at her earring inside the first two seconds
        self.assertGreater(p.bodies["lucia"].talk_until, 0.0)          # and the body knows she spoke

    def test_more_body_is_there_for_the_asking_alone_or_with_the_face(self):
        p = self.pipeline()
        both = p.idle("enzo", 1.0, body=True, attend=True)
        self.assertEqual((both["type"], both["ms"], both["body"]["ms"]), ("face", 1000, 1000))
        self.assertEqual(p.bodies["enzo"].mode, "listening")
        self.assertNotIn("body", p.idle("enzo", 1.0))
        alone = p.idle_body("enzo", 0.5, attend=False)
        self.assertEqual((alone["type"], alone["ms"], alone["flush"]), ("body", 500, False))
        self.assertEqual(p.bodies["enzo"].mode, "away")

    def test_a_written_line_moves_the_body_too(self):
        p = self.pipeline()
        p.speak("nico", "Good evening, Ispettore. Ask me anything.")
        self.assertGreater(p.bodies["nico"].talk_until, 0.5)


class Server(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        brain_server.PROVIDER = make("mock")
        brain_server.GAMES.clear()
        voice_server.VOICE, voice_server.AUDIO_DIR = tts.make("mock"), None
        voice_server.PIPELINES.clear()
        cls.httpd = ThreadingHTTPServer(("127.0.0.1", 0), voice_server.Handler)
        cls.base = f"http://127.0.0.1:{cls.httpd.server_address[1]}"
        threading.Thread(target=cls.httpd.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.httpd.shutdown()
        cls.httpd.server_close()

    def call(self, path, headers=None):
        try:
            with urllib.request.urlopen(urllib.request.Request(self.base + path, headers=headers or {}), timeout=10) as r:
                return r.status, json.loads(r.read())
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read())

    def test_the_body_route(self):
        code, got = self.call("/body?game=nobody&suspect=nico&ms=1000&attend=1")
        self.assertEqual((code, got["type"], got["ms"], got["count"]), (200, "body", 1000, len(body.channels("nico"))))
        self.assertEqual(len(got["curves"]), 30 * got["count"] * 2)
        code, got = self.call("/face?game=nobody&suspect=nico&ms=1000&body=1")
        self.assertEqual((code, got["type"], got["body"]["ms"]), (200, "face", 1000))
        self.assertNotIn("body", self.call("/face?game=nobody&suspect=nico&ms=1000")[1])
        self.assertNotIn("nobody", brain_server.GAMES)                 # looking never makes a night

    def test_the_body_route_refuses_what_the_face_route_refuses(self):
        self.assertEqual(self.call("/body?suspect=arturo")[0], 400)
        self.assertEqual(self.call("/body?suspect=lucia&ms=soon")[0], 400)
        self.assertEqual(self.call("/body?suspect=lucia", headers={"Origin": "https://example.com"})[0], 403)
        code, got = self.call("/body?suspect=lucia&ms=99999999")
        self.assertEqual((code, got["ms"]), (200, 10000))


if __name__ == "__main__":
    unittest.main()
