"""The scripted night for the packaged game (tools/suspect_brain/script.py, tests/make_case_script.py)."""
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from tests import make_case_script as mk, playthrough
from tools.suspect_brain import Engine, script, server
from tools.suspect_brain.providers import make


class TestScript(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.dir = Path(d.name)

    def night(self, rows):
        (self.dir / "s.tsv").write_text("\n".join(rows) + "\n", encoding="utf-8")
        return script.CaseScript(self.dir / "s.tsv", self.dir / "run.tsv")

    def record(self):
        return [l.split("\t") for l in (self.dir / "run.tsv").read_text(encoding="utf-8").splitlines()]

    def test_a_step_is_handed_out_once_and_the_next_waits_for_what_it_expects(self):
        n = self.night([mk.row("look", "C01", expect=["C01"]), mk.row("quit")])
        self.assertEqual(n.next("", []), "script<t>look<t>C01<t><t>")
        self.assertEqual(n.next("", []), "script<t>wait<t><t><t>")
        self.assertEqual(n.next("", ["C01"]), "script<t>quit<t><t><t>")
        self.assertEqual(n.next("", ["C01"]), "script<t>off<t><t><t>")
        self.assertEqual([r[1] for r in self.record()], ["SENT", "OK", "SENT", "OK"])

    def test_patience_runs_out_and_the_step_is_recorded_as_failed(self):
        n = self.night([mk.row("hold", until="ending=The truth", patience=2), mk.row("quit")])
        n.next("", [])
        self.assertIn("wait", n.next("ending=Not proven", []))
        self.assertIn("wait", n.next("ending=Not proven", []))
        self.assertIn("quit", n.next("ending=Not proven", []))
        self.assertEqual([r[1] for r in self.record()], ["SENT", "FAIL", "SENT"])

    def test_what_the_game_reports_is_read_key_by_key(self):
        met = script.CaseScript.met
        step = lambda until: mk.row("hold", until=until).split("\t")
        self.assertTrue(met(step("!title,x=350"), "x=350|with=|result=", []))
        self.assertFalse(met(step("!title"), "x=0|title=1|hassave=false", []))
        self.assertTrue(met(step("ending"), "x=0|ending=Not proven", []))
        self.assertFalse(met(step("ending"), "x=0|ending=", []))

    def test_the_whole_route_is_in_the_two_parts_and_the_second_expects_the_first_half_kept(self):
        r = playthrough.run(make("mock"), out=lambda s: None)
        one, two = mk.build(r["steps"], playthrough.CLOSING)
        done = [l.split("\t")[0] for l in one + two]
        self.assertEqual(sum(v in ("look", "ask", "link") for v in done), len(r["steps"]))
        self.assertEqual(one[-1].split("\t")[0], "quit")
        cont = next(l.split("\t") for l in two if l.startswith("continue"))
        first_half = {g for s in r["steps"][:len(r["steps"]) // 2] for g in s["got"]}
        self.assertEqual(set(cont[4].split(",")), first_half)
        self.assertTrue(all(len(l.split("\t")) == script.FIELDS for l in one + two))


class TestDoor(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.dir = Path(d.name)
        (self.dir / "s.tsv").write_text(mk.row("begin") + "\n", encoding="utf-8")
        for name, value in (("SCRIPT", False), ("PROVIDER", make("mock")), ("GAMES", {})):
            p = mock.patch.object(server, name, value)
            p.start()
            self.addCleanup(p.stop)
        e = mock.patch.dict(os.environ, {script.ENV: str(self.dir / "s.tsv"), "NOCTURNE_SETTINGS_DIR": str(self.dir)})
        e.start()
        self.addCleanup(e.stop)

    def test_with_a_script_named_the_door_hands_out_its_steps(self):
        self.assertEqual(server.script_door({"game": "g1"}, "title=1"), "script<t>begin<t><t><t>")
        self.assertTrue((self.dir / "case_run.tsv").is_file())

    def test_a_released_game_is_told_off_even_with_a_script_named(self):
        with mock.patch.object(server, "RELEASED", True):
            self.assertEqual(server.script_door({"game": "g1"}, ""), "script<t>off<t><t><t>")
        self.assertFalse((self.dir / "case_run.tsv").exists())

    def test_the_test_switches_may_run_only_outside_a_released_game(self):
        self.assertEqual(server.script_door({"ask": "may"}, ""), "script<t>may<t><t><t>")
        with mock.patch.object(server, "RELEASED", True):
            self.assertEqual(server.script_door({"ask": "may"}, ""), "script<t>off<t><t><t>")

    def test_with_no_script_the_door_says_off(self):
        with mock.patch.dict(os.environ, {script.ENV: ""}):
            self.assertEqual(server.script_door({"game": "g1"}, ""), "script<t>off<t><t><t>")


if __name__ == "__main__":
    unittest.main()
