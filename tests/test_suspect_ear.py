"""The detective's voice: finding speech, reading tone, tidying words, the listening session and its routes.

Made-up sound and a stand-in recogniser: this proves the rules. It says nothing about how a real
microphone or the real speech model behaves (tools/suspect_ear/bench.py and the PC do that).
"""
import math
import struct
import tempfile
import threading
import time
import unittest
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

from tools import suspect_ear
from tools.suspect_brain import server
from tools.suspect_brain.settings import Settings
from tools.suspect_ear import door, fix, tone, vad
from tools.suspect_ear.mic import FakeMic
from tools.suspect_ear.session import CHECK_LINE, Ear, SILENCE_MS, sureness, to_tone
from tools.suspect_ear.stt.base import EarError, Heard
from tools.suspect_ear.stt.mock import MockRecogniser


def sound(ms: int, db: float = -20.0) -> bytes:
    """A steady voice-like hum at this level."""
    amp = 32768 * 10 ** (db / 20) * math.sqrt(2)
    n = 16 * ms
    return struct.pack("<%dh" % n, *(int(max(-32767, min(32767, amp * math.sin(i * 0.08)))) for i in range(n)))


def room(ms: int, db: float = -65.0) -> bytes:
    return sound(ms, db)


def feed(seg, pcm):
    return [kind for f in vad.frames(pcm) for kind, _ in seg.feed(f)]


class Finding(unittest.TestCase):
    def test_a_level_is_what_was_put_in(self):
        self.assertAlmostEqual(vad.level_db(sound(20, -20)), -20, delta=0.5)
        self.assertEqual(vad.level_db(b"\x00" * 640), vad.SILENT_DB)

    def test_one_question_between_silences(self):
        seg = vad.Segmenter(end_ms=700)
        self.assertEqual(feed(seg, room(1000)), [])
        got = [(k, u) for f in vad.frames(sound(1000) + room(1000)) for k, u in seg.feed(f)]
        self.assertEqual([k for k, _ in got], ["start", "pause", "end"])
        utt = got[-1][1]
        self.assertAlmostEqual(utt.voiced_ms, 1000, delta=80)
        self.assertGreaterEqual(utt.ms, 1000 + vad.PRE_ROLL_MS)        # the lead-in is kept

    def test_a_knock_is_not_a_question(self):
        seg = vad.Segmenter()
        self.assertEqual(feed(seg, room(500) + sound(40) + room(1500)), [])
        self.assertEqual(feed(seg, sound(100) + room(1500)), ["start", "drop"])

    def test_a_breath_mid_question_is_not_its_end(self):
        seg = vad.Segmenter(end_ms=700)
        kinds = feed(seg, room(300) + sound(500) + room(450) + sound(500) + room(900))
        self.assertEqual(kinds, ["start", "pause", "resume", "pause", "end"])

    def test_a_longer_wait_for_those_who_pause(self):
        quick, patient = vad.Segmenter(end_ms=500), vad.Segmenter(end_ms=1200)
        said = room(300) + sound(500) + room(900) + sound(500) + room(1300)
        self.assertEqual(feed(quick, said).count("end"), 2)
        self.assertEqual(feed(patient, said).count("end"), 1)

    def test_a_noisy_room_is_learned(self):
        seg = vad.Segmenter()
        self.assertEqual(feed(seg, room(4000, -42)), [])
        self.assertLess(abs(seg.floor - -42), 4)
        self.assertEqual(feed(seg, sound(600, -22) + room(1000, -42)), ["start", "pause", "end"])
        self.assertEqual(feed(seg, sound(600, -36) + room(1000, -42)), [])      # barely above the room: not a voice

    def test_a_room_louder_than_expected_cannot_hold_the_microphone_for_good(self):
        seg = vad.Segmenter(floor_db=-60)
        kinds = feed(seg, sound(vad.MAX_MS + 2000, -30))
        self.assertEqual(kinds.count("end"), 1)
        self.assertGreater(seg.floor, -40)                                      # and it is now taken for the room

    def test_holding_a_key(self):
        seg = vad.Segmenter()
        seg.press()
        self.assertEqual(feed(seg, room(600) + sound(800) + room(600)), [])
        kind, utt = seg.release()
        self.assertEqual(kind, "end")
        self.assertTrue(utt.held)
        self.assertLess(utt.ms, 800 + 500)                                      # the silence around it is cut away
        seg.press()
        feed(seg, room(900))
        self.assertEqual(seg.release()[0], "drop")
        self.assertEqual(seg.release()[0], "drop")                              # a key let go twice


def utterance(pcm: bytes, cut_in=False) -> vad.Utterance:
    seg = vad.Segmenter(end_ms=700)
    for f in vad.frames(room(400) + pcm + room(900)):
        for kind, utt in seg.feed(f):
            if kind == "end":
                utt.cut_in = cut_in
                return utt
    raise AssertionError("no utterance")


TEN = "Where were you at a quarter to eleven that night"       # ten words


class Tone(unittest.TestCase):
    def test_judged_against_the_players_own_voice(self):
        base = tone.Baseline(-24.0)
        self.assertEqual(tone.measure(utterance(sound(3600, -24)), TEN, base)["loud"], "level")
        self.assertEqual(tone.measure(utterance(sound(3600, -14)), TEN, base)["loud"], "raised")
        self.assertEqual(tone.measure(utterance(sound(3600, -34)), TEN, base)["loud"], "soft")

    def test_a_voice_heard_once_is_not_judged(self):
        base = tone.Baseline()
        self.assertEqual(tone.measure(utterance(sound(3600, -10)), TEN, base)["loud"], "level")

    def test_one_shout_does_not_become_usual(self):
        base = tone.Baseline(-24.0)
        tone.measure(utterance(sound(3600, -12)), TEN, base)
        self.assertEqual(tone.measure(utterance(sound(3600, -13)), TEN, base)["loud"], "raised")

    def test_pace(self):
        base = tone.Baseline(-20.0)
        self.assertEqual(tone.measure(utterance(sound(2400)), TEN, base)["pace"], "even")      # quick, but the first question heard
        base = tone.Baseline(-20.0, wpm=150)
        self.assertEqual(tone.measure(utterance(sound(4000)), TEN, base)["pace"], "even")      # 150 words a minute
        self.assertEqual(tone.measure(utterance(sound(2400)), TEN, base)["pace"], "fast")      # 250
        self.assertEqual(tone.measure(utterance(sound(7000)), TEN, base)["pace"], "slow")      # 86
        self.assertEqual(tone.measure(utterance(sound(300)), "And then?", base)["pace"], "even")   # too short to say

    def test_stopping_to_think_is_halting_not_slow(self):
        base = tone.Baseline(-20.0, wpm=150)
        cues = tone.measure(utterance(sound(1300) + room(600) + sound(1300) + room(600) + sound(1400)), TEN, base)
        self.assertTrue(cues["halting"])
        self.assertEqual(cues["pauses"], 2)
        self.assertEqual(cues["pace"], "even")

    def test_the_five_words(self):
        self.assertEqual(to_tone({"loud": "raised", "pace": "fast"}), "shouting")
        self.assertEqual(to_tone({"loud": "level", "pace": "fast"}), "pressing")
        self.assertEqual(to_tone({"loud": "level", "pace": "even", "cut_in": True}), "pressing")
        self.assertEqual(to_tone({"loud": "soft", "pace": "even"}), "quiet")
        self.assertEqual(to_tone({"loud": "level", "pace": "even", "halting": True}), "hesitant")
        self.assertEqual(to_tone({"loud": "level", "pace": "even"}), "calm")
        self.assertEqual(tone.labels({"loud": "raised", "pace": "even", "halting": True, "cut_in": False}), ["raised", "halting"])
        self.assertEqual(tone.labels("shouting"), [])

    def test_sureness_follows_the_sound(self):
        self.assertGreater(sureness(utterance(sound(2000, -20)), 6), 0.9)
        faint = vad.Utterance(db=[-30.0] * 100, voiced=[True] * 100, floor_db=-40.0)        # a voice barely over the room
        self.assertLess(sureness(faint, 6), 0.5)
        broken = vad.Utterance(db=[-3.0] * 100, voiced=[True] * 100, floor_db=-60.0, clipped=40)
        self.assertLess(sureness(broken, 6), 0.7)
        self.assertLess(sureness(utterance(sound(3000, -20)), 1), sureness(utterance(sound(3000, -20)), 6))


class Tidying(unittest.TestCase):
    def test_the_names_of_the_case(self):
        for heard, want in (("Where was Lucy a veil at a quarter to 11?", "Where was Lucia Vale at a quarter to eleven?"),
                            ("Did Renaldi wear Coyo Nero?", "Did Rinaldi wear Cuoio Nero?"),
                            ("Tell me about Niko Sarah.", "Tell me about Nico Serra."),
                            ("How long have you known sin your Ronaldo?", "How long have you known Signor Rinaldi?"),
                            ("who gains if Casavelle changes hands", "who gains if Casa Vale changes hands"),
                            ('What did Artro say about "Lucia Veil"? //', "What did Arturo say about Lucia Vale?"),
                            ("Tell me about Archero Veil", "Tell me about Arturo Vale")):
            self.assertEqual(fix.tidy(heard), want)

    def test_ordinary_words_are_left_alone(self):
        for line in ("The valley was dark.", "Sarah is not a name I know.", "She wore a veil.", "He left at 10:45.", "I have 3 questions."):
            self.assertEqual(fix.tidy(line), line)

    def test_what_a_model_writes_over_a_breath(self):
        for phantom in ("Thank you.", "[BLANK_AUDIO]", "(music)", " you ", "...", ""):
            self.assertEqual(fix.tidy(phantom, 400), "", phantom)
        self.assertEqual(fix.tidy("Thank you.", 1500), "Thank you.")            # really said, at length


class FakeClock:
    def __init__(self):
        self.t = 100.0

    def __call__(self):
        return self.t


class Listening(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.settings = Settings(Path(d.name) / "settings.json")
        self.rec = MockRecogniser()
        self.found = [{"id": 3, "name": "Headset (USB)", "default": True}, {"id": 5, "name": "Webcam", "default": False}]
        self.clock = FakeClock()
        self.mics = []

        def mic(on_frame, device=None):
            self.mics.append(FakeMic(on_frame, device))
            return self.mics[-1]
        self.ear = Ear(self.settings, recogniser=self.rec, mic=mic, devices=lambda: self.found, clock=self.clock, threaded=False)

    def say(self, pcm, game_asks=True):
        for n, f in enumerate(vad.frames(pcm)):
            if game_asks and n % 25 == 0 and self.ear.is_open:      # the game asks twice a second, as its graph does
                self.ear.poll(0, speaking=self.ear.speaking[0], said=self.ear.speaking[2])
            self.ear.on_frame(f)
            self.clock.t += 0.02

    def events(self, **more):
        return self.ear.poll(0, **more)["events"]

    def test_a_question_spoken_freely(self):
        self.rec.lines = ["Where was Lucy a veil at a quarter to 11?"]
        self.assertEqual(self.ear.open()["way"], "open")
        self.assertEqual(self.ear.poll()["state"], "idle")
        self.say(room(500) + sound(2500))
        self.assertEqual(self.ear.poll()["state"], "hearing")
        self.assertGreater(self.ear.poll()["level"], 50)
        self.say(room(1000))
        kinds = [e["type"] for e in self.events()]
        self.assertEqual(kinds, ["hearing", "heard"])
        heard = self.events()[1]
        self.assertEqual(heard["text"], "Where was Lucia Vale at a quarter to eleven?")
        record = self.ear.take(heard["id"])
        self.assertEqual((record["source"], record["partial"], record["interrupted"]), ("voice", False, False))
        self.assertIn(record["tone"], ("calm", "pressing", "shouting", "quiet", "hesitant"))
        self.assertGreater(record["confidence"], 0.8)
        self.assertEqual(suspect_ear.take("nonsense"), None)
        self.assertEqual(self.ear.take(None), None)

    def test_the_words_are_worked_out_during_the_pause_and_not_twice(self):
        self.ear.open()
        self.say(room(300) + sound(1500) + room(1000))
        self.assertEqual(self.rec.calls, 1)
        self.assertEqual([e["type"] for e in self.events()], ["hearing", "heard"])
        self.say(sound(800) + room(450) + sound(800) + room(1000))      # went on after a breath: the early guess is dropped
        self.assertEqual(self.rec.calls, 3)
        self.assertEqual([e["type"] for e in self.events()].count("heard"), 2)

    def test_typing_never_opens_the_microphone(self):
        self.settings.choose("talk_mode", "type")
        self.assertEqual(self.ear.open()["way"], "type")
        self.assertEqual(self.mics, [])
        self.assertEqual(self.ear.poll()["state"], "off")

    def test_no_microphone_means_typing_and_says_why(self):
        self.found = []
        status = self.ear.open()
        self.assertEqual((status["way"], status["chosen"]), ("type", "open"))
        self.assertIn("No microphone", status["problem"])

    def test_no_recogniser_means_typing_and_says_why(self):
        class Missing(MockRecogniser):
            def warm(self):
                raise EarError("The speech recogniser is not installed on this PC.", setup=True)
        ear = Ear(self.settings, recogniser=Missing(), mic=FakeMic, devices=lambda: self.found, threaded=False)
        status = ear.open()
        self.assertEqual(status["way"], "type")
        self.assertEqual(status["problem"], "You can type your questions.")        # plain, and nothing for a developer
        self.assertIn("not installed", ear.detail)

    def test_a_recogniser_that_is_not_there_is_known_at_once_and_nothing_technical_reaches_the_screen(self):
        class Absent(MockRecogniser):
            def present(self):
                return False

            def warm(self):
                raise AssertionError("nothing is loaded when the files are not there")
        ear = Ear(self.settings, recogniser=Absent(), mic=FakeMic, devices=lambda: self.found, threaded=True)
        status = ear.status()                   # the very first answer, as the title screen asks it
        self.assertEqual((status["way"], status["chosen"], status["engine"]), ("type", "open", "missing"))
        self.assertFalse(status["checked"])     # the game opens the headset card on way, not on this
        shown = door._status(ear.status()) + ear.check_start()["message"]
        for word in ("python", "install", "ear_models", "tools.", "recogniser"):
            self.assertNotIn(word, shown)
        self.assertIn("python -m tools.suspect_ear.install", ear.detail)

    def test_the_headset_card_opens_on_the_way_that_will_be_used(self):
        graph = (Path(__file__).resolve().parent.parent / "tools/unreal/ui/graphs/bp_detective_ui.dsl").read_text(encoding="utf-8")
        event = graph[graph.index("(event `OnEarStatus`"):graph.index("(event `OpenMicCheck`")]
        self.assertIn('Array_Get` ef 1) "type"', event)
        self.assertNotIn('Array_Get` ef 2)', event)

    def test_the_chosen_microphone_is_followed_by_name(self):
        self.ear.status()
        self.assertIn("Webcam", self.settings.step("mic", 1))
        self.ear.open()
        self.assertEqual(self.mics[-1].device, 5)
        self.ear.close()
        self.assertTrue(self.mics[-1].closed)
        self.found.insert(1, {"id": 4, "name": "Line in", "default": False})   # something was plugged in
        self.ear.open()
        self.assertEqual(self.mics[-1].device, 5)
        self.found = self.found[:1]                                             # the webcam was unplugged
        self.ear.close()
        self.ear.open()
        self.assertEqual(self.mics[-1].device, None)
        self.assertEqual(self.settings.values["mic"], "default")

    def test_cutting_in_on_a_headset(self):
        self.ear.open()
        self.ear.poll(0, speaking=True, said=41)
        self.say(room(200) + sound(1200) + room(1000))
        events = self.events()
        self.assertEqual(events[0], {"type": "hearing", "cut": True})
        record = self.ear.take(events[1]["id"])
        self.assertTrue(record["interrupted"])
        self.assertEqual(record["heard_chars"], 41)
        self.assertEqual(record["tone"], "pressing")

    def test_on_speakers_the_microphone_is_deaf_while_the_suspect_speaks(self):
        self.settings.choose("listening_on", "speakers")
        self.ear.open()
        for _ in range(20):                                                     # the suspect's own voice, from the speakers
            self.ear.poll(0, speaking=True)
            self.say(sound(200))
        self.assertEqual(self.events(), [])
        self.assertEqual(self.rec.calls, 0)
        self.ear.poll(0, speaking=False)
        self.say(sound(200))                                                    # the room still rings: not yet
        self.assertEqual(self.events(), [])
        for pcm in (room(400), sound(1200), room(1000)):                        # the game goes on asking, ten times a second
            for i in range(0, len(pcm), 3200):
                self.ear.poll(0, speaking=False)
                self.say(pcm[i:i + 3200])
        self.assertEqual([e["type"] for e in self.events()], ["hearing", "heard"])
        self.assertFalse(self.ear.take(self.events()[1]["id"])["interrupted"])

    def test_holding_a_key(self):
        self.settings.choose("talk_mode", "hold")
        self.ear.open()
        self.say(sound(1500) + room(1000))                                      # said without the key: not a question
        self.assertEqual(self.events(), [])
        self.ear.down()
        self.say(room(200) + sound(1500) + room(200))
        self.ear.up()
        self.assertEqual([e["type"] for e in self.events()], ["hearing", "heard"])
        self.assertFalse(self.ear.take(self.events()[1]["id"])["partial"])
        self.ear.down()
        self.say(room(200) + sound(1500))
        self.ear.up()                                                           # let go mid-word
        self.assertTrue(self.ear.take(self.events()[-1]["id"])["partial"])
        self.ear.down()
        self.say(room(700))
        self.ear.up()                                                           # the key, and nothing said
        self.assertEqual(self.rec.calls, 2)
        self.ear.up()

    def test_saying_nothing_after_an_answer_is_told_once(self):
        self.ear.open()
        self.say(room(SILENCE_MS + 2000))
        self.assertEqual(self.events(), [])                                     # before anyone has spoken it means nothing
        self.ear.poll(0, speaking=True)
        self.say(room(1000))
        self.ear.poll(0, speaking=False)
        self.say(room(SILENCE_MS - 1000))
        self.assertEqual(self.events(), [])
        self.say(room(2 * SILENCE_MS))
        events = self.events()
        self.assertEqual([e["type"] for e in events], ["silence"])
        self.assertEqual(self.ear.take(events[0]["id"]), {"source": "voice", "silence_ms": SILENCE_MS})

    def test_tone_can_be_switched_off(self):
        self.settings.choose("tone", "off")
        self.ear.open()
        self.say(room(300) + sound(1500, -8) + room(1000))
        record = self.ear.take(self.events()[1]["id"])
        self.assertEqual(sorted(record), ["confidence", "interrupted", "partial", "source"])

    def test_a_breath_is_not_a_question(self):
        self.rec.lines = ["Thank you.", "[BLANK_AUDIO]"]
        self.ear.open()
        self.say(room(300) + sound(400) + room(1000))
        self.say(room(300) + sound(400) + room(1000))
        self.assertEqual([e["type"] for e in self.events()], ["hearing", "missed", "hearing", "missed"])
        self.assertEqual(len(self.ear.heard), 0)

    def test_a_recogniser_that_fails_never_hangs_the_interview(self):
        def broken(pcm):
            raise RuntimeError("the secret words")
        self.rec.hear = broken
        self.ear.open()
        self.say(room(300) + sound(1500) + room(1000))
        problem = self.events()[-1]
        self.assertEqual(problem["type"], "problem")
        self.assertNotIn("secret", str(problem))
        self.assertEqual(self.ear.poll()["state"], "idle")

    def test_nothing_is_heard_when_no_interview_is_open(self):
        self.ear.open()
        self.ear.close()
        self.say(sound(1500) + room(1000))
        self.assertEqual(self.events(), [])
        self.assertTrue(self.mics[-1].closed)

    def test_a_new_interview_does_not_replay_the_last_one(self):
        self.ear.open()
        self.say(room(300) + sound(600) + room(1000))
        self.assertEqual([e["type"] for e in self.events()], ["hearing", "heard"])
        self.ear.close()
        self.ear.open()
        self.assertEqual(self.events(), [])

    def test_words_worked_out_after_the_interview_ended_are_dropped(self):
        self.ear.open()
        hear = self.rec.hear

        def slow(pcm):
            self.ear.close()                    # the player walked away while the words were being worked out
            self.ear.open()
            return hear(pcm)
        self.rec.hear = slow
        self.say(room(300) + sound(600) + room(1000))
        self.assertNotIn("heard", [e["type"] for e in self.events()])

    def test_the_microphone_is_let_go_when_the_game_stops_asking(self):
        self.ear.open()
        self.say(room(3000))
        self.assertFalse(self.mics[-1].closed)
        self.say(room(7000), game_asks=False)   # the game crashed: nobody polls
        self.assertTrue(self.mics[-1].closed)
        self.assertFalse(self.ear.is_open)
        self.say(sound(1500) + room(1000), game_asks=False)
        self.assertEqual(self.ear.poll(0)["events"], [])

    def test_a_check_begun_again_does_not_get_the_old_verdict(self):
        self.ear.threaded = True                # the judge runs on its own thread, as in the game
        gate, hear = threading.Event(), self.rec.hear

        def slow(pcm):
            gate.wait(5)
            return hear(pcm)
        self.rec.hear = slow
        self.ear.check_start()
        for f in vad.frames(room(1200) + sound(1500) + room(1500)):
            self.ear.on_frame(f)
        self.assertEqual(self.ear.check_status()["phase"], "working")
        self.ear.check_cancel()
        self.ear.check_start()
        gate.set()
        time.sleep(0.2)
        self.assertEqual(self.ear.check_status()["phase"], "quiet")
        self.ear.check_cancel()

    def test_only_the_last_questions_are_kept(self):
        self.ear.open()
        for _ in range(20):
            self.say(room(300) + sound(600) + room(1000))
        self.assertEqual(len(self.ear.heard), 16)

    # ------------------------------------------------------------------ the microphone check
    def check(self, pcm, line=CHECK_LINE):
        self.rec.lines = [line]
        self.assertEqual(self.ear.check_start()["phase"], "quiet")
        self.say(pcm)
        return self.ear.check_status()

    def test_the_check_hears_the_line(self):
        got = self.check(room(1100) + sound(2500, -22) + room(1200))
        self.assertEqual((got["phase"], got["verdict"], got["heard"]), ("done", "good", CHECK_LINE))
        self.assertTrue(self.settings.kept["mic_checked"])
        self.assertAlmostEqual(self.settings.kept["voice_db"], -22, delta=1.5)
        self.assertTrue(self.mics[-1].closed)                                   # no interview: the microphone is shut again
        self.assertTrue(Settings(self.settings.path).kept["mic_checked"])       # and it is remembered

    def test_the_check_says_what_is_wrong(self):
        self.assertEqual(self.check(room(1100) + sound(2500, -48) + room(1200))["verdict"], "quiet")
        self.assertEqual(self.check(room(1100) + sound(2500, -1) + room(1200))["verdict"], "loud")
        self.assertEqual(self.check(room(1100, -36) + sound(2500, -18) + room(1200, -36))["verdict"], "noisy")
        self.assertEqual(self.check(room(1100) + sound(2500, -22) + room(1200), "Could even wine have a few")["verdict"], "unclear")
        self.assertEqual(self.check(room(14000))["verdict"], "silent")
        self.assertIn("faintly", self.ear.check_status()["message"] + self.check(room(1100) + sound(2500, -48) + room(1200))["message"])

    def test_the_check_without_a_microphone(self):
        self.found = []
        got = self.ear.check_start()
        self.assertEqual((got["phase"], got["verdict"]), ("done", "nomic"))
        self.assertNotIn("mic_checked", self.settings.kept)

    def test_a_microphone_that_gives_no_sound(self):
        self.ear.check_start()
        self.clock.t += 3
        self.assertEqual(self.ear.check_status()["verdict"], "silent")

    def test_the_check_leaves_an_open_interview_open(self):
        self.ear.open()
        self.check(room(1100) + sound(2500, -22) + room(1200))
        self.assertFalse(self.mics[-1].closed)
        self.say(room(300) + sound(1500) + room(1000))
        self.assertEqual(self.events()[-1]["type"], "heard")

    # ------------------------------------------------------------------ the lines the game reads
    def test_the_lines(self):
        self.assertEqual(door.door(self.ear, "/bp/listen", {}, "GET"),
                         "ear<t>open<t>open<t>ready<t>Headset (USB)<t>0<t>headset<t>Space Bar<t><t>1")
        self.assertTrue(door.door(self.ear, "/bp/listen/open", {}, "POST").startswith("ear<t>open"))
        self.assertEqual(door.door(self.ear, "/bp/listen/open", {}, "GET"), "use POST")
        self.rec.lines = ["Whose <t>lighter<br> is this?"]
        self.say(room(300) + sound(1500) + room(1000))
        rows = door.door(self.ear, "/bp/listen/poll", {"from": "0", "speaking": "0"}, "GET").split("<br>")
        self.assertEqual(rows[0].split("<t>")[:3], ["next", "2", "idle"])
        self.assertEqual(rows[1], "hearing<t>0")
        kind, hid, text, how = rows[2].split("<t>")
        self.assertEqual((kind, text), ("heard", "Whose lighter is this?"))    # no separators from inside the words
        self.assertEqual(suspect_ear.take(hid), None)                           # this ear is not the server's
        self.assertEqual(self.ear.take(hid)["tone"], how)
        self.assertEqual(door.door(self.ear, "/bp/listen/poll", {"from": "2"}, "GET").split("<br>"),
                         ["next<t>2<t>idle<t>0<t>Listening. Speak when you are ready, or click the line above to type."])
        self.assertEqual(door.door(self.ear, "/bp/listen/close", {}, "POST"), "ok")
        self.assertEqual(door.door(self.ear, "/bp/listen/check", {}, "GET").split("<t>")[:2], ["check", "none"])
        self.assertEqual(door.door(self.ear, "/bp/listen/setup", {"how": "speakers"}, "POST").split("<t>")[1:3], ["hold", "hold"])
        self.assertEqual(self.settings.values["listening_on"], "speakers")
        self.ear.open()
        self.assertIn("Hold Space Bar and speak", door.door(self.ear, "/bp/listen/poll", {}, "GET"))
        self.assertEqual(door.door(self.ear, "/bp/listen/setup", {"how": "type"}, "POST").split("<t>")[1], "type")
        self.assertEqual(door.door(self.ear, "/bp/listen/setup", {"how": "headset"}, "POST").split("<t>")[1], "open")
        self.assertEqual(door.door(self.ear, "/bp/listen/setup", {"how": "shout"}, "POST"), "error<t>No such way of listening.")
        self.assertEqual(door.door(self.ear, "/bp/listen/check", {}, "POST").split("<t>")[4], "Quiet for a moment. Listening to the room.")


class Routes(unittest.TestCase):
    def test_through_the_server(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        server.SETTINGS = Settings(Path(d.name) / "settings.json")
        self.addCleanup(setattr, server, "SETTINGS", None)
        rec = MockRecogniser(["I think you are lying to me."])
        ear = suspect_ear.EAR = Ear(server.SETTINGS, recogniser=rec, mic=FakeMic, threaded=False,
                                    devices=lambda: [{"id": 1, "name": "Headset", "default": True}])
        self.addCleanup(setattr, suspect_ear, "EAR", None)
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

        for route in ("open", "close", "down", "up", "check", "check/cancel"):
            self.assertEqual(call("/bp/listen/" + route, b"", {"Origin": "http://example.com"})[0], 403, route)    # never from a web page
        for route in ("open", "close", "down", "up"):
            self.assertEqual(call("/bp/listen/" + route)[0], 405, route)        # the microphone opens on POST only
        self.assertFalse(ear.is_open)
        self.assertEqual(call("/bp/listen", headers={"Origin": "http://example.com"})[0], 403)
        self.assertEqual(call("/bp/listen")[1].split("<t>")[1], "open")
        self.assertEqual(call("/bp/settings/set?key=talk_mode&value=hold", b"")[1].split("<br>")[0], "set<t>talk_mode<t>Hold a key to speak<t>1<t>1")
        self.assertIn("Hold Space Bar and speak", call("/bp/settings")[1])
        self.assertEqual(call("/bp/settings/set?key=talk_mode&value=sing", b"")[1], "error<t>No such choice.")
        self.assertEqual(call("/bp/settings/set?key=resolution&value=1280x720", b"")[1], "error<t>No such setting.")
        self.assertEqual(call("/bp/settings/set?key=talk_mode&value=open")[0], 405)
        self.assertEqual(call("/bp/listen/open", b"")[1].split("<t>")[1], "hold")
        self.assertEqual(call("/bp/listen/down", b"")[1], "ok")
        for f in vad.frames(room(200) + sound(1500) + room(200)):
            ear.on_frame(f)
        self.assertEqual(call("/bp/listen/up", b"")[1], "ok")
        rows = call("/bp/listen/poll?from=0&speaking=false")[1].split("<br>")
        self.assertEqual(rows[-1].split("<t>")[2], "I think you are lying to me.")
        self.assertEqual(suspect_ear.take(rows[-1].split("<t>")[1])["source"], "voice")
        self.assertEqual(call("/bp/listen/poll?from=many")[0], 400)
        self.assertEqual(call("/bp/listen/sing", b"")[1], "error<t>No such listening route.")


if __name__ == "__main__":
    unittest.main()
