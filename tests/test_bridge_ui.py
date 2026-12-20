"""Tests for the plain-text routes behind the screens in docs/UI_SPEC.md: the
notebook as rows with "Ask about" lines, connecting two lines, confronting
with a note, the accusation, and the key screen's services, test, select and
forget. Stand-in model and an in-memory key store: no real service, no real key.

    python -m unittest tests.test_bridge_ui -v
"""
import tempfile
import threading
import time
import unittest
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

from tests import accusations as prepared
from tools.suspect_brain import Engine, bridge, bridge_ui, case_data as case, graph, keystore, server
from tools.suspect_brain.leads import LEADS, WHO
from tools.suspect_brain.player_ai import PlayerAI
from tools.suspect_brain.providers.mock import MockProvider

TRUTH = f"{prepared.WHEN} {prepared.HOW} {prepared.WHY}"
KEY = "sk-ant-SECRET-0123456789abcdef"


class OneWord:
    """A stand-in service that accepts any key and says one word."""
    service, model = "Stand-in", "stand-in"

    def stream(self, request):
        yield "Yes"


def rows(text):
    return [r.split(bridge.FIELD) for r in text.split(bridge.ROW)]


class Leads(unittest.TestCase):
    def test_every_lead_names_a_real_entry_and_a_real_person(self):
        for item, leads in LEADS.items():
            self.assertIn(item, case.ITEMS)
            for who, subject in leads:
                self.assertIn(who, WHO)
                self.assertTrue(subject.strip())

    def test_no_lead_names_a_conclusion(self):
        """An "Ask about" line points at a person and a subject, never at the answer."""
        for leads in LEADS.values():
            for _, subject in leads:
                for word in ("killed", "killer", "murder", "strangl", "guilty", "did it", "cuoio nero", "sold"):
                    self.assertNotIn(word, subject.lower())

    def test_a_contradiction_points_only_at_the_person_it_contradicts(self):
        for item in ("X_CIGARETTE", "X_SCENT", "X_ILL", "X_GOLD"):
            self.assertEqual({w for w, _ in LEADS[item]}, {"enzo"})
        self.assertEqual({w for w, _ in LEADS["X_LUCIA"]}, {"lucia"})


class NotebookRows(unittest.TestCase):
    def setUp(self):
        self.e = Engine(MockProvider())

    def test_empty_notebook(self):
        self.assertEqual(rows(bridge_ui.entries(self.e)), [["count", "0"]])

    def test_rows_carry_tab_label_and_leads(self):
        self.e.observe("C01")
        self.e.grant("T1", "L1", "E1", "C16")
        self.e.link("E1", "C16")
        got = {r[1]: r for r in rows(bridge_ui.entries(self.e))[1:]}
        self.assertEqual(rows(bridge_ui.entries(self.e))[0], ["count", "6"])
        self.assertEqual(got["C01"][3:5], ["villa", "Seen in the parlor"])
        self.assertIn("Enzo: Who knew the schedule?", got["C01"][9])
        self.assertEqual(got["T1"][3:5], ["nico", "Nico Serra"])
        self.assertEqual(got["L1"][3:5], ["lucia", "Lucia Vale, admitted"])
        self.assertEqual(got["E1"][3:5], ["enzo", "Enzo Rinaldi, a new story"])
        self.assertEqual(got["X_CIGARETTE"][3:5], ["mine", "My reasoning: a contradiction"])
        for r in got.values():
            self.assertEqual(len(r), 10, r)          # every row has every field, even when empty

    def test_every_item_in_the_case_files_under_a_tab(self):
        self.e.grant(*case.ITEMS)
        for r in rows(bridge_ui.entries(self.e))[1:]:
            self.assertIn(r[3], ("lucia", "nico", "enzo", "villa", "mine"), r)
            self.assertTrue(r[4])
            self.assertNotIn("\n", "".join(r))


class Connect(unittest.TestCase):
    def setUp(self):
        self.e = Engine(MockProvider())
        self.e.grant("E1", "C16", "C01")

    def test_a_good_pair_writes_a_line(self):
        r = rows(bridge_ui.link(self.e, "C16", "E1"))[0]
        self.assertEqual(r[:3], ["linked", "X_CIGARETTE", "contradiction"])
        self.assertEqual(r[5], "1")
        self.assertIn("Enzo:", r[6])
        self.assertEqual(rows(bridge_ui.link(self.e, "E1", "C16"))[0][5], "0")     # again: nothing new

    def test_a_wrong_pair_says_nothing_about_why(self):
        for a, b in (("E1", "C01"), ("E1", "E1"), ("E1", "NOPE"), ("", "")):
            self.assertEqual(rows(bridge_ui.link(self.e, a, b)), [["none", bridge_ui.NO_LINK]])


class Accuse(unittest.TestCase):
    def setUp(self):
        self.e = Engine(MockProvider())
        graph.play(self.e)

    def test_verdict_row_shows_the_ending_and_nothing_else(self):
        r = rows(bridge_ui.accuse(self.e, "enzo", TRUTH, "C12,NOPE"))
        self.assertEqual(r, [["verdict", "truth", "THE_TRUTH", "0"]])
        self.assertEqual(rows(bridge_ui.accuse(self.e, "enzo", TRUTH, "")), [["closed", "THE_TRUTH"]])
        self.assertEqual(rows(bridge_ui.case_status(self.e)), [["case", "1", "1", "THE_TRUTH"]])

    def test_too_short_is_not_an_attempt(self):
        self.assertEqual(rows(bridge_ui.accuse(self.e, "enzo", "It was him.", "")), [["short", bridge_ui.TOO_SHORT]])
        self.assertEqual(rows(bridge_ui.case_status(self.e)), [["case", "0", "0", "none"]])

    def test_not_enough_allows_one_more(self):
        weak = "Enzo did it because I do not like him at all."
        self.assertEqual(rows(bridge_ui.accuse(self.e, "enzo", weak, "")), [["verdict", "not_enough", "NOT_ENOUGH", "1"]])
        self.assertEqual(rows(bridge_ui.accuse(self.e, "enzo", weak, "")), [["verdict", "not_enough", "NOT_ENOUGH", "0"]])

    def test_the_wrong_person(self):
        self.assertEqual(rows(bridge_ui.accuse(self.e, "lucia", TRUTH, "")), [["verdict", "wrong_person", "WRONG_LUCIA", "0"]])
        self.assertEqual(rows(bridge_ui.case_status(self.e))[0][3], "WRONG_LUCIA")


class OverHttp(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.store = keystore.MemoryStore()
        self.ai = PlayerAI(store=self.store, settings_path=Path(d.name) / "s.json", factory=lambda name, **kw: OneWord())
        server.GAMES.clear()
        server.PROVIDER = MockProvider()
        self.httpd = ThreadingHTTPServer(("127.0.0.1", 0), server.Handler)
        threading.Thread(target=self.httpd.serve_forever, daemon=True).start()
        self.addCleanup(self.httpd.server_close)
        self.addCleanup(self.httpd.shutdown)

    def call(self, path, body=None, method=None):
        req = urllib.request.Request(f"http://127.0.0.1:{self.httpd.server_port}{path}",
                                     data=None if body is None else body.encode(), method=method)
        try:
            with urllib.request.urlopen(req, timeout=5) as resp:
                text, code = resp.read().decode(), resp.status
        except urllib.error.HTTPError as err:
            text, code = err.read().decode(), err.code
        self.assertNotIn(KEY, text)
        return code, text

    def test_notebook_link_and_accuse(self):
        graph.play(server.game("g"))
        code, text = self.call("/bp/entries?game=g")
        self.assertEqual(code, 200)
        self.assertEqual(int(rows(text)[0][1]), len(rows(text)) - 1)
        self.assertEqual(self.call("/bp/link?game=g&a=C01&b=C02", "")[1].split(bridge.FIELD)[0], "linked")
        self.assertEqual(self.call("/bp/link?game=g&a=C01&b=C05", "")[1], "none<t>" + bridge_ui.NO_LINK)
        self.assertTrue(self.call("/bp/shown?game=g&suspect=lucia")[1].startswith("shown"))
        self.assertEqual(self.call("/bp/accuse?game=g&accused=enzo&attached=C12", TRUTH)[1], "verdict<t>truth<t>THE_TRUTH<t>0")
        self.assertEqual(self.call("/bp/case?game=g")[1], "case<t>1<t>1<t>THE_TRUTH")

    def test_changing_routes_refuse_get(self):
        for path in ("/bp/link?game=g&a=C01&b=C02", "/bp/accuse?game=g&accused=enzo", "/bp/test?service=claude",
                     "/bp/select?service=claude", "/bp/forget?service=claude"):
            self.assertEqual(self.call(path)[0], 405, path)

    def test_confronting_with_a_note_over_the_door(self):
        e = server.game("c")
        e.grant("T1")
        code, turn = self.call("/bp/turn?game=c&suspect=lucia&present=T1", "What do you say to this?")
        self.assertEqual(code, 200)
        for _ in range(100):
            if rows(self.call(f"/bp/poll?turn={turn}&from=0")[1])[0][2] == "1":
                break
            time.sleep(0.05)
        self.assertIn("T1", e.state.suspects["lucia"].shown)
        self.assertTrue(e.state.has("L1"))                       # the confrontation cracked her first layer
        self.assertEqual(self.call("/bp/shown?game=c&suspect=lucia")[1], "shown<t>T1")

    def test_key_screen_routes(self):
        server.PROVIDER = self.ai
        r = rows(self.call("/bp/services")[1])
        self.assertEqual(r[0][:2], ["ready", "0"])
        self.assertEqual([x[1] for x in r[1:]], ["claude", "openai", "grok", "gemini"])
        for x in r[1:]:
            self.assertEqual(len(x), 13, x)
            self.assertTrue(x[9].startswith("about $") or x[9] == "free daily allowance", x)
        self.assertEqual(r[4][12], "1")                          # Gemini carries the Free tag
        # a typed key is tested and not saved
        self.assertTrue(self.call("/bp/test?service=claude&model=fast", KEY)[1].startswith("ok<t>Connected"))
        self.assertIsNone(self.store.get("claude"))
        # a key for another service is caught before any call
        self.assertTrue(self.call("/bp/test?service=grok", KEY)[1].startswith("error<t>"))
        # saving goes through the existing route; then select and forget answer with the services
        self.assertTrue(self.call("/bp/key?service=claude&model=fast", KEY)[1].startswith("ok"))
        r = rows(self.call("/bp/select?service=claude&model=best", "")[1])
        self.assertEqual((r[0][1], r[1][4], r[1][5], r[1][6]), ("1", "1", "····cdef", "best"))
        r = rows(self.call("/bp/forget?service=claude", "")[1])
        self.assertEqual((r[0][1], r[1][4]), ("0", "0"))

    def test_fixed_provider_answers_ready(self):
        self.assertEqual(self.call("/bp/services")[1], "ready<t>1<t>fixed<t>fixed")


if __name__ == "__main__":
    unittest.main()
