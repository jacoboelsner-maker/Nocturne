"""The player's settings (tools/suspect_brain/settings.py, docs/release/SETTINGS_MENU.md): what is offered,
what is saved, and what the game is told to do. Proves the rules; the screen itself needs the editor.

    python -m unittest tests.test_settings -v
"""
import json
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

from tools.suspect_brain import server, settings
from tools.suspect_brain.settings import Settings


def rows(answer):
    return [l.split("<t>") for l in answer.split("<br>") if l]


def got(answer, kind, key=None):
    return [r for r in rows(answer) if r[0] == kind and (key is None or r[1] == key)]


class Rules(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.path = Path(self.dir.name) / "Nocturne" / "settings.json"
        self.now = [0.0]
        self.s = Settings(self.path, clock=lambda: self.now[0])

    def test_defaults_follow_the_requirements(self):
        v = self.s.values
        self.assertEqual((v["preset"], v["fps_limit"], v["motion_blur"], v["subtitles"]), ("auto", "0", "off", "on"))   # P-2, P-5 (no limit, V-Sync on), P-6, T-1
        self.assertGreaterEqual(int(v["vol_voices"]), max(int(v["vol_music"]), int(v["vol_room"])))                   # U-3
        self.assertEqual(len({v["key_" + a] for a, _, _ in settings.ACTIONS}), len(settings.ACTIONS))                  # C-4
        for key, (tab, label, choices, default) in settings.ROWS.items():
            self.assertIn(default, [c for c, _ in choices], key)
        # nothing marked (proposal) in the draft is offered
        offered = " ".join(list(settings.ROWS) + [label for _, label, _, _ in settings.ROWS.values()]).lower()
        for word in ("field of view", "fov", "grain", "lumen", "caption", "clock", "dlss", "fsr"):
            self.assertNotIn(word, offered)

    def test_the_screen_gets_a_line_for_every_row_and_a_note_for_every_tab(self):
        shown = self.s.show()
        self.assertEqual({r[1] for r in got(shown, "set")}, set(self.s.values))
        self.assertEqual({r[1] for r in got(shown, "note")}, {t for t, _, _ in settings.TABS})
        self.assertEqual(got(shown, "set", "preset")[0][2], "Auto (Balanced)")
        self.assertEqual(got(shown, "set", "vol_everything")[0][2:], ["100%", "1", "0"])      # at the top: only "less" works
        self.assertFalse(got(shown, "cmd"))                                                    # opening the screen changes nothing

    def test_a_press_changes_one_step_saves_and_tells_the_game(self):
        a = self.s.step("vol_music", -1)
        self.assertEqual(got(a, "set", "vol_music")[0][2], "70%")
        self.assertEqual(dict((r[1], r[2]) for r in got(a, "vol")), {"everything": "1.00", "voices": "1.00", "music": "0.70", "room": "0.80"})
        self.assertEqual(Settings(self.path).values["vol_music"], "70")                        # S-5: survives a restart
        for _ in range(20):
            a = self.s.step("vol_music", -1)
        self.assertEqual(got(a, "set", "vol_music")[0][2:], ["0%", "0", "1"])                 # stops at the end, no wrap
        a = self.s.step("subtitle_size", 1)
        self.assertEqual(got(a, "opt"), [["opt", "subtitle_size", "large"]])
        self.assertEqual(self.s.step("nonsense", 1).split("<t>")[0], "error")

    def test_presets_are_the_ones_the_performance_test_measures(self):
        perf = json.loads((Path(__file__).parents[1] / "tools" / "build" / "perf_rooms.json").read_text(encoding="utf-8"))
        self.assertEqual([p["name"].lower() for p in perf["presets"]], list(settings.PRESETS))
        for p in perf["presets"]:
            overall, bounce, reflect, tex, shadow, pct = settings.PRESETS[p["name"].lower()]
            ours = {"sg.GlobalIlluminationQuality": bounce, "sg.ReflectionQuality": reflect, "sg.TextureQuality": tex, "sg.ShadowQuality": shadow}
            for cvar, level in ours.items():
                self.assertEqual(level, p["overrides"].get(cvar, p["quality"]), (p["name"], cvar))
            self.assertEqual((overall, pct), (p["quality"], p["screen_percentage"]), p["name"])
            self.assertLess(max(overall, bounce, reflect, tex, shadow), 4)                      # level 4 is never used
            self.assertGreaterEqual(bounce, 1)                                                  # P-4: bounce light never goes to Low

    def test_touching_a_control_makes_the_preset_custom(self):
        a = self.s.step("preset", 1)                                                           # auto -> performance
        cmds = [r[1] for r in got(a, "cmd")]
        self.assertIn("sg.ResolutionQuality 67", cmds)
        self.assertIn("sg.GlobalIlluminationQuality 1", cmds)
        self.assertEqual(got(a, "note", "picture")[0][2], settings.PRESET_LINES["performance"])
        for _ in range(9):
            a = self.s.step("preset", 1)
        self.assertEqual(got(a, "set", "preset")[0][2:], ["Cinematic", "1", "0"])              # Custom cannot be chosen
        a = self.s.step("fps_limit", -1)
        self.assertEqual(got(a, "set", "preset")[0][2], "Custom")
        self.assertIn("t.MaxFPS 120", [r[1] for r in got(a, "cmd")])
        self.assertEqual(got(a, "set", "preset")[0][3:], ["1", "1"])                           # either button leaves Custom
        self.assertIn("sg.ShadowQuality 3", [r[1] for r in got(a, "cmd")])                     # Custom keeps the levels of the preset it came from
        again = Settings(self.path)
        self.assertEqual((again.values["preset"], again.base), ("custom", "cinematic"))
        self.assertIn("cmd<t>sg.ShadowQuality 3", again.apply_all())                           # and still has them after a restart
        self.assertEqual(got(again.step("preset", -1), "set", "preset")[0][2], "Cinematic")
        a = self.s.step("motion_blur", 1)
        self.assertNotEqual(self.s.values["preset"], "auto")
        self.assertIn("r.MotionBlurQuality 4", [r[1] for r in got(a, "cmd")])

    def test_auto_takes_the_benchmarks_word(self):
        for score, preset in ((40, "Performance"), (100, "Balanced"), (200, "Quality"), (400, "Cinematic")):
            a = self.s.benchmark(score)
            self.assertEqual(got(a, "set", "preset")[0][2], f"Auto ({preset})")
        self.assertIn("sg.ShadowQuality 3", [r[1] for r in got(a, "cmd")])
        self.assertEqual(Settings(self.path).auto_preset, "cinematic")
        for bad in (float("nan"), float("inf"), -1):
            self.assertEqual(self.s.benchmark(bad).split("<t>")[0], "error")
        self.assertEqual(self.s.auto_preset, "cinematic")

    def test_a_new_window_must_be_kept_or_it_goes_back(self):
        a = self.s.step("window", 1)                                                           # borderless -> windowed
        self.assertEqual(got(a, "confirm"), [["confirm", "15", "Keep this?"]])
        self.assertEqual(self.s.values["window"], "windowed")
        self.assertEqual(self.s.values["preset"], "custom")
        self.assertEqual(Settings(self.path).values["window"], "borderless")                   # not in the file until it is kept
        a = self.s.keep(False)
        self.assertEqual(got(a, "confirm"), [["confirm", "0", ""]])
        self.assertEqual(got(a, "set", "window")[0][2], "Borderless")
        self.assertEqual(self.s.values["preset"], "auto")                                      # going back undoes all of it
        self.s.step("window", 1)
        self.s.keep(True)
        self.assertEqual(Settings(self.path).values["window"], "windowed")
        # nobody answers: after 15 seconds the next thing asked puts it back
        self.s.step("window", -1)
        self.now[0] += 16
        a = self.s.keep(True)                                                                  # too late to say yes
        self.assertEqual(self.s.values["window"], "windowed")
        self.assertEqual(got(a, "set", "window")[0][2], "Windowed")
        # two presses on the same row are one question, and go back to where it started
        self.s.step("window", -1); self.s.step("window", -1)
        self.assertEqual(self.s.values["window"], "fullscreen")
        self.s.keep(False)
        self.assertEqual(self.s.values["window"], "windowed")
        # a press on another row, or a reset of any tab, is a no, and the screen is told to take the question down
        self.s.step("window", -1)
        a = self.s.step("vol_music", -1)
        self.assertEqual((self.s.values["window"], got(a, "set", "window")[0][2]), ("windowed", "Windowed"))
        self.assertEqual(got(a, "confirm"), [["confirm", "0", ""]])
        self.assertEqual(self.s.keep(True).count("set<t>"), 0)                                 # too late: nothing is open
        self.s.step("window", -1)
        a = self.s.reset("sound")
        self.assertEqual(self.s.values["window"], "windowed")
        self.assertEqual(got(a, "confirm"), [["confirm", "0", ""]])

    def test_the_game_never_gets_a_size_the_screen_cannot_show(self):
        self.assertFalse([r for r in got(self.s.apply_all(), "cmd") if r[1].startswith("r.SetRes")])   # screen not known yet
        for _ in range(6):
            self.s.step("resolution", 1)
        self.s.keep(True)
        self.assertEqual(self.s.values["resolution"], "3840x2160")
        a = Settings(self.path).screen(1920, 1080)                                             # the same save on a smaller screen
        self.assertEqual(got(a, "cmd"), [["cmd", "r.SetRes 1600x900w"]])                       # P-8: windowed, and it fits
        s2 = Settings(self.path)
        s2.screen(1920, 1080)
        offered = []
        for _ in range(8):
            s2.step("resolution", 1); s2.keep(True)
            offered.append(s2.values["resolution"])
        self.assertEqual(offered[-1], "1920x1080")
        self.assertEqual(s2.screen(100, 100).split("<t>")[0], "error")

    def test_reset_is_per_tab_and_a_damaged_file_starts_fresh(self):
        self.s.step("vol_music", -1); self.s.step("text_size", 1); self.s.bind("interact", "F")
        a = self.s.reset("sound")
        self.assertEqual(got(a, "set", "vol_music")[0][2], "80%")
        self.assertEqual((self.s.values["text_size"], self.s.values["key_interact"]), ("large", "F"))
        self.s.reset("controls")
        self.assertEqual(self.s.values["key_interact"], "E")
        self.assertEqual(self.s.reset("ai").split("<t>")[0], "error")                          # S-4: the AI key is not this screen's to reset
        self.path.write_text('{"values": {"vol_music": "9000", "preset": 7, "key_interact": "W", "extra": 1}}', encoding="utf-8")
        fresh = Settings(self.path)
        self.assertEqual(fresh.values, settings.defaults())                                    # bad values dropped; a clash puts the keys back
        for bad in ('{"values": {"key_interact": "Enter"}}', '{"values": {"key_interact": "w"}}', '{"values": {"key_interact": "a<t>b"}}',
                    '{"auto_preset": ["quality"], "base": {"a": 1}}', '{"values": []}', '[]'):
            self.path.write_text(bad, encoding="utf-8")
            fresh = Settings(self.path)
            self.assertEqual((fresh.values, fresh.auto_preset, fresh.base), (settings.defaults(), "balanced", "balanced"), bad)
        self.path.write_text("not json", encoding="utf-8")
        self.assertEqual(Settings(self.path).values, settings.defaults())

    def test_keys_can_be_changed_but_never_shared(self):
        a = self.s.bind("interact", "F")
        self.assertEqual(got(a, "set", "key_interact")[0][2], "F")
        self.assertEqual(got(a, "opt"), [["opt", "key_interact", "F"]])
        self.assertIn("already", self.s.bind("notebook", "F"))                                 # C-4
        self.assertIn("already", self.s.bind("notebook", "f"))
        self.assertIn("menus", self.s.bind("notebook", "enter"))
        self.assertIn("menus", self.s.bind("notebook", "Enter"))
        self.assertEqual(self.s.bind("fly", "F").split("<t>")[0], "error")
        self.assertEqual(self.s.bind("notebook", "<t>x<br>").split("<t>")[0], "error")
        self.assertEqual(self.s.values["key_notebook"], "Tab")
        self.assertEqual(got(self.s.show(), "note", "controls")[0][2], settings.KEYS_LINE)

    def test_a_taken_key_is_handed_to_the_games_input(self):
        """D59: the screen holds the key it caught; the helper says which mapping takes it, or why none does."""
        a = self.s.bind("forward", "Up")
        self.assertEqual(got(a, "map"), [["map", "Nocturne_forward", "forward"]])
        self.assertEqual(got(a, "set", "key_forward")[0][2], "Up")
        for refused in (self.s.bind("back", "Up"), self.s.bind("back", "Escape"), self.s.bind("back", "Left Mouse Button"),
                        self.s.bind("back", "None"), self.s.bind("back", "")):
            self.assertEqual(got(refused, "map"), [], refused)                                 # nothing reaches the game's input
            self.assertEqual(rows(refused)[0][0], "error")
            self.assertEqual(got(refused, "note", "controls")[0][2], rows(refused)[0][1])     # and the screen says why
        self.assertEqual(self.s.values["key_back"], "S")

    def test_the_engines_two_spellings_are_one_key(self):
        """The screen sends the shown name ("Space Bar"); older saves hold the inner one ("SpaceBar")."""
        self.assertIn("already", self.s.bind("notebook", "SpaceBar"))
        self.assertIn("menus", self.s.bind("notebook", "BackSpace"))
        self.assertIn("menus", self.s.bind("notebook", "LeftMouseButton"))
        self.assertEqual(got(self.s.bind("notebook", ";"), "map")[0][1], "Nocturne_notebook")     # a mark on the keyboard is a key
        self.path.write_text('{"values": {"key_talk": "SpaceBar", "key_pause": "Left Shift", "key_leave": "Q"}}', encoding="utf-8")
        old = Settings(self.path)
        self.assertEqual((old.values["key_talk"], old.values["key_pause"]), ("Space Bar", "Left Shift"))
        self.assertNotIn("key_leave", old.values)                                              # Escape is fixed now

    def test_reset_and_start_put_the_games_input_back(self):
        self.s.bind("interact", "F")
        start = rows(self.s.apply_all())
        unmapped = [r[1] for r in start if r[0] == "unmap"]
        self.assertNotIn("Nocturne_interact", unmapped)                                       # the engine keeps F
        self.assertEqual(len(unmapped), len(settings.ACTIONS) - 1)                            # every other row is its own key
        a = self.s.reset("controls")
        self.assertEqual(sorted(r[1] for r in got(a, "unmap")), sorted(settings.MAPPINGS.values()))
        self.assertEqual(got(a, "set", "key_interact")[0][2], "E")
        self.assertEqual(got(self.s.reset("sound"), "unmap"), [])

    def test_the_screen_says_what_it_waits_for(self):
        self.assertEqual(got(self.s.listen("talk"), "note", "controls")[0][2], "Press the new key for \u201cHold to speak\u201d. Escape keeps the one it has.")
        self.assertEqual(got(self.s.listen(""), "note", "controls")[0][2], settings.KEYS_LINE)    # Escape: nothing caught
        self.s.listen("back"); self.s.bind("back", "Tab")
        self.assertIn("already Notebook", got(self.s.listen(""), "note", "controls")[0][2])   # "stopped" after the refusal
        self.s.listen("back"); self.s.listen(""); self.assertIn("already", self.s.bind("back", "Tab"))   # or before it
        self.s.listen("back"); self.s.bind("back", "Down")
        self.assertEqual(got(self.s.listen(""), "note", "controls")[0][2], settings.KEYS_LINE)
        self.assertEqual(settings.HIDDEN.count("keys"), 0)
        self.assertIn("menus", self.s.bind("talk", "F2"))                                      # the AI key screen's key
        self.assertEqual(got(self.s.bind("talk", "Ä"), "map")[0][1], "Nocturne_talk")          # a key of another keyboard
        self.assertEqual(self.s.values["talk_mode"], "open")
        self.s.step("talk_mode", 1)                                                           # hold a key to speak
        self.assertIn("Hold Right Shift and speak", got(self.s.bind("talk", "Right Shift"), "note", "speaking")[0][2])
        self.assertIn("Hold Space Bar and speak", got(self.s.reset("controls"), "note", "speaking")[0][2])                                     # the Keys list is shown again
        self.assertEqual(set(settings.MAPPINGS), {a for a, _l, _k in settings.ACTIONS})

    def test_a_folder_that_cannot_be_written_does_not_stop_the_game(self):
        blocked = Path(self.dir.name) / "file"
        blocked.write_text("x", encoding="utf-8")
        s = Settings(blocked / "inside" / "settings.json")
        self.assertEqual(got(s.step("vol_music", -1), "set", "vol_music")[0][2], "70%")


class Door(unittest.TestCase):
    def test_the_settings_routes(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        server.SETTINGS = Settings(Path(d.name) / "settings.json")
        self.addCleanup(setattr, server, "SETTINGS", None)
        httpd = ThreadingHTTPServer(("127.0.0.1", 0), server.Handler)
        threading.Thread(target=httpd.serve_forever, daemon=True).start()
        self.addCleanup(httpd.server_close)
        self.addCleanup(httpd.shutdown)

        SETTINGS_BEFORE = dict(server.SETTINGS.values)

        def call(path, body=None, headers=None):
            req = urllib.request.Request(f"http://127.0.0.1:{httpd.server_port}{path}", data=body, headers=headers or {})
            try:
                with urllib.request.urlopen(req, timeout=5) as r:
                    return r.status, r.read().decode()
            except urllib.error.HTTPError as e:
                return e.code, e.read().decode()

        self.assertEqual(len(got(call("/bp/settings")[1], "set")), len(settings.defaults()))
        changing = ("step?key=vol_room&dir=-1", "keep?yes=1", "reset?tab=sound", "bind?action=pause", "screen?w=1920&h=1080", "bench?score=180",
                    "listen?action=pause")
        for route in changing:
            self.assertEqual(call("/bp/settings/" + route)[0], 405, route)                     # a change needs POST
            self.assertEqual(call("/bp/settings/" + route, b"O", {"Origin": "http://example.com"})[0], 403, route)   # and never from a web page
            self.assertEqual(call("/bp/settings/" + route, b"O", {"Host": "evil.example"})[0], 403, route)
        self.assertEqual(SETTINGS_BEFORE, server.SETTINGS.values)
        self.assertEqual(call("/bp/settings/step?key=vol_room&dir=up", b"")[0], 400)
        self.assertEqual(call("/bp/settings/bench?score=nan", b"")[1].split("<t>")[0], "error")
        self.assertEqual(got(call("/bp/settings/step?key=vol_room&dir=-1", b"")[1], "set")[0][2], "70%")
        self.assertIn("confirm<t>15", call("/bp/settings/step?key=window&dir=1", b"")[1])
        self.assertIn("Borderless", call("/bp/settings/keep?yes=0", b"")[1])
        self.assertIn("set<t>key_pause<t>O", call("/bp/settings/bind?action=pause", b"O")[1])
        self.assertIn("map<t>Nocturne_talk<t>talk", call("/bp/settings/bind?action=talk", b"Right Shift")[1])
        self.assertIn("Press the new key for \u201cNotebook\u201d", call("/bp/settings/listen?action=notebook", b"")[1])
        self.assertIn("r.SetRes", call("/bp/settings/screen?w=1920&h=1080", b"")[1])
        self.assertEqual(call("/bp/settings/screen?w=wide&h=1080", b"")[0], 400)
        self.assertIn("Auto (Quality)", call("/bp/settings/bench?score=180", b"")[1])
        self.assertIn("vol<t>room<t>0.70", call("/bp/settings/apply")[1])
        self.assertIn("80%", call("/bp/settings/reset?tab=sound", b"")[1])
        self.assertEqual(call("/bp/settings", headers={"Origin": "http://example.com"})[0], 403)    # not from a web page
        self.assertEqual(json.loads((Path(d.name) / "settings.json").read_text())["values"]["key_pause"], "O")


if __name__ == "__main__":
    unittest.main()
