"""The helper bundle (decision D20): the folder builder and the launcher.

These run everywhere with a stand-in Python archive and no network. The real thing (the
real Python archive, the real SDK files, on Windows with no Python on the path) is checked
by tests/ci/helper_bundle_check.py in the "Helper bundle" job on GitHub.
"""
import http.client
import json
import os
import re
import socket
import subprocess
import sys
import tempfile
import textwrap
import unittest
import zipfile
from pathlib import Path

from tools.release import bundle_helper as bh

FAKE_GAME = textwrap.dedent('''
    import http.client, json, sys
    out, args = sys.argv[1], sys.argv[2:]
    port = next((a.split("=", 1)[1] for a in args if a.startswith("-NocturneHelperPort=")), None)
    res = {"args": args, "port": port}
    def call(method, path, body=None):
        c = http.client.HTTPConnection("127.0.0.1", int(port), timeout=20)
        c.request(method, path, json.dumps(body).encode() if body is not None else None)
        r = c.getresponse()
        return r.status, r.read().decode("utf-8")
    if port:
        res["state"] = call("GET", "/state?game=g1")[0]
        res["observe"] = call("POST", "/observe", {"game": "g1", "item": "C05"})[0]
        status, text = call("POST", "/turn", {"game": "g1", "suspect": "lucia", "text": "Where were you at midnight?"})
        res["turn"] = status
        res["events"] = [json.loads(line) for line in text.splitlines() if line.strip()]
    json.dump(res, open(out, "w"))
    sys.exit(7)
''')


def fake_python_archive(path: Path, extra=()):
    with zipfile.ZipFile(path, "w") as z:
        for name in ("tools/python.exe", "tools/pythonw.exe", "tools/python3.dll", "tools/python314.dll",
                     "tools/LICENSE.txt", "tools/Lib/os.py", "tools/DLLs/_ssl.pyd",
                     "tools/Lib/test/test_os.py", "tools/Lib/site-packages/pip/__init__.py",
                     "tools/include/Python.h", "python.nuspec", *extra):
            z.writestr(name, "stand-in")


class BundleTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.archive = self.root / "python.zip"
        fake_python_archive(self.archive)
        self.out = self.root / "game"

    def tearDown(self):
        self.tmp.cleanup()

    def build(self, **kw):
        return bh.bundle(self.out, self.root / "cache", python_archive=self.archive, with_sdk=False,
                         offline=True, compile_pyc=False, **kw)

    def test_layout(self):
        m = self.build()
        helper = self.out / "Helper"
        for rel in ("python/python.exe", "python/pythonw.exe", "python/Lib/os.py", "python/DLLs/_ssl.pyd",
                    "app/launch.py", "app/tools/suspect_brain/server.py", "app/tools/suspect_brain/providers/mock.py",
                    "app/tools/story/__init__.py", "app/data/story/scenes.json", "app/data/story/evidence.json", "app/data/night/atmosphere.json",
                    "licenses/Python-LICENSE.txt", "README.txt", "manifest.json"):
            self.assertTrue((helper / rel).is_file(), rel)
        for rel in ("python/Lib/test", "python/Lib/site-packages", "python/include", "python/python.nuspec"):
            self.assertFalse((helper / rel).exists(), rel)
        self.assertFalse(list(helper.rglob("__pycache__")))
        self.assertEqual(m["python"]["pth"], "python314._pth")
        self.assertFalse(m["python"]["pinned"])
        self.assertFalse(m["game_found"])

    def test_notices_and_font_licences_travel_with_the_game(self):
        m = self.build()
        notices = self.out / "THIRD_PARTY_NOTICES.txt"
        self.assertEqual(notices.read_bytes(), bh.NOTICES.read_bytes())
        shipped = {p.name for p in (self.out / "Licenses" / "Fonts").iterdir()}
        self.assertEqual(shipped, {p.name for p in bh.FONTS.glob("*.txt")})
        for face in {f.name.split("-")[0] for f in bh.FONTS.glob("*.ttf")}:     # every face the game draws with
            self.assertTrue(any(n.startswith(face + "-") for n in shipped), face)
        self.assertEqual(len(m["notices"]), 1 + len(shipped))
        stale = self.out / "Licenses" / "Fonts" / "Gone-OFL.txt"
        stale.write_text("a face no longer used")
        self.build()                                    # a second run writes over its own copies
        self.assertTrue(notices.is_file())
        self.assertFalse(stale.exists())

    def test_a_typeface_without_its_licence_text_stops_the_build(self):
        fonts = self.root / "fonts"
        fonts.mkdir()
        (fonts / "Jost-Regular.ttf").write_bytes(b"x")
        (fonts / "Other-Regular.ttf").write_bytes(b"x")
        (fonts / "Jost-OFL.txt").write_text("text")
        old, bh.FONTS = bh.FONTS, fonts
        try:
            with self.assertRaises(bh.BundleError) as stop:
                self.build()
            self.assertIn("Other", str(stop.exception))
            self.assertFalse((self.out / "Helper").exists())       # checked before anything is unpacked
            for f in fonts.glob("*.ttf"):
                f.unlink()
            with self.assertRaises(bh.BundleError) as stop:
                self.build()
            self.assertIn("No typefaces", str(stop.exception))
        finally:
            bh.FONTS = old
        old, bh.NOTICES = bh.NOTICES, self.root / "nowhere.txt"
        try:
            with self.assertRaises(bh.BundleError) as stop:
                self.build()
            self.assertIn("tools.release.credits", str(stop.exception))
        finally:
            bh.NOTICES = old

    def test_python_looks_only_inside_the_bundle(self):
        self.build()
        lines = (self.out / "Helper/python/python314._pth").read_text().split()
        self.assertEqual(lines, ["Lib", "DLLs", "..\\app", "..\\site"])
        self.assertNotIn("import", " ".join(lines))        # "import site" would open the PC's own folders

    def test_start_file(self):
        self.build()
        cmd = (self.out / "Play Nocturne.cmd").read_bytes()
        self.assertIn(b'"%~dp0Helper\\python\\pythonw.exe" "%~dp0Helper\\app\\launch.py" %*', cmd)
        self.assertEqual(cmd.count(b"\r\n"), cmd.count(b"\n"))
        self.assertTrue(all(b < 128 for b in cmd))

    def test_report_a_problem(self):
        # The player's way to send what went wrong: a second start file and the tested tool, standing alone.
        self.build()
        cmd = (self.out / "Report a problem.cmd").read_bytes()
        self.assertIn(b'"%~dp0Helper\\python\\python.exe" "%~dp0Helper\\app\\report.py" %*', cmd)
        self.assertEqual(cmd.count(b"\r\n"), cmd.count(b"\n"))
        self.assertTrue(all(b < 128 for b in cmd))
        self.assertEqual((self.out / "Helper/app/report.py").read_bytes(),
                         Path(bh.__file__).with_name("bug_report.py").read_bytes())
        self.assertIn("Report a problem.cmd", (self.out / "Helper/README.txt").read_text())
        # It runs from where it lies, with nothing but the standard library, and names this folder as the game's.
        import subprocess, sys
        scratch = self.out.parent / "report-scratch"
        r = subprocess.run([sys.executable, "-I", str(self.out / "Helper/app/report.py"), "--local", str(scratch / "local"),
                            "--roaming", str(scratch / "roaming"), "--out", str(scratch / "desktop"), "--quiet"],
                           capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue(list((scratch / "desktop").glob("*.zip")), r.stdout)

    def test_the_achievement_rules_ship_with_the_helper(self):
        # Decision D36: the helper decides what a night has earned; the list of names and icons stays out (Steam holds it).
        self.build()
        self.assertTrue((self.out / "Helper/app/tools/suspect_brain/achievements.py").is_file())
        # the routes for spoken questions travel with the helper (server.py loads them on /bp/listen)
        self.assertTrue((self.out / "Helper/app/tools/suspect_ear/door.py").is_file())
        self.assertTrue((self.out / "Helper/app/tools/suspect_ear/stt/whisper.py").is_file())
        self.assertFalse(list((self.out / "Helper").rglob("achievements.json")))

    def test_released_start_never_switches_on_test_routes(self):
        # The helper's /give route (hands the player clues) is for tests. The launcher refuses it
        # outright (see the 404 check in LauncherTest); and neither the start file nor the
        # launcher may pass the helper's --test switch.
        self.build()
        self.assertNotIn(b"--test", (self.out / "Play Nocturne.cmd").read_bytes())
        launch = (self.out / "Helper/app/launch.py").read_text(encoding="utf-8")
        self.assertNotIn("--test", launch)
        self.assertNotIn("server.main", launch)         # main() is where the helper reads its own switches

    def test_the_bundle_says_it_is_the_released_game(self):
        # The helper reads this file and keeps its test doors shut wherever it is (server.RELEASED).
        self.build()
        from tools.suspect_brain import server
        self.assertEqual(bh.RELEASED_MARK, server.RELEASED_MARK)
        self.assertTrue((self.out / "Helper/app" / bh.RELEASED_MARK).is_file())
        self.assertFalse((bh.REPO / bh.RELEASED_MARK).exists(), "the repository itself is never the released game")
        self.assertFalse(server.RELEASED)

    def test_nothing_marked_as_not_for_players_ships(self):
        # The frame record was on by default in the launcher while a stutter was measured, under a line
        # that said to take it out before release. Such a line now stops the bundle.
        self.build()
        self.assertEqual(bh.not_for_players(self.out / "Helper/app"), [])
        marked = self.root / "marked"
        (marked / "tools").mkdir(parents=True)
        (marked / "launch.py").write_text("import os\n# " + bh.NOT_FOR_PLAYERS.lower() + ": measuring\nos.environ['X'] = '1'\n")
        (marked / "tools/fine.py").write_text("x = 1\n")
        self.assertEqual(bh.not_for_players(marked), ["launch.py:2"])
        from unittest import mock
        with mock.patch.object(bh, "not_for_players", return_value=["launch.py:2"]):
            with self.assertRaises(bh.BundleError) as e:
                self.build()
        self.assertIn("launch.py:2", str(e.exception))

    def test_the_launcher_does_not_switch_the_frame_record_on(self):
        # frames.py stays a tool somebody asks for (NOCTURNE_FRAME_LOG=1); the launcher never sets it for a player.
        launch = Path(bh.__file__).with_name("helper_launch.py").read_text(encoding="utf-8")
        self.assertNotIn("NOCTURNE_FRAME_LOG", launch)
        self.assertNotIn("frame_log", launch.lower())
        self.assertNotIn(bh.NOT_FOR_PLAYERS, launch.upper())

    def test_the_launcher_copy_is_the_tested_one(self):
        self.build()
        self.assertEqual((self.out / "Helper/app/launch.py").read_bytes(),
                         Path(bh.__file__).with_name("helper_launch.py").read_bytes())

    def test_rebuild_replaces_its_own_folder_only(self):
        self.build()
        (self.out / "Helper/app/stale.py").write_text("x")
        self.build()
        self.assertFalse((self.out / "Helper/app/stale.py").exists())
        other = self.root / "other"
        (other / "Helper").mkdir(parents=True)
        (other / "Helper/keep.txt").write_text("someone else's")
        with self.assertRaises(bh.BundleError):
            bh.bundle(other, self.root / "cache", python_archive=self.archive, with_sdk=False, compile_pyc=False)
        self.assertTrue((other / "Helper/keep.txt").is_file())

    def test_a_failed_run_can_simply_be_run_again(self):
        with self.assertRaises(bh.BundleError):         # stops at the first download: offline, empty cache
            bh.bundle(self.out, self.root / "cache", python_archive=self.archive, with_sdk=True, offline=True,
                      compile_pyc=False)
        self.assertFalse((self.out / "Helper/manifest.json").exists())
        self.assertTrue(self.build()["app_files"])

    def test_a_library_without_a_licence_file_stops_the_build(self):
        wheel = self.root / "thing-1.0-py3-none-any.whl"
        with zipfile.ZipFile(wheel, "w") as z:
            z.writestr("thing/__init__.py", "")
            z.writestr("thing-1.0.dist-info/METADATA", "Name: thing\n")
        with self.assertRaises(bh.BundleError):
            bh.unpack_wheel(wheel, self.root / "site", self.root / "lic", "thing", "MIT")
        with zipfile.ZipFile(wheel, "w") as z:
            z.writestr("thing-1.0.dist-info/METADATA", "Name: thing\nLicense-Expression: GPL-3.0-only\n")
            z.writestr("thing-1.0.dist-info/licenses/LICENSE", "text")
        with self.assertRaises(bh.BundleError):         # not the licence the list (and the credits) name
            bh.unpack_wheel(wheel, self.root / "site2", self.root / "lic2", "thing", "MIT")
        bh.unpack_wheel(wheel, self.root / "site3", self.root / "lic3", "thing", "GPL-3.0-only")
        self.assertTrue((self.root / "lic3/thing/LICENSE").is_file())

    def test_unsafe_archive_names_are_refused(self):
        for bad in ("tools/../../escape.txt", "tools//abs.txt", "tools/C:/x.txt"):
            archive = self.root / "bad.zip"
            fake_python_archive(archive, extra=(bad,))
            with self.subTest(bad), self.assertRaises(bh.BundleError):
                bh.bundle(self.root / "bad-out", self.root / "cache", python_archive=archive, with_sdk=False,
                          compile_pyc=False)
        self.assertFalse((self.root / "escape.txt").exists())

    def test_wrong_archive_is_refused(self):
        archive = self.root / "not-python.zip"
        with zipfile.ZipFile(archive, "w") as z:
            z.writestr("tools/readme.txt", "x")
        with self.assertRaises(bh.BundleError):
            bh.bundle(self.root / "o2", self.root / "cache", python_archive=archive, with_sdk=False, compile_pyc=False)

    def test_a_download_with_another_hash_is_never_used(self):
        cache = self.root / "cache"
        cache.mkdir()
        (cache / "thing.whl").write_bytes(b"tampered")
        with self.assertRaises(bh.BundleError):
            bh.fetch("https://example.invalid/thing.whl", "0" * 64, cache, "thing.whl", offline=True)
        with self.assertRaises(bh.BundleError):
            bh.fetch("http://example.invalid/thing.whl", "0" * 64, cache, "other.whl")

    def test_pinned_files(self):
        self.assertRegex(bh.PYTHON_SHA256, r"^[0-9a-f]{64}$")
        self.assertTrue(bh.PYTHON_URL.startswith("https://api.nuget.org/"))
        lock = bh.load_packages()
        names = [p["name"] for p in lock["packages"]]
        self.assertIn("anthropic", names)
        self.assertEqual(len(names), len(set(names)))
        tag = "cp" + lock["python"].replace(".", "")
        self.assertTrue(bh.PYTHON_VERSION.startswith(lock["python"] + "."))
        for p in lock["packages"]:
            with self.subTest(p["name"]):
                self.assertRegex(p["sha256"], r"^[0-9a-f]{64}$")
                self.assertTrue(p["url"].startswith("https://files.pythonhosted.org/"))
                self.assertTrue(p["url"].endswith("/" + p["file"]))
                self.assertTrue(p["license"])
                # Pure Python, or built for exactly the bundled Python on 64-bit Windows.
                self.assertRegex(p["file"], rf"-(py3-none-any|{tag}-{tag}-win_amd64)\.whl$")

    def test_bundled_software_is_credited(self):
        credits = (bh.REPO / "docs" / "CREDITS.md").read_text(encoding="utf-8")
        self.assertIn("Python 3", credits)
        self.assertIn("Anthropic Python SDK", credits)
        row = next(line for line in credits.splitlines() if line.startswith("| Libraries the Anthropic SDK needs"))
        named = {n.strip() for n in row.split("|")[2].split(":", 1)[1].split(",")}
        shipped = {p["name"] for p in bh.load_packages()["packages"]} - {"anthropic"}
        self.assertEqual(named, shipped, "docs/CREDITS.md must name exactly the libraries in helper_packages.json")


class LauncherTest(unittest.TestCase):
    """Runs the bundle's launch.py with this Python and a stand-in game."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.root = Path(cls.tmp.name)
        archive = cls.root / "python.zip"
        fake_python_archive(archive)
        bh.bundle(cls.root / "game", cls.root / "cache", python_archive=archive, with_sdk=False, compile_pyc=False)
        cls.launch = cls.root / "game/Helper/app/launch.py"
        cls.game = cls.root / "fake_game.py"
        cls.game.write_text(FAKE_GAME)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def run_launcher(self, *args, game=True):
        out = self.root / f"out-{self._testMethodName}.json"
        log = self.root / f"log-{self._testMethodName}.txt"
        cmd = [sys.executable, str(self.launch), "--log", str(log)]
        if game:
            cmd += ["--game", sys.executable, "--game-arg", str(self.game), "--game-arg", str(out)]
        env = {k: v for k, v in os.environ.items() if not k.startswith("PYTHON")}
        env["NOCTURNE_NO_DIALOG"] = "1"
        env["APPDATA"] = env["LOCALAPPDATA"] = str(self.root / "appdata")      # never the real key store
        env["HOME"] = env["USERPROFILE"] = str(self.root / "home")             # nor, off Windows, the real settings folder: the launcher keeps the night (saves.py)
        r = subprocess.run(cmd + list(args), cwd=str(self.root), env=env, capture_output=True, text=True, timeout=120)
        res = json.loads(out.read_text()) if out.exists() else None
        return r, res, (log.read_text(encoding="utf-8") if log.exists() else "")

    def assert_closed(self, port):
        with self.assertRaises(OSError):
            socket.create_connection(("127.0.0.1", int(port)), timeout=10).close()

    def test_game_talks_to_the_helper_and_the_helper_stops_with_it(self):
        r, res, log = self.run_launcher("--provider", "mock", "--port", "0", "-windowed", "-ResX=1280")
        self.assertEqual(r.returncode, 7, r.stderr + log)        # the game's own result is passed on
        self.assertEqual(res["args"][:2], ["-windowed", "-ResX=1280"])
        self.assertRegex(res["args"][-1], r"^-NocturneHelperPort=\d+$")
        self.assertEqual((res["state"], res["observe"], res["turn"]), (200, 200, 200))
        self.assertTrue(res["events"], "the suspect said nothing")
        self.assertIn("helper listening", log)
        self.assertIn("closing the helper", log)
        self.assert_closed(res["port"])
        self.assertEqual(r.stdout + r.stderr, "")                # everything goes to the log file

    def test_the_bundled_copy_of_the_code_is_used(self):
        r, res, log = self.run_launcher("--provider", "mock", "--port", "0")
        first = re.search(r"looks for code in: ([^|\n]+)", log).group(1).strip()
        self.assertEqual(Path(first).resolve(), self.launch.parent.resolve())

    def test_a_busy_port_is_stepped_around(self):
        with socket.socket() as busy:
            busy.bind(("127.0.0.1", 0))
            busy.listen(1)
            taken = busy.getsockname()[1]
            r, res, log = self.run_launcher("--provider", "mock", "--port", str(taken))
        self.assertEqual(r.returncode, 7, log)
        self.assertNotEqual(int(res["port"]), taken)
        self.assertEqual(res["turn"], 200)

    def test_game_still_starts_if_the_helper_cannot(self):
        r, res, log = self.run_launcher("--provider", "no-such-provider", "--port", "0")
        self.assertEqual(r.returncode, 7, log)
        self.assertIsNone(res["port"])
        self.assertIn("HELPER NOT RUNNING", log)

    def test_nothing_the_player_typed_reaches_the_log(self):
        marker = "sk-MARKER-9f3b7c1d"
        probe = self.root / "probe_log.py"
        probe.write_text(textwrap.dedent(f'''
            import http.client, json, sys
            port = next(a.split("=", 1)[1] for a in sys.argv if a.startswith("-NocturneHelperPort="))
            def call(path, body, raw=False):
                c = http.client.HTTPConnection("127.0.0.1", int(port), timeout=20)
                c.request("POST", path, body if raw else json.dumps(body).encode())
                r = c.getresponse(); r.read(); return r.status
            codes = [call("/ai/save", {{"service": "no-such-service", "key": "{marker}"}}),     # refused before any saving
                     call("/ai/select", {{"service": "{marker}"}}),
                     call("/turn", {{"game": "g", "suspect": "lucia", "text": "{marker}"}}),
                     call("/turn", b"{marker} is not JSON", raw=True),
                     call("/{marker}", {{}}),
                     call("/give", {{"game": "g", "items": ["C05", "T1"]}}),
                     call("/give/", {{"game": "g", "items": ["C05"]}})]
            json.dump({{"args": [], "port": port, "codes": codes}}, open(sys.argv[1], "w"))
        '''))
        game, type(self).game = self.game, probe
        try:
            r, res, log = self.run_launcher("--port", "0")
        finally:
            type(self).game = game
        self.assertEqual(res["codes"][0], 400, res)
        self.assertEqual(len(res["codes"]), 7)
        self.assertEqual(res["codes"][5:], [404, 404], "the released helper must never hand out clues")
        self.assertIn("closing the helper", log)
        self.assertNotIn("MARKER", log)
        self.assertNotIn("MARKER", r.stdout + r.stderr)

    def test_an_ordinary_play_records_no_frames(self):
        probe = self.root / "probe_frames.py"
        probe.write_text(textwrap.dedent('''
            import http.client, json, os, sys
            port = next(a.split("=", 1)[1] for a in sys.argv if a.startswith("-NocturneHelperPort="))
            c = http.client.HTTPConnection("127.0.0.1", int(port), timeout=20)
            c.request("POST", "/bp/frames?n=60&s=1&worst=20&slow=0")
            r = c.getresponse()
            json.dump({"args": [], "port": port, "env": os.environ.get("NOCTURNE_FRAME_LOG"), "frames": r.read().decode()}, open(sys.argv[1], "w"))
        '''))
        game, type(self).game = self.game, probe
        try:
            r, res, log = self.run_launcher("--provider", "mock", "--port", "0")
        finally:
            type(self).game = game
        self.assertIsNone(res["env"], "the launcher must not switch the frame record on")
        self.assertEqual(res["frames"], "frames<t>off")
        self.assertFalse(list((self.root / "appdata").rglob("frames*.csv")), "an ordinary play must write no frame record")

    def test_the_released_helper_started_by_hand_keeps_its_test_doors_shut(self):
        """Not through the launcher: the bundled helper's own program, with the switches that open the
        test doors. In the released folder they do nothing."""
        app = self.launch.parent
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            port = s.getsockname()[1]
        env = {k: v for k, v in os.environ.items() if not k.startswith("PYTHON")}
        env["APPDATA"] = env["LOCALAPPDATA"] = str(self.root / "appdata")
        env["HOME"] = env["USERPROFILE"] = str(self.root / "home")
        p = subprocess.Popen([sys.executable, "-m", "tools.suspect_brain.server", "--provider", "mock", "--port", str(port),
                              "--test", "--stub", "T1,C05", "--no-save"], cwd=str(app), env=env,
                             stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        try:
            def call(method, path, body=None):
                c = http.client.HTTPConnection("127.0.0.1", port, timeout=20)
                c.request(method, path, json.dumps(body).encode() if body is not None else None)
                r = c.getresponse()
                return r.status, r.read().decode("utf-8")
            for _ in range(150):
                try:
                    socket.create_connection(("127.0.0.1", port), timeout=1).close()
                    break
                except OSError:
                    self.assertIsNone(p.poll(), "the helper stopped")
                    import time
                    time.sleep(0.2)
            self.assertEqual(call("POST", "/give", {"game": "g", "items": ["C05", "T1"]})[0], 404)
            status, text = call("GET", "/state?game=g")
            self.assertEqual(status, 200)
            held = json.loads(text).get("notebook") or {}
            self.assertFalse({"T1", "C05"} & set(held if isinstance(held, dict) else [e.get("id") for e in held]), text[:300])
        finally:
            p.terminate()
            out = p.communicate(timeout=20)[0]
        self.assertIn("--test and --stub do nothing here", out)

    def test_a_mistyped_switch_is_written_down_not_swallowed(self):
        r, res, log = self.run_launcher("--port", "not-a-number")
        self.assertEqual(r.returncode, 2)
        self.assertIn("launcher: Python", log)
        self.assertIn("invalid int value", log)
        r, res, log = self.run_launcher("--provider", "mock", "--port", "0", "-h")      # -h belongs to the game
        self.assertEqual(r.returncode, 7, log)
        self.assertIn("-h", res["args"])

    def test_missing_game_is_said_plainly(self):
        r, res, log = self.run_launcher(game=False)
        self.assertEqual(r.returncode, 2)
        self.assertIn("Nocturne.exe was not found", log)

    def test_player_route_answers_with_no_key_saved(self):
        # The shipped default: the key from Settings. With none saved the screens must still load.
        probe = self.root / "probe.py"
        probe.write_text(textwrap.dedent('''
            import http.client, json, sys
            port = next(a.split("=", 1)[1] for a in sys.argv if a.startswith("-NocturneHelperPort="))
            c = http.client.HTTPConnection("127.0.0.1", int(port), timeout=20)
            c.request("GET", "/ai")
            r = c.getresponse()
            json.dump({"args": sys.argv[2:], "port": port, "ai": r.status, "body": json.loads(r.read())}, open(sys.argv[1], "w"))
        '''))
        game, type(self).game = self.game, probe
        try:
            r, res, log = self.run_launcher("--port", "0")
        finally:
            type(self).game = game
        self.assertEqual(r.returncode, 0, log)
        self.assertEqual(res["ai"], 200)
        self.assertNotIn("error", res["body"])


if __name__ == "__main__":
    unittest.main()
