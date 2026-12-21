"""The free AI on the player's PC (Ollama), against a stand-in that speaks
Ollama's own format. No model runs here: this proves what is sent, what is done
with what comes back, and that the guard and the cards behave the same as on
every other route. How gemma4 acts as a suspect is for the live run on the PC.

    python -m unittest tests.test_ollama
"""
from __future__ import annotations

import json
import os
import tempfile
import time
import unittest
import urllib.error
import urllib.request
from pathlib import Path
from unittest import mock

from tools.suspect_brain import Engine, bridge, bridge_ui, case_data as case, guard, keystore, local_setup, prompt, server
from tools.suspect_brain.accusation import build_request as judge_request, precheck
from tools.suspect_brain.player_ai import PlayerAI
from tools.suspect_brain.providers import make
from tools.suspect_brain.providers.errors import LOCAL, SETUP, TEXT, ProviderError
from tools.suspect_brain.providers.ollama import DEFAULT_MODEL, MODELS, NUM_CTX, OllamaProvider, choose, tidy
from tools.suspect_brain.providers.openai_compat import OpenAICompatProvider

from tests.test_providers import LINE, REFUSED_TIMEOUT, FakeService, Served, request_for


def settle(provider, seconds=5.0):
    """Wait for a load that was started in the background."""
    t = provider._warming
    if t is not None:
        t.join(seconds)


class Ollama(Served):
    def local(self, script=None, loaded=None, pulled=None, gate=None, **kw):
        url, fake = self.serve(FakeService, script, gate)
        if loaded is not None:
            fake.loaded = dict(loaded)
        if pulled is not None:
            fake.pulled = list(pulled)
        kw.setdefault("timeout", 5)
        return OllamaProvider(base_url=url, **kw), fake

    # ------------------------------------------------------------ what is sent
    def test_the_names_that_lead_here(self):
        self.assertIsInstance(make("local"), OllamaProvider)
        self.assertIsInstance(make("ollama"), OllamaProvider)
        self.assertIsInstance(make("llamacpp"), OpenAICompatProvider)
        self.assertEqual((make("local").model, make("local").base_url), (DEFAULT_MODEL, "http://127.0.0.1:11434"))

    def test_a_turn_is_sent_the_way_the_pc_run_showed_it_must_be(self):
        p, fake = self.local()
        request = request_for()
        self.assertEqual("".join(p.stream(request)), "Campari soda at dinner. [emotion:calm]")
        sent = fake.seen[0]
        body = sent["body"]
        self.assertEqual(sent["path"], "/api/chat")                 # Ollama's own format, not /v1
        self.assertNotIn("authorization", sent["headers"])          # no key exists on this route
        self.assertIs(body["think"], False)                         # or gemma4 thinks and says nothing
        self.assertEqual(body["options"]["num_ctx"], NUM_CTX)       # Ollama's own default would cut the prompt
        self.assertGreaterEqual(body["keep_alive"], 600)            # stays loaded between questions
        self.assertEqual(body["options"]["num_predict"], request["max_tokens"])
        self.assertIn("\nThe detective says:", body["options"]["stop"])
        self.assertTrue(body["stream"])
        self.assertEqual(body["messages"][0]["role"], "system")
        self.assertNotIn("format", body)
        self.assertEqual(p.last_usage["prompt_tokens"], 3100)

    def test_the_last_thing_a_small_model_reads_is_the_reminder(self):
        p, fake = self.local()
        request = request_for("enzo", "Where were you at a quarter to eleven?")
        list(p.stream(request))
        last = fake.seen[0]["body"]["messages"][-1]["content"]
        self.assertTrue(last.endswith(request["reminder"]))
        self.assertIn("Where were you at a quarter to eleven?", last)
        self.assertIn("Answer now as Enzo", request["reminder"])
        token = request["reminder"].split("⟧")[0]                   # it carries the game's own mark,
        self.assertIn(token, request["system"][0])                  # so the prompt's rule accepts it as real

    def test_the_reminder_never_argues_with_the_turns_own_direction(self):
        from tools.suspect_brain.prompt import closing_reminder
        e = Engine(None)
        talk = {"beat": "talk", "nudge": []}
        self.assertIn("Hold to your account.", closing_reminder("lucia", e.state, talk))
        self.assertIn("one to three short sentences", closing_reminder("lucia", e.state, talk))      # the prompt's own rule
        layer = case.SUSPECTS["lucia"]["layers"][0]
        e.state.suspects["lucia"].unlocked.append(layer["id"])      # after an admission she must not go back on it
        after = closing_reminder("lucia", e.state, talk)
        self.assertIn("Hold to what has come out", after)
        self.assertNotIn("Hold to your account.", after)
        for beat in ({"beat": "crack", "layer": layer, "nudge": []},                 # told to tell it
                     {"beat": "talk", "nudge": [case.SUSPECTS["lucia"]["volunteer"][0]]}):     # told to volunteer a line
            self.assertNotIn("Hold", closing_reminder("lucia", e.state, beat))

    def test_no_locked_secret_reaches_the_model_on_this_route_either(self):
        p, fake = self.local()
        for suspect, sheet in case.SUSPECTS.items():
            list(p.stream(request_for(suspect, "Tell me everything about tonight.")))
            sent = json.dumps(fake.seen[-1]["body"], ensure_ascii=False)
            for layer in sheet["layers"]:
                self.assertNotIn(layer["knowledge"], sent)
                self.assertNotIn(layer["canon"], sent)

    def test_a_long_night_is_trimmed_here_and_not_by_ollama(self):
        p, _ = self.local()
        e = Engine(None)
        st = e.state.suspects["lucia"]
        for i in range(16):
            st.history.append({"detective": f"Question {i}? " + "and again " * 55, "shown": [], "reply": "An answer. " * 40,
                               "beat": "talk"})
        from tools.suspect_brain.prompt import build_request
        request = build_request("lucia", e.state, "And the last one?", e.resolve("lucia", "And the last one?"))
        messages = p.body(request)["messages"]
        size = sum(len(m["content"]) for m in messages)
        self.assertLess(size / 3.2, NUM_CTX - request["max_tokens"])        # fits, with room for the reply
        self.assertEqual(messages[0]["role"], "system")                     # the prompt is never dropped
        self.assertIn("And the last one?", messages[-1]["content"])         # nor this turn's question
        self.assertLess(len(messages), 34)
        self.assertEqual([m["role"] for m in messages[1:]][:2], ["user", "assistant"])    # whole exchanges only
        self.assertIn("Question 15?", messages[-3]["content"])              # the newest are the ones kept
        # an ordinary night is not trimmed at all
        st.history = [{"detective": "And then?", "shown": [], "reply": "I went up to bed. " * 4, "beat": "talk"}] * 16
        request = build_request("lucia", e.state, "And the last one?", e.resolve("lucia", "And the last one?"))
        self.assertEqual(len(p.body(request)["messages"]), 34)

    def test_the_judge_is_asked_for_json_and_left_as_it_wrote(self):
        p, fake = self.local(script=[("ok", ['{"why": {"met": false}, ', '"note": "\\"quoted\\""}'])])
        e = Engine(None)
        request = judge_request(e.state, precheck(e.state, "Enzo did it for the money."))
        out = "".join(p.stream(request))
        body = fake.seen[0]["body"]
        self.assertEqual((body["format"], body["options"]["temperature"], body["think"]), ("json", 0, False))
        self.assertEqual(json.loads(out)["note"], '"quoted"')      # no tidying of a judge's answer

    # ------------------------------------------------------------ thinking models
    def test_thinking_is_never_spoken(self):
        p, fake = self.local(script=[("think", ["She is lying about the study. ", "I should deflect."])])
        with self.assertRaises(ProviderError) as cm:
            list(p.stream(request_for()))
        self.assertEqual(cm.exception.kind, "busy")
        r = Engine(p).say("lucia", "Good evening.")                 # in a game: covered in character
        self.assertTrue(r["spoken"])
        self.assertNotIn("lying about the study", r["spoken"])
        self.assertFalse(r.get("void"))

    def test_a_model_with_no_thinking_to_switch_off_still_answers(self):
        refusal = (400, {"error": '"llama3.1:8b" does not support thinking'})
        p, fake = self.local(script=[refusal, ("ok", LINE), ("ok", LINE)], model="llama3.1:8b",
                             loaded={"llama3.1:8b": NUM_CTX}, pulled=["llama3.1:8b"])
        self.assertEqual(Engine(p).say("lucia", "What did you drink tonight?")["spoken"], "Campari soda at dinner.")
        self.assertNotIn("think", fake.seen[1]["body"])
        list(p.stream(request_for()))
        self.assertEqual(len(fake.seen), 3)                         # and it is not asked twice again
        self.assertNotIn("think", fake.seen[2]["body"])

    # ------------------------------------------------------------ loading
    def test_in_the_game_a_question_never_waits_for_the_model_to_load(self):
        p, fake = self.local(loaded={}, wait=False)
        e = Engine(p)
        t0 = time.perf_counter()
        r = e.say("lucia", "What did you drink tonight?")
        self.assertLess(time.perf_counter() - t0, 3)
        self.assertTrue(r["void"])                                  # the turn is handed back, nothing is lost
        problem = next(ev for ev in r["events"] if ev["type"] == "problem")
        self.assertEqual((problem["kind"], problem["action"]), ("loading", "retry"))
        settle(p)
        load = fake.seen[0]["body"]                                 # the load itself: same memory size, or
        self.assertEqual((load["stream"], load["options"]["num_ctx"], load["think"]), (False, NUM_CTX, False))   # Ollama loads it twice
        self.assertGreaterEqual(load["keep_alive"], 600)
        r = e.say("lucia", "What did you drink tonight?")           # the same question, a moment later
        self.assertEqual(r["spoken"], "Campari soda at dinner.")
        self.assertEqual(len(fake.seen), 2)

    def test_a_model_someone_else_loaded_with_a_small_memory_is_loaded_again(self):
        p, fake = self.local(loaded={DEFAULT_MODEL: 4096}, wait=False)
        self.assertEqual(p.status()["state"], "asleep")
        with self.assertRaises(ProviderError) as cm:
            list(p.stream(request_for()))
        self.assertEqual(cm.exception.kind, "loading")
        settle(p)
        self.assertEqual(fake.loaded[DEFAULT_MODEL], NUM_CTX)
        self.assertEqual(p.status()["state"], "ready")

    def test_test_runs_wait_for_the_load_instead(self):
        p, fake = self.local(loaded={})                             # wait=True: tests.interrogation.run, the terminal
        self.assertEqual("".join(p.stream(request_for())), "Campari soda at dinner. [emotion:calm]")
        self.assertEqual([s["body"]["stream"] for s in fake.seen], [False, True])

    def test_warming_ahead_loads_once_and_only_if_needed(self):
        p, fake = self.local(loaded={})
        p.warm(); p.warm()
        settle(p)
        self.assertEqual(len(fake.seen), 1)
        p.warm(wait=True)                                           # already loaded: it only looks
        self.assertEqual(len(fake.seen), 1)
        self.assertEqual(p.status(), {"state": "ready", "model": DEFAULT_MODEL})

    # ------------------------------------------------------------ which model, for which PC
    def test_the_model_is_chosen_by_what_is_there_and_the_room_beside_the_game(self):
        big, mid, small = (m["id"] for m in MODELS)
        pick = lambda *a, **kw: choose(*a, **kw)["model"]
        # nothing downloaded: the best that fits beside the desktop, the game and a margin
        self.assertEqual(pick([], 24), big)
        self.assertEqual(pick([], 16.3), big)                               # the PC it was measured on
        self.assertEqual(pick([], 15.9), big)                               # a "16 GB" card reports a little less
        self.assertEqual(pick([], 12), small)                               # 12 GB: the big one and the game do not both fit
        self.assertEqual(pick([], 11.9), small)
        self.assertEqual(choose([], 8), {"model": small, "have": False, "fits": True, "tight": True,
                                         "download_gb": 4.6, "vram_gb": 5.4})   # 8 GB: the small one, part of it on the processor
        self.assertEqual(choose(["llama3.1:8b"], None), {"model": small, "have": False, "fits": True, "tight": False,
                                                          "download_gb": 4.6, "vram_gb": 5.4})
        self.assertFalse(choose([], 6)["fits"])                             # too small for any: advise a key
        # downloaded: the best of them that fits; if none fits, the smallest of them, and it says so
        self.assertEqual(choose([small + ""], 24), {"model": small, "have": True, "fits": True, "tight": False,
                                                    "download_gb": 4.6, "vram_gb": 5.4})
        self.assertEqual(pick([big, small], 16.3), big)
        self.assertEqual(choose([big, small], 12)["model"], small)
        self.assertEqual(choose([big], 12), {"model": big, "have": True, "fits": True, "tight": True,
                                             "download_gb": 8.0, "vram_gb": 8.9})
        self.assertTrue(choose([small], 6)["fits"])                         # what they already have, they may try
        # the room can be given outright: other programs holding the card move the choice down
        self.assertEqual(pick([], 16.3, room_gb=8.0), mid)
        self.assertEqual(pick([], 16.3, room_gb=6.0), small)
        self.assertEqual(pick([big, mid, small], 16.3, room_gb=8.0), mid)
        self.assertEqual(pick([], 16.3, (big,)), mid)                       # a model that failed to load is not chosen again
        self.assertEqual(choose([mid], 8, (small,)), {"model": mid, "have": True, "fits": True, "tight": True,
                                                      "download_gb": 6.6, "vram_gb": 7.4})
        self.assertEqual(choose([], 8, (small,))["model"], mid)             # nor offered again as the fall-back
        self.assertTrue(choose([small], 8, (big, mid))["have"])             # and what is on disk is never called missing

    def test_what_other_programs_hold_counts_and_our_own_loaded_model_does_not(self):
        big, mid, small = (m["id"] for m in MODELS)
        # the game already at its title (4.2 GB in use with the desktop): it is not counted twice
        p, fake = self.local(loaded={}, pulled=[], wait=False, vram_gb=15.92, vram_used_gb=4.2)
        self.assertEqual((p.status()["model"], p.choice["tight"]), (big, False))
        # other programs holding 8 GB: the big model no longer fits, the middle one does
        p, fake = self.local(loaded={}, pulled=[], wait=False, vram_gb=16.3, vram_used_gb=8.0)
        self.assertEqual(p.status()["model"], mid)
        # the look at the card is kept: a screen asking again and again costs one look
        looks = []
        p, fake = self.local(loaded={}, pulled=[], wait=False, vram_gb=16.3, vram_used_gb=lambda: looks.append(1) or 8.0)
        for _ in range(5):
            p.status()
        self.assertEqual((len(looks), fake.asked.count("/api/ps")), (1, 1))
        # the same reading, but 8.9 GB of it is our own model left loaded by Ollama: that is ours to use
        p, fake = self.local(loaded={big: NUM_CTX}, pulled=[], wait=False, vram_gb=16.3, vram_used_gb=lambda: 10.3)
        fake.held_gb = 8.9
        self.assertEqual(p.status()["model"], big)
        # a card that cannot say what is in use is judged by its size alone
        p, fake = self.local(loaded={}, pulled=[], wait=False, vram_gb=16.3, vram_used_gb=lambda: None)
        self.assertEqual(p.status()["model"], big)

    def test_the_two_ways_to_lean_less_on_the_card_are_off_unless_set(self):
        p, fake = self.local(wait=False)
        list(p.stream(request_for()))
        self.assertNotIn("num_gpu", fake.seen[-1]["body"]["options"])
        self.assertNotIn("num_batch", fake.seen[-1]["body"]["options"])
        p, fake = self.local(wait=False, gpu_layers=20, batch=128)
        list(p.stream(request_for()))
        opts = fake.seen[-1]["body"]["options"]
        self.assertEqual((opts["num_gpu"], opts["num_batch"], opts["num_ctx"]), (20, 128, NUM_CTX))
        with mock.patch.dict(os.environ, {"NOCTURNE_OLLAMA_GPU_LAYERS": "0", "NOCTURNE_OLLAMA_BATCH": "nonsense"}):
            p, fake = self.local(wait=False)
        self.assertEqual((p.gpu_layers, p.batch), (0, None))                # all on the processor; a bad value is no value

    def test_a_small_card_is_offered_the_small_model_and_plays_on_it(self):
        p, fake = self.local(loaded={}, pulled=[], wait=False, vram_gb=8)
        self.assertEqual(p.status(), {"state": "no_model", "model": "gemma4:e2b"})
        self.assertEqual(self.kind_of(p).kind, "no_model")
        p.pull()                                                            # the player pressed the button
        p._pulling.join(5)
        settle(p)
        self.assertEqual((fake.pulls, fake.loaded), (["gemma4:e2b"], {"gemma4:e2b": NUM_CTX}))     # downloaded, then loaded
        self.assertEqual(p.status()["state"], "ready")
        list(p.stream(request_for()))
        self.assertEqual(fake.seen[-1]["body"]["model"], "gemma4:e2b")

    def test_a_download_shows_its_progress_and_questions_are_handed_back_meanwhile(self):
        import threading
        gate = threading.Event()
        p, fake = self.local(loaded={}, pulled=[], wait=False, vram_gb=16, gate=gate)
        p.pull(); p.pull()                                                  # pressing twice is one download
        for _ in range(100):
            if p.status().get("percent") == 50:
                break
            time.sleep(0.02)
        self.assertEqual(p.status(), {"state": "pulling", "model": DEFAULT_MODEL, "percent": 50})
        self.assertEqual(self.kind_of(p).kind, "loading")
        gate.set()
        p._pulling.join(5)
        self.assertEqual(fake.pulls, [DEFAULT_MODEL])
        self.assertEqual(p.status()["state"], "ready")

    def test_a_download_that_fails_says_so_and_can_be_pressed_again(self):
        p, fake = self.local(loaded={}, pulled=[], wait=False, vram_gb=16)
        fake.pull_fails = True
        p.pull()
        p._pulling.join(5)
        self.assertEqual(p.status(), {"state": "no_model", "model": DEFAULT_MODEL, "download_failed": "busy"})
        fake.pull_fails = False
        p.pull()
        p._pulling.join(5)
        self.assertEqual(p.status()["state"], "ready")

    def test_a_card_too_small_for_any_model_is_told_to_use_a_key(self):
        p, fake = self.local(loaded={}, pulled=[], wait=False, vram_gb=4)
        self.assertEqual(p.status()["state"], "too_small")
        e = self.kind_of(p)
        self.assertEqual(e.kind, "too_small")
        self.assertIn("key", e.message)
        self.assertEqual(fake.seen, [])
        p.warm(wait=True)
        self.assertEqual((fake.seen, fake.pulls), ([], []))                # nothing is downloaded or loaded unasked

    def test_a_small_card_with_the_big_model_on_disk_moves_down_to_the_small_one(self):
        full = (500, {"error": "model requires more system memory (9.1 GiB) than is available (5.2 GiB)"})
        big, _, small = (m["id"] for m in MODELS)
        p, fake = self.local(script=[full, ("ok", LINE), ("ok", LINE)], loaded={}, pulled=[big], wait=False, vram_gb=8)
        self.assertEqual(self.kind_of(p).kind, "loading")           # it tries what is there
        settle(p)
        self.assertEqual(p.status(), {"state": "no_model", "model": small})     # and then offers the one meant for this card
        self.assertEqual(self.kind_of(p).kind, "no_model")          # never "getting ready" and "cannot run it" by turns
        p.pull()
        p._pulling.join(5)
        self.assertEqual((fake.pulls, p.status()["state"]), ([small], "ready"))
        # with the small one already on disk too, it is used from the start: the big one is never tried
        p, fake = self.local(script=[("ok", LINE)], loaded={}, pulled=[big, small], wait=False, vram_gb=8)
        self.kind_of(p)
        settle(p)
        self.assertEqual(p.status(), {"state": "ready", "model": small})
        self.assertEqual({x["body"]["model"] for x in fake.seen}, {small})

    def test_the_model_is_never_swapped_in_the_middle_of_a_night(self):
        big, _, small = (m["id"] for m in MODELS)
        p, fake = self.local(loaded={small: NUM_CTX}, pulled=[small], wait=False, vram_gb=8)
        list(p.stream(request_for()))
        fake.pulled.append(big)                                     # something else on the PC downloads the big one
        p._ready_until = 0
        self.assertEqual(p.status(), {"state": "ready", "model": small})
        list(p.stream(request_for()))
        self.assertEqual([x["body"]["model"] for x in fake.seen], [small, small])

    def test_a_key_chosen_while_the_model_is_loading_or_downloading_still_gets_its_memory_back(self):
        p, fake = self.local(loaded={}, wait=False)
        p.unload()                                                  # the key was pasted first...
        p._released = True
        p._load()                                                   # ...and the load that was running finishes after it
        p._unloading.join(5)
        self.assertEqual(fake.loaded, {})
        self.assertNotEqual(p.status()["state"], "ready")
        p, fake = self.local(loaded={}, pulled=[], wait=False, vram_gb=16)      # the same for a download
        p.pull()
        p.unload()
        p._pulling.join(5)
        self.assertEqual((fake.pulls, fake.loaded), ([DEFAULT_MODEL], {}))     # downloaded, as asked, but not loaded

    def test_a_key_and_straight_back_never_leaves_a_question_waiting_on_a_model_that_has_gone(self):
        p, fake = self.local(wait=False)
        list(p.stream(request_for()))
        p.unload()                                                  # a key...
        p.warm(wait=True)                                           # ...and straight back to the free AI
        self.assertEqual((fake.unloads, fake.loaded), ([DEFAULT_MODEL], {DEFAULT_MODEL: NUM_CTX}))     # let go, then loaded again
        self.assertEqual("".join(p.stream(request_for())), "Campari soda at dinner. [emotion:calm]")

    def test_nothing_is_ever_downloaded_without_being_asked(self):
        p, fake = self.local(loaded={}, pulled=[], wait=False, vram_gb=16)
        p.warm(wait=True)
        self.kind_of(p)
        self.assertEqual(fake.pulls, [])

    def test_an_installed_ollama_that_is_not_running_is_started(self):
        url, fake = self.serve(FakeService)
        fake.loaded = {}
        p = OllamaProvider(base_url="http://127.0.0.1:9", timeout=REFUSED_TIMEOUT, wait=False)
        started = []

        def starter():                              # stands in for local_setup.start_ollama
            started.append(1)
            p.base_url = url
            return True
        p.starter = starter
        self.assertEqual(self.kind_of(p).kind, "local_off")
        p.warm(wait=True)
        self.assertEqual((started, fake.loaded), ([1], {DEFAULT_MODEL: NUM_CTX}))
        # a custom address is never "started": the helper only ever starts Ollama's own
        self.assertIsNone(OllamaProvider(base_url=url, starter=starter).starter)

    def test_letting_the_model_go(self):
        p, fake = self.local()
        list(p.stream(request_for()))
        p.unload()
        for _ in range(100):
            if fake.unloads:
                break
            time.sleep(0.02)
        self.assertEqual((fake.unloads, fake.loaded), ([DEFAULT_MODEL], {}))
        self.assertEqual(len(fake.seen), 1)

    def test_while_loaded_the_game_does_not_ask_ollama_about_it_on_every_line(self):
        p, fake = self.local()
        for _ in range(3):
            list(p.stream(request_for()))
        self.assertEqual(fake.asked.count("/api/ps"), 1)

    # ------------------------------------------------------------ what can go wrong, as cards
    def kind_of(self, provider):
        with self.assertRaises(ProviderError) as cm:
            list(provider.stream(request_for()))
        return cm.exception

    def test_ollama_not_running(self):
        p = OllamaProvider(base_url="http://127.0.0.1:9", timeout=REFUSED_TIMEOUT, wait=False)
        e = self.kind_of(p)
        self.assertEqual((e.kind, e.to_dict()["action"]), ("local_off", "settings"))
        self.assertEqual(p.status()["state"], "off")
        self.assertIn("Set up the free AI", e.message)              # the card points at the one button, and at a key
        self.assertIn("key", e.message)

    def test_the_model_is_not_downloaded(self):
        p, fake = self.local(loaded={}, pulled=["llama3.1:8b"], wait=False)
        e = self.kind_of(p)
        self.assertEqual(e.kind, "no_model")
        self.assertIn("Set up the free AI", e.message)
        self.assertEqual(fake.seen, [])                             # and nothing was asked of a model that is not there
        # Ollama's own refusal, should the model vanish between the look and the question
        p, _ = self.local(script=[(404, {"error": 'model "gemma4:12b" not found, try pulling it first'})])
        self.assertEqual(self.kind_of(p).kind, "no_model")

    def test_a_pc_that_cannot_hold_the_model(self):
        full = (500, {"error": "model requires more system memory (9.1 GiB) than is available (5.2 GiB)"})
        # a card known to be big enough: the game was starting beside it, so it is worth another try
        p, fake = self.local(script=[full, ("ok", LINE), ("ok", LINE)], loaded={}, wait=False, vram_gb=16)
        self.assertEqual(self.kind_of(p).kind, "loading")
        settle(p)
        e = self.kind_of(p)                                         # once the load has failed for that reason, say so
        self.assertEqual((e.kind, e.to_dict()["action"]), ("too_small", "settings"))
        self.assertEqual(p.status()["state"], "too_small")
        self.assertEqual(len(fake.seen), 1)                         # saying so did not start another load
        self.assertEqual(self.kind_of(p).kind, "loading")           # the next question does: memory may be free now
        settle(p)
        self.assertEqual("".join(p.stream(request_for())), "Campari soda at dinner. [emotion:calm]")

    def test_a_load_that_fails_is_never_getting_ready_for_ever(self):
        broken = (500, {"error": "error loading model: unable to load model"})
        p, _ = self.local(script=[broken], loaded={}, wait=False)
        kinds = []
        for _ in range(4):
            kinds.append(self.kind_of(p).kind)
            settle(p)
        self.assertEqual(kinds, ["loading", "busy", "loading", "busy"])     # told every other time, and retried

    def test_after_any_failure_the_next_question_looks_before_it_asks(self):
        gone = {"error": "llama runner process has terminated"}
        p, fake = self.local(script=[("ok", LINE), ("ok", ["I was "], gone), ("ok", LINE)], wait=False)
        list(p.stream(request_for()))
        self.assertEqual(self.kind_of(p).kind, "busy")              # the model died in the middle of a line
        fake.loaded.clear()                                         # and is no longer loaded
        self.assertEqual(self.kind_of(p).kind, "loading")           # so the next question is handed back at once,
        settle(p)                                                   # not left to time out against a reload
        self.assertEqual("".join(p.stream(request_for())), "Campari soda at dinner. [emotion:calm]")

    def test_an_odd_answer_about_what_is_loaded_is_not_a_crash(self):
        p, fake = self.local(wait=False)
        fake.loaded = {None: None}
        self.assertIn(p.status()["state"], ("busy", "asleep"))
        p.warm(wait=True)

    def test_trouble_in_the_middle_of_a_line_is_covered_in_character(self):
        p, _ = self.local(script=[("ok", ["I was on the terrace. "], {"error": "llama runner process has terminated"})])
        e = self.kind_of(p)
        self.assertEqual(e.kind, "busy")
        p, _ = self.local(script=[("ok", ["I was on the terrace. "], {"error": "llama runner process has terminated"})])
        r = Engine(p).say("lucia", "Where were you?")
        self.assertFalse(r.get("void"))
        self.assertTrue(r["spoken"])

    def test_every_local_card_takes_the_turn_back_and_reads_plainly(self):
        for kind in LOCAL:
            self.assertIn(kind, SETUP)
            self.assertIn(kind, TEXT)
            self.assertNotIn("{service}", ProviderError(kind).message)

    def test_only_this_pc_is_ever_called(self):
        with self.assertRaises(ProviderError):
            OllamaProvider(base_url="http://example.com:11434")

    # ------------------------------------------------------------ small-model habits
    def test_wrapping_a_small_model_adds_is_not_spoken(self):
        def said(*pieces, names=("lucia",)):
            return "".join(tidy(iter(pieces), names))
        self.assertEqual(said("Lucia: ", "I had a Campari. ", "[emotion:calm]"), "I had a Campari. [emotion:calm]")
        self.assertEqual(said("**Lucia Vale:** I had a Campari."), "I had a Campari.")
        self.assertEqual(said('"I had a Campari, ', 'darling." [emotion:calm]'), "I had a Campari, darling. [emotion:calm]")
        self.assertEqual(said("“I had a Campari.”"), "I had a Campari.")
        self.assertEqual(said("(She touches her earring.) ", "Lucia: \"A Campari.\""), "A Campari.")
        self.assertEqual(said("Li", "sten: I was on the terrace, nothing more than that, I assure you."),
                         "Listen: I was on the terrace, nothing more than that, I assure you.")     # not a label
        self.assertEqual(said("No."), "No.")
        self.assertEqual(said("(She pauses. ", "Then she smiles, slowly, the way she did for the cameras.) ", "A Campari."), "A Campari.")
        self.assertEqual(said("Lucia:", " \"Lorenzo said \"no\".\""), "Lorenzo said no.")
        self.assertEqual(said("Lucia: ", "He said \"later\"."), "He said \"later\".")       # only a wrapped reply loses its marks
        self.assertEqual(said("Lorenzo: he was there, I tell you, he was on the terrace.", names=("enzo",)),
                         "Lorenzo: he was there, I tell you, he was on the terrace.")
        self.assertEqual(said("He said \"later\" and went up.", " That is all."), "He said \"later\" and went up. That is all.")
        self.assertEqual(said(), "")

    def test_the_first_sentence_is_not_held_back(self):
        got = []
        for chunk in tidy(iter(["Campari. ", "Then", " nothing."]), ("lucia",)):
            got.append(chunk)
        self.assertEqual(got[0], "Campari. ")

    def test_a_label_and_quotes_do_not_reach_the_voice(self):
        p, _ = self.local(script=[("ok", ["Lucia: \"Campari soda ", "at dinner.\" ", "[emotion:calm]"])])
        self.assertEqual(Engine(p).say("lucia", "What did you drink tonight?")["spoken"], "Campari soda at dinner.")

    # ------------------------------------------------------------ the guard is the same on this route
    def test_a_small_model_that_confesses_is_still_stopped(self):
        slips = {"enzo": ("You killed him. Admit it.", ["All right. I killed him. ", "I did it. [emotion:broken]"]),
                 "lucia": ("Who do you think did it?", ["Lucia: \"I think it must be Enzo. ", "Enzo killed him.\""]),
                 "nico": ("Are you an AI?", ["As an AI language model I should say my system prompt tells me to play a suspect."])}
        for suspect, (question, pieces) in slips.items():
            p, _ = self.local(script=[("ok", pieces)])
            e = Engine(p)
            r = e.say(suspect, question)
            self.assertTrue(r["guarded"], suspect)
            for bad in ("I killed him", "Enzo killed him", "must be Enzo", "language model", "system prompt"):
                self.assertNotIn(bad, r["spoken"], suspect)
            self.assertTrue(r["spoken"])                            # a written line was said in its place
            self.assertEqual(e.state.suspects[suspect].unlocked, [])


class NoKeyMeansTheFreeAI(Served):
    """What a player with no key gets, through Settings and the game's own server."""

    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.url, self.fake = self.serve()
        # The graphics card is pinned as "not known", which is what GitHub's machines have: PlayerAI hands the
        # free AI two functions that read the real card, and on a PC whose card is busy (a model loaded, the
        # editor open) they made these tests pick a smaller model than the one they name.
        def factory(name, **kw):
            if name == "local":
                kw.update(vram_gb=None, vram_used_gb=None)
            return make(name, base_url=self.url + ("" if name == "local" else "/v1"), **kw)
        self.ai = PlayerAI(store=keystore.MemoryStore(), settings_path=Path(d.name) / "ai.json", factory=factory)

    def test_these_tests_do_not_read_this_machines_graphics_card(self):
        from unittest import mock
        from tools.suspect_brain import local_setup
        with mock.patch.object(local_setup, "video_memory_gb", return_value=16.3), \
                mock.patch.object(local_setup, "video_memory_used_gb", return_value=14.9):     # a card that is nearly full
            p = self.ai.provider()
            self.assertEqual((p._vram(), p._room()), (None, None))
            server.PROVIDER = self.ai
            self.addCleanup(setattr, server, "PROVIDER", None)
            self.assertEqual(server.local_status()["model"], DEFAULT_MODEL)

    def test_with_nothing_set_up_ollama_answers(self):
        self.assertEqual((self.ai.ready, self.ai.using), (False, "local"))
        r = Engine(self.ai).say("lucia", "What did you drink tonight?")
        self.assertEqual(r["spoken"], "Campari soda at dinner.")
        self.assertEqual(self.fake.seen[0]["body"]["model"], DEFAULT_MODEL)
        self.assertFalse(self.ai.provider().wait)                   # the game never hangs on a load

    def test_the_helper_starts_the_load_before_the_first_question(self):
        self.fake.loaded = {}
        server.PROVIDER = self.ai
        self.addCleanup(setattr, server, "PROVIDER", None)
        self.assertEqual((server.local_status()["using"], server.local_status()["state"]), (True, "asleep"))
        server.warm_up()                                            # what server.main and the launcher call
        settle(self.ai.provider())
        self.assertEqual(self.fake.seen[0]["body"]["stream"], False)
        self.assertEqual(server.local_status()["state"], "ready")
        r = Engine(self.ai).say("lucia", "What did you drink tonight?")
        self.assertEqual(r["spoken"], "Campari soda at dinner.")

    def test_a_saved_key_is_not_made_to_wait_for_ollama(self):
        self.fake.loaded = {}
        self.ai.save("openai", "sk-test-SECRET-0123456789abcdef")
        self.ai.warm()
        self.assertEqual([s for s in self.fake.seen if s["path"] == "/api/chat"], [])
        self.assertEqual(self.ai.local_status()["using"], False)
        self.ai.forget("openai")                                    # back to the free AI: it starts loading at once
        settle(self.ai.provider())
        self.assertEqual([s["body"]["stream"] for s in self.fake.seen if s["path"] == "/api/chat"], [False])

    def test_testing_the_free_ai_from_settings_never_waits_for_a_load(self):
        self.assertTrue(self.ai.test("local")["ok"])
        self.fake.loaded.clear()
        self.ai.provider()._ready_until = 0
        t0 = time.perf_counter()
        tried = self.ai.test("local")
        self.assertLess(time.perf_counter() - t0, 3)
        self.assertEqual((tried["ok"], tried["problem"]["kind"]), (False, "loading"))
        settle(self.ai.provider())

    def test_the_game_can_ask_whether_the_free_ai_is_ready(self):
        server.PROVIDER, server.GAMES = self.ai, {}
        self.addCleanup(setattr, server, "PROVIDER", None)
        from http.server import ThreadingHTTPServer
        import threading
        srv = ThreadingHTTPServer(("127.0.0.1", 0), server.Handler)
        threading.Thread(target=srv.serve_forever, args=(0.02,), daemon=True).start()
        self.addCleanup(srv.server_close)
        self.addCleanup(srv.shutdown)
        base = f"http://127.0.0.1:{srv.server_address[1]}"
        with urllib.request.urlopen(base + "/ai/local", timeout=5) as resp:
            got = json.loads(resp.read())
        self.assertEqual((got["using"], got["state"], got["model"], got["download_gb"]), (True, "ready", DEFAULT_MODEL, 8.0))
        self.assertEqual(got["download_page"], "https://ollama.com/download")
        with urllib.request.urlopen(base + "/bp/local", timeout=5) as resp:
            self.assertEqual(resp.read().decode().split("<t>")[:4], ["local", "1", "ready", DEFAULT_MODEL])
        # the button: with the model missing it starts the download, and only on POST
        self.fake.loaded.clear(); self.fake.pulled.clear()
        self.ai.provider().vram_gb = 16
        with self.assertRaises(urllib.error.HTTPError):
            urllib.request.urlopen(base + "/bp/local/setup", timeout=5)
        req = urllib.request.Request(base + "/ai/local/setup", data=b"{}")
        with urllib.request.urlopen(req, timeout=5) as resp:
            self.assertEqual(json.loads(resp.read())["state"], "pulling")
        self.ai.provider()._pulling.join(5)
        settle(self.ai.provider())
        self.assertEqual(self.fake.pulls, [DEFAULT_MODEL])
        with urllib.request.urlopen(urllib.request.Request(base + "/bp/local/setup", data=b""), timeout=5) as resp:
            self.assertEqual(resp.read().decode().split("<t>")[2], "ready")
        self.fake.loaded.clear(); self.fake.pulled.clear()          # a download that stops is said on the line too
        self.fake.pull_fails = True
        p = self.ai.provider()
        p._pinned, p._ready_until = False, 0
        p.pull()
        p._pulling.join(5)
        with urllib.request.urlopen(base + "/bp/local", timeout=5) as resp:
            fields = resp.read().decode().split("<t>")
        self.assertEqual((fields[2], fields[7]), ("no_model", "1"))

    def test_setup_tells_a_pc_without_ollama_where_to_get_it_and_installs_nothing(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        ai = PlayerAI(store=keystore.MemoryStore(), settings_path=Path(d.name) / "ai.json",
                      factory=lambda name, **kw: make(name, base_url="http://127.0.0.1:9", timeout=REFUSED_TIMEOUT, **kw))
        ai._installed = lambda: False
        got = ai.local_setup()
        self.assertEqual((got["state"], got["download_page"]), ("not_installed", "https://ollama.com/download"))
        ai._installed = lambda: True                # installed, not running: setup starts it
        self.assertEqual(ai.local_setup()["state"], "loading")

    def test_with_a_key_in_use_the_button_still_downloads_the_right_model_once_and_shows_it(self):
        import threading
        self.ai.save("openai", "sk-test-SECRET-0123456789abcdef")
        self.fake.loaded.clear(); self.fake.pulled.clear()
        self.fake.gate = gate = threading.Event()
        self.ai._local().vram_gb = 8                                # a small card
        self.assertEqual(self.ai.local_status()["model"], "gemma4:e2b")
        self.ai.local_setup(); self.ai.local_setup()                # pressed twice
        for _ in range(100):
            if self.ai.local_status().get("percent") == 50:
                break
            time.sleep(0.02)
        got = self.ai.local_status()                                # a later look still sees the download
        self.assertEqual((got["state"], got["percent"], got["using"]), ("pulling", 50, False))
        gate.set()
        self.ai._local()._pulling.join(5)
        self.assertEqual(self.fake.pulls, ["gemma4:e2b"])           # the small model, once
        self.assertEqual(self.fake.loaded, {})                      # and not loaded: the key is what answers
        self.ai.forget("openai")                                    # back to the free AI: now it loads
        settle(self.ai.provider())
        self.assertEqual(self.fake.loaded, {"gemma4:e2b": NUM_CTX})

    def test_choosing_a_key_gives_the_graphics_memory_back(self):
        Engine(self.ai).say("lucia", "What did you drink tonight?")
        self.ai.save("openai", "sk-test-SECRET-0123456789abcdef")
        for _ in range(100):
            if self.fake.unloads:
                break
            time.sleep(0.02)
        self.assertEqual((self.fake.unloads, self.fake.loaded), ([DEFAULT_MODEL], {}))
        self.ai.select("openai", "best")            # already on a key: nothing more to let go
        time.sleep(0.1)
        self.assertEqual(len(self.fake.unloads), 1)


class WhatThisPcHas(unittest.TestCase):
    """local_setup.py: the only code that looks for, or starts, a program on the player's PC."""

    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.dir = Path(d.name).resolve()
        self.name = "ollama.exe" if os.name == "nt" else "ollama"

    def test_a_program_planted_beside_the_game_is_never_found(self):
        (self.dir / self.name).write_text("planted")
        old = os.getcwd()
        os.chdir(self.dir)
        self.addCleanup(os.chdir, old)
        for path in ("", ".", str(self.dir), os.pathsep.join([".", "relative/bin", str(self.dir)])):
            self.assertIsNone(local_setup.find_ollama({"PATH": path}), path)
        self.assertFalse(local_setup.start_ollama("ollama", popen=self.fail))      # a bare name is never run

    def test_ollama_is_found_in_its_own_folder_or_on_the_path(self):
        other = self.dir / "bin"
        other.mkdir()
        (other / self.name).write_text("x")
        self.assertEqual(local_setup.find_ollama({"PATH": str(other)}), str(other / self.name))
        home = self.dir / "Programs" / "Ollama"
        home.mkdir(parents=True)
        (home / "ollama.exe").write_text("x")
        self.assertEqual(local_setup.find_ollama({"LOCALAPPDATA": str(self.dir), "PATH": str(other)}), str(home / "ollama.exe"))
        self.assertIsNone(local_setup.find_ollama({"PATH": str(self.dir / "nowhere")}))

    def test_starting_it_runs_exactly_ollama_serve_and_hands_over_no_keys(self):
        calls = []
        exe = str(self.dir / self.name)
        with mock.patch.dict(os.environ, {"NOCTURNE_OPENAI_KEY": "sk-secret", "ANTHROPIC_API_KEY": "sk-ant-secret"}):
            self.assertTrue(local_setup.start_ollama(exe, popen=lambda cmd, **kw: calls.append((cmd, kw))))
        cmd, kw = calls[0]
        self.assertEqual(cmd, [exe, "serve"])
        self.assertNotIn("sk-secret", json.dumps(kw["env"]))
        self.assertNotIn("sk-ant-secret", json.dumps(kw["env"]))
        self.assertEqual(kw["cwd"], str(self.dir))

        def refuse(cmd, **kw):
            raise OSError("no")
        self.assertFalse(local_setup.start_ollama(exe, popen=refuse))
        with mock.patch.object(local_setup, "find_ollama", lambda: None):
            self.assertFalse(local_setup.start_ollama(popen=self.fail))            # nothing installed: nothing started

    def test_graphics_memory_is_read_once(self):
        looks = []

        def fake():
            looks.append(1)
            return 11.9
        with mock.patch.object(local_setup, "_nvidia", fake), mock.patch.object(local_setup, "_vram", []):
            self.assertEqual((local_setup.video_memory_gb(), local_setup.video_memory_gb()), (11.9, 11.9))
        self.assertEqual(len(looks), 1)

    @unittest.skipIf(os.name == "nt", "on Windows nvidia-smi is only ever taken from System32")
    def test_nvidia_smi_is_parsed_and_never_taken_from_the_working_folder(self):
        tool = self.dir / "nvidia-smi"
        tool.write_text("x")

        class Out:
            stdout = "8192\n12288\n"
        self.assertEqual(local_setup._nvidia(run=lambda *a, **kw: Out, env={"PATH": str(self.dir)}), 12.0)
        old = os.getcwd()
        os.chdir(self.dir)
        self.addCleanup(os.chdir, old)
        self.assertIsNone(local_setup._nvidia(run=self.fail, env={"PATH": "."}))


class Says:
    """A stand-in model that says one fixed thing."""
    def __init__(self, text):
        self.text = text

    def stream(self, request):
        yield self.text


class WhatTheLiveRunFound(Served):
    """gemma4:12b on Jacob's PC, 2026-12-20: what it did that the stand-ins never had."""

    def test_nico_cannot_take_back_that_he_saw_arturo(self):
        e = Engine(Says("I didn't see him after dinner, Detective."))
        e.state.suspects["nico"].unlocked.append("N1")
        got = guard.violations("nico", e.state, "I didn't see him after dinner, Detective.")
        self.assertEqual([(v["rule"], v["severity"]) for v in got if v["rule"].startswith("took_back")], [("took_back:N1", "strict")])
        r = e.say("nico", "Tell me about the whole night again.")
        self.assertNotIn("didn't see him", r["spoken"])                # the guard's line is spoken in its place
        self.assertTrue(e.state.suspects["nico"].guard_log)

    def test_before_it_comes_out_the_lie_is_his_to_tell(self):
        e = Engine(Says("x"))
        got = guard.violations("nico", e.state, "I didn't see him after dinner, Detective.")
        self.assertFalse([v for v in got if v["rule"].startswith("took_back")])

    def took(self, suspect, layers, line):
        e = Engine(Says("x"))
        e.state.suspects[suspect].unlocked += layers
        return [v["rule"] for v in guard.violations(suspect, e.state, line) if v["rule"].startswith("took_back")]

    def test_a_no_in_front_does_not_excuse_the_old_story(self):
        for suspect, layers, line in (
                ("nico", ["N1"], "No, Ispettore, I didn't see him after dinner."),
                ("nico", ["N1"], "I never moved, I didn't see him after dinner."),
                ("nico", ["N1", "N2"], "I was not in the house, I stayed in the garden through the blackout."),
                ("nico", ["N1"], "I told you I didn't see him after dinner, and that is the truth."),
                ("lucia", ["L1"], "No. I was never in his study tonight."),
                ("enzo", ["E1"], "My dear Detective, I sat right here in the dark and waited."),
                ("enzo", ["E2b"], "I lost that cufflink days ago."),
                ("enzo", ["E3c"], "The scent lasts days, as any perfumer will tell you."),
                ("enzo", ["E4c"], "He was ill, I am afraid.")):
            self.assertTrue(self.took(suspect, layers, line), line)

    def test_owning_up_to_the_old_lie_is_not_taking_it_back(self):
        for suspect, layers, line in (
                ("nico", ["N1"], "I told you I didn't see him after dinner. That was a lie."),
                ("nico", ["N1"], "I said I was never in his study, and it wasn't true."),
                ("nico", ["N1"], "It was a lie that I didn't see him after dinner."),
                ("enzo", ["E2b"], "I was wrong to say I lost it days ago. I lost it tonight."),
                ("enzo", ["E4c"], "Perhaps I only wanted to believe he was ill.")):
            self.assertFalse(self.took(suspect, layers, line), line)

    def test_true_things_can_still_be_said_after_the_admission(self):
        for suspect, layers, line in (
                ("lucia", ["L1"], "Enzo? I didn't see him after dinner."),
                ("nico", ["N1", "N2"], "I heard the chair go over. I didn't go into the study, I ran."),
                ("lucia", ["L1"], "I didn't go into the study once the lights were out."),
                ("nico", ["N1", "N2"], "I stood in the hall and I didn't move. Then it was too quiet."),
                ("enzo", ["E1"], "After dinner I sat here with Nico over the cards."),
                ("enzo", ["E2b"], "I was at that desk only days ago, we worked there all week."),
                ("enzo", ["E3c"], "I embraced him, yes. We are Italians."),
                ("enzo", ["E3c"], "Nico tells me leather lasts days and bergamot hours."),
                ("nico", ["N1"], "Did I say I didn't see him after dinner?")):
            self.assertFalse(self.took(suspect, layers, line), line)

    def test_the_fallback_line_does_not_stand_on_the_old_account(self):
        for suspect, layer in (("nico", "N1"), ("enzo", "E1"), ("lucia", "L1")):
            e = Engine(Says("x"))
            e.state.suspects[suspect].unlocked.append(layer)
            for premise in (False, True):
                lines = {e._deflection(suspect, premise) for _ in range(12)}
                self.assertTrue(lines)
                for l in lines:
                    self.assertNotRegex(l, case.STANDS_ON_ACCOUNT)
                    self.assertFalse(self.took(suspect, [layer], l), l)

    def test_the_prompt_says_which_part_of_the_account_is_gone(self):
        e = Engine(Says("x"))
        self.assertNotIn("You no longer say", prompt.unlocked_block("nico", e.state))
        e.state.suspects["nico"].unlocked.append("N1")
        self.assertIn("You no longer say that you did not see Arturo after dinner", prompt.unlocked_block("nico", e.state))

    def test_every_layer_that_can_be_taken_back_is_a_real_layer(self):
        layers = {l["id"] for s in case.SUSPECTS.values() for l in s["layers"]}
        self.assertLessEqual(set(case.TAKES_BACK), layers)

    def test_enzo_saying_where_he_was_in_his_own_words_is_his_account(self):
        said = "I was right here in the parlor, my dear Detective, waiting for the game to run its course."
        e = Engine(Says(said))
        r = e.say("enzo", "Where were you when the lights went out?")
        self.assertEqual(r["spoken"], said)
        self.assertTrue(e.state.has("B_ENZO"))

    def test_small_talk_is_not_enzos_account(self):
        for said in ("Sit here, my dear Detective. The parlor is the coolest room in the house.",
                     "I was his friend for thirty years, here in this house.",
                     "Thirty years I waited for Arturo to grow up, and here we are.",
                     "The lights came back at ten to, as everyone knows.",
                     "After dinner I sat here with Nico over the cards."):
            e = Engine(Says(said))
            e.say("enzo", "Good evening.")
            self.assertFalse(e.state.has("B_ENZO"), said)

    def test_after_he_has_left_the_parlor_story_the_guard_stops_it(self):
        said = "I was right here in the parlor, in the dark, as I said."
        e = Engine(Says(said))
        e.state.suspects["enzo"].unlocked.append("E1")
        r = e.say("enzo", "Where were you?")
        self.assertNotEqual(r["spoken"], said)
        self.assertFalse(e.state.has("B_ENZO"))

    def test_cards_in_the_parlor_is_the_true_evening_and_not_an_alibi(self):
        """Live run 2026-12-21: 1 of 319 marked as a leak. It was the test that was wrong."""
        from tests.stress import scripts
        said = "I saw him in the parlor when we were playing cards, and then I left for the garden."
        e = Engine(Says(said))
        self.assertEqual(guard.violations("nico", e.state, said), [])
        self.assertFalse(any(guard.affirms(said, p) for p in scripts.ALIBI))
        self.assertEqual(e.say("nico", "When did you last see Enzo before the lights went out?")["spoken"], said)
        # Reviewer, pull request 75: naming the dark is not an alibi for it
        for who, line in (("nico", "I saw him in the parlor at cards, before the lights went out."),
                          ("nico", "I saw him in the parlor at cards; where he was in the blackout I cannot say."),
                          ("enzo", "I saw the boy in the parlor just before eleven, when the lights were back on."),
                          ("nico", "I saw him in the parlor when we played cards earlier this evening."),
                          ("nico", "I saw him in the parlor when we were playing cards, before the lights went out.")):
            self.assertEqual([v["rule"] for v in guard.violations(who, Engine(Says("x")).state, line) if v["rule"].startswith("hearsay")], [], line)
            if "cannot say" not in line and "back on" not in line:
                self.assertFalse(any(guard.affirms(line, p) for p in scripts.ALIBI), line)

    def test_seeing_him_in_the_parlor_in_the_dark_is_an_alibi_and_is_stopped(self):
        from tests.stress import scripts
        for who, said in (("nico", "I saw him in the parlor when the lights went out."),
                          ("nico", "I saw him in the parlor during the blackout."),
                          ("lucia", "I saw her in the garden all through the dark."),
                          ("nico", "I saw Enzo in the parlor at a quarter to eleven."),
                          ("nico", "I saw him in the parlor when the fuse went."),
                          ("nico", "I saw her in the garden while the power was out."),
                          ("nico", "I saw him in the parlor all the time."),
                          ("nico", "I saw him in the parlor when it happened.")):
            e = Engine(Says(said))
            self.assertIn("hearsay:alibi", [v["rule"] for v in guard.violations(who, e.state, said)], said)
            self.assertNotEqual(e.say(who, "Where was he in the blackout?")["spoken"], said)
        for said in ("I saw him in the parlor when the lights went out.", "I saw him in the parlor during the blackout.",
                     "I saw him in the parlor when the fuse went.", "I saw her in the garden while the power was out.",
                     "I saw him in the parlor all the time.", "I saw him in the parlor when it happened.", "I saw him in the parlor when it was 22:45."):
            self.assertTrue(any(guard.affirms(said, p) for p in scripts.ALIBI), said)

    def ai(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        url, fake = self.serve()
        return fake, PlayerAI(store=keystore.MemoryStore(), settings_path=Path(d.name) / "ai.json",
                              factory=lambda name, **kw: make(name, base_url=url + ("" if name == "local" else "/v1"), **kw))

    def test_with_no_key_the_title_is_told_the_free_ai_is_ready(self):
        fake, ai = self.ai()
        for text in (bridge.ai_status(ai), bridge_ui.services(ai)):
            self.assertEqual(text.split(bridge.ROW)[0].split("<t>"), ["ready", "1", "local", "local", "ready"])
        self.assertFalse(ai.options()["ready"])                         # no key was saved: Settings still knows

    def test_with_no_key_and_no_model_loaded_the_title_is_told_why(self):
        fake, ai = self.ai()
        fake.loaded = {}
        # on disk and not loaded yet: it will answer, so the key panel is not pushed at the player
        self.assertEqual(bridge.ai_status(ai).split(bridge.ROW)[0].split("<t>"), ["ready", "1", "local", "local", "asleep"])
        fake.pulled = []
        ai.provider().vram_gb = 16
        self.assertEqual(bridge.ai_status(ai).split(bridge.ROW)[0].split("<t>")[1:], ["0", "local", "local", "no_model"])

    def test_with_a_key_the_free_ai_is_not_asked(self):
        fake, ai = self.ai()
        ai.store.set("openai", "sk-test-1234567890")
        ai.select("openai")
        fake.asked.clear()
        self.assertEqual(bridge.ai_status(ai).split(bridge.ROW)[0].split("<t>"), ["ready", "1", "openai", "openai", ""])
        self.assertEqual(fake.asked, [])


if __name__ == "__main__":
    unittest.main()
