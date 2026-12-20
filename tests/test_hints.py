"""The three teaching lines (tools/suspect_brain/hints.py): each shown once, at its own moment, with the
player's own key in front. The words are the story's (data/story/scenes.json); nothing is added here.

    python -m unittest tests.test_hints -v
"""
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

from tools import story
from tools.suspect_brain import server
from tools.suspect_brain.hints import Hints, SECONDS
from tools.suspect_brain.settings import Settings


class Rules(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.path = Path(d.name) / "Nocturne" / "hints_shown.json"
        self.h = Hints(self.path)
        self.keys = {"key_interact": "F", "key_notebook": "Tab"}

    def test_each_line_is_shown_once_at_its_moment_with_the_players_key(self):
        by_when = {p["when"]: p for p in story.hints()}
        a = self.h.on("thing", 0, self.keys).split("<t>")
        self.assertEqual(a, ["hint", by_when["near_thing"]["id"], "F", by_when["near_thing"]["text"], str(SECONDS)])
        self.assertEqual(self.h.on("thing", 0, self.keys), "")                           # once
        self.assertEqual(self.h.on("person", 0, self.keys).split("<t>")[1:3], [by_when["near_person"]["id"], "F"])
        self.assertEqual(self.h.on("entry", 1, self.keys), "")                           # one line cannot be joined to anything
        self.assertEqual(self.h.on("entry", 2, self.keys).split("<t>")[1:3], [by_when["two_entries"]["id"], "Tab"])
        for event in ("thing", "person", "entry", "nonsense", ""):
            self.assertEqual(self.h.on(event, 9, self.keys), "")                         # three lines and no more

    def test_a_player_is_taught_once_on_this_pc_and_a_bad_file_teaches_again(self):
        self.assertTrue(self.h.on("person"))
        self.assertEqual(Hints(self.path).on("person"), "")
        self.assertTrue(Hints(self.path).on("thing"))
        for bad in ("not json", '{"a": 1}', "[1, null]"):
            self.path.write_text(bad, encoding="utf-8")
            self.assertTrue(Hints(self.path).on("person"), bad)
        blocked = self.path.parent / "file"
        blocked.write_text("x", encoding="utf-8")
        h = Hints(blocked / "inside" / "hints_shown.json")                               # a folder that cannot be written
        self.assertTrue(h.on("person"))
        self.assertEqual(h.on("person"), "")


class Door(unittest.TestCase):
    def test_the_hint_route(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        server.HINTS = Hints(Path(d.name) / "hints_shown.json")
        server.SETTINGS = Settings(Path(d.name) / "settings.json")
        self.addCleanup(setattr, server, "HINTS", None)
        self.addCleanup(setattr, server, "SETTINGS", None)
        self.addCleanup(server.GAMES.pop, "hint-test", None)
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

        self.assertEqual(call("/bp/hint?game=hint-test&on=thing")[0], 405)               # it changes what is remembered: POST
        self.assertEqual(call("/bp/hint?game=hint-test&on=thing", b"", {"Origin": "http://example.com"})[0], 403)
        server.SETTINGS.bind("interact", "F")
        status, text = call("/bp/hint?game=hint-test&on=thing", b"")
        self.assertEqual((status, text.split("<t>")[0], text.split("<t>")[2]), (200, "hint", "F"))
        self.assertEqual(call("/bp/hint?game=hint-test&on=thing", b""), (200, ""))
        self.assertEqual(call("/bp/hint?game=hint-test&on=entry", b""), (200, ""))       # a new game's notebook is empty


if __name__ == "__main__":
    unittest.main()
