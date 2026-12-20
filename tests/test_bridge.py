"""The plain-text door the Unreal game uses (tools/suspect_brain/bridge.py), on the scripted stand-in."""
import time
import unittest

from tools.suspect_brain import bridge
from tools.suspect_brain.engine import Engine
from tools.suspect_brain.providers import make


def rows(text):
    return [r.split(bridge.FIELD) for r in text.split(bridge.ROW)]


class Bridge(unittest.TestCase):
    def setUp(self):
        self.engine = Engine(make("mock"))

    def ask(self, suspect, text, present=()):
        turn = bridge.start_turn(self.engine, suspect, text, present)
        for _ in range(200):
            out = rows(bridge.poll(turn, 0))
            if out[0][2] == "1":
                return out
            time.sleep(0.02)
        self.fail("the turn never finished")

    def test_fields_cannot_carry_separators(self):
        self.assertEqual(bridge.line("say", "a<t>b<BR>c <T> d"), "say<t>a b c d")

    def test_a_turn_arrives_as_rows_and_ends(self):
        out = self.ask("lucia", "Did anything odd happen at dinner?")
        kinds = [r[0] for r in out]
        self.assertEqual(kinds[0], "next")
        self.assertIn("say", kinds)
        self.assertIn(["note", "C04"], [r[:2] for r in out])

    def test_an_unknown_turn_is_a_problem_not_a_hang(self):
        out = rows(bridge.poll("nope", 0))
        self.assertEqual((out[0][2], out[1][0]), ("1", "problem"))

    def test_the_notebook_lists_what_is_held(self):
        self.assertEqual(bridge.items(self.engine), "none")
        self.engine.grant("T1", "C09")
        got = rows(bridge.items(self.engine))
        self.assertEqual([r[1] for r in got], ["T1", "C09"])
        self.assertTrue(all(r[0] == "item" and len(r) == 6 for r in got))   # the sixth field is the "Ask about" leads (D27)

    def test_presenting_a_held_clue_cracks_her_without_naming_it(self):
        self.engine.grant("T1")
        out = self.ask("lucia", "Explain this.", ["T1"])
        self.assertIn(["note", "L1"], [r[:2] for r in out])

    def test_presenting_a_clue_not_held_does_nothing(self):
        out = self.ask("lucia", "Explain this.", ["T1"])
        self.assertNotIn("L1", [r[1] for r in out if r[0] == "note"])

    def test_linking(self):
        self.engine.grant("C13", "C04", "C01")
        good = rows(bridge.link(self.engine, "C13", "C04"))[0]
        self.assertEqual(good[:3], ["link", "1", "D_NOTE"])
        self.assertEqual(rows(bridge.link(self.engine, "C13", "C01"))[0][:2], ["link", "0"])
        self.assertEqual(rows(bridge.link(self.engine, "C13", "C99"))[0][:2], ["link", "0"])
        self.assertIn("D_NOTE", [r[1] for r in rows(bridge.items(self.engine))])

    def test_an_accusation_with_no_reasons_is_refused_and_not_counted(self):
        self.assertEqual(rows(bridge.accuse(self.engine, "enzo", ""))[0][0], "refused")
        self.assertEqual(self.engine.state.accusations, [])

    def test_accusing_the_wrong_person_gives_their_ending(self):
        out = rows(bridge.accuse(self.engine, "lucia", "Lucia strangled him with the red scarf at a quarter to eleven for the money."))[0]
        self.assertEqual(out[0], "verdict")
        self.assertEqual(out[2], "The wrong person")
        self.assertIn("Lucia", out[3])



class ServerHardening(unittest.TestCase):
    """Found in the review of the server as it stands on main (2026-12-20): each was a way for one odd
    request, or one odd file, to hang, grow or stop the helper."""
    def setUp(self):
        import threading
        from http.server import ThreadingHTTPServer
        from tools.suspect_brain import server
        from tools.suspect_brain.providers.mock import MockProvider
        self.server = server
        old = (server.PROVIDER, server.GAMES)
        server.PROVIDER, server.GAMES = MockProvider(), {}
        self.addCleanup(lambda: (setattr(server, "PROVIDER", old[0]), setattr(server, "GAMES", old[1])))
        self.httpd = ThreadingHTTPServer(("127.0.0.1", 0), server.Handler)
        threading.Thread(target=self.httpd.serve_forever, daemon=True).start()
        self.addCleanup(self.httpd.server_close)
        self.addCleanup(self.httpd.shutdown)

    def call(self, path, body=None, headers=None):
        import urllib.error
        import urllib.request
        req = urllib.request.Request(f"http://127.0.0.1:{self.httpd.server_port}{path}", data=body, headers=headers or {})
        try:
            with urllib.request.urlopen(req, timeout=5) as r:
                return r.status, r.read().decode()
        except urllib.error.HTTPError as e:
            return e.code, e.read().decode()

    def test_a_negative_length_is_refused_not_waited_on(self):
        import socket
        for path in ("/turn", "/bp/observe?item=C01"):
            with socket.create_connection(("127.0.0.1", self.httpd.server_port), timeout=5) as s:
                s.sendall(f"POST {path} HTTP/1.0\r\nHost: 127.0.0.1\r\nContent-Length: -1\r\n\r\n".encode())
                self.assertIn(b" 400 ", s.recv(200).split(b"\r\n")[0], path)       # answered while the caller is still connected

    def test_old_nights_are_dropped_and_a_night_needs_a_plain_name(self):
        for n in range(self.server.MAX_GAMES + 5):
            self.assertEqual(self.call(f"/bp/case?game=night{n}")[0], 200)
        self.assertEqual(len(self.server.GAMES), self.server.MAX_GAMES)
        self.assertIn(f"night{self.server.MAX_GAMES + 4}", self.server.GAMES)       # the newest is kept
        self.assertEqual(self.call("/bp/case?game=" + "x" * 65)[0], 400)
        self.assertEqual(self.call("/state?game=" + "x" * 65)[0], 400)
        import json
        self.assertEqual(self.call("/observe", json.dumps({"game": ["a"], "item": "C01"}).encode())[0], 400)

    def test_a_turn_with_odd_evidence_still_answers(self):
        import json
        status, text = self.call("/turn", json.dumps({"game": "g", "suspect": "lucia", "text": "Good evening.", "present": "C01"}).encode())
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(text.splitlines()[-1])["type"], "done")
        status, text = self.call("/turn", json.dumps({"game": "g", "suspect": "lucia", "text": "And now?", "present": [7, None, "nope", "C01"]}).encode())
        self.assertEqual((status, json.loads(text.splitlines()[-1])["type"]), (200, "done"))

    def test_the_notebook_opens_while_a_suspect_is_answering_and_changes_wait(self):
        import threading
        import time
        engine = self.server.game("busy")
        release = threading.Event()
        def hold():
            with engine.busy:
                release.wait(5)
        threading.Thread(target=hold, daemon=True).start()
        time.sleep(0.1)
        t0 = time.monotonic()
        self.assertEqual(self.call("/bp/entries?game=busy")[0], 200)                # a read does not wait for the turn
        self.assertLess(time.monotonic() - t0, 2)
        done = []
        threading.Thread(target=lambda: done.append(self.call("/bp/observe?game=busy&item=C01", b"")), daemon=True).start()
        time.sleep(0.5)
        self.assertEqual(done, [])                                                   # a change does
        release.set()
        for _ in range(50):
            if done:
                break
            time.sleep(0.1)
        self.assertEqual(done[0][0], 200)

    def test_a_key_is_never_stored_under_a_service_that_is_not_ours(self):
        from tools.suspect_brain import keystore
        from tools.suspect_brain.player_ai import PlayerAI
        import tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as d:
            store = keystore.MemoryStore()
            ai = PlayerAI(store=store, settings_path=Path(d) / "ai_settings.json")
            for bad in ("nowhere", "", "../x"):
                with self.assertRaises((ValueError, KeyError)):
                    ai.save(bad, "sk-test-0123456789abcdef")
            self.assertEqual(store._keys, {})
            # a settings file someone edited by hand must not stop the game from starting
            for text in ('{"service": ["claude"], "models": ["fast"]}', '{"models": {"claude": ["fast"], "grok": 3}}', '[]', 'x'):
                (Path(d) / "ai_settings.json").write_text(text, encoding="utf-8")
                ai = PlayerAI(store=store, settings_path=Path(d) / "ai_settings.json")
                self.assertEqual((ai.service, ai.models), (None, {}), text)

    def test_a_key_store_that_fails_is_an_error_line_not_a_dropped_connection(self):
        from tools.suspect_brain import keystore
        from tools.suspect_brain.player_ai import PlayerAI
        import tempfile
        from pathlib import Path
        class Broken(keystore.MemoryStore):
            def get(self, service):
                raise OSError("Windows could not read the key (error 5) C:\\Users\\someone")
        with tempfile.TemporaryDirectory() as d:
            self.server.PROVIDER = PlayerAI(store=Broken(), settings_path=Path(d) / "ai_settings.json")
            status, text = self.call("/bp/services")
            self.assertEqual((status, text.split("<t>")[0]), (200, "error"))
            status, text = self.call("/ai")
            self.assertEqual(status, 500)
            self.assertNotIn("someone", text)                                        # Windows' own words stay out of the answer


if __name__ == "__main__":
    unittest.main()
