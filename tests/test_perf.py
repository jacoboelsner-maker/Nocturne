"""Sharing the graphics card between the game and the suspects' model, and the
frame record. No graphics card, no model and no game run here: this proves the
sums, what the helper tells the game, and what is written down and read back.
Whether frames really hold while a suspect answers is for the PC
(docs/release/PERF_MEASURE_ON_PC.md).

    python -m unittest tests.test_perf
"""
from __future__ import annotations

import os
import re
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from tools.suspect_brain import frames, local_setup, server, vram
from tools.suspect_brain.providers.ollama import MODELS, OllamaProvider, choose
from tools.suspect_brain.settings import Settings

ROOT = Path(__file__).resolve().parents[1]
BIG, MID, SMALL = (m["id"] for m in MODELS)


class Budget(unittest.TestCase):
    def test_the_measured_pc_has_room_for_the_big_model_and_a_twelve_gb_card_does_not(self):
        room = vram.room_for_model(16303 / 1024)
        self.assertGreaterEqual(room, 9074 / 1024)                   # what gemma4:12b was measured to hold
        self.assertLess(vram.room_for_model(12), 9074 / 1024)
        self.assertIsNone(vram.room_for_model(None))
        self.assertEqual(choose([], 16303 / 1024)["model"], BIG)
        self.assertEqual(choose([], 12)["model"], SMALL)

    def test_the_big_models_figure_is_the_measured_one(self):
        self.assertAlmostEqual(MODELS[0]["vram_gb"], 9074 / 1024, delta=0.1)
        self.assertEqual([m["id"] for m in MODELS], sorted((m["id"] for m in MODELS), key=lambda i: -next(
            m["vram_gb"] for m in MODELS if m["id"] == i)))            # best first is biggest first

    def test_other_programs_are_counted_for_what_they_hold_and_our_own_model_is_not(self):
        total = 16303 / 1024
        self.assertEqual(vram.room_for_model(total, 1.0), vram.room_for_model(total))      # never less than the desktop's share
        # the game already at the title when the helper looks: its share is inside what is in use, not on top of it
        self.assertEqual(vram.room_for_model(total, 4203 / 1024), vram.room_for_model(total))
        self.assertGreaterEqual(vram.room_for_model(total, 4203 / 1024), 9074 / 1024)
        self.assertLess(vram.room_for_model(total, 8.0), 9074 / 1024)                      # 8 GB held by others: the big one is out
        # the first hand test: editor and tests held 14.8 GB before the game started
        crowded = vram.room_for_model(total, 14837 / 1024)
        self.assertLess(crowded, 1.0)                                # no model fits in what was left
        self.assertTrue(choose([], total, room_gb=crowded)["tight"])
        self.assertEqual(choose([BIG], total, room_gb=crowded), {**choose([BIG], total), "tight": True})
        # the same reading when 8.9 GB of it is the model Ollama already holds for us
        self.assertEqual(vram.room_for_model(total, 1.4 + 8.9, 8.9), vram.room_for_model(total))

    def test_the_games_share_can_be_replaced_by_a_measurement(self):
        with mock.patch.dict(os.environ, {"NOCTURNE_GAME_VRAM_GB": "6.5"}):
            self.assertAlmostEqual(vram.room_for_model(16), 16 - vram.DESKTOP_GB - 6.5 - vram.MARGIN_GB, places=2)
        with mock.patch.dict(os.environ, {"NOCTURNE_GAME_VRAM_GB": "a lot"}):
            self.assertEqual(vram.game_gb(), vram.GAME_GB)

    def test_textures_are_only_limited_when_the_card_is_short(self):
        self.assertEqual(vram.game_cmds(16303 / 1024, 8.9), [])        # the measured PC: no limit of ours
        self.assertEqual(vram.game_cmds(24, 8.9), [])
        self.assertEqual(vram.game_cmds(None, 8.9), [])                # an unknown card is left alone
        self.assertEqual(vram.game_cmds(12, None), [])                 # no model on the card: nothing to make room for
        cmds = vram.game_cmds(12, 5.4)
        self.assertEqual(cmds[1], "r.Streaming.LimitPoolSizeToVRAM 1")
        pool = int(re.fullmatch(r"r\.Streaming\.PoolSize (\d+)", cmds[0]).group(1))
        self.assertTrue(vram.POOL_LEAST_MB <= pool < vram.POOL_FULL_MB)
        self.assertEqual(vram.texture_pool_mb(8, 5.4), vram.POOL_LEAST_MB)     # never so little that textures blur away


class WhatTheGameIsTold(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())
        self.addCleanup(lambda: [f.unlink() for f in self.dir.glob("*")] and None)

    def test_the_texture_limit_follows_the_quality_commands_every_time_they_are_sent(self):
        st = Settings(self.dir / "settings.json")
        st.beside = lambda: ["r.Streaming.PoolSize 2800", "r.Streaming.LimitPoolSizeToVRAM 1"]
        cmds = [l.split("<t>")[1] for l in st.apply_all().split("<br>") if l.startswith("cmd<t>")]
        self.assertGreater(cmds.index("r.Streaming.PoolSize 2800"), max(i for i, c in enumerate(cmds) if c.startswith("sg.")))
        again = st.step("preset", 1)                                # a preset sets the engine's own pool again
        self.assertIn("r.Streaming.PoolSize 2800", again)
        st.beside = lambda: 1 / 0                                   # a look at the PC that fails costs nothing
        self.assertIn("t.MaxFPS", st.apply_all())
        st.beside = None
        self.assertNotIn("PoolSize", st.apply_all())

    def test_no_limit_follows_the_screen_and_is_never_a_rate_below_it(self):
        cmds = lambda st: [l.split("<t>")[1] for l in st.apply_all().split("<br>") if l.startswith("cmd<t>")]
        st = Settings(self.dir / "settings.json")
        st.screen_hz = lambda: 164
        self.assertEqual((st.values["fps_limit"], st.values["vsync"]), ("0", "on"))
        # V-Sync on: the screen sets the pace, and no number of ours can be a shade off its true rate
        self.assertEqual([c for c in cmds(st) if c.startswith(("t.MaxFPS", "r.VSync"))], ["t.MaxFPS 0", "r.VSync 1"])
        st.step("vsync", -1)
        self.assertIn("t.MaxFPS 164", cmds(st))                     # V-Sync off: not more frames than the screen shows
        for odd in (None, 0, 1, 5000, "fast"):
            st.screen_hz = lambda odd=odd: odd
            self.assertIn("t.MaxFPS 0", cmds(st))
        st.screen_hz = lambda: 1 / 0
        self.assertIn("t.MaxFPS 0", cmds(st))
        st.screen_hz = lambda: 164
        st.step("fps_limit", -1)                                    # the player's own choice is left as chosen
        self.assertIn("t.MaxFPS 120", cmds(st))

    def test_windows_answer_for_the_screens_rate_is_checked(self):
        self.assertEqual([local_setup.usable_hz(x) for x in (164, 60, 0, 1, None, "x", 5000)], [164, 60, None, None, None, None, None])
        if os.name != "nt":
            self.assertIsNone(local_setup.screen_hz())

    def test_the_helper_only_limits_textures_when_the_model_on_this_pc_answers(self):
        class Local:
            choice = {"vram_gb": 5.4}
            model = SMALL
            loaded = True
            def _vram(self):
                return 12.0
            def on_the_card(self):
                return self.loaded
        with mock.patch.object(server, "PROVIDER", Local()):
            self.assertTrue(server.beside_cmds()[0].startswith("r.Streaming.PoolSize "))
            Local.loaded = False                                    # chosen, not loaded: the game keeps the whole card
            self.assertEqual(server.beside_cmds(), [])
        # a fresh provider on a 12 GB card, Ollama not even answering: no limit, and nothing is asked of it
        fresh = OllamaProvider(base_url="http://127.0.0.1:9", vram_gb=12, wait=False)
        with mock.patch.object(server, "PROVIDER", fresh), mock.patch.object(fresh, "_json", side_effect=AssertionError):
            self.assertEqual(server.beside_cmds(), [])
            fresh._pinned = True                                    # loaded
            self.assertTrue(server.beside_cmds())
            fresh._released = True                                  # a key took over
            self.assertEqual(server.beside_cmds(), [])
        with mock.patch.object(server, "PROVIDER", object()):       # a key, or a stand-in: no model on the card
            self.assertEqual(server.beside_cmds(), [])

    def test_the_used_memory_reading_is_never_remembered(self):
        seen = []
        def fake(field="memory.total", **kw):
            seen.append(field)
            return 3.0
        with mock.patch.object(local_setup, "_nvidia", fake):
            self.assertEqual((local_setup.video_memory_used_gb(), local_setup.video_memory_used_gb()), (3.0, 3.0))
        self.assertEqual(seen, ["memory.used", "memory.used"])

    @unittest.skipIf(os.name == "nt", "on Windows nvidia-smi is only ever taken from System32")
    def test_nvidia_smi_gives_the_total_and_the_used_of_the_biggest_card(self):
        tool = self.dir / "nvidia-smi"
        tool.write_text("")
        class Out:
            stdout = "8192, 500\n16303, 4203\n"
        run = lambda *a, **kw: Out
        env = {"PATH": str(self.dir)}
        self.assertAlmostEqual(local_setup._nvidia(run=run, env=env), 16303 / 1024)
        self.assertAlmostEqual(local_setup._nvidia(run=run, env=env, field="memory.used"), 4203 / 1024)
        Out.stdout = "16303, [N/A]\n"                               # a driver that will not say what is in use
        self.assertIsNone(local_setup._nvidia(run=run, env=env, field="memory.used"))
        self.assertAlmostEqual(local_setup._nvidia(run=run, env=env), 16303 / 1024)       # still says how big the card is


class FrameRecord(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())
        self.path = self.dir / "frames.csv"
        self.addCleanup(lambda: [f.unlink() for f in self.dir.glob("*")] and None)

    def test_it_is_off_unless_asked_for_and_then_writes_nothing(self):
        with mock.patch.dict(os.environ, {"NOCTURNE_FRAME_LOG": ""}):
            log = frames.FrameLog(self.path)
        self.assertFalse(log.add(60, 1.0, 0.02, 0))
        self.assertFalse(self.path.exists())
        with mock.patch.dict(os.environ, {"NOCTURNE_FRAME_LOG": "1", "NOCTURNE_FRAME_LABEL": "12b run,\n1"}):
            log = frames.FrameLog(self.path)
        self.assertTrue(log.add(60, 1.0, 0.02, 0))
        self.assertEqual(log.label, "12brun1")                      # nothing that could break a line of the file

    def test_seconds_are_written_and_read_back_split_by_whether_a_suspect_was_answering(self):
        log = frames.FrameLog(self.path, on=True, label="a")
        for _ in range(40):
            log.add(60, 1.0, 0.018, 0, False, BIG)
        for i in range(10):
            log.add(45, 1.0, 0.060, 6, True, BIG)                   # the dip while the model has the card
        groups = frames.summary(frames.read(self.path))
        idle, busy = (next(g for g in groups if g["answering"] is want) for want in (False, True))
        self.assertEqual((idle["fps"], idle["slow_frames"], idle["seconds"]), (60.0, 0, 40))
        self.assertEqual((busy["fps"], busy["worst_ms"], busy["slow_seconds_share"]), (45.0, 60.0, 1.0))
        (ok, said), = frames.verdicts(groups)
        self.assertFalse(ok)
        self.assertIn("45.0 fps while a suspect answers against 60.0", said)
        self.assertIn("NOT STEADY", frames.report_md(frames.read(self.path)))
        self.assertEqual(frames.main([str(self.path)]), 1)

    def test_a_steady_run_passes_and_runs_are_told_apart_by_their_label(self):
        for label, fps in (("12b", 48), ("e4b", 60)):
            log = frames.FrameLog(self.path, on=True, label=label)
            for answering in (False, True) * 20:
                log.add(fps if answering else 60, 1.0, 1 / fps, 0 if fps == 60 else 0, answering, label)
        said = dict((s.split(":")[0], ok) for ok, s in frames.verdicts(frames.summary(frames.read(self.path))))
        self.assertEqual(said, {"12b 12b": False, "e4b e4b": True})

    def test_nonsense_from_the_game_is_dropped_and_a_cut_line_is_skipped(self):
        log = frames.FrameLog(self.path, on=True)
        for bad in (("x", 1, 0, 0), (0, 1, 0, 0), (60, -1, 0, 0), (60, 1, 0, 61), (10 ** 9, 1, 0, 0), (None, None, None, None),
                    ("inf", 1, 0, 0), ("1e400", 1, 0, 0), (60, "nan", 0, 0)):
            self.assertTrue(log.add(*bad))
        self.assertFalse(self.path.exists())
        log.add(60, 1.0, 0.02, 0)
        with open(self.path, "a", encoding="utf-8") as f:
            f.write("2026-12-20 10:00:00,,6")                       # the game was closed mid-line
        self.assertEqual(len(frames.read(self.path)), 1)
        self.assertEqual(frames.main([str(self.dir / "none.csv")]), 2)

    def test_the_file_starts_again_instead_of_growing_for_ever(self):
        log = frames.FrameLog(self.path, on=True)
        log.add(60, 1.0, 0.02, 0)
        with mock.patch.object(frames, "MAX_BYTES", 10):
            log.add(30, 1.0, 0.02, 0)
        rows = frames.read(self.path)
        self.assertEqual([r["frames"] for r in rows], [30])

    def test_the_helpers_route_says_on_or_off_and_knows_when_a_suspect_is_answering(self):
        class Night:
            turn_running = True
        log = frames.FrameLog(self.path, on=True, label="r")
        with mock.patch.object(server, "FRAMES", log), mock.patch.object(server, "GAMES", {"g1": Night()}), \
                mock.patch.object(server, "PROVIDER", OllamaProvider(model=MID)):
            self.assertEqual(server.frames_door({"n": "58", "s": "1.0", "worst": "0.04", "slow": "2"}), "frames<t>on")
            Night.turn_running = False
            server.frames_door({"n": "60", "s": "1.0", "worst": "0.017", "slow": "0"})
            self.assertEqual(server.frames_door({}), "frames<t>on")  # nothing usable: still no error
        rows = frames.read(self.path)
        self.assertEqual([(r["answering"], r["model"], r["label"]) for r in rows], [(True, MID, "r"), (False, MID, "r")])
        with mock.patch.object(server, "FRAMES", frames.FrameLog(self.path, on=False)):
            self.assertEqual(server.frames_door({"n": "60", "s": "1", "worst": "0", "slow": "0"}), "frames<t>off")


class GameGraph(unittest.TestCase):
    PERF = ROOT / "tools" / "unreal" / "perf"

    def code(self):
        text = (self.PERF / "bp_detective_frames.dsl").read_text(encoding="utf-8")
        return "\n".join(l for l in text.splitlines() if not l.lstrip().startswith(";"))

    def test_parentheses_balance(self):
        depth = 0
        for ch in self.code():
            depth += (ch == "(") - (ch == ")")
            self.assertGreaterEqual(depth, 0)
        self.assertEqual(depth, 0)

    def test_the_graph_sends_what_the_helper_reads_and_stops_when_told_off(self):
        code = self.code()
        send = code.split("(event `SendFrames`")[1].split("(event ")[0]
        for part in ('"/bp/frames?n="', '"&s="', '"&worst="', '"&slow="', '"POST"'):
            self.assertIn(part, send)
        self.assertIn("0.0333", code)                               # the same line as frames.SLOW_MS
        self.assertAlmostEqual(frames.SLOW_MS, 33.3)
        self.assertIn('"frames<t>off"', code)
        self.assertIn('K2_ClearTimer` self "SendFrames"', code)

    def test_the_pc_script_makes_every_variable_the_graph_uses_and_the_timer_is_started(self):
        ps = (self.PERF / "apply_frames.ps1").read_text(encoding="utf-8")
        ps.encode("ascii")                                          # Windows PowerShell 5.1 reads it as ANSI
        made = set(re.findall(r"@\(\$DET,'(\w+)'", ps))
        events = set(re.findall(r"\(event `(?:self\.)?(\w+)`", self.code()))
        self.assertEqual(set(re.findall(r"`self\.(\w+)`", self.code())) - events, made)
        begin = (ROOT / "tools/unreal/ui/graphs/bp_detective_ui.dsl").read_text(encoding="utf-8")
        self.assertIn('"SendFrames" 1.0 true', begin.split("(event `self.ReceiveBeginPlay`")[1].split("(event ")[0])


class Ladder(unittest.TestCase):
    def test_the_comparison_runs_each_model_through_the_benchmark_and_writes_one_table(self):
        import contextlib
        import io
        from tests import model_ladder
        out = Path(tempfile.mkdtemp())
        with contextlib.redirect_stdout(io.StringIO()):
            code = model_ladder.main(["--dry", "--models", SMALL, "--out", str(out)])
        self.assertEqual(code, 0)
        table = (out / "ladder.md").read_text(encoding="utf-8")
        self.assertIn(f"| {SMALL} | yes | yes |", table)
        self.assertTrue((out / SMALL.replace(":", "-") / "report.json").exists())

    def test_a_model_that_is_not_downloaded_is_listed_and_never_fetched(self):
        from tests import model_ladder
        rows = [{"model": BIG, "there": True, "passed": False, "first_sentence_ms": 900, "vram_gb": 8.86, "failed": ["slipped"]},
                {"model": MID, "there": False, "passed": None, "first_sentence_ms": None, "vram_gb": None, "failed": []}]
        table = model_ladder.table(rows)
        self.assertIn(f"| {MID} | not downloaded | - | - | - | 7.4 |", table)
        self.assertIn(f"- {BIG}: slipped", table)
        self.assertIn("No model passed", table)
        self.assertNotIn("pull(", Path(model_ladder.__file__).read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
