"""The plain-text door the Unreal game uses (tools/suspect_brain/bridge.py), on the scripted stand-in."""
import json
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

    def test_the_test_doors_never_open_in_a_released_folder(self):
        """/give hands the player any clue and --stub starts a night holding some. Both are for tests.
        Where the bundle's RELEASED file is, neither works, whatever switched them on."""
        import json
        from unittest import mock
        server = self.server
        give = json.dumps({"game": "r1", "items": ["C05", "T1"]}).encode()
        self.assertEqual(self.call("/give", give)[0], 404)                  # off unless asked for
        with mock.patch.object(server, "TEST_ROUTES", True), mock.patch.object(server, "STUBS", ["C12"]):
            self.assertEqual(self.call("/give", give)[0], 200)              # the automated tests' door
            self.assertTrue(server.game("r1").state.has("C05"))
            self.assertTrue(server.game("r2").state.has("C12"))
            with mock.patch.object(server, "RELEASED", True):
                self.assertFalse(server.test_doors())
                self.assertEqual(server.stub_items(), [])
                give = json.dumps({"game": "r3", "items": ["C05", "T1"]}).encode()
                self.assertEqual(self.call("/give", give)[0], 404)
                self.assertFalse(server.game("r3").state.has("C05"))
                self.assertFalse(server.game("r3").state.has("C12"))

    def test_silence_at_six_through_both_doors(self):
        """D40: the game's plain-text door wants POST; the answer carries no pillar."""
        from tools.suspect_brain import clock
        self.assertEqual(self.call("/bp/silence?game=s1")[0], 405)
        # D56: before six it ends nothing, through either door
        early = self.call("/bp/silence?game=s1", body=b"")[1].split(bridge.FIELD)
        self.assertEqual(early, ["refused", self.server.NOT_SIX])
        early = json.loads(self.call("/silence", body=json.dumps({"game": "s2"}).encode(), headers={"Content-Type": "application/json"})[1])
        self.assertEqual(early, {"ok": False, "why": self.server.NOT_SIX})
        for name in ("s1", "s2"):
            self.assertFalse(self.server.GAMES[name].state.case_closed)
            self.server.GAMES[name].state.clock = float(clock.LAST_CALL)
        status, text = self.call("/bp/silence?game=s1", body=b"")
        self.assertEqual((status, text.split(bridge.FIELD)[:2]), (200, ["verdict", "silence"]))
        self.assertEqual(self.call("/bp/silence?game=s1", body=b"")[1].split(bridge.FIELD)[0], "refused")
        status, text = self.call("/silence", body=json.dumps({"game": "s2"}).encode(), headers={"Content-Type": "application/json"})
        answer = json.loads(text)
        self.assertEqual((status, answer["outcome"], answer["ending"]), (200, "silence", "NOT_ENOUGH"))
        self.assertNotIn("pillars", answer)

    def test_a_negative_length_is_refused_not_waited_on(self):
        import socket
        for path in ("/turn", "/bp/observe?item=C01"):
            with socket.create_connection(("127.0.0.1", self.httpd.server_port), timeout=5) as s:
                s.sendall(f"POST {path} HTTP/1.0\r\nHost: 127.0.0.1\r\nContent-Length: -1\r\n\r\n".encode())
                self.assertIn(b" 400 ", s.recv(200).split(b"\r\n")[0], path)       # answered while the caller is still connected

    def test_only_a_change_makes_a_night_and_the_one_in_use_is_never_dropped(self):
        import json
        for n in range(20):                                                          # looking makes nothing
            self.assertEqual(self.call(f"/bp/case?game=look{n}")[0], 200)
            self.assertEqual(self.call(f"/state?game=look{n}")[0], 200)
            self.assertEqual(self.call(f"/bp/hint?game=look{n}&on=entry", b"")[0], 200)
        self.assertEqual(self.server.GAMES, {})
        self.assertEqual(self.call("/bp/observe?game=mine&item=C01", b"")[0], 200)    # the player's night
        mine = self.server.GAMES["mine"]
        for n in range(self.server.MAX_GAMES + 5):
            self.call(f"/bp/observe?game=other{n}&item=C01", b"")
            self.assertEqual(self.call("/bp/items?game=mine")[0], 200)               # still being used
        self.assertEqual(len(self.server.GAMES), self.server.MAX_GAMES)
        self.assertIs(self.server.GAMES["mine"], mine)                                # the night used longest ago goes, not this one
        self.assertIn("C01", self.call("/bp/items?game=mine")[1])
        self.assertNotIn("other0", self.server.GAMES)
        import threading
        held, release = threading.Event(), threading.Event()
        def turn():                                                                  # and never a night in the middle of a turn
            with mine.busy:
                held.set()
                release.wait(10)
        threading.Thread(target=turn, daemon=True).start()
        held.wait(5)
        for n in range(self.server.MAX_GAMES + 2):
            self.server.game(f"more{n}")
        release.set()
        self.assertIs(self.server.GAMES.get("mine"), mine)
        self.assertEqual(self.call("/bp/case?game=" + "x" * 65)[0], 400)
        self.assertEqual(self.call("/state?game=" + "x" * 65)[0], 400)
        self.assertEqual(self.call("/observe", json.dumps({"game": ["a"], "item": "C01"}).encode())[0], 400)
        self.assertEqual(self.call("/bp/nothing?game=mine", b"")[0], 404)

    def test_a_turn_with_odd_evidence_still_answers(self):
        import json
        status, text = self.call("/turn", json.dumps({"game": "g", "suspect": "lucia", "text": "Good evening.", "present": "C01"}).encode())
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(text.splitlines()[-1])["type"], "done")
        status, text = self.call("/turn", json.dumps({"game": "g", "suspect": "lucia", "text": "And now?", "present": [7, None, "nope", "C01"]}).encode())
        self.assertEqual((status, json.loads(text.splitlines()[-1])["type"]), (200, "done"))

    def slow(self, seconds=1.2):
        """A stand-in model that takes its time, so a real turn is still running when the next request arrives."""
        import time
        from tools.suspect_brain.providers.mock import MockProvider
        class Slow(MockProvider):
            def stream(self, request):
                time.sleep(seconds)
                yield from super().stream(request)
        self.server.PROVIDER = Slow()

    def test_a_real_turn_holds_the_night_reads_go_on_and_changes_wait(self):
        import time
        self.slow()
        self.call("/bp/observe?game=n&item=C01", b"")
        t0 = time.monotonic()
        status, turn = self.call("/bp/turn?game=n&suspect=lucia", b"Where were you at a quarter to eleven?")
        self.assertEqual(status, 200)
        time.sleep(0.15)
        self.assertTrue(self.server.GAMES["n"].turn_running)
        self.assertEqual(self.call("/bp/turn?game=n&suspect=nico", b"And you?")[0], 409)   # one turn at a time, not a queue of threads
        for path in ("/bp/items?game=n", "/bp/entries?game=n", "/bp/case?game=n", "/state?game=n"):
            self.assertEqual(self.call(path)[0], 200, path)
        self.assertEqual(self.call("/bp/hint?game=n&on=entry", b"")[0], 200)
        self.assertLess(time.monotonic() - t0, 1.0)                                  # none of those waited for the turn
        self.assertEqual(self.call("/bp/observe?game=n&item=C02", b"")[0], 200)      # a change does
        self.assertGreaterEqual(time.monotonic() - t0, 1.0)
        for _ in range(100):
            if self.call(f"/bp/poll?turn={turn}&from=0")[1].startswith("next<t>") and "<t>1" in self.call(f"/bp/poll?turn={turn}&from=0")[1].split("<br>")[0]:
                break
            time.sleep(0.05)
        self.assertFalse(self.server.GAMES["n"].turn_running)
        self.assertEqual(self.call("/bp/turn?game=n&suspect=nico", b"And you?")[0], 200)

    def test_both_doors_can_accuse_at_once_without_hanging(self):
        import json
        import threading
        self.call("/bp/observe?game=a&item=C01", b"")
        out = []
        calls = [lambda: out.append(self.call("/bp/accuse?game=a&accused=nico", b"He did it.")),
                 lambda: out.append(self.call("/accuse", json.dumps({"game": "a", "accused": "nico", "text": "He did it."}).encode())),
                 lambda: out.append(self.call("/bp/link?game=a&a=C01&b=C02", b""))]
        threads = [threading.Thread(target=c, daemon=True) for c in calls * 3]
        for t in threads:
            t.start()
        for t in threads:
            t.join(10)
        self.assertEqual(len(out), 9)                                                # all nine answered: no lock order to get wrong
        self.assertEqual({status for status, _ in out}, {200})

    def test_a_read_during_changes_never_fails(self):
        import threading
        from tools.suspect_brain import case_data as case
        self.call("/bp/observe?game=r&item=C01", b"")
        engine, stop, bad = self.server.GAMES["r"], threading.Event(), []
        def churn():                                                                 # the notebook grows and shrinks under the reader
            items = [i for i in case.ITEMS][:12]
            while not stop.is_set():
                engine.grant(*items)
                for i in items:
                    engine.state.notebook.pop(i, None)
                stop.wait(0.0005)
        t = threading.Thread(target=churn, daemon=True)
        t.start()
        try:
            for _ in range(40):
                for path in ("/bp/items?game=r", "/bp/entries?game=r", "/state?game=r"):
                    status = self.call(path)[0]
                    if status != 200:
                        bad.append((path, status))
        finally:
            stop.set()
            t.join(5)
        self.assertEqual(bad, [])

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
            self.assertNotIn("someone", text)                                        # Windows' own words stay out of the answer
            status, text = self.call("/ai")
            self.assertEqual(status, 500)
            self.assertNotIn("someone", text)
            class WontSave(keystore.MemoryStore):
                def set(self, service, key):
                    raise OSError("Windows could not save the key (error 5) C:\\Users\\someone")
            from tools.suspect_brain import bridge
            ai = PlayerAI(store=WontSave(), settings_path=Path(d) / "ai_settings.json", factory=lambda *a, **k: self.server.make("mock"))
            text = bridge.save_key(ai, "grok", "xai-0123456789abcdef", None)
            self.assertEqual(text.split("<t>")[0], "error")
            self.assertNotIn("someone", text)


if __name__ == "__main__":
    unittest.main()
