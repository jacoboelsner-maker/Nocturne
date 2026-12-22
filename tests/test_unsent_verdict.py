"""A verdict the game hung up on is handed over at the next accusation request (server.py, /bp/accuse)."""
import unittest
from unittest import mock

from tools.suspect_brain import server


class Engine:
    def __init__(self):
        import threading
        self.busy = threading.Lock()
        self.state = None


class Handler(server.Handler if hasattr(server, "Handler") else object):
    def __init__(self):                                     # no socket: only the pieces _bp touches
        self.sent, self.fail = [], False

    def _text(self, text, code=200):
        if self.fail:
            raise ConnectionAbortedError(10053, "hung up")
        self.sent.append(text)


@unittest.skipUnless(hasattr(server, "Handler"), "the helper's request handler is not named Handler")
class Unsent(unittest.TestCase):
    def run_once(self, h, engine, answers):
        with mock.patch.object(server, "game", lambda *a, **k: engine), \
             mock.patch.object(Handler, "_bp_change", lambda self, url, q, text, e: answers.pop(0)), \
             mock.patch.object(server.clock, "last_call", lambda s: False):
            from urllib.parse import urlparse
            return h._bp(urlparse("/bp/accuse?game=g&accused=enzo"), b"because")

    def test_a_verdict_that_could_not_be_sent_is_sent_next_time_and_not_judged_again(self):
        engine, answers = Engine(), ["verdict\ttruth\tThe truth\ttext\t0", "refused\tthe case is closed"]
        h = Handler(); h.fail = True
        self.run_once(h, engine, answers)
        self.assertEqual(engine.unsent_verdict.split("\t")[0], "verdict")
        h.fail = False
        self.run_once(h, engine, answers)
        self.assertEqual(h.sent, ["verdict\ttruth\tThe truth\ttext\t0"])
        self.assertEqual(len(answers), 1)                   # the judge was not asked a second time
        self.assertIsNone(engine.unsent_verdict)


if __name__ == "__main__":
    unittest.main()
