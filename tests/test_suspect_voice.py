"""Tests for the suspects' voice and face (tools/suspect_voice): text handling, the
casting table, lip sync curves, the procedural face, the turn pipeline and the
local server. Everything runs on stand-ins: no voice model, no key, no Unreal.

    python -m unittest tests.test_suspect_voice -v

The on-device voice itself is tested only when it is installed and its model
files are in NOCTURNE_VOICE_DIR; otherwise those tests are skipped.
"""
import base64
import json
import os
import tempfile
import threading
import time
import unittest
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer

from tools.suspect_brain import Engine, case_data as case, voice as bible
from tools.suspect_brain import server as brain_server
from tools.suspect_brain.guard import sentences
from tools.suspect_brain.providers import make
from tools.suspect_voice import VoicePipeline, bench, body, casting, face, text as words, tts, visemes
from tools.suspect_voice import server as voice_server
from tools.suspect_voice.pipeline import AudioStore
from tools.suspect_voice.tts.base import Clip, VoiceError
from tools.suspect_voice.tts.gemini import GeminiVoice
from tools.suspect_voice.tts.kokoro import ACCENT, MODEL, default_dir

try:
    import kokoro_onnx  # noqa: F401
    HAVE_KOKORO = os.path.exists(os.path.join(default_dir(), MODEL))
except ImportError:
    HAVE_KOKORO = False


def pipeline(provider="mock", voice=None, **kw):
    return VoicePipeline(Engine(make(provider)), voice or tts.make("mock"), **kw)


class Text(unittest.TestCase):
    def test_tags_and_dashes_never_reach_the_voice(self):
        self.assertEqual(words.spoken("No — never. [emotion:cold] [gesture:still]"), "No, never.")

    def test_clock_times_are_said_the_suspects_way(self):
        self.assertEqual(words.spoken("At 22:45 the lights went."), "At a quarter to eleven the lights went.")
        self.assertEqual(words.spoken("22:50"), "ten to eleven")
        self.assertEqual(words.spoken("23:10"), "ten past eleven")
        self.assertEqual(words.spoken("06:00"), "six o'clock")

    def test_italian_is_found_and_english_left_alone(self):
        got = words.spans("Maronna mia, who counts? Ask Enzo, Ispettore.")
        self.assertEqual([l for l, _ in got], ["it", "en", "it", "en", "it", "en"])
        self.assertEqual("".join(s for _, s in got), "Maronna mia, who counts? Ask Enzo, Ispettore.")
        self.assertEqual(words.spans("The car is basically fine."), [("en", "The car is basically fine.")])    # not "cara", not "basta"

    def test_every_italian_word_of_the_voice_bibles_is_listed(self):
        for v in bible.VOICES.values():
            for word in ("caro", "Maronna mia", "pazienza", "Ispettore"):
                self.assertTrue(any(lang == "it" for lang, _ in words.spans(word)), word)

    def test_only_the_opening_sentence_is_cut(self):
        line = "Arturo retired to prepare to die, as he does every year."
        self.assertEqual(words.chunks(line, first=True), ["Arturo retired to prepare to die,", "as he does every year."])
        self.assertEqual(words.chunks(line, first=False), [line])
        self.assertEqual(words.chunks("Yes, I did.", first=True), ["Yes, I did."])          # one word is not a breath

    def test_the_early_guess_always_matches_the_real_cut(self):
        """Whatever `opening` says while the model is writing must be exactly the first
        piece that is later asked for, or the early audio is wasted."""
        for phrase_cut in (False, True):
            words.PHRASE_CUT = phrase_cut
            try:
                for suspect, v in bible.VOICES.items():
                    lines = [ex["a"] for ex in v["examples"]] + v["denials"] + case.SUSPECTS[suspect]["deflections"]
                    for reply in lines:
                        first = sentences(words.spoken(reply))[0]
                        want = words.chunks(first, first=True)[0]
                        guesses = {words.opening(reply[:n]) for n in range(1, len(reply) + 1)} - {None}
                        self.assertEqual(guesses, {want}, (phrase_cut, reply))
            finally:
                words.PHRASE_CUT = False

    def test_a_long_opening_with_no_comma_can_be_cut_at_a_joining_word(self):
        line = "My oldest friend and my worst habit."
        self.assertEqual(words.chunks(line, first=True), [line])                # off by default: unheard
        words.PHRASE_CUT = True
        try:
            self.assertEqual(words.chunks(line, first=True), ["My oldest friend", "and my worst habit."])
            self.assertEqual(words.chunks("I ran to the door.", first=True), ["I ran to the door."])
        finally:
            words.PHRASE_CUT = False

    def test_a_long_piece_can_take_one_more_breath(self):
        self.assertEqual(words.breaths("as he does every year, and one does not disturb an artist."),
                         ["as he does every year,", "and one does not disturb an artist."])
        self.assertEqual(words.breaths("No, never."), ["No, never."])

    def test_no_early_guess_from_a_tag(self):
        self.assertIsNone(words.opening("[emotion:cold] Yes. "))
        self.assertIsNone(words.opening("Yes, I "))

    def test_rough_sounds_cover_a_line(self):
        got = words.rough_phones("Maronna mia, the night.")
        self.assertIn(("_", 0.16), got)
        self.assertTrue(all(d > 0 for _, d in got))
        self.assertEqual(got[0][0], "P")


class Casting(unittest.TestCase):
    def test_every_suspect_and_register_is_cast(self):
        self.assertEqual(set(casting.CASTING), set(case.SUSPECTS))
        for suspect in case.SUSPECTS:
            for register in bible.STATES:
                s = casting.settings(suspect, register)
                self.assertTrue(casting.SPEED_LIMITS[0] <= s["speed"] <= casting.SPEED_LIMITS[1], (suspect, register))
                self.assertTrue(0.5 <= s["gain"] <= 1.2 and 0.5 <= s["mouth"] <= 1.3)
                self.assertTrue(s["gemini"]["voice"] and s["style"])

    def test_pace_comes_from_the_voice_bible(self):
        self.assertEqual(casting.wpm("lucia", "calm"), 135)         # "130 to 140 words a minute"
        self.assertEqual(casting.wpm("lucia", "caught"), 110)
        self.assertEqual(casting.wpm("nico", "evasive"), 190)
        self.assertEqual(casting.wpm("enzo", "evasive"), casting.wpm("enzo", "calm"))   # "the same pace exactly"
        for suspect in case.SUSPECTS:
            self.assertLess(casting.wpm(suspect, "cracking"), casting.wpm(suspect, "calm"))

    def test_blends_and_accent_rules_are_real(self):
        for c in casting.CASTING.values():
            self.assertAlmostEqual(sum(c["kokoro"]["blend"].values()), 1.0)
            self.assertTrue(set(c["kokoro"]["accent"]) <= set(ACCENT))
            self.assertIn(c["kokoro"]["english"], ("en-gb", "en-us"))

    def test_arturo_is_cast_for_the_toast_and_nothing_else(self):
        """D40: heard once, over black. A voice, no face, no place among the suspects."""
        import tempfile
        from types import SimpleNamespace
        from tools import story
        from tools.suspect_voice import audition, tts
        self.assertEqual(set(casting.HEARD), {"arturo"})
        self.assertNotIn("arturo", casting.CASTING)
        self.assertNotIn("arturo", case.SUSPECTS)
        s = casting.settings("arturo", "calm")
        self.assertTrue(casting.SPEED_LIMITS[0] <= s["speed"] <= casting.SPEED_LIMITS[1])
        self.assertAlmostEqual(sum(s["kokoro"]["blend"].values()), 1.0)
        self.assertTrue(set(s["kokoro"]["accent"]) <= set(ACCENT))
        self.assertIsNone(s["face"])
        self.assertLess(s["wpm"], min(casting.wpm(x, "calm") for x in case.SUSPECTS), "the slowest voice in the house")
        self.assertFalse(set(s["kokoro"]["blend"]) == set(casting.CASTING["enzo"]["kokoro"]["blend"]), "not Enzo's voice")
        self.assertNotEqual(s["gemini"]["voice"], casting.CASTING["enzo"]["gemini"]["voice"])
        lines = audition.toast_lines()
        self.assertEqual([b for b, _ in lines], ["OPEN_030", "OPEN_050", "OPEN_060"])
        spoken = [b["id"] for sc in story.load("scenes")["scenes"] for b in sc["beats"] if b.get("speaker") == "arturo"]
        self.assertEqual(spoken, [b for b, _ in lines], "the toast is everything he says")
        with tempfile.TemporaryDirectory() as out:
            files = audition.toast(SimpleNamespace(out=out, model_dir=None), voice=tts.make("mock"))
            self.assertEqual(files, ["arturo-OPEN_030.wav", "arturo-OPEN_050.wav", "arturo-OPEN_060.wav"])
            for f in files:
                with open(os.path.join(out, f), "rb") as fh:
                    self.assertEqual(fh.read(4), b"RIFF")

    def test_nico_leaks_most_and_enzo_least(self):
        leak = {s: c["face"]["leak"] for s, c in casting.CASTING.items()}
        self.assertTrue(leak["nico"] > leak["lucia"] > leak["enzo"] > 0)


class LipSync(unittest.TestCase):
    MAMA = [("m", 0.10, 0.18), ("ˈ", 0.18, 0.20), ("a", 0.20, 0.40), ("m", 0.40, 0.48), ("a", 0.48, 0.70)]

    def value(self, track, seconds, curve):
        return track.at(seconds)[curve]

    def test_letters_round_trip(self):
        t = visemes.track(visemes.keys_from_ipa(self.MAMA), 0.8)
        back = visemes.decode(t.encode(), visemes.MOUTH)
        self.assertEqual(len(back.frames), len(t.frames))
        for a, b in zip(t.frames, back.frames):
            for x, y in zip(a, b):
                self.assertLess(abs(x - y), 0.5 / visemes.LEVELS + 1e-9)
        self.assertTrue(set(t.encode()) <= set("ABCDEFGHIJKLMNOPQRSTUVWXY"))

    def test_lips_shut_on_m_and_open_on_a(self):
        t = visemes.track(visemes.keys_from_ipa(self.MAMA), 0.8)
        lead = visemes.LEAD
        self.assertLess(self.value(t, 0.14 - lead, "jawOpen"), 0.06)
        self.assertGreater(self.value(t, 0.14 - lead, "mouthPress"), 0.4)
        self.assertGreater(self.value(t, 0.30 - lead, "jawOpen"), 0.35)
        self.assertLess(self.value(t, 0.44 - lead, "jawOpen"), 0.06)          # the second m, between two open vowels
        self.assertGreater(self.value(t, 0.60 - lead, "jawOpen"), 0.25)

    def test_a_shut_shorter_than_a_frame_is_still_seen(self):
        keys = visemes.keys_from_ipa([("a", 0.0, 0.2), ("p", 0.2, 0.215), ("a", 0.215, 0.4)])
        t = visemes.track(keys, 0.4)
        self.assertTrue(any(f[t.channels.index("jawOpen")] < 0.06 and f[t.channels.index("mouthPress")] > 0.4
                            for f in t.frames[2:10]))

    def test_track_covers_the_clip_and_ends_at_rest(self):
        t = visemes.track(visemes.keys_from_ipa(self.MAMA), 0.8)
        self.assertGreaterEqual(t.seconds, 0.8)
        self.assertLessEqual(t.seconds, 0.8 + visemes.TAIL + 2 / visemes.FPS)
        self.assertEqual(t.frames[-1], [0.0] * len(visemes.MOUTH))

    def test_stress_and_length_marks_give_their_time_to_a_sound(self):
        keys = visemes.keys_from_ipa([("ˈ", 0.0, 0.05), ("i", 0.05, 0.10), ("ː", 0.10, 0.15)])
        self.assertEqual(len(keys), 1)
        self.assertEqual((keys[0].start, keys[0].end, keys[0].shape), (0.0, 0.15, "IH"))
        self.assertGreater(keys[0].weight, 1.0)

    def test_a_whisper_opens_less_than_a_shout(self):
        keys = visemes.keys_from_ipa(self.MAMA)
        small, large = visemes.track(keys, 0.8, mouth=0.65), visemes.track(keys, 0.8, mouth=1.2)
        self.assertLess(self.value(small, 0.26, "jawOpen"), self.value(large, 0.26, "jawOpen"))
        self.assertAlmostEqual(self.value(small, 0.10, "mouthPress"), self.value(large, 0.10, "mouthPress"))

    def test_every_sound_the_voice_model_makes_has_a_shape(self):
        vocab = "abcdefhijklmnopqrstuvwxyzɑɐɒæβɔɕçɖðʤəɚɛɜɟɡɥɨɪʝɯɰŋɳɲɴøɸθœɹɾɻʁɽʂʃʈʧʊʋʌɣɤχʎʒʔᵻᵊʣʦʨʥꭧAIOQWY"
        missing = [c for c in vocab if c not in visemes.IPA and c not in visemes.GLIDES]
        self.assertEqual(missing, ["ɤ"] if "ɤ" in missing else [])

    def test_rough_timing_fills_the_voiced_part_of_the_clip(self):
        phones = words.rough_phones("Good evening, Detective.")
        keys = visemes.keys_from_rough(phones, 2.0, lead_in=0.2, lead_out=0.3)
        self.assertAlmostEqual(keys[0].start, 0.2, places=2)
        self.assertLessEqual(keys[-1].end, 1.7 + 1e-6)

    def test_silence_at_the_edges_is_measured(self):
        clip = tts.make("mock").say("Good evening.", "lucia")
        quiet = bytes(2 * 1600)                                 # a tenth of a second
        own_in, own_out = visemes.silence_edges(clip.pcm, clip.rate)
        lead_in, lead_out = visemes.silence_edges(quiet + clip.pcm + quiet + quiet, clip.rate)
        self.assertAlmostEqual(lead_in - own_in, 0.1, delta=0.02)
        self.assertAlmostEqual(lead_out - own_out, 0.2, delta=0.02)
        self.assertEqual(visemes.silence_edges(quiet, clip.rate), (0.0, 0.0))


class TheFace(unittest.TestCase):
    def col(self, track, curve):
        i = track.channels.index(curve)
        return [f[i] for f in track.frames]

    def test_every_emotion_and_gesture_has_a_face(self):
        self.assertEqual(set(bible.EMOTIONS), set(face.EMOTION))
        for suspect in case.SUSPECTS:
            for gesture in bible.gestures(suspect):
                self.assertTrue(gesture in face.GESTURE or gesture in face.BODY_ONLY, (suspect, gesture))
        for name, moves in face.GESTURE.items():
            for curve, *_ in moves:
                self.assertTrue(curve == "HOLD" or curve in face.FACE, (name, curve))

    def test_same_seed_same_face_and_it_never_loops(self):
        a, b = face.Face("lucia", seed=3), face.Face("lucia", seed=3)
        first = a.chunk(4).encode()
        self.assertEqual(first, b.chunk(4).encode())
        self.assertNotEqual(first, a.chunk(4).encode())
        self.assertNotEqual(face.Face("lucia", seed=4).chunk(4).encode(), first)

    def test_values_stay_in_range_and_rest_is_centred(self):
        f = face.Face("nico")
        for emotion in face.EMOTION:
            f.react(emotion=emotion, gesture="look_floor", flinch=1.0)
            t = f.chunk(1.5)
            self.assertTrue(all(0.0 <= v <= 1.0 for frame in t.frames for v in frame), emotion)
        calm = face.Face("enzo").chunk(20)
        for curve in ("headYaw", "headRoll"):
            self.assertAlmostEqual(sum(self.col(calm, curve)) / len(calm.frames), 0.5, delta=0.05)

    def test_people_blink(self):
        t = face.Face("lucia").chunk(30)
        blinks = sum(1 for a, b in zip(self.col(t, "eyeBlink"), self.col(t, "eyeBlink")[1:]) if a < 0.5 <= b)
        self.assertTrue(3 <= blinks <= 20, blinks)

    def test_the_flinch_is_fast_and_sized_to_the_suspect(self):
        peak = {}
        for suspect in case.SUSPECTS:
            f = face.Face(suspect)
            f.chunk(1)
            before = max(self.col(f.chunk(0.5), "eyeWide"))
            f.react(register="caught", emotion="calm", flinch=1.0)
            peak[suspect] = max(self.col(f.chunk(0.2), "eyeWide")) - before
            f.chunk(1.0)
            self.assertLess(max(self.col(f.chunk(0.5), "eyeWide")), 0.2)       # and it is over
        self.assertGreater(peak["nico"], 0.5)
        self.assertTrue(peak["nico"] > peak["lucia"] > peak["enzo"] > 0.08, peak)

    def test_a_glance_goes_to_the_right_side_and_comes_back(self):
        for suspect, side in (("lucia", 1), ("enzo", -1)):
            f = face.Face(suspect)
            f.react(gesture="glance_terrace")
            yaw = [face.degrees("gazeYaw", v) for v in self.col(f.chunk(0.5), "gazeYaw")]
            self.assertGreater(max(y * side for y in yaw), 18)
        self.assertEqual(face.CASTING["lucia"]["face"]["terrace_yaw"], -face.CASTING["lucia"]["face"]["door_yaw"])

    def test_a_stare_holds(self):
        f = face.Face("lucia", seed=1)
        f.react(emotion="defensive", gesture="level_stare")                  # an emotion whose eyes wander
        yaw = [abs(face.degrees("gazeYaw", v)) for v in self.col(f.chunk(2.4), "gazeYaw")]
        self.assertLess(max(yaw), 3.0)

    def test_what_the_beat_says_decides_the_flinch(self):
        self.assertEqual(face.flinch_for({"beat": "crack", "register": "cracking"}), 1.0)
        self.assertEqual(face.flinch_for({"beat": "evidence", "register": "caught"}), 0.8)
        self.assertEqual(face.flinch_for({"beat": "talk", "register": "evasive", "tell": True}), 0.45)
        self.assertEqual(face.flinch_for({"beat": "talk", "register": "calm", "tell": False}), 0.0)


class BrokenVoice:
    name = "broken"

    def __init__(self, setup=False):
        self.setup, self.calls = setup, 0

    def warm(self):
        pass

    def say(self, text, suspect, register="calm"):
        self.calls += 1
        raise VoiceError("no voice today", setup=self.setup)


class CountingVoice:
    name, local = "counting", True

    def __init__(self):
        self.inner, self.said = tts.make("mock"), []

    def warm(self):
        pass

    def say(self, text, suspect, register="calm"):
        self.said.append(text)
        return self.inner.say(text, suspect, register)


class Turns(unittest.TestCase):
    def test_order_and_shape_of_a_turn(self):
        events = list(pipeline().turn("lucia", "Where were you when the lights went out?"))
        kinds = [e["type"] for e in events]
        self.assertEqual(kinds[0], "beat")
        self.assertEqual(kinds[-1], "done")
        self.assertLess(kinds.index("say"), kinds.index("tags"))
        beat, done = events[0], events[-1]
        self.assertTrue(beat["face"]["flush"] and beat["face"]["curves"])
        self.assertEqual(len(beat["face"]["curves"]), len(face.FACE) * round(beat["face"]["ms"] / 1000 * beat["face"]["fps"]))
        says = [e for e in events if e["type"] == "say"]
        self.assertEqual([e["seq"] for e in says], list(range(len(says))))
        self.assertEqual(says[0]["not_before_ms"], beat["pause_ms"])
        self.assertEqual(says[0]["gap_ms"], 0)
        self.assertTrue(all(e["audio"] and e["mouth"] and e["ms"] > 0 for e in says))
        self.assertEqual(len(says[0]["mouth"]) % len(visemes.MOUTH), 0)
        self.assertEqual(" ".join(e["text"] for e in says), done["spoken"])
        self.assertEqual(done["clips"], len(says))
        self.assertEqual(done["turn"], beat["turn"])
        self.assertGreaterEqual(done["first_audible_ms"], beat["pause_ms"])

    def test_the_notebook_still_fills_itself(self):
        events = list(pipeline().turn("lucia", "Where were you when the lights went out?"))
        self.assertIn("B_LUCIA", [e["id"] for e in events if e["type"] == "notebook"])

    def test_clips_never_overlap_in_the_schedule(self):
        says = [e for e in pipeline().turn("nico", "Tell me about your evening. Where were you?") if e["type"] == "say"]
        for a, b in zip(says, says[1:]):
            self.assertGreaterEqual(b["at_ms"], a["at_ms"] + a["ms"] + b["gap_ms"] - 1)

    def test_a_crack_gets_the_full_flinch_and_the_written_pause(self):
        p = pipeline()
        p.engine.grant("T1")
        events = list(p.turn("lucia", "Nico saw you leave the study.", present=["T1"]))
        beat = events[0]
        self.assertEqual((beat["beat"], beat["layer"]), ("crack", "L1"))
        self.assertEqual(face.flinch_for(beat), 1.0)
        first = next(e for e in events if e["type"] == "say")
        self.assertEqual(first["not_before_ms"], 1800)
        self.assertGreaterEqual(first["at_ms"], 1800)

    def test_the_opening_is_made_early_and_only_once(self):
        voice = CountingVoice()
        p = pipeline(voice=voice)
        self.assertFalse(p.early)                               # off unless asked for
        p.early = True
        events = list(p.turn("lucia", "Where were you when the lights went out?"))
        self.assertTrue(events[-1]["early"])
        self.assertEqual(len(voice.said), len(set(voice.said)))
        self.assertEqual(voice.said, [e["text"] for e in events if e["type"] == "say"])

    def test_early_audio_is_dropped_when_the_guard_changes_the_line(self):
        voice = CountingVoice()
        p = VoicePipeline(Engine(make("leaky")), voice)
        p.early = True
        events = list(p.turn("enzo", "You killed him. Admit it."))
        says = [e["text"] for e in events if e["type"] == "say"]
        self.assertTrue(events[-1]["guarded"])
        self.assertNotIn("killed him", " ".join(says))
        for text in says:                                       # everything heard was made for a checked line
            self.assertIn(text, voice.said)

    def test_a_broken_voice_never_stops_the_interview(self):
        voice = BrokenVoice()
        events = list(VoicePipeline(Engine(make("mock")), voice).turn("lucia", "Where were you when the lights went out?"))
        says = [e for e in events if e["type"] == "say"]
        self.assertTrue(says and all(e["audio"] is None and e["ms"] > 400 and e["voice_error"] for e in says))
        self.assertEqual(events[-1]["type"], "done")
        self.assertEqual(events[-1]["voice_errors"], len(says))
        self.assertIn("B_LUCIA", [e["id"] for e in events if e["type"] == "notebook"])

    def test_a_voice_that_needs_setting_up_is_not_asked_again(self):
        voice = BrokenVoice(setup=True)
        p = VoicePipeline(Engine(make("mock")), voice)
        events = list(p.turn("lucia", "Where were you when the lights went out?"))
        self.assertEqual(voice.calls, 1)
        self.assertEqual(events[-1]["voice_down"], "no voice today")

    def test_a_written_line_can_be_spoken_without_the_model(self):
        got = pipeline().speak("enzo", "Good evening, my dear Detective. Do sit down.")
        self.assertEqual([e["text"] for e in got], ["Good evening, my dear Detective.", "Do sit down."])
        self.assertTrue(all(e["audio"] for e in got))

    def test_a_fault_in_the_voice_thread_ends_the_turn(self):
        p = pipeline()
        p._face = None                                          # break it on the first event
        events = list(p.turn("lucia", "Good evening."))
        self.assertEqual(events[-1]["type"], "done")
        self.assertIn("voice pipeline", events[-1]["fault"])
        says = [e for e in events if e["type"] == "say"]        # the words still arrive, as subtitles
        self.assertTrue(says and all(e["audio"] is None and e["voice_error"] for e in says))
        self.assertTrue(events[-1]["spoken"])

    def test_a_turn_can_be_given_its_id(self):
        events = list(pipeline().turn("lucia", "Good evening.", turn_id="abcd1234"))
        self.assertEqual({e["turn"] for e in events if "turn" in e}, {"abcd1234"})
        self.assertTrue(all(e["audio"].startswith("abcd1234-") for e in events if e["type"] == "say"))

    def test_no_early_start_with_a_voice_that_is_not_on_this_pc(self):
        voice = CountingVoice()
        voice.local = False                                     # words would leave the PC before the guard saw them
        p = pipeline(voice=voice)
        p.early = True
        events = list(p.turn("lucia", "Where were you when the lights went out?"))
        self.assertFalse(events[-1]["early"])
        self.assertEqual(voice.said, [e["text"] for e in events if e["type"] == "say"])

    def test_an_early_clip_that_never_comes_is_made_afresh(self):
        from tools.suspect_voice import pipeline as pl
        release, inner = threading.Event(), tts.make("mock")

        class Stuck:
            name, local, calls = "stuck", True, 0

            def warm(self):
                pass

            def say(self, text, suspect, register="calm"):
                Stuck.calls += 1
                if Stuck.calls == 1:
                    release.wait(5)                             # the early one hangs
                return inner.say(text, suspect, register)

        p, old = pipeline(voice=Stuck()), pl.EARLY_WAIT
        p.early, pl.EARLY_WAIT = True, 0.2
        try:
            events = list(p.turn("lucia", "Where were you when the lights went out?"))
        finally:
            pl.EARLY_WAIT = old
            release.set()
        self.assertFalse(events[-1]["early"])
        self.assertTrue(all(e["audio"] for e in events if e["type"] == "say"))

    def test_the_engine_is_left_as_it_was(self):
        p = pipeline()
        list(p.turn("lucia", "Good evening."))
        self.assertEqual(p.engine.provider.watchers, {})
        again = VoicePipeline(p.engine, tts.make("mock"))
        self.assertIs(again.engine.provider, p.engine.provider)             # not wrapped twice


class Store(unittest.TestCase):
    def test_files_are_written_whole_and_old_ones_go(self):
        with tempfile.TemporaryDirectory() as d:
            open(os.path.join(d, "stale.wav"), "wb").close()
            store = AudioStore(d, keep=2)
            self.assertEqual(os.listdir(d), [])
            store.put("kept", b"RIFF")
            AudioStore(d)                                       # a second game must not empty the first one's clips
            self.assertEqual(os.listdir(d), ["kept.wav"])
            store = AudioStore(d, keep=2)
            for i in range(3):
                path = store.put(f"c{i}", b"RIFF" + bytes([i]))
            self.assertEqual(sorted(os.listdir(d)), ["c1.wav", "c2.wav", "kept.wav"])
            with open(path, "rb") as f:
                self.assertEqual(f.read(), b"RIFF\x02")
            self.assertIsNone(store.get("c0"))
            self.assertEqual(store.get("c2"), b"RIFF\x02")

    def test_a_folder_that_cannot_be_written_still_leaves_the_clip_in_memory(self):
        with tempfile.TemporaryDirectory() as d:
            store = AudioStore(os.path.join(d, "clips"))
        self.assertIsNone(store.put("gone", b"RIFF"))           # the folder has been removed
        self.assertEqual(store.get("gone"), b"RIFF")


class Reading(unittest.TestCase):
    """What the game does with the letters (tools/suspect_voice/player.py is the reference)."""

    def test_past_the_end_the_last_frame_is_held(self):
        from tools.suspect_voice.player import sample
        track = face.Face("lucia").chunk(1.0)
        curves, n = track.encode(), len(face.FACE)
        last = sample(curves, n, track.fps, 1.0 - 1 / track.fps)
        self.assertEqual(sample(curves, n, track.fps, 5.0), last)
        self.assertEqual(sample(curves, n, track.fps, -1.0), sample(curves, n, track.fps, 0.0))
        yaw = face.FACE.index("gazeYaw")
        self.assertAlmostEqual(sample(curves, n, track.fps, 5.0)[yaw], 0.5, delta=0.35)     # never hard to one side
        self.assertEqual(sample("", n, 30, 0.0), [])

    def test_the_face_is_topped_up_before_it_runs_out(self):
        from tools.suspect_voice.player import Reader
        f, now, asked = face.Face("enzo"), [0.0], []

        def fetch(ms):
            asked.append(ms)
            return {"curves": f.chunk(ms / 1000).encode()}

        reader = Reader(fetch, len(face.FACE), 30, clock=lambda: now[0])
        for step in range(200):                                 # ten seconds at 20 frames a second
            now[0] = step * 0.05
            values = reader.values()
            self.assertEqual(len(values), len(face.FACE))
            self.assertTrue(all(0.0 <= v <= 1.0 for v in values))
        self.assertTrue(5 <= len(asked) <= 8, asked)            # about one two-second chunk every two seconds
        reader.replace({"curves": "M" * len(face.FACE) * 30})   # a beat: its face starts now
        self.assertEqual(reader.values(), [0.5] * len(face.FACE))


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

    def call(self, path, body=None, headers=None, raw=False):
        req = urllib.request.Request(self.base + path, data=None if body is None else json.dumps(body).encode(),
                                     headers=headers or {})
        try:
            with urllib.request.urlopen(req, timeout=10) as r:
                data = r.read()
                return r.status, data if raw else json.loads(data)
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read())

    def collect(self, game, suspect, text):
        code, got = self.call("/talk", {"game": game, "suspect": suspect, "text": text})
        self.assertEqual(code, 200)
        events, n = list(got["events"]), got["next"]
        for _ in range(200):
            if got["done"]:
                break
            code, got = self.call(f"/talk/poll?turn={got['turn']}&since={n}&wait=200")
            events += got["events"]
            n = got["next"]
        return events

    def test_a_turn_by_asking_what_is_new(self):
        events = self.collect("a", "lucia", "Where were you when the lights went out?")
        self.assertEqual(events[0]["type"], "beat")
        self.assertEqual(events[-1]["type"], "done")
        self.assertNotIn("raw", events[-1])
        say = next(e for e in events if e["type"] == "say")
        code, wav = self.call(say["url"], raw=True)
        self.assertEqual((code, wav[:4]), (200, b"RIFF"))

    def test_a_spoken_turn_holds_the_night_so_a_look_waits_for_it(self):
        import time
        brain_server.GAMES["held"] = Engine(make("mock", first_token_delay=0.8))
        t0 = time.monotonic()
        code, first = self.call("/talk", {"game": "held", "suspect": "nico", "text": "Good evening.", "present": [7, "nope"]})
        self.assertEqual(code, 200)
        time.sleep(0.1)
        code, _ = self.call("/state?game=held")                                   # a read does not wait
        self.assertEqual(code, 200)
        self.assertLess(time.monotonic() - t0, 0.7)
        req = urllib.request.Request(self.base + "/bp/observe?game=held&item=C01", data=b"")
        with urllib.request.urlopen(req, timeout=10) as r:                         # a change waits for the turn
            self.assertEqual(r.status, 200)
        self.assertGreaterEqual(time.monotonic() - t0, 0.8)

    def test_odd_requests_are_refused_or_bounded(self):
        import socket
        for path in ("/talk", "/say", "/turn"):
            with socket.create_connection(self.httpd.server_address, timeout=5) as sock:
                sock.sendall(f"POST {path} HTTP/1.0\r\nHost: 127.0.0.1\r\nContent-Length: -1\r\n\r\n".encode())
                self.assertIn(sock.recv(200).split(b"\r\n")[0].split(b" ")[1], (b"400", b"409"), path)   # answered, not waited on
        code, got = self.call("/say", {"game": "say", "suspect": "lucia", "text": "Good evening. " * 2000})
        self.assertEqual(code, 200)
        self.assertLessEqual(sum(len(e.get("text", "")) for e in got["events"]), voice_server.MAX_SAY)
        self.assertEqual(self.call("/talk", {"game": "x" * 65, "suspect": "lucia", "text": "Hello."})[0], 400)
        self.assertEqual(self.call("/state?game=" + "x" * 65)[0], 400)
        before = set(brain_server.GAMES)
        code, one = self.call("/face?game=nobody&suspect=lucia&ms=10000")
        code2, two = self.call("/face?game=nobody&suspect=lucia&ms=10000")
        self.assertEqual((code, code2), (200, 200))
        self.assertNotEqual(one, two)                                              # the idle face moves on, it does not start over
        self.assertEqual(self.call("/state?game=nobody")[0], 200)
        self.assertEqual(set(brain_server.GAMES), before)                          # looking makes no night
        code, got = self.call("/talk/poll?turn=zz&since=x")
        self.assertIn(code, (400, 404))

    def test_one_turn_at_a_time_in_a_game(self):
        slow = make("mock", first_token_delay=0.6)
        brain_server.GAMES["busy"] = Engine(slow)
        code, first = self.call("/talk", {"game": "busy", "suspect": "nico", "text": "Good evening."})
        self.assertEqual(code, 200)
        code, second = self.call("/talk", {"game": "busy", "suspect": "nico", "text": "And again."})
        self.assertEqual((code, second["turn"]), (409, first["turn"]))
        code, other = self.call("/talk", {"game": "other", "suspect": "nico", "text": "Good evening."})
        self.assertEqual(code, 200)
        time.sleep(1.2)
        code, _ = self.call("/talk", {"game": "busy", "suspect": "nico", "text": "And again."})
        self.assertEqual(code, 200)

    def test_idle_face_voice_status_and_written_lines(self):
        code, got = self.call("/face?game=a&suspect=enzo&ms=1000")
        self.assertEqual((code, got["type"], len(got["curves"])), (200, "face", len(face.FACE) * 30))
        code, got = self.call("/voice")
        self.assertEqual((got["voice"], got["ready"]), ("mock", True))
        self.assertEqual(got["channels"], {"mouth": visemes.MOUTH, "face": face.FACE,
                                           "body": {s: body.channels(s) for s in body.ANCHORS}})
        code, got = self.call("/say", {"game": "a", "suspect": "enzo", "text": "Good evening."})
        self.assertEqual((code, got["events"][0]["text"]), (200, "Good evening."))

    def test_bad_requests_and_web_pages_are_refused(self):
        self.assertEqual(self.call("/talk", {"suspect": "butler", "text": "hello"})[0], 400)
        self.assertEqual(self.call("/talk/poll?turn=nope")[0], 404)
        self.assertEqual(self.call("/audio/nope.wav")[0], 404)
        self.assertEqual(self.call("/face?suspect=butler")[0], 400)
        hi = {"suspect": "lucia", "text": "hi"}
        for path, body in (("/talk", hi), ("/talk/stream", hi), ("/say", hi), ("/turn", hi), ("/voice", None),
                           ("/face?suspect=lucia", None), ("/talk/poll?turn=nope", None), ("/audio/nope.wav", None),
                           ("/state", None)):
            for header in ({"Origin": "http://example.com"}, {"Sec-Fetch-Site": "cross-site"}):
                self.assertEqual(self.call(path, body, headers=header)[0], 403, (path, header))

    def test_words_the_guard_stopped_never_reach_the_game(self):
        brain_server.GAMES["leak"] = Engine(make("leaky"))
        events = self.collect("leak", "enzo", "You killed him. Admit it.")
        guard = [e for e in events if e["type"] == "guard"]
        self.assertTrue(guard and guard[0]["violations"])
        self.assertTrue(all(set(v) == {"rule", "severity"} for e in guard for v in e["violations"]))
        log = brain_server.GAMES["leak"].state.suspects["enzo"].guard_log
        self.assertTrue(log and log[0]["raw"])                  # QA still has it, in process
        stopped = [v["sentence"] for entry in log for v in entry["violations"]]
        sent = json.dumps(events)
        self.assertTrue(stopped and not any(s in sent for s in stopped))
        self.assertNotIn("raw", sent.replace("\"rough\"", ""))
        code, state = self.call("/state?game=leak")
        self.assertEqual(code, 200)
        self.assertNotIn("guard_log", json.dumps(state))
        self.assertFalse(any(s in json.dumps(state) for s in stopped))

    def test_a_turn_only_through_talk(self):
        code, got = self.call("/turn", {"game": "a", "suspect": "lucia", "text": "Good evening."})
        self.assertEqual(code, 409)
        self.assertIn("/talk", got["error"])

    def test_the_stream_gives_the_same_turn_line_by_line(self):
        req = urllib.request.Request(self.base + "/talk/stream",
                                     data=json.dumps({"game": "s", "suspect": "nico", "text": "Good evening."}).encode())
        with urllib.request.urlopen(req, timeout=10) as r:
            events = [json.loads(line) for line in r.read().decode().splitlines()]
        self.assertEqual((events[0]["type"], events[-1]["type"]), ("beat", "done"))
        self.assertEqual(len({e["turn"] for e in events if "turn" in e}), 1)

    def test_the_brain_servers_own_endpoints_still_answer(self):
        code, got = self.call("/observe", {"game": "a", "item": "C05"})
        self.assertEqual(code, 200)
        self.assertIn("ok", got)
        code, got = self.call("/state?game=a")
        self.assertEqual(code, 200)
        self.assertIn("notebook", got)


class FakeReply:
    def __init__(self, body):
        self.body = body

    def read(self):
        return self.body

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


class OnlineVoice(unittest.TestCase):
    def test_request_carries_voice_style_and_no_stage_tags(self):
        r = GeminiVoice(api_key="k").request("Look at me. [emotion:afraid]", "lucia", "cracking")
        part = r["contents"][0]["parts"][0]
        self.assertEqual(part["text"], "Look at me.")
        self.assertIn("near a whisper", part["speech_metadata"]["style"])
        self.assertIn("speaking slowly", part["speech_metadata"]["style"])
        self.assertEqual(r["generationConfig"]["speechConfig"]["voiceConfig"]["voice"], "Sulafat")
        self.assertEqual(r["generationConfig"]["responseModalities"], ["AUDIO"])

    def test_a_wav_reply_becomes_a_clip_and_the_key_goes_in_the_header(self):
        wav, seen = Clip(b"\x01\x00" * 2400, 24000).wav(), []

        def opener(req, timeout=None):
            seen.append(req)
            return FakeReply(json.dumps({"candidates": [{"content": {"parts": [
                {"inlineData": {"data": base64.b64encode(wav).decode()}}]}}]}).encode())
        clip = GeminiVoice(api_key="SECRET", opener=opener).say("Good evening.", "enzo")
        self.assertEqual((clip.rate, round(clip.seconds, 2), clip.phones), (24000, 0.1, None))
        self.assertEqual(seen[0].get_header("X-goog-api-key"), "SECRET")
        self.assertNotIn("SECRET", seen[0].full_url)

    def test_failures_become_voice_errors_without_the_key(self):
        def refused(req, timeout=None):
            raise urllib.error.HTTPError(req.full_url, 403, "Forbidden", {}, None)

        def garbage(req, timeout=None):
            return FakeReply(b'{"candidates": []}')
        with self.assertRaises(VoiceError) as e:
            GeminiVoice(api_key="SECRET", opener=refused).say("Hello.", "nico")
        self.assertTrue(e.exception.setup)
        self.assertNotIn("SECRET", str(e.exception))
        with self.assertRaises(VoiceError) as e:
            GeminiVoice(api_key="SECRET", opener=garbage).say("Hello.", "nico")
        self.assertFalse(e.exception.setup)
        with self.assertRaises(VoiceError) as e:
            GeminiVoice(api_key=None).warm()
        self.assertTrue(e.exception.setup)

    def test_a_voice_with_no_timings_still_moves_the_mouth(self):
        class Silent:
            name = "silent"

            def warm(self):
                pass

            def say(self, text, suspect, register="calm"):
                clip = tts.make("mock").say(text, suspect, register)
                return Clip(clip.pcm, clip.rate, None)
        says = [e for e in VoicePipeline(Engine(make("mock")), Silent()).turn("lucia", "Good evening.") if e["type"] == "say"]
        self.assertTrue(says[0]["rough"])
        self.assertTrue(set(says[0]["mouth"]) - {"A"})


class Reports(unittest.TestCase):
    def test_percentiles_and_summary(self):
        self.assertEqual(bench.pct([5, 1, 3], 50), 3)
        self.assertEqual(bench.pct([], 95), 0)
        rows = bench.run(tts.make("mock"), "fast", limit=1)
        s = bench.summary(rows)
        self.assertEqual((s["turns"], s["voiced"]), (3, 3))
        self.assertGreaterEqual(s["audio_p50"], s["sentence_p50"] - 400)


@unittest.skipUnless(HAVE_KOKORO, "pip install kokoro-onnx, and put the model files in NOCTURNE_VOICE_DIR")
class OnDeviceVoice(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.voice = tts.make("kokoro")
        cls.voice.warm()

    def test_timings_cover_the_clip_in_order(self):
        clip = self.voice.say("Seven summers I have played detective at this table.", "lucia", "calm")
        self.assertGreater(clip.seconds, 1.5)
        self.assertFalse(clip.rough)
        starts = [a for _, a, _ in clip.phones]
        self.assertEqual(starts, sorted(starts))
        self.assertLessEqual(clip.phones[-1][2], clip.seconds + 0.05)
        self.assertGreater(clip.phones[-1][2], clip.seconds * 0.7)

    def test_italian_words_get_italian_sounds_and_the_accent_is_applied(self):
        sounds = self.voice.sounds("Maronna mia, the red car, Ispettore.", "nico")
        self.assertIn("marˈɔnna", sounds)
        self.assertNotIn("ɹ", sounds)
        self.assertNotIn("ð", sounds)
        plain = tts.make("kokoro", accent="none")
        plain._k = self.voice._k
        self.assertIn("ɹ", plain.sounds("the red car", "nico"))

    def test_slower_registers_are_slower(self):
        line = "I am not acting now, Detective."
        self.assertGreater(self.voice.say(line, "lucia", "cracking").seconds, self.voice.say(line, "lucia", "evasive").seconds)

    def test_lips_shut_on_a_real_m(self):
        clip = self.voice.say("My mama.", "enzo", "calm")
        track = visemes.track(visemes.keys_from_ipa(clip.phones), clip.seconds)
        m = next(a for p, a, _ in clip.phones if p == "m")
        self.assertLess(track.at(max(0.0, m - visemes.LEAD) + 0.035)["jawOpen"], 0.06)


if __name__ == "__main__":
    unittest.main()
