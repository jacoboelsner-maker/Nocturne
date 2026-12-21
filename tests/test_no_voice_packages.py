"""The game with nothing extra installed: no voice package (kokoro-onnx), no speech recogniser
(sherpa-onnx), no microphone package (sounddevice). This is what a player's PC has today.

What must hold, and is held here:
  - nothing fails: every route answers, an interview runs, the suspects' words arrive as text;
  - the Settings screen says so in plain words and never offers what cannot work: subtitles
    stay on, and questions are typed, whatever was chosen before;
  - the player's own choices are kept, and hold again once the voice or the recogniser is there;
  - no line the game can show names a program, a file, a command or an error.

Standard library only.
    python -m unittest tests.test_no_voice_packages -v
"""
import json
import re
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path
from unittest import mock

from tools import suspect_ear
from tools.suspect_brain import server as brain_server
from tools.suspect_brain import settings as settings_mod
from tools.suspect_brain.bridge import FIELD, ROW
from tools.suspect_brain.providers import make
from tools.suspect_brain.settings import Settings
from tools.suspect_ear import session as ear_session
from tools.suspect_voice import server as voice_server, tts
from tools.suspect_voice.pipeline import VoicePipeline
from tools.suspect_brain import Engine

ABSENT = ("kokoro_onnx", "onnxruntime", "sherpa_onnx", "sounddevice")
# Words that belong on a developer's console and never on the player's screen.
NOT_FOR_THE_SCREEN = re.compile(r"pip |python|\.py\b|\.onnx|ear_models|voice_models|install\b|Error\b|Exception|Traceback|kokoro|sherpa|"
                                r"sounddevice|whisper|[A-Za-z]:\\|/tools/|\(run:", re.I)


def rows(text: str) -> list:
    return [line.split(FIELD) for line in text.split(ROW) if line]


def find(text: str, kind: str, key: str) -> list:
    return next(r for r in rows(text) if r[0] == kind and r[1] == key)


class NothingInstalled(unittest.TestCase):
    """Every test here runs as on a PC where the three packages cannot be imported, even if this machine has them."""

    def setUp(self):
        hidden = mock.patch.dict(sys.modules, {name: None for name in ABSENT})
        hidden.start()
        self.addCleanup(hidden.stop)
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.folder = Path(d.name)
        # no model files either, wherever this machine keeps them
        env = mock.patch.dict("os.environ", {"NOCTURNE_VOICE_DIR": str(self.folder / "no-voice"),
                                             "NOCTURNE_EAR_MODELS": str(self.folder / "no-ear")})
        env.start()
        self.addCleanup(env.stop)
        from tools.suspect_ear.stt import whisper
        nowhere = mock.patch.object(whisper, "models_dir", lambda: self.folder / "no-ear")
        nowhere.start()
        self.addCleanup(nowhere.stop)

        self.settings = Settings(self.folder / "settings.json")
        old = (brain_server.SETTINGS, brain_server.PROVIDER, brain_server.GAMES, suspect_ear.EAR)
        brain_server.SETTINGS, brain_server.PROVIDER, brain_server.GAMES, suspect_ear.EAR = self.settings, make("mock"), {}, None
        self.addCleanup(lambda: (setattr(brain_server, "SETTINGS", old[0]), setattr(brain_server, "PROVIDER", old[1]),
                                 setattr(brain_server, "GAMES", old[2]), setattr(suspect_ear, "EAR", old[3])))

    def serve(self, handler):
        httpd = ThreadingHTTPServer(("127.0.0.1", 0), handler)
        threading.Thread(target=httpd.serve_forever, daemon=True).start()
        self.addCleanup(httpd.server_close)
        self.addCleanup(httpd.shutdown)
        base = f"http://127.0.0.1:{httpd.server_address[1]}"

        def call(path, body=None, method=None):
            data = body if isinstance(body, (bytes, type(None))) else json.dumps(body).encode()
            req = urllib.request.Request(base + path, data=data, method=method or ("POST" if data is not None else "GET"))
            try:
                with urllib.request.urlopen(req, timeout=20) as r:
                    return r.status, r.read().decode("utf-8")
            except urllib.error.HTTPError as e:
                return e.code, e.read().decode("utf-8")
        return call

    # ------------------------------------------------------------------ the packages really are hidden
    def test_the_packages_cannot_be_imported_here(self):
        for name in ABSENT:
            with self.assertRaises(ImportError):
                __import__(name)

    # ------------------------------------------------------------------ the suspects' voices
    def test_settings_start_with_no_voices_and_subtitles_that_cannot_go_off(self):
        st = self.settings
        self.assertFalse(st.voices)
        shown = st.show()
        self.assertEqual(find(shown, "set", "subtitles")[2:], ["On", "0", "0"])
        self.assertEqual(find(shown, "note", "sound")[2], settings_mod.NO_VOICES_LINE)
        self.assertEqual(find(shown, "note", "text")[2], settings_mod.SUBTITLES_STAY_LINE)
        self.assertEqual(find(st.apply_all(), "opt", "subtitles")[2], "on")

    def test_a_saved_subtitles_off_is_kept_but_not_obeyed_until_there_is_a_voice(self):
        st = self.settings
        st.set_voices(True)
        st.step("subtitles", -1)
        self.assertEqual(st.values["subtitles"], "off")
        self.assertEqual(find(st.apply_all(), "opt", "subtitles")[2], "off")
        again = Settings(st.path)                       # the next start, on a PC with no voice
        self.assertEqual(again.values["subtitles"], "off")
        self.assertEqual(find(again.apply_all(), "opt", "subtitles")[2], "on")
        pressed = again.step("subtitles", -1)           # the row does nothing, and says "On"
        self.assertEqual(find(pressed, "set", "subtitles")[2:], ["On", "0", "0"])
        self.assertEqual(find(pressed, "opt", "subtitles")[2], "on")
        self.assertEqual(Settings(st.path).values["subtitles"], "off")     # the choice itself was not thrown away
        again.set_voices(True)
        again.step("subtitles", 1)                      # the player chooses On...
        again.set_voices(False)
        again.choose("subtitles", "off")                # ...and the other door (/bp/settings/set) cannot undo it unseen
        self.assertEqual(Settings(st.path).values["subtitles"], "on")
        again.step("subtitles", -1)
        self.assertEqual(Settings(st.path).values["subtitles"], "on")
        again.set_voices(True)
        again.step("subtitles", -1)
        self.assertEqual(Settings(st.path).values["subtitles"], "off")
        again.set_voices(False)
        again.set_voices(True)
        self.assertEqual(find(again.apply_all(), "opt", "subtitles")[2], "off")
        self.assertEqual(find(again.show(), "set", "subtitles")[2:], ["Off", "0", "1"])

    def test_the_on_device_voice_that_is_not_installed_is_not_a_fault(self):
        voice = tts.make("kokoro")                      # made without the package: nothing is loaded until it speaks
        with self.assertRaises(tts.VoiceError) as e:
            voice.warm()
        self.assertTrue(e.exception.setup)
        events = list(VoicePipeline(Engine(make("mock")), voice).turn("lucia", "Where were you when the lights went out?"))
        says = [e for e in events if e["type"] == "say"]
        self.assertTrue(says, events)
        self.assertTrue(all(e["audio"] is None and e["text"].strip() and e["ms"] > 400 for e in says))
        self.assertEqual(events[-1]["type"], "done")
        self.assertNotIn("fault", events[-1])

    def test_the_voice_server_starts_answers_and_tells_the_settings(self):
        voice_server.VOICE, voice_server.AUDIO_DIR = tts.make("kokoro"), None
        voice_server.PIPELINES.clear()
        self.addCleanup(setattr, voice_server, "VOICE", None)
        self.settings.set_voices(True)                  # as left by an earlier run that had a voice
        with mock.patch("builtins.print"):
            status = voice_server.voice_status()
        self.assertEqual((status["ready"], status["problem"]), (False, voice_server.NO_VOICE))
        self.assertFalse(self.settings.voices)
        call = self.serve(voice_server.Handler)
        code, text = call("/voice")
        self.assertEqual(code, 200)
        self.assertIsNone(NOT_FOR_THE_SCREEN.search(json.loads(text)["problem"]), text)
        code, text = call("/talk/stream", {"game": "nv", "suspect": "enzo", "text": "Good evening. Where were you at a quarter to eleven?"})
        self.assertEqual(code, 200, text)
        events = [json.loads(line) for line in text.splitlines() if line.strip()]
        says = [e for e in events if e["type"] == "say"]
        self.assertTrue(says and all(e["audio"] is None and e["text"].strip() for e in says), events)
        for e in events:                                # only the kind of the trouble reaches the game, never its words
            for key in ("voice_error", "fault", "error"):
                self.assertRegex(str(e.get(key) or ""), r"^[A-Za-z: ]{0,40}$", e)
        # a written line (the opening, an ending) is spoken the same way: text, no sound, no failure
        code, text = call("/say", {"game": "nv", "suspect": "lucia", "text": "Good evening, Detective."})
        self.assertEqual(code, 200, text)
        self.assertTrue(all(e["audio"] is None for e in json.loads(text)["events"] if e["type"] == "say"))

    def test_a_voice_that_is_there_gives_the_choice_back(self):
        voice_server.VOICE, voice_server.AUDIO_DIR = tts.make("mock"), None
        self.addCleanup(setattr, voice_server, "VOICE", None)
        status = voice_server.voice_status()
        self.assertTrue(status["ready"])
        self.assertTrue(self.settings.voices)
        shown = self.settings.show()
        self.assertEqual(find(shown, "set", "subtitles")[2:], ["On", "1", "0"])
        self.assertEqual(find(shown, "note", "sound")[2], "")

    # ------------------------------------------------------------------ the player's own voice
    def test_the_speaking_tab_says_it_is_not_set_up_and_typing_is_what_the_game_is_told(self):
        call = self.serve(brain_server.Handler)
        self.assertEqual(self.settings.values["talk_mode"], "open")     # the default is to speak...
        with mock.patch("builtins.print"):
            code, shown = call("/bp/settings")
        self.assertEqual(code, 200)
        self.assertEqual(find(shown, "note", "speaking")[2], settings_mod.NO_SPEAKING_LINE)
        self.assertEqual(find(shown, "set", "talk_mode")[2:], ["Type", "0", "0"])     # ...and typing is what happens
        code, applied = call("/bp/settings/apply")
        self.assertEqual(find(applied, "opt", "talk_mode")[2], "type")
        self.assertEqual(self.settings.values["talk_mode"], "open")     # the choice is kept for the day it can work
        code, pressed = call("/bp/settings/step?key=talk_mode&dir=1", b"")
        self.assertEqual(code, 200)
        self.assertEqual(find(pressed, "set", "talk_mode")[2:], ["Type", "0", "0"])
        self.assertEqual(self.settings.values["talk_mode"], "open")
        for text in (shown, applied, pressed):
            self.assertIsNone(NOT_FOR_THE_SCREEN.search(text), text)

    def test_listening_answers_type_and_an_interview_still_runs(self):
        call = self.serve(brain_server.Handler)
        with mock.patch("builtins.print") as printed:
            code, status = call("/bp/listen")
            self.assertEqual(code, 200)
            ear = rows(status)[0]
            self.assertEqual((ear[0], ear[1], ear[2], ear[3]), ("ear", "type", "open", "missing"))
            self.assertEqual(ear[8], ear_session.TYPED_LINE)
            code, opened = call("/bp/listen/open", b"")
            self.assertEqual((code, rows(opened)[0][1]), (200, "type"))
            code, poll = call("/bp/listen/poll?from=0&speaking=0")
            self.assertEqual((code, rows(poll)[0][2]), (200, "off"))
            code, check = call("/bp/listen/check", b"")
            self.assertEqual(rows(check)[0][:2] + [rows(check)[0][3]], ["check", "done", "noengine"])
            code, how = call("/bp/listen/setup?how=headset", b"")     # the card's answer cannot make it work either
            self.assertEqual((code, rows(how)[0][1]), (200, "type"))
            self.assertEqual(call("/bp/listen/close", b"")[0], 200)
        for text in (status, opened, poll, check, how):
            self.assertIsNone(NOT_FOR_THE_SCREEN.search(text), text)
        # the reason, with the command that mends it, went to the console for whoever is setting the PC up
        self.assertTrue(any("tools.suspect_ear.install" in str(c) for c in printed.call_args_list))
        self.assertFalse(self.settings.speaking)
        # a typed question is answered as ever
        code, turn = call("/bp/turn?game=nv&suspect=nico", "Where were you when the lights went out?".encode())
        self.assertEqual(code, 200, turn)
        said = ""
        for _ in range(200):
            code, got = call(f"/bp/poll?turn={turn.strip()}&from=0")
            said = got
            if rows(got)[0][2] == "1":
                break
        self.assertTrue([r for r in rows(said) if r[0] == "say" and r[1].strip()], said)

    def test_the_ear_that_cannot_even_be_made_leaves_the_settings_screen_open(self):
        call = self.serve(brain_server.Handler)
        with mock.patch.object(suspect_ear, "ear", side_effect=RuntimeError("no ear today")), mock.patch("builtins.print"):
            code, shown = call("/bp/settings")
        self.assertEqual(code, 200)
        self.assertEqual(find(shown, "note", "speaking")[2], settings_mod.NO_SPEAKING_LINE)
        self.assertIsNone(NOT_FOR_THE_SCREEN.search(shown), shown)

    def test_a_recogniser_that_is_there_leaves_the_speaking_tab_as_it_was(self):
        from tools.suspect_ear.session import Ear
        from tools.suspect_ear.stt.mock import MockRecogniser
        suspect_ear.EAR = Ear(self.settings, recogniser=MockRecogniser(), threaded=False, devices=lambda: [])
        call = self.serve(brain_server.Handler)
        code, shown = call("/bp/settings")
        self.assertTrue(self.settings.speaking)
        self.assertEqual(find(shown, "set", "talk_mode")[2:], ["Speak freely", "0", "1"])
        self.assertEqual(find(shown, "note", "speaking")[2], settings_mod.SPEAKING_LINES[("open", "headset")])
        self.assertEqual(suspect_ear.EAR.engine, "unknown", "a look at the Settings screen must not load the recogniser")

    def test_the_lines_shown_name_no_program(self):
        for text in (settings_mod.NO_SPEAKING_LINE, settings_mod.NO_VOICES_LINE, settings_mod.SUBTITLES_STAY_LINE,
                     voice_server.NO_VOICE, ear_session.TYPED_LINE):
            self.assertIsNone(NOT_FOR_THE_SCREEN.search(text), text)


if __name__ == "__main__":
    unittest.main()
